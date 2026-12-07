"use strict";
// 08/12/2026 Lượt 4: Bán hàng — sản phẩm, báo giá, đơn hàng, thanh toán, mẫu in.
// Tệp riêng cho gọn (app.js đã dài). Nạp TRƯỚC app.js; chỉ khai báo hàm / hằng, không chạy gì ở ngoài hàm
// (các hàm dùng chung h, api, thu, hop, khung, chay… nằm ở app.js, gọi lúc chạy nên không lệ thuộc thứ tự nạp).

// ---------------------------------------------------------------- dùng chung
function tabBan(dang) {
  return [["san_pham", "Sản phẩm", "#/san-pham"], ["bao_gia", "Báo giá", "#/bao-gia"], ["don_hang", "Đơn hàng", "#/don-hang"]]
    .filter(([q]) => co(q) && (q === "san_pham" || typeof window["trangDs_" + q] === "function"))
    .map(([q, t, l]) => [t, l, q === dang]);
}
function linkBan() { return co("don_hang") && typeof window.trangDs_don_hang === "function" ? "#/don-hang" : co("san_pham") ? "#/san-pham" : "#/sap-co/ban"; }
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
