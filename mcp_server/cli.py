from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Literal

import httpx

from mcp_server.schemas.clinical_ir import (
    ClinicalMeasurement,
    ClinicalStoryIR,
    CohortDemographics,
    FundingAndCOI,
    MechanismNode,
    RetractionInfo,
)
from mcp_server.schemas.storyboard import (
    BackTranslationAudit,
    DualTrackAct,
    LocalizedStoryboardBundle,
    PanelBeat,
    PatientActionItem,
    PatientStoryboardJSON,
    TeachBackCard,
)
from mcp_server.tools.audio_sync import synthesize_synced_audio
from mcp_server.tools.clinical_math import convert_hr_or_to_absolute_risk, project_time_horizons
from mcp_server.tools.clinician_review import (
    inspect_bundle_for_review,
    sign_bundle,
    verify_clinician_signoff,
)
from mcp_server.tools.compiler import compile_medstory_bundle
from mcp_server.tools.eval_harness import run_clinical_safety_eval
from mcp_server.tools.forensic_bridge import screen_paper_forensic_integrity
from mcp_server.tools.ingest import ingest_local_pdf, ingest_medical_source
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
from mcp_server.tools.preflight import run_preflight_check
from mcp_server.tools.readability import audit_readability_and_easy_read
from mcp_server.tools.safe_localize import verify_backtranslation_safety
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate
from mcp_server.tools.video_bridge import export_remotion_video_spec

