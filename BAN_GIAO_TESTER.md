# Bàn giao cho phiên TESTER — CRM VENTEK (10/12/2026, bản 0.7.9)

Vai trò phiên này: **người kiểm thử độc lập**. Thử MỌI tính năng như nhân viên thật, tìm lỗi chức năng, lỗi giao diện,
lỗi phân quyền và lỗ hổng bảo mật. **Chỉ tìm và báo, không sửa code** (để người sửa và người kiểm khác nhau).
Viết test mới để chứng minh lỗi thì được (đặt ở `tests/kiem_thu/`), không sửa test cũ.

## 1. Hệ thống là gì
- CRM tự làm thay phần mềm cũ, dùng cho VENTEK trước. Mã ở `D:\CRM` (git, nhánh main, chưa có GitHub).
- FastAPI + SQLAlchemy (`app/`), giao diện JS thuần (`static/app.js`, `app.css`, `index.html`).
  Máy mình chạy SQLite; máy chủ chạy PostgreSQL (crm.tahico.vn, sau Cloudflare Access).
- Danh sách tính năng + lý do từng phần: `KE_HOACH.md` (các mục `[x]`). Hướng dẫn nhân viên từng lượt:
  `tai_lieu/HUONG_DAN_LUOT_0..6.md` + `HUONG_DAN_KHAC_PHAN_MEM_CU.md`. Câu hỏi còn treo: `CAU_HOI_CHO_DUY.md`
  (điều gì đang chờ Duy chốt thì KHÔNG tính là lỗi).
- Nhóm tính năng: đăng nhập / người dùng / phòng ban / nhóm quyền · khách hàng (danh sách, lọc nâng cao, bộ lọc lưu,
  sửa nhanh, hàng loạt, gộp trùng, nhập / xuất Excel, Hộp chờ, hành trình, thu hồi + chia lại) · công việc (timeline,
  lịch hẹn, dự án, quy trình mẫu, việc con, tệp, đi tuyến, luật nhắc) · Marketing (chiến dịch, cơ hội, kanban) ·
  Bán hàng (sản phẩm, báo giá, đơn hàng, thanh toán nhiều kỳ, in hợp đồng / phiếu thu, xếp hạng) · Báo cáo ·
  Telesales / mục tiêu · thông báo (chuông) · cổng nối tổng đài + Chatwoot (`/api/noi/...`) · nút Sáng / Tối · 2 công ty VENTEK / TAHICO.

## 2. Cách chạy
- Python: `D:\CRM\.venv\Scripts\python`. Luôn đặt `PYTHONIOENCODING=utf-8` (không thì lỗi in chữ Việt).
- Test tự động: mỗi file `tests/test_*.py` chạy độc lập; chạy hết `tests/test_chay_tat_ca.py` (~25 phút, chạy nền).
- Thử giao diện trên Edge (Playwright, 2 cỡ máy tính + điện thoại): `tests/thu_giao_dien.py <thư mục ảnh>`,
  `thu_giao_dien_luot5.py`, `thu_giao_dien_luot6.py`. Có thể chập chờn 1 lần — chạy lại trước khi kết luận lỗi.
- Tự mở web để bấm thử: xem cách các file `thu_giao_dien*.py` dựng máy chủ thử (thư mục tạm + cổng riêng, tạo sẵn
  người dùng mẫu). Luôn dùng **CSDL tạm**, không dùng dữ liệu thật.
- PostgreSQL thử (nếu cần): xem `tests/test_chay_tat_ca.py` (chế độ `CRM_PG_THU`, biến `CRM_DB_EP`).
- Kiểm cú pháp: `python -m pyflakes app tests`.

