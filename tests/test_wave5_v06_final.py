from pathlib import Path

from mcp_server.tools.clinical_math import evaluate_continuous_outcome_mcid
from mcp_server.tools.ingest import ingest_local_pdf, parse_pubmed_xml_record
from mcp_server.tools.readability import audit_readability_and_easy_read

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_repo_hygiene_files_present():
    for fname in ("LICENSE", ".gitignore", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md"):
        p = REPO_ROOT / fname
        assert p.exists() and p.stat().st_size > 100, f"Missing or empty {fname}"
    assert "Apache License" in (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")


def test_local_pdf_ingest_with_pypdf(tmp_path: Path):
    # Create a real minimal valid single-page PDF using pypdf's PdfWriter + minimal text stream
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
    )
    stream = DecodedStreamObject()
    stream.set_data(
        b"BT /F1 12 Tf 72 720 Td (Randomized trial DOI 10.1056/NEJMoa1911303 NCT03036124 Funding: Supported by AstraZeneca.) Tj ET"
    )
    page[NameObject("/Contents")] = writer._add_object(stream)
    pdf_file = tmp_path / "sample_trial.pdf"
    with open(pdf_file, "wb") as fh:
        writer.write(fh)

    res = ingest_local_pdf(str(pdf_file))
    assert res["evidence_completeness"] == "local_pdf"
    assert res["doi"] == "10.1056/NEJMoa1911303"
    assert res["nct_id"] == "NCT03036124"
    assert res["industry_sponsored_hint"] is True


def test_cjk_and_multilingual_readability_linter():
    zh_bad = audit_readability_and_easy_read(
        plain_blocks=["如果您晕倒了，请立即去教育部。"],
        easy_read_blocks=["这是一个故意写得非常非常长而且完全没有停顿超过三十个汉字的简体中文易读模式测试句子，应当被拦截。"],
        locale="zh-Hans",
    )
    assert zh_bad["passed"] is False
    assert len(zh_bad["plain_violations"]) == 1
    assert len(zh_bad["easy_read_violations"]) == 1

    zh_good = audit_readability_and_easy_read(
        plain_blocks=["如果您感到头晕，请立刻前往急诊室。"],
        easy_read_blocks=["每天按时吃药。", "有头晕时告诉医生。"],
        locale="zh-Hans",
    )
    assert zh_good["passed"] is True

    es_bad = audit_readability_and_easy_read(
        plain_blocks=["Llame al doctor si pasa afuera."],
        easy_read_blocks=["Tome una pastilla al día."],
        locale="es",
    )
    assert es_bad["passed"] is False


def test_continuous_mcid_and_pubmed_funding_parser():
    m = evaluate_continuous_outcome_mcid("Systolic Blood Pressure", "mmHg", 148.0, 144.0, 136.0, 5.0, "lower_is_better")
    assert m.mean_difference == -8.0
    assert m.exceeds_mcid is True

    xml = """<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>
        <Journal><Title>Lancet</Title></Journal><ArticleTitle>BP Study</ArticleTitle>
        <Abstract><AbstractText>Results.</AbstractText></Abstract>
        <GrantList><Grant><Agency>MRC UK</Agency><GrantID>MR/001</GrantID></Grant></GrantList>
        <PublicationTypeList><PublicationType>Clinical Trial</PublicationType></PublicationTypeList>
        </Article><CoiStatement>No competing interests declared.</CoiStatement>
        </MedlineCitation></PubmedArticle></PubmedArticleSet>"""
    rec = parse_pubmed_xml_record(xml, "555555")
    assert rec["grants"] == ["MRC UK (MR/001)"]
    assert "No competing interests" in rec["coi_statement"]


def test_dotenv_loader_populates_unset_keys(tmp_path: Path, monkeypatch):
    from mcp_server.tools.http_client import load_dotenv_if_present

    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text('MEDSTORY_TEST_DOTENV_KEY="hello@example.org"\n# comment\n', encoding="utf-8")
    monkeypatch.delenv("MEDSTORY_TEST_DOTENV_KEY", raising=False)
    load_dotenv_if_present(dotenv_file)
    assert "hello@example.org" == __import__("os").environ.get("MEDSTORY_TEST_DOTENV_KEY")


def test_news_id_extraction_ignores_stray_html_pmcid():
    from mcp_server.tools.ingest import _extract_primary_ids_from_news

    excerpt = "Journal Reference: DOI: 10.1001/jamanetworkopen.2026.38303."
    raw_html = '<aside>Related ad PMC6342479</aside><p>DOI: 10.1001/jamanetworkopen.2026.38303</p>'
    pmid, pmcid, doi = _extract_primary_ids_from_news(excerpt, raw_html)
    assert pmid is None
    assert pmcid is None
    assert doi == "10.1001/jamanetworkopen.2026.38303"


def test_pubmed_xml_ignores_reference_list_article_ids():
    xml = """<PubmedArticleSet><PubmedArticle>
        <MedlineCitation><Article>
            <Journal><Title>Cardiovasc Diabetol</Title></Journal>
            <ArticleTitle>Primary RCT</ArticleTitle>
            <Abstract><AbstractText>Results.</AbstractText></Abstract>
            <PublicationTypeList><PublicationType>Randomized Controlled Trial</PublicationType></PublicationTypeList>
        </Article></MedlineCitation>
        <PubmedData>
            <ArticleIdList>
                <ArticleId IdType="pubmed">43004293</ArticleId>
                <ArticleId IdType="pmc">PMC13746418</ArticleId>
                <ArticleId IdType="doi">10.1186/s12933-026-03297-8</ArticleId>
            </ArticleIdList>
            <ReferenceList><Reference><ArticleIdList>
                <ArticleId IdType="pmc">PMC8481734</ArticleId>
                <ArticleId IdType="doi">10.1177/14791641211011016</ArticleId>
            </ArticleIdList></Reference></ReferenceList>
        </PubmedData>
    </PubmedArticle></PubmedArticleSet>"""
    rec = parse_pubmed_xml_record(xml, "43004293")
    assert rec["pmcid"] == "PMC13746418"
    assert rec["doi"] == "10.1186/s12933-026-03297-8"


def test_local_pdf_ingest_multiline_funding_heading(tmp_path: Path):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
    )
    stream = DecodedStreamObject()
    stream.set_data(
        b"BT /F1 12 Tf 72 720 Td (Funding) Tj 0 -18 Td (Supported by Novo Nordisk grant NN-2025.) Tj ET"
    )
    page[NameObject("/Contents")] = writer._add_object(stream)
    pdf_file = tmp_path / "multiline_funding.pdf"
    with open(pdf_file, "wb") as fh:
        writer.write(fh)

    res = ingest_local_pdf(str(pdf_file))
    assert "Novo Nordisk" in res["funding_and_coi_hint"]
    assert res["industry_sponsored_hint"] is True