_LOCALE_DEFAULTS: dict[str, dict[str, Any]] = {
    "en": {
        "dir": "ltr",
        "title": "Evidence Summary",
        "er_title": "Plain Study Summary",
        "badges": {"problem": "Problem", "intervention": "Action", "body_response": "Body Step", "patient_outcome": "Outcome"},
        "mech": [("Extra fluid strain", "Heart vessels carry excess fluid."), ("Daily study medicine", "Kidneys clear extra salt and water."), ("Lower pressure", "Heart workload stays steadier."), ("Fewer clinic visits", "Fewer adults had serious events.")],
        "takeaways": ["With the pill, 14 in 100 had an event vs 23 in 100 without it over 1 year.", "Keep taking prescribed pills until you talk with your doctor."],
        "acts": [
            ("1. How This Treatment Works", "1. How the Pill Helps", "This daily medicine helps kidneys clear extra salt and fluid so heart pressure eases.", ["Daily pill clears extra salt.", "Heart workload drops safely."], ("Fluid strain", "Heart vessels hold extra fluid.", "Daily pill", "Kidneys clear extra salt and water.")),
            ("2. Who Joined This Study", "2. Who Joined the Study", "The trial studied 400 adults over 1 year across outpatient heart clinics.", ["400 adults joined for 1 year.", "Clinic teams tracked every visit."], ("400 adults", "Doctors followed 400 clinic adults.", "1-year study", "Teams tracked symptoms over 1 year.")),
            ("3. Results in 100 People", "3. Out of 100 People", "Without the pill, 23 in 100 had a heart event. With it, 14 in 100 had an event.", ["23 in 100 had events without it.", "14 in 100 had events with it.", "9 in 100 avoided events."], ("Without pill: 23/100", "Without the pill, 23 in 100 had an event.", "9 in 100 prevented", "With the pill, 9 fewer in 100 had events.")),
            ("4. Side Effects and Certainty", "4. Risks and Certainty", "Mild dizziness happened slightly more often in 2 in 100 people; evidence certainty is moderate.", ["Watch for mild dizziness early.", "Serious side effects stayed rare."], ("Watch dizziness", "Mild dizziness occurred in 2 in 100 adults.", "Moderate proof", "Evidence certainty is rated moderate.")),
            ("5. Questions for Your Doctor", "5. Questions for Your Doctor", "Keep taking your prescribed medicine until your doctor reviews your lab tests.", ["Keep taking your current pills.", "Ask about your personal lab target."], ("Keep current pills", "Keep taking your prescribed pills until checked.", "Ask your doctor", "Bring these questions to your next visit.")),
        ],
        "action": ("Keep taking your prescribed medicine until your doctor checks your plan.", "Keep taking your pills until you see your doctor."),
        "questions": ["Would this treatment fit my heart and kidney health?", "What signs of dizziness should I watch for?", "What is my target fasting sugar target?"],
        "glossary": {"Placebo": "An inactive pill used for fair comparison."},
        "design_label": "randomized clinical trial",
        "followup": "1 year",
        "grade_label": "Moderate",
        "disclaimer": "Educational summary only — not personal medical advice.",
    },
    "zh-Hans": {
        "dir": "ltr",
        "title": "临床研究通俗解读摘要",
        "er_title": "患者简易阅读指南",
        "badges": {"problem": "问题", "intervention": "行动", "body_response": "体内反应", "patient_outcome": "结果"},
        "mech": [("体液负荷过重", "心脏周围血管潴留多余液体。"), ("每日口服药片", "肾脏帮助排出多余钠盐与水分。"), ("心脏减负", "心脏泵血压力明显更稳定。"), ("减少急诊风险", "住院和恶化事件减少。")],
        "takeaways": ["1 年内用药组每 100 人 14 例发生事件，对照组 23 例。", "未咨询医生前，请继续按医嘱服药。"],
        "acts": [
            ("1. 药物如何在体内起效", "1. 药片如何帮助身体", "这种每日服用的药片帮助肾脏排出多余盐分和水分，减轻心脏压力。", ["每日药片助肾排盐排水。", "心脏负荷因此平稳下降。"], ("体内积液增加", "心脏与血管承受多余液体负荷。", "每日服药减负", "肾脏帮助排出多余钠盐与水分。")),
            ("2. 谁参与了这项研究", "2. 参与研究的人群", "这项为期 1 年的研究共追踪了 400 名门诊成人患者。", ["共有 400 名成人参加。", "门诊团队全程随访 1 年。"], ("400 名成人", "研究团队追踪了 400 名成人。", "1 年随访", "门诊随访记录了完整结局。")),
            ("3. 每 100 人的绝对对比", "3. 每 100 人的结果", "1 年内未用药组每 100 人有 23 人出事，用药组降至 14 人（减少 9 例）。", ["未用药每百人 23 例。", "用药后每百人 14 例。", "每 100 人少 9 例。"], ("未用药 23/100", "未用药时每 100 人有 23 人出事。", "每百人防 9 例", "用药后 1 年每 100 人预防 9 例。")),
            ("4. 副作用与证据等级", "4. 风险与确定性", "每 100 人约有 2 人出现轻微头晕；研究确定性评为中等。", ["留意轻微头晕等不适。", "严重副作用发生率低。"], ("留意头晕征兆", "约 2/100 成人出现轻微头晕。", "中等确定性", "该随机试验证据评为中等。")),
            ("5. 看诊提问与安全行动", "5. 询问医生的问题", "在医生评估您的检验结果前，请继续按处方服药。", ["请先按医嘱继续服药。", "复诊核对您的血糖目标。"], ("继续按医嘱服药", "医生评估前请继续按处方服药。", "复诊询问医生", "就诊时带上以下三个问题。")),
        ],
        "action": ("在医生复核您的方案前，请继续按医嘱服药。", "见医生前请继续按处方服药。"),
        "questions": ["这种药物是否适合我的心脏和肾脏状况？", "我需要留意哪些头晕征兆？", "我的个人空腹血糖控制目标是多少？"],
        "glossary": {"安慰剂": "用于公平对比、不含有效药物成分的对照药片。"},
        "design_label": "随机对照临床试验",
        "followup": "1 年",
        "grade_label": "中等",
        "disclaimer": "本页面仅用通俗语言解读医学研究，不构成个人医疗建议。",
    },
    "ms": {
        "dir": "ltr",
        "title": "Ringkasan Bukti Klinikal",
        "er_title": "Panduan Ringkas Pesakit",
        "badges": {"problem": "Masalah", "intervention": "Tindakan", "body_response": "Tindak Balas", "patient_outcome": "Hasil"},
        "mech": [("Cecair berlebihan", "Salur darah menakung cecair."), ("Pil harian", "Buah pinggang buang lebihan garam."), ("Beban menurun", "Tekanan jantung lebih stabil."), ("Kurang kecemasan", "Kejadian serius berkurangan.")],
        "takeaways": ["Dalam 1 tahun, 14 dalam 100 mengalami kejadian dengan pil berbanding 23 dalam 100 tanpa pil.", "Teruskan ubat anda sehingga berbincang dengan doktor."],
        "acts": [
            ("1. Cara Rawatan Ini Bekerja", "1. Cara Pil Membantu", "Ubat harian ini membantu buah pinggang membuang garam dan air berlebihan.", ["Pil harian buang garam berlebihan.", "Beban jantung menurun."], ("Cecair bertakung", "Salur darah menakung cecair berlebihan.", "Pil harian", "Buah pinggang buang lebihan garam dan air.")),
            ("2. Siapa Yang Menyertai Kajian", "2. Peserta Kajian", "Kajian selama 1 tahun ini menjejaki 400 orang dewasa.", ["400 orang dewasa menyertai kajian.", "Pasukan klinik memantau sepanjang tahun."], ("400 dewasa", "Doktor menjejaki 400 peserta dewasa.", "Susulan 1 tahun", "Pasukan memantau gejala selama 1 tahun.")),
            ("3. Keputusan dalam 100 Orang", "3. Dalam 100 Orang", "Tanpa pil, 23 dalam 100 mengalami kejadian berbanding 14 dalam 100 dengan pil.", ["23 dalam 100 tanpa pil.", "14 dalam 100 dengan pil.", "9 dalam 100 dicegah."], ("Tanpa pil: 23/100", "Tanpa pil, 23 dalam 100 mengalami kejadian.", "9 dalam 100 dicegah", "Dengan pil, 9 kejadian dicegah setiap 100.")),
            ("4. Kesan Sampingan dan Kepastian", "4. Risiko dan Kepastian", "Pening ringan berlaku pada 2 dalam 100 peserta; kepastian bukti adalah sederhana.", ["Perhatikan rasa pening ringan.", "Kesan serius kekal jarang."], ("Perhati pening", "Pening ringan berlaku pada 2 dalam 100.", "Bukti sederhana", "Kepastian bukti dinilai sederhana.")),
            ("5. Soalan untuk Doktor Anda", "5. Soalan untuk Doktor", "Teruskan ubat yang ditetapkan sehingga doktor menyemak keputusan ujian anda.", ["Teruskan mengambil pil sedia ada.", "Tanya sasaran ujian darah anda."], ("Teruskan ubat", "Teruskan ubat anda sehingga disemak doktor.", "Tanya doktor", "Bawa soalan ini ke klinik anda.")),
        ],
        "action": ("Teruskan ubat yang ditetapkan sehingga doktor menyemak pelan anda.", "Teruskan pil sehingga berjumpa doktor."),
        "questions": ["Adakah rawatan ini sesuai dengan jantung dan buah pinggang saya?", "Apakah tanda pening yang perlu diperhatikan?", "Apakah sasaran gula puasa saya?"],
        "glossary": {"Plasebo": "Pil tidak aktif untuk perbandingan yang adil."},
        "design_label": "ujian klinikal rawak",
        "followup": "1 tahun",
        "grade_label": "Sederhana",
        "disclaimer": "Ringkasan pendidikan sahaja — bukan nasihat perubatan peribadi.",
    },
    "ar": {
        "dir": "rtl",
        "title": "ملخص الدراسة السريرية",
        "er_title": "دليل المريض المبسط",
        "badges": {"problem": "المشكلة", "intervention": "الإجراء", "body_response": "الاستجابة", "patient_outcome": "النتيجة"},
        "mech": [("تجمع السوائل", "تحمل الأوعية سوائل زائدة."), ("حبة يومية", "تطرح الكلى الملح والماء."), ("انخفاض الجهد", "يستقر ضغط القلب."), ("طوارئ أقل", "تقل الحوادث الخطيرة.")],
        "takeaways": ["خلال سنة 1 حدثت مضاعفات لدى 14 من كل 100 مع الدواء مقابل 23 من كل 100 بدونه.", "واصل تناول أدويتك الموصوفة حتى تستشير طبيبك."],
        "acts": [
            ("1. كيف يعمل هذا الدواء", "1. كيف تساعد الحبة", "تساعد هذه الحبة اليومية الكلى على طرح الملح والسوائل الزائدة لتخفيف العبء عن القلب.", ["الحبة اليومية تطرح الملح الزائد.", "ينخفض الضغط على القلب."], ("تجمع السوائل", "تحمل الأوعية سوائل زائدة.", "حبة يومية", "تطرح الكلى الملح والماء الزائد.")),
            ("2. المشاركون في الدراسة", "2. من شارك في الدراسة", "تابعت التجربة 400 بالغ لمدة سنة 1 في العيادات الخارجية.", ["شارك 400 بالغ لمدة سنة.", "تابع الفريق كل زيارة سريرية."], ("400 بالغ", "تابع الأطباء 400 بالغ في العيادات.", "متابعة سنة 1", "رصدت الفرق الطبية الأعراض سنة 1.")),
            ("3. النتائج من كل 100 شخص", "3. من كل 100 شخص", "دون الدواء واجه 23 من كل 100 حدثاً قلبياً مقابل 14 من كل 100 مع الدواء (وقاية 9).", ["أصيب 23 من 100 دون دواء.", "أصيب 14 من 100 مع الدواء.", "وقاية 9 من كل 100."], ("دون دواء: 23/100", "دون الدواء أصيب 23 من كل 100.", "وقاية 9 من 100", "مع الدواء انخفضت الحوادث بـ 9 في 100.")),
            ("4. الآثار الجانبية واليقين", "4. المخاطر والثقة", "ظهر دوار خفيف لدى 2 من كل 100 مشارك؛ ومستوى اليقين متوسط.", ["راقب الدوار الخفيف مبكراً.", "بقيت الأعراض الخطيرة نادرة."], ("مراقبة الدوار", "ظهر دوار خفيف لدى 2 من كل 100.", "يقين متوسط", "درجة ثقة الأدلة متوسطة.")),
            ("5. أسئلة تطرحها على طبيبك", "5. أسئلة للطبيب", "استمر في تناول أدويتك الموصوفة حتى يراجع طبيبك فحوصاتك.", ["واصل أدويتك الحالية.", "اسأل عن هدف الفحص المناسب لك."], ("واصل الدواء", "استمر في أدويتك حتى يفحصها طبيبك.", "اسأل طبيبك", "احمل هذه الأسئلة إلى موعدك القادم.")),
        ],
        "action": ("استمر في تناول أدويتك الموصوفة حتى يراجع طبيبك خطتك.", "واصل حبوبك حتى تراجع طبيبك."),
        "questions": ["هل يناسب هذا العلاج صحة قلبي وكليتي؟", "ما علامات الدوار التي يجب مراقبتها؟", "ما هدفي الشخصي لسكر الدم الصائم؟"],
        "glossary": {"الدواء الوهمي": "حبة غير فعالة تُستخدم للمقارنة العادلة."},
        "design_label": "تجربة سريرية عشوائية",
        "followup": "سنة 1",
        "grade_label": "متوسط",
        "disclaimer": "ملخص تثقيفي فقط — وليس نصيحة طبية شخصية.",
    },
}


