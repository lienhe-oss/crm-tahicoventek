"""Thử giao diện Lượt 5 (báo cáo, trang chủ, thông báo) bằng Edge — 2 cỡ màn hình, bắt lỗi JS, chụp ảnh.

08/12/2026: tách riêng khỏi tests/thu_giao_dien.py (bộ cũ đã quá 10 phút) — dùng chung dữ liệu mẫu + đăng nhập của bộ cũ.
Chạy: .venv\\Scripts\\python tests\\thu_giao_dien_luot5.py [thư_mục_ảnh]
"""
import sys
import threading
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thu_giao_dien as G  # noqa: E402  (đặt CRM_DB tạm + ANH theo đối số)

import uvicorn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from app.main import app  # noqa: E402

ANH = G.ANH
CONG = 8198


def goi(trang, phuong, url, body=None):
    r = trang.request.fetch(trang.url.split("#")[0].rstrip("/") + url, method=phuong, data=body,
                            headers={"X-CRM": "1", "Content-Type": "application/json"} if body is not None else {"X-CRM": "1"})
    if r.status >= 400:
        raise RuntimeError(f"{phuong} {url} -> {r.status} {r.text()}")
    return r.json()


def du_lieu_ban(trang):
    """Đơn hàng + phiếu thu + cuộc gọi + mục tiêu (qua API, đăng nhập quản trị)."""
    ch = goi(trang, "GET", "/api/cau-hinh")
    nguoi = {u["ho_ten"]: u["id"] for u in ch["nguoi_dung"]}
    qt, sale = nguoi["Quản Trị Thử"], nguoi["Sale Thử Một"]
    ds = goi(trang, "GET", "/api/khach?so_dong=50")
    ds = ds.get("khach") or ds.get("ds") or ds.get("dong") or []
    hom_nay = date.today().isoformat()
    # 5D: sản phẩm có nhóm + 1 chiến dịch có cơ hội, đơn đầu gắn chiến dịch
    nsp = ch["nhom_san_pham"]
    sp1 = goi(trang, "POST", "/api/san-pham", {"ma": "L5-20L", "ten": "Dung dịch rửa xe 20L", "gia_le": 450000, "nhom_id": nsp[0]["id"]})
    sp2 = goi(trang, "POST", "/api/san-pham", {"ma": "L5-MAY", "ten": "Máy rửa xe áp lực", "gia_le": 3500000, "nhom_id": nsp[1]["id"]})
    cd = goi(trang, "POST", "/api/chien-dich", {"ten": "Chăm khách mua máy", "tham_gia_kieu": "nhan_vien",
                                                "nguoi": [{"nguoi_dung_id": qt}, {"nguoi_dung_id": sale}]})
    for i, k in enumerate(ds[:5]):
        c = goi(trang, "POST", "/api/co-hoi", {"chien_dich_id": cd["id"], "khach_id": k["id"], "phu_trach_id": sale if i % 2 else qt, "doanh_thu": 3000000})
        if i == 0:
            goi(trang, "POST", f"/api/co-hoi/{c['id']}/ket-qua", {"ket_qua": "thanh_cong", "so_tien": 4000000})
    for i, k in enumerate(ds[:6]):
        nth = sale if i % 2 else qt
        d = goi(trang, "POST", "/api/don-hang", {"khach_id": k["id"], "nguon_don_id": ch["nguon_don"][i % 3]["id"],
                                                  "hinh_thuc_tt_id": ch["hinh_thuc_tt"][1]["id"], "nguoi_thuc_hien_id": nth, "ngay_dat": hom_nay,
                                                  "chien_dich_id": cd["id"] if i < 2 else None,
                                                  "dong": [{"san_pham_id": sp1["id"], "ten": "Dung dịch rửa xe 20L", "so_luong": 2 + i, "don_gia": 450000},
                                                           {"san_pham_id": sp2["id"], "ten": "Máy rửa xe áp lực", "so_luong": 1, "don_gia": 3500000 + i * 500000}]})
        if d["trang_thai"] == "cho_duyet":
            d = goi(trang, "POST", f"/api/don-hang/{d['id']}/duyet")
        if i % 3 != 2:
            goi(trang, "POST", f"/api/don-hang/{d['id']}/thu", {"so_tien": d["tong_cong"] // (1 if i % 3 == 0 else 2)})
    for i, k in enumerate(ds[:8]):
        if i % 4 != 3:
            goi(trang, "POST", f"/api/khach/{k['id']}/trao-doi", {"noi_dung": "Gọi tư vấn máy rửa xe", "loai": "cuoc_goi",
                                                                 "ket_qua_goi": "duoc" if i % 2 == 0 else "nho"})
    for k in ds[:3]:
        goi(trang, "POST", "/api/cong-viec", {"ten": f"Hẹn qua {k['ten']}", "khach": [k["id"]]})
    # 5C: việc của Sale Thử Một hạn trong kỳ (1 việc xong) -> báo cáo công việc có số
    het = date.today().isoformat() + "T23:00"
    for i, k in enumerate(ds[:3]):
        cv = goi(trang, "POST", "/api/cong-viec", {"ten": f"Gọi chăm sóc {k['ten']}", "khach": [k["id"]], "nguoi_lam_id": sale, "bat_dau": date.today().isoformat() + "T08:00", "ket_thuc": het})
        if i == 0:
            goi(trang, "POST", f"/api/cong-viec/{cv['id']}/trang-thai", {"trang_thai": "xong", "sao": 5})
    thang = [0] * 12
    thang[date.today().month - 1] = 15000000
    goi(trang, "PUT", "/api/muc-tieu", {"nam": date.today().year, "dong": [{"nguoi_id": qt, "thang": thang},
                                                                          {"nguoi_id": sale, "thang": [8000000] * 12}]})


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
            G.dang_nhap(trang, goc, "quantri", ten_kho)
            if ten_kho == "may_tinh":
                du_lieu_ban(trang)

            # 5A: cuộc gọi có kết quả (trang khách)
            trang.click("tbody tr:has-text('Garage Thành Công')")
            trang.wait_for_selector("select[aria-label='Loại trao đổi']")
            if trang.locator("select[aria-label='Kết quả cuộc gọi']").is_visible():
                loi.append(f"[{ten_kho}] ô kết quả gọi hiện cả khi chọn Ghi chú")
            trang.select_option("select[aria-label='Loại trao đổi']", "cuoc_goi")
            trang.select_option("select[aria-label='Kết quả cuộc gọi']", "nho")
            trang.fill(".soan textarea", f"Gọi lại chưa nghe máy ({ten_kho})")
            trang.click(".soan button:has-text('Gửi')")
            trang.wait_for_selector(f".td:has-text('Gọi lại chưa nghe máy ({ten_kho})') :text('(không nghe máy)')")
            trang.screenshot(path=ANH / f"{ten_kho}_100_cuoc_goi_ket_qua.png", full_page=True)

            # 5B: menu Báo cáo -> tab đầu = Khách hàng (Tổng quan)
            trang.click(".menu a:has-text('Báo cáo')")
            trang.wait_for_selector(".kieu-bc button.dang:has-text('Tổng quan khách hàng')")
            if "sap-co" in trang.url:
                loi.append(f"[{ten_kho}] menu Báo cáo vẫn là 'Sắp có'")
            trang.wait_for_selector("svg.bd")
            trang.screenshot(path=ANH / f"{ten_kho}_107_kh_tong_quan.png", full_page=True)
            trang.locator("table.bang-bc tbody a").first.click()
            trang.wait_for_selector(".hop table.bang tbody tr")
            trang.click(".hop button:has-text('Đóng')")
            trang.click(".kieu-bc button:has-text('Tỷ lệ chuyển đổi')")
            trang.wait_for_selector(".pheu-5 .buoc-pheu")
            if trang.locator(".buoc-pheu").count() != 5:
                loi.append(f"[{ten_kho}] phễu không đủ 5 bước")
            trang.screenshot(path=ANH / f"{ten_kho}_108_kh_chuyen_doi.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Chân dung khách hàng')")
            trang.wait_for_selector("h3:has-text('Phân bổ theo độ tuổi')")
            trang.screenshot(path=ANH / f"{ten_kho}_109_kh_chan_dung.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Chu kỳ khách hàng')")
            trang.wait_for_selector("text=Chọn mối quan hệ đích rồi bấm Xem.")
            trang.select_option("select[aria-label='Cho đến khi đổi sang']", index=2)
            trang.fill("input[aria-label='Giám sát số ngày']", "14")
            trang.click(".giai-thich-bc button:has-text('Xem')")
            trang.wait_for_selector("table.bang-chu-ky td.o-nhiet")
            if "Trung bình" not in trang.inner_text(".cau-tom-bc"):
                loi.append(f"[{ten_kho}] chu kỳ: chưa có câu trung bình — {trang.inner_text('.cau-tom-bc')}")
            trang.screenshot(path=ANH / f"{ten_kho}_110_kh_chu_ky.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Thời gian mua hàng')")
            trang.wait_for_selector("table.bang-bc tfoot :text('Tổng cộng')")
            trang.screenshot(path=ANH / f"{ten_kho}_111_kh_mua_hang.png", full_page=True)
            trang.select_option("select[aria-label='Trạng thái mua']", "chua_mua")
            trang.wait_for_selector("p.nho:has-text('Khách tạo')")
            trang.select_option("select[aria-label='Trạng thái mua']", "")
            trang.wait_for_selector("p.nho:has-text('Đơn đặt')")
            # 5A: Telesales
            trang.click(".tab-dau a:has-text('Telesales')")
            trang.wait_for_selector("table.bang-bc th:has-text('Gọi điện')")
            tong = trang.locator("table.bang-bc tfoot td").nth(1).inner_text()
            if not tong.strip().startswith("1"):
                loi.append(f"[{ten_kho}] dòng Tổng khách lạ: {tong!r}")
            trang.screenshot(path=ANH / f"{ten_kho}_101_telesales.png", full_page=True)
            trang.locator("table.bang-bc tfoot td").nth(2).locator("a").click()  # Đã gọi (tổng)
            trang.wait_for_selector(".hop h2:has-text('Đã gọi')")
            if not trang.locator(".hop table.bang tbody tr").count():
                loi.append(f"[{ten_kho}] danh sách Đã gọi trống")
            trang.screenshot(path=ANH / f"{ten_kho}_102_telesales_ds_khach.png", full_page=True)
            trang.click(".hop button:has-text('Đóng')")
            trang.select_option("select[aria-label='Báo cáo theo']", "phong_ban")
            trang.wait_for_selector("table.bang-bc th:has-text('Phòng ban')")
            trang.select_option("select[aria-label='Thời gian tạo KH']", "khoang")
            trang.wait_for_selector("input[aria-label='Thời gian tạo KH từ ngày']")
            trang.fill("input[aria-label='Thời gian tạo KH từ ngày']", "2020-01-01")
            trang.wait_for_load_state("networkidle")
            trang.screenshot(path=ANH / f"{ten_kho}_103_telesales_phong_ban.png", full_page=True)
            trang.select_option("select[aria-label='Thời gian tạo KH']", "thang_nay")
            trang.select_option("select[aria-label='Báo cáo theo']", "")
            trang.wait_for_load_state("networkidle")

            # 5A: Mục tiêu doanh số
            trang.click(".tab-dau a:has-text('Mục tiêu doanh số')")
            trang.wait_for_selector("table.bang-muc-tieu")
            thang = date.today().month
            o = trang.locator(f"input[aria-label='Mục tiêu Sale Thử Một tháng {thang}']")
            o.fill("")
            so_mt = "12000000" if ten_kho == "may_tinh" else "13500000"
            o.type(so_mt)
            if o.input_value() != f"{int(so_mt):,}".replace(",", "."):
                loi.append(f"[{ten_kho}] ô mục tiêu không tự thêm dấu chấm: {o.input_value()!r}")
            trang.click("button:has-text('Lưu mục tiêu')")
            trang.wait_for_selector("#thong-bao :text('Đã lưu 1 ô')")
            trang.wait_for_load_state("networkidle")
            if trang.locator(f"input[aria-label='Mục tiêu Sale Thử Một tháng {thang}']").input_value() != f"{int(so_mt):,}".replace(",", "."):
                loi.append(f"[{ten_kho}] mục tiêu lưu xong vẽ lại không đúng số")
            if ten_kho == "may_tinh":  # rê chuột lên biểu đồ cột -> hộp số
                trang.locator("svg.bd rect[fill=transparent]").nth((thang - 1) * 2).hover()
                if not trang.locator(".goi-y-bd").is_visible():
                    loi.append(f"[{ten_kho}] rê chuột biểu đồ không hiện hộp số")
            trang.screenshot(path=ANH / f"{ten_kho}_104_muc_tieu.png", full_page=True)

            # 5C: Phòng ban
            trang.click(".tab-dau a:has-text('Phòng ban')")
            trang.wait_for_selector(".kieu-bc button.dang:has-text('Tổng quan phòng ban')")
            trang.wait_for_selector(".bon-so-bc :text('Mục tiêu')")
            if "Đạt" not in trang.inner_text(".bon-so-bc"):
                loi.append(f"[{ten_kho}] phòng ban: chưa hiện % đạt mục tiêu")
            trang.screenshot(path=ANH / f"{ten_kho}_112_phong_ban.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Thống kê tổng hợp')")
            trang.wait_for_selector("table.bang-bc th:has-text('Tìm mới')")
            trang.screenshot(path=ANH / f"{ten_kho}_113_tong_hop.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Khách hàng tạo mới')")
            trang.wait_for_selector("h3:has-text('Khách tạo mới theo nguồn')")
            # bấm tên người ở Tổng quan -> sang báo cáo Nhân viên của người đó
            trang.click(".kieu-bc button:has-text('Tổng quan phòng ban')")
            trang.click("table.bang-bc tbody a:has-text('Sale Thử Một')")
            trang.wait_for_selector(".kieu-bc button.dang:has-text('Tổng quan nhân viên')")
            trang.wait_for_selector("h3:has-text('Mục tiêu và doanh thu từng tháng')")
            if "Sale Thử Một" not in trang.inner_text("select[aria-label='Nhân viên'] option:checked"):
                loi.append(f"[{ten_kho}] bấm tên ở phòng ban không mở đúng nhân viên")
            trang.screenshot(path=ANH / f"{ten_kho}_114_nhan_vien.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Báo cáo công việc')")
            trang.wait_for_selector("h3:has-text('Phát sinh trong kỳ')")
            trang.screenshot(path=ANH / f"{ten_kho}_115_nhan_vien_cong_viec.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Tổng quan nhân viên')")
            trang.wait_for_load_state("networkidle")

            # 5D: Công việc
            trang.click(".tab-dau a:has-text('Công việc')")
            trang.wait_for_selector(".kieu-bc button.dang:has-text('Tổng quan công việc')")
            trang.wait_for_selector("h3:has-text('Việc theo trạng thái')")
            trang.screenshot(path=ANH / f"{ten_kho}_116_cong_viec.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Theo trạng thái')")
            trang.wait_for_selector("table.bang-bc th:has-text('Hoàn thành chậm')")
            trang.screenshot(path=ANH / f"{ten_kho}_117_cong_viec_trang_thai.png", full_page=True)
            trang.click(".kieu-bc button:has-text('Theo khối lượng')")
            trang.wait_for_selector("select[aria-label='Năm']")
            trang.wait_for_selector("table.bang-bc th:has-text('Cả năm')")
            trang.click(".kieu-bc button:has-text('Tổng quan công việc')")
            trang.wait_for_load_state("networkidle")
            # 5D: Sản phẩm
            trang.click(".tab-dau a:has-text('Sản phẩm')")
            trang.wait_for_selector("h3:has-text('Top 5 bán chạy')")
            if not trang.locator("table.bang-bc tbody a:has-text('Máy rửa xe áp lực')").count():
                loi.append(f"[{ten_kho}] báo cáo sản phẩm thiếu dòng Máy rửa xe áp lực")
            trang.screenshot(path=ANH / f"{ten_kho}_118_san_pham.png", full_page=True)
            # 5D: Chiến dịch
            trang.click(".tab-dau a:has-text('Chiến dịch')")
            trang.wait_for_selector("h3:has-text('Cơ hội đang mở theo bước')")
            if "Chăm khách mua máy" not in trang.inner_text("select[aria-label='Chiến dịch'] option:checked"):
                loi.append(f"[{ten_kho}] chiến dịch mặc định không phải chiến dịch mới nhất")
            trang.screenshot(path=ANH / f"{ten_kho}_119_chien_dich.png", full_page=True)
            # 5E: Bán hàng -> tab đầu Người bán hàng xuất sắc
            trang.click(".menu a:has-text('Bán hàng')")
            trang.wait_for_selector(".tab-dau a.dang:has-text('Người bán hàng xuất sắc')")
            trang.wait_for_selector(".top-3 .o-top")
            if trang.locator(".top-3 .o-top").count() != 2:
                loi.append(f"[{ten_kho}] top bán hàng không đủ 2 người")
            if not trang.locator("tr.dong-toi").count():
                loi.append(f"[{ten_kho}] bảng xếp hạng không tô dòng của tôi")
            trang.screenshot(path=ANH / f"{ten_kho}_120_xep_hang.png", full_page=True)
            trang.click(".tab-dau a:has-text('Đơn hàng')")
            trang.wait_for_selector("table.bang")
            trang.close()

            # Nhân viên: chỉ thấy số của mình, không sửa mục tiêu, không có nút tải
            trang = tr.new_page(**kho, locale="vi-VN")
            trang.on("pageerror", lambda e: (print(f"[{ten_kho} sale] lỗi JS: {e}"), loi.append(f"[{ten_kho} sale] lỗi JS: {e}")))
            G.dang_nhap(trang, goc, "sale1", ten_kho + "_sale")
            # 5E: Trang chủ của nhân viên
            trang.click(".menu a:has-text('Trang chủ')")
            trang.wait_for_selector("h2:has-text('Sale Thử Một')")
            trang.wait_for_selector("h3:has-text('Việc hôm nay và quá hạn')")
            if trang.locator("h3:has-text('Việc hôm nay và quá hạn') + ul li").count() != 2:
                loi.append(f"[{ten_kho}] trang chủ: không đúng 2 việc hôm nay của Sale")
            if "% mục tiêu" not in trang.inner_text(".ba-moc"):
                loi.append(f"[{ten_kho}] trang chủ: chưa hiện % mục tiêu")
            trang.screenshot(path=ANH / f"{ten_kho}_121_trang_chu.png", full_page=True)
            # 5F: chuông thông báo
            so = trang.inner_text(".nut-chuong .so-chuong")
            if not so.strip() or so.strip() == "0":
                loi.append(f"[{ten_kho}] chuông không có số chưa đọc")
            trang.click(".nut-chuong")
            trang.wait_for_selector(".bang-tb .dong-tb")
            if not trang.locator(".bang-tb .dong-tb:has-text('việc mới được giao')").count():
                loi.append(f"[{ten_kho}] chưa gom 3 việc thành 1 dòng 'N việc mới được giao'")
            trang.screenshot(path=ANH / f"{ten_kho}_122_chuong.png")
            trang.click(".tab-tb button:has-text('Bán hàng')")
            trang.wait_for_selector(".bang-tb .tab-tb button.dang:has-text('Bán hàng')")
            trang.click(".bang-tb a.xem-het-tb")
            trang.wait_for_selector("h3:has-text('Cài đặt thông báo của tôi')")
            trang.locator("input[data-ma='viec_sap_han']").uncheck()
            trang.click("button:has-text('Lưu cài đặt')")
            trang.wait_for_selector("#thong-bao :text('Đã lưu cài đặt thông báo')")
            trang.screenshot(path=ANH / f"{ten_kho}_123_ds_thong_bao.png", full_page=True)
            trang.locator(".ds-tb .dong-tb a").first.click()
            trang.wait_for_url(lambda u: "#/thong-bao" not in u)
            trang.goto(goc + "/#/bao-cao")
            trang.wait_for_selector(".tab-dau a:has-text('Telesales')")
            # 5C: báo cáo Nhân viên của sale chỉ có chính mình
            trang.click(".tab-dau a:has-text('Nhân viên')")
            trang.wait_for_selector("select[aria-label='Nhân viên']")
            if trang.locator("select[aria-label='Nhân viên'] option").count() != 1:
                loi.append(f"[{ten_kho}] nhân viên chọn được người khác ở báo cáo Nhân viên")
            trang.click(".tab-dau a:has-text('Telesales')")
            trang.wait_for_selector("table.bang-bc th:has-text('Gọi điện')")
            if not trang.locator(".tab-dau a.dang:has-text('Phòng ban'), .tab-dau a.dang:has-text('Telesales')").count():
                pass
            if trang.locator(".tab-dau a:has-text('Khách hàng')").count():
                loi.append(f"[{ten_kho}] nhân viên thấy báo cáo Khách hàng (không có quyền)")
            ten_dong = trang.locator("table.bang-bc tbody tr td:first-child").all_inner_texts()
            if ten_dong != ["Sale Thử Một"]:
                loi.append(f"[{ten_kho}] nhân viên thấy dòng của người khác: {ten_dong}")
            if trang.locator("a:has-text('Tải Excel')").count():
                loi.append(f"[{ten_kho}] nhân viên thấy nút Tải Excel")
            trang.screenshot(path=ANH / f"{ten_kho}_105_nhan_vien_telesales.png", full_page=True)
            trang.click(".tab-dau a:has-text('Mục tiêu doanh số')")
            trang.wait_for_selector("table.bang-muc-tieu")
            if trang.locator("table.bang-muc-tieu input").count() or trang.locator("button:has-text('Lưu mục tiêu')").count():
                loi.append(f"[{ten_kho}] nhân viên sửa được mục tiêu")
            trang.screenshot(path=ANH / f"{ten_kho}_106_nhan_vien_muc_tieu.png", full_page=True)
            trang.close()
        tr.close()
    may.should_exit = True
    print("Ảnh:", ANH)
    print("\n".join(loi) if loi else "Không có lỗi JS.")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
