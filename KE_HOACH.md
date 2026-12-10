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
- [x] **02/12/2026 — Giữ an toàn code + kiểm lại 0.1.0** (Claude): `.gitignore` thêm `.env.*`, khoá (`*.pem`, `*.key`, `*_key.txt`),
      `*.sqlite*`, tệp sao lưu CSDL, `*.log`; commit đầu tiên TRÊN MÁY `5e8d324` (chưa có repo GitHub, chưa push). Sửa
      `tests/test_chay_tat_ca.py` ép in UTF-8 (chạy qua Git Bash / ống bị lỗi in chữ Việt, test vẫn qua nhưng tệp chạy báo hỏng).
      Kết quả thật: `test_khach.py` 56 kiểm tra qua (nhật ký 04/11 ghi 58 — đếm lại dòng OK hôm nay được 56, 0 hỏng);
      `thu_giao_dien.py` Edge 2 cỡ màn hình 0 lỗi JS, ảnh ở `anh_dac_ta/`; thử các bước CHAY.bat trong thư mục tạm: tạo 2 công ty +
      Quản trị, cổng 8100 trả trang, đăng nhập + /api/toi đúng. KHÔNG bấm đúp CHAY.bat thật (lần đầu hỏi mật khẩu bằng tay,
      và sẽ tạo `du_lieu\crm.db` thật) -> Duy tự bấm khi muốn.
- [x] **02/12/2026 — N03-02 đặc tả cho chú** (Claude): `DAC_TA_CHO_CHU.md` (5 đợt, đã xong gì, quyền xem — đã đối chiếu mã
      `khach.dieu_kien_xem`, nối Chatwoot / MISA / Getfly, chưa làm gì, 7 việc chú chốt) + 5 ảnh dữ liệu bịa. Chờ chú duyệt.
- [x] **02/12/2026 — N03-01 chuẩn bị gặp anh Tuấn** (Claude): `HOP_ANH_TUAN.md` 27 câu (quy trình, ai làm, Getfly dùng gì,
      chỗ đau, báo cáo) + mẫu biên bản. Chưa gặp.

- [x] **02/12/2026 — Duy chốt: bám sát Getfly** (nhân viên đổi không bỡ ngỡ, ít sai nghiệp vụ). Soạn bản giao việc khảo sát
      lần 2 bằng tài khoản QUẢN TRỊ qua Claude Desktop, chỉ xem: `D:\9router + 2ndbrain\_getfly\GIAO_VIEC_KHAO_SAT_QUAN_TRI.md`
      (phân quyền, trường tuỳ chỉnh, form từng màn hình, bên trong automation, báo giá / đơn, công việc, thông báo, tích hợp, gói).
      Anh Tuấn gửi mô tả quy trình thẳng cho Claude (`HOP_ANH_TUAN.md` dùng làm phiếu hỏi). Chờ kết quả khảo sát rồi mới code.

- [x] **02/12/2026 — Khảo sát Getfly quản trị xong 5 lượt** (Claude Desktop, trình duyệt có sẵn, Duy ngồi xem; bỏ tiện ích khoá chỉ đọc
      theo ý Duy). Báo cáo `D:\9router + 2ndbrain\_getfly\quan_tri\` (5 file + 195 ảnh). Claude Code soát: ~20 chỗ hở -> bản xem bù
      `_getfly\GIAO_VIEC_KHAO_SAT_BU.md`. Chưa code: chờ xem bù ưu tiên 1 rồi viết đặc tả Đợt 1 theo Getfly.

- [x] **02/12/2026 — Kế hoạch đầy đủ theo Getfly** (Claude): `KE_HOACH_DAY_DU.md` gom 5 lượt khảo sát + xem bù thành kế hoạch
      Lượt 0 (quyền kiểu Getfly, phòng ban, người dùng) → 1 Khách hàng → lên máy chủ → 2 Công việc → 3 Chiến dịch / cơ hội → 4 Sản phẩm /
      báo giá / đơn → 5 Báo cáo; 16 lỗi Getfly TAHICO không lặp lại; việc không làm; câu hỏi anh Tuấn / chú. Duy chốt: không khảo sát Getfly thêm
      cho VENTEK (file mẫu Excel / app điện thoại để lúc chuyển TAHICO). CHƯA code — Duy bảo "chạy" lượt nào mới làm. Mục "Đề xuất thứ tự"
      bên dưới được thay bằng kế hoạch này.

- [x] **05/12/2026 — Lượt 0: phân quyền theo nhóm, phòng ban dạng cây, người dùng (0.2.0)** (Claude, Duy bảo "làm theo thứ tự").
      Đặc tả `DAC_TA_LUOT_0.md`. Thay 4 vai trò cố định bằng **Nhóm quyền** + bảng ô tích 7 cột (Truy cập / Thêm / Sửa / Xoá / Duyệt /
      Thanh toán / Xem tất cả) như phần mềm cũ; 3 mức xem khách: của mình → phòng ban trực thuộc (phòng mình + phòng con) → tất cả.
      10 nhóm mặc định (Nhóm Admin khoá + Ban Giám Đốc, Sales Admin, Trưởng nhóm KD, Nhân viên KD, Kế toán, Kho, Kỹ thuật, Marketing,
      Chỉ xem). Thêm so với phần mềm cũ để an toàn: chống leo quyền (không gán / sửa nhóm lớn hơn quyền mình, không đổi mật khẩu người
      quyền lớn hơn), dòng "Chuyển người phụ trách", cảnh báo đỏ nhóm tên "chỉ xem" mà có quyền ghi, nhật ký từng ô quyền bật / tắt,
      luôn còn ≥ 1 Admin, **Cho nghỉ việc** = chuyển hết khách sang người nhận rồi khoá. Phòng ban: cây nhiều cấp, trưởng phòng, chức vụ
      riêng từng phòng, xem Danh sách / Sơ đồ, chặn vòng lặp / xoá phòng còn người. Người dùng: form đủ ô (họ đệm, tên, giới tính,
      chức vụ, máy lẻ, mã tiếp thị UCxxxx, lần đăng nhập cuối + IP). Cấu hình hệ thống: quy tắc mã `KH/2026/000001` đổi được tiền tố / dấu ngăn.
      Khởi động tự THÊM cột còn thiếu vào CSDL cũ (không xoá / sửa dữ liệu). Kiểm: `test_khach.py` 97 điểm qua; Edge máy tính + điện thoại
      0 lỗi JS, chạy 4 lần liền qua (đã sửa: bảng quyền tràn ngang trên điện thoại; khung đăng nhập bị vẽ lại làm mất chữ đang gõ). Chưa: Duy dùng thử; nhóm / phòng ban mặc định vẫn tạm theo TAHICO chờ anh Tuấn.

- [x] **05/12/2026 — Lượt 1A: thông tin khách, form 3 cột, người liên hệ, định nghĩa dữ liệu** (Claude). Đặc tả `DAC_TA_LUOT_1.md`
      (Lượt 1 chia 1A–1G). Khách thêm: giới tính, sinh nhật / ngày thành lập, mã số thuế (kiểm 10 / 10-3 / 12 số), quốc gia, quận / huyện,
      phường / xã, **mô hình hoạt động** (danh mục mới), **nhiều nguồn** (bảng `khach_nguon`, nguồn đầu tiên giữ cố định cho báo cáo),
      **người giới thiệu** (khách khác hoặc người dùng). **Người liên hệ** nhiều người / khách (bảng `nguoi_lien_he`, có liên hệ chính).
      **Chống trùng khi gõ** SĐT khách / SĐT người liên hệ / email / MST (`GET /api/khach/kiem-trung`; không được xem thì chỉ thấy mã + người
      phụ trách) và chặn lưu. Form **trang riêng 3 cột** (`#/khach/them`, `#/khach/{id}/sua`; nút Huỷ / Lưu và thêm KH khác / Thêm mới).
      Mối quan hệ có **số ngày đừng quên**; nguồn có nguồn cha. **Định nghĩa dữ liệu**: trường hệ thống đổi tên hiển thị / bắt buộc / ẩn
      (`PUT /api/cau-hinh-truong`), trường riêng 10 dạng + ẩn khi thêm + độ rộng cột. Gộp khách chuyển cả người liên hệ + nguồn.
- [x] **05/12/2026 — Sửa lỗi: ghi xong đọc lại không thấy** (Claude). FastAPI 0.141 commit phiên CSDL SAU khi đã trả lời → tạo khách
      xong mở ngay báo "Không tìm thấy khách", đăng nhập xong báo "Phiên đã hết" (chập chờn). Sửa: `Depends(phien_db, scope="function")`
      ở cả 37 chỗ (commit trước khi trả lời) + test kiểm cấu trúc để chỗ mới không quên.
- [x] **05/12/2026 — Tài liệu hướng dẫn mỗi lượt** (Duy: "mỗi lượt làm 1 file tài liệu hướng dẫn, sửa được"). `tai_lieu/HUONG_DAN_LUOT_0.md`,
      `HUONG_DAN_LUOT_1.md` (đã điền phần 1A, mục còn lại ghi "sắp có") + ảnh thật dữ liệu thử ở `tai_lieu/anh/`.
      Kiểm 1A: `test_khach.py` 97 điểm + `test_khach_luot1.py` qua; Edge máy tính + điện thoại 4 lần liền 0 lỗi JS. Chưa: Duy dùng thử.
- [x] **05/12/2026 — Lượt 1B: danh sách khách** (Claude). Tệp mới `app/loc_khach.py` + 2 bảng mới `bo_loc`, `cai_dat_nguoi`.
      Lọc thời gian theo Ngày tạo / Ngày cập nhật / Liên hệ cuối (Hôm nay … Năm trước, Khoảng ngày; giờ Việt Nam). Nút nhanh **Mới cập nhật**
      (sửa trong 7 ngày) · **Đừng quên** (quá số ngày đừng quên của MQH, chưa liên hệ thì tính từ ngày tạo) · **Sinh nhật** (khách hoặc người liên hệ,
      7 ngày tới). **Bộ lọc nâng cao**: điều kiện trên mọi ô khách + người liên hệ + trường riêng, khớp tất cả / bất kỳ, tối đa 30 điều kiện, ký tự
      % _ tìm đúng chữ. **Bộ lọc đã lưu** riêng / chia sẻ (chỉ người tạo hoặc Admin sửa / xoá, tối đa 50 / người, ghi nhật ký). **Cột** + thứ tự
      nhớ riêng từng người. Bấm tiêu đề để sắp xếp (ô trống xuống cuối), 20–1000 dòng. **Nhấp đúp sửa nhanh** trong ô (máy chủ kiểm quyền +
      ghi nhật ký như sửa thường). Mọi lọc chỉ thu hẹp trong khách được xem. Kiểm: `tests/test_khach_luot1b.py` (69 điểm) + cả bộ qua;
      Edge máy tính + điện thoại 3 lần liền 0 lỗi JS. Tài liệu: `tai_lieu/HUONG_DAN_LUOT_1.md` mục 5 + 4 ảnh. Chưa: Duy dùng thử.
