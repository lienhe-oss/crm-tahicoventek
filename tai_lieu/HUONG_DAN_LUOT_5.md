# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 5: BÁO CÁO, TRANG CHỦ, THÔNG BÁO

> Bản 0.7.5 · cập nhật 08/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot5/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 5 đã xong: **Trang chủ**, **Thông báo (chuông)**, **Người bán hàng xuất sắc**, **Báo cáo Khách hàng**, **Phòng ban**, **Nhân viên**, **Sản phẩm**, **Chiến dịch**, **Công việc**, **Telesales**, **Mục tiêu doanh số**, ghi **kết quả cuộc gọi**.

---

## 0. Trang chủ

![Trang chủ](anh/luot5/may_tinh_121_trang_chu.png)

Menu trái **Trang chủ** (mục đầu tiên). Sau khi đăng nhập vẫn mở **Danh sách khách** như cũ; bấm Trang chủ khi cần xem tổng quan ngày.
- **Trái**: lời chào theo buổi + **Truy cập nhanh** (Tạo công việc · Thêm khách hàng · Tạo đơn hàng · Mục tiêu của tôi — chỉ hiện nút bạn có quyền).
- **Giữa**:
  - **Việc hôm nay và quá hạn**: việc bạn thực hiện, chưa xong, hạn tới hết hôm nay (quá hạn ghi đỏ, xếp trước).
  - **Khách "Đừng quên"**: khách bạn phụ trách đã quá "số ngày đừng quên" của mối quan hệ mà chưa liên hệ lại.
  - **Khách mới được chia (7 ngày)**: khách người khác giao cho bạn (tạo giao bạn / đổi phụ trách sang bạn / chia theo chiến dịch). Khách bạn tự tạo không tính.
- **Phải**: **Doanh thu của tôi** — tháng này (+ % mục tiêu), tháng cao nhất năm, kỷ lục (tháng cao nhất từ trước tới nay).
- Không có Bảng tin (công ty trao đổi qua Zalo).

![Trang chủ trên điện thoại](anh/luot5/dien_thoai_121_trang_chu.png)

## 0b. Người bán hàng xuất sắc

![Người bán hàng xuất sắc](anh/luot5/may_tinh_120_xep_hang.png)

Menu **Bán hàng** → tab đầu **Người bán hàng xuất sắc** (ai xem được Đơn hàng đều thấy, xếp hạng **cả công ty**).
- **Doanh thu của tôi** (kèm hạng) và **Doanh thu công ty**: tháng này · tháng cao nhất năm · kỷ lục.
- **Top 3** theo doanh thu của kỳ đang chọn (mặc định Tháng này) · biểu đồ doanh thu công ty theo ngày.
- **Bảng xếp hạng**: Doanh số · Doanh thu · Đã thu · Số đơn; dòng của bạn tô màu. Đơn không có người thực hiện ghi **Hệ thống**.

## 0c. Thông báo (chuông)

![Bảng thông báo](anh/luot5/may_tinh_122_chuong.png)

Nút **🔔** góc trên phải, số đỏ = số thông báo **chưa đọc** (tự cập nhật mỗi phút).
Bấm chuông → bảng trượt bên phải:
- Tab **Quan trọng** · **Khách hàng** · **Công việc** · **Bán hàng** · **Tất cả** (số nhỏ = chưa đọc của tab).
- Mỗi dòng: **LOẠI: tiêu đề** · nội dung · giờ · người làm. Dòng chưa đọc nền xanh nhạt; nút **✓** = đánh dấu đã đọc.
- **Bấm dòng** → mở đúng khách / việc / đơn (và tự thành đã đọc). **Đọc tất cả** = đọc hết tab đang xem.
- **Xem danh sách thông báo** → trang riêng: lọc tab, **Chỉ chưa đọc**, chuyển trang, và **Cài đặt thông báo của tôi**.

Khi nào có thông báo:

| Loại | Ai nhận | Tab |
|---|---|---|
| Có người **@nhắc tên** trong trao đổi khách / việc | người được nhắc | Quan trọng + Khách / Công việc |
| Được **giao công việc** (cả đổi người thực hiện) | người thực hiện | Công việc |
| Việc do **luật nhắc chăm sóc** tạo | người thực hiện | Công việc |
| Việc **sắp đến hạn** (trước 1 giờ) / **quá hạn** | người thực hiện | Công việc (quá hạn: Quan trọng) |
| Được **giao / chia khách** · khách bị **thu hồi** | người phụ trách mới / cũ | Khách hàng (thu hồi: Quan trọng) |
| Được **chia cơ hội** | người phụ trách cơ hội | Khách hàng |
| Đơn / báo giá **chờ duyệt** | người có quyền **Duyệt** | Bán hàng + Quan trọng |
| Đơn **được duyệt** / **bị huỷ** | người thực hiện đơn | Bán hàng |

- **Không** gửi cho chính người làm (tự giao việc cho mình thì không có thông báo).
- **Gom**: cùng 1 khách / việc còn chưa đọc → cập nhật dòng cũ (vd "nhắc 2 lần"), không thêm dòng.
  Luật / thao tác hàng loạt tạo nhiều việc trong 5 phút → **1 dòng "N việc mới được giao"**, bấm mở danh sách. (Phần mềm cũ để dồn hàng chục nghìn thông báo.)
- Đơn đã duyệt / huỷ thì thông báo "chờ duyệt" của đơn đó tự thành đã đọc với mọi người.
- Việc quá hạn từ hơn 1 ngày trước không báo (tránh dồn khi mới bật tính năng). Mỗi việc chỉ báo sắp hạn / quá hạn 1 lần.
- Thông báo **đã đọc quá 90 ngày** tự xoá.
- **Cài đặt thông báo**: bỏ tích loại không muốn nhận → **Lưu cài đặt** (riêng từng người).

![Danh sách + cài đặt thông báo](anh/luot5/dien_thoai_123_ds_thong_bao.png)

## 1. Menu Báo cáo

Menu trái **Báo cáo** mở thanh tab ngang, mỗi tab 1 báo cáo. Ai thấy tab nào là theo **nhóm quyền** (mục 7).

### Cách tính số (giống nhau ở mọi báo cáo)

- Chỉ tính đơn **Đã duyệt** hoặc **Đã hoàn thành** (đơn chờ duyệt, đã huỷ không tính), theo **ngày đặt** của đơn.
- **Doanh số** = số lượng × đơn giá (trước chiết khấu). **Doanh thu** = tổng cộng đơn (khách phải trả: đã trừ chiết khấu, gồm VAT, phí).
- **Đã thu** = phiếu thu còn hiệu lực. **Công nợ** = doanh thu − đã thu.
- Đơn tính cho **người thực hiện**; khách tính cho **người phụ trách** hiện tại.
- Thời gian mặc định: **Tháng này**. Chọn **Khoảng ngày…** thì hiện 2 ô ngày (từ → đến).
- Mọi số tiền là đồng, không số lẻ. Báo cáo **không bao giờ** hiện giá mua / lợi nhuận.

### Biểu đồ

- Rê chuột lên biểu đồ để thấy số đúng từng điểm / từng cột.
- Biểu đồ có từ 2 dãy số trở lên thì có chú thích màu ở trên.
- Trên điện thoại, biểu đồ rộng có thể kéo ngang.

## 2. Báo cáo Khách hàng

Thanh lọc: **Thời gian tạo KH** (mặc định Tháng này; chọn *Mọi lúc* = mọi khách) · Người phụ trách · Nguồn khách · Nhóm khách · ⬇ Tải Excel.
Hàng nút trên cùng chọn 5 kiểu báo cáo (như phần mềm cũ):

### Tổng quan khách hàng

![Tổng quan khách hàng](anh/luot5/may_tinh_107_kh_tong_quan.png)

