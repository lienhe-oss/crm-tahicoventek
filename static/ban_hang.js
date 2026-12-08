"use strict";
// 08/12/2026 Lượt 4: Bán hàng — sản phẩm, báo giá, đơn hàng, thanh toán, mẫu in.
// Tệp riêng cho gọn (app.js đã dài). Nạp TRƯỚC app.js; chỉ khai báo hàm / hằng, không chạy gì ở ngoài hàm
// (các hàm dùng chung h, api, thu, hop, khung, chay… nằm ở app.js, gọi lúc chạy nên không lệ thuộc thứ tự nạp).

// ---------------------------------------------------------------- dùng chung
const TRANG_BAN = new Set(["san_pham", "bao_gia", "don_hang"]);
function tabBan(dang) {
  // 08/12/2026 Lượt 5E: tab đầu "Người bán hàng xuất sắc" (ai xem được đơn hàng)
  return (co("don_hang") ? [["xep_hang", "Người bán hàng xuất sắc", "#/xep-hang"]] : []).map(([q, t, l]) => [t, l, q === dang]).concat([["san_pham", "Sản phẩm", "#/san-pham"], ["bao_gia", "Báo giá", "#/bao-gia"], ["don_hang", "Đơn hàng", "#/don-hang"]]
    .filter(([q]) => co(q) && TRANG_BAN.has(q))
    .map(([q, t, l]) => [t, l, q === dang]));
}
function linkBan() { return co("don_hang") ? "#/xep-hang" : co("san_pham") ? "#/san-pham" : "#/sap-co/ban"; }
const soTien = (v) => { const n = String(v ?? "").replace(/[^\d]/g, ""); return n ? +n : 0; };
function oTien(v, them) {  // ô nhập tiền: gõ số, tự thêm dấu chấm ngăn nghìn
  const e = h("input", { inputmode: "numeric", value: v ? (+v).toLocaleString("vi-VN") : "", placeholder: "0", ...(them || {}) });
  e.addEventListener("input", () => { const n = soTien(e.value); const dau = e.selectionStart === e.value.length; e.value = n ? n.toLocaleString("vi-VN") : ""; if (dau) e.setSelectionRange(e.value.length, e.value.length); });
  return e;
}
const tenDm = (ma, id) => (timTheoId(S.ch[ma] || [], id) || {}).ten || "";
const anhSp = (sp, co_) => sp.co_anh ? h("img", { class: "anh-sp" + (co_ ? " " + co_ : ""), src: `/api/san-pham/${sp.id}/anh?v=${encodeURIComponent(sp.sua_luc || "")}`, alt: "", loading: "lazy" })
  : h("span", { class: "anh-sp trong-anh" + (co_ ? " " + co_ : ""), "aria-hidden": "true" }, "📦");

// ---------------------------------------------------------------- 4A: Sản phẩm
const locSp = () => (S.locSp = S.locSp || { tab: "tat_ca", q: "", nhom_id: "", thuong_hieu_id: "", sap_xep: "moi", trang: 1 });

