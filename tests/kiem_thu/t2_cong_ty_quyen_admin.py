"""KT: công ty VENTEK <-> TAHICO, leo thang quyền, chiếm tài khoản."""
from khung import *
chuan_bi()
qt, tq, nv1, tn, sa = vao("qt"), vao("tahq"), vao("nv1"), vao("tn"), vao("sa")

print("== A. Admin VENTEK 'thêm' tên đăng nhập đã có ở TAHICO rồi đổi mật khẩu -> chiếm tài khoản TAHICO?")
ch = qt.get("/api/cau-hinh").json()
nhom_nv = next(x["id"] for x in ch["nhom_quyen"] if x["ten"] == "Chỉ xem")
bp = ch["bo_phan"][0]["id"]
r = qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "tahq", "nhom_quyen_id": nhom_nv, "bo_phan_id": bp, "chuc_vu": "Nhân viên"})
print("   thêm 'tq' (Admin TAHICO) vào VENTEK ->", r.status_code, r.text[:150])
kiem(r.status_code != 200, "Admin VENTEK KHÔNG thêm được người của công ty khác bằng tên đăng nhập", f"{r.status_code}")
if r.status_code == 200:
    uid = r.json()["id"]
    r2 = qt.put(f"/api/nguoi-dung/{uid}", json={"mat_khau": "hacked12345"})
    print("   đổi mật khẩu 'tq' ->", r2.status_code)
    r3 = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}).post("/api/dang-nhap", json={"ten_dang_nhap": "tahq", "mat_khau": "hacked12345"})
    kiem(r3.status_code != 200, "đăng nhập được vào Admin TAHICO bằng mật khẩu do Admin VENTEK đặt", r3.status_code)
    if r3.status_code == 200:
        t = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}); t.cookies.update(r3.cookies)
        print("   đã vào TAHICO với tư cách tq:", t.get("/api/toi").json().get("cong_ty"))

print("== B. Phát hiện tên đăng nhập công ty khác (dò)")
r = qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "khong_co_ai_ten_nay", "nhom_quyen_id": nhom_nv, "bo_phan_id": bp, "chuc_vu": "NV"})
print("   tên chưa có ->", r.status_code, r.json().get("detail"))

print("== C. Nhân viên gọi API quản trị")
cases = [("GET", "/api/thung-rac", None), ("POST", "/api/nguoi-dung", {"ten_dang_nhap": "hack1", "nhom_quyen_id": nhom_nv, "bo_phan_id": bp, "chuc_vu": "NV", "ho_dem": "A", "ten": "B", "gioi_tinh": "nam", "mat_khau": "abcdefgh1"}),
         ("PUT", f"/api/nguoi-dung/{IDS['qt']}", {"mat_khau": "hacked12345"}), ("POST", f"/api/nguoi-dung/{IDS['kho']}/nghi-viec", {}),
         ("POST", "/api/nhom-quyen", {"ten": "x", "quyen": {"khach_hang": ["truy_cap"]}}), ("PUT", "/api/quy-tac-ma", {"tien_to_ma_kh": "HK"}),
         ("PUT", "/api/cau-hinh-truong", {"ten": {"ten": "x"}}), ("POST", "/api/cai-dat/nguon", {"ten": "hack"}),
         ("GET", f"/api/nguoi-dung/{IDS['qt']}/so-khach", None), ("GET", "/api/cong-noi", None), ("PUT", "/api/cong-noi/chatwoot", {"bat": True}),
         ("POST", "/api/cong-noi/chatwoot/ma-moi", {}), ("POST", "/api/thu-hoi/chay", {"chay_thu": False}), ("PUT", "/api/thu-hoi", {"bat": True}),
         ("PUT", "/api/hanh-trinh", {}), ("POST", "/api/luat-nhac", {"ten": "x"}), ("PUT", "/api/quy-trinh-ban", {}), ("POST", "/api/phap-nhan", {"ten": "x"}),
         ("PUT", "/api/muc-tieu", {}), ("PUT", "/api/luat-mqh", {}), ("GET", "/api/khach/xuat", None), ("GET", "/api/san-pham/xuat", None),
         ("POST", "/api/khach/nhap", None), ("GET", "/api/bao-cao/nhan-vien/xuat", None), ("GET", "/api/bao-cao/san-pham/xuat", None),
         ("GET", "/api/bao-cao/telesales/xuat", None), ("GET", "/api/bao-cao/phong-ban", None), ("GET", "/api/bao-cao/khach-hang", None),
         ("GET", "/api/ban-hang/xep-hang", None), ("GET", "/api/hang-loat", None), ("GET", "/api/thu-hoi", None), ("GET", "/api/hanh-trinh", None), ("GET", "/api/luat-nhac", None)]
for pt, url, body in cases:
    kw = {"json": body} if body is not None else {}
    if url.endswith("/khach/nhap"):
        kw = {"files": {"tep": ("a.xlsx", b"x")}}
    r = getattr(nv1, pt.lower())(url, **kw)
    print(f"   nv1 {pt:5} {url:50} -> {r.status_code} {r.text[:70]!r}")
    if r.status_code in (200, 201):
        kiem(False, f"nhân viên gọi được {pt} {url}", r.text[:100])

