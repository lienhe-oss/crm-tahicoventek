"""KT-07: nhiều người bấm "Thu tiền" / "Duyệt" ĐÚNG 1 LÚC cho cùng 1 đơn. Chạy trên PostgreSQL thử:
    set KT_PG=1  rồi  python tests\\kiem_thu\\t12_dua_pg.py   (cần PostgreSQL tạm ở cổng 55432, xem khung.py)
Dùng Barrier để các luồng gửi lệnh thật sự đồng thời (ThreadPool thường lệch nhau vài ms nên không bắt được lỗi)."""
import threading
from khung import *

chuan_bi()
qt = vao("qt")
ch = qt.get("/api/cau-hinh").json()
nguon, htt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][0]["id"]
K = qt.post("/api/khach", json={"ten": "Khách đua", "sdt": "0911777002"}).json()["id"]
N, VONG = 8, 5


def dong_thoi(ham, n=N):
    cho, kq = threading.Barrier(n), [None] * n

    def chay(i):
        cho.wait()
        kq[i] = ham(i)
    ts = [threading.Thread(target=chay, args=(i,)) for i in range(n)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return kq


print(f"== A. {N} người cùng thu 1.000.000đ cho đơn còn thiếu 1.000.000đ ({VONG} vòng)")
loi_a = 0
for v in range(VONG):
    d = qt.post("/api/don-hang", json={"khach_id": K, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1000000}]}).json()
    qt.post(f"/api/don-hang/{d['id']}/duyet")
    cl = [vao("qt") for _ in range(N)]
    kq = dong_thoi(lambda i: cl[i].post(f"/api/don-hang/{d['id']}/thu", json={"so_tien": 1000000}).status_code)
    j = qt.get(f"/api/don-hang/{d['id']}").json()
    pt = [p for p in qt.get(f"/api/don-hang/{d['id']}/phieu-thu").json()] if qt.get(f"/api/don-hang/{d['id']}/phieu-thu").status_code == 200 else []
    print(f"   vòng {v + 1}: mã trả về {sorted(kq)}  đã thu={j['da_thu']:,} / tổng {j['tong_cong']:,}  số phiếu thu={len(pt) or '?'}")
    if j["da_thu"] > j["tong_cong"] or kq.count(200) > 1:
        loi_a += 1
kiem(loi_a == 0, f"{N} lần thu cùng lúc: chỉ 1 phiếu, không thu thừa", f"{loi_a}/{VONG} vòng bị thu thừa")

print(f"== B. {N} người cùng bấm Duyệt 1 đơn")
loi_b = 0
for v in range(VONG):
    d = qt.post("/api/don-hang", json={"khach_id": K, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1000}]}).json()
    cl = [vao("qt") for _ in range(N)]
    kq = dong_thoi(lambda i: cl[i].post(f"/api/don-hang/{d['id']}/duyet").status_code)
    print(f"   vòng {v + 1}: {sorted(kq)}")
    if kq.count(200) > 1 or 500 in kq:
        loi_b += 1
kiem(loi_b == 0, f"{N} lần duyệt cùng lúc: chỉ 1 lần thành công, không 500", f"{loi_b}/{VONG} vòng")
tong_ket()
