# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 0: ĐĂNG NHẬP, PHÂN QUYỀN, NGƯỜI DÙNG, PHÒNG BAN

> Bản 0.2.0 · cập nhật 05/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ nằm trong thư mục `anh/luot0/` (dữ liệu thử, không phải khách thật).
> Dấu ⚙ = phần dành cho **Quản trị** (người được giao quản lý người dùng / phân quyền). Nhân viên bình thường chỉ cần đọc mục 1–2.

---

## 1. Đăng nhập, đổi mật khẩu, đổi công ty

1. Mở địa chỉ CRM bộ phận Quản trị gửi → gõ **Tên đăng nhập** + **Mật khẩu** → **Đăng nhập**.
2. Gõ sai mật khẩu 5 lần liền → tài khoản tạm khoá **15 phút** (chống người lạ dò mật khẩu). Đợi rồi thử lại, hoặc nhờ Quản trị đặt lại mật khẩu.
3. **Đổi mật khẩu**: bấm tên mình ở góc phải trên → nhập mật khẩu cũ + mật khẩu mới (ít nhất 8 ký tự) → **Đổi mật khẩu**.
4. **Đăng xuất**: bấm tên mình → **Đăng xuất**. Dùng máy chung thì luôn đăng xuất khi xong.
5. Người làm cho **2 công ty** (VENTEK và TAHICO) thấy ô chọn công ty ở góc phải trên. Khách 2 công ty **tách riêng hoàn toàn**:
   đang ở VENTEK thì chỉ thấy khách VENTEK.

## 2. Mình thấy được những gì? (nhóm quyền)

Mỗi người thuộc **1 nhóm quyền** ở mỗi công ty. Nhóm quyền quyết định thấy / làm được gì. Có 3 mức xem khách:

| Mức | Thấy khách nào |
|---|---|
| **Của mình** | Khách mình phụ trách + khách mình được thêm làm "người liên quan" + Hộp chờ (khách nhắn tin chưa có SĐT) |
| **Phòng ban trực thuộc** | Thêm khách của mọi người trong **phòng mình và các phòng con** (vd trưởng P. Kinh doanh thấy khách của Team Bán lẻ, Team TMĐT, Team CSKH) |
| **Xem tất cả** | Mọi khách của công ty |

Thấy khách **không có nghĩa là sửa được**: vd Kế toán xem được hết nhưng không sửa, không xoá.
Nút nào mình không có quyền thì **không hiện**. Muốn thêm quyền → báo bộ phận Quản trị.

Nhóm có sẵn khi tạo công ty (Quản trị sửa lại cho đúng thực tế công ty):

| Nhóm | Làm được gì với khách (tóm tắt) |
|---|---|
| Nhóm Admin | Tất cả. Không sửa / xoá được nhóm này |
| Ban Giám Đốc | Xem + sửa + xoá mọi khách, gộp, chuyển, xuất / nhập; xem người dùng, phòng ban |
| Sales Admin | Quản lý data khách cả công ty: chia / chuyển khách, gộp trùng, sửa danh mục khách |
| Trưởng nhóm kinh doanh | Khách của phòng mình + phòng con: xem, sửa, chuyển người phụ trách, gộp |
| Nhân viên kinh doanh | Chỉ khách của mình: thêm, xem, sửa. **Không** tự chuyển khách cho người khác, **không** xoá |
| Kế toán | Xem tất cả khách, chỉ đọc |
| Kỹ thuật | Xem tất cả khách, chỉ đọc (để đi lắp / sửa) |
| Kho | Chỉ khách của mình (phần đơn hàng làm sau) |
| Marketing | Chưa vào phần khách |
| Chỉ xem | Xem tất cả khách, chỉ đọc |

---

## 3. ⚙ Phân quyền (Cài đặt → Phân quyền)

![Phân quyền](anh/luot0/may_tinh_6_phan_quyen.png)

