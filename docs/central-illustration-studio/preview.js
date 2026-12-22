(function () {
  "use strict";

  const SPRINT_BEATS = [
    {
      title: "1. Target Below 120 mmHg",
      tier: "MEASURED_STAT",
      stat_patient: "121.4 vs 136.2 mmHg at 1 year",
      stat_clinician: "Mean SBP diff -14.8 mmHg (exceeds 5 mmHg MCID)",
      patient: "Doctors tested a goal under 120 mmHg against under 140 mmHg. Average top pressure fell to 121.4 vs 136.2 mmHg.",
      clinician: "Among 9,361 high-risk adults without diabetes (SBP >= 130 mmHg), 1-year mean SBP was 121.4 vs 136.2 mmHg."
    },
    {
      title: "2. Fewer Heart Events & Deaths",
      tier: "MEASURED_STAT",
      stat_patient: "1.65% vs 2.19% each year",
      stat_clinician: "HR 0.75 (95% CI 0.64–0.89, P<0.001)",
      patient: "Over 3.26 years, major heart events fell from 2.19% to 1.65% per year. Deaths from any cause also fell.",
      clinician: "Stopped early at median 3.26 years: CV composite HR 0.75 (P<0.001) and all-cause mortality HR 0.73 (95% CI 0.60–0.90, P=0.003)."
    },
    {
      title: "3. Watch Red Flags & Share Choice",
      tier: "INFERRED_SYNTHESIS",
      stat_patient: "No diabetes patients enrolled",
      stat_clinician: "Higher hypotension/syncope/AKI; falls unchanged",
      patient: "Tell your doctor right away if you feel dizzy or faint. Ask what goal fits your health, especially if you have diabetes.",
      clinician: "Serious hypotension, syncope, electrolyte abnormalities, and AKI were higher (abstract_only; full text needed for exact counts)."
    },
    {
      title: "4. Disclosure & Source",
      tier: "SEEN_FIGURE",
      stat_patient: "NIH-funded · AI Draft",
      stat_clinician: "PMID 26551272 · NCT01206062 · C2PA + SynthID",
      patient: "Publicly funded by NIH. Conceptual visuals contain zero real patient scans. Clinician review is required.",
      clinician: "NEJM 2015; NHLBI-funded (non-industry). Conceptual Okabe-Ito schematics; zero AI-generated primary diagnostic data."
    }
  ];

  const state = {
    idx: 0,
    mode: "patient",
    font: "sans",
    ratio: "9-16",
    audio: "muted",
    reducedMotion: false
  };

  window.__HYPERFRAMES_SEEK__ = function (timeSec) {
    const beatLen = 5.0;
    state.idx = Math.min(SPRINT_BEATS.length - 1, Math.max(0, Math.floor(timeSec / beatLen)));
    render();
  };

  function setPressed(activeId, otherId) {
    document.getElementById(activeId).setAttribute("aria-pressed", "true");
    document.getElementById(otherId).setAttribute("aria-pressed", "false");
  }

  function render() {
    const b = SPRINT_BEATS[state.idx];
    const stage = document.getElementById("stage");
    stage.className = "stage ratio-" + state.ratio;
    document.documentElement.style.setProperty(
      "--active-font",
      state.font === "serif" ? "var(--font-serif)" : "var(--font-sans)"
    );
    document.body.classList.toggle("reduced-motion", state.reducedMotion);
    document.getElementById("tier-pill").textContent = b.tier;
    document.getElementById("audio-pill").textContent =
      state.audio === "muted" ? "MUTED · CAPTIONS ON" : "VO + -18 dB BED";
    document.getElementById("beat-title").textContent = b.title;
    document.getElementById("beat-stat").textContent =
      state.mode === "patient" ? b.stat_patient : b.stat_clinician;
    const copy = state.mode === "patient" ? b.patient : b.clinician;
    document.getElementById("beat-copy").textContent = copy;
    document.getElementById("caption-bar").textContent = copy;

    const dims = state.ratio === "9-16" ? "--resolution portrait" : "--resolution landscape";
    const ratioTag = state.ratio === "9-16" ? "9x16" : "16x9";
    document.getElementById("cmd-box").textContent =
      `npx hyperframes render hyperframes_build/sprint_hf -o sprint_${state.mode}_${ratioTag}.mp4 ${dims} --fps 30`;
  }

  document.getElementById("mode-patient").addEventListener("click", () => {
    state.mode = "patient"; setPressed("mode-patient", "mode-clinician"); render();
  });
  document.getElementById("mode-clinician").addEventListener("click", () => {
    state.mode = "clinician"; setPressed("mode-clinician", "mode-patient"); render();
  });
  document.getElementById("font-sans").addEventListener("click", () => {
    state.font = "sans"; setPressed("font-sans", "font-serif"); render();
  });
  document.getElementById("font-serif").addEventListener("click", () => {
    state.font = "serif"; setPressed("font-serif", "font-sans"); render();
  });
  document.getElementById("ratio-916").addEventListener("click", () => {
    state.ratio = "9-16"; setPressed("ratio-916", "ratio-169"); render();
  });
  document.getElementById("ratio-169").addEventListener("click", () => {
    state.ratio = "16-9"; setPressed("ratio-169", "ratio-916"); render();
  });
  document.getElementById("audio-muted").addEventListener("click", () => {
    state.audio = "muted"; setPressed("audio-muted", "audio-full"); render();
  });
  document.getElementById("audio-full").addEventListener("click", () => {
    state.audio = "full"; setPressed("audio-full", "audio-muted"); render();
  });
  document.getElementById("motion-normal").addEventListener("click", () => {
    state.reducedMotion = false; setPressed("motion-normal", "motion-reduced"); render();
  });
  document.getElementById("motion-reduced").addEventListener("click", () => {
    state.reducedMotion = true; setPressed("motion-reduced", "motion-normal"); render();
  });
  document.getElementById("prev-beat").addEventListener("click", () => {
    state.idx = (state.idx - 1 + SPRINT_BEATS.length) % SPRINT_BEATS.length; render();
  });
  document.getElementById("next-beat").addEventListener("click", () => {
    state.idx = (state.idx + 1) % SPRINT_BEATS.length; render();
  });
  document.getElementById("copy-render-cmd").addEventListener("click", async () => {
    const cmd = document.getElementById("cmd-box").textContent.trim();
    const statusEl = document.getElementById("copy-status");
    try {
      await navigator.clipboard.writeText(cmd);
      statusEl.textContent = "Copied render command to clipboard.";
    } catch {
      statusEl.textContent = "Copy manually from the command box below.";
    }
  });

  render();

  const videoEl = document.getElementById("hf-video");
  const videoStatusEl = document.getElementById("video-status");
  const beatButtons = document.querySelectorAll(".beat-btn");
  if (videoEl && beatButtons.length) {
    beatButtons.forEach((btn) => {
      btn.setAttribute("aria-pressed", "false");
      btn.addEventListener("click", () => {
        beatButtons.forEach((b) => b.setAttribute("aria-pressed", "false"));
        btn.setAttribute("aria-pressed", "true");
        const t = Number(btn.getAttribute("data-seek"));
        videoEl.pause();
        videoEl.currentTime = t;
        if (videoStatusEl) {
          videoStatusEl.textContent = "Frame seek: " + btn.getAttribute("data-label");
        }
      });
    });
  }
})();
