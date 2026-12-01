# Phần mềm quản lý khách hàng (CRM) cho VENTEK — bản trình chú duyệt

Mã việc: N03-02 · Ngày 02/12/2026 · Bản đang chạy: 0.1.0 (mới chạy trên máy tính của Duy, chưa lên máy chủ, chưa có nhân viên dùng)

## 1. Làm để làm gì

- VENTEK cần 1 chỗ lưu khách + lịch sử chăm sóc, nhưng Getfly báo giá cao (10 người ≈ 9,4 triệu / năm).
- Công ty tự làm 1 phần mềm **dùng quen tay như Getfly** (menu, tên gọi, cách sắp xếp giống để nhân viên đỡ phải học lại),
  nhưng không chép logo, hình, màu hay mã của Getfly.
- **Dùng cho VENTEK trước.** TAHICO vẫn dùng Getfly như cũ; khi VENTEK chạy ổn mới tính chuyển TAHICO.
- Dữ liệu VENTEK và TAHICO **tách hẳn** trong cùng 1 phần mềm: nhân viên công ty này không thấy khách công ty kia.

## 2. Chia 5 đợt

| Đợt | Phần | Nhân viên làm được gì | Thời gian ước | Tình trạng |
|---|---|---|---|---|
| 1 | **Khách hàng** | Lưu khách, chống trùng số điện thoại, ghi chăm sóc, chia người phụ trách | 2–3 tuần | **Xong phần chính** — còn 4 việc (mục 5) |
| 2 | Công việc | Giao việc, hạn chót, "Việc của tôi", nhắc việc quá hạn | 1–2 tuần | Chưa làm |
| 3 | Cơ hội + chiến dịch | Chia khách cho sale theo chiến dịch, theo dõi từng bước tới lúc chốt | 1–2 tuần | Chưa làm |
| 4 | Báo giá + đơn hàng | Lên báo giá, duyệt, tạo đơn, theo dõi thu tiền | 2 tuần | Chưa làm |
| 5 | Nối MISA | Đơn từ CRM chuyển sang MISA eShop cho kho / kế toán, tồn kho hiện trên CRM | 2–3 tuần | Chưa làm, chờ hỏi MISA |

Tổng đợt 1–4 ước **6–9 tuần** (Duy + máy làm). Đây là ước thô; việc thật thường lâu hơn 1,5–2 lần.
VENTEK **dùng được ngay sau đợt 1** (quản lý khách), không phải chờ hết 5 đợt.

## 3. Đã làm xong (đợt 1, đã thử thật trên máy tính)

- **Đăng nhập riêng từng người**, sai mật khẩu 5 lần thì khoá 15 phút; 1 người làm cho cả 2 công ty thì chọn công ty ở góc trên.
- **Danh sách khách**: tìm theo tên / số điện thoại / mã; lọc theo nguồn, nhóm, người phụ trách; nút màu đếm khách theo từng
  "Mối quan hệ" (Mới tiếp nhận → Đang xác định nhu cầu → Khách mục tiêu → Khách tiềm năng → Khách hàng…, lấy đúng định nghĩa TAHICO).
- **Chống trùng**: gõ số điện thoại là phần mềm báo ngay "số này đã có khách, ai đang phụ trách". 1 số = 1 khách.
- **Hộp chờ**: khách mới nhắn Facebook / Zalo / TikTok **chưa cho số** vẫn lưu được (Getfly bắt buộc số nên đang bỏ sót nhóm này).
  Khi khách cho số → thành khách chính; số trùng khách cũ → tự gộp vào khách cũ.
- **Trang khách**: bên trái là tóm tắt + người phụ trách; bên phải ghi chăm sóc theo khung mẫu "Chân dung & Rào cản /
  Kế hoạch nuôi dưỡng & HẸN"; có nhật ký ai sửa gì lúc nào.
- **Mỗi khách luôn có đúng 1 người phụ trách** (tránh "cha chung không ai khóc" như buổi họp 24/10).
- Xoá khách = cho vào thùng rác, Quản trị khôi phục được. Đổi hàng loạt (người phụ trách, mối quan hệ, nhóm). Gộp khách trùng.
- Quản trị tự thêm: người dùng, bộ phận, nguồn khách, nhóm khách, trường thông tin riêng, khung mẫu ghi chăm sóc.
- Dùng được trên **điện thoại** (trình duyệt), không cần cài app.

Kiểm thật ngày 02/12: 56 phép thử tự động đều qua; mở bằng trình duyệt Edge cả cỡ máy tính lẫn điện thoại, không lỗi.

### Ảnh chụp (dữ liệu mẫu, tên và số điện thoại đều là bịa)

Danh sách khách — mỗi màu là 1 mối quan hệ:
![Danh sách khách](anh_dac_ta/may_tinh_1_danh_sach.png)

