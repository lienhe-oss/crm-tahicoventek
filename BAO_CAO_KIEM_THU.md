# BÁO CÁO KIỂM THỬ ĐỘC LẬP — CRM VENTEK (bản 0.7.9, 10/12/2026)

Người kiểm: phiên tester (Claude). Chỉ tìm và báo lỗi, **không sửa `app/`, `static/`, test cũ**. Mọi thử nghiệm chạy trên máy này,
CSDL tạm (thư mục tạm), không đụng máy chủ thật, phần mềm cũ, tổng đài. Test chứng minh nằm ở `tests/kiem_thu/`
(chạy: `set PYTHONIOENCODING=utf-8` rồi `.venv\Scripts\python tests\kiem_thu\<tên>.py`).

> Trạng thái: **ĐÃ XONG kiểm thử và ĐÃ SỬA** (10/12/2026). 17 lỗi tìm thấy: 15 đã sửa, KT-16 không phải lỗi (Duy chốt), KT-17 (sao lưu ra ngoài máy) chưa làm. Mục "ĐÃ SỬA" nằm ngay dưới tiêu đề từng lỗi; xem "Bảng tổng" và "Chưa thử được" ở cuối.
> Mức độ gợi ý sửa trước: KT-01 → KT-07 → KT-02/KT-03 → KT-10 → KT-11.

---

## DANH SÁCH LỖI

### KT-01 — NGHIÊM TRỌNG — Quản trị VENTEK chiếm được tài khoản bất kỳ của TAHICO (và ngược lại)
- **ĐÃ SỬA 10/12/2026** (phiên trước cố ý cho 1 người làm 2 công ty, nhưng không cố ý cho đổi mật khẩu / thông tin của họ). Nay đổi mật khẩu / họ tên / giới tính / email / SĐT người còn làm ở công ty khác → 403. Test: `tests/test_sua_loi_kiem_thu_10_12.py`.
- **Chỗ:** `POST /api/nguoi-dung` rồi `PUT /api/nguoi-dung/{id}` (Cài đặt → Người dùng). Mã: `app/cai_dat.py` `luu_nguoi_dung`.
- **Cách làm lại:**
  1. Đăng nhập Admin VENTEK. Thêm người dùng mới, ô *Tên đăng nhập* gõ đúng tên của 1 người đang dùng ở TAHICO (ví dụ Admin TAHICO), chọn nhóm "Chỉ xem" + 1 phòng ban + chức vụ. Hệ thống **không đòi Họ tên / mật khẩu** và báo thành công (vì coi là "người đã có ở công ty kia, chỉ thêm vào công ty này").
  2. Sửa chính người đó (`PUT /api/nguoi-dung/{id}`) với `mat_khau` mới. Mật khẩu là của **tài khoản dùng chung 2 công ty** nên đổi luôn mật khẩu thật.
  3. Đăng nhập tên đó + mật khẩu mới → vào được, thấy cả **TAHICO với nhóm Admin**.
- **Thấy được:** chiếm được tài khoản Quản trị TAHICO (đọc / sửa / xoá mọi dữ liệu TAHICO). Cũng đổi được họ tên, email, số điện thoại của người đó. Kiểu tấn công này cũng cho phép dò tên đăng nhập có ở công ty khác (trả lời khác nhau giữa tên có / không có).
- **Đúng phải là:** (a) không cho người công ty này "kéo" tài khoản đã thuộc công ty khác chỉ bằng tên đăng nhập; hoặc (b) nếu cho thì người thêm không được sửa mật khẩu / họ tên / email của tài khoản đó (chỉ chủ tài khoản hoặc người ở công ty gốc). Đây trái với yêu cầu "VENTEK phải kín hoàn toàn với TAHICO".
- **Bằng chứng:** `tests/kiem_thu/t2_cong_ty_quyen_admin.py` mục A (in "đã vào TAHICO với tư cách …: Nhóm Admin").

### KT-02 — VỪA — Ai cũng khoá được tài khoản Quản trị chỉ bằng đoán sai mật khẩu 5 lần
- **ĐÃ SỬA 10/12/2026** (phiên trước CỐ Ý khoá theo tên, ghi trong mã "chấp nhận được"; nhưng không tính đến chuyện kẻ lạ khoá được Quản trị). Nay khoá theo cặp (tên + địa chỉ thật, lấy từ Cloudflare) 5 lần / 15 phút, kèm trần rộng 30 lần theo tên và 30 lần theo địa chỉ để vẫn chặn đoán rải; mục cũ được dọn, có trần bộ nhớ. Chưa làm nút "mở khoá" cho Quản trị. Địa chỉ cuối lúc đăng nhập (cột "IP cuối") cũng nay là địa chỉ thật chứ không phải 127.0.0.1.
- **Chỗ:** `POST /api/dang-nhap` (`app/bao_mat.py`: khoá theo **tên đăng nhập**, không theo máy / địa chỉ).
- **Cách làm lại:** gọi đăng nhập tên `qt` với mật khẩu sai 5 lần → mật khẩu đúng cũng bị trả 429 trong 15 phút.
- **Thấy được:** người ngoài (hoặc nhân viên nghịch) làm Quản trị / Giám đốc không vào được suốt giờ làm; lặp lại được mãi. Cloudflare Access ở trước giảm nguy cơ nhưng người trong công ty vẫn làm được.
- **Còn nữa:** bộ đếm giữ trong bộ nhớ, **mọi tên bịa đều tạo 1 mục không bao giờ dọn** (gửi hàng triệu tên khác nhau → phình bộ nhớ); khởi động lại máy chủ / chạy nhiều tiến trình thì bộ đếm mất / không chung.
- **Đúng phải là:** khoá theo cặp (tên + địa chỉ) hoặc tăng dần thời gian chờ; dọn mục cũ; Quản trị có nút mở khoá.
- **Bằng chứng:** `t1_xac_thuc.py` mục "Sai mật khẩu nhiều lần".

