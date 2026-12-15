(function () {
  "use strict";

  const payloadEl = document.getElementById("medstory-data");
  if (!payloadEl) return;
  const payload = JSON.parse(payloadEl.textContent);

  const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const horizons = payload.clinical_ir.primary_outcome.time_horizons || [];
  const urlLocale = new URLSearchParams(window.location.search).get("locale");
  const initialLocale =
    urlLocale && payload.bundles && payload.bundles[urlLocale]
      ? urlLocale
      : payload.default_locale;

  const state = {
    locale: initialLocale,
    track: "plain",
    unitSystem:
      (payload.bundles[initialLocale] && payload.bundles[initialLocale].preferred_unit_system) ||
      "si",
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
    guidedSlideIndex: 0,
    guidedPlaying: false,
    guidedTimer: null,
    guidedCaptionsVisible: true,
  };

  const els = {
    skipLink: document.getElementById("skip-link"),
    toolbar: document.getElementById("a11y-toolbar"),
    lblLocale: document.getElementById("lbl-locale"),
    localeSelect: document.getElementById("locale-select"),
    lblUnits: document.getElementById("lbl-units"),
    unitSelect: document.getElementById("unit-select"),
    unitOptSi: document.getElementById("unit-opt-si"),
    unitOptUs: document.getElementById("unit-opt-us"),
    easyReadBtn: document.getElementById("toggle-easy-read"),
    dyslexiaBtn: document.getElementById("toggle-dyslexia"),
    motionBtn: document.getElementById("toggle-motion"),
    lblFont: document.getElementById("lbl-font"),
    fontSelect: document.getElementById("font-select"),
    fontOptSystem: document.getElementById("font-opt-system"),
    fontOptAtkinson: document.getElementById("font-opt-atkinson"),
    fontOptLexend: document.getElementById("font-opt-lexend"),
    lblTheme: document.getElementById("lbl-theme"),
    themeSelect: document.getElementById("theme-select"),
    themeOptCream: document.getElementById("theme-opt-cream"),
    themeOptBlue: document.getElementById("theme-opt-blue"),
    themeOptHc: document.getElementById("theme-opt-hc"),
    readAloudBtn: document.getElementById("btn-read-aloud"),
    lblSpeed: document.getElementById("lbl-speed"),
    rateSelect: document.getElementById("rate-select"),
    sonifyBtn: document.getElementById("btn-sonify-risk"),
    printBtn: document.getElementById("btn-print-checklist"),
    handoutLink: document.getElementById("handout-link"),
    audioDock: document.getElementById("audio-dock"),
    audio: document.getElementById("medstory-audio"),
    vttTrackEl: document.getElementById("medstory-vtt-track"),
    captionStrip: document.getElementById("live-caption-strip"),
    retractionBanner: document.getElementById("retraction-banner"),
    abstractBanner: document.getElementById("abstract-only-banner"),
    title: document.getElementById("story-title"),
    metaStrip: document.getElementById("meta-strip"),
    lblStudyType: document.getElementById("lbl-study-type"),
    valStudyType: document.getElementById("val-study-type"),
    lblPeopleStudied: document.getElementById("lbl-people-studied"),
    valPeopleStudied: document.getElementById("val-people-studied"),
    lblFollowup: document.getElementById("lbl-followup"),
    valFollowup: document.getElementById("val-followup"),
    lblGrade: document.getElementById("lbl-grade"),
    valGrade: document.getElementById("val-grade"),
    lblReviewStatus: document.getElementById("lbl-review-status"),
    valReviewStatus: document.getElementById("val-review-status"),
    hypeCallout: document.getElementById("hype-callout"),
    lblHypeCheck: document.getElementById("lbl-hype-check"),
    valHypeCheck: document.getElementById("val-hype-check"),
    unitBadges: document.getElementById("unit-badges"),
    takeaways: document.getElementById("key-takeaways"),
    videoHeading: document.getElementById("video-explainer-heading"),
    videoIntro: document.getElementById("video-explainer-intro"),
    videoDrawer: document.getElementById("video-mp4-drawer"),
    videoDrawerSummary: document.getElementById("video-mp4-drawer-summary"),
    videoMp4Wrap: document.getElementById("video-mp4-wrap"),
    videoEl: document.getElementById("medstory-explainer-video"),
    videoVttEl: document.getElementById("medstory-video-vtt"),
    downloadVideoBtn: document.getElementById("btn-download-video"),
    saveOfflineVideoBtn: document.getElementById("btn-save-offline-video"),
    videoOfflineStatus: document.getElementById("video-offline-status"),
    guidedStage: document.getElementById("guided-video-stage"),
    guidedKicker: document.getElementById("guided-slide-kicker"),
    guidedBeatRail: document.getElementById("guided-beat-rail"),
    guidedVisualCanvas: document.getElementById("guided-visual-canvas"),
    guidedTitle: document.getElementById("guided-slide-title"),
    guidedText: document.getElementById("guided-slide-text"),
    guidedCaption: document.getElementById("guided-caption-box"),
    guidedProgressFill: document.getElementById("guided-progress-fill"),
    guidedPrevBtn: document.getElementById("btn-guided-prev"),
    guidedPlayBtn: document.getElementById("btn-guided-play"),
    guidedNextBtn: document.getElementById("btn-guided-next"),
    guidedCaptionsBtn: document.getElementById("btn-guided-captions"),
    mechanismHeading: document.getElementById("mechanism-heading"),
    mechanismSvgWrap: document.getElementById("mechanism-svg-wrap"),
    mechanismWalkthroughSummary: document.getElementById("mechanism-walkthrough-summary"),
    mechanismAccessibleDesc: document.getElementById("mechanism-accessible-desc"),
    mechanismNodeList: document.getElementById("mechanism-node-list"),
    storySection: document.getElementById("story-section"),
    stickyVisualStage: document.getElementById("sticky-visual-stage"),
    acts: document.getElementById("acts-container"),
    horizonBar: document.getElementById("horizon-bar"),
    horizonNote: document.getElementById("horizon-extrapolation-note"),
    lblBaselineRisk: document.getElementById("lbl-baseline-risk"),
    lblBaselineSuffix: document.getElementById("lbl-baseline-suffix"),
    sliderHelp: document.getElementById("slider-help"),
    tableSummary: document.getElementById("table-disclosure-summary"),
    tableCaption: document.getElementById("table-caption"),
    thOutcomeCat: document.getElementById("th-outcome-cat"),
    thShapeMarker: document.getElementById("th-shape-marker"),
    thCount100: document.getElementById("th-count-100"),
    multiOutcomeHeading: document.getElementById("multi-outcome-heading"),
    multiOutcomeIntro: document.getElementById("multi-outcome-intro"),
    multiOutcomeGrid: document.getElementById("multi-outcome-grid"),
    biggerPictureHeading: document.getElementById("bigger-picture-heading"),
    biggerPictureIntro: document.getElementById("bigger-picture-intro"),
    evidenceList: document.getElementById("evidence-list"),
    cohortHeading: document.getElementById("cohort-heading"),
    lblCohortAge: document.getElementById("lbl-cohort-age"),
    valCohortAge: document.getElementById("val-cohort-age"),
    lblCohortSex: document.getElementById("lbl-cohort-sex"),
    valCohortSex: document.getElementById("val-cohort-sex"),
    lblCohortRegion: document.getElementById("lbl-cohort-region"),
    valCohortRegion: document.getElementById("val-cohort-region"),
    valCohortAsian: document.getElementById("val-cohort-asian"),
    lblCohortExclusions: document.getElementById("lbl-cohort-exclusions"),
    cohortExclusionsList: document.getElementById("cohort-exclusions-list"),
    mcidHeading: document.getElementById("mcid-heading"),
    mcidIntro: document.getElementById("mcid-intro"),
    fundingHeading: document.getElementById("funding-heading"),
    valFundingSummary: document.getElementById("val-funding-summary"),
    fundingCoiSummary: document.getElementById("funding-coi-summary"),
    valFundingCoi: document.getElementById("val-funding-coi"),
    doctorHeading: document.getElementById("doctor-heading"),
    glossaryHeading: document.getElementById("glossary-heading"),
    valDisclaimer: document.getElementById("val-disclaimer"),
    lblPrimarySource: document.getElementById("lbl-primary-source"),
    qrScanCaption: document.getElementById("qr-scan-caption"),
    safetyAuditSummary: document.getElementById("safety-audit-summary"),
    safetyAuditList: document.getElementById("safety-audit-list"),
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

  const initialMechanismSvgHtml = els.mechanismSvgWrap ? els.mechanismSvgWrap.innerHTML : "";
  const initialMechanismDesc = els.mechanismAccessibleDesc ? els.mechanismAccessibleDesc.textContent : "";
  const initialMechanismNodesHtml = els.mechanismNodeList ? els.mechanismNodeList.innerHTML : "";
  const initialEvidenceListHtml = els.evidenceList ? els.evidenceList.innerHTML : "";
  const initialCohortExclusionsHtml = els.cohortExclusionsList ? els.cohortExclusionsList.innerHTML : "";

  if (els.localeSelect) els.localeSelect.value = state.locale;
  if (els.unitSelect) els.unitSelect.value = state.unitSystem;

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
     0. Complete Multilingual UI & Clinical Chrome Localization (4 Locales)
     ======================================================================== */
  const UI_I18N = {
    en: {
      title_suffix: "MedStory Patient Guide",
      skip_link: "Skip to patient story",
      toolbar_aria: "Reading comfort, language, and audio controls",
      locale_label: "Language",
      units_label: "Lab Units",
      unit_si: "SI (mmol/L, µmol/L)",
      unit_us: "Conventional (mg/dL, %)",
      easy_read: "Easy Read Mode",
      dyslexia_spacing: "Wide Dyslexia Spacing",
      reduce_motion: "Reduce Motion",
      font_label: "Font",
      font_system: "System Sans",
      font_atkinson: "Atkinson Hyperlegible",
      font_lexend: "Lexend / Readex Pro",
      theme_label: "Surface",
      theme_cream: "Glare-Free Cream",
      theme_blue: "Soft Blue Tint",
      theme_hc: "High-Contrast Dark",
      listen_btn: "Listen & Highlight",
      speed_label: "Speed",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "Choose language",
      aria_units: "Choose laboratory units",
      aria_font: "Choose typeface",
      aria_theme: "Choose background contrast theme",
      aria_speed: "Audio reading speed",
      aria_audio_dock: "Synchronized audio captions",
      aria_abstract_banner: "Abstract-only evidence notice",
      aria_meta_strip: "Study overview",
      aria_hype_callout: "Headline versus study reality check",
      aria_unit_badges: "Converted clinical laboratory values",
      aria_guided_stage: "Interactive step-by-step visual player",
      aria_story_section: "Interactive five-part patient story",
      aria_visual_stage: "Interactive risk and evidence visualization",
      aria_horizon_bar: "Choose time horizon",
      audit_summary: "Safety & Translation Verification Audit",
      audit_retraction: "Retraction Watch / Crossref status",
      audit_completeness: "Evidence completeness",
      audit_numeric: "Back-translation numeric parity",
      audit_polarity: "STOP / CONTINUE action polarity lock",
      audit_passed: "Verified OK",
      audit_flagged: "Review recommended",
      retraction_status_labels: { clean: "Clean (no retraction found)", corrected: "Corrected", expression_of_concern: "Expression of concern", retracted: "Retracted", unknown: "Not verified" },
      completeness_labels: { full_text: "Full study text read", abstract_only: "Abstract only (paywall)", local_pdf: "Full text via local PDF", unknown: "Summary metadata only" },
      abstract_only_banner: "ABSTRACT-ONLY SUMMARY NOTICE: The full study text was behind a publisher paywall, so full side-effect tables and subgroup details could not be read automatically. Ask your doctor or upload the full PDF for complete details.",
      retraction_tpl: "INTEGRITY WARNING ({status}): This study has a retraction or expression of concern notice. Do not use it to make health decisions.",
      study_type_label: "Study type:",
      people_studied_label: "People studied:",
      preclinical_people: "0 human patients (preclinical laboratory study)",
      followup_label: "Follow-up:",
      grade_label: "Evidence certainty (GRADE):",
      review_status_label: "Review status:",
      hype_check_label: "Headline vs. Study Reality Check:",
      study_design_labels: { rct: "randomized clinical trial", cohort: "cohort study", case_control: "case-control study", systematic_review: "systematic review", meta_analysis: "meta-analysis", preclinical_animal_or_cell: "preclinical animal or cell", other: "clinical study" },
      grade_labels: { high: "High", moderate: "Moderate", low: "Low", very_low: "Very Low" },
      status_labels: { ai_draft: "AI Draft", clinician_reviewed: "Clinician Reviewed", approved_for_patient_use: "Approved for Patient Use", clinician_verified: "Clinician Reviewed" },
      key_takeaways_heading: "Key Takeaways",
      video_heading: "Step-by-Step Visual Storyboard",
      video_intro: "Walk through each concept at your own pace with animated diagrams, large labels, and optional audio captions.",
      video_captions_label: "Captions",
      guided_prev: "Previous",
      guided_play: "Play Guided Storyboard",
      guided_pause: "Pause Guided Storyboard",
      guided_next: "Next",
      guided_captions_on: "Captions: On",
      guided_captions_off: "Captions: Off",
      beat_of_tpl: "Beat {n} of {total}",
      aria_beat_rail: "Jump to storyboard beat",
      aria_visual_canvas: "Storyboard visual frame",
      video_drawer_summary: "Watch, Download, or Share Video (WhatsApp & Clinic Display)",
      video_download_btn: "Download MP4 for WhatsApp / Clinic",
      video_save_offline_btn: "Save Video for Offline Use",
      video_saved_offline_msg: "Video cached for offline viewing.",
      canvas_lab_models: "Lab Mice & Tissue Models",
      canvas_human_patients: "Human Patients Tested",
      canvas_grade_label: "Evidence Certainty (GRADE)",
      canvas_paywall_lock: "Abstract Only (Publisher Paywall)",
      canvas_full_text: "Full Study Text Verified",
      canvas_out_of_100: "Out of 100 People",
      mechanism_heading: "How This Works Inside Your Body",
      mechanism_walkthrough_summary: "Step-by-step text walkthrough of this body diagram",
      part_of_tpl: "Part {n} of {total}",
      time_horizon_label: "Time Horizon:",
      study_horizon_tpl: "Study ({followup})",
      horizon_extrapolated_tpl: "{label} projection assumes the study's steady event rate continues beyond {followup} (extrapolated estimate).",
      horizon_observed_tpl: "{label} estimate falls within the study's observed {followup} window.",
      baseline_risk_label: "What If My Baseline Risk Is Different?",
      baseline_risk_suffix: "out of 100 without treatment",
      slider_help: "Drag or use Left/Right arrow keys to compare acting versus waiting.",
      sonify_btn: "Hear Risk Difference (Audio)",
      sonify_played_tpl: "Audio comparison played: waiting risk ({wait} in 100) then acting risk ({act} in 100, {prevented} prevented).",
      icon_array_aria: "100-person clinical risk comparison array. Use arrow keys to inspect individual people.",
      live_cell_tpl: "Person {n} of 100 (Row {r}, Column {c}): {label} ({shape}).",
      legend_item_tpl: "<strong>{shape}:</strong> {label} ({count} in 100)",
      table_summary: "Text & table view of this 100-person chart",
      table_caption: "Absolute risk comparison out of 100 people",
      th_category: "Outcome Category",
      th_shape: "Shape Marker",
      th_count: "Count (out of 100)",
      categories: {
        still_occurs: { label: "Event still occurs", shapeName: "Square" },
        prevented: { label: "Event prevented by acting", shapeName: "Diamond" },
        adverse: { label: "Extra side effect reported", shapeName: "Triangle" },
        no_event: { label: "No event either way", shapeName: "Circle" },
      },
      multi_outcome_heading: "Weighing Benefits, Daily Life & Side Effects Side by Side",
      multi_outcome_intro: "Every row compares 100 people with standard care against 100 people adding this treatment over the same time window.",
      standard_care_bar: "Standard",
      with_treatment_bar: "With Pill",
      bigger_picture_heading: "Bigger Picture Check: What Larger Reviews Say",
      bigger_picture_intro: "One study rarely tells the whole story. Here are independent systematic reviews pooling multiple clinical studies on this topic:",
      cohort_heading: "Were People Like Me Included in This Study?",
      cohort_age_label: "Age Group",
      cohort_sex_label: "Sex Breakdown",
      cohort_region_label: "Regions & Ancestry",
      cohort_exclusions_label: "Who Was Left Out (Key Exclusions):",
      mcid_heading: "How Much Did Measurements Change — And Would You Feel It?",
      mcid_intro: "Each gauge compares average results before the study, with standard care, and with the new treatment against the Minimal Clinically Important Difference (MCID).",
      mcid_yes: "Exceeds MCID",
      mcid_no: "Below MCID",
      mcid_start: "Start:",
      mcid_standard: "Standard:",
      mcid_treatment: "Treatment:",
      mcid_ref_label: "MCID reference:",
      funding_heading: "Who Paid for This Study? (Funding & Conflicts of Interest)",
      funding_coi_summary: "Read exact author conflict-of-interest disclosure",
      doctor_heading: "Questions to Bring to Your Doctor",
      print_checklist_btn: "Print or Save Doctor Checklist",
      open_handout_btn: "Open A4 Clinic Handout (with QR)",
      glossary_heading: "Plain-Language Medical Glossary",
      primary_source_label: "Primary source:",
      qr_scan_caption: "Scan to reopen on your phone (works offline)",
      teach_back_label: "Quick Check (Teach-Back):",
      teach_back_ok: "Spot on! ",
      teach_back_retry: "Good try — let us double-check: ",
      audio_unsupported: "Audio narration is not supported in this browser.",
    },
    "zh-Hans": {
      title_suffix: "患者医学科普指南",
      skip_link: "跳至患者指南正文",
      toolbar_aria: "阅读舒适度、语言与语音控制栏",
      locale_label: "语言",
      units_label: "检验单位",
      unit_si: "国际单位 (mmol/L, µmol/L)",
      unit_us: "常规单位 (mg/dL, %)",
      easy_read: "简易阅读模式",
      dyslexia_spacing: "宽松排版（护眼防混淆）",
      reduce_motion: "减弱动画效果",
      font_label: "字体",
      font_system: "系统默认无衬线",
      font_atkinson: "Atkinson 高辨识字体",
      font_lexend: "Lexend 护眼阅读体",
      theme_label: "背景",
      theme_cream: "柔光米白",
      theme_blue: "柔和淡蓝",
      theme_hc: "高对比度深色",
      listen_btn: "同步朗读并高亮",
      speed_label: "语速",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "选择语言",
      aria_units: "选择检验单位制",
      aria_font: "选择护眼字体",
      aria_theme: "选择背景对比度主题",
      aria_speed: "语音朗读倍速",
      aria_audio_dock: "同步语音与字幕区",
      aria_abstract_banner: "仅摘要整理证据提示",
      aria_meta_strip: "研究概览",
      aria_hype_callout: "新闻标题与研究事实核查",
      aria_unit_badges: "已换算临床检验指标",
      aria_guided_stage: "交互式分步图文讲解播放器",
      aria_story_section: "五部分交互式患者指南",
      aria_visual_stage: "交互式风险与证据可视化面板",
      aria_horizon_bar: "选择时间跨度",
      audit_summary: "安全与翻译核查透明记录",
      audit_retraction: "撤稿与研究诚信核查",
      audit_completeness: "文献全文完整度",
      audit_numeric: "盲法回译数字一致性",
      audit_polarity: "停药/继续治疗安全极性锁定",
      audit_passed: "核查通过",
      audit_flagged: "建议复核",
      retraction_status_labels: { clean: "无撤稿或关注声明", corrected: "已勘误", expression_of_concern: "存在表达关注", retracted: "已撤稿", unknown: "未核查" },
      completeness_labels: { full_text: "已读取完整全文", abstract_only: "仅摘要（全文受付费墙限制）", local_pdf: "本地 PDF 全文", unknown: "仅基本摘要信息" },
      abstract_only_banner: "仅基于摘要整理提示：本研究全文受出版商付费墙限制，未能自动读取完整的副作用表格及亚组数据。请联系您的医生或上传完整 PDF 获取全部细节。",
      retraction_tpl: "研究诚信警示（{status}）：本研究存在撤稿或关注声明，请勿据此做出医疗决定。",
      study_type_label: "研究类型：",
      people_studied_label: "研究对象：",
      preclinical_people: "0 名人类患者（临床前实验室研究）",
      followup_label: "随访时间：",
      grade_label: "证据确信度（GRADE）：",
      review_status_label: "审核状态：",
      hype_check_label: "新闻标题与研究事实核查：",
      study_design_labels: { rct: "随机对照临床试验", cohort: "队列研究", case_control: "病例对照研究", systematic_review: "系统综述", meta_analysis: "荟萃分析", preclinical_animal_or_cell: "临床前动物或细胞研究", other: "临床研究" },
      grade_labels: { high: "高", moderate: "中等", low: "低", very_low: "极低" },
      status_labels: { ai_draft: "AI 初稿", clinician_reviewed: "临床医生已审核", approved_for_patient_use: "已获临床批准用于患者", clinician_verified: "临床医生已审核" },
      key_takeaways_heading: "核心要点",
      video_heading: "分步视觉故事板（含视频讲解）",
      video_intro: "按自己的节奏浏览每一步动态机制图、清晰要点与可开关字幕，更适合护眼与慢读体验。",
      video_captions_label: "字幕",
      guided_prev: "上一步",
      guided_play: "播放故事板语音",
      guided_pause: "暂停故事板讲解",
      guided_next: "下一步",
      guided_captions_on: "字幕：开",
      guided_captions_off: "字幕：关",
      beat_of_tpl: "第 {n} / {total} 拍",
      aria_beat_rail: "跳转至指定故事板节拍",
      aria_visual_canvas: "故事板核心视觉画面",
      video_drawer_summary: "观看、下载或分享讲解视频（微信 / 门诊屏幕版）",
      video_download_btn: "下载 MP4（微信/诊室分享）",
      video_save_offline_btn: "缓存本语言视频以便离线观看",
      video_saved_offline_msg: "已缓存至本地，可离线播放。",
      canvas_lab_models: "实验室小鼠与培养组织",
      canvas_human_patients: "人类受试患者",
      canvas_grade_label: "证据确定性（GRADE）",
      canvas_paywall_lock: "仅摘要可见（期刊付费墙）",
      canvas_full_text: "已核对全文数据",
      canvas_out_of_100: "每 100 人对比",
      mechanism_heading: "它在体内的作用机制",
      mechanism_walkthrough_summary: "查看体内机制图的分步文字说明",
      part_of_tpl: "第 {n} / {total} 部分",
      time_horizon_label: "时间跨度：",
      study_horizon_tpl: "原研究随访（{followup}）",
      horizon_extrapolated_tpl: "{label} 预测假设研究期间的稳定事件发生率在 {followup} 后持续不变（外推估算值）。",
      horizon_observed_tpl: "{label} 估算值位于该研究已观察到的 {followup} 窗口期内。",
      baseline_risk_label: "如果我的基础风险不同会怎样？",
      baseline_risk_suffix: "/ 100 人（未接受该治疗时）",
      slider_help: "拖动滑块或使用左右方向键，对比采取治疗与等待观察的结果差异。",
      sonify_btn: "收听风险差异提示音",
      sonify_played_tpl: "已播放风险对比提示音：未治疗组每 100 人 {wait} 例，治疗组每 100 人 {act} 例（减少 {prevented} 例）。",
      icon_array_aria: "每 100 人临床风险对比点阵图。可使用方向键逐人查看。",
      live_cell_tpl: "第 {n} 人（共 100 人，第 {r} 行第 {c} 列）：{label}（{shape}）。",
      legend_item_tpl: "<strong>{shape}：</strong>{label}（每 100 人中 {count} 例）",
      table_summary: "查看这幅 100 人对比图的文字与数据表格",
      table_caption: "每 100 人的绝对风险对比",
      th_category: "结果类别",
      th_shape: "形状标记",
      th_count: "人数（每 100 人）",
      categories: {
        still_occurs: { label: "事件仍然发生", shapeName: "方块" },
        prevented: { label: "因干预而避免", shapeName: "菱形" },
        adverse: { label: "额外报告的副作用", shapeName: "三角形" },
        no_event: { label: "无论是否干预均未发生", shapeName: "圆圈" },
      },
      multi_outcome_heading: "获益、日常生活与副作用并排对比",
      multi_outcome_intro: "每一行都比较相同随访期内，100 名常规护理患者与 100 名加用该治疗患者的结果。",
      standard_care_bar: "常规照护",
      with_treatment_bar: "加用方案",
      bigger_picture_heading: "全局核查：更大规模系统综述怎么说",
      bigger_picture_intro: "单篇研究难以说明全貌，以下为汇总多项同类研究的独立系统综述：",
      cohort_heading: "这项研究是否包含与我相似的人群？",
      cohort_age_label: "年龄范围",
      cohort_sex_label: "性别构成",
      cohort_region_label: "地区与族裔",
      cohort_exclusions_label: "被排除的人群（主要排除标准）：",
      mcid_heading: "各项指标变化了多少——患者能真实感受到吗？",
      mcid_intro: "每条刻度对比研究前、常规照护与新方案的平均值，并对照最小临床重要差异（MCID）。",
      mcid_yes: "达到或超过 MCID",
      mcid_no: "低于 MCID",
      mcid_start: "起始：",
      mcid_standard: "常规：",
      mcid_treatment: "治疗：",
      mcid_ref_label: "MCID 参考说明：",
      funding_heading: "谁资助了这项研究？（资助方与利益冲突）",
      funding_coi_summary: "查看作者原始利益冲突披露声明",
      doctor_heading: "就诊时可带给医生的问题清单",
      print_checklist_btn: "打印或保存医生沟通清单",
      open_handout_btn: "打开 A4 门诊患者单页指南（含二维码）",
      glossary_heading: "通俗医学词汇表",
      primary_source_label: "原始文献来源：",
      qr_scan_caption: "手机扫码重温本指南（支持离线阅读）",
      teach_back_label: "快速自测（理解确认）：",
      teach_back_ok: "回答正确！",
      teach_back_retry: "再核对一下：",
      audio_unsupported: "当前浏览器不支持语音合成朗读。",
    },
    ms: {
      title_suffix: "Panduan Pesakit MedStory",
      skip_link: "Langkau ke panduan pesakit",
      toolbar_aria: "Kawalan keselesaan bacaan, bahasa dan audio",
      locale_label: "Bahasa",
      units_label: "Unit Makmal",
      unit_si: "SI (mmol/L, µmol/L)",
      unit_us: "Konvensional (mg/dL, %)",
      easy_read: "Mod Bacaan Mudah",
      dyslexia_spacing: "Jarak Disleksia Lebar",
      reduce_motion: "Kurangkan Pergerakan",
      font_label: "Fon",
      font_system: "Sans Sistem",
      font_atkinson: "Atkinson Hyperlegible",
      font_lexend: "Lexend / Readex Pro",
      theme_label: "Latar",
      theme_cream: "Krim Bebas Silau",
      theme_blue: "Biru Lembut",
      theme_hc: "Kontras Tinggi Gelap",
      listen_btn: "Dengar & Sorot",
      speed_label: "Kelajuan",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "Pilih bahasa",
      aria_units: "Pilih unit makmal",
      aria_font: "Pilih jenis fon",
      aria_theme: "Pilih tema kontras latar",
      aria_speed: "Kelajuan bacaan audio",
      aria_audio_dock: "Sari kata audio segerak",
      aria_abstract_banner: "Notis bukti ringkasan abstrak sahaja",
      aria_meta_strip: "Gambaran keseluruhan kajian",
      aria_hype_callout: "Semakan tajuk berita berbanding realiti kajian",
      aria_unit_badges: "Nilai makmal klinikal yang ditukar",
      aria_guided_stage: "Pemain visual berpandu langkah demi langkah",
      aria_story_section: "Panduan pesakit interaktif lima bahagian",
      aria_visual_stage: "Visualisasi risiko dan bukti interaktif",
      aria_horizon_bar: "Pilih tempoh masa",
      audit_summary: "Audit Pengesahan Keselamatan & Terjemahan",
      audit_retraction: "Status Retraction Watch / Crossref",
      audit_completeness: "Kelengkapan sumber bukti",
      audit_numeric: "Kesetaraan nombor terjemahan balik",
      audit_polarity: "Kunci polariti arahan BERHENTI / TERUSKAN",
      audit_passed: "Disahkan Lulus",
      audit_flagged: "Semakan disyorkan",
      retraction_status_labels: { clean: "Bersih (tiada notis penarikan balik)", corrected: "Dibetulkan", expression_of_concern: "Penyataan kebimbangan", retracted: "Ditarik balik", unknown: "Belum disahkan" },
      completeness_labels: { full_text: "Teks penuh dibaca", abstract_only: "Abstrak sahaja (sekatan bayaran)", local_pdf: "Teks penuh daripada PDF tempatan", unknown: "Metadata ringkas sahaja" },
      abstract_only_banner: "NOTIS RINGKASAN ABSTRAK SAHAJA: Teks penuh kajian berada di sebalik sekatan bayaran penerbit, jadi jadual kesan sampingan dan subkumpulan lengkap tidak dapat dibaca secara automatik. Tanya doktor anda atau muat naik PDF penuh.",
      retraction_tpl: "AMARAN INTEGRITI ({status}): Kajian ini mempunyai notis penarikan balik atau kebimbangan. Jangan gunakannya untuk membuat keputusan kesihatan.",
      study_type_label: "Jenis kajian:",
      people_studied_label: "Peserta dikaji:",
      preclinical_people: "0 pesakit manusia (kajian makmal praklinikal)",
      followup_label: "Tempoh susulan:",
      grade_label: "Kepastian bukti (GRADE):",
      review_status_label: "Status semakan:",
      hype_check_label: "Semakan Tajuk Berita vs. Realiti Kajian:",
      study_design_labels: { rct: "ujian klinikal rawak", cohort: "kajian kohort", case_control: "kajian kes-kawalan", systematic_review: "ulasan sistematik", meta_analysis: "meta-analisis", preclinical_animal_or_cell: "kajian makmal haiwan atau sel", other: "kajian klinikal" },
      grade_labels: { high: "Tinggi", moderate: "Sederhana", low: "Rendah", very_low: "Sangat Rendah" },
      status_labels: { ai_draft: "Draf AI", clinician_reviewed: "Disemak Pakar Klinikal", approved_for_patient_use: "Diluluskan untuk Pesakit", clinician_verified: "Disemak Pakar Klinikal" },
      key_takeaways_heading: "Perkara Utama",
      video_heading: "Papan Cerita Visual Langkah demi Langkah",
      video_intro: "Ikuti setiap konsep mengikut rentak sendiri dengan gambar rajah beranimasi, label ringkas dan sari kata pilihan.",
      video_captions_label: "Sari kata",
      guided_prev: "Sebelumnya",
      guided_play: "Mainkan Papan Cerita",
      guided_pause: "Jeda Papan Cerita",
      guided_next: "Seterusnya",
      guided_captions_on: "Sari kata: Hidup",
      guided_captions_off: "Sari kata: Mati",
      beat_of_tpl: "Langkah {n} / {total}",
      aria_beat_rail: "Lompat ke langkah papan cerita",
      aria_visual_canvas: "Paparan visual papan cerita",
      video_drawer_summary: "Tonton, Muat Turun, atau Kongsi Video (WhatsApp & Skrin Klinik)",
      video_download_btn: "Muat Turun MP4 (WhatsApp / Klinik)",
      video_save_offline_btn: "Simpan Video untuk Luar Talian",
      video_saved_offline_msg: "Video disimpan untuk tontonan luar talian.",
      canvas_lab_models: "Tikus Makmal & Kultur Tisu",
      canvas_human_patients: "Pesakit Manusia Diuji",
      canvas_grade_label: "Kepastian Bukti (GRADE)",
      canvas_paywall_lock: "Abstrak Sahaja (Sekatan Bayaran)",
      canvas_full_text: "Teks Penuh Disahkan",
      canvas_out_of_100: "Daripada 100 Orang",
      mechanism_heading: "Bagaimana Ini Bertindak dalam Badan Anda",
      mechanism_walkthrough_summary: "Penerangan teks langkah demi langkah bagi rajah badan ini",
      part_of_tpl: "Bahagian {n} daripada {total}",
      time_horizon_label: "Tempoh Masa:",
      study_horizon_tpl: "Kajian ({followup})",
      horizon_extrapolated_tpl: "Unjuran {label} mengandaikan kadar kejadian kajian kekal selepas {followup} (anggaran ekstrapolasi).",
      horizon_observed_tpl: "Anggaran {label} berada dalam tempoh pemantauan kajian {followup}.",
      baseline_risk_label: "Bagaimana Jika Risiko Asal Saya Berbeza?",
      baseline_risk_suffix: "daripada 100 orang tanpa rawatan",
      slider_help: "Seret atau tekan kekunci anak panah Kiri/Kanan untuk membandingkan tindakan vs menunggu.",
      sonify_btn: "Dengar Perbezaan Risiko (Audio)",
      sonify_played_tpl: "Audio dimainkan: risiko menunggu ({wait} dalam 100), risiko bertindak ({act} dalam 100, {prevented} dicegah).",
      icon_array_aria: "Carta perbandingan risiko klinikal 100 orang. Gunakan kekunci anak panah untuk memeriksa setiap individu.",
      live_cell_tpl: "Individu {n} daripada 100 (Baris {r}, Lajur {c}): {label} ({shape}).",
      legend_item_tpl: "<strong>{shape}:</strong> {label} ({count} dalam 100)",
      table_summary: "Paparan teks & jadual bagi carta 100 orang ini",
      table_caption: "Perbandingan risiko mutlak daripada 100 orang",
      th_category: "Kategori Hasil",
      th_shape: "Penanda Bentuk",
      th_count: "Bilangan (daripada 100)",
      categories: {
        still_occurs: { label: "Kejadian masih berlaku", shapeName: "Petak" },
        prevented: { label: "Kejadian dicegah dengan bertindak", shapeName: "Berlian" },
        adverse: { label: "Kesan sampingan tambahan dilaporkan", shapeName: "Segi tiga" },
        no_event: { label: "Tiada kejadian dalam kedua-dua kumpulan", shapeName: "Bulatan" },
      },
      multi_outcome_heading: "Menimbang Manfaat, Kehidupan Harian & Kesan Sampingan",
      multi_outcome_intro: "Setiap baris membandingkan 100 orang dengan penjagaan biasa berbanding 100 orang dengan rawatan ini.",
      standard_care_bar: "Penjagaan Biasa",
      with_treatment_bar: "Dengan Rawatan",
      bigger_picture_heading: "Semakan Gambaran Besar: Ulasan Lebih Luas",
      bigger_picture_intro: "Satu kajian jarang menceritakan keseluruhan fakta. Berikut ialah ulasan sistematik bebas:",
      cohort_heading: "Adakah Orang Seperti Saya Disertakan dalam Kajian Ini?",
      cohort_age_label: "Kumpulan Umur",
      cohort_sex_label: "Pecahan Jantina",
      cohort_region_label: "Wilayah & Keturunan",
      cohort_exclusions_label: "Siapa yang Dikecualikan (Kriteria Pengecualian Utama):",
      mcid_heading: "Sejauh Mana Bacaan Berubah — Adakah Anda Akan Merasainya?",
      mcid_intro: "Setiap tolok membandingkan keputusan sebelum kajian, penjagaan biasa dan rawatan baharu berbanding Perbezaan Klinikal Bermakna Minimum (MCID).",
      mcid_yes: "Melebihi MCID",
      mcid_no: "Di bawah MCID",
      mcid_start: "Mula:",
      mcid_standard: "Biasa:",
      mcid_treatment: "Rawatan:",
      mcid_ref_label: "Rujukan MCID:",
      funding_heading: "Siapa Membiayai Kajian Ini? (Pembiayaan & Konflik Kepentingan)",
      funding_coi_summary: "Baca pendedahan konflik kepentingan pengarang",
      doctor_heading: "Soalan untuk Dibawa kepada Doktor Anda",
      print_checklist_btn: "Cetak atau Simpan Senarai Semak Doktor",
      open_handout_btn: "Buka Risalah Klinik A4 (dengan QR)",
      glossary_heading: "Glosari Perubatan Bahasa Mudah",
      primary_source_label: "Sumber utama:",
      qr_scan_caption: "Imbas untuk buka semula di telefon (berfungsi luar talian)",
      teach_back_label: "Semakan Pantas (Teach-Back):",
      teach_back_ok: "Tepat sekali! ",
      teach_back_retry: "Cuba lagi — mari semak semula: ",
      audio_unsupported: "Narasi audio tidak disokong dalam pelayar ini.",
    },
    ar: {
      title_suffix: "دليل المريض الطبي MedStory",
      skip_link: "انتقل إلى دليل المريض",
      toolbar_aria: "عناصر التحكم في اللغة والراحة البصرية والصوت",
      locale_label: "اللغة",
      units_label: "وحدات المختبر",
      unit_si: "الوحدات الدولية (mmol/L, µmol/L)",
      unit_us: "الوحدات التقليدية (mg/dL, %)",
      easy_read: "وضع القراءة السهلة",
      dyslexia_spacing: "تباعد مريح لعسر القراءة",
      reduce_motion: "تقليل الحركة",
      font_label: "الخط",
      font_system: "خط النظام الواضح",
      font_atkinson: "Atkinson عالي الوضوح",
      font_lexend: "Lexend / Readex Pro",
      theme_label: "الخلفية",
      theme_cream: "كريمي خالٍ من الوهج",
      theme_blue: "أزرق هادئ",
      theme_hc: "تباين عالٍ داكن",
      listen_btn: "استمع وحدد النص",
      speed_label: "السرعة",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "اختر اللغة",
      aria_units: "اختر وحدات المختبر",
      aria_font: "اختر نوع الخط",
      aria_theme: "اختر سمة تباين الخلفية",
      aria_speed: "سرعة القراءة الصوتية",
      aria_audio_dock: "شريط الصوت والترجمة المتزامنة",
      aria_abstract_banner: "تنبيه الأدلة المعتمدة على الملخص فقط",
      aria_meta_strip: "نظرة عامة على الدراسة",
      aria_hype_callout: "فحص عنوان الأخبار مقابل واقع الدراسة",
      aria_unit_badges: "القيم المخبرية المحولة",
      aria_guided_stage: "مشغّل الشرائح المرئي التفاعلي خطوة بخطوة",
      aria_story_section: "دليل المريض التفاعلي من خمسة أجزاء",
      aria_visual_stage: "لوحة عرض المخاطر والأدلة التفاعلية",
      aria_horizon_bar: "اختر الأفق الزمني",
      audit_summary: "سجل تدقيق السلامة وموثوقية الترجمة",
      audit_retraction: "فحص السحب والنزاهة العلمية",
      audit_completeness: "اكتمال نص الدراسة",
      audit_numeric: "تطابق الأرقام في الترجمة العكسية",
      audit_polarity: "قفل اتجاه تعليمات الإيقاف والاستمرار",
      audit_passed: "تم التحقق بنجاح",
      audit_flagged: "يُوصى بالمراجعة",
      retraction_status_labels: { clean: "سليم (لا يوجد سحب)", corrected: "مُصحّح", expression_of_concern: "إشعار قلق علمي", retracted: "مسحوب", unknown: "غير مؤكّد" },
      completeness_labels: { full_text: "النص الكامل مقروء", abstract_only: "ملخص فقط (رسوم ناشر)", local_pdf: "النص الكامل عبر ملف PDF محلي", unknown: "بيانات وصفية فقط" },
      abstract_only_banner: "تنبيه ملخص فقط: النص الكامل للدراسة محجوب برسوم الناشر، لذلك تعذّرت قراءة جداول الآثار الجانبية والمجموعات الفرعية تلقائيًا. اسأل طبيبك أو ارفع ملف PDF الكامل.",
      retraction_tpl: "تحذير نزاهة ({status}): هذه الدراسة تحمل إشعار سحب أو قلقًا علميًا. لا تستخدمها لاتخاذ قرارات صحية.",
      study_type_label: "نوع الدراسة:",
      people_studied_label: "المشاركون:",
      preclinical_people: "0 مرضى بشر (دراسة مخبرية قبل سريرية)",
      followup_label: "مدة المتابعة:",
      grade_label: "درجة اليقين (GRADE):",
      review_status_label: "حالة المراجعة:",
      hype_check_label: "فحص عنوان الأخبار مقابل واقع الدراسة:",
      study_design_labels: { rct: "تجربة سريرية عشوائية", cohort: "دراسة أترابية", case_control: "دراسة حالات وشواهد", systematic_review: "مراجعة منهجية", meta_analysis: "تحليل تلوي", preclinical_animal_or_cell: "دراسة مخبرية قبل سريرية", other: "دراسة سريرية" },
      grade_labels: { high: "مرتفع", moderate: "متوسط", low: "منخفض", very_low: "منخفض جدًا" },
      status_labels: { ai_draft: "مسودة ذكاء اصطناعي", clinician_reviewed: "مراجعة سريرية", approved_for_patient_use: "معتمد لاستخدام المرضى", clinician_verified: "مراجعة سريرية" },
      key_takeaways_heading: "النقاط الرئيسية",
      video_heading: "لوحة القصة التفاعلية خطوة بخطوة",
      video_intro: "تصفح كل خطوة بالسرعة المناسبة لك مع رسوم متحركة واضحة وعناوين موجزة وترجمة نصية اختيارية.",
      video_captions_label: "الترجمة النصية",
      guided_prev: "السابق",
      guided_play: "تشغيل لوحة القصة",
      guided_pause: "إيقاف لوحة القصة",
      guided_next: "التالي",
      guided_captions_on: "الترجمة: مفعلة",
      guided_captions_off: "الترجمة: مخفية",
      beat_of_tpl: "اللقطة {n} من {total}",
      aria_beat_rail: "الانتقال إلى لقطة محددة",
      aria_visual_canvas: "الإطار المرئي للوحة القصة",
      video_drawer_summary: "مشاهدة أو تنزيل أو مشاركة الفيديو (واتساب وشاشة العيادة)",
      video_download_btn: "تنزيل MP4 للواتساب والعيادة",
      video_save_offline_btn: "حفظ الفيديو للعرض دون إنترنت",
      video_saved_offline_msg: "تم حفظ الفيديو للعرض دون إنترنت.",
      canvas_lab_models: "فئران وأنسجة المختبر",
      canvas_human_patients: "مرضى بشر مشاركون",
      canvas_grade_label: "درجة اليقين (GRADE)",
      canvas_paywall_lock: "ملخص فقط (رسوم الناشر)",
      canvas_full_text: "تمت مراجعة النص الكامل",
      canvas_out_of_100: "من بين 100 شخص",
      mechanism_heading: "كيف يعمل هذا داخل جسمك",
      mechanism_walkthrough_summary: "شرح نصي خطوة بخطوة لمخطط الجسم",
      part_of_tpl: "الجزء {n} من {total}",
      time_horizon_label: "الأفق الزمني:",
      study_horizon_tpl: "الدراسة ({followup})",
      horizon_extrapolated_tpl: "يفترض إسقاط {label} استمرار معدل الحدوث الثابت بعد {followup} (تقدير مستنبط).",
      horizon_observed_tpl: "يقع تقدير {label} ضمن فترة المتابعة المرصودة ({followup}).",
      baseline_risk_label: "ماذا لو كان خطري الأساسي مختلفًا؟",
      baseline_risk_suffix: "من أصل 100 دون علاج",
      slider_help: "اسحب أو استخدم مفاتيح الأسهم لليمين واليسار للمقارنة.",
      sonify_btn: "استمع لفرق الخطر (صوتيًا)",
      sonify_played_tpl: "تم تشغيل المقارنة الصوتية: خطر الانتظار ({wait} من 100) ثم خطر العلاج ({act} من 100، مع منع {prevented}).",
      icon_array_aria: "شبكة مقارنة المخاطر لـ 100 شخص. استخدم مفاتيح الأسهم لفحص كل شخص.",
      live_cell_tpl: "الشخص {n} من 100 (الصف {r}، العمود {c}): {label} ({shape}).",
      legend_item_tpl: "<strong>{shape}:</strong> {label} ({count} من 100)",
      table_summary: "عرض نصي وجدولي لمخطط الـ 100 شخص",
      table_caption: "مقارنة الخطر المطلق من أصل 100 شخص",
      th_category: "فئة النتيجة",
      th_shape: "الشكل",
      th_count: "العدد (من 100)",
      categories: {
        still_occurs: { label: "الحدث ما زال يقع", shapeName: "مربع" },
        prevented: { label: "حدث تم منعه بالعلاج", shapeName: "معين" },
        adverse: { label: "أثر جانبي إضافي مُبلّغ عنه", shapeName: "مثلث" },
        no_event: { label: "لا حدث في الحالتين", shapeName: "دائرة" },
      },
      multi_outcome_heading: "مقارنة الفوائد والحياة اليومية والآثار الجانبية جنبًا إلى جنب",
      multi_outcome_intro: "يقارن كل صف بين 100 شخص يتلقون الرعاية المعتادة و100 شخص يضيفون هذا العلاج.",
      standard_care_bar: "الرعاية المعتادة",
      with_treatment_bar: "مع العلاج",
      bigger_picture_heading: "الصورة الأشمل: ماذا تقول المراجعات الأكبر",
      bigger_picture_intro: "نادرًا ما تحكي دراسة واحدة القصة كاملة. إليك مراجعات منهجية مستقلة:",
      cohort_heading: "هل شملت الدراسة أشخاصًا مثلي؟",
      cohort_age_label: "الفئة العمرية",
      cohort_sex_label: "توزيع الجنس",
      cohort_region_label: "المناطق والأصول",
      cohort_exclusions_label: "الفئات المستبعدة (أبرز الاستثناءات):",
      mcid_heading: "ما مقدار تغير القياسات — وهل ستشعر به؟",
      mcid_intro: "يقارن كل مقياس المتوسط قبل الدراسة ومع الرعاية المعتادة ومع العلاج الجديد مقارنةً بالحد الأدنى للفارق السريري المهم (MCID).",
      mcid_yes: "يتجاوز MCID",
      mcid_no: "أقل من MCID",
      mcid_start: "البداية:",
      mcid_standard: "المعتاد:",
      mcid_treatment: "العلاج:",
      mcid_ref_label: "مرجع MCID:",
      funding_heading: "من موّل هذه الدراسة؟ (التمويل وتضارب المصالح)",
      funding_coi_summary: "اقرأ إفصاح تضارب المصالح للمؤلفين",
      doctor_heading: "أسئلة تحضرها معك للطبيب",
      print_checklist_btn: "طباعة أو حفظ قائمة الأسئلة للطبيب",
      open_handout_btn: "افتح نشرة العيادة A4 (مع رمز QR)",
      glossary_heading: "قاموس المصطلحات الطبية بلغة مبسطة",
      primary_source_label: "المصدر الأساسي:",
      qr_scan_caption: "امسح الرمز لإعادة الفتح على هاتفك (يعمل دون إنترنت)",
      teach_back_label: "فحص سريع للفهم:",
      teach_back_ok: "إجابة صحيحة! ",
      teach_back_retry: "محاولة جيدة — لنتحقق معًا: ",
      audio_unsupported: "السرد الصوتي غير مدعوم في هذا المتصفح.",
    },
    ta: {
      title_suffix: "MedStory நோயாளர் வழிகாட்டி",
      skip_link: "நோயாளர் கதைக்குச் செல்லவும்",
      toolbar_aria: "வாசிப்பு வசதி, மொழி மற்றும் ஒலி கட்டுப்பாடுகள்",
      locale_label: "மொழி",
      units_label: "ஆய்வக அலகுகள்",
      unit_si: "SI (mmol/L, µmol/L)",
      unit_us: "வழக்கமான (mg/dL, %)",
      easy_read: "எளிய வாசிப்பு முறை",
      dyslexia_spacing: "அகலமான டிஸ்லெக்ஸியா இடைவெளி",
      reduce_motion: "அசைவைக் குறைக்கவும்",
      font_label: "எழுத்துரு",
      font_system: "கணினி சான்ஸ்",
      font_atkinson: "Atkinson தெளிவு எழுத்துரு",
      font_lexend: "Lexend / Readex Pro",
      theme_label: "பின்னணி",
      theme_cream: "கூச்சமற்ற கிரீம்",
      theme_blue: "மென் நீலம்",
      theme_hc: "அதிக மாறுபாடு கருப்பு",
      listen_btn: "கேட்டு சிறப்பிக்கவும்",
      speed_label: "வேகம்",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "மொழியைத் தேர்ந்தெடுக்கவும்",
      aria_units: "ஆய்வக அலகுகளைத் தேர்ந்தெடுக்கவும்",
      aria_font: "எழுத்துருவைத் தேர்ந்தெடுக்கவும்",
      aria_theme: "பின்னணி தீமைத் தேர்ந்தெடுக்கவும்",
      aria_speed: "வாசிப்பு வேகம்",
      aria_audio_dock: "ஒத்திசைக்கப்பட்ட ஒலி தலைப்புகள்",
      aria_abstract_banner: "சுருக்கத்தின் அடிப்படையிலான சான்று அறிவிப்பு",
      aria_meta_strip: "ஆய்வு கண்ணோட்டம்",
      aria_hype_callout: "செய்தித் தலைப்பு மற்றும் ஆய்வு உண்மைச் சரிபார்ப்பு",
      aria_unit_badges: "மாற்றப்பட்ட ஆய்வக மதிப்புகள்",
      aria_guided_stage: "படிப்படியான காட்சி வழிகாட்டி இயக்கி",
      aria_story_section: "ஐந்து பகுதி ஊடாடும் நோயாளர் வழிகாட்டி",
      aria_visual_stage: "ஊடாடும் ஆபத்து மற்றும் சான்று காட்சிப்படுத்தல்",
      aria_horizon_bar: "கால அளவைத் தேர்ந்தெடுக்கவும்",
      audit_summary: "பாதுகாப்பு மற்றும் மொழிபெயர்ப்பு சரிபார்ப்பு தணிக்கை",
      audit_retraction: "ஆய்வு திரும்பப் பெறுதல் சரிபார்ப்பு",
      audit_completeness: "சான்று முழுமை",
      audit_numeric: "பின்-மொழிபெயர்ப்பு எண் சமநிலை",
      audit_polarity: "நிறுத்து/தொடர் செயல் பாதுகாப்பு பூட்டு",
      audit_passed: "சரிபார்க்கப்பட்டது",
      audit_flagged: "மதிப்பாய்வு பரிந்துரைக்கப்படுகிறது",
      retraction_status_labels: { clean: "சுத்தமானது (திரும்பப் பெறப்படவில்லை)", corrected: "திருத்தப்பட்டது", expression_of_concern: "கவலை அறிவிப்பு", retracted: "திரும்பப் பெறப்பட்டது", unknown: "சரிபார்க்கப்படவில்லை" },
      completeness_labels: { full_text: "முழு உரை படிக்கப்பட்டது", abstract_only: "சுருக்கம் மட்டும் (கட்டணச் சுவர்)", local_pdf: "உள்ளூர் PDF முழு உரை", unknown: "சுருக்க விவரம் மட்டும்" },
      abstract_only_banner: "சுருக்க அறிவிப்பு: முழு ஆய்வுக் கட்டுரை கட்டணச் சுவருக்குப் பின் உள்ளது; முழு விவரங்களுக்கு உங்கள் மருத்துவரை அணுகவும்.",
      retraction_tpl: "நம்பகத்தன்மை எச்சரிக்கை ({status}): இந்த ஆய்வில் திரும்பப் பெறுதல் அறிவிப்பு உள்ளது. மருத்துவ முடிவுகளுக்குப் பயன்படுத்தாதீர்கள்.",
      study_type_label: "ஆய்வு வகை:",
      people_studied_label: "பங்கேற்பாளர்கள்:",
      preclinical_people: "0 மனித நோயாளர்கள் (ஆய்வக முன்மாதிரி ஆய்வு)",
      followup_label: "பின்தொடர்தல்:",
      grade_label: "சான்று உறுதி (GRADE):",
      review_status_label: "மதிப்பாய்வு நிலை:",
      hype_check_label: "தலைப்பு vs ஆய்வு உண்மைச் சரிபார்ப்பு:",
      study_design_labels: { rct: "சீரற்ற மருத்துவ ஆய்வு", cohort: "தொகுப்பு ஆய்வு", case_control: "நோயாளி-கட்டுப்பாட்டு ஆய்வு", systematic_review: "முறையான மீளாய்வு", meta_analysis: "மெட்டா-பகுப்பாய்வு", preclinical_animal_or_cell: "முன்-மருத்துவ விலங்கு அல்லது செல் ஆய்வு", other: "மருத்துவ ஆய்வு" },
      grade_labels: { high: "உயர்", moderate: "நடுத்தர", low: "குறைவு", very_low: "மிகக் குறைவு" },
      status_labels: { ai_draft: "AI வரைவு", clinician_reviewed: "மருத்துவர் மதிப்பாய்வு", approved_for_patient_use: "நோயாளர் பயன்பாட்டிற்கு அனுமதி", clinician_verified: "மருத்துவர் மதிப்பாய்வு" },
      key_takeaways_heading: "முக்கிய குறிப்புகள்",
      video_heading: "படிப்படியான காட்சி கதைப்பலகை",
      video_intro: "தெளிவான படங்கள், எளிய லேபிள்கள் மற்றும் விருப்பத் துணைத்தலைப்புகளுடன் உங்கள் வேகத்தில் கற்கவும்.",
      video_captions_label: "துணைத்தலைப்புகள்",
      guided_prev: "முந்தையது",
      guided_play: "கதைப்பலகையை இயக்கு",
      guided_pause: "இடைநிறுத்து",
      guided_next: "அடுத்தது",
      guided_captions_on: "துணைத்தலைப்பு: இயக்கம்",
      guided_captions_off: "துணைத்தலைப்பு: நிறுத்தம்",
      beat_of_tpl: "காட்சி {n} / {total}",
      aria_beat_rail: "கதைப்பலகை காட்சிக்குச் செல்லவும்",
      aria_visual_canvas: "கதைப்பலகை காட்சி சட்டகம்",
      video_drawer_summary: "வீடியோவைப் பார்க்கவும் / பகிரவும் (WhatsApp & மருத்துவமனை திரை)",
      video_download_btn: "MP4 பதிவிறக்கவும்",
      video_save_offline_btn: "ஆஃப்லைனுக்காகச் சேமிக்கவும்",
      video_saved_offline_msg: "வீடியோ ஆஃப்லைனுக்காகச் சேமிக்கப்பட்டது.",
      canvas_lab_models: "ஆய்வக எலிகள் & திசு மாதிரிகள்",
      canvas_human_patients: "மனித நோயாளர்கள்",
      canvas_grade_label: "சான்று உறுதி (GRADE)",
      canvas_paywall_lock: "சுருக்கம் மட்டும் (கட்டணச் சுவர்)",
      canvas_full_text: "முழு உரை சரிபார்க்கப்பட்டது",
      canvas_out_of_100: "100 நபர்களில்",
      mechanism_heading: "இது உங்கள் உடலில் எவ்வாறு செயல்படுகிறது",
      mechanism_walkthrough_summary: "இந்த உடல் வரைபடத்தின் படிப்படியான உரை விளக்கம்",
      part_of_tpl: "பகுதி {n} / {total}",
      time_horizon_label: "கால அளவு:",
      study_horizon_tpl: "ஆய்வு ({followup})",
      horizon_extrapolated_tpl: "{label} கணிப்பு {followup} க்குப் பிறகும் நிலையான விகிதம் தொடரும் எனக் கருதுகிறது.",
      horizon_observed_tpl: "{label} மதிப்பீடு ஆய்வின் {followup} காலத்திற்குள் உள்ளது.",
      baseline_risk_label: "என் அடிப்படை ஆபத்து வேறுபட்டால் என்ன ஆகும்?",
      baseline_risk_suffix: "சிகிச்சையின்றி 100 பேரில்",
      slider_help: "ஒப்பிட ஸ்லைடரை நகர்த்தவும் அல்லது இடது/வலது விசைகளைப் பயன்படுத்தவும்.",
      sonify_btn: "ஆபத்து வேறுபாட்டை ஒலியில் கேட்கவும்",
      sonify_played_tpl: "ஒலி ஒப்பீடு: காத்திருப்பு ({wait}/100), சிகிச்சை ({act}/100, {prevented} தடுக்கப்பட்டது).",
      icon_array_aria: "100 நபர்களின் மருத்துவ ஆபத்து ஒப்பீட்டு வரைபடம்.",
      live_cell_tpl: "100 இல் {n}-வது நபர் (வரிசை {r}, நெடுவரிசை {c}): {label} ({shape}).",
      legend_item_tpl: "<strong>{shape}:</strong> {label} (100 இல் {count})",
      table_summary: "100 நபர் விளக்கப்படத்தின் உரை மற்றும் அட்டவணை பார்வை",
      table_caption: "100 பேரில் முழுமையான ஆபத்து ஒப்பீடு",
      th_category: "விளைவு வகை",
      th_shape: "வடிவம்",
      th_count: "எண்ணிக்கை (100 இல்)",
      categories: {
        still_occurs: { label: "நிகழ்வு இன்னும் ஏற்படுகிறது", shapeName: "சதுரம்" },
        prevented: { label: "நடவடிக்கையால் தடுக்கப்பட்டது", shapeName: "வைரம்" },
        adverse: { label: "கூடுதல் பக்க விளைவு", shapeName: "முக்கோணம்" },
        no_event: { label: "இரு தரப்பிலும் நிகழ்வில்லை", shapeName: "வட்டம்" },
      },
      multi_outcome_heading: "நன்மைகள், அன்றாட வாழ்க்கை மற்றும் பக்க விளைவுகள் ஒப்பீடு",
      multi_outcome_intro: "ஒவ்வொரு வரிசையும் 100 வழக்கமான பராமரிப்பு மற்றும் 100 புதிய சிகிச்சை நபர்களை ஒப்பிடுகிறது.",
      standard_care_bar: "வழக்கமானது",
      with_treatment_bar: "சிகிச்சையுடன்",
      bigger_picture_heading: "பெரிய படச் சரிபார்ப்பு: பெரிய ஆய்வுகள் சொல்வது",
      bigger_picture_intro: "ஒரு ஆய்வு முழு உண்மையையும் கூறாது; தொடர்புடைய முறையான மீளாய்வுகள் கீழே:",
      cohort_heading: "என்னைப் போன்றவர்கள் இந்த ஆய்வில் இருந்தார்களா?",
      cohort_age_label: "வயதுக் குழு",
      cohort_sex_label: "பாலினப் பிரிவு",
      cohort_region_label: "பகுதிகள் & மரபுவழி",
      cohort_exclusions_label: "விலக்கப்பட்டவர்கள் (முக்கிய விலக்குகள்):",
      mcid_heading: "அளவீடுகள் எவ்வளவு மாறின — நீங்கள் அதை உணர்வீர்களா?",
      mcid_intro: "ஒவ்வொரு அளவும் குறைந்தபட்ச மருத்துவ முக்கியத்துவ வேறுபாட்டுடன் (MCID) ஒப்பிடுகிறது.",
      mcid_yes: "MCID ஐ விட அதிகம்",
      mcid_no: "MCID ஐ விட குறைவு",
      mcid_start: "தொடக்கம்:",
      mcid_standard: "வழக்கமானது:",
      mcid_treatment: "சிகிச்சை:",
      mcid_ref_label: "MCID குறிப்பு:",
      funding_heading: "இந்த ஆய்வுக்கு நிதியளித்தது யார்?",
      funding_coi_summary: "ஆசிரியர் நலன் முரண்பாடு அறிக்கையைப் படிக்கவும்",
      doctor_heading: "மருத்துவரிடம் கேட்க வேண்டிய கேள்விகள்",
      print_checklist_btn: "மருத்துவர் பட்டியலை அச்சிடவும் / சேமிக்கவும்",
      open_handout_btn: "A4 மருத்துவமனை கையேட்டைத் திறக்கவும் (QR உடன்)",
      glossary_heading: "எளிய மருத்துவச் சொற்களஞ்சியம்",
      primary_source_label: "மூல ஆதாரம்:",
      qr_scan_caption: "தொலைபேசியில் திறக்க ஸ்கேன் செய்யவும் (ஆஃப்லைனில் வேலை செய்யும்)",
      teach_back_label: "விரைவு சரிபார்ப்பு (Teach-Back):",
      teach_back_ok: "மிகச் சரி! ",
      teach_back_retry: "மீண்டும் சரிபார்ப்போம்: ",
      audio_unsupported: "இந்த உலாவியில் குரல் வாசிப்பு ஆதரிக்கப்படவில்லை.",
    },
    es: {
      title_suffix: "Guía Clínica para Pacientes MedStory",
      skip_link: "Saltar a la guía del paciente",
      toolbar_aria: "Controles de idioma, comodidad visual y audio",
      locale_label: "Idioma",
      units_label: "Unidades",
      unit_si: "SI (mmol/L, µmol/L)",
      unit_us: "Convencional (mg/dL, %)",
      easy_read: "Modo Lectura Fácil",
      dyslexia_spacing: "Espaciado Amplio (Dislexia)",
      reduce_motion: "Reducir Movimiento",
      font_label: "Fuente",
      font_system: "Sans del Sistema",
      font_atkinson: "Atkinson Hyperlegible",
      font_lexend: "Lexend / Readex Pro",
      theme_label: "Fondo",
      theme_cream: "Crema Sin Reflejos",
      theme_blue: "Azul Suave",
      theme_hc: "Alto Contraste Oscuro",
      listen_btn: "Escuchar y Resaltar",
      speed_label: "Velocidad",
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)", ta: "தமிழ் (ta)", es: "Español (es)" },
      aria_locale: "Elegir idioma",
      aria_units: "Elegir unidades de laboratorio",
      aria_font: "Elegir tipografía",
      aria_theme: "Elegir tema de contraste de fondo",
      aria_speed: "Velocidad de lectura de audio",
      aria_audio_dock: "Subtítulos de audio sincronizados",
      aria_abstract_banner: "Aviso de evidencia basada solo en resumen",
      aria_meta_strip: "Resumen del estudio",
      aria_hype_callout: "Verificación del titular frente al estudio",
      aria_unit_badges: "Valores clínicos convertidos",
      aria_guided_stage: "Reproductor visual guiado paso a paso",
      aria_story_section: "Guía interactiva en cinco partes",
      aria_visual_stage: "Visualización interactiva de riesgo y evidencia",
      aria_horizon_bar: "Elegir horizonte temporal",
      audit_summary: "Auditoría de Seguridad y Verificación de Traducción",
      audit_retraction: "Estado de Retraction Watch / Crossref",
      audit_completeness: "Integridad de la evidencia",
      audit_numeric: "Paridad numérica en retrotraducción",
      audit_polarity: "Bloqueo de polaridad DETENER / CONTINUAR",
      audit_passed: "Verificado",
      audit_flagged: "Revisión recomendada",
      retraction_status_labels: { clean: "Sin retractaciones", corrected: "Corregido", expression_of_concern: "Expresión de preocupación", retracted: "Retractado", unknown: "No verificado" },
      completeness_labels: { full_text: "Texto completo leído", abstract_only: "Solo resumen (muro de pago)", local_pdf: "Texto completo vía PDF local", unknown: "Solo metadatos básicos" },
      abstract_only_banner: "AVISO DE RESUMEN ÚNICAMENTE: El texto completo está tras un muro de pago editorial. Pregunte a su médico o suba el PDF completo para ver todos los detalles.",
      retraction_tpl: "ADVERTENCIA DE INTEGRIDAD ({status}): Este estudio tiene un aviso de retractación o preocupación. No lo use para decisiones médicas.",
      study_type_label: "Tipo de estudio:",
      people_studied_label: "Personas estudiadas:",
      preclinical_people: "0 pacientes humanos (estudio preclínico de laboratorio)",
      followup_label: "Seguimiento:",
      grade_label: "Certeza (GRADE):",
      review_status_label: "Estado de revisión:",
      hype_check_label: "Titular vs. Realidad del Estudio:",
      study_design_labels: { rct: "ensayo clínico aleatorizado", cohort: "estudio de cohortes", case_control: "estudio de casos y controles", systematic_review: "revisión sistemática", meta_analysis: "metaanálisis", preclinical_animal_or_cell: "estudio preclínico en animales o células", other: "estudio clínico" },
      grade_labels: { high: "Alta", moderate: "Moderada", low: "Baja", very_low: "Muy Baja" },
      status_labels: { ai_draft: "Borrador de IA", clinician_reviewed: "Revisado por Clínico", approved_for_patient_use: "Aprobado para Pacientes", clinician_verified: "Revisado por Clínico" },
      key_takeaways_heading: "Puntos Clave",
      video_heading: "Guion Gráfico Interactivo Paso a Paso",
      video_intro: "Avance a su propio ritmo con diagramas animados, etiquetas claras y subtítulos opcionales.",
      video_captions_label: "Subtítulos",
      guided_prev: "Anterior",
      guided_play: "Reproducir Guion Gráfico",
      guided_pause: "Pausar Guion Gráfico",
      guided_next: "Siguiente",
      guided_captions_on: "Subtítulos: Activos",
      guided_captions_off: "Subtítulos: Ocultos",
      beat_of_tpl: "Escena {n} de {total}",
      aria_beat_rail: "Saltar a una escena",
      aria_visual_canvas: "Marco visual del guion gráfico",
      video_drawer_summary: "Ver, Descargar o Compartir Video (WhatsApp y Sala de Espera)",
      video_download_btn: "Descargar MP4 (WhatsApp / Clínica)",
      video_save_offline_btn: "Guardar Video Sin Conexión",
      video_saved_offline_msg: "Video guardado para ver sin conexión.",
      canvas_lab_models: "Ratones y Tejidos de Laboratorio",
      canvas_human_patients: "Pacientes Humanos",
      canvas_grade_label: "Certeza de la Evidencia (GRADE)",
      canvas_paywall_lock: "Solo Resumen (Muro de Pago)",
      canvas_full_text: "Texto Completo Verificado",
      canvas_out_of_100: "De Cada 100 Personas",
      mechanism_heading: "Cómo Funciona Dentro de Su Cuerpo",
      mechanism_walkthrough_summary: "Explicación en texto paso a paso de este diagrama",
      part_of_tpl: "Parte {n} de {total}",
      time_horizon_label: "Horizonte Temporal:",
      study_horizon_tpl: "Estudio ({followup})",
      horizon_extrapolated_tpl: "La proyección a {label} asume que la tasa constante continúa más allá de {followup} (estimación extrapolada).",
      horizon_observed_tpl: "La estimación a {label} cae dentro de la ventana observada de {followup}.",
      baseline_risk_label: "¿Qué Pasa Si Mi Riesgo Base Es Diferente?",
      baseline_risk_suffix: "de cada 100 sin tratamiento",
      slider_help: "Arrastre o use flechas Izquierda/Derecha para comparar actuar frente a esperar.",
      sonify_btn: "Escuchar Diferencia de Riesgo (Audio)",
      sonify_played_tpl: "Audio reproducido: riesgo esperando ({wait} de 100) y riesgo actuando ({act} de 100, {prevented} prevenidos).",
      icon_array_aria: "Matriz de riesgo clínico de 100 personas. Use flechas para inspeccionar cada persona.",
      live_cell_tpl: "Persona {n} de 100 (Fila {r}, Columna {c}): {label} ({shape}).",
      legend_item_tpl: "<strong>{shape}:</strong> {label} ({count} de 100)",
      table_summary: "Vista en texto y tabla de este gráfico de 100 personas",
      table_caption: "Comparación de riesgo absoluto sobre 100 personas",
      th_category: "Categoría",
      th_shape: "Forma",
      th_count: "Cantidad (de 100)",
      categories: {
        still_occurs: { label: "El evento aún ocurre", shapeName: "Cuadrado" },
        prevented: { label: "Evento prevenido", shapeName: "Rombo" },
        adverse: { label: "Efecto secundario adicional", shapeName: "Triángulo" },
        no_event: { label: "Sin evento en ambos grupos", shapeName: "Círculo" },
      },
      multi_outcome_heading: "Comparación de Beneficios, Vida Diaria y Efectos Secundarios",
      multi_outcome_intro: "Cada fila compara 100 personas con atención estándar frente a 100 personas con el tratamiento.",
      standard_care_bar: "Estándar",
      with_treatment_bar: "Con Tratamiento",
      bigger_picture_heading: "Panorama General: Qué Dicen Revisiones Más Amplias",
      bigger_picture_intro: "Un solo estudio rara vez cuenta toda la historia. Aquí hay revisiones sistemáticas independientes:",
      cohort_heading: "¿Se Incluyó a Personas Como Yo en Este Estudio?",
      cohort_age_label: "Grupo de Edad",
      cohort_sex_label: "Distribución por Sexo",
      cohort_region_label: "Regiones y Ascendencia",
      cohort_exclusions_label: "Quiénes Quedaron Fuera (Exclusiones Clave):",
      mcid_heading: "¿Cuánto Cambiaron las Mediciones — Lo Notaría Usted?",
      mcid_intro: "Cada indicador compara los resultados con la Diferencia Mínima Clínicamente Importante (MCID).",
      mcid_yes: "Supera MCID",
      mcid_no: "Por debajo de MCID",
      mcid_start: "Inicio:",
      mcid_standard: "Estándar:",
      mcid_treatment: "Tratamiento:",
      mcid_ref_label: "Referencia MCID:",
      funding_heading: "¿Quién Financió Este Estudio? (Financiación y Conflictos)",
      funding_coi_summary: "Leer declaración de conflicto de intereses",
      doctor_heading: "Preguntas para Llevar a Su Médico",
      print_checklist_btn: "Imprimir o Guardar Lista para el Médico",
      open_handout_btn: "Abrir Folleto Clínico A4 (con QR)",
      glossary_heading: "Glosario Médico en Lenguaje Sencillo",
      primary_source_label: "Fuente primaria:",
      qr_scan_caption: "Escanee para abrir en su teléfono (funciona sin conexión)",
      teach_back_label: "Comprobación Rápida (Teach-Back):",
      teach_back_ok: "¡Correcto! ",
      teach_back_retry: "Buen intento — repasemos: ",
      audio_unsupported: "La narración por voz no está disponible en este navegador.",
    },
  };

  function uiT() {
    return UI_I18N[state.locale] || UI_I18N.en;
  }

  function localizedIr() {
    const sb = currentBundle().storyboard;
    return (sb && sb.localized_ir) || {};
  }

  function fmt(tpl, vars) {
    return String(tpl).replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? String(vars[k]) : `{${k}}`));
  }

  /* ========================================================================
     1. D3.js 100-Person Icon Array + Time-Horizon Scrubber + Sonification
     ======================================================================== */
  const CATEGORY_META = {
    still_occurs: {
      colorVar: "var(--ms-still-occurs)",
      d3Symbol: () => window.d3.symbolSquare,
    },
    prevented: {
      colorVar: "var(--ms-prevented)",
      d3Symbol: () => window.d3.symbolDiamond,
    },
    adverse: {
      colorVar: "var(--ms-adverse)",
      d3Symbol: () => window.d3.symbolTriangle,
    },
    no_event: {
      colorVar: "var(--ms-no-event)",
      d3Symbol: () => window.d3.symbolCircle,
    },
  };

  function categoryInfo(key) {
    const t = uiT();
    const locCat = (t.categories && t.categories[key]) || UI_I18N.en.categories[key];
    return { ...CATEGORY_META[key], label: locCat.label, shapeName: locCat.shapeName };
  }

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
    const t = uiT();
    const lir = localizedIr();
    const followupWin = lir.followup_window || payload.clinical_ir.followup_window;
    const horizonLabels = lir.horizon_labels || {};
    const observedLabel = fmt(t.study_horizon_tpl, { followup: followupWin });

    const btns = [
      `<button type="button" class="horizon-btn" data-hidx="-1" aria-pressed="${state.activeHorizonIdx === -1}">${escapeHtml(observedLabel)}</button>`,
      ...horizons.map((h, idx) => {
        const lbl = horizonLabels[h.label] || h.label;
        return `<button type="button" class="horizon-btn" data-hidx="${idx}" aria-pressed="${state.activeHorizonIdx === idx}">${escapeHtml(lbl)}</button>`;
      }),
    ];
    els.horizonBar.setAttribute("aria-label", t.aria_horizon_bar || "Choose time horizon");
    els.horizonBar.innerHTML = `<span><strong>${escapeHtml(t.time_horizon_label)}</strong></span>` + btns.join("");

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
          const lbl = (localizedIr().horizon_labels || {})[hz.label] || hz.label;
          const curFollowup = localizedIr().followup_window || payload.clinical_ir.followup_window;
          state.baselineRiskPct = Math.max(2, Math.min(80, hz.control_per_100));
          els.baselineSlider.max = String(Math.max(50, state.baselineRiskPct));
          els.horizonNote.hidden = false;
          els.horizonNote.textContent = hz.is_extrapolated
            ? fmt(uiT().horizon_extrapolated_tpl, { label: lbl, followup: curFollowup })
            : fmt(uiT().horizon_observed_tpl, { label: lbl, followup: curFollowup });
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
    const rawList = payload.clinical_ir.continuous_outcomes || [];
    const lir = localizedIr();
    const locList = Array.isArray(lir.continuous_outcomes) ? lir.continuous_outcomes : [];
    if (!mount || !rawList.length) return;
    const t = uiT();

    mount.innerHTML = rawList
      .map((orig, idx) => {
        const ov = locList[idx] || {};
        const m = { ...orig, ...ov };
        const span = Math.max(0.0001, m.scale_max - m.scale_min);
        const toX = (v) => Math.max(40, Math.min(520, 40 + ((v - m.scale_min) / span) * 480));
        const xBase = toX(m.baseline_value);
        const xCtrl = toX(m.control_end_value);
        const xTx = toX(m.treatment_end_value);
        const badge = m.exceeds_mcid
          ? `<span class="mcid-badge-yes notranslate" translate="no">${escapeHtml(t.mcid_yes)} (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`
          : `<span class="mcid-badge-no notranslate" translate="no">${escapeHtml(t.mcid_no)} (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`;

        const svg = `
          <svg class="mcid-gauge-svg" viewBox="0 0 560 118" role="img" aria-label="${escapeHtml(m.metric_name)}: ${m.baseline_value}, ${m.control_end_value}, ${m.treatment_end_value} ${escapeHtml(m.unit)}." xmlns="http://www.w3.org/2000/svg">
            <title>${escapeHtml(m.metric_name)}</title>
            <line x1="40" y1="58" x2="520" y2="58" stroke="var(--ms-border)" stroke-width="6" stroke-linecap="round"/>
            <line x1="${Math.min(xCtrl, xTx)}" y1="58" x2="${Math.max(xCtrl, xTx)}" y2="58" stroke="var(--ms-prevented)" stroke-width="8"/>
            <circle cx="${xBase}" cy="58" r="7" fill="var(--ms-muted)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xBase}" y="30" text-anchor="middle" fill="var(--ms-fg)" font-size="12" font-weight="700">${escapeHtml(t.mcid_start)} ${m.baseline_value}</text>
            <rect x="${xCtrl - 7}" y="51" width="14" height="14" fill="var(--ms-still-occurs)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xCtrl}" y="94" text-anchor="middle" fill="var(--ms-fg)" font-size="12" font-weight="700">${escapeHtml(t.mcid_standard)} ${m.control_end_value}</text>
            <polygon points="${xTx},46 ${xTx + 10},58 ${xTx},70 ${xTx - 10},58" fill="var(--ms-prevented)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>
            <text x="${xTx}" y="110" text-anchor="middle" fill="var(--ms-prevented)" font-size="12" font-weight="700">${escapeHtml(t.mcid_treatment)} ${m.treatment_end_value} ${escapeHtml(m.unit)}</text>
          </svg>
        `;

        return `
          <article class="mcid-card">
            <h3>${escapeHtml(m.metric_name)} ${badge}</h3>
            ${m.secondary_unit_note ? `<p class="help-text">${escapeHtml(m.secondary_unit_note)}</p>` : ""}
            ${svg}
            <p>${escapeHtml(m.plain_interpretation)}</p>
            ${m.mcid_source_note ? `<p class="help-text">${escapeHtml(t.mcid_ref_label)} ${escapeHtml(m.mcid_source_note)}</p>` : ""}
          </article>
        `;
      })
      .join("");
  }

  function renderMultiOutcomeGrid() {
    const outcomes = payload.clinical_ir.secondary_outcomes || [];
    const lir = localizedIr();
    const locList = Array.isArray(lir.secondary_outcomes) ? lir.secondary_outcomes : [];
    if (!els.multiOutcomeGrid || !outcomes.length) return;
    const t = uiT();

    els.multiOutcomeGrid.innerHTML = outcomes
      .map((orig, idx) => {
        const o = { ...orig, ...(locList[idx] || {}) };
        const txClass = o.domain === "side_effect" ? "mini-bar-fill-harm" : "mini-bar-fill-tx";
        const domLabel = o.domain_label || o.domain.replace(/_/g, " ");
        return `
          <article class="mini-outcome-card">
            <h3>${escapeHtml(o.label)}</h3>
            <p class="help-text">${escapeHtml(o.time_frame)} | ${escapeHtml(domLabel)}</p>
            <div class="mini-bar-pair" role="img" aria-label="${escapeHtml(o.label)}: ${o.control_per_100}/100 vs ${o.treatment_per_100}/100.">
              <div class="mini-bar-row">
                <span>${escapeHtml(t.standard_care_bar)}</span>
                <div class="mini-bar-track"><div class="mini-bar-fill-ctrl" style="inline-size:${o.control_per_100}%"></div></div>
                <strong>${o.control_per_100} / 100</strong>
              </div>
              <div class="mini-bar-row">
                <span>${escapeHtml(t.with_treatment_bar)}</span>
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
    els.liveCell.textContent = fmt(uiT().sonify_played_tpl, {
      wait: waitRisk,
      act: actRisk,
      prevented: counts.prevented,
    });
  }

  function renderIconArrayD3(ctrlPer100) {
    const { cells, counts } = computeIconCells(ctrlPer100);
    const cellSize = 30;
    const pad = 16;
    const size = cellSize * 10 + pad * 2;
    const durationMs = isReducedMotion() ? 0 : 450;
    const isRtl = document.documentElement.dir === "rtl";
    const visualCol = (c) => (isRtl ? 9 - c : c);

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
              .attr("transform", (d) => `translate(${pad + visualCol(d.col) * cellSize + cellSize / 2}, ${pad + d.row * cellSize + cellSize / 2})`)
              .attr("stroke", "var(--ms-stroke-strong)")
              .attr("stroke-width", 1.5)
              .attr("d", (d) => symbolGen.type(categoryInfo(d.category).d3Symbol())())
              .attr("fill", (d) => categoryInfo(d.category).colorVar),
          (update) =>
            update.call((sel) =>
              sel
                .transition()
                .duration(durationMs)
                .ease(window.d3.easeCubicInOut)
                .attr("transform", (d) => `translate(${pad + visualCol(d.col) * cellSize + cellSize / 2}, ${pad + d.row * cellSize + cellSize / 2})`)
                .attr("d", (d) => symbolGen.type(categoryInfo(d.category).d3Symbol())())
                .attr("fill", (d) => categoryInfo(d.category).colorVar)
            )
        )
        .classed("icon-cell-focused", (d) => d.id === state.focusedCellIndex)
        .attr("data-person-id", (d) => d.id);
    } else {
      els.d3Svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
      els.d3Svg.innerHTML = cells
        .map((d) => {
          const cx = pad + visualCol(d.col) * cellSize + cellSize / 2;
          const cy = pad + d.row * cellSize + cellSize / 2;
          const fill = categoryInfo(d.category).colorVar;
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

    const t = uiT();
    const order = ["still_occurs", "prevented", "adverse", "no_event"];
    els.iconLegend.innerHTML = order
      .filter((k) => k !== "adverse" || counts[k] > 0)
      .map((k) => {
        const m = categoryInfo(k);
        return `<span class="legend-item">${fmt(t.legend_item_tpl, { shape: escapeHtml(m.shapeName), label: escapeHtml(m.label), count: counts[k] })}</span>`;
      })
      .join("");

    els.tableBody.innerHTML = order
      .map((k) => {
        const m = categoryInfo(k);
        return `<tr><td>${escapeHtml(m.label)}</td><td>${escapeHtml(m.shapeName)}</td><td>${counts[k]} / 100</td></tr>`;
      })
      .join("");

    announceFocusedCell(cells);
  }

  function announceFocusedCell(cells) {
    const cell = cells[state.focusedCellIndex];
    if (!cell) return;
    const meta = categoryInfo(cell.category);
    els.liveCell.textContent = fmt(uiT().live_cell_tpl, {
      n: cell.personNumber,
      r: cell.row + 1,
      c: cell.col + 1,
      label: meta.label,
      shape: meta.shapeName,
    });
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

    els.stageKicker.textContent = fmt(uiT().part_of_tpl, { n: safeIdx + 1, total: sb.acts.length });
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
      els.captionStrip.textContent = uiT().audio_unsupported;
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
  function stopGuidedPlayer() {
    state.guidedPlaying = false;
    if (state.guidedTimer) {
      clearTimeout(state.guidedTimer);
      state.guidedTimer = null;
    }
    if ("speechSynthesis" in window && !state.speaking) {
      window.speechSynthesis.cancel();
    }
    if (els.guidedPlayBtn) {
      els.guidedPlayBtn.setAttribute("aria-pressed", "false");
      els.guidedPlayBtn.textContent = uiT().guided_play;
    }
  }

  function buildStoryboardBeats() {
    const t = uiT();
    const lir = localizedIr();
    const cir = payload.clinical_ir;
    const sb = currentBundle().storyboard;
    const acts = sb.acts || [];
    const mech = (lir.mechanism_diagram && lir.mechanism_diagram.nodes && lir.mechanism_diagram) || cir.mechanism_diagram;
    const mechNodes = (mech && mech.nodes) || [];
    const actions = sb.patient_actions || [];
    const kindMap = {
      mechanism_diagram: "mechanism_step",
      cohort_card: "cohort_spotlight",
      icon_array_100: "icon_array_compare",
      harms_grade_meter: "harms_grade_meter",
      action_checklist: "action_panel",
    };

    const beats = [];
    acts.forEach((act, actIdx) => {
      const explicit = Array.isArray(act.beats) ? act.beats : [];
      if (explicit.length > 0) {
        explicit.forEach((b) => {
          beats.push({
            actIdx,
            actKey: act.act_key,
            actTitle: act.heading_easy_read,
            visualKind: b.visual_kind || kindMap[act.visual_type] || "action_panel",
            spatialLabel: b.spatial_label,
            spokenLine: b.spoken_line,
            highlightIndex: Number.isFinite(b.highlight_index) ? b.highlight_index : 0,
            uspPictogramId: b.usp_pictogram_id || act.usp_pictogram_id,
          });
        });
        return;
      }

      const vKind = kindMap[act.visual_type] || "action_panel";
      const bullets = act.easy_read_bullets && act.easy_read_bullets.length ? act.easy_read_bullets : act.plain_paragraphs;
      if (vKind === "mechanism_step" && mechNodes.length > 0) {
        mechNodes.forEach((node, nIdx) => {
          const spoken = bullets[nIdx] || `${node.title}: ${node.detail}`;
          beats.push({
            actIdx,
            actKey: act.act_key,
            actTitle: act.heading_easy_read,
            visualKind: "mechanism_step",
            spatialLabel: node.title,
            spokenLine: spoken,
            highlightIndex: nIdx,
            uspPictogramId: act.usp_pictogram_id,
          });
        });
      } else if (vKind === "action_panel" && actions.length > 0) {
        actions.forEach((aItem, aIdx) => {
          beats.push({
            actIdx,
            actKey: act.act_key,
            actTitle: act.heading_easy_read,
            visualKind: "action_panel",
            spatialLabel: aItem.polarity.replace(/_/g, " "),
            spokenLine: aItem.easy_read_text || aItem.plain_text,
            highlightIndex: aIdx,
            uspPictogramId: aItem.usp_pictogram_id || act.usp_pictogram_id,
            polarity: aItem.polarity,
          });
        });
      } else {
        bullets.forEach((line, bIdx) => {
          beats.push({
            actIdx,
            actKey: act.act_key,
            actTitle: act.heading_easy_read,
            visualKind: vKind,
            spatialLabel: act.heading_easy_read,
            spokenLine: line,
            highlightIndex: bIdx,
            uspPictogramId: act.usp_pictogram_id,
          });
        });
      }
    });
    if (!beats.length) {
      beats.push({
        actIdx: 0,
        actKey: "overview",
        actTitle: sb.title_easy_read || t.video_heading,
        visualKind: "cohort_spotlight",
        spatialLabel: sb.title_easy_read,
        spokenLine: (sb.key_takeaways || [])[0] || sb.title_plain,
        highlightIndex: 0,
        uspPictogramId: "general_instruction",
      });
    }
    return beats;
  }

  function trimCanvasLabel(text, maxUnits) {
    let used = 0;
    let out = "";
    for (const ch of String(text || "").trim()) {
      const code = ch.codePointAt(0) || 0;
      const u = code >= 0x2e80 && !(code >= 0xfb50 && code <= 0xfeff) ? 2 : 1;
      if (used + u > maxUnits) {
        out += "…";
        break;
      }
      out += ch;
      used += u;
    }
    return out;
  }

  function renderBeatVisualCanvas(beat) {
    const t = uiT();
    const lir = localizedIr();
    const cir = payload.clinical_ir;
    const isRtl = document.documentElement.dir === "rtl";
    const svgDir = isRtl ? "rtl" : "ltr";

    if (beat.visualKind === "mechanism_step") {
      const mech = (lir.mechanism_diagram && lir.mechanism_diagram.nodes && lir.mechanism_diagram) || cir.mechanism_diagram;
      const nodes = (mech && mech.nodes) || [];
      if (nodes.length > 0) {
        const count = Math.min(4, nodes.length);
        const boxW = 144;
        const gap = 20;
        const padX = 14;
        const totalW = padX * 2 + count * boxW + (count - 1) * gap;
        const activeIdx = Math.max(0, Math.min(count - 1, beat.highlightIndex));
        let inner = `<defs><marker id="sb-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="var(--ms-accent)"/></marker></defs>`;
        for (let i = 0; i < count; i++) {
          const n = nodes[i];
          const x = isRtl ? totalW - padX - (i + 1) * boxW - i * gap : padX + i * (boxW + gap);
          const textX = isRtl ? x + boxW - 10 : x + 10;
          const isAct = i === activeIdx;
          const op = isAct ? "1" : i < activeIdx ? "0.62" : "0.4";
          const stroke = isAct ? "var(--ms-accent)" : "var(--ms-border)";
          const sw = isAct ? "3.5" : "1.5";
          const hdrFill = isAct ? "var(--ms-accent)" : "var(--ms-surface-alt)";
          const hdrTxt = isAct ? "var(--ms-accent-fg)" : "var(--ms-fg)";
          inner += `<g opacity="${op}">` +
            `<rect x="${x}" y="12" width="${boxW}" height="96" rx="10" fill="var(--ms-surface)" stroke="${stroke}" stroke-width="${sw}"/>` +
            `<rect x="${x}" y="12" width="${boxW}" height="24" rx="8" fill="${hdrFill}"/>` +
            `<text x="${textX}" y="28" text-anchor="start" fill="${hdrTxt}" font-size="12" font-weight="700">${i + 1}. ${escapeHtml(trimCanvasLabel(n.title, 14))}</text>` +
            `<text x="${textX}" y="58" text-anchor="start" fill="var(--ms-fg)" font-size="11.5" font-weight="600">${escapeHtml(trimCanvasLabel(isAct ? beat.spatialLabel : n.detail, 18))}</text>` +
            `</g>`;
          if (i < count - 1) {
            const ax1 = isRtl ? x - 3 : x + boxW + 3;
            const ax2 = isRtl ? x - gap + 5 : x + boxW + gap - 5;
            const eStroke = i < activeIdx ? "var(--ms-accent)" : "var(--ms-border)";
            inner += `<line x1="${ax1}" y1="60" x2="${ax2}" y2="60" stroke="${eStroke}" stroke-width="2.5" marker-end="url(#sb-arrow)"/>`;
          }
        }
        return `<svg viewBox="0 0 ${totalW} 120" direction="${svgDir}" aria-hidden="true">${inner}</svg>`;
      }
    }

    if (beat.visualKind === "cohort_spotlight") {
      const n = cir.sample_size_total;
      const isZero = n === 0;
      const leftColor = isZero ? "#fef3c7" : "var(--ms-surface-alt)";
      const leftText = isZero ? "#451a03" : "var(--ms-fg)";
      const leftBorder = isZero ? "#b45309" : "var(--ms-accent)";
      const box1X = isRtl ? 330 : 14;
      const box2X = isRtl ? 14 : 330;
      const tx1 = box1X + 148;
      const tx2 = box2X + 148;
      const studyVal = (lir.study_design_label || t.study_design_labels[cir.study_design] || cir.study_design);
      const rightLabel = isZero ? t.canvas_lab_models : trimCanvasLabel(studyVal, 26);
      return `<svg viewBox="0 0 640 132" direction="${svgDir}" aria-hidden="true">` +
        `<rect x="${box1X}" y="10" width="296" height="112" rx="12" fill="${leftColor}" stroke="${leftBorder}" stroke-width="2.5"/>` +
        `<text x="${tx1}" y="60" text-anchor="middle" fill="${leftText}" font-size="38" font-weight="800">${n}</text>` +
        `<text x="${tx1}" y="92" text-anchor="middle" fill="${leftText}" font-size="14" font-weight="700">${escapeHtml(trimCanvasLabel(t.canvas_human_patients, 26))}</text>` +
        `<rect x="${box2X}" y="10" width="296" height="112" rx="12" fill="var(--ms-surface-alt)" stroke="var(--ms-accent)" stroke-width="2.5"/>` +
        `<text x="${tx2}" y="54" text-anchor="middle" fill="var(--ms-accent)" font-size="15" font-weight="700">${escapeHtml(trimCanvasLabel(beat.spatialLabel, 28))}</text>` +
        `<text x="${tx2}" y="86" text-anchor="middle" fill="var(--ms-fg)" font-size="13.5" font-weight="600">${escapeHtml(trimCanvasLabel(rightLabel, 28))}</text>` +
        `</svg>`;
    }

    if (beat.visualKind === "icon_array_compare") {
      const po = cir.primary_outcome;
      const arr = po.icon_array_100;
      const tx = arr.treatment_events_per_denom;
      const ctrl = arr.control_events_per_denom;
      const prevented = Math.max(0, ctrl - tx);
      const adv = arr.adverse_events_per_denom || 0;
      const gridX = isRtl ? 410 : 18;
      const cardX = isRtl ? 18 : 220;
      let dots = "";
      for (let i = 0; i < 100; i++) {
        const r = Math.floor(i / 10);
        const c = i % 10;
        const visC = isRtl ? 9 - c : c;
        const cx = gridX + visC * 16 + 8;
        const cy = 10 + r * 14 + 7;
        let fill = "var(--ms-no-event)";
        if (i < tx) fill = "var(--ms-still-occurs)";
        else if (i < tx + prevented) fill = "var(--ms-prevented)";
        else if (i < tx + prevented + adv) fill = "var(--ms-adverse)";
        dots += `<circle cx="${cx}" cy="${cy}" r="5" fill="${fill}" stroke="var(--ms-stroke-strong)" stroke-width="0.8"/>`;
      }
      const cCenter = cardX + 190;
      return `<svg viewBox="0 0 640 160" direction="${svgDir}" aria-hidden="true">` +
        dots +
        `<rect x="${cardX}" y="14" width="380" height="132" rx="12" fill="var(--ms-surface-alt)" stroke="var(--ms-border)" stroke-width="2"/>` +
        `<text x="${cCenter}" y="52" text-anchor="middle" fill="var(--ms-fg)" font-size="15" font-weight="700">${escapeHtml(trimCanvasLabel(t.canvas_out_of_100, 26))}</text>` +
        `<text x="${cCenter}" y="94" text-anchor="middle" fill="var(--ms-accent)" font-size="30" font-weight="800">${tx} vs ${ctrl}</text>` +
        `<text x="${cCenter}" y="124" text-anchor="middle" fill="var(--ms-fg)" font-size="13.5" font-weight="600">${escapeHtml(trimCanvasLabel(beat.spatialLabel, 34))}</text>` +
        `</svg>`;
    }

    if (beat.visualKind === "harms_grade_meter") {
      const levels = ["very_low", "low", "moderate", "high"];
      const activeLv = levels.indexOf(cir.grade_certainty);
      const isPaywall = cir.evidence_completeness === "abstract_only";
      let bars = "";
      for (let i = 0; i < 4; i++) {
        const bx = isRtl ? 468 - i * 148 : 24 + i * 148;
        const lvKey = levels[i];
        const lvTxt = (lir.grade_label && i === activeLv ? lir.grade_label : (t.grade_labels && t.grade_labels[lvKey]) || lvKey);
        const on = i === activeLv;
        bars += `<rect x="${bx}" y="38" width="136" height="40" rx="8" fill="${on ? "var(--ms-accent)" : "var(--ms-surface-alt)"}" stroke="${on ? "var(--ms-accent)" : "var(--ms-border)"}" stroke-width="2"/>` +
          `<text x="${bx + 68}" y="63" text-anchor="middle" fill="${on ? "var(--ms-accent-fg)" : "var(--ms-fg)"}" font-size="13" font-weight="700">${escapeHtml(trimCanvasLabel(lvTxt, 14))}</text>`;
      }
      const badgeFill = isPaywall ? "#fef3c7" : "var(--ms-prevented)";
      const badgeTxt = isPaywall ? "#451a03" : "var(--ms-accent-fg)";
      const badgeBorder = isPaywall ? "#b45309" : "var(--ms-prevented)";
      const badgeLabel = isPaywall ? t.canvas_paywall_lock : t.canvas_full_text;
      return `<svg viewBox="0 0 640 144" direction="${svgDir}" aria-hidden="true">` +
        `<text x="320" y="24" text-anchor="middle" fill="var(--ms-fg)" font-size="14" font-weight="700">${escapeHtml(trimCanvasLabel(t.canvas_grade_label, 38))}</text>` +
        bars +
        `<rect x="64" y="92" width="512" height="38" rx="19" fill="${badgeFill}" stroke="${badgeBorder}" stroke-width="2"/>` +
        `<text x="320" y="116" text-anchor="middle" fill="${badgeTxt}" font-size="13.5" font-weight="700">${escapeHtml(trimCanvasLabel(badgeLabel, 44))}</text>` +
        `</svg>`;
    }

    const picSvg = getPictogramSvg(beat.uspPictogramId);
    const pol = beat.polarity || "";
    const stripe =
      pol === "STOP_OR_AVOID"
        ? "var(--ms-still-occurs)"
        : pol === "CONTINUE_OR_START"
          ? "var(--ms-prevented)"
          : pol === "SEEK_URGENT_CARE"
            ? "var(--ms-adverse)"
            : "var(--ms-accent)";
    return `<div class="guided-action-frame" style="border-inline-start: 6px solid ${stripe}; padding-inline-start: 0.9rem; display: flex; align-items: center; gap: 0.9rem; flex-wrap: wrap;">` +
      `<div class="pictogram-svg-slot" aria-hidden="true">${picSvg}</div>` +
      `<div style="flex: 1 1 14rem; min-inline-size: 0;">` +
      `<strong style="color: var(--ms-accent); display: block; margin-block-end: 0.25rem;">${escapeHtml(beat.spatialLabel)}</strong>` +
      `<p style="margin: 0; font-weight: 600;">${escapeHtml(beat.spokenLine)}</p>` +
      `</div></div>`;
  }

  function renderVideoSection() {
    const t = uiT();
    const beats = buildStoryboardBeats();
    if (!beats.length) return;

    if (els.videoHeading) els.videoHeading.textContent = t.video_heading;
    if (els.videoIntro) els.videoIntro.textContent = t.video_intro;
    if (els.guidedPrevBtn) els.guidedPrevBtn.textContent = t.guided_prev;
    if (els.guidedNextBtn) els.guidedNextBtn.textContent = t.guided_next;
    if (els.guidedPlayBtn) {
      els.guidedPlayBtn.textContent = state.guidedPlaying ? t.guided_pause : t.guided_play;
      els.guidedPlayBtn.setAttribute("aria-pressed", String(state.guidedPlaying));
    }
    if (els.guidedCaptionsBtn) {
      els.guidedCaptionsBtn.textContent = state.guidedCaptionsVisible ? t.guided_captions_on : t.guided_captions_off;
      els.guidedCaptionsBtn.setAttribute("aria-pressed", String(state.guidedCaptionsVisible));
    }
    if (els.videoDrawerSummary) els.videoDrawerSummary.textContent = t.video_drawer_summary;
    if (els.downloadVideoBtn) els.downloadVideoBtn.textContent = t.video_download_btn;
    if (els.saveOfflineVideoBtn) els.saveOfflineVideoBtn.textContent = t.video_save_offline_btn;

    const videoRel = (payload.video_files || {})[state.locale];
    const vttMap = payload.video_vtt_files || {};
    if (els.videoDrawer && els.videoEl) {
      if (videoRel) {
        els.videoDrawer.hidden = false;
        if (els.videoMp4Wrap) els.videoMp4Wrap.hidden = false;
        if (els.downloadVideoBtn) els.downloadVideoBtn.setAttribute("href", videoRel);
        const desiredVtt = vttMap[state.locale] || (() => {
          const manifests = payload.audio_manifests || {};
          const locM = manifests[state.locale];
          const trackMeta = locM && locM.tracks && (locM.tracks.easy_read || locM.tracks.plain);
          return trackMeta && trackMeta.vtt_file ? trackMeta.vtt_file : "";
        })();
        if (els.videoEl.getAttribute("src") !== videoRel || (els.videoVttEl && (els.videoVttEl.getAttribute("src") || "") !== desiredVtt)) {
          els.videoEl.setAttribute("src", videoRel);
          if (els.videoVttEl) {
            if (desiredVtt) {
              els.videoVttEl.setAttribute("src", desiredVtt);
            } else {
              els.videoVttEl.removeAttribute("src");
            }
            els.videoVttEl.setAttribute("srclang", state.locale);
            els.videoVttEl.setAttribute("label", t.video_captions_label);
          }
          els.videoEl.load();
        }
      } else {
        els.videoDrawer.hidden = true;
        els.videoEl.removeAttribute("src");
      }
    }

    const idx = Math.max(0, Math.min(beats.length - 1, state.guidedSlideIndex));
    state.guidedSlideIndex = idx;
    const beat = beats[idx];

    if (els.guidedKicker) {
      els.guidedKicker.textContent = fmt(t.beat_of_tpl, { n: idx + 1, total: beats.length });
    }
    if (els.guidedBeatRail) {
      els.guidedBeatRail.setAttribute("aria-label", t.aria_beat_rail);
      els.guidedBeatRail.innerHTML = beats
        .map(
          (b, bIdx) =>
            `<button type="button" class="guided-beat-dot" data-beat-idx="${bIdx}" aria-current="${
              bIdx === idx ? "step" : "false"
            }" aria-label="${escapeHtml(fmt(t.beat_of_tpl, { n: bIdx + 1, total: beats.length }) + ": " + b.spatialLabel)}">${
              bIdx + 1
            }</button>`
        )
        .join("");
      els.guidedBeatRail.querySelectorAll(".guided-beat-dot").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.guidedSlideIndex = Number(btn.getAttribute("data-beat-idx")) || 0;
          if (state.guidedPlaying) {
            if (state.guidedTimer) clearTimeout(state.guidedTimer);
            stepGuidedPlayLoop();
          } else {
            renderVideoSection();
          }
        });
      });
    }
    if (els.guidedVisualCanvas) {
      els.guidedVisualCanvas.setAttribute("aria-label", `${t.aria_visual_canvas}: ${beat.spatialLabel}`);
      els.guidedVisualCanvas.innerHTML = renderBeatVisualCanvas(beat);
    }
    if (els.guidedTitle) {
      els.guidedTitle.textContent = beat.actTitle;
    }
    if (els.guidedText) {
      els.guidedText.innerHTML = `<p style="margin-block-end:0.35rem;font-weight:700;">${escapeHtml(beat.spatialLabel)}</p>`;
    }
    if (els.guidedCaption) {
      els.guidedCaption.hidden = !state.guidedCaptionsVisible;
      els.guidedCaption.textContent = beat.spokenLine;
    }
    if (els.guidedProgressFill) {
      els.guidedProgressFill.style.inlineSize = `${Math.round(((idx + 1) / beats.length) * 100)}%`;
    }
  }

  function stepGuidedPlayLoop() {
    if (!state.guidedPlaying) return;
    const beats = buildStoryboardBeats();
    if (!beats.length) {
      stopGuidedPlayer();
      return;
    }
    renderVideoSection();
    const beat = beats[state.guidedSlideIndex];
    const spoken = beat.spokenLine || beat.spatialLabel;
    const rate = Number(els.rateSelect && els.rateSelect.value) || 1.0;
    const isCjk = /^(zh|ja)/i.test(state.locale || "");
    const fallbackMs = Math.round(
      Math.max(2600, (spoken.length / (isCjk ? 8.5 : 16.0)) * 1000) / rate
    );

    const advanceNext = () => {
      if (!state.guidedPlaying) return;
      if (state.guidedSlideIndex >= beats.length - 1) {
        stopGuidedPlayer();
        return;
      }
      state.guidedSlideIndex += 1;
      stepGuidedPlayLoop();
    };

    if ("speechSynthesis" in window && typeof SpeechSynthesisUtterance === "function") {
      try {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(spoken);
        utter.lang = state.locale;
        utter.rate = rate;
        utter.onend = () => {
          if (state.guidedPlaying) {
            state.guidedTimer = setTimeout(advanceNext, 550);
          }
        };
        utter.onerror = () => {
          if (state.guidedPlaying) {
            state.guidedTimer = setTimeout(advanceNext, fallbackMs);
          }
        };
        window.speechSynthesis.speak(utter);
        return;
      } catch (_) {}
    }
    state.guidedTimer = setTimeout(advanceNext, fallbackMs);
  }

  function applyUiChromeLocalization() {
    const t = uiT();
    const lir = localizedIr();
    const cir = payload.clinical_ir;

    document.title = `${lir.title || currentBundle().storyboard.title_plain} — ${t.title_suffix}`;

    if (els.skipLink) els.skipLink.textContent = t.skip_link;
    if (els.toolbar) els.toolbar.setAttribute("aria-label", t.toolbar_aria);
    if (els.audioDock) els.audioDock.setAttribute("aria-label", t.aria_audio_dock || t.toolbar_aria);
    if (els.lblLocale) els.lblLocale.textContent = t.locale_label;
    if (els.localeSelect) {
      els.localeSelect.setAttribute("aria-label", t.aria_locale || "Choose language");
      Array.from(els.localeSelect.options).forEach((opt) => {
        opt.textContent = (t.locale_names && t.locale_names[opt.value]) || opt.value;
      });
    }
    if (els.lblUnits) els.lblUnits.textContent = t.units_label;
    if (els.unitSelect) els.unitSelect.setAttribute("aria-label", t.aria_units || "Choose laboratory units");
    if (els.unitOptSi) els.unitOptSi.textContent = t.unit_si;
    if (els.unitOptUs) els.unitOptUs.textContent = t.unit_us;
    if (els.easyReadBtn) els.easyReadBtn.textContent = t.easy_read;
    if (els.dyslexiaBtn) els.dyslexiaBtn.textContent = t.dyslexia_spacing;
    if (els.motionBtn) els.motionBtn.textContent = t.reduce_motion;
    if (els.lblFont) els.lblFont.textContent = t.font_label;
    if (els.fontSelect) els.fontSelect.setAttribute("aria-label", t.aria_font || "Choose typeface");
    if (els.fontOptSystem) els.fontOptSystem.textContent = t.font_system;
    if (els.fontOptAtkinson) els.fontOptAtkinson.textContent = t.font_atkinson;
    if (els.fontOptLexend) els.fontOptLexend.textContent = t.font_lexend;
    if (els.lblTheme) els.lblTheme.textContent = t.theme_label;
    if (els.themeSelect) els.themeSelect.setAttribute("aria-label", t.aria_theme || "Choose background contrast theme");
    if (els.themeOptCream) els.themeOptCream.textContent = t.theme_cream;
    if (els.themeOptBlue) els.themeOptBlue.textContent = t.theme_blue;
    if (els.themeOptHc) els.themeOptHc.textContent = t.theme_hc;
    if (els.readAloudBtn) els.readAloudBtn.textContent = t.listen_btn;
    if (els.lblSpeed) els.lblSpeed.textContent = t.speed_label;
    if (els.rateSelect) els.rateSelect.setAttribute("aria-label", t.aria_speed || "Audio reading speed");

    if (els.abstractBanner) {
      els.abstractBanner.textContent = t.abstract_only_banner;
      els.abstractBanner.setAttribute("aria-label", t.aria_abstract_banner || "Abstract-only evidence notice");
    }
    if (els.metaStrip) els.metaStrip.setAttribute("aria-label", t.aria_meta_strip || "Study overview");
    if (els.hypeCallout) els.hypeCallout.setAttribute("aria-label", t.aria_hype_callout || "Headline versus study reality check");
    if (els.unitBadges) {
      els.unitBadges.classList.add("notranslate");
      els.unitBadges.setAttribute("aria-label", t.aria_unit_badges || "Converted clinical laboratory values");
    }
    if (els.guidedStage) els.guidedStage.setAttribute("aria-label", t.aria_guided_stage || "Interactive step-by-step visual player");
    if (els.storySection) els.storySection.setAttribute("aria-label", t.aria_story_section || "Interactive five-part patient story");
    if (els.stickyVisualStage) els.stickyVisualStage.setAttribute("aria-label", t.aria_visual_stage || "Interactive risk and evidence visualization");
    if (els.retractionBanner) {
      els.retractionBanner.textContent = fmt(t.retraction_tpl, {
        status: String(cir.retraction.status || "").toUpperCase(),
      });
    }

    if (els.lblStudyType) els.lblStudyType.textContent = t.study_type_label;
    if (els.valStudyType) {
      els.valStudyType.textContent =
        lir.study_design_label ||
        t.study_design_labels[cir.study_design] ||
        String(cir.study_design || "").replace(/_/g, " ");
    }
    if (els.lblPeopleStudied) els.lblPeopleStudied.textContent = t.people_studied_label;
    if (els.valPeopleStudied) {
      els.valPeopleStudied.textContent =
        cir.sample_size_total === 0 ? t.preclinical_people : String(cir.sample_size_total);
    }
    if (els.lblFollowup) els.lblFollowup.textContent = t.followup_label;
    if (els.valFollowup) els.valFollowup.textContent = lir.followup_window || cir.followup_window;
    if (els.lblGrade) els.lblGrade.textContent = t.grade_label;
    if (els.valGrade) {
      els.valGrade.textContent =
        lir.grade_label ||
        t.grade_labels[cir.grade_certainty] ||
        String(cir.grade_certainty || "").replace(/_/g, " ");
    }
    if (els.lblReviewStatus) els.lblReviewStatus.textContent = t.review_status_label;
    if (els.valReviewStatus) {
      els.valReviewStatus.textContent =
        t.status_labels[cir.review_status] ||
        lir.review_status_label ||
        String(cir.review_status || "").replace(/_/g, " ");
    }
    if (els.lblHypeCheck) els.lblHypeCheck.textContent = t.hype_check_label;
    if (els.valHypeCheck) els.valHypeCheck.textContent = lir.news_hype_delta || cir.news_hype_delta || "";

    if (els.mechanismHeading) els.mechanismHeading.textContent = t.mechanism_heading;
    if (els.mechanismWalkthroughSummary) {
      els.mechanismWalkthroughSummary.textContent = t.mechanism_walkthrough_summary;
    }
    if (els.mechanismSvgWrap) {
      els.mechanismSvgWrap.setAttribute("tabindex", "0");
      els.mechanismSvgWrap.setAttribute("role", "region");
      els.mechanismSvgWrap.setAttribute("aria-labelledby", "mechanism-heading");
      const lm = lir.mechanism_diagram;
      if (lm && lm.inline_svg) {
        els.mechanismSvgWrap.innerHTML = lm.inline_svg;
        if (els.mechanismAccessibleDesc) {
          els.mechanismAccessibleDesc.textContent = lm.accessible_description || initialMechanismDesc;
        }
        if (els.mechanismNodeList && Array.isArray(lm.nodes)) {
          els.mechanismNodeList.innerHTML = lm.nodes
            .map((n) => `<li><strong>${escapeHtml(n.title)}:</strong> ${escapeHtml(n.detail)}</li>`)
            .join("");
        }
      } else {
        els.mechanismSvgWrap.innerHTML = initialMechanismSvgHtml;
        if (els.mechanismAccessibleDesc) els.mechanismAccessibleDesc.textContent = initialMechanismDesc;
        if (els.mechanismNodeList) els.mechanismNodeList.innerHTML = initialMechanismNodesHtml;
      }
    }

    if (els.lblBaselineRisk) els.lblBaselineRisk.textContent = t.baseline_risk_label;
    if (els.lblBaselineSuffix) els.lblBaselineSuffix.textContent = t.baseline_risk_suffix;
    if (els.sliderHelp) els.sliderHelp.textContent = t.slider_help;
    if (els.sonifyBtn) els.sonifyBtn.textContent = t.sonify_btn;
    if (els.d3Svg) els.d3Svg.setAttribute("aria-label", t.icon_array_aria);
    if (els.tableSummary) els.tableSummary.textContent = t.table_summary;
    if (els.tableCaption) els.tableCaption.textContent = t.table_caption;
    if (els.thOutcomeCat) els.thOutcomeCat.textContent = t.th_category;
    if (els.thShapeMarker) els.thShapeMarker.textContent = t.th_shape;
    if (els.thCount100) els.thCount100.textContent = t.th_count;

    if (els.multiOutcomeHeading) els.multiOutcomeHeading.textContent = t.multi_outcome_heading;
    if (els.multiOutcomeIntro) els.multiOutcomeIntro.textContent = t.multi_outcome_intro;

    if (els.biggerPictureHeading) els.biggerPictureHeading.textContent = t.bigger_picture_heading;
    if (els.biggerPictureIntro) els.biggerPictureIntro.textContent = t.bigger_picture_intro;
    if (els.evidenceList) {
      if (Array.isArray(lir.higher_level_evidence) && lir.higher_level_evidence.length) {
        els.evidenceList.innerHTML = lir.higher_level_evidence
          .map(
            (ev) =>
              `<li><strong>${escapeHtml(ev.source)}${ev.year ? ` (${escapeHtml(ev.year)})` : ""}:</strong> <a href="${escapeHtml(ev.url)}" rel="noopener noreferrer">${escapeHtml(ev.title)}</a>${ev.plain_context_note ? ` — ${escapeHtml(ev.plain_context_note)}` : ""}</li>`
          )
          .join("");
      } else {
        els.evidenceList.innerHTML = initialEvidenceListHtml;
      }
    }

    if (els.cohortHeading) els.cohortHeading.textContent = t.cohort_heading;
    if (els.lblCohortAge) els.lblCohortAge.textContent = t.cohort_age_label;
    if (els.lblCohortSex) els.lblCohortSex.textContent = t.cohort_sex_label;
    if (els.lblCohortRegion) els.lblCohortRegion.textContent = t.cohort_region_label;
    if (els.lblCohortExclusions) els.lblCohortExclusions.textContent = t.cohort_exclusions_label;
    if (cir.cohort_demographics) {
      const lcd = lir.cohort_demographics || {};
      if (els.valCohortAge) els.valCohortAge.textContent = lcd.age_summary || cir.cohort_demographics.age_summary;
      if (els.valCohortSex) els.valCohortSex.textContent = lcd.sex_breakdown || cir.cohort_demographics.sex_breakdown;
      if (els.valCohortRegion) {
        els.valCohortRegion.textContent = lcd.region_and_ancestry || cir.cohort_demographics.region_and_ancestry;
      }
      if (els.valCohortAsian) {
        els.valCohortAsian.textContent =
          lcd.asian_representation_note || cir.cohort_demographics.asian_representation_note || "";
      }
      if (els.cohortExclusionsList) {
        if (Array.isArray(lcd.top_exclusions)) {
          els.cohortExclusionsList.innerHTML = lcd.top_exclusions.map((x) => `<li>${escapeHtml(x)}</li>`).join("");
        } else {
          els.cohortExclusionsList.innerHTML = initialCohortExclusionsHtml;
        }
      }
    }

    if (els.mcidHeading) els.mcidHeading.textContent = t.mcid_heading;
    if (els.mcidIntro) els.mcidIntro.textContent = t.mcid_intro;

    if (els.fundingHeading) els.fundingHeading.textContent = t.funding_heading;
    if (cir.funding_and_coi) {
      const lf = lir.funding_and_coi || {};
      if (els.valFundingSummary) {
        els.valFundingSummary.textContent = lf.plain_funding_summary || cir.funding_and_coi.plain_funding_summary;
      }
      if (els.fundingCoiSummary) els.fundingCoiSummary.textContent = t.funding_coi_summary;
      if (els.valFundingCoi) {
        els.valFundingCoi.textContent = lf.coi_statement || cir.funding_and_coi.coi_statement || "";
      }
    }

    if (els.doctorHeading) els.doctorHeading.textContent = t.doctor_heading;
    if (els.printBtn) els.printBtn.textContent = t.print_checklist_btn;
    if (els.handoutLink) {
      els.handoutLink.textContent = t.open_handout_btn;
      els.handoutLink.setAttribute("href", (payload.handout_files && payload.handout_files[state.locale]) || "handout.html");
    }
    if (els.glossaryHeading) els.glossaryHeading.textContent = t.glossary_heading;

    if (els.valDisclaimer) els.valDisclaimer.textContent = lir.medical_disclaimer || cir.medical_disclaimer;
    if (els.lblPrimarySource) els.lblPrimarySource.textContent = t.primary_source_label;
    if (els.qrScanCaption) els.qrScanCaption.textContent = t.qr_scan_caption;

    if (els.safetyAuditSummary) els.safetyAuditSummary.textContent = t.audit_summary || "Safety & Translation Verification Audit";
    if (els.safetyAuditList) {
      const bAudit = (currentBundle() && currentBundle().audit) || {};
      const retStatus = (cir.retraction && cir.retraction.status) || "unknown";
      const retLabel = (t.retraction_status_labels && t.retraction_status_labels[retStatus]) || retStatus;
      const compCode = cir.evidence_completeness || "unknown";
      const compLabel = (t.completeness_labels && t.completeness_labels[compCode]) || compCode;
      const rows = [
        `${t.audit_retraction || "Retraction Watch"}: ${retLabel}`,
        `${t.audit_completeness || "Evidence completeness"}: ${compLabel}`,
        `${t.audit_numeric || "Numeric parity"}: ${bAudit.numeric_parity_ok ? (t.audit_passed || "OK") : (t.audit_flagged || "Review")}`,
        `${t.audit_polarity || "Action polarity"}: ${bAudit.polarity_invariance_ok ? (t.audit_passed || "OK") : (t.audit_flagged || "Review")}`,
      ];
      els.safetyAuditList.innerHTML = rows.map((r) => `<li>${escapeHtml(r)}</li>`).join("");
    }
  }

  function renderUnitBadges() {
    const rawMs = payload.clinical_ir.primary_outcome.measurements_converted || [];
    const locMs = Array.isArray(localizedIr().measurements) ? localizedIr().measurements : [];
    els.unitBadges.hidden = rawMs.length === 0;
    els.unitBadges.innerHTML = rawMs
      .map((m, idx) => {
        const lm = locMs[idx] || {};
        const label = lm.label || m.label;
        const display =
          state.unitSystem === "si"
            ? lm.display_si_first || m.display_si_first
            : lm.display_us_first || m.display_us_first;
        return `<span class="unit-pill notranslate" translate="no">${escapeHtml(label)}: ${escapeHtml(display)}</span>`;
      })
      .join("");
  }

  function renderStory() {
    const bundle = currentBundle();
    const sb = bundle.storyboard;
    const t = uiT();

    document.documentElement.lang = sb.locale;
    document.documentElement.dir = bundle.direction;

    applyUiChromeLocalization();

    els.title.textContent = state.track === "plain" ? sb.title_plain : sb.title_easy_read;
    els.title.setAttribute("data-cue-id", `${state.track}-title`);

    renderUnitBadges();

    els.takeaways.innerHTML =
      `<h2>${escapeHtml(t.key_takeaways_heading)}</h2><ul>` +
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
              <p><strong>${escapeHtml(t.teach_back_label)}</strong> ${escapeHtml(tb.prompt)}</p>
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
        fb.textContent = (ok ? uiT().teach_back_ok : uiT().teach_back_retry) + btn.dataset.msg;
      });
    });

    els.doctorQs.innerHTML = sb.doctor_questions.map((q) => `<li>${escapeHtml(q)}</li>`).join("");
    els.glossary.innerHTML = Object.entries(sb.glossary)
      .map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`)
      .join("");

    els.baselineSlider.value = String(state.baselineRiskPct);
    els.baselineOutput.textContent = String(state.baselineRiskPct);
    renderVideoSection();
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
    stopGuidedPlayer();
    state.locale = e.target.value;
    state.guidedSlideIndex = 0;
    const b = currentBundle();
    state.unitSystem = b.preferred_unit_system;
    els.unitSelect.value = state.unitSystem;
    if (/^https?:$/.test(window.location.protocol) && window.history && window.history.replaceState) {
      try {
        const u = new URL(window.location.href);
        u.searchParams.set("locale", state.locale);
        window.history.replaceState(null, "", u.toString());
      } catch (_err) {
        /* ignore URL sync errors */
      }
    }
    renderStory();
  });

  if (els.guidedPrevBtn) {
    els.guidedPrevBtn.addEventListener("click", () => {
      const beats = buildStoryboardBeats();
      if (!beats.length) return;
      state.guidedSlideIndex = Math.max(0, state.guidedSlideIndex - 1);
      if (state.guidedPlaying) {
        if (state.guidedTimer) clearTimeout(state.guidedTimer);
        stepGuidedPlayLoop();
      } else {
        renderVideoSection();
      }
    });
  }

  if (els.guidedNextBtn) {
    els.guidedNextBtn.addEventListener("click", () => {
      const beats = buildStoryboardBeats();
      if (!beats.length) return;
      state.guidedSlideIndex = Math.min(beats.length - 1, state.guidedSlideIndex + 1);
      if (state.guidedPlaying) {
        if (state.guidedTimer) clearTimeout(state.guidedTimer);
        stepGuidedPlayLoop();
      } else {
        renderVideoSection();
      }
    });
  }

  if (els.guidedCaptionsBtn) {
    els.guidedCaptionsBtn.addEventListener("click", () => {
      state.guidedCaptionsVisible = !state.guidedCaptionsVisible;
      renderVideoSection();
    });
  }

  if (els.saveOfflineVideoBtn) {
    els.saveOfflineVideoBtn.addEventListener("click", async () => {
      const videoRel = (payload.video_files || {})[state.locale];
      if (!videoRel) return;
      try {
        const resp = await fetch(videoRel);
        if (resp && resp.ok && "caches" in window) {
          const keys = await window.caches.keys();
          if (keys.length > 0) {
            const cache = await window.caches.open(keys[0]);
            await cache.put(new URL(videoRel, window.location.href).toString(), resp.clone());
          }
          if (els.videoOfflineStatus) els.videoOfflineStatus.textContent = uiT().video_saved_offline_msg;
        }
      } catch (_err) {
        /* ignore offline cache errors in file:// mode */
      }
    });
  }

  if (els.guidedPlayBtn) {
    els.guidedPlayBtn.addEventListener("click", () => {
      if (state.guidedPlaying) {
        stopGuidedPlayer();
      } else {
        stopReadAloud();
        state.guidedPlaying = true;
        stepGuidedPlayLoop();
      }
    });
  }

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