async function trangSanPham() {
  const L = locSp();
  const t = new URLSearchParams();
  for (const [k, v] of Object.entries(L)) if (v !== "" && v !== null) t.set(k, v);
  t.set("so_dong", 50);
  const d = await thu(() => api("GET", "/api/san-pham?" + t));
  const doi = (k) => (e) => { L[k] = e.target.value; L.trang = 1; chay(); };
  const tim = h("input", { type: "search", placeholder: "Tìm tên / mã / mã vạch…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const nhom = chonCay(dangDung(S.ch.nhom_san_pham || []), L.nhom_id, "Mọi nhóm sản phẩm"); nhom.onchange = doi("nhom_id");
  const th = chon(dangDung(S.ch.thuong_hieu || []), L.thuong_hieu_id, "Mọi thương hiệu"); th.onchange = doi("thuong_hieu_id");
  const sx = h("select", { "aria-label": "Sắp xếp" }, [["moi", "Mới thêm trước"], ["ten", "Tên A→Z"], ["ma", "Mã A→Z"], ["gia", "Giá cao trước"]].map(([v, x]) => h("option", { value: v, selected: L.sap_xep === v }, x)));
  sx.onchange = doi("sap_xep");
  const coGiaMua = co("loi_nhuan_don");
  const tongTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const tab = (m, ten) => h("button", { class: L.tab === m ? "dang" : "", onclick: () => { L.tab = m; L.trang = 1; chay(); } }, ten, h("b", {}, d.dem[m]));
  khung("ban", "Bán hàng", tabBan("san_pham"), [
    h("div", { class: "thanh-loc" },
      co("san_pham", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/san-pham/them") }, "+ Thêm sản phẩm") : null,
      tim, nhom, th, sx,
      co("san_pham", "them") ? h("button", { class: "nut", onclick: hopNhapSanPham }, "Nhập Excel") : null,
      co("download_san_pham") ? h("button", { class: "nut", onclick: async () => { const q = new URLSearchParams(t); q.delete("trang"); q.delete("so_dong"); await thu(() => taiTep("/api/san-pham/xuat?" + q, "san_pham.xlsx")); thongBao("Đã tải Excel"); } }, "Tải Excel") : null),
    h("div", { class: "chip-gd nhom-nut", style: "margin-bottom:10px" }, tab("tat_ca", "Tất cả"), tab("moi", "Mới (30 ngày)"), tab("ngung_ban", "Ngừng bán"), tab("da_xoa", "Đã xoá")),
    d.san_pham.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-sp" },
      h("thead", {}, h("tr", {}, ["", "Tên sản phẩm", "Mã", "Nhóm", "Đơn vị", "Giá bán lẻ", "Giá bán buôn", coGiaMua ? "Giá mua" : null].filter((x) => x !== null).map((x) => h("th", {}, x)))),
      h("tbody", {}, d.san_pham.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/san-pham/" + x.id) },
        h("td", { class: "o-anh" }, anhSp(x)),
        h("td", { class: "o-ten-sp" }, h("a", { href: "#/san-pham/" + x.id, onclick: (e) => e.stopPropagation() }, x.ten),
          x.ngung_ban ? h("span", { class: "nhan-gd", style: "background:#64748b;margin-left:6px" }, "Ngừng bán") : null,
          x.mo_ta_ngan ? h("div", { class: "nho mo-ta-sp" }, x.mo_ta_ngan) : null),
        h("td", {}, x.ma), h("td", {}, tenDm("nhom_san_pham", x.nhom_id)), h("td", {}, tenDm("don_vi_tinh", x.don_vi_id)),
        h("td", { class: "so" }, tien(x.gia_le)), h("td", { class: "so" }, x.gia_buon ? tien(x.gia_buon) : ""),
        coGiaMua ? h("td", { class: "so" }, x.gia_mua ? tien(x.gia_mua) : "") : null)))))
      : h("div", { class: "the trong" }, L.q || L.nhom_id || L.thuong_hieu_id || L.tab !== "tat_ca" ? "Không có sản phẩm khớp bộ lọc." : "Chưa có sản phẩm. Bấm \"+ Thêm sản phẩm\" hoặc \"Nhập Excel\"."),
    d.tong > d.so_dong ? h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
      h("span", {}, `Trang ${L.trang} / ${tongTrang} · ${d.tong.toLocaleString("vi-VN")} sản phẩm`),
      h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›")) : null]);
}

async function trangFormSanPham(id) {
  const sp = id ? await thu(() => api("GET", "/api/san-pham/" + id)) : { ma: "", ten: "", vat: null, gia_le: 0, gia_buon: 0, gia_online: 0, gia_mua: 0 };
  const sua = id ? co("san_pham", "sua") && !sp.da_xoa : co("san_pham", "them");
  const dm = (ma, v, rong) => chon(dangDung(S.ch[ma] || []).concat(v && !dangDung(S.ch[ma] || []).some((x) => x.id === v) ? [timTheoId(S.ch[ma] || [], v)].filter(Boolean) : []), v, rong);
  const o = {
    ma: h("input", { value: sp.ma, maxlength: 60 }), ten: h("input", { value: sp.ten, maxlength: 255 }),
    nhom_id: chonCay(dangDung(S.ch.nhom_san_pham || []), sp.nhom_id, "— Chọn nhóm —"), don_vi_id: dm("don_vi_tinh", sp.don_vi_id, "— Chọn đơn vị —"),
    thuong_hieu_id: dm("thuong_hieu", sp.thuong_hieu_id, "— Chọn thương hiệu —"), xuat_xu_id: dm("xuat_xu", sp.xuat_xu_id, "— Chọn xuất xứ —"),
    mo_ta_ngan: h("input", { value: sp.mo_ta_ngan || "", maxlength: 500 }), mo_ta: h("textarea", { rows: 5 }, sp.mo_ta || ""),
    gia_le: oTien(sp.gia_le), gia_buon: oTien(sp.gia_buon), gia_online: oTien(sp.gia_online), gia_mua: co("loi_nhuan_don") ? oTien(sp.gia_mua) : null,
    vat: h("input", { type: "number", min: 0, max: 100, value: sp.vat ?? "", placeholder: "Trống = không chịu thuế" }),
    dich_vu: h("input", { type: "checkbox", checked: !!sp.dich_vu }), ngung_ban: h("input", { type: "checkbox", checked: !!sp.ngung_ban }),
    trong_luong: h("input", { type: "number", min: 0, value: sp.trong_luong ?? "" }), ma_vach: h("input", { value: sp.ma_vach || "", maxlength: 60 }),
  };
  if (!sua) Object.values(o).forEach((e) => { if (e) e.disabled = true; });
  const luu = async (nut, tiep) => {
    const d = { ma: o.ma.value, ten: o.ten.value, mo_ta_ngan: o.mo_ta_ngan.value, mo_ta: o.mo_ta.value, ma_vach: o.ma_vach.value,
      gia_le: soTien(o.gia_le.value), gia_buon: soTien(o.gia_buon.value), gia_online: soTien(o.gia_online.value), vat: o.vat.value === "" ? null : +o.vat.value,
      dich_vu: o.dich_vu.checked, ngung_ban: o.ngung_ban.checked, trong_luong: o.trong_luong.value === "" ? null : +o.trong_luong.value };
    for (const f of ["nhom_id", "don_vi_id", "thuong_hieu_id", "xuat_xu_id"]) d[f] = o[f].value ? +o[f].value : null;
    if (o.gia_mua) d.gia_mua = soTien(o.gia_mua.value);
    nut.disabled = true;
    try {
      const r = await thu(() => id ? api("PUT", "/api/san-pham/" + id, d) : api("POST", "/api/san-pham", d));
      thongBao(id ? "Đã lưu sản phẩm" : `Đã thêm ${r.ma}`);
      if (tiep) { dieuHuong("#/san-pham/them"); chay(); } else dieuHuong("#/san-pham/" + r.id);
    } catch (_) { /* đã báo */ } finally { nut.disabled = false; }
  };
  const nhan = (t, e, bb, ghi) => h("div", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  let khoiAnh = null;
  if (id) {
    const tep = h("input", { type: "file", accept: "image/*" });
    tep.onchange = async () => {
      const f = tep.files[0]; if (!f) return;
      if (f.size > 10 * 1048576) { thongBao("Ảnh quá 10 MB", true); return; }
      const fd = new FormData(); fd.append("tep", f);
      try { await thu(() => api("POST", `/api/san-pham/${id}/anh`, fd)); thongBao("Đã đổi ảnh"); chay(); } catch (_) { /* đã báo */ }
    };
    khoiAnh = h("section", { class: "the cot-form" }, h("h3", {}, "Ảnh sản phẩm"), anhSp(sp, "to"),
      sua ? h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, h("label", { class: "nut o-tai-tep" }, sp.co_anh ? "Đổi ảnh" : "+ Tải ảnh lên", tep),
        sp.co_anh ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan("Bỏ ảnh sản phẩm?"))) return; await thu(() => api("DELETE", `/api/san-pham/${id}/anh`)); chay(); } }, "Bỏ ảnh") : null) : null,
      h("span", { class: "nho" }, "Ảnh .jpg / .png / .webp, tối đa 10 MB."));
  } else khoiAnh = h("section", { class: "the cot-form" }, h("h3", {}, "Ảnh sản phẩm"), h("p", { class: "nho", style: "margin:0" }, "Lưu sản phẩm trước, rồi tải ảnh lên."));
  khung("ban", "Bán hàng", tabBan("san_pham"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/san-pham" }, "‹ Danh sách sản phẩm")),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1;min-width:200px" }, id ? `${sp.ma} — ${sp.ten}` : "Thêm sản phẩm",
      sp.da_xoa ? h("span", { class: "nhan-gd", style: "background:#64748b;margin-left:8px" }, "Đã xoá") : null),
      id && sp.da_xoa && co("san_pham", "xoa") ? h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("POST", `/api/san-pham/${id}/khoi-phuc`)); thongBao("Đã khôi phục"); chay(); } }, "Khôi phục") : null,
      id && !sp.da_xoa && co("san_pham", "xoa") ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá sản phẩm "${sp.ten}"? Khôi phục được ở tab "Đã xoá".`))) return; await thu(() => api("DELETE", "/api/san-pham/" + id)); thongBao("Đã xoá"); dieuHuong("#/san-pham"); } }, "Xoá") : null,
      h("button", { class: "nut", onclick: () => dieuHuong("#/san-pham") }, id ? "Đóng" : "Huỷ"),
      sua && !id ? h("button", { class: "nut thuong", onclick: (e) => luu(e.target, true) }, "Lưu và thêm tiếp") : null,
      sua ? h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, id ? "Lưu" : "Thêm mới") : null),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin sản phẩm"),
        nhan("Mã sản phẩm", o.ma, true, "Không trùng với sản phẩm khác."), nhan("Tên sản phẩm", o.ten, true),
        nhan("Nhóm sản phẩm", o.nhom_id), nhan("Đơn vị tính", o.don_vi_id), nhan("Thương hiệu", o.thuong_hieu_id), nhan("Xuất xứ (quốc gia)", o.xuat_xu_id),
        nhan("Mô tả ngắn", o.mo_ta_ngan), nhan("Mô tả", o.mo_ta),
        h("p", { class: "nho", style: "margin:0" }, "Thiếu nhóm / đơn vị / thương hiệu / xuất xứ: bộ phận Quản trị thêm ở Cài đặt.")),
      h("div", { style: "display:grid;gap:12px;align-content:start" },
        h("section", { class: "the cot-form" }, h("h3", {}, "Giá"),
          nhan("Giá bán lẻ (đồng)", o.gia_le), nhan("Giá bán buôn (đồng)", o.gia_buon), nhan("Giá bán online (đồng)", o.gia_online),
          o.gia_mua ? nhan("Giá mua (đồng)", o.gia_mua, false, "Chỉ người có quyền \"Lợi nhuận ĐH\" thấy.") : null,
          nhan("VAT (%)", o.vat), h("label", { class: "o-check" }, o.dich_vu, "Sản phẩm dịch vụ"), h("label", { class: "o-check" }, o.ngung_ban, "Ngừng bán (ẩn khỏi ô chọn khi lên đơn)"),
          nhan("Trọng lượng (gram)", o.trong_luong), nhan("Mã vạch", o.ma_vach)),
        khoiAnh))]);
}

async function hopNhapSanPham() {
  const tep = h("input", { type: "file", accept: ".xlsx" });
  const capNhat = h("input", { type: "checkbox" }), themDm = h("input", { type: "checkbox" });
  const ketQua = h("div", {});
  const gui = async (chayThu) => {
    const f = tep.files[0];
    if (!f) { thongBao("Chọn tệp Excel", true); return null; }
    const fd = new FormData(); fd.append("tep", f); fd.append("chay_thu", chayThu); fd.append("cap_nhat", capNhat.checked); fd.append("them_danh_muc", themDm.checked);
    return thu(() => api("POST", "/api/san-pham/nhap", fd));
  };
  const hien = (k) => {
    const tenDmN = { nhom: "Nhóm", don_vi: "Đơn vị", thuong_hieu: "Thương hiệu", xuat_xu: "Xuất xứ" };
    ketQua.replaceChildren(h("div", { class: "the", style: "padding:10px;margin-top:8px" },
      h("b", {}, k.chay_thu ? "Kiểm tra (chưa ghi gì): " : "Đã nhập: "), `${k.them} thêm mới · ${k.cap_nhat} cập nhật · ${k.bo_qua.length} bỏ qua · ${k.loi.length} lỗi (trên ${k.tong} dòng)`,
      Object.keys(k.dm_moi).length ? h("div", { class: "nho" }, (k.chay_thu ? "Sẽ thêm vào danh mục: " : "Đã thêm vào danh mục: ") + Object.entries(k.dm_moi).map(([m, ds]) => `${tenDmN[m]}: ${ds.join(", ")}`).join(" · ")) : null,
      k.loi.length ? h("ul", { class: "nho canh-bao-do", style: "margin:6px 0 0;padding-left:18px" }, k.loi.slice(0, 20).map((x) => h("li", {}, `Dòng ${x.dong}${x.ma ? " (" + x.ma + ")" : ""}: ${x.loi}`))) : null,
      k.bo_qua.length ? h("div", { class: "nho" }, "Bỏ qua: " + k.bo_qua.slice(0, 10).map((x) => `dòng ${x.dong} (${x.ma})`).join(", ") + (k.bo_qua.length > 10 ? "…" : "") + " — đã có mã, tích \"Cập nhật\" nếu muốn ghi đè.") : null));
  };
  await hop("Nhập sản phẩm từ Excel", h("div", { style: "display:grid;gap:8px" },
    h("p", { class: "nho", style: "margin:0" }, "1. Tải ", h("a", { href: "#", onclick: (e) => { e.preventDefault(); thu(() => taiTep("/api/san-pham/mau-nhap", "mau_nhap_san_pham.xlsx")); } }, "tệp mẫu"),
      ", điền mỗi sản phẩm 1 dòng (giữ dòng tên cột). 2. Chọn tệp → \"Kiểm tra\" xem trước. 3. \"Nhập\"."),
    tep, h("label", { class: "o-check" }, capNhat, "Cập nhật sản phẩm đã có (trùng mã) theo tệp"),
    h("label", { class: "o-check" }, themDm, "Tự thêm nhóm / đơn vị / thương hiệu / xuất xứ chưa có trong danh mục"),
    h("p", { class: "nho", style: "margin:0" }, "Mô tả có mã HTML (chép từ web) được tự bỏ mã, giữ chữ."), ketQua),
  [{ ten: "Kiểm tra", lop: "thuong", lam: async () => { const k = await gui(true).catch(() => null); if (k) hien(k); return false; } },
    { ten: "Nhập", lam: async () => { const k = await gui(false).catch(() => null); if (!k) return false; hien(k); await napCauHinh(); chay(); thongBao(`Đã nhập: ${k.them} thêm, ${k.cap_nhat} cập nhật`); return false; } }], "Đóng");
}

// ---------------------------------------------------------------- 4B: Đơn hàng bán (08/12/2026)
const TT_DON = { cho_duyet: ["Chờ duyệt", "#d97706"], da_duyet: ["Đã duyệt", "#2563eb"], hoan_thanh: ["Đã hoàn thành", "#16a34a"], da_huy: ["Đã hủy", "#64748b"] };
const TT_TT = { chua: ["Chưa thanh toán", "#dc2626"], mot_phan: ["Thanh toán một phần", "#d97706"], du: ["Đã thanh toán", "#16a34a"] };
const nhanMau = (x) => x ? h("span", { class: "nhan-gd", style: "background:" + x[1] }, x[0]) : null;
const tenNg = (id) => id ? tenNguoi(id) : "Hệ thống";
const ngayVN = (s) => s ? `${s.slice(8, 10)}/${s.slice(5, 7)}/${s.slice(0, 4)}` : "";
const tron = (x) => Math.floor(x + 0.5);  // giống máy chủ: .5 làm tròn lên
const soThuc = (v) => { const n = parseFloat(String(v ?? "").replace(",", ".")); return isFinite(n) ? n : 0; };

// Tính tiền xem trước (máy chủ tính lại khi lưu — app/don_hang.py tinh()).
function tinhDon(f) {
  let tienHang = 0;
  const dong = f.dong.map((x) => {
    const goc = tron(soThuc(x.so_luong) * (+x.don_gia || 0));
    const ck = x.ck_kieu === "d" ? (+x.ck_gia_tri || 0) : tron(goc * soThuc(x.ck_gia_tri) / 100);
    const vt = x.vat ? tron((goc - ck) * soThuc(x.vat) / 100) : 0;
    tienHang += goc - ck + vt;
    return goc - ck + vt;
  });
  const ck = f.ck_kieu === "pt" ? tron(tienHang * soThuc(f.ck_gia_tri) / 100) : (+f.ck_gia_tri || 0);
  const vt = f.vat ? tron((tienHang - ck) * soThuc(f.vat) / 100) : 0;
  return { dong, tien_hang: tienHang, ck_tien: ck, vat_tien: vt, tong_cong: tienHang - ck + vt + (+f.phi_van_chuyen || 0) + (+f.phi_lap_dat || 0) };
}
function chiaKy(ky, tong) {  // giống máy chủ chia_ky(): % -> số tiền, số lẻ dồn kỳ cuối
  const ra = ky.map((x) => x.phan_tram !== "" && x.phan_tram !== null && x.phan_tram !== undefined ? tron(tong * soThuc(x.phan_tram) / 100) : (+x.so_tien || 0));
  if (ra.length && ky.every((x) => x.phan_tram !== "" && x.phan_tram !== null && x.phan_tram !== undefined) && Math.abs(ky.reduce((a, x) => a + soThuc(x.phan_tram), 0) - 100) < 1e-6)
    ra[ra.length - 1] += tong - ra.reduce((a, b) => a + b, 0);
  return ra;
}

const locDon = () => (S.locDon = S.locDon || { tab: "tat_ca", q: "", tu: "", den: "", nguoi_thuc_hien_id: "", nguon_don_id: "", sap_xep: "moi", trang: 1 });

async function trangDonHang() {
  const L = locDon();
  const t = new URLSearchParams();
  for (const [k, v] of Object.entries(L)) if (v !== "" && v !== null) t.set(k, v);
  t.set("so_dong", 50);
  const d = await thu(() => api("GET", "/api/don-hang?" + t));
  const tabRieng = L.tab === "thu_trong_ky" ? "/api/phieu-thu?" : L.tab === "ky_tt" ? "/api/ky-thanh-toan?" : null;  // 4C
  const r = tabRieng ? await thu(() => api("GET", tabRieng + t)) : null;
  const doi = (k) => (e) => { L[k] = e.target.value; L.trang = 1; chay(); };
  const tim = h("input", { type: "search", placeholder: "Tìm mã đơn / tên, SĐT khách / mã vận đơn…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const tenNgay = L.tab === "thu_trong_ky" ? "Ngày thu" : L.tab === "ky_tt" ? "Hạn thanh toán" : "Ngày đặt";
  const tu = h("input", { type: "date", value: L.tu, title: tenNgay + " từ", "aria-label": tenNgay + " từ" }); tu.onchange = doi("tu");
  const den = h("input", { type: "date", value: L.den, title: tenNgay + " đến", "aria-label": tenNgay + " đến" }); den.onchange = doi("den");
  const ht = L.tab === "thu_trong_ky" ? chon(S.ch.hinh_thuc_tt || [], L.hinh_thuc_tt_id, "Mọi hình thức thu") : null;
  if (ht) ht.onchange = doi("hinh_thuc_tt_id");
  const ng = chon(S.ch.nguoi_dung || [], L.nguoi_thuc_hien_id, "Mọi người thực hiện"); ng.onchange = doi("nguoi_thuc_hien_id");
  const ngu = chon(S.ch.nguon_don || [], L.nguon_don_id, "Mọi nguồn đơn"); ngu.onchange = doi("nguon_don_id");
  const sx = h("select", { "aria-label": "Sắp xếp" }, [["moi", "Mới tạo trước"], ["ngay", "Ngày đặt mới trước"], ["tong", "Giá trị cao trước"]].map(([v, x]) => h("option", { value: v, selected: L.sap_xep === v }, x)));
  sx.onchange = doi("sap_xep");
  const tongTrang = Math.max(1, Math.ceil((r || d).tong / (r || d).so_dong));
  const tab = (m, ten) => h("button", { class: L.tab === m ? "dang" : "", onclick: () => { L.tab = m; L.trang = 1; if (m !== "thu_trong_ky") L.hinh_thuc_tt_id = ""; chay(); } }, ten, h("b", {}, d.dem[m] ?? ""));
  const coLoc = L.q || L.tu || L.den || L.nguoi_thuc_hien_id || L.nguon_don_id || L.hinh_thuc_tt_id;
  khung("ban", "Bán hàng", tabBan("don_hang"), [
    h("div", { class: "thanh-loc" },
      co("don_hang", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/don-hang/them") }, "+ Thêm đơn hàng") : null,
      tim, tu, den, ng, ngu, ht, tabRieng ? null : sx,
      coLoc ? h("button", { class: "nut", onclick: () => { Object.assign(L, { q: "", tu: "", den: "", nguoi_thuc_hien_id: "", nguon_don_id: "", hinh_thuc_tt_id: "", trang: 1 }); chay(); } }, "Bỏ lọc") : null),
    h("div", { class: "chip-gd nhom-nut", style: "margin-bottom:10px" }, tab("tat_ca", "Tất cả"), tab("cho_duyet", "Chờ duyệt"), tab("da_duyet", "Đã duyệt"),
      tab("da_huy", "Đã hủy"), tab("chua_tt", "Chưa thanh toán"), tab("da_tt", "Đã thanh toán"), tab("hoan_thanh", "Đã hoàn thành"),
      tab("thu_trong_ky", "Đã thu trong kỳ"), tab("ky_tt", "Kỳ thanh toán")),
    L.tab === "thu_trong_ky" ? bangPhieuThu(r) : L.tab === "ky_tt" ? bangKyTT(r) : d.don_hang.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-don" },
      h("thead", {}, h("tr", {}, ["Mã đơn", "Ngày đặt", "Khách hàng", "Người thực hiện", "Nguồn", "Tổng cộng", "Đã thu", "Còn lại", "Trạng thái"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.don_hang.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/don-hang/" + x.id) },
        h("td", {}, h("a", { href: "#/don-hang/" + x.id, onclick: (e) => e.stopPropagation() }, x.ma)),
        h("td", {}, ngayVN(x.ngay_dat)),
        h("td", { class: "o-ten-sp" }, x.khach ? x.khach.ten : "—", x.khach && x.khach.sdt ? h("div", { class: "nho" }, x.khach.sdt) : null),
        h("td", {}, tenNg(x.nguoi_thuc_hien_id)), h("td", {}, tenDm("nguon_don", x.nguon_don_id)),
        h("td", { class: "so" }, tien(x.tong_cong)), h("td", { class: "so" }, x.da_thu ? tien(x.da_thu) : ""), h("td", { class: "so" }, x.con_lai ? tien(x.con_lai) : ""),
        h("td", {}, nhanMau(TT_DON[x.trang_thai]), " ", nhanMau(TT_TT[x.tt_thanh_toan]))))),
      h("tfoot", {}, h("tr", {}, h("td", { colspan: 5 }, h("b", {}, `Tổng (${d.tong.toLocaleString("vi-VN")} đơn)`)), h("td", { class: "so" }, h("b", {}, tien(d.tong_tien))),
        h("td", { class: "so" }, h("b", {}, tien(d.tong_da_thu))), h("td", { class: "so" }, h("b", {}, L.tab === "da_huy" ? "" : tien(Math.max(0, d.tong_tien - d.tong_da_thu)))), h("td", {})))))
      : h("div", { class: "the trong" }, coLoc || L.tab !== "tat_ca" ? "Không có đơn khớp bộ lọc." : "Chưa có đơn hàng." + (co("don_hang", "them") ? " Bấm \"+ Thêm đơn hàng\"." : "")),
    (r || d).tong > (r || d).so_dong ? h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
      h("span", {}, `Trang ${L.trang} / ${tongTrang} · ${(r || d).tong.toLocaleString("vi-VN")} ${L.tab === "thu_trong_ky" ? "phiếu thu" : L.tab === "ky_tt" ? "kỳ" : "đơn"}`),
      h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›")) : null]);
}

// Người được chọn làm "Người thực hiện": Xem tất cả -> mọi người đang làm; có quyền phòng ban -> phòng mình + phòng con; còn lại -> chính mình.
function nguoiThucHienDuoc(cu, dong) {
  dong = dong || "don_hang";
  const ds = dangDung(S.ch.nguoi_dung || []);
  let ra;
  if (co(dong, "xem_tat_ca")) ra = ds;
  else if (co(dong + "_phong_ban")) {
    const toi = timTheoId(S.ch.nguoi_dung, S.toi.id) || {};
    const phong = toi.bo_phan_id ? conChau(S.ch.bo_phan || [], toi.bo_phan_id) : new Set();
    ra = ds.filter((n) => n.id === S.toi.id || (n.bo_phan_id && phong.has(n.bo_phan_id)));
  } else ra = ds.filter((n) => n.id === S.toi.id);
  if (cu && !ra.some((n) => n.id === cu)) ra = ra.concat([timTheoId(S.ch.nguoi_dung, cu)].filter(Boolean));
  return ra;
}

// #/don-hang/them · #/don-hang/sua/<id> · #/don-hang/sao-chep/<id>
// 08/12/2026 Lượt 4D: form dùng chung đơn hàng + báo giá (báo giá: không nguồn đơn / vận đơn / địa chỉ / kỳ; có lần, hạn, tiêu đề, mô tả).
// tuBg = id báo giá -> form đơn điền sẵn từ báo giá ("Tạo đơn hàng từ báo giá").
// tuCh = id cơ hội -> "Thành công & tạo đơn hàng" (4E): điền sẵn khách + chiến dịch + cơ hội; lưu đơn thì cơ hội Thành công.
// choKhach = id khách (nút "+ Thêm" ở tab Đơn hàng / Báo giá trang khách): điền sẵn khách.
async function trangFormDonHang(id, tuId, tuBg, tuCh, choKhach) { return trangFormBan("don", id, tuId, tuBg, tuCh, choKhach); }
async function trangFormBaoGia(id, tuId, choKhach) { return trangFormBan("bao_gia", id, tuId, null, null, choKhach); }
async function trangFormBan(loai, id, tuId, tuBg, tuCh, choKhach) {
  const BG = loai === "bao_gia", API = BG ? "/api/bao-gia/" : "/api/don-hang/", LINK = BG ? "#/bao-gia/" : "#/don-hang/", TAB = BG ? "bao_gia" : "don_hang";
  const goc = id || tuId ? await thu(() => api("GET", API + (id || tuId))) : tuBg ? await thu(() => api("GET", "/api/bao-gia/" + tuBg)) : null;
  if (id && goc && !goc.quyen.sua) { thongBao(BG ? "Báo giá này không sửa được (đã duyệt / đã xoá, hoặc bạn không có quyền)." : "Đơn này không sửa được (đã duyệt / hoàn thành / hủy, hoặc bạn không có quyền).", true); dieuHuong(LINK + id); return; }
  const f = goc ? {
    khach: goc.khach, ngay_dat: id ? goc.ngay_dat : homNayVN(), nguoi_thuc_hien_id: id ? goc.nguoi_thuc_hien_id : S.toi.id, nguon_don_id: goc.nguon_don_id, hinh_thuc_tt_id: goc.hinh_thuc_tt_id,
    ma_van_don: id ? goc.ma_van_don : "", dia_chi_giao: goc.dia_chi_giao, ck_kieu: goc.ck_kieu, ck_gia_tri: goc.ck_gia_tri, vat: goc.vat ?? "", phi_van_chuyen: goc.phi_van_chuyen,
    phi_lap_dat: goc.phi_lap_dat, dieu_khoan: goc.dieu_khoan, ghi_chu: goc.ghi_chu, chien_dich_id: goc.chien_dich_id, co_hoi_id: goc.co_hoi_id,
    dong: goc.dong.map((x) => ({ ...x, id: id ? x.id : undefined })),
    ky: (goc.ky || []).length === 1 && goc.ky[0].phan_tram === 100 ? [] : (goc.ky || []).map((x) => ({ noi_dung: x.noi_dung, phan_tram: x.phan_tram ?? "", so_tien: x.so_tien, han: x.han || "" })),
    lan: id ? goc.lan : "", ngay_tao: id ? goc.ngay_tao : homNayVN(), ngay_het_han: id ? goc.ngay_het_han || "" : "", tieu_de: goc.tieu_de || "", mo_ta: goc.mo_ta || "",
  } : { khach: null, lan: "", ngay_tao: homNayVN(), ngay_het_han: "", tieu_de: "", mo_ta: "", ngay_dat: homNayVN(), nguoi_thuc_hien_id: S.toi.id, nguon_don_id: null, hinh_thuc_tt_id: null, ma_van_don: "", dia_chi_giao: "", ck_kieu: "d", ck_gia_tri: 0,
    vat: "", phi_van_chuyen: 0, phi_lap_dat: 0, dieu_khoan: "", ghi_chu: "", dong: [], ky: [] };
  if (!f.dong.length) f.dong.push({ ten: "", so_luong: 1, don_gia: 0, ck_kieu: "pt", ck_gia_tri: 0, vat: "" });
  if (tuBg && goc) { f.bao_gia = goc; if (!f.dia_chi_giao && f.khach) f.dia_chi_giao = f.khach.dia_chi || ""; }
  const ch = tuCh ? await thu(() => api("GET", "/api/co-hoi/" + tuCh)) : null;
  if (ch) {
    const kh = await api("GET", "/api/khach/" + ch.khach_id).catch(() => null);
    f.khach = kh ? { id: kh.id, ma_kh: kh.ma_kh, ten: kh.ten, sdt: kh.sdt, dia_chi: kh.dia_chi } : ch.khach;
    f.chien_dich_id = ch.chien_dich_id; f.co_hoi_id = ch.id; f.dia_chi_giao = (f.khach && f.khach.dia_chi) || "";
  }
  if (choKhach && !goc && !ch) {
    const kh = await api("GET", "/api/khach/" + choKhach).catch(() => null);
    if (kh) { f.khach = { id: kh.id, ma_kh: kh.ma_kh, ten: kh.ten, sdt: kh.sdt, dia_chi: kh.dia_chi }; f.dia_chi_giao = kh.dia_chi || ""; }
  }

  // --- khách
  const oKhach = h("div", {});
  const diaChi = h("input", { value: f.dia_chi_giao || "", maxlength: 500 });
  const veKhach = () => {
    if (f.khach) {
      oKhach.replaceChildren(h("div", { class: "the-khach-don" }, h("div", {}, h("b", {}, f.khach.ten), h("span", { class: "nho" }, ` · ${f.khach.ma_kh || ""}`)),
        h("div", { class: "nho" }, [f.khach.sdt, f.khach.dia_chi].filter(Boolean).join(" · ") || "—"),
        id || ch ? null : h("button", { class: "nut", type: "button", onclick: () => { f.khach = null; veKhach(); } }, "Đổi khách")));
      return;
    }
    const tim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách…", "aria-label": "Tìm khách hàng" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/khach?so_dong=8&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = (d && d.khach) || [];
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); chonK(x); } }, `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)) : [h("span", { class: "nho" }, "Không thấy khách.")]));
    }, 350); };
    oKhach.replaceChildren(h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, h("div", { style: "flex:1;min-width:220px" }, tim, kq),
      co("khach_hang", "them") ? h("button", { class: "nut", type: "button", onclick: themKhachNhanh }, "+ Thêm nhanh khách") : null));
  };
  const chonK = (x) => { f.khach = { id: x.id, ma_kh: x.ma_kh, ten: x.ten, sdt: x.sdt, dia_chi: x.dia_chi }; if (!diaChi.value.trim() && x.dia_chi) diaChi.value = x.dia_chi; veKhach(); };
  async function themKhachNhanh() {
    const ten = h("input", { maxlength: 255 }), sdt = h("input", { inputmode: "tel", maxlength: 20 }), dc = h("input", { maxlength: 500 });
    let moi = null;
    await hop("Thêm nhanh khách hàng", h("div", { style: "display:grid;gap:8px" }, nhanO("Tên khách", ten, true), nhanO("Số điện thoại", sdt, true), nhanO("Địa chỉ", dc),
      h("p", { class: "nho", style: "margin:0" }, "Khách mới do bạn phụ trách. Bổ sung thông tin khác ở trang khách sau.")),
    [{ ten: "Thêm", lam: async () => { try { moi = await thu(() => api("POST", "/api/khach", { ten: ten.value, sdt: sdt.value, dia_chi: dc.value })); } catch (_) { return false; } } }]);
    if (moi) { chonK(moi); thongBao(`Đã thêm khách ${moi.ma_kh}`); }
  }
  veKhach();

  // --- thông tin đơn
  const o = {
    ngay_dat: h("input", { type: "date", value: f.ngay_dat }),
    nguoi_thuc_hien_id: chon(nguoiThucHienDuoc(f.nguoi_thuc_hien_id, TAB), f.nguoi_thuc_hien_id, "— Chọn người thực hiện —"),
    lan: h("input", { type: "number", min: 1, max: 999, value: f.lan ?? "", placeholder: "Tự tính" }), ngay_tao: h("input", { type: "date", value: f.ngay_tao }),
    ngay_het_han: h("input", { type: "date", value: f.ngay_het_han || "" }), tieu_de: h("input", { value: f.tieu_de, maxlength: 255, placeholder: "Vd: Báo giá trọn bộ tiệm rửa xe" }),
    mo_ta: h("textarea", { rows: 3 }, f.mo_ta),
    nguon_don_id: chon(dangDung(S.ch.nguon_don || []).concat(f.nguon_don_id && !dangDung(S.ch.nguon_don || []).some((x) => x.id === f.nguon_don_id) ? [timTheoId(S.ch.nguon_don, f.nguon_don_id)].filter(Boolean) : []), f.nguon_don_id, "— Chọn nguồn đơn —"),
    hinh_thuc_tt_id: chon(dangDung(S.ch.hinh_thuc_tt || []).concat(f.hinh_thuc_tt_id && !dangDung(S.ch.hinh_thuc_tt || []).some((x) => x.id === f.hinh_thuc_tt_id) ? [timTheoId(S.ch.hinh_thuc_tt, f.hinh_thuc_tt_id)].filter(Boolean) : []), f.hinh_thuc_tt_id, "— Chọn phương thức —"),
    ma_van_don: h("input", { value: f.ma_van_don || "", maxlength: 80 }),
    phi_van_chuyen: oTien(f.phi_van_chuyen), phi_lap_dat: oTien(f.phi_lap_dat),
    ck_gia_tri: f.ck_kieu === "pt" ? h("input", { type: "number", min: 0, max: 100, step: "any", value: f.ck_gia_tri || "" }) : oTien(f.ck_gia_tri),
    ck_kieu: h("select", { "aria-label": "Kiểu chiết khấu đơn" }, h("option", { value: "d", selected: f.ck_kieu !== "pt" }, "đ"), h("option", { value: "pt", selected: f.ck_kieu === "pt" }, "%")),
    vat: h("input", { type: "number", min: 0, max: 100, step: "any", value: f.vat ?? "", placeholder: "Trống = không" }),
    dieu_khoan: h("textarea", { rows: 3 }, f.dieu_khoan || ""), ghi_chu: h("textarea", { rows: 3 }, f.ghi_chu || ""),
  };
  const oCkDon = h("span", { class: "o-ck" }, o.ck_gia_tri, o.ck_kieu);

  // --- dòng sản phẩm
  const than = h("tbody", {});
  const oTong = { tien_hang: h("b", {}), ck: h("span", {}), vat: h("span", {}), tong: h("b", { class: "tong-don" }) };
  const thanKy = h("tbody", {}), oKyTong = h("div", { class: "nho" });
  const doc = () => {  // đọc ô nhập vào f
    f.phi_van_chuyen = soTien(o.phi_van_chuyen.value); f.phi_lap_dat = soTien(o.phi_lap_dat.value);
    f.ck_kieu = o.ck_kieu.value; f.ck_gia_tri = f.ck_kieu === "pt" ? soThuc(o.ck_gia_tri.value) : soTien(o.ck_gia_tri.value);
    f.vat = o.vat.value;
  };
  const tinhLai = () => {
    doc();
    const k = tinhDon(f);
    [...than.children].forEach((tr, i) => { const c = tr.querySelector(".thanh-tien"); if (c) c.textContent = tien(k.dong[i]); });
    oTong.tien_hang.textContent = tien(k.tien_hang); oTong.ck.textContent = k.ck_tien ? "− " + tien(k.ck_tien) : "0 đ";
    oTong.vat.textContent = tien(k.vat_tien); oTong.tong.textContent = tien(k.tong_cong);
    const ra = chiaKy(f.ky, k.tong_cong);
    [...thanKy.children].forEach((tr, i) => { const c = tr.querySelector(".tien-ky"); if (c && f.ky[i] && f.ky[i].phan_tram !== "") c.textContent = tien(ra[i]); });
    const tongKy = ra.reduce((a, b) => a + b, 0);
    oKyTong.replaceChildren(f.ky.length ? h("span", { class: tongKy === k.tong_cong ? "" : "canh-bao-do" }, `Tổng các kỳ: ${tien(tongKy)} / tổng cộng ${tien(k.tong_cong)}` + (tongKy === k.tong_cong ? " ✓" : " — chưa khớp"))
      : "Không nhập kỳ = thanh toán 1 lần (100%).");
  };
  [o.phi_van_chuyen, o.phi_lap_dat, o.vat].forEach((e) => e.addEventListener("input", tinhLai));
  o.ck_kieu.onchange = () => { f.ck_kieu = o.ck_kieu.value; f.ck_gia_tri = 0; const moi = f.ck_kieu === "pt" ? h("input", { type: "number", min: 0, max: 100, step: "any" }) : oTien(0);
    moi.addEventListener("input", tinhLai); o.ck_gia_tri.replaceWith(moi); o.ck_gia_tri = moi; tinhLai(); };
  o.ck_gia_tri.addEventListener("input", tinhLai);

  const veDong = () => {
    than.replaceChildren(...f.dong.map((x, i) => {
      const sp = h("input", { type: "search", value: x.ma || "", placeholder: "Tìm mã / tên…", "aria-label": `Sản phẩm dòng ${i + 1}`, class: "o-sp" });
      const kq = h("div", { class: "kq-tim kq-sp" });
      const ten = h("input", { value: x.ten || "", maxlength: 255, "aria-label": `Tên dòng ${i + 1}` });
      const dv = h("input", { value: x.don_vi || "", maxlength: 60, class: "o-dv", "aria-label": `Đơn vị dòng ${i + 1}` });
      const sl = h("input", { type: "number", min: 0, step: "any", value: x.so_luong, class: "o-sl", "aria-label": `Số lượng dòng ${i + 1}` });
      const gia = oTien(x.don_gia, { class: "o-gia", "aria-label": `Đơn giá dòng ${i + 1}` });
      const ckK = h("select", { "aria-label": `Kiểu chiết khấu dòng ${i + 1}` }, h("option", { value: "pt", selected: x.ck_kieu !== "d" }, "%"), h("option", { value: "d", selected: x.ck_kieu === "d" }, "đ"));
      let ck = x.ck_kieu === "d" ? oTien(x.ck_gia_tri) : h("input", { type: "number", min: 0, max: 100, step: "any", value: x.ck_gia_tri || "" });
      ck.classList.add("o-ckd"); ck.setAttribute("aria-label", `Chiết khấu dòng ${i + 1}`);
      const vat = h("input", { type: "number", min: 0, max: 100, step: "any", value: x.vat ?? "", class: "o-vat", "aria-label": `VAT dòng ${i + 1}` });
      const docDong = () => { x.ten = ten.value; x.don_vi = dv.value; x.so_luong = sl.value; x.don_gia = soTien(gia.value);
        x.ck_kieu = ckK.value; x.ck_gia_tri = x.ck_kieu === "d" ? soTien(ck.value) : soThuc(ck.value); x.vat = vat.value; tinhLai(); };
      [ten, dv, sl, gia, vat].forEach((e) => e.addEventListener("input", docDong));
      ck.addEventListener("input", docDong);
      ckK.onchange = () => { x.ck_kieu = ckK.value; x.ck_gia_tri = 0; veDong(); };
      let hen; sp.oninput = () => { clearTimeout(hen); x.san_pham_id = null; x.ma = sp.value; hen = setTimeout(async () => {
        const q = sp.value.trim(); kq.replaceChildren(); if (q.length < 1) return;
        const d = await api("GET", "/api/san-pham?tab=dang_ban&so_dong=8&q=" + encodeURIComponent(q)).catch(() => null);
        const ds = (d && d.san_pham) || [];
        kq.replaceChildren(...(ds.length ? ds.map((p) => h("a", { href: "#", onclick: (e) => { e.preventDefault();
          Object.assign(x, { san_pham_id: p.id, ma: p.ma, ten: p.ten, don_vi: tenDm("don_vi_tinh", p.don_vi_id), don_gia: p.gia_le, vat: p.vat ?? "" }); veDong(); } },
          h("b", {}, p.ma), ` — ${p.ten}`, h("span", { class: "nho" }, ` · lẻ ${tien(p.gia_le)}` + (p.gia_buon ? ` · buôn ${tien(p.gia_buon)}` : "")))) : [h("span", { class: "nho" }, "Không thấy sản phẩm đang bán — gõ tên ở ô bên cạnh để ghi dòng tự do.")]));
      }, 300); };
      return h("tr", {}, h("td", { class: "nho" }, i + 1), h("td", { class: "o-tim-sp" }, sp, kq), h("td", {}, ten), h("td", {}, dv), h("td", {}, sl), h("td", {}, gia),
        h("td", {}, h("span", { class: "o-ck" }, ck, ckK)), h("td", {}, vat), h("td", { class: "so thanh-tien" }),
        h("td", {}, h("button", { class: "nut do nho-nut", type: "button", title: "Bỏ dòng", "aria-label": `Bỏ dòng ${i + 1}`, onclick: () => { f.dong.splice(i, 1); if (!f.dong.length) f.dong.push({ ten: "", so_luong: 1, don_gia: 0, ck_kieu: "pt", ck_gia_tri: 0, vat: "" }); veDong(); } }, "✕")));
    }));
    tinhLai();
  };

  // --- kỳ thanh toán
  const veKy = () => {
    thanKy.replaceChildren(...f.ky.map((x, i) => {
      const nd = h("input", { value: x.noi_dung || "", maxlength: 255, "aria-label": `Nội dung kỳ ${i + 1}` });
      const pt = h("input", { type: "number", min: 0, max: 100, step: "any", value: x.phan_tram ?? "", class: "o-vat", "aria-label": `% kỳ ${i + 1}` });
      const st = oTien(x.so_tien, { "aria-label": `Số tiền kỳ ${i + 1}`, class: "o-gia" });
      const han = h("input", { type: "date", value: x.han || "", "aria-label": `Hạn kỳ ${i + 1}` });
      const oTienKy = h("td", { class: "so tien-ky" });
      const ve = () => { oTienKy.replaceChildren(x.phan_tram !== "" ? "" : st); };
      nd.oninput = () => { x.noi_dung = nd.value; };
      pt.oninput = () => { x.phan_tram = pt.value; ve(); tinhLai(); };
      st.addEventListener("input", () => { x.so_tien = soTien(st.value); tinhLai(); });
      han.onchange = () => { x.han = han.value; };
      ve();
      return h("tr", {}, h("td", {}, nd), h("td", {}, pt), oTienKy, h("td", {}, han),
        h("td", {}, h("button", { class: "nut do nho-nut", type: "button", "aria-label": `Bỏ kỳ ${i + 1}`, onclick: () => { f.ky.splice(i, 1); veKy(); } }, "✕")));
    }));
    tinhLai();
  };

  const luu = async (nut) => {
    doc();
    if (!f.khach) { thongBao("Chưa chọn khách hàng", true); return; }
    const d = BG ? { khach_id: f.khach.id, lan: o.lan.value === "" ? null : +o.lan.value, ngay_tao: o.ngay_tao.value, ngay_het_han: o.ngay_het_han.value || null,
      tieu_de: o.tieu_de.value, mo_ta: o.mo_ta.value, nguoi_thuc_hien_id: o.nguoi_thuc_hien_id.value ? +o.nguoi_thuc_hien_id.value : null } : { khach_id: f.khach.id, ngay_dat: o.ngay_dat.value, nguoi_thuc_hien_id: o.nguoi_thuc_hien_id.value ? +o.nguoi_thuc_hien_id.value : null };
    Object.assign(d, {
      nguon_don_id: o.nguon_don_id.value ? +o.nguon_don_id.value : null, hinh_thuc_tt_id: o.hinh_thuc_tt_id.value ? +o.hinh_thuc_tt_id.value : null,
      ck_kieu: f.ck_kieu, ck_gia_tri: f.ck_gia_tri, vat: f.vat === "" ? null : soThuc(f.vat),
      phi_van_chuyen: f.phi_van_chuyen, phi_lap_dat: f.phi_lap_dat, dieu_khoan: o.dieu_khoan.value, ghi_chu: o.ghi_chu.value,
      chien_dich_id: f.chien_dich_id || null, co_hoi_id: f.co_hoi_id || null,
      dong: f.dong.filter((x) => (x.ten || "").trim() || x.san_pham_id).map((x) => ({ id: x.id, san_pham_id: x.san_pham_id || null, ma: x.ma || "", ten: x.ten, don_vi: x.don_vi || "",
        so_luong: soThuc(x.so_luong), don_gia: +x.don_gia || 0, ck_kieu: x.ck_kieu, ck_gia_tri: x.ck_gia_tri || 0, vat: x.vat === "" || x.vat === null || x.vat === undefined ? null : soThuc(x.vat), ghi_chu: x.ghi_chu || "" })) });
    if (BG) delete d.nguon_don_id;
    else Object.assign(d, { ma_van_don: o.ma_van_don.value, dia_chi_giao: diaChi.value, bao_gia_id: f.bao_gia ? f.bao_gia.id : undefined, co_hoi_thanh_cong: ch ? true : undefined,
      ky: f.ky.map((x) => ({ noi_dung: x.noi_dung, phan_tram: x.phan_tram === "" || x.phan_tram === null ? null : soThuc(x.phan_tram), so_tien: x.phan_tram === "" || x.phan_tram === null ? (+x.so_tien || 0) : null, han: x.han || null })) });
    nut.disabled = true;
    try {
      const r = await thu(() => id ? api("PUT", API + id, d) : api("POST", API.slice(0, -1), d));
      thongBao(id ? (BG ? "Đã lưu báo giá" : "Đã lưu đơn hàng") : BG ? `Đã tạo báo giá ${r.ma}` : `Đã tạo đơn ${r.ma}`);
      dieuHuong(LINK + r.id);
    } catch (_) { /* đã báo */ } finally { nut.disabled = false; }
  };

  const tieuDe = BG ? (id ? `Sửa báo giá ${goc.ma}` : tuId ? `Thêm báo giá (sao chép ${goc.ma})` : "Thêm báo giá")
    : id ? `Sửa đơn ${goc.ma}` : tuId ? `Thêm đơn hàng (sao chép ${goc.ma})` : tuBg ? `Tạo đơn hàng từ báo giá ${goc.ma}` : ch ? "Thành công & tạo đơn hàng" : "Thêm đơn hàng";
  const lui = id ? LINK + id : tuBg ? "#/bao-gia/" + tuBg : ch ? "#/co-hoi/" + ch.id : choKhach && f.khach ? `#/khach/${choKhach}/${BG ? "bao-gia" : "don-hang"}` : LINK.slice(0, -1);
  khung("ban", "Bán hàng", tabBan(TAB), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: lui }, id ? `‹ ${goc.ma}` : tuBg ? `‹ ${goc.ma}` : ch ? `‹ Cơ hội ${ch.ten}` : choKhach && f.khach ? `‹ ${f.khach.ten}` : BG ? "‹ Danh sách báo giá" : "‹ Danh sách đơn hàng")),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1;min-width:200px" }, tieuDe),
      h("button", { class: "nut", onclick: () => dieuHuong(lui) }, "Huỷ"),
      h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, id ? "Lưu" : BG ? "Tạo báo giá" : "Tạo đơn hàng")),
    h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin khách hàng"), oKhach),
    h("section", { class: "the cot-form", style: "margin-top:12px" }, h("h3", {}, BG ? "Thông tin báo giá" : "Thông tin đơn hàng"),
      BG ? h("div", { class: "luoi-don" },
        nhanO("Mã báo giá", h("input", { value: id ? goc.ma : "Tự sinh khi lưu", disabled: true })), nhanO("Lần báo giá", o.lan, false, "Trống = tự tính (lần thứ mấy báo cho khách này)."),
        nhanO("Ngày tạo", o.ngay_tao), nhanO("Ngày hết hạn", o.ngay_het_han), nhanO("Người thực hiện", o.nguoi_thuc_hien_id, true), nhanO("Tiêu đề", o.tieu_de))
      : h("div", { class: "luoi-don" },
        id ? nhanO("Mã đơn hàng", h("input", { value: goc.ma, disabled: true })) : nhanO("Mã đơn hàng", h("input", { value: "Tự sinh khi lưu", disabled: true })),
        nhanO("Ngày đặt", o.ngay_dat), nhanO("Người thực hiện", o.nguoi_thuc_hien_id, true), nhanO("Nguồn đơn", o.nguon_don_id, true),
        nhanO("Mã vận đơn", o.ma_van_don), nhanO("Địa chỉ giao hàng", diaChi)),
      BG ? nhanO("Mô tả", o.mo_ta) : null,
      ch ? h("div", { class: "nho" }, `Từ cơ hội "${ch.ten}" — lưu đơn xong cơ hội thành Thành công với số tiền = tổng cộng của đơn.`) : null,
      tuBg && goc ? h("div", { class: "nho" }, `Tạo từ báo giá ${goc.ma} (lần ${goc.lan}) — lưu đơn xong báo giá sẽ ghi "Đã tạo đơn hàng".`) : null,
      goc && (goc.chien_dich || goc.co_hoi) && (id || tuId) ? h("div", { class: "nho" }, "Thuộc ", goc.chien_dich ? `chiến dịch ${goc.chien_dich.ma} — ${goc.chien_dich.ten}` : "", goc.co_hoi ? ` · cơ hội "${goc.co_hoi.ten}"` : "") : null),
    h("section", { class: "the cot-form", style: "margin-top:12px" }, h("h3", {}, "Sản phẩm"),
      h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-dong-don" },
        h("thead", {}, h("tr", {}, ["#", "Mã sản phẩm", "Tên sản phẩm", "ĐVT", "SL", "Đơn giá", "Chiết khấu", "VAT %", "Thành tiền", ""].map((x) => h("th", {}, x)))), than)),
      h("div", {}, h("button", { class: "nut", type: "button", onclick: () => { f.dong.push({ ten: "", so_luong: 1, don_gia: 0, ck_kieu: "pt", ck_gia_tri: 0, vat: "" }); veDong(); } }, "+ Thêm dòng"))),
    h("div", { class: "form-viec", style: "margin-top:12px" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Thanh toán"),
        nhanO("Phương thức thanh toán", o.hinh_thuc_tt_id, !BG),
        h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Tổng tiền hàng"), oTong.tien_hang),
        nhanO("Chiết khấu đơn", oCkDon, false, null), h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Tiền chiết khấu"), oTong.ck),
        nhanO("VAT đơn (%)", o.vat, false, "Dùng khi VAT tính trên cả đơn; VAT từng dòng ghi ở bảng sản phẩm."), h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Tiền VAT đơn"), oTong.vat),
        nhanO("Phí vận chuyển (đồng)", o.phi_van_chuyen), nhanO("Phí lắp đặt (đồng)", o.phi_lap_dat),
        h("div", { class: "dong-tt tong-cong" }, h("span", {}, "TỔNG CỘNG"), oTong.tong)),
      BG ? h("section", { class: "the cot-form" }, h("h3", {}, "Điều khoản · ghi chú"), nhanO("Điều khoản", o.dieu_khoan), nhanO("Ghi chú", o.ghi_chu)) : h("section", { class: "the cot-form" }, h("h3", {}, "Kỳ thanh toán"),
        h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-ky" }, h("thead", {}, h("tr", {}, ["Nội dung", "%", "Số tiền", "Hạn", ""].map((x) => h("th", {}, x)))), thanKy)),
        oKyTong,
        h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" },
          h("button", { class: "nut", type: "button", onclick: () => { f.ky.push({ noi_dung: `Kỳ ${f.ky.length + 1}`, phan_tram: "", so_tien: 0, han: "" }); veKy(); } }, "+ Thêm kỳ"),
          h("button", { class: "nut", type: "button", onclick: () => { f.ky = [{ noi_dung: "Đặt cọc", phan_tram: 30, so_tien: 0, han: "" }, { noi_dung: "Thanh toán khi giao", phan_tram: 70, so_tien: 0, han: "" }]; veKy(); } }, "Mẫu: cọc 30% / giao 70%")),
        h("p", { class: "nho", style: "margin:0" }, "Nhập % thì máy tự ra số tiền (số lẻ dồn vào kỳ cuối). Tổng các kỳ phải bằng tổng cộng."),
        nhanO("Điều khoản", o.dieu_khoan), nhanO("Ghi chú", o.ghi_chu)))]);
  veDong();
  veKy();
}

