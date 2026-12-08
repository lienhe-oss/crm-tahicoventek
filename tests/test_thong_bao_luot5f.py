"""Test Lượt 5F (08/12/2026): Thông báo (chuông).
- Sinh từ: giao khách / đổi phụ trách, giao việc, @nhắc tên, đơn chờ duyệt (người có quyền Duyệt), đơn được duyệt / bị huỷ,
  việc sắp hạn / quá hạn (quét định kỳ, không báo lặp, không báo việc quá hạn lâu).
- Không gửi cho chính người làm; tắt theo loại; gom (cùng đối tượng -> cập nhật; nhiều đối tượng trong 5 phút -> "N ...").
- Tab + số chưa đọc; đọc từng dòng / cả tab; không đọc hộ người khác; đã đọc quá 90 ngày tự xoá; lỗi thông báo không làm hỏng việc chính.

Chạy: .venv\\Scripts\\python tests\\test_thong_bao_luot5f.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5f_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date, datetime, timedelta, timezone  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app import thong_bao  # noqa: E402
from app.models import BoPhan, CongViec, NhomQuyen, ThanhVien, ThongBao  # noqa: E402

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
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("tn", "Trưởng nhóm kinh doanh", "Team Bán lẻ"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team CSKH"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
            ids["pb_" + ten] = bp.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    sa, nv1, nv2 = vao("sa"), vao("nv1"), vao("nv2")
    ch = sa.get("/api/cau-hinh").json()
    bay = datetime.now(timezone.utc)

    def tb(c, **p):
        return c.get("/api/thong-bao", params=p).json()

    print("Giao khách / tự làm / gom")
    k1 = sa.post("/api/khach", json={"ten": "Tiệm giao NV1", "sdt": "0909000001", "phu_trach_id": ids["nv1"]}).json()
    r = tb(nv1)
    kiem(r["chua_doc"]["tat_ca"] == 1 and r["ds"][0]["tieu_de"] == "Bạn được giao khách Tiệm giao NV1" and r["ds"][0]["link"] == f"#/khach/{k1['id']}",
         "NV1 nhận 'được giao khách', bấm mở đúng khách")
    kiem(r["ds"][0]["tu"] == "SA" and r["ds"][0]["nhom"] == "khach", "ghi người gửi + nhóm Khách hàng")
    nv1.post("/api/khach", json={"ten": "Tiệm NV1 tự tạo", "sdt": "0909000002"})
    kiem(tb(nv1)["chua_doc"]["tat_ca"] == 1, "tự tạo khách cho mình -> không thông báo")
    kiem(tb(sa)["chua_doc"]["tat_ca"] == 0, "người giao không nhận thông báo của chính mình")
    ks = [sa.post("/api/khach", json={"ten": f"Tiệm loạt {i}", "sdt": f"090900010{i}"}).json() for i in range(3)]
    for k in ks:
        sa.post(f"/api/khach/{k['id']}/phu-trach", json={"nguoi_dung_id": ids["nv2"]})
    r = tb(nv2)
    kiem(len(r["ds"]) == 1 and r["ds"][0]["so"] == 3 and r["ds"][0]["tieu_de"] == "3 khách mới được giao" and r["ds"][0]["link"] == "#/khach",
         f"giao 3 khách liền -> gom 1 dòng '3 khách mới được giao' ({[x['tieu_de'] for x in r['ds']]})")

    print("@nhắc tên (cùng chỗ -> cập nhật)")
    sa.post(f"/api/khach/{k1['id']}/trao-doi", json={"noi_dung": "@NV2 xem giúp", "loai": "ghi_chu", "nhac": [ids["nv2"]]})
    sa.post(f"/api/khach/{k1['id']}/trao-doi", json={"noi_dung": "@NV2 nhắc lại", "loai": "ghi_chu", "nhac": [ids["nv2"]]})
    r = tb(nv2, tab="quan_trong")
    nhac = [x for x in r["ds"] if x["ma_loai"] == "nhac_ten"]
    kiem(len(nhac) == 1 and nhac[0]["so"] == 2 and nhac[0]["noi_dung"] == "@NV2 nhắc lại", "nhắc 2 lần cùng khách -> 1 dòng (2 lần), nội dung mới nhất")
    kiem(r["chua_doc"]["quan_trong"] == 1, "@nhắc tên nằm ở tab Quan trọng")

    print("Công việc + tắt loại")
    cv = sa.post("/api/cong-viec", json={"ten": "Gọi lại tiệm", "nguoi_lam_id": ids["nv1"]}).json()
    r = tb(nv1, tab="cong_viec")
    kiem(r["ds"] and r["ds"][0]["ma_loai"] == "giao_viec" and r["ds"][0]["link"] == f"#/cong-viec/{cv['id']}", "được giao việc -> tab Công việc")
    nv1.post("/api/cong-viec", json={"ten": "Việc tự tạo"})
    kiem(tb(nv1, tab="cong_viec")["tong"] == 1, "tự giao việc cho mình -> không thông báo")
    cd = nv1.get("/api/thong-bao/cai-dat").json()
    kiem(len(cd["loai"]) == len(thong_bao.LOAI) and all(x["bat"] for x in cd["loai"]), "cài đặt: mọi loại đang bật")
    kiem(nv1.put("/api/thong-bao/cai-dat", json={"tat": ["xyz"]}).status_code == 400, "loại lạ -> 400")
    nv1.put("/api/thong-bao/cai-dat", json={"tat": ["giao_viec"]})
    nv1.post("/api/thong-bao/doc", json={"tab": "cong_viec"})
    sa.post("/api/cong-viec", json={"ten": "Việc khi đã tắt", "nguoi_lam_id": ids["nv1"]})
    kiem(tb(nv1, tab="cong_viec", chua_doc=True)["tong"] == 0, "tắt 'Được giao công việc' -> không nhận")
    kiem(not next(x for x in nv1.get("/api/thong-bao/cai-dat").json()["loai"] if x["ma"] == "giao_viec")["bat"], "cài đặt lưu theo người")
    kiem(next(x for x in nv2.get("/api/thong-bao/cai-dat").json()["loai"] if x["ma"] == "giao_viec")["bat"], "người khác không bị ảnh hưởng")

    print("Đơn hàng: chờ duyệt -> duyệt")
    nguon_don, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    d = nv1.post("/api/don-hang", json={"khach_id": k1["id"], "nguon_don_id": nguon_don, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": ids["nv1"],
                                       "ngay_dat": date.today().isoformat(), "dong": [{"ten": "Máy", "so_luong": 1, "don_gia": 1000000}]}).json()
    kiem(d["trang_thai"] == "cho_duyet", "đơn NV1 tạo đang chờ duyệt")
    r = tb(sa, tab="ban_hang")
    kiem(r["ds"] and r["ds"][0]["ma_loai"] == "cho_duyet" and r["ds"][0]["quan_trong"] and d["ma"] in r["ds"][0]["tieu_de"], "Sales Admin (có quyền Duyệt) nhận 'chờ duyệt'")
    kiem(not [x for x in tb(nv2)["ds"] if x["ma_loai"] == "cho_duyet"], "nhân viên không có quyền Duyệt không nhận")
    sa.post(f"/api/don-hang/{d['id']}/duyet")
    kiem([x for x in tb(nv1, tab="ban_hang")["ds"] if x["ma_loai"] == "don_duyet"], "NV1 nhận 'đơn đã được duyệt'")
    kiem(tb(sa, tab="ban_hang", chua_doc=True)["tong"] == 0, "duyệt xong -> 'chờ duyệt' của đơn đó tự thành đã đọc")

    print("Việc sắp hạn / quá hạn (quét định kỳ)")
    nv2.put("/api/thong-bao/cai-dat", json={"tat": []})
    sap = sa.post("/api/cong-viec", json={"ten": "Sắp hạn", "nguoi_lam_id": ids["nv2"]}).json()
    qua = sa.post("/api/cong-viec", json={"ten": "Vừa quá hạn", "nguoi_lam_id": ids["nv2"]}).json()
    cu = sa.post("/api/cong-viec", json={"ten": "Quá hạn lâu", "nguoi_lam_id": ids["nv2"]}).json()
    nv2.post("/api/thong-bao/doc", json={"tab": "tat_ca"})
    with db.phien() as s:
        s.get(CongViec, sap["id"]).ket_thuc = bay + timedelta(minutes=30)
        s.get(CongViec, qua["id"]).ket_thuc = bay - timedelta(hours=2)
        s.get(CongViec, cu["id"]).ket_thuc = bay - timedelta(days=3)
    with db.phien() as s:
        n1 = thong_bao.quet_han(s)
    with db.phien() as s:
        n2 = thong_bao.quet_han(s)
    r = tb(nv2, chua_doc=True)
    loai = sorted(x["ma_loai"] for x in r["ds"])
    kiem(n1 >= 2 and n2 == 0, f"quét lần 2 không báo lặp ({n1}, {n2})")
    kiem("viec_sap_han" in loai and "viec_qua_han" in loai, f"có 'sắp đến hạn' + 'quá hạn': {loai}")
    kiem(not any("Quá hạn lâu" in x["tieu_de"] or "Quá hạn lâu" in x["noi_dung"] for x in r["ds"]), "việc quá hạn lâu (3 ngày) không báo")

    print("Đọc / phạm vi / dọn / an toàn")
    r = tb(nv1)
    mot = r["ds"][0]["id"]
    kiem(nv2.post("/api/thong-bao/doc", json={"ids": [mot]}).json()["da_doc"] == 0, "không đọc hộ thông báo của người khác")
    kiem(nv1.post("/api/thong-bao/doc", json={"ids": [mot]}).json()["da_doc"] == 1, "đọc 1 dòng")
    kiem(nv1.get("/api/thong-bao/dem").json()["chua_doc"] == tb(nv1)["chua_doc"]["tat_ca"], "số trên chuông = số chưa đọc")
    nv1.post("/api/thong-bao/doc", json={"tab": "tat_ca"})
    kiem(nv1.get("/api/thong-bao/dem").json()["chua_doc"] == 0, "Đọc tất cả")
    kiem(nv1.post("/api/thong-bao/doc", json={"tab": "xyz"}).status_code == 400 and nv1.get("/api/thong-bao", params={"tab": "xyz"}).status_code == 400, "tab lạ -> 400")
    with db.phien() as s:
        for t in s.query(ThongBao).filter(ThongBao.nguoi_nhan_id == ids["nv1"]).all():
            t.da_doc_luc = bay - timedelta(days=91)
    kiem(tb(nv1)["tong"] == 0, "đã đọc quá 90 ngày -> tự xoá")
    goc = thong_bao.gui
    thong_bao.gui = lambda *a, **k: 1 / 0
    try:
        r = sa.post("/api/khach", json={"ten": "Tiệm khi thông báo lỗi", "sdt": "0909000099", "phu_trach_id": ids["nv1"]})
        kiem(r.status_code == 200, "thông báo lỗi -> vẫn tạo được khách")
    finally:
        thong_bao.gui = goc

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
