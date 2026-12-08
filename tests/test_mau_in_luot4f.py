"""Test Lượt 4F (08/12/2026): thông tin công ty / pháp nhân cho mẫu in.
- Ai đăng nhập cũng xem được (để in); chỉ quyền Sửa "Cài đặt CRM" thêm / sửa / ẩn.
- Pháp nhân đầu tiên tự mặc định; chọn mặc định mới thì bỏ cái cũ; ẩn thì mất mặc định, không xoá hẳn.
- Kiểm logo (ảnh, ≤ 300 KB), độ dài trường; nhật ký không ghi nguyên ảnh.
- Dữ liệu in đơn / báo giá cho người không có quyền "Lợi nhuận ĐH" không có giá mua.

Chạy: .venv\\Scripts\\python tests\\test_mau_in_luot4f.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4f_")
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
from app.models import BoPhan, NhatKy, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []
LOGO = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    ids = {}
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("bgd", "Ban Giám Đốc", "P. KINH DOANH")):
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
    sa, nv1, bgd = vao("sa"), vao("nv1"), vao("bgd")

    print("Pháp nhân")
    d = nv1.get("/api/phap-nhan").json()
    kiem(d["phap_nhan"] == [] and d["ten_cong_ty"] == "VENTEK" and d["sua_duoc"] is False, "chưa có pháp nhân; nhân viên xem được, không sửa")
    pn = {"ten": "CÔNG TY TNHH THỬ NGHIỆM A", "dia_chi": "Số 1 đường Thử, Q.1", "mst": "0300000001", "so_tk": "0001112223", "ngan_hang": "Ngân hàng Thử",
          "nguoi_dai_dien": "Nguyễn Văn Thử", "chuc_vu": "Giám đốc", "logo": LOGO}
    kiem(nv1.post("/api/phap-nhan", json=pn).status_code == 403, "nhân viên không thêm được")
    kiem(sa.post("/api/phap-nhan", json=dict(pn, ten=" ")).status_code == 400, "thiếu tên -> 400")
    kiem(sa.post("/api/phap-nhan", json=dict(pn, logo="javascript:alert(1)")).status_code == 400, "logo không phải ảnh -> 400")
    kiem(sa.post("/api/phap-nhan", json=dict(pn, logo="data:image/png;base64," + "A" * 400_000)).status_code == 400, "logo quá lớn -> 400")
    kiem(sa.post("/api/phap-nhan", json=dict(pn, mst="1" * 31)).status_code == 400, "MST quá dài -> 400")
    a = sa.post("/api/phap-nhan", json=pn).json()
    kiem(a["mac_dinh"] and a["logo"] == LOGO, "pháp nhân đầu tiên tự là mặc định, giữ logo")
    b = sa.post("/api/phap-nhan", json=dict(pn, ten="CÔNG TY TNHH THỬ NGHIỆM B", logo="")).json()
    kiem(not b["mac_dinh"], "pháp nhân thứ 2 không mặc định")
    sa.put(f"/api/phap-nhan/{b['id']}", json=dict(pn, ten="CÔNG TY TNHH THỬ NGHIỆM B", logo="", mac_dinh=True))
    ds = {x["id"]: x for x in nv1.get("/api/phap-nhan").json()["phap_nhan"]}
    kiem(ds[b["id"]]["mac_dinh"] and not ds[a["id"]]["mac_dinh"], "chọn mặc định mới -> bỏ mặc định cũ (chỉ 1)")
    kiem(list(ds)[0] == b["id"], "pháp nhân mặc định đứng đầu danh sách")
    sa.put(f"/api/phap-nhan/{b['id']}", json=dict(pn, ten="CÔNG TY TNHH THỬ NGHIỆM B", logo="", an=True))
    kiem([x["id"] for x in nv1.get("/api/phap-nhan").json()["phap_nhan"]] == [a["id"]], "ẩn -> không còn trong danh sách in")
    x = sa.get("/api/phap-nhan?ca_an=1").json()["phap_nhan"]
    kiem(len(x) == 2 and [y for y in x if y["id"] == b["id"]][0]["mac_dinh"] is False, "Quản trị xem cả cái đã ẩn; ẩn thì mất mặc định")
    kiem(len(nv1.get("/api/phap-nhan?ca_an=1").json()["phap_nhan"]) == 1, "nhân viên không xem được cái đã ẩn")
    with db.phien() as s:
        nk = [n for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "phap_nhan"))]
        kiem(nk and not any("base64" in str(n.sau) + str(n.truoc) for n in nk), "nhật ký có ghi, không chứa nguyên ảnh logo")

    print("Dữ liệu in không lộ giá mua")
    ch = sa.get("/api/cau-hinh").json()
    sp = bgd.post("/api/san-pham", json={"ma": "VTK-IN", "ten": "Hoá chất thử in", "gia_le": 100000, "gia_mua": 60000}).json()
    k = sa.post("/api/khach", json={"ten": "Khách in thử", "sdt": "0907000111", "phu_trach_id": ids["nv1"]}).json()
    dh = nv1.post("/api/don-hang", json={"khach_id": k["id"], "nguon_don_id": ch["nguon_don"][0]["id"], "hinh_thuc_tt_id": ch["hinh_thuc_tt"][0]["id"],
                                         "dong": [{"san_pham_id": sp["id"], "so_luong": 3}]}).json()
    x = nv1.get(f"/api/don-hang/{dh['id']}").json()
    kiem("gia_mua" not in x["dong"][0] and "loi_nhuan" not in x, "nhân viên: dữ liệu đơn không có giá mua / lợi nhuận")
    kiem(x["khach"]["dia_chi"] is not None or "dia_chi" in x["khach"], "đơn có địa chỉ khách để in")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
