# Đặc tả Lượt 0 — Nền: phân quyền, phòng ban, người dùng (05/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 2. Nguồn Getfly: lượt 1 mục 1.1–1.5 (`quan_tri\anh\l1_q01..`), xem bù A1 (17 nhóm quyền), A2 (cây phòng ban).
Duy bảo "làm theo thứ tự" (05/12) -> làm luôn, chỗ chưa chắc ghi ở mục 6 để duyệt sau.

## 1. Nhóm quyền thay 4 vai trò cố định
- Bảng **Nhóm quyền** mỗi công ty: tên, nhóm cha (chỉ để xếp cây), mô tả, ô tích quyền. 1 người = 1 nhóm quyền **mỗi công ty**.
- **7 cột như Getfly**: Truy cập · Thêm mới · Chỉnh sửa · Xóa · Duyệt · Thanh toán · Xem tất cả. Dòng nào chỉ có ô ở cột có nghĩa.
  Dòng 1 ô (Merge, Download…) dùng cột Truy cập.
- Dòng quyền Lượt 0 (đúng thứ tự Getfly, chỉ phân hệ đã có; lượt sau thêm dòng):

| Dòng | Ô | Ghi chú |
|---|---|---|
| Quản lý phòng ban | T Th S X | |
| Quản lý người dùng | T Th S X | |
| Quản lý quyền | T Th S X | |
| CRM → Cài đặt CRM | T S | danh mục khách, quy tắc mã |
| CRM → Dùng chung → **Khách hàng** | T Th S X A | A = xem tất cả; không A = chỉ khách mình |
| ⤷ Xóa hẳn khách hàng | 1 ô | ở CRM: xem + khôi phục thùng rác (chưa có xoá vĩnh viễn) |
| ⤷ Merge khách hàng | 1 ô | gộp khách |
| ⤷ **Chuyển người phụ trách** | 1 ô | **Getfly không có dòng này** — thêm để nhân viên không tự đẩy khách cho người khác |
| Download khách hàng | 1 ô | nút xuất làm ở Lượt 1 |
| **Import khách hàng** | 1 ô | Getfly thiếu dòng này — thêm; nút nhập làm ở Lượt 1 |
| Khách hàng của phòng ban trực thuộc | T S X | xem / sửa / xoá khách của người trong **phòng mình + các phòng con** |
| Thống kê → Khách hàng | T A | báo cáo làm ở Lượt 5 |

- **3 mức xem khách** như Getfly: của mình (phụ trách + được thêm làm người liên quan + Hộp chờ) → phòng ban trực thuộc → tất cả.
- **Nhóm Admin** khoá: đủ mọi quyền, không sửa / xoá được, phải luôn còn ≥ 1 người đang dùng.
- **Chống leo quyền** (Getfly không có): người không ở Nhóm Admin chỉ được gán / sửa nhóm có quyền **nằm trong quyền của chính mình**.
  Không tự đổi nhóm của mình, không tự cho mình nghỉ.
- **Cảnh báo đỏ** khi tên nhóm có chữ "chỉ xem" mà tích Thêm / Sửa / Xoá / Duyệt / Thanh toán / Quản lý… (lỗi thấy ở Getfly TAHICO).
- Đổi quyền ghi nhật ký (ô nào bật / tắt, ai đổi, lúc nào).
- Nhóm mặc định tạo sẵn: Nhóm Admin · Ban Giám Đốc · Sales Admin · Trưởng nhóm kinh doanh · Nhân viên kinh doanh · Kế toán · Kho ·
  Kỹ thuật · Marketing · Chỉ xem. Quyền khách mỗi nhóm lấy theo Getfly TAHICO (xem bù A1), vd Kế toán = Truy cập + Xem tất cả (chỉ đọc),
  Nhân viên kinh doanh = T Th S (chỉ khách mình).

