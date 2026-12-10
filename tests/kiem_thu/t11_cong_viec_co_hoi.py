"""KT: công việc / cơ hội / chiến dịch — dữ liệu biên + quy tắc."""
import json
from khung import *
chuan_bi()
qt, sa, nv1, nv2 = vao("qt"), vao("sa"), vao("nv1"), vao("nv2")
K = qt.post("/api/khach", json={"ten": "K", "sdt": "0911300001"}).json()["id"]
def show(ten, r, mong=None):
    ok = (r.status_code in mong) if mong else None
    print(f"   {ten:46} -> {r.status_code} {r.text[:90] if r.status_code != 200 else ''}")
    if ok is False: kiem(False, f"{ten}: mong {mong}, được {r.status_code}", r.text[:100])
    return r
print("== Công việc")
show("kết thúc trước bắt đầu", qt.post("/api/cong-viec", json={"ten": "a", "bat_dau": "2026-12-11T10:00:00", "ket_thuc": "2026-12-11T09:00:00"}), (400,))
show("bắt đầu năm 1900", qt.post("/api/cong-viec", json={"ten": "a", "bat_dau": "1900-01-01T10:00:00", "ket_thuc": "1900-01-01T11:00:00"}))
show("bắt đầu năm 9999", qt.post("/api/cong-viec", json={"ten": "a", "bat_dau": "9999-12-31T10:00:00", "ket_thuc": "9999-12-31T11:00:00"}))
show("việc kéo dài 500 năm", qt.post("/api/cong-viec", json={"ten": "a", "bat_dau": "2026-12-11T10:00:00", "ket_thuc": "2526-12-11T11:00:00"}))
show("ngày không múi giờ vs có múi giờ", qt.post("/api/cong-viec", json={"ten": "a", "bat_dau": "2026-12-11T10:00:00Z", "ket_thuc": "2026-12-11T11:00:00+07:00"}))
cv = qt.post("/api/cong-viec", json={"ten": "Cha", "khach": [K]}).json()["id"]
con = qt.post("/api/cong-viec", json={"ten": "Con", "cha_id": cv}); print("   tạo việc con:", con.status_code, con.text[:80]); con = con.json().get("id")
show("cha là chính nó", qt.put(f"/api/cong-viec/{cv}", json={"cha_id": cv}), (400,))
show("vòng lặp cha<->con", qt.put(f"/api/cong-viec/{cv}", json={"cha_id": con}), (400,))
show("trạng thái lạ", qt.post(f"/api/cong-viec/{cv}/trang-thai", json={"trang_thai": "hack"}), (400,))
for sao in (0, 6, -1, 3.5, "5", 99999):
    show(f"đánh giá sao={sao!r} khi hoàn thành", qt.post(f"/api/cong-viec/{cv}/trang-thai", json={"trang_thai": "xong", "sao": sao}))
show("mở lại việc", qt.post(f"/api/cong-viec/{cv}/trang-thai", json={"trang_thai": "dang_lam"}))
show("xoá việc cha còn việc con", qt.delete(f"/api/cong-viec/{cv}"))
r = qt.post("/api/cong-viec", json={"ten": "lặp", "khach": [K], "bat_dau": "2026-12-11T10:00:00", "ket_thuc": "2026-12-11T11:00:00", "lap": {"kieu": "ngay", "so": 1, "den": "2036-12-11"}}); print("   việc lặp hằng ngày 10 năm ->", r.status_code, r.text[:90])
r = qt.post("/api/di-tuyen", json={"ten": "x", "khach": [K], "bat_dau": "2026-12-11", "lap": "ngay", "so_lan": 100000}); print("   đi tuyến 100.000 lần ->", r.status_code, r.text[:100])
r = qt.post("/api/di-tuyen", json={"ten": "x", "khach": [K], "bat_dau": "2026-12-11", "den": "2099-12-31", "lap": "ngay"}); print("   đi tuyến đến 2099 ->", r.status_code, r.text[:100])
print("== Cơ hội")
cd = qt.post("/api/chien-dich", json={"ten": "CD"}).json()["id"]
co = qt.post("/api/co-hoi", json={"chien_dich_id": cd, "khach_id": K, "phu_trach_id": IDS["qt"]}).json()["id"]
for nhan, body in (("xác suất 150", {"xac_suat": 150}), ("xác suất -5", {"xac_suat": -5}), ("số tiền âm", {"doanh_thu": -1000}), ("số tiền 1e30", {"doanh_thu": 1e30}),
                   ("số tiền thập phân", {"doanh_thu": 1000.5}), ("số tiền chuỗi 'abc'", {"doanh_thu": "abc"}), ("tên 5000 ký tự", {"ten": "x" * 5000})):
    show(f"cơ hội {nhan}", qt.put(f"/api/co-hoi/{co}", json=body), (400,))
