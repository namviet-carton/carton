"""
May chu nhan du lieu tu cac agent va hien thi trang quan ly.
Chi dung thu vien chuan Python 3.9+. Chay:  python server.py
Mo trinh duyet:  http://<ip-may-chu>:8765   (dang nhap: admin / mat khau trong server_config.json)
"""
import base64
import emailer
import json
import os
import re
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
    "email": {
        "enabled": False,
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "use_tls": True,
        "smtp_user": "quanly@congty.com",
        "smtp_password": "mat-khau-ung-dung-16-ky-tu",
        "from_addr": "Giam sat may tinh <quanly@congty.com>",
        "cc_admin": ""
    },
    "employees": {
        "KETOAN-01": {"name": "Nguyen Thi Lan", "email": "lan@congty.com"}
    },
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
CREATE TABLE IF NOT EXISTS commands (
  id INTEGER PRIMARY KEY,
  computer TEXT, mode TEXT, requested_by TEXT, requested_at TEXT,
  status TEXT,            -- pending / sent / done / error
  sent_at TEXT, done_at TEXT, error TEXT, file TEXT
);
CREATE INDEX IF NOT EXISTS idx_cmd ON commands(computer, status);
""")
SHOT_DIR = os.path.join(HERE, "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)[:60] or "may"


def latest_user(computer):
    with DB_LOCK:
        row = DB.execute("SELECT user FROM seen WHERE computer=? COLLATE NOCASE"
                         " ORDER BY last_seen DESC LIMIT 1", (computer,)).fetchone()
    return row[0] if row else ""


def send_capture_email(computer, mode, requested_by, when_iso):
    if not CFG.get("email", {}).get("enabled"):
        return
    info = emailer.employee_info(CFG, computer, latest_user)
    if not info or not info.get("email"):
        print(f"[email] Khong co email cho may {computer}, bo qua thong bao.")
        return
    try:
        emailer.notify_capture(CFG, info, computer, mode, requested_by, when_iso)
        print(f"[email] Da gui thong bao chup toi {info['email']}")
    except Exception as e:
        print(f"[email] Gui that bai toi {info.get('email')}: {e}")


def cleanup_old():
    with DB_LOCK:
        keep = (f"-{int(CFG['keep_days'])} days",)
        DB.execute("DELETE FROM records WHERE day < date('now', ?)", keep)
        old = DB.execute("SELECT file FROM commands WHERE requested_at < date('now', ?) AND file IS NOT NULL", keep).fetchall()
        DB.execute("DELETE FROM commands WHERE requested_at < date('now', ?)", keep)
        DB.commit()
    for (f,) in old:
        try:
            os.remove(os.path.join(SHOT_DIR, f))
        except OSError:
            pass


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
                    self.admin_name = u
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Quan ly", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def _agent_ok(self):
        if self.headers.get("X-Token") == CFG["agent_token"]:
            return True
        self._send(403, {"error": "sai token"})
        return False

    def _body(self, limit):
        n = int(self.headers.get("Content-Length", 0))
        if n > limit:
            raise ValueError("du lieu qua lon")
        return self.rfile.read(n)

    def do_POST(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/api/records":
            if self._agent_ok():
                self.save_records()
        elif u.path == "/api/agent/screenshot":
            if self._agent_ok():
                self.save_screenshot(qs)
        elif u.path == "/api/admin/screenshot":
            if self._admin_ok():
                self.request_screenshot()
        else:
            self._send(404, {"error": "not found"})

    # ---- agent gui du lieu hoat dong
    def save_records(self):
        try:
            data = json.loads(self._body(20_000_000))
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
            DB.execute("INSERT OR REPLACE INTO seen VALUES (?,?,?)", (comp, user, now_iso()))
            DB.commit()
        self._send(200, {"ok": True, "saved": len(rows)})

    # ---- agent hoi lenh chup man hinh
    def agent_commands(self, qs):
        comp = qs.get("computer", [""])[0]
        with DB_LOCK:
            # lenh da gui qua 5 phut ma khong co ket qua -> bao loi
            DB.execute("UPDATE commands SET status='error', error='Máy không phản hồi', done_at=?"
                       " WHERE status='sent' AND sent_at < ?",
                       (now_iso(), datetime.fromtimestamp(datetime.now().timestamp() - 300).isoformat(timespec="seconds")))
            rows = DB.execute("SELECT id, mode, requested_by FROM commands WHERE computer=? COLLATE NOCASE"
                              " AND status='pending' ORDER BY id", (comp,)).fetchall()
            DB.executemany("UPDATE commands SET status='sent', sent_at=? WHERE id=?", [(now_iso(), r[0]) for r in rows])
            DB.commit()
        self._send(200, {"commands": [{"id": i, "mode": m, "requested_by": b} for i, m, b in rows]})

    # ---- agent gui anh chup len
    def save_screenshot(self, qs):
        try:
            cid = int(qs["cmd"][0])
            comp = qs.get("computer", [""])[0]
            err = qs.get("error", [""])[0]
            png = self._body(40_000_000)
        except Exception as e:
            return self._send(400, {"error": str(e)})
        with DB_LOCK:
            row = DB.execute("SELECT computer, status, mode, requested_by FROM commands WHERE id=?", (cid,)).fetchone()
        if not row or row[0].lower() != comp.lower() or row[1] in ("done", "error"):
            return self._send(409, {"error": "lenh khong hop le"})
        fname = None
        if not err:
            if not png.startswith(b"\x89PNG"):
                err = "Ảnh không hợp lệ"
            else:
                day = date.today().isoformat()
                os.makedirs(os.path.join(SHOT_DIR, day), exist_ok=True)
                fname = f"{day}/{safe_name(row[0])}_{cid}_{datetime.now():%H%M%S}.png"
                with open(os.path.join(SHOT_DIR, fname), "wb") as f:
                    f.write(png)
        with DB_LOCK:
            done_at = now_iso()
            DB.execute("UPDATE commands SET status=?, done_at=?, error=?, file=? WHERE id=?",
                       ("error" if err else "done", done_at, err[:300] or None, fname, cid))
            DB.commit()
        if not err:
            threading.Thread(target=send_capture_email,
                             args=(row[0], row[2], row[3], done_at), daemon=True).start()
        self._send(200, {"ok": True})

    # ---- quan ly bam nut "Chup"
    def request_screenshot(self):
        try:
            data = json.loads(self._body(10_000))
            comp = str(data["computer"])[:100]
            mode = "screen" if data.get("mode") == "screen" else "zalo"
        except Exception as e:
            return self._send(400, {"error": str(e)})
        with DB_LOCK:
            cur = DB.execute("INSERT INTO commands(computer, mode, requested_by, requested_at, status)"
                             " VALUES (?,?,?,?, 'pending')", (comp, mode, self.admin_name, now_iso()))
            DB.commit()
        self._send(200, {"ok": True, "id": cur.lastrowid})

    def list_screenshots(self, qs):
        comp = qs.get("computer", [""])[0]
        day = qs.get("day", [date.today().isoformat()])[0][:10]
        with DB_LOCK:
            rows = DB.execute("SELECT id, mode, requested_by, requested_at, status, done_at, error, file"
                              " FROM commands WHERE computer=? AND substr(requested_at,1,10)=? ORDER BY id DESC",
                              (comp, day)).fetchall()
        keys = ["id", "mode", "requested_by", "requested_at", "status", "done_at", "error", "file"]
        self._send(200, {"shots": [dict(zip(keys, r)) for r in rows]})

    def serve_shot(self, cid):
        with DB_LOCK:
            row = DB.execute("SELECT file FROM commands WHERE id=?", (cid,)).fetchone()
        if not row or not row[0]:
            return self._send(404, {"error": "khong co anh"})
        with open(os.path.join(SHOT_DIR, row[0]), "rb") as f:
            self._send(200, f.read(), "image/png")

    def do_GET(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/api/agent/commands":
            if self._agent_ok():
                self.agent_commands(qs)
            return
        if not self._admin_ok():
            return
        if u.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/api/summary":
            day = qs.get("day", [date.today().isoformat()])[0][:10]
            comp = qs.get("computer", [None])[0]
            return self._send(200, {"day": day, "people": summary(day, comp),
                                    "flag_domains": CFG["flag_domains"]})
        if u.path == "/api/admin/screenshots":
            return self.list_screenshots(qs)
        m = re.fullmatch(r"/shot/(\d+)\.png", u.path)
        if m:
            return self.serve_shot(int(m.group(1)))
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