def test_templates_enforce_unit_badges_role_and_url_wrapping():
    templates_dir = REPO_ROOT / "mcp_server" / "templates"
    index_j2 = (templates_dir / "index.html.j2").read_text(encoding="utf-8")
    styles_css = (templates_dir / "styles.css").read_text(encoding="utf-8")
    handout_j2 = (templates_dir / "handout.html.j2").read_text(encoding="utf-8")

    assert 'id="unit-badges" class="unit-badges" role="group"' in index_j2
    assert "overflow-wrap: anywhere;" in styles_css
    assert 'class="abstract-only-banner"' in handout_j2


def test_preclinical_zero_human_patients_rendering(tmp_path: Path):
    from mcp_server.schemas.clinical_ir import ClinicalStoryIR, RetractionInfo
    from mcp_server.schemas.storyboard import (
        BackTranslationAudit,
        DualTrackAct,
        LocalizedStoryboardBundle,
        PatientActionItem,
        PatientStoryboardJSON,
    )
    from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
    from mcp_server.tools.compiler import compile_medstory_bundle

    risk = compute_clinical_risk_and_units("human clinical benefit (not yet tested)", "Preclinical", 50, 100, 50, 100)
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/43165685/",
        pmid="43165685",
        title="Preclinical Lab Study",
        study_design="preclinical_animal_or_cell",
        evidence_completeness="abstract_only",
        sample_size_total=0,
        followup_window="Preclinical lab study",
        population_summary="Mouse and tissue culture models (0 human patients).",
        intervention_summary="Hormone blockade in lab models",
        comparator_summary="Control tissue",
        primary_outcome=risk,
        grade_certainty="very_low",
        grade_plain_reason="Preclinical animal and cell study with no human trials yet.",
        retraction=RetractionInfo(status="clean"),
    )
    acts = [
        DualTrackAct(
            act_key=k,  # type: ignore[arg-type]
            heading_plain="Step",
            heading_easy_read="Step",
            plain_paragraphs=["Lab study only."],
            easy_read_bullets=["Lab study only."],
            visual_type=vt,  # type: ignore[arg-type]
            visual_alt_short="Lab summary.",
            visual_long_description="No humans enrolled yet.",
            usp_pictogram_id="general_instruction",
        )
        for k, vt in [
            ("what_happens_in_body", "mechanism_diagram"),
            ("people_like_me", "cohort_card"),
            ("act_vs_wait_100_people", "icon_array_100"),
            ("harms_and_certainty", "harms_grade_meter"),
            ("today_actions_and_doctor_questions", "action_checklist"),
        ]
    ]
    sb = PatientStoryboardJSON(
        story_id="preclinical-zero-test",
        locale="en",
        title_plain="Lab Study",
        title_easy_read="Lab Study",
        key_takeaways=["Lab study only.", "Human trials are still needed."],
        acts=acts,
        patient_actions=[
            PatientActionItem(
                action_id="ask-doc",
                polarity="DISCUSS_WITH_DOCTOR",
                plain_text="Talk with your doctor before changing treatment.",
                easy_read_text="Talk with your doctor first.",
                usp_pictogram_id="talk_to_doctor",
            )
        ],
        doctor_questions=["Is this tested in humans?", "Should I change pills?", "What are proven options?"],
        glossary={"Ferroptosis": "Iron-linked cell death."},
    )
    bundle = LocalizedStoryboardBundle(
        locale="en",
        direction="ltr",
        preferred_unit_system="si",
        storyboard=sb,
        audit=BackTranslationAudit(
            locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
        ),
    )
    compile_medstory_bundle(ir, [bundle], str(tmp_path), offline_mode=True)
    assert "0 human patients (preclinical laboratory study)" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "0 human patients — preclinical lab study" in (tmp_path / "handout.html").read_text(encoding="utf-8")


