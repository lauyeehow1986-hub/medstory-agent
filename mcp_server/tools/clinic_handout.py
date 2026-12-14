from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.schemas.storyboard import LocalizedStoryboardBundle
from mcp_server.tools.qr_svg import generate_qr_svg

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

HANDOUT_UI_I18N: dict[str, dict[str, Any]] = {
    "en": {
        "title_suffix": "A4 Clinic Patient Handout",
        "actions_aria": "Handout actions",
        "back_to_story": "← Back to Interactive Story",
        "print_btn": "Print A4 Patient Handout",
        "study_label": "Study:",
        "preclinical_people": "0 human patients — preclinical lab study",
        "people_unit": "people",
        "certainty_label": "Certainty (GRADE):",
        "status_label": "Status:",
        "qr_label": "Scan to open the interactive multilingual patient story",
        "qr_caption": "Scan for Audio, Easy Read & Languages",
        "takeaways_heading": "Key Takeaways",
        "out_of_100": "Out of 100 People",
        "harms_heading": "Possible Side Effects to Watch For",
        "questions_heading": "Questions to Ask Your Doctor",
        "actions_heading": "Action Steps",
        "abstract_only_note": "Note: Summary compiled from abstract only (full text behind publisher paywall).",
        "funding_label": "Study Funding:",
        "interactive_story_label": "Interactive story:",
        "study_source_label": "Study source:",
        "svg_summary": "100-person outcome grid: {still} squares (still occurs), {prevented} diamonds (prevented), {adverse} triangles (extra side effect), {no_event} circles (no event).",
        "study_design_labels": {
            "rct": "randomized clinical trial",
            "cohort": "cohort study",
            "case_control": "case-control study",
            "systematic_review": "systematic review",
            "meta_analysis": "meta-analysis",
            "preclinical_animal_or_cell": "preclinical animal or cell study",
            "other": "clinical study",
        },
        "grade_labels": {"high": "High", "moderate": "Moderate", "low": "Low", "very_low": "Very Low"},
        "status_labels": {
            "ai_draft": "AI Draft",
            "clinician_reviewed": "Clinician Reviewed",
            "approved_for_patient_use": "Approved for Patient Use",
            "clinician_verified": "Clinician Reviewed",
        },
    },
    "zh-Hans": {
        "title_suffix": "A4 门诊患者单页指南",
        "actions_aria": "单页操作",
        "back_to_story": "← 返回互动患者指南",
        "print_btn": "打印 A4 患者指南",
        "study_label": "研究类型：",
        "preclinical_people": "0 名人类患者 — 临床前实验室研究",
        "people_unit": "人",
        "certainty_label": "证据等级（GRADE）：",
        "status_label": "审核状态：",
        "qr_label": "扫码打开多语言互动患者指南",
        "qr_caption": "扫码收听语音、简易阅读与更多语言",
        "takeaways_heading": "核心要点",
        "out_of_100": "每 100 人中的结果",
        "harms_heading": "需要注意的潜在风险或局限",
        "questions_heading": "就诊时可向医生提出的问题",
        "actions_heading": "安全行动步骤",
        "abstract_only_note": "提示：本摘要仅根据论文摘要整理（全文受出版商付费墙限制）。",
        "funding_label": "研究资助：",
        "interactive_story_label": "互动指南：",
        "study_source_label": "原始研究链接：",
        "svg_summary": "每 100 人结果图：{still} 个方块（仍发生），{prevented} 个菱形（避免），{adverse} 个三角（额外副作用），{no_event} 个圆圈（无事件）。",
        "study_design_labels": {
            "rct": "随机对照临床试验",
            "cohort": "队列研究",
            "case_control": "病例对照研究",
            "systematic_review": "系统综述",
            "meta_analysis": "荟萃分析",
            "preclinical_animal_or_cell": "临床前动物或细胞研究",
            "other": "临床研究",
        },
        "grade_labels": {"high": "高", "moderate": "中等", "low": "低", "very_low": "极低"},
        "status_labels": {
            "ai_draft": "AI 初稿",
            "clinician_reviewed": "临床医生已审核",
            "approved_for_patient_use": "已获临床批准用于患者",
            "clinician_verified": "临床医生已审核",
        },
    },
    "ms": {
        "title_suffix": "Risalah Klinik A4 Pesakit",
        "actions_aria": "Tindakan risalah",
        "back_to_story": "← Kembali ke Panduan Interaktif",
        "print_btn": "Cetak Risalah A4 Pesakit",
        "study_label": "Kajian:",
        "preclinical_people": "0 pesakit manusia — kajian makmal praklinikal",
        "people_unit": "orang",
        "certainty_label": "Kepastian (GRADE):",
        "status_label": "Status:",
        "qr_label": "Imbas untuk membuka panduan pesakit interaktif pelbagai bahasa",
        "qr_caption": "Imbas untuk Audio, Bacaan Mudah & Bahasa",
        "takeaways_heading": "Perkara Utama",
        "out_of_100": "Daripada 100 Orang",
        "harms_heading": "Kesan Sampingan atau Had yang Perlu Diperhatikan",
        "questions_heading": "Soalan untuk Ditanya kepada Doktor Anda",
        "actions_heading": "Langkah Tindakan",
        "abstract_only_note": "Nota: Ringkasan disediakan daripada abstrak sahaja (teks penuh di sebalik sekatan bayaran penerbit).",
        "funding_label": "Pembiayaan Kajian:",
        "interactive_story_label": "Panduan interaktif:",
        "study_source_label": "Sumber kajian:",
        "svg_summary": "Grid 100 orang: {still} petak (masih berlaku), {prevented} berlian (dicegah), {adverse} segi tiga (kesan sampingan tambahan), {no_event} bulatan (tiada kejadian).",
        "study_design_labels": {
            "rct": "ujian klinikal rawak",
            "cohort": "kajian kohort",
            "case_control": "kajian kes-kawalan",
            "systematic_review": "ulasan sistematik",
            "meta_analysis": "meta-analisis",
            "preclinical_animal_or_cell": "kajian makmal haiwan atau sel (praklinikal)",
            "other": "kajian klinikal",
        },
        "grade_labels": {"high": "Tinggi", "moderate": "Sederhana", "low": "Rendah", "very_low": "Sangat Rendah"},
        "status_labels": {
            "ai_draft": "Draf AI",
            "clinician_reviewed": "Disemak oleh Pakar Klinikal",
            "approved_for_patient_use": "Diluluskan untuk Kegunaan Pesakit",
            "clinician_verified": "Disemak oleh Pakar Klinikal",
        },
    },
    "ar": {
        "title_suffix": "نشرة عيادة للمريض (A4)",
        "actions_aria": "إجراءات النشرة",
        "back_to_story": "العودة إلى الدليل التفاعلي →",
        "print_btn": "طباعة نشرة المريض (A4)",
        "study_label": "الدراسة:",
        "preclinical_people": "0 مرضى بشر — دراسة مخبرية قبل سريرية",
        "people_unit": "شخصًا",
        "certainty_label": "درجة اليقين (GRADE):",
        "status_label": "الحالة:",
        "qr_label": "امسح الرمز لفتح دليل المريض التفاعلي متعدد اللغات",
        "qr_caption": "امسح للصوت والقراءة السهلة واللغات",
        "takeaways_heading": "النقاط الرئيسية",
        "out_of_100": "من أصل 100 شخص",
        "harms_heading": "الآثار الجانبية أو القيود التي يجب الانتباه لها",
        "questions_heading": "أسئلة لطرحها على طبيبك",
        "actions_heading": "خطوات العمل الآمنة",
        "abstract_only_note": "ملاحظة: أُعدّ الملخص من الملخص فقط (النص الكامل محجوب برسوم الناشر).",
        "funding_label": "تمويل الدراسة:",
        "interactive_story_label": "الدليل التفاعلي:",
        "study_source_label": "مصدر الدراسة:",
        "svg_summary": "شبكة 100 شخص: {still} مربعًا (ما زال يحدث)، {prevented} معينًا (تم منعه)، {adverse} مثلثًا (أثر جانبي إضافي)، {no_event} دائرة (لا حدث).",
        "study_design_labels": {
            "rct": "تجربة سريرية عشوائية",
            "cohort": "دراسة أترابية",
            "case_control": "دراسة حالات وشواهد",
            "systematic_review": "مراجعة منهجية",
            "meta_analysis": "تحليل تلوي",
            "preclinical_animal_or_cell": "دراسة مخبرية قبل سريرية على الخلايا والحيوانات",
            "other": "دراسة سريرية",
        },
        "grade_labels": {"high": "مرتفع", "moderate": "متوسط", "low": "منخفض", "very_low": "منخفض جدًا"},
        "status_labels": {
            "ai_draft": "مسودة ذكاء اصطناعي",
            "clinician_reviewed": "مراجعة سريرية",
            "approved_for_patient_use": "معتمد لاستخدام المرضى",
            "clinician_verified": "مراجعة سريرية",
        },
    },
    "ta": {
        "title_suffix": "A4 மருத்துவமனை நோயாளர் கையேடு",
        "actions_aria": "கையேடு செயல்கள்",
        "back_to_story": "← ஊடாடும் வழிகாட்டிக்குத் திரும்புக",
        "print_btn": "A4 நோயாளர் கையேட்டை அச்சிடுக",
        "study_label": "ஆய்வு:",
        "preclinical_people": "0 மனித நோயாளர்கள் — ஆய்வக முன்மாதிரி ஆய்வு",
        "people_unit": "நபர்கள்",
        "certainty_label": "சான்று உறுதி (GRADE):",
        "status_label": "நிலை:",
        "qr_label": "பல மொழி நோயாளர் வழிகாட்டியைத் திறக்க QR குறியீட்டை ஸ்கேன் செய்க",
        "qr_caption": "ஒலி, எளிய வாசிப்பு மற்றும் மொழிகளுக்கு ஸ்கேன் செய்க",
        "takeaways_heading": "முக்கிய குறிப்புகள்",
        "out_of_100": "100 நபர்களில்",
        "harms_heading": "கவனிக்க வேண்டிய பக்க விளைவுகள்",
        "questions_heading": "மருத்துவரிடம் கேட்க வேண்டிய கேள்விகள்",
        "actions_heading": "செயல் படிகள்",
        "abstract_only_note": "குறிப்பு: சுருக்கத்தின் அடிப்படையில் மட்டுமே தயாரிக்கப்பட்டது (முழு ஆய்வுக் கட்டுரை கட்டணச் சுவருக்குப் பின் உள்ளது).",
        "funding_label": "ஆய்வு நிதி:",
        "interactive_story_label": "ஊடாடும் வழிகாட்டி:",
        "study_source_label": "மூல ஆய்வு:",
        "svg_summary": "100 நபர் கட்டம்: {still} சதுரங்கள் (இன்னும் நிகழ்கிறது), {prevented} வைரங்கள் (தடுக்கப்பட்டது), {adverse} முக்கோணங்கள் (கூடுதல் பக்க விளைவு), {no_event} வட்டங்கள் (நிகழ்வில்லை).",
        "study_design_labels": {
            "rct": "சீரற்ற மருத்துவ ஆய்வு",
            "cohort": "தொகுப்பு ஆய்வு",
            "case_control": "நோயாளி-கட்டுப்பாட்டு ஆய்வு",
            "systematic_review": "முறையான மீளாய்வு",
            "meta_analysis": "மெட்டா-பகுப்பாய்வு",
            "preclinical_animal_or_cell": "முன்-மருத்துவ விலங்கு அல்லது செல் ஆய்வக ஆய்வு",
            "other": "மருத்துவ ஆய்வு",
        },
        "grade_labels": {"high": "உயர்", "moderate": "நடுத்தர", "low": "குறைவு", "very_low": "மிகக் குறைவு"},
        "status_labels": {
            "ai_draft": "AI வரைவு",
            "clinician_reviewed": "மருத்துவர் மதிப்பாய்வு செய்தது",
            "approved_for_patient_use": "நோயாளர் பயன்பாட்டிற்கு அனுமதிக்கப்பட்டது",
            "clinician_verified": "மருத்துவர் மதிப்பாய்வு செய்தது",
        },
    },
    "es": {
        "title_suffix": "Folleto Clínico A4 para Pacientes",
        "actions_aria": "Acciones del folleto",
        "back_to_story": "← Volver a la guía interactiva",
        "print_btn": "Imprimir folleto A4 para pacientes",
        "study_label": "Estudio:",
        "preclinical_people": "0 pacientes humanos — estudio preclínico de laboratorio",
        "people_unit": "personas",
        "certainty_label": "Certeza (GRADE):",
        "status_label": "Estado:",
        "qr_label": "Escanee para abrir la guía interactiva multilingüe",
        "qr_caption": "Escanee para audio, lectura fácil e idiomas",
        "takeaways_heading": "Puntos Clave",
        "out_of_100": "De cada 100 personas",
        "harms_heading": "Posibles Efectos Secundarios y Límites",
        "questions_heading": "Preguntas para su Médico",
        "actions_heading": "Pasos de Acción Seguros",
        "abstract_only_note": "Nota: Resumen elaborado solo con el resumen público (texto completo bajo muro de pago editorial).",
        "funding_label": "Financiación del estudio:",
        "interactive_story_label": "Guía interactiva:",
        "study_source_label": "Fuente del estudio:",
        "svg_summary": "Cuadrícula de 100 personas: {still} cuadrados (aún ocurre), {prevented} rombos (evitado), {adverse} triángulos (efecto secundario adicional), {no_event} círculos (sin evento).",
        "study_design_labels": {
            "rct": "ensayo clínico aleatorizado",
            "cohort": "estudio de cohortes",
            "case_control": "estudio de casos y controles",
            "systematic_review": "revisión sistemática",
            "meta_analysis": "metaanálisis",
            "preclinical_animal_or_cell": "estudio preclínico en animales o células",
            "other": "estudio clínico",
        },
        "grade_labels": {"high": "Alta", "moderate": "Moderada", "low": "Baja", "very_low": "Muy Baja"},
        "status_labels": {
            "ai_draft": "Borrador de IA",
            "clinician_reviewed": "Revisado por Clínico",
            "approved_for_patient_use": "Aprobado para Uso del Paciente",
            "clinician_verified": "Revisado por Clínico",
        },
    },
}


