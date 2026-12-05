# Đặc tả Lượt 2 — Công việc + Lịch hẹn (06/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 4. Duy 06/12: "cứ làm tiếp các phần tiếp theo theo thứ tự, không cần hỏi". Cách làm giống Lượt 1:
mỗi phần code → test tự động + Edge 2 cỡ màn hình + tự xem ảnh → commit trên máy → điền `tai_lieu/HUONG_DAN_LUOT_2.md` (sửa được).
Chỉ dữ liệu giả; không đưa lên máy chủ / GitHub khi Duy chưa bảo.

## 2A. Nền công việc: quyền, loại công việc, form thêm mới
- Quyền mới (Cài đặt → Phân quyền): **Công việc** (Truy cập · Thêm · Sửa · Xoá · Xem tất cả) + **Công việc của phòng ban trực thuộc**
  (Truy cập · Sửa · Xoá). Không Xem tất cả = việc mình làm / mình giao / mình liên quan.
- Danh mục **Loại công việc** (tên + mã + **bộ phận sở hữu**; gộp "nhãn" + "loại" của phần mềm cũ thành 1; mã không đổi khi đổi tên)
  · **Mẫu trả lời nhanh**.
- Form **Thêm mới công việc** (trang riêng, 2 cột): Tên (255) · Thời gian thực hiện (từ → đến, mặc định bây giờ → +1 giờ) · Dự án ·
  Dự kiến hoàn thành · Mức độ (Khẩn cấp / Cao / Trung bình / Thấp) · Nội dung · Người thực hiện (mặc định người tạo) · Người liên quan ·
  **Khách hàng liên quan** | Loại công việc · Màu (7 màu) · Mã (tự sinh, không trùng) · Khối lượng · Đính kèm (sau, mục chưa chắc 1). Nút Huỷ.
- Trang khách: tab **Công việc** + nút "Thêm công việc" điền sẵn khách.

## 2B. Chi tiết công việc
- Trạng thái **Mới giao → Đang thực hiện → Chờ xác nhận → Đã hoàn thành** (hoặc **Huỷ**); **Chậm tiến độ** tự tính khi quá giờ kết thúc
  mà chưa xong. Người giao xác nhận hoàn thành + **đánh giá sao** (1–5).
- Tab Trao đổi (+ nhật ký) · Thông tin (sửa tại chỗ) · Khách hàng liên quan · Công việc con · Công việc liên quan.
- **Hoàn thành việc gắn khách → cập nhật "Liên hệ lần cuối"** của khách (= đã chăm sóc cho luật thu hồi / Đừng quên).

## 2C. Timeline + Dashboard
- **Timeline**: Tìm + Bộ lọc · Tất cả / Của tôi · nhóm Hôm nay / Quá hạn / Sắp tới / Hoàn thành · cột Công việc (người làm, số trao đổi) ·
  Mức độ · Dự án · Thời gian · Tiến độ (chữ + thanh %, đỏ khi quá hạn). Bộ lọc: thời gian thực hiện / tạo · mã · loại · người giao ·
  phòng ban · người làm · mức độ · sao · trạng thái · theo khách (tên / nhóm / MQH / nguồn).
- **Dashboard**: Công việc của tôi (Hôm nay · Chậm tiến độ · Sắp tới · Hoàn thành) · 4 số thống kê · nút Thêm công việc / quy trình / dự án ·
  lịch 7 ngày.

## 2D. Lịch hẹn
Công việc xem dạng lịch **Tháng / Tuần / Ngày / Danh sách** (không phải đối tượng riêng). Bấm ô trống → thêm việc giờ đó. Google Calendar: để sau.

## 2E. Dự án
Thư mục → dự án; dự án riêng tư (ổ khoá, chỉ người tham gia thấy). Tên · Mã · Thời gian · Mô tả · Người phụ trách · Người tham gia.

## 2F. Quy trình mẫu
Nhóm quy trình · các bước, mỗi bước có người làm mặc định **theo phòng ban / người** + hạn (giờ / ngày sau bước trước).
Áp mẫu → tạo việc cha + việc con (vd "Bán hàng lắp đặt": Duyệt phiếu xuất kho — Kế toán → … → Kinh doanh xác nhận).

## 2G. Lịch đi tuyến
Thao tác hàng loạt ở danh sách khách: chọn khách → T2…CN · Tuần 1…5 · ngày bắt đầu / kết thúc → tạo việc lặp lại cho người phụ trách.
Màn hình danh sách lịch đi tuyến để xem / huỷ (phần mềm cũ không có).

## 2H. Luật nhắc chăm sóc (mặc định TẮT)
Khi nào (MQH X + không liên hệ N ngày; các điều kiện đơn / báo giá có ở Lượt 4) → tạo việc gì, cho ai (người phụ trách khách…), hạn bao lâu.
**Chống trùng**: khách đã có việc nhắc chưa xong thì không tạo thêm. **Kiểm biến khi lưu** (không để lọt `{{...}}` lạ ra tên việc).
Chạy thử không ghi + nhật ký chạy luật.

## Chỗ chưa chắc (làm theo mặc định, báo Duy trong báo cáo)
1. **Đính kèm tệp** (việc, dự án): lưu ở thư mục dữ liệu trên máy chạy CRM, tối đa 10 MB / tệp, chặn tệp chạy được (.exe, .bat…).
   Làm ở 2B; chưa có máy chủ nên chỉ thử trên laptop.
2. Thông báo khi được giao việc / @nhắc / sắp hạn: **chuông ở Lượt 5**; Lượt 2 chỉ hiện trong Dashboard / Timeline.
3. Việc lặp lại (lịch đi tuyến) tạo sẵn từng việc trong khoảng ngày chọn (tối đa 1 năm), không tạo vô hạn.
