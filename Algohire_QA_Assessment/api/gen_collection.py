"""Generates api/collection.json (Postman v2.1) and api/environment.example.json.

Assertions encode the behaviour OBSERVED on 2026-12-05 (see evidence/api-run*.json). Requests marked
[DOC MISMATCH] / [BUG] assert today's actual behaviour so the run is green; the title says what is wrong.
Secrets stay blank: set username/password in a local Postman environment only.
"""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
BK = {"firstname": "QA", "lastname": "Candidate", "totalprice": 8000, "depositpaid": False,
      "bookingdates": {"checkin": "2031-05-10", "checkout": "2031-05-12"}, "additionalneeds": "Late arrival"}
UPD = {"firstname": "QA", "lastname": "Candidate", "totalprice": 12000, "depositpaid": True,
       "bookingdates": {"checkin": "2031-05-10", "checkout": "2031-05-13"}, "additionalneeds": "Breakfast"}
JSONH = [("Content-Type", "application/json"), ("Accept", "application/json")]
COOKIE = ("Cookie", "token={{token}}")

PRE_TIME = "pm.test('response time < 3000 ms', () => pm.expect(pm.response.responseTime).to.be.below(3000));"


def item(name, method, path, status, headers=None, body=None, tests=None, desc="", prereq=None):
    t = [f"pm.test('status is {status}', () => pm.response.to.have.status({status}));", PRE_TIME] + (tests or [])
    url = {"raw": "{{baseUrl}}" + path, "host": ["{{baseUrl}}"], "path": [p for p in path.split("?")[0].strip("/").split("/") if p]}
    if "?" in path:
        url["query"] = [{"key": kv.split("=")[0], "value": kv.split("=")[1]} for kv in path.split("?")[1].split("&")]
    req = {"method": method, "header": [{"key": k, "value": v} for k, v in (headers or [])], "url": url, "description": desc}
    if body is not None:
        req["body"] = {"mode": "raw", "raw": json.dumps(body) if not isinstance(body, str) else body}
    ev = [{"listen": "test", "script": {"type": "text/javascript", "exec": t}}]
    if prereq:
        ev.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": prereq}})
    return {"name": name, "event": ev, "request": req}


ctype_json = "pm.test('Content-Type is JSON', () => pm.expect(pm.response.headers.get('Content-Type')).to.include('application/json'));"
auth_body = {"username": "{{username}}", "password": "{{password}}"}

chain = [
    item("CH-01 Create token", "POST", "/auth", 200, [("Content-Type", "application/json")], auth_body, [
        ctype_json,
        "const j = pm.response.json(); pm.test('token present', () => pm.expect(j.token).to.be.a('string').and.not.empty);",
        "pm.collectionVariables.set('token', pm.response.json().token);"],
        "Credentials come from the local environment (username/password); the token is stored only at run time."),
    item("CH-02 Create booking", "POST", "/booking", 200, JSONH, BK, [
        ctype_json,
        "const j = pm.response.json(); pm.test('booking echoed', () => { pm.expect(j.bookingid).to.be.a('number'); pm.expect(j.booking).to.deep.equal(" + json.dumps(BK) + "); });",
        "pm.collectionVariables.set('bookingId', pm.response.json().bookingid);"]),
    item("CH-03 Read it back", "GET", "/booking/{{bookingId}}", 200, [("Accept", "application/json")], None, [
        ctype_json, "pm.test('matches created data', () => pm.expect(pm.response.json()).to.deep.equal(" + json.dumps(BK) + "));"]),
    item("CH-04 Full update (cookie token)", "PUT", "/booking/{{bookingId}}", 200, JSONH + [COOKIE], UPD, [
        "pm.test('totalprice updated', () => pm.expect(pm.response.json().totalprice).to.eql(12000));",
        "pm.test('checkout updated', () => pm.expect(pm.response.json().bookingdates.checkout).to.eql('2031-05-13'));"]),
    item("CH-05 Partial update", "PATCH", "/booking/{{bookingId}}", 200, JSONH + [COOKIE], {"additionalneeds": "Quiet room"}, [
        "const j = pm.response.json(); pm.test('only additionalneeds changed', () => { pm.expect(j.additionalneeds).to.eql('Quiet room'); pm.expect(j.firstname).to.eql('QA'); pm.expect(j.totalprice).to.eql(12000); });"]),
    item("CH-06 Delete", "DELETE", "/booking/{{bookingId}}", 201, [COOKIE], None, [
        "pm.test('body is Created', () => pm.expect(pm.response.text()).to.eql('Created'));"],
        "Documented as 201 Created. Note: 201 is odd for DELETE but matches the docs."),
    item("CH-07 Confirm it is gone", "GET", "/booking/{{bookingId}}", 404, [("Accept", "application/json")], None, [
        "pm.test('Not Found body', () => pm.expect(pm.response.text()).to.eql('Not Found'));"]),
]

