"""KT: gắn mã số của công ty khác / của đối tượng không được xem vào dữ liệu của mình (rò rỉ qua quan hệ)."""
import json
from khung import *
chuan_bi()
C = {t: vao(t) for t in ("qt", "sa", "nv1", "nv2", "tahq")}
T, V = C["tahq"], C["qt"]
chT = T.get("/api/cau-hinh").json()
# dữ liệu bí mật bên TAHICO
kT = T.post("/api/khach", json={"ten": "KHÁCH BÍ MẬT TAHICO", "sdt": "0988000001"}).json()["id"]
cvT = T.post("/api/cong-viec", json={"ten": "VIỆC BÍ MẬT TAHICO", "khach": [kT]}).json()["id"]
daT = T.post("/api/du-an", json={"ten": "DỰ ÁN BÍ MẬT TAHICO"}).json()["id"]
cdT = T.post("/api/chien-dich", json={"ten": "CD BÍ MẬT TAHICO"}).json()["id"]
spT = T.post("/api/san-pham", json={"ma": "BM1", "ten": "SP BÍ MẬT TAHICO", "gia_le": 1}).json()["id"]
bgT = T.post("/api/bao-gia", json={"khach_id": kT, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1}]}).json()["id"]
qtT = T.post("/api/quy-trinh-mau", json={"ten": "QT BÍ MẬT", "buoc": [{"ten": "b", "han_so": 1, "han_dv": "gio"}]})
print("TAHICO ids:", dict(k=kT, cv=cvT, da=daT, cd=cdT, sp=spT, bg=bgT), "qt:", qtT.status_code)
chV = V.get("/api/cau-hinh").json(); nguon, htt = chV["nguon_don"][0]["id"], chV["hinh_thuc_tt"][0]["id"]
kV = V.post("/api/khach", json={"ten": "KH VENTEK", "sdt": "0911000777"}).json()["id"]
cvV = V.post("/api/cong-viec", json={"ten": "CV VENTEK"}).json()["id"]
daV = V.post("/api/du-an", json={"ten": "DA VENTEK"}).json()["id"]
cdV = V.post("/api/chien-dich", json={"ten": "CD VENTEK"}).json()["id"]
bi_mat = ["BÍ MẬT", "0988000001", "bi mat"]
def lo(r): 
    s = r.text; return any(x.lower() in s.lower() for x in bi_mat)
def thu(ten, r):
    ok = r.status_code in (200, 201)
    kiem(not ok or not lo(r), f"{ten} -> {r.status_code}" + (" [CHẤP NHẬN ID công ty khác]" if ok else ""), r.text[:140])
    return ok
