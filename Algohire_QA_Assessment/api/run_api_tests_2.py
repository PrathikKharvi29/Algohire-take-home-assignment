"""Second, targeted Restful-booker batch: reproduces documented curl examples exactly and checks filter semantics."""
import base64, json, os, time, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = "https://restful-booker.herokuapp.com"
USER, PASS = os.environ["RB_USER"], os.environ["RB_PASS"]
LOG, TOK = [], {"t": None}


def call(tid, method, path, body=None, headers=None, raw=None, note=""):
    h = dict(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            st, tx, hd = r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        st, tx, hd = e.code, e.read().decode("utf-8", "replace"), dict(e.headers)
    ms = int((time.perf_counter() - t0) * 1000)
    e = {"id": tid, "note": note, "method": method, "path": path, "request_headers": h,
         "request_body": data.decode() if data else None, "status": status_ if False else st, "ms": ms,
         "content_type": hd.get("Content-Type"), "response_body": tx[:500]}
    e = json.loads(json.dumps(e).replace(TOK["t"] or "\0", "<TOKEN>"))
    LOG.append(e)
    print(f"{tid:7} {method:6} {path:34} -> {st} {ms}ms {e['response_body'][:100]!r}")
    time.sleep(0.4)
    return st, tx


status_ = None
J = {"Content-Type": "application/json"}
JA = {"Content-Type": "application/json", "Accept": "application/json"}
bk = lambda ci, co: {"firstname": "QA", "lastname": "Filter", "totalprice": 100, "depositpaid": False,
                     "bookingdates": {"checkin": ci, "checkout": co}, "additionalneeds": "None"}

_, t = call("T-01", "POST", "/auth", {"username": USER, "password": PASS}, J, note="token")
TOK["t"] = json.loads(t)["token"]
ck = {"Cookie": f"token={TOK['t']}"}

# 1. Documented curl for POST /booking sends only Content-Type (no Accept)
s, t = call("DX-01", "POST", "/booking", bk("2031-09-10", "2031-09-12"), J, note="exact documented POST example: Content-Type only")
# 2. text/xml payload per docs
xml = b"<booking><firstname>QA</firstname><lastname>Xml</lastname><totalprice>50</totalprice><depositpaid>true</depositpaid><bookingdates><checkin>2031-10-01</checkin><checkout>2031-10-02</checkout></bookingdates></booking>"
call("DX-02", "POST", "/booking", raw=xml, headers={"Content-Type": "text/xml", "Accept": "application/json"}, note="text/xml request body")
# 3. documented GET example sends no headers at all
s, t = call("DX-03", "POST", "/booking", bk("2031-09-10", "2031-09-12"), JA, note="create for filter tests")
fid = json.loads(t)["bookingid"]
call("DX-04", "GET", f"/booking/{fid}", note="exact documented GET example: no headers")
# 4. filter semantics: documented as checkin >= value, checkout >= value
def ids(path):
    s, t = call("FL", "GET", path, note="filter")
    try:
        return [x["bookingid"] for x in json.loads(t)]
    except Exception:
        return None
print("filter checkin=2031-09-09 includes?", fid in (ids("/booking?firstname=QA&lastname=Filter&checkin=2031-09-09") or []))
print("filter checkin=2031-09-11 includes? (doc says >= so should NOT)", fid in (ids("/booking?firstname=QA&lastname=Filter&checkin=2031-09-11") or []))
print("filter checkout=2031-09-13 includes? (doc says >= so should NOT)", fid in (ids("/booking?firstname=QA&lastname=Filter&checkout=2031-09-13") or []))
print("filter checkout=2031-09-11 includes?", fid in (ids("/booking?firstname=QA&lastname=Filter&checkout=2031-09-11") or []))
# 5. PUT with partial payload (docs: full update) and PATCH with Basic auth
basic = {"Authorization": "Basic " + base64.b64encode(f"{USER}:{PASS}".encode()).decode()}
call("DX-05", "PUT", f"/booking/{fid}", {"firstname": "OnlyFirst"}, dict(JA, **ck), note="PUT partial body")
call("DX-06", "PATCH", f"/booking/{fid}", {"lastname": "ViaBasic"}, dict(JA, **basic), note="PATCH with Basic auth")
call("DX-07", "PATCH", f"/booking/{fid}", {"totalprice": -1}, dict(JA, **ck), note="PATCH negative price")
call("DX-08", "GET", f"/booking/{fid}", headers={"Accept": "application/json"}, note="read after patches")
# 6. token wrongly used as an Authorization scheme / header on GET (public endpoint)
call("DX-09", "GET", f"/booking/{fid}", headers={"Accept": "application/json", "Cookie": "token=garbage"}, note="invalid token on public GET is ignored?")
call("DX-10", "DELETE", f"/booking/{fid}", headers=ck, note="cleanup")
call("DX-11", "GET", "/booking?firstname=QA&lastname=Filter", note="leftover check")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidence", "api-run-2.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"run_at_utc": datetime.now(timezone.utc).isoformat(), "calls": len(LOG), "log": LOG}, f, indent=1)
print("calls", len(LOG))