const TEN_HD_DON = { tao: "Tạo đơn", sua: "Sửa đơn", duyet: "Duyệt", hoan_thanh: "Hoàn thành", huy: "Hủy đơn", thu_tien: "Thu tiền", huy_phieu: "Hủy phiếu thu" };
const HT_DON = { lan_dau: "Đơn lần đầu", tai_mua: "Đơn tái mua" };
const TEN_TR_DON = { ma: "Mã", khach_id: "Khách", ngay_dat: "Ngày đặt", nguoi_thuc_hien_id: "Người thực hiện", nguon_don_id: "Nguồn đơn", hinh_thuc_tt_id: "Phương thức TT",
  ma_van_don: "Mã vận đơn", dia_chi_giao: "Địa chỉ giao", tien_hang: "Tiền hàng", ck_tien: "Chiết khấu", vat_tien: "VAT", phi_van_chuyen: "Phí vận chuyển", phi_lap_dat: "Phí lắp đặt",
  tong_cong: "Tổng cộng", trang_thai: "Trạng thái", ly_do_huy: "Lý do hủy", dong_sp: "Số dòng sản phẩm", phieu: "Phiếu thu", so_tien: "Số tiền", da_thu: "Đã thu" };
function gtDon(f, v) {
  if (v === null || v === undefined || v === "") return "—";
  if (f === "nguoi_thuc_hien_id") return tenNguoi(v);
  if (f === "nguon_don_id") return tenDm("nguon_don", v);
  if (f === "hinh_thuc_tt_id") return tenDm("hinh_thuc_tt", v);
  if (f === "trang_thai") return (TT_DON[v] || [v])[0];
  if (f === "ngay_dat") return ngayVN(v);
  if (["tien_hang", "ck_tien", "vat_tien", "phi_van_chuyen", "phi_lap_dat", "tong_cong", "so_tien", "da_thu"].includes(f)) return tien(v);
  return String(v);
}