def build_static_icon_array_svg(
    ctrl_per_100: int,
    tx_per_100: int,
    adverse_per_100: int = 0,
    caption_template: str | None = None,
    direction: str = "ltr",
) -> str:
    """Builds a print-safe, color-blind-safe 4-shape 100-person SVG array for the A4 clinic handout."""
    prevented = max(0, ctrl_per_100 - tx_per_100)
    still = max(0, min(100, tx_per_100))
    adverse = min(max(0, adverse_per_100), max(0, 100 - still - prevented))
    cell = 22
    pad = 8
    size = cell * 10 + pad * 2
    shapes: list[str] = []
    for i in range(100):
        r, c = divmod(i, 10)
        vis_c = (9 - c) if direction == "rtl" else c
        cx = pad + vis_c * cell + cell // 2
        cy = pad + r * cell + cell // 2
        if i < still:
            shapes.append(f'<rect x="{cx - 6}" y="{cy - 6}" width="12" height="12" fill="#a62639" stroke="#181c20" stroke-width="1"/>')
        elif i < still + prevented:
            shapes.append(f'<polygon points="{cx},{cy - 7} {cx + 7},{cy} {cx},{cy + 7} {cx - 7},{cy}" fill="#0b6e4f" stroke="#181c20" stroke-width="1"/>')
        elif i < still + prevented + adverse:
            shapes.append(f'<polygon points="{cx},{cy - 7} {cx + 7},{cy + 6} {cx - 7},{cy + 6}" fill="#b45309" stroke="#181c20" stroke-width="1"/>')
        else:
            shapes.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="#dbe4ee" stroke="#404852" stroke-width="1"/>')

    no_event = max(0, 100 - still - prevented - adverse)
    tpl_str = caption_template or (
        "100-person outcome grid: {still} squares (still occurs), {prevented} diamonds (prevented), "
        "{adverse} triangles (extra side effect), {no_event} circles (no event)."
    )
    caption = tpl_str.format(still=still, prevented=prevented, adverse=adverse, no_event=no_event)
    return (
        f'<svg viewBox="0 0 {size} {size}" width="220" height="220" role="img" '
        f'aria-label="{caption}" xmlns="http://www.w3.org/2000/svg">'
        f"<title>{caption}</title>"
        + "".join(shapes)
        + "</svg>"
    )


