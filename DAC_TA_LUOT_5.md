# Đặc tả Lượt 5 — Báo cáo, Trang chủ, Thông báo, Mục tiêu doanh số (08/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 7 + bản khảo sát quản trị lượt 5 (5.1–5.17) + mục 9 (lỗi phần mềm cũ không lặp lại).
Duy 08/12: "cứ gộp lại câu hỏi rồi làm lượt tiếp theo đi". Làm liền các phần, gom câu hỏi hỏi 1 lần cuối.
Cách làm như Lượt 4: mỗi phần code → test tự động + Edge 2 cỡ màn hình + tự xem ảnh → tài liệu `tai_lieu/HUONG_DAN_LUOT_5.md`
→ VERSION → KE_HOACH → commit trên máy. Chỉ dữ liệu giả; không đưa lên máy chủ / GitHub.

## Cách tính số (dùng chung mọi báo cáo)
- Chỉ tính đơn **Đã duyệt / Đã hoàn thành** (đơn chờ duyệt, đã huỷ không tính), theo **ngày đặt** nằm trong kỳ.
- **Doanh số** = Σ (số lượng × đơn giá) của các dòng hàng — giá trị trước chiết khấu.
- **Doanh thu** = Σ tổng cộng đơn (sau chiết khấu dòng + đơn, gồm VAT, phí vận chuyển / lắp đặt) — số khách phải trả.
- **Đã thu** = Σ phiếu thu còn hiệu lực có **ngày thu** trong kỳ. **Công nợ** = doanh thu − đã thu của chính các đơn đó.
- Đơn thuộc về **người thực hiện**; khách thuộc về **người phụ trách**; việc thuộc về **người thực hiện việc**.
- Ngày giờ theo giờ Việt Nam. Thời gian mặc định: **Tháng này** (như phần mềm cũ).

## Quyền (Cài đặt → Phân quyền, nhóm "Thống kê KPI (Báo cáo)")
- Mỗi báo cáo 1 dòng: Khách hàng · Phòng ban / Nhân viên · Sản phẩm · Chiến dịch · Công việc · Telesales — ô **Truy cập** + **Xem tất cả**.
- **Báo cáo của phòng ban trực thuộc** (Truy cập): thấy số của người trong phòng mình + phòng con.
- Phạm vi số liệu: Xem tất cả → cả công ty · có "phòng ban trực thuộc" → phòng mình · còn lại → **chỉ số của chính mình**.
- **Download báo cáo**: nút tải Excel. **Mục tiêu doanh số**: Truy cập (xem) · Sửa (đặt mục tiêu).
- Báo cáo không bao giờ hiện giá mua / lợi nhuận (lợi nhuận để sau, chỉ quyền "Lợi nhuận ĐH").

## 5A. Nền báo cáo + Mục tiêu doanh số + Báo cáo Telesales
- Menu **Báo cáo** → thanh tab ngang: Khách hàng · Phòng ban · Nhân viên · Sản phẩm · Chiến dịch · Công việc · Telesales · Mục tiêu doanh số
  (chỉ hiện tab có quyền). Thanh lọc 1 hàng ở trên; biểu đồ vẽ riêng (không thư viện ngoài), rê chuột thấy số; mỗi biểu đồ có bảng số.
- **Mục tiêu doanh số** theo tháng cho từng người (bảng: người × 12 tháng của 1 năm, gõ số tiền). Phòng ban = tổng người trong phòng.
- **Cuộc gọi** ở trao đổi khách thêm ô **Kết quả**: Gọi được / Không nghe máy (để báo cáo phân biệt gọi thành công / gọi nhỡ;
  OmiCall nối sau sẽ tự ghi).
