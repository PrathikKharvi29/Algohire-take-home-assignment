"""Deletes only the bookings created by this assessment's own probe runs (IDs read from the evidence logs)."""
import json, os, time, urllib.request, urllib.error

BASE = "https://restful-booker.herokuapp.com"
HERE = os.path.dirname(os.path.abspath(__file__))
ids = set()
for name in ("api-run.json", "api-run-2.json"):
    with open(os.path.join(HERE, "..", "evidence", name), encoding="utf-8") as f:
        for e in json.load(f)["log"]:
            if e["method"] == "POST" and e["path"] == "/booking" and e["status"] == 200:
                body = e["response_body"]
                try:
                    ids.add(json.loads(body)["bookingid"])
                except Exception:
                    import re
                    m = re.search(r"<bookingid>(\d+)</bookingid>", body)
                    if m:
                        ids.add(int(m.group(1)))

def req(method, path, body=None, headers=None):
    r = urllib.request.Request(BASE + path, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

_, t = req("POST", "/auth", json.dumps({"username": os.environ["RB_USER"], "password": os.environ["RB_PASS"]}).encode(), {"Content-Type": "application/json"})
cookie = {"Cookie": "token=" + json.loads(t)["token"]}
for i in sorted(ids):
    s, _ = req("DELETE", f"/booking/{i}", headers=cookie)
    print(i, s)
    time.sleep(0.3)
print("deleted candidates:", len(ids))
