"""10/12/2026 — test cho các lỗi còn lại của phiên kiểm thử độc lập (BAO_CAO_KIEM_THU.md): KT-02, 03, 04, 05, 08, 09, 10, 11, 12, 13, 14.
Dùng khung tests/kiem_thu/khung.py (CSDL tạm)."""
import io
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kiem_thu"))
from khung import *  # noqa: E402
from starlette.requests import Request  # noqa: E402

from app import bao_mat, trang_chu  # noqa: E402

chuan_bi()
qt, sa, nv1 = vao("qt"), vao("sa"), vao("nv1")

print("== KT-02: khoá đăng nhập theo (tên + địa chỉ)")
bao_mat._sai.clear()
for _ in range(5):
    bao_mat.ghi_sai("qt", "1.1.1.1")
kiem(bao_mat.bi_khoa("qt", "1.1.1.1"), "5 lần sai từ 1 địa chỉ -> địa chỉ đó bị khoá")
kiem(not bao_mat.bi_khoa("qt", "2.2.2.2"), "người thật ở địa chỉ khác vẫn đăng nhập được (kẻ lạ không khoá được Quản trị)")
bao_mat._sai.clear()
for i in range(30):
    bao_mat.ghi_sai("qt", f"9.9.9.{i}")
kiem(bao_mat.bi_khoa("qt", "8.8.8.8"), "đoán rải 30 địa chỉ khác nhau vào 1 tên -> vẫn bị chặn (trần theo tên)")
bao_mat._sai.clear()
for i in range(30):
    bao_mat.ghi_sai(f"bia{i}", "7.7.7.7")
kiem(bao_mat.bi_khoa("ten_khac", "7.7.7.7"), "1 địa chỉ thử 30 tên bịa -> bị chặn (trần theo địa chỉ)")
bao_mat._sai.clear()
cu_khoa = bao_mat.KHOA_GIAY
bao_mat.KHOA_GIAY = 0.01
for i in range(50):
    bao_mat.ghi_sai(f"ten{i}", "3.3.3.3")
time.sleep(0.05)
bao_mat.bi_khoa("ten0", "3.3.3.3")
bao_mat.KHOA_GIAY = cu_khoa
bao_mat._sai.clear()
c = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})
for _ in range(5):
    c.post("/api/dang-nhap", json={"ten_dang_nhap": "qt", "mat_khau": "sai-sai-sai"})
kiem(c.post("/api/dang-nhap", json={"ten_dang_nhap": "qt", "mat_khau": MK}).status_code == 429, "qua đường web: sai 5 lần -> 429")
bao_mat._sai.clear()
rq = lambda h, ip="127.0.0.1": Request({"type": "http", "headers": [(k.encode(), v.encode()) for k, v in h.items()], "client": (ip, 1)})  # noqa: E731
kiem(bao_mat.ip_khach(rq({"cf-connecting-ip": "5.6.7.8"})) == "5.6.7.8", "sau Cloudflare: lấy địa chỉ thật từ tiêu đề Cloudflare")
kiem(bao_mat.ip_khach(rq({"cf-connecting-ip": "5.6.7.8"}, "10.0.0.5")) == "10.0.0.5", "kết nối trực tiếp từ ngoài: không tin tiêu đề tự khai")

print("== KT-03: đổi / đặt lại mật khẩu đá các phiên khác")
a, b = vao("sa"), vao("sa")
r = a.post("/api/doi-mat-khau", json={"mat_khau_cu": MK, "mat_khau_moi": "matkhaumoi789"})
kiem(r.status_code == 200, "đổi mật khẩu được", r.text[:80])
kiem(b.get("/api/toi").status_code == 401, "phiên ở trình duyệt khác bị đăng xuất")
kiem(a.get("/api/toi").status_code == 200, "phiên đang đổi vẫn dùng tiếp")
n2 = vao("nv2")
r = qt.put(f"/api/nguoi-dung/{IDS['nv2']}", json={"mat_khau": "datlai123456"})
kiem(r.status_code == 200 and n2.get("/api/toi").status_code == 401, "Quản trị đặt lại mật khẩu -> phiên đang mở của người đó bị đá", f"{r.status_code}")

