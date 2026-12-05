# Algohire QA Engineer take-home

Everything below was produced on 2026-12-05 (IST). **Read "Gaps" before submitting.**

## Index

| # | Deliverable | Path |
|---|---|---|
| 1 | This README | `README.md` |
| 2 | Report: Parts 1, 2, 4 (findings), 5 (summary), 6, 7 (PDF, Markdown source, PDF builder) | `report/report.pdf`, `report/report.md`, `report/build_pdf.py` |
| 3 | 35 test cases, 8 marked "automate first" | `test-cases/test-cases.csv` |
| 4 | Postman collection (24 requests, 7-step chain), blank environment, probe scripts | `api/collection.json`, `api/environment.example.json`, `api/run_api_tests*.py` |
| 5 | SQL: schema, seed, 4 required queries, data audit A01 to A18, constraints | `sql/queries.sql` (+ `sqlite_crosscheck.py`) |
| 6 | Evidence index and logs | `evidence/README.md`, `evidence/api-run*.json`, `evidence/sql-output-sqlite-crosscheck.json` |
| 7 | Automation (bonus): 3 Node tests, README | `automation/api.test.mjs`, `automation/README.md` |
| 8 | Walkthrough video | **not recorded** (see Gaps) |

## Scope and environment

- **Tested:** automationintesting.online (public site, read-only admin visit) and restful-booker.herokuapp.com (API). Public hosted instances, no local run.
- **Environment:** Windows 11 Enterprise 10.0.26200 (64-bit), IDE-embedded Playwright browser (Chromium engine, Chrome/158 user agent), viewports 1280x1000, 929x981, 375x800. API calls from Python 3.15 and Node 26.
- **Rules followed:** made-up data only; under 100 API calls; no load or security testing; no external browser opened.

## Gaps (things not done, so nothing is overstated)

- Exploratory sessions were 8 to 20 minutes each, not 45 to 60.
- Website booking submission ("Reserve Now") was blocked, so the website-request replay in Postman was not done.
- SQL was cross-checked on SQLite; run `sql/queries.sql` on PostgreSQL (dbfiddle.uk) and paste the output before submitting.
- The Postman collection was generated and its requests executed by script; Newman was not run.
- The walkthrough video and the GitHub repository were not created.
- Regenerate the PDF after any edit to `report/report.md` with `python report/build_pdf.py` (needs Edge or Chrome installed; it prints `report/report.html` to PDF).

### Clean-up to do before publishing

- **Credentials:** `evidence/api-run*.json`, `evidence/apidoc_*.txt` and `api/run_api_tests.py` contain the practice API's published demo login (`admin` / its docs password, and its Base64 form). Replace both with `<REDACTED>` (or delete the `apidoc_*.txt` files; the report cites the public docs URL instead).
- **Stray files:** delete the `.playwright-mcp/` folder in the project root, and either review or delete `api/run_followup.py` (never run), `api/cleanup_my_bookings.py`, `api/scrub_tokens.py`, `api/gen_collection.py`, `sql/schema_and_data.sql` (duplicates the setup inside `queries.sql`), `sql/build_fiddle_inputs.py`, `sql/_fiddle_*.sql`, `report/md_to_pdf.py` and `report/check_pdf.py` (old hand-drawn PDF writer, replaced by `build_pdf.py`).
- **Shared API:** about 16 probe bookings created by `api/run_api_tests*.py` remain on the shared practice API; it resets itself regularly.
- **Test-case CSV:** open it in Excel via Data > From Text/CSV with UTF-8 so the pound sign and Japanese sample text display correctly.

## AI use (5 lines)

AI (an agent in VS Code) planned the work, ran the probes and drafted the report, test cases, SQL and code.
Every API and website observation was captured from real requests and is stored in `evidence/`.
SQL results were checked against hand calculations and a SQLite run; expected values (for example totals) were recomputed by hand.
I must still reproduce each bug myself and be ready to explain it live.
Nothing in this repository should contain tokens, passwords or real personal data once the clean-up items above are done.