def test_localized_mechanism_role_badges_multilocale_handout_and_video_precache(tmp_path: Path):
    import json

    from mcp_server.schemas.clinical_ir import ClinicalStoryIR, MechanismNode, RetractionInfo
    from mcp_server.schemas.storyboard import (
        BackTranslationAudit,
        DualTrackAct,
        LocalizedStoryboardBundle,
        PatientActionItem,
        PatientStoryboardJSON,
    )
    from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
    from mcp_server.tools.compiler import compile_medstory_bundle
    from mcp_server.tools.mechanism_diagram import build_mechanism_diagram

    zh_mech = build_mechanism_diagram(
        title="机制图",
        accessible_description="三步实验室机制。",
        nodes=[
            MechanismNode(node_id="m1", title="起始", detail="阻断信号。", stage_role="problem"),
            MechanismNode(node_id="m2", title="传导", detail="蛋白下降。", stage_role="intervention"),
            MechanismNode(node_id="m3", title="结果", detail="仍待试验。", stage_role="patient_outcome"),
        ],
        role_badges={"problem": "起始变化", "intervention": "信号传导", "patient_outcome": "研究局限"},
    )
    assert "起始变化" in zh_mech.inline_svg
    assert "Problem" not in zh_mech.inline_svg

    risk = compute_clinical_risk_and_units("outcome", "1 year", 20, 100, 10, 100)
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/43165685/",
        pmid="43165685",
        title="Test Study",
        study_design="rct",
        evidence_completeness="abstract_only",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults.",
        intervention_summary="Drug A",
        comparator_summary="Placebo",
        primary_outcome=risk,
        mechanism_diagram=zh_mech,
        grade_certainty="low",
        grade_plain_reason="Small trial.",
        retraction=RetractionInfo(status="clean"),
    )

    def _make_bundle(loc: str, lir: dict | None = None) -> LocalizedStoryboardBundle:
        acts = [
            DualTrackAct(
                act_key=k,  # type: ignore[arg-type]
                heading_plain=f"{loc} {k}",
                heading_easy_read=f"{loc} {k}",
                plain_paragraphs=["Short text."],
                easy_read_bullets=["Short text."],
                visual_type=vt,  # type: ignore[arg-type]
                visual_alt_short="Alt.",
                visual_long_description="Long alt.",
                usp_pictogram_id="general_instruction",
            )
            for k, vt in [
                ("what_happens_in_body", "mechanism_diagram"),
                ("people_like_me", "cohort_card"),
                ("act_vs_wait_100_people", "icon_array_100"),
                ("harms_and_certainty", "harms_grade_meter"),
                ("today_actions_and_doctor_questions", "action_checklist"),
            ]
        ]
        sb = PatientStoryboardJSON(
            story_id="multi-locale-video-test",
            locale=loc,
            direction="ltr",
            title_plain=f"Title {loc}",
            title_easy_read=f"Title {loc}",
            key_takeaways=["Takeaway 100.", "Takeaway 20."],
            acts=acts,
            patient_actions=[
                PatientActionItem(
                    action_id="a1",
                    polarity="DISCUSS_WITH_DOCTOR",
                    plain_text="Talk with doctor.",
                    easy_read_text="Ask doctor.",
                    usp_pictogram_id="talk_to_doctor",
                )
            ],
            doctor_questions=["Q1?", "Q2?", "Q3?"],
            glossary={"Term": "Def"},
            localized_ir=lir or {},
        )
        return LocalizedStoryboardBundle(
            locale=loc,
            direction="ltr",
            preferred_unit_system="si",
            storyboard=sb,
            audit=BackTranslationAudit(
                locale=loc, passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
            ),
        )

    en_b = _make_bundle("en")
    zh_b = _make_bundle(
        "zh-Hans",
        {
            "study_design_label": "随机对照临床试验",
            "followup_window": "1 年",
            "plain_delta_sentence": "每 100 人减少 10 例事件。",
        },
    )
    compiled = compile_medstory_bundle(
        ir,
        [en_b, zh_b],
        str(tmp_path),
        offline_mode=True,
        video_files={"en": "video/story_en.mp4", "zh-Hans": "video/story_zh-Hans.mp4"},
        video_vtt_files={"en": "video/story_en.vtt", "zh-Hans": "video/story_zh-Hans.vtt"},
    )
    assert "handout_zh-Hans.html" in compiled["files_written"]
    zh_handout = (tmp_path / "handout_zh-Hans.html").read_text(encoding="utf-8")
    assert "研究类型：" in zh_handout
    assert "核心要点" in zh_handout
    assert "每 100 人减少 10 例事件。" in zh_handout
    assert "Key Takeaways" not in zh_handout

    data = json.loads((tmp_path / "story-data.json").read_text(encoding="utf-8"))
    assert data["handout_files"]["zh-Hans"] == "handout_zh-Hans.html"
    assert data["video_files"]["zh-Hans"] == "video/story_zh-Hans.mp4"
    assert data["video_vtt_files"]["zh-Hans"] == "video/story_zh-Hans.vtt"
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert "./handout_zh-Hans.html" in sw
    assert "./video/story_zh-Hans.mp4" in sw
    assert "./video/story_zh-Hans.vtt" in sw


