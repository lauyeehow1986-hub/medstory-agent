# Security & Clinical Safety Policy

## Reporting Security or Patient-Safety Vulnerabilities
**Do not open public GitHub issues for security vulnerabilities or life-threatening clinical safety bugs** (such as unit-conversion errors, back-translation polarity bypasses, or XSS/CSP escapes in compiled patient stories).

Please report privately using **GitHub Private Vulnerability Reporting** (`Security` tab -> `Report a vulnerability`) or contact the repository maintainers directly.

## Supported Versions
| Version | Supported |
| :--- | :---: |
| `0.6.x` | Yes |
| `< 0.6.0` | Upgrade to `0.6.x` |

## Clinical & Privacy Boundaries
- MedStory compiles **zero-tracking static patient stories** with a strict Content Security Policy (`default-src 'self'` in offline mode).
- Never feed Protected Health Information (PHI) or patient-identifiable hospital records into external public APIs (`ingest_medical_source`, `find_higher_level_evidence`). Use `ingest_local_pdf` only for published peer-reviewed scientific articles or de-identified educational materials.
- Never commit API keys (`NCBI_API_KEY`, `OPENALEX_API_KEY`) to `.agents/mcp.json`, `.mcp.json`, or `.env`.
