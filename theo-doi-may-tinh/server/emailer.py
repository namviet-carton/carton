"""
Gui email bao cho nhan vien moi khi may ho bi chup man hinh.
Chi dung thu vien chuan (smtplib, email). Duoc server.py goi.
"""
import email.message
import smtplib


def employee_info(cfg, computer, lookup_user):
    """Tim thong tin nhan vien theo ten may, roi theo ten dang nhap Windows gan nhat.
    lookup_user: ham tra ve ten dang nhap gan nhat cua mot ten may (hoac "")."""
    emp = cfg.get("employees", {}) or {}
    comp = (computer or "").lower()
    for key, info in emp.items():
        if key.lower() == comp:
            return info
    user = (lookup_user(computer) or "").lower()
    for key, info in emp.items():
        if key.lower() == user:
            return info
    return None


def send_email(cfg, to_addr, subject, body, cc=""):
    ec = cfg.get("email", {}) or {}
    if not ec.get("enabled"):
        raise RuntimeError("Chuc nang email dang tat (email.enabled = false)")
    msg = email.message.EmailMessage()
    msg["From"] = ec.get("from_addr") or ec.get("smtp_user")
    msg["To"] = to_addr
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    msg.set_content(body)
    rcpt = [a for a in [to_addr, cc] if a]
    with smtplib.SMTP(ec["smtp_host"], int(ec.get("smtp_port", 587)), timeout=20) as srv:
        srv.ehlo()
        if ec.get("use_tls", True):
            srv.starttls()
            srv.ehlo()
        if ec.get("smtp_user"):
            srv.login(ec["smtp_user"], ec.get("smtp_password", ""))
        srv.send_message(msg, from_addr=ec.get("smtp_user"), to_addrs=rcpt)


def notify_capture(cfg, info, computer, mode, requested_by, when_iso):
    """Gui email thong bao mot lan chup. info: dict nhan vien (co 'email', 'name')."""
    what = "cửa sổ Zalo" if mode == "zalo" else "toàn màn hình"
    t = when_iso.replace("T", " ")[:16]
    name = info.get("name") or info.get("email")
    body = (
        f"Kính gửi {name},\n\n"
        f"Máy tính công ty của bạn ({computer}) vừa được quản lý chụp {what} "
        f"lúc {t}, theo quy định giám sát nội bộ của công ty.\n\n"
        f"- Người yêu cầu chụp: {requested_by}\n"
        f"- Nội dung chụp: {what}\n\n"
        f"Đây là email thông báo tự động để bạn được biết. "
        f"Mọi thắc mắc xin liên hệ phòng Hành chính.\n\n"
        f"(Phần mềm giám sát máy tính – Nam Việt)"
    )
    send_email(cfg, info["email"],
               "Thông báo: màn hình máy tính của bạn vừa được chụp",
               body, cc=cfg.get("email", {}).get("cc_admin", ""))
