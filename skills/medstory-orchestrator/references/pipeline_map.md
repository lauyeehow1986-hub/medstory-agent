# MedStory v0.3 Fat-MCP / Thin-Skill Pipeline Map

1. URL / PMID / DOI -> `ingest_medical_source` -> PubMed + Europe PMC + OpenAlex + Crossref Retraction Watch + ClinicalTrials.gov v2 + Trafilatura.
2. PICO keywords -> `find_higher_level_evidence` -> PubMed `systematic[sb]` + `"Cochrane Database Syst Rev"[Journal]` + OpenAlex Reviews.
3. Outcomes & labs -> `compute_clinical_risk_and_units` / `convert_hr_or_to_absolute_risk` + `project_time_horizons` -> 100- & 1,000-person icon arrays, Year 1/3/5 scrubber, 14-analyte SI/US unit converter.
4. Everyday biology -> `build_mechanism_diagram` -> Accessible Mermaid (`accTitle`/`accDescr`) + zero-CDN inline SVG (`role="img"`, `<title>`, `<desc>`).
5. Jargon list -> `resolve_ontology_glossary` -> 18-term multilingual registry + MedlinePlus Connect SNOMED CT OID `2.16.840.1.113883.6.96`.
6. Dual-track draft + `list_clinical_pictograms` -> `audit_readability_and_easy_read` -> Grade <= 8.0, Easy Read <= 15 words/sentence, standardized USP SVG pictograms.
7. Localized draft + blind back-translation -> `verify_backtranslation_safety` -> 100% numeric parity + STOP/CONTINUE polarity lock.
8. Approved bundles -> `synthesize_synced_audio` -> `compile_medstory_bundle` -> `verify_wcag_and_fidelity_gate` + Playwright `@axe-core/playwright` CI.