## 2. Phòng ban (cây nhiều cấp)
- Ô: Tên phòng ban* · Trực thuộc · Địa chỉ · Thành phố · Điện thoại · Mô tả · **Trưởng phòng** · **Chức vụ** (danh sách riêng từng phòng).
  Bỏ Fax, Tài liệu đính kèm, tab Chấm công.
- Xem 2 kiểu: **Danh sách thụt lề** (mặc định) và **Sơ đồ** (như Getfly).
- Không cho: chọn phòng con làm cha (vòng lặp), xoá phòng còn người hoặc còn phòng con.
- Mặc định công ty mới: BAN GIÁM ĐỐC → P. KINH DOANH (Team Bán lẻ, Team Thương mại điện tử, Team CSKH) · P. MARKETING · P. KẾ TOÁN ·
  KHO - VẬN · P. KỸ THUẬT · P. HÀNH CHÍNH NHÂN SỰ. (Tạm theo TAHICO rút gọn; Quản trị tự sửa.)

## 3. Người dùng
- Bảng như Getfly: # · Tên đăng nhập · Họ và tên · Email · Phòng ban · Máy lẻ · Mã tiếp thị liên kết (UC0001) · Nhóm quyền · Lần đăng nhập cuối (giờ + IP).
  Lọc: Chọn phòng ban · Đang sử dụng / Đã nghỉ · Thêm mới.
- Form đúng thứ tự Getfly: Tên đăng nhập* · Họ đệm* · Tên* · Mật khẩu* · Nhập lại mật khẩu* · Giới tính* · Phòng ban* · Chức vụ* · Email ·
  Di động · Máy lẻ OmiCall · Nhóm quyền*. **Bỏ ảnh đại diện và mật khẩu máy lẻ** (chưa nối OmiCall; không lưu mật khẩu máy lẻ dạng đọc được).
- Người đã có ở công ty kia: gõ đúng tên đăng nhập -> chỉ thêm vào công ty này, giữ mật khẩu cũ.
- **Cho nghỉ việc** (Getfly không có): chọn người nhận -> toàn bộ khách đang phụ trách chuyển sang người nhận (ghi nhật ký từng khách) ->
  khoá đăng nhập công ty này; tên vẫn còn trong lịch sử. "Cho làm lại" mở khoá.

## 4. Cấu hình hệ thống
- **Quy tắc sinh mã khách**: tiền tố (mặc định KH) + dấu ngăn (mặc định "/") -> `KH/2026/000001` giống Getfly (0.1.0 là `KH-2026-000001`).
- **Cơ chế lưu SĐT**: luôn chuẩn hoá (+84 -> 0, bỏ dấu cách / chấm, tự thêm số 0) — chỉ hiện để biết, không tắt.

## 5. Kỹ thuật
- Bảng mới `nhom_quyen`; `thanh_vien` bỏ `vai_tro`, thêm nhóm quyền / chức vụ / máy lẻ / mã tiếp thị / ngày nghỉ; `bo_phan`, `nguoi_dung`,
  `cong_ty` thêm cột. Khởi động tự thêm cột còn thiếu vào CSDL cũ (chưa có CSDL thật nào — `du_lieu\` trống).
- Mọi kiểm quyền ở máy chủ (giao diện chỉ ẩn nút cho gọn).

## 6. Chỗ chưa chắc — chờ Duy / chú
1. Dòng "Chuyển người phụ trách" Getfly không có (Getfly cho ai sửa được khách là đổi được Sales Owner). Thêm để an toàn. Bỏ thì báo.
2. Nhóm Kế toán mặc định **xem được tất cả khách (chỉ đọc)** như Getfly TAHICO; bản 0.1.0 cấm Kế toán / Kho xem khách. Chú chốt ở DAC_TA_CHO_CHU mục 2.
3. Phòng ban + nhóm quyền mặc định là tạm (theo TAHICO), Quản trị tự sửa trong Cài đặt cho đúng VENTEK (05/12 Duy: anh Tuấn là người ngoài công ty, không chờ).
