# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 3: CHIẾN DỊCH + CƠ HỘI + CHIA KHÁCH

> Bản 0.5.6 · cập nhật 07/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot3/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 3 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Chiến dịch là gì?

**Chiến dịch** = 1 kế hoạch bán hàng thu nhỏ: khách mục tiêu, ai bán, bán theo những bước nào.

- Mỗi khách trong chiến dịch là 1 **cơ hội**. Mỗi cơ hội có 1 người phụ trách, đang ở 1 bước, và có kết quả **Thành công** hoặc **Thất bại**.
- Ví dụ cách dùng: hàng chờ lead Fanpage chia cho Sales gọi · pipeline bán hàng dự án · danh sách telesales gọi lại khách cũ.
- **Không cần tạo chiến dịch mới mỗi tháng.** Dùng 1 chiến dịch cố định, xem theo tháng bằng bộ lọc ngày.
  Phần mềm cũ phải tạo lại hằng tháng, quên là đơn rơi vào tháng cũ.

Menu: **Marketing → Chiến dịch**. Ai không có quyền "Chiến dịch" thì menu Marketing vẫn hiện "Sắp có".

## 2. Danh sách chiến dịch

![Danh sách chiến dịch](anh/luot3/may_tinh_55_ds_chien_dich.png)

- **Lọc**: tìm tên / mã · người tạo · **Đang sử dụng / Đã xoá** · thời gian tạo (Tháng này / Tháng trước / Năm nay / Khoảng ngày) · sắp xếp.
- **Bảng**: # · Tên chiến dịch (mã + vài dòng đầu của mô tả) · Ngày tạo · Người phụ trách (= người quản lý) · Cơ hội mới trong tháng · Tổng số khách.
- Bấm 1 dòng để mở chiến dịch.
- Mình thấy chiến dịch nào:
  - Chiến dịch mình quản lý, mình tạo, hoặc mình tham gia.
  - Nếu nhóm quyền có **Xem tất cả** chiến dịch thì thấy mọi chiến dịch.

## 3. Thêm chiến dịch (4 bước)

Bấm **+ Thêm chiến dịch**. Thanh 4 bước ở trên **bấm qua lại được**, chữ đã gõ không mất. Bấm **Hoàn thành** ở bước nào cũng lưu được.

### Bước ① Thông tin chiến dịch

![Bước 1](anh/luot3/may_tinh_51_form_chien_dich_b1.png)

- **Tên** (bỏ trống thì tự đặt "Chiến dịch bán hàng ngày dd/mm/yyyy").
- **Mã** (bỏ trống thì tự sinh `CD0001`; mã không được trùng).
- **Thời gian chờ để đăng ký được cơ hội mới (giây)**: chống 1 người lấy liên tục cơ hội ở mục "Chưa có". Để 0 là không chờ.
- **Cho phép trùng cơ hội**: chọn **Không** thì 1 khách chỉ có 1 cơ hội đang mở trong chiến dịch.
- **Mô tả**: mục tiêu, ai thực hiện, KPI, nguyên tắc… (xuống dòng thoải mái).

### Bước ② Cài đặt chiến dịch

![Bước 2](anh/luot3/may_tinh_52_form_chien_dich_b2.png)

- **Người quản lý**: thấy toàn bộ cơ hội, chia / trộn cơ hội, sửa chiến dịch. Mặc định là người tạo.
- **Người tham gia** (chọn 1):
  - **Tất cả**: mọi người trong công ty.
  - **Phòng ban**: người trong các phòng đã chọn, gồm cả phòng con.
  - **Nhân viên**: chỉ những người trong **Bảng nhân viên**.
- **Bảng nhân viên**: thêm người bằng ô "+ Thêm nhân viên"; đổi thứ tự bằng ↑; bỏ người bằng ✕.
  Kiểu Tất cả / Phòng ban: bảng này chỉ dùng cho việc chia cơ hội tự động (xem mục 7).
- **Cho phép người tham gia xem toàn bộ cơ hội**: không tích thì mỗi người chỉ thấy cơ hội của mình và mục "Chưa có".
- **Ẩn thông tin cơ hội**: ai không phải người phụ trách cơ hội thì thấy SĐT / email bị che.
- **Khi thành công / thất bại → tạo cơ hội ở chiến dịch khác**. Ví dụ: thất bại thì chuyển khách sang chiến dịch nuôi dưỡng.
  Xem mục 9.
