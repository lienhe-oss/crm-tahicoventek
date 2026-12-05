"""Test Lượt 1B (05/12/2026): danh sách khách — lọc thời gian, Mới cập nhật / Đừng quên / Sinh nhật, bộ lọc nâng cao
(cả người liên hệ + trường riêng), bộ lọc đã lưu (riêng / chia sẻ), cột riêng từng người, sắp xếp, 1000 dòng, sửa nhanh 1 ô.
Luôn kiểm: lọc KHÔNG làm lộ khách ngoài quyền xem.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1b.py
"""
import json
import os
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1b_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, loc_khach as LK, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []
UTC = timezone.utc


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
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def dat_gio(kid, **cot):
    with db.phien() as s:
        k = s.get(KhachHang, kid)
        for f, v in cot.items():
            setattr(k, f, v)


def ds(c, **tham):
    if "dk" in tham and not isinstance(tham["dk"], str):
        tham["dk"] = json.dumps(tham["dk"], ensure_ascii=False)
    tham.setdefault("so_dong", 1000)
    r = c.get("/api/khach", params=tham)
    return r


def ten_ds(c, **tham):
    r = ds(c, **tham)
    return sorted(k["ten"] for k in r.json()["khach"]) if r.status_code == 200 else ("LỖI", r.status_code, r.text[:200])