### KT-03 — VỪA — Đổi mật khẩu / đặt lại mật khẩu không đăng xuất các phiên đang mở
- **ĐÃ SỬA 10/12/2026:** đổi mật khẩu → đá mọi phiên khác (giữ phiên đang đổi); Quản trị đặt lại mật khẩu cho người khác → đá hết phiên của người đó.
- **Chỗ:** `POST /api/doi-mat-khau`, `PUT /api/nguoi-dung/{id}` (đổi `mat_khau`), `app/main.py`.
- **Cách làm lại:** đăng nhập cùng 1 tài khoản ở 2 trình duyệt A, B; ở A đổi mật khẩu → B vẫn dùng bình thường (phiên sống tới 12 giờ).
- **Thấy được:** nếu mật khẩu / cookie bị lộ (máy dùng chung, nhân viên nghỉ việc đã lưu mật khẩu), đổi mật khẩu **không** đá được kẻ đang vào. Quản trị đặt lại mật khẩu cho người bị nghi lộ cũng không cắt phiên của họ.
- **Đúng phải là:** đổi / đặt lại mật khẩu xoá mọi phiên khác của người đó (giữ phiên hiện tại khi tự đổi).
- **Bằng chứng:** `t1_xac_thuc.py` mục "Đổi mật khẩu có huỷ phiên cũ không".

### KT-04 — VỪA — Dò được tên đăng nhập nào có thật qua thời gian trả lời
- **ĐÃ SỬA 10/12/2026:** tên không có thật cũng băm 1 mật khẩu giả → thời gian trả lời như nhau.
- **Chỗ:** `POST /api/dang-nhap`.
- **Thấy được:** tên **có thật** trả lời chậm (~60 ms, vì băm mật khẩu) so với tên **không có** (~6 ms): chênh ~10 lần → liệt kê được nhân viên (kết hợp KT-02 để khoá hàng loạt).
- **Đúng phải là:** tên không có cũng băm mật khẩu giả để thời gian như nhau.
- **Bằng chứng:** `t1_xac_thuc.py` mục "Thời gian phản hồi".

### KT-05 — NHẸ — Đổi mật khẩu bằng giá trị không phải chữ làm máy chủ lỗi 500
- **ĐÃ SỬA 10/12/2026:** mật khẩu không phải chữ → 400 "Mật khẩu không hợp lệ" (cả đổi mật khẩu lẫn Quản trị đặt mật khẩu).
- **Chỗ:** `POST /api/doi-mat-khau` (`app/main.py` dòng 170: kiểm bằng `str(...)` nhưng băm bằng giá trị gốc).
- **Cách làm lại:** gửi `{"mat_khau_cu":"…","mat_khau_moi":12345678}` (số) → `500 Internal Server Error` (trace lỗi trong nhật ký máy chủ).
- **Đúng phải là:** trả 400 "Mật khẩu không hợp lệ". Tương tự nên rà các chỗ nhận `body: dict` rồi dùng thẳng giá trị.
- **Bằng chứng:** `t1_xac_thuc.py` dòng cuối.

### KT-06 — NHẸ (cấu hình) — Cookie đăng nhập chỉ có cờ Secure khi máy chủ đặt `CRM_HTTPS=1`
- **ĐÃ SỬA 10/12/2026:** cookie có cờ Secure cả khi máy chủ nhận tiêu đề `X-Forwarded-Proto: https` (Cloudflare), không còn chỉ phụ thuộc `CRM_HTTPS=1`. Chạy http trên máy cá nhân vẫn đăng nhập được.
- **Chỗ:** `app/config.py`. Mặc định **không** có Secure. Script `may_chu/cai.sh` có đặt `CRM_HTTPS 1` nên máy chủ thật ổn; chỉ nhắc: nếu `.env` bị dựng lại mà thiếu dòng này thì cookie đi được qua http. Không phải lỗi hiện tại.

