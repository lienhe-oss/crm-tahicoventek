# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 4: SẢN PHẨM, BÁO GIÁ, ĐƠN HÀNG, THANH TOÁN

> Bản 0.6.5 · cập nhật 08/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot4/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 4 đã đủ 6 phần: sản phẩm, đơn hàng, thu tiền, báo giá, nối với khách / chiến dịch / luật, mẫu in.

---

## 1. Menu Bán hàng

Menu trái **Bán hàng** có các tab:

- **Sản phẩm**: danh sách hàng hoá / dịch vụ công ty bán (mục 2).
- **Báo giá**: báo giá gửi khách, duyệt xong bấm 1 nút ra đơn hàng (mục 4).
- **Đơn hàng**: đơn hàng bán (mục 3). Bấm menu Bán hàng sẽ mở thẳng Đơn hàng (ai không có quyền đơn hàng thì mở Sản phẩm).

Ai thấy tab nào là theo **nhóm quyền** (mục 6).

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
- **Nhóm sản phẩm · Đơn vị tính · Thương hiệu · Xuất xứ (quốc gia)**: chọn từ danh mục (mục 5). Thiếu thì nhờ bộ phận Quản trị thêm.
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

## 3. Đơn hàng bán

### Danh sách đơn hàng

![Danh sách đơn hàng](anh/luot4/may_tinh_82_ds_don_hang.png)

- **Tab** (có số đếm): Tất cả · Chờ duyệt · Đã duyệt · Đã hủy · Chưa thanh toán · Đã thanh toán · Đã hoàn thành.
  ("Chưa thanh toán" không tính đơn đã hủy.)
- 2 tab đặc biệt cho kế toán / thu nợ (bảng khác, có dòng Tổng):
  - **Đã thu trong kỳ**: từng **phiếu thu** (còn hiệu lực). Ô ngày lọc theo **ngày thu**; lọc thêm **hình thức thu** (tiền mặt / chuyển khoản…).
    Vd: chọn từ 01/12 đến 31/12 = tổng tiền đã thu trong tháng 12.
  - **Kỳ thanh toán**: các kỳ **còn phải thu** của đơn đã duyệt, xếp theo **hạn** (kỳ **quá hạn** chữ đỏ, lên đầu). Ô ngày lọc theo hạn.
- **Tìm**: mã đơn · tên / SĐT / mã khách · mã vận đơn.
- **Lọc**: ngày đặt từ – đến · người thực hiện · nguồn đơn. Nút **Bỏ lọc** xoá hết điều kiện.
- Cuối bảng có dòng **Tổng**: tổng cộng · đã thu · còn lại của các đơn đang lọc.
- Mỗi đơn có 2 nhãn: **trạng thái duyệt** (Chờ duyệt / Đã duyệt / Đã hoàn thành / Đã hủy) và **thanh toán** (Chưa / Một phần / Đã thanh toán).

**Ai thấy đơn nào** (theo nhóm quyền):
- Có ô **Xem tất cả** ở dòng "Đơn hàng bán" → mọi đơn.
- Không có → đơn mình **thực hiện** hoặc mình **tạo**; có thêm quyền "Đơn hàng bán của phòng ban trực thuộc" → cả đơn của người trong phòng mình và phòng con.

### Thêm đơn hàng

![Form đơn hàng](anh/luot4/may_tinh_80_form_don_hang.png)

Bấm **+ Thêm đơn hàng**, điền theo thứ tự:

1. **Thông tin khách hàng**: gõ tên / SĐT / mã khách rồi chọn. Khách chưa có → **+ Thêm nhanh khách** (tên + SĐT + địa chỉ; khách mới do mình phụ trách).
   Khách trong Hộp chờ (chưa có SĐT) chưa lên đơn được.
2. **Thông tin đơn hàng**: mã đơn **tự sinh** khi lưu (DH/2026/000001) · ngày đặt (mặc định hôm nay) · **Người thực hiện\*** · **Nguồn đơn\*** · mã vận đơn ·
   địa chỉ giao (tự điền địa chỉ khách, sửa được).
   - Nhân viên chỉ chọn được **chính mình** làm người thực hiện; trưởng nhóm chọn được người trong phòng mình; Sales Admin / người Xem tất cả chọn được mọi người.
