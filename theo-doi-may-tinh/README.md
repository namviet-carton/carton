# Phần mềm theo dõi hoạt động máy tính (Windows)

Phần mềm ghi lại nhân viên dùng **ứng dụng nào** (Zalo, Excel, Word…), **trang web nào** và **bao lâu**, đồng thời ghi thời gian **rảnh** (không đụng chuột hay bàn phím). Kết quả được gom về một trang quản lý.

```
 Máy nhân viên (Windows)                 Máy chủ (1 máy trong công ty)
 ┌──────────────────────┐   mạng LAN    ┌──────────────────────────────┐
 │ NamVietTheoDoi.exe   │ ───────────▶  │ server.py  + theodoi.db      │
 │ (5 giây ghi 1 lần,   │  mỗi 60 giây  │ Trang quản lý:               │
 │  60 giây gửi 1 lần)  │               │ http://IP-may-chu:8765       │
 └──────────────────────┘               └──────────────────────────────┘
```

## Những gì phần mềm ghi lại và không ghi lại

| Có ghi | KHÔNG ghi |
|---|---|
| Tên ứng dụng đang mở phía trước (Zalo.exe, chrome.exe…) | Nội dung tin nhắn Zalo |
| Tiêu đề cửa sổ (vd: `bao-gia.xlsx - Excel`) | Phím gõ, mật khẩu |
| Tên trang web (vd: `youtube.com`) | Ảnh chụp màn hình |
| Giờ bắt đầu, giờ kết thúc, thời gian rảnh | Tệp tin cá nhân |

Mỗi lần khởi động, phần mềm hiện một thông báo cho nhân viên biết máy đang được giám sát.

> **Lưu ý pháp lý:** theo Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân, công ty nên **thông báo bằng văn bản** cho nhân viên và **đưa việc giám sát vào nội quy** (hoặc lấy chữ ký đồng ý) trước khi triển khai. Chỉ cài phần mềm trên **máy của công ty**.

---

## Bước 1 – Cài máy chủ

Chọn 1 máy luôn bật trong công ty (có thể là máy kế toán hoặc máy giám đốc).

1. Cài [Python 3.9 trở lên](https://www.python.org/downloads/). Khi cài, tick ô **Add Python to PATH**.
2. Chép thư mục `server/` vào máy đó.
3. Mở `server_config.json` và đổi:
   - `admin_password`: mật khẩu để vào trang quản lý
   - `agent_token`: một mã bí mật bất kỳ. Mã này phải giống trong `config.json` của agent.
   - `flag_domains`: danh sách trang web bị tô đỏ là "giải trí"
   - `keep_days`: số ngày giữ dữ liệu (mặc định 90)
4. Bấm đúp `start_server.bat`.
5. Cho phép qua tường lửa nếu Windows hỏi. Bạn cũng có thể mở cổng thủ công bằng lệnh sau (chạy cmd bằng quyền Admin):
   ```
   netsh advfirewall firewall add rule name="NamVietTheoDoi" dir=in action=allow protocol=TCP localport=8765
   ```
6. Xem IP của máy bằng lệnh `ipconfig` (ví dụ `192.168.1.10`).
7. Vào trang quản lý: `http://192.168.1.10:8765`, đăng nhập bằng `admin` và mật khẩu đã đặt.

Để máy chủ tự chạy khi bật máy, đặt một shortcut của `start_server.bat` vào thư mục `shell:startup`.

## Bước 2 – Đóng gói agent thành file .exe (làm 1 lần)

Làm trên một máy Windows có Python:

1. Mở `agent/config.json`, sửa `server_url` thành IP máy chủ (vd `http://192.168.1.10:8765`) và sửa `token` cho giống `agent_token` ở máy chủ.
2. Bấm đúp `agent/build.bat`.
3. Thư mục `agent/dist/` sẽ có 4 tệp: `NamVietTheoDoi.exe`, `config.json`, `install.bat`, `uninstall.bat`.

## Bước 3 – Cài lên máy nhân viên

1. Chép 4 tệp trong `dist/` vào USB hoặc thư mục chia sẻ.
2. Đăng nhập vào tài khoản Windows của nhân viên, rồi bấm đúp `install.bat`.
3. Phần mềm được chép vào `%LOCALAPPDATA%\NamVietTheoDoi` và tự chạy mỗi lần nhân viên đăng nhập.
4. Nếu muốn gỡ: chạy `uninstall.bat`.

Khi mất mạng, dữ liệu được lưu tạm trên máy nhân viên và tự gửi lại khi có mạng.

## Trang quản lý

- **Tổng hợp theo máy:** giờ bật máy, giờ cuối cùng hoạt động, tổng thời gian làm việc, thời gian dùng Zalo, thời gian xem web giải trí (tô đỏ nếu quá 30 phút), thời gian rảnh. Chấm xanh nghĩa là máy đang bật.
- **Bấm vào một máy** để xem:
  - thanh thời gian cả ngày, tô màu theo Zalo / Web / Ứng dụng / Giải trí / Rảnh;
  - các ứng dụng và trang web dùng nhiều nhất;
  - danh sách chi tiết từng khoảng thời gian.

## Cấu hình agent (`config.json`)

| Khóa | Ý nghĩa | Mặc định |
|---|---|---|
| `server_url` | Địa chỉ máy chủ | |
| `token` | Mã bí mật, phải giống `agent_token` ở máy chủ | |
| `sample_seconds` | Bao nhiêu giây ghi nhận 1 lần | 5 |
| `send_seconds` | Bao nhiêu giây gửi lên máy chủ 1 lần | 60 |
| `idle_seconds` | Không đụng chuột/bàn phím bao lâu thì tính là rảnh | 300 |
| `read_browser_url` | Có đọc tên trang web từ thanh địa chỉ trình duyệt hay không | true |
| `show_notice` | Có hiện thông báo cho nhân viên khi khởi động hay không | true |

**Trình duyệt hỗ trợ:** Chrome, Edge, Cốc Cốc, Firefox, Brave, Opera. Phần mềm đọc tên trang web bằng gói `uiautomation`, gói này đã được `build.bat` đóng sẵn vào file exe. Nếu không đọc được, trang quản lý vẫn hiện tiêu đề tab.
