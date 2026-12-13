import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(path.join(process.cwd(), "package.json"));
const { chromium } = require("@playwright/test");

const args = process.argv.slice(2);
if (args.length < 2) {
  console.error("Usage: node scripts/render_storyboard_video.mjs <spec.json> <outDir> [--profile=gentle|reduced] [--aspect=16:9|9:16]");
  process.exit(1);
}

const specPath = path.resolve(args[0]);
const outDir = path.resolve(args[1]);
const profile = (args.find((a) => a.startsWith("--profile=")) || "--profile=gentle").split("=")[1];
const aspect = (args.find((a) => a.startsWith("--aspect=")) || "--aspect=16:9").split("=")[1];
const isVertical = aspect === "9:16";
const width = isVertical ? 1080 : 1280;
const height = isVertical ? 1920 : 720;

const raw = JSON.parse(fs.readFileSync(specPath, "utf8"));
const localeEntries = raw.locales
  ? raw.locales
  : {
      [raw.locale || "en"]: {
        direction: raw.direction || "ltr",
        safety_badge: raw.grade_certainty ? `GRADE: ${String(raw.grade_certainty).replace(/_/g, " ")}` : "Educational Summary",
        study_design_label: "Study Summary",
        sample_size_total: 0,
        evidence_completeness: "abstract_only",
        grade_certainty: raw.grade_certainty || "low",
        icon_array_100: raw.icon_array_100 || {
          control_events_per_denom: 50,
          treatment_events_per_denom: 50,
          adverse_events_per_denom: 0,
        },
        mechanism_nodes: [],
        beats: raw.beats || [],
      },
    };