- [x] **05/12/2026 — Lượt 1C: trang chi tiết khách** (Claude). **% hồ sơ đã điền** (ô đang hiện có giá trị / tổng; không tính MQH,
      người phụ trách, ô Quản trị ẩn, trường dạng Nhãn; thanh đỏ / cam / xanh + "Còn thiếu"). Cột trái chia **Thông tin chính / Thông tin khác**,
      **nhấp đúp sửa tại chỗ** (dùng chung định nghĩa ô với sửa nhanh ở danh sách; thêm Giới tính, Sinh nhật). **Liên hệ lần cuối** cập nhật
      cả khi đổi mối quan hệ. Trao đổi: **ghim** (tối đa 5 / khách, người sửa được khách, nhật ký; 3 cột mới `trao_doi.ghim_luc / ghim_boi_id / nhac`
      tự thêm khi nâng cấp), **lọc theo người viết / loại**, **@nhắc tên** (chỉ người trong công ty; thông báo làm sau). **Tab Giới thiệu**
      (khách có Người giới thiệu = khách này; khách ngoài quyền chỉ đếm số, không lộ tên). Kiểm: `tests/test_khach_luot1c.py` (36 điểm) + cả bộ qua;
      Edge máy tính + điện thoại 0 lỗi JS, đã xem ảnh. Tài liệu: `tai_lieu/HUONG_DAN_LUOT_1.md` mục 6 + 2 ảnh. Chưa: Duy dùng thử.
- [x] **05/12/2026 — Lượt 1D: thao tác hàng loạt + gộp khách** (Claude). Tệp mới `app/hang_loat.py` + bảng `lo_hang_loat`.
      Hàng loạt: đổi người phụ trách (tuỳ chọn giữ người cũ làm người liên quan), đổi mối quan hệ (có ô lý do khi bắt buộc), nhóm, **nguồn**
      (thêm / thay, giữ nguồn đầu tiên), **người liên quan** (thêm / chỉ những người này / bỏ). Xác nhận "Đổi N khách?", lỗi từng khách báo riêng,
      nhật ký từng khách. **Hoàn tác 24 giờ** (người làm hoặc Nhóm Admin, 1 lần / lô): khách đã bị sửa tiếp đúng ô đó hoặc đã xoá thì giữ nguyên
      (không ghi đè việc người sau). "Thao tác hàng loạt gần đây" 7 ngày. **Gộp khách**: bảng so sánh từng ô (cả trường riêng), chọn giữ bên nào;
      lấy SĐT bên bị gộp thì SĐT cũ sang "Số ĐT khác"; khách do hồ sơ bị gộp giới thiệu chuyển sang khách giữ lại; nhật ký ghi ô đổi.
      Kiểm: `tests/test_khach_luot1d.py` (48 điểm) + cả bộ qua; Edge máy tính + điện thoại 0 lỗi JS (sửa bảng so sánh / bảng gần đây cho điện thoại),
      đã xem ảnh. Tài liệu: `tai_lieu/HUONG_DAN_LUOT_1.md` mục 7 + 3 ảnh. Chưa: Duy dùng thử.
- [x] **05/12/2026 — Lượt 1E: hành trình khách hàng** (Claude). Tệp mới `app/hanh_trinh.py`, cột mới `cong_ty.hanh_trinh` (tự thêm khi nâng cấp).
      Tab "Hành trình khách hàng": thẻ mỗi MQH (màu, mô tả, số khách + %, thanh tỉ lệ) theo giai đoạn (mặc định Tìm hiểu / Nuôi dưỡng / Đã mua / Dừng);
      số đếm trong phạm vi người xem, không tính Hộp chờ; bấm thẻ -> danh sách lọc MQH đó. "Bật chế độ kéo thả" (quyền sửa Cài đặt CRM): kéo thả
      (máy tính) hoặc ô chọn + ↑ ↓ (điện thoại), thêm / đổi tên / bỏ giai đoạn, bố cục chung công ty, nhật ký; MQH mới tự vào "Chưa xếp".
      Chỉ hiển thị, không đổi dữ liệu khách. Kiểm: `tests/test_khach_luot1e.py` (25 điểm) + cả bộ qua; Edge kéo thả thật (máy tính) + ô chọn
      (điện thoại) 0 lỗi JS, đã xem ảnh (sửa chữ "null" thừa, % dạng 8,3%). Tài liệu: `tai_lieu/HUONG_DAN_LUOT_1.md` mục 8 + 2 ảnh. Chưa: Duy dùng thử.
- [x] **06/12/2026 — Lượt 1F: nhập / xuất Excel** (Claude). Tệp mới `app/excel_khach.py`; `khach.dieu_kien_ds` tách từ danh sách (xuất dùng chung bộ lọc);
      `db.py` SQLite gửi BEGIN tự (SAVEPOINT chạy đúng). Nhập 4 bước (tệp mẫu theo Định nghĩa dữ liệu + sheet Hướng dẫn → xem trước cột nhận / bỏ qua →
      Kiểm tra = chạy thật từng dòng trong SAVEPOINT rồi bỏ hết → nhập thật): ≤2000 dòng / 5 MB / .xlsx; dòng lỗi, trùng khách cũ (SĐT / Mã KH; email /
      MST / SĐT người liên hệ chỉ báo), trùng trong tệp; ghi đè mặc định TẮT (bật: chỉ ô có chữ, nguồn + người liên hệ thêm vào, cần quyền sửa);
      danh mục / người phụ trách dò theo tên, không tự tạo; nhập không đổi "Liên hệ cuối"; nhật ký. Xuất: đúng cột đang hiện + bộ lọc + phạm vi xem,
      ≤20.000 dòng, chống chèn công thức Excel, nhật ký ai xuất bao nhiêu dòng. Quyền "Import / Download khách hàng". Kiểm: `tests/test_khach_luot1f.py`
      (59 điểm, chỉ dữ liệu giả; 2000 dòng chạy thử ~9 giây) + cả bộ qua; Edge 2 cỡ màn hình nhập tệp giả + xuất 0 lỗi JS, đã xem ảnh (sửa bảng xuống
      dòng vụn). Tài liệu mục 9 + 4 ảnh. CHƯA nhập khách thật (chờ duyệt).
- [x] **06/12/2026 — Lượt 1G: luật thu hồi khách + nhắc "Sắp thu hồi"; XONG LƯỢT 1 → VERSION 0.3.0** (Claude). Tệp mới `app/thu_hoi.py`; bảng mới
      `luat_thu_hoi`, `lan_chay_thu_hoi`; cột mới `khach_hang.giao_luc` (lúc giao người phụ trách hiện tại; tự thêm khi nâng cấp). Cài đặt → Luật thu hồi
      khách: mỗi MQH bật / nhắc sau X / thu hồi sau Y chưa chăm sóc (phút / giờ / ngày, lưu bằng phút — sửa cùng ngày cho khớp KE_HOACH_DAY_DU 3.9:
      luật TAHICO "15 phút / 60 phút") (mốc = muộn nhất của liên hệ cuối / lúc giao / ngày tạo) → Chờ chia lại
      (bỏ trống người phụ trách, lọc "— Chờ chia lại —", chỉ người xem tất cả thấy) / 1 người / trưởng phòng (lên phòng cha; không có → bỏ qua có lý do).
      Mặc định TẮT. Chạy thử không ghi; Chạy ngay = xem trước + xác nhận; tự chạy MỖI 5 PHÚT mọi giờ khi có luật bật (bản đầu tự giới hạn
      "7:00 mỗi ngày" -> bỏ, không tự giới hạn giờ; tắt hẳn bằng CRM_THU_HOI_TU_DONG=0, lỗi chỉ ghi log); lần chạy có thu hồi ghi lần chạy + nhật ký + trao đổi từng khách. Nhân viên: nút "Sắp thu hồi" + dòng nhắc
      "Bạn có N khách sắp bị thu hồi". Kiểm: `tests/test_khach_luot1g.py` (47 điểm, có luật 15 / 60 phút) + cả bộ qua; Edge 2 cỡ màn hình (chạy thử, chạy ngay, lọc chờ chia,
      nhân viên thấy nhắc) 0 lỗi JS, đã xem ảnh (nới hộp kết quả). Tài liệu mục 10 + 7 ảnh. Lưu ý: "Chờ chia lại" làm khách chính tạm không có người
      phụ trách (khác luật cũ "luôn đúng 1 người") — nếu Duy muốn khác thì đổi mặc định sang Trưởng phòng.

- [x] **06/12/2026 — Lượt 2A: nền Công việc (quyền, loại công việc, form thêm / sửa, tab Công việc ở trang khách) → VERSION 0.4.0** (Claude).
      Đặc tả `DAC_TA_LUOT_2.md`. Tệp mới `app/cong_viec.py`; bảng mới `cong_viec`, `cong_viec_nguoi`, `cong_viec_khach`, `loai_cong_viec`,
      `mau_tra_loi_cv`; cột mới `cong_ty.so_dem_cv`. Quyền mới "Công việc" (T Th S X A) + "Công việc của phòng ban trực thuộc" (T S X), mặc định theo
      nhóm; CSDL cũ tự bổ sung loại / mẫu / quyền khi khởi động (`mac_dinh.bo_sung_luot_2`, chỉ công ty chưa có loại nào). Loại công việc = gộp
      "nhãn" + "loại" phần mềm cũ: tên + mã tự sinh (không đổi khi đổi tên) + bộ phận sở hữu + màu; xoá loại đang dùng chỉ ẩn. Form 2 cột trang riêng
      (`#/cong-viec/them`, từ trang khách điền sẵn khách), mã CV/năm/6 số; giờ ô nhập là giờ VN, máy chủ lưu UTC. Xem việc: làm / giao / liên quan,
      Xem tất cả, hoặc phòng ban trực thuộc; khách gắn vào phải là khách mình được xem; người không xem được khách chỉ thấy mã khách. Chỉ người
      giao / quản lý đổi người thực hiện. Gắn khách → trao đổi hệ thống ở trang khách. Kiểm: `tests/test_cong_viec_luot2a.py` (43 điểm) + cả bộ qua
      (`test_khach.py` sửa nhóm "Nhân sự" thử cho có quyền công việc ngang NV KD); Edge 2 cỡ màn hình (cài loại, thêm việc từ trang khách, xem,
      sửa, tab khách, danh sách, nhân viên thấy ở Của tôi) 0 lỗi JS, đã xem ảnh (sửa hiện giờ cùng ngày, ô tìm khách). Tài liệu
      `tai_lieu/HUONG_DAN_LUOT_2.md` mục 1–5 + 7 ảnh. Dự án / đính kèm / trạng thái / Timeline: các phần 2B–2E.

