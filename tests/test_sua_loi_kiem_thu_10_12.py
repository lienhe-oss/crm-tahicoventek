"""10/12/2026 — test cho 2 lỗi nặng do phiên kiểm thử độc lập tìm ra (BAO_CAO_KIEM_THU.md):
  KT-01: Quản trị công ty này không được đổi mật khẩu / họ tên / email / SĐT của người còn làm ở công ty kia.
  KT-07: nhiều người thu tiền / duyệt cùng lúc cho 1 đơn -> chỉ 1 lần thành công (chỉ có nghĩa trên PostgreSQL:
         chạy với CRM_PG_THU=postgresql+psycopg://crm@127.0.0.1:55432 python tests\\test_chay_tat_ca.py ; trên SQLite phần này bỏ qua).
Dùng khung tests/kiem_thu/khung.py (CSDL tạm)."""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kiem_thu"))
from khung import *  # noqa: E402

chuan_bi()
qt, tq = vao("qt"), vao("tahq")
ch = qt.get("/api/cau-hinh").json()
nhom = next(x["id"] for x in ch["nhom_quyen"] if x["ten"] == "Chỉ xem")
nhom2 = next(x["id"] for x in ch["nhom_quyen"] if x["ten"] == "Kho")
bp = ch["bo_phan"][0]["id"]

print("== KT-01: người 2 công ty")
r = qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "tahnv", "nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "Nhân viên"})
kiem(r.status_code == 200, "Admin VENTEK vẫn thêm được người đã có ở TAHICO vào công ty mình (tính năng 1 người 2 công ty)", r.text[:100])
uid = r.json()["id"]
for truong, gia_tri in (("mat_khau", "hacked12345"), ("email", "ke.gian@example.com"), ("di_dong", "0911222333"), ("ten", "Bị Đổi"), ("gioi_tinh", "nu")):
    r = qt.put(f"/api/nguoi-dung/{uid}", json={truong: gia_tri})
    kiem(r.status_code == 403, f"Admin VENTEK KHÔNG đổi được {truong} của người còn làm ở TAHICO", f"{r.status_code} {r.text[:80]}")
c = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})
kiem(c.post("/api/dang-nhap", json={"ten_dang_nhap": "tahnv", "mat_khau": "hacked12345"}).status_code != 200, "mật khẩu do Admin VENTEK đặt không đăng nhập được")
kiem(c.post("/api/dang-nhap", json={"ten_dang_nhap": "tahnv", "mat_khau": MK}).status_code == 200, "người đó vẫn đăng nhập bằng mật khẩu cũ")
r = qt.put(f"/api/nguoi-dung/{uid}", json={"nhom_quyen_id": nhom2, "chuc_vu": "Thủ kho", "may_le": "123"})
kiem(r.status_code == 200, "vẫn sửa được phần của công ty mình (nhóm quyền, chức vụ, máy lẻ)", f"{r.status_code} {r.text[:80]}")
cu = next(x for x in qt.get("/api/cau-hinh").json()["nguoi_dung"] if x["id"] == uid)
r = qt.put(f"/api/nguoi-dung/{uid}", json={"email": cu.get("email") or "", "di_dong": cu.get("di_dong") or "",
                                           "chuc_vu": "Thủ kho", "mat_khau": ""})
kiem(r.status_code == 200, "giao diện gửi lại nguyên form (giá trị không đổi, mật khẩu rỗng) vẫn lưu được", f"{r.status_code} {r.text[:120]}")
r = tq.put(f"/api/nguoi-dung/{IDS['tahnv']}", json={"email": "chinh.chu@example.com"})  # Admin TAHICO sửa người chỉ ở TAHICO + đã được VENTEK kéo vào
kiem(r.status_code == 403, "kể cả Admin công ty gốc, khi người còn làm ở công ty khác thì chỉ chính họ đổi họ tên / email", f"{r.status_code}")
c2 = vao("tahnv")
r = c2.post("/api/doi-mat-khau", json={"mat_khau_cu": MK, "mat_khau_moi": "matkhaumoi456"})
kiem(r.status_code == 200, "chính người đó tự đổi mật khẩu được", f"{r.status_code} {r.text[:80]}")
r = qt.put(f"/api/nguoi-dung/{IDS['kt']}", json={"mat_khau": "doimk123456"})
kiem(r.status_code == 200, "người CHỈ ở VENTEK thì Admin VENTEK vẫn đặt lại mật khẩu được", f"{r.status_code} {r.text[:80]}")

print("== KT-07: đua thu tiền / duyệt (PostgreSQL)")
with db.phien() as s:
    pg = s.bind.dialect.name == "postgresql"
if not pg:
    print("   (SQLite tự khoá cả CSDL — bỏ qua, chạy với CRM_PG_THU để thử thật)")
else:
    nguon, htt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][0]["id"]
    K = qt.post("/api/khach", json={"ten": "Khách đua", "sdt": "0911777002"}).json()["id"]

    def dong_thoi(ham, n=8):
        cho, kq = threading.Barrier(n), [None] * n

        def chay(i):
            cho.wait()
            kq[i] = ham(i)
        ts = [threading.Thread(target=chay, args=(i,)) for i in range(n)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        return kq
    loi = 0
    for _ in range(3):
        d = qt.post("/api/don-hang", json={"khach_id": K, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1000000}]}).json()
        cl = [vao("qt") for _ in range(8)]
        kd = dong_thoi(lambda i: cl[i].post(f"/api/don-hang/{d['id']}/duyet").status_code)
        kt = dong_thoi(lambda i: cl[i].post(f"/api/don-hang/{d['id']}/thu", json={"so_tien": 1000000}).status_code)
        j = qt.get(f"/api/don-hang/{d['id']}").json()
        if kd.count(200) != 1 or kt.count(200) != 1 or j["da_thu"] != 1000000 or 500 in kd + kt:
            loi += 1
            print("   vòng lỗi:", kd, kt, j["da_thu"])
    kiem(loi == 0, "8 người duyệt / thu cùng lúc: chỉ 1 lần thành công, đã thu = tổng", f"{loi}/3 vòng lỗi")
tong_ket()
sys.exit(1 if any(not ok for ok, _ in KET_QUA) else 0)
