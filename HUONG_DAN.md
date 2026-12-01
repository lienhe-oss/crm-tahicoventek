# CRM — hướng dẫn nhanh

## Chạy thử trên laptop
1. Bấm đúp `CHAY.bat`.
2. Lần đầu: gõ tên đăng nhập + họ tên + mật khẩu cho Quản trị (tạo sẵn 2 công ty VENTEK, TAHICO).
3. Trình duyệt mở `http://127.0.0.1:8100` → đăng nhập.
4. Vào **Cài đặt → Người dùng** thêm nhân viên (vai trò + bộ phận). Muốn đổi giai đoạn / nguồn / nhóm / trường riêng: các tab Cài đặt.

## Dùng hằng ngày
- **Khách hàng → Danh sách:** tìm theo tên / SĐT / mã; bấm các nút màu để lọc theo mối quan hệ; tích nhiều khách để đổi hàng loạt.
- **Thêm khách:** gõ SĐT là phần mềm báo ngay nếu số đã có khách (và ai đang phụ trách).
- **Hộp chờ:** khách mới nhắn tin, chưa cho số. Ai cũng thấy, bấm "Nhận khách này" để phụ trách. Sửa thêm SĐT → thành khách chính
  (nếu số đã có khách thì tự gộp vào khách cũ, không tạo trùng).
- **Trang khách:** đổi Mối quan hệ / Người phụ trách ngay bên trái; tab Trao đổi để ghi chăm sóc (chèn khung mẫu, Ctrl+Enter gửi).
- Xoá khách = vào thùng rác; Quản trị khôi phục ở **Cài đặt → Thùng rác**.

## Kiểm tra (người làm phần mềm)
- `.venv\Scripts\python tests\test_chay_tat_ca.py` — test nghiệp vụ.
- `.venv\Scripts\python tests\thu_giao_dien.py <thư mục ảnh>` — mở giao diện bằng Edge, bắt lỗi JS, chụp ảnh (cần `pip install playwright`, không đưa lên máy chủ).