3. **Sản phẩm**: mỗi dòng gõ mã / tên ở ô "Mã sản phẩm" rồi chọn → máy tự điền tên, đơn vị, **giá bán lẻ**, VAT (sửa được, vd đổi sang giá buôn).
   Danh sách gợi ý hiện cả giá lẻ và giá buôn; chỉ hiện sản phẩm **đang bán**.
   - Hàng / dịch vụ không có trong danh mục (vd công lắp đặt): để trống ô mã, gõ thẳng tên + đơn giá.
   - **Chiết khấu** từng dòng: chọn **%** hoặc **đ**. **VAT %** để trống = không chịu thuế.
   - **Thành tiền** = SL × đơn giá − chiết khấu + VAT.
4. **Thanh toán**: **Phương thức\*** · chiết khấu đơn (% hoặc đ) · VAT đơn (%) · phí vận chuyển · phí lắp đặt.
   **Tổng cộng** = tổng tiền hàng − chiết khấu đơn + VAT đơn + phí vận chuyển + phí lắp đặt. Số trên màn hình là xem trước; **máy chủ tính lại khi lưu** (đúng tới từng đồng).
5. **Kỳ thanh toán** (không bắt buộc): để trống = thanh toán 1 lần. Nút **Mẫu: cọc 30% / giao 70%** điền nhanh 2 kỳ.
   - Nhập **%** thì máy tự ra số tiền (số lẻ dồn vào kỳ cuối); để trống % thì gõ số tiền.
   - **Tổng các kỳ phải bằng tổng cộng** — dòng dưới bảng báo ✓ khi khớp. Không khớp thì không lưu được.
6. **Điều khoản** · **Ghi chú** → bấm **Tạo đơn hàng**.

Trang khách có thêm dòng trao đổi "Tạo đơn hàng DH/… — số tiền".

### Chi tiết đơn

![Chi tiết đơn hàng](anh/luot4/may_tinh_81_chi_tiet_don.png)

- Nút (chỉ hiện nút mình được bấm):
  - **✓ Duyệt**: đơn Chờ duyệt; người có ô **Duyệt** ở dòng "Đơn hàng bán".
  - **Hoàn thành**: đơn Đã duyệt → Đã hoàn thành (khi đã giao xong).
  - **Sửa**: đơn Chờ duyệt / Đã duyệt (trừ khi Cài đặt bật "Không cho sửa đơn đã duyệt"). Sửa số lượng / giá thì tổng và các kỳ % tự tính lại.
  - **Sao chép**: mở form đơn mới điền sẵn khách + sản phẩm + thanh toán (ngày đặt = hôm nay).
  - **Hủy đơn**: bắt buộc ghi **lý do**; cần ô **Xoá** ở dòng "Đơn hàng bán". Đơn hủy vẫn giữ ở tab "Đã hủy", không sửa được nữa.
- Cột trái: thông tin đơn · bảng sản phẩm · tổng cộng · đã thu · còn phải thu · **trao đổi** (ghi chú nội bộ về đơn + dòng hệ thống: tạo, duyệt, hủy…).
- Cột phải: **Quy trình** (Tạo → Duyệt → Hoàn thành, ai làm, lúc nào) · **Kỳ thanh toán** · **Nhật ký** (bấm để mở: ai sửa gì, trước → sau).
- Người có quyền **"Lợi nhuận ĐH"** thấy thêm cột **Giá mua** và khung **Lợi nhuận gộp** = doanh thu thuần (trước VAT, đã trừ chiết khấu) − giá vốn.
  Giá mua được **chụp lúc lên đơn**: sau này đổi giá mua sản phẩm, đơn cũ vẫn giữ giá vốn cũ.
- Đơn do hệ thống tự tạo (sau này: từ web / sàn) đứng tên người tạo **"Hệ thống"**.

### Thu tiền (phiếu thu)

![Đơn đã thanh toán](anh/luot4/may_tinh_83_da_thanh_toan.png)

1. Ở trang đơn bấm **💰 Thanh toán** (chỉ hiện khi đơn **Đã duyệt / Đã hoàn thành**, còn tiền phải thu, và nhóm quyền có ô **Thanh toán**
   ở dòng "Đơn hàng bán" — mặc định: Ban Giám Đốc, Sales Admin, Trưởng nhóm kinh doanh, Kế toán).
