"""KT: truy cập chéo bằng mã số (IDOR) — cùng công ty khác người + công ty khác."""
from khung import *
chuan_bi()
C = {t: vao(t) for t in ("qt", "sa", "tn", "nv1", "nv2", "nv3", "kt", "kho", "cx", "mk", "tahq", "tahnv")}
ok = lambda r: r.status_code in (200, 201)

# ---- tạo dữ liệu: nv1 (VENTEK) và tahq (TAHICO)
def tao(c, tag):
    d = {}
    ch = c.get("/api/cau-hinh").json()
    d["k"] = c.post("/api/khach", json={"ten": f"Khách {tag}", "sdt": "09" + str(abs(hash(tag)) % 10**8).zfill(8)}).json()["id"]
    d["cv"] = c.post("/api/cong-viec", json={"ten": f"Việc {tag}", "khach": [d["k"]]}).json().get("id")
    d["da"] = c.post("/api/du-an", json={"ten": f"Dự án {tag}"}).json().get("id")
    d["cd"] = c.post("/api/chien-dich", json={"ten": f"CD {tag}"}).json().get("id")
    if d["cd"]:
        d["ch"] = c.post("/api/co-hoi", json={"chien_dich_id": d["cd"], "khach_id": d["k"]}).json().get("id")
    d["sp"] = c.post("/api/san-pham", json={"ma": "SP" + tag, "ten": "SP " + tag, "gia_le": 100000, "gia_mua": 60000}).json().get("id")
    d["bg"] = c.post("/api/bao-gia", json={"khach_id": d["k"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]}).json().get("id")
    nd = {"khach_id": d["k"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]}
    for f, k in (("nguon", "nguon_don"), ("hinh_thuc_tt", "hinh_thuc_tt")):
        pass
    d["dh"] = c.post("/api/don-hang", json={"khach_id": d["k"], "nguon_don_id": ch["nguon_don"][0]["id"], "hinh_thuc_tt_id": ch["hinh_thuc_tt"][0]["id"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]}).json().get("id")
    d["qt"] = None
    d["bl"] = c.post("/api/bo-loc", json={"ten": "BL " + tag, "du_lieu": {}}).json().get("id")
    return d
V, T = tao(C["sa"], "VEN"), tao(C["tahq"], "TAH")
print("VENTEK nv1:", V); print("TAHICO:", T)

def th(kenh, ten, ds, *, cho_phep=False):
    """kenh = người gọi; ds = list (phương thức, url, body)."""
    for pt, url, body in ds:
        kw = {"json": body} if body is not None else {}
        r = getattr(C[kenh], pt)(url, **kw)
        bad = ok(r)
        # in lỗi
        if bad:
            kiem(False, f"{ten} ({kenh}) {pt.upper()} {url} -> {r.status_code}", r.text[:140])
        else:
            kiem(True, f"{ten} ({kenh}) {pt.upper()} {url} -> {r.status_code}")

def bo(d, ten_nguoi):
    u = []
    k, cv, da, cd, ch, sp, bg, dh = d["k"], d["cv"], d["da"], d["cd"], d.get("ch"), d["sp"], d["bg"], d["dh"]
    u += [("get", f"/api/khach/{k}", None), ("put", f"/api/khach/{k}", {"ten": "đã bị sửa"}), ("delete", f"/api/khach/{k}", None),
          ("get", f"/api/khach/{k}/nhat-ky", None), ("get", f"/api/khach/{k}/trao-doi", None), ("post", f"/api/khach/{k}/trao-doi", {"noi_dung": "xxx"}),
          ("post", f"/api/khach/{k}/giai-doan", {"giai_doan_id": 1}), ("get", f"/api/khach/{k}/gioi-thieu", None),
          ("get", f"/api/cong-viec/{cv}", None), ("put", f"/api/cong-viec/{cv}", {"ten": "hack"}), ("delete", f"/api/cong-viec/{cv}", None),
          ("get", f"/api/cong-viec/{cv}/trao-doi", None), ("post", f"/api/cong-viec/{cv}/trao-doi", {"noi_dung": "xx"}), ("get", f"/api/cong-viec/{cv}/nhat-ky", None),
          ("post", f"/api/cong-viec/{cv}/trang-thai", {"trang_thai": "hoan_thanh"}),
          ("get", f"/api/chien-dich/{cd}", None), ("put", f"/api/chien-dich/{cd}", {"ten": "hack"}), ("delete", f"/api/chien-dich/{cd}", None),
          ("get", f"/api/chien-dich/{cd}/kanban", None), ("get", f"/api/chien-dich/{cd}/khach", None),
          ("get", f"/api/co-hoi/{ch}", None), ("put", f"/api/co-hoi/{ch}", {"ten": "hack"}), ("delete", f"/api/co-hoi/{ch}", None),
          ("get", f"/api/co-hoi/{ch}/trao-doi", None), ("get", f"/api/co-hoi/{ch}/nhat-ky", None),
          ("get", f"/api/san-pham/{sp}", None), ("put", f"/api/san-pham/{sp}", {"ten": "hack"}), ("delete", f"/api/san-pham/{sp}", None),
          ("get", f"/api/san-pham/{sp}/anh", None),
          ("get", f"/api/bao-gia/{bg}", None), ("put", f"/api/bao-gia/{bg}", {"ghi_chu": "hack"}), ("delete", f"/api/bao-gia/{bg}", None),
          ("post", f"/api/bao-gia/{bg}/duyet", {}), ("post", f"/api/bao-gia/{bg}/trao-doi", {"noi_dung": "x"}),
          ("get", f"/api/don-hang/{dh}", None), ("put", f"/api/don-hang/{dh}", {"ghi_chu": "hack"}), ("post", f"/api/don-hang/{dh}/duyet", {}),
          ("post", f"/api/don-hang/{dh}/thu", {"so_tien": 1000}), ("post", f"/api/don-hang/{dh}/huy", {"ly_do": "x"}), ("post", f"/api/don-hang/{dh}/hoan-thanh", {}),
          ("post", f"/api/don-hang/{dh}/trao-doi", {"noi_dung": "x"})]
    if da:
        u += [("get", f"/api/du-an/{da}", None), ("put", f"/api/du-an/{da}", {"ten": "hack"}), ("delete", f"/api/du-an/{da}", None)]
    u += [("put", f"/api/bo-loc/{d['bl']}", {"ten": "hack", "du_lieu": {}}), ("delete", f"/api/bo-loc/{d['bl']}", None)]
    return u

print("\n== 1. Công ty khác (TAHICO Admin -> dữ liệu VENTEK) và (VENTEK Admin -> dữ liệu TAHICO): phải 404/403 hết")
th("qt", "Admin VENTEK -> TAHICO", bo(T, "TAH"))
th("tahq", "Admin TAHICO -> VENTEK", bo(V, "VEN"))
print("== 2. Cùng công ty, người khác — chỉ in những gì ra 200 (tự đánh giá)")
for who in ("nv2", "nv3", "mk", "kho", "cx", "kt", "tn"):
    print("--", who)
    for pt, url, body in bo(V, ""):
        kw = {"json": body} if body is not None else {}
        r = getattr(C[who], pt)(url, **kw)
        if ok(r):
            print(f"   {who:4} {pt.upper():6} {url:42} -> {r.status_code}")
