// CRM — giao diện JS thuần (không thư viện). Mọi chữ hiển thị đi qua textContent (chống chèn mã độc).
"use strict";

const S = { toi: null, ch: null, loc: { q: "", giai_doan_id: "", nguon_id: "", nhom_id: "", phu_trach_id: "", cua_toi: false, trang: 1, so_dong: 50, sap_xep: "moi" }, chon: new Set() };

// ---------------------------------------------------------------- tiện ích
function h(tag, props, ...con) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "value") e.value = v;
    else if (k === "checked" || k === "disabled" || k === "selected") e[k] = !!v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of con.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return e;
}

async function api(phuong_thuc, url, body) {
  const r = await fetch(url, {
    method: phuong_thuc, credentials: "same-origin",
    headers: Object.assign({ "X-CRM": "1" }, body !== undefined ? { "Content-Type": "application/json" } : {}),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let d = null;
  try { d = await r.json(); } catch (_) { /* trang lỗi không phải JSON */ }
  if (r.status === 401 && !url.endsWith("/dang-nhap")) { S.toi = null; dieuHuong("#/dang-nhap"); throw new LoiApi("Phiên đăng nhập đã hết.", 401, d); }
  if (!r.ok) {
    const ct = d && d.detail;
    const tin = typeof ct === "string" ? ct : (ct && ct.loi) || (Array.isArray(ct) ? "Dữ liệu gửi lên không hợp lệ." : `Lỗi ${r.status}`);
    throw new LoiApi(tin, r.status, ct);
  }
  return d;
}
class LoiApi extends Error { constructor(m, ma, ct) { super(m); this.ma = ma; this.ct = ct; } }

function thongBao(tin, loi) {
  const o = h("div", { class: loi ? "loi" : "" }, tin);
  document.getElementById("thong-bao").append(o);
  setTimeout(() => o.remove(), loi ? 6000 : 3000);
}
async function thu(fn) { try { return await fn(); } catch (e) { if (e.ma !== 401) thongBao(e.message || "Có lỗi", true); throw e; } }

const fmtNgay = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });
const fmtGio = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
const ngay = (iso) => iso ? fmtNgay.format(new Date(iso)) : "—";
const ngayGio = (iso) => iso ? fmtGio.format(new Date(iso)) : "—";
const timTheoId = (ds, id) => (ds || []).find((x) => x.id === id);
const tenGd = (id) => (timTheoId(S.ch.giai_doan, id) || {}).ten || "—";
const mauGd = (id) => (timTheoId(S.ch.giai_doan, id) || {}).mau || "#94a3b8";
const tenNguoi = (id) => (timTheoId(S.ch.nguoi_dung, id) || {}).ho_ten || "—";
const tenNguon = (id) => (timTheoId(S.ch.nguon, id) || {}).ten || "—";
const tenNhom = (id) => (timTheoId(S.ch.nhom, id) || {}).ten || "—";
const LOAI_KHACH = { ca_nhan: "Cá nhân", tiem: "Tiệm / cửa hàng", doanh_nghiep: "Doanh nghiệp", dai_ly: "Đại lý" };
const TEN_KENH = { facebook: "Facebook", zalo_oa: "Zalo OA", zalo_ca_nhan: "Zalo cá nhân", tiktok: "TikTok", youtube: "YouTube", shopee: "Shopee", website: "Website", khac: "Khác" };
const VAI_TRO = { quan_tri: "Quản trị", truong_bo_phan: "Trưởng bộ phận", nhan_vien: "Nhân viên", ke_toan_kho: "Kế toán / Kho" };
const laQT = () => S.toi && S.toi.vai_tro === "quan_tri";
const laTruong = () => S.toi && (S.toi.vai_tro === "truong_bo_phan" || S.toi.vai_tro === "quan_tri");
const dangDung = (ds) => (ds || []).filter((x) => !x.an && x.dang_dung !== false);

function chon(ds, giaTri, rong, ten) {
  return h("select", {}, rong !== undefined ? h("option", { value: "" }, rong) : null,
    ds.map((x) => h("option", { value: x.id, selected: String(x.id) === String(giaTri ?? "") }, ten ? ten(x) : x.ten || x.ho_ten)));
}

function hop(tieuDe, than, nut) {
  return new Promise((xong) => {
    const dong = (v) => { lop.remove(); document.removeEventListener("keydown", phim); xong(v); };
    const phim = (e) => { if (e.key === "Escape") dong(null); };
    const lop = h("div", { class: "lop-phu", onclick: (e) => { if (e.target === lop) dong(null); } },
      h("div", { class: "hop", role: "dialog", "aria-modal": "true" }, h("h2", {}, tieuDe), h("div", { class: "than-hop" }, than),
        h("div", { class: "chan-hop" }, h("button", { class: "nut", onclick: () => dong(null) }, "Huỷ"),
          (nut || []).map((n) => h("button", { class: "nut " + (n.lop || "chinh"), onclick: async (e) => {
            e.target.disabled = true;
            try { const v = await n.lam(); if (v !== false) dong(v === undefined ? true : v); } catch (_) { /* đã báo lỗi */ }
            e.target.disabled = false;
          } }, n.ten)))));
    document.addEventListener("keydown", phim);
    document.body.append(lop);
    const o = lop.querySelector("input, textarea, select");
    if (o) o.focus();
  });
}
const xacNhan = (tin) => hop("Xác nhận", h("p", { style: "margin:0" }, tin), [{ ten: "Đồng ý", lam: () => true }]);

// ---------------------------------------------------------------- biểu tượng (vẽ riêng)
const BT = {
  khach: "M16 11a4 4 0 1 0-8 0 4 4 0 0 0 8 0zM4 21c0-4 4-6 8-6s8 2 8 6",
  marketing: "M3 11v2a1 1 0 0 0 1 1h2l5 4V6L6 10H4a1 1 0 0 0-1 1zm13-3a5 5 0 0 1 0 8",
  viec: "M9 11l2 2 4-4M4 5h16v14H4z",
  ban: "M3 4h2l2 11h11l2-8H6M9 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2zm9 0a1 1 0 1 0 0-2 1 1 0 0 0 0 2z",
  bao_cao: "M4 20V10m6 10V4m6 16v-7m4 7H2",
  cai_dat: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm7-3l2-1-2-4-2 1-2-1V5h-4v2l-2 1-2-1-2 4 2 1v2l-2 1 2 4 2-1 2 1v2h4v-2l2-1 2 1 2-4-2-1z",
};
const bieuTuong = (ten) => {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor");
  s.setAttribute("stroke-width", "1.8"); s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", BT[ten]); s.append(p);
  return s;
};