- **Lý do thất bại dùng trong chiến dịch**: tích chọn từ danh mục chung. Không tích lý do nào = dùng mọi lý do.

### Bước ③ Các bước xử lý cơ hội

![Bước 3](anh/luot3/may_tinh_53_form_chien_dich_b3.png)

- Mặc định có 4 bước:

  | Bước | Xác suất |
  |---|---|
  | Thông tin khách hàng | 20% |
  | Tiếp cận khách hàng | 40% |
  | Gặp mặt và chăm sóc | 60% |
  | Chốt sales - Bán hàng | 80% |

- Sửa tên / mô tả / % ngay tại chỗ. **+ Thêm bước**; ↑ ↓ đổi thứ tự; ✕ xoá bước.
- **Không cần tạo bước "Thành công" / "Thất bại"**. Mỗi cơ hội có kết quả riêng: Thành công (ghi số tiền) hoặc Thất bại (chọn lý do).
  Phần mềm cũ làm "thất bại" thành 1 cột thường nên báo cáo thắng / thua không đếm được.
- Đổi tên hay đổi thứ tự bước thì cơ hội đang ở bước đó **không bị ảnh hưởng**.
- **Không xoá được bước đang có cơ hội**: hệ thống báo số cơ hội; chuyển chúng sang bước khác trước.

Trên điện thoại, mỗi bước hiện 2 dòng:

![Bước 3 trên điện thoại](anh/luot3/dien_thoai_53_form_chien_dich_b3.png)

### Bước ④ Khách hàng và mục tiêu

- Thêm khách vào chiến dịch bằng nút **+ Thêm cơ hội** trong trang chiến dịch (xem mục 5).
- **Tự động thêm khách** theo điều kiện: xem mục 10.

## 4. Trang chiến dịch = bảng cơ hội (Kanban)

Bấm 1 chiến dịch trong danh sách → mở thẳng **bảng Kanban** cơ hội.

![Bảng Kanban](anh/luot3/may_tinh_58_kanban.png)

- **Dòng trên cùng**: ô chọn để **chuyển nhanh** sang chiến dịch khác · người quản lý · số người tham gia.
- **Các tab**:
  - **Cơ hội**: bảng Kanban / danh sách.
  - **Khách hàng**: danh sách khách có cơ hội trong chiến dịch (mục 9).
  - **Thông tin**: các bước, mô tả, cài đặt, thống kê (ảnh dưới).
  - **⚙ Cài đặt**: mở lại form 4 bước. Chỉ người quản lý / người tạo / người có Xem tất cả mới thấy, và nhóm quyền phải có ô Sửa.
- **Thanh lọc**:
  - **+ Thêm cơ hội**: chỉ người quản lý / người tham gia mới thấy.
  - Ô tìm: tên cơ hội, tên / SĐT / mã khách.
  - **Bộ lọc**: người phụ trách (có mục "Chưa có người phụ trách") · người tạo · ngày tạo · nguồn cơ hội · nhóm / mối quan hệ / nguồn của khách · **số điện thoại · email** (gõ 1 phần cũng được) · chỉ cơ hội trùng khách · **cơ hội trùng số điện thoại · cơ hội trùng email**.

    ![Bộ lọc cơ hội](anh/luot3/may_tinh_72_loc_co_hoi_trung.png)

    - "Trùng số điện thoại / email": các cơ hội có cùng SĐT / email (khác khách cũng tính, email không phân biệt hoa thường). Đang xem 1 chiến dịch thì chỉ so trong chiến dịch đó; ở Marketing → Cơ hội mà không chọn chiến dịch thì so trên mọi chiến dịch.
  - **Tôi / Tất cả / Chưa có** kèm số đếm. Người quản lý mặc định xem **Tất cả**; người khác mặc định xem **Tôi**.
  - **Kanban / Danh sách**: đổi cách xem.