function esc(s) {
  return String(s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function isolateNumbers(s) {
  return esc(s).replace(/(\d+(?:\.\d+)?%?)/g, '<bdi class="num-bdi">$1</bdi>');
}

function charUnits(ch) {
  const code = ch.codePointAt(0) || 0;
  return code >= 0x2e80 && !(code >= 0xfb50 && code <= 0xfeff) ? 2 : 1;
}

function strUnits(s) {
  let u = 0;
  for (const ch of String(s || "")) u += charUnits(ch);
  return u;
}

function wrapUnits(text, maxUnits, maxLines = 3) {
  const clean = String(text || "").replace(/\s+/g, " ").trim();
  if (!clean) return [];
  const lines = [];
  let cur = "";
  for (const token of clean.split(" ")) {
    const cand = cur ? `${cur} ${token}` : token;
    if (strUnits(cand) <= maxUnits) {
      cur = cand;
      continue;
    }
    if (strUnits(token) > maxUnits) {
      if (cur) {
        lines.push(cur);
        cur = "";
        if (lines.length >= maxLines) break;
      }
      let buf = "";
      for (const ch of token) {
        if (strUnits(buf + ch) <= maxUnits) {
          buf += ch;
        } else {
          if (buf) lines.push(buf);
          buf = ch;
          if (lines.length >= maxLines) {
            buf = "";
            break;
          }
        }
      }
      cur = buf;
    } else {
      if (cur) lines.push(cur);
      cur = token;
    }
    if (lines.length >= maxLines) {
      cur = "";
      break;
    }
  }
  if (cur && lines.length < maxLines) lines.push(cur);
  return lines.slice(0, maxLines);
}

function wrapCaptionLines(text, locale) {
  const maxUnits = /^(zh|ja)/i.test(locale || "") ? 32 : 42;
  return wrapUnits(text, maxUnits, 3);
}

function probeDuration(mediaPath) {
  if (!mediaPath || !fs.existsSync(mediaPath)) return null;
  try {
    const out = execFileSync(
      "ffprobe",
      ["-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mediaPath],
      { encoding: "utf8" }
    ).trim();
    const val = parseFloat(out);
    return Number.isFinite(val) && val > 0 ? val : null;
  } catch {
    return null;
  }
}

function formatVttTs(sec) {
  const totalMs = Math.max(0, Math.round(sec * 1000));
  const h = Math.floor(totalMs / 3600000);
  const m = Math.floor((totalMs % 3600000) / 60000);
  const s = Math.floor((totalMs % 60000) / 1000);
  const ms = totalMs % 1000;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(ms).padStart(3, "0")}`;
}

function buildBeatVisualHtml(beat, item, loc) {
  const isRtl = item.direction === "rtl";
  const svgDir = isRtl ? "rtl" : "ltr";
  const vKind = beat.visual_kind || "action_panel";

  if (vKind === "mechanism_step" && Array.isArray(item.mechanism_nodes) && item.mechanism_nodes.length > 0) {
    const nodes = item.mechanism_nodes.slice(0, 4);
    const boxW = isVertical ? 210 : 244;
    const boxH = isVertical ? 230 : 210;
    const gap = isVertical ? 24 : 38;
    const padX = 24;
    const totalW = padX * 2 + nodes.length * boxW + (nodes.length - 1) * gap;
    const activeIdx = Math.max(0, Math.min(nodes.length - 1, beat.highlight_index || 0));
    let svgInner = `<defs><marker id="v-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#0b4f8c"/></marker></defs>`;
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      const x = isRtl ? totalW - padX - (i + 1) * boxW - i * gap : padX + i * (boxW + gap);
      const tx = isRtl ? x + boxW - 14 : x + 14;
      const isAct = i === activeIdx;
      const isPast = i < activeIdx;
      const op = isAct ? 1 : isPast ? 0.68 : 0.36;
      const hdrText = wrapUnits(`${i + 1}. ${n.badge || n.title}`, 22, 1)[0] || `${i + 1}`;
      const titleText = wrapUnits(n.title, 20, 1)[0] || "";
      const detailLines = wrapUnits(isAct ? beat.spatial_label : (n.short_detail || n.detail || ""), 22, 3);
      const detailSvg = detailLines
        .map((ln, lIdx) => `<text x="${tx}" y="${118 + lIdx * 22}" text-anchor="start" fill="#404852" font-size="14.5" font-weight="600">${esc(ln)}</text>`)
        .join("");
      svgInner += `<g class="anim-node" data-role="${isAct ? "active" : isPast ? "past" : "future"}" data-base-op="${op}" opacity="${op}">` +
        `<rect x="${x}" y="20" width="${boxW}" height="${boxH}" rx="16" fill="#ffffff" stroke="${isAct ? "#0b4f8c" : "#94a3b8"}" stroke-width="${isAct ? 5 : 2}"/>` +
        `<rect x="${x}" y="20" width="${boxW}" height="38" rx="14" fill="${isAct ? "#0b4f8c" : "#e2e8f0"}"/>` +
        `<text x="${tx}" y="44" text-anchor="start" fill="${isAct ? "#ffffff" : "#181c20"}" font-size="15" font-weight="700">${esc(hdrText)}</text>` +
        `<text x="${tx}" y="86" text-anchor="start" fill="#181c20" font-size="17" font-weight="700">${esc(titleText)}</text>` +
        detailSvg +
        `</g>`;
      if (i < nodes.length - 1) {
        const ax1 = isRtl ? x - 4 : x + boxW + 4;
        const ax2 = isRtl ? x - gap + 6 : x + boxW + gap - 6;
        const eActive = i === activeIdx - 1;
        svgInner += `<line class="${eActive ? "anim-edge-draw" : ""}" x1="${ax1}" y1="${20 + boxH / 2}" x2="${ax2}" y2="${20 + boxH / 2}" stroke="${i < activeIdx ? "#0b4f8c" : "#94a3b8"}" stroke-width="4" marker-end="url(#v-arrow)"/>`;
      }
    }
    return `<svg class="stage-svg" viewBox="0 0 ${totalW} ${boxH + 44}" direction="${svgDir}">${svgInner}</svg>`;
  }

  if (vKind === "cohort_spotlight") {
    const n = Number(item.sample_size_total || 0);
    const zeroHuman = n === 0;
    const labels = item.canvas_labels || {};
    const leftTitle = labels.human_patients || "Human Patients";
    const rightTitle = zeroHuman ? (labels.lab_models || "Mice & Lab Tissues") : (item.study_design_label || "Clinical Trial");
    return `<div class="split-grid">` +
      `<div class="split-tile ${zeroHuman ? "tile-amber" : "tile-blue"} anim-pop">` +
      `<div class="big-stat"><bdi>${n}</bdi></div>` +
      `<div class="tile-sub">${esc(leftTitle)}</div>` +
      `</div>` +
      `<div class="split-tile tile-blue anim-slide">` +
      `<div class="tile-badge">${esc(beat.spatial_label)}</div>` +
      `<div class="tile-sub">${esc(rightTitle)}</div>` +
      `</div></div>`;
  }

  if (vKind === "icon_array_compare") {
    const arr = item.icon_array_100 || {};
    const ctrl = Number(arr.control_events_per_denom ?? 50);
    const tx = Number(arr.treatment_events_per_denom ?? 50);
    const prevented = Math.max(0, ctrl - tx);
    const adv = Number(arr.adverse_events_per_denom ?? 0);
    const labels = item.canvas_labels || {};
    let cells = "";
    for (let i = 0; i < 100; i++) {
      const r = Math.floor(i / 10);
      const c = i % 10;
      const visC = isRtl ? 9 - c : c;
      const cx = 14 + visC * 28 + 14;
      const cy = 14 + r * 26 + 13;
      let fill = "#dbe4ee";
      let shape = "circle";
      if (i < tx) { fill = "#a62639"; shape = "rect"; }
      else if (i < tx + prevented) { fill = "#0b6e4f"; shape = "diamond"; }
      else if (i < tx + prevented + adv) { fill = "#b45309"; shape = "tri"; }
      const delayFactor = (i / 100).toFixed(2);
      if (shape === "rect") {
        cells += `<rect class="matrix-cell" data-f="${delayFactor}" x="${cx - 8}" y="${cy - 8}" width="16" height="16" rx="2" fill="${fill}" stroke="#181c20" stroke-width="1.2"/>`;
      } else if (shape === "diamond") {
        cells += `<polygon class="matrix-cell" data-f="${delayFactor}" points="${cx},${cy - 9} ${cx + 9},${cy} ${cx},${cy + 9} ${cx - 9},${cy}" fill="${fill}" stroke="#181c20" stroke-width="1.2"/>`;
      } else if (shape === "tri") {
        cells += `<polygon class="matrix-cell" data-f="${delayFactor}" points="${cx},${cy - 9} ${cx + 9},${cy + 8} ${cx - 9},${cy + 8}" fill="${fill}" stroke="#181c20" stroke-width="1.2"/>`;
      } else {
        cells += `<circle class="matrix-cell" data-f="${delayFactor}" cx="${cx}" cy="${cy}" r="7.5" fill="${fill}" stroke="#404852" stroke-width="1.2"/>`;
      }
    }
    return `<div class="split-grid">` +
      `<div class="matrix-wrap"><svg viewBox="0 0 308 288" class="matrix-svg">${cells}</svg></div>` +
      `<div class="split-tile tile-blue anim-slide">` +
      `<div class="tile-sub">${esc(labels.out_of_100 || "Out of 100 People")}</div>` +
      `<div class="big-stat"><bdi>${tx} vs ${ctrl}</bdi></div>` +
      `<div class="tile-badge">${esc(beat.spatial_label)}</div>` +
      `</div></div>`;
  }

  if (vKind === "harms_grade_meter") {
    const levels = ["very_low", "low", "moderate", "high"];
    const gradeLabels = item.grade_labels || { very_low: "Very Low", low: "Low", moderate: "Moderate", high: "High" };
    const activeLv = Math.max(0, levels.indexOf(item.grade_certainty || "very_low"));
    const isPaywall = item.evidence_completeness === "abstract_only";
    const labels = item.canvas_labels || {};
    const barsHtml = levels
      .map((lv, i) => {
        const on = i === activeLv;
        return `<div class="grade-pip ${on ? "grade-pip-on anim-pop" : ""}">${esc(gradeLabels[lv] || lv)}</div>`;
      })
      .join("");
    return `<div class="grade-stage">` +
      `<div class="grade-title">${esc(labels.grade_label || "Evidence Certainty (GRADE)")}: <strong>${esc(gradeLabels[levels[activeLv]] || item.grade_certainty)}</strong></div>` +
      `<div class="grade-row">${barsHtml}</div>` +
      `<div class="paywall-pill ${isPaywall ? "tile-amber" : "tile-green"} anim-slide">${esc(isPaywall ? (labels.paywall_lock || "Abstract Only (Paywall)") : (labels.full_text || "Full Text Verified"))}</div>` +
      `<div class="stage-note">${esc(beat.spatial_label)}</div>` +
      `</div>`;
  }

  const pol = beat.polarity || "";
  const borderCol = pol === "STOP_OR_AVOID" ? "#a62639" : pol === "CONTINUE_OR_START" ? "#0b6e4f" : pol === "SEEK_URGENT_CARE" ? "#b45309" : "#0b4f8c";
  return `<div class="action-stage anim-slide" style="border-inline-start: 14px solid ${borderCol};">` +
    `<div class="icon-box">${beat.pictogram_svg || ""}</div>` +
    `<div class="action-copy">` +
    `<div class="action-kicker" style="color:${borderCol};">${esc(beat.spatial_label)}</div>` +
    `<div class="action-headline">${isolateNumbers(beat.spoken_line)}</div>` +
    `</div></div>`;
}