// ---------------------------------------------------------------- khung trang
const MENU = [
  ["khach", "Khách hàng", "#/khach"], ["marketing", "Marketing", "#/sap-co/marketing"], ["viec", "Công việc", "#/sap-co/viec"],
  ["ban", "Bán hàng", "#/sap-co/ban"], ["bao_cao", "Báo cáo", "#/sap-co/bao_cao"],
];
function khung(menuDang, tieuDe, tabs, noiDung) {
  const app = document.getElementById("app");
  const cts = S.toi.cong_ty || [];
  app.replaceChildren(h("div", { class: "khung" },
    h("nav", { class: "menu", "aria-label": "Menu chính" },
      MENU.map(([ma, ten, link]) => h("a", { href: link, class: (ma === menuDang ? "dang " : "") + (link.includes("sap-co") ? "sap-co" : "") }, bieuTuong(ma), ten)),
      h("div", { class: "gian" }),
      laQT() ? h("a", { href: "#/cai-dat/nguoi_dung", class: menuDang === "cai_dat" ? "dang" : "" }, bieuTuong("cai_dat"), "Cài đặt") : null),
    h("div", { class: "than" },
      h("header", { class: "dau" }, h("h1", {}, tieuDe),
        h("nav", { class: "tab-dau" }, (tabs || []).map(([ten, link, dang]) => h("a", { href: link, class: dang ? "dang" : "" }, ten))),
        h("div", { class: "phai-dau" },
          cts.length > 1 ? (() => { const s = chon(cts, S.toi.cong_ty_id); s.title = "Chọn công ty"; s.onchange = () => doiCongTy(+s.value); return s; })()
            : h("b", {}, (cts[0] || {}).ten || ""),
          h("button", { class: "nut", onclick: menuNguoi, title: "Tài khoản" }, S.toi.ho_ten))),
      h("main", { class: "noi-dung" }, noiDung))));
}
async function doiCongTy(id) {
  await thu(() => api("POST", "/api/chon-cong-ty", { cong_ty_id: id }));
  S.chon.clear(); S.loc.trang = 1; S.loc.giai_doan_id = ""; S.loc.nguon_id = ""; S.loc.nhom_id = ""; S.loc.phu_trach_id = "";
  await napToi(); dieuHuong("#/khach"); chay();
}
async function menuNguoi() {
  const cu = h("input", { type: "password", autocomplete: "current-password" }), moi = h("input", { type: "password", autocomplete: "new-password" });
  await hop(`${S.toi.ho_ten} (${S.toi.ten_dang_nhap}) — ${VAI_TRO[S.toi.vai_tro] || ""}`,
    [h("p", { class: "nho", style: "margin:0" }, `Phiên bản ${S.toi.version}`),
      h("label", { class: "o-form" }, "Mật khẩu cũ", cu), h("label", { class: "o-form" }, "Mật khẩu mới (ít nhất 8 ký tự)", moi)],
    [{ ten: "Đổi mật khẩu", lam: async () => { await thu(() => api("POST", "/api/doi-mat-khau", { mat_khau_cu: cu.value, mat_khau_moi: moi.value })); thongBao("Đã đổi mật khẩu"); } },
      { ten: "Đăng xuất", lop: "do", lam: async () => { await api("POST", "/api/dang-xuat"); S.toi = null; dieuHuong("#/dang-nhap"); } }]);
}

// ---------------------------------------------------------------- đăng nhập
function trangDangNhap() {
  const ten = h("input", { autocomplete: "username", required: true }), mk = h("input", { type: "password", autocomplete: "current-password", required: true });
  const loi = h("div", { class: "loi-o" });
  document.getElementById("app").replaceChildren(h("div", { class: "dang-nhap" },
    h("form", { class: "the", onsubmit: async (e) => {
      e.preventDefault(); loi.textContent = "";
      try { await api("POST", "/api/dang-nhap", { ten_dang_nhap: ten.value, mat_khau: mk.value }); await napToi(); dieuHuong("#/khach"); chay(); }
      catch (er) { loi.textContent = er.message; }
    } }, h("h1", {}, "Đăng nhập CRM"), h("label", { class: "o-form" }, "Tên đăng nhập", ten), h("label", { class: "o-form" }, "Mật khẩu", mk), loi,
      h("button", { class: "nut chinh", type: "submit" }, "Đăng nhập"))));
  ten.focus();
}

// ---------------------------------------------------------------- danh sách khách
const tabKhach = (dang) => [["Danh sách khách hàng", "#/khach", dang === "ds"], ["Hộp chờ (chưa có SĐT)", "#/hop-cho", dang === "cho"]];