- **Cột**:
  - Mỗi bước 1 cột, đầu cột ghi tổng doanh thu dự kiến và số cơ hội.
  - Cuối bảng có 2 cột **Thành công** (cộng số tiền thật) và **Thất bại** (không cộng tiền).
- **Thẻ cơ hội**: tên · người phụ trách · doanh thu dự kiến · xác suất %. Thẻ thất bại hiện lý do.
- **Kéo thả (máy tính)**:
  - Kéo thẻ sang cột bước khác → đổi bước, xác suất tự lấy theo bước.
  - Kéo vào **Thành công** → hộp nhập số tiền (bỏ trống = lấy doanh thu dự kiến).
  - Kéo vào **Thất bại** → hộp **bắt buộc chọn lý do** + ghi chú.
  - Kéo thẻ đã kết thúc về 1 bước → hỏi "Mở lại?" rồi mở lại ở bước đó.
- **Điện thoại**: vuốt ngang để xem từng cột; bấm vào thẻ để mở cơ hội rồi đổi bước / chọn kết quả.

  ![Kanban trên điện thoại](anh/luot3/dien_thoai_58_kanban.png)

- Mỗi cột hiện tối đa 50 thẻ mới cập nhật nhất. Cột nhiều hơn có nút **Xem tất cả N ›** → chuyển sang danh sách chỉ của cột đó (bấm × để bỏ).
- **Danh sách**: tên · khách · bước / kết quả · người phụ trách · xác suất · doanh thu · ngày tạo; 50 dòng / trang.

  ![Danh sách cơ hội](anh/luot3/may_tinh_60_ds_co_hoi.png)

- **Ai thấy cơ hội nào**:
  - Nhóm quyền có Cơ hội → **Xem tất cả**: thấy mọi cơ hội.
  - Người quản lý chiến dịch: thấy mọi cơ hội của chiến dịch đó.
  - Chiến dịch có tích "Cho phép người tham gia xem toàn bộ cơ hội": người tham gia thấy hết.
  - Còn lại: chỉ thấy cơ hội của mình + cơ hội **Chưa có** người phụ trách (đang mở) của chiến dịch mình tham gia.

Tab **Thông tin**:

![Thông tin chiến dịch](anh/luot3/may_tinh_54_xem_chien_dich.png)

- **Xoá**: chuyển chiến dịch sang "Đã xoá". Cơ hội vẫn giữ nguyên. Muốn khôi phục: chọn bộ lọc "Đã xoá" → mở chiến dịch → tab Thông tin → **Khôi phục**.
- Nhóm quyền có Chiến dịch nhưng **không có Cơ hội** thì bấm vào chiến dịch chỉ xem được trang Thông tin.

## 5. Thêm cơ hội

![Thêm cơ hội](anh/luot3/may_tinh_56_them_co_hoi.png)

- **Khách hàng** (bắt buộc): gõ tên / SĐT / mã, chọn trong danh sách hiện ra. Khách ở Hộp chờ chưa thêm được.
- Chọn khách xong, **SĐT / email** tự điền từ hồ sơ khách (sửa được); **Người liên hệ** chọn trong người liên hệ của khách.
- **Tên cơ hội**: bỏ trống thì tự đặt "Tên khách - SĐT".
- **Chiến dịch**: chỉ hiện chiến dịch mình xem được. Đổi chiến dịch thì ô bước và người phụ trách đổi theo.
- **Trạng thái (bước)**: chọn bước nào thì xác suất tự điền theo bước đó (sửa được).
- **Người phụ trách**:
  - Người quản lý chọn được bất kỳ người tham gia nào.
  - Người khác chỉ chọn được **chính mình** hoặc **Chưa có**.
  - Để trống: chiến dịch có tự chia thì tự giao theo cách chia (mục 7); không tự chia thì nằm ở mục **Chưa có** chờ người nhận.
- **Doanh thu dự kiến**: gõ "15.000.000" hay "15000000" đều được. Tiền tính bằng đồng, không có số lẻ.
- **Nguồn**: Dữ liệu khách hàng / Dữ liệu công ty + chi tiết nguồn.
- **Không cho trùng**: chiến dịch tắt "Cho phép trùng cơ hội" mà khách đã có cơ hội đang mở → báo lỗi, ghi rõ cơ hội đó ai đang phụ trách.
- Thêm xong, trang khách có thêm 1 dòng trao đổi "Tạo cơ hội …" để người khác biết khách đang ở chiến dịch nào.