2. Điền: **Số tiền** (sẵn = số còn phải thu) · **Ngày thu** (không được sau hôm nay) · **Hình thức** (sẵn theo đơn) ·
   **Trừ vào kỳ** (sẵn = kỳ sớm nhất còn thiếu) · Ghi chú → **Ghi nhận thu tiền**.
3. Hệ thống tạo phiếu thu mã **PT/2026/000001**, ghi vào trao đổi của đơn và của khách.

- **Không thu quá** số còn phải thu (phần mềm cũ có "tiền thừa" làm rối sổ). Đơn **Chờ duyệt** chưa thu được.
- Mỗi khoản thu **trừ thẳng vào kỳ**: thu nhiều hơn số còn của kỳ đã chọn thì phần thừa tự dồn sang kỳ sau.
  Bảng kỳ hiện **Đủ ✓** khi kỳ đã thu đủ. (Phần mềm cũ: kỳ 100% vẫn ghi "Chưa thanh toán" dù đã thu đủ — đã sửa.)
- Nhãn thanh toán của đơn tự đổi: Chưa thanh toán → **Thanh toán một phần** → **Đã thanh toán**.
- **Lịch sử thanh toán** (cột phải): từng phiếu, người thu, trừ vào kỳ nào. **Hủy phiếu** (ghi lý do) khi ghi nhầm: phiếu vẫn giữ (gạch ngang),
  số đã thu + kỳ tự tính lại.
- Đơn đã có phiếu thu thì **không hủy đơn được** — hủy phiếu thu trước.
- **Sửa đơn** khi đã thu: số đã thu giữ nguyên, tự chia lại vào kỳ mới. Không cho sửa tổng cộng xuống dưới số đã thu.

![Tab Đã thu trong kỳ](anh/luot4/may_tinh_84_da_thu_trong_ky.png)

### Đơn lần đầu / tái mua · số liệu ở trang khách

- Lúc đơn thành **Đã duyệt**, hệ thống tự ghi **Hình thức đơn**: **Đơn lần đầu** (khách chưa có đơn đã duyệt nào khác) hoặc **Đơn tái mua**.
- Trang khách: ô **Giá trị đơn (N đơn)** = tổng giá trị các đơn **Đã duyệt / Đã hoàn thành** (không tính đơn chờ duyệt / đã hủy).
  Rê chuột vào ô để xem: đã thu · còn nợ · lần mua gần nhất. Chỉ người có quyền vào Đơn hàng bán mới thấy.

## 4. Báo giá

![Danh sách báo giá](anh/luot4/may_tinh_87_ds_bao_gia.png)

### Danh sách báo giá

- Tab: **Tất cả · Chờ duyệt · Đã duyệt · Đã tạo đơn hàng · Chưa tạo đơn hàng · Đã xoá** (số bên cạnh = số báo giá).
- Lọc: ô tìm (mã / tiêu đề / tên, SĐT khách) · từ ngày – đến ngày (theo ngày tạo) · người thực hiện.
- Cột **Hết hạn** tô đỏ khi báo giá đã quá ngày hết hạn mà chưa thành đơn. Dòng cuối = tổng tiền các báo giá đang lọc.
- Không có quyền **Xem tất cả** thì chỉ thấy báo giá mình thực hiện / mình tạo (cộng báo giá của phòng mình nếu có quyền phòng ban).

### Thêm báo giá

Bấm **+ Thêm báo giá** (hoặc **Sao chép** từ báo giá cũ). Form giống form đơn hàng (mục 3), khác ở:

- **Lần báo giá**: để trống thì máy tự đếm (khách đã có 2 báo giá → báo giá mới là lần 3); sửa tay được.
- **Ngày tạo** · **Ngày hết hạn** (không được trước ngày tạo; để trống = không hạn) · **Tiêu đề** · **Mô tả**.
- Không có nguồn đơn, mã vận đơn, địa chỉ giao, kỳ thanh toán (những thứ này điền khi lên đơn).
- Sản phẩm, chiết khấu từng dòng / cả báo giá, VAT, phí vận chuyển, phí lắp đặt: tính y như đơn hàng.
- Khách trong Hộp chờ (chưa có SĐT) chưa báo giá được.

