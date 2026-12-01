# CRM (VENTEK trước, TAHICO sau) — nhật ký thay đổi

Thiết kế: `D:\9router + 2ndbrain\_crm\THIET_KE_CRM_V0.md`. Khảo sát Getfly: `D:\9router + 2ndbrain\_getfly\TONG_HOP_GETFLY.md`.

## Luật
- Quen tay kiểu Getfly (menu, tên gọi, bố cục); KHÔNG chép logo / biểu tượng / màu / mã Getfly.
- VENTEK và TAHICO là 2 công ty riêng (khác MST) -> dữ liệu tách hẳn, khách 2 bên không thấy nhau.
- Xoá = thùng rác; mọi thay đổi ghi nhật ký; 1 SĐT = 1 khách / công ty; khách chưa có SĐT -> Hộp chờ.
- Chú thích, thông báo, giao diện bằng tiếng Việt. Mỗi thay đổi đáng kể ghi 1 mục `[x]` ở đây.

## Đợt 1 — Khách hàng
- [x] **04/11/2026 — Bản đầu (0.1.0)** (Claude): FastAPI + SQLAlchemy (máy chủ PostgreSQL, laptop SQLite); đăng nhập (scrypt,
      phiên 12 giờ, khoá 15 phút sau 5 lần sai, chống CSRF bằng tiêu đề X-CRM); 4 vai trò (Quản trị / Trưởng bộ phận / Nhân viên /
      Kế toán–Kho); 1 người làm nhiều công ty, chuyển bằng ô chọn. Khách: chuẩn hoá + chống trùng SĐT, mã KH tự sinh, Hộp chờ theo
      mã kênh (có SĐT -> thành khách chính; SĐT trùng khách cũ -> tự gộp), 8 giai đoạn + định nghĩa TAHICO (Thất bại bắt buộc lý do),
      người phụ trách / người liên quan, trao đổi + khung mẫu "Chân dung & Rào cản / Kế hoạch nuôi dưỡng & HẸN", mã kênh, nhật ký
      trước / sau, gộp khách trùng, thùng rác + khôi phục, thao tác hàng loạt, trường riêng (6 kiểu, bắt buộc / không). Cài đặt:
      người dùng, giai đoạn, nguồn (11 nguồn online), nhóm, trường riêng, bộ phận (9 như TAHICO), khung mẫu. Giao diện co giãn
      điện thoại. Test `tests/test_khach.py` (58 kiểm tra qua) + `tests/thu_giao_dien.py` (Edge thật, 0 lỗi JS, 2 cỡ màn hình).
- [ ] Nhập khách từ Excel (VENTEK chưa có danh sách cũ -> để sau; TAHICO cần khi chuyển từ Getfly).
- [ ] Chọn cột hiển thị trong danh sách; bộ lọc nâng cao + lưu bộ lọc; xem dạng cột kéo thả theo giai đoạn.
- [ ] Đưa lên máy chủ HCM: Docker compose + PostgreSQL + sao lưu mỗi đêm (restic) + `crm.tahico.vn` qua Cloudflare Tunnel / Access.
      CHƯA chạy thử trên PostgreSQL (laptop không có) -> kiểm khi dựng máy chủ.