## 6. Trang chi tiết cơ hội

![Chi tiết cơ hội](anh/luot3/may_tinh_59_chi_tiet_co_hoi.png)

- **Nút trên cùng**:
  - **✓ Thành công**: hộp nhập số tiền, hiện số ngày đã tốn.
  - **✕ Thất bại**: bắt buộc chọn lý do.
  - **Mở lại**: cơ hội đã kết thúc quay về đang làm, xác suất lấy lại theo bước.
  - **Xoá**.
- **Thông tin cơ hội**: sửa tên, bước, người phụ trách, xác suất, doanh thu, người liên hệ, SĐT, email, nguồn, nội dung → **Lưu thay đổi**.
  - Cơ hội đã kết thúc thì không đổi bước được; bấm Mở lại trước.
- **Trao đổi**: ghi lại cuộc gọi / tin nhắn với khách.
  - Mỗi lần ghi, "Liên hệ lần cuối" của khách được cập nhật, nên khách không bị tính là bỏ quên.
  - Hệ thống tự ghi thêm dòng xám khi đổi bước, đổi người phụ trách, Thành công / Thất bại / Mở lại.
- Kết thúc cơ hội (Thành công / Thất bại) cũng tính là 1 lần liên hệ khách.
- **Ai làm được gì**:

  | Việc | Ai làm được |
  |---|---|
  | Sửa / đổi kết quả | Nhóm quyền có ô **Sửa** Cơ hội, và là người phụ trách, người quản lý chiến dịch, hoặc có Xem tất cả |
  | Xoá | Nhóm quyền có ô **Xoá**, và là người quản lý chiến dịch, người tạo cơ hội, hoặc có Xem tất cả |

- **Tệp đính kèm** (dưới cùng trang): bấm **+ Đính kèm tệp** (báo giá, ảnh, hợp đồng…).
  - Tối đa 10 MB / tệp, 30 tệp / cơ hội. Không nhận tệp chạy được (.exe, .bat…).
  - Ai sửa được cơ hội thì đính kèm được. Ai xem được cơ hội thì tải về được. Xoá: người sửa được cơ hội hoặc người đã đính kèm.
  - Mỗi lần đính kèm / xoá có dòng xám trong Trao đổi.

  ![Tệp đính kèm cơ hội](anh/luot3/may_tinh_74_tep_co_hoi.png)

- **Ẩn thông tin**: chiến dịch bật "Ẩn thông tin" thì ai không phải người phụ trách / quản lý thấy SĐT dạng `090****001`, email dạng `ho***@…`.

**Nhân viên kinh doanh** mở chiến dịch: mặc định thấy cơ hội của mình (**Tôi**). Bấm **Chưa có** để xem cơ hội chưa ai nhận, bấm **Nhận** để lấy về mình.

![Nhân viên xem Kanban](anh/luot3/dien_thoai_61_nhan_vien_kanban.png)

## 7. Chia cơ hội

### Cách chia (⚙ Cài đặt → bước ② → khối "Chia cơ hội")

![Cách chia cơ hội](anh/luot3/may_tinh_63_cach_chia.png)

| Cách chia | Cơ hội mới (để trống người phụ trách) đi đâu |
|---|---|
| **Không tự chia** | Vào mục **Chưa có**. Người tham gia tự bấm **Nhận**, hoặc người quản lý bấm **⇄ Trộn**. |
| **Chia đều số lượng** | Ai đang giữ **ít cơ hội đang mở nhất** trong chiến dịch nhận trước. Người mới vào nhận cho tới khi bằng người cũ. Bằng nhau thì theo thứ tự bảng. |
| **Chia theo lượt** | Lần lượt từ trên xuống theo bảng nhân viên, hết bảng thì quay lại người đầu. |
| **Chia theo %** | Theo cột % trong bảng nhân viên (tổng phải bằng 100). Vd 75% / 25%: cứ 8 cơ hội thì 6 / 2. |

