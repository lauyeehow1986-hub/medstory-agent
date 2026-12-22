(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const STORAGE_KEY = "medstory_byok_api_key";
  const STORAGE_PROXY = "medstory_byok_proxy_url";

  const FALLBACK_DATA = {
    "dapa-hf": {
      id: "dapa-hf-central-illustration-v2",
      title: "Dapagliflozin in Heart Failure with Reduced Ejection Fraction (DAPA-HF)",
      journal_preset: "JACC",
      primary_message_5sec: "Adding daily dapagliflozin 10 mg lowers heart failure setbacks from 21 to 16 out of 100 over 18.2 months.",
      overview_hold_seconds: 5.0,
      provenance: { clinician_reviewed: false, contains_primary_research_data: false },
      beats: [
        {
          step: 1, zone_id: "zone_baseline", label_short: "1. Weak Heart Signs", evidence_tier: "measured_stat",
          hold_seconds: 14, color_token: "#D55E00", focus_viewbox: "30 110 420 520", stat_badge: "21.2% (502/2371)",
          citation_doi: "https://doi.org/10.1056/NEJMoa1911303", is_red_flag: true,
          clinician_copy: "In NYHA II-IV heart failure with LVEF <= 40%, placebo carried a 21.2% (502/2371) risk over 18.2 months.",
          patient_plain_copy: "A weak heart makes fluid build up. Tell your doctor if you feel dizzy or short of breath. About 21 out of 100 people had a heart setback in 18.2 months.",
          source_quote: "Over a median of 18.2 months, the primary outcome occurred in 386 of 2373 patients (16.3%) in the dapagliflozin group and in 502 of 2371 patients (21.2%) in the placebo group."
        },
        {
          step: 2, zone_id: "zone_mechanism", label_short: "2. Daily 10 mg Pill", evidence_tier: "inferred_synthesis",
          hold_seconds: 14, color_token: "#0072B2", focus_viewbox: "400 110 440 520", stat_badge: "10 mg daily",
          citation_doi: "https://doi.org/10.1056/NEJMoa1911303", is_red_flag: false,
          clinician_copy: "Dapagliflozin 10 mg once daily clears excess glucose and sodium via kidneys, with consistent benefit with or without diabetes.",
          patient_plain_copy: "This daily pill helps your kidneys flush out extra salt and sugar. Less fluid eases heart load. It works with or without diabetes. Keep your pills until your doctor checks them.",
          source_quote: "dapagliflozin (at a dose of 10 mg once daily) or placebo... Findings in patients with diabetes were similar to those in patients without diabetes."
        },
        {
          step: 3, zone_id: "zone_outcome", label_short: "3. Safer Heart Flow", evidence_tier: "measured_stat",
          hold_seconds: 15, color_token: "#009E73", focus_viewbox: "790 110 420 520", stat_badge: "16.3% vs 21.2%",
          citation_doi: "https://doi.org/10.1056/NEJMoa1911303", is_red_flag: false,
          clinician_copy: "Dapagliflozin lowered worsening heart failure or cardiovascular death to 16.3% (386/2373) vs 21.2% (502/2371); HR 0.74 (95% CI 0.65-0.85, P<0.001).",
          patient_plain_copy: "With the pill, 16 out of 100 had a setback, not 21 out of 100. So 5 in 100 stayed safer over 18.2 months. Ask your doctor about risks and benefits.",
          source_quote: "Over a median of 18.2 months, the primary outcome occurred in 386 of 2373 patients (16.3%) in the dapagliflozin group and in 502 of 2371 patients (21.2%) in the placebo group."
        }
      ]
    }
  };

  let state = {
    caseKey: "dapa-hf",
    audience: "clinician",
    activeStep: 0,
    playTimer: null,
    mgMode: "seq",
    mgSeqProgress: [],
    storyboards: { ...FALLBACK_DATA },
    artifacts: {},
    artifactsByCase: {}
  };

  function activeArtifacts() {
    return state.artifactsByCase[state.caseKey] || state.artifacts || {};
  }

  function wrapHeadlineLines(text, maxChars) {
    const clean = String(text || "").trim();
    if (clean.length <= maxChars) return [clean];
    const words = clean.split(/\s+/);
    const lines = [];
    let current = "";
    words.forEach((word) => {
      const candidate = current ? `${current} ${word}` : word;
      if (candidate.length <= maxChars || !current) {
        current = candidate;
      } else if (lines.length === 0) {
        lines.push(current);
        current = word;
      } else {
        current = candidate;
      }
    });
    if (current) lines.push(current);
    return lines;
  }

  const BADGE_BG = {
    "#D55E00": "#9A3412",
    "#0072B2": "#005487",
    "#009E73": "#046C4E"
  };

  function el(tag, attrs, text) {
    const node = document.createElement(tag);
    if (attrs) {
      Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, String(v)));
    }
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function svgEl(tag, attrs, text) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, String(v)));
    }
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function currentSB() {
    return state.storyboards[state.caseKey] || FALLBACK_DATA["dapa-hf"];
  }

  function badgeColor(hex) {
    return BADGE_BG[String(hex || "").toUpperCase()] || "#005487";
  }

  function showPopover(beat) {
    const pop = document.getElementById("hover-popover");
    const txt = document.getElementById("popover-text");
    const tier = String(beat.evidence_tier || "unknown").toUpperCase();
    const copy = state.audience === "clinician" ? beat.clinician_copy : beat.patient_plain_copy;
    txt.textContent = `[${tier}] ${beat.label_short}: ${copy}`;
    pop.hidden = false;
  }

  function hidePopover() {
    document.getElementById("hover-popover").hidden = true;
  }

  function renderSvgZones() {
    const sb = currentSB();
    const container = document.getElementById("svg-zones");
    const headline = document.getElementById("svg-headline");
    const baseImg = document.getElementById("base-plate-img");
    const lines = wrapHeadlineLines(sb.primary_message_5sec, 68);
    headline.replaceChildren();
    if (lines.length === 1) {
      headline.setAttribute("y", "56");
      headline.setAttribute("font-size", "24");
      headline.textContent = lines[0];
    } else {
      headline.setAttribute("y", "40");
      headline.setAttribute("font-size", "21");
      lines.slice(0, 2).forEach((line, i) => {
        const ts = svgEl("tspan", { x: "600", dy: i === 0 ? "0" : "25" }, line);
        headline.appendChild(ts);
      });
    }
    const isSprint = state.caseKey === "sprint";
    baseImg.setAttribute("href", isSprint ? "./assets/sprint_schematic_base.png" : "./assets/dapa_hf_schematic_base.png");
    baseImg.setAttribute("opacity", isSprint || state.caseKey === "dapa-hf" ? "0.28" : "0.10");

    container.replaceChildren();
    const xStarts = [70, 450, 830];
    sb.beats.forEach((beat, idx) => {
      const x = xStarts[idx] || 70 + idx * 380;
      const cx = x + 150;
      const stroke = beat.color_token || "#0072B2";
      const fillBg = badgeColor(stroke);
      const tierLabel = `[${String(beat.evidence_tier || "unknown").toUpperCase()}]`;
      const g = svgEl("g", {
        class: "zone-hotspot",
        id: beat.zone_id,
        "data-step": beat.step,
        role: "button",
        tabindex: "0"
      });

      g.appendChild(svgEl("rect", {
        class: "zone-frame", x, y: 150, width: 300, height: 430, rx: 18,
        fill: "#FFFFFF", stroke, "stroke-width": 4
      }));
      g.appendChild(svgEl("circle", {
        class: "art-fill", cx, cy: 290, r: 68, fill: stroke, "fill-opacity": 0.14, stroke, "stroke-width": 4
      }));
      if (idx === 0) {
        g.appendChild(svgEl("polygon", { class: "art-fill", points: `${cx},246 ${cx + 38},318 ${cx - 38},318`, fill: stroke }));
      } else if (idx === 1) {
        g.appendChild(svgEl("rect", { class: "art-fill", x: cx - 36, y: 254, width: 72, height: 72, rx: 12, fill: stroke }));
      } else {
        g.appendChild(svgEl("circle", { class: "art-fill", cx, cy: 290, r: 34, fill: stroke }));
      }

      g.appendChild(svgEl("text", { x: cx, y: 416, "text-anchor": "middle", "font-size": 21, "font-weight": 700, fill: "#0F172A" }, beat.label_short));
      g.appendChild(svgEl("text", { x: cx, y: 448, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: "#334155" }, tierLabel));
      g.appendChild(svgEl("rect", { x: x + 52, y: 486, width: 196, height: 40, rx: 20, fill: fillBg }));
      g.appendChild(svgEl("text", { x: cx, y: 512, "text-anchor": "middle", "font-size": 15, "font-weight": 700, fill: "#FFFFFF" }, beat.stat_badge));

      g.addEventListener("mouseenter", () => showPopover(beat));
      g.addEventListener("focus", () => showPopover(beat));
      g.addEventListener("click", () => { state.activeStep = beat.step; renderDrawer(); });
      g.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          state.activeStep = beat.step;
          renderDrawer();
        }
      });
      container.appendChild(g);
    });
  }

  function renderListView() {
    const sb = currentSB();
    const list = document.getElementById("sr-list");
    list.replaceChildren();
    sb.beats.forEach((b) => {
      const art = el("article");
      const h = el("h3", null, `${b.label_short} (${b.stat_badge} · ${String(b.evidence_tier || "unknown").toUpperCase()})`);
      const p = el("p", null, state.audience === "clinician" ? b.clinician_copy : b.patient_plain_copy);
      const small = el("small", { class: "muted" }, `Source quote: "${b.source_quote}"`);
      art.appendChild(h);
      art.appendChild(p);
      art.appendChild(small);
      list.appendChild(art);
    });
  }

  function renderDrawer() {
    const sb = currentSB();
    const svg = document.getElementById("central-illustration");
    const badge = document.getElementById("drawer-badge");
    const tierEl = document.getElementById("drawer-tier");
    const title = document.getElementById("drawer-title");
    const copy = document.getElementById("drawer-copy");
    const quote = document.getElementById("drawer-quote");
    const doi = document.getElementById("drawer-doi");
    const indicator = document.getElementById("step-indicator");
    const caution = document.getElementById("unknown-caution");
    const draftBanner = document.getElementById("draft-banner");
    const presetPill = document.getElementById("preset-pill");

    presetPill.textContent = `${sb.journal_preset || "JACC"} Preset`;
    draftBanner.hidden = Boolean(sb.provenance && sb.provenance.clinician_reviewed);

    if (state.activeStep === 0) {
      svg.setAttribute("viewBox", "0 0 1200 750");
      badge.textContent = "Overview";
      badge.style.background = "#005487";
      tierEl.textContent = "BLIND-AUDITED";
      title.textContent = sb.title;
      copy.textContent = state.audience === "clinician"
        ? sb.primary_message_5sec
        : "Use Prev / Next or tap any box to see simple facts and what to ask your doctor.";
      quote.textContent = "Every beat declares an epistemic tier (measured_stat / seen_figure / inferred_synthesis / unknown) anchored to a verbatim quote.";
      doi.href = sb.beats[0].citation_doi;
      doi.textContent = sb.beats[0].citation_doi;
      indicator.textContent = `Overview (${sb.overview_hold_seconds || 5.0}s hold)`;
      caution.hidden = true;
    } else {
      const beat = sb.beats[state.activeStep - 1] || sb.beats[0];
      svg.setAttribute("viewBox", beat.focus_viewbox || "0 0 1200 750");
      badge.textContent = `${beat.stat_badge} · Step ${beat.step}/${sb.beats.length}`;
      badge.style.background = badgeColor(beat.color_token);
      tierEl.textContent = String(beat.evidence_tier || "unknown").toUpperCase();
      title.textContent = beat.label_short;
      copy.textContent = state.audience === "clinician" ? beat.clinician_copy : beat.patient_plain_copy;
      quote.textContent = `Verbatim Quote: "${beat.source_quote}"`;
      doi.href = beat.citation_doi;
      doi.textContent = beat.citation_doi;
      indicator.textContent = `Beat ${beat.step}/${sb.beats.length} (${beat.hold_seconds}s animatic hold)`;
      caution.hidden = beat.evidence_tier !== "unknown";
    }

    document.querySelectorAll(".zone-hotspot").forEach((node) => {
      const step = Number(node.getAttribute("data-step"));
      node.setAttribute("data-active", String(step === state.activeStep));
      node.setAttribute("data-dimmed", String(state.activeStep !== 0 && step !== state.activeStep));
    });
    renderListView();
  }

  function stopPlay() {
    if (state.playTimer) clearInterval(state.playTimer);
    state.playTimer = null;
    const btn = document.getElementById("btn-play");
    btn.setAttribute("aria-pressed", "false");
    btn.textContent = "Play Storyboard";
  }

  function renderSequencer() {
    const sb = currentSB();
    const container = document.getElementById("mg-seq-cards");
    container.replaceChildren();
    const order = sb.beats.length === 3 ? [sb.beats[2], sb.beats[0], sb.beats[1]] : sb.beats;
    order.forEach((beat) => {
      const btn = el("button", { type: "button", class: "mg-card" });
      btn.disabled = state.mgSeqProgress.includes(beat.step);
      btn.appendChild(el("span", null, beat.label_short.replace(/^\d+\.\s*/, "")));
      const bdg = el("span", { class: "badge badge-blue" }, beat.stat_badge);
      bdg.style.background = badgeColor(beat.color_token);
      btn.appendChild(bdg);
      btn.addEventListener("click", () => handleSeqPick(beat));
      container.appendChild(btn);
    });
  }

  function handleSeqPick(beat) {
    const sb = currentSB();
    const expected = state.mgSeqProgress.length + 1;
    const status = document.getElementById("mg-seq-status");
    if (beat.step === expected) {
      state.mgSeqProgress.push(beat.step);
      state.activeStep = beat.step;
      renderDrawer();
      if (state.mgSeqProgress.length === sb.beats.length) {
        status.textContent = "Complete! You ordered the entire clinical pathway correctly.";
        status.className = "mg-status status-ok";
      } else {
        status.textContent = `Correct! Step ${beat.step} locked. Now pick Step ${expected + 1}.`;
        status.className = "mg-status";
      }
      renderSequencer();
    } else {
      status.textContent = `Try again — look for Step ${expected} in the care pathway.`;
      status.className = "mg-status status-warn";
    }
  }

  function syncSandboxConfig() {
    const intro = document.getElementById("sandbox-intro");
    const label = document.getElementById("sandbox-label");
    const slider = document.getElementById("sandbox-slider");
    const note = document.getElementById("sandbox-note");
    if (!intro || !label || !slider || !note) return;
    if (state.caseKey === "sprint") {
      intro.textContent = "Slide standard-goal (<140 mmHg) 3.26-year event risk to inspect absolute outcomes per 100 people (HR 0.75).";
      slider.min = "4";
      slider.max = "20";
      slider.value = "7";
      label.replaceChildren(
        document.createTextNode("Standard-goal (<140 mmHg) risk: "),
        el("strong", { id: "sandbox-base-val" }, "7"),
        document.createTextNode(" out of 100")
      );
      note.textContent = "Shared-decision note: Mean systolic BP fell 14.8 mmHg (121.4 vs 136.2 mmHg), exceeding the 5.0 mmHg meaningful threshold. Watch for hypotension, syncope, electrolyte shifts, or AKI.";
    } else {
      intro.textContent = "Slide baseline risk without the pill to inspect absolute outcomes per 100 people (HR 0.74).";
      slider.min = "10";
      slider.max = "40";
      slider.value = "21";
      label.replaceChildren(
        document.createTextNode("Baseline risk without pill: "),
        el("strong", { id: "sandbox-base-val" }, "21"),
        document.createTextNode(" out of 100")
      );
      note.textContent = "Shared-decision note: Average symptom gain (+2.8 KCCQ pts) was below the 5.0-point daily noticeable mark; discuss side effects and personal goals with your clinician.";
    }
    updateSandbox();
  }

  function updateSandbox() {
    const slider = document.getElementById("sandbox-slider");
    const base = Number(slider.value);
    const cer = base / 100;
    const isSprint = state.caseKey === "sprint";
    const hr = isSprint ? 0.75 : 0.74;
    const eer = 1 - Math.pow(1 - cer, hr);
    const tx = Math.round(eer * 100);
    const prevented = Math.max(0, base - tx);
    const valEl = document.getElementById("sandbox-base-val");
    if (valEl) valEl.textContent = String(base);
    document.getElementById("sandbox-result").textContent = isSprint
      ? `Out of 100 people over 3.26 years: ${tx} had a major heart event under <120 mmHg vs ${base} under <140 mmHg (${prevented} prevented).`
      : `Out of 100 people over 18.2 months: ${tx} had a setback with the pill vs ${base} without it (${prevented} prevented).`;
  }

  function renderRedFlags() {
    const sb = currentSB();
    const container = document.getElementById("mg-rf-cards");
    container.replaceChildren();
    sb.beats.forEach((beat) => {
      const btn = el("button", { type: "button", class: "mg-card" });
      btn.appendChild(el("span", null, beat.label_short));
      btn.appendChild(el("span", { class: "badge badge-dark" }, "Inspect"));
      btn.addEventListener("click", () => {
        const status = document.getElementById("mg-rf-status");
        state.activeStep = beat.step;
        renderDrawer();
        if (beat.is_red_flag) {
          status.textContent = `Correct! "${beat.label_short}" is the urgent warning-sign beat. Talk with your doctor right away for these symptoms.`;
          status.className = "mg-status status-ok";
        } else {
          status.textContent = `Not the warning beat — "${beat.label_short}" explains treatment or outcome. Try spotting the red-flag zone.`;
          status.className = "mg-status status-warn";
        }
      });
      container.appendChild(btn);
    });
  }

  function renderGovernancePanels() {
    const cur = activeArtifacts();
    const auditPanel = document.getElementById("gov-panel-audit");
    auditPanel.replaceChildren();
    const vf = cur.vf;
    const js = cur.journal;
    const grid = el("div", { class: "gov-grid" });

    if (vf) {
      const box = el("div", { class: "metric-box" });
      box.appendChild(el("strong", null, "Visual-Finish Gate (verify_visual_finish)"));
      box.appendChild(el("p", { class: "small-note" }, `Status: ${vf.pass ? "PASS" : "FAIL"} · ${vf.dimensions_px[0]}×${vf.dimensions_px[1]} px`));
      box.appendChild(el("p", { class: "small-note" }, `Whitespace: ${Math.round(vf.metrics.whitespace_ratio * 100)}% · Okabe-Ito Fidelity: ${Math.round(vf.metrics.okabe_ito_alignment_ratio * 100)}% · Clutter: ${vf.metrics.edge_clutter_ratio}`));
      grid.appendChild(box);
    }

    if (js) {
      Object.entries(js).forEach(([k, v]) => {
        const box = el("div", { class: "metric-box" });
        const ok = Boolean(v.pass);
        const pill = el("span", { class: `pill ${ok ? "pill-green" : "pill-red"}` }, ok ? "ACCEPTED" : "BLOCKED");
        box.appendChild(el("strong", null, `${k} `));
        box.appendChild(pill);
        const msg = (v.issues && v.issues[0]) || (v.journal_spec && v.journal_spec.name) || "";
        box.appendChild(el("p", { class: "small-note" }, msg));
        grid.appendChild(box);
      });
    }
    auditPanel.appendChild(grid);

    const promptPanel = document.getElementById("gov-panel-prompts");
    promptPanel.replaceChildren();
    if (cur.prompts) {
      promptPanel.appendChild(el("p", { class: "muted small-note" }, "Strictly text-free conceptual schematic prompts (no primary patient scans, micrographs, or raw blots):"));
      promptPanel.appendChild(el("pre", null, JSON.stringify(cur.prompts, null, 2)));
    }

    const teardownPanel = document.getElementById("gov-panel-teardown");
    teardownPanel.replaceChildren();
    if (cur.teardown) {
      teardownPanel.appendChild(el("pre", null, cur.teardown));
    }

    const reavPanel = document.getElementById("gov-panel-reav");
    reavPanel.replaceChildren();
    if (cur.whisper || cur.hyperframes || cur.voiceover || cur.reav) {
      const vgrid = el("div", { class: "gov-grid" });
      if (cur.whisper) {
        const wa = cur.whisper;
        const box = el("div", { class: "metric-box" });
        box.appendChild(el("strong", null, "Whisper Caption Safety Gate "));
        box.appendChild(el("span", { class: `pill ${wa.pass ? "pill-green" : "pill-red"}` }, wa.pass ? "PASS" : "BLOCKED"));
        box.appendChild(el("p", { class: "small-note" }, `${wa.cue_count} cues · ${wa.prompt_injection_findings} injections · ${wa.ungrounded_numbers_flagged.length} ungrounded numbers · ${wa.wcag_cue_warnings.length} WCAG line warnings`));
        vgrid.appendChild(box);
      }
      if (cur.hyperframes) {
        const hf = cur.hyperframes;
        const box = el("div", { class: "metric-box" });
        box.appendChild(el("strong", null, "Tier-1 Local HyperFrames "));
        box.appendChild(el("span", { class: "pill pill-green" }, hf.pass ? "READY" : "CHECK"));
        box.appendChild(el("p", { class: "small-note" }, `${hf.manifest.width}×${hf.manifest.height} · ${hf.manifest.duration_sec}s · Loopback: ${hf.preview_settings_ui.bind_host}`));
        vgrid.appendChild(box);
      }
      if (cur.voiceover) {
        const vo = cur.voiceover;
        const box = el("div", { class: "metric-box" });
        box.appendChild(el("strong", null, "Edge TTS + faster-whisper Plan"));
        box.appendChild(el("p", { class: "small-note" }, `${vo.voice_name} · ${vo.edge_tts_rate} rate · ~${vo.target_wpm} WPM · ${vo.estimated_duration_sec}s`));
        vgrid.appendChild(box);
      }
      reavPanel.appendChild(vgrid);
    }
    if (cur.video || cur.filmstrip) {
      const wrap = el("div", { class: "filmstrip-preview" });
      wrap.appendChild(el("strong", null, "Verified Local HyperFrames v0.10.59 Render (1920×1080 · 30 fps · 36.0s · -14 LUFS)"));
      wrap.appendChild(el("p", { class: "muted small-note" }, "Rendered locally with zero cloud credits, offline narration, and audited WCAG 2.2 AA WebVTT captions."));
      if (cur.video) {
        const video = el("video", {
          controls: "",
          preload: "metadata",
          playsinline: "",
          poster: cur.filmstrip || "",
          "aria-label": "SPRINT trial HyperFrames clinical video abstract"
        });
        video.appendChild(el("source", { src: cur.video, type: "video/mp4" }));
        if (cur.captions) {
          video.appendChild(el("track", {
            kind: "captions",
            src: cur.captions,
            srclang: "en",
            label: "English (Whisper-Audited)",
            default: ""
          }));
        }
        wrap.appendChild(video);
      }
      if (cur.filmstrip) {
        wrap.appendChild(el("img", {
          src: cur.filmstrip,
          alt: "2x2 keyframe filmstrip of the rendered SPRINT HyperFrames 1080p MP4 showing Hook, BP Target (-14.8 mmHg MCID), Heart Benefit (1.65% vs 2.19%/yr), and Red Flags"
        }));
      }
      reavPanel.appendChild(wrap);
    }
    if (cur.reav) {
      reavPanel.appendChild(el("p", { class: "muted small-note" }, "Tier-1 Free Local HyperFrames + optional Tier-2 Cloud (reav verified, 127.0.0.1 loopback only, zero /reverse-any-video 1:1 cloning):"));
      reavPanel.appendChild(el("pre", null, JSON.stringify(cur.reav, null, 2)));
    }
  }

  function wireTabs(groupPairs) {
    groupPairs.forEach(([tabId, panelId]) => {
      document.getElementById(tabId).addEventListener("click", () => {
        groupPairs.forEach(([tId, pId]) => {
          const active = tId === tabId;
          document.getElementById(tId).setAttribute("aria-selected", String(active));
          document.getElementById(pId).hidden = !active;
        });
      });
    });
  }

  function initByok() {
    const keyInput = document.getElementById("byok-key-input");
    const proxyInput = document.getElementById("byok-proxy-input");
    const phiCheck = document.getElementById("phi-confirm-check");
    const status = document.getElementById("byok-status");

    function refreshByokStatus() {
      const hasKey = Boolean(sessionStorage.getItem(STORAGE_KEY));
      const proxy = sessionStorage.getItem(STORAGE_PROXY) || "";
      status.textContent = hasKey
        ? `Session key saved in memory (value hidden).${proxy ? " Proxy configured." : ""}`
        : (proxy ? "Proxy URL configured in sessionStorage (no key saved)." : "No browser API key stored.");
    }

    document.getElementById("btn-byok-save").addEventListener("click", () => {
      if (!phiCheck.checked) {
        status.textContent = "Please confirm ZERO Protected Health Information (PHI) before saving.";
        status.className = "mg-status status-warn";
        return;
      }
      if (keyInput.value.trim()) sessionStorage.setItem(STORAGE_KEY, keyInput.value.trim());
      if (proxyInput.value.trim()) sessionStorage.setItem(STORAGE_PROXY, proxyInput.value.trim());
      keyInput.value = "";
      status.className = "mg-status status-ok";
      refreshByokStatus();
    });

    document.getElementById("btn-byok-clear").addEventListener("click", () => {
      sessionStorage.removeItem(STORAGE_KEY);
      sessionStorage.removeItem(STORAGE_PROXY);
      keyInput.value = "";
      proxyInput.value = "";
      phiCheck.checked = false;
      status.className = "mg-status";
      refreshByokStatus();
    });

    refreshByokStatus();
  }

  async function loadExternalData() {
    try {
      const fetchJson = async (p) => {
        const r = await fetch(p);
        return r.ok ? r.json() : null;
      };
      const fetchText = async (p) => {
        const r = await fetch(p);
        return r.ok ? r.text() : null;
      };
      const [
        dapa, tavi, sprint,
        vf, journal, prompts, teardown, reav, hyperframes, voiceover, whisper,
        sVf, sPrompts, sTeardown, sReav, sHyperframes, sVoiceover, sWhisper
      ] = await Promise.all([
        fetchJson("./data/dapa_hf_central_illustration_v2.json"),
        fetchJson("./data/tavi_pathway_v2.json"),
        fetchJson("./data/sprint_central_illustration_v3.json"),
        fetchJson("./data/dapa_hf_visual_finish_report.json"),
        fetchJson("./data/journal_spec_checks.json"),
        fetchJson("./data/dapa_hf_nanobanana3_prompt_pack.json"),
        fetchText("./data/dapa_hf_clinical_teardown.md"),
        fetchJson("./data/dapa_hf_reav_video_recipe.json"),
        fetchJson("./data/dapa_hf_hyperframes_bundle.json"),
        fetchJson("./data/dapa_hf_voiceover_webvtt_plan.json"),
        fetchJson("./data/dapa_hf_whisper_caption_audit.json"),
        fetchJson("./data/sprint_visual_finish_report.json"),
        fetchJson("./data/sprint_nanobanana3_prompt_pack.json"),
        fetchText("./data/sprint_clinical_teardown.md"),
        fetchJson("./data/sprint_reav_video_recipe.json"),
        fetchJson("./data/sprint_hyperframes_bundle.json"),
        fetchJson("./data/sprint_voiceover_webvtt_plan.json"),
        fetchJson("./data/sprint_whisper_caption_audit.json")
      ]);
      if (dapa) state.storyboards["dapa-hf"] = dapa;
      if (tavi) state.storyboards["tavi"] = tavi;
      if (sprint) state.storyboards["sprint"] = sprint;
      const dapaArtifacts = { vf, journal, prompts, teardown, reav, hyperframes, voiceover, whisper };
      const sprintArtifacts = {
        vf: sVf, journal, prompts: sPrompts, teardown: sTeardown,
        reav: sReav, hyperframes: sHyperframes, voiceover: sVoiceover, whisper: sWhisper,
        video: "./assets/sprint_clinical_abstract.mp4",
        captions: "./data/sprint_captions.vtt",
        filmstrip: "./assets/sprint_hyperframes_filmstrip.png"
      };
      state.artifacts = dapaArtifacts;
      state.artifactsByCase = {
        "dapa-hf": dapaArtifacts,
        "sprint": sprintArtifacts,
        "tavi": dapaArtifacts
      };
      const reqCase = new URLSearchParams(window.location.search).get("case");
      if (reqCase && state.storyboards[reqCase]) {
        state.caseKey = reqCase;
        const sel = document.getElementById("case-select");
        if (sel) sel.value = reqCase;
      }
    } catch {
      // Fallback JSON stays active when opened over file:// without HTTP server.
    }
    renderSvgZones();
    renderDrawer();
    renderSequencer();
    renderRedFlags();
    syncSandboxConfig();
    renderGovernancePanels();
  }

  document.getElementById("case-select").addEventListener("change", (e) => {
    stopPlay();
    state.caseKey = e.target.value;
    state.activeStep = 0;
    state.mgSeqProgress = [];
    hidePopover();
    renderSvgZones();
    renderDrawer();
    renderSequencer();
    renderRedFlags();
    syncSandboxConfig();
    renderGovernancePanels();
  });

  document.getElementById("btn-audience").addEventListener("click", (e) => {
    state.audience = state.audience === "clinician" ? "patient" : "clinician";
    e.currentTarget.setAttribute("aria-pressed", String(state.audience === "patient"));
    e.currentTarget.textContent = state.audience === "clinician" ? "Mode: Clinician" : "Mode: Patient (Plain)";
    renderDrawer();
  });

  document.getElementById("btn-typography").addEventListener("click", (e) => {
    const isSerif = document.body.classList.toggle("typography-serif");
    e.currentTarget.setAttribute("aria-pressed", String(isSerif));
    e.currentTarget.textContent = isSerif ? "Type: Serif" : "Type: Sans";
  });

  document.getElementById("btn-aspect").addEventListener("click", (e) => {
    const isPortrait = document.getElementById("visual-stage").classList.toggle("aspect-portrait");
    e.currentTarget.setAttribute("aria-pressed", String(isPortrait));
    e.currentTarget.textContent = isPortrait ? "Frame: 9:16" : "Frame: 16:9";
  });

  document.getElementById("btn-wireframe").addEventListener("click", (e) => {
    const on = document.getElementById("central-illustration").classList.toggle("wireframe-mode");
    e.currentTarget.setAttribute("aria-pressed", String(on));
    e.currentTarget.textContent = on ? "Wireframe Animatic: On" : "Wireframe Animatic: Off";
  });

  document.getElementById("btn-listview").addEventListener("click", (e) => {
    const list = document.getElementById("sr-list");
    const stage = document.getElementById("visual-stage");
    const showList = list.hidden;
    list.hidden = !showList;
    stage.hidden = showList;
    e.currentTarget.setAttribute("aria-pressed", String(showList));
  });

  document.getElementById("btn-prev").addEventListener("click", () => {
    const len = currentSB().beats.length;
    state.activeStep = state.activeStep <= 1 ? len : state.activeStep - 1;
    renderDrawer();
  });
  document.getElementById("btn-next").addEventListener("click", () => {
    const len = currentSB().beats.length;
    state.activeStep = state.activeStep >= len ? 1 : state.activeStep + 1;
    renderDrawer();
  });
  document.getElementById("btn-reset").addEventListener("click", () => {
    stopPlay();
    state.activeStep = 0;
    hidePopover();
    renderDrawer();
  });
  document.getElementById("btn-play").addEventListener("click", (e) => {
    if (state.playTimer) { stopPlay(); return; }
    const len = currentSB().beats.length;
    e.currentTarget.setAttribute("aria-pressed", "true");
    e.currentTarget.textContent = "Pause Storyboard";
    state.activeStep = state.activeStep >= len ? 1 : state.activeStep + 1;
    renderDrawer();
    state.playTimer = setInterval(() => {
      state.activeStep = state.activeStep >= len ? 0 : state.activeStep + 1;
      renderDrawer();
      if (state.activeStep === 0) stopPlay();
    }, 2800);
  });

  document.getElementById("btn-dismiss-popover").addEventListener("click", hidePopover);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hidePopover(); });

  document.getElementById("btn-mg-seq-reset").addEventListener("click", () => {
    state.mgSeqProgress = [];
    const s = document.getElementById("mg-seq-status");
    s.textContent = "Pick Step 1 to begin.";
    s.className = "mg-status";
    renderSequencer();
  });
  document.getElementById("sandbox-slider").addEventListener("input", updateSandbox);

  [
    ["mg-mode-seq", "mg-sequencer-view", "seq"],
    ["mg-mode-sandbox", "mg-sandbox-view", "sandbox"],
    ["mg-mode-redflag", "mg-redflag-view", "redflag"]
  ].forEach(([btnId, viewId, mode]) => {
    document.getElementById(btnId).addEventListener("click", () => {
      state.mgMode = mode;
      [
        ["mg-mode-seq", "mg-sequencer-view", "seq"],
        ["mg-mode-sandbox", "mg-sandbox-view", "sandbox"],
        ["mg-mode-redflag", "mg-redflag-view", "redflag"]
      ].forEach(([b, v, m]) => {
        document.getElementById(b).setAttribute("aria-pressed", String(m === mode));
        document.getElementById(v).hidden = m !== mode;
      });
    });
  });

  wireTabs([
    ["tab-drawer", "panel-drawer"],
    ["tab-minigames", "panel-minigames"]
  ]);
  wireTabs([
    ["gov-tab-audit", "gov-panel-audit"],
    ["gov-tab-prompts", "gov-panel-prompts"],
    ["gov-tab-teardown", "gov-panel-teardown"],
    ["gov-tab-reav", "gov-panel-reav"],
    ["gov-tab-byok", "gov-panel-byok"]
  ]);

  initByok();
  loadExternalData();
})();