## 3. Phải kiểm (gợi ý danh sách — tự bổ sung)
**Chức năng:** từng màn hình làm đúng hướng dẫn chưa; nhập sai / bỏ trống / quá dài / ký tự đặc biệt / số điện thoại
lạ / ngày sai; hai người sửa cùng lúc; xoá rồi khôi phục; Excel nhập file hỏng, file rất lớn; tiền và số lượng âm / thập phân;
múi giờ (giờ Việt Nam) ở công việc, báo cáo, lịch.
**Phân quyền:** đăng nhập từng vai (Quản trị, trưởng phòng, nhân viên, nghỉ việc) — có thấy / sửa / xoá / xuất được
khách, đơn, báo cáo **không phải của mình** không (thử gọi thẳng API bằng mã số của người khác, không chỉ bấm giao diện);
API chỉ Quản trị có bị nhân viên gọi được không; VENTEK có xem được dữ liệu TAHICO không (hiện phải kín hoàn toàn).
**Bảo mật web:** đăng nhập (đoán mật khẩu nhiều lần, khoá tài khoản, cookie phiên: HttpOnly / Secure / SameSite,
đăng xuất có huỷ phiên), CSRF, XSS (tên khách / ghi chú / tên tệp chứa `<script>`… hiện ra ở mọi nơi kể cả thông báo,
bản in, Excel xuất ra — chèn công thức `=...`), SQL injection ở ô tìm / bộ lọc nâng cao / sắp xếp, tải tệp lên
(đuôi giả, tệp lớn, tên tệp `../`), tải tệp về của người khác, lộ thông tin trong thông báo lỗi, giới hạn kích thước,
cổng nối `/api/noi/{loai}/{ma}` (đoán mã, gửi dữ liệu xấu / rất lớn, gửi lặp).
**Máy chủ (chỉ ĐỌC cấu hình trong mã, không đụng máy thật):** `may_chu/cai.sh`, `sao_luu.sh`, các tệp systemd —
quyền thư mục, dịch vụ chạy bằng người dùng riêng, sao lưu có đủ không.

## 4. Luật bắt buộc (vi phạm = dừng)
- **Không đụng phần mềm cũ (Getfly) và tổng đài OmiCall**: không gọi API, không ghi gì. Có khoá chặn tự động
  (hook) — gặp bị chặn thì DỪNG và báo, **không sửa / gỡ / lách hook**.
- **Không đọc / in tệp `.env`**, không in mật khẩu / mã bí mật.
- **Không thử trên máy chủ thật (crm.tahico.vn)** và không ssh khi Duy chưa đồng ý từng lần. Mọi thử nghiệm tấn công
  chỉ chạy trên máy này, dữ liệu tạm.
- Không nhập dữ liệu khách thật. Không commit, không push, không tạo repo GitHub.
- Không sửa `app/`, `static/`, test cũ. Chỉ thêm `tests/kiem_thu/` và tệp báo cáo.
- Trả lời Duy bằng tiếng Việt dễ hiểu (Duy không lập trình). Trong tài liệu cho nhân viên gọi "phần mềm cũ".

## 5. Kết quả cần nộp
Tệp `D:\CRM\BAO_CAO_KIEM_THU.md`, ghi dần trong lúc làm (phòng hết phiên giữa chừng):
- Mỗi lỗi 1 mục: **mã (KT-01…)**, mức (**Nghiêm trọng / Cao / Vừa / Nhẹ**), màn hình / API, các bước làm lại,
  kết quả thấy được, kết quả đúng phải là, bằng chứng (ảnh trong `tai_lieu/anh/kiem_thu/` hoặc test chứng minh).
- Cuối báo cáo: bảng tổng (đã thử gì, đạt / lỗi), những gì **chưa thử được** và vì sao.
- Báo Duy ngắn gọn: bao nhiêu lỗi mỗi mức, 3–5 lỗi đáng sửa nhất trước.

## 6. Công cụ có sẵn trong thư mục CRM
- Kiểm cú pháp `app.js` (máy không có node): `.venv\Scripts\python tools\kiem_cu_phap_js.py static\app.js`.
- PostgreSQL 17 chạy thử (không cài vào máy, nằm ở `D:\CRM\.pg_thu`, không đưa vào git):
  1. Lần đầu tạo dữ liệu: `.pg_thu\Library\bin\initdb.exe -D <thư mục tạm>\pgdata -U crm -A trust -E UTF8`
  2. Bật: `.pg_thu\Library\bin\pg_ctl.exe -D <...>\pgdata -o "-p 55432 -c listen_addresses=127.0.0.1 -c max_connections=200" -l <...>\pg.log start -w`
  3. Chạy cả bộ test trên PostgreSQL: đặt biến `CRM_PG_THU=1` rồi chạy `tests\test_chay_tat_ca.py` (xem đầu tệp đó).
  4. Tắt: `pg_ctl.exe -D <...>\pgdata stop`.