for nhan, body in (("thắng không doanh thu", {"ket_qua": "thang"}), ("thắng doanh thu âm", {"ket_qua": "thang", "doanh_thu": -5}), ("thất bại không lý do", {"ket_qua": "that_bai"}), ("kết quả lạ", {"ket_qua": "xyz"})):
    show(f"kết quả: {nhan}", qt.post(f"/api/co-hoi/{co}/ket-qua", json=body))
show("sửa cơ hội đã kết thúc", qt.put(f"/api/co-hoi/{co}", json={"so_tien": 5}))
show("chuyển bước sang bước không có", qt.put(f"/api/co-hoi/{co}", json={"buoc_id": 99999}), (400, 404))
show("xoá chiến dịch có cơ hội", qt.delete(f"/api/chien-dich/{cd}"))
show("cơ hội xoá rồi khôi phục chiến dịch", qt.post(f"/api/chien-dich/{cd}/khoi-phuc"))
show("sao chép chiến dịch lấy cơ hội", qt.post(f"/api/chien-dich/{cd}/sao-chep", json={"ten": "Bản sao", "lay_co_hoi": True}))
print("== Trộn / nhận cơ hội")
cd2 = qt.post("/api/chien-dich", json={"ten": "CD2", "cach_chia": "tay", "nguoi": [{"nguoi_dung_id": IDS["nv1"]}, {"nguoi_dung_id": IDS["nv2"]}], "cho_giay": 0}).json()
print("   chiến dịch 2:", cd2.get("id"), cd2.get("cach_chia"))
ks = [qt.post("/api/khach", json={"ten": f"KC{i}", "sdt": f"09113100{i:02d}"}).json()["id"] for i in range(4)]
ch2 = [qt.post("/api/co-hoi", json={"chien_dich_id": cd2["id"], "khach_id": k}).json().get("id") for k in ks]
print("   cơ hội chưa có người:", ch2)
show("nv1 nhận cơ hội", nv1.post(f"/api/co-hoi/{ch2[0]}/nhan"))
show("nv2 nhận lại cơ hội đã có người", nv2.post(f"/api/co-hoi/{ch2[0]}/nhan"), (409,))
show("trộn chia cho người không tham gia", qt.post(f"/api/chien-dich/{cd2['id']}/tron", json={"nguoi_ids": [IDS["kt"]], "chay_thu": False}))
show("trộn chia đều chạy thử", qt.post(f"/api/chien-dich/{cd2['id']}/tron", json={"nguoi_ids": [IDS["nv1"], IDS["nv2"]], "chay_thu": True}))
show("trộn người đã nghỉ", qt.post(f"/api/chien-dich/{cd2['id']}/tron", json={"nguoi_ids": [IDS["nghi"]], "chay_thu": False}), (400,))
show("hàng loạt cơ hội: xoá của người khác", nv2.post("/api/co-hoi/hang-loat-viec", json={"ids": [ch2[0]], "hanh_dong": "xoa"}))
tong_ket()