print("== Gắn mã số của TAHICO vào dữ liệu VENTEK")
thu("việc gắn khách TAHICO", V.post("/api/cong-viec", json={"ten": "a", "khach": [kT]}))
thu("việc thuộc dự án TAHICO", V.post("/api/cong-viec", json={"ten": "a", "du_an_id": daT}))
thu("việc có cha là việc TAHICO", V.post("/api/cong-viec", json={"ten": "a", "cha_id": cvT}))
thu("việc giao cho người TAHICO", V.post("/api/cong-viec", json={"ten": "a", "nguoi_lam": [IDS["tahq"]]}))
thu("việc loại_id của TAHICO", V.post("/api/cong-viec", json={"ten": "a", "loai_id": chT["loai_cong_viec"][0]["id"]}))
thu("liên kết việc VENTEK với việc TAHICO", V.post(f"/api/cong-viec/{cvV}/lien-ket", json={"cong_viec_id": cvT}))
thu("việc: quy_trinh_id TAHICO", V.post("/api/cong-viec", json={"ten": "a", "quy_trinh_id": 1}))
thu("dự án thành viên TAHICO", V.post("/api/du-an", json={"ten": "a", "thanh_vien": [IDS["tahq"]]}))
thu("dự án sửa thêm thành viên TAHICO", V.put(f"/api/du-an/{daV}", json={"thanh_vien": [IDS["tahq"]]}))
thu("chiến dịch người TAHICO", V.post("/api/chien-dich", json={"ten": "a", "nguoi": [{"nguoi_dung_id": IDS["tahq"]}]}))
thu("chiến dịch sửa quản lý TAHICO", V.put(f"/api/chien-dich/{cdV}", json={"nguoi": [{"nguoi_dung_id": IDS["tahq"], "quan_ly": True}]}))
thu("cơ hội vào chiến dịch TAHICO", V.post("/api/co-hoi", json={"chien_dich_id": cdT, "khach_id": kV}))
thu("cơ hội khách TAHICO", V.post("/api/co-hoi", json={"chien_dich_id": cdV, "khach_id": kT}))
thu("sao chép chiến dịch TAHICO", V.post(f"/api/chien-dich/{cdT}/sao-chep", json={"ten": "x"}))
thu("kanban chiến dịch TAHICO", V.get(f"/api/chien-dich/{cdT}/kanban"))
thu("báo giá khách TAHICO", V.post("/api/bao-gia", json={"khach_id": kT, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1}]}))
thu("báo giá dòng sản phẩm TAHICO", V.post("/api/bao-gia", json={"khach_id": kV, "dong": [{"san_pham_id": spT, "so_luong": 1}]}))
thu("đơn: dòng sản phẩm TAHICO", V.post("/api/don-hang", json={"khach_id": kV, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "dong": [{"san_pham_id": spT, "so_luong": 1}]}))
thu("đơn: nguồn đơn TAHICO", V.post("/api/don-hang", json={"khach_id": kV, "nguon_don_id": chT["nguon_don"][0]["id"], "hinh_thuc_tt_id": htt, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1}]}))
thu("đơn: cơ hội / chiến dịch TAHICO", V.post("/api/don-hang", json={"khach_id": kV, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "chien_dich_id": cdT, "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1}]}))
thu("đơn: người thực hiện TAHICO", V.post("/api/don-hang", json={"khach_id": kV, "nguon_don_id": nguon, "hinh_thuc_tt_id": htt, "nguoi_thuc_hien_id": IDS["tahq"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 1}]}))
thu("sản phẩm nhóm của TAHICO", V.post("/api/san-pham", json={"ma": "ZZ1", "ten": "x", "gia_le": 1, "nhom_id": chT["nhom_san_pham"][0]["id"]}))
thu("sản phẩm đơn vị tính TAHICO", V.post("/api/san-pham", json={"ma": "ZZ2", "ten": "x", "gia_le": 1, "don_vi_id": chT["don_vi_tinh"][0]["id"]}))
thu("áp quy trình mẫu TAHICO", V.post(f"/api/quy-trinh-mau/{qtT.json().get('id', 1)}/ap", json={"khach_id": kV}))
thu("xem quy trình mẫu TAHICO", V.get(f"/api/quy-trinh-mau/{qtT.json().get('id', 1)}"))
thu("di tuyến khách TAHICO", V.post("/api/di-tuyen", json={"ten": "x", "khach": [kT], "bat_dau": "2026-12-11", "lap": "ngay"}))
thu("khach-ids cơ hội TAHICO", V.post("/api/co-hoi/khach-ids", json={"ids": [1, 2, 3]}))
thu("thùng rác", V.get("/api/thung-rac"))
thu("bộ lọc cài đặt riêng", V.get("/api/cai-dat-rieng/cot_khach"))
thu("khách: liên hệ trùng SĐT TAHICO (dò)", V.get("/api/khach/kiem-sdt", params={"sdt": "0988000001"}))
thu("thông báo: đọc id 1..5 của người khác", V.post("/api/thong-bao/doc", json={"ids": [1, 2, 3, 4, 5]}))
thu("nhập Excel khách (ghi_de) khách TAHICO", V.post("/api/khach/nhap", files={"tep": ("a.xlsx", b"x")}, data={"chay_thu": "true"}))
r = V.get("/api/cau-hinh").text; kiem("TAHICO" not in r and "tahq" not in r.lower(), "cấu hình VENTEK không chứa tên người / dữ liệu TAHICO")
r = V.get("/api/toi").json(); print("   /api/toi của Admin VENTEK, công ty:", [c["ma"] for c in r["cong_ty"]])
# Người dùng ở /api/cau-hinh có gồm TAHICO?
nd = [x["ten_dang_nhap"] for x in V.get("/api/cau-hinh").json()["nguoi_dung"] if "ten_dang_nhap" in x]
kiem("tahq" not in nd and "tahnv" not in nd, "danh sách người dùng VENTEK không lẫn người TAHICO", str(nd))
tong_ket()