- [x] **06/12/2026 — Lượt 2B: chi tiết công việc → VERSION 0.4.1** (Claude). Tệp mới `app/cong_viec_ct.py`; bảng mới `trao_doi_cv`,
      `cong_viec_lien_ket`, `tep_cv`. Trạng thái theo vai: người làm Bắt đầu / Báo xong (→ Chờ xác nhận); người giao / quản lý (Xem tất cả,
      Sửa phòng ban trực thuộc) Xác nhận + sao 1–5 (bắt buộc khi xác nhận việc người khác), Trả lại / Mở lại / Huỷ (bắt buộc lý do), Khôi phục;
      tự giao cho mình thì Hoàn thành luôn, không sao. Nhóm không có ô Sửa công việc: không đổi trạng thái. **Hoàn thành việc gắn khách → khách
      cập nhật Liên hệ lần cuối + 1 tương tác + trao đổi hệ thống** (mốc của luật thu hồi / Đừng quên). Trang chi tiết: sửa tại chỗ (nhấp đúp),
      tab Trao đổi (mẫu trả lời nhanh, @nhắc, dòng hệ thống khi đổi trạng thái) · Khách hàng · Việc con (cha_id, chặn vòng; người không xem được việc
      cha chỉ thấy mã) · Việc liên quan (2 chiều, việc không được xem chỉ đếm) · Tệp (≤10 MB, ≤30 tệp / việc, chặn đuôi chạy được + html / svg,
      lưu `du_lieu/tep/cong_viec/<cty>/<việc>/<mã ngẫu nhiên>`, luôn tải về dạng octet-stream, xoá mềm) · Nhật ký. Việc cha còn con chưa xong vẫn
      hoàn thành được (chỉ nhắc). Kiểm: `tests/test_cong_viec_luot2b.py` (70 điểm) + cả bộ qua; Edge 2 cỡ màn hình (trao đổi + mẫu, hoàn thành chấm
      4 sao, bắt đầu làm, thêm việc con, đính kèm + tải tệp, nhật ký) 0 lỗi JS, đã xem ảnh (sửa trang tràn ngang trên điện thoại do hàng tab).
      Tài liệu HUONG_DAN_LUOT_2 mục 2 viết lại + 4 ảnh mới. Tệp đính kèm mới thử trên laptop (chưa có máy chủ).

- [x] **06/12/2026 — Lượt 2C: Timeline + Tổng quan công việc → VERSION 0.4.2** (Claude). Tệp mới `app/cong_viec_ds.py` (thay danh sách đơn giản
      2A). Nhóm theo giờ VN: Quá hạn (chưa xong, qua giờ kết thúc) · Hôm nay (chưa quá hạn, bắt đầu trước hết hôm nay) · Sắp tới (bắt đầu từ
      ngày mai) · Hoàn thành; Huỷ đứng ngoài (đếm riêng). API `/api/cong-viec/timeline` (đếm + 20 dòng / nhóm), `/api/cong-viec?nhom=…` (Xem tất cả,
      chia trang), `/api/cong-viec/tong-quan`. Bộ lọc: thời gian (thực hiện / hạn / tạo / hoàn thành), mã, loại, người giao, phòng ban người làm (gồm
      phòng con), người làm, mức độ, sao, trạng thái (+ Chậm tiến độ), theo khách (tên / SĐT / mã, nhóm, MQH, nguồn — chỉ khách mình được xem;
      nhóm không có quyền Khách hàng -> 403). Dòng có số trao đổi, việc con, tiến độ % (việc con đã đóng, không có thì theo trạng thái 0/50/90/100).
      Tổng quan: việc của tôi 4 nhóm, 4 số (Đang mở, Quá hạn, Chờ tôi xác nhận, Hoàn thành 7 ngày — bấm mở danh sách), lịch 7 ngày. Tất cả / Của tôi
      theo địa chỉ trang (sửa lỗi kẹt "Của tôi" do Edge phát hiện). Cột Dự án + nút Thêm quy trình / dự án để tới 2E / 2F. Kiểm:
      `tests/test_cong_viec_luot2c.py` (42 điểm) + cả bộ qua; Edge 2 cỡ màn hình (Timeline, bộ lọc loại, Tổng quan, nhân viên Tất cả / Của tôi)
      0 lỗi JS, đã xem ảnh. Tài liệu HUONG_DAN_LUOT_2 mục 3 viết lại + 4 ảnh.

- [x] **06/12/2026 — Lượt 2D: Lịch hẹn (công việc dạng lịch) → VERSION 0.4.3** (Claude). API `/api/cong-viec/lich?tu=&den=` (ngày VN, tối đa 62 ngày,
      ≤1.500 việc, bỏ việc Huỷ trừ khi lọc Huỷ, dùng chung bộ lọc Timeline trừ lọc thời gian). Giao diện tab **Lịch**: Tháng (lưới 6 tuần, 3 việc / ô
      + "+n việc nữa") · Tuần / Ngày (lưới giờ, việc trùng giờ chia làn, cuộn sẵn tới 7:00) · Danh sách (theo tháng, nhóm ngày). Bấm ô trống → form
      thêm việc điền sẵn giờ (`#/cong-viec/them/t<ngày>T<giờ>`). Mọi phép tính ngày theo giờ VN, không phụ thuộc múi giờ máy. Google Calendar để sau
      (đúng đặc tả). Kiểm: `tests/test_cong_viec_luot2d.py` (12 điểm: biên ngày 23:30 giờ VN, việc nhiều ngày, Huỷ, giới hạn khoảng) + cả bộ qua; Edge
      2 cỡ màn hình (Tháng, Tuần, bấm 20:00 → form 20:00, Danh sách) 0 lỗi JS, đã xem ảnh. Tài liệu HUONG_DAN_LUOT_2 mục 3b + 3 ảnh.

- [x] **06/12/2026 — Lượt 2E: Dự án + Công việc quan trọng → VERSION 0.4.4** (Claude). Bảng mới `ThuMucDuAn`, `DuAn` (mã tự sinh DA/năm/0001
      hoặc tự nhập không trùng, ngày bắt đầu / kết thúc, phụ trách, riêng tư, xoá mềm), `DuAnNguoi` (người tham gia), `TepDuAn`; cột
      `CongViec.du_an_id` + `CongViec.quan_trong`. Dòng quyền mới `du_an`; CSDL cũ được thêm quyền mặc định 1 lần (`mac_dinh.bo_sung_quyen`,
      đánh dấu `CongTy.muc_nang_cap` — Quản trị bỏ quyền rồi thì khởi động lại không thêm lại). Dự án riêng tư: chỉ phụ trách / tham gia /
      người tạo / quyền Xem tất cả thấy; việc trong dự án riêng tư mà người xem không thấy dự án thì chỉ hiện mã. Giao diện: tab **Dự án**
      (thư mục dạng thẻ, thẻ dự án có tiến độ + số việc quá hạn), form dự án, trang dự án (tab Công việc + Tệp), ô Dự án + ô ★ ở form việc,
      nút ☆/★ ở trang việc, ★ + 📁 ở Timeline, bộ lọc Dự án / Quan trọng, khối "★ Công việc quan trọng" + nút "Thêm dự án" ở Tổng quan
      (đối chiếu KE_HOACH_DAY_DU 4.2). Lỗi tự bắt được khi test: người phụ trách mà nhóm quyền không có ô Sửa thì không đính kèm tệp được → đã sửa.
      `test_khach.py`: nhóm "Nhân sự" tự tạo phải có quyền Dự án mới gán được nhóm Nhân viên KD (đúng luật "không gán nhóm lớn hơn mình").
      Kiểm: `tests/test_cong_viec_luot2e.py` (48 điểm) + cả bộ qua; Edge 2 cỡ màn hình (tạo thư mục → dự án → thêm việc ★ từ dự án →
      tệp → Tổng quan → lọc Quan trọng) 0 lỗi JS, đã xem ảnh. Tài liệu HUONG_DAN_LUOT_2 mục 3c, 3d + 4 ảnh.

- [x] **06/12/2026 — Lượt 2F: Quy trình mẫu → VERSION 0.4.5** (Claude). Bảng `QuyTrinhMau` (nhóm, tên, mô tả, loại việc cha, ẩn, xoá mềm,
      các bước dạng JSON: tên · phòng ban · người cố định · loại · hạn giờ/ngày · hướng dẫn; tối đa 30 bước, tổng ≤ 1 năm); cột
      `CongViec.quy_trinh_id`. Quản lý mẫu: quyền Cài đặt CRM ô Sửa (`app/quy_trinh.py`, Cài đặt → Quy trình mẫu). Áp mẫu
      (`POST /api/quy-trinh-mau/{id}/ap`, ai thêm được công việc): việc cha (người điều phối, khách, dự án, ★) + mỗi bước 1 việc con nối
      tiếp (bước sau bắt đầu khi bước trước hết hạn); người làm gợi ý: người cố định → trưởng phòng → người đầu tiên trong phòng → người áp;
      người làm các bước = người liên quan việc cha. Loại công việc bị ẩn sau này thì áp vẫn chạy (bỏ loại). Áp lỗi giữa chừng không để lại việc
      dở dang (cả lệnh huỷ). Mẫu ví dụ "Bán hàng lắp đặt" 7 bước theo KE_HOACH_DAY_DU 4.1 — **hạn từng bước là số đặt tạm**, công ty mới có sẵn,
      CSDL cũ thêm 1 lần (`muc_nang_cap` 3, chỉ khi chưa có mẫu nào). Nút "+ Theo quy trình mẫu" ở Tổng quan, tab Công việc của khách, trang dự án.
      Kiểm: `tests/test_cong_viec_luot2f.py` (46 điểm) + cả bộ qua; Edge 2 cỡ màn hình (thêm mẫu 2 bước ở Cài đặt → chọn mẫu → áp 7 bước →
      việc cha có 7 việc con nối giờ) 0 lỗi JS, đã xem ảnh. Tài liệu HUONG_DAN_LUOT_2 mục 3e + 4 ảnh.

- [x] **06/12/2026 — Lượt 2G: Lịch đi tuyến → VERSION 0.4.6** (Claude). Bảng `LichDiTuyen` (thứ, tuần trong tháng, khoảng ngày, giờ,
      người làm hoặc trống = người phụ trách từng khách, loại, ghi chú, danh sách khách, huỷ lúc / bởi); cột `CongViec.lich_tuyen_id`
      (+ bộ lọc `lich_tuyen_id`). `app/di_tuyen.py`: "tuần n" = lần thứ n của thứ đó trong tháng (ngày 1–7 tuần 1…); khoảng ngày tối đa
      đúng 1 năm (01/01 → 31/12 được, 01/01 → 01/01 năm sau bị chặn); **mỗi lần tối đa 3.000 việc** (giới hạn kỹ thuật tự đặt — báo Duy);
      chạy thử (`chay_thu`) trả số việc / người / ngày đầu để người dùng xác nhận trước. Tạo hàng loạt 1 lượt (giữ chỗ mã liên tiếp
      `CV.ma_lien_tiep`): đo 2.912 việc ≈ 5 giây (cách tạo từng việc như form mất ~37 ms / việc). Lịch sử khách ghi 1 dòng / lịch. Huỷ lịch:
      việc chưa tới giờ + còn "Mới giao" chuyển Huỷ (nhật ký từng việc); chỉ người tạo hoặc quyền Xem tất cả công việc. Xem lịch: người tạo,
      người có việc trong lịch, quyền Xem tất cả. Giao diện: nút "Lịch đi tuyến" ở thanh thao tác hàng loạt khách, tab **Đi tuyến**, trang
      lịch (thông tin + danh sách việc + Huỷ), dòng "Lịch đi tuyến" ở trang việc. Kiểm: `tests/test_cong_viec_luot2g.py` (35 điểm) + cả
      bộ qua; Edge 2 cỡ màn hình (chọn 2 khách → T2 + T5 → xác nhận → trang lịch → danh sách → huỷ) 0 lỗi JS, đã xem ảnh. Tài liệu mục 3f + 2 ảnh.