def test_six_locale_handout_and_template_nmt_audit_hooks():
    from mcp_server.tools.clinic_handout import HANDOUT_UI_I18N

    for loc in ("en", "zh-Hans", "ms", "ar", "ta", "es"):
        assert loc in HANDOUT_UI_I18N
        assert HANDOUT_UI_I18N[loc]["takeaways_heading"]

    templates_dir = REPO_ROOT / "mcp_server" / "templates"
    index_j2 = (templates_dir / "index.html.j2").read_text(encoding="utf-8")
    styles_css = (templates_dir / "styles.css").read_text(encoding="utf-8")
    assert 'id="safety-audit-disclosure"' in index_j2
    assert 'translate="no"' in index_j2
    assert "position: static;" in styles_css


def test_mechanism_diagram_cjk_wrapping_rtl_and_badge_dedup():
    from mcp_server.schemas.clinical_ir import MechanismNode
    from mcp_server.tools.mechanism_diagram import build_mechanism_diagram

    zh_spec = build_mechanism_diagram(
        title="阻断雄激素如何削弱前列腺细胞保护盾",
        accessible_description="实验室机制四步图。",
        nodes=[
            MechanismNode(node_id="n1", title="激素信号受阻", detail="阻断雄激素会清除前列腺细胞的雄激素信号。", stage_role="problem"),
            MechanismNode(node_id="n2", title="双保护信号下降", detail="细胞内 NKX3.1 与邻近多效蛋白信号同步下降。", stage_role="intervention"),
            MechanismNode(node_id="n3", title="仅属实验室发现", detail="仅见于小鼠与培养组织，仍需人体临床试验。", stage_role="patient_outcome"),
        ],
        role_badges={"problem": "1. 起始变化", "intervention": "信号传导", "patient_outcome": "研究局限"},
    )
    assert "1. 起始变化" in zh_spec.inline_svg
    assert "1. 1." not in zh_spec.inline_svg
    assert 'fill="var(--ms-accent-fg)"' in zh_spec.inline_svg
    assert 'direction="ltr"' in zh_spec.inline_svg

    ar_spec = build_mechanism_diagram(
        title="آلية العمل المخبرية",
        accessible_description="أربع خطوات مخبرية.",
        nodes=[
            MechanismNode(node_id="a1", title="حجب الهرمون", detail="يوقف حجب الهرمونات إشارة الأندروجين في الخلايا.", stage_role="problem"),
            MechanismNode(node_id="a2", title="انخفاض الحاميين", detail="تنخفض إشارة NKX3.1 الداخلية مع بليوتروفين.", stage_role="intervention"),
            MechanismNode(node_id="a3", title="اكتشاف مخبري", detail="أُثبت في الفئران فقط ولا تزال التجارب البشرية مطلوبة.", stage_role="patient_outcome"),
        ],
        role_badges={"problem": "البداية", "intervention": "التأثير", "patient_outcome": "النتيجة"},
        direction="rtl",
    )
    assert 'direction="rtl"' in ar_spec.inline_svg
    assert 'text-anchor="start"' in ar_spec.inline_svg