def main():
    ids = chuan_bi()
    qt, nv1, nv2 = vao("qt"), vao("nv1"), vao("nv2")
    ch = qt.get("/api/cau-hinh").json()
    nguon = {x["ten"]: x["id"] for x in ch["nguon"]}
    gd = {x["ten"]: x for x in ch["giai_doan"]}

    print("Khoảng thời gian (giờ Việt Nam)")
    d = date(2026, 12, 5)  # thứ Bảy
    kiem(LK.khoang_ngay("hom_nay", hom_nay=d) == (d, date(2026, 12, 6)), "hôm nay")
    kiem(LK.khoang_ngay("tuan_nay", hom_nay=d) == (date(2026, 11, 30), date(2026, 12, 7)), "tuần này bắt đầu thứ Hai")
    kiem(LK.khoang_ngay("tuan_truoc", hom_nay=d) == (date(2026, 11, 23), date(2026, 11, 30)), "tuần trước")
    kiem(LK.khoang_ngay("thang_truoc", hom_nay=date(2026, 1, 15)) == (date(2025, 12, 1), date(2026, 1, 1)), "tháng trước qua năm")
    kiem(LK.khoang_ngay("quy_nay", hom_nay=d) == (date(2026, 10, 1), date(2027, 1, 1)), "quý này")
    kiem(LK.khoang_ngay("quy_truoc", hom_nay=date(2026, 2, 1)) == (date(2025, 10, 1), date(2026, 1, 1)), "quý trước qua năm")
    kiem(LK.khoang_ngay("nam_truoc", hom_nay=d) == (date(2025, 1, 1), date(2026, 1, 1)), "năm trước")
    kiem(LK.khoang_ngay("khoang", "2026-12-01", "2026-12-03") == (date(2026, 12, 1), date(2026, 12, 4)), "khoảng ngày gồm cả ngày cuối")

    print("Dữ liệu thử")
    tr = qt.post("/api/cai-dat/truong_rieng", json={"ten": "Số cầu nâng", "kieu": "so"}).json()
    tr2 = qt.post("/api/cai-dat/truong_rieng", json={"ten": "Sản phẩm quan tâm", "kieu": "chon_nhieu",
                                                       "lua_chon": ["Máy rửa xe", "Hoá chất"]}).json()
    tr3 = qt.post("/api/cai-dat/truong_rieng", json={"ten": "Đã ghé tiệm", "kieu": "hop_tich"}).json()

    def tao(c, ten, sdt, **them):
        r = c.post("/api/khach", json=dict({"ten": ten, "sdt": sdt}, **them))
        assert r.status_code == 200, r.text
        return r.json()["id"]

    hn = datetime.now(UTC)
    a = tao(nv1, "Tiệm A", "0912100001", tinh="TP. Hà Nội", nguon_ids=[nguon["Facebook / Fanpage"], nguon["Zalo OA"]],
            ngay_sinh=(date.today() + timedelta(days=2)).replace(year=1990).isoformat(),
            truong_rieng={tr["ma"]: 3, tr2["ma"]: ["Máy rửa xe"], tr3["ma"]: True},
            lien_he=[{"ten": "Kế toán Hằng", "chuc_vu": "Kế toán", "sdt": "0912100011"}])
    b = tao(nv1, "Garage B", "0912100002", tinh="TP. Hồ Chí Minh", nguon_ids=[nguon["Zalo OA"]],
            truong_rieng={tr["ma"]: 8, tr2["ma"]: ["Hoá chất", "Máy rửa xe"]})
    c_ = tao(nv1, "Cửa hàng C_%", "0912100003", nguon_ids=[nguon["TikTok"]], email="c@vidu.vn")
    x = tao(nv2, "Tiệm X của nv2", "0912100004", tinh="TP. Hà Nội", nguon_ids=[nguon["Facebook / Fanpage"]],
            ngay_sinh=date.today().replace(year=1980).isoformat())
    dat_gio(a, tao_luc=hn - timedelta(days=40), lien_he_cuoi=hn - timedelta(days=10), sua_luc=hn - timedelta(days=30),
            giai_doan_id=gd["Mới tiếp nhận"]["id"])  # Mới tiếp nhận 3 ngày -> quên
    dat_gio(b, tao_luc=hn - timedelta(days=2), lien_he_cuoi=None, sua_luc=hn - timedelta(days=20),
            giai_doan_id=gd["Mới tiếp nhận"]["id"])  # mới 2 ngày -> chưa quên
    dat_gio(c_, tao_luc=hn - timedelta(days=400), lien_he_cuoi=hn - timedelta(days=100),
            giai_doan_id=gd["Khách hàng"]["id"])  # Khách hàng 90 ngày -> quên
    dat_gio(x, tao_luc=hn - timedelta(days=400), lien_he_cuoi=None, giai_doan_id=gd["Mới tiếp nhận"]["id"])

    print("Lọc thời gian")
    kiem(ten_ds(qt, tg="hom_nay") == [], "tạo hôm nay: không có (đã lùi ngày tạo)")
    kiem(ten_ds(qt, tg="khoang", tu=(date.today() - timedelta(days=5)).isoformat()) == ["Garage B"], "tạo từ 5 ngày trước")
    kiem(ten_ds(qt, tg="khoang", tg_truong="lien_he_cuoi", tu=(date.today() - timedelta(days=15)).isoformat()) == ["Tiệm A"],
         "theo Liên hệ cuối")
    kiem(ds(qt, tg="sai").status_code == 400 and ds(qt, tg="hom_nay", tg_truong="mat_khau").status_code == 400,
         "khoảng / trường thời gian lạ -> 400")
    kiem(ds(qt, tg="khoang", tu="2026-12-09", den="2026-12-01").status_code == 400, "từ sau đến -> 400")

    print("Nút nhanh")
    kiem(ten_ds(qt, nhanh="dung_quen") == ["Cửa hàng C_%", "Tiệm A", "Tiệm X của nv2"], "Đừng quên (qt thấy cả nv2)")
    kiem(ten_ds(nv1, nhanh="dung_quen") == ["Cửa hàng C_%", "Tiệm A"], "Đừng quên của nv1 không lộ khách nv2")
    kiem(ten_ds(qt, nhanh="sinh_nhat") == ["Tiệm A", "Tiệm X của nv2"], "Sinh nhật 7 ngày tới (khách)")
    kiem(ten_ds(nv2, nhanh="sinh_nhat") == ["Tiệm X của nv2"], "Sinh nhật: nv2 chỉ thấy khách mình")
    kiem(ten_ds(qt, nhanh="moi_cap_nhat") == ["Cửa hàng C_%", "Tiệm X của nv2"], "Mới cập nhật 7 ngày")
    kiem(ds(qt, nhanh="xoa_het").status_code == 400, "nút nhanh lạ -> 400")
    # Sinh nhật người liên hệ
    nv1.put(f"/api/khach/{b}", json={"lien_he": [{"ten": "Anh Tư", "sdt": "0912100021", "ngay_sinh": date.today().replace(year=1975).isoformat()}]})
    kiem("Garage B" in ten_ds(nv1, nhanh="sinh_nhat"), "Sinh nhật người liên hệ cũng tính")
    qt.put(f"/api/cai-dat/giai_doan/{gd['Khách hàng']['id']}", json={"so_ngay_dung_quen": "200"})
    kiem("Cửa hàng C_%" not in ten_ds(qt, nhanh="dung_quen"), "đổi số ngày đừng quên -> danh sách đổi theo")

    print("Bộ lọc nâng cao")
    kiem(ten_ds(qt, dk=[{"truong": "tinh", "phep": "chua", "gia_tri": "hà nội"}]) == ["Tiệm A", "Tiệm X của nv2"], "Tỉnh chứa (không phân biệt hoa thường)")
    kiem(ten_ds(qt, dk=[{"truong": "ten", "phep": "chua", "gia_tri": "_%"}]) == ["Cửa hàng C_%"], "ký tự % _ tìm đúng chữ, không thành ký tự đại diện")
    kiem(ten_ds(qt, dk=[{"truong": "tinh", "phep": "trong"}]) == ["Cửa hàng C_%"], "Tỉnh trống")
    kiem(ten_ds(qt, dk=[{"truong": "nguon", "phep": "thuoc", "gia_tri": [nguon["Zalo OA"]]}]) == ["Garage B", "Tiệm A"],
         "Nguồn (mọi nguồn, không chỉ nguồn đầu tiên)")
    kiem(ten_ds(qt, dk=[{"truong": "nguon_dau", "phep": "thuoc", "gia_tri": [nguon["Zalo OA"]]}]) == ["Garage B"], "Nguồn đầu tiên")
    kiem(ten_ds(qt, dk=[{"truong": "phu_trach_id", "phep": "khong_thuoc", "gia_tri": [ids["nv1"]]}]) == ["Tiệm X của nv2"], "Người phụ trách không thuộc")
    kiem(ten_ds(qt, dk=[{"truong": "lh_chuc_vu", "phep": "bang", "gia_tri": "kế toán"}]) == ["Tiệm A"], "Người liên hệ: chức vụ")
    kiem(ten_ds(qt, dk=[{"truong": "tr:" + tr["ma"], "phep": "lon_hon", "gia_tri": "5"}]) == ["Garage B"], "Trường riêng số ≥ 5")
    kiem(ten_ds(qt, dk=[{"truong": "tr:" + tr2["ma"], "phep": "co_mot", "gia_tri": ["Hoá chất"]}]) == ["Garage B"], "Trường chọn nhiều có")
    kiem(ten_ds(qt, dk=[{"truong": "tr:" + tr3["ma"], "phep": "co"}]) == ["Tiệm A"], "Ô tích có")
    kiem(ten_ds(qt, dk=[{"truong": "tr:" + tr3["ma"], "phep": "khong"}]) == ["Cửa hàng C_%", "Garage B", "Tiệm X của nv2"], "Ô tích không (gồm ô trống)")
    kiem(ten_ds(qt, dk=[{"truong": "email", "phep": "khong_trong"}, {"truong": "tinh", "phep": "chua", "gia_tri": "Hồ Chí Minh"}], cach="hoac")
         == ["Cửa hàng C_%", "Garage B"], "Hoặc")
    kiem(ten_ds(qt, dk=[{"truong": "email", "phep": "khong_trong"}, {"truong": "tinh", "phep": "chua", "gia_tri": "Hồ Chí Minh"}]) == [], "Và")
    kiem(ten_ds(qt, dk=[{"truong": "ngay_sinh", "phep": "tu", "gia_tri": "1985-01-01"}]) == ["Tiệm A"], "Ngày sinh từ")
    kiem(ten_ds(qt, dk=[{"truong": "tao_luc", "phep": "khoang_tg", "gia_tri": {"ma": "khoang", "tu": (date.today() - timedelta(days=50)).isoformat()}}])
         == ["Garage B", "Tiệm A"], "Ngày tạo khoảng")
    kiem(ten_ds(nv2, dk=[{"truong": "tinh", "phep": "chua", "gia_tri": "Hà Nội"}]) == ["Tiệm X của nv2"], "lọc nâng cao không lộ khách ngoài quyền")
    for sai, ten in (([{"truong": "mat_khau", "phep": "chua", "gia_tri": "a"}], "trường lạ"),
                     ([{"truong": "ten", "phep": "lon_hon", "gia_tri": "a"}], "phép không hợp trường"),
                     ([{"truong": "ten", "phep": "chua", "gia_tri": ""}], "thiếu giá trị"),
                     ([{"truong": "tr:khong_co", "phep": "chua", "gia_tri": "a"}], "trường riêng không có"),
                     ([{"truong": "ten", "phep": "chua", "gia_tri": "a"}] * 31, "quá 30 điều kiện"),
                     ("{khong phai json", "không đọc được")):
        kiem(ds(qt, dk=sai).status_code == 400, f"bộ lọc sai ({ten}) -> 400")

    print("Sắp xếp + số dòng")
    r = ds(qt, sap_xep="-ten").json()
    kiem([k["ten"] for k in r["khach"]] == sorted([k["ten"] for k in r["khach"]], reverse=True), "sắp xếp tên giảm dần")
    r = ds(qt, sap_xep="lien_he_cuoi").json()
    kiem(r["khach"][-1]["lien_he_cuoi"] is None, "ô trống luôn xuống cuối")
    kiem(ds(qt, sap_xep="mat_khau").status_code == 200, "cột lạ -> theo ngày tạo, không lỗi")
    kiem(ds(qt, so_dong=5000).json()["so_dong"] == 1000, "tối đa 1000 dòng / trang")
    kiem("dia_chi" in r["khach"][0] and "truong_rieng" in r["khach"][0], "danh sách có ô cho cột tuỳ chọn")

    print("Bộ lọc đã lưu")
    du = {"tg": "thang_nay", "dk": [{"truong": "tinh", "phep": "chua", "gia_tri": "Hà Nội"}], "cach": "va"}
    r = nv1.post("/api/bo-loc", json={"ten": "Khách Hà Nội", "du_lieu": du})
    kiem(r.status_code == 200 and not r.json()["chia_se"], "lưu bộ lọc riêng")
    bl = r.json()["id"]
    kiem([x["ten"] for x in nv2.get("/api/bo-loc").json()] == [], "bộ lọc riêng: người khác không thấy")
    kiem(nv2.delete(f"/api/bo-loc/{bl}").status_code == 404 and nv2.put(f"/api/bo-loc/{bl}", json={"ten": "x", "du_lieu": {}}).status_code == 404,
         "người khác không sửa / xoá được")
    kiem(nv1.put(f"/api/bo-loc/{bl}", json={"ten": "Khách Hà Nội", "du_lieu": du, "chia_se": True}).json()["chia_se"], "chia sẻ")
    kiem([x["ten"] for x in nv2.get("/api/bo-loc").json()] == ["Khách Hà Nội"], "chia sẻ: người khác thấy")
    kiem(nv1.post("/api/bo-loc", json={"ten": "Sai", "du_lieu": {"dk": [{"truong": "mat_khau", "phep": "chua", "gia_tri": "a"}]}}).status_code == 400,
         "bộ lọc sai không lưu được")
    kiem(nv1.post("/api/bo-loc", json={"ten": "", "du_lieu": {}}).status_code == 400, "thiếu tên -> 400")
    kiem(qt.delete(f"/api/bo-loc/{bl}").status_code == 200 and nv1.get("/api/bo-loc").json() == [], "Admin xoá được bộ lọc chia sẻ")

    print("Cột riêng từng người")
    kiem(nv1.get("/api/cai-dat-rieng/cot_khach").json()["gia_tri"] is None, "chưa chọn -> mặc định")
    kiem(nv1.put("/api/cai-dat-rieng/cot_khach", json={"gia_tri": ["ma_kh", "ten", "tinh", "tr:" + tr["ma"]]}).status_code == 200, "lưu cột")
    kiem(nv1.get("/api/cai-dat-rieng/cot_khach").json()["gia_tri"] == ["ma_kh", "ten", "tinh", "tr:" + tr["ma"]], "đọc lại cột")
    kiem(nv2.get("/api/cai-dat-rieng/cot_khach").json()["gia_tri"] is None, "người khác không bị đổi theo")
    kiem(nv1.put("/api/cai-dat-rieng/cot_khach", json={"gia_tri": "ten"}).status_code == 400, "cột sai dạng -> 400")
    kiem(nv1.put("/api/cai-dat-rieng/mat_khau", json={"gia_tri": 1}).status_code == 404, "khoá lạ -> 404")
    kiem(nv1.put("/api/cai-dat-rieng/cot_khach", json={"gia_tri": None}).json()["gia_tri"] is None, "về mặc định")

    print("Sửa nhanh 1 ô")
    r = nv1.put(f"/api/khach/{b}", json={"tinh": "TP. Đà Nẵng"})
    kiem(r.status_code == 200 and r.json()["tinh"] == "TP. Đà Nẵng" and r.json()["ten"] == "Garage B", "sửa 1 ô, ô khác giữ nguyên")
    nk = nv1.get(f"/api/khach/{b}/nhat-ky").json()
    nk = nk.get("nhat_ky", nk) if isinstance(nk, dict) else nk
    kiem(any(x.get("hanh_dong") == "sua" and "tinh" in (x.get("sau") or {}) for x in nk), "sửa nhanh có ghi nhật ký")
    kiem(nv2.put(f"/api/khach/{b}", json={"tinh": "x"}).status_code in (403, 404), "không sửa nhanh được khách người khác")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
