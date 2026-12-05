# Đặc tả Lượt 1 — Khách hàng (05/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 3 (nguồn: khảo sát quản trị lượt 1 mục 2, lượt 2, xem bù A4–A8). Duy 05/12: "cứ làm tiếp lượt tiếp theo",
mỗi lượt 1 tài liệu hướng dẫn sửa được (`tai_lieu/HUONG_DAN_LUOT_1.md`). Anh Tuấn là người ngoài công ty → không chờ; chỗ chưa chắc
dùng mặc định hợp lý, Quản trị tự sửa trong Cài đặt, ghi ở mục cuối.

Chia 7 phần, mỗi phần: code → test tự động + Edge 2 cỡ màn hình + thử như nhân viên → commit trên máy → điền hướng dẫn.

## 1A. Thông tin khách + form 3 cột + người liên hệ + định nghĩa dữ liệu
- Ô mới của khách: Giới tính · Sinh nhật / Ngày thành lập · Mã số thuế · Quốc gia (mặc định Việt Nam) · Quận / Huyện · Phường / Xã ·
  **Mô hình hoạt động** (danh mục mới; mặc định Cá nhân / Tiệm – cửa hàng / Doanh nghiệp / Đại lý, thay "Loại khách" cố định của 0.1.0) ·
  **Nhiều nguồn** + **nguồn đầu tiên cố định** (không bị ghi đè) · **Người giới thiệu** (1 khách khác hoặc 1 người dùng).
- Tên hiển thị như phần mềm cũ: NHÓM KHÁCH HÀNG (= nhóm / ngành) và MÔ HÌNH HOẠT ĐỘNG.
- **Người liên hệ** (nhiều người / khách): Danh xưng · Tên · Chức vụ · Điện thoại · Email · Sinh nhật · Giới tính · Ghi chú · Nhận email · Liên hệ chính.
- **Chống trùng khi gõ**: SĐT khách / SĐT người liên hệ / Email / Mã số thuế trùng khách khác → báo ngay "đã có khách X, Y phụ trách" và không cho lưu.
  Người không được xem khách đó chỉ thấy mã khách + người phụ trách.
- Form **trang riêng 3 cột**: (1) Thông tin khách hàng (2) Người liên hệ (3) Thông tin bổ sung. Nút **Lưu và thêm KH khác · Thêm mới · Huỷ**.
  Địa chỉ **không bắt buộc** (khách nhắn tin thường chưa có).
- **Mối quan hệ**: thêm "Số ngày đừng quên" (mặc định 3 / 60 / 14 / 7 / 90 / 120 / 365), "Ngoài tệp" + "Không hợp lệ" bắt buộc ghi lý do.
- **Nguồn**: có nguồn cha (cây).
- **Định nghĩa dữ liệu** (Cài đặt): trường hệ thống chỉ đổi tên hiển thị / bắt buộc / ẩn; trường tự tạo 9 dạng: Chữ 1 dòng · Số · Chữ nhiều dòng ·
  Ô tích · Chọn 1 · Chọn nhiều · Nhãn (chỉ hiện chữ) · Đường link · Ngày giờ · Ngày; thêm "Ẩn khi thêm mới" + "Độ rộng cột". Mã trường tự sinh, không trùng.
- Tỉnh / TP: gợi ý 34 tỉnh / thành sau sáp nhập 2025 (vẫn gõ tay được).

## 1B. Danh sách khách
- Lọc thời gian (Hôm nay / Hôm qua / Tuần này / Tuần trước / Tháng này / Tháng trước / Quý này / Quý trước / Năm nay / Năm trước / Khoảng ngày).
- Nút **Mới cập nhật · Đừng quên · Sinh nhật** cạnh nút mối quan hệ. Đừng quên = quá "Số ngày đừng quên" của MQH mà không liên hệ.
- **Bộ lọc nâng cao** (Khách hàng · Người liên hệ · Thông tin mua hàng (sau Lượt 4) · Điều kiện tuỳ ý mọi trường) + **Bộ lọc đã lưu** (riêng / chia sẻ tất cả).
- **Tuỳ chỉnh cột** (chọn + thứ tự, nhớ theo từng người), sắp xếp theo cột, 20–1000 dòng / trang.
- **Sửa nhanh trong ô** (nhấp đúp, Enter lưu, Esc huỷ; ghi nhật ký).

## 1C. Trang chi tiết khách
- % hoàn thiện hồ sơ; Thông tin chính / Thông tin khác sửa tại chỗ; Liên hệ lần cuối · Tổng tương tác · (Giá trị đơn: Lượt 4).
- Trao đổi: ghim, lọc theo nhân viên, @nhắc tên (thông báo làm ở Lượt 5 — tạm ghi nhận). Tab **Giới thiệu** (khách do khách này giới thiệu).
- "Liên hệ lần cuối" cập nhật khi ghi trao đổi / đổi MQH (sau: cuộc gọi, việc hoàn thành).

## 1D. Hàng loạt + gộp
- Chỉ định nhóm / nguồn (giữ hoặc bỏ cũ), đổi người phụ trách (tuỳ chọn bỏ người cũ khỏi người xem), **đổi người xem** (thêm / chỉ những người này / bỏ),
  đổi MQH. Mọi thao tác: xác nhận "Đổi N khách?" + nhật ký + **hoàn tác trong 24 giờ** (người làm hoặc Admin).
- **Gộp khách**: bảng so sánh từng ô, chọn giữ bên nào; trao đổi / người liên hệ / mã kênh / người liên quan chuyển sang khách giữ lại.

## 1E. Hành trình khách hàng
Thẻ từng MQH (màu, số khách, %), nhóm MQH thành giai đoạn, bật / tắt kéo thả (chỉ sắp xếp hiển thị). Bấm thẻ → danh sách khách MQH đó.

## 1F. Nhập / xuất Excel
- Nhập 4 bước: chọn tệp (+ tải tệp mẫu) → xem trước → **kiểm tra** (dòng lỗi, trùng khách cũ, trùng trong tệp) → kết quả. ≤ 2000 dòng / 5 MB.
  "Ghi đè nếu trùng SĐT / mã KH" mặc định TẮT. Có **chạy thử không ghi**. Quyền "Import khách hàng". **Không nhập khách thật khi chưa được duyệt.**
- Xuất: quyền "Download khách hàng"; đúng cột đang hiện + bộ lọc đang áp; ghi nhật ký ai xuất bao nhiêu dòng.

## 1G. Luật thu hồi + Đừng quên
- Bảng: Mối quan hệ → nhắc người phụ trách sau X → thu hồi sau Y → thu về (Hộp chờ chia / 1 người / trưởng phòng). Mặc định **TẮT**.
- "Đã chăm sóc" = có trao đổi / đổi MQH (sau: cuộc gọi, việc xong). Nhật ký chạy luật. Chạy thử xem trước khách nào sẽ bị thu, không ghi.

## Chỗ chưa chắc (làm theo mặc định, Quản trị sửa được / Duy báo nếu muốn khác)
1. Địa chỉ không bắt buộc (phần mềm cũ bắt buộc).
2. Email trùng cũng chặn như SĐT / MST (có thể 2 khách dùng chung email công ty → nếu vướng sẽ đổi thành chỉ cảnh báo).
3. Mô hình hoạt động mặc định lấy từ "Loại khách" 0.1.0.
4. Hoàn tác hàng loạt 24 giờ: chỉ hoàn tác được khi các khách đó chưa bị sửa tiếp sau đó.