- Ô **Tổng khách mới** · biểu đồ **Tăng trưởng** (số khách tạo mỗi ngày; kỳ dài hơn 2 tháng thì theo tháng) · **Khách theo mối quan hệ**.
- **Phân bổ mối quan hệ của nhân viên / phòng ban**: bảng người (phòng) × mối quan hệ, mỗi ô số + %; dòng **Tổng cộng**.
  Bấm số ở bảng nhân viên → danh sách khách của ô đó.

### Tỷ lệ chuyển đổi

![Tỷ lệ chuyển đổi](anh/luot5/may_tinh_108_kh_chuyen_doi.png)

Phễu 5 bước cho **khách mới tạo trong kỳ** (tương tác / đơn tính mọi lúc sau khi tạo khách, để thấy khách mới đã đi tới đâu):
1. **Khách hàng mới** — chia theo nguồn.
2. **Tương tác** — khách có ghi chú / cuộc gọi (dòng hệ thống không tính).
3. **Hoạt động** — khách có công việc (không tính việc huỷ) hoặc có cơ hội trong chiến dịch.
4. **Đơn hàng** — số báo giá, số đơn, số khách mua, bình quân đơn / khách.
5. **Doanh thu** — tổng + chia theo nguồn khách, kèm đã thu.

### Chân dung khách hàng

![Chân dung khách hàng](anh/luot5/may_tinh_109_kh_chan_dung.png)

- **Số lượng** = khách tạo trong kỳ; **Doanh thu** = đơn đặt trong kỳ (của mọi khách bạn được xem), chia theo đặc điểm khách.
- Theo nguồn · nhóm · loại khách · tỉnh / thành (top 10) · giới tính · **độ tuổi** (chỉ khách cá nhân có ngày sinh) · chiến dịch ·
  **khách tạo mới và khách đã mua** theo nhân viên.

### Chu kỳ khách hàng

![Chu kỳ khách hàng](anh/luot5/may_tinh_110_kh_chu_ky.png)

Trả lời câu hỏi "**khách mất bao lâu để sang mối quan hệ X?**":
- Chọn **Cho đến khi đổi sang** (mối quan hệ đích) + **Giám sát (ngày)** (1–90) → **Xem**.
- Câu tóm tắt: trung bình bao nhiêu ngày, bao nhiêu khách đã chuyển.
- Bảng: mỗi dòng = ngày tạo (kỳ dài hơn 31 ngày thì theo tuần); cột Ngày 1…N = **% khách của dòng đó đã chuyển tới ngày ấy** (cộng dồn, ô càng đậm càng nhiều).
  Ô trống = chưa tới ngày đó.
- Mốc chuyển lấy từ **nhật ký đổi mối quan hệ** (đổi tay, đổi hàng loạt, luật tự đổi). Khách tạo ra đã ở mối quan hệ đó = 0 ngày.

### Thời gian mua hàng

![Thời gian mua hàng](anh/luot5/may_tinh_111_kh_mua_hang.png)

- **Đã mua** (mặc định): khách có đơn đặt trong kỳ — nguồn, nhóm, người phụ trách, **doanh thu** + **số đơn trong kỳ**, **mua lần đầu** / **gần nhất** (mọi lúc).
  Sắp doanh thu cao trước; dòng Tổng cộng. Bảng hiện tối đa 1.000 khách, tải Excel để có đủ.
- **Chưa mua**: khách tạo trong kỳ chưa có đơn nào — danh sách để gọi lại.

## 3. Báo cáo Phòng ban và Nhân viên

### Phòng ban

![Tổng quan phòng ban](anh/luot5/may_tinh_112_phong_ban.png)

Thanh lọc: **Phòng ban** (mặc định *Tất cả* trong phạm vi bạn được xem; chọn 1 phòng thì gồm cả phòng con) · **Thời gian** · ⬇ Tải Excel.

- **Tổng quan phòng ban**: 4 ô **Mục tiêu** (tổng mục tiêu người trong phòng, chia theo số ngày của kỳ) · **Doanh số** · **Doanh thu** (kèm % đạt mục tiêu) · **Đã thu**.
  Biểu đồ cột từng nhân viên (mục tiêu / doanh số / doanh thu / đã thu); biểu đồ **kỳ này so với kỳ trước** (cùng số ngày, chỉ khi kỳ ≤ 2 tháng);
  bảng nhân viên — **bấm tên** để mở báo cáo Nhân viên của người đó.
