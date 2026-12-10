"""KT vòng 2: tranh nhau trên PostgreSQL — chia cơ hội theo lượt / đều, duyệt đăng ký, báo giá -> đơn. Chạy: set KT_PG=1"""
import threading, collections, os
os.environ.setdefault("KT_PG", "1")
from khung import *
from sqlalchemy import func
chuan_bi()
import app.bao_mat as BM
from app.models import CoHoi, DonHang, NguoiDung, YeuCauDangKy
qt = vao("qt")
ID = {m: qt.get("/api/toi").json()["id"] if False else None for m in ()}
with db.phien() as s:
    uid = {n.ten_dang_nhap: n.id for n in s.scalars(select(NguoiDung))}
nguoi_nhan = [uid[x] for x in ("nv1", "nv2", "nv3", "tn")]
ks = [qt.post("/api/khach", json={"ten": f"KH {i}", "sdt": f"09117770{i:02d}"}).json()["id"] for i in range(1, 17)]
def song_song(n, ham):
    kq = [None] * n
    def chay(i):
        try: kq[i] = ham(i)
        except Exception as e: kq[i] = e
    ts = [threading.Thread(target=chay, args=(i,)) for i in range(n)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return kq
def ma(x): return x.status_code if hasattr(x, "status_code") else repr(x)[:60]
print("== A/B. Chia cơ hội đồng thời")
for cach in ("luot", "deu"):
    cd = qt.post("/api/chien-dich", json={"ten": f"CD {cach}", "cach_chia": cach, "nguoi": [{"nguoi_dung_id": i, "nhan_tu_dong": True} for i in nguoi_nhan]})
    kiem(cd.status_code == 200, f"tạo chiến dịch {cach}", cd.text[:100]); cid = cd.json()["id"]
    cl = [vao("qt") for _ in range(8)]
    kq = song_song(8, lambda i: cl[i].post("/api/co-hoi", json={"chien_dich_id": cid, "khach_id": ks[(0 if cach == "luot" else 8) + i], "so_tien": 1000}))
    kiem(all(getattr(r, "status_code", 0) == 200 for r in kq), f"8 cơ hội tạo cùng lúc ({cach}) đều thành công", str([ma(r) for r in kq]))
    with db.phien() as s:
        dem = collections.Counter(s.scalars(select(CoHoi.phu_trach_id).where(CoHoi.chien_dich_id == cid)))
    kiem(sorted(dem.values()) == [2, 2, 2, 2], f"chia {cach}: mỗi người 2 cơ hội (không bị dồn)", str(dict(dem)))
print("== C. 2 Quản trị cùng bấm Duyệt 1 yêu cầu đăng ký")
anon = TestClient(app, headers={"X-CRM": "1"}); BM._dk.clear()
r = anon.post("/api/dang-ky", json={"cong_ty_id": 1, "ten_dang_nhap": "dua.tranh", "ho_dem": "A", "ten": "B", "mat_khau": "matkhau123", "nhap_lai_mat_khau": "matkhau123"})
yid = qt.get("/api/dang-ky").json()[0]["id"]
ch = qt.get("/api/cau-hinh").json()
nhom = next(x["id"] for x in ch["nhom_quyen"] if x["ten"] == "Chỉ xem"); bp = ch["bo_phan"][0]["id"]
cl = [vao("qt") for _ in range(8)]
kq = song_song(8, lambda i: cl[i].post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "Nhân viên"}))
cac = collections.Counter(ma(x) for x in kq)
with db.phien() as s:
    so = s.scalar(select(func.count()).select_from(NguoiDung).where(NguoiDung.ten_dang_nhap == "dua.tranh"))
kiem(so == 1 and cac.get(200) == 1 and not any(str(k).startswith("5") or "Error" in str(k) for k in cac), "duyệt đồng thời: đúng 1 tài khoản, 1 lần thành công, không lỗi 500", str(dict(cac)))
print("== D. Báo giá: duyệt đồng thời + tạo đơn từ cùng 1 báo giá")
htt = ch["hinh_thuc_tt"][0]["id"]; nguon = ch["nguon_don"][0]["id"]
sp = qt.post("/api/san-pham", json={"ma": "TR1", "ten": "SP TR", "gia_le": 1000}).json()["id"]
dong = [{"san_pham_id": sp, "ten": "x", "so_luong": 1, "don_gia": 1000}]
bg = qt.post("/api/bao-gia", json={"khach_id": ks[0], "dong": dong, "hinh_thuc_tt_id": htt}); kiem(bg.status_code == 200, "tạo báo giá", bg.text[:100]); bid = bg.json()["id"]
print("   trạng thái báo giá:", bg.json().get("trang_thai"))
cl = [vao("qt") for _ in range(6)]
kq = song_song(6, lambda i: cl[i].post(f"/api/bao-gia/{bid}/duyet"))
print("   duyệt 6 lần cùng lúc:", dict(collections.Counter(ma(x) for x in kq)))
kq = song_song(6, lambda i: cl[i].post("/api/don-hang", json={"khach_id": ks[0], "bao_gia_id": bid, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": dong}))
cac = collections.Counter(ma(x) for x in kq)
with db.phien() as s:
    sod = s.scalar(select(func.count()).select_from(DonHang).where(DonHang.bao_gia_id == bid))
kiem(sod == 1 and cac.get(200, 0) == 1, "6 người tạo đơn từ cùng 1 báo giá cùng lúc: chỉ 1 đơn", f"{dict(cac)} số đơn={sod}")
tong_ket()