- [x] **06/12/2026 — Lượt 2H: Luật nhắc chăm sóc (mặc định TẮT) → VERSION 0.4.7** (Claude). Bảng `LuatNhac` (MQH áp dụng, số ngày không liên hệ,
      mẫu tên / nội dung việc có biến, giao người phụ trách / 1 người, hạn giờ, loại, mức độ, thứ tự, xoá mềm), `LanChayNhac` (nhật ký chạy),
      cột `CongViec.luat_nhac_id` (+ bộ lọc). `app/luat_nhac.py`: kiểm biến khi lưu (6 biến; biến lạ / ngoặc lẻ → 400); luật mới luôn tắt;
      chạy thử không ghi; chống trùng (khách có việc nhắc chưa xong / chưa huỷ → bỏ qua); 1 khách khớp nhiều luật → 1 việc; khách thiếu người
      phụ trách / người nhận đã nghỉ → bỏ qua có lý do. Tự chạy mỗi 10 phút mọi giờ khi có luật bật (`CRM_NHAC_TU_DONG=0` để tắt khi thử);
      người giao = người bấm Chạy ngay hoặc người tạo luật (tự động). Nhật ký: bấm tay luôn ghi, tự động chỉ ghi lần có tạo việc. Điều kiện
      đơn / báo giá: Lượt 4. Giao diện Cài đặt → Luật nhắc chăm sóc (công tắc bật hỏi lại số việc sẽ tạo, chạy thử từng luật, chạy ngay, nhật ký,
      form có nút chèn biến). Kiểm: `tests/test_cong_viec_luot2h.py` (42 điểm) + cả bộ qua; Edge 2 cỡ màn hình (biến lạ bị chặn → lưu TẮT →
      chạy thử → bật → tắt) 0 lỗi JS, đã xem ảnh. Tài liệu mục 3g + 2 ảnh. **Hết Lượt 2 (2A–2H)**; Báo cáo công việc ở Lượt 5.

- [x] **07/12/2026 — Lượt 3A: nền Chiến dịch → VERSION 0.5.0** (Claude; Duy 07/12 "làm tiếp lượt tiếp theo"). Đặc tả `DAC_TA_LUOT_3.md`
      (3A–3F). Bảng `LyDoThatBai` (danh mục CHUNG, 8 lý do mặc định — phần mềm cũ gõ lại từng chiến dịch, lẫn "chuyển người lên đơn"),
      `ChienDich` (mã CD0001, chờ đăng ký giây, cho trùng, quản lý, tham gia Tất cả / Phòng ban (+ phòng con) / Nhân viên, xem toàn bộ,
      ẩn thông tin, lý do dùng, chiến dịch đích khi thành công / thất bại, cách chia + ưu tiên NPT + đặt NPT khách (dùng ở 3C), các bước
      JSON có id cố định + xác suất), `ChienDichNguoi` (bảng nhân viên: nhận tự động, %, thứ tự), `CoHoi`, `TraoDoiCoHoi` (dùng từ 3B),
      `CongTy.so_dem_cd`. Quyền mới Chiến dịch + Cơ hội (T Th S X A) cho nhóm mặc định; `MUC_NANG_CAP` 4 (CSDL cũ thêm quyền + lý do 1 lần).
      `app/chien_dich.py` + API `/api/chien-dich` (danh sách lọc tên / người tạo / Đang dùng–Đã xoá / thời gian / sắp xếp + thống kê cơ hội
      mới trong tháng / tổng khách; xem theo quyền; sửa / xoá chỉ quản lý / người tạo / Xem tất cả; không xoá bước đang có cơ hội; chia %
      tổng phải 100; người đã nghỉ trong bảng tự bỏ khi sửa). Giao diện: menu Marketing → Chiến dịch, form 4 bước (bấm qua lại không mất
      chữ), trang xem chiến dịch, Cài đặt → Lý do thất bại. Kiểm: `tests/test_chien_dich_luot3a.py` (52 điểm) + cả bộ qua; Edge 2 cỡ màn
      hình 0 lỗi JS (thêm bỏ qua lỗi 400 CỐ Ý của bước 2H), đã xem ảnh, sửa bố cục điện thoại. Tài liệu mới `tai_lieu/HUONG_DAN_LUOT_3.md`.

- [x] **07/12/2026 — Lượt 3B: cơ hội trong chiến dịch → VERSION 0.5.1** (Claude; Duy 07/12 "làm tiếp lượt tiếp theo").
  - Lõi `app/co_hoi.py` (+ `app/chia.py` khung rỗng cho 3C/3E/3F): thêm / sửa / xoá cơ hội; Thành công (số tiền, mặc định = doanh thu dự kiến) /
    Thất bại (bắt buộc lý do thuộc chiến dịch) / Mở lại; chặn trùng khi chiến dịch không cho trùng (báo ai đang phụ trách); ẩn SĐT / email khi bật "Ẩn thông tin".
  - Ai thấy: Xem tất cả → hết; quản lý chiến dịch → cả chiến dịch; "xem toàn bộ" → người tham gia thấy hết; còn lại chỉ của mình + "Chưa có" đang mở.
  - Nhân viên (không phải quản lý) chỉ giao được cho chính mình hoặc để Chưa có. Trao đổi / kết thúc cơ hội cập nhật "Liên hệ lần cuối" của khách.
  - Giao diện: trang chiến dịch = Kanban (kéo thả đổi bước / Thành công / Thất bại; cột Thất bại không cộng tiền vì là tiền mất), Danh sách 50 dòng / trang,
    Tôi / Tất cả / Chưa có + Bộ lọc, chuyển nhanh chiến dịch, tab Thông tin; hộp Thêm cơ hội; trang `#/co-hoi/<id>` (sửa, trao đổi, kết quả).
  - Lý do: Duy cần pipeline bán hàng có thắng / thua đếm được; phần mềm cũ để "thất bại" thành 1 cột thường.
  - Kiểm: `tests/test_co_hoi_luot3b.py` 55 điểm + cả bộ qua; Edge 2 cỡ (kéo thả thật trên máy tính, đổi bước trên điện thoại, nhân viên xem "Tôi" / "Chưa có") 0 lỗi JS.
  - Chưa làm: tab Khách hàng (3E), tự chia (3C), "Thành công & tạo đơn" (Lượt 4).

- [x] **07/12/2026 — Lượt 3C: chia cơ hội → VERSION 0.5.2** (Claude; Duy 07/12 "cứ làm tiếp đi ko cần hỏi, bao giờ làm xong 1 thể thì hỏi sau").
  - `app/chia.py`: chia đều (ai ít cơ hội MỞ nhất trong chiến dịch nhận trước) / theo lượt (con trỏ luot_tiep) / theo % (người "thiếu" nhiều nhất so với %, đếm mọi
    cơ hội đã giao); chỉ người tích "Nhận tự động", còn làm, còn trong chiến dịch; ưu tiên người phụ trách khách; "đặt luôn người phụ trách khách" (mặc định tắt,
    chạy cả khi quản lý giao tay — không kiểm quyền chuyển khách của người bấm vì là luật chiến dịch do quản lý bật).
  - Nhận ở "Chưa có" (`POST /api/co-hoi/{id}/nhan`): cần ô Sửa cơ hội + là người tham gia; thời gian chờ cd.cho_giay tính riêng từng người (429);
    2 người bấm cùng lúc chỉ 1 người được (UPDATE … WHERE phu_trach_id IS NULL).
  - Trộn (`POST /api/chien-dich/{id}/tron`): quản lý + ô Sửa cơ hội; N cơ hội cũ nhất (trống = tất cả, tối đa 5.000 / lần); chia đều tính cả cơ hội đang giữ; Xem trước không ghi.
  - Giao diện: khối "Chia cơ hội" ở bước ② (4 cách + 2 ô tích + cảnh báo khi chưa ai nhận tự động), bảng nhân viên thêm cột Nhận tự động / %; nút ⇄ Trộn, nút Nhận trên thẻ + trang chi tiết.
  - Kiểm: `tests/test_chia_luot3c.py` 37 điểm + cả bộ qua; Edge 2 cỡ (Trộn xem trước → trộn, đổi sang Chia đều → cơ hội mới tự giao, nhân viên bấm Nhận) 0 lỗi JS.

- [x] **07/12/2026 — Lượt 3D: cơ hội ở menu chung / trang khách / danh sách khách → VERSION 0.5.3** (Claude; làm liền theo lời Duy 07/12).
  - Marketing → Cơ hội (`#/co-hoi`): mọi chiến dịch mình xem được; lọc trạng thái / chiến dịch / người phụ trách (có "Chưa có") / người tạo / nguồn / ngày; 4 cách sắp xếp.
    Người có quyền Cơ hội mà không có Chiến dịch: menu Marketing mở thẳng trang này.
  - Trang khách: tab "Cơ hội (số)" (`/api/co-hoi?khach_id=`, đếm theo quyền xem) + nút Thêm cơ hội điền sẵn khách.
  - `POST /api/co-hoi/hang-loat`: thêm cơ hội cho tối đa 1.000 khách; mỗi khách qua `co_hoi.tao` trong savepoint (lỗi khách nào bỏ khách đó, báo lý do); trống người phụ trách -> tự chia.
  - Hàng loạt đổi người phụ trách khách: ô "chuyển toàn bộ cơ hội đang mở của người cũ" (`chia.chuyen_theo_khach`): chỉ cơ hội mở của người cũ; người mới không
    tham gia chiến dịch / chiến dịch đã xoá -> giữ nguyên + đếm. Hoàn tác lô chỉ trả người phụ trách khách (đã ghi rõ trên hộp).
  - Kiểm: `tests/test_co_hoi_luot3d.py` 20 điểm + cả bộ qua; Edge 2 cỡ 0 lỗi JS (thêm 1 chờ 0,5 giây ở bước Công việc của nhân viên: điện thoại có lần chưa kịp vẽ lại trang).

