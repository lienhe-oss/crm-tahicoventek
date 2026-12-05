# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 1: KHÁCH HÀNG

> Bản 0.3.0 · cập nhật 06/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot1/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 1 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Thêm khách hàng

**Khách hàng → + Thêm khách hàng** mở trang **Tạo khách hàng** gồm 3 cột:

![Form tạo khách 3 cột](anh/luot1/may_tinh_3b_form_3_cot.png)

| Cột | Ô |
|---|---|
| **Thông tin khách hàng** | Tên KH/DN* · Số ĐT* · Số ĐT khác · Địa chỉ · Tỉnh/TP (gõ vài chữ sẽ gợi ý 34 tỉnh / thành mới) · Quận/Huyện · Phường/Xã · Quốc gia · Giới tính · Sinh nhật / Ngày thành lập · Mã số thuế · Email · các ô riêng của công ty |
| **Người liên hệ** | Bấm **+ Thêm người liên hệ** (thêm được nhiều người): Danh xưng · Tên · Chức vụ · Điện thoại · Email · Sinh nhật · Giới tính · Ghi chú · Nhận email · **Liên hệ chính** |
| **Thông tin bổ sung** | Nguồn (tích được nhiều nguồn) · Nhóm khách hàng · Mô hình hoạt động · Mối quan hệ (khách mới tự vào "Mới tiếp nhận") · Sales owner · Người giới thiệu · Ghi chú |

- Dấu <span style="color:red">*</span> = bắt buộc. Quản trị có thể đặt thêm ô bắt buộc (xem mục 4).
- Nút: **Huỷ** (bỏ, không lưu) · **Lưu và thêm KH khác** (lưu rồi mở form trống để nhập tiếp) · **Thêm mới** (lưu rồi mở trang khách).
- **Sales owner** chỉ hiện với người được quyền chuyển khách; nhân viên tạo khách thì mình là người phụ trách.
- **Người giới thiệu**: chọn *Khách hàng* (gõ tên / SĐT / mã khách để tìm) hoặc *Người dùng* (đồng nghiệp giới thiệu).
- **Mã số thuế**: 10 số, chi nhánh dạng `0312345678-001`, hoặc 12 số.

### Chống trùng khách

Gõ **SĐT** (của khách hoặc của người liên hệ), **Email** hoặc **Mã số thuế** → nếu đã có khách khác dùng, CRM báo ngay dưới ô:

![Báo trùng khi gõ](anh/luot1/may_tinh_3_form_trung_sdt.png)

- Báo cả **ai đang phụ trách**. Nếu bạn không được xem khách đó thì chỉ thấy mã khách + người phụ trách (không thấy tên).
- CRM **không cho lưu** khách trùng. Khách đó là khách của đồng nghiệp → nhờ người phụ trách thêm bạn làm người liên quan, đừng tạo hồ sơ mới.
- Số điện thoại luôn được chuẩn hoá: `+84 912.345.678` = `0912345678`.

### Nguồn khách: "nguồn đầu tiên" không bị ghi đè

1 khách có thể đến từ nhiều nguồn (vd thấy TikTok rồi nhắn Fanpage). Nguồn tích **đầu tiên khi tạo** là **nguồn đầu tiên**, giữ cố định để báo cáo
"khách mới theo nguồn" luôn đúng. Sau này thêm / bớt nguồn khác thoải mái; nguồn đầu tiên không bỏ được (trên form có chữ "(nguồn đầu tiên)").

## 2. Sửa khách

Trang khách → **Sửa thông tin** → cùng form 3 cột → **Lưu**. Mọi thay đổi ghi vào tab **Nhật ký thay đổi** (ai sửa, ô nào, trước → sau).
Khách ở **Hộp chờ** (chưa có SĐT) vẫn sửa bằng hộp nhỏ như cũ; thêm SĐT thì thành khách chính (SĐT đã có khách → tự gộp vào khách đó).