def generate_clinic_handout(
    clinical_ir: ClinicalStoryIR,
    bundle: LocalizedStoryboardBundle,
    output_dir: str,
    public_story_url: str | None = None,
    filename: str = "handout.html",
) -> dict[str, Any]:
    """Generates a printable A4 clinic one-pager (`handout.html`) with a scannable ISO/IEC 18004 QR code SVG."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    ui = HANDOUT_UI_I18N.get(bundle.locale, HANDOUT_UI_I18N["en"])
    lir = bundle.storyboard.localized_ir or {}

    base_url = public_story_url or clinical_ir.source_url
    target_url = base_url
    if filename != "handout.html" and public_story_url and "?" not in public_story_url and "#" not in public_story_url:
        target_url = f"{public_story_url}?locale={bundle.locale}"

    qr_svg = generate_qr_svg(
        url=target_url,
        label=ui["qr_label"],
        pixel_size=128,
    )
    arr = clinical_ir.primary_outcome.icon_array_100
    static_svg = build_static_icon_array_svg(
        ctrl_per_100=arr.control_events_per_denom,
        tx_per_100=arr.treatment_events_per_denom,
        adverse_per_100=arr.adverse_events_per_denom,
        caption_template=ui["svg_summary"],
        direction=bundle.direction,
    )

    localized_measurements = lir.get("measurements")
    if isinstance(localized_measurements, list) and localized_measurements:
        measurements_view = localized_measurements
    else:
        measurements_view = [
            {"label": m.label, "display_si_first": m.display_si_first}
            for m in clinical_ir.primary_outcome.measurements_converted
        ]

    study_design_label = lir.get("study_design_label") or ui["study_design_labels"].get(
        clinical_ir.study_design, clinical_ir.study_design.replace("_", " ")
    )
    grade_label = lir.get("grade_label") or ui["grade_labels"].get(
        clinical_ir.grade_certainty, clinical_ir.grade_certainty.replace("_", " ")
    )
    review_status_label = ui["status_labels"].get(
        clinical_ir.review_status,
        lir.get("review_status_label") or clinical_ir.review_status.replace("_", " "),
    )
    followup_window = lir.get("followup_window") or clinical_ir.followup_window
    plain_delta_sentence = lir.get("plain_delta_sentence") or arr.plain_delta_sentence
    key_harms = lir.get("key_harms") if isinstance(lir.get("key_harms"), list) else clinical_ir.key_harms
    funding_summary = (
        (lir.get("funding_and_coi") or {}).get("plain_funding_summary")
        if isinstance(lir.get("funding_and_coi"), dict)
        else None
    ) or (clinical_ir.funding_and_coi.plain_funding_summary if clinical_ir.funding_and_coi else "")
    medical_disclaimer = lir.get("medical_disclaimer") or clinical_ir.medical_disclaimer
    back_href = "index.html" if filename == "handout.html" else f"index.html?locale={bundle.locale}"

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml", "j2"]),
    )
    tpl = env.get_template("handout.html.j2")
    rendered = tpl.render(
        clinical_ir=clinical_ir,
        storyboard=bundle.storyboard,
        direction=bundle.direction,
        qr_svg=qr_svg,
        static_icon_array_svg=static_svg,
        public_url=target_url,
        ui=ui,
        back_href=back_href,
        study_design_label=study_design_label,
        followup_window=followup_window,
        grade_label=grade_label,
        review_status_label=review_status_label,
        clinician_signoff=clinical_ir.clinician_signoff,
        measurements_view=measurements_view,
        plain_delta_sentence=plain_delta_sentence,
        key_harms=key_harms,
        funding_summary=funding_summary,
        medical_disclaimer=medical_disclaimer,
    )
    handout_path = out / filename
    handout_path.write_text(rendered, encoding="utf-8")
    js_src = TEMPLATES_DIR / "handout.js"
    js_dst = out / "handout.js"
    if js_src.exists() and (not js_dst.exists() or js_dst.read_text(encoding="utf-8") != js_src.read_text(encoding="utf-8")):
        shutil.copy2(js_src, js_dst)
    return {
        "handout_path": str(handout_path.resolve()),
        "qr_target_url": base_url if filename == "handout.html" else target_url,
        "qr_svg": qr_svg,
    }
