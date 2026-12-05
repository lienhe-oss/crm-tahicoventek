"""Test Lượt 1C (05/12/2026): trang chi tiết khách — % hồ sơ đã điền, sửa tại chỗ, Liên hệ lần cuối khi đổi mối quan hệ,
trao đổi: ghim (tối đa 5, quyền, nhật ký) / lọc theo người + loại / @nhắc tên; tab Giới thiệu (không lộ khách ngoài quyền).

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1c.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1c_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        ids = {}
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        # Người ở công ty khác: không được @nhắc.
        mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        ids["ngoai"] = mac_dinh.tao_nguoi(s, "ngoai", "NGOAI", MK).id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    qt, nv1, nv2 = vao("qt"), vao("nv1"), vao("nv2")

    print("% hồ sơ đã điền")
    a = nv1.post("/api/khach", json={"ten": "Tiệm Hoa Mai", "sdt": "0913000001"}).json()
    ct = nv1.get(f"/api/khach/{a['id']}").json()
    ht = ct.get("hoan_thien") or {}
    kiem(0 < ht.get("phan_tram", 0) < 50 and "Email" in ht.get("thieu", []), f"khách mới ít ô -> % thấp, thiếu Email ({ht.get('phan_tram')}%)")
    kiem("Mối quan hệ" not in ht.get("thieu", []) and "Sales owner" not in ht.get("thieu", []), "không tính Mối quan hệ / người phụ trách")
    truoc = ht.get("phan_tram", 0)
    r = nv1.put(f"/api/khach/{a['id']}", json={"email": "hoamai@vidu.vn", "dia_chi": "12 Lê Lợi", "tinh": "Hà Nội", "gioi_tinh": "nu"})
    kiem(r.status_code == 200 and r.json()["hoan_thien"]["phan_tram"] > truoc, "điền thêm ô -> % tăng")
    kiem("Email" not in r.json()["hoan_thien"]["thieu"], "đã điền Email -> hết thiếu Email")
    # Quản trị ẩn ô -> không tính vào %.
    qt.put("/api/cau-hinh-truong", json={"sdt_phu": {"an": True}, "ma_so_thue": {"an": True}})
    ht2 = nv1.get(f"/api/khach/{a['id']}").json()["hoan_thien"]
    kiem(ht2["tong"] == r.json()["hoan_thien"]["tong"] - 2 and "Mã số thuế" not in ht2["thieu"], "ô bị ẩn không tính vào %")
    qt.post("/api/cai-dat/truong_rieng", json={"ten": "Số thợ", "kieu": "so"})
    qt.post("/api/cai-dat/truong_rieng", json={"ten": "Ghi chú nhãn", "kieu": "nhan", "lua_chon": ["Chỉ hiện chữ"]})
    ht3 = nv1.get(f"/api/khach/{a['id']}").json()["hoan_thien"]
    kiem(ht3["tong"] == ht2["tong"] + 1 and "Số thợ" in ht3["thieu"], "trường riêng tính vào %, dạng Nhãn không tính")

    print("Sửa tại chỗ (giới tính, sinh nhật) + nhật ký")
    r = nv1.put(f"/api/khach/{a['id']}", json={"ngay_sinh": "1990-07-15"})
    kiem(r.status_code == 200 and r.json()["ngay_sinh"] == "1990-07-15", "sửa sinh nhật tại chỗ")
    r = nv1.put(f"/api/khach/{a['id']}", json={"ngay_sinh": ""})
    kiem(r.status_code == 200 and not r.json()["ngay_sinh"], "xoá sinh nhật (để trống)")
    kiem(nv1.put(f"/api/khach/{a['id']}", json={"gioi_tinh": "x"}).status_code == 400, "giới tính lạ -> 400")
    nk = nv1.get(f"/api/khach/{a['id']}/nhat-ky").json()
    kiem(any(n["hanh_dong"] == "sua" and "ngay_sinh" in (n["sau"] or {}) for n in nk), "sửa tại chỗ có nhật ký")

    print("Liên hệ lần cuối khi đổi mối quan hệ")
    kiem(not nv1.get(f"/api/khach/{a['id']}").json()["lien_he_cuoi"], "khách mới chưa có liên hệ lần cuối")
    gd = [g for g in qt.get("/api/cau-hinh").json()["giai_doan"] if not g["can_ly_do"] and g["id"] != ct["giai_doan_id"]][0]
    r = nv1.post(f"/api/khach/{a['id']}/giai-doan", json={"giai_doan_id": gd["id"]})
    kiem(r.status_code == 200 and r.json()["lien_he_cuoi"], "đổi mối quan hệ -> có liên hệ lần cuối")
    so = r.json()["so_tuong_tac"]

    print("Trao đổi: @nhắc tên")
    r = nv1.post(f"/api/khach/{a['id']}/trao-doi", json={"noi_dung": "@NV2 gọi lại giúp em", "nhac": [ids["nv2"], ids["nv2"]]})
    kiem(r.status_code == 200, "ghi trao đổi có @nhắc")
    t1 = r.json()["id"]
    kiem(nv1.post(f"/api/khach/{a['id']}/trao-doi", json={"noi_dung": "x", "nhac": [ids["ngoai"]]}).status_code == 400,
         "không @nhắc được người công ty khác")
    kiem(nv1.post(f"/api/khach/{a['id']}/trao-doi", json={"noi_dung": "x", "nhac": ["abc"]}).status_code == 400, "@nhắc sai kiểu -> 400")
    td = nv1.get(f"/api/khach/{a['id']}/trao-doi").json()
    x = next(t for t in td if t["id"] == t1)
    kiem(x["nhac"] == [{"id": ids["nv2"], "ten": "NV2"}], "lưu người được nhắc (bỏ trùng)")
    kiem(nv1.get(f"/api/khach/{a['id']}").json()["so_tuong_tac"] == so + 1, "trao đổi -> tổng tương tác +1")

    print("Trao đổi: lọc theo người / loại")
    qt.post(f"/api/khach/{a['id']}/trao-doi", json={"noi_dung": "QT ghi", "loai": "cuoc_goi"})
    tat_ca = nv1.get(f"/api/khach/{a['id']}/trao-doi").json()
    cua_qt = nv1.get(f"/api/khach/{a['id']}/trao-doi", params={"nguoi_dung_id": ids["qt"]}).json()
    kiem([t["noi_dung"] for t in cua_qt] == ["QT ghi"], "lọc theo người viết")
    he_thong = nv1.get(f"/api/khach/{a['id']}/trao-doi", params={"loai": "he_thong"}).json()
    kiem(he_thong and all(t["loai"] == "he_thong" for t in he_thong), "lọc loại Hệ thống (đổi mối quan hệ)")
    goi = nv1.get(f"/api/khach/{a['id']}/trao-doi", params={"loai": "cuoc_goi"}).json()
    kiem(len(goi) == 1, "lọc loại Cuộc gọi")
    kiem(nv1.get(f"/api/khach/{a['id']}/trao-doi", params={"loai": "bay"}).status_code == 400, "loại lạ -> 400")
    kiem(tat_ca[0]["noi_dung"] == "QT ghi", "chưa ghim: mới nhất lên đầu")

    print("Trao đổi: ghim")
    r = nv1.post(f"/api/khach/{a['id']}/trao-doi/{t1}/ghim", json={"ghim": True})
    kiem(r.status_code == 200 and r.json()["ghim"], "ghim trao đổi")
    td = nv1.get(f"/api/khach/{a['id']}/trao-doi").json()
    kiem(td[0]["id"] == t1 and td[0]["ghim"] and td[0]["ghim_boi"] == "NV1", "đã ghim lên đầu, ghi người ghim")
    kiem(nv2.post(f"/api/khach/{a['id']}/trao-doi/{t1}/ghim", json={"ghim": False}).status_code in (403, 404),
         "người không sửa được khách không ghim / bỏ ghim được")
    b = nv2.post("/api/khach", json={"ten": "Khách NV2", "sdt": "0913000002"}).json()
    tb = nv2.post(f"/api/khach/{b['id']}/trao-doi", json={"noi_dung": "của B"}).json()["id"]
    kiem(qt.post(f"/api/khach/{a['id']}/trao-doi/{tb}/ghim", json={"ghim": True}).status_code == 404, "không ghim trao đổi của khách khác qua đường khách này")
    tids = [nv1.post(f"/api/khach/{a['id']}/trao-doi", json={"noi_dung": f"ghi {i}"}).json()["id"] for i in range(5)]
    for t in tids[:4]:
        nv1.post(f"/api/khach/{a['id']}/trao-doi/{t}/ghim", json={"ghim": True})
    r = nv1.post(f"/api/khach/{a['id']}/trao-doi/{tids[4]}/ghim", json={"ghim": True})
    kiem(r.status_code == 400 and "tối đa 5" in r.text, "ghim thứ 6 -> báo tối đa 5")
    td = nv1.get(f"/api/khach/{a['id']}/trao-doi").json()
    kiem([t["ghim"] for t in td[:5]] == [True] * 5 and td[0]["id"] == tids[3], "5 ghim ở đầu, ghim mới nhất trước")
    r = nv1.post(f"/api/khach/{a['id']}/trao-doi/{t1}/ghim", json={"ghim": False})
    kiem(r.status_code == 200 and not r.json()["ghim"], "bỏ ghim")
    nk = nv1.get(f"/api/khach/{a['id']}/nhat-ky").json()
    kiem(any(n["hanh_dong"] == "ghim_trao_doi" for n in nk) and any(n["hanh_dong"] == "bo_ghim_trao_doi" for n in nk), "ghim / bỏ ghim có nhật ký")

    print("Tab Giới thiệu")
    c1 = nv1.post("/api/khach", json={"ten": "Được GT 1", "sdt": "0913000011", "gioi_thieu_khach_id": a["id"]})
    kiem(c1.status_code == 200, "tạo khách có người giới thiệu: " + c1.text[:150])
    # nv2 phụ trách khách được giới thiệu thứ 2 -> nv1 không được xem.
    nv2.post("/api/khach", json={"ten": "Được GT 2 (của NV2)", "sdt": "0913000012"})
    k2 = [k for k in qt.get("/api/khach", params={"q": "0913000012"}).json()["khach"]][0]
    qt.put(f"/api/khach/{k2['id']}", json={"gioi_thieu_khach_id": a["id"]})
    d = nv1.get(f"/api/khach/{a['id']}/gioi-thieu").json()
    kiem([x["ten"] for x in d["khach"]] == ["Được GT 1"] and d["so_khong_xem"] == 1, "nv1 thấy 1 khách, 1 khách ngoài quyền chỉ đếm")
    kiem("Được GT 2" not in str(d), "không lộ tên khách ngoài quyền")
    kiem(nv1.get(f"/api/khach/{a['id']}").json()["so_gioi_thieu"] == 1, "số trên tab = khách được xem")
    dq = qt.get(f"/api/khach/{a['id']}/gioi-thieu").json()
    kiem(len(dq["khach"]) == 2 and dq["so_khong_xem"] == 0, "Admin thấy cả 2")
    kiem(nv2.get(f"/api/khach/{a['id']}/gioi-thieu").status_code in (403, 404), "không xem được khách -> không xem tab Giới thiệu")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
