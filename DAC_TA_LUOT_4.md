# Đặc tả Lượt 4 — Sản phẩm, báo giá, đơn hàng, thanh toán, mẫu in (08/12/2026)

Theo `KE_HOACH_DAY_DU.md` mục 6 + bản khảo sát quản trị lượt 4 (mục 4.1–4.7) + mục 9 (lỗi phần mềm cũ không lặp lại).
Duy 08/12: "ok làm, xong làm lượt 4 luôn". Làm liền các phần, gom câu hỏi hỏi 1 lần cuối.
Cách làm như Lượt 3: mỗi phần code → test tự động + Edge 2 cỡ màn hình + tự xem ảnh → tài liệu `tai_lieu/HUONG_DAN_LUOT_4.md`
→ VERSION → KE_HOACH → commit trên máy. Chỉ dữ liệu giả; không đưa lên máy chủ / GitHub; không nhập sản phẩm / khách thật.

Tiền: đồng (VND), số nguyên, không số lẻ. Mọi phép tính tiền làm ở máy chủ (giao diện chỉ xem trước).

## 4A. Nền bán hàng: quyền, danh mục, sản phẩm
- Quyền mới (Cài đặt → Phân quyền), thứ tự như phần mềm cũ, dưới "CRM":
  - **Bán hàng**: Báo giá (Truy cập · Thêm · Sửa · Xoá · Duyệt · Xem tất cả) · Đơn hàng bán (đủ 7 ô, có Duyệt + Thanh toán) ·
    Download ĐH bán · Lợi nhuận ĐH (thấy giá nhập / lợi nhuận) · Đơn hàng bán của phòng ban trực thuộc · Báo giá của phòng ban trực thuộc.
  - **Dùng chung**: Sản phẩm (Truy cập · Thêm · Sửa · Xoá) · Download sản phẩm.
- **Cài đặt → Bán hàng** (danh mục, xoá mềm, có "Đã xoá"):
  - Nhóm sản phẩm (dạng **cây**), Thương hiệu, Xuất xứ (quốc gia), Đơn vị tính — **tách riêng**, không cho gõ thương hiệu vào xuất xứ
    (phần mềm cũ đang lẫn: "Đài Loan" ở đơn vị tính, "Toyota" ở xuất xứ).
  - Nguồn đơn hàng (danh mục riêng, khác nguồn khách) · Hình thức thanh toán (không trùng nghĩa: Tiền mặt · Chuyển khoản · COD thu hộ).
- **Bán hàng → Sản phẩm**: tab Tất cả · Mới (30 ngày) · Ngừng bán · Đã xoá; tìm tên / mã; lọc nhóm, thương hiệu.
  Cột: ảnh · tên + mô tả ngắn · mã · đơn vị · giá bán lẻ · giá bán buôn. (Tồn kho: chưa — VENTEK tồn ở sàn, nối sau.)
- Form sản phẩm: **Mã\*** (không trùng) · **Tên\*** · Nhóm · Đơn vị · Thương hiệu · Xuất xứ · Mô tả ngắn · Mô tả · Giá bán lẻ · Giá bán buôn ·
  Giá bán online · Giá mua (chỉ ai có "Lợi nhuận ĐH" thấy) · VAT (Không chịu thuế / %) · Sản phẩm dịch vụ · Trọng lượng (gram) · Mã vạch · Ảnh.
  Mô tả là chữ thường (không HTML thô).
- Nhập / xuất Excel sản phẩm: tệp mẫu → xem trước (dòng lỗi, dòng trùng mã) → nhập (thêm mới hoặc cập nhật theo mã).

## 4B. Đơn hàng bán
- **Bán hàng → Đơn hàng**: 9 tab như phần mềm cũ: Tất cả · Chờ duyệt · Đã duyệt · Đã hủy · Chưa thanh toán · Đã thanh toán ·
  Đã hoàn thành · Đã thu trong kỳ · Kỳ thanh toán. Tìm mã đơn / khách / SĐT; lọc thời gian, người thực hiện, nguồn đơn.
- Form (trang riêng, đúng thứ tự): Thông tin khách hàng (tìm + thêm nhanh khách) → Thông tin đơn (Mã · Ngày đặt · **Người thực hiện\*** ·
  **Nguồn đơn\*** · Mã vận đơn · Địa chỉ giao · Chiến dịch / Cơ hội · Báo giá) → Sản phẩm (Mã · Tên · ĐVT · SL · Đơn giá · CK % / đ · VAT % · Thành tiền) →
  Thanh toán (**Phương thức\*** · phí vận chuyển · chiết khấu đơn · VAT đơn · phí lắp đặt · **Tổng cộng**) → **Kỳ thanh toán** (nội dung · % · số tiền · hạn) → Điều khoản · Ghi chú.
- Cách tính (máy chủ): dòng = SL × đơn giá − CK dòng, + VAT dòng. Tổng tiền hàng = Σ dòng. Tổng cộng = tiền hàng − CK đơn + VAT đơn + phí vận chuyển + phí lắp đặt.
  Kỳ thanh toán: tổng các kỳ phải bằng Tổng cộng (nhập % thì máy tự ra số tiền, dồn số lẻ vào kỳ cuối).
