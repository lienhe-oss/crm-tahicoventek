# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 3: CHIẾN DỊCH + CƠ HỘI + CHIA KHÁCH

> Bản 0.5.0 · cập nhật 07/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot3/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 3 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Chiến dịch là gì?

**Chiến dịch** = 1 kế hoạch bán hàng thu nhỏ: khách mục tiêu, ai bán, bán theo những bước nào.

- Mỗi khách trong chiến dịch là 1 **cơ hội**. Mỗi cơ hội có 1 người phụ trách, đang ở 1 bước, và có kết quả **Thành công** hoặc **Thất bại**.
- Ví dụ cách dùng: hàng chờ lead Fanpage chia cho Sales gọi · pipeline bán hàng dự án · danh sách telesales gọi lại khách cũ.
- **Không cần tạo chiến dịch mới mỗi tháng.** Dùng 1 chiến dịch cố định, xem theo tháng bằng bộ lọc ngày.
  Phần mềm cũ phải tạo lại hằng tháng, quên là đơn rơi vào tháng cũ.

Menu: **Marketing → Chiến dịch**. Ai không có quyền "Chiến dịch" thì menu Marketing vẫn hiện "Sắp có".

## 2. Danh sách chiến dịch

![Danh sách chiến dịch](anh/luot3/may_tinh_55_ds_chien_dich.png)

- **Lọc**: tìm tên / mã · người tạo · **Đang sử dụng / Đã xoá** · thời gian tạo (Tháng này / Tháng trước / Năm nay / Khoảng ngày) · sắp xếp.
- **Bảng**: # · Tên chiến dịch (mã + vài dòng đầu của mô tả) · Ngày tạo · Người phụ trách (= người quản lý) · Cơ hội mới trong tháng · Tổng số khách.
- Bấm 1 dòng để mở chiến dịch.
- Mình thấy chiến dịch nào:
  - Chiến dịch mình quản lý, mình tạo, hoặc mình tham gia.
  - Nếu nhóm quyền có **Xem tất cả** chiến dịch thì thấy mọi chiến dịch.

## 3. Thêm chiến dịch (4 bước)

Bấm **+ Thêm chiến dịch**. Thanh 4 bước ở trên **bấm qua lại được**, chữ đã gõ không mất. Bấm **Hoàn thành** ở bước nào cũng lưu được.

### Bước ① Thông tin chiến dịch

![Bước 1](anh/luot3/may_tinh_51_form_chien_dich_b1.png)

- **Tên** (bỏ trống thì tự đặt "Chiến dịch bán hàng ngày dd/mm/yyyy").
- **Mã** (bỏ trống thì tự sinh `CD0001`; mã không được trùng).
- **Thời gian chờ để đăng ký được cơ hội mới (giây)**: chống 1 người lấy liên tục cơ hội ở mục "Chưa có". Để 0 là không chờ.
- **Cho phép trùng cơ hội**: chọn **Không** thì 1 khách chỉ có 1 cơ hội đang mở trong chiến dịch.
- **Mô tả**: mục tiêu, ai thực hiện, KPI, nguyên tắc… (xuống dòng thoải mái).

### Bước ② Cài đặt chiến dịch

![Bước 2](anh/luot3/may_tinh_52_form_chien_dich_b2.png)

- **Người quản lý**: thấy toàn bộ cơ hội, chia / trộn cơ hội, sửa chiến dịch. Mặc định là người tạo.
- **Người tham gia** (chọn 1):
  - **Tất cả**: mọi người trong công ty.
  - **Phòng ban**: người trong các phòng đã chọn, gồm cả phòng con.
  - **Nhân viên**: chỉ những người trong **Bảng nhân viên**.
- **Bảng nhân viên**: thêm người bằng ô "+ Thêm nhân viên"; đổi thứ tự bằng ↑; bỏ người bằng ✕.
  Kiểu Tất cả / Phòng ban: bảng này chỉ dùng cho việc chia cơ hội tự động (sắp có — phần 3C).
- **Cho phép người tham gia xem toàn bộ cơ hội**: không tích thì mỗi người chỉ thấy cơ hội của mình và mục "Chưa có".
- **Ẩn thông tin cơ hội**: ai không phải người phụ trách cơ hội thì thấy SĐT / email bị che.
- **Khi thành công / thất bại → tạo cơ hội ở chiến dịch khác**. Ví dụ: thất bại thì chuyển khách sang chiến dịch nuôi dưỡng.
  Phần này bắt đầu chạy từ phần 3E (sắp có).
- **Lý do thất bại dùng trong chiến dịch**: tích chọn từ danh mục chung. Không tích lý do nào = dùng mọi lý do.

### Bước ③ Các bước xử lý cơ hội

