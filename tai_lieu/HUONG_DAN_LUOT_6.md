# HƯỚNG DẪN SỬ DỤNG CRM — PHẦN 6: KẾT NỐI (TỔNG ĐÀI, TIN NHẮN)

> Bản 0.7.8 · cập nhật 09/12/2026 · Tài liệu này **sửa được**: mở bằng Notepad / VS Code, sửa chữ rồi lưu.
> Ảnh minh hoạ trong `anh/luot6/` (dữ liệu thử). Cả phần này dành cho **Quản trị** (chỉ Nhóm Admin thấy).

---

## 1. Kết nối là gì

**Cài đặt → Kết nối (tổng đài, tin nhắn)**: chỗ nối sẵn để phần mềm khác **tự gửi** dữ liệu vào CRM.

- **CRM chỉ NHẬN**: không giữ mật khẩu phần mềm kia, không đăng nhập, không sửa / xoá gì bên đó.
- **Mặc định TẮT.** Chưa bật thì CRM từ chối mọi dữ liệu gửi tới.

Có 2 cổng:

| Cổng | Phần mềm kia gửi gì | CRM làm gì |
|---|---|---|
| **Tổng đài (cuộc gọi)** | Mỗi cuộc gọi **kết thúc**: số khách, gọi ra / vào, nghe máy / nhỡ, thời lượng, ghi âm, máy lẻ | Tìm khách theo SĐT (cả SĐT người liên hệ) → ghi trao đổi **Cuộc gọi** |
| **Chatwoot (tin nhắn)** | Mỗi tin khách nhắn vào Fanpage / Instagram / Zalo (đã nối Chatwoot) | Tìm khách → ghi trao đổi **Khách nhắn tin** + chuông |

![Trang Kết nối](anh/luot6/may_tinh_130_ket_noi.png)

## 2. Cách nối (làm 1 lần)

1. Bấm **Tạo mã** → hiện **địa chỉ nhận**, dạng `https://crm.tahico.vn/api/noi/.../<mã>`.
   - Bấm **Chép địa chỉ**.
   - Địa chỉ **chỉ hiện 1 lần**. Quên thì bấm **Đổi mã**; địa chỉ cũ hết dùng ngay.
   - Ai có địa chỉ này đều gửi được dữ liệu vào CRM. **Không gửi địa chỉ qua nhóm chat.**
2. Dán địa chỉ vào phần mềm kia:
   - **Tổng đài**: người quản trị tổng đài dán vào mục **gửi thông báo cuộc gọi (webhook)**.
   - **Chatwoot**: Settings → Integrations → Webhooks → Add, tích **Message created**.
3. Bấm **Bật**.
4. Gọi thử 1 cuộc, hoặc nhắn thử 1 tin, rồi mở **Nhật ký nhận** xem CRM đã nhận chưa.

![Địa chỉ nhận](anh/luot6/may_tinh_131_dia_chi_nhan.png)

⚙ **Máy chủ — làm 1 lần khi nối tổng đài:**
- Trang CRM nằm sau **Cloudflare Access**, phải đăng nhập email mới vào được. Tổng đài ở bên ngoài nên sẽ bị Access chặn.
- Cách mở: trên trang Cloudflare, vào Access → Applications → thêm 1 ứng dụng cho đường dẫn `crm.tahico.vn/api/noi/*`, chính sách **Bypass**.
- Đường này vẫn an toàn: sai mã hoặc cổng đang tắt thì CRM trả "không tìm thấy".
- Chatwoot chạy **cùng máy chủ** thì dán địa chỉ nội bộ, không qua Access.

## 3. Tổng đài — cuộc gọi

- **Khớp khách**: theo SĐT khách **và** SĐT người liên hệ; đọc được cả số dạng +84 / 84.
- **Ghi vào trang khách** 1 trao đổi loại **Cuộc gọi**, ví dụ: "📞 Gọi ra · nghe máy, 2 phút 15 giây · máy lẻ 101 (tổng đài tự ghi)", kèm link ghi âm.
  - Kết quả **Gọi được / Gọi nhỡ** điền sẵn, nên **báo cáo Telesales** tự có số gọi điện, không cần nhân viên ghi tay.
- **Máy lẻ → nhân viên**: gán mỗi máy lẻ cho 1 người.
  - Gán rồi thì cuộc gọi ghi đúng người gọi.
  - Chưa gán thì ghi "Hệ thống".