Trang 1 khách — ghi chăm sóc theo khung mẫu, đổi người phụ trách ngay bên trái:
![Trang khách](anh_dac_ta/may_tinh_2_chi_tiet.png)

Thêm khách bị trùng số — phần mềm báo ngay khách cũ và người phụ trách:
![Báo trùng số](anh_dac_ta/may_tinh_3_form_trung_sdt.png)

Hộp chờ — khách nhắn Fanpage chưa cho số:
![Hộp chờ](anh_dac_ta/may_tinh_4_hop_cho.png)

Trên điện thoại:
![Điện thoại](anh_dac_ta/dien_thoai_1_danh_sach.png)

## 4. Ai được xem dữ liệu nào (đề xuất — chú duyệt)

| Vai trò | Xem khách | Được làm |
|---|---|---|
| Quản trị | Tất cả khách của công ty | Mọi việc + cài đặt, khôi phục thùng rác, (chưa làm) xuất Excel |
| Trưởng bộ phận | Khách của cả bộ phận mình | Chia / chuyển khách, xem báo cáo bộ phận |
| Nhân viên | Khách mình phụ trách + khách được thêm làm "người liên quan" | Chăm sóc, ghi trao đổi, (sau này) tạo đơn |
| Kế toán / Kho | Chỉ đơn hàng (từ đợt 4), không xem hết hồ sơ khách | Xác nhận thu tiền / xuất kho |

Khách ở **Hộp chờ** (chưa có số) thì ai cũng thấy, ai bấm "Nhận khách này" trước thì phụ trách.

## 5. Nối với phần mềm khác

| Nối với | Để làm gì | Tình trạng |
|---|---|---|
| **Chatwoot** (hộp tin nhắn Facebook / Instagram công ty đang chạy) | Khách nhắn tin → tự vào Hộp chờ; khách cho số → thành khách | Chưa làm. Đã chừa sẵn chỗ lưu mã Facebook / Zalo / TikTok của khách |
| **MISA eShop** (kho) + AMIS Kế toán | Đơn CRM → eShop dạng "nháp" cho kho bấm xác nhận → eShop tự sang kế toán. Tồn kho, mã vận đơn quay về CRM | Chưa làm (đợt 5). Chưa chắc MISA cho đọc tồn kho / trạng thái đơn — phải hỏi MISA. CRM **không** tự làm kho, thuế, hoá đơn |
| **Getfly** | Chỉ khi chuyển TAHICO sang: chép khách + lịch sử sang | Chưa làm. Getfly đang khoá chỉ đọc, không ghi gì vào Getfly |
| AI tóm tắt / gợi ý | Tóm tắt tin nhắn khách theo khung "Chân dung & Rào cản" | Để sau. Chỉ dùng AI cam kết không lưu dữ liệu khách |

## 6. Chưa làm / còn thiếu

- Đợt 1 còn: **nhập khách từ Excel**, **bộ lọc nâng cao + chọn cột**, **xem kéo thả theo mối quan hệ**, **đưa lên máy chủ**
  (có sao lưu mỗi đêm). Hiện chỉ chạy trên máy tính Duy → **nhân viên chưa dùng được**.
- Chưa thử trên cơ sở dữ liệu của máy chủ (sẽ thử khi dựng máy chủ).
- Chưa có báo cáo, công việc, đơn hàng (đợt 2–4). Chưa có nút xuất danh sách khách ra Excel.
- Chưa nhập khách thật nào.

## 7. Chú cần chốt

1. **Phạm vi đợt 2–5:** làm đủ 4 đợt sau hay dừng ở đợt nào? VENTEK chủ yếu bán trên sàn hay cũng lên đơn trực tiếp
   (Zalo / Facebook, chuyển khoản, giao hàng thu tiền)? → quyết định đợt 4 làm sâu tới đâu.
2. **Quyền xem dữ liệu** theo bảng mục 4: đồng ý không? Có bộ phận nào cần xem thêm / bớt?
3. **VENTEK và TAHICO có thấy khách của nhau không?** (TAHICO phân phối VENTEK nên nhiều tiệm là khách cả 2 bên.)
   Đề xuất: kín hoàn toàn; hoặc chỉ thấy tên + ai phụ trách.
4. **Có nối MISA không** (đợt 5)? Nếu có: đơn bán VENTEK xuất hoá đơn tên công ty nào, VENTEK chung cửa hàng eShop với
   TAHICO hay riêng (mỗi cửa hàng MISA chỉ cho 1 kết nối).
5. **Người dùng VENTEK:** bao nhiêu người, những ai, bộ phận nào (để tạo tài khoản thật).
6. **Địa chỉ trang:** dùng `crm.tahico.vn` được không?
7. **Danh sách khách cũ của VENTEK** (Excel, Zalo…) có không, có được phép nhập vào CRM không?