### KT-07 — CAO — Nhiều người bấm "Thu tiền" cùng lúc → thu thừa (8 phiếu 1.000.000đ trên đơn 1.000.000đ); "Duyệt" cũng chạy nhiều lần
- **ĐÃ SỬA 10/12/2026:** khoá dòng đơn khi duyệt / thu / huỷ phiếu / sửa / huỷ (`khoa_don`). Chạy lại `t12_dua_pg.py`: 5/5 vòng chỉ 1 lần thành công. Test: `tests/test_sua_loi_kiem_thu_10_12.py` (cần PostgreSQL).
- **Chỗ:** `POST /api/don-hang/{id}/thu` và `POST /api/don-hang/{id}/duyet`. Mã: `app/thanh_toan.py` hàm `thu` (đọc `con_lai` ở dòng 75 mà không khoá dòng đơn, rồi mới ghi phiếu); không có `with_for_update` ở bất kỳ chỗ nào trong `app/`.
- **Cách làm lại (PostgreSQL — loại CSDL của máy chủ thật):**
  1. Tạo 1 đơn 1.000.000đ, duyệt.
  2. 8 trình duyệt / 8 phiên cùng gửi `thu` 1.000.000đ **đúng cùng một lúc** (ví dụ 2 kế toán + 1 người bấm đúp, hoặc mạng chậm bấm lại).
- **Thấy được:** 4 trong 5 vòng thử: cả 8 lần đều trả 200, **đã thu = 8.000.000đ / tổng 1.000.000đ** (công nợ âm, báo cáo doanh thu thu được sai, đối soát tiền sai). Vòng còn lại chỉ 1 lần thành công (do lệch vài ms) nên lỗi **lúc có lúc không**.
  Tương tự 8 lần "Duyệt" cùng lúc đều trả 200 (nên đơn bị duyệt nhiều lần, nhật ký / thông báo có thể bị ghi trùng — chưa soi từng dòng nhật ký).
- **Trên SQLite (máy cá nhân) không lặp lại được** vì SQLite tự khoá cả CSDL → test thường (`t8`) báo đạt. Lỗi chỉ lộ ở PostgreSQL.
- **Đúng phải là:** khoá dòng đơn khi thu / duyệt (`SELECT … FOR UPDATE`) hoặc cập nhật có điều kiện `WHERE da_thu + x <= tong_cong`; nút bấm ở giao diện đã tự khoá khi đang gửi (đỡ được bấm đúp 1 người) nhưng 2 người thì vẫn dính.
- **Bằng chứng:** `set KT_PG=1` rồi `python tests\kiem_thu\t12_dua_pg.py` (cần PostgreSQL tạm cổng 55432). `t8` mục F (không có Barrier) vẫn đạt vì các lệnh lệch nhau vài ms.

### KT-08 — NHẸ — Dữ liệu sai kiểu / số quá lớn làm máy chủ báo lỗi 500 (nhiều chỗ)
- **ĐÃ SỬA 10/12/2026:** số quá lớn / số sai chữ ở tham số → 400 (3 bộ xử lý lỗi dữ liệu chung ở `app/main.py`); sắp xếp sản phẩm lạ → mặc định; xoá giờ kết thúc việc → +1 giờ như lúc tạo; khách (`ten`, ô chữ, `nguon_ids`, `lien_he`, `truong_rieng`, các ô mã số), việc `loai_id`, chiến dịch `cach_chia` sai kiểu → 400. Chạy lại `t6` (8 loại dữ liệu × từng ô × 16 giá trị lạ, đọc + ghi): lỗi 500 lệnh đọc 70 → 0; lệnh ghi 152 → 0. Lưu ý: `t6` chỉ thử các ô trong mẫu của nó, các API / ô khác chưa thử nên vẫn có thể còn chỗ 500 hiếm.
- **Chỗ:** nhiều API. Chạy `t6_fuzz_500.py`: gửi 1.887 yêu cầu lạ → **152 lỗi 500** ở lệnh ghi (+ **70** lệnh đọc). Ví dụ cụ thể, tự thử lại được:
  - `PUT /api/cong-viec/{id}` với `{"ket_thuc": null}` hoặc `""` → 500 (xoá giờ kết thúc khi sửa việc).
  - `GET /api/san-pham?sap_xep=abc` (bất kỳ giá trị lạ) → 500 (`app/san_pham.py` dòng ~248, tra từ điển bằng `.get()` ra rỗng).
  - `GET /api/khach?trang=99999999999999999999` (và `nhom_id`, `nguon_id`, `phu_trach_id`, … trong khách / việc / cơ hội / đơn / báo giá / phiếu thu / mọi báo cáo / xuất Excel) → 500.
  - `POST /api/khach` với `"ten": -1` hoặc `["a"]` → 500; `POST /api/cong-viec` với `"loai_id": "abc"` → 500.
  - `POST /api/co-hoi` với `chien_dich_id` quá lớn → 500; `POST/PUT /api/chien-dich` với `so_luong: 0` / `cach_chia: []` → 500.
- **Đúng phải là:** trả 400 / 422 kèm lời tiếng Việt. Không lộ dữ liệu (chỉ chữ "Internal Server Error") và không sập cả máy chủ, nên chỉ xếp Nhẹ; nhưng nếu giao diện nào đó gửi `null` cho giờ kết thúc thì nhân viên sẽ gặp lỗi khó hiểu.
- **Bằng chứng:** `t5_nhap_xuat_xau.py` (mục sắp xếp), `t6_fuzz_500.py` (liệt kê toàn bộ).

