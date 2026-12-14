# MedStory Clinician Review & Sign-Off SOP

All MedStory bundles start cleanly labeled **`ai_draft`** until a qualified clinician inspects the extracted clinical facts, confirms the 5-point patient safety checklist, and signs the bundle using **`medstory-review`**.

---

## 1. 3-Tier Governance Ladder

| Status Value | Meaning | Requirements |
|---|---|---|
| `ai_draft` | Automated Fat-MCP output | Default state after generation; passes 14 automated safety & WCAG gates. |
| `clinician_reviewed` | Peer-checked by a clinician | Signed `ClinicianSignOff` attestation with valid `content_sha256`. |
| `approved_for_patient_use` | Ready for clinic distribution | Valid `content_sha256` **plus** all 5 mandatory `checklist_items` confirmed `True`. |

> **Tamper-Evident Guarantee:** `compute_clinical_content_sha256()` binds the `ClinicianSignOff` record to every primary outcome figure, continuous MCID outcome, harm item, GRADE rating, retraction notice, dual-track act, `PanelBeat`, patient action polarity, and doctor question across all compiled locales. If any number or patient copy is edited after signing, `verify_clinician_signoff()` and `verify_wcag_and_fidelity_gate()` immediately detect the mismatch (`tampered=True`) and downgrade the rendered page and A4 QR handouts back to **`ai_draft`**.

---

## 2. 3-Minute Human-in-the-Loop Workflow

### Step A — Inspect the 1-Page Clinical Dossier
```bash
uv run medstory-review inspect docs/dapa-tavi-rct
```
Verify these 5 checklist items against the primary paper:
1. **`absolute_risk_numbers_verified`**: Control vs. treatment rates per 100 / 1,000, NNT/NNH, follow-up window, and SI/US lab conversions match the source.
2. **`harms_and_exclusions_verified`**: Key adverse events, `abstract_only` limitations (if paywalled), and cohort exclusions accurately reflect the study population.
3. **`grade_certainty_verified`**: GRADE level (`high`, `moderate`, `low`, `very_low`) matches study design and risk-of-bias limitations.
4. **`backtranslation_safety_verified`**: All non-English locales passed blind back-translation numeric parity and polarity invariance.
5. **`patient_actions_safe`**: Action steps emphasize *"do not stop prescribed medicines without consulting your clinician"* and urgent-care guidance where appropriate.

### Step B — Sign Off the Bundle
```bash
uv run medstory-review sign docs/dapa-tavi-rct \
  --reviewer "Dr. Jane Tan" \
  --credentials "MBBS, MRCP" \
  --institution "Example Clinic" \
  --status approved_for_patient_use \
  --notes "Verified primary subgroup table and adverse-event wording against full text."
```
This attaches `ClinicianSignOff` with UTC timestamp and `content_sha256` to `story-data.json` and recompiles `index.html` and every `handout*.html`.

### Step C — Verify Integrity Before Distribution or Printing
```bash
uv run medstory-review verify dist/stories/<slug>
```
Returns exit code `0` when the signature matches `content_sha256` and exit code `1` if any post-approval tampering occurred.