Tạo xong, trang khách có dòng trao đổi "Báo giá BG/… (lần N) — số tiền".

### Chi tiết báo giá

![Chi tiết báo giá](anh/luot4/may_tinh_85_chi_tiet_bao_gia.png)

- Nút: **Tạo đơn hàng từ báo giá** · **✓ Duyệt** · **Sửa** · **Sao chép** · **Xoá** (báo giá xoá nằm ở tab Đã xoá, bấm **Khôi phục** để lấy lại).
- Cột phải: **Quy trình** (Tạo → Duyệt → Tạo đơn hàng) · **Trao đổi** · **Nhật ký**.
- Người có quyền "Lợi nhuận ĐH" thấy khung lợi nhuận gộp như ở đơn hàng.

### Tạo đơn hàng từ báo giá

![Tạo đơn từ báo giá](anh/luot4/may_tinh_86_don_tu_bao_gia.png)

1. Ở báo giá **Đã duyệt** bấm **Tạo đơn hàng từ báo giá** (cần quyền Thêm ở dòng "Đơn hàng bán").
2. Form đơn mở ra, điền sẵn khách, sản phẩm, chiết khấu, VAT, phí, điều khoản. Chọn thêm **Nguồn đơn** + **Phương thức thanh toán**, sửa gì thì sửa.
3. Bấm **Tạo đơn hàng**. Báo giá chuyển sang **Đã tạo đơn**; đơn có dòng **Từ báo giá BG/…** bấm được để quay lại.

- Mỗi báo giá chỉ ra **1 đơn**. Hủy đơn đó (vd khách đổi ý) thì báo giá tự về **Chưa tạo đơn** và nút Tạo đơn hiện lại.
- Báo giá **Chờ duyệt** chưa tạo đơn được.

### ⚙ Tuỳ chọn duyệt báo giá

Ở Cài đặt → **Quy trình duyệt (bán hàng)** (mục 5) có thêm 2 tuỳ chọn:

| Tuỳ chọn | Mặc định | Ý nghĩa |
|---|---|---|
| **Dùng duyệt báo giá** | Tắt | Tắt thì báo giá tạo xong là **Đã duyệt** luôn, tạo đơn ngay được. Bật thì phải có người duyệt trước. |
| **Không cho sửa báo giá đã duyệt** | Tắt | Bật thì báo giá đã duyệt không sửa được (muốn đổi: tạo báo giá lần mới). |

Tuỳ chọn **"Người tạo không được tự duyệt"** áp dụng cho cả báo giá.

## 5. ⚙ Danh mục bán hàng (Cài đặt)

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
- Xoá **nguồn đơn / hình thức thanh toán** đang có đơn dùng cũng chỉ **ẩn**: đơn mới không chọn được nữa, đơn cũ vẫn giữ và vẫn sửa được.

### ⚙ Quy trình duyệt (bán hàng)

![Quy trình duyệt](anh/luot4/may_tinh_79_quy_trinh_ban.png)

Cài đặt → **Quy trình duyệt (bán hàng)** (cần quyền Cài đặt CRM):

| Tuỳ chọn | Mặc định | Ý nghĩa |
|---|---|---|
| **Dùng duyệt đơn hàng** | Bật | Tắt thì đơn tạo xong là **Đã duyệt** luôn. |
| **Không cho sửa đơn đã duyệt** | Tắt | Bật thì đơn đã duyệt không ai sửa được (muốn đổi: hủy, tạo đơn mới). |
| **Người tạo không được tự duyệt** | Tắt | Bật thì người tạo / người thực hiện không duyệt được đơn của chính mình. Phần mềm cũ có chuyện Sales tự tạo rồi tự duyệt trong 1 phút. |

Ai được duyệt = ô **Duyệt** ở dòng "Đơn hàng bán" trong bảng quyền (mặc định: Ban Giám Đốc, Sales Admin, Trưởng nhóm kinh doanh, Kế toán).

## 6. ⚙ Quyền (Cài đặt → Phân quyền)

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

## 7. Nối bán hàng với khách, chiến dịch, luật

### Cơ hội thành công → tạo đơn hàng