async function trangDsKhach(hopCho) {
  const L = S.loc;
  const tham = new URLSearchParams();
  for (const k of ["q", "giai_doan_id", "nguon_id", "nhom_id", "phu_trach_id", "trang", "so_dong", "sap_xep"]) if (L[k]) tham.set(k, L[k]);
  if (L.cua_toi) tham.set("cua_toi", "true");
  if (hopCho) { tham.set("hop_cho", "true"); tham.delete("giai_doan_id"); }
  const d = await thu(() => api("GET", "/api/khach?" + tham));
  const tong = Object.values(d.dem_giai_doan).reduce((a, b) => a + b, 0);

  const o_tim = h("input", { type: "search", placeholder: "Tìm tên, SĐT, mã khách, mã kênh…", value: L.q });
  let hen; o_tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = o_tim.value; L.trang = 1; chay(); }, 350); };
  const loc = (ten, ds, rong) => { const s = chon(ds, L[ten], rong); s.onchange = () => { L[ten] = s.value; L.trang = 1; chay(); }; return s; };
  const cuaToi = h("label", { class: "nho", style: "display:flex;gap:4px;align-items:center" },
    h("input", { type: "checkbox", checked: L.cua_toi, onchange: (e) => { L.cua_toi = e.target.checked; L.trang = 1; chay(); } }), "Của tôi");
  const sapXep = (() => { const s = h("select", {}, [["moi", "Mới tạo trước"], ["cu", "Cũ trước"], ["ten", "Theo tên"], ["lien_he", "Liên hệ gần đây"]].map(([v, t]) => h("option", { value: v, selected: L.sap_xep === v }, t))); s.onchange = () => { L.sap_xep = s.value; chay(); }; return s; })();

  const chipGd = hopCho ? null : h("div", { class: "chip-gd" },
    h("button", { class: L.giai_doan_id ? "" : "dang", onclick: () => { L.giai_doan_id = ""; L.trang = 1; chay(); } }, "Tất cả ", h("b", {}, tong.toLocaleString("vi-VN"))),
    S.ch.giai_doan.filter((g) => !g.an || d.dem_giai_doan[g.id]).map((g) => h("button", { class: String(L.giai_doan_id) === String(g.id) ? "dang" : "", title: g.dinh_nghia,
      onclick: () => { L.giai_doan_id = g.id; L.trang = 1; chay(); } }, h("span", { class: "cham", style: `background:${g.mau}` }), g.ten, " ", h("b", {}, (d.dem_giai_doan[g.id] || 0).toLocaleString("vi-VN")))));

  const tatCa = h("input", { type: "checkbox", title: "Chọn cả trang", checked: d.khach.length && d.khach.every((k) => S.chon.has(k.id)),
    onchange: (e) => { d.khach.forEach((k) => e.target.checked ? S.chon.add(k.id) : S.chon.delete(k.id)); chay(); } });
  const bang = d.khach.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, h("th", {}), h("th", {}, tatCa), h("th", {}, "Mã"), h("th", {}, "Tên khách hàng"), h("th", {}, hopCho ? "Kênh" : "SĐT"),
      hopCho ? null : h("th", {}, "Mối quan hệ"), h("th", {}, "Người phụ trách"), h("th", {}, "Nguồn"), h("th", {}, "Liên hệ cuối"), h("th", {}, "Ngày tạo"))),
    h("tbody", {}, d.khach.map((k) => h("tr", { onclick: (e) => { if (e.target.type !== "checkbox") dieuHuong("#/khach/" + k.id); } },
      h("td", { class: "vach" }, h("span", { style: `background:${hopCho ? "#94a3b8" : mauGd(k.giai_doan_id)}` })),
      h("td", {}, h("input", { type: "checkbox", checked: S.chon.has(k.id), onchange: (e) => { e.target.checked ? S.chon.add(k.id) : S.chon.delete(k.id); chay(); } })),
      h("td", { class: "nho" }, k.ma_kh), h("td", {}, h("b", {}, k.ten)),
      h("td", {}, hopCho ? k.kenh.map((m) => `${TEN_KENH[m.kenh] || m.kenh}${m.ten_hien_thi ? ": " + m.ten_hien_thi : ""}`).join(", ") : (k.sdt || "")),
      hopCho ? null : h("td", {}, h("span", { class: "nhan-gd", style: `background:${mauGd(k.giai_doan_id)}` }, tenGd(k.giai_doan_id))),
      h("td", {}, k.phu_trach_id ? tenNguoi(k.phu_trach_id) : h("span", { class: "nho" }, "Chưa có")), h("td", {}, k.nguon_id ? tenNguon(k.nguon_id) : ""),
      h("td", {}, ngayGio(k.lien_he_cuoi)), h("td", {}, ngay(k.tao_luc))))))) : h("div", { class: "trong" }, hopCho ? "Hộp chờ trống." : "Chưa có khách nào khớp bộ lọc.");

  const soTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const chan = h("div", { class: "chan-bang" },
    h("span", { class: "nho" }, `Hiển thị ${d.tong ? (d.trang - 1) * d.so_dong + 1 : 0}–${Math.min(d.trang * d.so_dong, d.tong)} / ${d.tong.toLocaleString("vi-VN")} khách`),
    h("div", { style: "display:flex;gap:6px;align-items:center" },
      h("button", { class: "nut", disabled: d.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹ Trước"), h("span", {}, `${d.trang} / ${soTrang}`),
      h("button", { class: "nut", disabled: d.trang >= soTrang, onclick: () => { L.trang++; chay(); } }, "Sau ›"),
      (() => { const s = h("select", { title: "Số dòng mỗi trang" }, [20, 50, 100, 200, 500].map((n) => h("option", { value: n, selected: L.so_dong === n }, `${n} dòng`))); s.onchange = () => { L.so_dong = +s.value; L.trang = 1; chay(); }; return s; })()));

  khung("khach", "Khách hàng", tabKhach(hopCho ? "cho" : "ds"), [
    h("div", { class: "thanh-loc" }, o_tim, loc("nguon_id", dangDung(S.ch.nguon), "Mọi nguồn"), loc("nhom_id", dangDung(S.ch.nhom), "Mọi nhóm khách"),
      laTruong() ? loc("phu_trach_id", dangDung(S.ch.nguoi_dung), "Mọi người phụ trách") : null, cuaToi, sapXep,
      h("div", { style: "flex:1" }), h("button", { class: "nut chinh", onclick: () => formKhach(null, hopCho) }, hopCho ? "+ Thêm vào Hộp chờ" : "+ Thêm khách hàng")),
    chipGd, h("div", { class: "the" }, bang, chan, S.chon.size ? thanhHangLoat() : null)]);
}

function thanhHangLoat() {
  const lam = async (hanh_dong, gia_tri, mo_ta) => {
    if (!gia_tri) return;
    if (!(await xacNhan(`${mo_ta} cho ${S.chon.size} khách đã chọn?`))) return;
    const r = await thu(() => api("POST", "/api/khach/hang-loat", { ids: [...S.chon], hanh_dong, gia_tri }));
    thongBao(`Xong ${r.thanh_cong} khách` + (r.loi.length ? `, ${r.loi.length} khách lỗi: ${r.loi[0].loi}` : ""), r.loi.length > 0);
    S.chon.clear(); chay();
  };
  const s1 = chon(dangDung(S.ch.nguoi_dung), "", "Đổi người phụ trách…"); s1.onchange = () => lam("doi_phu_trach", +s1.value, `Đổi người phụ trách thành ${tenNguoi(+s1.value)}`);
  const s2 = chon(dangDung(S.ch.giai_doan).filter((g) => !g.can_ly_do), "", "Đổi mối quan hệ…"); s2.onchange = () => lam("doi_giai_doan", +s2.value, `Đổi mối quan hệ thành "${tenGd(+s2.value)}"`);
  const s3 = chon(dangDung(S.ch.nhom), "", "Đổi nhóm khách…"); s3.onchange = () => lam("doi_nhom", +s3.value, `Đổi nhóm thành "${tenNhom(+s3.value)}"`);
  return h("div", { class: "thanh-hang-loat" }, h("b", {}, `Đã chọn ${S.chon.size}`), laTruong() ? s1 : null, s2, s3,
    h("button", { class: "nut", onclick: () => { S.chon.clear(); chay(); } }, "Bỏ chọn"));
}

// ---------------------------------------------------------------- form thêm / sửa khách
function oTruongRieng(t, giaTri) {
  let o;
  if (t.kieu === "chu_dai") o = h("textarea", { rows: 2 }, giaTri || "");
  else if (t.kieu === "so") o = h("input", { type: "number", step: "any", value: giaTri ?? "" });
  else if (t.kieu === "ngay") o = h("input", { type: "date", value: giaTri || "" });
  else if (t.kieu === "chon_1") o = h("select", {}, h("option", { value: "" }, "—"), (t.lua_chon || []).map((x) => h("option", { value: x, selected: x === giaTri }, x)));
  else if (t.kieu === "chon_nhieu") {
    o = h("div", { style: "display:flex;flex-wrap:wrap;gap:8px" }, (t.lua_chon || []).map((x) => h("label", { style: "display:flex;gap:4px;align-items:center" },
      h("input", { type: "checkbox", value: x, checked: (giaTri || []).includes(x) }), x)));
    o.layGiaTri = () => [...o.querySelectorAll("input:checked")].map((i) => i.value);
  } else o = h("input", { value: giaTri || "" });
  if (!o.layGiaTri) o.layGiaTri = () => o.value;
  return o;
}

async function formKhach(k, hopCho) {
  const moi = !k; k = k || {};
  const laHopCho = moi ? hopCho : k.trang_thai === "cho";
  const o = {
    ten: h("input", { value: k.ten || "", required: true }), sdt: h("input", { value: k.sdt || "", inputmode: "tel" }), sdt_phu: h("input", { value: k.sdt_phu || "" }),
    email: h("input", { type: "email", value: k.email || "" }), tinh: h("input", { value: k.tinh || "" }), dia_chi: h("input", { value: k.dia_chi || "" }),
    loai_khach: h("select", {}, Object.entries(LOAI_KHACH).map(([v, t]) => h("option", { value: v, selected: (k.loai_khach || "ca_nhan") === v }, t))),
    nhom_id: chon(dangDung(S.ch.nhom), k.nhom_id, "—"), nguon_id: chon(dangDung(S.ch.nguon), k.nguon_id, "—"),
    ghi_chu: h("textarea", { rows: 2 }, k.ghi_chu || ""),
  };
  const phuTrach = moi && laTruong() && !laHopCho ? chon(dangDung(S.ch.nguoi_dung), S.toi.id) : null;
  const kenh = moi && laHopCho ? { kenh: h("select", {}, Object.entries(TEN_KENH).map(([v, t]) => h("option", { value: v }, t))), ma: h("input", { placeholder: "Mã / ID khách trên kênh" }), ten: h("input", { placeholder: "Tên hiển thị trên kênh" }) } : null;
  const truong = dangDung(S.ch.truong_rieng).map((t) => [t, oTruongRieng(t, (k.truong_rieng || {})[t.ma])]);
  const baoSdt = h("div");
  let hen;
  o.sdt.oninput = () => {
    clearTimeout(hen); baoSdt.replaceChildren();
    const v = o.sdt.value.trim(); if (v.replace(/\D/g, "").length < 9 || v === (k.sdt || "")) return;
    hen = setTimeout(async () => {
      const r = await api("GET", "/api/khach/kiem-sdt?sdt=" + encodeURIComponent(v)).catch(() => null);
      if (!r) return;
      if (!r.hop_le) baoSdt.replaceChildren(h("span", { class: "loi-o" }, r.loi));
      else if (r.trung && r.trung.khach_id !== k.id) baoSdt.replaceChildren(h("div", { class: "canh-bao" }, `Số này đã có khách ${r.trung.ma_kh}`,
        r.trung.ten ? ` (${r.trung.ten})` : "", r.trung.phu_trach ? ` — ${r.trung.phu_trach} đang phụ trách.` : ".",
        r.trung.khach_id ? [" ", h("a", { href: "#/khach/" + r.trung.khach_id, onclick: () => document.querySelector(".lop-phu")?.remove() }, "Mở khách này")] : "",
        laHopCho && !moi ? " Lưu sẽ GỘP hộp chờ này vào khách đó." : ""));
    }, 400);
  };
  const nhan = (t, bb, oo, rong) => h("label", { class: rong ? "rong" : "" }, h("span", { class: bb ? "bat-buoc" : "" }, t), oo);
  const than = h("div", { class: "luoi-form" },
    nhan("Tên khách hàng / doanh nghiệp", true, o.ten, true),
    nhan("Số điện thoại", !laHopCho, h("div", {}, o.sdt, baoSdt)), nhan("SĐT khác", false, o.sdt_phu),
    nhan("Email", false, o.email), nhan("Loại khách", false, o.loai_khach), nhan("Nhóm khách", false, o.nhom_id), nhan("Nguồn", false, o.nguon_id),
    phuTrach ? nhan("Người phụ trách", true, phuTrach) : null, nhan("Tỉnh / TP", false, o.tinh), nhan("Địa chỉ", false, o.dia_chi, true),
    kenh ? [nhan("Kênh", true, kenh.kenh), nhan("Mã khách trên kênh", true, kenh.ma), nhan("Tên hiển thị", false, kenh.ten, true)] : null,
    truong.map(([t, oo]) => nhan(t.ten, t.bat_buoc && !laHopCho, oo, t.kieu === "chu_dai" || t.kieu === "chon_nhieu")),
    nhan("Ghi chú", false, o.ghi_chu, true));
  const luu = async () => {
    const d = {};
    for (const [f, oo] of Object.entries(o)) d[f] = f.endsWith("_id") ? (oo.value ? +oo.value : null) : oo.value;
    if (!d.sdt) d.sdt = null;
    d.truong_rieng = Object.fromEntries(truong.map(([t, oo]) => [t.ma, oo.layGiaTri()]));
    if (phuTrach) d.phu_trach_id = +phuTrach.value;
    if (kenh) d.kenh = [{ kenh: kenh.kenh.value, ma: kenh.ma.value, ten_hien_thi: kenh.ten.value }];
    const r = await thu(() => moi ? api("POST", "/api/khach", d) : api("PUT", "/api/khach/" + k.id, d));
    if (r.gop_vao !== undefined) { thongBao(`Đã gộp vào khách ${r.ma_kh} (cùng SĐT)`); dieuHuong(r.gop_vao ? "#/khach/" + r.gop_vao : "#/hop-cho"); }
    else { thongBao(moi ? "Đã thêm khách" : "Đã lưu"); dieuHuong("#/khach/" + r.id); }
    chay();
  };
  await hop(moi ? (laHopCho ? "Thêm khách vào Hộp chờ" : "Thêm khách hàng") : "Sửa thông tin khách", than, [{ ten: "Lưu", lam: luu }]);
}

// ---------------------------------------------------------------- chi tiết khách
async function trangCtKhach(id, tab) {
  const k = await thu(() => api("GET", "/api/khach/" + id));
  tab = tab || "trao-doi";
  const hopCho = k.trang_thai === "cho";

  const chonGd = chon(S.ch.giai_doan.filter((g) => !g.an || g.id === k.giai_doan_id), k.giai_doan_id);
  chonGd.disabled = !k.sua_duoc; chonGd.style.cssText = `background:${mauGd(k.giai_doan_id)};color:#fff;font-weight:600;border:0`;
  chonGd.onchange = async () => {
    const g = timTheoId(S.ch.giai_doan, +chonGd.value); let ly_do = "";
    if (g.can_ly_do) {
      const o = h("textarea", { rows: 3 });
      const ok = await hop(`Lý do chuyển sang "${g.ten}"`, [h("p", { class: "nho", style: "margin:0" }, g.dinh_nghia), o], [{ ten: "Lưu", lam: () => { if (!o.value.trim()) { thongBao("Phải ghi lý do", true); return false; } ly_do = o.value; } }]);
      if (!ok) { chonGd.value = k.giai_doan_id; return; }
    }
    await thu(() => api("POST", `/api/khach/${k.id}/giai-doan`, { giai_doan_id: g.id, ly_do })).catch(() => { chonGd.value = k.giai_doan_id; throw 0; });
    thongBao(`Đã chuyển sang "${g.ten}"`); chay();
  };
  let oPhuTrach;
  if (hopCho && !k.phu_trach_id) oPhuTrach = h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("POST", `/api/khach/${k.id}/phu-trach`, { nguoi_dung_id: S.toi.id })); thongBao("Đã nhận khách"); chay(); } }, "Nhận khách này");
  else if (laTruong()) { oPhuTrach = chon(dangDung(S.ch.nguoi_dung), k.phu_trach_id, k.phu_trach_id ? undefined : "—"); oPhuTrach.onchange = async () => { if (!(await xacNhan(`Chuyển khách cho ${tenNguoi(+oPhuTrach.value)}?`))) { oPhuTrach.value = k.phu_trach_id; return; } await thu(() => api("POST", `/api/khach/${k.id}/phu-trach`, { nguoi_dung_id: +oPhuTrach.value })); thongBao("Đã chuyển người phụ trách"); chay(); }; }
  else oPhuTrach = h("span", {}, k.phu_trach_id ? tenNguoi(k.phu_trach_id) : "—");

  const themLq = chon(dangDung(S.ch.nguoi_dung).filter((u) => u.id !== k.phu_trach_id && !k.lien_quan.includes(u.id)), "", "+ Thêm người liên quan");
  themLq.onchange = async () => { await thu(() => api("POST", `/api/khach/${k.id}/lien-quan`, { nguoi_dung_id: +themLq.value })); chay(); };
  const lienQuan = h("div", { style: "display:flex;flex-wrap:wrap;gap:6px;align-items:center" },
    k.lien_quan.map((u) => h("span", { class: "nhan-gd", style: "background:#64748b" }, tenNguoi(u),
      k.sua_duoc ? h("a", { href: "#", style: "color:#fff;margin-left:6px", title: "Bỏ", onclick: async (e) => { e.preventDefault(); await thu(() => api("POST", `/api/khach/${k.id}/lien-quan`, { nguoi_dung_id: u, bo: true })); chay(); } }, "×") : null)),
    k.sua_duoc ? themLq : null);

  const dong = (ten, gt) => [h("span", {}, ten), h("span", {}, gt === null || gt === undefined || gt === "" ? "—" : gt)];
  const giaTriTruong = (t) => { const v = (k.truong_rieng || {})[t.ma]; return Array.isArray(v) ? v.join(", ") : (t.kieu === "ngay" && v ? ngay(v) : v); };
  const trai = h("div", { class: "the ct-trai" },
    h("div", { class: "khoi" }, h("p", { class: "ct-ten" }, k.ten), h("div", { class: "nho" }, k.ma_kh, hopCho ? " · HỘP CHỜ (chưa có SĐT)" : ""),
      h("div", { style: "margin-top:8px;display:grid;gap:4px" }, k.sdt ? h("a", { href: "tel:" + k.sdt }, "📞 " + k.sdt) : null, k.email ? h("span", {}, "✉ " + k.email) : null)),
    h("div", { class: "khoi dong-tt" }, h("span", {}, "Mối quan hệ"), hopCho ? h("span", { class: "nho" }, "Chưa tính (Hộp chờ)") : chonGd,
      h("span", {}, "Người phụ trách"), oPhuTrach, h("span", {}, "Người liên quan"), lienQuan),
    h("div", { class: "khoi ba-so" }, h("div", {}, h("b", {}, k.lien_he_cuoi ? ngay(k.lien_he_cuoi) : "—"), h("span", { class: "nho" }, "Liên hệ cuối")),
      h("div", {}, h("b", {}, k.so_tuong_tac), h("span", { class: "nho" }, "Tương tác")), h("div", {}, h("b", {}, "—"), h("span", { class: "nho" }, "Đơn hàng (đợt 4)"))),
    h("div", { class: "khoi dong-tt" }, dong("Nguồn", k.nguon_id ? tenNguon(k.nguon_id) : ""), dong("Nhóm khách", k.nhom_id ? tenNhom(k.nhom_id) : ""),
      dong("Loại khách", LOAI_KHACH[k.loai_khach]), dong("SĐT khác", k.sdt_phu), dong("Tỉnh / TP", k.tinh), dong("Địa chỉ", k.dia_chi),
      dangDung(S.ch.truong_rieng).map((t) => dong(t.ten, giaTriTruong(t))), dong("Ghi chú", k.ghi_chu),
      dong("Người tạo", k.tao_boi_id ? tenNguoi(k.tao_boi_id) : ""), dong("Ngày tạo", ngayGio(k.tao_luc)),
      k.ly_do_giai_doan ? dong("Lý do (giai đoạn)", k.ly_do_giai_doan) : null),
    h("div", { class: "khoi", style: "display:flex;gap:8px;flex-wrap:wrap" },
      k.sua_duoc ? h("button", { class: "nut", onclick: () => formKhach(k) }, "Sửa thông tin") : null,
      laTruong() ? h("button", { class: "nut", onclick: () => gopKhach(k) }, "Gộp khách trùng") : null,
      laTruong() ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá khách ${k.ten}? (vào thùng rác, Quản trị khôi phục được)`))) return; await thu(() => api("DELETE", "/api/khach/" + k.id)); thongBao("Đã xoá"); dieuHuong(hopCho ? "#/hop-cho" : "#/khach"); } }, "Xoá") : null));

  const tabs = [["trao-doi", "Trao đổi"], ["kenh", `Kênh (${k.kenh.length})`], ["nhat-ky", "Nhật ký thay đổi"]];
  const vungTab = h("div", {});
  const phai = h("div", { class: "the" }, h("nav", { class: "tab-ct" }, tabs.map(([ma, ten]) => h("a", { href: `#/khach/${k.id}/${ma}`, class: ma === tab ? "dang" : "" }, ten))), vungTab);
  khung("khach", "Khách hàng", tabKhach(hopCho ? "cho" : "ds"), [h("div", { style: "margin-bottom:10px" }, h("a", { href: hopCho ? "#/hop-cho" : "#/khach" }, "‹ Danh sách")), h("div", { class: "ct" }, trai, phai)]);
  if (tab === "kenh") vungTab.append(tabKenh(k));
  else if (tab === "nhat-ky") vungTab.append(await tabNhatKy(k));
  else vungTab.append(await tabTraoDoi(k));
}

async function tabTraoDoi(k) {
  const ds = await thu(() => api("GET", `/api/khach/${k.id}/trao-doi`));
  const o = h("textarea", { placeholder: "Ghi chăm sóc, kết quả gọi, hẹn…" });
  const loai = h("select", {}, h("option", { value: "ghi_chu" }, "Ghi chú"), h("option", { value: "cuoc_goi" }, "Cuộc gọi"));
  const mau = chon(S.ch.mau_trao_doi, "", "Chèn khung mẫu…");
  mau.onchange = () => { const m = timTheoId(S.ch.mau_trao_doi, +mau.value); if (m) { o.value = (o.value ? o.value + "\n" : "") + m.noi_dung; o.focus(); } mau.value = ""; };
  const gui = async () => { if (!o.value.trim()) return; await thu(() => api("POST", `/api/khach/${k.id}/trao-doi`, { noi_dung: o.value, loai: loai.value })); chay(); };
  o.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) gui(); });
  return h("div", {}, h("div", { class: "soan" }, o, h("div", { class: "hang" }, loai, mau, h("span", { class: "nho", style: "flex:1" }, "Ctrl + Enter để gửi"), h("button", { class: "nut chinh", onclick: gui }, "Gửi"))),
    ds.length ? ds.map((t) => h("div", { class: "td " + (t.loai === "he_thong" ? "he-thong" : "") }, h("div", { class: "anh" }, (t.nguoi || "?").trim().slice(0, 1).toUpperCase()),
      h("div", {}, h("div", {}, h("b", {}, t.nguoi), " ", h("span", { class: "nho" }, ngayGio(t.tao_luc), t.loai === "cuoc_goi" ? " · Cuộc gọi" : "")), h("div", { class: "nd" }, t.noi_dung))))
      : h("div", { class: "trong" }, "Chưa có trao đổi."));
}