// #/don-hang/<id>
async function trangChiTietDon(id) {
  const x = await thu(() => api("GET", "/api/don-hang/" + id));
  const q = x.quyen;
  const soan = h("textarea", { rows: 3, placeholder: "Ghi trao đổi về đơn (giao hàng, hẹn thanh toán…)" });
  const dong = (t, v) => h("div", { class: "dong-tt" }, h("span", { class: "nho" }, t), h("span", {}, v));
  const huy = async () => {
    const ly = h("textarea", { rows: 3, placeholder: "Vì sao hủy đơn?" });
    await hop(`Hủy đơn ${x.ma}`, h("div", { style: "display:grid;gap:8px" }, nhanO("Lý do hủy", ly, true), h("p", { class: "nho", style: "margin:0" }, "Đơn hủy vẫn giữ ở tab \"Đã hủy\".")),
      [{ ten: "Hủy đơn", lop: "do", lam: async () => { try { await thu(() => api("POST", `/api/don-hang/${x.id}/huy`, { ly_do: ly.value })); } catch (_) { return false; } thongBao("Đã hủy đơn"); chay(); } }], "Đóng");
  };
  const buoc = (ten, nguoi, luc, xong) => h("li", { class: xong ? "xong" : "" }, h("b", {}, ten), luc ? h("div", { class: "nho" }, `${nguoi} · ${ngayGio(luc)}`) : h("div", { class: "nho" }, "Chưa"));
  khung("ban", "Bán hàng", tabBan("don_hang"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/don-hang" }, "‹ Danh sách đơn hàng")),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1;min-width:200px" }, `Đơn ${x.ma} `, nhanMau(TT_DON[x.trang_thai]), " ", nhanMau(TT_TT[x.tt_thanh_toan])),
      q.thanh_toan ? h("button", { class: "nut chinh", onclick: () => hopThuTien(x) }, "💰 Thanh toán") : null,
      q.duyet ? h("button", { class: "nut chinh", onclick: async () => { if (!(await xacNhan(`Duyệt đơn ${x.ma}?`))) return; await thu(() => api("POST", `/api/don-hang/${x.id}/duyet`)); thongBao("Đã duyệt"); chay(); } }, "✓ Duyệt") : null,
      q.hoan_thanh ? h("button", { class: "nut chinh", onclick: async () => { if (!(await xacNhan(`Chuyển đơn ${x.ma} sang Đã hoàn thành?`))) return; await thu(() => api("POST", `/api/don-hang/${x.id}/hoan-thanh`)); thongBao("Đã hoàn thành"); chay(); } }, "Hoàn thành") : null,
      q.sua ? h("button", { class: "nut", onclick: () => dieuHuong("#/don-hang/sua/" + x.id) }, "Sửa") : null,
      q.sao_chep ? h("button", { class: "nut", onclick: () => dieuHuong("#/don-hang/sao-chep/" + x.id) }, "Sao chép") : null,
      h("button", { class: "nut", onclick: () => hopChonIn(x, false) }, "🖨 In"),
      q.huy ? h("button", { class: "nut do", onclick: huy }, "Hủy đơn") : null),
    x.trang_thai === "da_huy" ? h("div", { class: "the canh-bao-do", style: "padding:10px;margin-bottom:10px" }, `Đã hủy bởi ${tenNg(x.huy_boi_id)} · ${ngayGio(x.huy_luc)} — lý do: ${x.ly_do_huy}`) : null,
    h("div", { class: "form-viec" },
      h("div", { style: "display:grid;gap:12px;align-content:start" },
        h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin đơn hàng"),
          dong("Khách hàng", x.khach ? h("a", { href: "#/khach/" + x.khach_id }, `${x.khach.ma_kh} — ${x.khach.ten}`) : "—"),
          dong("Số điện thoại", x.khach ? x.khach.sdt || "—" : "—"), dong("Ngày đặt", ngayVN(x.ngay_dat)), dong("Người thực hiện", tenNg(x.nguoi_thuc_hien_id)),
          x.hinh_thuc ? dong("Hình thức đơn", HT_DON[x.hinh_thuc] || x.hinh_thuc) : null,
          dong("Nguồn đơn", tenDm("nguon_don", x.nguon_don_id) || "—"), dong("Phương thức thanh toán", tenDm("hinh_thuc_tt", x.hinh_thuc_tt_id) || "—"),
          dong("Mã vận đơn", x.ma_van_don || "—"), dong("Địa chỉ giao", x.dia_chi_giao || "—"),
          x.chien_dich ? dong("Chiến dịch", h("a", { href: "#/chien-dich/" + x.chien_dich.id }, `${x.chien_dich.ma} — ${x.chien_dich.ten}`)) : null,
          x.co_hoi ? dong("Cơ hội", h("a", { href: "#/co-hoi/" + x.co_hoi.id }, x.co_hoi.ten)) : null,
          x.bao_gia ? dong("Từ báo giá", h("a", { href: "#/bao-gia/" + x.bao_gia.id }, `${x.bao_gia.ma} (lần ${x.bao_gia.lan})`)) : null,
          x.dieu_khoan ? dong("Điều khoản", h("span", { style: "white-space:pre-line" }, x.dieu_khoan)) : null,
          x.ghi_chu ? dong("Ghi chú", h("span", { style: "white-space:pre-line" }, x.ghi_chu)) : null),
        h("section", { class: "the cot-form" }, h("h3", {}, `Sản phẩm (${x.dong.length})`),
          h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
            h("thead", {}, h("tr", {}, ["Mã", "Tên sản phẩm", "ĐVT", "SL", "Đơn giá", "CK", "VAT", "Thành tiền", x.loi_nhuan ? "Giá mua" : null].filter((c) => c !== null).map((c) => h("th", {}, c)))),
            h("tbody", {}, x.dong.map((d) => h("tr", {}, h("td", {}, d.ma), h("td", { class: "o-ten-sp" }, d.ten), h("td", {}, d.don_vi), h("td", { class: "so" }, (+d.so_luong).toLocaleString("vi-VN")),
              h("td", { class: "so" }, tien(d.don_gia)), h("td", { class: "so" }, d.ck_tien ? tien(d.ck_tien) + (d.ck_kieu === "pt" ? ` (${d.ck_gia_tri}%)` : "") : ""),
              h("td", { class: "so" }, d.vat ? `${d.vat}%` : ""), h("td", { class: "so" }, tien(d.thanh_tien)), x.loi_nhuan ? h("td", { class: "so" }, d.san_pham_id ? tien(d.gia_mua) : "") : null))))),
          dong("Tổng tiền hàng", tien(x.tien_hang)), x.ck_tien ? dong("Chiết khấu đơn", "− " + tien(x.ck_tien) + (x.ck_kieu === "pt" ? ` (${x.ck_gia_tri}%)` : "")) : null,
          x.vat_tien ? dong(`VAT đơn (${x.vat}%)`, tien(x.vat_tien)) : null, x.phi_van_chuyen ? dong("Phí vận chuyển", tien(x.phi_van_chuyen)) : null,
          x.phi_lap_dat ? dong("Phí lắp đặt", tien(x.phi_lap_dat)) : null,
          h("div", { class: "dong-tt tong-cong" }, h("span", {}, "TỔNG CỘNG"), h("b", { class: "tong-don" }, tien(x.tong_cong))),
          dong("Đã thu", tien(x.da_thu)), x.trang_thai !== "da_huy" ? dong("Còn phải thu", h("b", {}, tien(x.con_lai))) : null,
          x.loi_nhuan ? h("div", { class: "the", style: "padding:8px 10px;background:#f0fdf4" }, h("div", { class: "nho" }, "Chỉ người có quyền \"Lợi nhuận ĐH\" thấy"),
            dong("Doanh thu thuần", tien(x.loi_nhuan.doanh_thu)), h("div", { class: "nho" }, "= tiền hàng trước VAT, đã trừ chiết khấu"), dong("Giá vốn", tien(x.loi_nhuan.gia_von)), dong("Lợi nhuận gộp", h("b", {}, tien(x.loi_nhuan.loi_nhuan)))) : null),
        h("section", { class: "the cot-form" }, h("h3", {}, "Trao đổi"),
          h("div", { class: "soan" }, soan, h("button", { class: "nut chinh", onclick: async () => {
            if (!soan.value.trim()) return; await thu(() => api("POST", `/api/don-hang/${x.id}/trao-doi`, { noi_dung: soan.value })); thongBao("Đã ghi"); chay();
          } }, "Gửi")),
          h("div", { class: "ds-td-ch" }, x.trao_doi.map((t) => h("div", { class: "td-ch" + (t.loai === "he_thong" ? " he-thong" : "") },
            h("div", { class: "nho" }, `${t.nguoi} · ${ngayGio(t.tao_luc)}`), h("div", { class: "nd-td" }, t.noi_dung)))))),
      h("div", { style: "display:grid;gap:12px;align-content:start" },
        h("section", { class: "the cot-form" }, h("h3", {}, "Quy trình"),
          h("ol", { class: "quy-trinh-don" }, buoc("Tạo đơn", tenNg(x.tao_boi_id), x.tao_luc, true),
            buoc("Duyệt", x.duyet_boi_id ? tenNg(x.duyet_boi_id) : "Tự duyệt (không dùng duyệt đơn)", x.duyet_luc, !!x.duyet_luc),
            x.trang_thai === "da_huy" ? buoc("Hủy", tenNg(x.huy_boi_id), x.huy_luc, true) : buoc("Hoàn thành", tenNg(x.hoan_thanh_boi_id), x.hoan_thanh_luc, !!x.hoan_thanh_luc))),
        h("section", { class: "the cot-form" }, h("h3", {}, "Kỳ thanh toán"),
          h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, ["Nội dung", "Số tiền", "Hạn", "Đã thu"].map((c) => h("th", {}, c)))),
            h("tbody", {}, x.ky.map((k) => h("tr", {}, h("td", {}, k.noi_dung + (k.phan_tram !== null ? ` (${k.phan_tram}%)` : "")), h("td", { class: "so" }, tien(k.so_tien)),
              h("td", {}, k.han ? ngayVN(k.han) : "—"), h("td", { class: "so" }, k.da_thu >= k.so_tien && k.so_tien > 0 ? h("span", { style: "color:#16a34a" }, "Đủ ✓") : tien(k.da_thu)))))))),
        lichSuThu(x),
        h("section", { class: "the cot-form" }, h("details", {}, h("summary", {}, h("b", {}, `Nhật ký (${x.nhat_ky.length})`)),
          h("div", { style: "display:grid;gap:6px;margin-top:8px" }, x.nhat_ky.map((n) => h("div", { class: "nho" }, h("b", {}, `${TEN_HD_DON[n.hanh_dong] || n.hanh_dong}`), ` · ${n.nguoi} · ${ngayGio(n.luc)}`,
            ["sua", "huy", "thu_tien", "huy_phieu"].includes(n.hanh_dong) ? h("div", {}, Object.keys(n.sau || {}).filter((f) => f !== "dong_sp").map((f) => h("div", {}, `${TEN_TR_DON[f] || f}: ${gtDon(f, (n.truoc || {})[f])} → ${gtDon(f, n.sau[f])}`))) : null)))))))]);
}

