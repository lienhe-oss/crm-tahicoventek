# Đặc tả Lượt 3 — Chiến dịch + Cơ hội + chia khách (07/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 5 + khảo sát quản trị lượt 3 mục 6 (`_getfly/quan_tri/..._LUOT3.md`). Duy 07/12: "làm tiếp lượt tiếp theo".
Cách làm giống Lượt 2: mỗi phần code → test tự động + Edge 2 cỡ màn hình + tự xem ảnh → commit trên máy → điền
`tai_lieu/HUONG_DAN_LUOT_3.md`. Chỉ dữ liệu giả; không đưa lên máy chủ / GitHub khi Duy chưa bảo.

Ý chính: **Chiến dịch = 1 đường ống bán hàng (pipeline) + giỏ khách có người phụ trách**; mỗi khách trong 1 chiến dịch là 1 **Cơ hội**.

## 3A. Nền chiến dịch: quyền, lý do thất bại, danh sách, form 4 bước
- Quyền mới (Cài đặt → Phân quyền): **Chiến dịch** (Truy cập · Thêm · Sửa · Xoá · Xem tất cả) và **Cơ hội** (Truy cập · Thêm · Sửa · Xoá · Xem tất cả).
  Không có "Xem tất cả" chiến dịch thì chỉ thấy chiến dịch mình quản lý / tham gia / tạo.
- Danh mục chung **Lý do thất bại** (Cài đặt). Phần mềm cũ bắt gõ lại lý do riêng cho từng chiến dịch và trộn lẫn "chuyển người lên đơn"
  vào đó. Ở đây mỗi chiến dịch chỉ **tích chọn** lý do được dùng; bỏ trống = dùng mọi lý do.
- **Marketing → Chiến dịch**: lọc theo Tên, Người tạo, Đang sử dụng / Đã xoá, thời gian. Bảng gồm: # · Tên (mã CD0001 + mô tả) · Ngày tạo ·
  Người phụ trách · Số cơ hội mới trong tháng · Tổng số khách.
- Form **4 bước**, bấm qua lại giữa các bước được:
  - ① **Thông tin**: Tên (mặc định "Chiến dịch bán hàng ngày dd/mm/yyyy") · Mã (bỏ trống thì tự sinh) · Thời gian chờ đăng ký cơ hội mới (giây) ·
    Cho phép trùng cơ hội (Có / Không) · Mô tả.
  - ② **Cài đặt**: Người quản lý (mặc định người tạo) · Người tham gia (Tất cả / Phòng ban / Nhân viên) · "Cho phép người tham gia xem toàn bộ
    cơ hội" · Ẩn thông tin cơ hội · Lý do thất bại dùng · Khi thành công / thất bại → tạo cơ hội ở chiến dịch khác · Cách chia (làm ở 3C).
  - ③ **Các bước xử lý**: mặc định 4 bước (Thông tin khách hàng · Tiếp cận khách hàng · Gặp mặt và chăm sóc · Chốt sales - Bán hàng),
    mỗi bước có tên, mô tả, % xác suất; thêm / sửa / xoá / đổi thứ tự. **Thành công / Thất bại là trạng thái thật**, không phải 1 bước.
    Không xoá được bước đang có cơ hội.
  - ④ **Khách hàng và mục tiêu**: thêm khách bằng tay. Phần tự thêm khách theo điều kiện làm ở 3F.

## 3B. Cơ hội trong 1 chiến dịch
- Tab **Cơ hội | Khách hàng**. Thanh trên: ô chuyển nhanh sang chiến dịch khác · Thêm cơ hội · Tìm · Bộ lọc · **Tôi / Tất cả / Chưa có** ·
  **Kanban / Danh sách**.
- **Kanban**: mỗi cột là 1 bước; đầu cột ghi "Tên bước - tổng tiền" + số cơ hội; mỗi thẻ có tên cơ hội + % xác suất; kéo thả thẻ giữa
  các cột (đổi bước, ghi nhật ký). Thêm 2 cột cuối **Thành công** và **Thất bại**, có thể ẩn.
- **Form cơ hội**: Khách hàng* · Người liên hệ · Email · SĐT · Tên cơ hội (mặc định "Tên khách - SĐT") · Nội dung · Chiến dịch · Trạng thái (bước) ·
  Người phụ trách · Xác suất % · Doanh thu dự kiến · Nguồn · Chi tiết nguồn.
- **Thành công**: số tiền kiếm được, tự đếm số ngày từ lúc tạo cơ hội. Nút "tạo đơn hàng" có ở Lượt 4.
  **Thất bại**: bắt buộc chọn lý do. Mở lại được, có ghi nhật ký.
- Trang chi tiết cơ hội: thông tin (sửa tại chỗ) · trao đổi + nhật ký · link sang khách.
- Không cho trùng cơ hội (theo cài đặt chiến dịch): khách đã có cơ hội **đang mở** trong chiến dịch thì không tạo thêm, báo rõ.

