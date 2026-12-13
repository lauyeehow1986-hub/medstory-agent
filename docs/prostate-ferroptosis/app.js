(function () {
  "use strict";

  const payloadEl = document.getElementById("medstory-data");
  if (!payloadEl) return;
  const payload = JSON.parse(payloadEl.textContent);

  const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const horizons = payload.clinical_ir.primary_outcome.time_horizons || [];

  const state = {
    locale: payload.default_locale,
    track: "plain",
    unitSystem: "si",
    activeStepIndex: 0,
    activeHorizonIdx: -1, // -1 = study observed follow-up; >=0 = selected horizon button
    baselineRiskPct: Math.max(
      2,
      Math.min(50, Math.round(payload.clinical_ir.primary_outcome.control_risk_pct))
    ),
    reducedMotionOverride: null,
    speaking: false,
    focusedCellIndex: 0,
    scroller: null,
  };

  const els = {
    localeSelect: document.getElementById("locale-select"),
    unitSelect: document.getElementById("unit-select"),
    easyReadBtn: document.getElementById("toggle-easy-read"),
    dyslexiaBtn: document.getElementById("toggle-dyslexia"),
    motionBtn: document.getElementById("toggle-motion"),
    fontSelect: document.getElementById("font-select"),
    themeSelect: document.getElementById("theme-select"),
    readAloudBtn: document.getElementById("btn-read-aloud"),
    rateSelect: document.getElementById("rate-select"),
    sonifyBtn: document.getElementById("btn-sonify-risk"),
    printBtn: document.getElementById("btn-print-checklist"),
    audio: document.getElementById("medstory-audio"),
    vttTrackEl: document.getElementById("medstory-vtt-track"),
    captionStrip: document.getElementById("live-caption-strip"),
    title: document.getElementById("story-title"),
    unitBadges: document.getElementById("unit-badges"),
    takeaways: document.getElementById("key-takeaways"),
    acts: document.getElementById("acts-container"),
    horizonBar: document.getElementById("horizon-bar"),
    horizonNote: document.getElementById("horizon-extrapolation-note"),
    multiOutcomeGrid: document.getElementById("multi-outcome-grid"),
    stageKicker: document.getElementById("stage-step-kicker"),
    stageTitle: document.getElementById("stage-title"),
    stageContext: document.getElementById("stage-context-panel"),
    stageLongDesc: document.getElementById("stage-long-desc"),
    baselineSlider: document.getElementById("baseline-slider"),
    baselineOutput: document.getElementById("baseline-output"),
    d3Svg: document.getElementById("d3-icon-array"),
    liveCell: document.getElementById("icon-array-live-cell"),
    iconLegend: document.getElementById("icon-array-summary"),
    tableBody: document.getElementById("icon-array-table-body"),
    doctorQs: document.getElementById("doctor-questions"),
    glossary: document.getElementById("glossary-list"),
  };

  function isReducedMotion() {
    if (state.reducedMotionOverride !== null) return state.reducedMotionOverride;
    return motionQuery.matches;
  }

  function applyMotionSetting() {
    const reduced = isReducedMotion();
    document.documentElement.setAttribute("data-reduced-motion", reduced ? "true" : "false");
    els.motionBtn.setAttribute("aria-pressed", String(reduced));
    initOrTeardownScrollama();
  }

  function currentBundle() {
    return payload.bundles[state.locale] || payload.bundles[payload.default_locale];
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getPictogramSvg(id) {
    const catalog = payload.pictograms || {};
    const key = (id || "general_instruction").toLowerCase();
    const entry = catalog[key] || catalog.general_instruction;
    return entry ? entry.svg : `<span class="pictogram-badge">${escapeHtml(key.replace(/_/g, " "))}</span>`;
  }

  /* ========================================================================
     1. D3.js 100-Person Icon Array + Time-Horizon Scrubber + Sonification
     ======================================================================== */
  const CATEGORY_META = {
    still_occurs: {
      label: "Event still occurs",
      shapeName: "Square",
      colorVar: "var(--ms-still-occurs)",
      d3Symbol: () => window.d3.symbolSquare,
    },
    prevented: {
      label: "Event prevented by acting",
      shapeName: "Diamond",
      colorVar: "var(--ms-prevented)",
      d3Symbol: () => window.d3.symbolDiamond,
    },
    adverse: {
      label: "Extra side effect reported",
      shapeName: "Triangle",
      colorVar: "var(--ms-adverse)",
      d3Symbol: () => window.d3.symbolTriangle,
    },
    no_event: {
      label: "No event either way",
      shapeName: "Circle",
      colorVar: "var(--ms-no-event)",
      d3Symbol: () => window.d3.symbolCircle,
    },
  };

  function computeIconCells(ctrlPer100) {
    const po = payload.clinical_ir.primary_outcome;
    const rrr = po.relative_risk_reduction_pct || 0;
    const adversePer100 = (po.icon_array_100 && po.icon_array_100.adverse_events_per_denom) || 0;

    let txPer100;
    if (state.activeHorizonIdx >= 0 && horizons[state.activeHorizonIdx]) {
      const hz = horizons[state.activeHorizonIdx];
      // Use exact projected treatment count if slider matches horizon baseline
      if (ctrlPer100 === hz.control_per_100) {
        txPer100 = hz.treatment_per_100;
      } else {
        txPer100 = Math.max(0, Math.min(100, Math.round(ctrlPer100 * (1 - rrr / 100))));
      }
    } else {
      txPer100 = Math.max(0, Math.min(100, Math.round(ctrlPer100 * (1 - rrr / 100))));
    }

    const prevented = Math.max(0, ctrlPer100 - txPer100);
    const adverse = Math.min(adversePer100, Math.max(0, 100 - txPer100 - prevented));
    const noEvent = Math.max(0, 100 - txPer100 - prevented - adverse);

    const cells = [];
    for (let i = 0; i < 100; i++) {
      let category = "no_event";
      if (i < txPer100) category = "still_occurs";
      else if (i < txPer100 + prevented) category = "prevented";
      else if (i < txPer100 + prevented + adverse) category = "adverse";

      cells.push({
        id: i,
        personNumber: i + 1,
        row: Math.floor(i / 10),
        col: i % 10,
        category,
      });
    }
    return { cells, counts: { still_occurs: txPer100, prevented, adverse, no_event: noEvent } };
  }

  function renderTimeHorizonScrubber() {
    if (!els.horizonBar || !horizons.length) return;
    els.horizonBar.hidden = false;
    const observedLabel = `Study (${payload.clinical_ir.followup_window})`;

    const btns = [
      `<button type="button" class="horizon-btn" data-hidx="-1" aria-pressed="${state.activeHorizonIdx === -1}">${escapeHtml(observedLabel)}</button>`,
      ...horizons.map(
        (h, idx) =>
          `<button type="button" class="horizon-btn" data-hidx="${idx}" aria-pressed="${state.activeHorizonIdx === idx}">${escapeHtml(h.label)}</button>`
      ),
    ];
    els.horizonBar.innerHTML = `<span><strong>Time Horizon:</strong></span>` + btns.join("");

    els.horizonBar.querySelectorAll(".horizon-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.hidx);
        state.activeHorizonIdx = idx;
        if (idx === -1) {
          state.baselineRiskPct = Math.max(2, Math.min(50, Math.round(payload.clinical_ir.primary_outcome.control_risk_pct)));
          els.horizonNote.hidden = true;
          els.horizonNote.textContent = "";
        } else {
          const hz = horizons[idx];
          state.baselineRiskPct = Math.max(2, Math.min(80, hz.control_per_100));
          els.baselineSlider.max = String(Math.max(50, state.baselineRiskPct));
          els.horizonNote.hidden = false;
          els.horizonNote.textContent = hz.is_extrapolated
            ? `${hz.label} projection assumes the study's steady event rate continues beyond ${payload.clinical_ir.followup_window} (extrapolated estimate).`
            : `${hz.label} estimate falls within the study's observed ${payload.clinical_ir.followup_window} window.`;
        }
        els.baselineSlider.value = String(state.baselineRiskPct);
        els.baselineOutput.textContent = String(state.baselineRiskPct);
        renderTimeHorizonScrubber();
        renderIconArrayD3(state.baselineRiskPct);
      });
    });
  }


  function renderContinuousMcidGauges() {
    const mount = document.getElementById("continuous-mcid-mount");
    const list = payload.clinical_ir.continuous_outcomes || [];
    if (!mount || !list.length) return;

    mount.innerHTML = list
      .map((m) => {
        const span = Math.max(0.0001, m.scale_max - m.scale_min);
        const toX = (v) => Math.max(40, Math.min(520, 40 + ((v - m.scale_min) / span) * 480));
        const xBase = toX(m.baseline_value);
        const xCtrl = toX(m.control_end_value);
        const xTx = toX(m.treatment_end_value);
        const badge = m.exceeds_mcid
          ? `<span class="mcid-badge-yes">Exceeds MCID (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`
          : `<span class="mcid-badge-no">Below MCID (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`;

        const svg = `
          <svg class="mcid-gauge-svg" viewBox="0 0 560 118" role="img" aria-label="${escapeHtml(m.metric_name)}: baseline ${m.baseline_value}, standard care ${m.control_end_value}, treatment ${m.treatment_end_value} ${escapeHtml(m.unit)}." xmlns="http://www.w3.org/2000/svg">
            <title>${escapeHtml(m.metric_name)} Before vs After Gauge</title>
            <line x1="40" y1="58" x2="520" y2="58" stroke="var(--ms-border)" stroke-width="6" stroke-linecap="round"/>
            <line x1="${Math.min(xCtrl, xTx)}" y1="58" x2="${Math.max(xCtrl, xTx)}" y2="58" stroke="var(--ms-prevented)" stroke-width="8"/>
            <circle cx="${xBase}" cy="58" r="7" fill="var(--ms-muted)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xBase}" y="30" text-anchor="middle" fill="var(--ms-fg)" font-size="12" font-weight="700">Start: ${m.baseline_value}</text>
            <rect x="${xCtrl - 7}" y="51" width="14" height="14" fill="var(--ms-still-occurs)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xCtrl}" y="94" text-anchor="middle" fill="var(--ms-fg)" font-size="12" font-weight="700">Standard: ${m.control_end_value}</text>
            <polygon points="${xTx},46 ${xTx + 10},58 ${xTx},70 ${xTx - 10},58" fill="var(--ms-prevented)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xTx}" y="110" text-anchor="middle" fill="var(--ms-prevented)" font-size="12" font-weight="700">Treatment: ${m.treatment_end_value} ${escapeHtml(m.unit)}</text>
          </svg>
        `;

        return `
          <article class="mcid-card">
            <h3>${escapeHtml(m.metric_name)} ${badge}</h3>
            ${m.secondary_unit_note ? `<p class="help-text">${escapeHtml(m.secondary_unit_note)}</p>` : ""}
            ${svg}
            <p>${escapeHtml(m.plain_interpretation)}</p>
            ${m.mcid_source_note ? `<p class="help-text">MCID reference: ${escapeHtml(m.mcid_source_note)}</p>` : ""}
          </article>
        `;
      })
      .join("");
  }

  function renderMultiOutcomeGrid() {
    const outcomes = payload.clinical_ir.secondary_outcomes || [];
    if (!els.multiOutcomeGrid || !outcomes.length) return;
    els.multiOutcomeGrid.innerHTML = outcomes
      .map((o) => {
        const txClass = o.domain === "side_effect" ? "mini-bar-fill-harm" : "mini-bar-fill-tx";
        return `
          <article class="mini-outcome-card">
            <h3>${escapeHtml(o.label)}</h3>
            <p class="help-text">${escapeHtml(o.time_frame)} | ${escapeHtml(o.domain.replace(/_/g, " "))}</p>
            <div class="mini-bar-pair" role="img" aria-label="${escapeHtml(o.label)}: ${o.control_per_100} in 100 without treatment versus ${o.treatment_per_100} in 100 with treatment.">
              <div class="mini-bar-row">
                <span>Standard</span>
                <div class="mini-bar-track"><div class="mini-bar-fill-ctrl" style="inline-size:${o.control_per_100}%"></div></div>
                <strong>${o.control_per_100} / 100</strong>
              </div>
              <div class="mini-bar-row">
                <span>With Pill</span>
                <div class="mini-bar-track"><div class="${txClass}" style="inline-size:${o.treatment_per_100}%"></div></div>
                <strong>${o.treatment_per_100} / 100</strong>
              </div>
            </div>
            <p>${escapeHtml(o.plain_summary)}</p>
          </article>
        `;
      })
      .join("");
  }

  function sonifyRiskDifference() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const { counts } = computeIconCells(state.baselineRiskPct);
    const waitRisk = state.baselineRiskPct;
    const actRisk = counts.still_occurs;

    const ctx = new AudioCtx();
    const now = ctx.currentTime;

    function playTone(freq, startOffset, duration) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + startOffset);
      gain.gain.setValueAtTime(0.001, now + startOffset);
      gain.gain.exponentialRampToValueAtTime(0.18, now + startOffset + 0.04);
      gain.gain.exponentialRampToValueAtTime(0.001, now + startOffset + duration);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + startOffset);
      osc.stop(now + startOffset + duration + 0.02);
    }

    playTone(260 + waitRisk * 8, 0.05, 0.45);
    playTone(260 + actRisk * 8, 0.65, 0.45);
    els.liveCell.textContent =
      `Audio comparison played: waiting risk (${waitRisk} in 100) then acting risk (${actRisk} in 100, ${counts.prevented} prevented).`;
  }

  function renderIconArrayD3(ctrlPer100) {
    const { cells, counts } = computeIconCells(ctrlPer100);
    const cellSize = 30;
    const pad = 16;
    const size = cellSize * 10 + pad * 2;
    const durationMs = isReducedMotion() ? 0 : 450;

    if (window.d3) {
      const svg = window.d3.select(els.d3Svg).attr("viewBox", `0 0 ${size} ${size}`);
      const symbolGen = window.d3.symbol().size(230);

      svg
        .selectAll("path.icon-person")
        .data(cells, (d) => d.id)
        .join(
          (enter) =>
            enter
              .append("path")
              .attr("class", "icon-person")
              .attr("transform", (d) => `translate(${pad + d.col * cellSize + cellSize / 2}, ${pad + d.row * cellSize + cellSize / 2})`)
              .attr("stroke", "var(--ms-stroke-strong)")
              .attr("stroke-width", 1.5)
              .attr("d", (d) => symbolGen.type(CATEGORY_META[d.category].d3Symbol())())
              .attr("fill", (d) => CATEGORY_META[d.category].colorVar),
          (update) =>
            update.call((sel) =>
              sel
                .transition()
                .duration(durationMs)
                .ease(window.d3.easeCubicInOut)
                .attr("d", (d) => symbolGen.type(CATEGORY_META[d.category].d3Symbol())())
                .attr("fill", (d) => CATEGORY_META[d.category].colorVar)
            )
        )
        .classed("icon-cell-focused", (d) => d.id === state.focusedCellIndex)
        .attr("data-person-id", (d) => d.id);
    } else {
      els.d3Svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
      els.d3Svg.innerHTML = cells
        .map((d) => {
          const cx = pad + d.col * cellSize + cellSize / 2;
          const cy = pad + d.row * cellSize + cellSize / 2;
          const fill = CATEGORY_META[d.category].colorVar;
          const cls = d.id === state.focusedCellIndex ? "icon-person icon-cell-focused" : "icon-person";
          if (d.category === "still_occurs") {
            return `<rect class="${cls}" x="${cx - 8}" y="${cy - 8}" width="16" height="16" fill="${fill}" stroke="var(--ms-stroke-strong)" stroke-width="1.5"/>`;
          }
          if (d.category === "prevented") {
            return `<polygon class="${cls}" points="${cx},${cy - 9} ${cx + 9},${cy} ${cx},${cy + 9} ${cx - 9},${cy}" fill="${fill}" stroke="var(--ms-stroke-strong)" stroke-width="1.5"/>`;
          }
          if (d.category === "adverse") {
            return `<polygon class="${cls}" points="${cx},${cy - 9} ${cx + 9},${cy + 8} ${cx - 9},${cy + 8}" fill="${fill}" stroke="var(--ms-stroke-strong)" stroke-width="1.5"/>`;
          }
          return `<circle class="${cls}" cx="${cx}" cy="${cy}" r="7.5" fill="${fill}" stroke="var(--ms-stroke-strong)" stroke-width="1.5"/>`;
        })
        .join("");
    }

    const order = ["still_occurs", "prevented", "adverse", "no_event"];
    els.iconLegend.innerHTML = order
      .filter((k) => k !== "adverse" || counts[k] > 0)
      .map((k) => {
        const m = CATEGORY_META[k];
        return `<span class="legend-item"><strong>${m.shapeName}:</strong> ${m.label} (${counts[k]} in 100)</span>`;
      })
      .join("");

    els.tableBody.innerHTML = order
      .map((k) => {
        const m = CATEGORY_META[k];
        return `<tr><td>${m.label}</td><td>${m.shapeName}</td><td>${counts[k]} / 100</td></tr>`;
      })
      .join("");

    announceFocusedCell(cells);
  }

  function announceFocusedCell(cells) {
    const cell = cells[state.focusedCellIndex];
    if (!cell) return;
    const meta = CATEGORY_META[cell.category];
    els.liveCell.textContent = `Person ${cell.personNumber} of 100 (Row ${cell.row + 1}, Column ${cell.col + 1}): ${meta.label} (${meta.shapeName}).`;
  }

  els.d3Svg.addEventListener("keydown", (e) => {
    const isRtl = document.documentElement.dir === "rtl";
    const stepRight = isRtl ? -1 : 1;
    let next = state.focusedCellIndex;

    if (e.key === "ArrowRight") next += stepRight;
    else if (e.key === "ArrowLeft") next -= stepRight;
    else if (e.key === "ArrowDown") next += 10;
    else if (e.key === "ArrowUp") next -= 10;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = 99;
    else return;

    e.preventDefault();
    state.focusedCellIndex = Math.max(0, Math.min(99, next));
    renderIconArrayD3(state.baselineRiskPct);
  });

  /* ========================================================================
     2. Scrollama Scrollytelling Controller (Reduced-Motion Aware)
     ======================================================================== */
  function activateStep(index) {
    const sb = currentBundle().storyboard;
    const safeIdx = Math.max(0, Math.min(sb.acts.length - 1, index));
    state.activeStepIndex = safeIdx;
    const act = sb.acts[safeIdx];

    document.querySelectorAll(".scrolly-step").forEach((el, idx) => {
      const active = idx === safeIdx;
      el.classList.toggle("is-active", active);
      if (active) el.setAttribute("aria-current", "step");
      else el.removeAttribute("aria-current");
    });

    els.stageKicker.textContent = `Part ${safeIdx + 1} of ${sb.acts.length}`;
    els.stageTitle.textContent = state.track === "plain" ? act.heading_plain : act.heading_easy_read;
    els.stageContext.innerHTML = `<p>${escapeHtml(act.visual_alt_short)}</p>`;
    els.stageLongDesc.textContent = act.visual_long_description;
  }

  function initOrTeardownScrollama() {
    if (state.scroller) {
      try {
        if (typeof state.scroller.destroy === "function") state.scroller.destroy();
        else if (typeof state.scroller.disconnect === "function") state.scroller.disconnect();
      } catch (_) {}
      state.scroller = null;
    }
    const steps = document.querySelectorAll(".scrolly-step");
    if (!steps.length || isReducedMotion()) {
      activateStep(state.activeStepIndex);
      return;
    }
    if (typeof window.scrollama === "function") {
      const scroller = window.scrollama();
      scroller
        .setup({ step: ".scrolly-step", offset: 0.55 })
        .onStepEnter((response) => activateStep(response.index));
      state.scroller = scroller;
    } else if ("IntersectionObserver" in window) {
      // Zero-CDN native IntersectionObserver scrollytelling engine
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting && entry.target.dataset.stepIndex) {
              activateStep(Number(entry.target.dataset.stepIndex));
            }
          });
        },
        { rootMargin: "-35% 0px -45% 0px", threshold: 0.05 }
      );
      steps.forEach((el) => io.observe(el));
      state.scroller = io;
    }
  }

  /* ========================================================================
     3. WebVTT `cuechange` Read-Aloud Highlighter + Web Speech API Fallback
     ======================================================================== */
  function clearHighlights() {
    document.querySelectorAll(".cue-active").forEach((el) => el.classList.remove("cue-active"));
  }

  function highlightCueById(cueId, captionText) {
    clearHighlights();
    const target = document.querySelector(`[data-cue-id="${CSS.escape(cueId)}"]`);
    if (target) {
      target.classList.add("cue-active");
      if (!isReducedMotion()) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      const stepEl = target.closest(".scrolly-step");
      if (stepEl && stepEl.dataset.stepIndex) {
        activateStep(Number(stepEl.dataset.stepIndex));
      }
    }
    if (captionText) {
      els.captionStrip.hidden = false;
      els.captionStrip.textContent = captionText;
    }
  }

  function stopReadAloud() {
    state.speaking = false;
    els.readAloudBtn.setAttribute("aria-pressed", "false");
    els.audio.pause();
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    clearHighlights();
    els.captionStrip.hidden = true;
    els.captionStrip.textContent = "";
  }

  function bindWebVttCueChange() {
    const tracks = els.audio.textTracks;
    if (!tracks || tracks.length === 0) return null;
    const textTrack = tracks[0];
    textTrack.mode = "hidden";
    textTrack.oncuechange = () => {
      if (!state.speaking) return;
      const active = textTrack.activeCues;
      if (!active || active.length === 0) return;
      const cue = active[0];
      highlightCueById(cue.id, cue.text);
    };
    return textTrack;
  }

  function startWebSpeechFallback() {
    if (!("speechSynthesis" in window)) {
      els.captionStrip.hidden = false;
      els.captionStrip.textContent = "Audio narration is not supported in this browser.";
      stopReadAloud();
      return;
    }
    const cueEls = Array.from(document.querySelectorAll(`[data-cue-id^="${state.track}-"]`));
    if (!cueEls.length) return;

    const rate = Number(els.rateSelect.value) || 1.0;
    let idx = 0;

    function speakNext() {
      if (!state.speaking || idx >= cueEls.length) {
        stopReadAloud();
        return;
      }
      const el = cueEls[idx];
      const cueId = el.getAttribute("data-cue-id");
      highlightCueById(cueId, el.textContent.trim());

      const utter = new SpeechSynthesisUtterance(el.textContent.trim());
      utter.lang = state.locale;
      utter.rate = rate;
      utter.onend = () => {
        idx += 1;
        speakNext();
      };
      utter.onerror = () => stopReadAloud();
      window.speechSynthesis.speak(utter);
    }
    speakNext();
  }

  async function startReadAloud() {
    stopReadAloud();
    state.speaking = true;
    els.readAloudBtn.setAttribute("aria-pressed", "true");

    const manifests = payload.audio_manifests || {};
    const trackMeta =
      manifests[state.locale] &&
      manifests[state.locale].tracks &&
      manifests[state.locale].tracks[state.track];

    if (trackMeta && trackMeta.audio_file && trackMeta.vtt_file) {
      els.audio.src = trackMeta.audio_file;
      els.vttTrackEl.src = trackMeta.vtt_file;
      els.vttTrackEl.srclang = state.locale;
      els.audio.playbackRate = Number(els.rateSelect.value) || 1.0;
      bindWebVttCueChange();
      els.audio.onended = () => stopReadAloud();
      try {
        await els.audio.play();
        return;
      } catch (_) {}
    }
    startWebSpeechFallback();
  }

  /* ========================================================================
     4. Dual-Track (Plain / Easy Read with USP SVG Pictograms) & Multilingual RTL
     ======================================================================== */
  function renderUnitBadges() {
    const ms = payload.clinical_ir.primary_outcome.measurements_converted || [];
    els.unitBadges.hidden = ms.length === 0;
    els.unitBadges.innerHTML = ms
      .map((m) => {
        const display = state.unitSystem === "si" ? m.display_si_first : m.display_us_first;
        return `<span class="unit-pill">${escapeHtml(m.label)}: ${escapeHtml(display)}</span>`;
      })
      .join("");
  }

  function renderStory() {
    const bundle = currentBundle();
    const sb = bundle.storyboard;

    document.documentElement.lang = sb.locale;
    document.documentElement.dir = bundle.direction;

    els.title.textContent = state.track === "plain" ? sb.title_plain : sb.title_easy_read;
    els.title.setAttribute("data-cue-id", `${state.track}-title`);

    renderUnitBadges();

    els.takeaways.innerHTML =
      "<h2>Key Takeaways</h2><ul>" +
      sb.key_takeaways.map((k) => `<li>${escapeHtml(k)}</li>`).join("") +
      "</ul>";

    els.acts.innerHTML = sb.acts
      .map((act, idx) => {
        const heading = state.track === "plain" ? act.heading_plain : act.heading_easy_read;
        const bodyHtml =
          state.track === "plain"
            ? act.plain_paragraphs
                .map((p, pIdx) => `<p class="prose-measure" data-cue-id="plain-act${idx}-p${pIdx}">${escapeHtml(p)}</p>`)
                .join("")
            : act.easy_read_bullets
                .map(
                  (b, bIdx) => `
                  <div class="easy-read-row">
                    <div class="pictogram-svg-slot">${getPictogramSvg(act.usp_pictogram_id)}</div>
                    <p class="prose-measure" data-cue-id="easy_read-act${idx}-p${bIdx}">${escapeHtml(b)}</p>
                  </div>`
                )
                .join("");

        let tbHtml = "";
        if (act.teach_back) {
          const tb = act.teach_back;
          tbHtml = `
            <div class="teach-back-box" data-act="${idx}">
              <p><strong>Quick Check (Teach-Back):</strong> ${escapeHtml(tb.prompt)}</p>
              ${tb.options
                .map(
                  (opt, oIdx) =>
                    `<button type="button" class="teach-back-btn" aria-pressed="false" data-correct="${oIdx === tb.correct_index}" data-msg="${escapeHtml(tb.reinforcement_text)}">${escapeHtml(opt)}</button>`
                )
                .join("")}
              <p class="teach-back-feedback" aria-live="polite"></p>
            </div>
          `;
        }

        return `
          <article class="act-card scrolly-step" data-step-index="${idx}" aria-labelledby="act-h-${idx}">
            <h2 id="act-h-${idx}" data-cue-id="${state.track}-act${idx}-h">${escapeHtml(heading)}</h2>
            ${bodyHtml}
            ${tbHtml}
          </article>
        `;
      })
      .join("");

    document.querySelectorAll(".teach-back-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const box = btn.closest(".teach-back-box");
        box.querySelectorAll(".teach-back-btn").forEach((b) => b.setAttribute("aria-pressed", "false"));
        btn.setAttribute("aria-pressed", "true");
        const fb = box.querySelector(".teach-back-feedback");
        const ok = btn.dataset.correct === "true";
        fb.textContent = ok
          ? "Spot on! " + btn.dataset.msg
          : "Good try — let us double-check: " + btn.dataset.msg;
      });
    });

    els.doctorQs.innerHTML = sb.doctor_questions.map((q) => `<li>${escapeHtml(q)}</li>`).join("");
    els.glossary.innerHTML = Object.entries(sb.glossary)
      .map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`)
      .join("");

    els.baselineSlider.value = String(state.baselineRiskPct);
    els.baselineOutput.textContent = String(state.baselineRiskPct);
    renderTimeHorizonScrubber();
    renderMultiOutcomeGrid();
    renderContinuousMcidGauges();
    renderIconArrayD3(state.baselineRiskPct);
    activateStep(state.activeStepIndex);
    initOrTeardownScrollama();
  }

  /* ========================================================================
     5. Toolbar & OS Event Listeners
     ======================================================================== */
  els.localeSelect.addEventListener("change", (e) => {
    stopReadAloud();
    state.locale = e.target.value;
    const b = currentBundle();
    state.unitSystem = b.preferred_unit_system;
    els.unitSelect.value = state.unitSystem;
    renderStory();
  });

  els.unitSelect.addEventListener("change", (e) => {
    state.unitSystem = e.target.value;
    renderUnitBadges();
  });

  els.easyReadBtn.addEventListener("click", () => {
    stopReadAloud();
    state.track = state.track === "plain" ? "easy_read" : "plain";
    els.easyReadBtn.setAttribute("aria-pressed", String(state.track === "easy_read"));
    renderStory();
  });

  els.dyslexiaBtn.addEventListener("click", () => {
    const wide = document.documentElement.getAttribute("data-dyslexia-spacing") === "wide";
    document.documentElement.setAttribute("data-dyslexia-spacing", wide ? "normal" : "wide");
    els.dyslexiaBtn.setAttribute("aria-pressed", String(!wide));
    if (state.scroller && typeof state.scroller.resize === 'function') state.scroller.resize();
  });

  els.motionBtn.addEventListener("click", () => {
    state.reducedMotionOverride = !isReducedMotion();
    applyMotionSetting();
  });

  els.fontSelect.addEventListener("change", (e) => {
    document.documentElement.setAttribute("data-font", e.target.value);
    if (state.scroller && typeof state.scroller.resize === 'function') state.scroller.resize();
  });

  els.themeSelect.addEventListener("change", (e) => {
    document.documentElement.setAttribute("data-theme", e.target.value);
  });

  els.readAloudBtn.addEventListener("click", () => {
    if (state.speaking) stopReadAloud();
    else startReadAloud();
  });

  els.rateSelect.addEventListener("change", (e) => {
    const rate = Number(e.target.value) || 1.0;
    els.audio.playbackRate = rate;
    if (state.speaking && els.audio.paused) {
      startReadAloud();
    }
  });

  els.sonifyBtn.addEventListener("click", () => sonifyRiskDifference());

  if (els.printBtn) {
    els.printBtn.addEventListener("click", () => window.print());
  }

  els.baselineSlider.addEventListener("input", (e) => {
    state.baselineRiskPct = Number(e.target.value);
    els.baselineOutput.textContent = String(state.baselineRiskPct);
    renderIconArrayD3(state.baselineRiskPct);
  });

  motionQuery.addEventListener("change", () => {
    if (state.reducedMotionOverride === null) applyMotionSetting();
  });

  window.addEventListener("resize", () => {
    if (state.scroller && typeof state.scroller.resize === 'function') state.scroller.resize();
  });

  applyMotionSetting();
  renderStory();

  // Register Offline PWA Service Worker cleanly when served via HTTP/HTTPS
  if ("serviceWorker" in navigator && /^https?:$/.test(window.location.protocol)) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    });
  }
})();