- **Thống kê tổng hợp**: mỗi người 1 dòng.

![Thống kê tổng hợp](anh/luot5/may_tinh_113_tong_hop.png)

| Cột | Nghĩa |
|---|---|
| KH phụ trách | Số khách người đó đang phụ trách (hiện tại, không theo kỳ) |
| Tìm mới | Khách người đó **tạo** trong kỳ |
| Ghi chú · Cuộc gọi | Trao đổi người đó ghi trong kỳ |
| Công việc | Việc người đó thực hiện, có hạn trong kỳ (không tính việc huỷ) |
| Báo giá · Đơn hàng · Doanh thu · Đã thu | Theo người thực hiện, trong kỳ |

- **Khách hàng tạo mới**: khách tạo trong kỳ mà người phụ trách thuộc phòng — theo nguồn và theo ngày.

### Nhân viên

![Tổng quan nhân viên](anh/luot5/dien_thoai_114_nhan_vien.png)

Chọn **Nhân viên** (chỉ có người trong phạm vi bạn được xem; nhân viên thường chỉ thấy chính mình) + **Thời gian**.
- **Tổng quan nhân viên**: 4 ô như phòng ban + biểu đồ **mục tiêu và doanh thu 12 tháng** của năm.
- **Báo cáo công việc**:
  - **Kế hoạch** = việc đã tạo **trước ngày đầu kỳ** và có hạn trong kỳ (việc đã lên kế hoạch).
  - **Phát sinh** = việc tạo trong kỳ.
  - Mỗi bảng có % đã hoàn thành (không tính việc huỷ); hạn đỏ = chậm tiến độ. Bấm tên việc / khách để mở.
  - **Khách được chăm sóc**: số khách có ghi chú / cuộc gọi của người đó trong kỳ, chia theo mối quan hệ.
  - Báo cáo công việc cần chọn kỳ cụ thể (không dùng *Mọi lúc*).

![Báo cáo công việc](anh/luot5/may_tinh_115_nhan_vien_cong_viec.png)

- **Thống kê tổng hợp** · **Khách hàng tạo mới**: như phòng ban, chỉ của 1 người.

## 4. Báo cáo Sản phẩm · Chiến dịch · Công việc

### Sản phẩm

![Báo cáo sản phẩm](anh/luot5/may_tinh_118_san_pham.png)

Thanh lọc: Thời gian (ngày đặt đơn) · Sản phẩm · Nhóm sản phẩm (gồm nhóm con) · Nguồn đơn · Nguồn khách · Nhóm khách · Phòng ban · ⬇ Tải Excel.
- **Doanh số** = số lượng × đơn giá. **Doanh thu** của sản phẩm = **thành tiền dòng** (đã trừ chiết khấu dòng, gồm VAT dòng).
  Chiết khấu cả đơn, phí vận chuyển / lắp đặt **không chia** vào từng sản phẩm → tổng doanh thu ở đây có thể khác báo cáo Phòng ban.
- **Top 5** bán chạy (số lượng) · doanh thu · nhóm sản phẩm.
- **Biến động so kỳ trước** (cùng số ngày, ngay trước kỳ đang xem): top 3 sản phẩm / nhóm / tỉnh của kỳ này; kỳ trước = 0 thì ghi "mới".
- Bảng sản phẩm bán trong kỳ: số lượng · số đơn · chiết khấu dòng · doanh số · doanh thu · tỷ trọng. Dòng gõ tay (không chọn sản phẩm có sẵn) vẫn được tính, ghi "Gõ tay".
- Không có giá mua / lợi nhuận. Chưa có hàng trả lại (chưa có phiếu trả hàng).

### Chiến dịch

![Báo cáo chiến dịch](anh/luot5/dien_thoai_119_chien_dich.png)