- **Bên trái**: cây nhóm quyền, số bên phải = số người đang dùng. Dấu **!** đỏ = nhóm có cảnh báo.
- **Bên phải**: bảng ô tích. Mỗi dòng là 1 chức năng, mỗi cột là 1 việc:
  **Truy cập** (vào xem được) · **Thêm mới** · **Chỉnh sửa** · **Xóa** · **Duyệt** · **Thanh toán** · **Xem tất cả**.
  Dòng nào chỉ có vài ô là vì các cột khác không có nghĩa với chức năng đó.
- Các dòng quan trọng:
  - **Khách hàng**: không tích "Xem tất cả" = chỉ thấy khách của mình.
  - **Khách hàng của phòng ban trực thuộc**: tích Truy cập = thấy khách của phòng mình + phòng con; tích Sửa / Xoá = sửa / xoá được khách đó.
  - **Chuyển người phụ trách khách hàng**: không tích = nhân viên không tự đẩy khách cho người khác.
  - **Xóa hẳn khách hàng**: xem Thùng rác + khôi phục khách đã xoá.
  - **Merge khách hàng**: gộp 2 hồ sơ trùng.

**Sửa quyền 1 nhóm**: bấm tên nhóm bên trái → tích / bỏ tích → **Lưu thay đổi** → CRM hiện danh sách ô bật / tắt để soát → **Lưu thay đổi** lần nữa.
Người trong nhóm đổi quyền **ngay lập tức**. Mọi lần đổi đều ghi nhật ký (ai đổi, ô nào).

![Xác nhận trước khi lưu quyền](anh/luot0/may_tinh_6_phan_quyen_xac_nhan.png)

**Thêm nhóm**: **+ Thêm** → tên nhóm, nhóm cha (chỉ để xếp cây cho gọn), có thể **chép ô quyền từ nhóm có sẵn** rồi sửa.
**Xoá nhóm**: chỉ xoá được khi không còn ai trong nhóm (kể cả người đã nghỉ).

**Luật an toàn (CRM tự chặn)**:
- Người không ở Nhóm Admin **không gán được quyền lớn hơn quyền của chính mình**, không sửa nhóm có quyền lớn hơn mình,
  không đổi mật khẩu của người có quyền lớn hơn mình.
- Không ai tự sửa quyền nhóm của chính mình, tự đổi nhóm, tự khoá hay tự cho mình nghỉ.
- Luôn phải còn **ít nhất 1 người** trong Nhóm Admin.
- Nhóm có tên "chỉ xem" mà lại tích quyền thêm / sửa / xoá / quản lý → **cảnh báo đỏ** để soát lại.

## 4. ⚙ Người dùng (Cài đặt → Người dùng)

![Danh sách người dùng](anh/luot0/may_tinh_7_nguoi_dung.png)

- Lọc: ô tìm (tên, tên đăng nhập, email) · **Chọn phòng ban** (gồm cả phòng con) · **Đang sử dụng / Đã nghỉ – khoá**.
- Cột **Lần đăng nhập cuối**: giờ + địa chỉ máy đăng nhập lần cuối.

**Thêm người dùng**: **+ Thêm mới** → điền các ô có dấu <span style="color:red">*</span>:
Tên đăng nhập (chữ thường không dấu, số, dấu . _ -; ít nhất 3 ký tự) · Họ đệm · Tên · Mật khẩu + Nhập lại (ít nhất 8 ký tự) · Giới tính ·
Phòng ban · Chức vụ (lấy theo danh sách chức vụ của phòng đã chọn) · Nhóm quyền. Email, Di động, Máy lẻ tổng đài không bắt buộc.
Mỗi người được cấp **mã tiếp thị liên kết** tự động (UC0001, UC0002…).

![Form thêm người dùng](anh/luot0/may_tinh_7_form_nguoi_dung.png)

- Người **đã có tài khoản ở công ty kia** (vd đang làm TAHICO, nay làm thêm VENTEK): chỉ gõ đúng tên đăng nhập + phòng ban + chức vụ + nhóm quyền,
  người đó dùng mật khẩu cũ.
- **Sửa**: bấm vào dòng người dùng. Ô "Đặt lại mật khẩu" để trống = giữ mật khẩu cũ.