![Trang khách sau khi tạo](anh/luot1/may_tinh_3c_chi_tiet_moi.png)

## 3. ⚙ Danh mục khách (Cài đặt)

| Tab | Dùng để |
|---|---|
| **Mối quan hệ** | Tên · Màu · **Số ngày đừng quên** (quá số ngày này không liên hệ → khách vào lọc "Đừng quên" ở mục 5) · Mô tả · Bắt buộc ghi lý do. Mặc định: Mới tiếp nhận 3 · Đang xác định nhu cầu 60 · Mục tiêu 14 · Tiềm năng 7 · Khách hàng 90 · Ngoài tệp 120 · Không hợp lệ 365 ngày. "Ngoài tệp", "Không hợp lệ", "Thất bại" bắt buộc ghi lý do. |
| **Nguồn khách hàng** | Có **nguồn cha** (vd "Facebook Ads" nằm dưới "Facebook / Fanpage") |
| **Nhóm khách hàng** | Nhóm / ngành khách (Tiệm rửa xe, Garage…) |
| **Mô hình hoạt động** | Cá nhân · Tiệm / cửa hàng · Doanh nghiệp · Đại lý (sửa được) |
| **Định nghĩa dữ liệu** | Xem mục 4 |

Xoá 1 mục đang có khách dùng → CRM chỉ **ẩn** (khách cũ giữ nguyên), không xoá mất.

## 4. ⚙ Định nghĩa dữ liệu (Cài đặt → Định nghĩa dữ liệu)

![Định nghĩa dữ liệu](anh/luot1/may_tinh_9b_dinh_nghia_du_lieu.png)

**Trường hệ thống** (bảng trên): chỉ đổi **tên hiển thị**, **bắt buộc**, **ẩn** → **Lưu trường hệ thống**.
Ví dụ đổi "Địa chỉ" thành "Địa chỉ giao hàng" và bắt buộc → form và trang khách hiện tên mới, thiếu thì báo đúng tên mới.
Tên khách luôn bắt buộc; Mối quan hệ / Sales owner do CRM tự đặt. Khách ở Hộp chờ không bị bắt các ô bắt buộc.

**Trường tự tạo** (bảng dưới, **+ Thêm**): Tên thuộc tính · Dạng dữ liệu · Bắt buộc · Ẩn khi thêm mới · Độ rộng cột (1x = 100px). 10 dạng:

