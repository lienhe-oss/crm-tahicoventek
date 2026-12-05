"""Test Lượt 1 (05/12/2026): ô mới của khách, nhiều nguồn + nguồn đầu tiên cố định, người liên hệ, chống trùng SĐT / email / MST,
định nghĩa dữ liệu (trường hệ thống + 10 dạng trường riêng), mô hình hoạt động, số ngày đừng quên.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1_")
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
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    qt, nv1, nv2 = vao("qt"), vao("nv1"), vao("nv2")
    ch = qt.get("/api/cau-hinh").json()
    nguon = {x["ten"]: x["id"] for x in ch["nguon"]}
    gd = {x["ten"]: x for x in ch["giai_doan"]}
    mh = {x["ten"]: x["id"] for x in ch["mo_hinh"]}

    print("Danh mục mặc định")
    kiem(gd["Mới tiếp nhận"]["so_ngay_dung_quen"] == 3 and gd["Khách hàng"]["so_ngay_dung_quen"] == 90, "số ngày đừng quên mặc định")
    kiem(gd["Ngoài tệp mục tiêu"]["can_ly_do"] and gd["Dữ liệu không hợp lệ"]["can_ly_do"], "Ngoài tệp / Không hợp lệ bắt buộc lý do")
    kiem(list(mh) == ["Cá nhân", "Tiệm / cửa hàng", "Doanh nghiệp", "Đại lý"], "mô hình hoạt động mặc định")
    kiem(ch["cau_hinh_truong"]["ten"]["bat_buoc"] and not ch["cau_hinh_truong"]["dia_chi"]["bat_buoc"],
         "trường hệ thống: Tên bắt buộc, Địa chỉ không bắt buộc")

    print("Tạo khách đủ ô mới")
    fb, zl, tt = nguon["Facebook / Fanpage"], nguon["Zalo OA"], nguon["TikTok"]
    r = nv1.post("/api/khach", json={
        "ten": "Garage Minh Phát", "sdt": "0912000001", "gioi_tinh": "nam", "ngay_sinh": "1985-03-02", "ma_so_thue": "0312345678",
        "quoc_gia": "Việt Nam", "tinh": "TP. Hồ Chí Minh", "phuong_xa": "Phường Bến Thành", "mo_hinh_id": mh["Tiệm / cửa hàng"],
        "email": "minhphat@vidu.vn", "nguon_ids": [fb, zl],
        "lien_he": [{"danh_xung": "Anh", "ten": "Phát", "chuc_vu": "Chủ", "sdt": "+84 912 000 002", "chinh": True},
                    {"ten": "Kế toán Lan", "email": "lan@vidu.vn", "nhan_email": True}, {"ten": "", "sdt": ""}]})
    kiem(r.status_code == 200, "tạo khách đủ ô: " + (r.text[:200] if r.status_code != 200 else ""))
    a = nv1.get(f"/api/khach/{r.json()['id']}").json()
    kiem(a["nguon_id"] == fb and a["nguon_ids"] == [fb, zl], "nguồn đầu tiên = Facebook, 2 nguồn")
    kiem(len(a["lien_he"]) == 2 and a["lien_he"][0]["sdt"] == "0912000002" and a["lien_he"][0]["chinh"],
         "2 người liên hệ (bỏ dòng trống), SĐT chuẩn hoá, liên hệ chính")
    kiem(a["ma_so_thue"] == "0312345678" and a["ngay_sinh"] == "1985-03-02" and a["phuong_xa"] == "Phường Bến Thành", "lưu MST / sinh nhật / phường")
    r = nv1.put(f"/api/khach/{a['id']}", json={"nguon_ids": [tt]})
    kiem(r.status_code == 200 and r.json()["nguon_ids"] == [fb, tt] and r.json()["nguon_id"] == fb,
         "sửa nguồn: nguồn đầu tiên KHÔNG bị ghi đè")
    kiem(nv1.get("/api/khach", params={"nguon_id": tt}).json()["tong"] == 1, "lọc theo nguồn thứ 2 vẫn ra khách")
    kiem(nv1.get("/api/khach", params={"q": "0312345678"}).json()["tong"] == 1, "tìm theo mã số thuế")
    kiem(nv1.get("/api/khach", params={"q": "0912000002"}).json()["tong"] == 1, "tìm theo SĐT người liên hệ")

    print("Chống trùng")
    def tao(c, **d):
        return c.post("/api/khach", json=dict({"ten": "Thử"}, **d))
    r = tao(nv2, sdt="0912000002")
    kiem(r.status_code == 409 and "người liên hệ" in r.json()["detail"]["loi"] and r.json()["detail"]["ten"] is None,
         "SĐT trùng SĐT người liên hệ khách khác -> 409, không lộ tên")
    r = tao(nv2, sdt="0912000099", lien_he=[{"ten": "x", "sdt": "0912000001"}])
    kiem(r.status_code == 409, "SĐT người liên hệ trùng SĐT khách khác -> 409")
    kiem(tao(nv2, sdt="0912000099", email="MINHPHAT@vidu.vn").status_code == 409, "email trùng (không phân biệt hoa thường) -> 409")
    r = tao(nv2, sdt="0912000099", ma_so_thue="0312345678")
    kiem(r.status_code == 409 and r.json()["detail"]["loi"] == "Mã số thuế này đã có khách.", "MST trùng -> 409")
    kiem(tao(nv2, sdt="0912000099", ma_so_thue="12345").status_code == 400, "MST sai dạng -> 400")
    kiem(tao(nv2, sdt="0912000099", email="abc").status_code == 400, "email sai -> 400")
    kiem(tao(nv2, sdt="0912000099", lien_he=[{"ten": "y", "sdt": "0912000099"}]).status_code == 400, "SĐT lặp trong cùng form -> 400")
    kiem(tao(nv2, sdt="0912000099", lien_he=[{"ten": "a", "chinh": True}, {"ten": "b", "chinh": True}]).status_code == 400,
         "2 liên hệ chính -> 400")
    r = tao(nv2, sdt="0912000099", ma_so_thue="0312345678-001")
    b = r.json()
    kiem(r.status_code == 200 and nv2.get(f"/api/khach/{b['id']}").json()["ma_so_thue"] == "0312345678-001", "MST chi nhánh dạng 10-3 hợp lệ")
    kiem(nv2.put(f"/api/khach/{b['id']}", json={"lien_he": [{"ten": "z", "sdt": "0912000001"}]}).status_code == 409,
         "sửa: thêm liên hệ trùng SĐT khách khác -> 409")
    kiem(nv1.put(f"/api/khach/{a['id']}", json={"ten": "Garage Minh Phát 2"}).status_code == 200,
         "sửa khách không đụng ô trùng -> không báo trùng chính mình")

    print("Người giới thiệu")
    kiem(nv1.put(f"/api/khach/{a['id']}", json={"gioi_thieu_khach_id": a["id"]}).status_code == 400, "không tự giới thiệu chính mình")
    r = nv2.put(f"/api/khach/{b['id']}", json={"gioi_thieu_khach_id": a["id"]})
    kiem(r.status_code == 200 and r.json()["gioi_thieu_khach"]["ten"] is None and r.json()["gioi_thieu_khach"]["ma_kh"],
         "giới thiệu bởi khách nv2 không xem được -> chỉ hiện mã KH")
    r = nv2.put(f"/api/khach/{b['id']}", json={"gioi_thieu_nguoi_id": ids["nv1"]})
    kiem(r.status_code == 200 and r.json()["gioi_thieu_nguoi_id"] == ids["nv1"] and r.json()["gioi_thieu_khach_id"] is None,
         "đổi sang người dùng giới thiệu -> bỏ khách giới thiệu")

    print("Định nghĩa dữ liệu")
    kiem(nv1.put("/api/cau-hinh-truong", json={"dia_chi": {"bat_buoc": True}}).status_code == 403, "nhân viên không sửa định nghĩa dữ liệu")
    kiem(qt.put("/api/cau-hinh-truong", json={"dia_chi": {"bat_buoc": True, "an": True}}).status_code == 400, "ẩn + bắt buộc -> 400")
    kiem(qt.put("/api/cau-hinh-truong", json={"khong_co": {}}).status_code == 400, "trường lạ -> 400")
    r = qt.put("/api/cau-hinh-truong", json={"dia_chi": {"bat_buoc": True, "ten": "Địa chỉ giao hàng"}, "ten": {"bat_buoc": False}})
    kiem(r.status_code == 200 and r.json()["dia_chi"]["ten"] == "Địa chỉ giao hàng" and r.json()["ten"]["bat_buoc"],
         "đổi tên + bắt buộc; Tên luôn bắt buộc")
    r = tao(nv1, sdt="0912000010")
    kiem(r.status_code == 400 and "Địa chỉ giao hàng" in r.json()["detail"], "trường hệ thống bắt buộc -> thiếu báo đúng tên mới")
    kiem(tao(nv1, sdt="0912000010", dia_chi="1 Lê Lợi").status_code == 200, "có địa chỉ -> tạo được")
    kiem(nv1.post("/api/khach", json={"ten": "FB", "kenh": [{"kenh": "facebook", "ma": "fb1"}]}).status_code == 200,
         "Hộp chờ không bắt buộc trường hệ thống")
    qt.put("/api/cau-hinh-truong", json={"dia_chi": {"bat_buoc": False}, "nguon_ids": {"bat_buoc": True}})
    kiem(tao(nv1, sdt="0912000011").status_code == 400 and tao(nv1, sdt="0912000011", nguon_ids=[fb]).status_code == 200,
         "Nguồn bắt buộc")
    qt.put("/api/cau-hinh-truong", json={"nguon_ids": {"bat_buoc": False}})

    print("Trường riêng 10 dạng")
    kiem(qt.post("/api/cai-dat/truong_rieng", json={"ten": "Loại xe", "kieu": "chon_1", "lua_chon": []}).status_code == 400,
         "kiểu chọn không có lựa chọn -> 400")
    for ten, kieu in (("Đã ghé tiệm", "hop_tich"), ("Link Facebook", "lien_ket"), ("Hẹn gọi lúc", "ngay_gio"), ("Lưu ý", "nhan")):
        r = qt.post("/api/cai-dat/truong_rieng", json={"ten": ten, "kieu": kieu, "do_rong": 9, "an_khi_them": kieu == "nhan"})
        kiem(r.status_code == 200 and r.json()["do_rong"] == 5, f"tạo trường {kieu} (độ rộng chặn tối đa 5)")
    kiem(tao(nv1, sdt="0912000012", truong_rieng={"link_facebook": "facebook.com/x"}).status_code == 400, "link không có http -> 400")
    r = tao(nv1, sdt="0912000012", truong_rieng={"link_facebook": "https://facebook.com/x", "da_ghe_tiem": "true",
                                                  "hen_goi_luc": "2026-12-06T09:30", "luu_y": "bỏ"})
    tr = r.json().get("truong_rieng", {}) if r.status_code == 200 else {}
    kiem(tr.get("da_ghe_tiem") is True and tr.get("hen_goi_luc") == "2026-12-06T09:30" and "luu_y" not in tr,
         "ô tích -> đúng / sai, ngày giờ, nhãn không lưu giá trị")

    print("Danh mục")
    r = qt.put(f"/api/cai-dat/giai_doan/{gd['Khách hàng']['id']}", json={"so_ngay_dung_quen": "45"})
    kiem(r.status_code == 200 and r.json()["so_ngay_dung_quen"] == 45, "sửa số ngày đừng quên")
    kiem(qt.put(f"/api/cai-dat/giai_doan/{gd['Khách hàng']['id']}", json={"so_ngay_dung_quen": "abc"}).status_code == 400, "số ngày sai -> 400")
    kiem(nv1.post(f"/api/khach/{a['id']}/giai-doan", json={"giai_doan_id": gd["Ngoài tệp mục tiêu"]["id"]}).status_code == 400,
         "Ngoài tệp không lý do -> 400")
    con = qt.post("/api/cai-dat/nguon", json={"ten": "Facebook Ads", "cha_id": fb}).json()
    kiem(con["cha_id"] == fb, "nguồn con")
    kiem(qt.put(f"/api/cai-dat/nguon/{fb}", json={"cha_id": con["id"]}).status_code == 400, "không chọn nguồn con làm cha")
    kiem(qt.delete(f"/api/cai-dat/mo_hinh/{mh['Tiệm / cửa hàng']}").json().get("an") is True, "mô hình đang dùng -> chỉ ẩn")
    kiem(qt.delete(f"/api/cai-dat/nguon/{tt}").json().get("an") is True, "nguồn chỉ dùng ở vị trí thứ 2 vẫn tính đang dùng -> ẩn")

    print("Gộp")
    c = tao(qt, sdt="0912000020", nguon_ids=[nguon["Website"]], lien_he=[{"ten": "Người C", "sdt": "0912000021"}]).json()
    r = qt.post(f"/api/khach/{a['id']}/gop", json={"bo_id": c["id"]})
    kiem(r.status_code == 200 and nguon["Website"] in r.json()["nguon_ids"] and r.json()["nguon_id"] == fb
         and any(x["ten"] == "Người C" and not x["chinh"] for x in r.json()["lien_he"]),
         "gộp: nguồn + người liên hệ chuyển sang, nguồn đầu tiên giữ nguyên")

    print("Ghi xong rồi mới trả lời")
    src = (Path(__file__).resolve().parent.parent / "app" / "main.py").read_text(encoding="utf-8")
    kiem("Depends(phien_db)" not in src and src.count('Depends(phien_db, scope="function")') > 10,
         "mọi API commit trước khi trả lời (scope=function)")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
