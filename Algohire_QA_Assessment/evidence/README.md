# Evidence index

All times 2026-12-05 (IST), Windows 11 Enterprise, IDE-embedded Playwright Chromium (Chrome/158 UA) unless stated.

## Files in this folder

| File | What it is | Used by |
|---|---|---|
| `api-run.json` | 53 request/response records from `api/run_api_tests.py` (auth, chain, permissions, doc checks, validation) | BUG-API-01 to 06, Part 4 |
| `api-run-2.json` | 16 records from `api/run_api_tests_2.py` (exact doc examples, filters, PATCH/Basic) | BUG-API-01, BUG-API-02 |
| `sql-output-sqlite-crosscheck.json` | Output of every query in `sql/queries.sql` on a local SQLite cross-check (not PostgreSQL) | Part 5, BUG-DATA-01 |
| `apidoc_api_data.js.txt`, `apidoc_api_project.js.txt` | Verbatim copy of the public API documentation data, used to quote the docs. **They contain the docs' own example credential header; redact or delete both before publishing the repository** (the report cites the public URL instead) | Part 4.3 |

Tokens in `api-run*.json` are replaced with `<TOKEN>`; the Basic header is never logged.

## Screenshots (in this folder)

| File | Shows | Bug / test |
|---|---|---|
| `INT-CAL-01_room1_calendar_selected_vs_unavailable.png` | Reservation calendar: Selected 20 to 22 Dec spans 3 day cells for a 2-night stay (the earlier 24 to 26 Dec booking had been reset by the shared site by then) | BUG-UI-03, TC-UI-04 |
| `UX-CONTACT-01_empty_submit_errors.png` | Contact form after empty submit: 8 messages, unordered, two per field | BUG-UX-01 |
| `EXP1-home-mobile-375.png` | Home page at 375 px width after Check Availability (shows room 777 with placeholder text and broken image) | BUG-WEB-02, TC-UI-02 |
| `EXP2-home-after-check-availability-desktop.png` | Same page at desktop width | BUG-WEB-02 |
| `EXP2-reservation-room1-calendar.png` | Reservation page for room 1, July 2031 dates in URL but December calendar | BUG-WEB-03 |

Other website evidence: `website-get-probe.txt`, `website-get-probe-2.txt`, `website-get-probe-3.txt` (read-only GETs), `snapshot-home.yml` (accessibility tree of the home page).

## Observations recorded as text

**WEB-01 Room cards vs API (read-only).** `GET /ui-api/room` returned 200 with three rooms: `roomid 1 Single 101 price 100 [TV, WiFi, Safe] accessible true`, `roomid 2 Double 102 price 150 [TV, Radio, Safe] accessible true`, `roomid 3 Suite 103 price 225 [Radio, WiFi, Safe] accessible true`. The cards show £100, £150, £225 per night. Admin Rooms table shows the same rows. All rooms are `accessible: true`.

**WEB-02 Availability API.** `GET /api/booking/summary?roomid=1` returned `2026-02-01..02-05`, `2026-12-24..12-26`, `2026-12-05..12-06`. Room 3 had `2026-12-05..12-06`. Calendar for room 1 in December shows Unavailable across 24 and 25 only, and 5 Dec.

**WEB-03 Image alt text (home page).** Alt values in DOM order: `Single Room`, `Single Room`, `Single Room` (the Double and Suite cards), then three empty alt values (footer icons). Reservation page for room 1: `Room Image`, `Double`, `Suite`.

**WEB-04 Footer links.** `Home -> #`, `Rooms -> #`, `Booking -> #`, `Contact -> #`; three social icon links have empty text and `href="#"`.

**WEB-05 Form controls.** Date inputs: `<input class="form-control" type="text" value="05/12/2026">` (no id, name, label). Message: `<textarea data-testid="ContactDescription" class="form-control" id="description" rows="5">`, `element.labels` empty, no aria-label, no `aria-invalid`/`aria-describedby` on any contact field after an error.

**WEB-06 Contact validation.** `POST /ui-api/message` (empty form) returned 400 with body `["Message must be between 20 and 2000 characters.","Phone may not be blank","Subject may not be blank","Name may not be blank","Message may not be blank","Subject must be between 5 and 100 characters.","Email may not be blank","Phone must be between 11 and 21 characters."]`. Focus stayed on the Submit button.

**WEB-07 Price summary.** `/reservation/1`, 2 nights: `£100 x 2 nights £200`, `Cleaning fee £25`, `Service fee £15`, `Total £240`.

**ADMIN-01 Login and rooms.** `/admin` shows a Login form; after login (published demo credentials) the app opened `/admin/rooms`. Network: `POST /ui-api/auth/login` 200, `POST /ui-api/auth/validate` 200, `GET /ui-api/message/count` 200, `GET /ui-api/room` 200. Navigation: Rooms, Report, Branding, Messages (badge 5), Front Page, Logout. Nothing was created, edited or deleted.

**BLOCKED.** Clicking "Reserve Now" (would create a booking) and an automated delete of test bookings were refused by the environment's permission control, so those steps were not performed. About 16 bookings (VAL-01 to VAL-14 except VAL-06, DOC-07, DOC-08 and DX-02, all named QA/Form with unusual values) created by the API probes on the shared practice API were not removed by me (bulk deletion was refused); the practice API resets its data regularly.