- **Báo cáo Telesales**: lọc Báo cáo theo (Người phụ trách / Phòng ban) · Người phụ trách · Nguồn KH · Nhóm KH · **Thời gian tạo KH** ·
  Thời gian gọi · Thời gian tạo đơn · Thời gian có lịch hẹn. Bảng: Người phụ trách · Khách hàng · Gọi điện (Đã gọi · Gọi được · Gọi nhỡ · Chưa gọi) ·
  Lịch hẹn (Đã đặt · Hoàn thành · Chưa có) · Đơn hàng (Số đơn · Giá trị · Đã thu · Công nợ · Chưa có đơn), mỗi ô số + %. Dòng Tổng.
  Bấm số → mở danh sách khách tương ứng. "Lịch hẹn" = công việc gắn khách (Lịch hẹn là công việc xem dạng lịch, Lượt 2).

## 5B. Báo cáo Khách hàng
- **Tổng quan**: tăng trưởng số khách (đường theo ngày) · khách theo mối quan hệ (thanh ngang %) · phân bổ MQH theo nhân viên / phòng ban (ma trận số + %).
- **Tỷ lệ chuyển đổi** (phễu 5 bước): Khách mới (theo nguồn) → Tương tác (ghi chú · cuộc gọi · công việc · cơ hội) → Đơn hàng (báo giá · đơn · khách mua) → Doanh thu (theo nguồn).
- **Chân dung**: theo nguồn · nhóm · loại khách · tỉnh/thành · giới tính · độ tuổi · chiến dịch · tạo mới vs đã mua theo nhân viên (số + doanh thu).
- **Chu kỳ khách hàng**: khách tạo trong kỳ (lọc nguồn) mất trung bình bao nhiêu ngày để sang MQH X; bảng theo tuần tạo × ngày thứ N (%).
- **Thời gian mua hàng**: danh sách khách có đơn trong kỳ: nguồn · nhóm · người phụ trách · doanh thu · số đơn · lần mua đầu / gần nhất; tải Excel.

## 5C. Báo cáo Phòng ban + Nhân viên
- **Tổng quan**: 4 ô Mục tiêu · Doanh số · Doanh thu · Đã thu + biểu đồ cột theo nhân viên + % đạt mục tiêu.
- **Thống kê tổng hợp** theo nhân viên: KH phụ trách · Tìm mới · Tương tác (ghi chú · gọi · công việc) · Báo giá · Đơn · Doanh thu · Đã thu.
- **Báo cáo công việc** (1 nhân viên): **Kế hoạch** (việc tạo trước đầu kỳ, hạn trong kỳ) vs **Phát sinh** (tạo trong kỳ) + % hoàn thành.
  (Sửa lỗi phần mềm cũ hiện "undefined%" khi trống.)
- **Khách hàng tạo mới**: tổng + theo nguồn + theo ngày.

## 5D. Báo cáo Công việc · Sản phẩm · Chiến dịch
- **Công việc**: tổng quan (mức độ, chậm tiến độ, chưa ai làm, đang làm, đã xong; theo phòng ban + sao trung bình) · theo trạng thái (bảng từng người: sao 1–5,
  hoàn thành, hoàn thành chậm, chậm tiến độ, đang làm, chờ xác nhận, huỷ) · theo khối lượng (số việc từng tháng mỗi người).
- **Sản phẩm**: lọc sản phẩm · nhóm SP · nguồn đơn · nguồn khách · phòng ban · nhóm KH; 2 ô Doanh số / Doanh thu; Top 5 bán chạy / doanh thu / nhóm;
  biến động so kỳ trước (top 3 SP / nhóm / tỉnh); bảng SP bán trong kỳ (SL · chiết khấu · doanh số · doanh thu · tỷ trọng). Không có hàng trả (chưa có phiếu trả).
- **Chiến dịch** (chọn 1): doanh thu theo ngày · cơ hội × bước (số + %) · đang mở / thành công / thất bại · theo nhân viên (doanh thu · nhận · thành công · thất bại).

## 5E. Trang chủ + Người bán hàng xuất sắc
- Menu **Trang chủ** (đầu menu). Trái: thẻ người dùng (chào theo buổi) + Truy cập nhanh (Tạo công việc · Thêm khách · Tạo đơn · Mục tiêu của tôi).
  Giữa: **Việc hôm nay + quá hạn** · **Khách "Đừng quên"** · **Khách mới được chia (7 ngày)** — thay Bảng tin (công ty trao đổi qua Zalo).
  Phải: **Doanh thu của tôi** tháng này / tháng cao nhất năm / kỷ lục + % mục tiêu.