def test_handout_csp_safe_and_sw_range_ignore_search(tmp_path: Path):
    from mcp_server.schemas.clinical_ir import ClinicalStoryIR, RetractionInfo
    from mcp_server.schemas.storyboard import (
        BackTranslationAudit,
        DualTrackAct,
        LocalizedStoryboardBundle,
        PatientActionItem,
        PatientStoryboardJSON,
    )
    from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
    from mcp_server.tools.compiler import compile_medstory_bundle
    from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate

    risk = compute_clinical_risk_and_units("outcome", "1 year", 20, 100, 10, 100)
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/43165685/",
        pmid="43165685",
        title="CSP & SW Test Study",
        study_design="rct",
        evidence_completeness="abstract_only",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults.",
        intervention_summary="Drug A",
        comparator_summary="Placebo",
        primary_outcome=risk,
        grade_certainty="low",
        grade_plain_reason="Small trial.",
        retraction=RetractionInfo(status="clean"),
    )

    def _bundle(loc: str) -> LocalizedStoryboardBundle:
        acts = [
            DualTrackAct(
                act_key=k,  # type: ignore[arg-type]
                heading_plain=f"{loc} {k}",
                heading_easy_read=f"{loc} {k}",
                plain_paragraphs=["Short text."],
                easy_read_bullets=["Short text."],
                visual_type=vt,  # type: ignore[arg-type]
                visual_alt_short="Alt.",
                visual_long_description="Long alt.",
                usp_pictogram_id="general_instruction",
            )
            for k, vt in [
                ("what_happens_in_body", "mechanism_diagram"),
                ("people_like_me", "cohort_card"),
                ("act_vs_wait_100_people", "icon_array_100"),
                ("harms_and_certainty", "harms_grade_meter"),
                ("today_actions_and_doctor_questions", "action_checklist"),
            ]
        ]
        sb = PatientStoryboardJSON(
            story_id="csp-sw-test",
            locale=loc,
            direction="ltr",
            title_plain=f"Title {loc}",
            title_easy_read=f"Title {loc}",
            key_takeaways=["Takeaway 100.", "Takeaway 20."],
            acts=acts,
            patient_actions=[
                PatientActionItem(
                    action_id="a1",
                    polarity="DISCUSS_WITH_DOCTOR",
                    plain_text="Talk with doctor.",
                    easy_read_text="Ask doctor.",
                    usp_pictogram_id="talk_to_doctor",
                )
            ],
            doctor_questions=["Q1?", "Q2?", "Q3?"],
            glossary={"Term": "Def"},
        )
        return LocalizedStoryboardBundle(
            locale=loc,
            direction="ltr",
            preferred_unit_system="si",
            storyboard=sb,
            audit=BackTranslationAudit(
                locale=loc, passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
            ),
        )

    compiled = compile_medstory_bundle(
        ir,
        [_bundle("en"), _bundle("zh-Hans")],
        str(tmp_path),
        offline_mode=True,
    )
    assert "handout.js" in compiled["files_written"]
    assert (tmp_path / "handout.js").exists()

    for hname in ("handout.html", "handout_zh-Hans.html"):
        h_html = (tmp_path / hname).read_text(encoding="utf-8")
        assert "onclick=" not in h_html
        assert 'src="handout.js"' in h_html

    sw_js = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert '"./handout.js"' in sw_js
    assert "ignoreSearch: true" in sw_js
    assert "206" in sw_js
    assert "Content-Range" in sw_js

    gate = verify_wcag_and_fidelity_gate(str(tmp_path), ir)
    assert gate["passed"] is True
    assert gate["static_a11y_checks"]["has_csp_safe_handout"] is True