![Thành công & tạo đơn hàng](anh/luot4/may_tinh_88_don_tu_co_hoi.png)

1. Ở trang cơ hội bấm **✓ Thành công** (hoặc kéo thẻ sang cột Thành công).
2. Hộp hỏi số tiền có thêm nút **Thành công & tạo đơn hàng** (ai có quyền Thêm đơn hàng mới thấy).
3. Form đơn mở ra, điền sẵn **khách + chiến dịch + cơ hội** (không đổi khách được). Thêm sản phẩm, nguồn đơn, phương thức thanh toán → **Tạo đơn hàng**.
4. Lưu đơn xong, cơ hội tự thành **Thành công** với **số tiền = tổng cộng của đơn**. Trang đơn có dòng "Cơ hội" bấm để quay lại.

- Bấm **Huỷ** ở form đơn thì cơ hội vẫn giữ nguyên (chưa thành công).
- Cơ hội đã thành công rồi thì không đánh dấu lại được — muốn lên thêm đơn thì tạo đơn thường.

### Trang khách: tab Đơn hàng · Báo giá

![Tab đơn hàng ở trang khách](anh/luot4/may_tinh_89_tab_don_khach.png)

- Trang khách có thêm tab **Đơn hàng (N)** và **Báo giá (N)** (ai có quyền mới thấy; chỉ đếm những đơn / báo giá mình được xem).
- Nút **+ Thêm đơn hàng / + Thêm báo giá** trong tab: form mở ra đã chọn sẵn khách này.

### ⚙ Tự thêm khách vào chiến dịch: khối "Từ đơn hàng"

![Khối Từ đơn hàng](anh/luot4/may_tinh_91_tu_them_tu_don.png)

Chiến dịch → bước **④ Tự động thêm khách** có thêm khối **Từ đơn hàng** (chỉ tính đơn **Đã duyệt / Đã hoàn thành**):

| Điều kiện | Ý nghĩa |
|---|---|
| **Không đặt hàng từ … ngày** | Khách **đã từng mua** nhưng N ngày nay không có đơn nào. Khách chưa mua lần nào **không** tính. |
| **Ngày đặt đơn từ – đến** | Có đơn đặt trong khoảng này. |
| **Giá trị đơn từ – đến** | Có đơn có tổng cộng trong khoảng này. |
| **Đơn có 1 trong các sản phẩm** | Gõ tìm sản phẩm, chọn được nhiều. |

- Ngày đặt + giá trị + sản phẩm phải khớp **cùng 1 đơn** (vd "đơn mua máy, đặt từ 01/11" = có 1 đơn mua máy đặt từ 01/11).
- Các luật khác giữ như Lượt 3: khớp 1 trong các khối đang bật là được thêm; bấm **Chạy thử** để xem trước.
- Ví dụ dùng: chiến dịch "Chăm khách mua lại" — bật khối Từ đơn hàng, "Không đặt hàng từ 60 ngày", sản phẩm = các loại hoá chất.

### ⚙ Luật đổi mối quan hệ: có đơn hàng đầu tiên

Cài đặt → **Luật đổi mối quan hệ** có thêm luật thứ 2: **khách có đơn hàng đầu tiên (đơn được duyệt) → đổi mối quan hệ thành …** (mặc định tắt).

- "Đơn đầu tiên" = đơn có nhãn **Đơn lần đầu** (khách chưa có đơn Đã duyệt / Hoàn thành nào khác). Đơn tái mua không đổi.
- Ô **Không hạ cấp** dùng chung cho cả 2 luật: khách đang ở mối quan hệ đứng sau (vd đã là VIP) thì giữ nguyên.

### ⚙ Luật nhắc chăm sóc: theo đơn hàng / báo giá

![Luật chưa mua lại](anh/luot4/may_tinh_90_luat_chua_mua_lai.png)

Form luật nhắc có thêm ô **Điều kiện**:

| Điều kiện | Khi nào tạo việc |
|---|---|
| **Không liên hệ N ngày** | Như cũ. |
| **Chưa mua lại N ngày** | Khách đã từng mua, đơn gần nhất đặt cách đây ≥ N ngày. |
| **Báo giá chưa thành đơn N ngày** | Khách có báo giá (chưa xoá) tạo cách đây ≥ N ngày mà chưa tạo đơn. |

