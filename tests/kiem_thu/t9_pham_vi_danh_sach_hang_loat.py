"""KT: phạm vi khi làm hàng loạt, danh sách, báo cáo, gộp khách, chuyển phụ trách, thu hồi, nghỉ việc."""
import json
from khung import *
chuan_bi()
C = {t: vao(t) for t in ("qt", "sa", "tn", "nv1", "nv2", "nv3", "kt", "cx", "mk", "bgd", "tahq")}
ch = C["qt"].get("/api/cau-hinh").json()
gd = {x["ten"]: x["id"] for x in ch["giai_doan"]}
nhom = ch["nhom"][0]["id"]
def khach(c, ten, sdt, **kw):
    r = c.post("/api/khach", json=dict({"ten": ten, "sdt": sdt}, **kw)); assert r.status_code == 200, r.text; return r.json()["id"]
k1 = khach(C["nv1"], "K của nv1", "0911100001"); k2 = khach(C["nv2"], "K của nv2", "0911100002"); k3 = khach(C["nv3"], "K của nv3 (CSKH)", "0911100003")
kS = khach(C["sa"], "K của sa", "0911100004"); kT = khach(C["tahq"], "K TAHICO", "0911100005")
print("== A. Hàng loạt (nv1 chọn khách người khác lẫn của mình)")
for hd, gt in (("giai_doan", gd["Khách hàng tiềm năng"]), ("nhom", nhom), ("phu_trach", IDS["nv1"]), ("xoa", None), ("nguon", [1]), ("lien_quan", IDS["nv1"])):
    r = C["nv1"].post("/api/khach/hang-loat", json={"ids": [k1, k2, k3, kS, kT], "hanh_dong": hd, "gia_tri": gt})
    print(f"   {hd:12} -> {r.status_code} {r.text[:170]}")
for kid, ten in ((k2, "nv2"), (k3, "nv3"), (kS, "sa"), (kT, "TAHICO")):
    j = C["qt"].get(f"/api/khach/{kid}").json() if kid != kT else {}
    if j: print(f"      khách {ten}: giai_doan={j.get('giai_doan_id')} nhom={j.get('nhom_id')} phu_trach={j.get('phu_trach_id')}", "ĐÃ BỊ XOÁ" if j.get("xoa_luc") else "")
print("== B. Chuyển phụ trách")
r = C["nv1"].post(f"/api/khach/{k1}/phu-trach", json={"nguoi_dung_id": IDS["nv3"]}); print("   nv1 đẩy khách cho nv3 (khác phòng) ->", r.status_code, r.text[:90])
r = C["nv1"].post(f"/api/khach/{k1}/phu-trach", json={"nguoi_dung_id": IDS["nghi"]}); print("   đẩy cho người đã nghỉ ->", r.status_code, r.text[:90])
r = C["nv2"].post(f"/api/khach/{k1}/phu-trach", json={"nguoi_dung_id": IDS["nv2"]}); print("   nv2 giật khách của nv1 ->", r.status_code, r.text[:90])
r = C["nv2"].put(f"/api/khach/{k1}", json={"phu_trach_id": IDS["nv2"]}); print("   nv2 PUT phu_trach_id khách nv1 ->", r.status_code)
r = C["nv1"].put(f"/api/khach/{k1}", json={"phu_trach_id": IDS["nv3"]}); print("   nv1 PUT phu_trach_id sang nv3 (bỏ qua nút chuyển) ->", r.status_code, r.text[:90])
j = C["qt"].get(f"/api/khach/{k1}").json(); print("      phụ trách hiện:", j["phu_trach_id"], "(nv1=%d nv3=%d)" % (IDS["nv1"], IDS["nv3"]))
print("== C. Gộp khách")
r = C["nv1"].post(f"/api/khach/{k1}/gop", json={"bo_id": k2}); print("   nv1 gộp khách nv2 vào khách mình ->", r.status_code, r.text[:90])
r = C["tn"].post(f"/api/khach/{k1}/gop", json={"bo_id": k2}); print("   Trưởng nhóm (merge T) gộp nv1+nv2 ->", r.status_code, r.text[:80])
r = C["tn"].post(f"/api/khach/{k1}/gop", json={"bo_id": k1}); print("   gộp khách với chính nó ->", r.status_code, r.text[:80])
print("== D. Danh sách / báo cáo — người chỉ thấy số của mình")
for who in ("nv1", "nv3", "tn", "cx", "mk"):
    r = C[who].get("/api/khach"); n = r.json().get("tong") if r.status_code == 200 else r.status_code
    print(f"   {who:3} thấy {n} khách")
for who in ("nv1", "tn", "nv3"):
    for loai in ("telesales", "nhan-vien", "cong-viec", "phong-ban", "khach-hang", "san-pham", "chien-dich"):
        r = C[who].get(f"/api/bao-cao/{loai}")
        if r.status_code == 200:
            j = r.json(); nguoi = [x["ten"] for x in (j.get("lua_chon") or {}).get("nguoi", [])] if isinstance(j, dict) else []
            dong = [x.get("ten") for x in j.get("dong", [])] if isinstance(j, dict) and isinstance(j.get("dong"), list) else []
            print(f"   {who:3} báo cáo {loai:11}: dropdown người={nguoi[:12]} dòng={dong[:8]}")
print("== E. Chọn nguoi_id của người khác ở báo cáo nhân viên")
r = C["nv1"].get("/api/bao-cao/nhan-vien", params={"nguoi_id": IDS["bgd"]}); print("   nv1 xem số của bgd ->", r.status_code, r.text[:150])
r = C["nv1"].get("/api/bao-cao/telesales", params={"phu_trach_id": IDS["nv2"]}); print("   nv1 lọc telesales người khác ->", r.status_code, json.dumps(r.json().get("tong"), ensure_ascii=False)[:100] if r.status_code == 200 else r.text[:80])
r = C["nv1"].get("/api/ban-hang/xep-hang"); print("   nv1 xếp hạng:", r.status_code, json.dumps(r.json(), ensure_ascii=False)[:300])
print("== F. Nghỉ việc")
r = C["qt"].post(f"/api/nguoi-dung/{IDS['nv1']}/nghi-viec", json={"nhan_id": IDS["tahq"]}); print("   nhận khách là người công ty khác ->", r.status_code, r.text[:90])
r = C["qt"].post(f"/api/nguoi-dung/{IDS['nv1']}/nghi-viec", json={"nhan_id": IDS["nv2"]}); print("   cho nv1 nghỉ, giao nv2 ->", r.status_code, r.text[:90])
r = C["nv1"].get("/api/khach"); print("   nv1 (đã nghỉ, phiên cũ còn) /api/khach ->", r.status_code, r.text[:80])
r = C["nv1"].post("/api/khach", json={"ten": "sau nghỉ", "sdt": "0911100099"}); print("   nv1 phiên cũ tạo khách ->", r.status_code, r.text[:80])
kiem(r.status_code in (401, 403), "người đã nghỉ việc với phiên cũ không tạo được khách", r.status_code)
tong_ket()
