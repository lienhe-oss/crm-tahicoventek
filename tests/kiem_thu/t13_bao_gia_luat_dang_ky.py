"""KT vòng 2 (10/12/2026): báo giá (trường thật), luật thu hồi, luật nhắc, đăng ký mới — dữ liệu lạ + tranh nhau."""
import json, collections, threading
from khung import *
chuan_bi()
qt = vao("qt")
ch = qt.get("/api/cau-hinh").json()
K = qt.post("/api/khach", json={"ten": "Khách G", "sdt": "0911777001"}).json()["id"]
SP = qt.post("/api/san-pham", json={"ma": "G1", "ten": "SP G", "gia_le": 1000}).json()["id"]
dong = [{"san_pham_id": SP, "ten": "x", "so_luong": 1, "don_gia": 1000}]
htt = ch["hinh_thuc_tt"][0]["id"]
JUNK = [None, "abc", -1, 0, 10**30, 1.5, [], {}, [1, "x", None], True, "", "x" * 300, {"a": 1}, "9999-99-99", [[]], [{}], -10**9]
ds500 = collections.Counter(); n = 0
def goi(pt, url, body):
    global n; n += 1
    try: body = json.loads(json.dumps(body, allow_nan=False))
    except Exception: return None
    r = getattr(qt, pt)(url, json=body)
    if r.status_code >= 500: ds500[(pt.upper(), url)] += 1; print("   500:", pt, url, json.dumps(body, ensure_ascii=False)[:150])
    return r
print("== 1. Báo giá — các trường thật")
BG = {"khach_id": K, "dong": dong, "ngay_tao": "2026-12-10", "ngay_het_han": "2026-12-30", "nguoi_thuc_hien_id": 1, "hinh_thuc_tt_id": htt, "lan": 1, "tieu_de": "t",
      "mo_ta": "m", "dieu_khoan": "d", "ghi_chu": "g", "chien_dich_id": None, "co_hoi_id": None, "ck_kieu": "d", "ck_gia_tri": 0, "vat": 8, "phi_van_chuyen": 0, "phi_lap_dat": 0}
r = qt.post("/api/bao-gia", json=BG); print("mẫu:", r.status_code, r.text[:100]); bid = r.json().get("id")
for k in BG:
    for j in JUNK:
        m = dict(BG, **{k: j}); goi("post", "/api/bao-gia", m)
        if bid: goi("put", f"/api/bao-gia/{bid}", {k: j})
# dòng sản phẩm lạ
DONG_CT = {"san_pham_id": SP, "ten": "x", "so_luong": 1, "don_gia": 1000, "chiet_khau": 0, "vat": 8, "ghi_chu": "n"}
for k in DONG_CT:
    for j in JUNK:
        goi("post", "/api/bao-gia", dict(BG, dong=[dict(DONG_CT, **{k: j})]))
for j in JUNK: goi("post", "/api/bao-gia", dict(BG, dong=j)); goi("post", "/api/bao-gia", dict(BG, dong=[j]))
print("== 2. Luật thu hồi")
gd = qt.get("/api/thu-hoi").json()["luat"][0]["giai_doan_id"]
LH = {"giai_doan_id": gd, "bat": True, "nhac_phut": 10, "thu_hoi_phut": 60, "thu_ve": "cho_chia", "nguoi_nhan_id": None}
for k in LH:
    for j in JUNK: goi("put", "/api/thu-hoi", {"luat": [dict(LH, **{k: j})]})
for j in JUNK: goi("put", "/api/thu-hoi", {"luat": j}); goi("put", "/api/thu-hoi", {"luat": [j]}); goi("put", "/api/thu-hoi", j if isinstance(j, dict) else {"x": j})
print("== 3. Luật nhắc")
LN = {"ten": "L", "dieu_kien": "khong_lien_he", "so_ngay": 5, "mqh_ids": [], "giao_cho": "phu_trach", "nguoi_id": None, "han_gio": 24, "ten_viec": "Gọi {{ten_khach}}", "noi_dung": "x", "loai_id": None, "bat": False}
r = qt.post("/api/luat-nhac", json=LN); print("mẫu:", r.status_code, r.text[:140]); lid = r.json().get("id") if r.status_code == 200 else None
for k in LN:
    for j in JUNK:
        goi("post", "/api/luat-nhac", dict(LN, **{k: j}))
        if lid: goi("put", f"/api/luat-nhac/{lid}", {k: j})
for j in JUNK: goi("post", "/api/luat-nhac/chay", {"luat_id": j}); goi("post", "/api/luat-nhac/chay", {"chay_thu": j})
print("== 4. Đăng ký (không đăng nhập)")
import app.bao_mat as BM
anon = TestClient(app, headers={"X-CRM": "1"})
DK = {"cong_ty_id": 1, "ten_dang_nhap": "nguoi_moi", "ho_dem": "Nguyen", "ten": "A", "gioi_tinh": "", "email": "a@b.vn", "di_dong": "0911000111", "mat_khau": "matkhau123", "nhap_lai_mat_khau": "matkhau123", "ghi_chu": "x"}
for k in DK:
    for j in JUNK:
        BM._dk.clear()
        r = anon.post("/api/dang-ky", json=dict(DK, **{k: j}))
        if r.status_code >= 500: print("   500 đăng ký", k, repr(j)[:30]); ds500[("POST", "/api/dang-ky")] += 1
for j in JUNK:
    BM._dk.clear(); r = anon.post("/api/dang-ky", json=j if isinstance(j, dict) else {"x": j}); 
    if r.status_code >= 500: print("   500 body", repr(j)[:30]); ds500[("POST", "/api/dang-ky")] += 1
print(f"\nĐã gửi {n}+ yêu cầu. Lỗi 500: {sum(ds500.values())}", dict(ds500))
kiem(sum(ds500.values()) == 0, "không còn lỗi 500 ở báo giá / thu hồi / luật nhắc / đăng ký")
tong_ket() if "tong_ket" in globals() else None