- [x] **07/12/2026 — Lượt 3E: làm nhiều cơ hội một lúc + sao chép chiến dịch + chuyển chiến dịch theo kết quả + tab Khách hàng → VERSION 0.5.4** (Claude).
  - `app/co_hoi_hl.py`: `POST /api/co-hoi/hang-loat-viec` (phu_trach / buoc / sao_chep / xoa / cong_viec; mỗi cơ hội savepoint, qua đúng co_hoi.sua / xoa / tao,
    cong_viec.tao; lỗi từng cơ hội báo lại; nhật ký "co_hoi_hang_loat"). Đổi bước chỉ trong 1 chiến dịch.
  - Thành công / thất bại -> `chia.sau_ket_qua` -> `co_hoi_hl.chuyen_sau_ket_qua`: hệ thống tạo cơ hội ở chiến dịch đích (nguồn "chien_dich", giữ doanh thu, tự chia);
    bị chặn thì vẫn ghi kết quả + dòng "Không tạo cơ hội ở …: lý do" (luật: lỗi phụ không làm hỏng việc chính).
  - `POST /api/chien-dich/{id}/sao-chep`: chép cài đặt + bước + bảng nhân viên, quản lý = người chép; "Lấy cơ hội" chép cơ hội ĐANG MỞ mình xem được (bước map theo vị trí).
  - `GET /api/chien-dich/{id}/khach`: gom theo khách (số cơ hội, cơ hội mới nhất, tổng tiền thành công), theo quyền xem cơ hội, che SĐT khi chiến dịch ẩn thông tin.
  - Giao diện: ô chọn + thanh "Đã chọn N" ở Danh sách cơ hội (chiến dịch + Marketing → Cơ hội), nút ⧉ Sao chép ở tab Thông tin, tab Khách hàng.
  - Kiểm: `tests/test_co_hoi_luot3e.py` 30 điểm + cả bộ qua; Edge 2 cỡ 0 lỗi JS. Bài thử Edge thêm "chờ mạng yên" ở bước nhân viên: bấm quá nhanh thì lần vẽ trang trước
    có thể đè trang sau (giao diện hiện chưa chặn lần vẽ cũ — người dùng thật ít gặp, bấm lại là đúng; ghi lại để sửa chung ở `chay()` sau).

- [x] **07/12/2026 — Lượt 3F: tự động thêm khách vào chiến dịch + luật đổi mối quan hệ khi cơ hội thành công → VERSION 0.5.5 (XONG Lượt 3)** (Claude).
  - `app/tu_them.py`: cấu hình `chien_dich.tu_them` (2 khối "Từ danh sách khách" / "Từ nhóm": trong khối khớp tất cả, giữa khối khớp 1; khối bật phải có ≥1 điều kiện
    để không kéo cả kho khách). Máy tự chạy mỗi 10 phút (tắt bằng `CRM_TU_THEM_TU_DONG=0`), tối đa 500 khách / lượt (cũ nhất trước), bỏ qua khách đã có BẤT KỲ cơ hội
    trong chiến dịch (kể cả đã kết thúc) + khách Hộp chờ; cơ hội nguồn "tu_dong", Hệ thống tạo, chiến dịch tự chia. Ghi `lan_cuoi`.
  - API: `POST /api/tu-them/chay-thu` (không ghi gì), `POST /api/chien-dich/{id}/tu-them/chay` (Chạy ngay), `GET/PUT /api/luat-mqh`.
  - Luật đổi mối quan hệ (`cai_dat_crm`): cơ hội thành công ở mọi chiến dịch -> khách sang mối quan hệ đã chọn; "không hạ cấp" mặc định bật; lỗi luật không làm hỏng
    việc ghi thành công (savepoint + log). Điều kiện "không đặt hàng N ngày", "đơn có sản phẩm X", "đơn đầu tiên" chờ Lượt 4 (Đơn hàng).
  - Sao chép chiến dịch: chép điều kiện tự thêm nhưng để TẮT (bản sao không tự kéo khách khi chưa ai bật).
  - Giao diện: bước ④ form chiến dịch (khối tự thêm + Chạy thử + Chạy ngay), Cài đặt → Luật đổi mối quan hệ.
  - Kiểm: `tests/test_tu_them_luot3f.py` 34 điểm + cả bộ qua; pyflakes + cú pháp app.js sạch; Edge 2 cỡ 0 lỗi JS. Tài liệu HUONG_DAN_LUOT_3 mục 10.

- [x] **08/12/2026 — Lượt 3G: bù chỗ còn thiếu so với bản khảo sát phần mềm cũ (Duy: "ok làm") → VERSION 0.5.6** (Claude).
  - So lại bản khảo sát phần mềm cũ lượt 3, mục 6: bộ lọc nhóm / mối quan hệ / nguồn khách + trùng khách ĐÃ có từ 3B; còn thiếu:
    lọc SĐT / email + "cơ hội trùng SĐT / trùng email", đính kèm tệp ở cơ hội, hàng loạt "Tải khách hàng" / "Nhóm khách hàng".
  - `co_hoi.dieu_kien_loc`: `sdt`, `email` (cơ hội hoặc khách, 1 phần), `trung_sdt`, `trung_email` (cùng chiến dịch nếu đang lọc chiến dịch, email không phân biệt hoa thường).
  - Bảng mới `tep_co_hoi` + API tệp cơ hội `/api/co-hoi/{id}/tep[/{tid}]` (dùng chung kiểm tệp của công việc: 10 MB, 30 tệp, chặn .exe…); trao đổi ghi dòng xám.
  - `/api/co-hoi/khach-ids` (khách không trùng của cơ hội đã chọn, theo quyền xem) -> giao diện gọi `/api/khach/xuat?ids=` (thêm tham số `ids`)
    và `/api/khach/hang-loat` doi_nhom (giữ nguyên kiểm quyền + hoàn tác 24 giờ của khách).
  - Giao diện: Bộ lọc thêm ô SĐT / Email / 2 ô tích; Marketing → Cơ hội có nút Bộ lọc; thanh hàng loạt thêm 2 nút; trang cơ hội có khối Tệp đính kèm.
    Sửa CSS: ô tích trong lưới form (hộp Bộ lọc) nằm cùng dòng với chữ (trước bị tách 2 dòng).
  - Chưa làm (chờ Duy): ô "Ngành kinh doanh" (CRM chưa có trường ngành ở khách), "Số khách hàng phụ trách" ở cách chia (khảo sát chưa rõ nghĩa),
    trường tuỳ chỉnh cơ hội, gửi email / SMS / ZNS.
  - Kiểm: `tests/test_co_hoi_luot3g.py` 27 điểm + cả bộ qua; Edge 2 cỡ 0 lỗi JS (ảnh 72–74). Bài Edge thêm chờ mạng yên trước bấm bước ④ (lần vẽ cũ đè).

- [x] **08/12/2026 — Lượt 4A: nền bán hàng — quyền, danh mục, sản phẩm → VERSION 0.6.0** (Claude). Đặc tả: `DAC_TA_LUOT_4.md` (Duy: "xong làm lượt 4 luôn").
  - Quyền mới (thứ tự như phần mềm cũ): CRM → Bán hàng (Báo giá · Đơn hàng bán 7 ô · Download ĐH bán · Lợi nhuận ĐH · đơn / báo giá của phòng ban trực thuộc),
    Dùng chung → Sản phẩm · Download sản phẩm. Nâng cấp quyền mức 5 cho nhóm mặc định của công ty cũ. Giá mua mặc định chỉ Ban Giám Đốc + Kế toán.
  - Danh mục (Cài đặt, dùng khuôn danh mục chung): nhóm sản phẩm (cây, chặn vòng), thương hiệu, xuất xứ (quốc gia), đơn vị tính, nguồn đơn hàng, hình thức TT;
    không cho trùng tên; xoá mục đang dùng = ẩn. Danh mục mặc định tạo cho công ty mới + công ty cũ (mức 5).
  - `app/san_pham.py` + API `/api/san-pham…`: thêm / sửa / xoá mềm / khôi phục (chặn khi mã đã bị dùng lại), mã không trùng (không phân biệt hoa thường),
    giá nhận "450.000", bỏ HTML thô ở mô tả, giá mua theo quyền "Lợi nhuận ĐH" (không thấy thì cũng không ghi được; nhật ký không ghi giá mua),
    tab Tất cả / Mới 30 ngày / Ngừng bán / Đã xoá, lọc nhóm (gồm nhóm con) / thương hiệu, ảnh (kiểu ảnh đọc từ byte đầu tệp), nhập Excel (kiểm tra trước,
    cập nhật theo mã tuỳ chọn, tự thêm danh mục tuỳ chọn) + tải Excel.
  - Giao diện ở tệp mới `static/ban_hang.js` (nạp trước app.js); menu Bán hàng mở Sản phẩm.
  - Sửa thêm: tiền cơ hội (3B) đổi sang BigInteger — PostgreSQL Integer chỉ tới ~2,1 tỷ đồng, đơn dự án lớn sẽ tràn. Bảng tiền mới đều BigInteger.
  - Kiểm: `tests/test_san_pham_luot4a.py` + cả bộ; Edge 2 cỡ 0 lỗi JS (ảnh 75–78). Tài liệu mới `tai_lieu/HUONG_DAN_LUOT_4.md`.

- [x] **08/12/2026 — Lượt 4B: đơn hàng bán + quy trình duyệt → VERSION 0.6.1** (Claude). Đặc tả `DAC_TA_LUOT_4.md` mục 4B.
  - Bảng mới: `don_hang`, `dong_ban` (dòng sản phẩm dùng chung đơn + báo giá 4D), `ky_thanh_toan`, `trao_doi_ban`; công ty thêm bộ đếm DH / BG + `cau_hinh_ban`.
  - `app/don_hang.py`: MỌI phép tính tiền ở máy chủ (dòng: SL × giá − CK %/đ + VAT; đơn: − CK đơn + VAT đơn + phí vận chuyển + phí lắp đặt),
    làm tròn .5 lên (Python round() làm tròn về số chẵn -> lệch 1đ với xem trước). Kỳ thanh toán: % tự ra tiền, số lẻ dồn kỳ cuối, tổng phải = tổng cộng.
  - Bắt buộc: khách (không Hộp chờ), người thực hiện, nguồn đơn, phương thức TT, ≥1 dòng. Nhân viên chỉ đứng tên mình; phòng ban -> người trong phòng; Xem tất cả -> mọi người.
  - Phạm vi xem / sửa / huỷ theo quyền "Đơn hàng bán" + "của phòng ban trực thuộc". Duyệt cần ô Duyệt; hủy cần ô Xoá + lý do; không hủy đơn đã có tiền thu (4C).
  - Cài đặt → Quy trình duyệt (bán hàng): Dùng duyệt đơn (mặc định bật) · Không cho sửa đơn đã duyệt · Người tạo không được tự duyệt (mặc định tắt).
  - Giá mua chụp lúc lên đơn (đổi giá sản phẩm không đổi giá vốn đơn cũ); lợi nhuận gộp chỉ quyền "Lợi nhuận ĐH". Đơn hệ thống tạo: người tạo = "Hệ thống".
  - Giao diện (`static/ban_hang.js`): danh sách 7 tab + tìm / lọc + dòng Tổng; form (tìm khách + thêm nhanh khách, tìm sản phẩm đang bán, dòng tự do, xem trước tiền,
    mẫu cọc 30/70); chi tiết (Duyệt / Hoàn thành / Sửa / Sao chép / Hủy, quy trình, kỳ, trao đổi, nhật ký). Xoá nguồn đơn / HTTT đang dùng = ẩn.
  - Lỗi bắt được khi thử Edge: `homNayVN` khai báo trùng ở ban_hang.js và app.js -> cả giao diện không chạy. Từ nay kiểm trùng tên giữa 2 tệp mỗi lần sửa.
  - Kiểm: `tests/test_don_hang_luot4b.py` (≈55 điểm) + cả bộ; Edge 2 cỡ 0 lỗi JS (ảnh 79–82).

