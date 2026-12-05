"""Test Lượt 1E (05/12/2026): hành trình khách hàng — bố cục mặc định, số khách + % theo phạm vi xem, lưu bố cục
(chỉ người có quyền sửa Cài đặt CRM, kiểm hợp lệ, nhật ký), MQH mới tự vào "Chưa xếp", kéo thả không đổi dữ liệu khách.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1e.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1e_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhatKy, NhomQuyen, ThanhVien  # noqa: E402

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
        tah = mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        ids = {}
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        ids["tahico"] = tah.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    chuan_bi()
    qt, nv1, nv2 = vao("qt"), vao("nv1"), vao("nv2")
    gd = {g["ten"]: g["id"] for g in qt.get("/api/cau-hinh").json()["giai_doan"]}

    print("Bố cục mặc định")
    d = qt.get("/api/hanh-trinh").json()
    kiem([n["ten"] for n in d["nhom"]] == ["Tìm hiểu", "Nuôi dưỡng", "Đã mua", "Dừng"], "4 giai đoạn mặc định")
    tat_ca = [t["id"] for n in d["nhom"] for t in n["mqh"]]
    kiem(sorted(tat_ca) == sorted(gd.values()), "mọi mối quan hệ đều có thẻ, không trùng")
    kiem(d["tong"] == 0 and d["sua_duoc"], "chưa có khách; Admin sửa được")

    print("Số khách + % theo phạm vi xem")
    for i in range(3):
        nv1.post("/api/khach", json={"ten": f"A{i}", "sdt": f"091500000{i}"})
    k = nv2.post("/api/khach", json={"ten": "B", "sdt": "0915000009"}).json()
    nv2.post(f"/api/khach/{k['id']}/giai-doan", json={"giai_doan_id": gd["Khách hàng"]})
    nv1.post("/api/khach", json={"ten": "Hộp chờ", "kenh": [{"kenh": "facebook", "ma": "fb9"}]})
    d = qt.get("/api/hanh-trinh").json()
    so = {t["id"]: t for n in d["nhom"] for t in n["mqh"]}
    kiem(d["tong"] == 4, "Admin: 4 khách (không tính Hộp chờ)")
    kiem(so[gd["Mới tiếp nhận"]]["so"] == 3 and so[gd["Mới tiếp nhận"]]["phan_tram"] == 75.0, "Mới tiếp nhận 3 khách = 75%")
    kiem([n["so"] for n in d["nhom"]][:3] == [3, 0, 1], "tổng từng giai đoạn")
    d1 = nv1.get("/api/hanh-trinh").json()
    so1 = {t["id"]: t for n in d1["nhom"] for t in n["mqh"]}
    kiem(d1["tong"] == 3 and so1[gd["Khách hàng"]]["so"] == 0, "nhân viên chỉ đếm khách mình được xem")
    kiem(not d1["sua_duoc"], "nhân viên không sửa bố cục")

    print("Lưu bố cục")
    moi = [{"ten": "Mới", "mqh": [gd["Mới tiếp nhận"]]}, {"ten": "Đang chăm", "mqh": [gd["Khách hàng tiềm năng"], gd["Đang xác định nhu cầu"]]},
           {"ten": "Chốt", "mqh": [gd["Khách hàng"]]}]
    kiem(nv1.put("/api/hanh-trinh", json={"nhom": moi}).status_code == 403, "nhân viên lưu -> 403")
    kiem(qt.put("/api/hanh-trinh", json={"nhom": []}).status_code == 400, "không có giai đoạn -> 400")
    kiem(qt.put("/api/hanh-trinh", json={"nhom": [{"ten": " ", "mqh": []}]}).status_code == 400, "tên trống -> 400")
    kiem(qt.put("/api/hanh-trinh", json={"nhom": [{"ten": "x", "mqh": [gd["Khách hàng"]]}, {"ten": "y", "mqh": [gd["Khách hàng"]]}]}).status_code == 400,
         "1 MQH ở 2 giai đoạn -> 400")
    with db.phien() as s:
        from app.models import GiaiDoan
        gd_khac = s.scalar(select(GiaiDoan.id).where(GiaiDoan.cong_ty_id != s.scalar(select(GiaiDoan.cong_ty_id).where(GiaiDoan.id == gd["Khách hàng"]))))
    kiem(qt.put("/api/hanh-trinh", json={"nhom": [{"ten": "x", "mqh": [gd_khac]}]}).status_code == 400, "MQH công ty khác -> 400")
    kiem(qt.put("/api/hanh-trinh", json={"nhom": [{"ten": f"g{i}", "mqh": []} for i in range(21)]}).status_code == 400, "quá 20 giai đoạn -> 400")
    r = qt.put("/api/hanh-trinh", json={"nhom": moi})
    kiem(r.status_code == 200, "Admin lưu bố cục")
    d = qt.get("/api/hanh-trinh").json()
    kiem([n["ten"] for n in d["nhom"]] == ["Mới", "Đang chăm", "Chốt", "Chưa xếp"], "giữ thứ tự, MQH chưa xếp vào 'Chưa xếp'")
    kiem([t["id"] for t in d["nhom"][1]["mqh"]] == [gd["Khách hàng tiềm năng"], gd["Đang xác định nhu cầu"]], "giữ thứ tự thẻ trong giai đoạn")
    kiem(len(d["nhom"][3]["mqh"]) == 4, "4 MQH còn lại ở 'Chưa xếp'")
    kiem(nv1.get(f"/api/khach/{k['id']}").status_code in (403, 404) and qt.get(f"/api/khach/{k['id']}").json()["giai_doan_id"] == gd["Khách hàng"],
         "đổi bố cục không đổi dữ liệu / quyền xem khách")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "hanh_trinh")) is not None, "lưu bố cục có nhật ký")

    print("MQH mới / ẩn")
    r = qt.post("/api/cai-dat/giai_doan", json={"ten": "Đại lý tiềm năng", "mau": "#123456"})
    kiem(r.status_code == 200, "thêm MQH mới")
    d = qt.get("/api/hanh-trinh").json()
    kiem(any(t["id"] == r.json()["id"] for t in d["nhom"][-1]["mqh"]), "MQH mới tự vào 'Chưa xếp'")
    qt.put(f"/api/cai-dat/giai_doan/{gd['Thất bại']}", json={"an": True})
    d = qt.get("/api/hanh-trinh").json()
    kiem(all(t["id"] != gd["Thất bại"] for n in d["nhom"] for t in n["mqh"]), "MQH đã ẩn, không có khách -> không hiện thẻ")
    kiem(nv1.get("/api/hanh-trinh").json()["nhom"][0]["ten"] == "Mới", "nhân viên thấy bố cục chung của công ty")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
