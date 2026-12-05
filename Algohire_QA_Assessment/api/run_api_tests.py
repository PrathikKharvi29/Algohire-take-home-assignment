"""Low-volume Restful-booker API probe. Logs every request/response to evidence/api-run.json.

Credentials come from env vars RB_USER / RB_PASS (the practice API publishes admin/password123
in its own docs). Tokens are redacted before anything is written to disk.
"""
import base64
import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

BASE = os.environ.get("RB_BASE", "https://restful-booker.herokuapp.com")
USER = os.environ["RB_USER"]
PASS = os.environ["RB_PASS"]
LOG = []
STATE = {"token": None}


def redact(s):
    if STATE["token"]:
        s = s.replace(STATE["token"], "<TOKEN>")
    return s.replace(base64.b64encode(f"{USER}:{PASS}".encode()).decode(), "<BASIC>")


def call(tid, method, path, body=None, headers=None, raw_body=None, note=""):
    h = dict(headers or {})
    data = raw_body if raw_body is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status, text, hdrs = r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        status, text, hdrs = e.code, e.read().decode("utf-8", "replace"), dict(e.headers)
    ms = int((time.perf_counter() - t0) * 1000)
    entry = {
        "id": tid, "note": note, "method": method, "path": path,
        "request_headers": {k: v for k, v in h.items()},
        "request_body": data.decode() if data else None,
        "status": status, "ms": ms,
        "content_type": hdrs.get("Content-Type"),
        "response_body": text[:600],
    }
    entry = json.loads(redact(json.dumps(entry)))
    LOG.append(entry)
    print(f"{tid:6} {method:6} {path:28} -> {status} {ms}ms  {entry['response_body'][:110]!r}")
    time.sleep(0.4)
    return status, text, hdrs


BK = {"firstname": "QA", "lastname": "Candidate", "totalprice": 8000, "depositpaid": False,
      "bookingdates": {"checkin": "2031-05-10", "checkout": "2031-05-12"}, "additionalneeds": "Late arrival"}


def j(t):
    try:
        return json.loads(t)
    except Exception:
        return None


# ---------- A. Authentication ----------
s, t, _ = call("AU-01", "POST", "/auth", {"username": USER, "password": PASS}, note="valid credentials")
STATE["token"] = (j(t) or {}).get("token")
call("AU-02", "POST", "/auth", {"username": USER, "password": "wrong-password"}, note="wrong password")
call("AU-03", "POST", "/auth", {"username": "nobody-qa", "password": "x"}, note="unknown user")
call("AU-04", "POST", "/auth", {}, note="empty JSON object")
call("AU-05", "POST", "/auth", raw_body=b"", headers={"Content-Type": "application/json"}, note="no body")
call("AU-06", "POST", "/auth", raw_body=b"{not json", headers={"Content-Type": "application/json"}, note="malformed JSON")
call("AU-07", "POST", "/auth", {"username": USER.upper(), "password": PASS}, note="username case variation")
call("AU-08", "POST", "/auth", {"username": USER, "password": PASS + " "}, note="password trailing space")

# ---------- B. Chained flow ----------
tok = STATE["token"]
ck = {"Cookie": f"token={tok}"}
s, t, _ = call("CH-01", "POST", "/booking", BK, headers={"Accept": "application/json"}, note="create booking")
bid = (j(t) or {}).get("bookingid")
call("CH-02", "GET", f"/booking/{bid}", headers={"Accept": "application/json"}, note="read back")
upd = dict(BK, totalprice=12000, depositpaid=True, additionalneeds="Breakfast")
upd["bookingdates"] = {"checkin": "2031-05-10", "checkout": "2031-05-13"}
call("CH-03", "PUT", f"/booking/{bid}", upd, headers=dict(ck, Accept="application/json"), note="full update, cookie token")
call("CH-04", "PATCH", f"/booking/{bid}", {"additionalneeds": "Quiet room"}, headers=dict(ck, Accept="application/json"), note="partial update")
call("CH-05", "GET", f"/booking/{bid}", headers={"Accept": "application/json"}, note="verify persisted update")
call("CH-06", "DELETE", f"/booking/{bid}", headers=ck, note="delete")
call("CH-07", "GET", f"/booking/{bid}", headers={"Accept": "application/json"}, note="confirm gone")
call("CH-08", "DELETE", f"/booking/{bid}", headers=ck, note="delete already-deleted booking")