// ⚙ Cài đặt → Quy trình duyệt (bán hàng)
async function caiDatQuyTrinhBan() {
  const d = await thu(() => api("GET", "/api/quy-trinh-ban"));
  const sua = co("cai_dat_crm", "sua");
  const MUC = [["dung_duyet_don", "Dùng duyệt đơn hàng", "Tắt: đơn tạo xong là Đã duyệt luôn."],
    ["khoa_sua_don_duyet", "Không cho sửa đơn đã duyệt", "Bật: đơn đã duyệt không ai sửa được (muốn đổi thì hủy và tạo đơn mới)."],
    ["dung_duyet_bao_gia", "Dùng duyệt báo giá", "Mặc định tắt: báo giá tạo xong là Đã duyệt, tạo đơn được ngay. Bật: phải duyệt rồi mới tạo đơn từ báo giá."],
    ["khoa_sua_bg_duyet", "Không cho sửa báo giá đã duyệt", "Bật: báo giá đã duyệt không sửa được (muốn đổi thì sao chép thành báo giá lần mới)."],
    ["cam_tu_duyet", "Người tạo không được tự duyệt", "Bật: người tạo / người thực hiện không duyệt được đơn / báo giá của chính mình — phải người khác duyệt."]];
  const o = Object.fromEntries(MUC.map(([m]) => [m, h("input", { type: "checkbox", checked: !!d[m], disabled: !sua })]));
  return h("div", { class: "the", style: "padding:14px;display:grid;gap:12px;max-width:760px" },
    h("h3", { style: "margin:0" }, "Quy trình duyệt — bán hàng"),
    h("p", { class: "nho", style: "margin:0" }, "Ai được duyệt = nhóm quyền có ô \"Duyệt\" ở dòng \"Đơn hàng bán\" / \"Báo giá\" (Cài đặt → Phân quyền)."),
    MUC.map(([m, t, g]) => h("label", { class: "o-check", style: "align-items:flex-start" }, o[m], h("span", {}, h("b", {}, t), h("div", { class: "nho" }, g)))),
    sua ? h("div", {}, h("button", { class: "nut chinh", onclick: async () => {
      await thu(() => api("PUT", "/api/quy-trinh-ban", Object.fromEntries(MUC.map(([m]) => [m, o[m].checked])))); thongBao("Đã lưu quy trình duyệt"); chay();
    } }, "Lưu")) : h("p", { class: "nho" }, "Nhóm quyền của bạn chỉ xem được."));
}

// ---------------------------------------------------------------- 4C: thu tiền (phiếu thu) — 08/12/2026
async function hopThuTien(x) {
  const so = oTien(x.con_lai), ngay = h("input", { type: "date", value: homNayVN(), max: homNayVN() });
  const ht = chon(dangDung(S.ch.hinh_thuc_tt || []).concat(x.hinh_thuc_tt_id && !dangDung(S.ch.hinh_thuc_tt || []).some((y) => y.id === x.hinh_thuc_tt_id) ? [timTheoId(S.ch.hinh_thuc_tt, x.hinh_thuc_tt_id)].filter(Boolean) : []), x.hinh_thuc_tt_id);
  const ky = h("select", {}, x.ky.map((k, i) => h("option", { value: i, selected: i === x.ky_mac_dinh },
    `${k.noi_dung} — còn ${tien(k.so_tien - k.da_thu)}${k.han ? " · hạn " + ngayVN(k.han) : ""}`)));
  const gc = h("input", { maxlength: 2000, placeholder: "Vd: khách chuyển khoản Vietcombank, nội dung …" });
  await hop(`Thanh toán đơn ${x.ma}`, h("div", { style: "display:grid;gap:8px" },
    h("div", { class: "nho" }, `Tổng cộng ${tien(x.tong_cong)} · đã thu ${tien(x.da_thu)} · còn phải thu `, h("b", {}, tien(x.con_lai))),
    nhanO("Số tiền thu (đồng)", so, true, "Không được lớn hơn số còn phải thu."), nhanO("Ngày thu", ngay, true), nhanO("Hình thức", ht, true),
    x.ky.length > 1 ? nhanO("Trừ vào kỳ", ky, false, "Thu nhiều hơn số còn của kỳ này thì phần thừa tự dồn sang kỳ sau.") : null,
    nhanO("Ghi chú", gc)),
  [{ ten: "Ghi nhận thu tiền", lam: async () => {
    try { await thu(() => api("POST", `/api/don-hang/${x.id}/thu`, { so_tien: soTien(so.value), ngay: ngay.value, hinh_thuc_tt_id: ht.value ? +ht.value : null, ky: x.ky.length > 1 ? +ky.value : null, ghi_chu: gc.value })); }
    catch (_) { return false; }
    thongBao("Đã ghi phiếu thu"); chay(); } }], "Đóng");
}