### KT-09 — NHẸ — Không giới hạn độ dài tên khách / ghi chú
- **ĐÃ SỬA 10/12/2026:** khách: mỗi ô chữ tối đa đúng độ dài cột trong CSDL (tên 250, địa chỉ 400, email 200…), ghi chú / trao đổi tối đa 20.000 ký tự (khớp việc / cơ hội). Mô hình dữ liệu đã khai tên 250 → 200.000 ký tự là sót, không phải chủ đích.
- **Chỗ:** `POST /api/khach`, ghi chú / trao đổi. Tên khách **200.000 ký tự** và ghi chú **3 MB** đều được nhận (tên việc thì đã giới hạn 255 — đúng; khách thì thiếu).
- **Thấy được:** 1 nhân viên (hoặc lỗi nhập Excel) làm danh sách khách / xuất Excel / trang chi tiết rất nặng, ảnh hưởng mọi người cùng dùng.
- **Đúng phải là:** giới hạn như tên việc (ví dụ tên ≤ 255, ghi chú ≤ 20.000 ký tự).
- **Bằng chứng:** `t5_nhap_xuat_xau.py`.

### KT-10 — VỪA — Tệp Excel nén cao ("zip bomb") làm máy chủ bận 18–30 giây
- **ĐÃ SỬA 10/12/2026:** kiểm tổng cỡ sau giải nén (≤ 40 MB, ≤ 300 phần) và số dòng quét (≤ 50.000 kể cả dòng trống) trước khi đọc; zip bomb bị từ chối trong < 5 giây.
- **Chỗ:** `POST /api/khach/nhap` (Nhập Excel; chỉ Quản trị).
- **Cách làm lại:** tệp .xlsx nặng 419 KB, giải nén ra ~134 MB → máy chủ xử lý **18 giây** (trên máy thử; ~30 giây ở lần đo khác) rồi mới báo "quá 2000 dòng". Trong lúc đó 1 tiến trình web bị chiếm, ngốn CPU / RAM. Gửi liên tục vài tệp có thể treo cả CRM (máy chủ chạy ít tiến trình).
- **Thấy được:** chỉ Quản trị có quyền nhập nên rủi ro do tài khoản Quản trị bị chiếm hoặc người dùng tin nhầm tệp lạ; vẫn nên chặn.
- **Đúng phải là:** kiểm tổng kích thước giải nén (ví dụ ≤ 20 MB) và số dòng khai báo **trước** khi đọc.
- **Bằng chứng:** `t7_tep_nhap_excel_cong_noi.py` mục B. (XXE, zip hỏng, tệp rác đều bị chặn đúng.)

### KT-11 — VỪA — Xuất Excel Sản phẩm không khử công thức ("CSV / Excel injection")
- **ĐÃ SỬA 10/12/2026:** xuất sản phẩm và mọi báo cáo Excel dùng chung hàm khử công thức (`app/excel_an_toan.py`), như xuất khách đã làm.
- **Chỗ:** `GET /api/san-pham/xuat` (`app/san_pham.py`). Xuất khách thì đã khử (`excel_khach.py` dòng ~632) nhưng xuất sản phẩm **thì không**.
- **Cách làm lại:** người có quyền Sửa sản phẩm đặt tên / mô tả sản phẩm là `=cmd|' /C calc'!A0` hoặc `=HYPERLINK("http://…")`; Kế toán / Quản trị tải Excel sản phẩm → ô A2 là **công thức thật** (Excel hỏi có chạy không, hoặc gửi dữ liệu ra ngoài tuỳ cấu hình).
- **Đúng phải là:** thêm dấu `'` hoặc khoảng trắng trước mọi ô bắt đầu bằng `= + - @` (như xuất khách).
- **Bằng chứng:** `t5_nhap_xuat_xau.py` dòng "xuất sản phẩm: không có ô công thức … [('San pham', 'A2', '=cmd')]".

### KT-12 — NHẸ — Tệp đính kèm công việc nhận cả tệp có macro (.xlsm, .docm) và .jsp
- **ĐÃ SỬA 10/12/2026:** chặn thêm .xlsm .xlsb .docm .pptm … .jsp .asp .chm …; chặn cả `a.exe::$DATA` và `a.exe.`. Giữ .pdf .xlsx .docx như cũ.
- **Chỗ:** `POST /api/cong-viec/{id}/tep` (`app/cong_viec_ct.py`: danh sách cấm `DUOI_CAM`). `.exe`, `.html`, `.svg` bị chặn đúng; nhưng `a.xlsm`, `a.docm`, `a.jsp` được nhận, và `a.exe::$DATA` lọt qua (tên lưu thành `a.exe_$DATA`).
- **Thấy được:** nhân viên có thể gửi tệp Excel / Word chứa macro cho đồng nghiệp ("nhấn Bật nội dung"). Tải về luôn là `attachment` + `octet-stream`, nên trình duyệt không chạy được; tên tệp `../../etc/passwd` được rút còn `passwd`, không ghi ra ngoài thư mục dữ liệu (đã kiểm).
- **Đúng phải là:** thêm `xlsm, xlsb, docm, pptm, jsp, jar, ps1, vbs, js, ...` vào danh sách cấm hoặc đổi sang danh sách cho phép.
- **Bằng chứng:** `t7_tep_nhap_excel_cong_noi.py` mục A.

