"""KT: tìm chỗ gây lỗi 500 (máy chủ lỗi) bằng dữ liệu sai kiểu — gửi giá trị lạ vào từng ô của các API chính."""
import json, collections
from khung import *
chuan_bi()
qt = vao("qt")
ch = qt.get("/api/cau-hinh").json()
K = qt.post("/api/khach", json={"ten": "Khách F", "sdt": "0911999001"}).json()["id"]
K2 = qt.post("/api/khach", json={"ten": "Khách F2", "sdt": "0911999002"}).json()["id"]
SP = qt.post("/api/san-pham", json={"ma": "F1", "ten": "SP F", "gia_le": 1000}).json()["id"]
CD = qt.post("/api/chien-dich", json={"ten": "CD F"}).json()["id"]
dong = [{"san_pham_id": SP, "ten": "x", "so_luong": 1, "don_gia": 1000}]
nguon, htt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][0]["id"]
MAU = {
 "khach": ("/api/khach", {"ten": "X", "sdt": "0911999{:03d}", "email": "a@b.vn", "gioi_tinh": "nam", "ngay_sinh": "1990-01-01", "nguon_ids": [1], "lien_he": [{"ten": "L", "sdt": "0911888777"}],
           "mo_hinh_id": 1, "giai_doan_id": 1, "nhom_id": 1, "phu_trach_id": None, "truong_rieng": {}, "tinh": "HN", "ma_so_thue": "0312345678"}),
 "cong_viec": ("/api/cong-viec", {"ten": "V", "khach": [K], "bat_dau": "2026-12-10T09:00:00", "ket_thuc": "2026-12-11T09:00:00", "loai_id": 1, "nguoi_lam": [1], "uu_tien": "cao", "mo_ta": "m", "nhac_truoc": 30, "lap": {"kieu": "ngay"}}),
 "du_an": ("/api/du-an", {"ten": "DA", "bat_dau": "2026-12-08", "ket_thuc": "2026-12-20", "rieng_tu": False, "thanh_vien": [1], "mo_ta": "x"}),
 "chien_dich": ("/api/chien-dich", {"ten": "CD", "cach_chia": "deu", "nguoi": [{"nguoi_dung_id": 1, "dang_nhan": True, "so_luong": 0}], "buoc": [{"ten": "B1"}], "an_thong_tin": True, "ngan_sach": 1000}),
 "co_hoi": ("/api/co-hoi", {"chien_dich_id": CD, "khach_id": K, "phu_trach_id": 1, "so_tien": 1000, "xac_suat": 50, "noi_dung": "n", "ten": "CH"}),
 "san_pham": ("/api/san-pham", {"ma": "F{}", "ten": "SP", "gia_le": 1000, "gia_mua": 500, "vat": 8, "nhom_id": 1, "don_vi_id": 1, "trong_luong": 10, "dich_vu": False}),
 "bao_gia": ("/api/bao-gia", {"khach_id": K, "dong": dong, "chiet_khau": 0, "phi_van_chuyen": 0, "ghi_chu": "x", "hieu_luc_den": "2026-12-31"}),
 "don_hang": ("/api/don-hang", {"khach_id": K, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": dong, "chiet_khau": 0, "phi_van_chuyen": 0, "ghi_chu": "x", "ky_thanh_toan": [], "ngay_dat": "2026-12-10"}),
}
JUNK = [None, "abc", -1, 0, 10**30, 1.5, float("1e308"), [], {}, [1, "x", None], True, "", "x" * 300, {"a": 1}, "9999-99-99", "2026-12-10T25:00:00", -10**9]
dem = collections.Counter(); ds500 = []; THEO_TRUONG = collections.Counter()  # (đường dẫn, trường) -> số lần 500
n = 0
def goi(pt, url, body):
    global n
    n += 1
    try:
        r = getattr(qt, pt)(url, json=json.loads(json.dumps(body, allow_nan=False)))
    except Exception as e:
        return None
    if r.status_code >= 500:
        ds500.append((pt.upper(), url, body_ngan(body), r.status_code))
    return r
def body_ngan(b): return json.dumps(b, ensure_ascii=False)[:160]
tao = {}
for ten, (url, mau) in MAU.items():
    m = json.loads(json.dumps(mau).replace("{:03d}", "001").replace("{}", "1"))
    r = qt.post(url, json=m); print(ten, "mẫu tạo ->", r.status_code, r.text[:90] if r.status_code != 200 else ""); tao[ten] = r.json().get("id") if r.status_code == 200 else None
import os
for ten, (url, mau) in MAU.items():
    if os.environ.get("T6_CHI") and ten != os.environ["T6_CHI"]: continue
    for k in mau:
        for j in JUNK:
            m = json.loads(json.dumps(mau).replace("{:03d}", "%03d" % (n % 1000)).replace("{}", str(n)))
            m[k] = j
            try: json.dumps(m, allow_nan=False)
            except Exception: continue
            r1 = goi("post", url, m)
            if r1 is not None and r1.status_code >= 500: THEO_TRUONG[(url, k + "=" + repr(j)[:22])] += 1
            if tao.get(ten):
                r2 = goi("put", f"{url}/{tao[ten]}", {k: j})
                if r2 is not None and r2.status_code >= 500: THEO_TRUONG[(url + "/{id}", k)] += 1
print(f"\nĐã gửi {n} yêu cầu. Lỗi 500: {len(ds500)}")
for (u, k), c in THEO_TRUONG.items(): print(f"     trường {k} ở {u}: {c} lần 500")
gom = collections.OrderedDict()
for pt, url, b, st in ds500:
    key = (pt, url, b.split(",")[0] if False else "")
    gom.setdefault((pt, url), []).append(b)
for (pt, url), bs in gom.items():
    print(f"  {pt} {url}: {len(bs)} lần; ví dụ: {bs[0]}")
if os.environ.get("T6_CHI"): raise SystemExit  # chỉ thử phần ghi của 1 loại
# GET tham số lạ
print("\n== GET tham số lạ")
URLS = ["/api/khach", "/api/co-hoi", "/api/cong-viec", "/api/cong-viec/timeline", "/api/cong-viec/lich", "/api/san-pham", "/api/don-hang", "/api/bao-gia", "/api/du-an",
        "/api/chien-dich", "/api/phieu-thu", "/api/ky-thanh-toan", "/api/thong-bao", "/api/ban-hang/xep-hang", "/api/bao-cao/telesales", "/api/bao-cao/khach-hang", "/api/bao-cao/phong-ban",
        "/api/bao-cao/nhan-vien", "/api/bao-cao/cong-viec", "/api/bao-cao/san-pham", "/api/bao-cao/chien-dich", "/api/muc-tieu", "/api/bao-cao/telesales/chi-tiet", "/api/bao-cao/khach-hang/chi-tiet",
        f"/api/chien-dich/{CD}/kanban", f"/api/chien-dich/{CD}/khach", "/api/khach/xuat", "/api/san-pham/xuat", "/api/bao-cao/nhan-vien/xuat"]
PARAMS = ["q", "tu", "den", "tg", "trang", "so_dong", "sap_xep", "khach_id", "nguoi_id", "phu_trach_id", "chien_dich_id", "trang_thai", "ma", "loai_id", "nam", "thang", "nhom", "cua_toi", "buoc_id",
          "da_xoa", "ids", "cot", "ngay", "tab", "kieu", "san_pham_id", "nhom_id", "nguon_id", "giai_doan_id", "bo_phan_id", "ky", "xem", "tu_gio"]
VAL = ["abc", "-1", "99999999999999999999", "null", "[]", "1,2,x", "2026-02-30", "0", "%00", "true"]
g5 = collections.defaultdict(set)
for u in URLS:
    for p in PARAMS:
        for v in VAL:
            r = qt.get(u, params={p: v})
            if r.status_code >= 500: g5[(u, p)].add(v)
for (u, p), vs in g5.items(): print(f"  GET {u}?{p}= {sorted(vs)[:4]} -> 500")
print("Tổng GET gây 500:", len(g5))
