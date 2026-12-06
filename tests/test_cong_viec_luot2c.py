"""Test Lượt 2C (06/12/2026): Timeline công việc (nhóm Quá hạn / Hôm nay / Sắp tới / Hoàn thành + bộ lọc) + Dashboard.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2c.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2c_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []
VN = timezone(timedelta(hours=7))


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    ids = {}
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("kho", "Kho", "KHO - VẬN"),
                                 ("mk", "Marketing", "P. MARKETING")):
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


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat()


def main():
    ids = chuan_bi()
    qt, nv1, nv2, kho, mk = vao("qt"), vao("nv1"), vao("nv2"), vao("kho"), vao("mk")
    ch = qt.get("/api/cau-hinh").json()
    loai = {x["ten"]: x["id"] for x in ch["loai_cong_viec"]}
    bp = {x["ten"]: x["id"] for x in ch["bo_phan"]}
    nay = datetime.now(timezone.utc)
    mai_9h = datetime.combine(datetime.now(VN).date() + timedelta(days=1), datetime.min.time(), VN).replace(hour=9)

    k1 = nv1.post("/api/khach", json={"ten": "Tiệm Rửa Xe Hoà", "sdt": "0918100001", "nhom_id": ch["nhom"][1]["id"],
                                      "nguon_ids": [ch["nguon"][2]["id"]]}).json()
    k2 = nv1.post("/api/khach", json={"ten": "Garage Phú", "sdt": "0918100002"}).json()
    tao = lambda c, **d: c.post("/api/cong-viec", json=d).json()  # noqa: E731
    qh = tao(nv1, ten="Gọi tiệm Hoà (quá hạn)", bat_dau=iso(nay - timedelta(hours=3)), ket_thuc=iso(nay - timedelta(hours=1)),
             khach=[k1["id"]], loai_id=loai["Gọi điện"], muc_do="khan_cap")
    hn = tao(nv1, ten="Gửi báo giá Garage Phú (hôm nay)", bat_dau=iso(nay), ket_thuc=iso(nay + timedelta(minutes=30)),
             khach=[k2["id"]], loai_id=loai["Gửi báo giá"])
    st = tao(nv1, ten="Gặp tiệm Hoà ngày mai (sắp tới)", bat_dau=iso(mai_9h), ket_thuc=iso(mai_9h + timedelta(hours=1)),
             khach=[k1["id"]], loai_id=loai["Gặp khách"], muc_do="thap")
    xg = tao(nv1, ten="Việc đã xong", nguoi_lam_id=ids["nv2"])
    nv2.post(f"/api/cong-viec/{xg['id']}/trang-thai", json={"trang_thai": "cho_xac_nhan"})
    nv1.post(f"/api/cong-viec/{xg['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5})
    hy = tao(nv1, ten="Việc huỷ")
    nv1.post(f"/api/cong-viec/{hy['id']}/trang-thai", json={"trang_thai": "huy", "ly_do": "trùng"})
    vk = tao(nv1, ten="Nhờ kho soạn hàng tiệm Hoà", nguoi_lam_id=ids["kho"], khach=[k1["id"]])

    print("Nhóm Timeline")
    t = nv1.get("/api/cong-viec/timeline").json()
    kiem(t["dem"] == {"qua_han": 1, "hom_nay": 2, "sap_toi": 1, "hoan_thanh": 1, "huy": 1}, f"đếm nhóm (được: {t['dem']})")
    kiem([x["id"] for x in t["nhom"]["qua_han"]] == [qh["id"]] and t["nhom"]["qua_han"][0]["cham"], "Quá hạn: việc quá giờ kết thúc, có cờ chậm")
    kiem(hn["id"] in [x["id"] for x in t["nhom"]["hom_nay"]] and st["id"] not in [x["id"] for x in t["nhom"]["hom_nay"]], "Hôm nay / Sắp tới tách đúng")
    kiem([x["id"] for x in t["nhom"]["hoan_thanh"]] == [xg["id"]], "Hoàn thành")
    t2 = nv1.get("/api/cong-viec/timeline?cua_toi=true").json()
    kiem(t2["dem"]["hom_nay"] == 1 and t2["dem"]["hoan_thanh"] == 0, "Của tôi: chỉ việc mình làm")
    kiem(kho.get("/api/cong-viec/timeline").json()["dem"]["hom_nay"] == 1, "kho chỉ thấy việc mình được giao")
    d = nv1.get("/api/cong-viec?nhom=qua_han").json()
    kiem(d["tong"] == 1 and d["viec"][0]["id"] == qh["id"], "Xem thêm 1 nhóm (danh sách theo nhóm, có phân trang)")
    kiem(nv1.get("/api/cong-viec?nhom=bay").status_code == 400, "nhóm lạ -> 400")

    print("Bộ lọc")
    dem = lambda c, qs: c.get("/api/cong-viec?" + qs).json()["tong"]  # noqa: E731
    kiem(dem(nv1, f"loai_id={loai['Gọi điện']}") == 1, "lọc loại công việc")
    kiem(dem(nv1, "muc_do=khan_cap") == 1 and nv1.get("/api/cong-viec?muc_do=x").status_code == 400, "lọc mức độ (+ giá trị lạ 400)")
    kiem(dem(nv1, "trang_thai=cham") == 1 and dem(nv1, "trang_thai=huy") == 1 and dem(nv1, "trang_thai=xong") == 1, "lọc trạng thái (+ Chậm tiến độ)")
    kiem(nv1.get("/api/cong-viec?trang_thai=x").status_code == 400, "trạng thái lạ -> 400")
    kiem(dem(nv1, "sao=5") == 1, "lọc số sao")
    kiem(dem(nv1, f"nguoi_lam_id={ids['kho']}") == 1 and dem(nv1, f"nguoi_giao_id={ids['nv1']}") == 6, "lọc người làm / người giao")
    kiem(dem(nv1, f"bo_phan_id={bp['Team Bán lẻ']}") == 5 and dem(nv1, f"bo_phan_id={bp['KHO - VẬN']}") == 1, "lọc phòng ban của người làm")
    kiem(dem(qt, f"bo_phan_id={bp['P. KINH DOANH']}") == 5, "lọc phòng cha gồm cả phòng con")
    kiem(dem(nv1, "ma=" + qh["ma"][-6:]) == 1, "lọc mã công việc")
    kiem(dem(nv1, "tg=hom_nay&tg_truong=thuc_hien") >= 4 and dem(nv1, "tg=hom_nay&tg_truong=tao") == 6, "lọc thời gian thực hiện / ngày tạo")
    ngay_mai = (datetime.now(VN).date() + timedelta(days=1)).isoformat()
    kiem(dem(nv1, f"tg=khoang&tu={ngay_mai}&den={ngay_mai}") == 1, "lọc khoảng ngày (ngày mai -> 1 việc sắp tới)")
    kiem(nv1.get("/api/cong-viec?tg=x").status_code == 400 and nv1.get("/api/cong-viec?tg=hom_nay&tg_truong=x").status_code == 400, "thời gian lạ -> 400")
    kiem(dem(nv1, "khach_q=Hoà") == 3 and dem(nv1, "khach_q=0918100002") == 1, "lọc theo tên / SĐT khách")
    kiem(dem(nv1, f"khach_nhom_id={ch['nhom'][1]['id']}") == 3, "lọc theo nhóm khách")
    kiem(dem(nv1, f"khach_nguon_id={ch['nguon'][2]['id']}") == 3, "lọc theo nguồn khách")
    kiem(dem(nv1, f"khach_giai_doan_id={k1['giai_doan_id']}") == 4, "lọc theo mối quan hệ khách")
    kiem(dem(kho, "khach_q=Hoà") == 0 and dem(kho, "") == 1, "kho (không xem được khách) lọc theo khách không ra gì")
    kiem(mk.get("/api/cong-viec?khach_q=Hoà").status_code == 403, "nhóm không có quyền khách -> không lọc theo khách")
    kiem(nv1.get("/api/cong-viec?loai_id=abc").status_code == 400, "số lạ -> 400")
    kiem(dem(nv1, f"q=Garage&loai_id={loai['Gửi báo giá']}&cua_toi=true") == 1, "kết hợp nhiều bộ lọc")
    kiem(nv1.get(f"/api/cong-viec/timeline?loai_id={loai['Gặp khách']}").json()["dem"] == {"qua_han": 0, "hom_nay": 0, "sap_toi": 1, "hoan_thanh": 0, "huy": 0},
         "Timeline áp bộ lọc vào mọi nhóm")

    print("Dòng: tiến độ, trao đổi, việc con")
    nv1.post(f"/api/cong-viec/{hn['id']}/trao-doi", json={"noi_dung": "Đã gửi Zalo"})
    c1 = tao(nv1, ten="Con 1", cha_id=hn["id"])
    tao(nv1, ten="Con 2", cha_id=hn["id"])
    nv1.post(f"/api/cong-viec/{c1['id']}/trang-thai", json={"trang_thai": "xong"})
    r = {x["id"]: x for x in nv1.get("/api/cong-viec?so_dong=100").json()["viec"]}
    kiem(r[hn["id"]]["so_trao_doi"] == 1 and r[hn["id"]]["so_con"] == 2, "đếm trao đổi + việc con")
    kiem(r[hn["id"]]["tien_do"] == 50, "tiến độ theo việc con (1/2 = 50%)")
    kiem(r[xg["id"]]["tien_do"] == 100 and r[qh["id"]]["tien_do"] == 0, "tiến độ theo trạng thái (xong 100, mới 0)")
    kho.post(f"/api/cong-viec/{vk['id']}/trang-thai", json={"trang_thai": "cho_xac_nhan"})
    kiem({x["id"]: x for x in nv1.get("/api/cong-viec?so_dong=100").json()["viec"]}[vk["id"]]["tien_do"] == 90, "Chờ xác nhận = 90%")

    print("Dashboard")
    tq = nv1.get("/api/cong-viec/tong-quan").json()
    kiem(tq["cua_toi"]["qua_han"]["dem"] == 1 and tq["cua_toi"]["sap_toi"]["dem"] == 1, "việc của tôi: quá hạn + sắp tới (7 ngày)")
    kiem(tq["cua_toi"]["hoan_thanh"]["dem"] == 1, "việc của tôi: hoàn thành 7 ngày (Con 1)")
    kiem(tq["so"]["cho_toi_xac_nhan"] == 1, "số việc chờ tôi xác nhận (việc kho báo xong)")
    kiem(tq["so"]["qua_han"] == 1 and tq["so"]["xong_7_ngay"] == 2, "số quá hạn / hoàn thành 7 ngày (trong phạm vi xem)")
    kiem(len(tq["lich"]) == 7 and tq["lich"][0]["ngay"] == datetime.now(VN).date().isoformat(), "lịch 7 ngày bắt đầu hôm nay")
    kiem(any(x["id"] == st["id"] for x in tq["lich"][1]["viec"]) and not any(x["id"] == st["id"] for x in tq["lich"][0]["viec"]),
         "việc ngày mai nằm ở ô ngày mai")
    kiem(any(x["id"] == hn["id"] for x in tq["lich"][0]["viec"]), "việc hôm nay nằm ở ô hôm nay")
    kiem(not any(x["id"] == vk["id"] for d in tq["lich"] for x in d["viec"]), "lịch chỉ việc mình làm")
    kiem(mk.get("/api/cong-viec/tong-quan").status_code == 200 and mk.get("/api/cong-viec/tong-quan").json()["so"]["dang_mo"] == 0,
         "nhóm khác: dashboard rỗng, không lỗi")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