other = [
    item("AU-01 Auth wrong password [DOC GAP: 200]", "POST", "/auth", 200, [("Content-Type", "application/json")], {"username": "{{username}}", "password": "wrong-password"}, [
        "const j = pm.response.json(); pm.test('reason, no token', () => { pm.expect(j.reason).to.eql('Bad credentials'); pm.expect(j.token).to.be.undefined; });"],
        "Failed login returns HTTP 200 with a reason, not 401. Docs only show the success case."),
    item("AU-02 Auth unknown user", "POST", "/auth", 200, [("Content-Type", "application/json")], {"username": "nobody-qa", "password": "x"}, [
        "pm.test('same generic reason', () => pm.expect(pm.response.json().reason).to.eql('Bad credentials'));"]),
    item("AU-03 Auth empty object", "POST", "/auth", 200, [("Content-Type", "application/json")], {}, [
        "pm.test('Bad credentials', () => pm.expect(pm.response.json().reason).to.eql('Bad credentials'));"]),
    item("AU-04 Auth malformed JSON", "POST", "/auth", 400, [("Content-Type", "application/json")], "{not json", []),
    item("PM-01 PUT without credentials", "PUT", "/booking/1", 403, JSONH, UPD, [
        "pm.test('Forbidden', () => pm.expect(pm.response.text()).to.eql('Forbidden'));"],
        "Uses id 1 only because it is rejected before any change; no data is modified."),
    item("PM-02 PUT invalid token", "PUT", "/booking/1", 403, JSONH + [("Cookie", "token=invalid")], UPD, []),
    item("PM-03 PATCH without credentials", "PATCH", "/booking/1", 403, JSONH, {"firstname": "Pat"}, []),
    item("PM-04 DELETE without credentials", "DELETE", "/booking/1", 403, [], None, []),
    item("PM-05 PUT Bearer token (unsupported)", "PUT", "/booking/1", 403, JSONH + [("Authorization", "Bearer {{token}}")], UPD, [],
         "Bearer is not documented and is rejected."),
    item("DOC-01 [DOC MISMATCH] GET booking without Accept -> 418", "GET", "/booking/1", 418, [], None, [
        "pm.test('teapot body', () => pm.expect(pm.response.text()).to.eql(\"I'm a Teapot\"));"],
        "Docs list Accept default application/json and the doc curl omits it; the API returns 418."),
    item("DOC-02 [DOC MISMATCH] POST booking exactly as documented (no Accept) -> 418", "POST", "/booking", 418, [("Content-Type", "application/json")], BK, [],
         "Documented curl sends only Content-Type. Creates nothing because it is rejected."),
    item("DOC-03 XML response via Accept", "GET", "/booking/1", 200, [("Accept", "application/xml")], None, [
        "pm.test('XML', () => pm.expect(pm.response.headers.get('Content-Type')).to.include('xml'));"]),
    item("DOC-04 [DOC MISMATCH] checkout filter behaves as <=, docs say >=", "GET", "/booking?checkout=2031-09-11", 200, [], None, [
        "pm.test('array', () => pm.expect(pm.response.json()).to.be.an('array'));"],
        "Doc: bookings with checkout >= value. Observed: a booking with checkout 2031-09-12 was returned for checkout=2031-09-13 and NOT for checkout=2031-09-11. Reproduce with a booking you create."),
    item("EDGE-01 Unknown booking id", "GET", "/booking/999999999", 404, [("Accept", "application/json")], None, []),
    item("EDGE-02 [BUG] DELETE unknown id -> 405 not 404", "DELETE", "/booking/999999999", 405, [COOKIE], None, [
        "pm.test('Method Not Allowed body', () => pm.expect(pm.response.text()).to.eql('Method Not Allowed'));"]),
    item("EDGE-03 [BUG] Invalid date filter -> 500", "GET", "/booking?checkin=not-a-date", 500, [], None, []),
    item("EDGE-04 [BUG] Missing firstname -> 500 (should be 400)", "POST", "/booking", 500, JSONH,
         {"lastname": "Candidate", "totalprice": 1, "depositpaid": False, "bookingdates": {"checkin": "2031-06-10", "checkout": "2031-06-11"}}, []),
]

col = {"info": {"name": "Algohire QA - Restful-booker (evidence-based)",
                "description": "Chain CH-01..07 plus negative/permission/doc-mismatch requests. Secrets are blank. Observed 2026-12-05.",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
       "item": [{"name": "Chained flow (run in order)", "item": chain}, {"name": "Auth, permissions, docs, edge cases", "item": other}],
       "variable": [{"key": "baseUrl", "value": "https://restful-booker.herokuapp.com"}, {"key": "username", "value": ""},
                    {"key": "password", "value": ""}, {"key": "token", "value": ""}, {"key": "bookingId", "value": ""}]}
with open(os.path.join(here, "collection.json"), "w", encoding="utf-8") as f:
    json.dump(col, f, indent=2)
env = {"name": "Restful-booker (fill locally, never commit)", "values": [{"key": k, "value": "", "enabled": True} for k in ("baseUrl_override", "username", "password", "token")]}
with open(os.path.join(here, "environment.example.json"), "w", encoding="utf-8") as f:
    json.dump(env, f, indent=2)
print("requests:", sum(len(g["item"]) for g in col["item"]))
