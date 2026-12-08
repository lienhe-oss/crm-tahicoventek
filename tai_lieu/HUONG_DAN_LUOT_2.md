# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 2: CÔNG VIỆC + LỊCH HẸN

> Bản 0.4.7 · cập nhật 06/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot2/` (dữ liệu thử). Dấu ⚙ = phần dành cho **Quản trị**.
> Lượt 2 làm theo từng phần; phần nào chưa xong ghi rõ "(sắp có)".

---

## 1. Thêm công việc

Có 2 cách:
- **Công việc → + Thêm công việc**.
- Ở trang khách → tab **Công việc** → **+ Thêm công việc**: khách đó được **điền sẵn** vào ô "Khách hàng liên quan".

Trang **Thêm mới công việc** gồm 2 cột:

![Form thêm công việc](anh/luot2/may_tinh_21_form_cong_viec.png)

| Cột | Ô |
|---|---|
| **Thông tin công việc** | Tên công việc* (tối đa 255 chữ) · Thời gian thực hiện* (từ → đến; mặc định **bây giờ → +1 giờ**, đổi giờ bắt đầu thì giờ kết thúc dời theo) · Dự kiến hoàn thành · Mức độ (Khẩn cấp / Cao / Trung bình / Thấp) · Nội dung · Người thực hiện* (mặc định là bạn) · Người liên quan · Khách hàng liên quan (gõ tên / SĐT / mã khách để thêm, thêm được nhiều khách) |
| **Phân loại** | Loại công việc · Màu (7 màu, hoặc không màu) · Mã công việc (tự sinh khi lưu, dạng `CV/2026/000001`, không trùng) · Khối lượng (số tuỳ ý: giờ, số máy…) |

- Nút: **Huỷ** (không lưu, quay lại trang trước) · **Thêm mới** (lưu rồi mở trang công việc).
- Người thực hiện cũng là người liên quan thì chỉ tính là người thực hiện.
- Ô ngày giờ hiện theo cài đặt ngôn ngữ của Windows / điện thoại (máy để tiếng Việt sẽ là ngày/tháng/năm).
- Thêm công việc có gắn khách → trang khách đó có 1 dòng trao đổi hệ thống "Tạo công việc CV/… : tên việc".
- **Dự án**: (sắp có — phần 2E). **Đính kèm tệp**: ở trang công việc, tab **Tệp** (mục 2).

## 2. Trang công việc

Bấm vào 1 dòng công việc để mở trang công việc. Bên trái: thông tin + nút trạng thái; bên phải: các tab.

![Trang công việc](anh/luot2/may_tinh_22_chi_tiet_cong_viec.png)

### Trạng thái

**Mới giao → Đang thực hiện → Chờ xác nhận → Đã hoàn thành** (hoặc **Huỷ**). Quá giờ kết thúc mà chưa xong → hiện **Chậm tiến độ** màu đỏ (tự tính).

| Ai | Nút |
|---|---|
| **Người thực hiện** | **▶ Bắt đầu làm** · **✓ Báo đã xong** (→ Chờ xác nhận, người giao kiểm lại) |
| **Người giao việc** (hoặc quản lý: nhóm có "Xem tất cả", trưởng nhóm có quyền sửa việc phòng ban trực thuộc) | **✓ Xác nhận hoàn thành** + **chấm sao 1–5** · **↩ Trả lại** (ghi lý do, về Đang thực hiện) · **Huỷ việc** (ghi lý do) · **Mở lại** việc đã xong (ghi lý do) · **Khôi phục** việc đã huỷ |

- Tự giao việc cho mình: bấm **✓ Hoàn thành** là xong luôn, không chấm sao cho mình.
- Mỗi lần đổi trạng thái có 1 dòng trong **Trao đổi** (kèm lý do / số sao) và trong **Nhật ký**.
- **Hoàn thành việc có gắn khách = đã chăm sóc khách**: khách được cập nhật **Liên hệ lần cuối** (+1 tương tác, trang khách ghi
  "Hoàn thành công việc …"). Luật thu hồi khách và "Đừng quên" tính theo mốc này.
- Việc cha còn việc con chưa xong vẫn hoàn thành được, CRM chỉ nhắc "Còn N việc con chưa xong".

![Xác nhận hoàn thành + chấm sao](anh/luot2/may_tinh_26_hoan_thanh_cham_sao.png)

### Sửa / xoá
- **Sửa tại chỗ**: **nhấp đúp** vào ô ở khung Thông tin (tên, thời gian, mức độ, người thực hiện, loại, khối lượng), đổi xong tự lưu; Esc để bỏ.
- **Sửa tất cả**: mở lại form đầy đủ. Chỉ **người giao việc** (hoặc quản lý) đổi được **người thực hiện**.
- **Xoá**: có hỏi lại; việc đã xoá không hiện trong danh sách (vẫn còn trong nhật ký).

### Các tab
- **Trao đổi**: ghi tiến độ, hỏi thêm; **Mẫu trả lời nhanh** chèn câu soạn sẵn; **@ Nhắc tên** đồng nghiệp. Ai xem được việc thì trao đổi được.
- **Khách hàng**: khách gắn với việc; gõ tên / SĐT / mã để gắn thêm, **Bỏ** để gỡ.
- **Việc con**: chia việc lớn thành bước nhỏ, giao từng người; **+ Thêm việc con** (việc cha điền sẵn); thanh tiến độ "đã xong / huỷ x / y".
- **Việc liên quan**: nối 2 việc với nhau (gõ tên / mã việc); cả 2 việc đều thấy nhau.
- **Tệp**: **+ Đính kèm tệp** (chọn được nhiều tệp). Tối đa **10 MB / tệp, 30 tệp / việc**; không nhận tệp chạy được (.exe, .bat, .js, .html…) —
  cần gửi thì nén .zip. Bấm tên tệp để tải về. Xoá tệp: người sửa được việc hoặc người đã đính kèm.
- **Nhật ký**: ai đổi gì, lúc nào (giá trị trước → sau).

![Tab Việc con](anh/luot2/may_tinh_28b_tab_viec_con.png)

## 3. Timeline và Tổng quan

Menu **Công việc** có 5 tab: **Tổng quan** · **Timeline** · **Lịch** (mục 3b) · **Dự án** (mục 3c) · **Đi tuyến** (mục 3f).

### Timeline
Công việc chia 4 nhóm (giờ Việt Nam; việc Huỷ không nằm trong nhóm nào):

| Nhóm | Gồm |
|---|---|
| **Hôm nay** | việc chưa xong, chưa quá hạn, bắt đầu trước hết hôm nay (đang làm / bắt đầu trong hôm nay) |
| **Quá hạn** | việc chưa xong mà đã qua giờ kết thúc (= Chậm tiến độ) |
| **Sắp tới** | việc chưa xong bắt đầu từ ngày mai |
| **Hoàn thành** | việc đã hoàn thành (mới xong lên trước) |

![Timeline](anh/luot2/may_tinh_24_danh_sach_cong_viec.png)

- Mỗi nhóm hiện 20 việc đầu; nhiều hơn thì bấm **Xem tất cả N ›** (có chia trang).
- Cột: **Công việc** (tên, loại, mã, người làm, 💬 số trao đổi) · **Mức độ** · **Thời gian** · **Tiến độ** (chữ trạng thái + thanh %; đỏ khi chậm).
  Tiến độ: có việc con thì = % việc con đã xong / huỷ; không có thì theo trạng thái (Mới 0% · Đang làm 50% · Chờ xác nhận 90% · Xong 100%).
- **Tất cả** (mọi việc bạn được xem) / **Của tôi** (việc bạn là người thực hiện) · ô tìm theo tên / mã.
- **Bộ lọc**: thời gian (thực hiện / hạn kết thúc / ngày tạo / ngày hoàn thành; hôm nay, tuần này, tháng này… hoặc khoảng ngày) · mã ·
  loại · người giao · phòng ban (của người làm, gồm phòng con) · người thực hiện · mức độ · số sao · trạng thái (có "Chậm tiến độ") ·
  theo khách liên quan (tên / SĐT / mã · nhóm khách · mối quan hệ · nguồn). Bộ lọc đang bật hiện thành thẻ, bấm × để bỏ từng cái, **Bỏ lọc** để bỏ hết.
- Lọc theo khách chỉ xét khách bạn được xem; nhóm quyền không vào được Khách hàng thì không lọc theo khách.
- Cột **Dự án**: thêm khi làm phần Dự án (2E).

![Bộ lọc công việc](anh/luot2/may_tinh_30_bo_loc_cong_viec.png)

### Tổng quan
- **Công việc của tôi** (việc bạn thực hiện): Hôm nay · Chậm tiến độ · Sắp tới (7 ngày) · Hoàn thành (7 ngày qua).
- **4 số** (trong phạm vi việc bạn được xem): Đang mở · Quá hạn · **Chờ tôi xác nhận** (việc bạn giao, người làm đã báo xong) ·
  Hoàn thành 7 ngày. Bấm vào ô số để mở danh sách tương ứng.
- **Lịch 7 ngày của tôi**: hôm nay + 6 ngày tới, việc chậm tô đỏ, việc xong gạch ngang. Lịch đầy đủ: tab **Lịch** (mục 3b).
- Nút **+ Thêm công việc**. Nút Thêm quy trình / Thêm dự án: thêm khi làm phần 2F / 2E.

![Tổng quan](anh/luot2/may_tinh_32_tong_quan_cong_viec.png)

Bạn **được xem** công việc khi: bạn là người thực hiện, người giao, hoặc người liên quan; hoặc nhóm quyền có "Xem tất cả";
hoặc có quyền "Công việc của phòng ban trực thuộc" (xem việc của người trong phòng mình và phòng con).

## 3b. Lịch hẹn (Công việc → Lịch)

Lịch hẹn **chính là công việc** xem dạng lịch (không phải mục riêng): hẹn gặp khách, hẹn lắp đặt… cứ thêm thành công việc có giờ.

- 4 kiểu xem: **Tháng** · **Tuần** · **Ngày** · **Danh sách** (theo tháng, nhóm theo ngày). Nút **‹ Hôm nay ›** để chuyển.
- **Thêm việc nhanh**: kiểu Tháng — bấm chỗ trống trong ô ngày (việc lúc 9:00 ngày đó); kiểu Tuần / Ngày — bấm vào giờ trống
  (việc bắt đầu đúng giờ đó, dài 1 giờ). Form thêm mới mở ra với giờ đã điền sẵn.
- Màu khối = màu công việc (không có thì màu loại công việc). Việc chậm tô đỏ, việc xong gạch ngang. Việc Huỷ không hiện (lọc trạng thái Huỷ để xem).
- Việc kéo dài nhiều ngày hiện ở mọi ngày nó chạm vào.
- Dùng chung **Tất cả / Của tôi**, ô tìm và **Bộ lọc** với Timeline (phần lọc thời gian trong Bộ lọc không áp vào Lịch — Lịch theo khoảng đang xem).
- Trên điện thoại: kiểu **Ngày** hoặc **Danh sách** dễ xem hơn kiểu Tuần.
- Nối Google Calendar: để sau.

![Lịch tháng](anh/luot2/may_tinh_33_lich_thang.png)
![Lịch tuần](anh/luot2/may_tinh_34_lich_tuan.png)
![Lịch danh sách trên điện thoại](anh/luot2/dien_thoai_35_lich_danh_sach.png)

## 3c. Dự án (Công việc → Dự án)

Dự án = **nhóm nhiều công việc cùng một mục tiêu** (vd: lắp đặt trọn gói 1 tiệm rửa xe). Xếp theo **Thư mục → Dự án → Công việc**.

- **Thư mục**: bấm **+ Thư mục** để tạo (vd "Lắp đặt 2026"). Bấm tên thư mục ở hàng trên để xem dự án trong đó; **Đổi tên** / **Xoá thư mục**
  (xoá thư mục không xoá dự án — dự án chuyển về "Chưa xếp thư mục").
- **+ Thêm dự án**: tên (bắt buộc), thời gian, mô tả, **người phụ trách** (mặc định là mình), **người tham gia**, thư mục, mã
  (để trống thì tự sinh DA/2026/0001).
- **🔒 Riêng tư**: chỉ người phụ trách, người tham gia, người tạo — và người có quyền **Xem tất cả** dự án — thấy dự án.
  Người khác không thấy trong danh sách, cũng không gắn việc vào được.
- Trang dự án: thanh **tiến độ** (số việc xong / số việc, không tính việc huỷ; báo số việc quá hạn), tab **Công việc**
  (nút **+ Thêm công việc** — form mở ra đã chọn sẵn dự án) và tab **Tệp** (bản vẽ, báo giá đã duyệt, biên bản… tối đa 10 MB / tệp).
- Người phụ trách và người tham gia đính kèm tệp được; sửa / xoá dự án cần quyền Sửa / Xoá **và** là người phụ trách / người tạo
  (hoặc có quyền Xem tất cả).
- Gắn việc có sẵn vào dự án: mở việc → **Sửa tất cả** → ô **Dự án**.
- Xoá dự án: các công việc vẫn còn, chỉ bỏ gắn dự án.
- Quyền mặc định (Cài đặt → Phân quyền, dòng **Dự án**): Ban Giám Đốc, Sales Admin đủ cả; Trưởng nhóm thêm / sửa / xoá;
  Marketing thêm / sửa; nhân viên còn lại chỉ xem.

![Danh sách dự án](anh/luot2/dien_thoai_39_danh_sach_du_an.png)
![Trang dự án](anh/luot2/may_tinh_38_chi_tiet_du_an.png)

## 3d. Công việc quan trọng ★

- Mở công việc → bấm nút **☆** cạnh tên (thành **★** vàng) để đánh dấu quan trọng; bấm lại để bỏ. Hoặc tích ô
  **★ Công việc quan trọng** khi thêm / sửa việc.
- Việc quan trọng có dấu ★ ở Timeline và hiện ở khối **★ Công việc quan trọng** trong **Tổng quan** (việc chưa xong mà mình làm / giao / liên quan).
- Bộ lọc công việc có thêm ô **Dự án** và **Chỉ việc ★ quan trọng**.

![Việc quan trọng trong dự án](anh/luot2/may_tinh_37_viec_trong_du_an.png)
![Tổng quan có khối Công việc quan trọng](anh/luot2/may_tinh_40_tong_quan_quan_trong.png)

## 3e. Quy trình mẫu

Việc lặp lại nhiều phòng cùng làm (vd **Bán hàng lắp đặt**: Duyệt phiếu xuất kho — Kế toán → Kế toán xuất hàng → In đơn và xuất kho — Kho →
Kỹ thuật kiểm tra → Giao hàng — Kho → Kỹ thuật lắp đặt → Kinh doanh xác nhận) — tạo 1 lần ra **1 việc cha + mỗi bước 1 việc con**.

**Dùng mẫu** (ai thêm được công việc): Công việc → Tổng quan → **+ Theo quy trình mẫu** (hoặc nút cùng tên ở tab Công việc của khách /
trang dự án — khách / dự án được điền sẵn) → **Dùng mẫu này**:
- Đặt tên việc cha, giờ **bắt đầu**, **người điều phối** (theo dõi việc cha, mặc định là mình), khách, dự án, ★, ghi chú.
- Cột phải: từng bước với **người làm** gợi ý sẵn (người cố định của bước → trưởng phòng của phòng ban → người đầu tiên trong phòng →
  chính mình). Đổi được từng bước. Giờ từng bước tự tính: bước sau bắt đầu khi bước trước hết hạn.
- Bấm **Tạo công việc** → mở việc cha ở tab Việc con. Người làm các bước được thêm làm **người liên quan** của việc cha (thấy cả quy trình);
  khách hàng gắn vào việc cha. Trang việc cha ghi dòng **Quy trình mẫu**.

**Sửa mẫu** (Quản trị / người có quyền Cài đặt CRM — Sửa): Cài đặt → **Quy trình mẫu** → **+ Thêm quy trình mẫu** hoặc **Sửa**:
- Tên, **nhóm quy trình** (gom mẫu cùng nhóm), loại cho việc cha, mô tả (thành nội dung việc cha), **Ẩn** (nhân viên không thấy).
- Các bước (tối đa 30): tên · phòng ban · người cố định (để "Theo phòng ban" thì lúc áp mới chọn người) · **hạn** (giờ / ngày) · loại ·
  hướng dẫn cho người làm. Nút ↑ ↓ đổi thứ tự, ✕ bỏ bước. Cả quy trình tối đa 1 năm.
- Sửa / xoá mẫu không ảnh hưởng công việc đã tạo.
- Mẫu "Bán hàng lắp đặt" có sẵn để làm ví dụ — **hạn từng bước là số đặt tạm** (4 giờ / 1 ngày), Quản trị sửa lại cho đúng thực tế.

![Chọn quy trình mẫu](anh/luot2/may_tinh_43_chon_quy_trinh.png)
![Áp quy trình](anh/luot2/may_tinh_44_ap_quy_trinh.png)
![Việc cha + 7 việc con](anh/luot2/may_tinh_45_viec_theo_quy_trinh.png)
![Sửa quy trình mẫu](anh/luot2/may_tinh_41_sua_quy_trinh_mau.png)

## 3f. Lịch đi tuyến

Đi thăm khách định kỳ (vd thứ Hai + thứ Năm hằng tuần) — tạo **sẵn** từng lần ghé thành công việc.

- Khách hàng → tích chọn các khách → thanh dưới bảng bấm **Lịch đi tuyến**.
- Chọn **Thứ** (T2…CN), **Tuần trong tháng** (Tuần 1 = ngày 1–7, Tuần 2 = ngày 8–14 … Tuần 5 = ngày 29–31; để cả 5 = tuần nào cũng đi),
  **Từ ngày / Đến ngày** (tối đa 1 năm), giờ, **người thực hiện** (mặc định người phụ trách của từng khách; khách chưa có người phụ trách →
  giao cho người tạo), loại công việc, ghi chú.
- Bấm **Tạo lịch** → hiện "Sẽ tạo N việc… cho ai bao nhiêu việc, ngày đầu…" → **Đồng ý** mới tạo. Mỗi lần tối đa 3.000 việc
  (quá thì rút ngắn khoảng ngày hoặc chọn ít khách hơn).
- Mỗi lần ghé = 1 việc "Đi tuyến: <tên khách>" gắn khách đó; hoàn thành thì khách được tính đã chăm sóc. Lịch sử khách chỉ ghi 1 dòng cho cả lịch.
- Công việc → tab **Đi tuyến**: danh sách lịch (khách, thứ, khoảng ngày, số việc / xong / huỷ). Mở lịch → **Huỷ lịch (các lần chưa tới)**:
  các việc chưa tới giờ và chưa làm chuyển sang Huỷ; lần đã qua / đang làm giữ nguyên. Người tạo lịch (hoặc quản lý xem tất cả công việc) mới huỷ được.

![Hộp thêm lịch đi tuyến](anh/luot2/may_tinh_46_hop_di_tuyen.png)
![Trang lịch đi tuyến trên điện thoại](anh/luot2/dien_thoai_47_lich_di_tuyen.png)

## 3g. Luật nhắc chăm sóc (Cài đặt → Luật nhắc chăm sóc)

Tự tạo việc nhắc khi khách lâu không liên hệ. **Mặc định TẮT** — chưa bật luật nào thì không có gì chạy.

- **+ Thêm luật**: tên luật · **mối quan hệ** áp dụng (không tích = mọi MQH) · **không liên hệ từ N ngày** (tính từ "Liên hệ lần cuối";
  khách chưa liên hệ lần nào tính từ ngày tạo) · **tên công việc** + nội dung (bấm các nút biến như `{{ten_khach}}`, `{{so_ngay}}`, `{{sdt}}`
  để chèn) · giao cho **người phụ trách khách** hoặc **1 người cố định** · hạn hoàn thành · loại · mức độ.
- Gõ sai biến (vd `{{at.e_account_name}}`) hoặc thiếu ngoặc → **không cho lưu**, báo các biến dùng được.
- Luật mới lưu xong luôn **TẮT**. Bấm **Chạy thử** để xem sẽ tạo việc cho khách nào, ai làm, khách nào bị bỏ qua và vì sao — chạy thử không tạo gì.
- Tích ô **Bật**: hỏi lại "sẽ tạo khoảng N việc" rồi mới bật. Luật bật tự chạy mỗi 10 phút (mọi giờ); Quản trị bấm **Chạy ngay** để chạy liền.
- **Chống trùng**: khách đang có việc nhắc chưa xong thì không tạo thêm. Hoàn thành việc nhắc = khách được tính đã liên hệ → hết nhắc tới khi
  lại quá N ngày. 1 khách khớp nhiều luật trong 1 lần chạy → chỉ 1 việc (luật đứng trên).
- Khách chưa có người phụ trách (khi giao cho người phụ trách) → bỏ qua, ghi lý do.
- **Nhật ký chạy**: mỗi lần bấm Chạy ngay, và mỗi lần tự chạy có tạo việc → bấm **Xem** để thấy chi tiết.
- Việc tạo tự động ghi "Tạo tự động: Luật nhắc …" ở trang việc; lịch sử khách ghi 1 dòng.
- Điều kiện theo đơn hàng / báo giá (chưa mua lại N ngày, báo giá chưa thành đơn): **đã có** — xem Hướng dẫn phần 4, mục 7.

![Luật nhắc chăm sóc](anh/luot2/may_tinh_50_luat_nhac.png)
![Form luật trên điện thoại](anh/luot2/dien_thoai_49_form_luat_nhac.png)

## 4. Tab Công việc ở trang khách

Trang khách có tab **Công việc (n)**: các công việc có gắn khách này mà bạn được xem, và nút **+ Thêm công việc** (điền sẵn khách).

![Tab Công việc ở trang khách](anh/luot2/may_tinh_23_tab_cong_viec_khach.png)

Người không được xem khách đó vẫn thấy công việc (nếu được giao) nhưng chỉ thấy **mã khách**, không thấy tên / SĐT.

## 5. ⚙ Cài đặt cho công việc

### Phân quyền (Cài đặt → Phân quyền)
Thêm 2 dòng quyền:
- **Công việc**: Truy cập · Thêm · Sửa · Xoá · Xem tất cả.
- **Công việc của phòng ban trực thuộc**: Truy cập · Sửa · Xoá (xem + sửa / xoá việc của người trong phòng mình và phòng con).

Mặc định: Ban Giám Đốc, Sales Admin đủ quyền + Xem tất cả · Trưởng nhóm: Thêm / Sửa / Xoá + phòng ban trực thuộc ·
Nhân viên kinh doanh, Kế toán, Kho, Kỹ thuật, Marketing: Truy cập / Thêm / Sửa · Chỉ xem: Truy cập + Xem tất cả (không thêm / sửa).
Nhóm không có quyền "Công việc" thì không thấy menu Công việc.

### Loại công việc (Cài đặt → Loại công việc)

![Loại công việc](anh/luot2/may_tinh_20_loai_cong_viec.png)

- Mỗi loại có **Tên**, **Mã** (tự sinh từ tên, **không đổi** khi đổi tên — báo cáo sau này theo mã nên không bị lệch), **Bộ phận sở hữu**
  (để trống = dùng chung), **Màu**, Thứ tự, Ẩn.
- Có sẵn 7 loại: Gọi điện · Gặp khách · Gửi báo giá · Giao hàng · Lắp đặt · Bảo hành / sửa chữa · Việc nội bộ.
- Phần mềm cũ có cả "nhãn" và "loại" công việc; CRM gộp thành 1 danh mục cho gọn.
- Xoá loại đang có việc dùng → chỉ **ẩn** đi (việc cũ vẫn giữ loại).

### Mẫu trả lời nhanh (Cài đặt → Mẫu trả lời nhanh)
Câu trả lời soạn sẵn (Đã xong / Đang làm / Cần thêm thông tin…) để chèn nhanh khi trao đổi trong công việc.

---

### Ảnh trên điện thoại
![Form trên điện thoại](anh/luot2/dien_thoai_21_form_cong_viec.png)
![Trang công việc trên điện thoại](anh/luot2/dien_thoai_27_sau_doi_trang_thai.png)
![Tệp đính kèm trên điện thoại](anh/luot2/dien_thoai_29_tep_dinh_kem.png)
![Tổng quan trên điện thoại](anh/luot2/dien_thoai_32_tong_quan_cong_viec.png)