- **Bảng nhân viên** có cột **Nhận tự động**: bỏ tích thì người đó vẫn tham gia (tự nhận, được giao tay) nhưng không được chia tự động.
- Người đã **nghỉ việc** hoặc không còn trong chiến dịch thì không được chia.
- Bảng chưa có ai "Nhận tự động" thì cơ hội mới vẫn vào **Chưa có** (form hiện cảnh báo vàng).
- **Ưu tiên chia cho người phụ trách khách hàng**: khách đã có người phụ trách và người đó đang "Nhận tự động" → giao luôn cho người đó.
- **Khi chia / giao cơ hội thì đặt luôn người phụ trách khách hàng** (mặc định **tắt**).
  - Bật lên thì mỗi lần cơ hội được giao (tự chia, Trộn, Nhận, quản lý giao tay), người phụ trách **khách** cũng đổi theo.
  - Trang khách ghi dòng "Đổi người phụ trách … (theo chiến dịch CD…)".
  - Phần mềm cũ không có ô này, phải viết automation cho từng nhân viên mỗi tháng.
- Mỗi lần chia đều ghi 1 dòng xám trong phần Trao đổi của cơ hội ("Chiến dịch tự chia cho …").

### Nhận cơ hội (người tham gia)

- Mục **Chưa có**: mỗi thẻ có nút **Nhận**. Bấm là cơ hội thành của mình (chuyển sang "Tôi").
- Trang chi tiết cơ hội chưa có người phụ trách cũng có nút **Nhận cơ hội này**.
- **Thời gian chờ** (bước ①): vừa nhận 1 cơ hội thì phải chờ đủ số giây mới nhận tiếp được.
  - Hệ thống báo "chờ thêm N giây".
  - Tính riêng từng người: người này đang chờ thì người khác vẫn nhận được.
- 2 người bấm Nhận cùng lúc: chỉ 1 người được, người kia thấy báo "vừa được … nhận".
- Nhóm quyền phải có ô **Sửa** Cơ hội mới nhận được.

### Trộn cơ hội (người quản lý)

![Trộn cơ hội](anh/luot3/may_tinh_62_tron.png)

- Nút **⇄ Trộn** trên thanh lọc (chỉ người quản lý chiến dịch, nhóm quyền có ô Sửa Cơ hội).
- Tích những người nhận. Gõ số cơ hội muốn trộn, hoặc bỏ trống = trộn tất cả "Chưa có". Cơ hội **cũ nhất** được trộn trước.
- Chia **đều**: tính cả số cơ hội đang mở mỗi người đang giữ. Ai đang ít nhất nhận trước.
- **Xem trước**: hiện "Sẽ chia N cơ hội: A x · B y", **chưa ghi gì**. Bấm **Trộn** mới giao thật.
- Mỗi lần trộn ghi nhật ký chiến dịch (ai trộn, bao nhiêu, chia cho ai).

## 8. Cơ hội ở chỗ khác: menu Cơ hội, trang khách, danh sách khách

### Marketing → Cơ hội (mọi chiến dịch)

![Danh sách cơ hội mọi chiến dịch](anh/luot3/may_tinh_64_ds_co_hoi_chung.png)

- Xem cơ hội của **mọi chiến dịch** mình được xem trong 1 bảng: Tên (kèm khách) · Thời gian đăng ký · Người phụ trách · Trạng thái · Nguồn · Chiến dịch · Doanh thu dự kiến.
  - Cơ hội thành công thì cột tiền là số tiền thật.
- **Lọc**: tìm tên cơ hội / tên / SĐT khách · trạng thái (Đang thực hiện / Thành công / Thất bại) · chiến dịch · người phụ trách (có "Chưa có") · người tạo · nguồn · khoảng ngày đăng ký.
  - Nút **Bộ lọc**: thêm nhóm / mối quan hệ / nguồn của khách, SĐT, email, cơ hội trùng khách / trùng SĐT / trùng email (giống bộ lọc trong chiến dịch, mục 4).
- **Sắp xếp**: mới đăng ký / cũ / mới cập nhật / doanh thu cao. Nút nhanh **Của tôi / Tất cả / Chưa có**. 50 dòng / trang.
- Bấm 1 dòng mở trang chi tiết cơ hội. Bấm tên chiến dịch mở bảng Kanban của chiến dịch đó.
- Ai có quyền Cơ hội nhưng không có quyền Chiến dịch: menu Marketing mở thẳng trang này.