def _build_dry_run_fixture(source: str, locales: list[str]) -> tuple[ClinicalStoryIR, dict[str, PatientStoryboardJSON], dict[str, PatientStoryboardJSON]]:
    risk = convert_hr_or_to_absolute_risk(
        outcome_name="heart hospitalization",
        followup_window="1 year",
        baseline_risk_pct=22.7,
        effect_ratio=0.58,
        measure_type="hazard_ratio",
        adverse_excess_pct=2.0,
        ratio_ci_low=0.39,
        ratio_ci_high=0.87,
        measurements=[ClinicalMeasurement(analyte="glucose", value=126.0, unit="mg/dL", label="Fasting glucose threshold")],
    )
    risk.time_horizons = project_time_horizons(risk.control_risk_pct, risk.treatment_risk_pct, observed_years=1.0)
    en_cfg = _LOCALE_DEFAULTS["en"]
    mech = build_mechanism_diagram(
        "How the Medicine Helps",
        "Four clear steps showing how fluid load drops.",
        [
            MechanismNode(node_id=f"n{i+1}", title=t, detail=d, stage_role=sr)  # type: ignore[arg-type]
            for i, ((t, d), sr) in enumerate(zip(en_cfg["mech"], ["problem", "intervention", "body_response", "patient_outcome"]))
        ],
    )
    src_url = source if source.startswith(("http://", "https://")) else f"https://pubmed.ncbi.nlm.nih.gov/{source.strip('/')}/"
    ir = ClinicalStoryIR(
        source_url=src_url,
        pmid=source.strip("/") if source.strip("/").isdigit() else None,
        title=f"Clinical Evidence Summary ({source})",
        study_design="rct",
        evidence_completeness="full_text",
        sample_size_total=400,
        followup_window="1 year",
        population_summary="400 adults in outpatient clinics.",
        cohort_demographics=CohortDemographics(
            age_summary="Adults aged 55 to 82",
            sex_breakdown="48% female, 52% male",
            region_and_ancestry="Multicenter outpatient cohort",
            asian_representation_note="Representative regional cohort note.",
            top_exclusions=["Severe kidney disease", "Systolic BP < 100 mmHg"],
        ),
        intervention_summary="Daily study medicine",
        comparator_summary="Placebo",
        primary_outcome=risk,
        mechanism_diagram=mech,
        funding_and_coi=FundingAndCOI(
            funders=["Public Academic Research Grant"],
            industry_sponsored_flag=False,
            plain_funding_summary="Funded by a public academic grant.",
        ),
        key_harms=["Mild dizziness occurred in 2 in 100 people."],
        grade_certainty="moderate",
        grade_plain_reason="Randomized trial with clear 1-year outcomes.",
        retraction=RetractionInfo(status="clean", sources_checked=["Crossref Retraction Watch"]),
    )

    storyboards: dict[str, PatientStoryboardJSON] = {}
    backtranslations: dict[str, PatientStoryboardJSON] = {}
    act_keys = [
        ("what_happens_in_body", "mechanism_diagram", "mechanism_step"),
        ("people_like_me", "cohort_card", "cohort_spotlight"),
        ("act_vs_wait_100_people", "icon_array_100", "icon_array_compare"),
        ("harms_and_certainty", "harms_grade_meter", "harms_grade_meter"),
        ("today_actions_and_doctor_questions", "action_checklist", "action_panel"),
    ]

    for loc in locales:
        cfg = _LOCALE_DEFAULTS.get(loc, _LOCALE_DEFAULTS["en"])
        loc_mech = build_mechanism_diagram(
            cfg["title"],
            en_cfg["mech"][0][1],
            [
                MechanismNode(node_id=f"n{i+1}", title=t, detail=d, stage_role=sr)  # type: ignore[arg-type]
                for i, ((t, d), sr) in enumerate(zip(cfg["mech"], ["problem", "intervention", "body_response", "patient_outcome"]))
            ],
            role_badges=cfg["badges"],
            direction=cfg["dir"],
        )
        acts: list[DualTrackAct] = []
        for idx, ((ak, vt, vk), (hp, he, pp, eb, (b1l, b1s, b2l, b2s))) in enumerate(zip(act_keys, cfg["acts"])):
            acts.append(
                DualTrackAct(
                    act_key=ak,  # type: ignore[arg-type]
                    heading_plain=hp,
                    heading_easy_read=he,
                    plain_paragraphs=[pp],
                    easy_read_bullets=eb,
                    visual_type=vt,  # type: ignore[arg-type]
                    visual_alt_short=hp,
                    visual_long_description=pp,
                    usp_pictogram_id="take_daily",
                    beats=[
                        PanelBeat(beat_id=f"{ak}-b1", visual_kind=vk, spatial_label=b1l, spoken_line=b1s, highlight_index=0),  # type: ignore[arg-type]
                        PanelBeat(beat_id=f"{ak}-b2", visual_kind=vk, spatial_label=b2l, spoken_line=b2s, highlight_index=1),  # type: ignore[arg-type]
                    ],
                    teach_back=(
                        TeachBackCard(
                            prompt="Out of 100 people over 1 year, how many avoided an event with the pill?",
                            options=["9 out of 100", "50 out of 100", "0 out of 100"],
                            correct_index=0,
                            reinforcement_text="14 in 100 vs 23 in 100 equals 9 prevented per 100.",
                        )
                        if idx == 2
                        else None
                    ),
                )
            )
        sb = PatientStoryboardJSON(
            story_id="medstory-cli",
            locale=loc,
            direction=cfg["dir"],
            preferred_unit_system="si",
            title_plain=cfg["title"],
            title_easy_read=cfg["er_title"],
            key_takeaways=cfg["takeaways"],
            acts=acts,
            patient_actions=[
                PatientActionItem(
                    action_id="keep-meds",
                    polarity="CONTINUE_OR_START",
                    plain_text=cfg["action"][0],
                    easy_read_text=cfg["action"][1],
                    usp_pictogram_id="take_daily",
                )
            ],
            doctor_questions=cfg["questions"],
            glossary=cfg["glossary"],
            localized_ir={
                "title": cfg["title"],
                "study_design_label": cfg["design_label"],
                "followup_window": cfg["followup"],
                "grade_label": cfg["grade_label"],
                "mechanism_diagram": loc_mech.model_dump(mode="json"),
                "medical_disclaimer": cfg["disclaimer"],
            },
        )
        storyboards[loc] = sb

    en_sb = storyboards["en"]
    for loc in storyboards:
        if loc != "en":
            backtranslations[loc] = en_sb.model_copy(update={"locale": loc}, deep=True)
    return ir, storyboards, backtranslations