function lichSuThu(x) {
  const ds = x.phieu_thu || [];
  const huy = async (p) => {
    const ly = h("textarea", { rows: 2, placeholder: "Vì sao hủy phiếu thu?" });
    await hop(`Hủy phiếu thu ${p.ma} (${tien(p.so_tien)})`, h("div", { style: "display:grid;gap:8px" }, nhanO("Lý do hủy", ly, true),
      h("p", { class: "nho", style: "margin:0" }, "Phiếu hủy vẫn giữ trong lịch sử (gạch ngang); số đã thu của đơn + kỳ tự tính lại.")),
    [{ ten: "Hủy phiếu", lop: "do", lam: async () => { try { await thu(() => api("POST", `/api/don-hang/${x.id}/phieu-thu/${p.id}/huy`, { ly_do: ly.value })); } catch (_) { return false; } thongBao("Đã hủy phiếu thu"); chay(); } }], "Đóng");
  };
  return h("section", { class: "the cot-form" }, h("h3", {}, `Lịch sử thanh toán (${ds.filter((p) => !p.huy).length})`),
    ds.length ? h("div", { style: "display:grid;gap:8px" }, ds.map((p) => h("div", { class: "phieu-thu" + (p.huy ? " da-huy" : "") },
      h("div", { style: "display:flex;gap:8px;align-items:baseline;flex-wrap:wrap" }, h("b", { class: "so-phieu" }, tien(p.so_tien)), h("span", { class: "nho" }, `${p.ma} · ${ngayVN(p.ngay)} · ${tenDm("hinh_thuc_tt", p.hinh_thuc_tt_id)}`),
        h("a", { href: `#/in/phieu-thu/${x.id}/${p.id}`, class: "nut nho-nut", style: "margin-left:auto" }, "🖨 In"),
        !p.huy && x.quyen.huy_phieu ? h("button", { class: "nut do nho-nut", onclick: () => huy(p) }, "Hủy phiếu") : null),
      h("div", { class: "nho" }, `Người thu: ${tenNg(p.tao_boi_id)}` + ((p.phan_bo || []).length && x.ky.length > 1 ? " · trừ vào " + p.phan_bo.map((b) => `${(x.ky[b.ky] || {}).noi_dung || "kỳ " + (b.ky + 1)} ${tien(b.so_tien)}`).join(", ") : "")),
      p.ghi_chu ? h("div", { class: "nho" }, p.ghi_chu) : null,
      p.huy ? h("div", { class: "nho canh-bao-do" }, `Đã hủy bởi ${tenNg(p.huy_boi_id)} · ${ngayGio(p.huy_luc)} — ${p.ly_do_huy}`) : null)))
      : h("p", { class: "nho", style: "margin:0" }, x.trang_thai === "cho_duyet" ? "Đơn phải được duyệt rồi mới thu tiền." : "Chưa thu lần nào."));
}

function bangPhieuThu(r) {
  if (!r.phieu.length) return h("div", { class: "the trong" }, "Không có phiếu thu nào trong khoảng ngày / bộ lọc này.");
  return h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-don" },
    h("thead", {}, h("tr", {}, ["Ngày thu", "Mã phiếu", "Đơn hàng", "Khách hàng", "Hình thức", "Người thu", "Số tiền"].map((c) => h("th", {}, c)))),
    h("tbody", {}, r.phieu.map((p) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/don-hang/" + p.don_id) },
      h("td", {}, ngayVN(p.ngay)), h("td", {}, p.ma), h("td", {}, h("a", { href: "#/don-hang/" + p.don_id, onclick: (e) => e.stopPropagation() }, p.don ? p.don.ma : "")),
      h("td", { class: "o-ten-sp" }, p.khach ? p.khach.ten : "—", p.khach && p.khach.sdt ? h("div", { class: "nho" }, p.khach.sdt) : null),
      h("td", {}, tenDm("hinh_thuc_tt", p.hinh_thuc_tt_id)), h("td", {}, tenNg(p.tao_boi_id)), h("td", { class: "so" }, tien(p.so_tien))))),
    h("tfoot", {}, h("tr", {}, h("td", { colspan: 6 }, h("b", {}, `Tổng đã thu (${r.tong.toLocaleString("vi-VN")} phiếu)`)), h("td", { class: "so" }, h("b", {}, tien(r.tong_tien)))))));
}

function bangKyTT(r) {
  if (!r.ky.length) return h("div", { class: "the trong" }, "Không có kỳ nào còn phải thu (chỉ tính đơn Đã duyệt / Đã hoàn thành).");
  return h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-don" },
    h("thead", {}, h("tr", {}, ["Hạn", "Đơn hàng", "Khách hàng", "Người thực hiện", "Kỳ", "Số tiền kỳ", "Đã thu", "Còn phải thu"].map((c) => h("th", {}, c)))),
    h("tbody", {}, r.ky.map((k) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/don-hang/" + k.don.id) },
      h("td", { class: k.qua_han ? "canh-bao-do" : "" }, k.han ? ngayVN(k.han) + (k.qua_han ? " (quá hạn)" : "") : "—"),
      h("td", {}, h("a", { href: "#/don-hang/" + k.don.id, onclick: (e) => e.stopPropagation() }, k.don.ma)),
      h("td", { class: "o-ten-sp" }, k.khach ? k.khach.ten : "—", k.khach && k.khach.sdt ? h("div", { class: "nho" }, k.khach.sdt) : null),
      h("td", {}, tenNg(k.don.nguoi_thuc_hien_id)), h("td", {}, k.noi_dung), h("td", { class: "so" }, tien(k.so_tien)), h("td", { class: "so" }, k.da_thu ? tien(k.da_thu) : ""),
      h("td", { class: "so" }, h("b", {}, tien(k.con)))))),
    h("tfoot", {}, h("tr", {}, h("td", { colspan: 7 }, h("b", {}, `Tổng còn phải thu (${r.tong.toLocaleString("vi-VN")} kỳ)`)), h("td", { class: "so" }, h("b", {}, tien(r.tong_con)))))));
}

// ---------------------------------------------------------------- 4D: Báo giá (08/12/2026)
const TT_BG = { cho_duyet: ["Chờ duyệt", "#d97706"], da_duyet: ["Đã duyệt", "#2563eb"] };
const locBg = () => (S.locBg = S.locBg || { tab: "tat_ca", q: "", tu: "", den: "", nguoi_thuc_hien_id: "", trang: 1 });

async function trangBaoGia() {
  const L = locBg();
  const t = new URLSearchParams();
  for (const [k, v] of Object.entries(L)) if (v !== "" && v !== null) t.set(k, v);
  t.set("so_dong", 50);
  const d = await thu(() => api("GET", "/api/bao-gia?" + t));
  const doi = (k) => (e) => { L[k] = e.target.value; L.trang = 1; chay(); };
  const tim = h("input", { type: "search", placeholder: "Tìm mã / tiêu đề / tên, SĐT khách…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const tu = h("input", { type: "date", value: L.tu, title: "Ngày tạo từ", "aria-label": "Ngày tạo từ" }); tu.onchange = doi("tu");
  const den = h("input", { type: "date", value: L.den, title: "Ngày tạo đến", "aria-label": "Ngày tạo đến" }); den.onchange = doi("den");
  const ng = chon(S.ch.nguoi_dung || [], L.nguoi_thuc_hien_id, "Mọi người thực hiện"); ng.onchange = doi("nguoi_thuc_hien_id");
  const tongTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const tab = (m, ten) => h("button", { class: L.tab === m ? "dang" : "", onclick: () => { L.tab = m; L.trang = 1; chay(); } }, ten, h("b", {}, d.dem[m] ?? ""));
  const coLoc = L.q || L.tu || L.den || L.nguoi_thuc_hien_id;
  khung("ban", "Bán hàng", tabBan("bao_gia"), [
    h("div", { class: "thanh-loc" },
      co("bao_gia", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/bao-gia/them") }, "+ Thêm báo giá") : null, tim, tu, den, ng,
      coLoc ? h("button", { class: "nut", onclick: () => { Object.assign(L, { q: "", tu: "", den: "", nguoi_thuc_hien_id: "", trang: 1 }); chay(); } }, "Bỏ lọc") : null),
    h("div", { class: "chip-gd nhom-nut", style: "margin-bottom:10px" }, tab("tat_ca", "Tất cả"), tab("cho_duyet", "Chờ duyệt"), tab("da_duyet", "Đã duyệt"),
      tab("da_tao_don", "Đã tạo đơn hàng"), tab("chua_tao_don", "Chưa tạo đơn hàng"), tab("da_xoa", "Đã xóa")),
    d.bao_gia.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-don" },
      h("thead", {}, h("tr", {}, ["Mã", "Lần", "Ngày tạo", "Hết hạn", "Khách hàng", "Tiêu đề", "Người thực hiện", "Tổng cộng", "Trạng thái"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.bao_gia.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/bao-gia/" + x.id) },
        h("td", {}, h("a", { href: "#/bao-gia/" + x.id, onclick: (e) => e.stopPropagation() }, x.ma)), h("td", { class: "so" }, x.lan),
        h("td", {}, ngayVN(x.ngay_tao)), h("td", { class: x.het_han && !x.don_id ? "canh-bao-do" : "" }, x.ngay_het_han ? ngayVN(x.ngay_het_han) : "—"),
        h("td", { class: "o-ten-sp" }, x.khach ? x.khach.ten : "—", x.khach && x.khach.sdt ? h("div", { class: "nho" }, x.khach.sdt) : null),
        h("td", { class: "o-ten-sp" }, x.tieu_de || ""), h("td", {}, tenNg(x.nguoi_thuc_hien_id)), h("td", { class: "so" }, tien(x.tong_cong)),
        h("td", {}, x.da_xoa ? nhanMau(["Đã xóa", "#64748b"]) : nhanMau(TT_BG[x.trang_thai]), " ", x.don_id ? nhanMau(["Đã tạo đơn", "#16a34a"]) : null)))),
      h("tfoot", {}, h("tr", {}, h("td", { colspan: 7 }, h("b", {}, `Tổng (${d.tong.toLocaleString("vi-VN")} báo giá)`)), h("td", { class: "so" }, h("b", {}, tien(d.tong_tien))), h("td", {})))))
      : h("div", { class: "the trong" }, coLoc || L.tab !== "tat_ca" ? "Không có báo giá khớp bộ lọc." : "Chưa có báo giá." + (co("bao_gia", "them") ? " Bấm \"+ Thêm báo giá\"." : "")),
    d.tong > d.so_dong ? h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
      h("span", {}, `Trang ${L.trang} / ${tongTrang} · ${d.tong.toLocaleString("vi-VN")} báo giá`),
      h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›")) : null]);
}

// Bảng sản phẩm + tổng (chỉ xem) — dùng ở chi tiết báo giá
function bangSpXem(x) {
  const dong = (t, v) => h("div", { class: "dong-tt" }, h("span", { class: "nho" }, t), h("span", {}, v));
  return [h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, ["Mã", "Tên sản phẩm", "ĐVT", "SL", "Đơn giá", "CK", "VAT", "Thành tiền", x.loi_nhuan ? "Giá mua" : null].filter((c) => c !== null).map((c) => h("th", {}, c)))),
    h("tbody", {}, x.dong.map((d) => h("tr", {}, h("td", {}, d.ma), h("td", { class: "o-ten-sp" }, d.ten), h("td", {}, d.don_vi), h("td", { class: "so" }, (+d.so_luong).toLocaleString("vi-VN")),
      h("td", { class: "so" }, tien(d.don_gia)), h("td", { class: "so" }, d.ck_tien ? tien(d.ck_tien) + (d.ck_kieu === "pt" ? ` (${d.ck_gia_tri}%)` : "") : ""),
      h("td", { class: "so" }, d.vat ? `${d.vat}%` : ""), h("td", { class: "so" }, tien(d.thanh_tien)), x.loi_nhuan ? h("td", { class: "so" }, d.san_pham_id ? tien(d.gia_mua) : "") : null))))),
    dong("Tổng tiền hàng", tien(x.tien_hang)), x.ck_tien ? dong("Chiết khấu", "− " + tien(x.ck_tien) + (x.ck_kieu === "pt" ? ` (${x.ck_gia_tri}%)` : "")) : null,
    x.vat_tien ? dong(`VAT (${x.vat}%)`, tien(x.vat_tien)) : null, x.phi_van_chuyen ? dong("Phí vận chuyển", tien(x.phi_van_chuyen)) : null,
    x.phi_lap_dat ? dong("Phí lắp đặt", tien(x.phi_lap_dat)) : null,
    h("div", { class: "dong-tt tong-cong" }, h("span", {}, "TỔNG CỘNG"), h("b", { class: "tong-don" }, tien(x.tong_cong))),
    x.loi_nhuan ? h("div", { class: "the", style: "padding:8px 10px;background:#f0fdf4" }, h("div", { class: "nho" }, "Chỉ người có quyền \"Lợi nhuận ĐH\" thấy"),
      dong("Doanh thu thuần", tien(x.loi_nhuan.doanh_thu)), dong("Giá vốn", tien(x.loi_nhuan.gia_von)), dong("Lợi nhuận gộp", h("b", {}, tien(x.loi_nhuan.loi_nhuan)))) : null];
}