- **Khách gọi vào bị nhỡ** → chuông **"Cuộc gọi nhỡ"** cho người phụ trách khách (tắt được trong Cài đặt thông báo).
- **Số chưa có khách**: chỉ ghi ở Nhật ký nhận, **không tự tạo khách**.
- **Không ghi 2 lần**:
  - Cùng 1 cuộc gọi gửi lại thì bỏ qua.
  - Báo "đang đổ chuông" thì bỏ qua; chỉ ghi lúc cuộc gọi kết thúc.

## 4. Chatwoot — tin nhắn

- **Tìm khách** theo thứ tự: mã Chatwoot (kênh "Chatwoot" ở tab Kênh của khách) → SĐT → email.
  - Tìm thấy theo SĐT / email thì CRM tự lưu mã Chatwoot vào khách. Lần sau khớp ngay.
- **Người nhắn chưa có trong CRM** → tạo khách **Hộp chờ** (tên + mã Chatwoot) để Sales bấm "Nhận khách này". Bỏ tích ô này thì chỉ ghi nhật ký.
- **Mỗi cuộc hội thoại chỉ ghi 1 trao đổi mỗi ngày**, không ghi từng tin. Ví dụ: "💬 Khách nhắn tin qua Fanpage: «…»".
  - Có điền **Địa chỉ Chatwoot** thì trao đổi kèm link mở thẳng cuộc hội thoại.
- **Chuông "Khách nhắn tin"** cho người phụ trách khách.
- **Bỏ qua**: tin nhân viên / máy trả lời, ghi chú nội bộ, các sự kiện khác (đổi trạng thái hội thoại…).

![Khách Hộp chờ tạo từ tin nhắn](anh/luot6/may_tinh_134_khach_tu_tin_nhan.png)

## 5. Gửi thử, Nhật ký nhận

- **Gửi thử**: chạy y như nhận thật nhưng **không ghi gì**. CRM báo sẽ ghi vào khách nào, hoặc vì sao không khớp.
  - Đổi số trong dữ liệu mẫu thành số khách có thật để thử.
  - Khi đã nối thật: chép dữ liệu ở "Xem dữ liệu" của Nhật ký dán vào đây để kiểm.
- **Nhật ký nhận**: mỗi lần nhận ghi lúc nhận, kết quả, khách khớp (bấm mở được) và **dữ liệu nguyên văn**. Máy giữ 500 lần gần nhất mỗi cổng.
  - Kết quả là một trong: **Đã ghi vào khách** · **Khách mới (Hộp chờ)** · **Chưa có khách** · **Bỏ qua** · **Đã ghi trước đó** · **Lỗi**.
- **Lỗi gần nhất** hiện màu vàng trên cổng. Khi lỗi, CRM vẫn trả "đã nhận" để phần mềm kia không gửi lại dồn dập. Gặp lỗi thì báo bộ phận Quản trị kèm "Xem dữ liệu".

![Gửi thử](anh/luot6/may_tinh_133_gui_thu.png)
![Nhật ký nhận trên điện thoại](anh/luot6/dien_thoai_132_nhat_ky.png)

## 6. Chỗ chưa chắc

1. Chưa có tài liệu dạng dữ liệu tổng đài gửi sang, nên CRM **đọc mềm nhiều tên ô hay gặp**. Khi nối thật: gọi thử 1 cuộc → xem "Xem dữ liệu" → nếu CRM chưa đọc đúng số / máy lẻ thì báo để chỉnh (khoảng 15 phút).
2. Gửi **ZNS / SMS / email hàng loạt** chưa làm: đó là CRM gửi ra ngoài, cần tài khoản và mẫu được duyệt (câu hỏi 10).
3. **Bấm số để gọi** từ CRM (click-to-call) chưa làm: việc này cần CRM ra lệnh cho tổng đài.

## 7. Giao diện Sáng / Tối (mọi người dùng)

Nút **🖥 / ☀️ / 🌙** ở thanh trên cùng (cạnh chuông) và góc phải trang đăng nhập. Mỗi lần bấm đổi theo vòng:
**Tự động (theo máy)** → **Sáng** → **Tối** → Tự động…
- **Tự động**: máy / điện thoại để chế độ tối thì CRM tối, để sáng thì CRM sáng (mặc định).
- Lựa chọn **nhớ trên từng máy / trình duyệt** (đổi máy thì chọn lại), không ảnh hưởng người khác.

![Giao diện Tối](anh/luot6/may_tinh_141_khach_toi.png)
