# Kế hoạch đầy đủ CRM VENTEK — làm theo Getfly (02/12/2026)

Người soạn: Claude Code. **CHƯA CODE.** Duy bảo "chạy" lượt nào thì mới làm lượt đó.
Mã việc chú: N03-01 / N03-02. Nhật ký thay đổi vẫn ghi ở `KE_HOACH.md`.

---

## 0. Nguyên tắc

1. **Bám sát Getfly**: menu, tên màn hình, tên ô, thứ tự ô, các tab, nút, cách lọc, giống như nhân viên đang thấy ở Getfly
   (để sau này TAHICO chuyển sang không bỡ ngỡ). Không chép logo, hình, màu, mã của Getfly.
2. **Không chép lỗi của Getfly.** Chỗ Getfly đang làm sai / chắp vá (ghi ở mục 9), CRM mới làm cho đúng nhưng **giữ chỗ đặt và tên gọi quen**.
3. **VENTEK trước.** Mọi danh mục (trạng thái khách, nguồn, nhóm, phòng ban…) làm sẵn chỗ cho Quản trị tự thêm. Danh mục mặc định
   lấy theo TAHICO rút gọn cho tới khi anh Tuấn gửi danh mục của VENTEK.
4. **Nhiều công ty từ đầu**: VENTEK và TAHICO tách hẳn dữ liệu (đã có ở 0.1.0).
5. **An toàn dữ liệu**: xoá = thùng rác; xoá hẳn chỉ người có quyền; mọi thay đổi ghi nhật ký (ai, lúc nào, trước / sau);
   mỗi đêm sao lưu và thử khôi phục mỗi tháng (khi lên máy chủ).
6. **Mỗi lượt làm đủ 5 bước rồi mới sang lượt sau** (mục 8): đặc tả ngắn, Duy duyệt, code, tự soát lỗi, Duy dùng thử.
7. Getfly chỉ đọc. Không ghi gì vào Getfly. Không nhập khách thật khi chưa được duyệt. Dữ liệu khách chỉ gửi AI không lưu dữ liệu.