// #/bao-gia/<id>
async function trangChiTietBaoGia(id) {
  const x = await thu(() => api("GET", "/api/bao-gia/" + id));
  const q = x.quyen;
  const soan = h("textarea", { rows: 3, placeholder: "Ghi trao đổi về báo giá (khách phản hồi, hẹn chốt…)" });
  const dong = (t, v) => h("div", { class: "dong-tt" }, h("span", { class: "nho" }, t), h("span", {}, v));
  khung("ban", "Bán hàng", tabBan("bao_gia"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/bao-gia" }, "‹ Danh sách báo giá")),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1;min-width:200px" }, `Báo giá ${x.ma} `,
      x.da_xoa ? nhanMau(["Đã xóa", "#64748b"]) : nhanMau(TT_BG[x.trang_thai]), " ", x.don ? nhanMau(["Đã tạo đơn hàng", "#16a34a"]) : null),
      q.tao_don ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/don-hang/tu-bao-gia/" + x.id) }, x.don ? "Tạo thêm đơn từ báo giá" : "Tạo đơn hàng từ báo giá") : null,
      q.duyet ? h("button", { class: "nut chinh", onclick: async () => { if (!(await xacNhan(`Duyệt báo giá ${x.ma}?`))) return; await thu(() => api("POST", `/api/bao-gia/${x.id}/duyet`)); thongBao("Đã duyệt"); chay(); } }, "✓ Duyệt") : null,
      q.sua ? h("button", { class: "nut", onclick: () => dieuHuong("#/bao-gia/sua/" + x.id) }, "Sửa") : null,
      q.sao_chep ? h("button", { class: "nut", onclick: () => dieuHuong("#/bao-gia/sao-chep/" + x.id) }, "Sao chép") : null,
      h("button", { class: "nut", onclick: () => hopChonIn(x, true) }, "🖨 In"),
      q.khoi_phuc ? h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("POST", `/api/bao-gia/${x.id}/khoi-phuc`)); thongBao("Đã khôi phục"); chay(); } }, "Khôi phục") : null,
      q.xoa ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá báo giá ${x.ma}? Khôi phục được ở tab "Đã xóa".`))) return; await thu(() => api("DELETE", "/api/bao-gia/" + x.id)); thongBao("Đã xoá"); dieuHuong("#/bao-gia"); } }, "Xoá") : null),
    h("div", { class: "form-viec" },
      h("div", { style: "display:grid;gap:12px;align-content:start" },
        h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin báo giá"),
          dong("Khách hàng", x.khach ? h("a", { href: "#/khach/" + x.khach_id }, `${x.khach.ma_kh} — ${x.khach.ten}`) : "—"),
          dong("Số điện thoại", x.khach ? x.khach.sdt || "—" : "—"), dong("Lần báo giá", String(x.lan)), dong("Ngày tạo", ngayVN(x.ngay_tao)),
          dong("Ngày hết hạn", x.ngay_het_han ? h("span", { class: x.het_han && !x.don ? "canh-bao-do" : "" }, ngayVN(x.ngay_het_han) + (x.het_han && !x.don ? " (đã hết hạn)" : "")) : "—"),
          dong("Người thực hiện", tenNg(x.nguoi_thuc_hien_id)), x.tieu_de ? dong("Tiêu đề", x.tieu_de) : null,
          x.mo_ta ? dong("Mô tả", h("span", { style: "white-space:pre-line" }, x.mo_ta)) : null,
          x.hinh_thuc_tt_id ? dong("Phương thức thanh toán", tenDm("hinh_thuc_tt", x.hinh_thuc_tt_id)) : null,
          x.don ? dong("Đơn hàng", h("a", { href: "#/don-hang/" + x.don.id }, x.don.ma)) : null,
          x.chien_dich ? dong("Chiến dịch", h("a", { href: "#/chien-dich/" + x.chien_dich.id }, `${x.chien_dich.ma} — ${x.chien_dich.ten}`)) : null,
          x.co_hoi ? dong("Cơ hội", h("a", { href: "#/co-hoi/" + x.co_hoi.id }, x.co_hoi.ten)) : null,
          x.dieu_khoan ? dong("Điều khoản", h("span", { style: "white-space:pre-line" }, x.dieu_khoan)) : null,
          x.ghi_chu ? dong("Ghi chú", h("span", { style: "white-space:pre-line" }, x.ghi_chu)) : null),
        h("section", { class: "the cot-form" }, h("h3", {}, `Sản phẩm (${x.dong.length})`), ...bangSpXem(x))),
      h("div", { style: "display:grid;gap:12px;align-content:start" },
        h("section", { class: "the cot-form" }, h("h3", {}, "Quy trình"),
          h("ol", { class: "quy-trinh-don" },
            h("li", { class: "xong" }, h("b", {}, "Tạo báo giá"), h("div", { class: "nho" }, `${tenNg(x.tao_boi_id)} · ${ngayGio(x.tao_luc)}`)),
            h("li", { class: x.duyet_luc ? "xong" : "" }, h("b", {}, "Duyệt"), h("div", { class: "nho" }, x.duyet_luc ? `${x.duyet_boi_id ? tenNg(x.duyet_boi_id) : "Tự duyệt (không dùng duyệt báo giá)"} · ${ngayGio(x.duyet_luc)}` : "Chưa")),
            h("li", { class: x.don ? "xong" : "" }, h("b", {}, "Tạo đơn hàng"), h("div", { class: "nho" }, x.don ? x.don.ma : "Chưa")))),
        h("section", { class: "the cot-form" }, h("h3", {}, "Trao đổi"),
          h("div", { class: "soan" }, soan, h("button", { class: "nut chinh", onclick: async () => {
            if (!soan.value.trim()) return; await thu(() => api("POST", `/api/bao-gia/${x.id}/trao-doi`, { noi_dung: soan.value })); thongBao("Đã ghi"); chay();
          } }, "Gửi")),
          h("div", { class: "ds-td-ch" }, x.trao_doi.map((t) => h("div", { class: "td-ch" + (t.loai === "he_thong" ? " he-thong" : "") },
            h("div", { class: "nho" }, `${t.nguoi} · ${ngayGio(t.tao_luc)}`), h("div", { class: "nd-td" }, t.noi_dung))))),
        h("section", { class: "the cot-form" }, h("details", {}, h("summary", {}, h("b", {}, `Nhật ký (${x.nhat_ky.length})`)),
          h("div", { style: "display:grid;gap:6px;margin-top:8px" }, x.nhat_ky.map((n) => h("div", { class: "nho" }, h("b", {}, { tao: "Tạo", sua: "Sửa", duyet: "Duyệt", xoa: "Xoá", khoi_phuc: "Khôi phục" }[n.hanh_dong] || n.hanh_dong),
            ` · ${n.nguoi} · ${ngayGio(n.luc)}`))))))) ]);
}

// ---------------------------------------------------------------- 08/12/2026 Lượt 4E: tab Đơn hàng / Báo giá ở trang khách
async function tabDonKhach(k) {
  const d = await thu(() => api("GET", `/api/don-hang?khach_id=${k.id}&so_dong=100`));
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Đơn hàng của khách này (bạn được xem)."),
      co("don_hang", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/don-hang/them/" + k.id) }, "+ Thêm đơn hàng") : null),
    d.don_hang.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Mã đơn", "Ngày đặt", "Người thực hiện", "Tổng cộng", "Đã thu", "Trạng thái"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.don_hang.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/don-hang/" + x.id) },
        h("td", {}, h("a", { href: "#/don-hang/" + x.id, onclick: (e) => e.stopPropagation() }, x.ma)), h("td", {}, ngayVN(x.ngay_dat)),
        h("td", {}, tenNg(x.nguoi_thuc_hien_id)), h("td", { class: "so" }, tien(x.tong_cong)), h("td", { class: "so" }, tien(x.da_thu)),
        h("td", {}, nhanMau(TT_DON[x.trang_thai]))))),
      d.tong > d.don_hang.length ? h("tfoot", {}, h("tr", {}, h("td", { colspan: 6 }, `Đang hiện ${d.don_hang.length}/${d.tong} đơn mới nhất — xem đủ ở Bán hàng → Đơn hàng.`))) : null))
      : h("div", { class: "trong" }, "Khách chưa có đơn hàng nào (bạn được xem)."));
}

async function tabBaoGiaKhach(k) {
  const d = await thu(() => api("GET", `/api/bao-gia?khach_id=${k.id}&so_dong=100`));
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Báo giá của khách này (bạn được xem; không gồm báo giá đã xoá)."),
      co("bao_gia", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/bao-gia/them/" + k.id) }, "+ Thêm báo giá") : null),
    d.bao_gia.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Mã", "Lần", "Ngày tạo", "Hết hạn", "Tiêu đề", "Tổng cộng", "Trạng thái"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.bao_gia.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/bao-gia/" + x.id) },
        h("td", {}, h("a", { href: "#/bao-gia/" + x.id, onclick: (e) => e.stopPropagation() }, x.ma)), h("td", {}, x.lan), h("td", {}, ngayVN(x.ngay_tao)),
        h("td", { class: x.het_han && !x.don_id ? "canh-bao-do" : "" }, x.ngay_het_han ? ngayVN(x.ngay_het_han) : "—"), h("td", {}, x.tieu_de || ""),
        h("td", { class: "so" }, tien(x.tong_cong)), h("td", {}, nhanMau(TT_BG[x.trang_thai]), x.don_id ? " " : null, x.don_id ? nhanMau(["Đã tạo đơn", "#16a34a"]) : null))))))
      : h("div", { class: "trong" }, "Khách chưa có báo giá nào (bạn được xem)."));
}

// ---------------------------------------------------------------- 08/12/2026 Lượt 4F: mẫu in (xem trước -> In / Lưu PDF của trình duyệt)
// #/in/bao-gia/<id> · #/in/don-hang/<id> · #/in/bien-ban/<id đơn> · #/in/hop-dong/<id đơn> · #/in/phieu-thu/<id đơn>/<id phiếu>
// Pháp nhân bên bán chọn ở thanh trên (mặc định = pháp nhân "mặc định" ở Cài đặt → Thông tin công ty). KHÔNG in giá mua / lợi nhuận.
const CHU_SO = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];
function docBaSo(n, du) {  // n < 1000; du = có nhóm đứng trước (đọc đủ "không trăm", "linh")
  const tr = Math.floor(n / 100), ch = Math.floor((n % 100) / 10), dv = n % 10, ra = [];
  if (tr || du) ra.push(CHU_SO[tr], "trăm");
  if (ch > 1) ra.push(CHU_SO[ch], "mươi");
  else if (ch === 1) ra.push("mười");
  else if (dv && (tr || du)) ra.push("linh");
  if (dv) ra.push(dv === 1 && ch > 1 ? "mốt" : dv === 5 && ch ? "lăm" : dv === 4 && ch > 1 ? "tư" : CHU_SO[dv]);
  return ra.join(" ");
}
function docSo(so) {
  so = Math.round(+so || 0);
  if (so === 0) return "Không đồng";
  const am = so < 0; so = Math.abs(so);
  const nhom = []; while (so > 0) { nhom.push(so % 1000); so = Math.floor(so / 1000); }
  const DV = ["", "nghìn", "triệu", "tỷ", "nghìn tỷ", "triệu tỷ"], ra = [];
  for (let i = nhom.length - 1; i >= 0; i--) {
    if (!nhom[i]) continue;
    ra.push(docBaSo(nhom[i], i < nhom.length - 1), DV[i]);
  }
  const chu = ra.filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
  return (am ? "Âm " : "") + chu.charAt(0).toUpperCase() + chu.slice(1) + " đồng";
}

const MAU_IN = { "bao-gia": "Báo giá", "don-hang": "Đơn hàng bán", "bien-ban": "Biên bản giao nhận", "hop-dong": "Hợp đồng mua bán", "phieu-thu": "Phiếu thu" };
async function trangIn(loai, id, phu) {
  if (!MAU_IN[loai]) { dieuHuong("#/don-hang"); return; }
  const pnD = await thu(() => api("GET", "/api/phap-nhan"));
  const x = await thu(() => api("GET", (loai === "bao-gia" ? "/api/bao-gia/" : "/api/don-hang/") + id));
  const pt = loai === "phieu-thu" ? (x.phieu_thu || []).find((p) => p.id === +phu) : null;
  if (loai === "phieu-thu" && !pt) { thongBao("Không tìm thấy phiếu thu.", true); dieuHuong("#/don-hang/" + id); return; }
  const ds = pnD.phap_nhan;
  let pn = ds.find((p) => p.mac_dinh) || ds[0] || null;
  const giay = h("div", { class: "giay" });
  const ve = () => giay.replaceChildren(...veMauIn(loai, x, pn, pnD.ten_cong_ty, pt).flat(Infinity).filter((e) => e !== null && e !== undefined && e !== false));  // null không in ra chữ "null"
  const chonPn = ds.length > 1 ? (() => { const s = h("select", { "aria-label": "Pháp nhân bên bán" }, ds.map((p) => h("option", { value: p.id, selected: pn && p.id === pn.id }, p.ten)));
    s.onchange = () => { pn = ds.find((p) => p.id === +s.value); ve(); }; return s; })() : null;
  const lui = loai === "bao-gia" ? "#/bao-gia/" + id : "#/don-hang/" + id;
  lanVe++;
  document.title = `${MAU_IN[loai]} ${pt ? pt.ma : x.ma}`;
  document.getElementById("app").replaceChildren(h("div", { class: "trang-in" },
    h("div", { class: "thanh-in" }, h("a", { href: lui, class: "nut", onclick: () => { document.title = "CRM"; } }, "‹ Quay lại"),
      h("b", { style: "flex:1" }, `${MAU_IN[loai]} ${pt ? pt.ma : x.ma}`),
      chonPn ? h("label", { class: "nho" }, "Bên bán: ", chonPn) : null,
      !ds.length ? h("span", { class: "nho canh-bao-do" }, "Chưa có thông tin pháp nhân — nhờ bộ phận Quản trị điền ở Cài đặt → Thông tin công ty.") : null,
      h("button", { class: "nut chinh", onclick: () => window.print() }, "🖨 In / Lưu PDF")),
    giay));
  ve();
}

function dauIn(pn, tenCt) {
  return h("div", { class: "dau-in" },
    pn && pn.logo ? h("img", { src: pn.logo, alt: "Logo", class: "logo-in" }) : null,
    h("div", {}, h("div", { class: "ten-pn" }, pn ? pn.ten : tenCt),
      pn ? h("div", { class: "nho" }, [pn.dia_chi && "Địa chỉ: " + pn.dia_chi, pn.mst && "MST: " + pn.mst].filter(Boolean).join(" · ")) : null,
      pn ? h("div", { class: "nho" }, [pn.dien_thoai && "ĐT: " + pn.dien_thoai, pn.email && "Email: " + pn.email, pn.website].filter(Boolean).join(" · ")) : null,
      pn && pn.so_tk ? h("div", { class: "nho" }, `Số TK: ${pn.so_tk}${pn.ngan_hang ? " — " + pn.ngan_hang : ""}`) : null));
}

function bangHangIn(x, coGia) {
  const cot = coGia ? ["STT", "Mã", "Tên hàng hoá / dịch vụ", "ĐVT", "SL", "Đơn giá", "CK", "VAT", "Thành tiền"] : ["STT", "Mã", "Tên hàng hoá / dịch vụ", "ĐVT", "Số lượng", "Ghi chú"];
  return h("table", { class: "bang-in" },
    h("thead", {}, h("tr", {}, cot.map((c) => h("th", {}, c)))),
    h("tbody", {}, x.dong.map((d, i) => h("tr", {}, h("td", { class: "giua" }, i + 1), h("td", {}, d.ma || ""), h("td", {}, d.ten),
      h("td", {}, d.don_vi || ""), h("td", { class: "so" }, (+d.so_luong).toLocaleString("vi-VN")),
      coGia ? [h("td", { class: "so" }, tien(d.don_gia)), h("td", { class: "so" }, d.ck_tien ? tien(d.ck_tien) : ""), h("td", { class: "so" }, d.vat != null ? d.vat + "%" : ""),
        h("td", { class: "so" }, tien(d.thanh_tien))] : h("td", {}, d.ghi_chu || "")))));
}

function tongIn(x) {
  const dong = (t, v, dam) => v || dam ? h("tr", { class: dam ? "dam" : "" }, h("td", {}, t), h("td", { class: "so" }, tien(v))) : null;
  return h("div", { class: "tong-in" }, h("table", {}, h("tbody", {},
    dong("Tổng tiền hàng", x.tien_hang), dong("Chiết khấu", x.ck_tien ? -x.ck_tien : 0), dong("Thuế VAT", x.vat_tien),
    dong("Phí vận chuyển", x.phi_van_chuyen), dong("Phí lắp đặt", x.phi_lap_dat), dong("TỔNG CỘNG", x.tong_cong, true))),
    h("div", { class: "bang-chu" }, h("i", {}, "Bằng chữ: " + docSo(x.tong_cong))));
}

const kyTen = (trai, phai, ghi) => h("div", { class: "ky-ten" },
  h("div", {}, h("b", {}, trai), h("div", { class: "nho" }, ghi || "(Ký, ghi rõ họ tên)")), h("div", {}, h("b", {}, phai), h("div", { class: "nho" }, ghi || "(Ký, ghi rõ họ tên)")));
const ngayChu = (iso) => { const d = iso ? new Date(iso + "T00:00") : new Date(); return `Ngày ${d.getDate()} tháng ${d.getMonth() + 1} năm ${d.getFullYear()}`; };
const doanIn = (t, noi) => noi ? h("div", { class: "doan-in" }, h("b", {}, t), h("div", { style: "white-space:pre-line" }, noi)) : null;

function veMauIn(loai, x, pn, tenCt, pt) {
  const k = x.khach || {}, ben = pn ? pn.ten : tenCt;
  const khachIn = h("div", { class: "khach-in" }, h("div", {}, h("b", {}, "Khách hàng: "), k.ten || ""), k.dia_chi ? h("div", {}, "Địa chỉ: " + k.dia_chi) : null,
    k.sdt ? h("div", {}, "Điện thoại: " + k.sdt) : null);
  if (loai === "bao-gia") return [dauIn(pn, tenCt), h("h2", { class: "tieu-de-in" }, "BÁO GIÁ"),
    h("div", { class: "giua nho" }, `Số: ${x.ma} · Lần ${x.lan} · ${ngayChu(x.ngay_tao)}${x.ngay_het_han ? " · Hiệu lực đến " + ngayVN(x.ngay_het_han) : ""}`),
    khachIn, x.tieu_de ? h("p", {}, h("b", {}, x.tieu_de)) : null, x.mo_ta ? h("p", { style: "white-space:pre-line" }, x.mo_ta) : null,
    bangHangIn(x, true), tongIn(x), doanIn("Điều khoản", x.dieu_khoan), doanIn("Ghi chú", x.ghi_chu),
    h("div", { class: "ky-ten mot" }, h("div", {}), h("div", {}, h("b", {}, ben), h("div", { class: "nho" }, "Người báo giá: " + tenNg(x.nguoi_thuc_hien_id))))];
  if (loai === "don-hang") return [dauIn(pn, tenCt), h("h2", { class: "tieu-de-in" }, "ĐƠN HÀNG BÁN"),
    h("div", { class: "giua nho" }, `Số: ${x.ma} · ${ngayChu(x.ngay_dat)}`), khachIn,
    x.dia_chi_giao ? h("div", {}, "Địa chỉ giao hàng: " + x.dia_chi_giao) : null,
    x.hinh_thuc_tt_id ? h("div", {}, "Phương thức thanh toán: " + tenDm("hinh_thuc_tt", x.hinh_thuc_tt_id)) : null,
    bangHangIn(x, true), tongIn(x), kyIn(x), doanIn("Điều khoản", x.dieu_khoan), doanIn("Ghi chú", x.ghi_chu),
    kyTen("Khách hàng", ben)];
  if (loai === "bien-ban") return [dauIn(pn, tenCt), h("h2", { class: "tieu-de-in" }, "BIÊN BẢN GIAO NHẬN HÀNG HOÁ"),
    h("div", { class: "giua nho" }, `Theo đơn hàng ${x.ma} · ${ngayChu(null)}`),
    h("div", { class: "khach-in" }, h("div", {}, h("b", {}, "Bên giao: "), ben), h("div", {}, h("b", {}, "Bên nhận: "), k.ten || ""),
      x.dia_chi_giao || k.dia_chi ? h("div", {}, "Địa điểm giao: " + (x.dia_chi_giao || k.dia_chi)) : null),
    h("p", {}, "Hai bên cùng kiểm đếm và xác nhận bên giao đã giao, bên nhận đã nhận đủ hàng hoá dưới đây, đúng chủng loại, số lượng, tình trạng tốt:"),
    bangHangIn(x, false), h("p", {}, "Biên bản lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau."),
    kyTen("ĐẠI DIỆN BÊN GIAO", "ĐẠI DIỆN BÊN NHẬN")];
  if (loai === "hop-dong") return [h("div", { class: "giua" }, h("b", {}, "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM"), h("div", {}, h("u", {}, "Độc lập – Tự do – Hạnh phúc"))),
    h("h2", { class: "tieu-de-in" }, "HỢP ĐỒNG MUA BÁN HÀNG HOÁ"), h("div", { class: "giua nho" }, `Số: ${x.ma.replace(/^DH/, "HĐ")} · ${ngayChu(null)}`),
    h("div", { class: "doan-in" }, h("b", {}, "BÊN BÁN (Bên A): " + ben),
      pn ? h("div", {}, [pn.dia_chi && "Địa chỉ: " + pn.dia_chi, pn.mst && "Mã số thuế: " + pn.mst, pn.dien_thoai && "Điện thoại: " + pn.dien_thoai,
        pn.so_tk && `Số tài khoản: ${pn.so_tk}${pn.ngan_hang ? " — " + pn.ngan_hang : ""}`, pn.nguoi_dai_dien && `Đại diện: ${pn.nguoi_dai_dien}${pn.chuc_vu ? " — Chức vụ: " + pn.chuc_vu : ""}`]
        .filter(Boolean).map((t) => h("div", {}, t))) : null),
    h("div", { class: "doan-in" }, h("b", {}, "BÊN MUA (Bên B): " + (k.ten || "")), k.dia_chi ? h("div", {}, "Địa chỉ: " + k.dia_chi) : null,
      k.sdt ? h("div", {}, "Điện thoại: " + k.sdt) : null, h("div", {}, "Đại diện: ……………………………… Chức vụ: ………………")),
    h("p", {}, "Hai bên thoả thuận ký hợp đồng với các điều khoản sau:"),
    h("div", { class: "doan-in" }, h("b", {}, "Điều 1. Hàng hoá, số lượng, giá trị")), bangHangIn(x, true), tongIn(x),
    h("div", { class: "doan-in" }, h("b", {}, "Điều 2. Thanh toán"),
      h("div", {}, "Phương thức: " + (x.hinh_thuc_tt_id ? tenDm("hinh_thuc_tt", x.hinh_thuc_tt_id) : "theo thoả thuận") + "."), kyIn(x, true)),
    h("div", { class: "doan-in" }, h("b", {}, "Điều 3. Giao hàng"),
      h("div", {}, "Địa điểm giao: " + (x.dia_chi_giao || k.dia_chi || "theo thoả thuận") + ". Khi giao nhận hai bên ký biên bản giao nhận.")),
    h("div", { class: "doan-in" }, h("b", {}, "Điều 4. Điều khoản khác"),
      h("div", { style: "white-space:pre-line" }, x.dieu_khoan || "Hai bên cam kết thực hiện đúng các điều khoản đã thoả thuận. Tranh chấp (nếu có) được giải quyết bằng thương lượng; không thương lượng được thì đưa ra toà án có thẩm quyền."),
      h("div", {}, "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau, có hiệu lực từ ngày ký.")),
    kyTen("ĐẠI DIỆN BÊN A", "ĐẠI DIỆN BÊN B", "(Ký, ghi rõ họ tên, đóng dấu)")];
  // phiếu thu
  return [dauIn(pn, tenCt), h("h2", { class: "tieu-de-in" }, "PHIẾU THU"), h("div", { class: "giua nho" }, `Số: ${pt.ma} · ${ngayChu(pt.ngay)}`),
    pt.huy ? h("div", { class: "giua canh-bao-do" }, h("b", {}, "PHIẾU ĐÃ HUỶ" + (pt.ly_do_huy ? " — " + pt.ly_do_huy : ""))) : null,
    h("div", { class: "khach-in" }, h("div", {}, "Họ tên người nộp tiền: ", h("b", {}, k.ten || "")), k.dia_chi ? h("div", {}, "Địa chỉ: " + k.dia_chi) : null,
      h("div", {}, `Lý do nộp: Thanh toán đơn hàng ${x.ma}${pt.ghi_chu ? " — " + pt.ghi_chu : ""}`),
      h("div", {}, "Số tiền: ", h("b", {}, tien(pt.so_tien))), h("div", {}, h("i", {}, "Bằng chữ: " + docSo(pt.so_tien))),
      pt.hinh_thuc_tt_id ? h("div", {}, "Hình thức: " + tenDm("hinh_thuc_tt", pt.hinh_thuc_tt_id)) : null),
    h("div", { class: "ky-ten ba" }, ...[["Người nộp tiền", ""], ["Người thu tiền", tenNg(pt.tao_boi_id)], ["Kế toán", ""]].map(([t, n]) =>
      h("div", {}, h("b", {}, t), h("div", { class: "nho" }, "(Ký, ghi rõ họ tên)"), h("div", { class: "ten-ky" }, n))))];
}

function kyIn(x, chiChu) {
  const ky = x.ky || [];
  if (!ky.length || (ky.length === 1 && ky[0].phan_tram === 100)) return chiChu ? h("div", {}, `Thanh toán 1 lần: ${tien(x.tong_cong)}.`) : null;
  return h("div", {}, h("div", {}, chiChu ? "Thanh toán theo các kỳ:" : h("b", {}, "Kỳ thanh toán")),
    h("table", { class: "bang-in" }, h("thead", {}, h("tr", {}, ["Kỳ", "Nội dung", "Tỷ lệ", "Số tiền", "Hạn"].map((c) => h("th", {}, c)))),
      h("tbody", {}, ky.map((k, i) => h("tr", {}, h("td", { class: "giua" }, i + 1), h("td", {}, k.noi_dung || ""), h("td", { class: "so" }, k.phan_tram != null ? k.phan_tram + "%" : ""),
        h("td", { class: "so" }, tien(k.so_tien)), h("td", {}, k.han ? ngayVN(k.han) : ""))))));
}

// Nút "🖨 In" ở trang chi tiết: hộp chọn mẫu
function hopChonIn(x, laBaoGia) {
  if (laBaoGia) { dieuHuong("#/in/bao-gia/" + x.id); return; }
  return hop("In / lưu PDF", h("p", { class: "nho", style: "margin:0" }, "Chọn mẫu in. Phiếu thu: bấm \"🖨 In\" ở từng phiếu trong Lịch sử thanh toán."),
    [["don-hang", "Đơn hàng bán"], ["bien-ban", "Biên bản giao nhận"], ["hop-dong", "Hợp đồng mua bán"]].map(([m, t]) => ({ ten: t, lop: "thuong", lam: () => { dieuHuong(`#/in/${m}/${x.id}`); return null; } })), "Đóng");
}

