"""Follow-up Restful-booker run: (1) delete the disposable bookings created by earlier probe runs,
(2) capture "data problem -> can the API create it?" evidence for Part 5 (create, read back, delete).

Credentials come from env vars RB_USER / RB_PASS. Tokens are redacted before anything is saved.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

BASE = "https://restful-booker.herokuapp.com"
USER, PASS = os.environ["RB_USER"], os.environ["RB_PASS"]
HERE = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(HERE, "..", "evidence")
LOG, TOK = [], {"t": None}
JA = {"Content-Type": "application/json", "Accept": "application/json"}


def call(tid, method, path, body=None, headers=None, note=""):
    h = dict(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            st, tx = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        st, tx = e.code, e.read().decode("utf-8", "replace")
    ms = int((time.perf_counter() - t0) * 1000)
    safe_headers = {k: ("<REDACTED>" if k in ("Cookie", "Authorization") else v) for k, v in h.items()}
    LOG.append({"id": tid, "note": note, "method": method, "path": path, "request_headers": safe_headers,
                "request_body": data.decode() if data else None, "status": st, "ms": ms,
                "response_body": (tx or "").replace(TOK["t"] or "\0", "<TOKEN>")[:500]})
    print(f"{tid:8} {method:6} {path:24} -> {st} {ms}ms {tx[:90]!r}")
    time.sleep(0.4)
    return st, tx


# 1. IDs created by the earlier probe scripts (read from their own logs, never guessed)
ids = set()
for name in ("api-run.json", "api-run-2.json"):
    with open(os.path.join(EVID, name), encoding="utf-8") as f:
        for e in json.load(f)["log"]:
            if e["method"] == "POST" and e["path"] == "/booking" and e["status"] == 200:
                m = re.search(r'"bookingid":(\d+)', e["response_body"]) or re.search(r"<bookingid>(\d+)<", e["response_body"])
                if m:
                    ids.add(int(m.group(1)))

_, t = call("T-01", "POST", "/auth", {"username": USER, "password": PASS}, {"Content-Type": "application/json"}, "token")
TOK["t"] = json.loads(t)["token"]
ck = {"Cookie": f"token={TOK['t']}"}

for i in sorted(ids):
    call(f"CLEAN-{i}", "DELETE", f"/booking/{i}", headers=ck, note="cleanup of probe-created booking (404/405 = already gone)")

# 2. Data problems from Part 5 -> can the API create them?
base = {"firstname": "Sql", "lastname": "Audit", "totalprice": 8000, "depositpaid": False, "additionalneeds": "none"}
created = []
for tid, dates, note in (
    ("DATA-3", {"checkin": "2031-03-05", "checkout": "2031-03-03"}, "like bookings.id=3: checkout BEFORE checkin"),
    ("DATA-4", {"checkin": "2031-03-20", "checkout": "2031-03-20"}, "like bookings.id=4: checkin = checkout (zero nights)"),
):
    s, t = call(tid, "POST", "/booking", dict(base, bookingdates=dates), JA, note)
    bid = json.loads(t)["bookingid"]
    created.append(bid)
    call(tid + "-GET", "GET", f"/booking/{bid}", headers={"Accept": "application/json"}, note="read back: is the bad data persisted?")
# same booking twice (like payments 2 and 3 duplicated): API has no duplicate protection?
s1, t1 = call("DATA-DUP-1", "POST", "/booking", dict(base, bookingdates={"checkin": "2031-04-01", "checkout": "2031-04-03"}), JA, "duplicate test, first")
s2, t2 = call("DATA-DUP-2", "POST", "/booking", dict(base, bookingdates={"checkin": "2031-04-01", "checkout": "2031-04-03"}), JA, "duplicate test, identical second")
created += [json.loads(t1)["bookingid"], json.loads(t2)["bookingid"]]
for bid in created:
    call(f"CLEAN-{bid}", "DELETE", f"/booking/{bid}", headers=ck, note="cleanup")

with open(os.path.join(EVID, "api-run-3-followup.json"), "w", encoding="utf-8") as f:
    json.dump({"run_at_utc": datetime.now(timezone.utc).isoformat(), "calls": len(LOG), "log": LOG}, f, indent=1)
print("calls", len(LOG))
