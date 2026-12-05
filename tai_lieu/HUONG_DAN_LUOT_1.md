# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 1: KHÁCH HÀNG

> Bản 0.3.0 (đang làm) · cập nhật 05/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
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
| **Mối quan hệ** | Tên · Màu · **Số ngày đừng quên** (quá số ngày này không liên hệ → khách vào lọc "Đừng quên", sắp có ở phần danh sách) · Mô tả · Bắt buộc ghi lý do. Mặc định: Mới tiếp nhận 3 · Đang xác định nhu cầu 60 · Mục tiêu 14 · Tiềm năng 7 · Khách hàng 90 · Ngoài tệp 120 · Không hợp lệ 365 ngày. "Ngoài tệp", "Không hợp lệ", "Thất bại" bắt buộc ghi lý do. |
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

## 5. Danh sách khách (sắp có)
Lọc thời gian, Đừng quên / Sinh nhật / Mới cập nhật, bộ lọc nâng cao + lưu bộ lọc, chọn cột, sửa nhanh trong ô.

## 6. Trang chi tiết khách (sắp có thêm)
% hoàn thiện hồ sơ, ghim trao đổi, tab Giới thiệu.

## 7. Thao tác hàng loạt, gộp khách (sắp có thêm)

## 8. Hành trình khách hàng (sắp có)

## 9. Nhập / xuất Excel (sắp có)

## 10. ⚙ Luật thu hồi khách (sắp có)

---
*Ghi chú cho người sửa tài liệu: mỗi lần CRM đổi cách dùng, sửa đúng mục ở trên + đổi số bản / ngày ở đầu file.*