Chọn **1 chiến dịch** (mặc định chiến dịch mới nhất) · Phòng ban · Nhân viên · **Thời gian tạo cơ hội** (mặc định *Mọi lúc*, vì chiến dịch thường kéo dài).
- Ô số: Cơ hội · Đang mở · Thành công · Thất bại · Doanh thu (đơn Đã duyệt / Hoàn thành **gắn chiến dịch**).
- **Cơ hội đang mở theo bước** (số + % trên số đang mở) · **Doanh thu theo ngày**.
- Bảng nhân viên: doanh thu · số đơn · cơ hội nhận · đang mở · thành công · thất bại · % thành công. Cơ hội tính cho người phụ trách; doanh thu tính cho người thực hiện đơn.

### Công việc

![Tổng quan công việc](anh/luot5/may_tinh_116_cong_viec.png)

Thanh lọc: Phòng ban · Nhân viên · **Hạn hoàn thành** (việc có hạn trong kỳ; tính cho người thực hiện).
- **Tổng quan**: tổng việc (+ chưa ai làm = Mới giao) · đã hoàn thành · chậm tiến độ · đang thực hiện; theo trạng thái; theo mức độ;
  bảng phòng ban (số việc, đã xong, % xong, chậm, **sao trung bình**).
- **Theo trạng thái**: mỗi người 1 dòng — 1 sao … 5 sao · Hoàn thành · **Hoàn thành chậm** (xong sau hạn) · **Chậm tiến độ** (quá hạn chưa xong) ·
  Đang thực hiện · Chờ xác nhận · Huỷ. Mỗi việc nằm ở đúng 1 cột trạng thái.

![Công việc theo trạng thái](anh/luot5/may_tinh_117_cong_viec_trang_thai.png)

- **Theo khối lượng**: chọn **Năm** → số việc từng tháng của mỗi người (theo hạn, không tính việc huỷ).

## 5. Báo cáo Telesales

![Báo cáo Telesales](anh/luot5/may_tinh_101_telesales.png)

Dùng để xem: với **khách mới tạo trong kỳ**, từng người đã gọi chưa → gọi được chưa → đã hẹn chưa → ra đơn chưa → thu tiền chưa.

**Thanh lọc** (1 hàng trên cùng):
- **Báo cáo theo**: Người phụ trách (mặc định) hoặc Phòng ban.
- **Người phụ trách** (có mục "Chưa phụ trách") · **Nguồn khách** · **Nhóm khách**.
- **Thời gian tạo KH**: chọn những khách nào đưa vào báo cáo (mặc định Tháng này).
- **Thời gian gọi điện** · **Thời gian có lịch hẹn** · **Thời gian tạo đơn**: mặc định *Mọi lúc*. Chọn kỳ thì chỉ đếm cuộc gọi / lịch hẹn / đơn trong kỳ đó.

**Bảng** (mỗi ô có số + %):

| Cột | Nghĩa |
|---|---|
| Khách hàng | Số khách tạo trong kỳ |
| Đã gọi | Khách có ít nhất 1 cuộc gọi (ghi ở Trao đổi, loại "Cuộc gọi") |
| Gọi được | Khách có ít nhất 1 cuộc gọi "Gọi được" |
| Gọi nhỡ | Khách đã gọi nhưng **chưa lần nào** gọi được |
| Chưa gọi | Khách chưa có cuộc gọi nào |
| Đã đặt lịch hẹn / Hoàn thành / Chưa có | Lịch hẹn = **công việc gắn khách** (việc đã huỷ không tính); Hoàn thành = việc đã xong |
| Đơn hàng · Giá trị · Đã thu · Công nợ | Đơn đã duyệt / hoàn thành của các khách này |
| Chưa có đơn hàng | Khách chưa có đơn nào |

- Dòng **Tổng** cuối bảng. Khối **Phễu khách mới** ở trên: khách mới → đã gọi → gọi được → có lịch hẹn → có đơn.
- **Bấm vào 1 số** → mở danh sách khách của ô đó; bấm tên khách để mở hồ sơ.