def test_static_icon_array_rtl_mirroring():
    from mcp_server.tools.clinic_handout import build_static_icon_array_svg

    ltr_svg = build_static_icon_array_svg(50, 50, direction="ltr")
    rtl_svg = build_static_icon_array_svg(50, 50, direction="rtl")
    # Cell 0: pad=8, cell=22, half=11 -> LTR cx=19 (x=13), RTL cx=8+9*22+11=217 (x=211)
    assert '<rect x="13" y="13"' in ltr_svg
    assert '<rect x="211" y="13"' in rtl_svg


def test_panel_beat_schema_audit_bridge_and_lazy_video_sw(tmp_path: Path):
    import json

    from mcp_server.schemas.clinical_ir import ClinicalStoryIR, MechanismNode, RetractionInfo
    from mcp_server.schemas.storyboard import (
        BackTranslationAudit,
        DualTrackAct,
        LocalizedStoryboardBundle,
        PanelBeat,
        PatientActionItem,
        PatientStoryboardJSON,
    )
    from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
    from mcp_server.tools.compiler import compile_medstory_bundle
    from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
    from mcp_server.tools.safe_localize import verify_backtranslation_safety
    from mcp_server.tools.video_bridge import export_remotion_video_spec

    mech = build_mechanism_diagram(
        title="Mechanism",
        accessible_description="Three steps.",
        nodes=[
            MechanismNode(node_id="n1", title="Step 1", detail="Signal drops.", stage_role="problem"),
            MechanismNode(node_id="n2", title="Step 2", detail="Shield weakens.", stage_role="intervention"),
            MechanismNode(node_id="n3", title="Step 3", detail="Lab only.", stage_role="patient_outcome"),
        ],
    )
    assert 'data-node-index="0"' in mech.inline_svg
    assert 'class="mech-edge"' in mech.inline_svg

    risk = compute_clinical_risk_and_units("outcome", "1 year", 20, 100, 10, 100)
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/43165685/",
        pmid="43165685",
        title="PanelBeat Audit Study",
        study_design="rct",
        evidence_completeness="abstract_only",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults.",
        intervention_summary="Drug A",
        comparator_summary="Placebo",
        primary_outcome=risk,
        mechanism_diagram=mech,
        grade_certainty="low",
        grade_plain_reason="Small trial.",
        retraction=RetractionInfo(status="clean"),
    )

    def _sb(beat_num: str) -> PatientStoryboardJSON:
        acts = [
            DualTrackAct(
                act_key=k,  # type: ignore[arg-type]
                heading_plain=f"Act {k}",
                heading_easy_read=f"Act {k}",
                plain_paragraphs=["200 people took part."],
                easy_read_bullets=["200 people joined."],
                visual_type=vt,  # type: ignore[arg-type]
                visual_alt_short="Alt.",
                visual_long_description="Long alt.",
                usp_pictogram_id="general_instruction",
                beats=[
                    PanelBeat(
                        beat_id=f"{k}-b1",
                        visual_kind="cohort_spotlight" if k == "people_like_me" else "mechanism_step",
                        spatial_label=f"{beat_num} label",
                        spoken_line=f"{beat_num} patients joined.",
                        highlight_index=0,
                    )
                ],
            )
            for k, vt in [
                ("what_happens_in_body", "mechanism_diagram"),
                ("people_like_me", "cohort_card"),
                ("act_vs_wait_100_people", "icon_array_100"),
                ("harms_and_certainty", "harms_grade_meter"),
                ("today_actions_and_doctor_questions", "action_checklist"),
            ]
        ]
        return PatientStoryboardJSON(
            story_id="panel-beat-test",
            locale="en",
            direction="ltr",
            title_plain="Title",
            title_easy_read="Title",
            key_takeaways=["Takeaway 200.", "Takeaway 10."],
            acts=acts,
            patient_actions=[
                PatientActionItem(
                    action_id="a1",
                    polarity="DISCUSS_WITH_DOCTOR",
                    plain_text="Talk with doctor.",
                    easy_read_text="Ask doctor.",
                    usp_pictogram_id="talk_to_doctor",
                )
            ],
            doctor_questions=["Q1?", "Q2?", "Q3?"],
            glossary={"Term": "Def"},
        )

    bad_audit = verify_backtranslation_safety(_sb("200"), _sb("999"), "zh-Hans")
    assert bad_audit.passed is False
    assert bad_audit.numeric_parity_ok is False

    bridge_info = export_remotion_video_spec(ir, _sb("200"), str(tmp_path))
    assert bridge_info["beat_count"] >= 5
    props = json.loads((tmp_path / "remotion-props.json").read_text(encoding="utf-8"))
    assert len(props["beats"]) >= 5

    b_en = LocalizedStoryboardBundle(
        locale="en",
        direction="ltr",
        preferred_unit_system="si",
        storyboard=_sb("200"),
        audit=BackTranslationAudit(
            locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
        ),
    )
    compile_medstory_bundle(
        ir,
        [b_en],
        str(tmp_path),
        offline_mode=True,
        video_files={"en": "video/story_en.mp4"},
        video_vtt_files={"en": "video/story_en.vtt"},
    )
    sw_text = (tmp_path / "sw.js").read_text(encoding="utf-8")
    precache_block = sw_text.split("const RUNTIME_VIDEO_URLS")[0]
    runtime_block = sw_text.split("const RUNTIME_VIDEO_URLS")[1].split("function isRuntimeVideoUrl")[0]
    assert "./video/story_en.mp4" not in precache_block
    assert "./video/story_en.vtt" in precache_block
    assert "./video/story_en.mp4" in runtime_block


