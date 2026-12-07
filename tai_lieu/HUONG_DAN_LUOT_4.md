# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 4: SẢN PHẨM, BÁO GIÁ, ĐƠN HÀNG, THANH TOÁN

> Bản 0.6.0 · cập nhật 08/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot4/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 4 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Menu Bán hàng

Menu trái **Bán hàng** có các tab:

- **Sản phẩm**: danh sách hàng hoá / dịch vụ công ty bán (mục 2).
- **Báo giá** (sắp có — phần 4D).
- **Đơn hàng** (sắp có — phần 4B).

Ai thấy tab nào là theo **nhóm quyền** (mục 4).

## 2. Sản phẩm

### Danh sách sản phẩm

![Danh sách sản phẩm](anh/luot4/may_tinh_78_ds_san_pham.png)

- **Tab**: Tất cả · Mới (thêm trong 30 ngày) · Ngừng bán · Đã xoá. Mỗi tab có số đếm.
- **Tìm**: tên, mã, mã vạch.
- **Lọc**: nhóm sản phẩm (chọn nhóm cha thì ra cả nhóm con), thương hiệu.
- **Sắp xếp**: mới thêm · tên A→Z · mã A→Z · giá cao trước.
- **Cột**: ảnh · tên + mô tả ngắn · mã · nhóm · đơn vị · giá bán lẻ · giá bán buôn · **giá mua** (chỉ người có quyền "Lợi nhuận ĐH").
- Bấm 1 dòng để mở / sửa sản phẩm.
- Chưa có cột **Tồn kho**: VENTEK đang quản lý tồn ở sàn, sẽ nối sau.

### Thêm / sửa sản phẩm

![Form sản phẩm](anh/luot4/may_tinh_76_form_san_pham.png)

- **Mã sản phẩm\*** (không trùng với sản phẩm khác, không phân biệt hoa thường) · **Tên sản phẩm\***.
- **Nhóm sản phẩm · Đơn vị tính · Thương hiệu · Xuất xứ (quốc gia)**: chọn từ danh mục (mục 3). Thiếu thì nhờ bộ phận Quản trị thêm.
- **Mô tả ngắn** (hiện dưới tên trong danh sách) · **Mô tả**. Dán chữ có mã HTML từ web vào thì hệ thống tự bỏ mã, giữ chữ.
- **Giá**: bán lẻ · bán buôn · bán online · **giá mua** (chỉ người có quyền "Lợi nhuận ĐH" thấy và sửa). Gõ số, ô tự thêm dấu chấm.
- **VAT (%)**: để trống = không chịu thuế.
- **Sản phẩm dịch vụ** · **Ngừng bán** (sản phẩm vẫn giữ, chỉ không hiện khi lên đơn) · Trọng lượng (gram) · Mã vạch.
- **Ảnh**: lưu sản phẩm xong mới tải ảnh lên được (.jpg / .png / .webp, tối đa 10 MB).
- Nút **Lưu và thêm tiếp** (khi thêm mới): lưu xong mở ngay form trống.
- **Xoá**: sản phẩm sang tab "Đã xoá", khôi phục được. Mã của sản phẩm đã xoá dùng lại được cho sản phẩm mới; khi đó muốn khôi phục sản phẩm cũ phải đổi mã sản phẩm mới trước (hệ thống báo rõ).

### Nhập / tải Excel

![Nhập sản phẩm từ Excel](anh/luot4/may_tinh_77_nhap_san_pham.png)

1. Bấm **Nhập Excel** → tải **tệp mẫu** → điền mỗi sản phẩm 1 dòng (giữ dòng tên cột).
2. Chọn tệp → bấm **Kiểm tra**: xem trước sẽ thêm / cập nhật / bỏ qua bao nhiêu, dòng nào lỗi và vì sao. **Chưa ghi gì.**
3. Bấm **Nhập** để ghi thật.