![Bước 3](anh/luot3/may_tinh_53_form_chien_dich_b3.png)

- Mặc định có 4 bước:

  | Bước | Xác suất |
  |---|---|
  | Thông tin khách hàng | 20% |
  | Tiếp cận khách hàng | 40% |
  | Gặp mặt và chăm sóc | 60% |
  | Chốt sales - Bán hàng | 80% |

- Sửa tên / mô tả / % ngay tại chỗ. **+ Thêm bước**; ↑ ↓ đổi thứ tự; ✕ xoá bước.
- **Không cần tạo bước "Thành công" / "Thất bại"**. Mỗi cơ hội có kết quả riêng: Thành công (ghi số tiền) hoặc Thất bại (chọn lý do).
  Phần mềm cũ làm "thất bại" thành 1 cột thường nên báo cáo thắng / thua không đếm được.
- Đổi tên hay đổi thứ tự bước thì cơ hội đang ở bước đó **không bị ảnh hưởng**.
- **Không xoá được bước đang có cơ hội**: hệ thống báo số cơ hội; chuyển chúng sang bước khác trước.

Trên điện thoại, mỗi bước hiện 2 dòng:

![Bước 3 trên điện thoại](anh/luot3/dien_thoai_53_form_chien_dich_b3.png)

### Bước ④ Khách hàng và mục tiêu

- Thêm khách vào chiến dịch bằng nút "+ Thêm cơ hội" trong trang chiến dịch (sắp có — phần 3B).
- Tự động thêm khách theo điều kiện (sắp có — phần 3F).

## 4. Trang chiến dịch

![Xem chiến dịch](anh/luot3/may_tinh_54_xem_chien_dich.png)

- Trang này hiện các bước xử lý, mô tả, cài đặt và thống kê (số cơ hội, số cơ hội đang mở, số khách, số cơ hội mới trong tháng).
- **⚙ Cài đặt**: mở lại form 4 bước để sửa. Chỉ hiện với người quản lý / người tạo / người có Xem tất cả, và nhóm quyền phải có ô Sửa.
- **Xoá**: chuyển chiến dịch sang "Đã xoá". Cơ hội vẫn giữ nguyên. Muốn khôi phục: chọn bộ lọc "Đã xoá" → mở chiến dịch → **Khôi phục**.
- Bảng Kanban cơ hội: sắp có ở phần 3B.

## 5. ⚙ Cài đặt và quyền

- **Cài đặt → Lý do thất bại**: danh mục **dùng chung** cho mọi chiến dịch. Có sẵn 8 lý do:
  - Giá / ngân sách không phù hợp
  - Chọn đơn vị khác
  - Dừng nhu cầu
  - Không có hàng phù hợp
  - Sai số điện thoại / không liên lạc được
  - Trùng khách / trùng đơn
  - Khách bấm nhầm
  - Khác

  Xoá một lý do đang được dùng thì lý do đó chỉ bị ẩn.

  "Chuyển người khác lên đơn" **không phải** lý do thất bại: đó là chuyển người phụ trách.
- **Cài đặt → Phân quyền** có thêm nhóm dòng **Chiến dịch - Cơ hội**:

  | Dòng | Ô | Ý nghĩa |
  |---|---|---|
  | Chiến dịch | Truy cập · Thêm · Sửa · Xoá · Xem tất cả | Không Xem tất cả = chỉ chiến dịch mình quản lý / tạo / tham gia. Sửa / Xoá chỉ với chiến dịch mình quản lý / tạo (trừ khi có Xem tất cả). |
  | Cơ hội | Truy cập · Thêm · Sửa · Xoá · Xem tất cả | Dùng từ phần 3B. |

- Quyền mặc định của các nhóm (tạm, Quản trị sửa lại cho đúng thực tế):

  | Nhóm | Chiến dịch | Cơ hội |
  |---|---|---|
  | Ban Giám Đốc, Sales Admin | đủ 5 ô | đủ 5 ô |
  | Trưởng nhóm kinh doanh | Truy cập · Thêm · Sửa | Truy cập · Thêm · Sửa · Xoá |
  | Nhân viên kinh doanh | Truy cập | Truy cập · Thêm · Sửa |
  | Marketing | Truy cập · Thêm · Sửa · Xoá | Truy cập · Thêm · Sửa |
  | Kế toán, Chỉ xem | Truy cập · Xem tất cả | Truy cập · Xem tất cả |
  | Kho, Kỹ thuật | — | — |

- Máy đang chạy bản cũ: lần khởi động đầu tiên sau khi cập nhật tự thêm các quyền này + 8 lý do thất bại (chỉ 1 lần).
  Quản trị bỏ quyền đi rồi thì khởi động lại cũng không bị thêm lại.