### KT-13 — NHẸ — Cổng nối tổng đài `/api/noi/…` không giới hạn số lần đoán mã
- **ĐÃ SỬA 10/12/2026:** quá 20 lần sai mã / 15 phút từ 1 địa chỉ → 429 (mã đúng không bị tính).
- **Chỗ:** `/api/noi/{mã bí mật}/…` (không cần đăng nhập, không có CSRF).
- **Thấy được:** 300 lần đoán sai liên tiếp trong 1,9 giây, tất cả trả 404 — không chậm lại, không khoá, không ghi nhật ký. Mã dài ngẫu nhiên thì đoán gần như không ra; chỉ nhắc cho đủ lớp bảo vệ (đặc biệt khi đường này để **Bypass** Cloudflare Access theo hướng dẫn cài).
- **Đúng phải là:** giới hạn tốc độ theo địa chỉ + ghi nhật ký khi sai mã nhiều; độ dài mã tối thiểu 32 ký tự (chưa kiểm độ dài thực tế).
- **Bằng chứng:** `t7_tep_nhap_excel_cong_noi.py` mục C. (Các dòng "LỖI /api/noi/../etc" trong lần chạy là **báo nhầm của kịch bản**: đường dẫn lạ bị chặn đúng bằng 403.)

### KT-14 — NHẸ — Lời chào sai giờ: 0h–4h sáng hiện "Chào buổi trưa"
- **ĐÃ SỬA 10/12/2026:** 0–4h tối · 4–11h sáng · 11–14h trưa · 14–18h chiều · từ 18h tối.
- **Chỗ:** Trang chủ (`app/trang_chu.py` hàm `_chao`): `4 ≤ giờ < 11` là sáng, rồi `giờ < 14` là **trưa** → các giờ 0, 1, 2, 3 rơi vào "trưa". Thấy trực tiếp trên ảnh chụp lúc 02:10.
- **Đúng phải là:** 0–4h là "Chào buổi tối" / "Khuya rồi" (chỉ thông điệp, không ảnh hưởng dữ liệu).

### KT-15 — NHẸ — Chữ hiển thị cho nhân viên VENTEK có tên "Getfly TAHICO"
- **ĐÃ SỬA 10/12/2026:** mô tả nhóm quyền mặc định và cảnh báo nay ghi "như phần mềm cũ". Nhóm đã tạo sẵn trong CSDL máy chủ giữ mô tả cũ (Quản trị sửa được ở Cài đặt → Phân quyền).
- **Chỗ:** Cài đặt → Phân quyền: mô tả nhóm mặc định ("… như Getfly TAHICO", "Chưa vào khách (Getfly TAHICO: nhóm truyền thông…)") và cảnh báo nhóm "Chỉ xem" (`app/quyen.py` dòng 101, 140, 149). `/api/cau-hinh` của Quản trị VENTEK trả những chữ này.
- **Vì sao là lỗi:** luật dự án — chữ nhân viên đọc phải nói **"phần mềm cũ"**, không ghi tên phần mềm / công ty khác; còn lộ tên công ty kia cho người VENTEK. (Không lộ dữ liệu TAHICO nào, chỉ là chữ.)
- **Đúng phải là:** viết "như phần mềm cũ" / bỏ tên công ty.
- **Bằng chứng:** `t10_tham_chieu_cheo.py` (dòng cuối "cấu hình VENTEK không chứa tên … TAHICO").

### KT-16 — NHẸ — Nhóm "Chỉ xem" vẫn ghi được ghi chú vào khách và bình luận vào việc
- **KHÔNG PHẢI LỖI — Duy chốt 10/12/2026 ("uk"):** nhóm "Chỉ xem" được ghi chú / bình luận. Chỉ sửa chữ mô tả nhóm cho khớp: "Chỉ xem; được ghi chú / bình luận, không thêm / sửa / xoá dữ liệu khác."
- **Chỗ:** `POST /api/khach/{id}/trao-doi`, `POST /api/cong-viec/{id}/trao-doi`.
- **Cách làm lại:** đăng nhập người nhóm "Chỉ xem" (mô tả nhóm: "Chỉ xem, không thêm / sửa / xoá gì") → ghi chú khách trả 200 (tạo bản ghi), bình luận việc 200. Đổi giai đoạn / đổi trạng thái việc thì bị chặn đúng (403).
- **Có thể là chủ đích** (ghi chú không phải sửa khách) — xem câu hỏi cho Duy. Nếu đúng ý "chỉ xem" thì phải chặn, hoặc đổi chữ mô tả nhóm cho khớp.
- **Bằng chứng:** chạy đoạn thử trong phiên kiểm thử (khung `khung.py` + nhóm "Chỉ xem").

