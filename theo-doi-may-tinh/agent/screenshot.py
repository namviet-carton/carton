"""
Chup man hinh tren Windows chi bang ctypes (khong can thu vien ngoai).
  - capture_screen(): chup toan bo cac man hinh
  - capture_zalo():   chup rieng cua so Zalo (ke ca khi bi cua so khac che)
Tra ve du lieu anh PNG (bytes).
"""
import ctypes
import ctypes.wintypes as wt
import os
import struct
import sys
import zlib

if sys.platform == "win32":
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetDC.restype = wt.HDC
    user32.GetWindowDC.restype = wt.HDC
    gdi32.CreateCompatibleDC.restype = wt.HDC
    gdi32.CreateCompatibleBitmap.restype = wt.HBITMAP
    gdi32.SelectObject.restype = wt.HGDIOBJ
    try:  # lay dung kich thuoc pixel tren man hinh co phong to (125%, 150%)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


class CaptureError(Exception):
    pass


# ------------------------------------------------------------------ PNG
def encode_png(bgra, width, height):
    """Ma hoa du lieu BGRA (tu tren xuong duoi) thanh PNG RGB."""
    n = width * height
    rgb = bytearray(n * 3)
    rgb[0::3] = bgra[2::4]
    rgb[1::3] = bgra[1::4]
    rgb[2::3] = bgra[0::4]
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw += b"\x00"
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ GDI
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


def _read_bitmap(hdc_mem, hbmp, w, h):
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth, bmi.biHeight = w, -h  # am = anh tu tren xuong
    bmi.biPlanes, bmi.biBitCount = 1, 32
    buf = ctypes.create_string_buffer(w * h * 4)
    if not gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bmi), 0):
        raise CaptureError("GetDIBits loi")
    return buf.raw


def _grab(w, h, draw):
    hdc_screen = user32.GetDC(None)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
    old = gdi32.SelectObject(hdc_mem, hbmp)
    try:
        draw(hdc_mem, hdc_screen)
        return encode_png(_read_bitmap(hdc_mem, hbmp, w, h), w, h)
    finally:
        gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(None, hdc_screen)


def capture_screen():
    SRCCOPY, CAPTUREBLT = 0x00CC0020, 0x40000000
    x, y = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # man hinh ao (nhieu man)
    w, h = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)
    if w <= 0 or h <= 0:
        raise CaptureError("Khong lay duoc kich thuoc man hinh (may dang khoa?)")
    return _grab(w, h, lambda mem, scr: gdi32.BitBlt(mem, 0, 0, w, h, scr, x, y, SRCCOPY | CAPTUREBLT))


def _exe_of(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(0x1000, False, pid.value)
    if not h:
        return ""
    try:
        size = wt.DWORD(1024)
        buf = ctypes.create_unicode_buffer(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(h)
    return ""


def find_zalo_window():
    """Tim cua so chinh cua Zalo (cua so lon nhat dang hien cua Zalo.exe)."""
    found = []
    PROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and _exe_of(hwnd).startswith("zalo"):
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            found.append(((r.right - r.left) * (r.bottom - r.top), hwnd))
        return True

    user32.EnumWindows(PROC(cb), 0)
    if not found:
        return None
    found.sort(reverse=True)
    return found[0][1]


def capture_zalo():
    hwnd = find_zalo_window()
    if not hwnd:
        raise CaptureError("Zalo không mở trên máy này (hoặc chỉ chạy ẩn dưới khay hệ thống)")
    if user32.IsIconic(hwnd):
        raise CaptureError("Cửa sổ Zalo đang thu nhỏ xuống thanh tác vụ, không chụp được")
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        raise CaptureError("Cửa sổ Zalo có kích thước 0")
    PW_RENDERFULLCONTENT = 2  # can cho ung dung Electron/Chromium nhu Zalo
    return _grab(w, h, lambda mem, scr: user32.PrintWindow(hwnd, mem, PW_RENDERFULLCONTENT))