print("== KT-04: tên không có thật cũng tốn thời gian như tên có thật")
def do(ten, n=6):
    t = []
    for _ in range(n):
        cc = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})
        t0 = time.perf_counter(); cc.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": "sai-mat-khau"}); t.append(time.perf_counter() - t0)
        bao_mat._sai.clear()
    return sorted(t)[len(t) // 2]
co, khong = do("tn"), do("khong_ton_tai_xyz")
kiem(khong > co * 0.5, "thời gian trả lời tên giả ≈ tên thật", f"thật {co*1000:.0f} ms / giả {khong*1000:.0f} ms")

print("== KT-05: mật khẩu mới không phải chữ")
a2 = vao("kt")
r = a2.post("/api/doi-mat-khau", json={"mat_khau_cu": MK, "mat_khau_moi": 12345678})
kiem(r.status_code == 400, "mật khẩu mới là số -> 400 (không 500)", r.status_code)

print("== KT-08 / KT-09: dữ liệu lạ -> 400, không 500; không giới hạn độ dài")
K = qt.post("/api/khach", json={"ten": "A", "sdt": "0911000555"}).json()["id"]
cv = qt.post("/api/cong-viec", json={"ten": "V", "khach": [K], "bat_dau": "2026-12-10T09:00:00", "ket_thuc": "2026-12-10T10:00:00", "nguoi_lam": [IDS["qt"]]}).json()["id"]
r = qt.put(f"/api/cong-viec/{cv}", json={"ket_thuc": None}); kiem(r.status_code == 200, "sửa việc, xoá giờ kết thúc -> 200", f"{r.status_code}")
r = qt.get("/api/san-pham", params={"sap_xep": "abc"}); kiem(r.status_code == 200, "sản phẩm: kiểu sắp xếp lạ -> dùng mặc định", r.status_code)
for u in ("/api/khach?trang=99999999999999999999", "/api/khach?nhom_id=99999999999999999999", "/api/don-hang?so_dong=abc", "/api/co-hoi?trang=abc"):
    r = qt.get(u); kiem(r.status_code in (400, 422), f"{u} -> 400/422", r.status_code)
r = qt.post("/api/khach", json={"ten": -1, "sdt": "0911000556"}); kiem(r.status_code == 400, "tên khách là số -> 400", r.status_code)
r = qt.post("/api/khach", json={"ten": "x" * 251, "sdt": "0911000557"}); kiem(r.status_code == 400, "tên khách 251 ký tự -> 400", r.status_code)
r = qt.post("/api/khach", json={"ten": "ok", "sdt": "0911000558", "ghi_chu": "x" * 20001}); kiem(r.status_code == 400, "ghi chú khách 20.001 ký tự -> 400", r.status_code)
r = qt.post(f"/api/khach/{K}/trao-doi", json={"noi_dung": "x" * 20001}); kiem(r.status_code == 400, "trao đổi 20.001 ký tự -> 400", r.status_code)
r = qt.post(f"/api/khach/{K}/trao-doi", json={"noi_dung": "ghi chú bình thường"}); kiem(r.status_code == 200, "trao đổi bình thường vẫn ghi được", r.status_code)
r = qt.put(f"/api/khach/{K}", json={"ten": "A đổi", "ghi_chu": "ghi chú"}); kiem(r.status_code == 200, "sửa khách bình thường vẫn được", f"{r.status_code} {r.text[:80]}")

for ten, url, body in (("nguon_ids là số", "/api/khach", {"ten": "Z", "sdt": "0911000601", "nguon_ids": 1.5}),
                       ("lien_he là số", "/api/khach", {"ten": "Z", "sdt": "0911000602", "lien_he": 5}),
                       ("loai_id là danh sách", "/api/cong-viec", {"ten": "V", "khach": [K], "loai_id": [1, "x"], "nguoi_lam": [IDS["qt"]]}),
                       ("truong_rieng là số", "/api/khach", {"ten": "Z", "sdt": "0911000603", "truong_rieng": 5}),
                       ("phu_trach_id là danh sách", "/api/khach", {"ten": "Z", "sdt": "0911000604", "phu_trach_id": [1, "x"]}),
                       ("nhom_id là từ điển", "/api/khach", {"ten": "Z", "sdt": "0911000605", "nhom_id": {"a": 1}}),
                       ("cach_chia là danh sách", "/api/chien-dich", {"ten": "CD", "cach_chia": [], "buoc": [{"ten": "B1"}]})):
    r = qt.post(url, json=body); kiem(r.status_code == 400, f"{ten} -> 400 (không 500)", f"{r.status_code} {r.text[:80]}")

print("== KT-10: tệp Excel nén cao")
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("xl/worksheets/sheet1.xml", "<x>" + "0" * (60 * 1024 * 1024) + "</x>")
t0 = time.time(); r = qt.post("/api/khach/nhap", files={"tep": ("bomb.xlsx", buf.getvalue())}, data={"chay_thu": "true"})
kiem(r.status_code == 400 and time.time() - t0 < 5, "zip bomb bị chặn nhanh trước khi đọc", f"{r.status_code} {time.time() - t0:.1f}s {r.text[:80]}")

print("== KT-11: xuất Excel không có công thức")
import openpyxl  # noqa: E402
r = qt.post("/api/san-pham", json={"ma": "XSS1", "ten": "=HYPERLINK(\"http://x.vn\",\"a\")", "gia_le": 1000}); print("   tạo sản phẩm", r.status_code)
r = qt.get("/api/san-pham/xuat")
ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
o = [c.value for row in ws.iter_rows(min_row=2) for c in row if isinstance(c.value, str) and c.value.startswith(("=", "+", "@"))]
kiem(r.status_code == 200 and not o, "ô tên sản phẩm bắt đầu bằng = đã được khử", f"{o}")

print("== KT-12: tệp đính kèm có macro / mã")
for ten in ("a.xlsm", "a.docm", "a.jsp", "a.exe::$DATA", "a.exe."):
    r = qt.post(f"/api/cong-viec/{cv}/tep", files={"tep": (ten, b"x", "application/octet-stream")})
    kiem(r.status_code == 400, f"không nhận {ten}", r.status_code)
r = qt.post(f"/api/cong-viec/{cv}/tep", files={"tep": ("bao_gia.pdf", b"%PDF-1.4", "application/pdf")}); kiem(r.status_code == 200, "tệp .pdf vẫn nhận", r.status_code)
r = qt.post(f"/api/cong-viec/{cv}/tep", files={"tep": ("bang.xlsx", b"x", "application/octet-stream")}); kiem(r.status_code == 200, "tệp .xlsx (không macro) vẫn nhận", r.status_code)

print("== KT-13: cổng nối chặn đoán mã")
bao_mat._noi_sai.clear()
kq = [TestClient(app, raise_server_exceptions=False).post(f"/api/noi/omicall/sai{i}", json={}).status_code for i in range(30)]
kiem(kq[0] == 404 and 429 in kq[20:], "sau ~20 lần sai từ 1 địa chỉ -> 429", f"{kq}")
bao_mat._noi_sai.clear()

print("== KT-14: lời chào theo giờ")
from datetime import datetime  # noqa: E402
cho = {h: trang_chu._chao(datetime(2026, 12, 10, h, 10)) for h in (0, 2, 3, 4, 10, 11, 13, 14, 17, 18, 23)}
kiem(all(cho[h] == "Chào buổi tối" for h in (0, 2, 3, 18, 23)) and cho[4] == cho[10] == "Chào buổi sáng" and cho[11] == cho[13] == "Chào buổi trưa"
     and cho[14] == cho[17] == "Chào buổi chiều", "0–4h tối · 4–11h sáng · 11–14h trưa · 14–18h chiều · 18h+ tối", f"{cho}")
print("== Vòng 2: gửi mảng / đối tượng vào ô chữ -> 400 (trước đây 500)")
LA = [[1, "x"], {"a": 1}, [], [{}]]
gd = qt.get("/api/thu-hoi").json()["luat"][0]["giai_doan_id"]
BG = {"khach_id": K, "dong": [], "ngay_tao": "2026-12-10"}
for j in LA:
    if j:  # [] = để trống = mặc định "chờ chia lại" (đúng ý)
        kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd, "bat": True, "thu_hoi_phut": 60, "thu_ve": j}]}).status_code == 400, f"luật thu hồi: thu_ve={j!r} -> 400")
    kiem(qt.post("/api/luat-nhac", json={"ten": "L", "dieu_kien": j, "so_ngay": 5, "ten_viec": "x"}).status_code == 400, f"luật nhắc: dieu_kien={j!r} -> 400")
    kiem(qt.post("/api/luat-nhac", json={"ten": "L", "giao_cho": j, "so_ngay": 5, "ten_viec": "x"}).status_code == 400, f"luật nhắc: giao_cho={j!r} -> 400")
    kiem(qt.post("/api/bao-gia", json=dict(BG, co_hoi_id=j)).status_code == 400, f"báo giá: co_hoi_id={j!r} -> 400")
    kiem(qt.post("/api/bao-gia", json=dict(BG, chien_dich_id=j)).status_code == 400, f"báo giá: chien_dich_id={j!r} -> 400")
tong_ket()
sys.exit(1 if any(not ok for ok, _ in KET_QUA) else 0)