# ---------- C. Permissions / credential styles on a disposable booking ----------
s, t, _ = call("PM-00", "POST", "/booking", BK, headers={"Accept": "application/json"}, note="disposable booking")
pid = (j(t) or {}).get("bookingid")
basic = "Basic " + base64.b64encode(f"{USER}:{PASS}".encode()).decode()
call("PM-01", "PUT", f"/booking/{pid}", upd, headers={"Accept": "application/json"}, note="PUT no credentials")
call("PM-02", "PUT", f"/booking/{pid}", upd, headers={"Accept": "application/json", "Cookie": "token=invalid"}, note="PUT invalid token")
call("PM-03", "PUT", f"/booking/{pid}", upd, headers={"Accept": "application/json", "Authorization": basic}, note="PUT Basic auth")
call("PM-04", "PUT", f"/booking/{pid}", upd, headers={"Accept": "application/json", "Authorization": "Basic " + base64.b64encode(b"admin:wrong").decode()}, note="PUT Basic wrong password")
call("PM-05", "PUT", f"/booking/{pid}", upd, headers={"Accept": "application/json", "Authorization": f"Bearer {tok}"}, note="PUT Bearer token (not documented)")
call("PM-06", "PATCH", f"/booking/{pid}", {"firstname": "Pat"}, headers={"Accept": "application/json"}, note="PATCH no credentials")
call("PM-07", "DELETE", f"/booking/{pid}", note="DELETE no credentials")
call("PM-08", "POST", "/booking", BK, headers=ck, note="POST booking with token (token not required)")
call("PM-09", "POST", f"/auth", {"username": USER, "password": PASS}, headers={"Authorization": basic}, note="auth endpoint with basic header too")

# ---------- D. Documentation comparison ----------
call("DOC-01", "GET", "/ping", note="doc: HealthCheck 201 Created")
call("DOC-02", "GET", f"/booking/{pid}", note="doc: Accept header optional? no Accept")
call("DOC-03", "GET", f"/booking/{pid}", headers={"Accept": "application/xml"}, note="doc: XML supported")
call("DOC-04", "GET", f"/booking/{pid}", headers={"Accept": "text/plain"}, note="unsupported Accept")
call("DOC-05", "GET", "/booking/999999999", note="nonexistent id")
call("DOC-06", "DELETE", "/booking/999999999", headers=ck, note="delete nonexistent id")
call("DOC-07", "POST", "/booking", BK, headers={"Accept": "application/xml", "Content-Type": "application/json"}, note="create with Accept xml")
call("DOC-08", "POST", "/booking", raw_body=b"firstname=Form&lastname=Url&totalprice=1&depositpaid=true&bookingdates[checkin]=2031-01-01&bookingdates[checkout]=2031-01-02",
     headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}, note="doc: URL-encoded body")
call("DOC-09", "GET", "/booking?firstname=QA&lastname=Candidate", note="filter by name")
call("DOC-10", "GET", "/booking?checkin=2031-05-01", note="filter by checkin")
call("DOC-11", "GET", "/booking?checkin=not-a-date", note="filter invalid date")

# ---------- E. Validation: what the API accepts ----------
def post(tid, mutate, note):
    b = json.loads(json.dumps(BK))
    mutate(b)
    return call(tid, "POST", "/booking", b, headers={"Accept": "application/json"}, note=note)

post("VAL-01", lambda b: b["bookingdates"].update(checkin="2031-06-12", checkout="2031-06-11"), "checkout before checkin")
post("VAL-02", lambda b: b["bookingdates"].update(checkin="2031-06-11", checkout="2031-06-11"), "zero-night stay")
post("VAL-03", lambda b: b.update(totalprice=-500), "negative totalprice")
post("VAL-04", lambda b: b.update(totalprice=0), "zero totalprice")
post("VAL-05", lambda b: b.update(firstname=""), "empty firstname")
post("VAL-06", lambda b: b.pop("firstname"), "missing firstname")
post("VAL-07", lambda b: b["bookingdates"].update(checkin="1999-01-01", checkout="1999-01-02"), "past dates")
post("VAL-08", lambda b: b["bookingdates"].update(checkin="2031-02-30", checkout="2031-02-31"), "impossible calendar dates")
post("VAL-09", lambda b: b.update(firstname="A" * 2000), "2000-char firstname")
post("VAL-10", lambda b: b.update(firstname="<script>x</script>&'\"", lastname="Ünï©ödé 名前"), "special chars / unicode")
post("VAL-11", lambda b: b.update(totalprice="abc"), "string totalprice")
post("VAL-12", lambda b: b.update(depositpaid="maybe"), "non-boolean depositpaid")
post("VAL-13", lambda b: b.update(totalprice=99999999999999999999), "huge totalprice")
post("VAL-14", lambda b: b.update(unexpected="field"), "unknown extra field")
post("VAL-15", lambda b: b.pop("bookingdates"), "missing bookingdates")

# ---------- cleanup of disposable booking ----------
call("CL-01", "DELETE", f"/booking/{pid}", headers=ck, note="cleanup disposable booking")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidence", "api-run.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"run_at_utc": datetime.now(timezone.utc).isoformat(), "base": BASE, "calls": len(LOG), "log": LOG}, f, indent=1)
print("calls:", len(LOG), "->", os.path.abspath(out))