### Tab Cơ hội ở trang khách

![Tab Cơ hội ở trang khách](anh/luot3/may_tinh_65_tab_co_hoi_khach.png)

- Trang khách có thêm tab **Cơ hội (số)**: mọi cơ hội của khách ở các chiến dịch mà mình được xem.
- Nút **+ Thêm cơ hội** trong tab: hộp thêm cơ hội có điền sẵn khách.

### Thêm cơ hội hàng loạt từ danh sách khách

![Thêm cơ hội hàng loạt](anh/luot3/may_tinh_66_them_co_hoi_hang_loat.png)

1. Danh sách khách → tích chọn khách → thanh dưới bấm **Thêm cơ hội**.
2. Chọn **chiến dịch**, **bước**, **người phụ trách** (hoặc "Để chiến dịch tự chia" / "Chưa có"), **nguồn**.
3. Bấm **Thêm cơ hội**. Hộp kết quả báo:
   - Số cơ hội đã thêm.
   - Mỗi người được giao bao nhiêu.
   - Khách nào bị bỏ qua, kèm lý do: đã có cơ hội đang mở (chiến dịch không cho trùng), khách Hộp chờ, khách mình không xem được.
- Tối đa 1.000 khách / lần. Mỗi khách qua đúng các kiểm tra như thêm tay.

### Đổi người phụ trách khách + chuyển cơ hội

- Hàng loạt **Đổi người phụ trách** (danh sách khách) có thêm ô **"Chuyển toàn bộ cơ hội đang mở của người cũ sang người mới"**.
- Chỉ chuyển cơ hội **đang mở** mà **người cũ** đang phụ trách. Cơ hội đã Thành công / Thất bại giữ nguyên người cũ (để báo cáo đúng ai bán).
- Người mới không tham gia chiến dịch của cơ hội đó (hoặc chiến dịch đã xoá) thì cơ hội đó giữ nguyên. Hộp kết quả báo số đã chuyển / giữ nguyên.
- **Hoàn tác** (24 giờ) chỉ trả lại người phụ trách **khách**, không trả lại cơ hội đã chuyển.

## 9. Làm nhiều cơ hội một lúc, sao chép chiến dịch, tab Khách hàng

### Chọn nhiều cơ hội

![Chọn nhiều cơ hội](anh/luot3/may_tinh_73_hang_loat_khach_cua_co_hoi.png)

- Ở dạng **Danh sách** (trong chiến dịch) hoặc **Marketing → Cơ hội**: tích ô đầu dòng (ô ở tiêu đề = chọn cả trang).
- Thanh **Đã chọn N** hiện ra với các nút:

| Nút | Làm gì |
|---|---|
| **Chuyển người phụ trách** | Giao cho 1 người, hoặc bỏ người phụ trách (về Chưa có). Người nhận phải tham gia chiến dịch của cơ hội. |
| **Đổi bước** | Chỉ có trong 1 chiến dịch. Cơ hội đã kết thúc giữ nguyên. |
| **Sao chép sang chiến dịch** | Tạo cơ hội mới (cùng khách, doanh thu) ở chiến dịch đích, bước đầu tiên. Chiến dịch đích tự chia. Cơ hội gốc giữ nguyên. |
| **Thêm công việc** | Mỗi cơ hội 1 việc "Tên việc — Tên khách", có hạn. Người làm = người phụ trách cơ hội (chưa có thì là mình). Việc gắn khách. |
| **Tải khách hàng** | Tải Excel danh sách **khách** của các cơ hội đã chọn (mỗi khách 1 dòng, khách mình không xem được thì bỏ). Cột = các cột đang hiện ở danh sách khách. Cần ô Download khách hàng. Có ghi nhật ký. |
| **Nhóm khách hàng** | Chỉ định (hoặc bỏ) nhóm cho **khách** của các cơ hội đã chọn. Giống "Nhóm khách" ở danh sách khách: mỗi khách 1 nhóm, hoàn tác được trong 24 giờ, tối đa 1.000 khách / lần. |
| **Xoá** | Cần ô Xoá cơ hội. |