const outVideoDir = path.join(outDir, "video");
const workDir = path.join(outDir, "_video_tmp");
fs.mkdirSync(outVideoDir, { recursive: true });
fs.mkdirSync(workDir, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });

for (const loc of Object.keys(localeEntries)) {
  const item = localeEntries[loc];
  const beats = item.beats || [];
  if (!beats.length) continue;

  const locTmp = path.join(workDir, loc);
  fs.mkdirSync(locTmp, { recursive: true });

  const fontStack =
    loc === "zh-Hans"
      ? '"Microsoft YaHei", "PingFang SC", "SimHei", sans-serif'
      : loc === "ar"
        ? '"Segoe UI", "Tahoma", "Arial", sans-serif'
        : '"Verdana", "Segoe UI", Arial, sans-serif';

  const isRtl = item.direction === "rtl";
  const segFiles = [];
  const vttLines = ["WEBVTT", ""];
  let cursorSec = 0;

  for (let i = 0; i < beats.length; i++) {
    const beat = beats[i];
    const audioPath = beat.audio_file ? path.resolve(beat.audio_file) : null;
    const probed = probeDuration(audioPath);
    const minScriptSec = /^(zh|ja)/i.test(loc)
      ? Math.max(2.6, String(beat.spoken_line || "").length / 8.5)
      : Math.max(2.6, String(beat.spoken_line || "").length / 16.0);
    const segDur = Math.max(minScriptSec, probed || beat.duration_seconds || 3.5);

    const pills = beats
      .map((_, bIdx) => `<span class="rail-pill ${bIdx === i ? "rail-on" : bIdx < i ? "rail-done" : ""}"></span>`)
      .join("");
    const captionLines = wrapCaptionLines(beat.spoken_line, loc)
      .map((l) => `<div>${isolateNumbers(l)}</div>`)
      .join("");
    const stageHtml = buildBeatVisualHtml(beat, item, loc);
    const kickerText = (item.beat_kicker_tpl || "Beat {n} of {total}")
      .replace("{n}", String(i + 1))
      .replace("{total}", String(beats.length));

    const html = `<!DOCTYPE html>
<html lang="${esc(loc)}" dir="${esc(item.direction)}">
<head>
<meta charset="utf-8">
<style>
  :root {
    --ms-surface: #ffffff;
    --ms-accent: #0b4f8c;
    --ms-stroke-strong: #181c20;
    --ms-prevented: #0b6e4f;
    --ms-adverse: #b45309;
    --ms-still-occurs: #a62639;
    --ms-border: #b8afa0;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    width: ${width}px;
    height: ${height}px;
    background: #fbf8f1;
    color: #181c20;
    font-family: ${fontStack};
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: ${isVertical ? "48px 42px" : "28px 44px"};
    border: 10px solid #0b4f8c;
  }
  .top-bar { display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap; }
  .kicker { padding: 8px 20px; border-radius: 999px; background: #0b4f8c; color: #ffffff; font-size: 22px; font-weight: 700; }
  .safety-badge { padding: 8px 18px; border-radius: 10px; background: #fef3c7; color: #451a03; border: 2px solid #b45309; font-size: 20px; font-weight: 700; }
  .rail { display: flex; gap: 6px; align-items: center; margin-block: 10px; }
  .rail-pill { flex: 1; height: 8px; border-radius: 999px; background: #cbd5e1; }
  .rail-done { background: #64748b; }
  .rail-on { background: #0b4f8c; }
  .stage-card {
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
    justify-content: center;
    background: #ffffff;
    border: 3px solid #b8afa0;
    border-radius: 22px;
    padding: ${isVertical ? "36px 28px" : "26px 34px"};
    margin-block: 12px;
    overflow: hidden;
  }
  .act-kicker { font-size: 24px; font-weight: 700; color: #0b4f8c; margin-bottom: 14px; text-align: center; }
  .stage-svg { width: 100%; height: auto; display: block; margin: auto; }
  .split-grid { display: grid; grid-template-columns: ${isVertical ? "1fr" : "1fr 1fr"}; gap: 24px; align-items: center; }
  .split-tile { border-radius: 18px; padding: 28px 24px; text-align: center; border: 3px solid #0b4f8c; background: #eef4fb; }
  .tile-amber { background: #fef3c7; border-color: #b45309; color: #451a03; }
  .tile-green { background: #dcfce7; border-color: #0b6e4f; color: #064e3b; }
  .tile-blue { background: #eef4fb; border-color: #0b4f8c; color: #181c20; }
  .big-stat { font-size: 72px; font-weight: 800; line-height: 1.05; margin-bottom: 10px; }
  .tile-badge { font-size: 26px; font-weight: 800; color: #0b4f8c; margin-bottom: 10px; }
  .tile-sub { font-size: 24px; font-weight: 700; }
  .matrix-wrap { display: flex; justify-content: center; }
  .matrix-svg { width: 100%; max-width: 340px; height: auto; }
  .grade-stage { display: flex; flex-direction: column; gap: 18px; align-items: center; }
  .grade-title { font-size: 26px; font-weight: 700; }
  .grade-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; width: 100%; }
  .grade-pip { padding: 18px 10px; border-radius: 12px; border: 2px solid #b8afa0; background: #f2ece0; text-align: center; font-size: 22px; font-weight: 700; }
  .grade-pip-on { background: #0b4f8c; color: #ffffff; border-color: #0b4f8c; }
  .paywall-pill { padding: 14px 28px; border-radius: 999px; border: 2.5px solid #b45309; font-size: 22px; font-weight: 700; }
  .stage-note { font-size: 22px; font-weight: 700; color: #404852; text-align: center; }
  .action-stage { display: flex; align-items: center; gap: 32px; background: #f8fafc; border-radius: 18px; padding: 28px 32px; flex-direction: ${isVertical ? "column" : "row"}; }
  .icon-box { flex: 0 0 160px; width: 160px; height: 160px; border-radius: 18px; background: #ffffff; border: 3px solid #0b4f8c; display: flex; align-items: center; justify-content: center; padding: 14px; }
  .icon-box svg { width: 128px; height: 128px; }
  .action-copy { flex: 1; text-align: start; }
  .action-kicker { font-size: 24px; font-weight: 800; margin-bottom: 10px; }
  .action-headline { font-size: 32px; font-weight: 700; line-height: 1.45; }
  .caption-bar {
    background: #181c20;
    color: #ffffff;
    border-radius: 16px;
    padding: 18px 26px;
    font-size: ${isVertical ? "32px" : "28px"};
    font-weight: 700;
    line-height: 1.48;
    text-align: center;
  }
  .num-bdi { unicode-bidi: isolate; direction: ltr; display: inline-block; }
</style>
</head>
<body>
  <div>
    <div class="top-bar">
      <span class="kicker">${esc(kickerText)}</span>
      <span class="safety-badge">${esc(item.safety_badge || "")}</span>
    </div>
    <div class="rail">${pills}</div>
  </div>
  <div class="stage-card">
    <div class="act-kicker">${esc(beat.act_title || "")}</div>
    ${stageHtml}
  </div>
  <div class="caption-bar">${captionLines}</div>
</body>
</html>`;

    await page.setContent(html, { waitUntil: "load" });
    await page.evaluate(() => {
      window.__medstorySeek = (p) => {
        const clamped = Math.max(0, Math.min(1, p));
        document.querySelectorAll(".anim-node").forEach((el) => {
          const baseOp = parseFloat(el.getAttribute("data-base-op") || "1");
          if (el.getAttribute("data-role") === "active") {
            el.setAttribute("opacity", String(0.35 + 0.65 * clamped));
          } else {
            el.setAttribute("opacity", String(baseOp * (0.65 + 0.35 * clamped)));
          }
        });
        document.querySelectorAll(".anim-edge-draw").forEach((line) => {
          const len = 120;
          line.style.strokeDasharray = String(len);
          line.style.strokeDashoffset = String(Math.round(len * (1 - clamped)));
        });
        document.querySelectorAll(".matrix-cell").forEach((cell) => {
          const f = parseFloat(cell.getAttribute("data-f") || "0");
          const op = clamped >= f * 0.75 ? 1 : 0.2;
          cell.setAttribute("opacity", String(op));
        });
        document.querySelectorAll(".anim-pop, .anim-slide").forEach((el) => {
          el.style.opacity = String(0.25 + 0.75 * clamped);
          const dy = Math.round((1 - clamped) * 14);
          el.style.transform = `translateY(${dy}px)`;
        });
        document.querySelectorAll(".caption-bar").forEach((bar) => {
          bar.style.opacity = String(0.7 + 0.3 * clamped);
        });
      };
      return document.fonts ? document.fonts.ready : Promise.resolve();
    });

    const segFile = path.join(locTmp, `seg_${String(i).padStart(2, "0")}.mp4`);
    const transFrames = profile === "reduced" ? 0 : 18;
    const transDur = transFrames / 24.0;
    const holdDur = Math.max(0.25, segDur - transDur);
    const holdPng = path.join(locTmp, `hold_${i}.png`);

    if (transFrames > 0) {
      const fDir = path.join(locTmp, `frames_${i}`);
      fs.mkdirSync(fDir, { recursive: true });
      for (let f = 0; f < transFrames; f++) {
        const p = f / (transFrames - 1);
        await page.evaluate((val) => window.__medstorySeek(val), p);
        await page.screenshot({ path: path.join(fDir, `f_${String(f).padStart(3, "0")}.png`) });
      }
      await page.evaluate(() => window.__medstorySeek(1));
      await page.screenshot({ path: holdPng });

      const transMp4 = path.join(locTmp, `trans_${i}.mp4`);
      const holdMp4 = path.join(locTmp, `hold_${i}.mp4`);
      execFileSync("ffmpeg", [
        "-y", "-loglevel", "error", "-framerate", "24",
        "-i", path.join(fDir, "f_%03d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "veryfast",
        transMp4,
      ]);
      execFileSync("ffmpeg", [
        "-y", "-loglevel", "error", "-loop", "1", "-t", holdDur.toFixed(3),
        "-i", holdPng,
        "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "veryfast",
        holdMp4,
      ]);
      const vidConcatTxt = path.join(locTmp, `vconcat_${i}.txt`);
      fs.writeFileSync(vidConcatTxt, `file '${transMp4.replace(/'/g, "'\\''")}'\nfile '${holdMp4.replace(/'/g, "'\\''")}'\n`, "utf8");
      const silentSeg = path.join(locTmp, `vonly_${i}.mp4`);
      execFileSync("ffmpeg", [
        "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", vidConcatTxt,
        "-c:v", "copy", silentSeg,
      ]);
      if (audioPath && fs.existsSync(audioPath)) {
        execFileSync("ffmpeg", [
          "-y", "-loglevel", "error", "-i", silentSeg, "-i", audioPath,
          "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=async=1",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-ac", "1", "-t", segDur.toFixed(3),
          segFile,
        ]);
      } else {
        execFileSync("ffmpeg", [
          "-y", "-loglevel", "error", "-i", silentSeg, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-t", segDur.toFixed(3),
          segFile,
        ]);
      }
    } else {
      await page.evaluate(() => window.__medstorySeek(1));
      await page.screenshot({ path: holdPng });
      if (audioPath && fs.existsSync(audioPath)) {
        execFileSync("ffmpeg", [
          "-y", "-loglevel", "error", "-loop", "1", "-t", segDur.toFixed(3), "-i", holdPng, "-i", audioPath,
          "-vf", "fps=24", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-ac", "1",
          segFile,
        ]);
      } else {
        execFileSync("ffmpeg", [
          "-y", "-loglevel", "error", "-loop", "1", "-t", segDur.toFixed(3), "-i", holdPng,
          "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
          "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-c:a", "aac", "-b:a", "64k", "-t", segDur.toFixed(3),
          segFile,
        ]);
      }
    }

    segFiles.push(segFile);
    const actualDur = probeDuration(segFile) || segDur;
    vttLines.push(String(i + 1));
    vttLines.push(`${formatVttTs(cursorSec)} --> ${formatVttTs(cursorSec + actualDur)}`);
    vttLines.push(String(beat.spoken_line || "").trim());
    vttLines.push("");
    cursorSec += actualDur;
  }

  const concatPath = path.join(locTmp, "concat.txt");
  fs.writeFileSync(concatPath, segFiles.map((f) => `file '${f.replace(/'/g, "'\\''")}'`).join("\n") + "\n", "utf8");

  const finalMp4 = path.join(outVideoDir, `story_${loc}.mp4`);
  const finalVtt = path.join(outVideoDir, `story_${loc}.vtt`);
  execFileSync("ffmpeg", [
    "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concatPath,
    "-c", "copy", "-movflags", "+faststart", finalMp4,
  ]);
  fs.writeFileSync(finalVtt, vttLines.join("\n"), "utf8");
  const sizeKb = Math.round(fs.statSync(finalMp4).size / 1024);
  console.log(`Rendered animated storyboard video [${loc}]: ${finalMp4} (${sizeKb} KB, ${beats.length} beats, ${cursorSec.toFixed(1)}s)`);
}

await browser.close();
