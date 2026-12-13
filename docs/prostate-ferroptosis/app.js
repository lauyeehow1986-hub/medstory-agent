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
    audio: document.getElementById("medstory-audio"),
    vttTrackEl: document.getElementById("medstory-vtt-track"),
    captionStrip: document.getElementById("live-caption-strip"),
    retractionBanner: document.getElementById("retraction-banner"),
    abstractBanner: document.getElementById("abstract-only-banner"),
    title: document.getElementById("story-title"),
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
    lblHypeCheck: document.getElementById("lbl-hype-check"),
    valHypeCheck: document.getElementById("val-hype-check"),
    unitBadges: document.getElementById("unit-badges"),
    takeaways: document.getElementById("key-takeaways"),
    videoHeading: document.getElementById("video-explainer-heading"),
    videoIntro: document.getElementById("video-explainer-intro"),
    videoMp4Wrap: document.getElementById("video-mp4-wrap"),
    videoEl: document.getElementById("medstory-explainer-video"),
    videoVttEl: document.getElementById("medstory-video-vtt"),
    guidedKicker: document.getElementById("guided-slide-kicker"),
    guidedPictogram: document.getElementById("guided-pictogram"),
    guidedTitle: document.getElementById("guided-slide-title"),
    guidedText: document.getElementById("guided-slide-text"),
    guidedCaption: document.getElementById("guided-caption-box"),
    guidedProgressFill: document.getElementById("guided-progress-fill"),
    guidedPrevBtn: document.getElementById("btn-guided-prev"),
    guidedPlayBtn: document.getElementById("btn-guided-play"),
    guidedNextBtn: document.getElementById("btn-guided-next"),
    mechanismHeading: document.getElementById("mechanism-heading"),
    mechanismSvgWrap: document.getElementById("mechanism-svg-wrap"),
    mechanismWalkthroughSummary: document.getElementById("mechanism-walkthrough-summary"),
    mechanismAccessibleDesc: document.getElementById("mechanism-accessible-desc"),
    mechanismNodeList: document.getElementById("mechanism-node-list"),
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
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)" },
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
      status_labels: { ai_draft: "Ai Draft", clinician_reviewed: "Clinician Reviewed" },
      key_takeaways_heading: "Key Takeaways",
      video_heading: "Watch the Step-by-Step Video Guide",
      video_intro: "Short, calm slides with icons, large text, and captions make each key idea easier to follow.",
      video_captions_label: "Captions",
      guided_prev: "Previous",
      guided_play: "Play Guided Summary",
      guided_pause: "Pause Guided Summary",
      guided_next: "Next",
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
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)" },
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
      status_labels: { ai_draft: "AI 初稿", clinician_reviewed: "临床医生已审核" },
      key_takeaways_heading: "核心要点",
      video_heading: "观看分步护眼视频讲解",
      video_intro: "结合清晰图标、大号字体与同步字幕的分步幻灯讲解，更适合视觉阅读困难人士。",
      video_captions_label: "字幕",
      guided_prev: "上一步",
      guided_play: "播放分步语音讲解",
      guided_pause: "暂停分步讲解",
      guided_next: "下一步",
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
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)" },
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
      status_labels: { ai_draft: "Draf AI", clinician_reviewed: "Disemak Pakar Klinikal" },
      key_takeaways_heading: "Perkara Utama",
      video_heading: "Tonton Panduan Video Langkah demi Langkah",
      video_intro: "Slaid tenang dengan ikon jelas, teks besar dan sari kata membantu pembaca disleksia mengikuti setiap isi penting.",
      video_captions_label: "Sari kata",
      guided_prev: "Sebelumnya",
      guided_play: "Mainkan Ringkasan Berpandu",
      guided_pause: "Jeda Ringkasan Berpandu",
      guided_next: "Seterusnya",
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
      locale_names: { en: "English (en)", "zh-Hans": "简体中文 (zh-Hans)", ms: "Bahasa Melayu (ms)", ar: "العربية (ar)" },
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
      status_labels: { ai_draft: "مسودة ذكاء اصطناعي", clinician_reviewed: "مراجعة سريرية" },
      key_takeaways_heading: "النقاط الرئيسية",
      video_heading: "شاهد الدليل المرئي خطوة بخطوة",
      video_intro: "شرائح هادئة بأيقونات واضحة ونص كبير وترجمة متزامنة تسهل الفهم لقرّاء عسر القراءة.",
      video_captions_label: "الترجمة النصية",
      guided_prev: "السابق",
      guided_play: "تشغيل الملخص الموجّه",
      guided_pause: "إيقاف الملخص الموجّه",
      guided_next: "التالي",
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
          ? `<span class="mcid-badge-yes">${escapeHtml(t.mcid_yes)} (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`
          : `<span class="mcid-badge-no">${escapeHtml(t.mcid_no)} (${m.mcid_threshold} ${escapeHtml(m.unit)})</span>`;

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
              .attr("d", (d) => symbolGen.type(categoryInfo(d.category).d3Symbol())())
              .attr("fill", (d) => categoryInfo(d.category).colorVar),
          (update) =>
            update.call((sel) =>
              sel
                .transition()
                .duration(durationMs)
                .ease(window.d3.easeCubicInOut)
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
          const cx = pad + d.col * cellSize + cellSize / 2;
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

  function renderVideoSection() {
    const t = uiT();
    const sb = currentBundle().storyboard;
    const acts = sb.acts || [];
    if (!acts.length) return;

    if (els.videoHeading) els.videoHeading.textContent = t.video_heading;
    if (els.videoIntro) els.videoIntro.textContent = t.video_intro;
    if (els.guidedPrevBtn) els.guidedPrevBtn.textContent = t.guided_prev;
    if (els.guidedNextBtn) els.guidedNextBtn.textContent = t.guided_next;
    if (els.guidedPlayBtn) {
      els.guidedPlayBtn.textContent = state.guidedPlaying ? t.guided_pause : t.guided_play;
      els.guidedPlayBtn.setAttribute("aria-pressed", String(state.guidedPlaying));
    }

    const videoRel = (payload.video_files || {})[state.locale];
    if (els.videoMp4Wrap && els.videoEl) {
      if (videoRel) {
        els.videoMp4Wrap.hidden = false;
        if (els.videoEl.getAttribute("src") !== videoRel) {
          els.videoEl.setAttribute("src", videoRel);
          if (els.videoVttEl) {
            const manifests = payload.audio_manifests || {};
            const locM = manifests[state.locale];
            const trackMeta = locM && locM.tracks && (locM.tracks.easy_read || locM.tracks.plain);
            if (trackMeta && trackMeta.vtt_file) {
              els.videoVttEl.setAttribute("src", trackMeta.vtt_file);
            } else {
              els.videoVttEl.removeAttribute("src");
            }
            els.videoVttEl.setAttribute("srclang", state.locale);
            els.videoVttEl.setAttribute("label", t.video_captions_label);
          }
          els.videoEl.load();
        }
      } else {
        els.videoMp4Wrap.hidden = true;
        els.videoEl.removeAttribute("src");
      }
    }

    const idx = Math.max(0, Math.min(acts.length - 1, state.guidedSlideIndex));
    state.guidedSlideIndex = idx;
    const act = acts[idx];
    const captionLine = (act.easy_read_bullets && act.easy_read_bullets.slice(0, 2).join(" ")) || "";

    if (els.guidedKicker) {
      els.guidedKicker.textContent = fmt(t.part_of_tpl, { n: idx + 1, total: acts.length });
    }
    if (els.guidedPictogram) {
      els.guidedPictogram.innerHTML = getPictogramSvg(act.usp_pictogram_id);
    }
    if (els.guidedTitle) {
      els.guidedTitle.textContent = act.heading_easy_read;
    }
    if (els.guidedText) {
      els.guidedText.textContent = captionLine;
    }
    if (els.guidedCaption) {
      els.guidedCaption.textContent = captionLine;
    }
    if (els.guidedProgressFill) {
      els.guidedProgressFill.style.inlineSize = `${Math.round(((idx + 1) / acts.length) * 100)}%`;
    }
  }

  function stepGuidedPlayLoop() {
    if (!state.guidedPlaying) return;
    const acts = currentBundle().storyboard.acts || [];
    if (!acts.length) {
      stopGuidedPlayer();
      return;
    }
    renderVideoSection();
    const act = acts[state.guidedSlideIndex];
    const spoken = `${act.heading_easy_read}. ${(act.easy_read_bullets || []).slice(0, 2).join(" ")}`;
    const rate = Number(els.rateSelect && els.rateSelect.value) || 1.0;

    const advanceNext = () => {
      if (!state.guidedPlaying) return;
      if (state.guidedSlideIndex >= acts.length - 1) {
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
            state.guidedTimer = setTimeout(advanceNext, 700);
          }
        };
        utter.onerror = () => {
          if (state.guidedPlaying) {
            state.guidedTimer = setTimeout(advanceNext, Math.round(5500 / rate));
          }
        };
        window.speechSynthesis.speak(utter);
        return;
      } catch (_) {}
    }
    state.guidedTimer = setTimeout(advanceNext, Math.round(5500 / rate));
  }

  function applyUiChromeLocalization() {
    const t = uiT();
    const lir = localizedIr();
    const cir = payload.clinical_ir;

    document.title = `${lir.title || currentBundle().storyboard.title_plain} — ${t.title_suffix}`;

    if (els.skipLink) els.skipLink.textContent = t.skip_link;
    if (els.toolbar) els.toolbar.setAttribute("aria-label", t.toolbar_aria);
    if (els.lblLocale) els.lblLocale.textContent = t.locale_label;
    if (els.localeSelect) {
      Array.from(els.localeSelect.options).forEach((opt) => {
        opt.textContent = (t.locale_names && t.locale_names[opt.value]) || opt.value;
      });
    }
    if (els.lblUnits) els.lblUnits.textContent = t.units_label;
    if (els.unitOptSi) els.unitOptSi.textContent = t.unit_si;
    if (els.unitOptUs) els.unitOptUs.textContent = t.unit_us;
    if (els.easyReadBtn) els.easyReadBtn.textContent = t.easy_read;
    if (els.dyslexiaBtn) els.dyslexiaBtn.textContent = t.dyslexia_spacing;
    if (els.motionBtn) els.motionBtn.textContent = t.reduce_motion;
    if (els.lblFont) els.lblFont.textContent = t.font_label;
    if (els.fontOptSystem) els.fontOptSystem.textContent = t.font_system;
    if (els.fontOptAtkinson) els.fontOptAtkinson.textContent = t.font_atkinson;
    if (els.fontOptLexend) els.fontOptLexend.textContent = t.font_lexend;
    if (els.lblTheme) els.lblTheme.textContent = t.theme_label;
    if (els.themeOptCream) els.themeOptCream.textContent = t.theme_cream;
    if (els.themeOptBlue) els.themeOptBlue.textContent = t.theme_blue;
    if (els.themeOptHc) els.themeOptHc.textContent = t.theme_hc;
    if (els.readAloudBtn) els.readAloudBtn.textContent = t.listen_btn;
    if (els.lblSpeed) els.lblSpeed.textContent = t.speed_label;

    if (els.abstractBanner) els.abstractBanner.textContent = t.abstract_only_banner;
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
        lir.review_status_label ||
        t.status_labels[cir.review_status] ||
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
        return `<span class="unit-pill">${escapeHtml(label)}: ${escapeHtml(display)}</span>`;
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
    renderStory();
  });

  if (els.guidedPrevBtn) {
    els.guidedPrevBtn.addEventListener("click", () => {
      const acts = currentBundle().storyboard.acts || [];
      if (!acts.length) return;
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
      const acts = currentBundle().storyboard.acts || [];
      if (!acts.length) return;
      state.guidedSlideIndex = Math.min(acts.length - 1, state.guidedSlideIndex + 1);
      if (state.guidedPlaying) {
        if (state.guidedTimer) clearTimeout(state.guidedTimer);
        stepGuidedPlayLoop();
      } else {
        renderVideoSection();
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