print("== D. Leo thang quyền")
# Sales Admin: không có quan_ly_quyen -> thử
r = sa.post("/api/nhom-quyen", json={"ten": "leo", "quyen": {"khach_hang": ["truy_cap"]}}); print("   sa tạo nhóm ->", r.status_code)
# tn (Trưởng nhóm) tự gán Admin cho mình / nv1
r = tn.put(f"/api/nguoi-dung/{IDS['nv1']}", json={"nhom_quyen_id": next(x["id"] for x in ch["nhom_quyen"] if x["khoa"])}); print("   tn gán Admin cho nv1 ->", r.status_code)
# nv1 tự đổi nhóm
r = nv1.put(f"/api/nguoi-dung/{IDS['nv1']}", json={"nhom_quyen_id": 1}); print("   nv1 tự đổi nhóm ->", r.status_code)
# nhom quyền: quyền tạo mà body thêm 'khoa'
r = qt.post("/api/nhom-quyen", json={"ten": "Giả Admin", "khoa": True, "quyen": {}}); print("   tạo nhóm 'khoa':true ->", r.status_code, r.json().get("khoa"))
kiem(not r.json().get("khoa"), "không tạo được nhóm khoá qua body 'khoa'")
# Admin xoá/đổi chính mình
r = qt.put(f"/api/nguoi-dung/{IDS['qt']}", json={"dang_dung": False}); print("   Admin tự khoá ->", r.status_code)
# gán người sang nhóm của công ty khác
tq_nhom = [x for x in tq.get("/api/cau-hinh").json()["nhom_quyen"] if x["khoa"]][0]["id"]
r = qt.put(f"/api/nguoi-dung/{IDS['nv2']}", json={"nhom_quyen_id": tq_nhom}); print("   gán nhóm công ty khác ->", r.status_code)
kiem(r.status_code != 200, "không gán nhóm quyền của công ty khác")
# đổi bo_phan sang phòng công ty khác
tq_bp = tq.get("/api/cau-hinh").json()["bo_phan"][0]["id"]
r = qt.put(f"/api/nguoi-dung/{IDS['nv2']}", json={"bo_phan_id": tq_bp}); print("   gán phòng công ty khác ->", r.status_code)
kiem(r.status_code != 200, "không gán phòng ban của công ty khác")
# gán truong_phong là người công ty khác
r = qt.put(f"/api/cai-dat/bo_phan/{ch['bo_phan'][0]['id']}", json={"truong_phong_id": IDS["tahq"]}); print("   trưởng phòng là người công ty khác ->", r.status_code)
kiem(r.status_code != 200, "không đặt trưởng phòng là người công ty khác")

print("== E. Sửa dữ liệu công ty khác bằng id")
r = tq.post("/api/khach", json={"ten": "Khách TAHICO bí mật", "sdt": "0987000111"}); print("   tq tạo khách ->", r.status_code)
kt_id = r.json().get("id")
for u, pt in ((f"/api/khach/{kt_id}", "get"), (f"/api/khach/{kt_id}/nhat-ky", "get"), (f"/api/khach/{kt_id}/trao-doi", "get")):
    rr = getattr(qt, pt)(u); kiem(rr.status_code == 404, f"Admin VENTEK xem {u} của TAHICO -> {rr.status_code}")
rr = qt.delete(f"/api/khach/{kt_id}"); kiem(rr.status_code == 404, f"Admin VENTEK xoá khách TAHICO -> {rr.status_code}")
rr = qt.post(f"/api/khach/{kt_id}/khoi-phuc"); kiem(rr.status_code == 404, f"khôi phục khách TAHICO -> {rr.status_code}")
rr = qt.post(f"/api/khach/{kt_id}/gop", json={"bo_id": kt_id}); kiem(rr.status_code in (404, 400), f"gộp khách TAHICO -> {rr.status_code}")
# khách VENTEK gộp với khách TAHICO
v = qt.post("/api/khach", json={"ten": "KH VENTEK", "sdt": "0911000222"}).json()["id"]
rr = qt.post(f"/api/khach/{v}/gop", json={"bo_id": kt_id}); kiem(rr.status_code in (404, 400), f"gộp khách VENTEK với khách TAHICO -> {rr.status_code}")
# khach hang loat với id công ty khác
rr = qt.post("/api/khach/hang-loat", json={"ids": [kt_id], "hanh_dong": "xoa"}); print("   hàng loạt xoá id TAHICO ->", rr.status_code, rr.text[:120])
# khách VENTEK giới thiệu bởi khách TAHICO
rr = qt.post("/api/khach", json={"ten": "KH2", "sdt": "0911000223", "gioi_thieu_khach_id": kt_id}); kiem(rr.status_code != 200, f"gioi_thieu_khach_id của công ty khác -> {rr.status_code}")
# phu_trach là người TAHICO
rr = qt.post("/api/khach", json={"ten": "KH3", "sdt": "0911000224", "phu_trach_id": IDS["tahq"]}); kiem(rr.status_code != 200, f"phu_trach_id người công ty khác -> {rr.status_code}")
rr = qt.post(f"/api/khach/{v}/phu-trach", json={"nguoi_dung_id": IDS["tahq"]}); kiem(rr.status_code != 200, f"đổi phụ trách cho người TAHICO -> {rr.status_code}")
rr = qt.post(f"/api/khach/{v}/lien-quan", json={"nguoi_dung_id": IDS["tahq"]}); kiem(rr.status_code != 200, f"thêm người TAHICO làm liên quan -> {rr.status_code}", rr.text[:80])
tong_ket()