- [x] **08/12/2026 — Lượt 4C: thu tiền (phiếu thu) + số liệu khách → VERSION 0.6.2** (Claude). Đặc tả `DAC_TA_LUOT_4.md` mục 4C.
  - Bảng `phieu_thu` (mã PT/2026/000001), `app/thanh_toan.py`. Thu: cần ô Thanh toán + đơn Đã duyệt / Hoàn thành; không thu quá còn lại; ngày thu không sau hôm nay.
  - MỖI phiếu trừ vào kỳ: bắt đầu từ kỳ chọn (mặc định kỳ sớm nhất còn thiếu), thừa dồn kỳ sau (sửa lỗi phần mềm cũ: kỳ 100% vẫn "Chưa thanh toán").
    Đã thu đơn + kỳ luôn tính lại từ các phiếu còn hiệu lực (thu / hủy phiếu / sửa đơn). Hủy phiếu cần lý do; đơn có phiếu thì không hủy đơn.
  - Đơn lần đầu / tái mua ghi lúc đơn thành Đã duyệt. Trang khách: ô "Giá trị đơn (N đơn)" thật (đơn Đã duyệt + Hoàn thành; rê chuột: đã thu, còn nợ, mua gần nhất).
  - Danh sách đơn thêm 2 tab: "Đã thu trong kỳ" (phiếu thu theo ngày thu, lọc hình thức thu) · "Kỳ thanh toán" (kỳ còn thiếu theo hạn, quá hạn đỏ).
  - Lỗi bắt được bằng test: lọc phiếu thu theo hình thức đang lọc nhầm hình thức của ĐƠN -> sửa lọc theo phiếu.
  - Kiểm: `tests/test_thanh_toan_luot4c.py` + cả bộ; Edge 2 cỡ 0 lỗi JS (ảnh 83–84; script Edge xoá thông báo nổi trước khi chụp ảnh tài liệu).

- [x] **08/12/2026 — Lượt 4D: báo giá → VERSION 0.6.3** (Claude; commit chung với 4E ở 0.6.4). Đặc tả `DAC_TA_LUOT_4.md` mục 4D.
  - Bảng `bao_gia` (mã BG/2026/000001, lần báo giá tự đếm theo khách, ngày hết hạn ≥ ngày tạo), `app/bao_gia.py`; dòng sản phẩm + cách tính dùng chung với đơn (`dong_ban` loai="bao_gia").
  - 6 tab (Tất cả / Chờ duyệt / Đã duyệt / Đã tạo đơn / Chưa tạo đơn / Đã xoá), xoá mềm + khôi phục, trao đổi, nhật ký, quy trình. Hết hạn mà chưa thành đơn -> tô đỏ.
  - Quy trình bán thêm 2 tuỳ chọn: "Dùng duyệt báo giá" (mặc định TẮT) · "Không cho sửa báo giá đã duyệt" (TẮT); "cấm tự duyệt" áp cho cả báo giá.
  - "Tạo đơn hàng từ báo giá": chỉ báo giá Đã duyệt, cùng khách; điền sẵn form đơn. 1 báo giá chỉ 1 đơn còn hiệu lực; hủy đơn -> báo giá về Chưa tạo đơn (tránh đơn sau ghi đè liên kết đơn trước).
  - Sửa lõi giao diện (`static/app.js` chay/chayTrang): trang cũ vẽ xong muộn không còn đè lên trang mới (bấm chuyển trang nhanh đôi khi thấy trang cũ) — đây là nguyên nhân Edge thỉnh thoảng lỗi ngẫu nhiên ở các bước cũ.
  - Kiểm: `tests/test_bao_gia_luot4d.py` + cả bộ; Edge 2 cỡ 0 lỗi JS (ảnh 85–87).

- [x] **08/12/2026 — Lượt 4E: nối bán hàng với khách / chiến dịch / luật → VERSION 0.6.4** (Claude; commit chung với 4D). Đặc tả `DAC_TA_LUOT_4.md` mục 4E.
  - Cơ hội: nút "Thành công & tạo đơn hàng" -> form đơn điền sẵn khách + chiến dịch + cơ hội (`#/don-hang/tu-co-hoi/ID`); lưu đơn thì cơ hội Thành công, số tiền = tổng đơn (cùng 1 giao dịch: lỗi thì không lưu dở).
  - Trang khách: tab Đơn hàng (N) · Báo giá (N) (theo phạm vi xem), nút + Thêm điền sẵn khách (`#/don-hang/them/<khách>`).
  - Tự thêm khách vào chiến dịch: khối "Từ đơn hàng" (không đặt hàng N ngày = đã từng mua; ngày đặt / giá trị / sản phẩm khớp CÙNG 1 đơn; chỉ đơn Đã duyệt + Hoàn thành).
  - Luật MQH thứ 2: có đơn hàng đầu tiên (nhãn Đơn lần đầu lúc duyệt) -> đổi mối quan hệ; dùng chung "không hạ cấp". Mặc định tắt.
  - Luật nhắc chăm sóc: cột `dieu_kien` (không liên hệ — như cũ / chưa mua lại N ngày / báo giá chưa thành đơn N ngày). 2 loại mới nhắc 1 lần mỗi mốc
    (không lặp sau khi việc xong — tránh lỗi phần mềm cũ tạo việc lặp mỗi ngày).
  - Kiểm: `tests/test_noi_ban_hang_luot4e.py` + cả bộ; Edge 2 cỡ (ảnh 88–91). Tài liệu Lượt 2 / 3 bỏ chữ "sẽ có ở Lượt 4".

- [x] **08/12/2026 — Lượt 4F: mẫu in → VERSION 0.6.5** (Claude). Đặc tả `DAC_TA_LUOT_4.md` mục 4F.
  - Bảng `phap_nhan` + `app/phap_nhan.py`: Cài đặt → Thông tin công ty (tên, địa chỉ, MST, ĐT, email, web, số TK, ngân hàng, người đại diện, chức vụ, logo ≤ 300 KB);
    nhiều pháp nhân, 1 mặc định, ẩn thay vì xoá. Xem: ai đăng nhập (để in); sửa: quyền Sửa Cài đặt CRM. Nhật ký không ghi nguyên ảnh.
  - Trang in `#/in/<mẫu>/<id>` (khổ A4, In / Lưu PDF của trình duyệt, chọn pháp nhân bên bán): Báo giá · Đơn hàng bán · Biên bản giao nhận · Hợp đồng mua bán · Phiếu thu.
    Có "Bằng chữ" (đọc số tiếng Việt: linh / mốt / lăm / tư). KHÔNG in giá mua / lợi nhuận. Hợp đồng là mẫu chung — điều khoản lấy ô Điều khoản của đơn.
  - Kiểm: `tests/test_mau_in_luot4f.py` + cả bộ; Edge 2 cỡ kiểm đọc số + nội dung hợp đồng, không lộ giá mua (ảnh 92–95).

- [x] **08/12/2026 — Lượt 5A: nền báo cáo + Mục tiêu doanh số + Báo cáo Telesales → VERSION 0.7.0** (Claude). Đặc tả `DAC_TA_LUOT_5.md`
  (Duy 08/12: "cứ gộp lại câu hỏi rồi làm lượt tiếp theo đi").
  - Quyền mới nhóm "Thống kê KPI (Báo cáo)": 6 dòng báo cáo (Truy cập · Xem tất cả) + Báo cáo của phòng ban trực thuộc + Download báo cáo + Mục tiêu doanh số
    (Truy cập · Sửa). Phạm vi: Xem tất cả -> cả công ty; phòng ban trực thuộc -> phòng mình + con; còn lại -> chỉ mình. Nâng cấp quyền mức 6 (1 lần).
  - `app/bao_cao.py`: cách tính chung (đơn Đã duyệt / Hoàn thành theo ngày đặt; doanh số trước CK, doanh thu = tổng cộng, đã thu theo ngày phiếu thu),
    kỳ thời gian, Excel chung; route chung `/api/bao-cao/{loai}` + `/chi-tiet` + `/xuat`.
  - Bảng `muc_tieu` (người × năm × tháng): `/api/muc-tieu` GET / PUT (chỉ ghi ô đổi, nhật ký); mục tiêu theo kỳ chia theo số ngày trùng tháng.
  - Trao đổi khách: cuộc gọi có ô Kết quả (gọi được / không nghe máy) — cột `trao_doi.ket_qua_goi`.
  - Báo cáo Telesales: lọc theo người / phòng ban, nguồn, nhóm, 4 mốc thời gian; bảng Gọi điện · Lịch hẹn (= công việc gắn khách) · Đơn hàng (số + %), dòng Tổng,
    phễu; bấm số -> danh sách khách; tải Excel theo quyền.
  - Giao diện: `static/bao_cao.js` (tab Báo cáo, biểu đồ SVG tự vẽ: đường / cột / thanh, rê chuột thấy số, màu theo bảng màu đã kiểm mù màu, nền tối riêng).
  - Kiểm: `tests/test_bao_cao_luot5a.py` + cả bộ; Edge 2 cỡ bằng `tests/thu_giao_dien_luot5.py` (bộ riêng Lượt 5, ảnh 100–106).

- [x] **08/12/2026 — Lượt 5B: Báo cáo Khách hàng → VERSION 0.7.1** (Claude; commit chung với 5A). Đặc tả `DAC_TA_LUOT_5.md` mục 5B.
  - `app/bao_cao_khach.py`, 5 kiểu: Tổng quan (tăng trưởng theo ngày / tháng, theo MQH, ma trận nhân viên / phòng ban × MQH, bấm ô -> danh sách) ·
    Tỷ lệ chuyển đổi (phễu 5 bước cho khách mới: nguồn -> ghi chú / cuộc gọi -> công việc / cơ hội -> báo giá / đơn -> doanh thu theo nguồn) ·
    Chân dung (nguồn / nhóm / loại / tỉnh: số + doanh thu; giới tính; độ tuổi khách cá nhân; chiến dịch; tạo mới vs đã mua theo nhân viên) ·
    Chu kỳ (mốc từ nhật ký đổi MQH; trung bình ngày + bảng cohort ngày / tuần tạo × ngày 1…N, % cộng dồn) ·
    Thời gian mua hàng (đã mua: doanh thu + số đơn trong kỳ, lần đầu / gần nhất; chưa mua). Tải Excel mỗi kiểu.
  - Kiểm: `tests/test_bao_cao_khach_luot5b.py` + cả bộ; Edge 2 cỡ (ảnh 107–111).

