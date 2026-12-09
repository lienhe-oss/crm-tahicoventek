"""Thử giao diện Lượt 6A (Cài đặt → Kết nối) bằng Edge — 2 cỡ màn hình, bắt lỗi JS, chụp ảnh. 09/12/2026.
Dùng chung dữ liệu mẫu + đăng nhập của tests/thu_giao_dien.py. "Phần mềm ngoài" = gửi thẳng vào chính CRM (không gọi đi đâu).
Chạy: .venv\\Scripts\\python tests\\thu_giao_dien_luot6.py [thư_mục_ảnh]
"""
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thu_giao_dien as G  # noqa: E402  (đặt CRM_DB tạm + ANH theo đối số)

import uvicorn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from app.main import app  # noqa: E402

ANH = G.ANH
CONG = 8199


def main():
    G.du_lieu_mau()
    may = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=CONG, log_level="warning"))
    threading.Thread(target=may.run, daemon=True).start()
    while not may.started:
        time.sleep(0.1)
    loi = []
    goc = f"http://127.0.0.1:{CONG}"
    with sync_playwright() as pw:
        tr = pw.chromium.launch(channel="msedge", headless=True)
        for ten_kho, kho in (("may_tinh", {"viewport": {"width": 1366, "height": 800}}),
                             ("dien_thoai", {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True})):
            trang = tr.new_page(**kho, locale="vi-VN")
            trang.on("pageerror", lambda e: (print(f"[{ten_kho}] lỗi JS: {e}"), loi.append(f"[{ten_kho}] lỗi JS: {e}")))
            trang.on("console", lambda m: loi.append(f"[{ten_kho}] console: {m.text}") if m.type == "error" else None)
            trang.on("response", lambda r: print(f"[{ten_kho}] {r.status} {r.request.method} {r.url}") if r.status >= 400 else None)
            # 09/12/2026: nút Sáng / Tối (Tự động -> Sáng -> Tối, nhớ sau khi tải lại)
            trang.goto(goc + "/#/dang-nhap", wait_until="networkidle")
            nut_gd = ".giao-dien-dn .nut-giao-dien"
            trang.wait_for_selector(nut_gd)
            chu_de = lambda: trang.get_attribute("html", "data-theme")  # noqa: E731
            if chu_de() is not None:
                loi.append(f"[{ten_kho}] mặc định phải là Tự động (không đặt data-theme)")
            trang.click(nut_gd)
            if chu_de() != "light":
                loi.append(f"[{ten_kho}] bấm lần 1 chưa sang Sáng: {chu_de()}")
            trang.click(nut_gd)
            if chu_de() != "dark":
                loi.append(f"[{ten_kho}] bấm lần 2 chưa sang Tối: {chu_de()}")
            trang.reload(wait_until="networkidle")
            trang.wait_for_selector(nut_gd)
            if chu_de() != "dark":
                loi.append(f"[{ten_kho}] tải lại trang mất lựa chọn Tối")
            trang.screenshot(path=ANH / f"{ten_kho}_140_dang_nhap_toi.png")
            G.dang_nhap(trang, goc, "quantri", ten_kho)
            if chu_de() != "dark" or not trang.locator(".dau .nut-giao-dien").count():
                loi.append(f"[{ten_kho}] sau đăng nhập: mất Tối hoặc không có nút ở thanh trên")
            trang.screenshot(path=ANH / f"{ten_kho}_141_khach_toi.png")
            trang.click(".dau .nut-giao-dien")
            if chu_de() is not None:
                loi.append(f"[{ten_kho}] bấm lần 3 chưa về Tự động")
            trang.click(".dau .nut-giao-dien")  # -> Sáng cho phần còn lại (ảnh tài liệu)
            trang.goto(goc + "/#/cai-dat/ket_noi")
            the_tin = ".the-noi[data-loai='chatwoot']"
            trang.wait_for_selector(the_tin)
            if trang.locator(".the-noi").count() != 2:
                loi.append(f"[{ten_kho}] không đủ 2 cổng")
            trang.screenshot(path=ANH / f"{ten_kho}_130_ket_noi.png", full_page=True)
            # Tạo mã (máy tính: lần đầu; điện thoại: đổi mã -> hỏi xác nhận)
            trang.click(f"{the_tin} button:has-text('Tạo mã'), {the_tin} button:has-text('Đổi mã')")
            if ten_kho == "dien_thoai":
                trang.click(".hop button:has-text('Đồng ý')")
            trang.wait_for_selector(".hop input[aria-label='Địa chỉ nhận']")
            dia_chi = trang.input_value(".hop input[aria-label='Địa chỉ nhận']")
            if "/api/noi/chatwoot/" not in dia_chi:
                loi.append(f"[{ten_kho}] địa chỉ nhận sai: {dia_chi}")
            trang.screenshot(path=ANH / f"{ten_kho}_131_dia_chi_nhan.png")
            trang.click(".hop button:has-text('Đóng')")
            trang.wait_for_selector(f"{the_tin} button:text-is('Bật'), {the_tin} button:text-is('Tắt')")  # chờ vẽ lại sau khi có mã
            if trang.locator(f"{the_tin} button:text-is('Bật')").count():
                trang.click(f"{the_tin} button:text-is('Bật')")
            trang.wait_for_selector(f"{the_tin} :text('Đang bật')")
            # phần mềm ngoài gửi 1 tin (không đăng nhập, không X-CRM)
            r = trang.context.request.post(dia_chi, data=json.dumps({
                "event": "message_created", "message_type": "incoming", "content": f"Khách hỏi giá ({ten_kho})", "account": {"id": 1},
                "inbox": {"id": 1, "name": "Fanpage"}, "conversation": {"id": 5 if ten_kho == "may_tinh" else 6},
                "sender": {"id": 9100 if ten_kho == "may_tinh" else 9101, "name": f"Khách FB {ten_kho}", "type": "contact"}}),
                headers={"Content-Type": "application/json"})
            if r.status != 200 or r.json().get("ket_qua") != "hop_cho":
                loi.append(f"[{ten_kho}] gửi tin vào cổng: {r.status} {r.text()}")
            trang.reload()
            trang.wait_for_selector(the_tin)
            trang.click(f"{the_tin} summary:has-text('Nhật ký nhận')")
            trang.wait_for_selector(f"{the_tin} td:has-text('Khách FB {ten_kho}')")
            trang.screenshot(path=ANH / f"{ten_kho}_132_nhat_ky.png", full_page=True)
            trang.locator(f"{the_tin} button:has-text('Xem dữ liệu')").first.click()
            trang.wait_for_selector(".hop pre.pre-noi:has-text('message_created')")
            trang.click(".hop button:has-text('Đóng')")
            # Gửi thử ở cổng tổng đài: không ghi gì
            the_goi = ".the-noi[data-loai='omicall']"
            trang.click(f"{the_goi} button:has-text('+ Thêm máy lẻ')")
            so_le = "101" if ten_kho == "may_tinh" else "102"
            trang.locator(f"{the_goi} input[aria-label='Máy lẻ']").last.fill(so_le)
            trang.locator(f"{the_goi} select[aria-label='Nhân viên']").last.select_option(index=1)
            trang.click(f"{the_goi} button:has-text('Lưu máy lẻ')")
            trang.wait_for_selector(":text('Đã lưu')")
            trang.wait_for_timeout(500)
            o_le = trang.locator(f"{the_goi} input[aria-label='Máy lẻ']")
            if o_le.count() != (1 if ten_kho == "may_tinh" else 2) or o_le.last.input_value() != so_le:
                loi.append(f"[{ten_kho}] chưa lưu được máy lẻ")
            trang.click(f"{the_goi} button:has-text('Gửi thử')")
            trang.wait_for_selector(".hop textarea[aria-label='Dữ liệu mẫu']")
            trang.click(".hop button:has-text('Chạy thử')")
            trang.wait_for_selector(".hop .kq-thu")
            trang.screenshot(path=ANH / f"{ten_kho}_133_gui_thu.png")
            trang.click(".hop button:has-text('Đóng')")
            # trang khách Hộp chờ có trao đổi "Khách nhắn tin"
            trang.click(f"{the_tin} summary:has-text('Nhật ký nhận')")
            trang.click(f"{the_tin} td a:has-text('Khách FB {ten_kho}')")
            trang.wait_for_selector(f".td:has-text('Khách hỏi giá ({ten_kho})')")
            trang.screenshot(path=ANH / f"{ten_kho}_134_khach_tu_tin_nhan.png", full_page=True)
            trang.close()
        tr.close()
    may.should_exit = True
    print("Ảnh:", ANH)
    print("\n".join(loi) if loi else "Không có lỗi JS.")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
