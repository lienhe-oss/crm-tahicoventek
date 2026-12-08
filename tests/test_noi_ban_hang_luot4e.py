"""Test Lượt 4E (08/12/2026): nối bán hàng với khách / chiến dịch / luật.
- Cơ hội "Thành công & tạo đơn hàng": đơn mang chiến dịch + cơ hội, cơ hội Thành công với số tiền = tổng đơn.
- Trang khách: số đơn / số báo giá (tab).
- Tự thêm khách vào chiến dịch: khối "Từ đơn hàng" (không đặt hàng N ngày, ngày đặt, giá trị, có sản phẩm X).
- Luật đổi mối quan hệ "có đơn hàng đầu tiên".
- Luật nhắc chăm sóc: "chưa mua lại N ngày" · "báo giá chưa thành đơn N ngày" (mỗi mốc nhắc 1 lần).

Chạy: .venv\\Scripts\\python tests\\test_noi_ban_hang_luot4e.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4e_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, tu_them  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, ChienDich, CongViec, NhomQuyen, ThanhVien  # noqa: E402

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
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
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
    from datetime import date, timedelta
    ids = chuan_bi()
    sa, nv1 = vao("sa"), vao("nv1")
    ch = sa.get("/api/cau-hinh").json()
    nguon, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    gd = sorted(ch["giai_doan"], key=lambda x: x["thu_tu"])
    hom_nay = date.today()
    sp1 = sa.post("/api/san-pham", json={"ma": "VTK-20L", "ten": "Dung dịch rửa xe 20L", "gia_le": 450000, "vat": 8}).json()
    sp2 = sa.post("/api/san-pham", json={"ma": "VTK-MAY", "ten": "Máy rửa xe áp lực", "gia_le": 12000000, "vat": 8}).json()
    k = [sa.post("/api/khach", json={"ten": f"Tiệm thử {i}", "sdt": f"09060000{i:02d}", "phu_trach_id": ids["nv1"], "giai_doan_id": gd[0]["id"]}).json()
         for i in range(4)]

    def don(kid, sp, sl=1, ngay=None, **them):
        r = sa.post("/api/don-hang", json=dict({"khach_id": kid, "nguon_don_id": nguon, "hinh_thuc_tt_id": httt,
                                                 "ngay_dat": (ngay or hom_nay).isoformat(),
                                                 "dong": [{"san_pham_id": sp["id"], "so_luong": sl}]}, **them))
        assert r.status_code == 200, r.text
        x = r.json()
        if x["trang_thai"] == "cho_duyet":  # mặc định dùng duyệt đơn -> duyệt luôn (chỉ đơn duyệt mới tính)
            x = sa.post(f"/api/don-hang/{x['id']}/duyet").json()
        return x

    print("Cơ hội: Thành công & tạo đơn hàng")
    cd = sa.post("/api/chien-dich", json={"ten": "Chăm khách cũ", "tham_gia_kieu": "nhan_vien", "nguoi": [{"nguoi_dung_id": ids["sa"]}]}).json()
    co = sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k[0]["id"], "phu_trach_id": ids["sa"], "doanh_thu": "9.000.000"}).json()
    kiem(sa.post("/api/don-hang", json={"khach_id": k[1]["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "co_hoi_id": co["id"],
                                        "co_hoi_thanh_cong": True, "dong": [{"san_pham_id": sp1["id"], "so_luong": 1}]}).status_code == 400,
         "cơ hội của khách khác -> 400")
    d0 = don(k[0]["id"], sp2, co_hoi_id=co["id"], co_hoi_thanh_cong=True)
    c2 = sa.get(f"/api/co-hoi/{co['id']}").json()
    kiem(c2["ket_qua"] == "thanh_cong" and c2["so_tien"] == d0["tong_cong"], "cơ hội Thành công, số tiền = tổng đơn")
    x = sa.get(f"/api/don-hang/{d0['id']}").json()
    kiem(x["chien_dich"]["id"] == cd["id"] and x["co_hoi"]["id"] == co["id"], "đơn gắn chiến dịch + cơ hội")
    kiem(any("Thành công theo đơn" in t["noi_dung"] for t in x["trao_doi"]), "trao đổi đơn ghi dòng hệ thống")
    r = sa.post("/api/don-hang", json={"khach_id": k[0]["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "co_hoi_id": co["id"],
                                       "co_hoi_thanh_cong": True, "dong": [{"san_pham_id": sp1["id"], "so_luong": 1}]})
    kiem(r.status_code == 400 and "đã thành công" in r.json()["detail"], "cơ hội đã thành công -> không đánh dấu lại (400)")

    print("Trang khách: số đơn / báo giá")
    sa.post("/api/bao-gia", json={"khach_id": k[0]["id"], "dong": [{"san_pham_id": sp1["id"], "so_luong": 2}]})
    kk = sa.get(f"/api/khach/{k[0]['id']}").json()
    kiem(kk["so_don_hang"] == 1 and kk["so_bao_gia"] == 1, "khách có so_don_hang / so_bao_gia")
    kiem(sa.get(f"/api/don-hang?khach_id={k[0]['id']}").json()["tong"] == 1, "danh sách đơn lọc theo khách")
    kiem(vao("kt").get(f"/api/khach/{k[0]['id']}").status_code == 200, "kế toán xem khách không lỗi")

    print("Luật mối quan hệ: có đơn hàng đầu tiên")
    kiem(sa.get("/api/luat-mqh").json()["don_dau_bat"] is False, "mặc định tắt")
    kiem(sa.put("/api/luat-mqh", json={"don_dau_bat": True}).status_code == 400, "bật mà không chọn mối quan hệ -> 400")
    kiem(nv1.put("/api/luat-mqh", json={"don_dau_bat": True, "don_dau_giai_doan_id": gd[2]["id"]}).status_code == 403, "nhân viên không sửa luật")
    kiem(sa.put("/api/luat-mqh", json={"don_dau_bat": True, "don_dau_giai_doan_id": gd[2]["id"]}).status_code == 200, "Sales Admin bật luật")
    don(k[1]["id"], sp1, ngay=hom_nay - timedelta(days=90))
    kk = sa.get(f"/api/khach/{k[1]['id']}").json()
    kiem(kk["giai_doan_id"] == gd[2]["id"], "đơn đầu tiên được duyệt -> đổi mối quan hệ")
    sa.post(f"/api/khach/{k[1]['id']}/giai-doan", json={"giai_doan_id": gd[1]["id"], "ly_do": "thử"})
    don(k[1]["id"], sp1, ngay=hom_nay - timedelta(days=80))
    kiem(sa.get(f"/api/khach/{k[1]['id']}").json()["giai_doan_id"] == gd[1]["id"], "đơn tái mua -> không đổi")
    sa.put("/api/luat-mqh", json={"don_dau_bat": True, "don_dau_giai_doan_id": gd[1]["id"]})
    sa.post(f"/api/khach/{k[2]['id']}/giai-doan", json={"giai_doan_id": gd[3]["id"], "ly_do": "thử"})
    don(k[2]["id"], sp2, ngay=hom_nay - timedelta(days=10))
    kiem(sa.get(f"/api/khach/{k[2]['id']}").json()["giai_doan_id"] == gd[3]["id"], "không hạ cấp khách đang ở mối quan hệ sau")

    print("Tự thêm khách: khối Từ đơn hàng")
    # Lúc này: k0 mua hôm nay (máy) · k1 mua 90 + 80 ngày trước (hoá chất) · k2 mua 10 ngày trước (máy) · k3 chưa mua
    cdt = sa.post("/api/chien-dich", json={"ten": "Mua lại", "tham_gia_kieu": "nhan_vien", "nguoi": [{"nguoi_dung_id": ids["sa"]}]}).json()

    def thu(cfg):
        r = sa.post("/api/tu-them/chay-thu", json={"chien_dich_id": cdt["id"], "tu_them": {"don_hang": dict({"bat": True}, **cfg)}})
        return r.status_code, {x["id"] for x in r.json().get("mau", [])} if r.status_code == 200 else r.json()

    kiem(thu({})[0] == 400, "bật khối mà không điều kiện -> 400")
    kiem(thu({"gia_tri_tu": 5, "gia_tri_den": 1})[0] == 400, "giá trị từ > đến -> 400")
    kiem(thu({"khong_dat_hang_ngay": 30})[1] == {k[1]["id"]}, "không đặt hàng 30 ngày: chỉ khách ĐÃ mua mà 30 ngày nay không mua (k1)")
    kiem(thu({"khong_dat_hang_ngay": 5})[1] == {k[1]["id"], k[2]["id"]}, "không đặt hàng 5 ngày: k1 + k2 (k3 chưa mua không tính)")
    kiem(thu({"san_pham": [{"id": sp2["id"], "ma": "VTK-MAY", "ten": "Máy"}]})[1] == {k[0]["id"], k[2]["id"]}, "đơn có sản phẩm Máy: k0 + k2")
    kiem(thu({"gia_tri_tu": "5.000.000"})[1] == {k[0]["id"], k[2]["id"]}, "giá trị đơn ≥ 5 triệu: k0 + k2")
    kiem(thu({"tu": (hom_nay - timedelta(days=100)).isoformat(), "den": (hom_nay - timedelta(days=50)).isoformat()})[1] == {k[1]["id"]},
         "ngày đặt trong khoảng 100–50 ngày trước: k1")
    kiem(thu({"san_pham": [{"id": sp2["id"]}], "tu": (hom_nay - timedelta(days=5)).isoformat()})[1] == {k[0]["id"]},
         "các điều kiện cùng 1 đơn: máy + đặt 5 ngày nay -> k0")
    r = sa.put(f"/api/chien-dich/{cdt['id']}", json={"tu_them": {"bat": True, "don_hang": {"bat": True, "khong_dat_hang_ngay": 30}}})
    kiem(r.status_code == 200 and r.json()["tu_them"]["don_hang"]["khong_dat_hang_ngay"] == 30, "lưu cấu hình vào chiến dịch")
    with db.phien() as s:
        kiem(tu_them.chay(s, s.get(ChienDich, cdt["id"])) == 1, "chạy thật: thêm 1 khách (k1)")
    d_huy = don(k[3]["id"], sp1)
    sa.post(f"/api/don-hang/{d_huy['id']}/huy", json={"ly_do": "thử"})
    kiem(k[3]["id"] not in thu({"san_pham": [{"id": sp1["id"]}]})[1], "đơn đã hủy không tính")

    print("Luật nhắc: chưa mua lại N ngày")
    goc = {"ten": "Chưa mua lại 30 ngày", "so_ngay": 30, "han_gio": 24, "ten_viec": "Gọi {{ten_khach}} ({{so_ngay}} ngày chưa mua)", "dieu_kien": "chua_mua_lai"}
    kiem(sa.post("/api/luat-nhac", json=dict(goc, dieu_kien="la")).status_code == 400, "loại điều kiện lạ -> 400")
    lid = sa.post("/api/luat-nhac", json=goc).json()["id"]
    kiem(sa.get("/api/luat-nhac").json()["luat"][0]["dieu_kien"] == "chua_mua_lai", "lưu loại điều kiện")
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()
    m = {x["khach_id"]: x for x in r["tao"]}
    kiem(set(m) == {k[1]["id"]} and m[k[1]["id"]]["so_ngay"] == 80, "chạy thử: k1, 80 ngày tính từ đơn gần nhất")
    kiem(m[k[1]["id"]]["ten_viec"] == "Gọi Tiệm thử 1 (80 ngày chưa mua)", "điền biến so_ngay")
    sa.put(f"/api/luat-nhac/{lid}", json={"bat": True})
    kiem(sa.post("/api/luat-nhac/chay", json={"luat_id": lid, "chay_thu": False}).json()["so_tao"] == 1, "chạy thật tạo 1 việc")
    with db.phien() as s:
        for cv in s.scalars(select(CongViec).where(CongViec.luat_nhac_id == lid)):
            cv.trang_thai = "hoan_thanh"
    kiem(sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()["so_tao"] == 0, "việc làm xong, khách vẫn chưa mua -> KHÔNG nhắc lặp")
    with db.phien() as s:  # giả lập: việc nhắc tạo từ 50 ngày trước, khách mua đơn mới 40 ngày trước -> mốc mới
        for cv in s.scalars(select(CongViec).where(CongViec.luat_nhac_id == lid)):
            cv.tao_luc = cv.tao_luc - timedelta(days=50)
    don(k[1]["id"], sp1, ngay=hom_nay - timedelta(days=40))
    kiem([x["khach_id"] for x in sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()["tao"]] == [k[1]["id"]],
         "khách mua đơn mới rồi lại 30+ ngày không mua -> nhắc lại")

    print("Luật nhắc: báo giá chưa thành đơn")
    b_cu = sa.post("/api/bao-gia", json={"khach_id": k[3]["id"], "ngay_tao": (hom_nay - timedelta(days=10)).isoformat(),
                                         "dong": [{"san_pham_id": sp2["id"], "so_luong": 1}]}).json()
    sa.post("/api/bao-gia", json={"khach_id": k[2]["id"], "ngay_tao": (hom_nay - timedelta(days=2)).isoformat(),
                                  "dong": [{"san_pham_id": sp2["id"], "so_luong": 1}]})
    lb = sa.post("/api/luat-nhac", json=dict(goc, ten="Báo giá 7 ngày", so_ngay=7, dieu_kien="bao_gia_chua_don", ten_viec="Chốt báo giá {{ten_khach}}")).json()["id"]
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lb}).json()
    kiem({x["khach_id"] for x in r["tao"]} == {k[3]["id"]} and r["tao"][0]["so_ngay"] == 10, "báo giá 10 ngày chưa thành đơn: k3 (k2 mới 2 ngày, k0 hôm nay)")
    don(k[3]["id"], sp2, bao_gia_id=b_cu["id"])
    kiem(sa.post("/api/luat-nhac/chay", json={"luat_id": lb}).json()["so_tao"] == 0, "báo giá đã thành đơn -> không nhắc")
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()
    kiem(all("chưa mua lại" in x["chu"] for x in r["tao"]), "chữ kết quả theo loại điều kiện")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