### KT-17 — NHẸ (cấu hình, chỉ đọc mã — chưa thử trên máy chủ) — Sao lưu chỉ nằm cùng máy chủ, chưa có bằng chứng khôi phục thử
- **CHƯA LÀM (cần Duy chọn nơi lưu):** Duy trả lời "đưa lên GitHub" — đã đưa MÃ NGUỒN lên `crm-tahicoventek` (riêng tư). Bản sao lưu DỮ LIỆU khách ra ngoài máy vẫn chưa có: không nên để lên GitHub; cần ổ rời hoặc kho đám mây mã hoá.
- **Chỗ:** `may_chu/sao_luu.sh`, `may_chu/HUONG_DAN_MAY_CHU.md`. Sao lưu 02:30 mỗi đêm (7 ngày / 4 tuần / 6 tháng) + chụp btrfs thư mục `/srv/kho/apps` sang ổ mirror; có đọc lại bản dump để kiểm. Tốt.
- **Nhắc:** tất cả vẫn trong **cùng 1 máy** (cháy / mất máy / lệnh xoá nhầm ổ → mất cả CSDL lẫn bản sao). Chưa có ghi nhận đã **khôi phục thử** (pg_restore sang CSDL phụ) và đo thời gian. Bộ đếm khoá đăng nhập (KT-02) và các giả định "1 tiến trình" cũng sẽ sai nếu sau này chạy nhiều tiến trình.
- **Đúng phải là:** thêm 1 bản chép ra ngoài máy (đám mây mã hoá hoặc ổ rời) + tập khôi phục 1 lần / quý.

---

## PHẦN ĐÃ KIỂM VÀ ĐẠT (đợt 1)
- CSRF: mọi lệnh ghi thiếu tiêu đề `X-CRM` đều bị 403 (POST, PATCH, đăng xuất). Cookie có HttpOnly + SameSite=Lax. Đăng xuất huỷ phiên trên máy chủ.
- Khoá sau 5 lần sai hoạt động (tên đăng nhập viết hoa / có khoảng trắng cũng bị tính chung).
- Body đăng nhập lạ (null, danh sách, chuỗi 100 KB / mật khẩu 1 MB, rỗng) không làm sập.
- Người đã nghỉ việc (khoá ở công ty) đăng nhập được nhưng **không thấy dữ liệu gì** (mọi API 403).
- 30 API quản trị (người dùng, nhóm quyền, cài đặt, cổng nối, thu hồi, nhập / xuất Excel, mục tiêu…) đều chặn nhân viên thường (403).
- Chống leo quyền: Trưởng nhóm không gán Admin; nhân viên không tự đổi nhóm; không tạo nhóm "khoá" qua body; không gán nhóm quyền / phòng ban / trưởng phòng của công ty khác; Admin không tự khoá mình.
- Cách ly công ty bằng mã số: Admin công ty này gọi thẳng mã số khách / việc / dự án / chiến dịch / cơ hội / sản phẩm / báo giá / đơn hàng / bộ lọc của công ty kia (xem, sửa, xoá, duyệt, thu tiền, gộp…) → đều 404 / 403. Gán người / khách / giới thiệu của công ty khác cũng bị chặn.
- Cùng công ty, khác phòng / khác người: nhân viên không xem / sửa được khách – việc – cơ hội – báo giá – đơn của người khác.
- Giá mua / lợi nhuận không lộ ở API và Excel cho người không có quyền "Lợi nhuận ĐH". Tìm theo SĐT không lộ khách người khác.

## PHẦN ĐÃ KIỂM VÀ ĐẠT (đợt 2)
- **Tiền / đơn hàng** (`t8`): số lượng / giá âm, bằng 0, thập phân, NaN, inf, chữ lạ, 301 dòng, VAT 1000 %, chiết khấu âm → đều bị chặn hoặc tính đúng; không có đơn tổng âm. Thu tiền: âm / 0 / quá số còn lại / số cực lớn bị chặn; sửa đơn xuống dưới số đã thu bị chặn; đơn đã thu tiền không huỷ được; đơn huỷ không thu / sửa / duyệt lại được; nhân viên không tự duyệt, không ghi đè `trang_thai` / `da_thu` / `tong_cong` qua PUT.
- **Chèn mã / chữ xấu** (`t5`): XSS (giao diện chỉ dùng `textContent`, không có `innerHTML` với dữ liệu người dùng), SQL injection ở ô tìm kiếm / sắp xếp / lọc (không chạy lệnh; chỉ gây 500 ở KT-08), SĐT lạ, ngày / số lạ — đều không xâm nhập được. Xuất Excel khách đã khử công thức.
- **Tải tệp / Excel** (`t7`): tệp > 10 MB, tệp rỗng bị chặn; người ngoài / công ty khác không tải được tệp; tên tệp có `../` không ghi ra ngoài thư mục dữ liệu; XXE không đọc được tệp máy chủ; nhập 20.000 dòng bị chặn trong 0,1 giây; nhân viên không nhập được.
- **Cách ly công ty** (`t10`, 33/34 đạt): VENTEK gọi mã số của TAHICO (đơn, khách, nhóm sản phẩm, quy trình mẫu, di tuyến, nhập Excel…) → bị chặn; `khach-ids`, thùng rác, bộ lọc, thông báo chỉ trả dữ liệu của chính người gọi / công ty mình (dòng "CHẤP NHẬN ID" trong kịch bản chỉ là ghi chú: kết quả rỗng / của mình, không lộ dữ liệu). Dòng "lỗi" duy nhất là KT-15 (chữ).
- **Phạm vi danh sách / hàng loạt** (`t9`): chọn hàng loạt, xuất Excel, gộp khách, thùng rác chỉ chạm khách của mình / phòng mình.
- **Giao diện** (3 kịch bản Playwright / Edge có sẵn, máy tính + điện thoại): không lỗi JS; xem ảnh chụp trang chủ / tổng hợp ở `tai_lieu/anh/kiem_thu/` — bố cục đọc được ở máy tính và điện thoại (chỉ xem một số màn hình, không phải mọi màn hình).
- **Đầu máy chủ** (chỉ đọc `may_chu/cai.sh`, `sao_luu.sh`): cookie đặt `CRM_HTTPS=1`, CSDL đăng nhập bằng socket không mật khẩu, chỉ nghe 127.0.0.1, lỗi sao lưu báo Telegram.