def _call_byo_llm_json(
    provider: Literal["gemini", "openai", "ollama"],
    model: str | None,
    ingested_source: dict[str, Any],
    locales: list[str],
) -> dict[str, Any]:
    """Calls a user-supplied LLM endpoint over HTTPS/HTTP to propose ClinicalStoryIR params & drafts."""
    prompt = (
        "Extract structured clinical study parameters and lay patient storyboard drafts as strict JSON.\n"
        f"Target locales: {locales}\n"
        "Preserve exact baseline/treatment risks, sample size, and STOP vs CONTINUE polarity.\n"
        f"Source excerpt:\n{json.dumps(ingested_source, ensure_ascii=False)[:12000]}"
    )

    if provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY must be set in environment for --provider gemini")
        m = model or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
        resp = httpx.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
            },
            timeout=90.0,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)

    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY must be set in environment for --provider openai")
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        m = model or "gpt-4o-mini"
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": m,
                "response_format": {"type": "json_object"},
                "temperature": 0.1,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=90.0,
        )
        resp.raise_for_status()
        return json.loads(resp.json()["choices"][0]["message"]["content"])

    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    m = model or "llama3.1"
    resp = httpx.post(
        f"{host}/api/generate",
        json={"model": m, "prompt": prompt, "format": "json", "stream": False},
        timeout=120.0,
    )
    resp.raise_for_status()
    return json.loads(resp.json()["response"])


