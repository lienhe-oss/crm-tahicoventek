"""Test Lượt 3G (08/12/2026, bù theo bản khảo sát phần mềm cũ): lọc cơ hội theo SĐT / email + trùng SĐT / trùng email,
tệp đính kèm cơ hội, khách của cơ hội đã chọn -> tải Excel / đổi nhóm khách.

Chạy: .venv\\Scripts\\python tests\\test_co_hoi_luot3g.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3g_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, NhomQuyen, ThanhVien, TraoDoiCoHoi  # noqa: E402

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
    import io

    import openpyxl
    ids = chuan_bi()
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))
    kh = [sa.post("/api/khach", json={"ten": f"Khách {i}", "sdt": f"090500000{i}", "email": f"k{i}@vd.vn", "phu_trach_id": ids["nv1"]}).json() for i in range(5)]
    nv = lambda *t: [{"nguoi_dung_id": ids[x]} for x in t]  # noqa: E731
    cd = tp.post("/api/chien-dich", json={"ten": "Lead", "cho_trung": True, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1", "nv2")}).json()
    cd2 = tp.post("/api/chien-dich", json={"ten": "Khác", "cho_trung": True, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1")}).json()
    tao = lambda k, **x: tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k["id"], "phu_trach_id": ids["nv1"], **x}).json()  # noqa: E731
    c0 = tao(kh[0])
    c1 = tao(kh[1], sdt="0905000000")             # trùng SĐT với c0 (khách khác)
    c2 = tao(kh[2], email="K0@vd.vn")              # trùng email với c0 (khác hoa / thường)
    c3 = tao(kh[3], phu_trach_id=ids["nv2"])
    tp.post("/api/co-hoi", json={"chien_dich_id": cd2["id"], "khach_id": kh[4]["id"], "sdt": "0905000003"})  # trùng SĐT c3 nhưng ở chiến dịch khác

    print("Lọc SĐT / email / trùng")
    loc = lambda c, **L: {x["id"] for x in c.get("/api/co-hoi", params=L).json()["co_hoi"]}  # noqa: E731
    kiem(loc(tp, chien_dich_id=cd["id"], sdt="0905000000") == {c0["id"], c1["id"]}, "SĐT đầy đủ -> 2 cơ hội")
    kiem(loc(tp, chien_dich_id=cd["id"], sdt="00003") == {c3["id"]}, "một phần SĐT cũng lọc được")
    kiem(loc(tp, chien_dich_id=cd["id"], email="k2@") == {c2["id"]}, "lọc email (theo email khách)")
    kiem(loc(tp, chien_dich_id=cd["id"], trung_sdt="true") == {c0["id"], c1["id"]}, "trùng SĐT trong chiến dịch")
    kiem(loc(tp, chien_dich_id=cd["id"], trung_email="true") == {c0["id"], c2["id"]}, "trùng email (không phân biệt hoa thường)")
    kiem(c3["id"] in loc(tp, trung_sdt="true") and c3["id"] not in loc(tp, chien_dich_id=cd["id"], trung_sdt="true"),
         "không chọn chiến dịch: tính trùng trên mọi chiến dịch")
    kiem(loc(nv2, chien_dich_id=cd["id"], trung_sdt="true") == set(), "nhân viên chỉ thấy cơ hội trùng trong phạm vi mình xem")
    kb = tp.get(f"/api/chien-dich/{cd['id']}/kanban", params={"trung_sdt": "true"})
    kiem(kb.status_code == 200 and sum(c["so"] for c in kb.json()["cot"]) == 2, "Kanban cũng lọc trùng SĐT")

    print("Tệp đính kèm cơ hội")
    up = lambda c, hid, ten, b: c.post(f"/api/co-hoi/{hid}/tep", files={"tep": (ten, b)})  # noqa: E731
    r = up(nv1, c0["id"], "bao_gia.pdf", b"%PDF-noi dung thu")
    kiem(r.status_code == 200, "người phụ trách đính kèm được")
    tid = r.json()["id"]
    kiem(up(tp, c0["id"], "anh.jpg", b"jpg").status_code == 200, "quản lý chiến dịch đính kèm được")
    kiem(up(nv1, c0["id"], "virus.exe", b"MZ").status_code == 400, "không nhận tệp .exe")
    kiem(up(nv1, c0["id"], "rong.txt", b"").status_code == 400, "không nhận tệp rỗng")
    kiem(up(nv2, c0["id"], "x.txt", b"x").status_code in (403, 404), "người không xem được cơ hội -> không đính kèm")
    kiem(up(kt, c0["id"], "x.txt", b"x").status_code in (403, 404), "phòng khác -> không đính kèm")
    d = tp.get(f"/api/co-hoi/{c0['id']}").json()
    kiem(len(d["tep"]) == 2 and d["tep"][0]["ten"] == "bao_gia.pdf" and d["tep"][0]["kich_thuoc"] > 0, "chi tiết cơ hội có danh sách tệp")
    r = tp.get(f"/api/co-hoi/{c0['id']}/tep/{tid}")
    kiem(r.status_code == 200 and r.content == b"%PDF-noi dung thu", "tải tệp về đúng nội dung")
    kiem(nv2.get(f"/api/co-hoi/{c0['id']}/tep/{tid}").status_code in (403, 404), "người không xem được cơ hội -> không tải được tệp")
    kiem(tp.get(f"/api/co-hoi/{c1['id']}/tep/{tid}").status_code == 404, "tệp của cơ hội khác -> 404")
    kiem(tp.delete(f"/api/co-hoi/{c0['id']}/tep/{tid}").status_code == 200, "quản lý xoá tệp")
    kiem(len(tp.get(f"/api/co-hoi/{c0['id']}").json()["tep"]) == 1, "tệp đã xoá không còn trong danh sách")
    with db.phien() as s:
        nd = [x.noi_dung for x in s.scalars(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == c0["id"]))]
        kiem(any("Đính kèm tệp: bao_gia.pdf" in x for x in nd) and any("Xoá tệp: bao_gia.pdf" in x for x in nd), "trao đổi ghi đính kèm / xoá tệp")

    print("Khách của cơ hội đã chọn -> tải Excel / đổi nhóm")
    r = tp.post("/api/co-hoi/khach-ids", json={"ids": [c0["id"], c1["id"], c3["id"], c0["id"]]})
    kiem(r.status_code == 200 and r.json()["khach_ids"] == [kh[0]["id"], kh[1]["id"], kh[3]["id"]], "trả khách không trùng, đúng thứ tự")
    kiem(nv2.post("/api/co-hoi/khach-ids", json={"ids": [c0["id"], c3["id"]]}).json()["khach_ids"] == [kh[3]["id"]], "nhân viên chỉ lấy khách của cơ hội mình xem được")
    kiem(tp.post("/api/co-hoi/khach-ids", json={"ids": []}).status_code == 400, "không chọn gì -> 400")
    r = sa.get("/api/khach/xuat", params={"ids": f"{kh[0]['id']},{kh[1]['id']}", "cot": "ma_kh,ten,sdt"})
    if r.status_code == 200:
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        dong = [x for x in ws.iter_rows(values_only=True) if any(x)]
        kiem(len(dong) == 3 and {dong[1][1], dong[2][1]} == {"Khách 0", "Khách 1"}, f"Excel đúng 2 khách đã chọn ({len(dong) - 1} dòng)")
    else:
        kiem(False, f"tải Excel theo khách đã chọn ({r.status_code} {r.text[:120]})")
    kiem(sa.get("/api/khach/xuat", params={"ids": "1,abc"}).status_code == 400, "ids sai -> 400")
    with db.phien() as s:
        from app.models import NhomKhach
        nk = s.scalar(select(NhomKhach.id).where(NhomKhach.cong_ty_id == s.scalar(select(KhachHang.cong_ty_id).where(KhachHang.id == kh[0]["id"]))))
    r = sa.post("/api/khach/hang-loat", json={"ids": [kh[0]["id"], kh[1]["id"]], "hanh_dong": "doi_nhom", "gia_tri": nk})
    kiem(r.status_code == 200 and r.json()["thanh_cong"] == 2, "đổi nhóm cho khách của cơ hội đã chọn")


if __name__ == "__main__":
    main()
    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI: {LOI}")
        sys.exit(1)
    print("XONG — tất cả qua")
