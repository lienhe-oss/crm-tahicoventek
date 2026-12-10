"""KT: đăng nhập, phiên, cookie, khoá tài khoản, chiếm tài khoản qua công ty khác."""
import time
from khung import *

chuan_bi()
print("== Cookie / phiên")
c = TestClient(app, raise_server_exceptions=False); c.headers["X-CRM"] = "1"
r = c.post("/api/dang-nhap", json={"ten_dang_nhap": "nv1", "mat_khau": MK})
sc = r.headers.get("set-cookie", "")
print("   Set-Cookie:", sc.split("=")[0], "|", "; ".join(sc.split("; ")[1:]))
kiem("httponly" in sc.lower(), "cookie HttpOnly")
kiem("samesite=lax" in sc.lower(), "cookie SameSite=Lax")
kiem("secure" in sc.lower(), "cookie Secure (khi CRM_HTTPS=0 mặc định; máy chủ phải đặt =1)")

print("== CSRF")
c2 = TestClient(app, raise_server_exceptions=False)
c2.cookies.update(c.cookies)
r = c2.post("/api/khach", json={"ten": "x", "sdt": "0912345678"})
kiem(r.status_code == 403, "POST không có X-CRM bị chặn", r.status_code)
r = c2.post("/api/dang-xuat")
kiem(r.status_code == 403, "đăng xuất không có X-CRM bị chặn", r.status_code)
# phương thức lạ
r = c2.request("PATCH", "/api/khach/1", json={})
print("   PATCH không X-CRM ->", r.status_code)

print("== Đăng xuất huỷ phiên")
ck = c.cookies.get("crm_phien")
c.post("/api/dang-xuat")
c3 = TestClient(app, raise_server_exceptions=False); c3.headers["X-CRM"] = "1"; c3.cookies.set("crm_phien", ck)
kiem(c3.get("/api/toi").status_code == 401, "dùng lại cookie sau đăng xuất -> 401")

print("== Sai mật khẩu nhiều lần / khoá")
for i in range(6):
    r = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": "nv2", "mat_khau": "sai" + str(i)})
print("   lần 6 ->", r.status_code)
kiem(r.status_code == 429, "khoá sau 5 lần sai")
r = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": "nv2", "mat_khau": MK})
kiem(r.status_code == 429, "mật khẩu đúng vẫn bị khoá (đúng thiết kế)")
r = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": " NV2 ", "mat_khau": MK})
print("   ' NV2 ' (hoa + khoảng trắng) ->", r.status_code)
# bất kỳ ai khoá được tài khoản Admin -> DoS
for i in range(5):
    TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": "qt", "mat_khau": "doan" + str(i)})
r = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": "qt", "mat_khau": MK})
kiem(r.status_code != 429, "người lạ KHÔNG khoá được tài khoản Quản trị bằng 5 lần đoán sai", f"status={r.status_code}: Admin thật bị khoá 15 phút")

print("== Thời gian phản hồi (đoán tên đăng nhập có tồn tại)")
def do(ten, n=6):
    t = []
    for _ in range(n):
        cc = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})
        a = time.perf_counter(); cc.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": "saisai12345"}); t.append(time.perf_counter() - a)
        # tránh khoá
        from app import bao_mat; bao_mat._sai.clear()
    return sorted(t)[len(t) // 2]
ton, khong = do("kho"), do("khong_ton_tai_abc")
print(f"   trung vị: tên CÓ thật {ton*1000:.0f} ms, tên KHÔNG có {khong*1000:.0f} ms")
kiem(abs(ton - khong) < 0.3 * ton, "thời gian trả lời tên có / không có thật gần nhau", f"{ton*1000:.0f} vs {khong*1000:.0f} ms")

print("== Kiểu dữ liệu lạ ở đăng nhập")
for body in ({"ten_dang_nhap": None, "mat_khau": None}, {"ten_dang_nhap": ["a"], "mat_khau": {"x": 1}}, {"ten_dang_nhap": "a" * 100000, "mat_khau": "b" * 1000000}, {}):
    r = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json=body)
    kiem(r.status_code in (400, 401, 422), f"đăng nhập body lạ {str(body)[:40]} -> {r.status_code}")

print("== Nghỉ việc / bị khoá còn vào được không")
from app import bao_mat
bao_mat._sai.clear()
try:
    vao("nghi"); kiem(False, "nhân viên đã nghỉ việc (tv.dang_dung=False) đăng nhập được -> cần xem có thấy dữ liệu không")
except AssertionError as e:
    print("   nghỉ việc đăng nhập:", e)
c = vao("nghi") if False else None
tg = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})
r = tg.post("/api/dang-nhap", json={"ten_dang_nhap": "nghi", "mat_khau": MK})
print("   login nghỉ việc ->", r.status_code)
if r.status_code == 200:
    for u in ("/api/toi", "/api/khach", "/api/cau-hinh", "/api/cong-viec", "/api/don-hang", "/api/thong-bao", "/api/trang-chu"):
        rr = tg.get(u); print("   ", u, rr.status_code, rr.text[:80])

print("== Đổi mật khẩu có huỷ phiên cũ không")
a = vao("tn"); b = vao("tn")
r = a.post("/api/doi-mat-khau", json={"mat_khau_cu": MK, "mat_khau_moi": "moimoimoi99"})
print("   đổi mk ->", r.status_code)
kiem(b.get("/api/toi").status_code == 401, "phiên khác của cùng người bị huỷ sau khi đổi mật khẩu", b.get("/api/toi").status_code)
r = a.post("/api/doi-mat-khau", json={"mat_khau_cu": "moimoimoi99", "mat_khau_moi": 12345678})
print("   mk mới kiểu số ->", r.status_code)
tong_ket()