- Ô **Cập nhật sản phẩm đã có (trùng mã)**: không tích thì dòng trùng mã bị bỏ qua; tích thì ghi đè theo tệp.
- Ô **Tự thêm nhóm / đơn vị / thương hiệu / xuất xứ chưa có**: không tích thì dòng có tên lạ bị báo lỗi (giữ danh mục sạch); tích thì hệ thống tự thêm, và báo rõ đã thêm những gì.
- Mã lặp 2 lần trong cùng tệp: dòng sau báo lỗi.
- **Tải Excel**: tải đúng danh sách đang lọc (cần quyền "Download sản phẩm"). Có ghi nhật ký.

## 3. ⚙ Danh mục bán hàng (Cài đặt)

![Nhóm sản phẩm](anh/luot4/may_tinh_75_nhom_san_pham.png)

Cài đặt có thêm 6 danh mục:

| Danh mục | Ghi chú |
|---|---|
| **Nhóm sản phẩm** | Dạng **cây** (chọn "Nhóm cha"). Mặc định: Hoá chất · Phụ kiện · Máy móc / thiết bị · Dịch vụ. |
| **Thương hiệu** | Mặc định trống. |
| **Xuất xứ** | Chỉ ghi **quốc gia** (Việt Nam, Đài Loan, Đức…), không ghi thương hiệu. |
| **Đơn vị tính** | Cái · Bộ · Chai · Can · Thùng · Hộp · Gói · Lít · Kg · Mét · Cuộn · Lần. |
| **Nguồn đơn hàng** | Danh mục **riêng**, khác nguồn khách: Website · Facebook · Zalo · TikTok Shop · Shopee · Sale tự tìm · Khách giới thiệu · Đại lý. |
| **Hình thức thanh toán** | Tiền mặt · Chuyển khoản · COD (thu hộ khi giao). Không để 2 mục trùng nghĩa. |

- Mỗi danh mục **không cho 2 mục trùng tên** (không phân biệt hoa thường).
- Phần mềm cũ để lẫn: thương hiệu nằm ở 3 chỗ (nhóm, hãng, xuất xứ), "Đài Loan" nằm trong đơn vị tính. Ở đây mỗi thứ 1 chỗ.
- Xoá mục đang có sản phẩm dùng thì mục đó chỉ bị **ẩn** (sản phẩm cũ vẫn giữ). Nhóm còn nhóm con cũng chỉ ẩn.
- Nhóm cha không được là chính nó hoặc nhóm con của nó.

## 4. ⚙ Quyền (Cài đặt → Phân quyền)

Bảng quyền có thêm, đúng thứ tự phần mềm cũ:

- **CRM → Bán hàng**:
  - **Báo giá** (Truy cập · Thêm · Sửa · Xoá · Duyệt · Xem tất cả).
  - **Đơn hàng bán** (đủ 7 ô: thêm **Duyệt** và **Thanh toán**).
  - **Download ĐH bán** · **Lợi nhuận ĐH** (thấy giá mua / lợi nhuận).
  - **Đơn hàng bán / Báo giá của phòng ban trực thuộc**.
- **CRM → Dùng chung**: **Sản phẩm** (Truy cập · Thêm · Sửa · Xoá) · **Download sản phẩm**.

Quyền mặc định (Quản trị sửa được):

| Nhóm | Sản phẩm | Giá mua / lợi nhuận |
|---|---|---|
| Ban Giám Đốc | Đủ + tải Excel | Có |
| Sales Admin | Đủ + tải Excel | **Không** |
| Trưởng nhóm / Nhân viên kinh doanh | Chỉ xem | Không |
| Kế toán | Xem, thêm, sửa + tải Excel | Có |
| Kho · Kỹ thuật · Marketing · Chỉ xem | Chỉ xem | Không |

Giá mua là dữ liệu nhạy cảm nên mặc định chỉ Ban Giám Đốc và Kế toán thấy.
