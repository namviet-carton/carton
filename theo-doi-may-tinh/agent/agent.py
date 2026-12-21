"""
Agent theo doi hoat dong may tinh - chay tren Windows cua nhan vien.

Ghi lai (moi vai giay):
  - Ung dung dang dung o cua so phia truoc (vd: Zalo.exe, chrome.exe, EXCEL.EXE)
  - Tieu de cua so
  - Trang web dang xem (ten mien) neu la trinh duyet
  - Thoi gian ranh (khong cham chuot / ban phim)

Chup man hinh (toan man hinh / cua so Zalo) CHI khi quan ly yeu cau tren trang quan ly;
moi lan chup nhan vien deu nhan thong bao. KHONG ghi phim go, mat khau.

Chi dung thu vien chuan cua Python (ctypes) -> dong goi .exe de dang.
Tuy chon: cai them goi `uiautomation` de doc duoc dia chi URL day du tu trinh duyet.
"""
import ctypes
import ctypes.wintypes as wt
import getpass
import json
import os
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from urllib.parse import urlparse

APP_NAME = "NamVietTheoDoi"

# ---------------------------------------------------------------- cau hinh
def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DEFAULT_CONFIG = {
    "server_url": "http://192.168.1.10:8765",
    "token": "doi-ma-nay",
    "sample_seconds": 5,
    "send_seconds": 60,
    "idle_seconds": 300,
    "read_browser_url": True,
    "poll_seconds": 10,
}


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def load_config():
    """Nap cau hinh, theo thu tu uu tien tang dan:
    1) DEFAULT_CONFIG
    2) config.json nhung san trong file .exe (sys._MEIPASS) - do TAO_BO_CAI.bat dat vao
    3) config.json nam canh file dang chay (thu muc cai dat) - uu tien cao nhat
    """
    cfg = dict(DEFAULT_CONFIG)
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        cfg.update(_read_json(os.path.join(bundled, "config.json")))
    cfg.update(_read_json(os.path.join(base_dir(), "config.json")))
    return cfg


def data_dir():
    d = os.path.join(os.environ.get("LOCALAPPDATA", base_dir()), APP_NAME)
    os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------- Windows API
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


def idle_seconds():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0
    now = kernel32.GetTickCount() & 0xFFFFFFFF
    return ((now - lii.dwTime) & 0xFFFFFFFF) / 1000.0


def foreground_window():
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None, "", ""
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    title = buf.value

    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    exe = ""
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if h:
        try:
            size = wt.DWORD(1024)
            pbuf = ctypes.create_unicode_buffer(1024)
            if kernel32.QueryFullProcessImageNameW(h, 0, pbuf, ctypes.byref(size)):
                exe = os.path.basename(pbuf.value)
        finally:
            kernel32.CloseHandle(h)
    return hwnd, exe, title


# ---------------------------------------------------------------- trinh duyet
BROWSERS = {
    "chrome.exe": " - Google Chrome",
    "msedge.exe": " - Microsoft\u200b Edge",
    "firefox.exe": " — Mozilla Firefox",
    "browser.exe": " - Cốc Cốc",  # Coc Coc
    "opera.exe": " - Opera",
    "brave.exe": " - Brave",
}

try:
    import uiautomation as uia  # type: ignore
except Exception:  # goi tuy chon
    uia = None


def read_url_from_browser(hwnd):
    """Doc o dia chi cua trinh duyet bang UI Automation (neu co cai uiautomation)."""
    if uia is None:
        return ""
    try:
        with uia.UIAutomationInitializerInThread():
            win = uia.ControlFromHandle(hwnd)
            edit = win.EditControl(searchDepth=14)
            if edit.Exists(0, 0):
                val = edit.GetValuePattern().Value or ""
                return val.strip()
    except Exception:
        pass
    return ""


def to_domain(url):
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        return ""
    return host[4:] if host.startswith("www.") else host


def clean_browser_title(exe, title):
    suffix = BROWSERS.get(exe.lower(), "")
    for s in (suffix, suffix.replace("\u200b", ""), " - Microsoft Edge"):
        if s and title.endswith(s):
            return title[: -len(s)]
    return title


