# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 2: CÔNG VIỆC + LỊCH HẸN

> Bản 0.4.0 · cập nhật 06/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot2/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 2 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Thêm công việc

Có 2 cách:
- **Công việc → + Thêm công việc**.
- Ở trang khách → tab **Công việc** → **+ Thêm công việc**: khách đó được **điền sẵn** vào ô "Khách hàng liên quan".

Trang **Thêm mới công việc** gồm 2 cột:

![Form thêm công việc](anh/luot2/may_tinh_21_form_cong_viec.png)

| Cột | Ô |
|---|---|
| **Thông tin công việc** | Tên công việc* (tối đa 255 chữ) · Thời gian thực hiện* (từ → đến; mặc định **bây giờ → +1 giờ**, đổi giờ bắt đầu thì giờ kết thúc dời theo) · Dự kiến hoàn thành · Mức độ (Khẩn cấp / Cao / Trung bình / Thấp) · Nội dung · Người thực hiện* (mặc định là bạn) · Người liên quan · Khách hàng liên quan (gõ tên / SĐT / mã khách để thêm, thêm được nhiều khách) |
| **Phân loại** | Loại công việc · Màu (7 màu, hoặc không màu) · Mã công việc (tự sinh khi lưu, dạng `CV/2026/000001`, không trùng) · Khối lượng (số tuỳ ý: giờ, số máy…) |

- Nút: **Huỷ** (không lưu, quay lại trang trước) · **Thêm mới** (lưu rồi mở trang công việc).
- Người thực hiện cũng là người liên quan thì chỉ tính là người thực hiện.
- Ô ngày giờ hiện theo cài đặt ngôn ngữ của Windows / điện thoại (máy để tiếng Việt sẽ là ngày/tháng/năm).
- Thêm công việc có gắn khách → trang khách đó có 1 dòng trao đổi hệ thống "Tạo công việc CV/… : tên việc".
- **Dự án** và **Đính kèm tệp**: (sắp có — phần 2E Dự án và 2B Chi tiết công việc).

## 2. Xem, sửa, xoá công việc

Bấm vào 1 dòng công việc để mở trang công việc:

![Trang công việc](anh/luot2/may_tinh_22_chi_tiet_cong_viec.png)

- Trên cùng: mã, tên, **trạng thái** (Mới giao / Đang thực hiện / Chờ xác nhận / Đã hoàn thành / Huỷ; quá giờ kết thúc mà chưa xong hiện **Chậm tiến độ** màu đỏ), mức độ, loại.
- **Sửa**: mở lại form để sửa mọi ô. Chỉ **người giao việc** (hoặc người có quyền "Xem tất cả" / quyền sửa việc phòng ban) đổi được **người thực hiện**.
- **Xoá**: có hỏi lại; việc đã xoá không hiện trong danh sách (vẫn còn trong nhật ký).
- Đổi trạng thái, xác nhận hoàn thành + đánh giá sao, trao đổi trong việc, việc con: (sắp có — phần 2B).

## 3. Danh sách công việc

**Công việc** có 2 tab: **Tất cả** (mọi việc bạn được xem) · **Của tôi** (việc bạn là người thực hiện). Ô tìm theo tên hoặc mã công việc.

![Danh sách công việc](anh/luot2/may_tinh_24_danh_sach_cong_viec.png)

Bạn **được xem** công việc khi: bạn là người thực hiện, người giao, hoặc người liên quan; hoặc nhóm quyền có "Xem tất cả";
hoặc có quyền "Công việc của phòng ban trực thuộc" (xem việc của người trong phòng mình và phòng con).

Timeline (nhóm Hôm nay / Quá hạn / Sắp tới / Hoàn thành, bộ lọc đầy đủ) và Dashboard: (sắp có — phần 2C).

## 4. Tab Công việc ở trang khách

Trang khách có tab **Công việc (n)**: các công việc có gắn khách này mà bạn được xem, và nút **+ Thêm công việc** (điền sẵn khách).

![Tab Công việc ở trang khách](anh/luot2/may_tinh_23_tab_cong_viec_khach.png)

Người không được xem khách đó vẫn thấy công việc (nếu được giao) nhưng chỉ thấy **mã khách**, không thấy tên / SĐT.

## 5. ⚙ Cài đặt cho công việc

### Phân quyền (Cài đặt → Phân quyền)
Thêm 2 dòng quyền:
- **Công việc**: Truy cập · Thêm · Sửa · Xoá · Xem tất cả.
- **Công việc của phòng ban trực thuộc**: Truy cập · Sửa · Xoá (xem + sửa / xoá việc của người trong phòng mình và phòng con).

Mặc định: Ban Giám Đốc, Sales Admin đủ quyền + Xem tất cả · Trưởng nhóm: Thêm / Sửa / Xoá + phòng ban trực thuộc ·
Nhân viên kinh doanh, Kế toán, Kho, Kỹ thuật, Marketing: Truy cập / Thêm / Sửa · Chỉ xem: Truy cập + Xem tất cả (không thêm / sửa).
Nhóm không có quyền "Công việc" thì không thấy menu Công việc.

### Loại công việc (Cài đặt → Loại công việc)

![Loại công việc](anh/luot2/may_tinh_20_loai_cong_viec.png)

- Mỗi loại có **Tên**, **Mã** (tự sinh từ tên, **không đổi** khi đổi tên — báo cáo sau này theo mã nên không bị lệch), **Bộ phận sở hữu**
  (để trống = dùng chung), **Màu**, Thứ tự, Ẩn.
- Có sẵn 7 loại: Gọi điện · Gặp khách · Gửi báo giá · Giao hàng · Lắp đặt · Bảo hành / sửa chữa · Việc nội bộ.
- Phần mềm cũ có cả "nhãn" và "loại" công việc; CRM gộp thành 1 danh mục cho gọn.
- Xoá loại đang có việc dùng → chỉ **ẩn** đi (việc cũ vẫn giữ loại).

### Mẫu trả lời nhanh (Cài đặt → Mẫu trả lời nhanh)
Câu trả lời soạn sẵn (Đã xong / Đang làm / Cần thêm thông tin…) để chèn nhanh khi trao đổi trong công việc (dùng ở phần 2B).

---

### Ảnh trên điện thoại
![Form trên điện thoại](anh/luot2/dien_thoai_21_form_cong_viec.png)
![Trang công việc trên điện thoại](anh/luot2/dien_thoai_22_chi_tiet_cong_viec.png)
