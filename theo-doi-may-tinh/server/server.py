"""
May chu nhan du lieu tu cac agent va hien thi trang quan ly.
Chi dung thu vien chuan Python 3.9+. Chay:  python server.py
Mo trinh duyet:  http://<ip-may-chu>:8765   (dang nhap: admin / mat khau trong server_config.json)
"""
import base64
import json
import os
import sqlite3
import threading
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULT = {
    "host": "0.0.0.0",
    "port": 8765,
    "agent_token": "doi-ma-bi-mat-nay",
    "admin_user": "admin",
    "admin_password": "doi-mat-khau-nay",
    "db_file": "theodoi.db",
    "keep_days": 90,
    # trang web / ung dung danh dau "khong phuc vu cong viec"
    "flag_domains": ["facebook.com", "youtube.com", "tiktok.com", "shopee.vn",
                     "lazada.vn", "netflix.com", "instagram.com"],
    "flag_apps": [],
}


def load_config():
    cfg = dict(DEFAULT)
    p = os.path.join(HERE, "server_config.json")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


CFG = load_config()
DB_LOCK = threading.Lock()
DB = sqlite3.connect(os.path.join(HERE, CFG["db_file"]), check_same_thread=False)
DB.executescript("""
CREATE TABLE IF NOT EXISTS records (
  id INTEGER PRIMARY KEY,
  computer TEXT, user TEXT, app TEXT, title TEXT, domain TEXT,
  idle INTEGER, start TEXT, end TEXT, seconds INTEGER, day TEXT
);
CREATE INDEX IF NOT EXISTS idx_day ON records(day, computer);
CREATE UNIQUE INDEX IF NOT EXISTS idx_uniq ON records(computer, user, start, app, title);
CREATE TABLE IF NOT EXISTS seen (computer TEXT, user TEXT, last_seen TEXT, PRIMARY KEY(computer, user));
""")


def cleanup_old():
    with DB_LOCK:
        DB.execute("DELETE FROM records WHERE day < date('now', ?)", (f"-{int(CFG['keep_days'])} days",))
        DB.commit()


def category(app, domain):
    a = (app or "").lower()
    if a.startswith("zalo"):
        return "zalo"
    if domain:
        return "web"
    if a == "(rảnh)":
        return "idle"
    return "app"


def is_flagged(app, domain):
    d = (domain or "").lower()
    if any(d == f or d.endswith("." + f) for f in CFG["flag_domains"]):
        return True
    return (app or "").lower() in [x.lower() for x in CFG["flag_apps"]]


def summary(day, computer=None):
    q = "SELECT computer, user, app, title, domain, idle, start, end, seconds FROM records WHERE day=?"
    args = [day]
    if computer:
        q += " AND computer=?"
        args.append(computer)
    with DB_LOCK:
        rows = DB.execute(q + " ORDER BY start", args).fetchall()
        seen = dict(((c, u), t) for c, u, t in DB.execute("SELECT computer, user, last_seen FROM seen"))

    people = {}
    for comp, user, app, title, domain, idle, start, end, secs in rows:
        p = people.setdefault((comp, user), {
            "computer": comp, "user": user, "active": 0, "idle": 0, "zalo": 0,
            "flagged": 0, "first": start, "last": end, "apps": {}, "domains": {},
            "timeline": [], "last_seen": seen.get((comp, user)),
        })
        p["last"] = max(p["last"], end)
        if idle:
            p["idle"] += secs
        else:
            p["active"] += secs
            p["apps"][app] = p["apps"].get(app, 0) + secs
            if domain:
                p["domains"][domain] = p["domains"].get(domain, 0) + secs
            if category(app, domain) == "zalo":
                p["zalo"] += secs
            if is_flagged(app, domain):
                p["flagged"] += secs
        if computer:
            p["timeline"].append({
                "start": start, "end": end, "seconds": secs, "app": app, "title": title,
                "domain": domain, "idle": bool(idle), "flag": is_flagged(app, domain),
                "cat": "idle" if idle else category(app, domain),
            })
    out = []
    for p in people.values():
        p["apps"] = sorted(p["apps"].items(), key=lambda x: -x[1])[:15]
        p["domains"] = [(d, s, is_flagged("", d)) for d, s in
                        sorted(p["domains"].items(), key=lambda x: -x[1])[:20]]
        out.append(p)
    out.sort(key=lambda x: x["computer"])
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "NamVietTheoDoi/1.0"

    def log_message(self, fmt, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _admin_ok(self):
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                u, _, pw = base64.b64decode(h[6:]).decode("utf-8").partition(":")
                if u == CFG["admin_user"] and pw == CFG["admin_password"]:
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Quan ly", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_POST(self):
        if urlparse(self.path).path != "/api/records":
            return self._send(404, {"error": "not found"})
        if self.headers.get("X-Token") != CFG["agent_token"]:
            return self._send(403, {"error": "sai token"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(min(n, 20_000_000)))
            comp = str(data["computer"])[:100]
            user = str(data["user"])[:100]
            rows = []
            for r in data["records"]:
                start = str(r["start"])[:19]
                rows.append((comp, user, str(r["app"])[:200], str(r.get("title", ""))[:300],
                             str(r.get("domain", ""))[:200], 1 if r.get("idle") else 0,
                             start, str(r["end"])[:19], max(0, int(r["seconds"])), start[:10]))
        except Exception as e:
            return self._send(400, {"error": f"du lieu loi: {e}"})
        with DB_LOCK:
            DB.executemany("INSERT OR IGNORE INTO records(computer,user,app,title,domain,idle,start,end,seconds,day)"
                           " VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
            DB.execute("INSERT OR REPLACE INTO seen VALUES (?,?,?)",
                       (comp, user, datetime.now().isoformat(timespec="seconds")))
            DB.commit()
        self._send(200, {"ok": True, "saved": len(rows)})

    def do_GET(self):
        u = urlparse(self.path)
        if not self._admin_ok():
            return
        if u.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/api/summary":
            qs = parse_qs(u.query)
            day = qs.get("day", [date.today().isoformat()])[0][:10]
            comp = qs.get("computer", [None])[0]
            return self._send(200, {"day": day, "people": summary(day, comp),
                                    "flag_domains": CFG["flag_domains"]})
        self._send(404, {"error": "not found"})


def main():
    cleanup_old()
    srv = ThreadingHTTPServer((CFG["host"], CFG["port"]), Handler)
    print(f"May chu dang chay tai http://{CFG['host']}:{CFG['port']}  (Ctrl+C de dung)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