---

## BẢNG TỔNG

| Nhóm kiểm | Kịch bản | Kết quả |
|---|---|---|
| Đăng nhập / phiên / CSRF / khoá | `t1` | Đạt phần CSRF, cookie, đăng xuất, nghỉ việc; **lỗi** KT-02, 03, 04, 05, 06 |
| Cách ly công ty + quyền Quản trị + leo quyền | `t2`, `t10` | **Lỗi** KT-01 (nghiêm trọng), KT-15; còn lại đạt |
| Đọc / sửa dữ liệu người khác (IDOR) | `t3` | Đạt |
| Lộ giá mua / lợi nhuận / SĐT | `t4` | Đạt (2 dòng "lỗi" của kịch bản là **thiết kế**: Kế toán, Chỉ xem có ô "Xem tất cả" cơ hội nên thấy SĐT) |
| Nhập liệu xấu / SQL / XSS / xuất Excel | `t5` | **Lỗi** KT-09, KT-11; KT-08 (500) |
| Dữ liệu sai kiểu (fuzz) | `t6` | **Lỗi** KT-08 (152 ghi + 70 đọc) |
| Tải tệp / Excel / cổng nối | `t7` | **Lỗi** KT-10, 12, 13; còn lại đạt |
| Tiền / đơn / thu tiền | `t8`, `t12` | Đạt trên SQLite; **lỗi KT-07 trên PostgreSQL** |
| Phạm vi danh sách / hàng loạt | `t9` | Đạt |
| Giao diện + JS | 3 kịch bản có sẵn | Đạt; **lỗi** KT-14 (lời chào) |
| Ghi chú nhóm "Chỉ xem" | thử riêng | **Lỗi?** KT-16 (chờ Duy) |
| Cấu hình máy chủ (chỉ đọc) | đọc mã | Nhận xét KT-17 |

**Đếm lỗi:** Nghiêm trọng 1 (KT-01) · Cao 1 (KT-07) · Vừa 5 (KT-02, 03, 04, 10, 11) · Nhẹ 10 (KT-05, 06, 08, 09, 12, 13, 14, 15, 16, 17).

---

## CHƯA THỬ ĐƯỢC / CHƯA THỬ HẾT (và lý do)
- **Máy chủ thật `crm.tahico.vn`, Cloudflare Access, ssh:** luật cấm thử khi chưa được Duy đồng ý → chỉ đọc mã `may_chu/`. Chưa kiểm: Access có thật sự chặn người ngoài, cookie `Secure` thật, giới hạn kích thước tải lên ở Cloudflare, khôi phục sao lưu.
- **Tổng đài OmiCall, phần mềm cũ (Getfly):** luật cấm → không gọi; cổng `/api/noi` chỉ thử bằng mã giả trên máy này.
- **Dữ liệu thật / số lượng lớn:** chỉ dùng dữ liệu tạm; chưa đo tốc độ với hàng chục nghìn khách, chưa thử nhập khách thật.
- **Chưa thử sâu** (kịch bản `t11` dừng giữa chừng do lỗi trong chính kịch bản, chưa làm lại): báo giá chi tiết (chuyển thành đơn, bản in), `di-tuyen` với dữ liệu đúng, luật nhắc việc, tự thêm khách, mẫu in, chiến dịch chia kiểu "tự nhận", gộp / nhận cơ hội đồng thời. Các phần này có đi qua kiểm quyền / cách ly ở `t3`, `t9`, `t10` nên rủi ro lớn đã được phủ, nhưng chức năng chi tiết thì **chưa kiểm đủ**.
- **Đua nhiều người trên PostgreSQL:** mới thử thu tiền / duyệt đơn (KT-07). Chưa thử đua cho: nhận khách / cơ hội ở chiến dịch chia vòng (`chia.nhan` dùng UPDATE nguyên tử nên có vẻ ổn nhưng chưa chạy Barrier), gộp khách, tạo mã tự tăng (KH/2026/00000x) cùng lúc — nên rà tương tự KT-07.
- **Thu hồi khách tự động (chạy thật):** mới kiểm quyền (chỉ Quản trị bật / chạy được, `t2`), chưa chạy hết luật thu hồi để xem khách nào bị thu về.
- **Trình duyệt khác Edge (Chrome, Safari iPhone):** chỉ chạy Edge / Playwright.
- **Múi giờ, ngày cuối tháng / năm:** đã kiểm các hàm chung (`khoang_ngay`, `_luc_utc`) và không thấy lỗi, nhưng chưa phát lại báo cáo qua mốc 00:00 giờ Việt Nam.