- [x] **08/12/2026 Lượt 5C (bản 0.7.2) — Báo cáo Phòng ban + Nhân viên.** `app/bao_cao_nv.py`: Phòng ban (tổng quan: mục tiêu / doanh số / doanh thu / đã thu, cột theo nhân viên, kỳ này so kỳ trước; thống kê tổng hợp: KH phụ trách, tìm mới, ghi chú, cuộc gọi, công việc, báo giá, đơn, doanh thu, đã thu; khách tạo mới) và Nhân viên (tổng quan + 12 tháng; báo cáo công việc kế hoạch / phát sinh + khách được chăm sóc; tổng hợp; khách mới). Phạm vi theo quyền như 5A (chọn người ngoài phạm vi -> 403). Giao diện trong `static/bao_cao.js`, bấm tên người ở phòng ban -> báo cáo người đó. Test `tests/test_bao_cao_nv_luot5c.py`; Edge 2 cỡ (bước 112–115 + nhân viên chỉ chọn được chính mình). Sửa `tests/test_khach.py`: nhóm thử "Nhân sự" thêm quyền báo cáo vì nhóm Nhân viên kinh doanh mặc định đã có.

- [x] **08/12/2026 Lượt 5D (bản 0.7.3) — Báo cáo Công việc · Sản phẩm · Chiến dịch.** `app/bao_cao_khac.py`. Công việc (theo người thực hiện, kỳ theo hạn): tổng quan (trạng thái, mức độ, phòng ban + sao TB), theo trạng thái (mỗi việc đúng 1 cột: hoàn thành / hoàn thành chậm / chậm tiến độ / đang làm / chờ xác nhận / huỷ + sao 1–5), khối lượng 12 tháng. Sản phẩm: doanh số dòng = SL × đơn giá, doanh thu dòng = thành tiền dòng (CK cả đơn + phí không chia vào SP — ghi rõ trên trang); top 5, biến động so kỳ trước (top 3 SP / nhóm / tỉnh), bảng tỷ trọng; lọc 7 ô; không lộ giá mua. Chiến dịch: chọn 1 (mặc định mới nhất, Mọi lúc), cơ hội theo bước, mở / thành công / thất bại, theo nhân viên, doanh thu đơn gắn chiến dịch. Test `tests/test_bao_cao_khac_luot5d.py`; Edge 2 cỡ (bước 116–119).

- [x] **08/12/2026 Lượt 5E (bản 0.7.4) — Trang chủ + Người bán hàng xuất sắc.** `app/trang_chu.py`, `/api/trang-chu`, `/api/ban-hang/xep-hang`. Trang chủ = mục menu đầu (trang mở đầu sau đăng nhập vẫn là Danh sách khách — chỗ chưa chắc 5): chào theo buổi, truy cập nhanh theo quyền, việc hôm nay + quá hạn, khách Đừng quên, khách mới được chia 7 ngày (nhật ký đổi phụ trách sang mình bởi người khác + khách người khác tạo giao mình), doanh thu của tôi 3 mốc + % mục tiêu. Bán hàng → tab đầu Người bán hàng xuất sắc (menu Bán hàng mở tab này): 3 mốc của tôi + công ty, top 3, bảng xếp hạng cả công ty, "Hệ thống" cho đơn không người thực hiện. Thanh menu điện thoại thu nhỏ để 7 mục vừa màn 360px. Test `tests/test_trang_chu_luot5e.py`; Edge 2 cỡ (bước 120–121).

- [x] **08/12/2026 Lượt 5F (bản 0.7.5) — Thông báo (chuông). XONG LƯỢT 5.** Bảng `thong_bao` mới (tự tạo), `app/thong_bao.py`: sinh từ nhật ký (`khach.ghi_nhat_ky` gọi `tu_nhat_ky`, bọc lỗi — không làm hỏng việc chính): giao / chia khách, thu hồi, giao việc (+ luật nhắc), chia cơ hội, đơn / báo giá chờ duyệt (người có quyền Duyệt), đơn duyệt / huỷ; @nhắc tên ở trao đổi khách / việc; quét mỗi 5 phút việc sắp hạn (1 giờ) / vừa quá hạn (≤24 giờ, không báo lặp, `CRM_THONG_BAO_TU_DONG=0` để tắt). Gom: cùng đối tượng chưa đọc -> cập nhật; nhiều đối tượng cùng loại trong 5 phút -> "N việc mới được giao"... Không gửi cho chính mình; tắt theo loại (cài đặt người, khoá `thong_bao_tat`); đã đọc >90 ngày tự xoá. Giao diện: chuông + số chưa đọc (1 phút cập nhật), bảng trượt 5 tab, Đọc tất cả, trang Thông báo (lọc chưa đọc, phân trang, cài đặt). Test `tests/test_thong_bao_luot5f.py`; Edge 2 cỡ (bước 122–123).

- [x] **09/12/2026 bản 0.7.6 — Chạy thử trên PostgreSQL + gói đưa lên máy chủ** (Duy: "ok chạy thử đi", "ok đưa lên máy chủ", "đợi bên ventek đưa dữ liệu khách trước"). Chạy cả bộ test trên PostgreSQL 17 tạm (thư mục nháp, không cài vào máy): `tests/test_chay_tat_ca.py` có chế độ `CRM_PG_THU=postgresql+psycopg://...` (mỗi tệp test 1 CSDL riêng, ép qua `CRM_DB_EP` ở `app/config.py`). Lần 1: 33/36 qua — 3 test công việc lệch 7 giờ vì PostgreSQL trả giờ theo múi giờ máy (máy chủ = giờ VN) -> `app/db.py` ép mọi kết nối PostgreSQL `timezone=UTC` (giống SQLite). Lần 2: cả bộ qua. Gói máy chủ `may_chu/` theo mẫu bảng điều khiển sàn: `dua_len_may_chu.py` (chỉ gửi code ĐÃ COMMIT qua git archive, không gửi khoá / dữ liệu) + `cai.sh` (sudo: PostgreSQL gói Ubuntu, CSDL `crm` đăng nhập socket không mật khẩu, user hệ thống `crm`, /srv/kho/apps/crm 0750, web chỉ 127.0.0.1:8095 + chặn quyền systemd, lần đầu hỏi tài khoản Quản trị, CSDL TRỐNG không nhập khách) + `sao_luu.sh` (02:30: pg_dump + tệp đính kèm, giữ 7 ngày / 4 tuần / 6 tháng, tự đọc lại bản dump, lỗi -> Telegram) + `HUONG_DAN_MAY_CHU.md`; Duy bấm `CAI_CRM_MAY_CHU.bat`, thêm crm.tahico.vn trên Cloudflare. Câu hỏi gộp Lượt 1–5: `CAU_HOI_CHO_DUY.md` (25 câu).

- [x] **09/12/2026 Lượt 6A (bản 0.7.7) — Kết nối: cổng NHẬN tổng đài + Chatwoot** (Duy: "cứ cài vào đến lúc cần nối thì nó dễ"; "đừng động gì vào omicall với getfly crm"). `app/cong_noi.py`, bảng `cong_noi` + `nhan_noi`, kênh khách mới "chatwoot". CRM CHỈ NHẬN (webhook `POST /api/noi/<loai>/<mã>`, không đăng nhập / không X-CRM, mã bí mật chỉ lưu sha256, sai mã / tắt -> 404); không có mật khẩu, không gọi sang tổng đài / Chatwoot / Getfly. Mặc định TẮT, chỉ Nhóm Admin (Cài đặt → Kết nối): Tạo / Đổi mã (hiện 1 lần), Bật / Tắt, máy lẻ -> nhân viên, Gửi thử (chạy thật rồi huỷ, không ghi), Nhật ký nhận 500 dòng / cổng (dữ liệu nguyên văn). Tổng đài: đọc mềm nhiều tên ô (chưa có tài liệu dạng dữ liệu thật), khớp SĐT khách + người liên hệ -> trao đổi Cuộc gọi (gọi được / nhỡ, thời lượng, ghi âm, người theo máy lẻ) -> báo cáo Telesales tự có số gọi; bỏ sự kiện chưa kết thúc + trùng mã cuộc gọi; số lạ chỉ ghi nhật ký; gọi vào nhỡ -> chuông `goi_nho`. Chatwoot: tin khách (bỏ tin nhân viên / ghi chú / sự kiện khác) -> khách theo mã Chatwoot -> SĐT -> email, chưa có -> Hộp chờ (tắt được); 1 trao đổi / hội thoại / ngày + link hội thoại + chuông `tin_nhan`. Lỗi xử lý -> trả 200, ghi "lỗi cuối". Khoá chỉ-đọc OmiCall / Getfly: Duy tự mở hẹp cho D:\CRM (vẫn chặn địa chỉ API + mọi thư viện gửi ra ngoài; đã thử: viết lệnh gửi sang OmiCall trong D:\CRM vẫn bị chặn, ngoài D:\CRM vẫn khoá như cũ). Test `tests/test_cong_noi_luot6a.py` (SQLite + PostgreSQL), Edge 2 cỡ `tests/thu_giao_dien_luot6.py`; tài liệu `tai_lieu/HUONG_DAN_LUOT_6.md`; máy chủ: nối tổng đài cần Access Bypass `/api/noi/*` (HUONG_DAN_MAY_CHU.md). Câu hỏi 36–37.

- [x] **09/12/2026 bản 0.7.8 — Nút Sáng / Tối** (Duy: "làm cái nút chọn sáng/ tối"; trước đó CRM chỉ tự theo chế độ của máy). Nút ở thanh trên (cạnh chuông) + góc trang đăng nhập: Tự động (theo máy) → Sáng → Tối, nhớ trên từng trình duyệt (localStorage `crm_giao_dien`), đặt `data-theme` trên <html> (CSS đã có sẵn bộ màu tối); thêm `color-scheme` để ô nhập / thanh cuộn đúng màu. Edge 2 cỡ: đổi 3 nấc, tải lại vẫn nhớ, sau đăng nhập vẫn giữ (`tests/thu_giao_dien_luot6.py`). Tài liệu HUONG_DAN_LUOT_6 mục 7.

- [x] **10/12/2026 bản 0.7.9 — Giống phần mềm cũ cho nhân viên quen tay** (Duy: "làm như này có giống với getfly crm ko để nhân viên thao tác quen"; đối chiếu ảnh khảo sát 03/11 + 02/12 với CRM: danh sách khách, chi tiết khách, form tạo khách, công việc, đơn hàng, trang chủ, bộ lọc, cơ hội). Sửa: hàng lọc khách theo thứ tự cũ (Tìm → Bộ lọc nâng cao → Bộ lọc đã lưu → Nhóm → Người phụ trách → Thời gian → Nguồn); chip mối quan hệ trước, Mới cập nhật / Đừng quên / Sinh nhật cố định bên phải; nút "Cột" → "⚙ Tùy chỉnh"; ô tìm "Tìm tên, sđt khách hàng"; trang khách: "Hoàn thiện hồ sơ", "Tổng số tương tác", "Giá trị đơn hàng"; form: "Tên khách hàng/Doanh nghiệp", nút Lưu và thêm KH khác / Thêm mới thêm ở DƯỚI form; Công việc: tab "Lịch" → "Lịch hẹn"; biểu tượng 🖥️ không còn hiện ô vuông. Cố ý giữ khác (Hộp chờ, tab con trên cùng, trang chủ theo việc) ghi ở tai_lieu/HUONG_DAN_KHAC_PHAN_MEM_CU.md (1 trang cho nhân viên). Chưa làm: ô "Thống kê đơn hàng" ở trang chủ như cũ (hỏi Duy, câu 38–39). Edge 3 bộ thử đạt.

