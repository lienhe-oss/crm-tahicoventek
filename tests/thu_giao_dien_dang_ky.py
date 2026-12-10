"""Thử giao diện ĐĂNG KÝ bằng Edge thật (10/12/2026) — không phải test bắt buộc. Chạy: .venv\\Scripts\\python tests\\thu_giao_dien_dang_ky.py [thư_mục_ảnh]
Luồng: trang đăng nhập -> bấm "Đăng ký" -> điền, chọn công ty, gửi -> Quản trị thấy yêu cầu ở Cài đặt -> Người dùng -> Duyệt -> người mới đăng nhập được."""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_uidk_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'ui.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import uvicorn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

ANH = Path(sys.argv[1] if len(sys.argv) > 1 else Path(TMP, "anh"))
ANH.mkdir(parents=True, exist_ok=True)
CONG, MK = 8198, "matkhau123"


def mau():
    db.tao_bang()
    with db.phien() as s:
        ct = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        qt = mac_dinh.tao_nguoi(s, "quantri", "Quản Trị Thử", MK)
        nhom = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct.id, NhomQuyen.ten == Q.NHOM_ADMIN))
        bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ct.id, BoPhan.ten == "Team Bán lẻ"))
        s.add(ThanhVien(nguoi_dung_id=qt.id, cong_ty_id=ct.id, nhom_quyen_id=nhom.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))


def main():
    mau()
    may = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=CONG, log_level="warning"))
    threading.Thread(target=may.run, daemon=True).start()
    while not may.started:
        time.sleep(0.1)
    goc, loi = f"http://127.0.0.1:{CONG}", []
    with sync_playwright() as pw:
        tr = pw.chromium.launch(channel="msedge", headless=True)
        for ten_kho, kho in (("may_tinh", {"viewport": {"width": 1366, "height": 800}}), ("dien_thoai", {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True})):
            ten_dn = "nv.moi." + ten_kho.replace("_", "")
            trang = tr.new_page(**kho, locale="vi-VN")
            trang.on("pageerror", lambda e: loi.append(f"[{ten_kho}] lỗi JS: {e}"))
            trang.on("console", lambda m: loi.append(f"[{ten_kho}] console: {m.text}") if m.type == "error" and "status of 4" not in m.text else None)
            trang.goto(goc + "/#/dang-nhap", wait_until="networkidle")
            trang.wait_for_selector("a[href='#/dang-ky']", timeout=8000)
            trang.screenshot(path=ANH / f"{ten_kho}_1_dang_nhap_co_link.png")
            trang.click("a[href='#/dang-ky']")
            trang.wait_for_selector(".dang-ky form")
            trang.select_option(".dang-ky select >> nth=0", label="VENTEK")
            ins = trang.locator(".dang-ky form input")
            for i, v in enumerate((ten_dn, "Nguyễn Văn", "Mới", None, None, "matkhau123", "matkhau123")):
                pass
            trang.fill("input[autocomplete=username]", ten_dn)
            trang.fill("input[placeholder='vd: Nguyễn Văn']", "Nguyễn Văn")
            trang.fill("input[placeholder='vd: A']", "Mới " + ten_kho[:3])
            trang.fill("input[autocomplete=email]", "moi@vidu.vn")
            trang.locator("input[type=password]").nth(0).fill("matkhau123")
            trang.locator("input[type=password]").nth(1).fill("matkhau123")
            trang.screenshot(path=ANH / f"{ten_kho}_2_form_dang_ky.png", full_page=True)
            trang.click("button[type=submit]")
            trang.wait_for_selector("text=Đã gửi yêu cầu")
            trang.screenshot(path=ANH / f"{ten_kho}_3_da_gui.png")
            # người mới CHƯA đăng nhập được
            trang.goto(goc + "/#/dang-nhap"); trang.wait_for_selector("input[autocomplete=username]")
            trang.fill("input[autocomplete=username]", ten_dn); trang.fill("input[type=password]", "matkhau123"); trang.click("button[type=submit]")
            trang.wait_for_selector(".loi-o:not(:empty)", timeout=8000)
            print(f"[{ten_kho}] chưa duyệt, đăng nhập bị chặn:", trang.locator(".loi-o").first.inner_text())
            # Quản trị duyệt
            qt = tr.new_page(**kho, locale="vi-VN")
            qt.on("pageerror", lambda e: loi.append(f"[{ten_kho}-qt] lỗi JS: {e}"))
            qt.goto(goc + "/#/dang-nhap", wait_until="networkidle")
            qt.fill("input[autocomplete=username]", "quantri"); qt.fill("input[type=password]", MK); qt.click("button[type=submit]")
            qt.wait_for_function("() => !location.hash.includes('dang-nhap') && !document.querySelector('.dang-nhap')", timeout=15000)
            qt.goto(goc + "/#/cai-dat/nguoi_dung")
            qt.wait_for_selector("text=Yêu cầu đăng ký chờ duyệt", timeout=8000)
            qt.screenshot(path=ANH / f"{ten_kho}_4_quan_tri_thay_yeu_cau.png", full_page=True)
            qt.locator("button:has-text('Duyệt…')").first.click()
            qt.wait_for_selector(".hop select")
            sel = qt.locator(".hop select")
            def chon(o, chu):
                v = qt.locator(".hop select").nth(o).evaluate("(e, t) => { const x = [...e.options].find((q) => q.textContent.trim() === t); return x ? x.value : null; }", chu)
                assert v is not None, f"không có lựa chọn {chu}; có: " + str(qt.locator(".hop select").nth(o).evaluate("e => [...e.options].map(q => q.textContent)"))
                qt.locator(".hop select").nth(o).select_option(value=v)
            chon(0, "Team Bán lẻ"); chon(1, "Nhân viên")
            chon(2, "Chỉ xem")
            qt.screenshot(path=ANH / f"{ten_kho}_5_hop_duyet.png")
            qt.click("button:has-text('Duyệt, tạo tài khoản')")
            qt.wait_for_selector("text=Đã duyệt", timeout=8000)
            time.sleep(0.5)
            # người mới đăng nhập được
            trang.goto(goc + "/#/dang-nhap"); trang.reload(); trang.wait_for_selector("input[autocomplete=username]")
            trang.fill("input[autocomplete=username]", ten_dn); trang.fill("input[type=password]", "matkhau123"); trang.click("button[type=submit]")
            trang.wait_for_function("() => !location.hash.includes('dang-nhap') && !document.querySelector('.dang-nhap')", timeout=15000)
            trang.screenshot(path=ANH / f"{ten_kho}_6_nguoi_moi_vao_duoc.png")
            print(f"[{ten_kho}] sau khi duyệt đăng nhập OK, url:", trang.url)
            qt.close(); trang.close()
        tr.close()
    print("Lỗi JS / console:", loi if loi else "không có")
    print("Ảnh:", ANH)
    sys.exit(1 if loi else 0)


main()
