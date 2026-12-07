"""Test Lượt 3F (07/12/2026): tự thêm khách vào chiến dịch theo điều kiện (kiểm cấu hình, chạy thử không ghi, chạy thật, không thêm trùng,
bỏ Hộp chờ, tự chia, giữ lần chạy cuối, máy tự chạy bỏ chiến dịch tắt) + luật đổi mối quan hệ khi cơ hội thành công (mặc định tắt, không hạ cấp).

Chạy: .venv\\Scripts\\python tests\\test_tu_them_luot3f.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3f_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app import tu_them  # noqa: E402
from app.models import BoPhan, ChienDich, CoHoi, KhachHang, NhomQuyen, ThanhVien, TraoDoi, bay_gio  # noqa: E402
from datetime import timedelta  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    ids = {}
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c




def main():
    ids = chuan_bi()
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))
    cfg = sa.get("/api/cau-hinh").json()
    nhom = [x["id"] for x in cfg["nhom"]]
    gd = sorted(cfg["giai_doan"], key=lambda x: x["thu_tu"])
    kh = []
    for i in range(6):
        kh.append(sa.post("/api/khach", json={"ten": f"Khách {i}", "sdt": f"090500000{i}", "phu_trach_id": ids["nv1"] if i % 2 else ids["nv2"],
                                              "nhom_id": nhom[0] if i < 3 else nhom[1], "tinh": "Bình Dương" if i in (0, 4) else "TP.HCM"}).json())
    sa.post("/api/khach", json={"ten": "Khách nhắn Fanpage", "kenh": [{"kenh": "facebook", "ma": "fb7"}], "nhom_id": nhom[0]})
    with db.phien() as s:  # khách 5: 40 ngày chưa liên hệ
        k = s.get(KhachHang, kh[5]["id"])
        k.tao_luc = k.lien_he_cuoi = bay_gio() - timedelta(days=40)
    nv = lambda *t: [{"nguoi_dung_id": ids[x]} for x in t]  # noqa: E731
    cd = tp.post("/api/chien-dich", json={"ten": "Tự thêm", "tham_gia_kieu": "nhan_vien", "cach_chia": "luot", "nguoi": nv("nv1", "nv2")}).json()

    print("Kiểm cấu hình")
    kiem(cd["tu_them"] in ({}, None) or not cd["tu_them"].get("bat"), "chiến dịch mới: tự thêm khách TẮT")
    put = lambda c, tt: c.put(f"/api/chien-dich/{cd['id']}", json={"tu_them": tt})  # noqa: E731
    kiem(put(tp, {"bat": True}).status_code == 400, "bật mà không bật khối nào -> 400")
    kiem(put(tp, {"bat": True, "nhom": {"bat": True}}).status_code == 400, "khối Từ nhóm bật nhưng không có điều kiện -> 400 (chống thêm mọi khách)")
    kiem(put(tp, {"bat": True, "danh_sach": {"bat": True}}).status_code == 400, "khối Từ danh sách bật nhưng không có điều kiện -> 400")
    kiem(put(tp, {"danh_sach": {"bat": True, "khong_tuong_tac_ngay": 0}}).status_code == 400, "số ngày 0 -> 400")

    print("Chạy thử")
    tt = {"nhom": {"bat": True, "nhom_ids": [nhom[0]]}}
    r = tp.post("/api/tu-them/chay-thu", json={"chien_dich_id": cd["id"], "tu_them": tt})
    kiem(r.status_code == 200 and r.json()["so"] == 3, f"nhóm 1: 3 khách (Hộp chờ không tính) ({r.json().get('so')})")
    r = tp.post("/api/tu-them/chay-thu", json={"tu_them": {"nhom": {"bat": True, "nhom_ids": [nhom[0]], "tinh": ["Bình Dương"]}}})
    kiem(r.json()["so"] == 1, "trong 1 khối: khớp TẤT CẢ điều kiện (nhóm 1 + Bình Dương = 1)")
    r = tp.post("/api/tu-them/chay-thu", json={"tu_them": {"nhom": {"bat": True, "tinh": ["Bình Dương"]}, "danh_sach": {"bat": True, "khong_tuong_tac_ngay": 30}}})
    kiem(r.json()["so"] == 3, f"2 khối: khớp 1 trong 2 (Bình Dương 2 + 40 ngày chưa liên hệ 1) ({r.json()['so']})")
    kiem(r.json()["mau"] and "ten" in r.json()["mau"][0], "có danh sách khách mẫu")
    kiem(nv1.post("/api/tu-them/chay-thu", json={"tu_them": tt}).status_code == 403, "nhân viên (không thêm / sửa chiến dịch) -> 403")
    with db.phien() as s:
        kiem(s.scalar(select(CoHoi.id).where(CoHoi.chien_dich_id == cd["id"])) is None, "chạy thử không tạo cơ hội")

    print("Chạy thật")
    r = put(tp, dict(tt, bat=True))
    kiem(r.status_code == 200 and r.json()["tu_them"]["bat"], "bật tự thêm khách (nhóm 1)")
    with db.phien() as s:
        n = tu_them.chay(s, s.get(ChienDich, cd["id"]))
    with db.phien() as s:
        ds = list(s.scalars(select(CoHoi).where(CoHoi.chien_dich_id == cd["id"])))
        kiem(n == 3 and len(ds) == 3, "thêm 3 cơ hội")
        kiem(all(x.nguon == "tu_dong" and x.tao_boi_id is None and x.phu_trach_id for x in ds), "nguồn Tự động, Hệ thống tạo, chiến dịch tự chia")
        lc = s.get(ChienDich, cd["id"]).tu_them["lan_cuoi"]
        kiem(lc["so"] == 3 and lc["luc"], "ghi lần chạy cuối")
    with db.phien() as s:
        n = tu_them.chay(s, s.get(ChienDich, cd["id"]))
    kiem(n == 0, "chạy lại: không thêm trùng")
    tp.post(f"/api/co-hoi/{ds[0].id}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": cfg["ly_do_that_bai"][0]["id"]})
    with db.phien() as s:
        kiem(tu_them.chay(s, s.get(ChienDich, cd["id"])) == 0, "cơ hội đã kết thúc cũng không bị thêm lại")
    kh_moi = sa.post("/api/khach", json={"ten": "Khách mới vào nhóm", "sdt": "0905999999", "nhom_id": nhom[0]}).json()
    r = tp.post(f"/api/chien-dich/{cd['id']}/tu-them/chay")
    kiem(r.status_code == 200 and r.json()["so"] == 1, "khách mới vào nhóm -> lượt sau thêm (nút Chạy ngay)")
    kiem(nv1.post(f"/api/chien-dich/{cd['id']}/tu-them/chay").status_code in (403, 404), "nhân viên không bấm Chạy ngay được")
    r = put(tp, {"nhom": {"bat": True, "nhom_ids": [nhom[0]]}, "bat": True})
    kiem(r.json()["tu_them"].get("lan_cuoi", {}).get("so") == 1, "sửa cấu hình vẫn giữ lần chạy cuối")
    cd2 = tp.post("/api/chien-dich", json={"ten": "Tắt", "tu_them": {"bat": False, "nhom": {"bat": True, "nhom_ids": [nhom[1]]}}}).json()
    kiem(tu_them.tu_chay() == 0, "máy tự chạy: chiến dịch tắt không thêm, chiến dịch bật hết khách mới")
    with db.phien() as s:
        kiem(s.scalar(select(CoHoi.id).where(CoHoi.chien_dich_id == cd2["id"])) is None, "chiến dịch tắt: 0 cơ hội")
    sa.post("/api/khach", json={"ten": "Khách thứ hai vào nhóm", "sdt": "0905888888", "nhom_id": nhom[0]})
    kiem(tu_them.tu_chay() == 1, "máy tự chạy thêm khách mới cho chiến dịch bật")
    r = tp.post(f"/api/chien-dich/{cd['id']}/sao-chep", json={"ten": "Bản sao tự thêm"})
    tts = (r.json().get("tu_them") if r.status_code == 200 else None) or {}
    kiem(tts.get("nhom", {}).get("nhom_ids") == [nhom[0]] and tts.get("bat") is False and "lan_cuoi" not in tts,
         f"sao chép chiến dịch: chép điều kiện tự thêm, để TẮT ({r.status_code} {tts})")

    print("Luật đổi mối quan hệ khi cơ hội thành công")
    kiem(sa.get("/api/luat-mqh").json()["bat"] is False, "mặc định tắt")
    ch = [x for x in sa.get("/api/co-hoi", params={"chien_dich_id": cd["id"], "ket_qua": "mo"}).json()["co_hoi"]]
    k_truoc = sa.get(f"/api/khach/{ch[0]['khach_id']}").json()["giai_doan_id"]
    tp.post(f"/api/co-hoi/{ch[0]['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
    kiem(sa.get(f"/api/khach/{ch[0]['khach_id']}").json()["giai_doan_id"] == k_truoc, "luật tắt: không đổi mối quan hệ")
    dich = gd[-2]
    kiem(sa.put("/api/luat-mqh", json={"bat": True}).status_code == 400, "bật mà không chọn mối quan hệ -> 400")
    kiem(nv1.put("/api/luat-mqh", json={"bat": True, "giai_doan_id": dich["id"]}).status_code == 403, "nhân viên không sửa được luật")
    r = sa.put("/api/luat-mqh", json={"bat": True, "giai_doan_id": dich["id"]})
    kiem(r.status_code == 200 and r.json()["bat"] and r.json()["khong_ha"] is True, "Sales Admin bật luật (mặc định không hạ cấp)")
    tp.post(f"/api/co-hoi/{ch[1]['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
    kiem(sa.get(f"/api/khach/{ch[1]['khach_id']}").json()["giai_doan_id"] == dich["id"], f"thành công -> khách sang '{dich['ten']}'")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == ch[1]["khach_id"], TraoDoi.noi_dung.like("%luật: cơ hội thành công%"))) is not None,
             "trang khách ghi 'Đổi mối quan hệ … (luật: cơ hội thành công …)'")
        k = s.get(KhachHang, ch[2]["khach_id"])
        k.giai_doan_id = gd[-1]["id"]
    tp.post(f"/api/co-hoi/{ch[2]['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
    kiem(sa.get(f"/api/khach/{ch[2]['khach_id']}").json()["giai_doan_id"] == gd[-1]["id"], "khách đang ở mối quan hệ sau hơn -> không bị hạ")
    tp.post(f"/api/co-hoi/{ch[3]['id']}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": cfg["ly_do_that_bai"][0]["id"]})
    kiem(sa.get(f"/api/khach/{ch[3]['khach_id']}").json()["giai_doan_id"] != dich["id"], "thất bại không đổi mối quan hệ")
    kiem(kh_moi["id"] > 0, "(chuẩn bị dữ liệu)")

    print("\nXONG — tất cả qua" if not LOI else f"\nCÓ {len(LOI)} LỖI: {LOI}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