- [x] **10/12/2026 — Sửa 2 lỗi nặng của phiên kiểm thử độc lập** (Duy: "sửa nhưng phải xem phiên trước có cố tình không"; xem `BAO_CAO_KIEM_THU.md` KT-01, KT-07). Đã xem mã + ghi chú: phiên trước CỐ Ý cho 1 người làm 2 công ty ("giữ mật khẩu cũ"), nhưng KHÔNG cố ý cho công ty này đổi mật khẩu / họ tên / email / SĐT của người đó -> đó là lỗi thật.
  - **KT-01** (`app/cai_dat.py` `luu_nguoi_dung`): người còn làm ở công ty khác -> Quản trị công ty này chỉ sửa nhóm quyền / phòng ban / chức vụ / máy lẻ / nghỉ việc; đổi mật khẩu, họ tên, giới tính, email, SĐT -> 403 (chính họ tự đổi). Giao diện gửi lại nguyên form (giá trị không đổi) vẫn lưu được. Giữ nguyên tính năng "thêm người đã có ở công ty kia" (Duy chưa quyết bỏ).
  - **KT-07** (`app/don_hang.py` `khoa_don`, dùng ở duyệt / hoàn thành / huỷ / sửa đơn + `app/thanh_toan.py` thu / huỷ phiếu): khoá dòng đơn rồi đọc lại bản mới nhất (`refresh(with_for_update)`) -> 8 người bấm cùng lúc chỉ 1 lần thành công (trước: thu 8.000.000đ trên đơn 1.000.000đ, PostgreSQL). SQLite không đổi.
  - Test mới `tests/test_sua_loi_kiem_thu_10_12.py` (KT-07 chỉ chạy thật trên PostgreSQL: `CRM_PG_THU=...`).
- [x] **10/12/2026 bản 0.8.0 — Sửa nốt các lỗi của phiên kiểm thử** (Duy: "sửa hết các lỗi, nhớ check lại xem code có cố ý không"). Từng lỗi đã đọc mã + ghi chú để xem có chủ đích không — chi tiết ở `BAO_CAO_KIEM_THU.md` (mục "ĐÃ SỬA" dưới từng lỗi):
  - **Cố ý nhưng có mặt trái → giữ ý, vá mặt trái:** khoá đăng nhập 5 lần / 15 phút (KT-02: nay theo tên + địa chỉ, thêm trần theo tên / địa chỉ); sao lưu cùng máy (KT-17: chưa làm); "Chỉ xem" được ghi chú (KT-16: Duy chốt giữ, chỉ sửa chữ mô tả); kiểm trùng SĐT hiện người phụ trách + Kế toán thấy SĐT cơ hội (Duy chốt giữ).
  - **Sót, không cố ý → sửa:** KT-03 (đổi / đặt lại mật khẩu đá phiên khác), KT-04 (tên giả cũng băm), KT-05, KT-06 (Secure theo X-Forwarded-Proto), KT-08 (500 → 400: `app/main.py` 3 bộ xử lý + vá `khach.py`, `cong_viec.py`, `chien_dich.py`, `san_pham.py`), KT-09 (độ dài khách theo cột CSDL, ghi chú ≤ 20.000), KT-10 (zip bomb: `excel_khach._doc_tep`), KT-11 (`app/excel_an_toan.py` dùng cho xuất sản phẩm + báo cáo), KT-12 (thêm đuôi macro / mã), KT-13 (giới hạn đoán mã cổng nối), KT-14 (lời chào), KT-15 (chữ "phần mềm cũ").
  - Địa chỉ người dùng nay lấy từ tiêu đề Cloudflare khi kết nối đến từ chính máy chủ (`bao_mat.ip_khach`) — cột "IP cuối" ở bảng người dùng cũng đúng địa chỉ thật.
  - Test mới `tests/test_sua_loi_kiem_thu_10_12b.py` (40 kiểm tra). Mã nguồn đã đưa lên GitHub riêng tư `lienhe-oss/crm-tahicoventek` (chỉ mã, không dữ liệu).
- [x] **10/12/2026 bản 0.8.1 — Đăng ký tài khoản ở trang đăng nhập, chờ Quản trị duyệt** (Duy: "làm cái phần đăng ký được không, chọn tahico hay ventek";
  Duy chọn cách "chờ Quản trị duyệt").
  - Trang đăng nhập có dòng "Chưa có tài khoản? Đăng ký" → chọn công ty (VENTEK / TAHICO), điền tên đăng nhập, họ tên, mật khẩu → gửi. Người gửi
    CHƯA vào được và chưa thấy dữ liệu nào; Quản trị công ty đã chọn thấy khung "Yêu cầu đăng ký chờ duyệt" ở Cài đặt → Người dùng, bấm Duyệt (chọn
    phòng ban, chức vụ, nhóm quyền) hoặc Từ chối. Duyệt = mới tạo tài khoản thật. Quản trị không cấp được nhóm quyền cao hơn mình.
  - Rút bài học từ KT-01 / KT-04: trả lời giống hệt nhau dù tên đăng nhập đã có hay chưa (không dò được tên), không nối vào tài khoản có sẵn, tối đa 5 yêu cầu / giờ / địa chỉ,
    tối đa 200 yêu cầu chờ / công ty. Tắt hẳn bằng biến `CRM_DANG_KY=0`. Trang vẫn nằm sau Cloudflare Access trên máy chủ.
  - Mã: `app/dang_ky.py`, bảng `YeuCauDangKy` (tự tạo), 5 đường dẫn `/api/dang-ky...`, `static/app.js`. Test `tests/test_dang_ky_10_12.py` (39 kiểm tra) +
    thử giao diện Edge máy tính + điện thoại `tests/thu_giao_dien_dang_ky.py` (ảnh ở `tai_lieu/anh/kiem_thu/dang_ky/`). Thử giao diện bắt được 2 lỗi và đã sửa:
    bấm "Về trang đăng nhập" từ trang đăng ký không hiện gì; danh sách chức vụ trong hộp Duyệt bị rỗng.
- [x] **10/12/2026 bản 0.8.2 — Kiểm thử vòng 2 (Duy: "cứ tìm hết lỗi đi rồi sửa xong đẩy 1 thể")**. Kiểm: báo giá, luật thu hồi, luật nhắc, đăng ký mới, tranh nhau trên PostgreSQL.
  - **Chia cơ hội đồng thời (lỗi thật, nặng nhất vòng này):** chiến dịch "chia đều", 8 cơ hội tạo cùng lúc → cả 8 dồn cho 1 người; "chia theo lượt" → 1 người nhận 3, người khác 1. Nay khoá dòng chiến dịch
    trong lúc chọn người (`app/chia.py`, `FOR NO KEY UPDATE` — dùng khoá thường sẽ chết khoá với khoá ngoại). Thử lại: mỗi người đúng 2.
  - **Đăng ký (lỗi của chính em, sửa ngay):** người ở địa chỉ khác gửi lại cùng tên đang chờ duyệt thì GHI ĐÈ cả mật khẩu → kẻ lạ chiếm tên của người thật. Nay chỉ ghi đè từ đúng địa chỉ cũ.
    Hai Quản trị bấm Duyệt cùng lúc → lỗi 500 ở người thứ hai; nay khoá yêu cầu, chỉ 1 người thắng.
  - **Lỗi 500 → 400:** `thu_ve` (luật thu hồi), `dieu_kien` / `giao_cho` (luật nhắc), `co_hoi_id` / `chien_dich_id` (báo giá) khi gửi mảng / đối tượng. Thêm lưới an toàn chung cho TypeError dạng "int() argument" / "unhashable".
  - Báo giá: bấm Duyệt đồng thời khoá dòng (đỡ nhật ký lặp). Tạo đơn từ cùng 1 báo giá cùng lúc: thử 6 người → chỉ 1 đơn (đã đạt sẵn).
  - 2 test cũ hỏng vì ngày giờ cố định (`test_cong_viec_luot2g`, `test_co_hoi_luot3e`) đã sửa: đóng băng đồng hồ / hạn việc luôn ở tương lai.
  - Test: `tests/kiem_thu/t13_bao_gia_luat_dang_ky.py` (1.326 yêu cầu lạ, 0 lỗi 500), `t14_tranh_nhau_pg.py` (PostgreSQL, 9 kiểm tra), thêm vào `test_dang_ky_10_12.py` + `test_sua_loi_kiem_thu_10_12b.py`.

### Đề xuất thứ tự phần còn lại Đợt 1 (02/12, CHƯA code — chờ Duy duyệt; nên chờ cả biên bản anh Tuấn)
Ước công sức = số ngày làm (Duy + Claude), thô; thật thường ×1,5.
1. **Bộ lọc nâng cao + lưu bộ lọc + chọn cột** (~2–3 ngày). Getfly: lọc là phần dùng "Nhiều" nhất sau hồ sơ khách. Không cần
   ai duyệt thêm.
2. **Đưa lên máy chủ** (~3–4 ngày, có 1 phần Duy tự chạy lệnh sudo). Chỉ sau bước này nhân viên mới dùng thử được. Cần chú chốt
   tên miền + danh sách người dùng. Kế hoạch bên dưới.
3. **Xem kéo thả theo mối quan hệ** (~1–2 ngày). Dễ, nhưng ít gấp hơn lọc.
4. **Nhập khách từ Excel** (~2–3 ngày: khớp cột, chuẩn hoá SĐT, báo trùng trước khi nhập, chạy thử không ghi). VENTEK chưa có
   danh sách cũ -> làm khi có file + được duyệt nhập khách thật.

### Kế hoạch đưa lên máy chủ (CHỈ LÀ KẾ HOẠCH — không tự cài)
- Docker compose 2 phần: `postgres` (ghim phiên bản, ổ dữ liệu riêng, KHÔNG mở cổng ra ngoài) + `crm` (uvicorn, chỉ nghe
  127.0.0.1). `.env` chỉ nằm trên máy chủ (mật khẩu CSDL, `CRM_HTTPS=1`), không commit.
- Trước khi cho ai dùng: chạy toàn bộ test với `CRM_DB=postgresql+psycopg://...` trỏ vào 1 CSDL thử (chưa từng chạy trên
  PostgreSQL; chỗ dễ lệch: tìm chữ có dấu / không phân biệt hoa thường, ngày giờ có múi giờ, mã khách tự tăng khi 2 người tạo cùng lúc).
- Truy cập: Cloudflare Tunnel `crm.tahico.vn` + Cloudflare Access (danh sách email) + tài khoản CRM từng người.
- Sao lưu: 1h sáng `pg_dump -Fc` -> thư mục sao lưu -> restic (máy chủ đang có), giữ 7 ngày + 4 tuần + 6 tháng; báo lỗi nếu
  sao lưu hỏng. **Thử khôi phục** vào 1 CSDL tạm ngay lần đầu và mỗi tháng 1 lần (đếm số khách khớp).
- Cập nhật phiên bản: kéo git trên máy chủ -> sao lưu trước -> khởi động lại; giữ bản cũ để quay lại.