- 2 điều kiện mới **chỉ nhắc 1 lần cho mỗi mốc**: nhân viên làm xong việc mà khách vẫn chưa mua thì không bị tạo việc lặp lại.
  Khách mua đơn mới (hoặc có báo giá mới) rồi lại quá N ngày thì nhắc tiếp.
- Biến **{{so_ngay}}** = số ngày theo điều kiện (chưa liên hệ / chưa mua lại / báo giá chờ).

## 8. Mẫu in (báo giá, đơn hàng, phiếu thu, biên bản, hợp đồng)

![Mẫu in hợp đồng](anh/luot4/may_tinh_93_in_hop_dong.png)

### In / lưu PDF

- Trang **báo giá**: bấm **🖨 In** → mở ngay mẫu Báo giá.
- Trang **đơn hàng**: bấm **🖨 In** → chọn **Đơn hàng bán** · **Biên bản giao nhận** · **Hợp đồng mua bán**.
- **Phiếu thu**: trong khung *Lịch sử thanh toán* của đơn, mỗi phiếu có nút **🖨 In** (phiếu đã hủy in ra có chữ "PHIẾU ĐÃ HUỶ").
- Trang mẫu in hiện tờ giấy khổ A4 để xem trước. Bấm **🖨 In / Lưu PDF** → hộp In của trình duyệt:
  chọn máy in để in giấy, hoặc chọn **"Lưu dưới dạng PDF" / "Microsoft Print to PDF"** để lưu file gửi khách (Zalo, email).
- Có nhiều pháp nhân thì ô **Bên bán** ở thanh trên chọn được pháp nhân in lên giấy (sẵn = pháp nhân Mặc định).
- Mẫu in **không bao giờ** có giá mua / lợi nhuận. Số tiền tổng có dòng **Bằng chữ** (vd "Hai triệu một trăm tám mươi bảy nghìn đồng").

| Mẫu | Có gì |
|---|---|
| **Báo giá** | Logo + thông tin bên bán · số BG, lần, ngày, hạn hiệu lực · khách · bảng hàng (đơn giá, CK, VAT) · tổng + bằng chữ · điều khoản · người báo giá |
| **Đơn hàng bán** | Như báo giá + địa chỉ giao, phương thức thanh toán, bảng kỳ thanh toán; chỗ ký 2 bên |
| **Biên bản giao nhận** | Bên giao / bên nhận · địa điểm giao · bảng hàng (số lượng, không giá) · chỗ ký 2 bên |
| **Hợp đồng mua bán** | Quốc hiệu · Bên A (pháp nhân bán: MST, tài khoản, người đại diện) · Bên B (khách) · Điều 1 hàng hoá + giá trị · Điều 2 thanh toán (các kỳ) · Điều 3 giao hàng · Điều 4 điều khoản (lấy ô Điều khoản của đơn; trống thì dùng câu chung) |
| **Phiếu thu** | Số PT, ngày · người nộp · lý do (thanh toán đơn DH/…) · số tiền + bằng chữ · hình thức · chỗ ký người nộp / người thu / kế toán |

- Hợp đồng là **mẫu chung** — trước khi ký hợp đồng lớn nên để bộ phận Quản trị / kế toán xem lại điều khoản (ghi vào ô Điều khoản của đơn).

### ⚙ Thông tin công ty (pháp nhân)

![Thông tin công ty](anh/luot4/may_tinh_92_phap_nhan.png)

Cài đặt → **Thông tin công ty (mẫu in)** (cần quyền Sửa ở Cài đặt CRM):

- **+ Thêm pháp nhân**: tên (in trên giấy tờ), địa chỉ, MST, điện thoại, email, website, số tài khoản + ngân hàng, người đại diện + chức vụ, **logo** (PNG / JPG dưới 300 KB).
- Pháp nhân đầu tiên tự là **Mặc định**; bấm **Đặt mặc định** để đổi. Chỉ có 1 mặc định.
- **Ẩn** pháp nhân không dùng nữa (không xoá hẳn) — lúc in không chọn được nữa; **Hiện lại** khi cần.
- Chưa có pháp nhân nào thì mẫu in chỉ ghi tên công ty, kèm nhắc nhờ bộ phận Quản trị điền.