def test_mcp_surface_six_skills_storyboard_options_and_gate(tmp_path):
    import asyncio
    import json

    from mcp_server.schemas.clinical_ir import ClinicalStoryIR, MechanismNode, RetractionInfo
    from mcp_server.schemas.storyboard import (
        BackTranslationAudit,
        DualTrackAct,
        LocalizedStoryboardBundle,
        PanelBeat,
        PatientActionItem,
        PatientStoryboardJSON,
    )
    from mcp_server.server import get_panel_beat_spec_resource, mcp, medstory_from_url
    from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
    from mcp_server.tools.compiler import compile_medstory_bundle
    from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
    from mcp_server.tools.preflight import run_preflight_check
    from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate
    from mcp_server.tools.video_bridge import export_remotion_video_spec

    tools = asyncio.run(mcp.list_tools())
    resources = asyncio.run(mcp.list_resources())
    assert len(tools) == 20
    assert len(resources) == 3
    resource_uris = {str(r.uri) for r in resources}
    assert "medstory://schemas/panel-beat-spec" in resource_uris

    beat_spec = get_panel_beat_spec_resource()
    assert beat_spec["caption_pacing_caps"]["zh_ja_max_cps"] == 9
    assert "16:9" in beat_spec["aspect_ratios"]

    prompt_text = medstory_from_url("https://pubmed.ncbi.nlm.nih.gov/31535829/")
    assert "PanelBeat" in prompt_text
    assert "medstory-motion-storyboard" in prompt_text

    skills_root = Path(__file__).resolve().parent.parent / "skills"
    expected_skills = (
        "medstory-orchestrator",
        "medstory-clinical-evidence",
        "medstory-plain-easy-read",
        "medstory-safe-localization",
        "medstory-a11y-multimodal",
        "medstory-motion-storyboard",
    )
    for skill_name in expected_skills:
        skill_md = (skills_root / skill_name / "SKILL.md").read_text(encoding="utf-8")
        assert f"name: {skill_name}" in skill_md

    preflight = asyncio.run(run_preflight_check(check_live_network=False, run_eval=False))
    assert preflight["manifests_and_assets"]["storyboard_renderer_present"] is True
    assert preflight["manifests_and_assets"]["six_agent_skills_present"] is True

    risk = compute_clinical_risk_and_units("Heart event", "1 year", 20, 100, 10, 100)
    mech = build_mechanism_diagram(
        "Mechanism",
        "How it works",
        [
            MechanismNode(node_id="a", title="Step A", detail="First", stage_role="problem"),
            MechanismNode(node_id="b", title="Step B", detail="Second", stage_role="intervention"),
            MechanismNode(node_id="c", title="Step C", detail="Third", stage_role="patient_outcome"),
        ],
    )
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
        title="Trial Study",
        evidence_completeness="full_text",
        study_design="rct",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults.",
        intervention_summary="Drug A",
        comparator_summary="Placebo",
        primary_outcome=risk,
        mechanism_diagram=mech,
        grade_certainty="low",
        grade_plain_reason="Small trial.",
        retraction=RetractionInfo(status="clean"),
    )
    acts = [
        DualTrackAct(
            act_key=k,  # type: ignore[arg-type]
            heading_plain=f"Act {k}",
            heading_easy_read=f"Act {k}",
            plain_paragraphs=["200 people took part."],
            easy_read_bullets=["200 people joined."],
            visual_type=vt,  # type: ignore[arg-type]
            visual_alt_short="Alt.",
            visual_long_description="Long alt.",
            usp_pictogram_id="general_instruction",
            beats=[
                PanelBeat(
                    beat_id=f"{k}-b1",
                    visual_kind="cohort_spotlight" if k == "people_like_me" else "mechanism_step",
                    spatial_label="200 adults",
                    spoken_line="200 adults joined this trial.",
                    highlight_index=0,
                )
            ],
        )
        for k, vt in [
            ("what_happens_in_body", "mechanism_diagram"),
            ("people_like_me", "cohort_card"),
            ("act_vs_wait_100_people", "icon_array_100"),
            ("harms_and_certainty", "harms_grade_meter"),
            ("today_actions_and_doctor_questions", "action_checklist"),
        ]
    ]
    sb = PatientStoryboardJSON(
        story_id="gate-test",
        locale="en",
        direction="ltr",
        title_plain="Title",
        title_easy_read="Title",
        key_takeaways=["Takeaway 200.", "Takeaway 10."],
        acts=acts,
        patient_actions=[
            PatientActionItem(
                action_id="a1",
                polarity="DISCUSS_WITH_DOCTOR",
                plain_text="Talk with doctor.",
                easy_read_text="Ask doctor.",
                usp_pictogram_id="talk_to_doctor",
            )
        ],
        doctor_questions=["Q1?", "Q2?", "Q3?"],
        glossary={"Term": "Def"},
    )
    bridge = export_remotion_video_spec(
        ir,
        sb,
        str(tmp_path),
        motion_profile="reduced",
        aspect_ratio="16:9",
        render_mp4=False,
    )
    assert bridge["motion_profile"] == "reduced"
    assert bridge["aspect_ratio"] == "16:9"
    assert "--profile=reduced --aspect=16:9" in bridge["render_command"]
    props = json.loads((tmp_path / "remotion-props.json").read_text(encoding="utf-8"))
    assert props["width"] == 1920
    assert props["height"] == 1080
    assert props["motion_profile"] == "reduced"
    assert props["aspect_ratio"] == "16:9"

    b_en = LocalizedStoryboardBundle(
        locale="en",
        direction="ltr",
        preferred_unit_system="si",
        storyboard=sb,
        audit=BackTranslationAudit(
            locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
        ),
    )
    compile_medstory_bundle(
        ir,
        [b_en],
        str(tmp_path),
        offline_mode=True,
        video_files={"en": "video/story_en.mp4"},
        video_vtt_files={"en": "video/story_en.vtt"},
    )
    gate = verify_wcag_and_fidelity_gate(str(tmp_path), ir)
    assert gate["passed"] is True
    assert gate["static_a11y_checks"]["has_kinetic_storyboard"] is True
    assert gate["static_a11y_checks"]["has_secondary_video_drawer"] is True
    assert gate["static_a11y_checks"]["has_lazy_sw_video_cache"] is True