## 3C. Chia cơ hội
- **Cách chia** (chọn 1 trong 4):
  - **Không tự chia**: Sales tự lấy cơ hội ở mục "Chưa có", hoặc quản lý dùng nút **Trộn**.
  - **Chia đều số lượng**: ai đang giữ ít cơ hội mở nhất thì nhận trước; người mới vào nhận cho tới khi bằng người cũ.
  - **Chia theo lượt**: lần lượt từ trên xuống.
  - **Chia theo %**: tổng các % phải bằng 100.
- Bảng nhân viên có cột **"Nhận cơ hội tự động"**: không tích thì người đó chỉ tham gia, không được chia.
  Người đã nghỉ việc hoặc đã bị bỏ khỏi chiến dịch thì không được chia.
- Ô **"Ưu tiên chia cho người phụ trách khách hàng"**: nếu khách đã có người phụ trách và người đó đang nhận cơ hội tự động thì giao luôn cho người đó.
- Ô tích **"Khi chia cơ hội thì đặt luôn người phụ trách khách hàng"** (phần mềm cũ không có, phải viết automation cho từng nhân viên mỗi tháng).
  Ô này mặc định **tắt**.
- **Trộn cơ hội**: chọn số cơ hội (hoặc tất cả cơ hội "Chưa có") và chọn các nhân viên → chia đều cho họ. Có hỏi xác nhận và ghi nhật ký.
- **Thời gian chờ đăng ký**: Sales vừa lấy 1 cơ hội thì phải chờ N giây mới lấy được cơ hội tiếp theo.

## 3D. Menu Cơ hội toàn hệ thống + tab Cơ hội ở trang khách
- **Marketing → Cơ hội**: tìm theo tên; lọc theo Trạng thái (Đang thực hiện / Thành công / Thất bại), Người phụ trách, Chiến dịch, Người tạo, Nguồn, thời gian.
  Bảng gồm: Tên · Thời gian đăng ký · Người phụ trách · Trạng thái · Nguồn · Chiến dịch · Doanh thu dự kiến.
- Trang khách có tab **Cơ hội** và nút "Thêm cơ hội" (điền sẵn khách).
- Thao tác hàng loạt ở danh sách khách: **Thêm cơ hội** (chọn chiến dịch, bước, người phụ trách hoặc để chiến dịch tự chia, nguồn).
- Hàng loạt "Thay đổi người phụ trách" khách có thêm ô **"Chuyển toàn bộ cơ hội đang mở của người cũ sang người mới"**.

## 3E. Thao tác hàng loạt cơ hội + sao chép chiến dịch + tab Khách hàng
- Tích chọn nhiều cơ hội để: Chuyển người phụ trách · Đổi trạng thái / bước · Sao chép sang chiến dịch khác · Xoá · Thêm công việc
  (tạo mỗi cơ hội 1 việc, gắn khách).
- **Sao chép chiến dịch**: chép cài đặt + các bước; có ô tích "Lấy cơ hội" để chép kèm cơ hội đang mở.
- Thành công / thất bại có bật cài đặt chuyển → tự tạo cơ hội ở chiến dịch đích (bỏ qua nếu bị chặn trùng, có ghi lý do).
- Tab **Khách hàng** của chiến dịch: danh sách khách có cơ hội trong chiến dịch (số cơ hội, trạng thái mới nhất).

## 3F. Tự thêm khách vào chiến dịch + đổi mối quan hệ theo sự kiện (cả 2 mặc định TẮT)
- Bước ④ **Tự động thêm khách** (mỗi khối có ô bật): **từ danh sách** (thời gian tạo khách từ – đến, không tương tác N ngày) · **từ nhóm**
  (nhóm khách, tỉnh, người phụ trách, mối quan hệ). Điều kiện "không đặt hàng N ngày" và "từ đơn hàng có sản phẩm X" làm ở Lượt 4.
  Có **Chạy thử** (đếm và liệt kê trước, không ghi gì); tự chạy mỗi 10 phút khi bật; không thêm trùng; có nhật ký.
- **Luật đổi mối quan hệ theo sự kiện** (Cài đặt): khi cơ hội **thành công** → đổi MQH của khách thành X (vd "Khách hàng"). Mặc định tắt;
  có ghi nhật ký trên khách. Điều kiện "có đơn đầu tiên" làm ở Lượt 4.

## Chỗ chưa chắc (làm theo mặc định, báo Duy trong báo cáo)
1. **Quyền xem cơ hội** khi không có "Xem tất cả": thấy cơ hội mình phụ trách; ở chiến dịch mình quản lý thì thấy hết; ở chiến dịch mình tham gia
   thì thấy hết nếu chiến dịch bật "xem toàn bộ", và luôn thấy mục "Chưa có" để lấy cơ hội.
   **Ẩn thông tin**: ai không phải người phụ trách hay người quản lý thì thấy SĐT / email bị che.
2. Doanh thu tính bằng đồng (VND), không có số lẻ.
3. Gửi email / SMS / ZNS hàng loạt trong chiến dịch: chưa làm (phần mềm cũ có nhưng gần như không dùng).
4. Tạo chiến dịch không đăng bài lên bảng tin (Lượt 5 mới có chuông / bảng tin).