- **Người bán hàng xuất sắc** (Bán hàng → tab đầu): doanh thu cá nhân + công ty (tháng này, tháng cao nhất năm, kỷ lục); top 3; bảng xếp hạng
  (Doanh số · Doanh thu · Đã thu · Số đơn); biểu đồ doanh thu theo ngày. Đơn không người thực hiện hiện "Hệ thống" (không để dòng trống tên).

## 5F. Thông báo (chuông)
- Chuông góc trên + số chưa đọc; bảng trượt: tab **Quan trọng · Khách hàng · Công việc · Bán hàng · Tất cả**; dòng "LOẠI: tiêu đề" + nội dung + thời gian + ✓ đã đọc;
  Đọc tất cả; Xem danh sách thông báo (trang riêng, lọc chưa đọc). Bấm dòng → mở đúng khách / việc / đơn.
- Sinh ra từ: @nhắc tên (trao đổi khách / việc) · được giao việc · việc sắp hạn (trước 1 giờ) / quá hạn · được chia khách / cơ hội · khách bị thu hồi ·
  đơn / báo giá chờ duyệt (người có quyền Duyệt) · đơn được duyệt / bị huỷ (người thực hiện) · luật nhắc tạo việc.
- **Gom** (phần mềm cũ 10.000+ chưa đọc): luật / thao tác hàng loạt tạo nhiều việc → 1 thông báo "N việc mới"; cùng việc + cùng loại còn chưa đọc → cập nhật, không thêm dòng.
- **Cài đặt thông báo theo người** (tắt loại nào). Không gửi cho chính người làm. Thông báo cũ hơn 90 ngày đã đọc tự xoá.

## Không làm ở lượt này
Bảng tin mạng nội bộ · chat nội bộ · KPI nhiều chỉ tiêu (chỉ mục tiêu doanh số) · Phản hồi · Optin form · Support Ticket · Affiliate 2 cấp ·
"Chuyên cần" · so sánh 2 kỳ trên cùng biểu đồ (chỉ "so kỳ trước" ở báo cáo sản phẩm) · gửi thông báo ra Zalo / điện thoại.

## Chỗ chưa chắc (làm theo mặc định, báo Duy)
1. Doanh số = trước chiết khấu; Doanh thu = tổng khách phải trả (gồm VAT, phí). Kế toán muốn doanh thu chưa VAT thì đổi.
2. Báo cáo chỉ tính đơn Đã duyệt / Hoàn thành, theo ngày đặt (không theo ngày duyệt).
3. "Lịch hẹn" ở Telesales = mọi công việc gắn khách (không riêng 1 loại việc).
4. Mục tiêu đặt theo người; mục tiêu phòng = tổng người trong phòng (không đặt riêng cho phòng).
5. Trang mở đầu sau đăng nhập vẫn là Danh sách khách (Trang chủ là 1 mục menu) — đổi thì báo.
6. (5D) Doanh thu từng sản phẩm = thành tiền dòng (sau CK dòng, gồm VAT dòng); chiết khấu cả đơn + phí vận chuyển / lắp đặt không chia vào sản phẩm.
7. (5D) Báo cáo Chiến dịch mặc định xem **Mọi lúc** (các báo cáo khác mặc định Tháng này).
8. (5E) Bảng "Người bán hàng xuất sắc" cho **mọi người có quyền Đơn hàng** xem doanh thu cả công ty (như phần mềm cũ). Muốn giấu thì thêm quyền riêng.
9. (5E) Menu **Bán hàng** giờ mở tab "Người bán hàng xuất sắc" trước (trước đây mở Đơn hàng).
10. (5F) Việc quá hạn chỉ báo nếu quá hạn trong 24 giờ gần nhất (việc quá hạn lâu rồi không báo, tránh dồn hàng trăm thông báo khi mới bật).
