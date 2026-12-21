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
| Tên ứng dụng đang mở phía trước (Zalo.exe, chrome.exe…) | Phím gõ, mật khẩu |
| Tiêu đề cửa sổ (vd: `bao-gia.xlsx - Excel`) | Tệp tin cá nhân |
| Tên trang web (vd: `youtube.com`) | Màn hình (trừ khi quản lý bấm chụp) |
| Giờ bắt đầu, giờ kết thúc, thời gian rảnh | |
| Ảnh chụp cửa sổ Zalo / toàn màn hình, **chỉ khi quản lý bấm nút chụp** | |

Mỗi lần khởi động, phần mềm hiện một thông báo cho nhân viên biết máy đang được giám sát và có thể bị chụp màn hình. **Mỗi lần bị chụp, nhân viên cũng nhận một thông báo** cho biết ai chụp và lúc nào. Hai thông báo này không tắt được.

> **Lưu ý pháp lý – đọc kỹ trước khi dùng tính năng chụp Zalo:**
> - Ảnh chụp Zalo có thể chứa **tin nhắn riêng tư** của nhân viên và của người ngoài công ty. Điều 21 Hiến pháp và Bộ luật Dân sự bảo vệ bí mật thư tín, tin nhắn. Điều 159 Bộ luật Hình sự xử lý hình sự hành vi xâm phạm bí mật thư tín, tin nhắn của người khác.
> - Theo Nghị định 13/2023/NĐ-CP, công ty phải **thông báo bằng văn bản** và có **sự đồng ý của nhân viên** (ký xác nhận), đồng thời đưa nội dung này vào nội quy hoặc hợp đồng lao động.
> - Nên quy định nhân viên **dùng Zalo công việc riêng** trên máy công ty và chỉ chụp khi có lý do công việc rõ ràng. Mọi lần chụp đều được lưu lại: ai chụp, chụp lúc nào.
> - Chỉ cài phần mềm trên **máy của công ty**. Hạn chế số người biết mật khẩu trang quản lý.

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

## Bước 2 – Tạo ra MỘT file cài đặt (làm 1 lần, trên một máy Windows)

> **Vì sao phải có bước này?** File `.exe` chạy trên Windows bắt buộc phải được "đóng gói" trên một máy Windows — không thể tạo sẵn từ nơi khác. Bạn chỉ làm **một lần** trên **một** máy (máy của bạn hoặc của IT), ra được một file, rồi mang file đó đi cài cho tất cả nhân viên.

**Cách nhanh nhất – chỉ một lần bấm:**

1. Bấm đúp **`agent/TAO_BO_CAI.bat`**.
2. Nó hỏi **địa chỉ máy chủ** và **mã bí mật** — gõ vào (hoặc Enter để lấy mẫu). Nếu máy chưa có Python, nó **tự cài Python**.
3. Chờ vài phút. Xong, bạn có **một file duy nhất: `CaiDat_TheoDoiMayTinh.exe`** (đặt ngay cạnh file bat và trên Desktop).

File `.exe` này đã **gói sẵn mọi thứ** (cả Python) — máy nhân viên không cần cài gì thêm.

## Bước 3 – Cài lên máy nhân viên (một lần bấm)

Chép `CaiDat_TheoDoiMayTinh.exe` sang máy nhân viên (USB hoặc thư mục chia sẻ), rồi **bấm đúp**:

1. Hiện **thông báo giám sát** — nhân viên/người cài bấm **OK** để đồng ý (bấm Cancel thì thoát, không cài).
2. Phần mềm **tự chép** vào máy, **tự đặt chạy nền** mỗi khi đăng nhập Windows, và **tự khởi động ngay**.
3. **Không cần quyền admin, không cần cài gì thêm.**

Địa chỉ máy chủ và mã bí mật đã được gói sẵn trong file ở Bước 2, nên nhân viên không phải nhập gì.

**Gỡ cài đặt:** chạy `agent/uninstall.bat` (hoặc xoá thư mục `%LOCALAPPDATA%\NamVietTheoDoi` và xoá mục `NamVietTheoDoi` trong *Task Manager → Startup* / registry `HKCU\...\Run`).

Khi mất mạng, dữ liệu được lưu tạm trên máy nhân viên và tự gửi lại khi có mạng.

---

### Cách khác (tuỳ chọn): bộ cài chuẩn hiện trong "Apps"

Nếu muốn bộ cài hiện trong *Settings → Apps* để gỡ bằng nút Uninstall, dùng **Inno Setup**:

1. Bấm `agent/build.bat` để tạo `dist/NamVietTheoDoi.exe`.
2. Cài [Inno Setup 6](https://jrsoftware.org/isdl.php) (miễn phí), rồi bấm `agent/installer/build_installer.bat`.
3. Ra `agent/installer/Output/CaiDat_TheoDoiMayTinh.exe`. Cài hàng loạt im lặng:
   `CaiDat_TheoDoiMayTinh.exe /VERYSILENT /SERVER=http://192.168.1.10:8765 /TOKEN=ma-bi-mat`

## Trang quản lý

- **Tổng hợp theo máy:** giờ bật máy, giờ cuối cùng hoạt động, tổng thời gian làm việc, thời gian dùng Zalo, thời gian xem web giải trí (tô đỏ nếu quá 30 phút), thời gian rảnh. Chấm xanh nghĩa là máy đang bật.
- **Bấm vào một máy** để chụp màn hình (xem phần dưới), hoặc để xem:
  - thanh thời gian cả ngày, tô màu theo Zalo / Web / Ứng dụng / Giải trí / Rảnh;
  - các ứng dụng và trang web dùng nhiều nhất;
  - danh sách chi tiết từng khoảng thời gian.

## Chụp màn hình theo yêu cầu

1. Trên trang quản lý, bấm vào một máy, rồi bấm **Chụp cửa sổ Zalo** hoặc **Chụp toàn màn hình**.
2. Máy nhân viên cứ 10 giây hỏi máy chủ một lần, nên khoảng 10–20 giây sau ảnh sẽ hiện ra. Bấm vào ảnh để phóng to, hoặc bấm **Tải về**.
3. Nếu không chụp được, ô ảnh sẽ báo lý do:
   - *Zalo không mở trên máy này*: Zalo đã tắt hoặc chỉ chạy ẩn dưới khay hệ thống.
   - *Cửa sổ Zalo đang thu nhỏ*: Zalo đang thu nhỏ xuống thanh tác vụ, không chụp được. Hãy thử **Chụp toàn màn hình**.
   - *Máy không phản hồi*: máy đã tắt, mất mạng hoặc đang khóa màn hình.
4. Ảnh được lưu trên máy chủ, trong thư mục `server/screenshots/<ngày>/`, và tự xóa sau `keep_days` ngày.

Chụp **cửa sổ Zalo** vẫn lấy được nội dung Zalo kể cả khi Zalo đang bị cửa sổ khác che.

## Gửi email báo cho nhân viên khi bị chụp màn hình

Ngoài thông báo hiện trên máy, máy chủ có thể **gửi email cho chính nhân viên** mỗi khi máy họ bị chụp — minh bạch và có bằng chứng đã thông báo.

Mở `server/server_config.json`, phần `email` và `employees`:

```json
"email": {
  "enabled": true,
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587,
  "use_tls": true,
  "smtp_user": "quanly@congty.com",
  "smtp_password": "mat-khau-ung-dung-16-ky-tu",
  "from_addr": "Giam sat may tinh <quanly@congty.com>",
  "cc_admin": "sep@congty.com"
},
"employees": {
  "KETOAN-01": { "name": "Nguyen Thi Lan", "email": "lan@congty.com" }
}
```

- `enabled`: bật/tắt gửi email. Để `false` thì chỉ có thông báo trên máy.
- `smtp_user` / `smtp_password`: tài khoản email dùng để gửi. Với Gmail phải bật xác minh 2 bước rồi tạo **Mật khẩu ứng dụng** (App Password) 16 ký tự, dán vào `smtp_password` (không dùng mật khẩu đăng nhập thường).
- `cc_admin`: nếu điền, mỗi email gửi cho nhân viên sẽ gửi kèm (CC) cho quản lý — để lưu bằng chứng. Để trống `""` nếu không cần.
- `employees`: địa chỉ email từng nhân viên. **Khóa** là **tên máy** (xem ở cột đầu trang quản lý) hoặc **tên đăng nhập Windows**. Máy nào không khai trong danh sách này thì không gửi email (vẫn có thông báo trên máy).

Khi quản lý bấm chụp và máy chụp thành công, nhân viên nhận email như sau:

> **Chủ đề:** Thông báo: màn hình máy tính của bạn vừa được chụp
> Kính gửi Nguyễn Thị Lan,
> Máy tính công ty của bạn (KETOAN-01) vừa được quản lý chụp cửa sổ Zalo lúc 2026-12-20 14:55…
> Người yêu cầu chụp: admin

Gmail chặn cổng 587 ra ngoài ở một số mạng công ty; nếu không gửi được, xem dòng `[email] Gui that bai...` in ra ở cửa sổ máy chủ để biết lý do, hoặc dùng SMTP nội bộ của công ty.

> Nếu `email.enabled = false` hoặc chưa khai email cho máy đó, phần mềm vẫn chạy bình thường, chỉ không gửi email.

## Cấu hình agent (`config.json`)

| Khóa | Ý nghĩa | Mặc định |
|---|---|---|
| `server_url` | Địa chỉ máy chủ | |
| `token` | Mã bí mật, phải giống `agent_token` ở máy chủ | |
| `sample_seconds` | Bao nhiêu giây ghi nhận 1 lần | 5 |
| `send_seconds` | Bao nhiêu giây gửi lên máy chủ 1 lần | 60 |
| `idle_seconds` | Không đụng chuột/bàn phím bao lâu thì tính là rảnh | 300 |
| `read_browser_url` | Có đọc tên trang web từ thanh địa chỉ trình duyệt hay không | true |
| `poll_seconds` | Bao nhiêu giây hỏi máy chủ 1 lần xem có lệnh chụp màn hình không | 10 |

**Trình duyệt hỗ trợ:** Chrome, Edge, Cốc Cốc, Firefox, Brave, Opera. Phần mềm đọc tên trang web bằng gói `uiautomation`, gói này đã được `build.bat` đóng sẵn vào file exe. Nếu không đọc được, trang quản lý vẫn hiện tiêu đề tab.