- Bấm xong có hộp xác nhận, rồi hộp kết quả: làm được bao nhiêu, cơ hội nào không làm được kèm lý do (vd không có quyền, trùng).
- Tối đa 1.000 cơ hội / lần. Mỗi cơ hội qua đúng kiểm tra như làm tay.

### Thành công / thất bại → tự tạo cơ hội ở chiến dịch khác

- Cài ở ⚙ Cài đặt → bước ②, khối **Khi thành công / thất bại**.
  - Vd: thất bại → "Nuôi dưỡng".
  - Vd: thành công → "Chăm sóc sau bán".
- Khi cơ hội có kết quả, hệ thống tự tạo cơ hội mới cho khách ở chiến dịch đích:
  - Nguồn = "Chuyển từ chiến dịch khác", chi tiết ghi mã chiến dịch gốc.
  - Doanh thu dự kiến giữ nguyên.
  - Chiến dịch đích tự chia theo cách chia của nó.
- Cơ hội gốc có dòng xám "Đã tạo cơ hội ở CD…".
- Bị chặn (khách đã có cơ hội đang mở ở chiến dịch đích không cho trùng, chiến dịch đích đã xoá…):
  - Kết quả vẫn ghi bình thường.
  - Cơ hội gốc ghi dòng "Không tạo cơ hội ở CD…: lý do".

### Sao chép chiến dịch

- Tab **Thông tin** → **⧉ Sao chép** (cần ô Thêm chiến dịch).
- Chép:
  - Mô tả.
  - Cài đặt.
  - Người tham gia và bảng nhân viên.
  - Cách chia.
  - Lý do thất bại.
  - Các bước.
  - Điều kiện tự thêm khách (mục 10), nhưng ở bản sao **để TẮT**: muốn chạy thì vào ⚙ Cài đặt → bước ④ bật lên.
- Người quản lý chiến dịch mới = người bấm sao chép. Mã tự sinh.
- Tích **Lấy cơ hội**: chép kèm các cơ hội **đang mở** mà mình xem được.
  - Giữ khách, bước, doanh thu.
  - Người phụ trách giữ nếu vẫn tham gia, không thì về Chưa có.
- Dùng khi muốn tách chiến dịch theo đợt mà vẫn giữ cách làm cũ.

### Tab Khách hàng của chiến dịch

![Tab Khách hàng](anh/luot3/may_tinh_68_tab_khach_chien_dich.png)

- Mỗi khách 1 dòng (khách có cơ hội mình xem được trong chiến dịch): SĐT · mối quan hệ · số cơ hội · cơ hội mới nhất (bước / kết quả) · người phụ trách · tổng tiền thành công.
- Tìm theo tên / SĐT / mã khách. 50 khách / trang. Bấm tên khách mở trang khách, bấm bước mở cơ hội.

## 10. Tự động thêm khách + luật đổi mối quan hệ

### Tự động thêm khách vào chiến dịch

Mở chiến dịch → **⚙ Cài đặt** → bước **④ Khách hàng và mục tiêu** (cần ô Sửa chiến dịch).

![Tự động thêm khách](anh/luot3/may_tinh_70_tu_them_khach.png)

- Tích **Bật tự động thêm khách**: máy tự chạy **mỗi 10 phút**.
- Có 2 khối điều kiện, tích khối nào thì khối đó được dùng:
  - **Từ danh sách khách**: ngày tạo khách từ … đến …; không tương tác (không liên hệ) từ … ngày.
  - **Từ nhóm**: nhóm khách, tỉnh / thành, người phụ trách khách, mối quan hệ.
- Trong **1 khối**: khách phải khớp **tất cả** điều kiện đã điền. Giữa **2 khối**: khớp 1 trong 2 là được.
- Khối đã tích phải điền ít nhất 1 điều kiện (để không lỡ kéo cả kho khách vào).
- Khách được thêm: cơ hội mới, nguồn **Tự động**, người tạo **Hệ thống**, chiến dịch tự chia theo cách chia ở bước ②.
- Không thêm:
  - Khách đã có cơ hội trong chiến dịch này, **kể cả cơ hội đã kết thúc** (thành công / thất bại).
  - Khách đang ở Hộp chờ.
