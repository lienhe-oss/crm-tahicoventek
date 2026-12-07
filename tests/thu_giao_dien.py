"""Thử giao diện thật bằng trình duyệt Edge (Playwright) — chỉ chạy trên laptop, không phải test bắt buộc.

Chạy: .venv\\Scripts\\python tests\\thu_giao_dien.py [thư_mục_ảnh]
Bắt lỗi JS trên trang + chụp ảnh các màn hình chính (máy tính + điện thoại).
"""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_ui_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'ui.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import bao_mat, db, khach, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

ANH = Path(sys.argv[1] if len(sys.argv) > 1 else Path(TMP, "anh"))
ANH.mkdir(parents=True, exist_ok=True)
CONG = 8199
DU_KIEN_400 = ("/api/luat-nhac",)  # các bước cố ý gửi dữ liệu sai để thử bị chặn
MK = "matkhau123"


def du_lieu_mau():
    db.tao_bang()
    with db.phien() as s:
        ct = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        kd = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ct.id, BoPhan.ten == "Team Bán lẻ"))
        nhom = lambda cid, ten: s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == cid, NhomQuyen.ten == ten)).id  # noqa: E731
        qt = mac_dinh.tao_nguoi(s, "quantri", "Quản Trị Thử", MK)
        nv = mac_dinh.tao_nguoi(s, "sale1", "Sale Thử Một", MK)
        for n, ten_nhom in ((qt, Q.NHOM_ADMIN), (nv, "Nhân viên kinh doanh")):
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ct.id, nhom_quyen_id=nhom(ct.id, ten_nhom), bo_phan_id=kd.id, chuc_vu="Nhân viên"))
        s.add(ThanhVien(nguoi_dung_id=qt.id, cong_ty_id=ct.id + 1, nhom_quyen_id=nhom(ct.id + 1, Q.NHOM_ADMIN)))
        s.flush()
        tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == qt.id, ThanhVien.cong_ty_id == ct.id))
        nd = bao_mat.nguoi_tu_thanh_vien(s, qt, None, tv)
        ten = ["Tiệm rửa xe Minh Phát", "Garage Thành Công", "Anh Hùng chủ xe", "Car care Sài Gòn", "Đại lý Bình Dương",
               "Chị Lan", "Shop phụ tùng 79", "Anh Khoa", "Tiệm Rửa Xe 24h", "Công ty Vận tải ABC"]
        for i, t in enumerate(ten):
            k = khach.tao_khach(s, nd, {"ten": t, "sdt": f"09{i:02d}123456", "nguon_id": (i % 5) + 1, "nhom_id": (i % 4) + 1,
                                        "phu_trach_id": nv.id if i % 2 else qt.id, "tinh": "TP.HCM",
                                        "gioi_thieu_khach_id": 1 if i in (1, 2) else None})
            if i % 3 == 0:
                s.flush()
                khach.doi_giai_doan(s, nd, k, k.giai_doan_id + (i % 4))
            khach.them_trao_doi(s, nd, k, "1. Chân dung & Rào cản: tiệm 2 cầu nâng, đang dùng hàng khác\n2. Kế hoạch nuôi dưỡng & HẸN: gửi mẫu CLEANX, gọi lại thứ 6")
        for i, kho in enumerate(("may_tinh", "dien_thoai")):  # Lượt 1D: hồ sơ trùng để thử gộp
            khach.tao_khach(s, nd, {"ten": f"Tiệm Thử Form {kho} (hồ sơ cũ)", "sdt": f"096600000{i + 1}", "email": f"cu.{kho}@vidu.vn",
                                    "dia_chi": "9 Hai Bà Trưng", "tinh": "TP. Hà Nội"})
        khach.tao_khach(s, nd, {"ten": "Khách nhắn Fanpage", "kenh": [{"kenh": "facebook", "ma": "fb_123", "ten_hien_thi": "Tuấn Nguyễn"}]})
        # Lượt 1G: 2 khách "Mới tiếp nhận" 20 ngày chưa chăm sóc (để luật thu hồi có khách)
        from datetime import timedelta
        from app.models import KhachHang, bay_gio
        s.flush()
        for ten_k in ("Đại lý Bình Dương", "Chị Lan"):
            k = s.scalar(select(KhachHang).where(KhachHang.ten == ten_k))
            k.tao_luc = k.lien_he_cuoi = bay_gio() - timedelta(days=20)


def dang_nhap(trang, goc, ten, ten_anh):
    """Đăng nhập; hỏng thì chụp ảnh + in thông báo trên trang để biết lỗi kịch bản hay lỗi CRM."""
    trang.goto(goc + "/#/dang-nhap", wait_until="networkidle")
    trang.wait_for_selector("input[autocomplete=username]")
    trang.fill("input[autocomplete=username]", ten)
    trang.fill("input[type=password]", MK)
    trang.click("button[type=submit]")
    try:
        trang.wait_for_selector("table.bang", timeout=15000)
    except Exception:
        trang.screenshot(path=ANH / f"LOI_dang_nhap_{ten_anh}.png", full_page=True)
        print("LOI DANG NHAP", ten_anh, "| url:", trang.url, "| o loi:", trang.locator(".loi-o").all_inner_texts(),
              "| o ten:", trang.input_value("input[autocomplete=username]") if trang.locator("input[autocomplete=username]").count() else "-")
        raise


