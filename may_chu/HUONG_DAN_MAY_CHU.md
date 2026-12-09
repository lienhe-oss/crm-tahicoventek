# CRM trên máy chủ (09/12/2026)

## Cài lần đầu / cập nhật bản mới
1. Trên laptop bấm **`D:\CRM\CAI_CRM_MAY_CHU.bat`**.
   - Máy chủ hỏi **mật khẩu sudo** (gõ không hiện chữ, Enter).
   - **Lần đầu** hỏi thêm tên đăng nhập + họ tên + mật khẩu (gõ 2 lần) cho **tài khoản Quản trị CRM** đầu tiên.
   - Chỉ gửi code **đã commit**; còn sửa chưa commit thì dừng, báo tệp nào.
   - Cập nhật bản mới: bấm lại đúng tệp này. Dữ liệu, tệp đính kèm và bản sao lưu giữ nguyên.
2. **Chỉ làm 1 lần** trên trang Cloudflare (Zero Trust):
   - **Networks → Tunnels** → tunnel của máy chủ → **Public hostname → Add**:
     `crm` · `tahico.vn` · loại **HTTP** · địa chỉ **127.0.0.1:8095**.
   - **Access → Applications → Add (Self-hosted)**: `crm.tahico.vn`, chính sách **Allow** cho danh sách email được vào.

3. **Chỉ khi nối tổng đài (Cài đặt → Kết nối, bản 0.7.7):** Access → Applications → thêm ứng dụng cho đường
   `crm.tahico.vn/api/noi/*`, chính sách **Bypass**. Lý do: tổng đài ở ngoài, không đăng nhập Access được.
   Đường này vẫn được bảo vệ bằng mã bí mật trong địa chỉ: sai mã hoặc cổng đang tắt thì CRM trả 404.
   Chatwoot cùng máy chủ thì không cần.

## Máy chủ có gì
| Thứ | Ở đâu |
|---|---|
| Code, `.venv`, `.env` (0600) | `/srv/kho/apps/crm` (user hệ thống `crm`, thư mục 0750) |
| CSDL | PostgreSQL của Ubuntu, CSDL `crm`. Đăng nhập qua socket bằng user `crm`, **không có mật khẩu**. |
| Tệp đính kèm | `/srv/kho/apps/crm/du_lieu` |
| Trang web | dịch vụ `crm-web`. **Chỉ nghe 127.0.0.1:8095**, không mở cổng ra ngoài. |
| Sao lưu | 02:30 mỗi đêm, xem mục "Sao lưu" bên dưới |
| Báo lỗi | web hoặc sao lưu lỗi → `hethong-canh-bao` → Telegram nhóm MÁY CHỦ |

## Sao lưu
- Lịch: `crm-sao-luu.timer`, 02:30 mỗi đêm; máy tắt lúc đó thì bật lên chạy bù.
- Mỗi lần lưu 2 tệp:
  - `crm-<ngày>.dump`: toàn bộ CSDL.
  - `tep-<ngày>.tar.gz`: tệp đính kèm.
- Số bản giữ lại:
  - `sao_luu/ngay`: 7 bản.
  - `sao_luu/tuan`: 4 bản (lưu vào Chủ nhật).
  - `sao_luu/thang`: 6 bản (lưu vào ngày 1).
- Mỗi lần lưu xong máy tự đọc lại bản dump; hỏng hoặc thiếu bảng thì báo lỗi.
- Thư mục `/srv/kho/apps` còn được chụp btrfs hằng ngày (ổ mirror).
- **Khôi phục** (chỉ Quản trị máy chủ, làm khi CRM đang tắt):
  ```
  sudo systemctl stop crm-web
  sudo -u crm pg_restore -d crm --clean --if-exists /srv/kho/apps/crm/sao_luu/ngay/crm-<ngày>.dump
  sudo systemctl start crm-web
  ```

## Lệnh xem nhanh (ssh maychu)
- Trạng thái: `systemctl status crm-web`
- Nhật ký: `journalctl -u crm-web -n 50`
- Lịch sao lưu: `systemctl list-timers crm-sao-luu.timer`

## Dữ liệu khách
- CSDL bắt đầu **trống**: chỉ có công ty VENTEK, TAHICO và tài khoản Quản trị.
- **Chưa nhập khách thật.** Chờ VENTEK gửi dữ liệu, Quản trị duyệt rồi mới nhập qua **Khách hàng → Nhập Excel**.