![Bấm số xem danh sách khách](anh/luot5/may_tinh_102_telesales_ds_khach.png)

- **⬇ Tải Excel**: tải bảng (chỉ người có quyền "Download báo cáo").
- Cuộc gọi cũ (trước bản này) chưa có kết quả: chỉ được tính vào **Đã gọi**, không vào Gọi được / Gọi nhỡ.

### Ghi kết quả cuộc gọi

![Cuộc gọi có kết quả](anh/luot5/may_tinh_100_cuoc_goi_ket_qua.png)

Ở hồ sơ khách → tab **Trao đổi**: chọn loại **Cuộc gọi** thì hiện thêm ô **Gọi được / Không nghe máy**. Ghi đúng ô này thì báo cáo mới tách được gọi được / gọi nhỡ.
(Sau này nối tổng đài OmiCall thì máy tự ghi.)

## 6. Mục tiêu doanh số

![Mục tiêu doanh số](anh/luot5/may_tinh_104_muc_tieu.png)

- Tab **Mục tiêu doanh số**: bảng **nhân viên × 12 tháng** của 1 năm (chọn năm ở góc trái).
- Mỗi ô: **mục tiêu doanh thu** của người đó trong tháng (gõ số, máy tự thêm dấu chấm). Dưới ô là **Thực**: doanh thu thật + % đạt (xanh khi đạt).
- Cột **Cả năm** và dòng **Tổng** tự cộng. Biểu đồ trên cùng: mục tiêu và doanh thu thật của cả bảng theo tháng.
- Sửa xong bấm **Lưu mục tiêu** (chỉ ô thay đổi được ghi, có nhật ký ai sửa).
- **Mục tiêu phòng ban** = tổng mục tiêu người trong phòng (không đặt riêng).
- Người được xem: người có quyền Sửa mục tiêu thấy cả công ty; Trưởng nhóm thấy người trong phòng; nhân viên chỉ thấy mục tiêu của mình (không sửa được).

![Nhân viên xem mục tiêu](anh/luot5/dien_thoai_106_nhan_vien_muc_tieu.png)

## 7. ⚙ Quyền báo cáo

Cài đặt → **Phân quyền** → nhóm **Thống kê KPI (Báo cáo)**:

| Dòng | Ô | Ý nghĩa |
|---|---|---|
| Khách hàng · Phòng ban / Nhân viên · Sản phẩm · Chiến dịch · Công việc · Telesales | Truy cập · Xem tất cả | Có Truy cập thì thấy tab; **Xem tất cả** = số cả công ty |
| Báo cáo của phòng ban trực thuộc | Truy cập | Không có "Xem tất cả" nhưng tích ô này → thấy số của người trong phòng mình + phòng con |
| Download báo cáo | Truy cập | Hiện nút **Tải Excel** |
| Mục tiêu doanh số | Truy cập · Chỉnh sửa | Xem / đặt mục tiêu |

Không có "Xem tất cả" và không có "phòng ban trực thuộc" → **chỉ thấy số của chính mình**.

![Nhân viên chỉ thấy số của mình](anh/luot5/may_tinh_105_nhan_vien_telesales.png)

Nhóm mặc định (Quản trị sửa được):
- **Ban Giám Đốc**, **Sales Admin**: mọi báo cáo, xem tất cả, tải Excel, đặt mục tiêu.
- **Trưởng nhóm kinh doanh**: mọi báo cáo, số của phòng mình + phòng con; xem mục tiêu.
- **Nhân viên kinh doanh**: Phòng ban / Nhân viên, Công việc, Telesales — số của mình; xem mục tiêu của mình.
- **Kế toán**: Khách hàng, Phòng ban / Nhân viên, Sản phẩm (xem tất cả), tải Excel, xem mục tiêu.
- Máy chủ cũ cập nhật bản này: nhóm mặc định tự được thêm các dòng trên **1 lần**; dòng Quản trị đã tự sửa giữ nguyên.
