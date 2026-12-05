# Automation (bonus)

Three API-level automated checks written with Node's built-in test runner. They need no packages (Node 18+). Earlier on 2026-12-05 (Node v26, credentials set) all 3 passed; at 17:25 IST the room-contract test failed because of other testers' data (see "Known failure" below), so re-run before relying on this.

| Test | Covers | Why it was automated |
|---|---|---|
| `booking lifecycle` | TC-FN-01 style flow: create, read, PUT, PATCH, DELETE, then confirm it is gone. Asserts status, body, content type and response time. | Core data path; creates and removes its own booking (cleanup in `finally`), so the shared API stays clean. |
| `authentication` | TC-FN-08 / TC-NF-03: wrong password gives `{"reason":"Bad credentials"}` with HTTP 200 and no token; PUT with no credential, invalid cookie token and Bearer token all return 403. | Protects the security gate; sends no data that could be stored. |
| `website room API` | TC-INT-01: the website's `/api/room` returns complete, well-formed rooms with unique ids. | Read-only contract check that does not depend on prices that admins may change. |

## Run

```powershell
$env:RB_USER = '<practice API username>'   # from the Restful-booker docs
$env:RB_PASS = '<practice API password>'
node --test automation/api.test.mjs
```

Credentials are read only from `RB_USER` / `RB_PASS`; without them the two authenticated tests are skipped. `RB_BASE` and `WEB_BASE` override the target hosts (for example a local `restful-booker-platform`).

The tests assert today's documented behaviour, including the HTTP 200 on failed login, which is recorded as a documentation gap (BUG-API-05). If that behaviour is fixed to return 401, update the second test.

**Known failure on the shared site (2026-12-05 17:25 IST):** `website room API returns complete rooms` fails because another tester added room id 4 (number "101", the same as room 1) with an empty `features` list, and the test requires every room to have at least one feature. This is the shared-data flakiness described in Part 7 of the report. Decide whether an empty feature list is a defect (then keep the test and log it) or valid data (then relax `features.length > 0` to an `Array.isArray` check). The other tests were not run with credentials in this session.