Nguồn đã khảo sát (đủ, không cần khảo sát thêm cho VENTEK):
- `D:\9router + 2ndbrain\_getfly\BAO_CAO_KHAO_SAT_GETFLY.md` (03/11, tài khoản thường, có trang chi tiết khách / đơn / báo giá / việc / chiến dịch)
- `D:\9router + 2ndbrain\_getfly\quan_tri\BAO_CAO_KHAO_SAT_GETFLY_QUAN_TRI_LUOT1..5.md` + `_BU.md` (02/12, quản trị, 227 ảnh trong `quan_tri\anh\`)

---

## 1. Hiện trạng bản 0.1.0 so với Getfly

| Đã có ở 0.1.0 | Khác Getfly, phải sửa cho giống |
|---|---|
| Đăng nhập, 1 người nhiều công ty | — |
| **4 vai trò cố định** (Quản trị / Trưởng bộ phận / Nhân viên / Kế toán–Kho) | Getfly dùng **Nhóm quyền** + bảng ô tích 7 cột (Truy cập · Thêm · Sửa · Xoá · Duyệt · Thanh toán · Xem tất cả) → làm lại theo Getfly (Lượt 0) |
| Bộ phận phẳng (9 bộ phận) | Getfly: **cây phòng ban** nhiều cấp + chức vụ theo phòng ban |
| "Giai đoạn" khách (8 cái) | Getfly gọi **Mối quan hệ**, có màu + **Số ngày đừng quên** + mô tả |
| Nguồn, nhóm khách, trường riêng (6 kiểu) | Getfly có 9 kiểu trường, ô "Ẩn khi thêm / sửa", độ rộng cột, chọn nhiều; tên hiển thị lệch (Nhóm KH ↔ Mô hình hoạt động) |
| Danh sách khách: tìm, lọc nguồn / nhóm / người phụ trách, nút đếm theo giai đoạn | Thiếu: Bộ lọc 4 tab, Bộ lọc đã lưu, Tùy chỉnh cột, lọc thời gian, nút Mới cập nhật / Đừng quên / Sinh nhật, sửa nhanh trong ô, số dòng / trang |
| Trang khách: tóm tắt trái + trao đổi theo khung mẫu + nhật ký | Thiếu: % hoàn thiện hồ sơ, 3 chỉ số (Liên hệ lần cuối, Tổng tương tác, Giá trị đơn), tab Lịch hẹn / Cơ hội / Giao dịch / Giới thiệu, người liên hệ |
| Thao tác hàng loạt, gộp khách, thùng rác, Hộp chờ (khách chưa có SĐT) | Getfly có 8 thao tác hàng loạt (mục 3.4). **Hộp chờ** Getfly không có, giữ lại vì tốt hơn |
| Chống trùng SĐT khi gõ | Giữ (Getfly không chặn, đang gộp tay) |
| Chưa có: công việc, chiến dịch / cơ hội, sản phẩm, báo giá, đơn, báo cáo, thông báo, nhập / xuất Excel, máy chủ | Lượt 2–5 |

Kết luận: phần khách của 0.1.0 dùng lại được khoảng 70% (cơ sở dữ liệu, chống trùng, nhật ký, thùng rác). Phải làm lại phần **quyền** và
**giao diện danh sách / form / trang chi tiết** cho giống Getfly.

---

## 2. LƯỢT 0 — Nền: quyền, phòng ban, người dùng, cài đặt chung (làm trước, mọi lượt sau dựa vào)

### 2.1 Phòng ban (Cài đặt → Quản lý phòng ban)
- Cây nhiều cấp, xem dạng **sơ đồ** như Getfly + dạng **danh sách thụt lề** (Getfly chỉ có sơ đồ, khó xem khi rộng).
- Form "Thêm mới phòng ban": tab **Thông tin** (Tên phòng ban*, Trực thuộc*, Địa chỉ, Thành phố, Điện thoại, Fax, Mô tả, Tài liệu đính kèm)
  · tab **Chức vụ** (chức vụ theo phòng ban) · tab **Nhân viên**. Bỏ tab Chấm công.
- Mỗi phòng có **Trưởng phòng** (dùng cho quyền "của phòng ban trực thuộc", báo cáo, KPI).

### 2.2 Người dùng (Cài đặt → Quản lý người dùng)
- Bảng: # · Tên đăng nhập · Họ và tên · Email · Phòng ban · Máy lẻ (OmiCall) · Mã tiếp thị liên kết (UC0001) · Nhóm quyền · Lần đăng nhập cuối (giờ + IP).
- Lọc: Chọn phòng ban · Đang sử dụng / Đã nghỉ · Thêm mới.
- Form (panel trượt phải, đúng thứ tự Getfly): Ảnh đại diện · Tên đăng nhập* · Họ đệm* · Tên* · Mật khẩu* · Nhập lại mật khẩu* · Giới tính* ·
  Phòng ban* · Chức vụ* · Email · Di động · Máy lẻ OmiCall · Mật khẩu máy lẻ · Nhóm quyền*.
- **Nhân viên nghỉ việc** (Getfly không có luồng riêng): nút "Cho nghỉ" → hỏi chuyển khách / cơ hội / việc đang mở cho ai → khoá đăng nhập,
  giữ tên trong lịch sử. (Chờ câu trả lời anh Tuấn, tạm làm như vậy.)

### 2.3 Nhóm quyền (Cài đặt → Phân quyền) — thay 4 vai trò cố định của 0.1.0
- Màn hình như Getfly: cột trái **cây nhóm quyền** (nhóm con kế thừa vị trí, không kế thừa quyền); bấm nhóm → phải "Thiết lập quyền":
  dòng "Người dùng trong nhóm" + bảng ô tích **7 cột: Truy cập · Thêm mới · Chỉnh sửa · Xóa · Duyệt · Thanh toán · Xem tất cả**.
- Dòng quyền theo đúng thứ tự Getfly, **chỉ giữ các phân hệ CRM mới có** (ẩn dòng của phân hệ chưa làm). Cho Lượt 1 cần:
  Quản lý phòng ban · Quản lý người dùng · Quản lý quyền · Cài đặt CRM · **Khách hàng** (T Th S X A) · Xóa hẳn khách hàng · Merge khách hàng ·
  Download khách hàng · Import khách hàng (Getfly thiếu dòng này, thêm) · Khách hàng của phòng ban trực thuộc (T S X) · Báo cáo → Khách hàng.
  Lượt sau thêm dòng: Quản lý công việc · Chiến dịch · Cơ hội · Báo giá · Đơn hàng bán (+ Duyệt, Thanh toán) · Sản phẩm · Chính sách giá · các báo cáo.
- **3 mức xem** như Getfly: của mình (mặc định) → của phòng ban trực thuộc (dòng riêng) → tất cả (cột Xem tất cả).
- Nhóm mặc định tạo sẵn (Quản trị sửa được): Nhóm Admin (đủ, không bỏ được) · Ban Giám Đốc · Sales Admin · Trưởng nhóm kinh doanh ·
  Nhân viên kinh doanh · Kế toán · Kho · Kỹ thuật · Marketing · **Chỉ xem** (Truy cập + Xem tất cả, không gì khác).
- **Sửa lỗi Getfly**: nhóm tên "Chỉ xem" mà quyền rộng (thấy ở TAHICO) → màn hình hiện cảnh báo đỏ khi nhóm có tên "chỉ xem" mà tích Thêm / Sửa / Xoá /
  Quản lý quyền; đổi quyền ghi nhật ký (ai đổi ô nào lúc nào).
- 1 người = 1 nhóm quyền **mỗi công ty** (VENTEK / TAHICO có thể khác nhau).

### 2.4 Cài đặt chung
- **Quy tắc sinh mã**: KH/YYYY/000001, DH……, BG……, HD……, SP……, CV…… (Getfly cho tự ghép đoạn mã; CRM mới: tiền tố + năm + số, sửa được tiền tố).
- **Cơ chế lưu SĐT**: tự thêm số 0, bỏ dấu cách / chấm, +84 → 0 (0.1.0 đã có).
- Mọi danh mục dạng bảng giống Getfly: ô Tìm kiếm · radio **Đang sử dụng / Đã xóa** · Thêm mới · cột Thao tác (bút, thùng rác).
- **Không cho xoá giá trị danh mục đang được dùng** bởi luật tự động (Getfly hỏng 2/5 luật thu hồi vì việc này); đổi tên thì luật vẫn chạy (dùng mã, không dùng tên).

### 2.5 Đưa lên máy chủ (làm cuối Lượt 1, khi Duy bảo) — kế hoạch giữ như `KE_HOACH.md` mục "Kế hoạch đưa lên máy chủ"
PostgreSQL + Docker, `crm.tahico.vn` qua Cloudflare Tunnel + Access, sao lưu mỗi đêm (restic), thử khôi phục mỗi tháng. Chạy toàn bộ test trên PostgreSQL trước khi cho ai dùng.

Ước: **4–6 ngày** (quyền là phần nặng nhất, phải test kỹ từng ô).

---

## 3. LƯỢT 1 — Khách hàng

### 3.1 Cài đặt khách (Cài đặt → Cấu hình CRM → Khách hàng; tab con như Getfly)
**Nhóm khách hàng | Nguồn khách hàng | Ngành kinh doanh | Mối quan hệ | Phân quyền | Mẫu trả lời nhanh** (bỏ Thiết lập điểm thưởng — chưa dùng).
- **Mối quan hệ**: cột # · Tên (+ mô tả) · Màu · **Số ngày đừng quên** · Người tạo / Ngày tạo · Người xoá. Form: Tên* · Số ngày đừng quên* · Màu · Mô tả.
  Mặc định (tạm, chờ VENTEK): Mới Tiếp Nhận (3) · Đang Xác Định Nhu Cầu (60) · Khách Hàng Mục Tiêu (14) · Khách Hàng Tiềm Năng (7) · Khách Hàng (90) ·
  Ngoài Tệp Mục Tiêu (120) · Dữ Liệu Không Hợp Lệ (365). Thêm (Getfly không có, chờ duyệt): **bắt buộc ghi lý do** khi chuyển sang Ngoài tệp / Không hợp lệ.
- **Nguồn khách hàng**: có **nguồn cha** (dạng cây, Getfly có). 1 khách nhiều nguồn như Getfly, nhưng có **nguồn đầu tiên** cố định (không bị ghi đè — sửa lỗi Getfly).
- **Ngành kinh doanh** (hiện trên form là "NHÓM KHÁCH HÀNG") và **Nhóm khách hàng** (hiện là "MÔ HÌNH HOẠT ĐỘNG"): giữ đúng tên hiển thị như Getfly.
- **Phân quyền**: công tắc "Cho phép người tạo được xem khách hàng" (Getfly có, đang tắt).
- **Mẫu trả lời nhanh**: Tiêu đề* + Nội dung* (khung mẫu ghi chăm sóc, 0.1.0 đã có "Chân dung & Rào cản / Kế hoạch nuôi dưỡng & HẸN").

### 3.2 Định nghĩa dữ liệu → Khách hàng (Cài đặt → Định nghĩa dữ liệu)
- Bảng # · Tên thuộc tính · Mã · Bắt buộc · Thao tác. Trường hệ thống chỉ sửa tên / bắt buộc / ẩn; trường tự tạo sửa + xoá.
- Form trường: Tên* · Mã (khoá) · **Bắt buộc** · **Ẩn khi thêm mới / sửa** · Độ rộng cột (1x = 100px) · Dạng dữ liệu* (9 dạng: Text Input, Numeric Input, Text Area,
  Checkbox, Select List (+ chọn nhiều), Label, Weblink, Datetime, Date).
- **Mỗi trường 1 mã riêng, không trùng** (Getfly dùng chung mã `ngay_mua_hang_gan_nhat` cho 3 trường khác nghĩa).
- Trường hệ thống theo thứ tự 47 trường Getfly (lượt 1 mục 2.1): Logo · Mã KH · Tên KH/DN* · SỐ ĐT · ĐỊA CHỈ · TỈNH/TP · Quốc gia · GIỚI TÍNH ·
  Sinh nhật/Ngày thành lập · MÃ SỐ THUẾ · EMAIL DN · Phường/Xã · Quận/Huyện · NGƯỜI TẠO · NGÀY TẠO · NGUỒN* · NHÓM KHÁCH HÀNG · MÔ HÌNH HOẠT ĐỘNG ·
  GHI CHÚ · MỐI QUAN HỆ* · SALES OWNER · NGƯỜI GIỚI THIỆU · Mã tiếp thị liên kết · LIÊN HỆ LẦN CUỐI · TRAO ĐỔI GẦN NHẤT · Tổng số tương tác ·
  SỐ ĐƠN HÀNG · GIÁ TRỊ · TỔNG DOANH THU · 7 ô người liên hệ chính · (Vĩ độ, Kinh độ — ẩn).
- Trường tự tạo TAHICO (Chất lượng Data, Nhu cầu khách quan tâm, Mảng bán hàng, Tình trạng hoạt động, ID tiktok, Loại KOC): **không tạo sẵn cho VENTEK**;
  chờ anh Tuấn nói VENTEK cần ô nào, Quản trị tự thêm.
- Địa giới: tỉnh / quận / phường theo danh mục mới sau sáp nhập 2025 (kiểm lại khi làm).

### 3.3 Form "Tạo khách hàng" (trang riêng, 3 cột, đúng thứ tự Getfly)
- **Cột 1 Thông tin khách hàng**: Ảnh · Tên KH/DN* · SỐ ĐT · ĐỊA CHỈ · TỈNH/TP · Quốc gia (mặc định Việt Nam) · GIỚI TÍNH · MÃ SỐ THUẾ · (trường tự tạo).
- **Cột 2 Người liên hệ** (nền xám, "Thêm người liên hệ" để thêm nhiều): Danh xưng | Tên | Chức vụ → Điện thoại | Email → Sinh nhật | Giới tính → Ghi chú →
  ô tích Nhận email + nút "Liên hệ chính".
- **Cột 3 Thông tin bổ sung**: NGUỒN* · NHÓM KHÁCH HÀNG · MÔ HÌNH HOẠT ĐỘNG · MỐI QUAN HỆ* (mặc định Mới Tiếp Nhận) · SALES OWNER (mặc định người tạo) ·
  NGƯỜI GIỚI THIỆU (chọn Khách hàng hoặc Người dùng).
- Nút: **Lưu và thêm KH khác** | **Thêm mới**. Thêm nút **Huỷ** (Getfly không có).
- **Chống trùng (tốt hơn Getfly)**: gõ SĐT (khách hoặc người liên hệ) / email / MST trùng → báo ngay "đã có khách X, Sales Y phụ trách", không cho tạo trùng;
  người không có quyền xem khách đó chỉ thấy tên + người phụ trách. Getfly để trùng rồi Admin gộp tay.
- Bắt buộc ĐỊA CHỈ như Getfly? → **Đề xuất không bắt buộc** (khách nhắn tin thường chưa có địa chỉ). Chờ duyệt.

### 3.4 Danh sách khách hàng (`Khách hàng → Danh sách khách hàng`)
- Thanh tab trên: **Danh sách khách hàng | Hành trình khách hàng | Tỷ lệ chuyển đổi** (Tỷ lệ chuyển đổi làm ở Lượt 5).
- Hàng lọc 1: ô "Tìm tên, sđt khách hàng" + **Bộ lọc** | **Bộ lọc đã lưu** | Chọn nhóm khách hàng | Chọn người phụ trách | thời gian (Tất cả / Hôm qua / Hôm nay /
  Tuần này / Tuần trước / Tháng này / Tháng trước / Quý này / Quý trước / Năm nay / Năm trước / Thời gian khác).
- Hàng lọc 2: **nút theo mối quan hệ** (Tất cả + từng MQH, màu + số đếm) + **Mới cập nhật | Đừng quên | Sinh nhật**.
  "Đừng quên" = quá **Số ngày đừng quên** của MQH mà không có tương tác.
- Phải: icon ↓ Tải xuống · icon ↑ Tải lên · **Thêm mới**.
- Bảng: ô chọn · # · cột theo **Tùy chỉnh** (chọn cột + thứ tự, nhớ theo từng người) · **vạch màu MQH** bên trái mỗi dòng · tên khách là link · SĐT bấm gọi (điện thoại) ·
  sắp xếp theo cột · **sửa nhanh trong ô** (nhấp đúp, Enter lưu, Esc huỷ; vẫn ghi nhật ký).
- Chân: < > · "Hiển thị 1 - 20 / Xem số lượng kết quả" · Tùy chỉnh · 20 / 50 / 100 / 200 / 500 / 1000 dòng.
- **Bộ lọc nâng cao** (4 tab như Getfly): **Khách hàng** (Đang sử dụng / Đã xóa, Mã KH, SĐT, Email, Địa chỉ, Sales owner, Người tạo, Sinh nhật, Thời gian tạo,
  Người giới thiệu, Liên hệ lần cuối, Giới tính, MQH, Nhóm, Nguồn, Số cuộc gọi…, Ghi chú) · **Người liên hệ** · **Thông tin mua hàng** (Số đơn, Tổng doanh thu, Giá trị,
  Tổng tương tác — toán tử so sánh) · **Tìm kiếm nâng cao** ("Thêm điều kiện lọc" — mọi trường kể cả tự tạo). Dưới: **Tạo bộ lọc** (tên + "Chia sẻ cho tất cả") ·
  Khôi phục mặc định · Áp dụng.
- **Thao tác hàng loạt** (tích chọn khách): Thêm cơ hội (Lượt 3) · Chỉ định nhóm khách hàng (giữ nhóm cũ / bỏ nhóm cũ) · Chỉ định nguồn (giữ / bỏ nguồn cũ) ·
  **Thay đổi người phụ trách** (ô tích "Xóa người phụ trách cũ khỏi danh sách người xem" + "Chuyển toàn bộ cơ hội đang phụ trách của người cũ sang người mới") ·
  **Thay đổi người xem** (thêm / chỉ những người này / loại bỏ / khôi phục mặc định) · Thay đổi mối quan hệ · Thêm lịch đi tuyến (Lượt 2) · (Đẩy cuộc gọi sang tổng đài — khi nối OmiCall).
  Mọi thao tác hàng loạt: hỏi xác nhận "Đổi N khách?" + ghi nhật ký + Quản trị hoàn tác được trong 24 giờ (Getfly không có).
- **Merge khách hàng** (gộp): chọn 2 khách → bảng so sánh từng ô, chọn giữ giá trị bên nào → trao đổi, cơ hội, đơn, việc của khách bị gộp chuyển hết sang khách giữ lại;
  khách bị gộp vào thùng rác kèm ghi "đã gộp vào KH…". Chỉ nhóm có quyền "Merge khách hàng".

### 3.5 Trang chi tiết khách (giống Getfly, khảo sát 03/11)
- **Khối trái**: ảnh, tên, **% Hoàn thiện hồ sơ**, SĐT, email · **MỐI QUAN HỆ ▼** (đổi ngay) · **Người phụ trách ▼** · **Người liên quan** (+ vai trò, nút +) ·
  3 chỉ số **Liên hệ lần cuối · Tổng số tương tác · Giá trị đơn hàng** · Nguồn, Người tạo, Ngày tạo, Đã mua (n lần), Lần mua gần nhất.
- **Thông tin chính / Thông tin khác**: các trường theo Định nghĩa dữ liệu, sửa tại chỗ.
- **Tab**: **Trao đổi** (soạn thảo, mẫu trả lời nhanh, hashtag, @nhắc tên → thông báo, đính kèm, ghim, lọc theo nhân viên; nhật ký tự động xen kẽ) ·
  **Giao dịch ▼** (Đơn hàng · Báo giá · Hợp đồng · Cuộc gọi · Tài liệu — có từ Lượt 4) · **Lịch hẹn** (Lượt 2) · **Cơ hội** (Lượt 3) · **Giới thiệu** · **Nhật ký thay đổi**.
  Bỏ: Circle, Email, SMS, Automation (chưa dùng).
- "**Liên hệ lần cuối**" cập nhật khi: ghi trao đổi, gọi điện (khi nối OmiCall), hoàn thành việc gắn khách, đổi MQH. (Getfly chỉ đổi MQH mới tính là chăm sóc.)

### 3.6 Hành trình khách hàng (kanban theo MQH)
Thẻ mỗi MQH (màu, tên, mô tả, **số khách + %**), nhóm MQH thành **thư mục / giai đoạn**, công tắc "Bật / Tắt chế độ kéo thả" (kéo thẻ MQH giữa thư mục — chỉ sắp xếp hiển thị).
Bấm thẻ → danh sách khách của MQH đó.

### 3.7 Nhập / xuất Excel khách
- **Nhập** 4 bước như Getfly: ① Chọn tập tin (+ **Tải file mẫu** do CRM sinh) → ② Xem trước → ③ **Kiểm tra dữ liệu** (báo dòng lỗi, SĐT trùng khách đã có, trùng ngay trong file) →
  ④ Kết quả (bảng "bị bỏ qua": Mã KH · Vị trí hàng · Lỗi). Tối đa 2000 dòng / 5 MB. Ô tích "Ghi đè dữ liệu nếu trùng" (trùng theo **SĐT** và mã KH).
  Chạy thử không ghi trước. **Không nhập khách thật khi chưa được duyệt.**
- **Xuất**: chỉ nhóm có quyền Download khách hàng; xuất đúng cột đang hiện + bộ lọc đang áp; **ghi nhật ký ai xuất, bao nhiêu dòng** (Getfly không ghi).
- File mẫu Getfly: chỉ cần khi chuyển TAHICO (để sau).

### 3.8 Hộp chờ (giữ của 0.1.0, Getfly không có)
Khách nhắn tin chưa cho SĐT vẫn lưu; có SĐT → thành khách chính; SĐT trùng → gộp vào khách cũ. Nối Chatwoot ở mục 7.

### 3.9 Luật tự động của khách (thay automation Getfly; làm màn hình riêng, đơn giản)
- **Luật thu hồi** (Cài đặt → Luật thu hồi): bảng **Mối quan hệ → Nhắc người phụ trách sau X → Thu hồi sau Y → Thu về đâu** (bỏ người phụ trách và đưa vào hàng chờ chia /
  giao 1 người cố định / về trưởng nhóm). Mặc định **TẮT**, Quản trị bật từng dòng.
  Mẫu theo 5 luật TAHICO: Mới Tiếp Nhận nhắc 15 phút / thu 60 phút · Đang Xác Định Nhu Cầu 1 ngày / 2 ngày · Không hợp lệ 1 ngày / 3 ngày → người lọc data · …
  Đo "đã chăm sóc" = có trao đổi / cuộc gọi / việc hoàn thành / đổi MQH (Getfly chỉ tính đổi MQH). Có **nhật ký chạy luật** (khách nào bị thu, lúc nào, vì sao).
- **Đừng quên**: theo Số ngày đừng quên của MQH (nút lọc + thông báo tuần cho người phụ trách).

Ước Lượt 1: **8–12 ngày** (danh sách + bộ lọc + cột: 3; form + định nghĩa dữ liệu: 2; trang chi tiết: 2; hàng loạt + gộp: 1–2; nhập / xuất: 2; luật thu hồi: 1–2).

---

## 4. LƯỢT 2 — Công việc + Lịch hẹn

### 4.1 Cài đặt công việc
- **Loại công việc** (bảng tên + mã, Đang sử dụng / Đã xóa). **Không để mã lệch nghĩa** (Getfly đổi tên "Xử lý sự cố" nhưng giữ mã EMAIL).
  Gộp "nhãn công việc" + "loại công việc" thành **1 danh mục Loại công việc có bộ phận sở hữu** (Getfly có 2 cách phân loại song song, TAHICO dùng lẫn).
- **Mẫu trả lời nhanh** cho công việc.
- **Quy trình mẫu** (Mẫu quy trình công việc): nhóm quy trình · danh sách bước, mỗi bước có người làm mặc định **theo vai trò / phòng ban**
  (vd "Bán hàng lắp đặt": Duyệt phiếu xuất kho — Kế toán → Kế toán xuất hàng → In đơn và xuất kho — Kho → Kỹ thuật kiểm tra → Giao hàng — Kho →
  Kỹ thuật thực hiện → Kinh doanh xác nhận). Áp mẫu → tạo việc cha + việc con.

### 4.2 Menu Công việc: Dashboard · Dự án · Timeline · Lịch hẹn · Báo cáo
- **Dashboard**: "Công việc của tôi" (tab Hôm nay · Chậm tiến độ · Sắp tới · Hoàn thành) · Công việc quan trọng · Thống kê 4 số · Hành động (Thêm công việc / quy trình mẫu / dự án) ·
  lịch 7 ngày.
- **Timeline**: Tìm + Bộ lọc · **Tất cả / Của tôi** · nhóm **Hôm nay / Quá hạn / Sắp tới / Hoàn thành** · cột Công việc (người làm, số bình luận) · Mức độ · Dự án · Thời gian ·
  **Tiến độ** (chữ + thanh %, vạch đỏ khi quá hạn). Bộ lọc 2 tab như Getfly (Thời gian thực hiện / tạo · Mã · Loại · Người giao · Phòng ban · Người làm · Mức độ · Sao đánh giá ·
  Trạng thái · Quan trọng · theo khách: tên / nhóm / MQH / nguồn).
- **Dự án** (thư mục → dự án, dự án riêng tư có ổ khoá): Tên · Mã · Thời gian · Mô tả · Người phụ trách · Người tham gia · Đính kèm.
- **Lịch hẹn** = công việc xem dạng lịch **Tháng / Tuần / Ngày / Danh sách** (không phải đối tượng riêng, như Getfly). Google Calendar: để sau.

### 4.3 Form "Thêm mới Công việc" (trang riêng, 2 cột, đúng thứ tự Getfly)
Trái: Tên công việc (255 ký tự) · **Thời gian thực hiện** (từ → đến, mặc định bây giờ → +1 giờ) · Dự án · Dự kiến hoàn thành | Mức độ (Khẩn cấp / Cao / Trung bình / Thấp) ·
Nội dung · Người thực hiện (mặc định người tạo) · Người liên quan · **Khách hàng liên quan**.
Phải: Loại công việc · Màu (7 màu) · Mã (tự sinh) · Khối lượng · Đính kèm. Thêm nút **Huỷ** (Getfly không có).

### 4.4 Chi tiết công việc
Trạng thái **Mới giao → Đang thực hiện → Chờ xác nhận → Đã hoàn thành** (hoặc **Hủy**); "Chậm tiến độ" tự tính khi quá giờ kết thúc.
**Đánh giá sao** khi xác nhận hoàn thành. Tab **Trao đổi** (+ nhật ký) · **Thông tin** · **Khách hàng liên quan** · **Công việc con** · **Công việc liên quan**.
Hoàn thành việc gắn khách → cập nhật "Liên hệ lần cuối" của khách.

### 4.5 Lịch đi tuyến
Thao tác hàng loạt ở danh sách khách (như Getfly): chọn khách → T2…CN · Tuần 1…5 · Ngày bắt đầu / kết thúc → tạo việc lặp lại cho người phụ trách.
Thêm (Getfly không có): màn hình danh sách lịch đi tuyến để xem / huỷ.

### 4.6 Luật nhắc chăm sóc (thay automation tạo việc của Getfly)
Màn hình "Luật nhắc chăm sóc": khi nào (MQH X + không liên hệ N ngày / chưa mua lại N ngày / báo giá chưa thành đơn N ngày / đơn mới tạo) → tạo việc gì, cho ai (vai trò:
người phụ trách khách / người tạo đơn…), hạn bao lâu.
**Chống trùng**: khách đã có việc nhắc chưa xong thì không tạo thêm (Getfly tạo lặp mỗi ngày → 367 việc quá hạn ở 1 tài khoản).
**Kiểm tra biến khi lưu** (Getfly để lọt `{{at.e_account_name}}` ra tên việc). Nhật ký chạy luật.

Ước Lượt 2: **6–9 ngày**.

---

## 5. LƯỢT 3 — Chiến dịch + Cơ hội + chia khách

### 5.1 Danh sách chiến dịch (Marketing → Chiến dịch)
Lọc Tên · Người tạo · Đang sử dụng · thời gian · sắp xếp. Bảng # · Tên (mã CDxxxx + mô tả) · Ngày tạo · Người phụ trách · Số cơ hội mới trong tháng · Tổng số khách.

### 5.2 Thêm chiến dịch — 4 bước như Getfly
① **Thông tin**: Tên · Mã · Thời gian chờ để đăng ký cơ hội mới (giây) · Cho phép trùng cơ hội (Có / Không) · Mô tả.
② **Cài đặt**: Người quản lý · Người tham gia (Tất cả / Phòng ban / Nhân viên) · "Cho phép người tham gia xem toàn bộ cơ hội" · Khi thành công / thất bại → tạo cơ hội ở chiến dịch khác ·
Ẩn thông tin · **Lý do thất bại** · **Cách chia**: Chia đều số lượng / **Chia theo lượt** / Chia theo % (bảng nhân viên + "Nhận cơ hội tự động") + **"Ưu tiên chia cho người phụ trách khách hàng"**.
  Thêm (Getfly không có): ô tích **"Khi chia cơ hội thì đặt luôn người phụ trách khách hàng"** (thay automation "GÁN NPT" phải viết 1 nhánh / nhân viên).
③ **Các bước xử lý cơ hội** (mặc định 4: Thông tin khách hàng · Tiếp cận · Gặp mặt và chăm sóc · Chốt sales) + trạng thái **Thành công / Thất bại thật** riêng.
④ **Khách hàng và mục tiêu**: thêm tay / tự thêm từ danh sách (không tương tác N ngày, không đặt hàng N ngày) / theo nhóm / tỉnh / người phụ trách / từ đơn có sản phẩm X.

### 5.3 Trong 1 chiến dịch
Tab **Cơ hội | Khách hàng** · Thêm cơ hội · Tìm · Bộ lọc · **Tôi / Tất cả / Chưa có** · **Kanban / Danh sách**. Kanban: cột = bước, tiêu đề "Tên bước - tổng tiền" + số cơ hội;
thẻ: tên cơ hội + % xác suất; kéo thả giữa cột. Hộp **"Cơ hội thành công"** (Thành công & tạo đơn hàng · Số tiền · số ngày) · **"Trộn cơ hội"** (chia tay N cơ hội cho các nhân viên) ·
Sao chép chiến dịch. Hàng loạt: Chuyển người phụ trách · Sao chép · Xoá · Đổi trạng thái · Thêm công việc.

### 5.4 Cơ hội
Form: Khách hàng* · Người liên hệ · Email · SĐT · Tên cơ hội · Nội dung · Chiến dịch · Trạng thái (bước) · Người phụ trách · Xác suất % · Doanh thu dự kiến · Nguồn · Chi tiết nguồn · Đính kèm.
Menu **Cơ hội** (toàn hệ thống): lọc Trạng thái · Người phụ trách · Chiến dịch · Người tạo; cột Tên · Thời gian đăng ký · Người phụ trách · Trạng thái · Nguồn · Chiến dịch · Doanh thu dự kiến.

### 5.5 Sửa các chỗ TAHICO đang chắp vá
- **Không cần tạo chiến dịch mới mỗi tháng**: chiến dịch / hàng chờ cố định, xem theo tháng bằng bộ lọc ngày (TAHICO sửa tay automation hằng tháng, quên là đơn rơi tháng cũ).
- **Thất bại là trạng thái thật** có lý do chuẩn (dùng chung danh mục); "chuyển người lên đơn" là thao tác chuyển phụ trách, không phải lý do thất bại.
- **Bàn giao khách** dùng thao tác hàng loạt "Thay đổi người phụ trách" (không đi đường vòng qua chiến dịch "Chuyển data A qua B").
- Luật **Đổi MQH theo sự kiện**: cơ hội thành công / có đơn đầu tiên → MQH = Khách Hàng (Getfly làm bằng automation "lọc Data … Chốt").

Ước Lượt 3: **7–10 ngày**.

---

## 6. LƯỢT 4 — Sản phẩm, báo giá, đơn hàng, thanh toán, hợp đồng, mẫu in

### 6.1 Sản phẩm (Bán hàng → Sản Phẩm)
- Tab Tất cả · Mới · Hết hàng · Đã xóa. Cột Tồn kho (khi nối MISA) · Tên (ảnh + mô tả ngắn) · Mã · Giá bán lẻ.
- Form: Mã* · Tên* · Danh mục · Đơn vị · Thương hiệu · Xuất xứ · Mô tả ngắn · Mô tả · **Giá bán lẻ / bán buôn / online / giá mua** (+ chiết khấu) · VAT · Sản phẩm dịch vụ · Trọng lượng · Ảnh.
- **Danh mục sạch** (Getfly của TAHICO đang bẩn): Danh mục (cây) · Thương hiệu · Xuất xứ (quốc gia) · Đơn vị tính tách riêng, không cho gõ thương hiệu vào xuất xứ.
- Nguồn sản phẩm VENTEK: 54 SKU đã có (`B02_BANG_SKU_VENTEK_MAU.xlsx`) hoặc lấy từ MISA eShop — chờ chốt.

### 6.2 Báo giá (Bán hàng → Báo giá)
Tab Tất cả · Chờ duyệt · Đã duyệt · Đã tạo đơn hàng · Chưa tạo đơn hàng · Đã xóa. Form: khách (+ Thêm nhanh khách hàng) · Mã · **Lần báo giá** · Ngày tạo · Ngày kết thúc · Người thực hiện ·
Chính sách bán hàng · Mô tả · Nội dung · bảng sản phẩm (Mã · Tên · ĐVT · Tồn kho · SL · Đơn giá · CK · VAT · Thành tiền) · phí vận chuyển / CK / VAT / phí lắp đặt · Tổng.
Nút **Tạo đơn hàng từ báo giá**. Luật nhắc báo giá chưa thành đơn (mục 4.6).

### 6.3 Đơn hàng bán (Bán hàng → Bán hàng)
- **9 tab**: Tất cả · Chờ duyệt · Đã duyệt · Đã hủy · Chưa thanh toán · Đã thanh toán · Đã hoàn thành · Đã thu trong kỳ · Kỳ thanh toán (2 trục: duyệt và thanh toán).
- Form đúng thứ tự Getfly: Thông tin khách hàng (tìm + Thêm nhanh) → Thông tin đơn (Mã · Ngày đặt · **Người thực hiện*** · **Nguồn đơn hàng*** · Mã vận đơn · Địa chỉ giao · Chiến dịch ·
  Hợp đồng · Báo giá · Chính sách bán hàng) → Đính kèm → Thông tin bổ trợ (trường tự tạo) → Sản phẩm (+ quét mã vạch) → Quà tặng → Giao hàng (Tự giao / Đối tác) → Điều khoản →
  Thanh toán (Phương thức* · phí VC · CK · VAT · phí lắp đặt · Tổng cộng) → **Kỳ thanh toán**. Nút Lưu và thêm ĐH khác · Thêm mới.
- Chi tiết đơn: Sao chép · Hủy bỏ · **Thanh toán** · In · cột phải "Quy trình xử lý đơn hàng" (Tạo → Duyệt) · Kỳ thanh toán · **Lịch sử thanh toán** · Trao đổi.
- **Sửa lỗi Getfly**: mỗi khoản thu **trừ vào kỳ thanh toán** tương ứng (Getfly để kỳ 100% vẫn "Chưa thanh toán"); tuỳ chọn **"Người tạo không được tự duyệt đơn mình"**
  (TAHICO Sales tự duyệt trong 1 phút); đơn từ web có **tài khoản "Hệ thống"** + luật gán người (không đứng tên giám đốc, không bỏ trống).
- **Nguồn đơn hàng** là danh mục riêng (khác nguồn khách), khoá: luật tự động không được tạo nguồn mới.
- Đơn duyệt / thanh toán → cập nhật Số đơn · Giá trị · Tổng doanh thu · Lần mua gần nhất trên khách.
- **Phạm vi VENTEK chờ chú chốt** (DAC_TA_CHO_CHU mục 7.1): VENTEK chủ yếu bán sàn hay lên đơn trực tiếp → quyết định làm sâu tới đâu.

### 6.4 Hợp đồng bán (làm nhẹ)
TAHICO chỉ dùng hợp đồng để **in giấy tờ** (HĐ kinh tế, biên bản giao nhận / nghiệm thu), tiền theo dõi trên đơn. CRM mới: hợp đồng = **mẫu in sinh từ đơn / báo giá**,
chọn **pháp nhân bên B (TAHICO / VENTEK)** (Getfly cố định TAHICO). Tab trạng thái + gia hạn: để sau nếu cần.

### 6.5 Chính sách giá / tặng quà
TAHICO gần như không dùng → **để sau**, chỉ làm nếu anh Tuấn nói VENTEK cần giá sỉ theo bậc số lượng.

### 6.6 Mẫu in
Báo giá · Đơn hàng bán · Phiếu thu · Hợp đồng / biên bản. Có logo + thông tin pháp nhân, xem trước rồi in / PDF.

### 6.7 Quy trình duyệt (Cài đặt → Cấu hình CRM → Quy trình duyệt)
Công tắc: dùng duyệt Đơn hàng · dùng duyệt Báo giá · Không cho sửa đơn đã duyệt · Không cho sửa báo giá đã duyệt. Ai duyệt = cột **Duyệt** trong bảng quyền.

Ước Lượt 4: **10–14 ngày** (đơn + thanh toán là phần dễ sai nhất, test kỹ tiền).

---

## 7. LƯỢT 5 — Báo cáo, Trang chủ, thông báo, KPI

### 7.1 Báo cáo (menu Báo cáo, mỗi báo cáo 1 trang, thanh tab ngang như Getfly)
Làm theo thứ tự ưu tiên:
1. **Báo cáo Telesales** (sát nhu cầu quản lý Sales nhất): theo người phụ trách — Khách hàng · Gọi điện (Đã gọi / Gọi thành công / Gọi nhỡ / Chưa gọi) · Lịch hẹn (Đã đặt / Hoàn thành / Chưa có) ·
   Đơn hàng (Đơn · Giá trị · Đã thu · Công nợ · Chưa có đơn), mỗi ô số + %. Lọc 8 ô (Thời gian tạo KH / gọi / tạo đơn / có lịch hẹn…). Phần gọi điện cần nối OmiCall.
2. **Báo cáo Khách hàng**: Tổng quan (tăng trưởng, theo MQH, phân bổ MQH theo nhân viên / phòng ban) · **Tỷ lệ chuyển đổi** (phễu 5 bước: KH mới → Tương tác → Hoạt động → Đơn hàng → Doanh thu) ·
   Chân dung khách hàng · Chu kỳ khách hàng (mất bao lâu đổi MQH) · Thời gian mua hàng.
3. **Báo cáo Nhân viên / Phòng ban**: Tổng quan (Mục tiêu · Doanh số · Doanh thu · Đã thu) · Thống kê tổng hợp (KH phụ trách · Tìm mới · Tương tác · Đơn · Doanh thu) ·
   Báo cáo công việc (**kế hoạch tạo trước kỳ vs phát sinh**) · Khách hàng tạo mới.
4. **Báo cáo Công việc**: Tổng quan (mức độ, chậm tiến độ, chưa có người làm, theo phòng ban + sao trung bình) · Thống kê theo trạng thái · theo khối lượng.
5. **Báo cáo Sản phẩm**: Doanh số / Doanh thu · Top 5 · biến động so kỳ trước · bảng SP bán trong kỳ.
6. **Báo cáo Chiến dịch**: Tổng quan (cơ hội × bước) · Nhân viên (Doanh thu · Đăng ký · Thành công · Thất bại).
Không làm: Phản hồi, Optin form, Support Ticket, Affiliate 2 cấp (TAHICO đều không dùng) — làm khi có người cần.
Mọi báo cáo **tôn trọng quyền xem** (của mình / phòng ban / tất cả); nút tải Excel theo quyền.

### 7.2 Trang chủ
Trái: thẻ người dùng + Truy cập nhanh (Tạo công việc · KPI cá nhân). Giữa: **Việc hôm nay + khách Đừng quên + khách mới được chia** (thay Bảng tin mạng nội bộ — TAHICO dùng Zalo trao đổi;
Bảng tin làm sau nếu cần). **Người bán hàng xuất sắc** (Bán hàng → tab đầu): doanh thu cá nhân / công ty tháng này, kỷ lục, top 3, bảng xếp hạng.

### 7.3 Thông báo (chuông)
Tab **Quan trọng · Khách hàng · Công việc · Tất cả**; mỗi dòng "LOẠI: tiêu đề" + nội dung + thời gian + ✓ đã đọc; Đọc tất cả; Xem danh sách thông báo.
Sinh ra từ: @nhắc tên · giao việc · việc sắp / quá hạn · được chia khách / cơ hội · đơn chờ duyệt / được duyệt · luật thu hồi / nhắc.
**Cài đặt thông báo theo người** (tắt loại nào) + **gom thông báo** (TAHICO có 10.000+ chưa đọc vì việc rác → không ai đọc).

### 7.4 KPI
TAHICO không dùng (tháng 12 mọi phòng "Chưa có KPI"). Chỉ làm **Mục tiêu doanh số theo tháng** cho từng người / phòng (để báo cáo "Mục tiêu vs Doanh số"). KPI nhiều chỉ tiêu: để sau.

Ước Lượt 5: **8–12 ngày**.

---

## 8. Cách làm và soát lỗi mỗi lượt (5 bước)

1. **Đặc tả ngắn** (1–2 trang): màn hình nào, ô nào, theo ảnh Getfly nào (`quan_tri\anh\...`), chỗ nào khác Getfly và vì sao. Duy duyệt.
2. **Code** trên laptop, dữ liệu bịa.
3. **Tự soát lỗi**:
   - Test tự động cho từng luật (quyền xem từng mức, chống trùng, tiền / kỳ thanh toán, luật thu hồi / nhắc không tạo trùng…).
   - Thử giao diện thật bằng Edge ở 2 cỡ màn hình (máy tính + điện thoại), 0 lỗi JS.
   - **Đặt ảnh CRM cạnh ảnh Getfly** cùng màn hình, soát thứ tự ô / tên / nút.
   - **Thử như nhân viên**: đăng nhập từng nhóm quyền (Sales, Trưởng nhóm, Kế toán, Chỉ xem), làm việc hằng ngày, kiểm thấy đúng / không thấy đúng.
   - Thử trên PostgreSQL (từ khi lên máy chủ).
4. Ghi `KE_HOACH.md` mục `[x]` + bảng tiến độ chung (N03-xx) + commit trên máy (không push khi Duy chưa bảo).
5. **Duy (và 1–2 nhân viên VENTEK) dùng thử** trên máy chủ; lỗi ghi lại, sửa xong mới sang lượt sau.

Thứ tự: **Lượt 0 → 1 → (lên máy chủ, VENTEK bắt đầu dùng khách) → 2 → 3 → 4 → 5.**
Nối ngoài (mục 10) chen vào khi lượt liên quan xong.

---

## 9. Lỗi / chỗ chắp vá ở Getfly TAHICO — CRM mới KHÔNG lặp lại

| # | Getfly đang | CRM mới |
|---|---|---|
| 1 | 2/5 luật thu hồi hỏng vì trạng thái bị xoá / đổi | Không cho xoá giá trị đang được luật dùng; luật tham chiếu bằng mã |
| 2 | Automation tạo việc dùng sai biến → hàng trăm việc tên `{{at.e_account_name}}`; tạo lặp mỗi ngày (367 việc quá hạn) | Kiểm biến khi lưu; không tạo việc nhắc khi việc cũ chưa xong |
| 3 | Chuông 10.000+ thông báo chưa đọc | Gom thông báo, người dùng tắt được loại không cần |
| 4 | "Chăm sóc" chỉ tính khi đổi MQH | Tính cả trao đổi, cuộc gọi, việc hoàn thành |
| 5 | Tạo chiến dịch + sửa tay automation mỗi tháng | Chiến dịch / hàng chờ cố định, lọc theo ngày |
| 6 | Automation ghi đè nguồn khách, sinh nguồn rác ("chuyển auto 02", "[SẼ XOÁ]…") | Nguồn đầu tiên cố định; danh mục nguồn khoá |
| 7 | Bước kanban "thất bại" tự đặt thay trạng thái Thất bại thật → báo cáo thắng / thua sai | Thành công / Thất bại là trạng thái riêng, lý do chuẩn |
| 8 | Sales tự tạo + tự duyệt đơn trong 1 phút | Tuỳ chọn cấm tự duyệt |
| 9 | Thu tiền không trừ vào kỳ thanh toán | Khoản thu gắn kỳ |
| 10 | Đơn web không người thực hiện, đứng tên giám đốc; giám đốc đứng tên ~22.800 khách | Tài khoản "Hệ thống" + hàng chờ chia |
| 11 | 3 trường khác nghĩa dùng chung 1 mã | Mỗi trường 1 mã |
| 12 | Danh mục sản phẩm bẩn (thương hiệu ở 3 chỗ, ĐVT "Đài Loan", mô tả HTML thô, giá 0) | Danh mục tách rõ, dọn khi nhập |
| 13 | Nhóm quyền tên "Chỉ xem" nhưng quyền rộng (2 người) | Cảnh báo khi tên và quyền lệch; nhật ký đổi quyền |
| 14 | Hợp đồng bên B cố định TAHICO | Chọn pháp nhân |
| 15 | Loại công việc đổi tên giữ mã cũ (EMAIL = Xử lý sự cố); nhãn và loại song song | 1 danh mục Loại công việc |
| 16 | Không có Huỷ trên form; gộp khách trùng làm tay | Có Huỷ; chống trùng khi gõ |

**Việc Duy nên tự xem trên Getfly ngay (không liên quan CRM mới):** 2 người trong nhóm "Chỉ xem ~ khảo sát AI" dưới Nhóm Admin có quyền quản lý phân quyền;
automation "CSKH dự án" đang bật và tạo việc rác hằng ngày.

---

## 10. Nối với phần mềm khác (sau khi lượt liên quan xong)

| Nối | Sau lượt | Ghi chú |
|---|---|---|
| **Chatwoot** (Facebook / Instagram / Zalo) → Hộp chờ / khách | 1 | Đã chừa chỗ mã kênh. Zalo OA VENTEK chưa có (Getfly chỉ có OA TAHICO) |
| **OmiCall** (tổng đài): lịch sử gọi + ghi âm vào khách, bấm gọi | 1–2 | Cần cho báo cáo Telesales. Chỉ đọc từ OmiCall trước (luật OmiCall chỉ đọc) |
| **Website / sàn** → đơn vào hàng chờ chia | 3–4 | VENTEK: Shopee / TikTok / web? Chờ anh Tuấn |
| **MISA eShop / AMIS**: đơn → kho / kế toán, tồn kho về CRM | 4 (Đợt 5) | Chờ chú chốt + hỏi MISA |
| **ZNS** | sau | Chỉ khi có mẫu được duyệt |
| **Getfly → CRM** (chuyển TAHICO: ~49.600 khách + trao đổi + báo giá + đơn) | khi VENTEK ổn | Chỉ đọc Getfly; cần file mẫu / API; làm riêng, có chạy thử |

---

## 11. KHÔNG làm (Getfly có, TAHICO không dùng hoặc đã có phần mềm khác)
Email / SMS marketing · Landing page · Optin form · Support Ticket · Circle (khách chấm sao) · Chat nội bộ · Bảng tin mạng nội bộ (để sau) · Điểm thưởng / tích điểm ·
Affiliate 2 cấp (giữ Người giới thiệu 1 cấp) · Mua hàng / đơn mua / hợp đồng mua · Kho / quỹ / phiếu chi / tạm ứng lương (MISA làm) · Hóa đơn điện tử · Giao vận tự động ·
Biến thể sản phẩm · Google Calendar · AI của Getfly (Autofly). Ai cần cái nào thì báo, thêm vào lượt sau.

---

## 12. Còn chờ người khác (không chặn việc bắt đầu)

**Câu hỏi nghiệp vụ VENTEK** (05/12 Duy: anh Tuấn là người NGOÀI công ty — không chờ anh Tuấn; hỏi chú / người quản lý VENTEK khi cần, còn lại
làm theo mặc định + Quản trị tự sửa trong Cài đặt). Phiếu cũ `HOP_ANH_TUAN.md`:
1. Khách VENTEK đi qua những trạng thái nào; mỗi trạng thái bao lâu thì nhắc / thu hồi.
2. Khách từ đâu tới (sàn nào, Facebook, Zalo, TikTok, giới thiệu, đại lý…).
3. VENTEK có những ai, phòng / nhóm nào, ai được xem khách của ai, ai duyệt đơn.
4. Cần thêm ô thông tin gì cho khách (như TAHICO có Nhu cầu, Mảng bán hàng…).
5. Lên đơn trực tiếp hay chủ yếu bán sàn; có thanh toán nhiều đợt không; có cần hợp đồng / báo giá in không.
6. **Hiện nhân viên VENTEK có dùng Getfly của TAHICO không?** (Getfly TAHICO có MQH "KOC Ventek", chiến dịch "Quản lý hành trình KOC Ventek",
   "Chính sách bán hàng Ventek") — nếu có thì phải tính chuyển phần dữ liệu đó sang và nhân viên đã quen Getfly.
7. Sale nghỉ việc thì khách chuyển thế nào; gộp khách trùng ai được làm.

**Chú** — 7 việc ở `DAC_TA_CHO_CHU.md` mục 7 (phạm vi đợt 4–5, quyền xem, VENTEK/TAHICO thấy khách nhau không, MISA, danh sách người dùng, tên miền, danh sách khách cũ).

**Duy** — có muốn đưa mã CRM lên GitHub riêng tư không (hiện chỉ lưu trên máy).

---

## 13. Ước tổng

| Lượt | Nội dung | Ngày làm (thô) |
|---|---|---|
| 0 | Quyền kiểu Getfly, phòng ban, người dùng, cài đặt chung | 4–6 |
| 1 | Khách hàng đầy đủ + nhập / xuất + luật thu hồi | 8–12 |
| — | Lên máy chủ, VENTEK dùng thử khách | 3–4 |
| 2 | Công việc + lịch hẹn + luật nhắc | 6–9 |
| 3 | Chiến dịch + cơ hội + chia | 7–10 |
| 4 | Sản phẩm, báo giá, đơn, thanh toán, mẫu in | 10–14 |
| 5 | Báo cáo, trang chủ, thông báo | 8–12 |
| | **Tổng** | **~46–67 ngày làm** (thực tế thường ×1,5) |

VENTEK dùng được phần khách sau Lượt 0 + 1 + lên máy chủ (~15–22 ngày làm).

Khi Duy bảo "chạy Lượt N": Claude viết đặc tả ngắn Lượt N (bước 1 mục 8) → Duy duyệt → làm.