def main():
    du_lieu_mau()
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
            trang.on("pageerror", lambda e: loi.append(f"[{ten_kho}] lỗi JS: {e}"))
            # 07/12/2026: lỗi 400 CỐ Ý (bước 2H gõ biến lạ -> bị chặn) không tính là lỗi; mọi lỗi khác vẫn tính.
            trang.on("console", lambda m: loi.append(f"[{ten_kho}] console: {m.text} {(m.location or {}).get('url', '')}")
                     if m.type == "error" and not ("status of 400" in m.text and (m.location or {}).get("url", "").endswith(DU_KIEN_400)) else None)
            trang.on("response", lambda r: print(f"[{ten_kho}] {r.status} {r.request.method} {r.url}") if r.status >= 400 else None)
            dang_nhap(trang, goc, "quantri", ten_kho + "_qt")
            trang.screenshot(path=ANH / f"{ten_kho}_1_danh_sach.png", full_page=True)
            trang.click("tbody tr >> nth=0")
            trang.wait_for_selector(".ct-trai")
            trang.fill(".soan textarea", "Đã gọi, khách hẹn chiều mai qua lấy mẫu")
            trang.click(".soan .nut.chinh")
            trang.wait_for_selector("text=Đã gọi, khách hẹn chiều mai")
            trang.screenshot(path=ANH / f"{ten_kho}_2_chi_tiet.png", full_page=True)
            trang.click("a[href$='/nhat-ky']")
            trang.wait_for_selector("text=Tạo khách")
            trang.goto(goc + "/#/khach")
            trang.wait_for_selector("table.bang")
            trang.click("text=+ Thêm khách hàng")
            trang.wait_for_selector(".form-3-cot")
            o_sdt = trang.locator(".cot-form").first.locator("input[inputmode=tel]")
            o_sdt.fill("0900123456")
            trang.wait_for_selector(".canh-bao", timeout=5000)
            trang.screenshot(path=ANH / f"{ten_kho}_3_form_trung_sdt.png", full_page=True)
            # Lượt 1A: tạo khách đủ 3 cột (người liên hệ, 2 nguồn) rồi xem trang chi tiết.
            so = "0977000001" if ten_kho == "may_tinh" else "0977000002"
            o_sdt.fill(so)
            trang.locator(".cot-form").first.locator("input").first.fill("Tiệm Thử Form " + ten_kho)
            trang.click("text=+ Thêm người liên hệ")
            trang.fill(".the-lh input[placeholder='Tên']", "Anh Bảy")
            trang.fill(".the-lh input[placeholder='Điện thoại']", "0977100" + so[-3:])
            trang.locator(".ds-tich input").nth(0).check()
            trang.locator(".ds-tich input").nth(2).check()
            trang.screenshot(path=ANH / f"{ten_kho}_3b_form_3_cot.png", full_page=True)
            trang.click("button:has-text('Thêm mới')")
            try:
                trang.wait_for_selector(".ct-trai", timeout=8000)
            except Exception:
                trang.screenshot(path=ANH / f"LOI_{ten_kho}_luu_form.png", full_page=True)
                print("THONG BAO:", trang.locator("#thong-bao").all_inner_texts(), trang.url)
                raise
            trang.wait_for_selector("text=Anh Bảy")
            trang.screenshot(path=ANH / f"{ten_kho}_3c_chi_tiet_moi.png", full_page=True)
            # Lượt 1C: % hồ sơ, sửa tại chỗ (nhấp đúp), @nhắc + ghim trao đổi, lọc theo người, tab Giới thiệu.
            trang.wait_for_selector(".hoan-thien .thanh-ht")
            ht_truoc = trang.locator(".hoan-thien b").inner_text()
            trang.locator(".ct-trai .dong-tt span:text-is('Email') + span.sua-duoc").dblclick()
            trang.fill(".ct-trai input.o-sua-nhanh", f"thu.{ten_kho}@vidu.vn")
            trang.press(".ct-trai input.o-sua-nhanh", "Enter")
            trang.wait_for_selector(f"text=✉ thu.{ten_kho}@vidu.vn")
            trang.locator(".ct-trai .dong-tt span:text-is('Giới tính') + span.sua-duoc").dblclick()
            trang.select_option(".ct-trai select.o-sua-nhanh", "nam")
            trang.press(".ct-trai select.o-sua-nhanh", "Enter")
            trang.wait_for_selector(".ct-trai .dong-tt span:text-is('Giới tính') + span:text-is('Nam')")
            if trang.locator(".hoan-thien b").inner_text() == ht_truoc:
                loi.append(f"[{ten_kho}] sửa tại chỗ xong mà % hồ sơ không đổi ({ht_truoc})")
            trang.fill(".soan textarea", "Nhờ chị gọi lại giúp em")
            trang.select_option(".soan select:has(option:text-is('@ Nhắc tên…'))", label="Sale Thử Một")
            trang.click(".soan .nut.chinh")
            trang.wait_for_selector(".td .nhac-ten:has-text('@Sale Thử Một')")
            trang.locator(".td", has_text="Nhờ chị gọi lại").locator("button.nut-ghim").click()
            trang.wait_for_selector(".td.ghim:has-text('Nhờ chị gọi lại')")
            trang.screenshot(path=ANH / f"{ten_kho}_6_chi_tiet_1c.png", full_page=True)
            # Lượt 1D: gộp hồ sơ trùng — so sánh từng ô.
            trang.click("button:has-text('Gộp khách trùng')")
            trang.fill(".hop input[placeholder^='Mã khách']", "096600000" + ("1" if ten_kho == "may_tinh" else "2"))
            trang.locator(".hop input[type=radio]").first.check()
            trang.click(".chan-hop button:has-text('Tiếp: so sánh')")
            trang.wait_for_selector(".bang-gop tr.khac")
            trang.screenshot(path=ANH / f"{ten_kho}_7c_gop_so_sanh.png", full_page=True)
            trang.click(".chan-hop button:has-text('Gộp')")
            trang.click(".chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector("#thong-bao div:has-text('Đã gộp')")
            trang.wait_for_selector(".ct-trai .dong-tt span:has-text('9 Hai Bà Trưng')")
            trang.select_option("select[title='Lọc theo người viết']", "0")
            try:
                trang.wait_for_function("() => document.querySelector('.td.he-thong, .trong') && !document.querySelector('.td:not(.he-thong)')", timeout=5000)
            except Exception:
                loi.append(f"[{ten_kho}] lọc Hệ thống vẫn hiện trao đổi của người")
            trang.select_option("select[title='Lọc theo người viết']", "")
            trang.wait_for_selector(".td.ghim")
            trang.goto(goc + "/#/khach/1/gioi-thieu")
            trang.wait_for_selector(".tab-ct a.dang:has-text('Giới thiệu (2)')")
            trang.wait_for_selector("td:has-text('Garage Thành Công')")
            trang.screenshot(path=ANH / f"{ten_kho}_6b_gioi_thieu.png", full_page=True)
            trang.goto(goc + "/#/hop-cho")
            trang.wait_for_selector("text=Khách nhắn Fanpage")
            trang.screenshot(path=ANH / f"{ten_kho}_4_hop_cho.png", full_page=True)
            # Lượt 1B: danh sách — nút nhanh, thời gian, bộ lọc nâng cao + lưu, chọn cột, sắp xếp, sửa nhanh trong ô.
            trang.goto(goc + "/#/khach")
            trang.wait_for_selector("table.bang")
            trang.click(".chip-gd button.nhanh:has-text('Đừng quên')")
            trang.wait_for_selector(".chip-gd button.nhanh.dang")
            trang.click(".chip-gd button.nhanh:has-text('Đừng quên')")
            trang.wait_for_selector(".chip-gd button.nhanh.dang", state="detached")
            trang.select_option("select[title='Khoảng thời gian']", "khoang")
            trang.wait_for_selector("input[title='Từ ngày']")
            trang.select_option("select[title='Khoảng thời gian']", "thang_nay")
            trang.wait_for_selector("table.bang")
            trang.click("button:has-text('Bộ lọc nâng cao')")
            trang.wait_for_selector(".hang-dk")
            trang.locator(".hang-dk input.o-gt").first.fill("Tiệm")
            trang.click("button:has-text('+ Thêm điều kiện')")
            trang.locator(".hang-dk").nth(1).locator("select").first.select_option("nguon")
            trang.locator(".hang-dk").nth(1).locator(".ds-tich input").first.check()
            trang.locator(".cach-dk input[value=hoac]").check()
            trang.screenshot(path=ANH / f"{ten_kho}_5b_loc_nang_cao.png", full_page=True)
            trang.click(".chan-hop button:has-text('Áp dụng')")
            trang.wait_for_selector(".dong-dk")
            trang.wait_for_selector("table.bang")
            trang.screenshot(path=ANH / f"{ten_kho}_5_danh_sach_loc.png", full_page=True)
            trang.click("button:has-text('Bộ lọc nâng cao')")
            trang.click(".chan-hop button:has-text('Lưu thành bộ lọc')")
            trang.fill("input[placeholder^='vd: Khách Hà Nội']", "Tiệm hoặc nguồn 1 " + ten_kho)
            trang.locator(".hop").last.locator("input[type=checkbox]").check()
            trang.locator(".hop").last.locator(".chan-hop button:has-text('Lưu')").click()
            trang.wait_for_selector(f"select[title='Bộ lọc đã lưu'] option:has-text('Tiệm hoặc nguồn 1 {ten_kho}')", state="attached")
            trang.click("button:has-text('Bỏ lọc')")
            trang.wait_for_selector(".dong-dk", state="detached")
            trang.click("button:has-text('Cột')")
            trang.wait_for_selector(".ds-cot")
            for ten_cot in ("Email", "Tỉnh/TP", "Ngày cập nhật"):
                trang.locator(".hang-cot", has_text=ten_cot).first.locator("input").check()
            trang.locator(".hang-cot", has_text="Tỉnh/TP").first.locator("button[title='Lên']").click()
            trang.screenshot(path=ANH / f"{ten_kho}_5c_chon_cot.png", full_page=True)
            trang.click(".chan-hop button:has-text('Lưu')")
            trang.wait_for_selector("th:has-text('Tỉnh/TP')")
            trang.click("th.sx:has-text('Tên KH')")
            trang.wait_for_selector("th.sx.dang:has-text('Tên KH')")
            o = trang.locator("tbody td.sua-duoc", has_text="TP.HCM").first
            o.dblclick()
            trang.wait_for_selector("input.o-sua-nhanh")
            trang.fill("input.o-sua-nhanh", "TP. Đà Nẵng")
            trang.press("input.o-sua-nhanh", "Enter")
            trang.wait_for_selector("tbody td:has-text('TP. Đà Nẵng')")
            if "#/khach/" in trang.url:
                loi.append(f"[{ten_kho}] nhấp đúp sửa nhanh lại mở trang khách")
            trang.screenshot(path=ANH / f"{ten_kho}_5d_sua_nhanh.png", full_page=True)
            trang.click("button:has-text('Cột')")
            trang.click(".chan-hop button:has-text('Về mặc định')")
            trang.wait_for_selector("th:has-text('Tỉnh/TP')", state="detached")
            # Lượt 1D: thao tác hàng loạt (chỉ định nhóm) -> kết quả -> hoàn tác; danh sách thao tác gần đây.
            trang.locator("tbody tr").nth(0).locator("input[type=checkbox]").check()
            trang.locator("tbody tr").nth(1).locator("input[type=checkbox]").check()
            trang.wait_for_selector(".thanh-hang-loat b:has-text('Đã chọn 2')")
            trang.click(".thanh-hang-loat button:has-text('Nhóm khách')")
            trang.locator(".hop select").last.select_option(index=2)
            trang.click(".chan-hop button:has-text('Tiếp tục')")
            trang.click(".chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector(".hop h2:has-text('Kết quả thao tác hàng loạt')")
            trang.screenshot(path=ANH / f"{ten_kho}_7_hang_loat.png", full_page=True)
            trang.click(".chan-hop button:has-text('Hoàn tác')")
            trang.wait_for_selector("#thong-bao div:has-text('Đã hoàn tác')")
            trang.click("text=↶ Thao tác hàng loạt gần đây")
            trang.wait_for_selector(".hop td:has-text('Đã hoàn tác')")
            trang.screenshot(path=ANH / f"{ten_kho}_7b_hang_loat_gan_day.png", full_page=True)
            trang.click(".chan-hop button:has-text('Đóng')")
            # Lượt 1E: hành trình khách hàng — thẻ MQH, bật kéo thả (kéo thật trên máy tính, ô chọn trên điện thoại), lưu, bấm thẻ.
            trang.click("a:has-text('Hành trình khách hàng')")
            trang.wait_for_selector(".ht-the.bam-duoc")
            trang.screenshot(path=ANH / f"{ten_kho}_8_hanh_trinh.png", full_page=True)
            trang.click("button:has-text('Bật chế độ kéo thả')")
            trang.wait_for_selector(".ht-bang.dang-sua")
            if ten_kho == "may_tinh":
                the = trang.locator(".ht-the", has_text="Khách hàng tiềm năng").first
                the.drag_to(trang.locator(".ht-cot").nth(2))
                trang.wait_for_selector(".ht-cot >> nth=2 >> .ht-the:has-text('Khách hàng tiềm năng')")
            else:
                trang.locator(".ht-the", has_text="Khách hàng tiềm năng").first.locator("select").select_option("1")
                trang.wait_for_selector(".ht-cot >> nth=1 >> .ht-the:has-text('Khách hàng tiềm năng')")
            trang.click("button:has-text('+ Thêm giai đoạn')")
            trang.locator(".ht-ten-cot input").last.fill("Đại lý " + ten_kho)
            trang.screenshot(path=ANH / f"{ten_kho}_8b_hanh_trinh_sua.png", full_page=True)
            trang.click("button:has-text('Lưu bố cục')")
            trang.wait_for_selector("#thong-bao div:has-text('Đã lưu bố cục')")
            trang.wait_for_selector(f".ht-ten-cot b:has-text('Đại lý {ten_kho}')")
            trang.locator(".ht-the.bam-duoc", has_text="Mới tiếp nhận").first.click()
            trang.wait_for_selector(".chip-gd button.dang:has-text('Mới tiếp nhận')")
            trang.click(".chip-gd button:has-text('Tất cả')")
            trang.wait_for_selector(".chip-gd button.dang:has-text('Tất cả')")
            # Lượt 1F: xuất Excel (đúng cột + lọc) + nhập 4 bước bằng tệp GIẢ (mỗi lượt số ĐT riêng, 1 dòng lỗi, 1 dòng trùng khách cũ).
            with trang.expect_download() as tai:
                trang.click("button:has-text('Xuất Excel')")
                trang.wait_for_selector(".hop h2:has-text('Xuất Excel')")
                trang.screenshot(path=ANH / f"{ten_kho}_11_xuat_excel.png", full_page=True)
                trang.click(".chan-hop button:has-text('Tải Excel')")
            if not tai.value.suggested_filename.endswith(".xlsx"):
                loi.append(f"[{ten_kho}] xuất Excel không ra tệp .xlsx")
            trang.click("button:has-text('Nhập Excel')")
            trang.wait_for_selector(".buoc-nhap li.dang:has-text('Chọn tệp')")
            with trang.expect_download() as tai:
                trang.click("button:has-text('Tải tệp mẫu')")
            tep = ANH / f"_khach_gia_{ten_kho}.xlsx"
            from openpyxl import load_workbook
            tai.value.save_as(tep)
            wb = load_workbook(tep)
            ws = wb.worksheets[0]
            dau = "0355" if ten_kho == "may_tinh" else "0366"
            cot = {str(o.value).replace(" *", ""): o.column for o in ws[1] if o.value}
            dong = [{"Tên KH/DN": t, "Số ĐT": f"{dau}{i:06d}", "Giới tính": "Nam" if i % 2 else "", "Nguồn": "Facebook / Fanpage",
                     "Nhóm khách hàng": "Tiệm rửa xe", "Tỉnh/TP": "TP. Hồ Chí Minh"}
                    for i, t in enumerate(["Tiệm Rửa Xe Hoà Bình", "Garage Phúc Lộc", "Anh Tâm chủ xe", "Đại lý Long An", "Chị Hạnh"])]
            dong += [{"Tên KH/DN": "Dòng lỗi: giới tính lạ", "Số ĐT": f"{dau}999999", "Giới tính": "Không rõ"},
                     {"Tên KH/DN": "Trùng khách cũ", "Số ĐT": "0900123456"}]
            for r, d in enumerate(dong, 2):
                for k, v in d.items():
                    ws.cell(row=r, column=cot[k], value=v)
            wb.save(tep)
            trang.set_input_files("input[type=file]", str(tep))
            trang.click("button:has-text('Tiếp: Xem trước')")
            trang.wait_for_selector(".cot-nhan")
            trang.screenshot(path=ANH / f"{ten_kho}_11b_nhap_xem_truoc.png", full_page=True)
            trang.click("button:has-text('Tiếp: Kiểm tra')")
            trang.wait_for_selector(".buoc-nhap li.dang:has-text('Kiểm tra')")
            trang.screenshot(path=ANH / f"{ten_kho}_11c_nhap_kiem_tra.png", full_page=True)
            trang.click("button:has-text('Nhập thật 5 dòng')")
            trang.click(".chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector(".buoc-nhap li.dang:has-text('Kết quả')")
            trang.screenshot(path=ANH / f"{ten_kho}_11d_nhap_ket_qua.png", full_page=True)
            trang.click("button:has-text('Xem danh sách khách')")
            trang.wait_for_selector("tbody tr:has-text('Garage Phúc Lộc')")
            # Lượt 1G: luật thu hồi — bật luật "Mới tiếp nhận" (nhắc 3, thu hồi 5 ngày, về Chờ chia lại), chạy thử; lượt điện thoại chạy thật.
            trang.goto(goc + "/#/cai-dat/thu_hoi")
            trang.wait_for_selector(".bang-thu-hoi")
            dong_mtn = trang.locator(".bang-thu-hoi tbody tr", has_text="Mới tiếp nhận").first
            dong_mtn.locator("input[type=checkbox]").check()
            dong_mtn.locator("input.o-ngay").nth(0).fill("3")
            dong_mtn.locator("input.o-ngay").nth(1).fill("5")
            trang.click("button:has-text('Lưu luật')")
            trang.wait_for_selector("#thong-bao div:has-text('Đã lưu luật thu hồi')")
            trang.screenshot(path=ANH / f"{ten_kho}_12_thu_hoi.png", full_page=True)
            trang.click("button:has-text('Chạy thử (xem trước)')")
            trang.wait_for_selector(".hop h2:has-text('Chạy thử')")
            if not trang.locator(".hop td:has-text('Chị Lan')").count():
                loi.append(f"[{ten_kho}] chạy thử không thấy khách quá hạn 'Chị Lan'")
            trang.screenshot(path=ANH / f"{ten_kho}_12b_thu_hoi_chay_thu.png", full_page=True)
            trang.click(".chan-hop button:has-text('Đóng')")
            if ten_kho == "dien_thoai":
                trang.click("button:has-text('Chạy ngay')")
                trang.click(".chan-hop button:has-text('Thu hồi')")
                trang.wait_for_selector("#thong-bao div:has-text('Đã thu hồi')")
                trang.wait_for_selector(".bang-nhap td:has-text('Quản Trị Thử')")
                trang.screenshot(path=ANH / f"{ten_kho}_12c_thu_hoi_da_chay.png", full_page=True)
                trang.goto(goc + "/#/khach")
                trang.wait_for_selector("table.bang")
                trang.select_option(".thanh-loc select:has(option:text-is('— Chờ chia lại —'))", "0")
                trang.wait_for_selector("tbody tr:has-text('Chị Lan')")
                trang.screenshot(path=ANH / f"{ten_kho}_12d_cho_chia_lai.png", full_page=True)
                trang.click("button:has-text('Bỏ lọc')")
            trang.goto(goc + "/#/cai-dat/giai_doan")
            trang.wait_for_selector("text=Mới tiếp nhận")
            trang.screenshot(path=ANH / f"{ten_kho}_5_cai_dat.png", full_page=True)
            # Lượt 0: phân quyền / người dùng / phòng ban / cấu hình hệ thống
            trang.goto(goc + "/#/cai-dat/phan_quyen")
            trang.wait_for_selector("table.bang-quyen")
            trang.click(".cay-nhom a:has-text('Nhân viên kinh doanh')")
            trang.wait_for_selector(".cay-nhom a.dang:has-text('Nhân viên kinh doanh')")
            trang.click("input[aria-label='Merge khách hàng — Truy cập']")  # đảo ô (lượt máy tính bật, lượt điện thoại tắt)
            trang.click("text=Lưu thay đổi")
            trang.wait_for_selector("text=/(Bật|Tắt): Merge khách hàng — Truy cập/")
            trang.screenshot(path=ANH / f"{ten_kho}_6_phan_quyen_xac_nhan.png")
            trang.click(".hop .nut.chinh")
            trang.wait_for_selector("text=Đã lưu phân quyền")
            trang.screenshot(path=ANH / f"{ten_kho}_6_phan_quyen.png", full_page=True)
            trang.goto(goc + "/#/cai-dat/nguoi_dung")
            trang.wait_for_selector("text=Sale Thử Một")
            trang.screenshot(path=ANH / f"{ten_kho}_7_nguoi_dung.png", full_page=True)
            trang.click("text=+ Thêm mới")
            trang.wait_for_selector("text=Thêm mới người dùng")
            trang.screenshot(path=ANH / f"{ten_kho}_7_form_nguoi_dung.png")
            trang.keyboard.press("Escape")
            trang.click("tbody tr:has-text('Sale Thử Một')")
            trang.click(".hop >> text=Cho nghỉ việc")
            trang.wait_for_selector("text=Người nhận khách")
            trang.screenshot(path=ANH / f"{ten_kho}_7_nghi_viec.png")
            trang.keyboard.press("Escape")
            trang.keyboard.press("Escape")
            trang.goto(goc + "/#/cai-dat/phong_ban")
            trang.wait_for_selector("text=Team Thương mại điện tử")
            trang.screenshot(path=ANH / f"{ten_kho}_8_phong_ban.png", full_page=True)
            trang.goto(goc + "/#/cai-dat/phong_ban/so-do")
            trang.wait_for_selector(".so-do")
            trang.screenshot(path=ANH / f"{ten_kho}_8_so_do.png", full_page=True)
            trang.goto(goc + "/#/cai-dat/truong_rieng")
            trang.wait_for_selector("text=Lưu trường hệ thống")
            trang.screenshot(path=ANH / f"{ten_kho}_9b_dinh_nghia_du_lieu.png", full_page=True)
            trang.goto(goc + "/#/cai-dat/he_thong")
            trang.wait_for_selector("text=Quy tắc sinh mã khách hàng")
            trang.screenshot(path=ANH / f"{ten_kho}_9_he_thong.png", full_page=True)
            # Lượt 2A: loại công việc, thêm việc từ trang khách (điền sẵn khách), xem việc, tab Công việc, danh sách việc.
            trang.goto(goc + "/#/cai-dat/loai_cong_viec")
            trang.wait_for_selector("td:has-text('Bảo hành / sửa chữa')")
            trang.screenshot(path=ANH / f"{ten_kho}_20_loai_cong_viec.png", full_page=True)
            trang.click("tbody tr:has-text('Lắp đặt')")
            trang.wait_for_selector(".hop select:has(option:text-is('Team Bán lẻ'))")
            trang.select_option(".hop select:has(option:text-is('Team Bán lẻ'))", label="Team Bán lẻ")
            trang.click(".hop .nut.chinh")
            trang.wait_for_selector("tr:has-text('Lắp đặt') td:has-text('Team Bán lẻ')")
            trang.goto(goc + "/#/khach")
            trang.wait_for_selector("tbody tr:has-text('Garage Thành Công')")
            trang.click("tbody tr:has-text('Garage Thành Công') >> text=Garage Thành Công")
            trang.wait_for_selector(".ct-trai")
            trang.click(".tab-ct a:has-text('Công việc')")
            trang.wait_for_selector("button:has-text('+ Thêm công việc')")
            trang.click("button:has-text('+ Thêm công việc')")
            trang.wait_for_selector(".form-viec")
            trang.wait_for_selector(".chip:has-text('Garage Thành Công')")
            ten_viec = "Gọi lại báo giá máy rửa xe " + ("(máy tính)" if ten_kho == "may_tinh" else "(điện thoại)")
            trang.fill(".form-viec input[maxlength='255']", ten_viec)
            trang.select_option(".form-viec select:has(option:text-is('Gửi báo giá'))", label="Gửi báo giá")
            trang.select_option(".form-viec select:has(option:text-is('Khẩn cấp'))", label="Cao")
            trang.fill(".form-viec textarea", "Khách hỏi máy rửa xe 2 cầu nâng, gửi báo giá + gọi lại tư vấn.")
            trang.click(".o-mau[title='#7c3aed']")
            trang.select_option(".form-viec select:has(option:text-is('+ Thêm người liên quan'))", label="Sale Thử Một")
            if ten_kho == "may_tinh":  # giao cho nhân viên -> nhân viên thấy ở "Của tôi"
                trang.locator(".form-viec label:has-text('Người thực hiện') select").select_option(label="Sale Thử Một")
            trang.screenshot(path=ANH / f"{ten_kho}_21_form_cong_viec.png", full_page=True)
            trang.click(".dau-form button:has-text('Thêm mới')")
            try:
                trang.wait_for_selector(".ct-viec", timeout=8000)
            except Exception:
                trang.screenshot(path=ANH / f"LOI_{ten_kho}_luu_viec.png", full_page=True)
                print("THONG BAO:", trang.locator("#thong-bao").all_inner_texts(), trang.url)
                raise
            trang.wait_for_selector(".nut-tt")
            # Lượt 2B: trao đổi (mẫu trả lời nhanh), đổi trạng thái (+ chấm sao), việc con, tệp đính kèm.
            trang.fill(".soan textarea", "Đã gửi báo giá qua Zalo, hẹn gọi lại chiều mai.")
            trang.select_option(".soan select:has(option:text-is('Mẫu trả lời nhanh…'))", label="Đang làm")
            trang.click(".soan .nut.chinh")
            trang.wait_for_selector(".td:has-text('hẹn gọi lại chiều mai')")
            trang.screenshot(path=ANH / f"{ten_kho}_22_chi_tiet_cong_viec.png", full_page=True)
            if ten_kho == "may_tinh":  # giao cho Sale -> người giao Hoàn thành phải chấm sao
                trang.click(".nut-tt button:has-text('Hoàn thành')")
                trang.wait_for_selector(".chon-sao")
                trang.click(".chon-sao button >> nth=3")
                trang.screenshot(path=ANH / f"{ten_kho}_26_hoan_thanh_cham_sao.png")
                trang.click(".chan-hop .nut.chinh")
                trang.wait_for_selector(".dau-ct-viec .nhan-gd:has-text('Đã hoàn thành')")
                trang.wait_for_selector(".sao-hien")
                trang.wait_for_selector(".td.he-thong:has-text('đánh giá 4★')")
            else:  # tự giao cho mình
                trang.click(".nut-tt button:has-text('Bắt đầu làm')")
                trang.wait_for_selector(".dau-ct-viec .nhan-gd:has-text('Đang thực hiện')")
            trang.screenshot(path=ANH / f"{ten_kho}_27_sau_doi_trang_thai.png", full_page=True)
            id_viec = trang.url.rstrip("/").split("/cong-viec/")[1].split("/")[0]
            trang.click(".tab-ct a:has-text('Việc con')")
            trang.click("button:has-text('+ Thêm việc con')")
            trang.wait_for_selector(".form-viec .chip:has-text('Gọi lại báo giá')")
            trang.fill(".form-viec input[maxlength='255']", "Chuẩn bị catalogue máy rửa xe " + ten_kho)
            trang.click(".dau-form button:has-text('Thêm mới')")
            trang.wait_for_selector(".dong-tt a:has-text('Gọi lại báo giá')")
            trang.screenshot(path=ANH / f"{ten_kho}_28_viec_con.png", full_page=True)
            trang.goto(goc + f"/#/cong-viec/{id_viec}/con")
            trang.wait_for_selector(".bang-viec td:has-text('Chuẩn bị catalogue')")
            trang.screenshot(path=ANH / f"{ten_kho}_28b_tab_viec_con.png", full_page=True)
            trang.click(".tab-ct a:has-text('Tệp')")
            trang.set_input_files(".o-tai-tep input[type=file]", files=[{"name": "bao_gia_may_rua_xe.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 thu"}])
            trang.wait_for_selector("a:has-text('bao_gia_may_rua_xe.pdf')")
            with trang.expect_download() as tai:
                trang.click("a:has-text('bao_gia_may_rua_xe.pdf')")
            if tai.value.suggested_filename != "bao_gia_may_rua_xe.pdf":
                loi.append(f"[{ten_kho}] tải tệp đính kèm sai tên: {tai.value.suggested_filename}")
            trang.screenshot(path=ANH / f"{ten_kho}_29_tep_dinh_kem.png", full_page=True)
            trang.click(".tab-ct a:has-text('Nhật ký')")
            trang.wait_for_selector("td:has-text('Tạo công việc')")
            trang.click(".tab-ct a:has-text('Khách hàng')")
            trang.click(".ct-viec a:has-text('Garage Thành Công')")
            trang.click(".tab-ct a:has-text('Công việc')")
            trang.wait_for_selector(f".bang-viec td:has-text('{ten_viec}')")
            trang.screenshot(path=ANH / f"{ten_kho}_23_tab_cong_viec_khach.png", full_page=True)
            trang.click(".tab-ct a:has-text('Trao đổi')")
            trang.wait_for_selector(".td:has-text('Tạo công việc')")
            trang.goto(goc + "/#/cong-viec")
            trang.wait_for_selector(".nhom-viec .bang-viec")
            trang.screenshot(path=ANH / f"{ten_kho}_24_danh_sach_cong_viec.png", full_page=True)
            # Lượt 2C: bộ lọc Timeline + Tổng quan
            trang.click(".thanh-loc button:has-text('Bộ lọc')")
            trang.wait_for_selector(".hop:has-text('Bộ lọc công việc')")
            trang.select_option(".hop label:has-text('Loại công việc') select", label="Gửi báo giá")
            trang.screenshot(path=ANH / f"{ten_kho}_30_bo_loc_cong_viec.png")
            trang.click(".hop .nut.chinh")
            trang.wait_for_selector(".chip:has-text('Loại: Gửi báo giá')")
            if trang.locator(".bang-viec td:has-text('Chuẩn bị catalogue')").count():
                loi.append(f"[{ten_kho}] lọc loại công việc vẫn hiện việc khác loại")
            trang.screenshot(path=ANH / f"{ten_kho}_31_timeline_da_loc.png", full_page=True)
            trang.click(".chip-ds button:has-text('Bỏ lọc')")
            trang.wait_for_selector(".bang-viec td:has-text('Chuẩn bị catalogue')")
            trang.goto(goc + "/#/cong-viec/tong-quan")
            trang.wait_for_selector(".lich-7 .ngay-lich.hom-nay")
            trang.wait_for_selector(".viec-gon")
            trang.screenshot(path=ANH / f"{ten_kho}_32_tong_quan_cong_viec.png", full_page=True)
            # Lượt 2D: lịch Tháng / Tuần / Danh sách, bấm giờ trống -> form điền sẵn giờ
            trang.goto(goc + "/#/cong-viec/lich/thang")
            trang.wait_for_selector(".lich-thang .o-thang.hom-nay .viec-lich")
            trang.screenshot(path=ANH / f"{ten_kho}_33_lich_thang.png", full_page=True)
            trang.click(".thanh-lich button:has-text('Tuần')")
            trang.wait_for_selector(".cot-gio.hom-nay .khoi-viec")
            trang.screenshot(path=ANH / f"{ten_kho}_34_lich_tuan.png", full_page=True)
            trang.click(".cot-gio.hom-nay", position={"x": 3, "y": 20 * 44 + 6})
            trang.wait_for_selector(".form-viec")
            gio_bd = trang.locator(".form-viec input[type=datetime-local]").first.input_value()
            if not gio_bd.endswith("T20:00"):
                loi.append(f"[{ten_kho}] bấm 20:00 trên lịch tuần nhưng form điền giờ {gio_bd}")
            trang.click(".dau-form button:has-text('Huỷ')")
            trang.wait_for_selector(".thanh-lich")
            trang.click(".thanh-lich button:has-text('Danh sách')")
            trang.wait_for_selector(".dong-ds-lich")
            trang.screenshot(path=ANH / f"{ten_kho}_35_lich_danh_sach.png", full_page=True)
            # Lượt 2E: thư mục -> dự án -> thêm việc trong dự án (★ quan trọng) -> Tổng quan / bộ lọc
            ten_da = "Lắp tiệm rửa xe anh Hoà " + ten_kho
            trang.goto(goc + "/#/du-an")
            trang.wait_for_selector(".thanh-loc button:has-text('+ Thư mục')")
            trang.click(".thanh-loc button:has-text('+ Thư mục')")
            trang.fill(".hop input", "Lắp đặt 2026 " + ten_kho)
            trang.click(".hop .nut.chinh")
            trang.wait_for_selector(f".chip-gd button:has-text('Lắp đặt 2026 {ten_kho}')")
            trang.click(f".chip-gd button:has-text('Lắp đặt 2026 {ten_kho}')")
            trang.wait_for_selector("button:has-text('Đổi tên')")
            trang.click(".thanh-loc button:has-text('+ Thêm dự án')")
            trang.wait_for_selector(".form-viec")
            trang.fill(".form-viec input[maxlength='255']", ten_da)
            trang.locator(".form-viec input[type=date]").nth(0).fill("2026-12-08")
            trang.locator(".form-viec input[type=date]").nth(1).fill("2026-12-20")
            trang.fill(".form-viec textarea", "2 cầu nâng + máy bọt tuyết, bàn giao trước Tết")
            trang.screenshot(path=ANH / f"{ten_kho}_36_form_du_an.png", full_page=True)
            trang.click(".dau-form button:has-text('Thêm mới')")
            trang.wait_for_selector(f".dau-da h2:has-text('{ten_da}')")
            trang.click(".tab-ct ~ div button:has-text('+ Thêm công việc')")
            trang.wait_for_selector(".form-viec")
            chon_da = trang.locator(".form-viec label:has-text('Dự án') select").evaluate("e => e.options[e.selectedIndex].text")
            if ten_da not in chon_da:
                loi.append(f"[{ten_kho}] thêm việc từ dự án nhưng ô Dự án không điền sẵn ({chon_da})")
            trang.fill(".form-viec input[maxlength='255']", "Khảo sát mặt bằng " + ten_kho)
            trang.check(".form-viec .o-check input")
            trang.click(".dau-form button:has-text('Thêm mới')")
            trang.wait_for_selector(f".dong-tt a:has-text('{ten_da}')")
            if not trang.locator(".nut-qt.dang").count():
                loi.append(f"[{ten_kho}] việc đánh dấu quan trọng nhưng không hiện ★")
            trang.screenshot(path=ANH / f"{ten_kho}_37_viec_trong_du_an.png", full_page=True)
            trang.click(f".dong-tt a:has-text('{ten_da}')")
            trang.wait_for_selector(".bang-viec td:has-text('Khảo sát mặt bằng')")
            trang.screenshot(path=ANH / f"{ten_kho}_38_chi_tiet_du_an.png", full_page=True)
            trang.click(".tab-ct a:has-text('Tệp')")
            trang.set_input_files(".o-tai-tep input[type=file]", files=[{"name": "ban_ve_mat_bang.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 thu"}])
            trang.wait_for_selector("a:has-text('ban_ve_mat_bang.pdf')")
            trang.goto(goc + "/#/du-an")
            trang.wait_for_selector(f".the-da:has-text('{ten_da}')")
            trang.screenshot(path=ANH / f"{ten_kho}_39_danh_sach_du_an.png", full_page=True)
            trang.goto(goc + "/#/cong-viec/tong-quan")
            trang.wait_for_selector(".nhom-quan-trong .viec-gon:has-text('Khảo sát mặt bằng')")
            trang.screenshot(path=ANH / f"{ten_kho}_40_tong_quan_quan_trong.png", full_page=True)
            trang.goto(goc + "/#/cong-viec")
            trang.wait_for_selector(".nhom-viec .bang-viec")
            trang.click(".thanh-loc button:has-text('Bộ lọc')")
            trang.wait_for_selector(".hop:has-text('Bộ lọc công việc')")
            trang.check(".hop .o-check input")
            trang.click(".hop .nut.chinh")
            trang.wait_for_selector(".chip:has-text('★ Quan trọng')")
            if trang.locator(".bang-viec td:has-text('Chuẩn bị catalogue')").count() or not trang.locator(".bang-viec td:has-text('Khảo sát mặt bằng')").count():
                loi.append(f"[{ten_kho}] lọc Quan trọng sai")
            trang.click(".chip-ds button:has-text('Bỏ lọc')")
            trang.wait_for_selector(".bang-viec td:has-text('Chuẩn bị catalogue')")
            # Lượt 2F: Cài đặt → Quy trình mẫu (thêm mẫu 2 bước) -> Tổng quan → Theo quy trình mẫu -> áp mẫu có sẵn
            ten_qt = "Bảo hành tại tiệm " + ten_kho
            trang.goto(goc + "/#/cai-dat/quy_trinh")
            trang.wait_for_selector("td:has-text('Bán hàng lắp đặt')")
            trang.click("button:has-text('+ Thêm quy trình mẫu')")
            trang.wait_for_selector(".ds-buoc-qt .buoc-qt")
            trang.fill("input[placeholder='Vd: Bán hàng lắp đặt']", ten_qt)
            trang.fill("input[list='ds-nhom-qt']", "Bảo hành")
            trang.fill(".ds-buoc-qt .buoc-qt:nth-child(1) input[placeholder='Tên bước']", "Tiếp nhận + hẹn lịch")
            trang.click("button:has-text('+ Thêm bước')")
            trang.fill(".ds-buoc-qt .buoc-qt:nth-child(2) input[placeholder='Tên bước']", "Kỹ thuật đến sửa")
            trang.select_option(".ds-buoc-qt .buoc-qt:nth-child(2) select >> nth=0", label="P. KỸ THUẬT")
            trang.locator(".ds-buoc-qt .buoc-qt:nth-child(2) input[type=number]").fill("2")
            trang.screenshot(path=ANH / f"{ten_kho}_41_sua_quy_trinh_mau.png", full_page=True)
            trang.click(".dau-form button:has-text('Lưu')")
            trang.wait_for_selector(f"td:has-text('{ten_qt}')")
            trang.screenshot(path=ANH / f"{ten_kho}_42_cai_dat_quy_trinh.png", full_page=True)
            trang.goto(goc + "/#/cong-viec/tong-quan")
            trang.click("button:has-text('+ Theo quy trình mẫu')")
            trang.wait_for_selector(f".the-qt:has-text('{ten_qt}')")
            trang.screenshot(path=ANH / f"{ten_kho}_43_chon_quy_trinh.png", full_page=True)
            trang.click(".the-qt:has-text('Bán hàng lắp đặt') button:has-text('Dùng mẫu này')")
            trang.wait_for_selector(".buoc-ap")
            if trang.locator(".buoc-ap").count() != 7:
                loi.append(f"[{ten_kho}] form áp mẫu không đủ 7 bước")
            trang.locator(".form-viec input[maxlength='255']").fill("Lắp tiệm anh Hoà theo quy trình " + ten_kho)
            trang.fill(".form-viec input[type=datetime-local]", "2026-12-20T08:00")  # tránh chiếm giờ trống hôm nay (bước 2D bấm 20:00)
            trang.screenshot(path=ANH / f"{ten_kho}_44_ap_quy_trinh.png", full_page=True)
            trang.click(".dau-form button:has-text('Tạo công việc')")
            trang.wait_for_selector(".bang-viec td:has-text('1. Duyệt phiếu xuất kho')")
            if not trang.locator(".dong-tt span:has-text('Bán hàng lắp đặt')").count():
                loi.append(f"[{ten_kho}] việc cha không hiện tên quy trình mẫu")
            trang.screenshot(path=ANH / f"{ten_kho}_45_viec_theo_quy_trinh.png", full_page=True)
            # Lượt 2G: chọn 2 khách -> Lịch đi tuyến T2 + T5 -> xác nhận -> trang lịch -> huỷ
            trang.goto(goc + "/#/khach")
            trang.wait_for_selector("tbody tr input[type=checkbox]")
            trang.locator("tbody tr").nth(0).locator("input[type=checkbox]").check()
            trang.locator("tbody tr").nth(1).locator("input[type=checkbox]").check()
            trang.click(".thanh-hang-loat button:has-text('Lịch đi tuyến')")
            trang.wait_for_selector(".hop h2:has-text('Thêm lịch đi tuyến')")
            trang.check(".hop label:has-text('T2') input")
            trang.check(".hop label:has-text('T5') input")
            trang.fill(".hop textarea", "Kiểm máy, nhắc thay dầu")
            trang.screenshot(path=ANH / f"{ten_kho}_46_hop_di_tuyen.png", full_page=True)
            trang.click(".chan-hop button:has-text('Tạo lịch')")
            trang.wait_for_selector(".hop p:has-text('Sẽ tạo')")
            trang.click(".hop:has-text('Sẽ tạo') .chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector(".dau-da h2:has-text('T2, T5')")
            trang.wait_for_selector(".bang-viec td:has-text('Đi tuyến:')")
            trang.screenshot(path=ANH / f"{ten_kho}_47_lich_di_tuyen.png", full_page=True)
            trang.goto(goc + "/#/cong-viec/di-tuyen")
            trang.wait_for_selector(".the-da:has-text('T2, T5')")
            trang.screenshot(path=ANH / f"{ten_kho}_48_ds_di_tuyen.png", full_page=True)
            trang.click(".the-da:has-text('T2, T5') >> nth=0")
            trang.click("button:has-text('Huỷ lịch')")
            trang.click(".chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector(".dau-da .nho:has-text('đã huỷ')")
            # Lượt 2H: Cài đặt → Luật nhắc chăm sóc: biến lạ bị chặn -> lưu (TẮT) -> chạy thử -> bật (hỏi lại) -> tắt
            ten_luat = "Khách 30 ngày chưa liên hệ " + ten_kho
            trang.goto(goc + "/#/cai-dat/luat_nhac")
            trang.click("button:has-text('+ Thêm luật')")
            trang.wait_for_selector(".form-viec")
            trang.fill("input[placeholder^='Vd: Khách tiềm năng']", ten_luat)
            trang.locator(".form-viec input[maxlength='255']").fill("Gọi {{at.e_account_name}}")
            trang.click(".dau-form button:has-text('Lưu')")
            trang.wait_for_selector("#thong-bao div:has-text('biến lạ')")
            trang.locator(".form-viec input[maxlength='255']").fill("Gọi chăm sóc ")
            trang.click(".chip-ds button:has-text('{{ten_khach}}')")
            trang.screenshot(path=ANH / f"{ten_kho}_49_form_luat_nhac.png", full_page=True)
            trang.click(".dau-form button:has-text('Lưu')")
            trang.wait_for_selector(f"td:has-text('{ten_luat}')")
            trang.click(f"tr:has-text('{ten_luat}') button:has-text('Chạy thử')")
            trang.wait_for_selector("b:has-text('Chạy thử: sẽ tạo')")
            trang.check(f"tr:has-text('{ten_luat}') input[type=checkbox]")
            trang.click(".hop:has-text('Bật luật') .chan-hop button:has-text('Đồng ý')")
            trang.wait_for_selector(f"tr:has-text('{ten_luat}') .nhan-gd:has-text('Đang bật')")
            trang.screenshot(path=ANH / f"{ten_kho}_50_luat_nhac.png", full_page=True)
            trang.uncheck(f"tr:has-text('{ten_luat}') input[type=checkbox]")
            trang.wait_for_selector(f"tr:has-text('{ten_luat}') .nhan-gd:has-text('Tắt')")
            # Lượt 3A: Cài đặt → Lý do thất bại; Marketing → Chiến dịch: form 4 bước (thông tin → cài đặt → các bước) -> Hoàn thành -> xem -> danh sách
            trang.goto(goc + "/#/cai-dat/ly_do_that_bai")
            trang.wait_for_selector("td:has-text('Chọn đơn vị khác')")
            ten_cd = "Chia lead Fanpage " + ten_kho
            trang.goto(goc + "/#/khach")
            trang.wait_for_selector("table.bang")
            trang.click(".menu a:has-text('Marketing')")
            trang.wait_for_selector(".thanh-loc button:has-text('+ Thêm chiến dịch')")
            trang.click("button:has-text('+ Thêm chiến dịch')")
            trang.wait_for_selector(".thanh-buoc button.dang:has-text('Thông tin chiến dịch')")
            trang.fill(".form-viec input[maxlength='255']", ten_cd)
            trang.fill(".form-viec textarea", "Mục tiêu: gọi lead Fanpage trong 15 phút. KPI: 30% lên đơn.")
            trang.screenshot(path=ANH / f"{ten_kho}_51_form_chien_dich_b1.png", full_page=True)
            trang.click(".chan-buoc button:has-text('Tiếp')")
            trang.wait_for_selector(".o-form:has-text('Bảng nhân viên') select")
            trang.select_option(".o-form:has-text('Bảng nhân viên') select", label="Sale Thử Một")
            trang.wait_for_selector(".bang-nguoi-cd td:has-text('Sale Thử Một')")
            trang.check(".ds-tich label:has-text('Chọn đơn vị khác') input")
            trang.check(".ds-tich label:has-text('Dừng nhu cầu') input")
            trang.screenshot(path=ANH / f"{ten_kho}_52_form_chien_dich_b2.png", full_page=True)
            trang.click(".chan-buoc button:has-text('Tiếp')")
            trang.wait_for_selector(".dong-buoc-cd")
            trang.click("button:has-text('+ Thêm bước')")
            trang.fill(".dong-buoc-cd:last-child input[placeholder='Tên bước']", "Chờ hàng")
            trang.fill(".dong-buoc-cd:last-child .o-xs", "50")
            trang.click(".dong-buoc-cd:last-child button[title='Lên']")
            trang.screenshot(path=ANH / f"{ten_kho}_53_form_chien_dich_b3.png", full_page=True)
            trang.click(".thanh-buoc button:has-text('Thông tin chiến dịch')")
            if trang.input_value(".form-viec input[maxlength='255']") != ten_cd:
                loi.append(f"[{ten_kho}] chuyển qua lại các bước form chiến dịch bị mất tên")
            trang.click(".dau-form button:has-text('Hoàn thành')")
            # Lượt 3B: Hoàn thành -> trang chiến dịch là bảng Kanban (5 bước + Thành công + Thất bại)
            trang.wait_for_selector(".kanban .cot-kb")
            cot = [t.strip() for t in trang.locator(".cot-kb header b").all_inner_texts()]
            if cot != ["Thông tin khách hàng", "Tiếp cận khách hàng", "Gặp mặt và chăm sóc", "Chờ hàng", "Chốt sales - Bán hàng", "Thành công", "Thất bại"]:
                loi.append(f"[{ten_kho}] cột Kanban sai: {cot}")
            trang.click(".tab-cd a:has-text('Thông tin')")
            trang.wait_for_selector(f".dau-form h2:has-text('{ten_cd}')")
            if [t.strip() for t in trang.locator(".ds-buoc-xem li b").all_inner_texts()] != ["Thông tin khách hàng", "Tiếp cận khách hàng", "Gặp mặt và chăm sóc", "Chờ hàng", "Chốt sales - Bán hàng"]:
                loi.append(f"[{ten_kho}] thứ tự bước chiến dịch sai: {trang.locator('.ds-buoc-xem li b').all_inner_texts()}")
            trang.screenshot(path=ANH / f"{ten_kho}_54_xem_chien_dich.png", full_page=True)
            trang.click("a:has-text('‹ Cơ hội của chiến dịch')")
            trang.wait_for_selector(".kanban")

            def them_ch(ten_khach, giao=None):
                trang.click(".thanh-loc button:has-text('+ Thêm cơ hội')")
                trang.wait_for_selector(".hop:has-text('Thêm mới cơ hội')")
                trang.fill(".hop input[type=search]", ten_khach)
                trang.click(f".hop .kq-tim a:has-text('{ten_khach}')")
                trang.wait_for_selector(f".hop .chip:has-text('{ten_khach}')")
                if giao:
                    trang.select_option(".hop .o-form:has-text('Người phụ trách cơ hội') select", label=giao)
                trang.fill(".hop .o-form:has-text('Doanh thu dự kiến') input", "15.000.000")
                return trang

            them_ch("Garage Thành Công", "Sale Thử Một")
            trang.screenshot(path=ANH / f"{ten_kho}_56_them_co_hoi.png", full_page=True)
            trang.click(".hop .chan-hop button:has-text('Thêm mới')")
            trang.wait_for_selector(".the-ch:has-text('Garage Thành Công')")
            them_ch("Anh Khoa")
            trang.click(".hop .chan-hop button:has-text('Thêm mới')")
            trang.wait_for_selector(".the-ch:has-text('Anh Khoa')")
            if ten_kho == "may_tinh":  # kéo thả: Garage -> "Tiếp cận khách hàng"; Anh Khoa -> Thất bại (hộp chọn lý do)
                trang.locator(".the-ch:has-text('Garage Thành Công')").drag_to(trang.locator(".cot-kb:has(header b:text-is('Tiếp cận khách hàng')) .ds-the"))
                trang.wait_for_selector(".cot-kb:has(header b:text-is('Tiếp cận khách hàng')) .the-ch:has-text('Garage Thành Công')")
                trang.locator(".the-ch:has-text('Anh Khoa')").drag_to(trang.locator(".cot-kb.cot-tb .ds-the"))
                trang.wait_for_selector(".hop:has-text('Cơ hội thất bại')")
                trang.click(".hop .chan-hop button:has-text('Ghi thất bại')")  # chưa chọn lý do -> báo lỗi, hộp còn
                trang.wait_for_selector(".hop:has-text('Cơ hội thất bại')")
                trang.select_option(".hop select", label="Chọn đơn vị khác")
                trang.fill(".hop textarea", "Khách lấy hàng bên quen")
                trang.screenshot(path=ANH / f"{ten_kho}_57_that_bai.png", full_page=True)
                trang.click(".hop .chan-hop button:has-text('Ghi thất bại')")
                trang.wait_for_selector(".cot-kb.cot-tb .the-ch:has-text('Anh Khoa')")
            trang.screenshot(path=ANH / f"{ten_kho}_58_kanban.png", full_page=True)
            # Trang chi tiết cơ hội: đổi bước, ghi trao đổi, Thành công
            trang.click(".the-ch:has-text('Garage Thành Công')")
            trang.wait_for_selector(".dau-form h2:has-text('Garage Thành Công')")
            if ten_kho == "dien_thoai":
                trang.select_option(".o-form:has-text('Trạng thái (bước)') select", label="Gặp mặt và chăm sóc")
                if trang.input_value(".o-form:has-text('Xác suất') input") != "60":
                    loi.append(f"[{ten_kho}] đổi bước không tự đổi xác suất")
                trang.click("button:has-text('Lưu thay đổi')")
                trang.wait_for_selector(".td-ch:has-text('Gặp mặt và chăm sóc')")
            trang.fill(".soan textarea", "Khách hẹn thứ 6 ghé xem máy")
            trang.click(".soan .nut.chinh")
            trang.wait_for_selector(".td-ch:has-text('Khách hẹn thứ 6')")
            trang.click(".dau-form button:has-text('✓ Thành công')")
            trang.wait_for_selector(".hop:has-text('Cơ hội thành công')")
            trang.click(".hop .chan-hop button:has-text('Thành công')")
            trang.wait_for_selector(".dau-form .nhan-gd:has-text('Thành công')")
            trang.screenshot(path=ANH / f"{ten_kho}_59_chi_tiet_co_hoi.png", full_page=True)
            trang.click(f"a:has-text('{ten_cd}')")
            trang.wait_for_selector(".cot-kb.cot-tc .the-ch:has-text('Garage Thành Công')")
            if "15.000.000" not in trang.inner_text(".cot-kb.cot-tc header"):
                loi.append(f"[{ten_kho}] cột Thành công không cộng tiền: {trang.inner_text('.cot-kb.cot-tc header')}")
            trang.click(".chip-gd button:has-text('Danh sách')")
            trang.wait_for_selector("table.bang td:has-text('Garage Thành Công')")
            trang.screenshot(path=ANH / f"{ten_kho}_60_ds_co_hoi.png", full_page=True)
            trang.click(".chip-gd button:has-text('Kanban')")
            trang.click("a:has-text('‹ Chiến dịch')")
            trang.wait_for_selector(f".bang-cd td:has-text('{ten_cd}')")
            trang.screenshot(path=ANH / f"{ten_kho}_55_ds_chien_dich.png", full_page=True)
            trang.goto(goc + "/#/cong-viec")
            trang.wait_for_selector(".nhom-viec .bang-viec")
            trang.click(f".bang-viec td:has-text('{ten_viec}')")
            trang.click(".ct-viec button:has-text('Sửa')")
            trang.wait_for_selector(".form-viec")
            trang.wait_for_selector(".chip:has-text('Garage Thành Công')")
            trang.screenshot(path=ANH / f"{ten_kho}_24b_sua_cong_viec.png", full_page=True)
            trang.click(".dau-form button:has-text('Huỷ')")
            trang.wait_for_selector(".ct-viec")
            trang.close()
            # Nhân viên kinh doanh: không thấy menu Cài đặt, gõ thẳng địa chỉ cũng bị đưa về danh sách khách.
            trang = tr.new_page(**kho, locale="vi-VN")
            trang.on("pageerror", lambda e: loi.append(f"[{ten_kho} sale] lỗi JS: {e}"))
            dang_nhap(trang, goc, "sale1", ten_kho + "_sale")
            if trang.locator(".menu a[href='#/cai-dat']").count():
                loi.append(f"[{ten_kho}] nhân viên vẫn thấy menu Cài đặt")
            trang.goto(goc + "/#/cai-dat/nguoi_dung")
            trang.wait_for_selector("text=Danh sách khách hàng")
            if "cai-dat" in trang.url:
                loi.append(f"[{ten_kho}] nhân viên vào được trang Cài đặt")
            if trang.locator("button:has-text('Nhập Excel'), button:has-text('Xuất Excel')").count():
                loi.append(f"[{ten_kho}] nhân viên (không có quyền Import / Download) vẫn thấy nút Nhập / Xuất Excel")
            trang.screenshot(path=ANH / f"{ten_kho}_10_nhan_vien.png", full_page=True)
            # Lượt 2A: nhân viên thấy việc được giao ở "Của tôi" (lượt máy tính giao cho sale1; lượt điện thoại sale1 chỉ là người liên quan).
            trang.goto(goc + "/#/cong-viec/cua-toi")
            trang.wait_for_selector(".chip-gd button.dang:has-text('Của tôi')")
            if ten_kho == "may_tinh" and not trang.locator(".bang-viec td:has-text('(máy tính)')").count():
                loi.append(f"[{ten_kho}] nhân viên không thấy việc được giao ở Của tôi")
            trang.screenshot(path=ANH / f"{ten_kho}_25_nhan_vien_viec_cua_toi.png", full_page=True)
            # Lượt 3A: nhân viên (trong bảng nhân viên) thấy chiến dịch, không có nút thêm / sửa
            trang.goto(goc + "/#/chien-dich")
            trang.wait_for_selector(f".bang-cd td:has-text('Chia lead Fanpage {ten_kho}')")
            if trang.locator("button:has-text('+ Thêm chiến dịch')").count():
                loi.append(f"[{ten_kho}] nhân viên thấy nút Thêm chiến dịch")
            trang.click(f".bang-cd td:has-text('Chia lead Fanpage {ten_kho}')")
            trang.wait_for_selector(".kanban")  # Lượt 3B: nhân viên vào bảng Kanban, mặc định "Tôi"
            if trang.locator(".tab-cd a:has-text('⚙ Cài đặt')").count():
                loi.append(f"[{ten_kho}] nhân viên thấy nút cài đặt chiến dịch")
            if not trang.locator(".chip-gd button.dang:has-text('Tôi')").count():
                loi.append(f"[{ten_kho}] nhân viên không mặc định xem 'Tôi'")
            if not trang.locator(".the-ch:has-text('Garage Thành Công')").count():
                loi.append(f"[{ten_kho}] nhân viên không thấy cơ hội được giao")
            trang.click(".chip-gd button:has-text('Chưa có')")
            trang.wait_for_selector(".chip-gd button.dang:has-text('Chưa có')")
            if ten_kho == "dien_thoai" and not trang.locator(".the-ch:has-text('Anh Khoa')").count():
                loi.append(f"[{ten_kho}] nhân viên không thấy cơ hội chưa có người phụ trách")
            trang.screenshot(path=ANH / f"{ten_kho}_61_nhan_vien_kanban.png", full_page=True)
            trang.click(".tab-cd a:has-text('Thông tin')")
            trang.wait_for_selector(".ds-buoc-xem")
            if trang.locator(".dau-form button:has-text('Xoá')").count():
                loi.append(f"[{ten_kho}] nhân viên thấy nút xoá chiến dịch")
            trang.goto(goc + "/#/cong-viec")
            trang.wait_for_selector(".chip-gd button.dang:has-text('Tất cả')")
            trang.wait_for_selector(".bang-viec")
            if not trang.locator(".bang-viec td:has-text('(điện thoại)')").count() and ten_kho == "dien_thoai":
                loi.append(f"[{ten_kho}] nhân viên (người liên quan) không thấy việc ở Tất cả")
            if ten_kho == "may_tinh":  # Lượt 1G: nhân viên thấy nhắc "sắp bị thu hồi" (khách Chị Lan của sale1)
                trang.goto(goc + "/#/khach")
                trang.wait_for_selector(".bao-thu-hoi")
                trang.click(".bao-thu-hoi a")
                trang.wait_for_selector(".chip-gd button.dang:has-text('Sắp thu hồi')")
                trang.wait_for_selector("tbody tr:has-text('Chị Lan')")
                trang.screenshot(path=ANH / f"{ten_kho}_12e_nhan_vien_sap_thu_hoi.png", full_page=True)
            trang.close()
        tr.close()
    may.should_exit = True
    print("Ảnh:", ANH)
    print("\n".join(loi) if loi else "Không có lỗi JS.")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