## VÒNG 2 (10/12/2026, sau khi sửa đợt 1 và thêm tính năng Đăng ký)
Đã thử thêm: báo giá (mọi trường thật + dòng sản phẩm), luật thu hồi, luật nhắc, tính năng Đăng ký mới, tranh nhau trên PostgreSQL (chia cơ hội, duyệt đăng ký, báo giá → đơn), công việc / cơ hội (t11 làm lại). Bốn lỗi mới, **cả bốn đã sửa**:
- **KT-18 (Cao) Chia cơ hội đồng thời bị dồn:** chia đều — 8 cơ hội tạo cùng lúc cả 8 về 1 người; chia theo lượt — 1 người nhận 3, người khác 1. Chỉ xảy ra trên PostgreSQL khi nhiều người cùng thêm cơ hội. ĐÃ SỬA (khoá dòng chiến dịch).
- **KT-19 (Cao) Đăng ký: ghi đè yêu cầu đang chờ → chiếm tên:** lỗi do chính tính năng mới. ĐÃ SỬA (chỉ ghi đè từ đúng địa chỉ cũ).
- **KT-20 (Vừa) Hai Quản trị Duyệt cùng 1 yêu cầu → lỗi 500 người thứ hai.** ĐÃ SỬA.
- **KT-21 (Nhẹ) Lỗi 500 khi gửi mảng / đối tượng vào ô chữ:** thu_ve, dieu_kien, giao_cho, co_hoi_id, chien_dich_id. ĐÃ SỬA (+ lưới an toàn chung).
Không phải lỗi (kịch bản ban đầu hiểu sai): doanh thu cơ hội 1000,5 được làm tròn; nhân viên không thấy cơ hội của người khác nên báo 404 khi bấm Nhận.
**Vẫn chưa thử:** máy chủ thật / Cloudflare Access, tổng đài, phần mềm cũ, dữ liệu thật hoặc số lượng lớn, trình duyệt ngoài Edge. Không có chức năng "mẫu in" trong mã nên không có gì để thử. Thời gian chờ nhận cơ hội (cho_giay) có thể bị qua mặt nếu 1 người bấm nhận 2 cơ hội cùng đúng lúc — ảnh hưởng nhỏ, chưa sửa.

## CÂU HỎI GOM LẠI CHO DUY
1. **Tài khoản dùng chung 2 công ty (KT-01):** có cần 1 người có mặt ở cả VENTEK lẫn TAHICO không? Nếu không → chặn hẳn, mỗi công ty tài khoản riêng (đơn giản, an toàn nhất).
2. **Nhóm "Chỉ xem" (KT-16):** có được ghi chú / bình luận không, hay phải thật sự chỉ đọc?
3. **Kiểm tra trùng SĐT / email** hiện cho nhân viên thấy "khách này đã có, mã KH/…, người phụ trách là SA" kể cả khách của người khác. Có chủ đích (chống trùng, như phần mềm cũ) hay chỉ nên báo "đã có khách" không kèm tên người?
4. **Kế toán / Chỉ xem thấy SĐT cơ hội của mọi người** (do ô "Xem tất cả") — đúng ý không?
5. **Sao lưu ra ngoài máy (KT-17):** có muốn thêm 1 bản đám mây / ổ rời không?

## TRẢ LỜI CỦA DUY (10/12/2026)
1. Tài khoản dùng chung 2 công ty (KT-01): em hiểu "tài khoản Quản trị" là hỏi lỗi áp dụng cho ai — áp dụng mọi tài khoản có ở công ty kia. Giữ tính năng 1 người 2 công ty; đã chặn đổi mật khẩu / thông tin của người đó.
2. "Chỉ xem" được ghi chú → không sửa quyền (KT-16).
3. Kiểm tra trùng SĐT/email hiện mã khách + người phụ trách → giữ nguyên (chủ đích).
4. Kế toán / Chỉ xem thấy SĐT cơ hội do ô "Xem tất cả" → giữ nguyên (chủ đích).
5. Sao lưu: mã nguồn lên GitHub riêng tư (xong); dữ liệu khách ra ngoài máy → chưa quyết nơi lưu.