# ---------------------------------------------------------------- thu thap
class Collector:
    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.Lock()
        self.current = None  # dict cua hoat dong dang dien ra
        self.pending = []
        self.queue_file = os.path.join(data_dir(), "queue.json")
        self._load_queue()

    def _load_queue(self):
        try:
            with open(self.queue_file, "r", encoding="utf-8") as f:
                self.pending = json.load(f)
        except Exception:
            self.pending = []

    def _save_queue(self):
        tmp = self.queue_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.pending[-20000:], f, ensure_ascii=False)
        os.replace(tmp, self.queue_file)

    def sample(self):
        now = time.time()
        idle = idle_seconds() >= self.cfg["idle_seconds"]
        if idle:
            key = ("(rảnh)", "", "")
            app, title, domain = key
        else:
            hwnd, app, title = foreground_window()
            domain = ""
            if app.lower() in BROWSERS:
                url = read_url_from_browser(hwnd) if self.cfg.get("read_browser_url") else ""
                domain = to_domain(url)
                title = clean_browser_title(app, title)
            key = (app, title, domain)

        with self.lock:
            cur = self.current
            if cur and (cur["app"], cur["title"], cur["domain"]) == key and now - cur["_last"] < self.cfg["sample_seconds"] * 3:
                cur["_last"] = now
                return
            self._close_current(now)
            self.current = {
                "app": app, "title": title[:300], "domain": domain,
                "idle": idle, "start": now, "_last": now,
            }

    def _close_current(self, now):
        cur = self.current
        if not cur:
            return
        end = min(now, cur["_last"] + self.cfg["sample_seconds"])
        secs = round(end - cur["start"])
        if secs > 0:
            self.pending.append({
                "app": cur["app"], "title": cur["title"], "domain": cur["domain"],
                "idle": cur["idle"],
                "start": datetime.fromtimestamp(cur["start"]).isoformat(timespec="seconds"),
                "end": datetime.fromtimestamp(end).isoformat(timespec="seconds"),
                "seconds": secs,
            })
        self.current = None

    def flush(self):
        """Chot hoat dong dang mo va gui len may chu. Loi mang -> luu lai gui sau."""
        with self.lock:
            now = time.time()
            if self.current:
                cur = dict(self.current)
                self._close_current(now)
                # mo lai hoat dong vua chot de tiep tuc dem
                cur["start"] = cur["_last"] = now
                self.current = cur
            batch = self.pending[:2000]
            self._save_queue()
        if not batch:
            return
        body = json.dumps({
            "computer": socket.gethostname(),
            "user": getpass.getuser(),
            "records": batch,
        }, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.cfg["server_url"].rstrip("/") + "/api/records",
            data=body, method="POST",
            headers={"Content-Type": "application/json", "X-Token": self.cfg["token"]},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                if r.status == 200:
                    with self.lock:
                        self.pending = self.pending[len(batch):]
                        self._save_queue()
        except Exception as e:
            log(f"Gui that bai, se thu lai: {e}")


def log(msg):
    try:
        with open(os.path.join(data_dir(), "agent.log"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except Exception:
        pass


def popup(text, title):
    """Hop thong bao khong chan chuong trinh, luon nam tren cung."""
    threading.Thread(
        target=lambda: user32.MessageBoxW(0, text, title, 0x40 | 0x40000 | 0x1000),
        daemon=True,
    ).start()


def show_notice():
    popup("Máy tính này thuộc công ty và đang chạy phần mềm ghi nhận thời gian sử dụng "
          "ứng dụng (Zalo, Excel...) và trang web, theo quy định nội bộ của công ty.\n\n"
          "Quản lý có thể yêu cầu chụp màn hình (toàn màn hình hoặc cửa sổ Zalo). "
          "Mỗi lần bị chụp, bạn sẽ nhận được thông báo ngay trên máy này.\n"
          "Phần mềm KHÔNG ghi phím gõ, KHÔNG đọc mật khẩu.\n"
          "Mọi thắc mắc xin liên hệ phòng Hành chính.",
          "Thông báo giám sát máy tính")


# ---------------------------------------------------------------- lenh tu may chu
def api(cfg, path, data=None, ctype="application/json"):
    req = urllib.request.Request(
        cfg["server_url"].rstrip("/") + path, data=data, method="POST" if data is not None else "GET",
        headers={"Content-Type": ctype, "X-Token": cfg["token"]},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def run_command(cfg, cmd):
    import screenshot  # chi nap khi can
    mode = cmd.get("mode", "zalo")
    q = f"/api/agent/screenshot?cmd={int(cmd['id'])}&computer={urllib.parse.quote(socket.gethostname())}"
    try:
        png = screenshot.capture_zalo() if mode == "zalo" else screenshot.capture_screen()
    except Exception as e:
        log(f"Chup man hinh loi: {e}")
        api(cfg, q + "&error=" + urllib.parse.quote(str(e)[:300]), b"", "image/png")
        return
    api(cfg, q, png, "image/png")
    what = "cửa sổ Zalo" if mode == "zalo" else "toàn màn hình"
    log(f"Da chup {what} theo yeu cau cua {cmd.get('requested_by')}")
    # Thong bao bat buoc cho nhan vien - khong tat duoc
    popup(f"Quản lý ({cmd.get('requested_by', '')}) vừa chụp {what} của máy này "
          f"lúc {datetime.now():%H:%M} ngày {datetime.now():%d/%m/%Y}.",
          "Thông báo: màn hình vừa được chụp")


def command_loop(cfg):
    path = "/api/agent/commands?computer=" + urllib.parse.quote(socket.gethostname())
    while True:
        try:
            for cmd in api(cfg, path).get("commands", []):
                run_command(cfg, cmd)
        except Exception as e:
            log(f"Hoi lenh that bai: {e}")
        time.sleep(cfg.get("poll_seconds", 10))


def single_instance():
    kernel32.CreateMutexW(None, False, "Global\\" + APP_NAME)
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


# ---------------------------------------------------------------- tu cai dat
def install_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, APP_NAME, "app")


def set_autostart(exe_path):
    """Dat tu chay khi dang nhap Windows (HKCU - khong can quyen admin)."""
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                         r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
    winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exe_path}"')
    winreg.CloseKey(key)


def consent_blocking():
    """Hop thong bao co nut Dong y / Huy. Tra ve True neu nguoi dung bam Dong y."""
    text = ("PHẦN MỀM GIÁM SÁT MÁY TÍNH – CÔNG TY\n\n"
            "Sau khi cài, phần mềm sẽ ghi nhận thời gian dùng ứng dụng (Zalo, Excel...), "
            "trang web và thời gian rảnh; và cho phép quản lý chụp màn hình khi có yêu cầu "
            "(mỗi lần chụp bạn đều nhận thông báo). Phần mềm KHÔNG ghi phím gõ, KHÔNG đọc mật khẩu.\n\n"
            "Ảnh chụp Zalo có thể chứa tin nhắn riêng tư; chỉ cài trên máy công ty, cho người đã "
            "được công ty thông báo và đồng ý.\n\n"
            "Bấm OK để đồng ý và cài đặt. Bấm Cancel để thoát.")
    # MB_OKCANCEL=1, MB_ICONINFORMATION=0x40, MB_TOPMOST=0x40000 ; IDOK=1
    return user32.MessageBoxW(0, text, "Cài đặt phần mềm giám sát", 1 | 0x40 | 0x40000) == 1


def maybe_self_install():
    """Khi chay lan dau tu file tai ve: tu chep vao thu muc cai dat, dat tu chay, roi mo lai.
    Tra ve True neu da cai (ham goi nen thoat)."""
    if not getattr(sys, "frozen", False):
        return False  # chay dang .py (luc phat trien) -> bo qua
    import shutil
    import subprocess
    exe = sys.executable
    dest_dir = install_dir()
    dest_exe = os.path.join(dest_dir, "NamVietTheoDoi.exe")
    if os.path.normcase(os.path.dirname(exe)) == os.path.normcase(dest_dir):
        return False  # dang chay tu thu muc cai dat -> chay binh thuong
    if os.path.exists(dest_exe) and os.path.normcase(exe) != os.path.normcase(dest_exe):
        # Da cai roi: chi mo ban da cai len
        try:
            subprocess.Popen([dest_exe])
        except Exception:
            pass
        return True
    if not consent_blocking():
        return True  # nguoi dung tu choi -> thoat, khong cai
    try:
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copy2(exe, dest_exe)
        cfg = load_config()  # lay cau hinh nhung san (server_url, token)
        with open(os.path.join(dest_dir, "config.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        set_autostart(dest_exe)
        log("Da tu cai dat vao " + dest_dir)
        subprocess.Popen([dest_exe])
        popup("Đã cài đặt xong. Phần mềm sẽ tự chạy mỗi khi bạn đăng nhập Windows.",
              "Cài đặt hoàn tất")
    except Exception as e:
        user32.MessageBoxW(0, "Cài đặt lỗi: " + str(e), "Lỗi", 0x10 | 0x40000)
    return True


def main():
    if maybe_self_install():
        return
    if not single_instance():
        return
    cfg = load_config()
    show_notice()
    log("Khoi dong agent")
    threading.Thread(target=command_loop, args=(cfg,), daemon=True).start()
    col = Collector(cfg)
    last_send = time.time()
    while True:
        try:
            col.sample()
            if time.time() - last_send >= cfg["send_seconds"]:
                last_send = time.time()
                col.flush()
        except Exception as e:
            log(f"Loi: {e}")
        time.sleep(cfg["sample_seconds"])


if __name__ == "__main__":
    main()