### Cho nghỉ việc

Bấm vào người dùng → **Cho nghỉ việc** → CRM báo người này đang phụ trách bao nhiêu khách → **chọn người nhận** → **Cho nghỉ việc**.

![Cho nghỉ việc](anh/luot0/may_tinh_7_nghi_viec.png)

- Toàn bộ khách đang phụ trách chuyển sang người nhận; trên từng khách ghi dòng "Đổi người phụ trách … (người cũ nghỉ việc)".
- Tài khoản bị khoá **ngay**; tên vẫn giữ trong lịch sử trao đổi / nhật ký. Nếu người này là trưởng phòng thì phòng bỏ trống trưởng phòng.
- Đi làm lại: lọc **Đã nghỉ – khoá** → bấm người đó → **Cho làm lại** (khách đã chuyển đi không tự quay về).

## 5. ⚙ Phòng ban (Cài đặt → Phòng ban)

Phòng ban nhiều cấp (phòng → phòng con → nhóm). Xem 2 kiểu: **Danh sách** (thụt lề theo cấp) và **Sơ đồ**.

![Sơ đồ phòng ban](anh/luot0/may_tinh_8_so_do.png)

- **+ Thêm mới** hoặc bấm vào phòng để sửa: Tên phòng ban* · Trực thuộc · Trưởng phòng · Địa chỉ · Thành phố · Điện thoại ·
  **Chức vụ trong phòng** (mỗi dòng 1 chức vụ — hiện ra khi thêm người dùng vào phòng) · Mô tả · Thứ tự.
- Phòng ban quyết định mức xem "phòng ban trực thuộc": xếp đúng phòng thì trưởng phòng mới thấy đúng khách của nhân viên mình.
- Không xoá được phòng còn người (kể cả người đã nghỉ) hoặc còn phòng con. Không chọn được phòng con làm phòng cấp trên (tránh vòng lặp).
- Khi tạo công ty, CRM tạo sẵn: BAN GIÁM ĐỐC → P. KINH DOANH (Team Bán lẻ, Team Thương mại điện tử, Team CSKH), P. MARKETING, P. KẾ TOÁN,
  KHO - VẬN, P. KỸ THUẬT, P. HÀNH CHÍNH NHÂN SỰ. **Quản trị sửa lại cho đúng công ty mình.**

## 6. ⚙ Cấu hình hệ thống (Cài đặt → Cấu hình hệ thống)

![Cấu hình hệ thống](anh/luot0/may_tinh_9_he_thong.png)

- **Quy tắc sinh mã khách hàng**: Tiền tố (mặc định KH) + Dấu ngăn (mặc định /) → mã dạng `KH/2026/000001`. Chỉ áp dụng cho khách thêm sau khi lưu.
- **Cơ chế lưu số điện thoại**: luôn chuẩn hoá (+84 912.345.678 → 0912345678) để 1 số điện thoại chỉ có 1 khách. Không tắt được.

## 7. Hỏi nhanh

| Hỏi | Trả lời |
|---|---|
| Không thấy menu Cài đặt? | Nhóm quyền của bạn không có quyền cài đặt nào — bình thường với nhân viên. |
| Không thấy khách đồng nghiệp? | Đúng thiết kế: nhân viên chỉ thấy khách của mình. Cần phối hợp → nhờ người phụ trách thêm bạn làm "người liên quan". |
| Báo "Không được gán / đặt quyền lớn hơn quyền của chính bạn"? | Bạn đang gán nhóm có quyền lớn hơn bạn. Nhờ người trong Nhóm Admin làm. |
| Báo "người cuối cùng trong Nhóm Admin"? | Phải thêm 1 Admin khác trước khi đổi nhóm / khoá người này. |
| Lỡ tích sai quyền? | Tích lại rồi Lưu. Nhật ký giữ lại lần đổi trước để đối chiếu. |

---
*Ghi chú cho người sửa tài liệu: mỗi lần CRM đổi cách dùng, sửa đúng mục ở trên + đổi số bản / ngày ở đầu file.*