function tabKenh(k) {
  const kenh = h("select", {}, Object.entries(TEN_KENH).map(([v, t]) => h("option", { value: v }, t))), ma = h("input", { placeholder: "Mã / ID trên kênh" }), ten = h("input", { placeholder: "Tên hiển thị" });
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("p", { class: "nho", style: "margin:0" }, "Mã khách trên Facebook / Zalo / TikTok / Shopee… Sau này nối Pancake sẽ tự gắn lịch sử chat vào đúng khách theo mã này."),
    k.kenh.length ? h("table", { class: "bang" }, h("tbody", {}, k.kenh.map((m) => h("tr", {}, h("td", {}, TEN_KENH[m.kenh] || m.kenh), h("td", {}, m.ma), h("td", {}, m.ten_hien_thi || ""))))) : h("div", { class: "nho" }, "Chưa có mã kênh."),
    k.sua_duoc ? h("div", { class: "hang", style: "display:flex;gap:8px;flex-wrap:wrap" }, kenh, ma, ten, h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("POST", `/api/khach/${k.id}/kenh`, { kenh: kenh.value, ma: ma.value, ten_hien_thi: ten.value })); thongBao("Đã thêm"); chay(); } }, "Thêm")) : null);
}

const TEN_HD = { tao: "Tạo khách", sua: "Sửa thông tin", doi_giai_doan: "Đổi mối quan hệ", doi_phu_trach: "Đổi người phụ trách", them_lien_quan: "Thêm người liên quan", bo_lien_quan: "Bỏ người liên quan", them_kenh: "Thêm mã kênh", xoa: "Xoá", khoi_phuc: "Khôi phục", gop: "Gộp khách" };
const TEN_TRUONG = { ten: "Tên", sdt: "SĐT", sdt_phu: "SĐT khác", email: "Email", dia_chi: "Địa chỉ", tinh: "Tỉnh", loai_khach: "Loại khách", nhom_id: "Nhóm", nguon_id: "Nguồn", ghi_chu: "Ghi chú", trang_thai: "Trạng thái", giai_doan_id: "Mối quan hệ", phu_trach_id: "Người phụ trách", truong_rieng: "Trường riêng" };
function moTaGiaTri(f, v) {
  if (v === null || v === undefined || v === "") return "—";
  if (f === "giai_doan_id") return tenGd(v); if (f === "phu_trach_id" || f === "nguoi_dung_id") return tenNguoi(v);
  if (f === "nguon_id") return tenNguon(v); if (f === "nhom_id") return tenNhom(v); if (f === "loai_khach") return LOAI_KHACH[v] || v;
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}
async function tabNhatKy(k) {
  const ds = await thu(() => api("GET", `/api/khach/${k.id}/nhat-ky`));
  return h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, h("th", {}, "Lúc"), h("th", {}, "Người"), h("th", {}, "Việc"), h("th", {}, "Chi tiết"))),
    h("tbody", {}, ds.map((n) => h("tr", {}, h("td", {}, ngayGio(n.luc)), h("td", {}, n.nguoi), h("td", {}, TEN_HD[n.hanh_dong] || n.hanh_dong),
      h("td", { style: "white-space:normal" }, Object.keys(Object.assign({}, n.truoc, n.sau)).filter((f) => n.hanh_dong !== "tao" || n.sau[f]).slice(0, 8).map((f) =>
        h("div", {}, h("span", { class: "nho" }, (TEN_TRUONG[f] || f) + ": "), n.hanh_dong === "tao" ? moTaGiaTri(f, n.sau[f]) : `${moTaGiaTri(f, n.truoc[f])} → ${moTaGiaTri(f, n.sau[f])}`))))))));
}