- Mỗi lượt thêm tối đa **500 khách**; còn thừa thì lượt sau (10 phút sau) thêm tiếp.
- **Chạy thử (không ghi gì)**: xem trước sẽ thêm bao nhiêu khách + vài tên mẫu.
- **Chạy ngay**: thêm luôn, không chờ 10 phút. Ô dưới cùng ghi lần chạy cuối (lúc nào, thêm mấy khách).
- Điều kiện "không đặt hàng N ngày", "đơn hàng có sản phẩm X"…: **đã có** khối "Từ đơn hàng" — xem Hướng dẫn phần 4, mục 7.

Trên điện thoại:

![Tự động thêm khách trên điện thoại](anh/luot3/dien_thoai_70_tu_them_khach.png)

### Luật đổi mối quan hệ khi cơ hội thành công

**Cài đặt → Luật đổi mối quan hệ** (bộ phận Quản trị / người được sửa cài đặt).

![Luật đổi mối quan hệ](anh/luot3/may_tinh_71_luat_mqh.png)

- Bật + chọn mối quan hệ đích: khi 1 cơ hội (ở **bất kỳ** chiến dịch nào) được ghi **Thành công**, khách tự chuyển sang mối quan hệ đó.
- Trang khách ghi lại "Đổi mối quan hệ … (luật: cơ hội thành công …)".
- **Không hạ cấp** (mặc định tích): khách đang ở mối quan hệ đứng sau (vd đã là VIP) thì giữ nguyên.
- Cơ hội **thất bại** không đổi mối quan hệ. Mặc định luật **tắt**.
- Luật "có đơn hàng đầu tiên": **đã có** — xem Hướng dẫn phần 4, mục 7.

## 11. ⚙ Cài đặt và quyền

- **Cài đặt → Lý do thất bại**: danh mục **dùng chung** cho mọi chiến dịch. Có sẵn 8 lý do:
  - Giá / ngân sách không phù hợp
  - Chọn đơn vị khác
  - Dừng nhu cầu
  - Không có hàng phù hợp
  - Sai số điện thoại / không liên lạc được
  - Trùng khách / trùng đơn
  - Khách bấm nhầm
  - Khác

  Xoá một lý do đang được dùng thì lý do đó chỉ bị ẩn.

  "Chuyển người khác lên đơn" **không phải** lý do thất bại: đó là chuyển người phụ trách.
- **Cài đặt → Phân quyền** có thêm nhóm dòng **Chiến dịch - Cơ hội**:

  | Dòng | Ô | Ý nghĩa |
  |---|---|---|
  | Chiến dịch | Truy cập · Thêm · Sửa · Xoá · Xem tất cả | Không Xem tất cả = chỉ chiến dịch mình quản lý / tạo / tham gia. Sửa / Xoá chỉ với chiến dịch mình quản lý / tạo (trừ khi có Xem tất cả). |
  | Cơ hội | Truy cập · Thêm · Sửa · Xoá · Xem tất cả | Không Xem tất cả = chỉ cơ hội theo mục 4 "Ai thấy cơ hội nào". |

- Quyền mặc định của các nhóm (tạm, Quản trị sửa lại cho đúng thực tế):

  | Nhóm | Chiến dịch | Cơ hội |
  |---|---|---|
  | Ban Giám Đốc, Sales Admin | đủ 5 ô | đủ 5 ô |
  | Trưởng nhóm kinh doanh | Truy cập · Thêm · Sửa | Truy cập · Thêm · Sửa · Xoá |
  | Nhân viên kinh doanh | Truy cập | Truy cập · Thêm · Sửa |
  | Marketing | Truy cập · Thêm · Sửa · Xoá | Truy cập · Thêm · Sửa |
  | Kế toán, Chỉ xem | Truy cập · Xem tất cả | Truy cập · Xem tất cả |
  | Kho, Kỹ thuật | — | — |

- Máy đang chạy bản cũ: lần khởi động đầu tiên sau khi cập nhật tự thêm các quyền này + 8 lý do thất bại (chỉ 1 lần).
  Quản trị bỏ quyền đi rồi thì khởi động lại cũng không bị thêm lại.