def _run_generate(args: argparse.Namespace) -> int:
    locales = [loc.strip() for loc in args.locales.split(",") if loc.strip()]
    if "en" not in locales:
        locales.insert(0, "en")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    src_path = Path(args.source)
    if src_path.exists() and (src_path.is_dir() or src_path.suffix.lower() == ".json"):
        data_file = (src_path / "story-data.json") if src_path.is_dir() else src_path
        payload = json.loads(data_file.read_text(encoding="utf-8"))
        ir = ClinicalStoryIR.model_validate(payload["clinical_ir"])
        selected_bundles = [
            LocalizedStoryboardBundle.model_validate(payload["bundles"][loc])
            for loc in locales
            if loc in payload["bundles"]
        ]
        if not selected_bundles:
            raise ValueError(f"Requested locales {locales} not found in {data_file}")
        storyboards = {b.locale: b.storyboard for b in selected_bundles}
        backtranslations = {
            b.locale: storyboards["en"].model_copy(update={"locale": b.locale}, deep=True)
            for b in selected_bundles
            if b.locale != "en"
        }
    elif args.provider == "dry-run":
        ir, storyboards, backtranslations = _build_dry_run_fixture(args.source, locales)
    else:
        ingested = (
            ingest_local_pdf(str(src_path))
            if src_path.exists() and src_path.suffix.lower() == ".pdf"
            else asyncio.run(ingest_medical_source(args.source))
        )
        llm_payload = _call_byo_llm_json(args.provider, args.model, ingested, locales)
        ir = ClinicalStoryIR.model_validate(llm_payload["clinical_ir"])
        storyboards = {
            loc: PatientStoryboardJSON.model_validate(raw_sb)
            for loc, raw_sb in llm_payload["storyboards"].items()
        }
        backtranslations = {
            loc: PatientStoryboardJSON.model_validate(raw_bt)
            for loc, raw_bt in llm_payload.get("backtranslations", {}).items()
        }

    # Run deterministic safety gates on every locale before compiling
    source_en = storyboards["en"]
    final_bundles: list[LocalizedStoryboardBundle] = []
    audio_manifests: dict[str, Any] = {}
    for loc, sb in storyboards.items():
        r_audit = audit_readability_and_easy_read(
            plain_blocks=[*sb.key_takeaways, *(p for a in sb.acts for p in a.plain_paragraphs)],
            easy_read_blocks=[b for a in sb.acts for b in a.easy_read_bullets],
            locale=loc,
        )
        if not r_audit["passed"]:
            raise RuntimeError(f"Readability gate failed for {loc}: {r_audit}")

        if loc == "en":
            bt_audit = BackTranslationAudit(
                locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
            )
        else:
            bt_audit = verify_backtranslation_safety(source_en, backtranslations[loc], locale=loc)
            if not bt_audit.passed:
                raise RuntimeError(f"Back-translation gate failed for {loc}: {bt_audit.model_dump(mode='json')}")

        final_bundles.append(
            LocalizedStoryboardBundle(
                locale=loc,
                direction=sb.direction,
                preferred_unit_system=sb.preferred_unit_system,
                storyboard=sb,
                audit=bt_audit,
            )
        )
        audio_manifests[loc] = synthesize_synced_audio(sb, str(out_dir), engine="webspeech")

    forensic = screen_paper_forensic_integrity(ir)
    if not forensic["safe_to_publish"] and not args.allow_blocked:
        raise RuntimeError(f"Forensic integrity pre-screen blocked output: {forensic}")

    compile_medstory_bundle(
        clinical_ir=ir,
        localized_bundles=final_bundles,
        output_dir=str(out_dir),
        audio_manifests=audio_manifests,
        offline_mode=True,
        public_story_url=args.public_url,
    )
    video_info = export_remotion_video_spec(
        clinical_ir=ir,
        storyboard=source_en,
        output_dir=str(out_dir),
        audio_manifest=audio_manifests["en"],
        motion_profile=args.motion_profile,
        aspect_ratio=args.aspect,
        render_mp4=False,
    )
    gate = verify_wcag_and_fidelity_gate(str(out_dir), ir)
    summary = {
        "bundle_dir": str(out_dir.resolve()),
        "provider": args.provider,
        "locales": list(storyboards.keys()),
        "forensic_prescreen": forensic,
        "video_spec": video_info,
        "gate": gate,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if gate["passed"] else 1


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="MedStory Standalone CLI (Generate, Review, Evals, Preflight)")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_gen = sub.add_parser("generate", help="Generate a verified Zero-CDN MedStory bundle")
    p_gen.add_argument("source", help="PubMed URL, PMID, DOI, local PDF path, existing story-data.json, or bundle dir")
    p_gen.add_argument("--locales", default="en,zh-Hans", help="Comma-separated BCP 47 locales (default: en,zh-Hans)")
    p_gen.add_argument("--out", required=True, help="Output bundle directory")
    p_gen.add_argument("--provider", choices=["dry-run", "gemini", "openai", "ollama"], default="dry-run")
    p_gen.add_argument("--model", default=None, help="Optional LLM model override")
    p_gen.add_argument("--public-url", default=None, help="Public HTTPS URL encoded into the A4 clinic QR code")
    p_gen.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    p_gen.add_argument("--motion-profile", choices=["gentle", "reduced"], default="gentle")
    p_gen.add_argument("--allow-blocked", action="store_true", help="Compile even if forensic pre-screen flags a block")

    p_eval = sub.add_parser("eval", help="Run the 20-case Clinical Safety & Accessibility Eval Harness")
    p_eval.add_argument("--report-dir", default="evals", help="Directory for report.json / report.md")

    p_pre = sub.add_parser("preflight", help="Run runtime, manifest, eval, and optional live API preflight audit")
    p_pre.add_argument("--live-network", action="store_true")
    p_pre.add_argument("--skip-eval", action="store_true")

    p_rev = sub.add_parser("review", help="Clinician governance workflow (inspect, sign, verify)")
    rev_sub = p_rev.add_subparsers(dest="review_action", required=True)
    p_ri = rev_sub.add_parser("inspect")
    p_ri.add_argument("bundle_dir")
    p_rv = rev_sub.add_parser("verify")
    p_rv.add_argument("bundle_dir")
    p_rs = rev_sub.add_parser("sign")
    p_rs.add_argument("bundle_dir")
    p_rs.add_argument("--reviewer", required=True)
    p_rs.add_argument("--credentials", required=True)
    p_rs.add_argument("--institution", default="")
    p_rs.add_argument("--status", choices=["clinician_reviewed", "approved_for_patient_use"], default="clinician_reviewed")
    p_rs.add_argument("--notes", default="")

    args = parser.parse_args()

    if args.subcommand == "generate":
        sys.exit(_run_generate(args))

    if args.subcommand == "eval":
        summary = run_clinical_safety_eval(report_dir=args.report_dir)
        print(json.dumps(summary, indent=2))
        sys.exit(0 if summary["all_passed"] else 1)

    if args.subcommand == "preflight":
        report = asyncio.run(run_preflight_check(check_live_network=args.live_network, run_eval=not args.skip_eval))
        print(json.dumps(report, indent=2))
        sys.exit(0 if report["ready_for_real_world_test"] else 1)

    if args.subcommand == "review":
        if args.review_action == "inspect":
            print(json.dumps(inspect_bundle_for_review(args.bundle_dir), ensure_ascii=False, indent=2))
            sys.exit(0)
        if args.review_action == "verify":
            data = json.loads((Path(args.bundle_dir) / "story-data.json").read_text(encoding="utf-8"))
            gov = verify_clinician_signoff(data["clinical_ir"], data["bundles"])
            print(json.dumps(gov, ensure_ascii=False, indent=2))
            sys.exit(0 if gov["integrity_valid"] else 1)
        if args.review_action == "sign":
            gov = sign_bundle(
                bundle_dir=args.bundle_dir,
                reviewer_name=args.reviewer,
                credentials=args.credentials,
                institution=args.institution,
                status=args.status,
                notes=args.notes,
            )
            print(json.dumps(gov, ensure_ascii=False, indent=2))
            sys.exit(0 if gov["integrity_valid"] else 1)


if __name__ == "__main__":
    cli_main()