async function gopKhach(k) {
  const o = h("input", { placeholder: "Mã khách (KH-…) hoặc SĐT của hồ sơ trùng" }), kq = h("div");
  let bo = null;
  o.oninput = async () => {
    bo = null; kq.replaceChildren();
    if (o.value.trim().length < 4) return;
    const d = await api("GET", "/api/khach?q=" + encodeURIComponent(o.value.trim()) + "&so_dong=5").catch(() => null);
    const d2 = await api("GET", "/api/khach?hop_cho=true&q=" + encodeURIComponent(o.value.trim()) + "&so_dong=5").catch(() => null);
    const ds = [...(d ? d.khach : []), ...(d2 ? d2.khach : [])].filter((x) => x.id !== k.id);
    kq.replaceChildren(...ds.map((x) => h("label", { style: "display:flex;gap:8px;align-items:center;padding:4px 0" },
      h("input", { type: "radio", name: "bo", onchange: () => { bo = x; } }), `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)));
  };
  await hop(`Gộp hồ sơ trùng vào ${k.ma_kh} (${k.ten})`, [h("p", { class: "nho", style: "margin:0" }, "Hồ sơ được chọn sẽ chuyển hết trao đổi + mã kênh + người liên quan sang khách này, rồi vào thùng rác."), o, kq],
    [{ ten: "Gộp", lam: async () => { if (!bo) { thongBao("Chọn hồ sơ cần gộp", true); return false; } await thu(() => api("POST", `/api/khach/${k.id}/gop`, { bo_id: bo.id })); thongBao("Đã gộp"); chay(); } }]);
}

// ---------------------------------------------------------------- cài đặt (Quản trị)
const DM = {
  giai_doan: ["Mối quan hệ (giai đoạn)", [["ten", "Tên", "chu"], ["mau", "Màu", "mau"], ["dinh_nghia", "Định nghĩa (hiện khi rê chuột)", "chu_dai"], ["thu_tu", "Thứ tự", "so"], ["mac_dinh", "Mặc định cho khách mới", "co"], ["can_ly_do", "Bắt buộc ghi lý do", "co"], ["an", "Ẩn", "co"]]],
  nguon: ["Nguồn khách", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  nhom: ["Nhóm khách", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  truong_rieng: ["Trường riêng", [["ten", "Tên trường", "chu"], ["kieu", "Kiểu", "kieu"], ["lua_chon", "Danh sách chọn (mỗi dòng 1 lựa chọn)", "ds"], ["bat_buoc", "Bắt buộc", "co"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  bo_phan: ["Bộ phận", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"]]],
  mau_trao_doi: ["Khung trao đổi mẫu", [["ten", "Tên", "chu"], ["noi_dung", "Nội dung", "chu_dai"]]],
};
const KIEU = { chu: "Chữ", chu_dai: "Chữ dài", so: "Số", ngay: "Ngày", chon_1: "Chọn 1", chon_nhieu: "Chọn nhiều" };
const tabCaiDat = (dang) => [["Người dùng", "#/cai-dat/nguoi_dung", dang === "nguoi_dung"], ...Object.entries(DM).map(([m, [t]]) => [t, "#/cai-dat/" + m, dang === m]), ["Thùng rác", "#/cai-dat/thung_rac", dang === "thung_rac"]];

async function trangCaiDat(tab) {
  if (!laQT()) { dieuHuong("#/khach"); return; }
  tab = tab || "nguoi_dung";
  let nd;
  if (tab === "nguoi_dung") nd = caiDatNguoi();
  else if (tab === "thung_rac") nd = await caiDatThungRac();
  else nd = caiDatDanhMuc(tab);
  khung("cai_dat", "Cài đặt", tabCaiDat(tab), nd);
}

function caiDatDanhMuc(ma) {
  const [ten, truong] = DM[ma];
  const ds = S.ch[ma];
  const hien = (x, [f, , kieu]) => kieu === "co" ? (x[f] ? "✓" : "") : kieu === "mau" ? h("span", { class: "nhan-gd", style: `background:${x[f]}` }, x[f]) : kieu === "kieu" ? KIEU[x[f]] : kieu === "ds" ? (x[f] || []).join(", ") : x[f];
  return [h("div", { class: "thanh-loc" }, h("div", { style: "flex:1" }, ma === "truong_rieng" ? h("span", { class: "nho" }, "Xoá trường = ẩn đi (dữ liệu khách cũ vẫn giữ).") : null), h("button", { class: "nut chinh", onclick: () => formDanhMuc(ma) }, "+ Thêm")),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, truong.map(([, t]) => h("th", {}, t)), h("th", {}))),
      h("tbody", {}, ds.map((x) => h("tr", { onclick: () => formDanhMuc(ma, x) }, truong.map((t) => h("td", { style: t[2] === "chu_dai" ? "white-space:normal;max-width:360px" : "" }, hien(x, t))),
        h("td", {}, h("button", { class: "nut do", onclick: async (e) => { e.stopPropagation(); if (!(await xacNhan(`Xoá "${x.ten}"? Đang có khách dùng thì chỉ ẩn đi.`))) return; await thu(() => api("DELETE", `/api/cai-dat/${ma}/${x.id}`)); await napCauHinh(); chay(); } }, "Xoá")))))))];
}

async function formDanhMuc(ma, x) {
  x = x || {};
  const [ten, truong] = DM[ma];
  const o = {};
  const than = h("div", { class: "luoi-form" }, truong.map(([f, t, kieu]) => {
    let e;
    if (kieu === "co") e = h("input", { type: "checkbox", checked: x[f] });
    else if (kieu === "mau") e = h("input", { type: "color", value: x[f] || "#0f766e" });
    else if (kieu === "so") e = h("input", { type: "number", value: x[f] ?? (S.ch[ma].length) });
    else if (kieu === "chu_dai") e = h("textarea", { rows: 4 }, x[f] || "");
    else if (kieu === "ds") e = h("textarea", { rows: 4 }, (x[f] || []).join("\n"));
    else if (kieu === "kieu") e = h("select", {}, Object.entries(KIEU).map(([v, tt]) => h("option", { value: v, selected: (x[f] || "chu") === v }, tt)));
    else e = h("input", { value: x[f] || "" });
    o[f] = [e, kieu];
    return h("label", { class: kieu === "chu_dai" || kieu === "ds" ? "rong" : "" }, t, e);
  }));
  await hop((x.id ? "Sửa " : "Thêm ") + ten.toLowerCase(), than, [{ ten: "Lưu", lam: async () => {
    const d = {};
    for (const [f, [e, kieu]] of Object.entries(o)) d[f] = kieu === "co" ? e.checked : kieu === "so" ? +e.value : kieu === "ds" ? e.value.split("\n").map((s) => s.trim()).filter(Boolean) : e.value;
    await thu(() => x.id ? api("PUT", `/api/cai-dat/${ma}/${x.id}`, d) : api("POST", `/api/cai-dat/${ma}`, d));
    thongBao("Đã lưu"); await napCauHinh(); chay();
  } }]);
}

function caiDatNguoi() {
  return [h("div", { class: "thanh-loc" }, h("div", { style: "flex:1" }, h("span", { class: "nho" }, "Người đã có ở công ty khác: chỉ cần gõ đúng tên đăng nhập, giữ mật khẩu cũ.")), h("button", { class: "nut chinh", onclick: () => formNguoi() }, "+ Thêm người dùng")),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, ["Họ tên", "Tên đăng nhập", "Vai trò", "Bộ phận", "Trạng thái"].map((t) => h("th", {}, t)))),
      h("tbody", {}, S.ch.nguoi_dung.map((u) => h("tr", { onclick: () => formNguoi(u) }, h("td", {}, h("b", {}, u.ho_ten)), h("td", {}, u.ten_dang_nhap), h("td", {}, VAI_TRO[u.vai_tro]),
        h("td", {}, u.bo_phan_id ? (timTheoId(S.ch.bo_phan, u.bo_phan_id) || {}).ten : "—"), h("td", {}, u.dang_dung ? "Đang dùng" : h("span", { class: "loi-o" }, "Đã khoá"))))))),
    h("p", { class: "nho" }, "Quyền: Quản trị thấy hết + cài đặt · Trưởng bộ phận thấy khách cả bộ phận, chia / chuyển khách · Nhân viên thấy khách mình phụ trách + được thêm làm người liên quan · Kế toán / Kho: dùng từ đợt đơn hàng.")];
}

async function formNguoi(u) {
  u = u || {};
  const o = { ho_ten: h("input", { value: u.ho_ten || "" }), ten_dang_nhap: h("input", { value: u.ten_dang_nhap || "", disabled: !!u.id, autocomplete: "off" }),
    vai_tro: h("select", {}, Object.entries(VAI_TRO).map(([v, t]) => h("option", { value: v, selected: (u.vai_tro || "nhan_vien") === v }, t))),
    bo_phan_id: chon(S.ch.bo_phan, u.bo_phan_id, "—"), mat_khau: h("input", { type: "password", autocomplete: "new-password", placeholder: u.id ? "Để trống = giữ mật khẩu cũ" : "Ít nhất 8 ký tự" }) };
  const dung = h("input", { type: "checkbox", checked: u.id ? u.dang_dung : true });
  await hop(u.id ? "Sửa người dùng" : "Thêm người dùng", h("div", { class: "luoi-form" },
    h("label", {}, "Họ tên", o.ho_ten), h("label", {}, "Tên đăng nhập", o.ten_dang_nhap), h("label", {}, "Vai trò", o.vai_tro), h("label", {}, "Bộ phận", o.bo_phan_id),
    h("label", {}, u.id ? "Đặt lại mật khẩu" : "Mật khẩu", o.mat_khau), u.id ? h("label", { style: "flex-direction:row" }, h("span", {}, "Đang dùng (bỏ tích = khoá, nghỉ việc)"), dung) : null),
    [{ ten: "Lưu", lam: async () => {
      const d = { ho_ten: o.ho_ten.value, vai_tro: o.vai_tro.value, bo_phan_id: o.bo_phan_id.value ? +o.bo_phan_id.value : null };
      if (o.mat_khau.value) d.mat_khau = o.mat_khau.value;
      if (u.id) d.dang_dung = dung.checked; else d.ten_dang_nhap = o.ten_dang_nhap.value;
      await thu(() => u.id ? api("PUT", "/api/nguoi-dung/" + u.id, d) : api("POST", "/api/nguoi-dung", d));
      thongBao("Đã lưu"); await napCauHinh(); chay();
    } }]);
}

async function caiDatThungRac() {
  const ds = await thu(() => api("GET", "/api/thung-rac"));
  return ds.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, ["Mã", "Tên", "SĐT", "Xoá lúc", ""].map((t) => h("th", {}, t)))),
    h("tbody", {}, ds.map((k) => h("tr", {}, h("td", {}, k.ma_kh), h("td", {}, k.ten), h("td", {}, k.sdt || ""), h("td", {}, ngayGio(k.xoa_luc)),
      h("td", {}, h("button", { class: "nut", onclick: async () => { await thu(() => api("POST", `/api/khach/${k.id}/khoi-phuc`)); thongBao("Đã khôi phục"); chay(); } }, "Khôi phục")))))))
    : h("div", { class: "trong" }, "Thùng rác trống.");
}

function trangSapCo(ma) {
  const ten = { marketing: ["Marketing", "Chiến dịch + cơ hội (cột kéo thả, chia khách) — đợt 3"], viec: ["Công việc", "Giao việc, nhắc việc quá hạn — đợt 2"], ban: ["Bán hàng", "Sản phẩm, báo giá, đơn hàng — đợt 4"], bao_cao: ["Báo cáo", "Khách mới theo nguồn, phễu, xếp hạng sale — sau đợt 4"] }[ma] || ["", ""];
  khung(ma, ten[0], [], h("div", { class: "the trong" }, h("h2", {}, "Sắp có"), h("p", {}, ten[1])));
}

// ---------------------------------------------------------------- điều hướng
function dieuHuong(dc) { if (location.hash !== dc) location.hash = dc; else chay(); }
async function napToi() { S.toi = await api("GET", "/api/toi"); if (S.toi.cong_ty_id) await napCauHinh(); }
async function napCauHinh() { S.ch = await api("GET", "/api/cau-hinh"); }

let dangChay = 0;
async function chay() {
  const luot = ++dangChay;
  const p = (location.hash.replace(/^#\/?/, "") || "khach").split("/");
  try {
    if (p[0] === "dang-nhap") return trangDangNhap();
    if (!S.toi) { try { await napToi(); } catch (_) { return; } }
    if (luot !== dangChay) return;
    if (!S.toi.cong_ty_id) { document.getElementById("app").replaceChildren(h("div", { class: "trong" }, "Tài khoản chưa được thêm vào công ty nào. Nhờ Quản trị thêm.")); return; }
    if (p[0] === "khach" && p[1]) return await trangCtKhach(+p[1], p[2]);
    if (p[0] === "hop-cho") return await trangDsKhach(true);
    if (p[0] === "cai-dat") return await trangCaiDat(p[1]);
    if (p[0] === "sap-co") return trangSapCo(p[1]);
    return await trangDsKhach(false);
  } catch (e) { if (e && e.ma !== 401) console.error(e); }
}
window.addEventListener("hashchange", () => { if (!location.hash.startsWith("#/khach/") && !location.hash.startsWith("#/khach?")) S.chon.clear(); chay(); });
chay();