- Trạng thái duyệt: Chờ duyệt → Đã duyệt → Đã hoàn thành; Đã hủy. Cài đặt "Dùng duyệt đơn hàng" tắt thì đơn tạo xong là Đã duyệt.
  Tuỳ chọn **"Người tạo không được tự duyệt đơn của mình"** (phần mềm cũ: Sales tự tạo + tự duyệt trong 1 phút). Tuỳ chọn "Không cho sửa đơn đã duyệt".
- Chi tiết đơn: Sao chép · Hủy · Duyệt · Hoàn thành · **Thanh toán** · In; cột phải: quy trình (Tạo → Duyệt), kỳ thanh toán, lịch sử thanh toán; trao đổi + nhật ký.
- Đơn do hệ thống tạo (sau này: web / sàn) đứng tên người tạo **"Hệ thống"**, không đứng tên giám đốc.

## 4C. Thanh toán (phiếu thu) + cập nhật khách
- Nút **Thanh toán** (cần ô Thanh toán của Đơn hàng bán): số tiền (mặc định = còn phải thu), ngày, hình thức, ghi chú, chọn kỳ (mặc định kỳ sớm nhất chưa đủ).
  Không cho thu quá số còn lại. Huỷ phiếu thu được (ghi lý do, nhật ký).
- **Mỗi khoản thu trừ vào kỳ** (sửa lỗi phần mềm cũ: kỳ 100% vẫn "Chưa thanh toán" dù đã thu đủ): thu theo kỳ đã chọn, thừa thì dồn sang kỳ kế tiếp.
- Trạng thái thanh toán: Chưa thanh toán · Thanh toán một phần · Đã thanh toán.
- Khách: Số đơn · Tổng giá trị đơn · Đã thu · Lần mua gần nhất (chỉ tính đơn Đã duyệt / Hoàn thành). Ô "Giá trị đơn" ở trang khách có số thật.
  "Hình thức đơn" tự ghi: Đơn lần đầu / Đơn tái mua.

## 4D. Báo giá + quy trình duyệt
- **Bán hàng → Báo giá**: tab Tất cả · Chờ duyệt · Đã duyệt · Đã tạo đơn hàng · Chưa tạo đơn hàng · Đã xóa. Dòng Tổng cuối bảng.
- Form: khách → Mã · **Lần báo giá** · Ngày tạo · Ngày hết hạn · Người thực hiện · Tiêu đề (nội dung ngắn) · Mô tả → sản phẩm → thanh toán (như đơn, không có kỳ).
- Nút **Tạo đơn hàng từ báo giá** (chép khách + sản phẩm + phí); báo giá ghi "Đã tạo đơn hàng".
- **Cài đặt → Quy trình duyệt**: Dùng duyệt Đơn hàng · Dùng duyệt Báo giá · Không cho sửa đơn đã duyệt · Không cho sửa báo giá đã duyệt ·
  Người tạo không được tự duyệt. Ai duyệt = ô **Duyệt** trong bảng quyền.

## 4E. Nối với khách / chiến dịch / luật
- Cơ hội: nút **Thành công & tạo đơn hàng** (mở form đơn điền sẵn khách + chiến dịch + cơ hội; lưu đơn thì cơ hội Thành công với số tiền = tổng đơn).
- Trang khách: tab **Đơn hàng** và **Báo giá**.
- Tự thêm khách vào chiến dịch (3F) thêm điều kiện: **không đặt hàng N ngày** · **từ đơn hàng** (thời gian tạo đơn, giá trị đơn, có sản phẩm X).
- Luật đổi mối quan hệ (3F) thêm sự kiện **có đơn hàng đầu tiên** (đơn được duyệt).
- Luật nhắc chăm sóc (2G) thêm điều kiện: **chưa mua lại N ngày** · **báo giá chưa thành đơn N ngày**.

## 4F. Mẫu in
- Xem trước rồi In / lưu PDF (dùng In của trình duyệt): **Báo giá · Đơn hàng bán · Phiếu thu · Biên bản giao nhận / Hợp đồng (từ đơn)**.
- Có logo + thông tin **pháp nhân** (Cài đặt → Thông tin công ty: tên, địa chỉ, MST, số TK, người đại diện). Hợp đồng chọn pháp nhân bên bán
  (phần mềm cũ cố định TAHICO). Mẫu in không hiện giá nhập / lợi nhuận.

## Không làm ở lượt này (ghi rõ để Duy biết)
Chính sách giá / tặng quà (TAHICO gần như không dùng) · Hợp đồng bán đầy đủ (tab gia hạn…) · Tồn kho / kho · Quét mã vạch · Giao vận ·
Tích điểm · Trường tự tạo cho đơn · Nhập đơn từ Excel · Nối sàn TikTok / Shopee / MISA (làm sau, khi chú chốt).

## Chỗ chưa chắc (làm theo mặc định, báo Duy)
1. "Người tạo không được tự duyệt": mặc định **tắt** (giống phần mềm cũ), Quản trị bật trong Cài đặt.
2. Dùng duyệt đơn: mặc định **bật** (như TAHICO). Duyệt báo giá: mặc định **tắt**.
3. Không cho thu quá số còn phải thu (phần mềm cũ có "Tiền thừa").
4. Thu tiền được khi đơn Chờ duyệt? → **không**: phải Đã duyệt (hoặc tắt duyệt đơn).
5. Đơn đã có phiếu thu thì không huỷ được — phải huỷ phiếu thu trước.
