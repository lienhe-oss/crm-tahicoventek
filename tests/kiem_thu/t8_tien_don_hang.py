"""KT: tiền / số lượng âm, thập phân, thanh toán, trạng thái đơn, sửa đơn sau khi thu, đua 2 người thu cùng lúc."""
import concurrent.futures as cf
from khung import *
chuan_bi()
qt, sa, kt, nv1 = vao("qt"), vao("sa"), vao("kt"), vao("nv1")
ch = qt.get("/api/cau-hinh").json()
nguon, htt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][0]["id"]
K = qt.post("/api/khach", json={"ten": "Khách tiền", "sdt": "0911777001"}).json()["id"]
def don(dong, **kw):
    return qt.post("/api/don-hang", json=dict({"khach_id": K, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": dong}, **kw))
print("== A. Số âm / thập phân / lớn")
cases = [("SL âm", [{"ten": "x", "so_luong": -1, "don_gia": 1000}], {}), ("SL 0", [{"ten": "x", "so_luong": 0, "don_gia": 1000}], {}),
         ("giá âm", [{"ten": "x", "so_luong": 1, "don_gia": -1000}], {}), ("SL 0.0004", [{"ten": "x", "so_luong": 0.0004, "don_gia": 1000}], {}),
         ("SL 2.5", [{"ten": "x", "so_luong": 2.5, "don_gia": 1001}], {}), ("giá 10.5đ", [{"ten": "x", "so_luong": 1, "don_gia": 10.5}], {}),
         ("giá 1e15", [{"ten": "x", "so_luong": 1e9, "don_gia": 10**13}], {}), ("CK âm", [{"ten": "x", "so_luong": 1, "don_gia": 1000}], {"ck_gia_tri": -500}),
         ("CK > tổng", [{"ten": "x", "so_luong": 1, "don_gia": 1000}], {"ck_gia_tri": 5000}), ("phí ship âm", [{"ten": "x", "so_luong": 1, "don_gia": 1000}], {"phi_van_chuyen": -999}),
         ("VAT 1000%", [{"ten": "x", "so_luong": 1, "don_gia": 1000}], {"vat": 1000}), ("VAT âm", [{"ten": "x", "so_luong": 1, "don_gia": 1000, "vat": -10}], {}),
         ("SL chuỗi '1,5'", [{"ten": "x", "so_luong": "1,5", "don_gia": 1000}], {}), ("SL 'NaN'", [{"ten": "x", "so_luong": "NaN", "don_gia": 1000}], {}),
         ("SL 'inf'", [{"ten": "x", "so_luong": "inf", "don_gia": 1000}], {}), ("giá '1e3'", [{"ten": "x", "so_luong": 1, "don_gia": "1e3"}], {}),
         ("giá '１０００'", [{"ten": "x", "so_luong": 1, "don_gia": "１０００"}], {}), ("tổng = 0", [{"ten": "x", "so_luong": 1, "don_gia": 0}], {}),
         ("301 dòng", [{"ten": "x", "so_luong": 1, "don_gia": 1}] * 301, {})]
for ten, dong, kw in cases:
    r = don(dong, **kw)
    j = r.json()
    print(f"   {ten:16} -> {r.status_code}", (f"tổng={j['tong_cong']} tiền_hàng={j.get('tien_hang')}" if r.status_code == 200 else j.get("detail", "")[:70]))
    if r.status_code == 200 and j["tong_cong"] < 0: kiem(False, f"đơn có tổng ÂM: {ten}")
    if r.status_code == 500: kiem(False, f"{ten} gây 500")
print("== B. Thanh toán")
d = don([{"ten": "x", "so_luong": 1, "don_gia": 1000000}]).json(); did = d["id"]
print("   trạng thái mới:", d["trang_thai"])
r = qt.post(f"/api/don-hang/{did}/thu", json={"so_tien": 1000}); print("   thu khi chờ duyệt ->", r.status_code)
r = qt.post(f"/api/don-hang/{did}/duyet"); print("   duyệt ->", r.status_code, r.json().get("trang_thai"))
for st in (-5, 0, 0.5, "abc", "1e3", 10**20, 1000001, None):
    r = qt.post(f"/api/don-hang/{did}/thu", json={"so_tien": st}); print(f"   thu {st!r:>8} ->", r.status_code, (r.json().get("da_thu") if r.status_code == 200 else r.json().get("detail", "")[:60]))
    if r.status_code == 500: kiem(False, f"thu so_tien={st!r} gây 500")
# hiện đã thu bao nhiêu (None = thu hết còn lại)
d = qt.get(f"/api/don-hang/{did}").json(); print("   đã thu:", d["da_thu"], "/", d["tong_cong"])
kiem(d["da_thu"] <= d["tong_cong"], "đã thu không vượt tổng")
print("== C. Sửa đơn sau khi thu đủ")
r = qt.put(f"/api/don-hang/{did}", json={"dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]}); print("   giảm tổng cộng dưới số đã thu ->", r.status_code, r.text[:140])
d2 = qt.get(f"/api/don-hang/{did}").json(); print("   sau sửa: tổng", d2["tong_cong"], "đã thu", d2["da_thu"])
kiem(d2["da_thu"] <= d2["tong_cong"], "sau khi sửa đơn, đã thu vẫn ≤ tổng cộng (không bị thu thừa)", f"da_thu={d2['da_thu']} tong={d2['tong_cong']}")
r = qt.post(f"/api/don-hang/{did}/huy", json={"ly_do": "x"}); kiem(r.status_code in (400, 409), "đơn đã thu tiền không huỷ được", r.status_code)
print("== D. Trạng thái")
d = don([{"ten": "x", "so_luong": 1, "don_gia": 5000}]).json(); did2 = d["id"]
r = qt.post(f"/api/don-hang/{did2}/hoan-thanh"); kiem(r.status_code == 400, "hoàn thành đơn chưa duyệt bị chặn", r.status_code)
qt.post(f"/api/don-hang/{did2}/duyet"); r = qt.post(f"/api/don-hang/{did2}/duyet"); kiem(r.status_code == 400, "duyệt 2 lần bị chặn", r.status_code)
r = qt.post(f"/api/don-hang/{did2}/huy", json={"ly_do": "kiểm"}); print("   huỷ ->", r.status_code)
r = qt.post(f"/api/don-hang/{did2}/duyet"); kiem(r.status_code == 400, "duyệt lại đơn đã huỷ bị chặn", r.status_code)
r = qt.put(f"/api/don-hang/{did2}", json={"ghi_chu": "sửa sau huỷ"}); kiem(r.status_code in (400, 403), "sửa đơn đã huỷ bị chặn", r.status_code)
r = qt.post(f"/api/don-hang/{did2}/thu", json={"so_tien": 1}); kiem(r.status_code == 400, "thu tiền đơn đã huỷ bị chặn", r.status_code)
print("== E. Người tạo tự duyệt + nv1")
r = nv1.post("/api/don-hang", json={"khach_id": nv1.post("/api/khach", json={"ten": "K nv1", "sdt": "0911777002"}).json()["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1000}]})
print("   nv1 tạo đơn ->", r.status_code, r.json().get("trang_thai"))
ndid = r.json()["id"]
r = nv1.post(f"/api/don-hang/{ndid}/duyet"); print("   nv1 tự duyệt (không có ô Duyệt) ->", r.status_code)
r = nv1.put(f"/api/don-hang/{ndid}", json={"nguoi_thuc_hien_id": IDS["qt"], "trang_thai": "da_duyet", "da_thu": 5000, "tong_cong": 1}); print("   nv1 PUT thêm trường trạng_thai / da_thu / tong_cong ->", r.status_code)
j = nv1.get(f"/api/don-hang/{ndid}").json(); print("      => trạng thái:", j["trang_thai"], "da_thu:", j["da_thu"], "tong:", j["tong_cong"])
kiem(j["trang_thai"] == "cho_duyet" and j["da_thu"] == 0 and j["tong_cong"] == 1000, "không ghi đè trạng thái / đã thu / tổng cộng qua PUT")
print("== F. Đua: 2 phiếu thu cùng lúc cho 1 đơn còn thiếu 1.000.000đ")
d = don([{"ten": "x", "so_luong": 1, "don_gia": 1000000}]).json(); did3 = d["id"]; qt.post(f"/api/don-hang/{did3}/duyet")
CL = [vao("qt") for _ in range(6)]
def thu_ne(i):
    c = CL[i]
    return c.post(f"/api/don-hang/{did3}/thu", json={"so_tien": 1000000}).status_code
with cf.ThreadPoolExecutor(6) as ex: kq = list(ex.map(thu_ne, range(6)))
print("   kết quả 6 lần thu đồng thời:", kq)
j = qt.get(f"/api/don-hang/{did3}").json(); print("   đã thu =", j["da_thu"], "/ tổng", j["tong_cong"])
kiem(j["da_thu"] <= j["tong_cong"] and kq.count(200) == 1 and 500 not in kq, "6 lần thu cùng lúc chỉ 1 lần thành công, không lỗi 500", f"{kq} da_thu={j['da_thu']}")
tong_ket()