// 08/12/2026 Lượt 4F: Cài đặt → Thông tin công ty (pháp nhân bên bán dùng cho mẫu in)
const TRUONG_PN = [["ten", "Tên pháp nhân (in trên giấy tờ)", 255, true], ["dia_chi", "Địa chỉ", 500], ["mst", "Mã số thuế", 30], ["dien_thoai", "Điện thoại", 50],
  ["email", "Email", 120], ["website", "Website", 200], ["so_tk", "Số tài khoản", 50], ["ngan_hang", "Ngân hàng", 200],
  ["nguoi_dai_dien", "Người đại diện (ký hợp đồng)", 120], ["chuc_vu", "Chức vụ người đại diện", 120]];
async function caiDatPhapNhan() {
  const d = await thu(() => api("GET", "/api/phap-nhan?ca_an=1"));
  const vung = h("div", { style: "display:grid;gap:12px;max-width:820px" });
  const ve = () => vung.replaceChildren(
    h("div", { class: "the", style: "padding:14px;display:grid;gap:8px" }, h("h3", { style: "margin:0" }, "Thông tin công ty (pháp nhân bên bán)"),
      h("p", { class: "nho", style: "margin:0" }, "Dùng cho mẫu in: báo giá, đơn hàng, phiếu thu, biên bản giao nhận, hợp đồng. Có nhiều pháp nhân thì lúc in chọn được bên bán; pháp nhân \"Mặc định\" được chọn sẵn."),
      d.sua_duoc ? h("div", {}, h("button", { class: "nut chinh", onclick: () => formPn(null) }, "+ Thêm pháp nhân")) : null),
    ...(d.phap_nhan.length ? d.phap_nhan.map((p) => h("div", { class: "the the-pn" + (p.an ? " pn-an" : "") },
      p.logo ? h("img", { src: p.logo, alt: "Logo", class: "logo-pn" }) : h("div", { class: "logo-pn trong-logo" }, "Chưa có logo"),
      h("div", { style: "flex:1;min-width:220px" }, h("b", {}, p.ten), " ", p.mac_dinh ? nhanMau(["Mặc định", "#16a34a"]) : null, p.an ? nhanMau(["Đã ẩn", "#64748b"]) : null,
        h("div", { class: "nho" }, [p.dia_chi, p.mst && "MST " + p.mst, p.so_tk && `TK ${p.so_tk}${p.ngan_hang ? " — " + p.ngan_hang : ""}`, p.nguoi_dai_dien && `Đại diện: ${p.nguoi_dai_dien}${p.chuc_vu ? " (" + p.chuc_vu + ")" : ""}`].filter(Boolean).join(" · "))),
      d.sua_duoc ? h("div", { style: "display:flex;gap:6px;flex-wrap:wrap;align-items:flex-start" },
        h("button", { class: "nut", onclick: () => formPn(p) }, "Sửa"),
        !p.mac_dinh && !p.an ? h("button", { class: "nut", onclick: () => luuPn(p, { mac_dinh: true }) }, "Đặt mặc định") : null,
        h("button", { class: "nut" + (p.an ? "" : " do"), onclick: () => luuPn(p, { an: !p.an }) }, p.an ? "Hiện lại" : "Ẩn")) : null))
      : [h("div", { class: "the trong" }, "Chưa có pháp nhân nào — mẫu in sẽ chỉ ghi tên công ty.")]));
  const luuPn = async (p, them) => { await thu(() => api("PUT", "/api/phap-nhan/" + p.id, { ...p, ...them })); thongBao("Đã lưu"); chay(); };
  function formPn(p) {
    const o = {}; let logo = p ? p.logo : "";
    const xem = h("div", {});
    const veLogo = () => xem.replaceChildren(logo ? h("img", { src: logo, alt: "Logo", class: "logo-pn" }) : h("span", { class: "nho" }, "Chưa có logo"),
      logo ? h("button", { type: "button", class: "nut", onclick: () => { logo = ""; veLogo(); } }, "Bỏ logo") : null);
    veLogo();
    const tep = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp,image/gif", "aria-label": "Chọn logo" });
    tep.onchange = () => { const f = tep.files[0]; if (!f) return; if (f.size > 300 * 1024) { thongBao("Logo quá lớn — chọn ảnh dưới 300 KB.", true); tep.value = ""; return; }
      const r = new FileReader(); r.onload = () => { logo = r.result; veLogo(); }; r.readAsDataURL(f); };
    return hop(p ? "Sửa pháp nhân" : "Thêm pháp nhân", h("div", { class: "luoi-form" },
      TRUONG_PN.map(([f, t, dai, bb]) => { o[f] = h("input", { value: p ? p[f] || "" : "", maxlength: dai }); return nhanO(t, o[f], bb); }),
      h("div", { class: "o-form rong" }, h("span", {}, "Logo (PNG / JPG, dưới 300 KB)"), xem, tep)),
    [{ ten: "Lưu", lam: async () => {
      const b = Object.fromEntries(TRUONG_PN.map(([f]) => [f, o[f].value])); b.logo = logo;
      await thu(() => p ? api("PUT", "/api/phap-nhan/" + p.id, { ...b, an: p.an }) : api("POST", "/api/phap-nhan", b)); thongBao("Đã lưu"); chay(); return true;
    } }]);
  }
  ve();
  return vung;
}