| Dạng | Ví dụ |
|---|---|
| Chữ 1 dòng | Biển số xe |
| Số | Số cầu nâng |
| Chữ nhiều dòng | Mô tả nhu cầu |
| Ô tích | Đã ghé tiệm |
| Chọn 1 / Chọn nhiều | Loại xe / Sản phẩm quan tâm (mỗi dòng 1 lựa chọn) |
| Nhãn | Dòng chữ nhắc trên form, không lưu giá trị |
| Đường link | Link Facebook khách (phải bắt đầu bằng http:// hoặc https://) |
| Ngày giờ / Ngày | Hẹn gọi lúc / Ngày khai trương |

Mã trường tự sinh từ tên lúc tạo và **không đổi** → đổi tên trường sau này không mất dữ liệu khách.

## 5. Danh sách khách

![Danh sách đang lọc](anh/luot1/may_tinh_5_danh_sach_loc.png)

**Thanh lọc** (từ trái sang): ô tìm (tên, SĐT khách hoặc người liên hệ, mã khách, mã số thuế, mã kênh) · **thời gian** ·
nguồn · nhóm khách · người phụ trách (chỉ hiện với người xem được khách của người khác) · **Của tôi** · **Bộ lọc nâng cao** ·
**Bộ lọc đã lưu** · **Bỏ lọc** (xoá mọi điều kiện) · **Cột** · **+ Thêm khách hàng**.

### Lọc thời gian
Ô đầu chọn **theo ngày nào**: Ngày tạo / Ngày cập nhật / Liên hệ cuối. Ô sau chọn khoảng: Hôm nay · Hôm qua · Tuần này (từ thứ Hai) ·
Tuần trước · Tháng này · Tháng trước · Quý này · Quý trước · Năm nay · Năm trước · **Khoảng ngày…** (hiện 2 ô Từ ngày → Đến ngày, gồm cả ngày cuối).
Tính theo giờ Việt Nam.

### 3 nút nhanh (đầu dãy mối quan hệ)
| Nút | Hiện khách nào |
|---|---|
| **Mới cập nhật** | Khách được sửa trong 7 ngày qua, mới sửa nhất lên đầu |
| **Đừng quên** | Quá **số ngày đừng quên** của mối quan hệ mà chưa liên hệ lại (chưa liên hệ lần nào thì tính từ ngày tạo). Số ngày do Quản trị đặt ở Cài đặt → Mối quan hệ (mục 3) |
| **Sinh nhật** | Sinh nhật / ngày thành lập của **khách hoặc người liên hệ** rơi vào hôm nay + 6 ngày tới |

Bấm lại nút đang sáng để tắt. Nút nhanh dùng chung được với mọi lọc khác và với nút mối quan hệ.

### Bộ lọc nâng cao
Bấm **Bộ lọc nâng cao** → mỗi dòng 1 điều kiện: **Trường** · **Phép so sánh** · **Giá trị**. **+ Thêm điều kiện** để thêm dòng, ✕ để bỏ.
Cuối hộp chọn **Khớp: Tất cả điều kiện** (và) hoặc **Bất kỳ điều kiện nào** (hoặc) → **Áp dụng**.

![Bộ lọc nâng cao](anh/luot1/may_tinh_5b_loc_nang_cao.png)

- Trường gồm 3 nhóm: **Khách hàng** (mọi ô của khách, cả "Nguồn (bất kỳ)" và "Nguồn đầu tiên"), **Người liên hệ** (tên, SĐT, email, chức vụ),
  **Trường riêng** của công ty.
- Phép so sánh tuỳ trường: chứa / không chứa / bằng / khác / bắt đầu bằng / để trống / không trống (chữ) · là một trong / không phải (danh mục) ·
  ≥ / ≤ (số) · từ ngày / đến ngày / trong khoảng (ngày) · có tích / không tích (ô tích).
- Chữ không phân biệt hoa thường ("hà nội" = "Hà Nội").
- Đang có điều kiện thì nút sáng + số điều kiện, dưới thanh lọc ghi rõ đang lọc gì.
- Lọc **không bao giờ** cho thấy khách ngoài quyền của bạn — chỉ thu hẹp trong số khách bạn đã được xem.

### Bộ lọc đã lưu
Trong hộp Bộ lọc nâng cao bấm **Lưu thành bộ lọc…** → đặt tên → tích **Chia sẻ cho mọi người trong công ty** nếu muốn cả nhóm dùng.
Lưu cả ô tìm, thời gian, nguồn, nhóm, người phụ trách, mối quan hệ, nút nhanh và điều kiện nâng cao.
Lần sau chọn ở ô **Bộ lọc đã lưu…** là áp lại ngay. Đang chọn bộ lọc của mình thì có nút **Xoá bộ lọc**.
Người khác chỉ dùng được bộ lọc chia sẻ, không sửa / xoá được (trừ Nhóm Admin). Mỗi người tối đa 50 bộ lọc.

### Chọn cột (nhớ riêng từng người)
Bấm **Cột** → tích cột muốn xem, ↑ ↓ để đổi thứ tự → **Lưu**. Có đủ ô của khách + trường riêng (độ rộng theo "Độ rộng cột" ở mục 4).
Chỉ đổi cho **bạn**, người khác không bị ảnh hưởng. **Về mặc định** để quay lại cột ban đầu.

![Chọn cột](anh/luot1/may_tinh_5c_chon_cot.png)

### Sắp xếp, số dòng
- Bấm **tiêu đề cột** (chữ đổi màu khi rê chuột) để sắp xếp tăng dần, bấm lần nữa giảm dần (↑ / ↓ cạnh tên cột). Ô trống luôn nằm cuối.
- Cuối bảng chọn **20 / 50 / 100 / 200 / 500 / 1000 dòng** mỗi trang.

### Sửa nhanh trong ô
**Nhấp đúp** vào ô (ô sửa được có viền nét đứt khi rê chuột) → sửa → **Enter** (hoặc bấm ra ngoài) để lưu, **Esc** để huỷ.
Sửa được: tên, số ĐT khác, email, địa chỉ, tỉnh, quận, phường, quốc gia, mã số thuế, nhóm khách, mô hình hoạt động và trường riêng dạng chữ / số /
chọn 1 / ngày. SĐT, mối quan hệ, người phụ trách vẫn đổi ở trang khách (có kiểm trùng / lý do / quyền chuyển).
Mỗi lần sửa nhanh ghi vào **Nhật ký thay đổi** của khách như sửa bình thường. Không có quyền sửa khách đó thì ô không nhấp đúp được.

![Sửa nhanh](anh/luot1/may_tinh_5d_sua_nhanh.png)

Bấm 1 lần vào dòng (không phải nhấp đúp) để mở trang khách.

## 6. Trang chi tiết khách

Bấm vào 1 khách trong danh sách. Bên trái là **hồ sơ**, bên phải là các tab **Trao đổi · Giới thiệu · Kênh · Nhật ký thay đổi**.

![Trang chi tiết khách](anh/luot1/may_tinh_6_chi_tiet_1c.png)

### Cột trái (từ trên xuống)
| Phần | Ý nghĩa |
|---|---|
| Tên, mã khách, SĐT, email | Bấm số điện thoại để gọi (trên điện thoại). |
| **Hồ sơ đã điền …%** | Số ô đã có thông tin / tổng số ô đang hiện. Thanh **đỏ** dưới 50%, **cam** 50–79%, **xanh** từ 80%. Dòng "Còn thiếu" ghi các ô chưa điền (rê chuột để xem đủ). Không tính Mối quan hệ, Người phụ trách (luôn có), ô Quản trị đã ẩn và trường dạng Nhãn. |
| Mối quan hệ · Người phụ trách · Người liên quan | Đổi trực tiếp tại đây (đổi người phụ trách cần quyền chuyển khách). |
| **Liên hệ lần cuối** | Ngày gần nhất có **ghi trao đổi** hoặc **đổi mối quan hệ**. Sau này thêm: cuộc gọi, công việc hoàn thành. Ô này quyết định khách có vào lọc "Đừng quên" hay không. |
| **Tổng tương tác** | Số lần ghi trao đổi (ghi chú + cuộc gọi). |
| Giá trị đơn | Sẽ có khi làm phần Báo giá / đơn hàng. |
| Người liên hệ | Danh sách người liên hệ của khách. |
| **Thông tin chính** | SĐT, Số ĐT khác, Email, Nguồn, Nhóm khách hàng, Mô hình hoạt động, Giới tính, Sinh nhật, Người giới thiệu. |
| **Thông tin khác** | Địa chỉ, Phường/Xã, Quận/Huyện, Tỉnh/TP, Quốc gia, Mã số thuế, trường riêng của công ty, Ghi chú, người tạo, ngày tạo, ngày cập nhật. |

### Sửa tại chỗ
**Nhấp đúp** vào giá trị (ô sửa được có viền nét đứt khi rê chuột, kể cả **tên khách** ở trên cùng) → sửa → **Enter** (hoặc bấm ra ngoài) để lưu,
**Esc** để huỷ. Lưu xong trang tự cập nhật lại % hồ sơ. Mỗi lần sửa ghi vào Nhật ký thay đổi.
SĐT, Nguồn, Người giới thiệu, Ghi chú, ô tích, ô chọn nhiều vẫn sửa bằng nút **Sửa thông tin** (có kiểm trùng / chọn danh sách).

### Tab Trao đổi
- Gõ nội dung → chọn **Ghi chú** hoặc **Cuộc gọi** → **Gửi** (hoặc Ctrl + Enter). **Chèn khung mẫu…** để dán khung ghi chép có sẵn (Quản trị sửa ở Cài đặt → Khung trao đổi mẫu).
- **@ Nhắc tên…**: chọn đồng nghiệp → chữ "@Tên" được chèn vào nội dung, tên được tô màu. Cũng có thể tự gõ "@" + đúng họ tên.
  *Hiện mới ghi nhận ai được nhắc; báo cho người được nhắc (chuông thông báo) sẽ có ở phần Báo cáo / thông báo.*
- **📌 Ghim**: đưa trao đổi quan trọng (vd: "khách dị ứng mùi", "chỉ gọi sau 17h") lên đầu, nền vàng, ghi ai ghim. Bấm **📌 Bỏ ghim** để bỏ.
  Mỗi khách ghim tối đa **5** trao đổi. Chỉ người sửa được khách mới ghim / bỏ ghim; có ghi nhật ký.
- **Xem:** lọc theo **người viết** (hoặc "Hệ thống" = các dòng tự ghi như đổi mối quan hệ) và theo **loại** (Ghi chú / Cuộc gọi / Hệ thống).

### Tab Giới thiệu
Danh sách khách có ô **Người giới thiệu** là khách đang xem (vd: chủ tiệm giới thiệu bạn bè). Bấm 1 dòng để mở khách đó.
Muốn thêm: mở khách được giới thiệu → **Sửa thông tin** → chọn **Người giới thiệu**.
Khách nằm ngoài phạm vi bạn được xem chỉ hiện **số lượng**, không hiện tên.

![Tab Giới thiệu](anh/luot1/may_tinh_6b_gioi_thieu.png)

## 7. Thao tác hàng loạt, gộp khách

### Thao tác hàng loạt
Ở danh sách khách, **tích ô vuông** đầu các dòng (ô ở tiêu đề = chọn cả trang) → thanh **Đã chọn N** hiện ở cuối bảng:

| Nút | Làm gì |
|---|---|
| **Đổi người phụ trách** | Chọn người mới. Tích "**Giữ người phụ trách cũ làm người liên quan**" nếu người cũ vẫn cần xem khách. Chỉ hiện với nhóm có quyền chuyển khách. |
| **Đổi mối quan hệ** | Chọn mối quan hệ; loại bắt buộc lý do (Ngoài tệp, Không hợp lệ…) hiện ô ghi lý do. |
| **Nhóm khách** | Chỉ định nhóm (mỗi khách 1 nhóm, thay nhóm cũ) hoặc để trống = bỏ nhóm. |
| **Nguồn** | Tích nguồn → **Thêm vào nguồn đang có** hoặc **Thay nguồn cũ** (nguồn đầu tiên luôn được giữ). |
| **Người liên quan** | Tích người → **Thêm** / **Chỉ những người này** (bỏ người khác) / **Bỏ** những người này. |

Bấm **Tiếp tục** → hộp xác nhận ghi rõ việc + "**Đổi N khách đã chọn?**" → **Đồng ý**.
Khách nào bạn không có quyền sửa / chuyển thì báo lỗi riêng khách đó, các khách khác vẫn làm. Mọi thay đổi ghi vào Nhật ký thay đổi của từng khách.

![Kết quả hàng loạt](anh/luot1/may_tinh_7_hang_loat.png)

### Hoàn tác (trong 24 giờ)
- Ngay sau khi làm: hộp kết quả có nút **↶ Hoàn tác**.
- Sau đó: dưới bảng bấm **↶ Thao tác hàng loạt gần đây** (7 ngày) → **↶ Hoàn tác** ở dòng cần trả lại.
- Ai hoàn tác được: **người làm** hoặc **Nhóm Admin**; mỗi lần làm chỉ hoàn tác 1 lần; quá **24 giờ** thì hết.
- Khách đã bị ai đó **sửa tiếp đúng ô đó** sau lần làm hàng loạt (hoặc đã bị xoá) sẽ **giữ nguyên** — không ghi đè việc người sau làm; hộp kết quả ghi rõ những khách này.
- Nhân viên chỉ thấy các lần mình làm; Nhóm Admin thấy của cả công ty.

![Thao tác hàng loạt gần đây](anh/luot1/may_tinh_7b_hang_loat_gan_day.png)

### Gộp khách trùng
Cần quyền **Merge khách hàng**. Mở khách muốn **giữ lại** → **Gộp khách trùng**:
1. Gõ mã khách hoặc SĐT của hồ sơ trùng → chọn hồ sơ → **Tiếp: so sánh**.
2. Bảng so sánh từng ô: ô **khác nhau tô vàng**, chọn giá trị muốn giữ (mặc định giữ khách này; ô khách này trống thì lấy bên kia). Ô giống nhau / cả 2 trống chỉ để xem.
3. **Gộp** → xác nhận.

Sau khi gộp: trao đổi, người liên hệ, mã kênh (Facebook / Zalo…), người liên quan, nguồn của cả 2 hồ sơ dồn về khách giữ lại;
khách do hồ sơ cũ giới thiệu chuyển sang khách giữ lại; hồ sơ bị gộp vào **Thùng rác**.
Nếu chọn **SĐT của hồ sơ bị gộp**, SĐT cũ của khách giữ lại tự chuyển sang ô "Số ĐT khác" (không mất số). Nhật ký ghi rõ ô nào lấy từ hồ sơ bị gộp.

![So sánh khi gộp](anh/luot1/may_tinh_7c_gop_so_sanh.png)

## 8. Hành trình khách hàng

Khách hàng → tab **Hành trình khách hàng**. Mỗi **thẻ** là 1 mối quan hệ: màu, tên, mô tả, **số khách + % trên tổng**, thanh tỉ lệ.
Thẻ xếp theo **giai đoạn** (cột). Mặc định: **Tìm hiểu** (Mới tiếp nhận, Đang xác định nhu cầu) · **Nuôi dưỡng** (mục tiêu, tiềm năng) ·
**Đã mua** (Khách hàng) · **Dừng** (Ngoài tệp, Không hợp lệ, Thất bại).

- Số khách tính trong **phạm vi bạn được xem** (nhân viên thấy số khách của mình, quản lý thấy của phòng…), không tính Hộp chờ.
- **Bấm 1 thẻ** → mở Danh sách khách đã lọc đúng mối quan hệ đó.

![Hành trình khách hàng](anh/luot1/may_tinh_8_hanh_trinh.png)

### ⚙ Sắp xếp lại (người có quyền sửa Cài đặt CRM)
Bấm **Bật chế độ kéo thả**:
- **Máy tính**: kéo thẻ thả sang cột khác (hoặc lên trên thẻ khác để đứng trước thẻ đó).
- **Điện thoại**: dùng ô chọn **giai đoạn** dưới mỗi thẻ để chuyển cột, **↑ ↓** để đổi thứ tự.
- Sửa tên giai đoạn ngay trong ô tên; **✕** bỏ giai đoạn (thẻ bên trong dồn về cột đầu); **+ Thêm giai đoạn** (tối đa 20).
- **Lưu bố cục** (hoặc **Huỷ** để bỏ). Bố cục dùng **chung cả công ty**, có ghi nhật ký.

Chỉ đổi **cách hiển thị** — không đổi mối quan hệ của khách nào. Mối quan hệ mới tạo ở Cài đặt tự vào cột **Chưa xếp**;
mối quan hệ đã ẩn mà không còn khách thì không hiện thẻ.

![Chế độ kéo thả](anh/luot1/may_tinh_8b_hanh_trinh_sua.png)

## 9. Nhập / xuất Excel

### Xuất Excel (người có quyền "Download khách hàng")
Ở Danh sách khách, lọc như bình thường, chọn cột bằng nút **Cột**, rồi bấm **Xuất Excel** → hộp báo số khách + các cột sẽ tải → **Tải Excel**.
- Tệp có **đúng các cột đang hiện** và **đúng bộ lọc đang áp** (tìm kiếm, thời gian, mối quan hệ, bộ lọc nâng cao…).
- Chỉ có khách **bạn được xem**. Tối đa 20.000 khách mỗi lần tải (nhiều hơn: lọc bớt rồi tải từng phần).
- Mỗi lần tải đều **ghi nhật ký** (ai tải, bao nhiêu dòng, lọc gì).

![Xuất Excel](anh/luot1/dien_thoai_11_xuat_excel.png)

### Nhập Excel (người có quyền "Import khách hàng") — 4 bước
Danh sách khách → **Nhập Excel**.

**1. Chọn tệp** — bấm **⬇ Tải tệp mẫu**, điền khách vào sheet đầu (dòng 1 là tên cột, giữ nguyên; sheet "Hướng dẫn" ghi cách điền
từng cột). Tối đa **2.000 dòng, 5 MB**, tệp **.xlsx** (tệp .xls / .csv: mở bằng Excel rồi Lưu thành .xlsx).
- Bắt buộc: **Tên KH/DN**, **Số ĐT** (nhập Excel chỉ tạo khách có SĐT).
- Nhóm khách hàng / Mô hình / Nguồn / Mối quan hệ: ghi **đúng tên trong Cài đặt** (tên không có → dòng đó lỗi, hệ thống **không tự tạo** danh mục).
  Nhiều nguồn cách nhau dấu phẩy. Mối quan hệ cần lý do (Thất bại, Ngoài tệp…) phải điền cột **Lý do mối quan hệ**.
- Người phụ trách: tên đăng nhập hoặc họ tên; trống = bạn. Giao cho người khác cần quyền chuyển người phụ trách.
- Ô tích **Ghi đè nếu trùng Số ĐT / Mã KH** — mặc định **TẮT** (khách đã có → bỏ qua). Bật: cập nhật khách cũ bằng các ô **có chữ**
  (ô trống giữ nguyên dữ liệu cũ); nguồn / người liên hệ được **thêm vào**, không thay; chỉ khách bạn có quyền sửa.

**2. Xem trước** — thấy cột nào được nhận (xanh), cột nào bỏ qua (gạch đỏ), và 20 dòng đầu.

![Xem trước](anh/luot1/may_tinh_11b_nhap_xem_truoc.png)

**3. Kiểm tra** — hệ thống **chạy thử từng dòng rồi bỏ hết, CHƯA ghi gì**: số dòng sẽ thêm, **dòng lỗi** (ghi rõ lỗi gì), **trùng khách đã có**
(mã khách + người phụ trách; tên chỉ hiện nếu bạn được xem khách đó), **trùng trong tệp** (2 dòng cùng SĐT / email / MST / Mã KH → lấy dòng đầu).
Sửa tệp rồi **Chọn tệp khác** để kiểm tra lại, hoặc bấm **Nhập thật N dòng** (hỏi lại 1 lần).

![Kiểm tra](anh/luot1/may_tinh_11c_nhap_kiem_tra.png)

**4. Kết quả** — số đã thêm / ghi đè / bỏ qua, danh sách mã khách vừa thêm (bấm để mở). Dòng lỗi / trùng không làm hỏng các dòng khác.
Việc nhập ghi nhật ký; mỗi khách mới có dòng trao đổi "Tạo mới khách hàng (nhập từ Excel)". Nhập **không** tính là đã liên hệ khách.

![Kết quả](anh/luot1/may_tinh_11d_nhap_ket_qua.png)

> Nhập khách thật lần đầu: bộ phận Quản trị duyệt tệp trước, bấm **Kiểm tra** xem kỹ rồi mới nhập thật.

## 10. ⚙ Luật thu hồi khách + nhắc "Sắp thu hồi"

Cài đặt → **Luật thu hồi khách** (người có quyền Cài đặt CRM; sửa / chạy thật cần quyền **sửa**). Mỗi dòng là 1 mối quan hệ:
**Bật** · **Nhắc sau** · **Thu hồi sau** (số + đơn vị **phút / giờ / ngày**, vd luật cũ TAHICO: Mới tiếp nhận nhắc 15 phút, thu hồi 60 phút) · **Thu về**:
- **Chờ chia lại** — bỏ trống người phụ trách; người xem được tất cả khách chọn **— Chờ chia lại —** ở ô "Mọi người phụ trách" để chia lại.
- **1 người** — chọn người nhận.
- **Trưởng phòng** — trưởng phòng của người đang phụ trách (phòng không có trưởng, hoặc chính người đó là trưởng → lên phòng cha;
  không tìm được → khách đó **bỏ qua**, có ghi lý do).

**Mặc định TẮT** — chỉ dòng được tích **Bật** mới chạy. Nhớ bấm **Lưu luật**.

![Luật thu hồi](anh/luot1/may_tinh_12_thu_hoi.png)

**"Chưa chăm sóc" tính thế nào:** thời gian từ lần chăm sóc cuối — ghi trao đổi hoặc đổi mối quan hệ (sau này thêm cuộc gọi, việc hoàn thành).
Khách **vừa được giao** cho người mới thì tính từ lúc giao → không bị thu hồi ngay sau khi chia lại.

- **Chạy thử (xem trước)** — danh sách khách SẼ bị thu hồi (chưa chăm sóc bao lâu, từ ai → về đâu) + khách bỏ qua. **Không ghi gì.**
- **Chạy ngay** — hiện xem trước, bấm **Thu hồi N khách ngay** mới thu hồi thật.
- **Tự kiểm mỗi 5 phút, cả ngoài giờ** khi có ít nhất 1 luật bật (không bật luật nào = không chạy). Luật ngắn (vài chục phút) sẽ thu hồi cả ban đêm —
  đặt thời gian phù hợp giờ làm việc.
- Mỗi lần chạy thật có thu hồi khách (và mỗi lần bấm Chạy ngay) ghi vào **Các lần chạy gần đây** (bấm **Xem** để thấy từng khách); mỗi khách có nhật ký + dòng trao đổi
  "Thu hồi tự động / theo luật: … chưa chăm sóc — A → B". Người phụ trách cũ không còn thấy khách đó.

![Chạy thử](anh/luot1/may_tinh_12b_thu_hoi_chay_thu.png)

### Nhân viên: nhắc "Sắp thu hồi"
Khi có luật bật, danh sách khách có nút **Sắp thu hồi** (khách quá thời gian **nhắc** mà chưa chăm sóc). Nhân viên có khách sắp bị thu hồi
thấy dòng vàng **"⚠ Bạn có N khách sắp bị thu hồi…" → Xem ngay**. Ghi trao đổi / đổi mối quan hệ là khách hết bị nhắc.
(Thông báo chuông / tin nhắn làm ở Lượt 5.)

![Nhân viên thấy khách sắp bị thu hồi](anh/luot1/may_tinh_12e_nhan_vien_sap_thu_hoi.png)

### Đừng quên
Nút **Đừng quên** (mục 5) dùng "Số ngày đừng quên" của từng mối quan hệ (Cài đặt → Mối quan hệ) — chỉ để **nhắc chăm sóc**, không thu hồi.
Luật thu hồi là phần riêng, có thể đặt thời gian khác.

---
*Ghi chú cho người sửa tài liệu: mỗi lần CRM đổi cách dùng, sửa đúng mục ở trên + đổi số bản / ngày ở đầu file.*
