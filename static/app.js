// CRM — giao diện JS thuần (không thư viện). Mọi chữ hiển thị đi qua textContent (chống chèn mã độc).
"use strict";

// 09/12/2026 (Duy: "làm cái nút chọn sáng/ tối"): giao diện Tự động (theo máy) / Sáng / Tối — nhớ trên từng máy (localStorage).
const GIAO_DIEN = [["tu_dong", "🖥️", "Tự động (theo máy)"], ["sang", "☀️", "Sáng"], ["toi", "🌙", "Tối"]];
const giaoDienDang = () => { try { return localStorage.getItem("crm_giao_dien") || "tu_dong"; } catch (_) { return "tu_dong"; } };
function apGiaoDien(ma) {
  const r = document.documentElement;
  if (ma === "sang") r.dataset.theme = "light"; else if (ma === "toi") r.dataset.theme = "dark"; else delete r.dataset.theme;
}
apGiaoDien(giaoDienDang());
function nutGiaoDien() {
  const nut = document.createElement("button");
  nut.type = "button"; nut.className = "nut nut-giao-dien";
  const ve = () => {
    const g = GIAO_DIEN.find((x) => x[0] === giaoDienDang()) || GIAO_DIEN[0];
    nut.textContent = g[1]; nut.title = `Giao diện: ${g[2]} — bấm để đổi`; nut.setAttribute("aria-label", nut.title);
  };
  nut.onclick = () => {
    const i = GIAO_DIEN.findIndex((x) => x[0] === giaoDienDang());
    const moi = GIAO_DIEN[(i + 1) % GIAO_DIEN.length];
    try { localStorage.setItem("crm_giao_dien", moi[0]); } catch (_) { /* trình duyệt chặn lưu: vẫn đổi cho lần này */ }
    apGiaoDien(moi[0]); ve(); thongBao("Giao diện: " + moi[2]);
  };
  ve();
  return nut;
}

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
    // 06/12/2026 Lượt 1F: body là FormData (gửi tệp) -> trình duyệt tự đặt Content-Type.
    headers: Object.assign({ "X-CRM": "1" }, body !== undefined && !(body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
    body: body !== undefined ? (body instanceof FormData ? body : JSON.stringify(body)) : undefined,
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
const TEN_KENH = { facebook: "Facebook", zalo_oa: "Zalo OA", zalo_ca_nhan: "Zalo cá nhân", tiktok: "TikTok", youtube: "YouTube", shopee: "Shopee", website: "Website", chatwoot: "Chatwoot", khac: "Khác" };
// 05/12/2026 Lượt 0: quyền theo ô tích của nhóm quyền (máy chủ kiểm lại mọi lệnh; ở đây chỉ ẩn nút cho gọn).
const co = (dong, cot) => !!S.toi && (S.toi.admin || ((S.toi.quyen || {})[dong] || []).includes(cot || "truy_cap"));
const xemNhieuKhach = () => co("khach_hang", "xem_tat_ca") || co("khach_phong_ban");
const chuyenKhachDuoc = () => co("chuyen_phu_trach");
const dangDung = (ds) => (ds || []).filter((x) => !x.an && x.dang_dung !== false);

function chon(ds, giaTri, rong, ten) {
  return h("select", {}, rong !== undefined ? h("option", { value: "" }, rong) : null,
    ds.map((x) => h("option", { value: x.id, selected: String(x.id) === String(giaTri ?? "") }, ten ? ten(x) : x.ten || x.ho_ten)));
}

function hop(tieuDe, than, nut, tenDong) {  // tenDong: chữ nút đóng (mặc định "Huỷ"; hộp chỉ để xem dùng "Đóng")
  return new Promise((xong) => {
    const dong = (v) => { lop.remove(); document.removeEventListener("keydown", phim); xong(v); };
    const phim = (e) => { if (e.key === "Escape") dong(null); };
    const lop = h("div", { class: "lop-phu", onclick: (e) => { if (e.target === lop) dong(null); } },
      h("div", { class: "hop", role: "dialog", "aria-modal": "true" }, h("h2", {}, tieuDe), h("div", { class: "than-hop" }, than),
        h("div", { class: "chan-hop" }, h("button", { class: "nut", onclick: () => dong(null) }, tenDong || "Huỷ"),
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
  trang_chu: "M3 11l9-7 9 7M5 10v10h5v-6h4v6h5V10",  // 08/12/2026 Lượt 5E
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
  ["trang_chu", "Trang chủ", "#/trang-chu"],  // 08/12/2026 Lượt 5E: mục menu (trang mở đầu sau đăng nhập vẫn là Danh sách khách)
  ["khach", "Khách hàng", "#/khach"], ["marketing", "Marketing", "#/sap-co/marketing"], ["viec", "Công việc", "#/cong-viec"],
  ["ban", "Bán hàng", "#/sap-co/ban"], ["bao_cao", "Báo cáo", "#/sap-co/bao_cao"],
];
function khung(menuDang, tieuDe, tabs, noiDung) {
  lanVe++;
  const app = document.getElementById("app");
  const cts = S.toi.cong_ty || [];
  app.replaceChildren(h("div", { class: "khung" },
    h("nav", { class: "menu", "aria-label": "Menu chính" },
      MENU.filter(([ma]) => ma !== "viec" || co("cong_viec")).map(([ma, ten, link]) => [ma, ten, ma === "marketing" && co("chien_dich") ? "#/chien-dich" : ma === "marketing" && co("co_hoi") ? "#/co-hoi" : ma === "ban" ? linkBan() : ma === "bao_cao" ? linkBaoCao() : link]).map(([ma, ten, link]) => h("a", { href: link, class: (ma === menuDang ? "dang " : "") + (link.includes("sap-co") ? "sap-co" : "") }, bieuTuong(ma), ten)),
      h("div", { class: "gian" }),
      tabCaiDatDuoc().length ? h("a", { href: "#/cai-dat", class: menuDang === "cai_dat" ? "dang" : "" }, bieuTuong("cai_dat"), "Cài đặt") : null),
    h("div", { class: "than" },
      h("header", { class: "dau" }, h("h1", {}, tieuDe),
        h("nav", { class: "tab-dau" }, (tabs || []).map(([ten, link, dang]) => h("a", { href: link, class: dang ? "dang" : "" }, ten))),
        h("div", { class: "phai-dau" },
          cts.length > 1 ? (() => { const s = chon(cts, S.toi.cong_ty_id); s.title = "Chọn công ty"; s.onchange = () => doiCongTy(+s.value); return s; })()
            : h("b", {}, (cts[0] || {}).ten || ""),
          nutGiaoDien(),  // 09/12/2026: Sáng / Tối
          nutChuong(),  // 08/12/2026 Lượt 5F: chuông thông báo
          h("button", { class: "nut", onclick: menuNguoi, title: "Tài khoản" }, S.toi.ho_ten))),
      h("main", { class: "noi-dung" }, noiDung))));
}
async function doiCongTy(id) {
  await thu(() => api("POST", "/api/chon-cong-ty", { cong_ty_id: id }));
  S.chon.clear(); S.loc.trang = 1; S.loc.giai_doan_id = ""; S.loc.nguon_id = ""; S.loc.nhom_id = ""; S.loc.phu_trach_id = "";
  Object.assign(S.loc, JSON.parse(JSON.stringify(LOC_RONG))); S.cotKhach = undefined; S.boLoc = null;  // Lượt 1B: cột / bộ lọc theo từng công ty
  await napToi(); dieuHuong("#/khach"); chay();
}
async function menuNguoi() {
  const cu = h("input", { type: "password", autocomplete: "current-password" }), moi = h("input", { type: "password", autocomplete: "new-password" });
  await hop(`${S.toi.ho_ten} (${S.toi.ten_dang_nhap}) — ${S.toi.nhom_quyen || ""}`,
    [h("p", { class: "nho", style: "margin:0" }, `Phiên bản ${S.toi.version}`),
      h("label", { class: "o-form" }, "Mật khẩu cũ", cu), h("label", { class: "o-form" }, "Mật khẩu mới (ít nhất 8 ký tự)", moi)],
    [{ ten: "Đổi mật khẩu", lam: async () => { await thu(() => api("POST", "/api/doi-mat-khau", { mat_khau_cu: cu.value, mat_khau_moi: moi.value })); thongBao("Đã đổi mật khẩu"); } },
      { ten: "Đăng xuất", lop: "do", lam: async () => { await api("POST", "/api/dang-xuat"); S.toi = null; dieuHuong("#/dang-nhap"); } }]);
}

// ---------------------------------------------------------------- đăng nhập
function trangDangNhap() {
  // 05/12/2026: đang hiện khung đăng nhập thì không vẽ lại (vẽ lại làm mất chữ người dùng đang gõ — bắt được khi thử Edge).
  if (document.querySelector("#app .dang-nhap:not(.dang-ky)")) return;  // 10/12/2026: trang đăng ký cũng mang lớp dang-nhap -> từ đó bấm "Về trang đăng nhập" không hiện gì
  const ten = h("input", { autocomplete: "username", required: true }), mk = h("input", { type: "password", autocomplete: "current-password", required: true });
  const loi = h("div", { class: "loi-o" }), lienDangKy = h("div", { style: "text-align:center" });
  document.getElementById("app").replaceChildren(h("div", { class: "dang-nhap" }, h("div", { class: "giao-dien-dn" }, nutGiaoDien()),
    h("form", { class: "the", onsubmit: async (e) => {
      e.preventDefault(); loi.textContent = "";
      try { await api("POST", "/api/dang-nhap", { ten_dang_nhap: ten.value, mat_khau: mk.value }); await napToi(); dieuHuong("#/khach"); chay(); }
      catch (er) { loi.textContent = er.message; }
    } }, h("h1", {}, "Đăng nhập CRM"), h("label", { class: "o-form" }, "Tên đăng nhập", ten), h("label", { class: "o-form" }, "Mật khẩu", mk), loi,
      h("button", { class: "nut chinh", type: "submit" }, "Đăng nhập"), lienDangKy)));
  ten.focus();
  // 10/12/2026: link "Đăng ký" chỉ hiện khi máy chủ bật tính năng đăng ký
  api("GET", "/api/dang-ky/cong-ty").then((r) => { if (r.bat) lienDangKy.replaceChildren(h("span", { class: "nho" }, "Chưa có tài khoản? "), h("a", { href: "#/dang-ky" }, "Đăng ký")); }).catch(() => {});
}

// ---------------------------------------------------------------- đăng ký tài khoản (10/12/2026, chờ Quản trị duyệt)
async function trangDangKy() {
  if (document.querySelector("#app .dang-ky")) return;
  let ds;
  try { ds = await api("GET", "/api/dang-ky/cong-ty"); } catch (_) { ds = { bat: false, cong_ty: [] }; }
  const khung = (nd) => document.getElementById("app").replaceChildren(h("div", { class: "dang-nhap dang-ky" }, h("div", { class: "giao-dien-dn" }, nutGiaoDien()), nd));
  if (!ds.bat) return khung(h("div", { class: "the", style: "padding:24px;max-width:360px" }, h("h1", {}, "Đăng ký"), h("p", {}, "Hiện chưa mở đăng ký. Nhờ Quản trị tạo tài khoản cho bạn."), h("a", { href: "#/dang-nhap" }, "← Về trang đăng nhập")));
  const o = {
    cong_ty_id: h("select", { required: true }, h("option", { value: "" }, "— Chọn công ty —"), ds.cong_ty.map((c) => h("option", { value: c.id }, c.ten))),
    ten_dang_nhap: h("input", { autocomplete: "username", required: true, placeholder: "chữ thường không dấu, vd: nguyenvana" }),
    ho_dem: h("input", { required: true, placeholder: "vd: Nguyễn Văn" }), ten: h("input", { required: true, placeholder: "vd: A" }),
    gioi_tinh: h("select", {}, h("option", { value: "" }, "— Chọn —"), Object.entries(GIOI_TINH).map(([v, t]) => h("option", { value: v }, t))),
    email: h("input", { type: "email", autocomplete: "email" }), di_dong: h("input", { inputmode: "tel", autocomplete: "tel" }),
    mat_khau: h("input", { type: "password", autocomplete: "new-password", required: true, placeholder: "Ít nhất 8 ký tự" }),
    nhap_lai_mat_khau: h("input", { type: "password", autocomplete: "new-password", required: true }),
    ghi_chu: h("input", { maxlength: 300, placeholder: "vd: Em làm phòng kinh doanh, báo anh Nam" }),
  };
  const loi = h("div", { class: "loi-o" });
  const nhan = (t, e, bb) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e);
  khung(h("form", { class: "the", style: "width:min(420px,100%)", onsubmit: async (e) => {
    e.preventDefault(); loi.textContent = "";
    if (o.mat_khau.value !== o.nhap_lai_mat_khau.value) { loi.textContent = "Nhập lại mật khẩu không khớp."; return; }
    const d = {}; for (const [f, el] of Object.entries(o)) d[f] = f === "cong_ty_id" ? (el.value ? +el.value : null) : el.value;
    try {
      const r = await api("POST", "/api/dang-ky", d);
      khung(h("div", { class: "the", style: "padding:24px;max-width:420px;display:grid;gap:12px" }, h("h1", {}, "Đã gửi yêu cầu"), h("p", { style: "margin:0" }, r.thong_diep),
        h("a", { href: "#/dang-nhap" }, "← Về trang đăng nhập")));
    } catch (er) { loi.textContent = er.message; }
  } }, h("h1", {}, "Đăng ký tài khoản"),
    h("p", { class: "nho", style: "margin:0" }, "Sau khi gửi, Quản trị công ty bạn chọn sẽ duyệt. Chưa duyệt thì chưa đăng nhập được."),
    nhan("Công ty", o.cong_ty_id, true), nhan("Tên đăng nhập", o.ten_dang_nhap, true), nhan("Họ đệm", o.ho_dem, true), nhan("Tên", o.ten, true), nhan("Giới tính", o.gioi_tinh),
    nhan("Email", o.email), nhan("Di động", o.di_dong), nhan("Mật khẩu", o.mat_khau, true), nhan("Nhập lại mật khẩu", o.nhap_lai_mat_khau, true),
    nhan("Ghi chú cho Quản trị (không bắt buộc)", o.ghi_chu), loi, h("button", { class: "nut chinh", type: "submit" }, "Gửi đăng ký"),
    h("a", { href: "#/dang-nhap", style: "text-align:center" }, "← Về trang đăng nhập")));
  o.cong_ty_id.focus();
}

// ---------------------------------------------------------------- danh sách khách
const tabKhach = (dang) => [["Danh sách khách hàng", "#/khach", dang === "ds"], ["Hành trình khách hàng", "#/hanh-trinh", dang === "ht"], ["Hộp chờ (chưa có SĐT)", "#/hop-cho", dang === "cho"]];

// 05/12/2026 Lượt 1B: danh sách như phần mềm cũ — lọc thời gian, nút Mới cập nhật / Đừng quên / Sinh nhật, bộ lọc nâng cao
// (mọi trường, cả người liên hệ + trường riêng), bộ lọc đã lưu (riêng / chia sẻ), cột + thứ tự nhớ theo từng người,
// bấm tiêu đề cột để sắp xếp, 20–1000 dòng, nhấp đúp ô để sửa nhanh (Enter lưu, Esc huỷ; máy chủ ghi nhật ký).
const THOI_GIAN = [["", "Mọi lúc"], ["hom_nay", "Hôm nay"], ["hom_qua", "Hôm qua"], ["tuan_nay", "Tuần này"], ["tuan_truoc", "Tuần trước"],
  ["thang_nay", "Tháng này"], ["thang_truoc", "Tháng trước"], ["quy_nay", "Quý này"], ["quy_truoc", "Quý trước"], ["nam_nay", "Năm nay"],
  ["nam_truoc", "Năm trước"], ["khoang", "Khoảng ngày…"]];
const TRUONG_TG = [["tao_luc", "Ngày tạo"], ["sua_luc", "Ngày cập nhật"], ["lien_he_cuoi", "Liên hệ cuối"]];
const NHANH = [["moi_cap_nhat", "Mới cập nhật", "Khách được sửa trong 7 ngày qua"],
  ["dung_quen", "Đừng quên", "Quá \"số ngày đừng quên\" của mối quan hệ mà chưa liên hệ lại"],
  ["sinh_nhat", "Sinh nhật", "Sinh nhật / ngày thành lập của khách hoặc người liên hệ trong 7 ngày tới"]];
const NHANH_THU_HOI = ["sap_thu_hoi", "Sắp thu hồi", "Quá số ngày nhắc của luật thu hồi mà chưa chăm sóc — chăm sóc ngay để không bị thu hồi"];  // Lượt 1G
const LOC_RONG = { tg: "", tg_truong: "tao_luc", tu: "", den: "", nhanh: "", dk: [], cach: "va", bo_loc_id: "" };
Object.assign(S.loc, JSON.parse(JSON.stringify(LOC_RONG)));
const tenMoHinhDs = (id) => (timTheoId(S.ch.mo_hinh, id) || {}).ten || "";

// Cột danh sách. sx = mã sắp xếp phía máy chủ; sua = cách sửa nhanh ("chu" / "so" / "chon:<danh mục>" / "tr:<kiểu>").
function cotKhach() {
  const c = [
    { ma: "ma_kh", ten: "Mã", sx: "ma_kh", gt: (k) => h("span", { class: "nho" }, k.ma_kh) },
    { ma: "ten", ten: tenTr("ten", "Tên khách hàng"), sx: "ten", sua: "chu", gt: (k) => h("b", {}, k.ten) },
    { ma: "sdt", ten: tenTr("sdt", "SĐT"), sx: "sdt", gt: (k) => k.sdt || "" },
    { ma: "sdt_phu", ten: tenTr("sdt_phu", "Số ĐT khác"), sua: "chu", gt: (k) => k.sdt_phu || "" },
    { ma: "email", ten: tenTr("email", "Email"), sx: "email", sua: "chu", gt: (k) => k.email || "" },
    { ma: "dia_chi", ten: tenTr("dia_chi", "Địa chỉ"), sua: "chu", gt: (k) => k.dia_chi || "" },
    { ma: "tinh", ten: tenTr("tinh", "Tỉnh/TP"), sx: "tinh", sua: "chu", gt: (k) => k.tinh || "" },
    { ma: "quan_huyen", ten: tenTr("quan_huyen", "Quận/Huyện"), sua: "chu", gt: (k) => k.quan_huyen || "" },
    { ma: "phuong_xa", ten: tenTr("phuong_xa", "Phường/Xã"), sua: "chu", gt: (k) => k.phuong_xa || "" },
    { ma: "quoc_gia", ten: tenTr("quoc_gia", "Quốc gia"), sua: "chu", gt: (k) => k.quoc_gia || "" },
    { ma: "ma_so_thue", ten: tenTr("ma_so_thue", "Mã số thuế"), sx: "ma_so_thue", sua: "chu", gt: (k) => k.ma_so_thue || "" },
    { ma: "gioi_tinh", ten: tenTr("gioi_tinh", "Giới tính"), sua: "gt", gt: (k) => k.gioi_tinh ? GT[k.gioi_tinh] : "" },
    { ma: "ngay_sinh", ten: tenTr("ngay_sinh", "Sinh nhật"), sx: "ngay_sinh", sua: "ngay", gt: (k) => k.ngay_sinh ? k.ngay_sinh.split("-").reverse().join("/") : "" },
    { ma: "giai_doan_id", ten: "Mối quan hệ", sx: "giai_doan_id", gt: (k) => h("span", { class: "nhan-gd", style: `background:${mauGd(k.giai_doan_id)}` }, tenGd(k.giai_doan_id)) },
    { ma: "phu_trach_id", ten: "Người phụ trách", sx: "phu_trach_id", gt: (k) => k.phu_trach_id ? tenNguoi(k.phu_trach_id) : h("span", { class: "nho" }, "Chưa có") },
    { ma: "nguon_id", ten: "Nguồn đầu tiên", gt: (k) => k.nguon_id ? tenNguon(k.nguon_id) : "" },
    { ma: "nhom_id", ten: "Nhóm khách hàng", sx: "nhom_id", sua: "chon:nhom", gt: (k) => k.nhom_id ? tenNhom(k.nhom_id) : "" },
    { ma: "mo_hinh_id", ten: "Mô hình hoạt động", sua: "chon:mo_hinh", gt: (k) => tenMoHinhDs(k.mo_hinh_id) },
    { ma: "lien_he_cuoi", ten: "Liên hệ cuối", sx: "lien_he_cuoi", gt: (k) => ngayGio(k.lien_he_cuoi) },
    { ma: "so_tuong_tac", ten: "Tương tác", sx: "so_tuong_tac", gt: (k) => String(k.so_tuong_tac || 0) },
    { ma: "tao_luc", ten: "Ngày tạo", sx: "tao_luc", gt: (k) => ngay(k.tao_luc) },
    { ma: "sua_luc", ten: "Ngày cập nhật", sx: "sua_luc", gt: (k) => ngayGio(k.sua_luc) },
    { ma: "tao_boi_id", ten: "Người tạo", gt: (k) => k.tao_boi_id ? tenNguoi(k.tao_boi_id) : "" },
  ].filter((x) => !anTr(x.ma));
  for (const t of dangDung(S.ch.truong_rieng)) {
    if (t.kieu === "nhan") continue;
    c.push({ ma: "tr:" + t.ma, ten: t.ten, rong: (t.do_rong || 1) * 100, sua: ["chu", "so", "chu_dai", "lien_ket", "chon_1", "ngay"].includes(t.kieu) ? "tr:" + t.kieu : null, t,
      gt: (k) => { const v = (k.truong_rieng || {})[t.ma]; return v === undefined || v === null || v === "" ? "" : t.kieu === "hop_tich" ? (v ? "✓" : "") : Array.isArray(v) ? v.join(", ") : String(v); } });
  }
  return c;
}
const COT_MAC_DINH = ["ma_kh", "ten", "sdt", "giai_doan_id", "phu_trach_id", "nguon_id", "lien_he_cuoi", "tao_luc"];
function cotDangDung() {
  const tat = cotKhach(), theoMa = Object.fromEntries(tat.map((c) => [c.ma, c]));
  const ds = (S.cotKhach || COT_MAC_DINH).map((m) => theoMa[m]).filter(Boolean);
  return ds.length ? ds : COT_MAC_DINH.map((m) => theoMa[m]).filter(Boolean);
}

// Trường cho bộ lọc nâng cao (khớp app/loc_khach.py TRUONG_LOC). nhom quyết định phép so sánh + ô nhập giá trị.
function truongLoc() {
  const dm = (ds) => () => dangDung(ds).map((x) => [x.id, x.ten || x.ho_ten]);
  const kh = [["ten", "chu", tenTr("ten", "Tên khách hàng")], ["ma_kh", "chu", "Mã khách"], ["sdt", "chu", tenTr("sdt", "SĐT")],
    ["sdt_phu", "chu", tenTr("sdt_phu", "Số ĐT khác")], ["email", "chu", tenTr("email", "Email")], ["dia_chi", "chu", tenTr("dia_chi", "Địa chỉ")],
    ["tinh", "chu", tenTr("tinh", "Tỉnh/TP")], ["quan_huyen", "chu", tenTr("quan_huyen", "Quận/Huyện")], ["phuong_xa", "chu", tenTr("phuong_xa", "Phường/Xã")],
    ["quoc_gia", "chu", tenTr("quoc_gia", "Quốc gia")], ["ma_so_thue", "chu", tenTr("ma_so_thue", "Mã số thuế")], ["ghi_chu", "chu", "Ghi chú"],
    ["gioi_tinh", "ma", tenTr("gioi_tinh", "Giới tính"), () => Object.entries(GIOI_TINH)], ["ngay_sinh", "ngay", tenTr("ngay_sinh", "Sinh nhật / Ngày thành lập")],
    ["giai_doan_id", "id", "Mối quan hệ", dm(S.ch.giai_doan)], ["phu_trach_id", "id", "Người phụ trách", dm(S.ch.nguoi_dung)],
    ["nhom_id", "id", "Nhóm khách hàng", dm(S.ch.nhom)], ["mo_hinh_id", "id", "Mô hình hoạt động", dm(S.ch.mo_hinh)],
    ["nguon", "nguon", "Nguồn (bất kỳ)", dm(S.ch.nguon)], ["nguon_dau", "id", "Nguồn đầu tiên", dm(S.ch.nguon)],
    ["tao_boi_id", "id", "Người tạo", dm(S.ch.nguoi_dung)], ["so_tuong_tac", "so", "Số tương tác"],
    ["tao_luc", "thoi_gian", "Ngày tạo"], ["sua_luc", "thoi_gian", "Ngày cập nhật"], ["lien_he_cuoi", "thoi_gian", "Liên hệ cuối"]];
  const lh = [["lh_ten", "lh", "Tên người liên hệ"], ["lh_sdt", "lh", "SĐT người liên hệ"], ["lh_email", "lh", "Email người liên hệ"], ["lh_chuc_vu", "lh", "Chức vụ người liên hệ"]];
  const nhomTr = { chu: "chu", chu_dai: "chu", lien_ket: "chu", chon_1: "ma", chon_nhieu: "chon_nhieu", so: "so", ngay: "ngay", ngay_gio: "ngay", hop_tich: "hop_tich" };
  const tr = dangDung(S.ch.truong_rieng).filter((t) => nhomTr[t.kieu]).map((t) => ["tr:" + t.ma, nhomTr[t.kieu], t.ten, () => (t.lua_chon || []).map((x) => [x, x])]);
  const goi = (ds, nhom) => ds.map(([ma, loai, ten, lc]) => ({ ma, loai, ten, lc, nhom }));
  return [...goi(kh, "Khách hàng"), ...goi(lh, "Người liên hệ"), ...goi(tr, "Trường riêng")];
}
const PHEP = {
  chua: "chứa", khong_chua: "không chứa", bang: "bằng", khac: "khác", bat_dau: "bắt đầu bằng", trong: "để trống", khong_trong: "không trống",
  thuoc: "là một trong", khong_thuoc: "không phải", lon_hon: "≥", nho_hon: "≤", tu: "từ ngày", den: "đến ngày", khoang_tg: "trong khoảng",
  co: "có tích", khong: "không tích", co_mot: "có một trong",
};
const PHEP_THEO = {
  chu: ["chua", "khong_chua", "bang", "khac", "bat_dau", "trong", "khong_trong"], lh: ["chua", "khong_chua", "bang", "bat_dau", "trong", "khong_trong"],
  ma: ["thuoc", "khong_thuoc", "trong", "khong_trong"], id: ["thuoc", "khong_thuoc", "trong", "khong_trong"], nguon: ["thuoc", "khong_thuoc", "trong", "khong_trong"],
  so: ["bang", "khac", "lon_hon", "nho_hon", "trong", "khong_trong"], ngay: ["tu", "den", "trong", "khong_trong"],
  thoi_gian: ["khoang_tg", "tu", "den", "trong", "khong_trong"], hop_tich: ["co", "khong"], chon_nhieu: ["co_mot", "trong", "khong_trong"],
};
const KHONG_CAN_GT = new Set(["trong", "khong_trong", "co", "khong"]);

function moTaDk(d, tl) {
  const t = tl.find((x) => x.ma === d.truong);
  if (!t) return "(trường đã xoá)";
  let v = d.gia_tri;
  if (KHONG_CAN_GT.has(d.phep)) v = "";
  else if (Array.isArray(v) && t.lc) { const m = Object.fromEntries(t.lc().map(([a, b]) => [String(a), b])); v = v.map((x) => m[String(x)] || x).join(", "); }
  else if (v && typeof v === "object") v = (THOI_GIAN.find((x) => x[0] === v.ma) || [, ""])[1] + (v.ma === "khoang" ? ` ${v.tu || "…"} → ${v.den || "…"}` : "");
  return `${t.ten} ${PHEP[d.phep] || d.phep}${v ? " " + v : ""}`;
}

async function hopLocNangCao() {
  const L = S.loc, tl = truongLoc();
  const dsDk = JSON.parse(JSON.stringify(L.dk || []));
  let cach = L.cach || "va";
  const vung = h("div", { class: "ds-dk" });
  const oGiaTri = (t, phep, gt) => {
    if (KHONG_CAN_GT.has(phep)) return h("span");
    if (["thuoc", "khong_thuoc", "co_mot"].includes(phep)) {
      const chon_ = new Set((Array.isArray(gt) ? gt : []).map(String));
      return h("div", { class: "ds-tich o-gt", "data-loai": "nhieu" }, (t.lc ? t.lc() : []).map(([v, ten]) =>
        h("label", {}, h("input", { type: "checkbox", value: v, checked: chon_.has(String(v)) }), ten)));
    }
    if (phep === "khoang_tg") {
      const g = gt && typeof gt === "object" ? gt : { ma: "thang_nay" };
      const s = h("select", {}, THOI_GIAN.slice(1).map(([v, ten]) => h("option", { value: v, selected: g.ma === v }, ten)));
      const tu = h("input", { type: "date", value: g.tu || "" }), den = h("input", { type: "date", value: g.den || "" });
      const kh = h("span", { class: "khoang-ngay", style: g.ma === "khoang" ? "" : "display:none" }, tu, "→", den);
      s.onchange = () => { kh.style.display = s.value === "khoang" ? "" : "none"; };
      return h("div", { class: "o-gt", "data-loai": "tg" }, s, kh);
    }
    const kieu = t.loai === "so" ? "number" : ["tu", "den"].includes(phep) ? "date" : "text";
    return h("input", { class: "o-gt", type: kieu, value: typeof gt === "string" || typeof gt === "number" ? gt : "", placeholder: "Giá trị" });
  };
  const docGiaTri = (o) => {
    const loai = o.dataset.loai;
    if (loai === "nhieu") return [...o.querySelectorAll("input:checked")].map((x) => x.value);
    if (loai === "tg") { const [s, tu, den] = o.querySelectorAll("select, input"); return s.value === "khoang" ? { ma: "khoang", tu: tu.value, den: den.value } : { ma: s.value }; }
    return o.value === undefined ? null : o.value;
  };
  const dong = [];
  const veDong = (d) => {
    const sT = h("select", { "aria-label": "Trường" }, [...new Set(tl.map((t) => t.nhom))].map((nh) => h("optgroup", { label: nh },
      tl.filter((t) => t.nhom === nh).map((t) => h("option", { value: t.ma, selected: t.ma === d.truong }, t.ten)))));
    const sP = h("select", { "aria-label": "Phép so sánh" });
    const o = h("div", { class: "hang-dk" });
    let gt = h("span");
    const doiPhep = () => { const t = tl.find((x) => x.ma === sT.value); const moi = oGiaTri(t, sP.value, d.gia_tri); gt.replaceWith(moi); gt = moi; };
    const doiTruong = () => {
      const t = tl.find((x) => x.ma === sT.value);
      sP.replaceChildren(...PHEP_THEO[t.loai].map((p) => h("option", { value: p, selected: p === d.phep }, PHEP[p])));
      doiPhep();
    };
    sT.onchange = () => { d.gia_tri = null; doiTruong(); };
    sP.onchange = doiPhep;
    o.append(sT, sP, gt, h("button", { class: "nut nho-nut", title: "Bỏ điều kiện", onclick: () => { o.remove(); dong.splice(dong.indexOf(muc), 1); } }, "✕"));
    const muc = { o, doc: () => ({ truong: sT.value, phep: sP.value, ...(KHONG_CAN_GT.has(sP.value) ? {} : { gia_tri: docGiaTri(o.querySelector(".o-gt")) }) }) };
    dong.push(muc); vung.append(o); doiTruong();
  };
  (dsDk.length ? dsDk : [{ truong: "ten", phep: "chua" }]).forEach(veDong);
  const rCach = h("div", { class: "cach-dk" }, "Khớp:",
    [["va", "Tất cả điều kiện"], ["hoac", "Bất kỳ điều kiện nào"]].map(([v, ten]) => h("label", {},
      h("input", { type: "radio", name: "cach-dk", value: v, checked: cach === v, onchange: () => { cach = v; } }), ten)));
  const doc = () => dong.map((m) => m.doc()).filter((d) => KHONG_CAN_GT.has(d.phep) || (Array.isArray(d.gia_tri) ? d.gia_tri.length : d.gia_tri !== "" && d.gia_tri !== null));
  const apDung = async (dk) => {
    // Hỏi máy chủ trước (đếm thử) — điều kiện sai thì báo ngay trong hộp, không đóng hộp.
    const t = new URLSearchParams({ so_dong: 1, dk: JSON.stringify(dk), cach });
    await thu(() => api("GET", "/api/khach?" + t));
    L.dk = dk; L.cach = cach; L.trang = 1; L.bo_loc_id = "";
  };
  const r = await hop("Bộ lọc nâng cao", [vung,
    h("button", { class: "nut", onclick: () => veDong({ truong: "ten", phep: "chua" }) }, "+ Thêm điều kiện"), rCach],
  [{ ten: "Xoá hết điều kiện", lop: "", lam: () => { L.dk = []; L.trang = 1; L.bo_loc_id = ""; } },
    { ten: "Lưu thành bộ lọc…", lop: "", lam: async () => { const dk = doc(); await apDung(dk); await luuBoLoc(); } },
    { ten: "Áp dụng", lam: async () => { await apDung(doc()); } }]);
  if (r) chay();
}

const duLieuBoLoc = () => { const L = S.loc; return { tg: L.tg, tg_truong: L.tg_truong, tu: L.tu, den: L.den, nhanh: L.nhanh, dk: L.dk, cach: L.cach,
  nguon_id: L.nguon_id, nhom_id: L.nhom_id, phu_trach_id: L.phu_trach_id, giai_doan_id: L.giai_doan_id, q: L.q }; };
async function luuBoLoc() {
  const ten = h("input", { maxlength: 100, placeholder: "vd: Khách Hà Nội chưa mua" });
  const cs = h("input", { type: "checkbox" });
  const r = await hop("Lưu bộ lọc", [h("label", { class: "o-form" }, "Tên bộ lọc", ten),
    h("label", { class: "nho", style: "display:flex;gap:6px;align-items:center" }, cs, "Chia sẻ cho mọi người trong công ty"),
    h("p", { class: "nho", style: "margin:0" }, "Lưu cả: ô tìm, thời gian, nguồn, nhóm, người phụ trách, mối quan hệ, nút nhanh, điều kiện nâng cao.")],
  [{ ten: "Lưu", lam: async () => thu(() => api("POST", "/api/bo-loc", { ten: ten.value, du_lieu: duLieuBoLoc(), chia_se: cs.checked })) }]);
  if (r && r.id) { S.boLoc = null; S.loc.bo_loc_id = r.id; thongBao("Đã lưu bộ lọc"); }
}
function apBoLoc(b) {
  const L = S.loc;
  Object.assign(L, JSON.parse(JSON.stringify(LOC_RONG)), { q: "", nguon_id: "", nhom_id: "", phu_trach_id: "", giai_doan_id: "" });
  if (b) Object.assign(L, JSON.parse(JSON.stringify(b.du_lieu || {})), { bo_loc_id: b.id });
  L.dk = L.dk || []; L.trang = 1;
}

async function hopChonCot() {
  const tat = cotKhach(), dang = cotDangDung().map((c) => c.ma);
  const thu_tu = [...dang, ...tat.map((c) => c.ma).filter((m) => !dang.includes(m))];
  const theoMa = Object.fromEntries(tat.map((c) => [c.ma, c]));
  const ds = h("div", { class: "ds-cot" });
  const ve = () => ds.replaceChildren(...thu_tu.map((m, i) => h("div", { class: "hang-cot" },
    h("label", {}, h("input", { type: "checkbox", value: m, checked: dang.includes(m), onchange: (e) => { e.target.checked ? dang.push(m) : dang.splice(dang.indexOf(m), 1); } }), theoMa[m].ten),
    h("span", {}, h("button", { class: "nut nho-nut", title: "Lên", disabled: i === 0, onclick: () => { [thu_tu[i - 1], thu_tu[i]] = [thu_tu[i], thu_tu[i - 1]]; ve(); } }, "↑"),
      h("button", { class: "nut nho-nut", title: "Xuống", disabled: i === thu_tu.length - 1, onclick: () => { [thu_tu[i + 1], thu_tu[i]] = [thu_tu[i], thu_tu[i + 1]]; ve(); } }, "↓")))));
  ve();
  const r = await hop("Tuỳ chỉnh cột (chỉ áp dụng cho bạn)", ds, [
    { ten: "Về mặc định", lop: "", lam: async () => { await thu(() => api("PUT", "/api/cai-dat-rieng/cot_khach", { gia_tri: null })); S.cotKhach = null; } },
    { ten: "Lưu", lam: async () => {
      const chon_ = thu_tu.filter((m) => dang.includes(m));
      if (!chon_.length) { thongBao("Chọn ít nhất 1 cột", true); return false; }
      await thu(() => api("PUT", "/api/cai-dat-rieng/cot_khach", { gia_tri: chon_ })); S.cotKhach = chon_;
    } }]);
  if (r) chay();
}

// Nhấp đúp 1 ô -> sửa tại chỗ. Enter / rời ô = lưu, Esc = huỷ.
function suaNhanh(td, k, c, sau) {  // sau: gọi sau khi lưu xong (trang chi tiết vẽ lại để cập nhật % hồ sơ)
  if (td.querySelector("input, select")) return;
  const cu = c.ma.startsWith("tr:") ? ((k.truong_rieng || {})[c.t.ma] ?? "") : (k[c.ma] ?? "");
  let o;
  if (c.sua.startsWith("chon:")) {
    const dm = c.sua.slice(5) === "nhom" ? S.ch.nhom : S.ch.mo_hinh;
    o = chon(dangDung(dm), cu, "—");
  } else if (c.sua === "gt") {
    o = h("select", {}, Object.entries(GT).map(([v, t]) => h("option", { value: v, selected: v === cu }, t)));
  } else if (c.sua === "tr:chon_1") {
    o = h("select", {}, h("option", { value: "" }, "—"), (c.t.lua_chon || []).map((x) => h("option", { value: x, selected: x === cu }, x)));
  } else {
    o = h("input", { type: c.sua === "tr:so" ? "number" : c.sua === "tr:ngay" || c.sua === "ngay" ? "date" : "text", value: cu });
  }
  o.className = "o-sua-nhanh";
  const giu = [...td.childNodes];
  let xong = false;
  const huy = () => { if (xong) return; xong = true; td.replaceChildren(...giu); };
  const luu = async () => {
    if (xong) return;
    let v = o.value;
    if (String(v) === String(cu)) { huy(); return; }
    xong = true;
    if (c.ma.endsWith("_id")) v = v ? +v : null;
    const body = c.ma.startsWith("tr:") ? { truong_rieng: { [c.t.ma]: c.sua === "tr:so" && v !== "" ? +v : v } } : { [c.ma]: v };
    try {
      const moi = await api("PUT", `/api/khach/${k.id}`, body);
      Object.assign(k, moi);
      thongBao("Đã lưu");
      if (sau) { sau(); return; }
      td.replaceChildren(c.gt(k));
    } catch (e) { thongBao(e.message || "Có lỗi", true); td.replaceChildren(...giu); }
  };
  o.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); luu(); } else if (e.key === "Escape") { e.preventDefault(); huy(); } });
  o.addEventListener("blur", luu);
  o.addEventListener("click", (e) => e.stopPropagation());
  td.replaceChildren(o);
  o.focus();
  if (o.select) o.select();
}

async function trangDsKhach(hopCho) {
  const L = S.loc;
  if (S.cotKhach === undefined) {
    try { S.cotKhach = (await api("GET", "/api/cai-dat-rieng/cot_khach")).gia_tri; } catch (_) { S.cotKhach = null; }
  }
  if (!S.boLoc) { try { S.boLoc = await api("GET", "/api/bo-loc"); } catch (_) { S.boLoc = []; } }
  const tham = new URLSearchParams();
  for (const k of ["q", "giai_doan_id", "nguon_id", "nhom_id", "phu_trach_id", "trang", "so_dong", "sap_xep"]) if (L[k]) tham.set(k, L[k]);
  if (L.cua_toi) tham.set("cua_toi", "true");
  if (hopCho) { tham.set("hop_cho", "true"); tham.delete("giai_doan_id"); }
  else {
    if (L.tg) { tham.set("tg", L.tg); tham.set("tg_truong", L.tg_truong || "tao_luc"); if (L.tg === "khoang") { if (L.tu) tham.set("tu", L.tu); if (L.den) tham.set("den", L.den); } }
    if (L.nhanh) tham.set("nhanh", L.nhanh);
    if ((L.dk || []).length) { tham.set("dk", JSON.stringify(L.dk)); tham.set("cach", L.cach || "va"); }
  }
  let d;
  try { d = await api("GET", "/api/khach?" + tham); }
  catch (e) {
    if (e.ma === 401) throw e;
    // Bộ lọc đã lưu / điều kiện cũ không còn hợp lệ (vd trường riêng đã xoá) -> báo và bỏ bộ lọc nâng cao, không kẹt trang.
    thongBao((e.message || "Có lỗi") + " — đã bỏ bộ lọc nâng cao.", true);
    L.dk = []; L.nhanh = ""; L.tg = ""; L.bo_loc_id = ""; return chay();
  }
  const tong = Object.values(d.dem_giai_doan).reduce((a, b) => a + b, 0);

  const o_tim = h("input", { type: "search", placeholder: "Tìm tên, sđt khách hàng (cả mã khách, MST)…", value: L.q });
  let hen; o_tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = o_tim.value; L.trang = 1; chay(); }, 350); };
  const loc = (ten, ds, rong) => { const s = chon(ds, L[ten], rong); s.onchange = () => { L[ten] = s.value; L.trang = 1; chay(); }; return s; };
  const cuaToi = h("label", { class: "nho", style: "display:flex;gap:4px;align-items:center" },
    h("input", { type: "checkbox", checked: L.cua_toi, onchange: (e) => { L.cua_toi = e.target.checked; L.trang = 1; chay(); } }), "Của tôi");

  // Thời gian: [Ngày tạo ▾] [Tháng này ▾] (+ 2 ô ngày khi chọn Khoảng ngày)
  const sTgTruong = h("select", { title: "Lọc thời gian theo" }, TRUONG_TG.map(([v, t]) => h("option", { value: v, selected: (L.tg_truong || "tao_luc") === v }, t)));
  sTgTruong.onchange = () => { L.tg_truong = sTgTruong.value; L.trang = 1; if (L.tg) chay(); };
  const sTg = h("select", { title: "Khoảng thời gian" }, THOI_GIAN.map(([v, t]) => h("option", { value: v, selected: L.tg === v }, t)));
  sTg.onchange = () => { L.tg = sTg.value; L.trang = 1; chay(); };
  const oNgay = (ten) => { const o = h("input", { type: "date", value: L[ten], title: ten === "tu" ? "Từ ngày" : "Đến ngày" }); o.onchange = () => { L[ten] = o.value; L.trang = 1; chay(); }; return o; };
  const thoiGian = hopCho ? null : h("div", { class: "nhom-tg" }, sTgTruong, sTg, L.tg === "khoang" ? [oNgay("tu"), "→", oNgay("den")] : null);

  const soDk = (L.dk || []).length;
  const nutNangCao = hopCho ? null : h("button", { class: "nut" + (soDk ? " co-loc" : ""), onclick: hopLocNangCao, title: soDk ? L.dk.map((x) => moTaDk(x, truongLoc())).join("\n") : "Lọc theo mọi trường" },
    "Bộ lọc nâng cao", soDk ? h("b", { class: "dem-loc" }, soDk) : null);
  const sBoLoc = hopCho ? null : (() => {
    const s = h("select", { title: "Bộ lọc đã lưu" }, h("option", { value: "" }, "Bộ lọc đã lưu…"),
      S.boLoc.map((b) => h("option", { value: b.id, selected: String(L.bo_loc_id) === String(b.id) }, b.ten + (b.chia_se ? " (chia sẻ)" : ""))));
    s.onchange = () => { apBoLoc(S.boLoc.find((b) => String(b.id) === s.value)); chay(); };
    return s;
  })();
  const blDang = (S.boLoc || []).find((b) => String(b.id) === String(L.bo_loc_id));
  const nutXoaBl = blDang && (blDang.cua_toi || S.toi.admin) ? h("button", { class: "nut nho-nut", title: "Xoá bộ lọc đã lưu này", onclick: async () => {
    if (!(await xacNhan(`Xoá bộ lọc "${blDang.ten}"${blDang.chia_se ? " (đang chia sẻ cho mọi người)" : ""}?`))) return;
    await thu(() => api("DELETE", `/api/bo-loc/${blDang.id}`)); S.boLoc = null; L.bo_loc_id = ""; chay();
  } }, "Xoá bộ lọc") : null;
  const dangLoc = L.q || L.nguon_id || L.nhom_id || L.phu_trach_id || L.cua_toi || L.tg || L.nhanh || soDk || L.giai_doan_id;
  const nutBoLoc = dangLoc ? h("button", { class: "nut nho-nut", onclick: () => { apBoLoc(null); L.cua_toi = false; chay(); } }, "Bỏ lọc") : null;

  const chipGd = hopCho ? null : h("div", { class: "hang-chip" }, h("div", { class: "chip-gd" },
    // 10/12/2026 (Duy: giống phần mềm cũ cho nhân viên quen tay): chip mối quan hệ trước, Mới cập nhật / Đừng quên / Sinh nhật dồn phải.
    h("button", { class: L.giai_doan_id ? "" : "dang", onclick: () => { L.giai_doan_id = ""; L.trang = 1; chay(); } }, "Tất cả ", h("b", {}, tong.toLocaleString("vi-VN"))),
    S.ch.giai_doan.filter((g) => !g.an || d.dem_giai_doan[g.id]).map((g) => h("button", { class: String(L.giai_doan_id) === String(g.id) ? "dang" : "", title: g.dinh_nghia,
      onclick: () => { L.giai_doan_id = g.id; L.trang = 1; chay(); } }, h("span", { class: "cham", style: `background:${g.mau}` }), g.ten, " ", h("b", {}, (d.dem_giai_doan[g.id] || 0).toLocaleString("vi-VN")))),
    null), h("div", { class: "chip-gd nhanh-phai" },
    [...NHANH, ...(S.ch.thu_hoi_bat ? [NHANH_THU_HOI] : [])].map(([ma, ten, mo_ta]) => h("button", { class: "nhanh" + (L.nhanh === ma ? " dang" : ""), title: mo_ta,
      onclick: () => { L.nhanh = L.nhanh === ma ? "" : ma; L.trang = 1; chay(); } }, ten))));

  const cot = hopCho ? null : cotDangDung();
  const tatCa = h("input", { type: "checkbox", title: "Chọn cả trang", checked: d.khach.length && d.khach.every((k) => S.chon.has(k.id)),
    onchange: (e) => { d.khach.forEach((k) => e.target.checked ? S.chon.add(k.id) : S.chon.delete(k.id)); chay(); } });
  const sx = L.sap_xep || "moi";
  const sxMa = { moi: "-tao_luc", cu: "tao_luc", ten: "ten", lien_he: "-lien_he_cuoi" }[sx] || sx;
  const thCot = (c) => {
    if (!c.sx) return h("th", { style: c.rong ? `min-width:${c.rong}px` : null }, c.ten);
    const dang = sxMa.replace("-", "") === c.sx, giam = sxMa.startsWith("-");
    return h("th", { class: "sx" + (dang ? " dang" : ""), style: c.rong ? `min-width:${c.rong}px` : null, title: "Bấm để sắp xếp",
      onclick: () => { L.sap_xep = dang && !giam ? "-" + c.sx : c.sx; L.trang = 1; chay(); } }, c.ten, dang ? (giam ? " ↓" : " ↑") : "");
  };
  const suaDuoc = (k) => k.trang_thai === "chinh" && (co("khach_hang", "sua") || co("khach_phong_ban", "sua") || k.phu_trach_id === S.toi.id);
  const dongBang = (k) => {
    let henMo;
    const tr = h("tr", { onclick: (e) => { if (e.target.type === "checkbox" || e.target.closest(".o-sua-nhanh")) return; clearTimeout(henMo); henMo = setTimeout(() => dieuHuong("#/khach/" + k.id), 250); },
      ondblclick: () => clearTimeout(henMo) },
    h("td", { class: "vach" }, h("span", { style: `background:${hopCho ? "#94a3b8" : mauGd(k.giai_doan_id)}` })),
    h("td", {}, h("input", { type: "checkbox", checked: S.chon.has(k.id), onchange: (e) => { e.target.checked ? S.chon.add(k.id) : S.chon.delete(k.id); chay(); } })));
    if (hopCho) {
      tr.append(h("td", { class: "nho" }, k.ma_kh), h("td", {}, h("b", {}, k.ten)),
        h("td", {}, k.kenh.map((m) => `${TEN_KENH[m.kenh] || m.kenh}${m.ten_hien_thi ? ": " + m.ten_hien_thi : ""}`).join(", ")),
        h("td", {}, k.phu_trach_id ? tenNguoi(k.phu_trach_id) : h("span", { class: "nho" }, "Chưa có")), h("td", {}, ngayGio(k.lien_he_cuoi)), h("td", {}, ngay(k.tao_luc)));
    } else {
      for (const c of cot) {
        const td = h("td", { class: c.sua && suaDuoc(k) ? "sua-duoc" : null, title: c.sua && suaDuoc(k) ? "Nhấp đúp để sửa nhanh" : null }, c.gt(k));
        if (c.sua && suaDuoc(k)) td.addEventListener("dblclick", (e) => { e.stopPropagation(); clearTimeout(henMo); suaNhanh(td, k, c); });
        tr.append(td);
      }
    }
    return tr;
  };
  const bang = d.khach.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, h("th", {}), h("th", {}, tatCa),
      hopCho ? ["Mã", "Tên khách hàng", "Kênh", "Người phụ trách", "Liên hệ cuối", "Ngày tạo"].map((t) => h("th", {}, t)) : cot.map(thCot))),
    h("tbody", {}, d.khach.map(dongBang)))) : h("div", { class: "trong" }, hopCho ? "Hộp chờ trống." : "Chưa có khách nào khớp bộ lọc.");

  const soTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const chan = h("div", { class: "chan-bang" },
    h("span", { class: "nho" }, `Hiển thị ${d.tong ? (d.trang - 1) * d.so_dong + 1 : 0}–${Math.min(d.trang * d.so_dong, d.tong)} / ${d.tong.toLocaleString("vi-VN")} khách`,
      hopCho ? null : h("a", { href: "#", style: "margin-left:12px", onclick: (e) => { e.preventDefault(); hopLoGanDay(); } }, "↶ Thao tác hàng loạt gần đây")),
    h("div", { style: "display:flex;gap:6px;align-items:center" },
      h("button", { class: "nut", disabled: d.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹ Trước"), h("span", {}, `${d.trang} / ${soTrang}`),
      h("button", { class: "nut", disabled: d.trang >= soTrang, onclick: () => { L.trang++; chay(); } }, "Sau ›"),
      (() => { const s = h("select", { title: "Số dòng mỗi trang" }, [20, 50, 100, 200, 500, 1000].map((n) => h("option", { value: n, selected: L.so_dong === n }, `${n} dòng`))); s.onchange = () => { L.so_dong = +s.value; L.trang = 1; chay(); }; return s; })()));

  khung("khach", "Khách hàng", tabKhach(hopCho ? "cho" : "ds"), [
    // 10/12/2026: thứ tự như phần mềm cũ — Tìm → Bộ lọc → Bộ lọc đã lưu → Nhóm → Người phụ trách → Thời gian; Nguồn để sau.
    h("div", { class: "thanh-loc" }, o_tim, nutNangCao, sBoLoc, nutXoaBl, loc("nhom_id", dangDung(S.ch.nhom), "Mọi nhóm khách"),
      xemNhieuKhach() ? (() => { const s = loc("phu_trach_id", dangDung(S.ch.nguoi_dung), "Mọi người phụ trách");
        // Lượt 1G: khách luật thu hồi thu về "Chờ chia lại" (chưa có người phụ trách) — chỉ người xem được tất cả khách thấy.
        if (co("khach_hang", "xem_tat_ca")) s.insertBefore(h("option", { value: "0", selected: String(L.phu_trach_id) === "0" }, "— Chờ chia lại —"), s.options[1] || null);
        return s; })() : null, thoiGian, loc("nguon_id", dangDung(S.ch.nguon), "Mọi nguồn"), cuaToi, nutBoLoc,
      h("div", { style: "flex:1" }), hopCho ? null : h("button", { class: "nut", onclick: hopChonCot, title: "Chọn cột + thứ tự (nhớ riêng cho bạn)" }, "⚙ Tùy chỉnh"),
      !hopCho && co("import_khach") ? h("button", { class: "nut", onclick: () => dieuHuong("#/khach/nhap"), title: "Nhập khách từ tệp Excel" }, "Nhập Excel") : null,
      !hopCho && co("download_khach") ? h("button", { class: "nut", onclick: () => xuatExcel(tham, d.tong), title: "Tải danh sách đang lọc ra Excel (đúng cột đang hiện)" }, "Xuất Excel") : null,
      h("button", { class: "nut chinh", onclick: () => hopCho ? formKhach(null, true) : dieuHuong("#/khach/them") }, hopCho ? "+ Thêm vào Hộp chờ" : "+ Thêm khách hàng")),
    soDk ? h("div", { class: "dong-dk nho" }, (L.cach === "hoac" ? "Bất kỳ: " : "Tất cả: ") + L.dk.map((x) => moTaDk(x, truongLoc())).join(" · ")) : null,
    d.sap_thu_hoi && L.nhanh !== "sap_thu_hoi" ? h("div", { class: "bao-thu-hoi" }, "⚠ Bạn có ", h("b", {}, d.sap_thu_hoi.toLocaleString("vi-VN")),
      " khách sắp bị thu hồi vì lâu chưa chăm sóc. ", h("a", { href: "#", onclick: (e) => { e.preventDefault(); L.nhanh = "sap_thu_hoi"; L.cua_toi = true; L.trang = 1; chay(); } }, "Xem ngay")) : null,
    chipGd, h("div", { class: "the" }, bang, chan, S.chon.size ? thanhHangLoat() : null)]);
}

// 05/12/2026 Lượt 1D: thao tác hàng loạt — mỗi việc 1 hộp chọn, xác nhận "Đổi N khách?", xong có nút Hoàn tác (24 giờ).
function thanhHangLoat() {
  const n = S.chon.size;
  // Hộp chọn -> "Tiếp tục" -> xác nhận "… Đổi N khách?" -> đóng hộp -> làm -> hộp kết quả có nút Hoàn tác.
  const hopViec = async (tieuDe, than, lay) => {
    let v = null;
    const ok = await hop(tieuDe, than, [{ ten: "Tiếp tục", lam: async () => {
      v = lay(); if (!v) return false;
      if (!(await xacNhan(`${v[2]} Đổi ${n} khách đã chọn?`))) return false;
    } }]);
    if (!ok || !v) return;
    const r = await thu(() => api("POST", "/api/khach/hang-loat", { ids: [...S.chon], hanh_dong: v[0], gia_tri: v[1] }));
    S.chon.clear();
    await ketQuaHangLoat(r);
    chay();
  };

  const nutPhuTrach = () => {
    const s1 = chon(dangDung(S.ch.nguoi_dung), "", "— Chọn người phụ trách mới —");
    const giu = h("input", { type: "checkbox" }), chCh = h("input", { type: "checkbox" });
    hopViec("Đổi người phụ trách", [s1, h("label", { class: "dong-tich" }, giu, "Giữ người phụ trách cũ làm người liên quan (vẫn xem được khách)"),
      h("p", { class: "nho", style: "margin:0" }, "Không tích: người cũ không còn thấy khách (trừ khi là quản lý của người mới)."),
      co("co_hoi") ? h("label", { class: "dong-tich" }, chCh, "Chuyển toàn bộ cơ hội đang mở của người cũ sang người mới") : null,
      co("co_hoi") ? h("p", { class: "nho", style: "margin:0" }, "Cơ hội ở chiến dịch người mới không tham gia thì giữ nguyên. Hoàn tác chỉ trả lại người phụ trách khách, không trả lại cơ hội.") : null],
    () => { if (!s1.value) { thongBao("Chọn người phụ trách mới", true); return null; } return ["doi_phu_trach", { id: +s1.value, giu_nguoi_cu: giu.checked, chuyen_co_hoi: chCh.checked }, `Đổi người phụ trách thành ${tenNguoi(+s1.value)}${giu.checked ? " (giữ người cũ làm người liên quan)" : ""}${chCh.checked ? " + chuyển cơ hội đang mở" : ""}.`]; });
  };
  const nutGd = () => {
    const s2 = chon(dangDung(S.ch.giai_doan), "", "— Chọn mối quan hệ —");
    const lyDo = h("textarea", { rows: 2, placeholder: "Lý do (bắt buộc với mối quan hệ này)" }); lyDo.style.display = "none";
    s2.onchange = () => { const g = timTheoId(S.ch.giai_doan, +s2.value); lyDo.style.display = g && g.can_ly_do ? "" : "none"; };
    hopViec("Đổi mối quan hệ", [s2, lyDo], () => {
      const g = timTheoId(S.ch.giai_doan, +s2.value);
      if (!g) { thongBao("Chọn mối quan hệ", true); return null; }
      if (g.can_ly_do && !lyDo.value.trim()) { thongBao("Phải ghi lý do", true); return null; }
      return ["doi_giai_doan", { id: g.id, ly_do: g.can_ly_do ? lyDo.value.trim() : "" }, `Đổi mối quan hệ thành "${g.ten}".`];
    });
  };
  const nutNhom = () => {
    const s3 = chon(dangDung(S.ch.nhom), "", "— Bỏ nhóm (để trống) —");
    hopViec("Chỉ định nhóm khách hàng", [s3, h("p", { class: "nho", style: "margin:0" }, "Mỗi khách 1 nhóm: nhóm cũ được thay bằng nhóm này.")],
      () => ["doi_nhom", s3.value ? +s3.value : null, s3.value ? `Chỉ định nhóm "${tenNhom(+s3.value)}".` : "Bỏ nhóm khách hàng."]);
  };
  const dsTich = (ds, ten) => h("div", { class: "ds-tich" }, ds.map((x) => h("label", {}, h("input", { type: "checkbox", value: x.id }), ten(x))));
  const daTich = (o) => [...o.querySelectorAll("input:checked")].map((x) => +x.value);
  const radio = (ten, ds) => h("div", { class: "cach-dk" }, ds.map(([v, t], i) => h("label", {}, h("input", { type: "radio", name: ten, value: v, checked: i === 0 }), t)));
  const radioChon = (o) => o.querySelector("input:checked").value;
  const nutNguon = () => {
    const o = dsTich(dangDung(S.ch.nguon), (x) => x.ten), c = radio("cach_nguon", [["them", "Thêm vào nguồn đang có"], ["thay", "Thay nguồn cũ (vẫn giữ nguồn đầu tiên)"]]);
    hopViec("Chỉ định nguồn", [o, c], () => {
      const ids = daTich(o); if (!ids.length) { thongBao("Chọn ít nhất 1 nguồn", true); return null; }
      const cach = radioChon(c);
      return ["doi_nguon", { ids, cach }, `${cach === "thay" ? "Thay nguồn bằng" : "Thêm nguồn"}: ${ids.map(tenNguon).join(", ")}.`];
    });
  };
  const nutNguoiXem = () => {
    const o = dsTich(dangDung(S.ch.nguoi_dung), (x) => x.ho_ten);
    const c = radio("cach_xem", [["them", "Thêm những người này"], ["chi", "Chỉ những người này (bỏ người khác)"], ["bo", "Bỏ những người này"]]);
    hopViec("Đổi người liên quan (người xem)", [h("p", { class: "nho", style: "margin:0" }, "Người liên quan xem được và ghi trao đổi cho khách dù không phụ trách."), o, c], () => {
      const ids = daTich(o), cach = radioChon(c);
      if (!ids.length && cach !== "chi") { thongBao("Chọn ít nhất 1 người", true); return null; }
      const ten = { them: "Thêm người liên quan", chi: "Chỉ để người liên quan", bo: "Bỏ người liên quan" }[cach];
      return ["doi_nguoi_xem", { ids, cach }, `${ten}: ${ids.map(tenNguoi).join(", ") || "(không ai)"}.`];
    });
  };
  return h("div", { class: "thanh-hang-loat" }, h("b", {}, `Đã chọn ${n}`),
    chuyenKhachDuoc() ? h("button", { class: "nut", onclick: nutPhuTrach }, "Đổi người phụ trách") : null,
    h("button", { class: "nut", onclick: nutGd }, "Đổi mối quan hệ"),
    h("button", { class: "nut", onclick: nutNhom }, "Nhóm khách"),
    h("button", { class: "nut", onclick: nutNguon }, "Nguồn"),
    h("button", { class: "nut", onclick: nutNguoiXem }, "Người liên quan"),
    co("cong_viec", "them") ? h("button", { class: "nut", onclick: () => hopDiTuyen([...S.chon]) }, "Lịch đi tuyến") : null,
    co("co_hoi", "them") ? h("button", { class: "nut", onclick: () => hopCoHoiHangLoat([...S.chon]) }, "Thêm cơ hội") : null,
    h("button", { class: "nut", onclick: () => { S.chon.clear(); chay(); } }, "Bỏ chọn"));
}

const TEN_KHACH_ID = (id) => `#${id}`;
async function ketQuaHangLoat(r) {
  const than = [h("p", { style: "margin:0" }, `Đã đổi ${r.thanh_cong} khách` + (r.so_thay_doi !== r.thanh_cong ? ` (${r.so_thay_doi} khách thực sự thay đổi, còn lại vốn đã đúng)` : "") + ".")];
  if (r.co_hoi) than.push(h("p", { style: "margin:0" }, `Cơ hội đang mở: đã chuyển ${r.co_hoi.chuyen}` + (r.co_hoi.bo_qua ? `, giữ nguyên ${r.co_hoi.bo_qua} (người mới không tham gia chiến dịch đó / chiến dịch đã xoá)` : "") + "."));
  if (r.loi.length) than.push(h("div", { class: "nho canh-bao-do" }, `${r.loi.length} khách không đổi được: `, r.loi.slice(0, 5).map((x) => `${TEN_KHACH_ID(x.id)} ${x.loi}`).join("; "), r.loi.length > 5 ? " …" : ""));
  if (r.lo_id) than.push(h("p", { class: "nho", style: "margin:0" }, "Làm nhầm? Bấm Hoàn tác (được trong 24 giờ, xem lại ở \"Thao tác hàng loạt gần đây\" dưới bảng)."));
  await hop("Kết quả thao tác hàng loạt", than, r.lo_id ? [{ ten: "↶ Hoàn tác", lam: async () => { await hoanTacLo(r.lo_id); } }] : [], "Đóng");
}

async function hoanTacLo(id) {
  const r = await thu(() => api("POST", `/api/hang-loat/${id}/hoan-tac`));
  if (r.bo_qua.length) await hop("Đã hoàn tác", [h("p", { style: "margin:0" }, `Đã trả lại ${r.thanh_cong} khách.`),
    h("div", { class: "nho" }, `${r.bo_qua.length} khách giữ nguyên vì: `, r.bo_qua.slice(0, 10).map((x) => `${x.ma_kh} ${x.ly_do}`).join("; "))], [], "Đóng");
  else thongBao(`Đã hoàn tác ${r.thanh_cong} khách`);
}

async function hopLoGanDay() {
  const ds = await thu(() => api("GET", "/api/hang-loat"));
  const vung = h("div", { class: "bang-cuon" });
  const ve = (ds) => vung.replaceChildren(ds.length ? h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, h("th", {}, "Việc"), h("th", {}))),
    h("tbody", {}, ds.map((x) => h("tr", {}, h("td", { style: "white-space:normal" }, h("b", {}, x.ten), h("div", { class: "nho" }, `${ngayGio(x.tao_luc)} · ${x.nguoi} · ${x.so_khach} khách`)),
      h("td", {}, x.hoan_tac_luc ? h("span", { class: "nho" }, `Đã hoàn tác · ${x.hoan_tac_boi || ""}`)
        : x.hoan_tac_duoc ? h("button", { class: "nut nho-nut", onclick: async () => { if (!(await xacNhan(`Hoàn tác "${x.ten}" trên ${x.so_khach} khách?`))) return; await hoanTacLo(x.id); ve(await api("GET", "/api/hang-loat")); chay(); } }, "↶ Hoàn tác")
          : h("span", { class: "nho" }, "Quá 24 giờ")))))) : h("div", { class: "trong" }, "Chưa có thao tác hàng loạt nào trong 7 ngày."));
  ve(ds);
  await hop("Thao tác hàng loạt gần đây (7 ngày)", [h("p", { class: "nho", style: "margin:0" }, "Hoàn tác được trong 24 giờ, bởi người làm hoặc Nhóm Admin. Khách đã bị sửa tiếp sau đó sẽ giữ nguyên."), vung], [], "Đóng");
}

// ---------------------------------------------------------------- form thêm / sửa khách
// 05/12/2026 Lượt 1: khách chính dùng TRANG RIÊNG 3 cột (Thông tin khách hàng · Người liên hệ · Thông tin bổ sung) như phần mềm cũ;
// Hộp chờ vẫn dùng hộp nhỏ (formKhach).
const TINH_TP = ["TP. Hà Nội", "TP. Hồ Chí Minh", "TP. Hải Phòng", "TP. Đà Nẵng", "TP. Cần Thơ", "TP. Huế", "An Giang", "Bắc Ninh", "Cà Mau",
  "Cao Bằng", "Đắk Lắk", "Điện Biên", "Đồng Nai", "Đồng Tháp", "Gia Lai", "Hà Tĩnh", "Hưng Yên", "Khánh Hòa", "Lai Châu", "Lâm Đồng", "Lạng Sơn",
  "Lào Cai", "Nghệ An", "Ninh Bình", "Phú Thọ", "Quảng Ngãi", "Quảng Ninh", "Quảng Trị", "Sơn La", "Tây Ninh", "Thái Nguyên", "Thanh Hóa",
  "Tuyên Quang", "Vĩnh Long"];
const GT = { "": "—", nam: "Nam", nu: "Nữ", khac: "Khác" };
const tr_ = (ma) => ((S.ch.cau_hinh_truong || {})[ma] || {});
const tenTr = (ma, mac) => tr_(ma).ten || mac;
const anTr = (ma) => !!tr_(ma).an;
const bbTr = (ma) => !!tr_(ma).bat_buoc;
const tenMoHinh = (id) => (timTheoId(S.ch.mo_hinh, id) || {}).ten || "—";

function oTruongRieng(t, giaTri) {
  let o;
  if (t.kieu === "chu_dai") o = h("textarea", { rows: 2 }, giaTri || "");
  else if (t.kieu === "so") o = h("input", { type: "number", step: "any", value: giaTri ?? "" });
  else if (t.kieu === "ngay") o = h("input", { type: "date", value: giaTri || "" });
  else if (t.kieu === "ngay_gio") o = h("input", { type: "datetime-local", value: giaTri || "" });
  else if (t.kieu === "lien_ket") o = h("input", { type: "url", placeholder: "https://…", value: giaTri || "" });
  else if (t.kieu === "hop_tich") { o = h("input", { type: "checkbox", checked: !!giaTri }); o.layGiaTri = () => o.checked; }
  else if (t.kieu === "nhan") { o = h("div", { class: "nho" }, (t.lua_chon || []).join(" ") || t.ten); o.layGiaTri = () => null; }
  else if (t.kieu === "chon_1") o = h("select", {}, h("option", { value: "" }, "—"), (t.lua_chon || []).map((x) => h("option", { value: x, selected: x === giaTri }, x)));
  else if (t.kieu === "chon_nhieu") {
    o = h("div", { style: "display:flex;flex-wrap:wrap;gap:8px" }, (t.lua_chon || []).map((x) => h("label", { style: "display:flex;gap:4px;align-items:center" },
      h("input", { type: "checkbox", value: x, checked: (giaTri || []).includes(x) }), x)));
    o.layGiaTri = () => [...o.querySelectorAll("input:checked")].map((i) => i.value);
  } else o = h("input", { value: giaTri || "" });
  if (!o.layGiaTri) o.layGiaTri = () => o.value;
  return o;
}

// Ô báo trùng dùng chung: gõ SĐT / email / MST -> hỏi máy chủ, hiện "đã có khách X, Y phụ trách".
function baoTrung(o, loai, tru_id, giaTriCu) {
  const bao = h("div");
  let hen;
  o.addEventListener("input", () => {
    clearTimeout(hen); bao.replaceChildren();
    const v = o.value.trim();
    if (!v || v === (giaTriCu || "") || (loai === "sdt" && v.replace(/\D/g, "").length < 9) || (loai === "mst" && v.length < 10) || (loai === "email" && !v.includes("@"))) return;
    hen = setTimeout(async () => {
      const r = await api("GET", `/api/khach/kiem-trung?${loai}=${encodeURIComponent(v)}` + (tru_id ? `&tru_id=${tru_id}` : "")).catch(() => null);
      if (!r) return;
      if (!r.hop_le) bao.replaceChildren(h("span", { class: "loi-o" }, r.loi));
      else if (r.trung) bao.replaceChildren(h("div", { class: "canh-bao" }, `${r.trung.ly_do} Khách ${r.trung.ma_kh}`, r.trung.ten ? ` (${r.trung.ten})` : "",
        r.trung.phu_trach ? ` — ${r.trung.phu_trach} đang phụ trách.` : ".",
        r.trung.khach_id ? [" ", h("a", { href: "#/khach/" + r.trung.khach_id }, "Mở khách này")] : ""));
    }, 400);
  });
  return bao;
}

function theLienHe(x, xoa) {
  x = x || {};
  const o = {
    danh_xung: h("select", {}, ["", "Anh", "Chị", "Ông", "Bà", "Cô", "Chú"].map((v) => h("option", { value: v, selected: (x.danh_xung || "") === v }, v || "Danh xưng"))),
    ten: h("input", { value: x.ten || "", placeholder: "Tên" }), chuc_vu: h("input", { value: x.chuc_vu || "", placeholder: "Chức vụ" }),
    sdt: h("input", { value: x.sdt || "", placeholder: "Điện thoại", inputmode: "tel" }), email: h("input", { type: "email", value: x.email || "", placeholder: "Email" }),
    ngay_sinh: h("input", { type: "date", value: x.ngay_sinh || "", title: "Sinh nhật" }),
    gioi_tinh: h("select", {}, Object.entries(GT).map(([v, t]) => h("option", { value: v, selected: (x.gioi_tinh || "") === v }, v ? t : "Giới tính"))),
    ghi_chu: h("textarea", { rows: 1, placeholder: "Ghi chú" }, x.ghi_chu || ""),
    nhan_email: h("input", { type: "checkbox", checked: !!x.nhan_email }), chinh: h("input", { type: "radio", name: "lh_chinh", checked: !!x.chinh }),
  };
  const the = h("div", { class: "the-lh" },
    h("div", { class: "hang-3" }, o.danh_xung, o.ten, o.chuc_vu), h("div", { class: "hang-2" }, o.sdt, o.email), baoTrung(o.sdt, "sdt", null, x.sdt),
    h("div", { class: "hang-2" }, o.ngay_sinh, o.gioi_tinh), o.ghi_chu,
    h("div", { class: "hang-lh" }, h("label", {}, o.nhan_email, " Nhận email"), h("label", {}, o.chinh, " Liên hệ chính"),
      h("button", { class: "nut do", type: "button", onclick: () => { the.remove(); xoa && xoa(); } }, "Bỏ")));
  the.layGiaTri = () => Object.fromEntries(Object.entries(o).map(([f, e]) => [f, e.type === "checkbox" || e.type === "radio" ? e.checked : e.value]));
  return the;
}

async function trangFormKhach(k) {
  const moi = !k; k = k || {};
  const tieuDe = moi ? "Tạo khách hàng" : `Sửa khách hàng ${k.ma_kh}`;
  const o = {
    ten: h("input", { value: k.ten || "" }), sdt: h("input", { value: k.sdt || "", inputmode: "tel" }), sdt_phu: h("input", { value: k.sdt_phu || "" }),
    dia_chi: h("input", { value: k.dia_chi || "" }), tinh: h("input", { value: k.tinh || "", list: "ds-tinh" }),
    quan_huyen: h("input", { value: k.quan_huyen || "" }), phuong_xa: h("input", { value: k.phuong_xa || "" }),
    quoc_gia: h("input", { value: k.quoc_gia || (moi ? "Việt Nam" : "") }),
    gioi_tinh: h("select", {}, Object.entries(GT).map(([v, t]) => h("option", { value: v, selected: (k.gioi_tinh || "") === v }, t))),
    ngay_sinh: h("input", { type: "date", value: k.ngay_sinh || "" }), ma_so_thue: h("input", { value: k.ma_so_thue || "", placeholder: "10 số / 10-3 số" }),
    email: h("input", { type: "email", value: k.email || "" }),
    nhom_id: chon(dangDung(S.ch.nhom).concat(k.nhom_id && !dangDung(S.ch.nhom).some((x) => x.id === k.nhom_id) ? [timTheoId(S.ch.nhom, k.nhom_id)] : []), k.nhom_id, "—"),
    mo_hinh_id: chon(dangDung(S.ch.mo_hinh).concat(k.mo_hinh_id && !dangDung(S.ch.mo_hinh).some((x) => x.id === k.mo_hinh_id) ? [timTheoId(S.ch.mo_hinh, k.mo_hinh_id)] : []), k.mo_hinh_id, "—"),
    ghi_chu: h("textarea", { rows: 3 }, k.ghi_chu || ""),
  };
  const nguonDang = new Set(k.nguon_ids || []);
  const nguon = h("div", { class: "ds-tich" }, xepCay(S.ch.nguon.filter((n) => !n.an || nguonDang.has(n.id))).map(([n, cap]) => h("label", { style: `padding-left:${cap * 16}px` },
    h("input", { type: "checkbox", value: n.id, checked: nguonDang.has(n.id), disabled: n.id === k.nguon_id }), n.ten, n.id === k.nguon_id ? h("span", { class: "nho" }, " (nguồn đầu tiên)") : "")));
  const phuTrach = moi && chuyenKhachDuoc() ? chon(dangDung(S.ch.nguoi_dung), S.toi.id) : null;
  // Người giới thiệu: khách hàng (tìm theo tên / SĐT / mã) hoặc người dùng.
  let gtKhach = k.gioi_thieu_khach ? { id: k.gioi_thieu_khach_id, nhan: `${k.gioi_thieu_khach.ma_kh}${k.gioi_thieu_khach.ten ? " — " + k.gioi_thieu_khach.ten : ""}` } : null;
  const gtLoai = h("select", {}, h("option", { value: "" }, "— Không có —"), h("option", { value: "khach", selected: !!k.gioi_thieu_khach_id }, "Khách hàng"),
    h("option", { value: "nguoi", selected: !!k.gioi_thieu_nguoi_id }, "Người dùng"));
  const gtNguoi = chon(dangDung(S.ch.nguoi_dung), k.gioi_thieu_nguoi_id, "— Chọn người dùng —");
  const gtTim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách…" }), gtKq = h("div", { class: "nho" }), gtDang = h("div", { class: "nho" }, gtKhach ? "Đang chọn: " + gtKhach.nhan : "");
  let henGt;
  gtTim.oninput = () => { clearTimeout(henGt); henGt = setTimeout(async () => {
    const q = gtTim.value.trim(); gtKq.replaceChildren(); if (q.length < 2) return;
    const d = await api("GET", "/api/khach?so_dong=6&q=" + encodeURIComponent(q)).catch(() => null);
    gtKq.replaceChildren(...((d && d.khach) || []).filter((x) => x.id !== k.id).map((x) => h("a", { href: "#", style: "display:block;padding:2px 0", onclick: (e) => {
      e.preventDefault(); gtKhach = { id: x.id, nhan: `${x.ma_kh} — ${x.ten}` }; gtDang.textContent = "Đang chọn: " + gtKhach.nhan; gtKq.replaceChildren(); gtTim.value = ""; } }, `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)));
  }, 350); };
  const vungGt = h("div", { style: "display:grid;gap:6px" });
  const veGt = () => vungGt.replaceChildren(gtLoai, gtLoai.value === "khach" ? [gtTim, gtKq, gtDang] : gtLoai.value === "nguoi" ? gtNguoi : "");
  gtLoai.onchange = veGt; veGt();

  const truong = dangDung(S.ch.truong_rieng).filter((t) => !(moi && t.an_khi_them)).map((t) => [t, oTruongRieng(t, (k.truong_rieng || {})[t.ma])]);
  const dsLh = h("div", { class: "ds-lh" }, (k.lien_he || []).map((x) => theLienHe(x)));
  const nhan = (ma, mac, e, bb) => anTr(ma) ? null : h("label", { class: "o-form" }, h("span", { class: (bb ?? bbTr(ma)) ? "bat-buoc" : "" }, tenTr(ma, mac)), e);

  const cot1 = h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin khách hàng"),
    nhan("ten", "Tên khách hàng/Doanh nghiệp", o.ten, true), nhan("sdt", "Số ĐT", h("div", {}, o.sdt, baoTrung(o.sdt, "sdt", k.id, k.sdt)), true), nhan("sdt_phu", "Số ĐT khác", o.sdt_phu),
    nhan("dia_chi", "Địa chỉ", o.dia_chi), nhan("tinh", "Tỉnh/TP", o.tinh), nhan("quan_huyen", "Quận/Huyện", o.quan_huyen), nhan("phuong_xa", "Phường/Xã", o.phuong_xa),
    nhan("quoc_gia", "Quốc gia", o.quoc_gia), nhan("gioi_tinh", "Giới tính", o.gioi_tinh), nhan("ngay_sinh", "Sinh nhật / Ngày thành lập", o.ngay_sinh),
    nhan("ma_so_thue", "Mã số thuế", h("div", {}, o.ma_so_thue, baoTrung(o.ma_so_thue, "mst", k.id, k.ma_so_thue))),
    nhan("email", "Email", h("div", {}, o.email, baoTrung(o.email, "email", k.id, k.email))),
    truong.map(([t, e]) => h("label", { class: "o-form" }, h("span", { class: t.bat_buoc && !["nhan", "hop_tich"].includes(t.kieu) ? "bat-buoc" : "" }, t.ten), e)),
    h("datalist", { id: "ds-tinh" }, TINH_TP.map((x) => h("option", { value: x }))));
  const cot2 = h("section", { class: "the cot-form cot-lh" }, h("h3", {}, "Người liên hệ"), dsLh,
    h("button", { class: "nut", type: "button", onclick: () => dsLh.append(theLienHe({ chinh: !dsLh.children.length })) }, "+ Thêm người liên hệ"));
  const cot3 = h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin bổ sung"),
    nhan("nguon_ids", "Nguồn", nguon), nhan("nhom_id", "Nhóm khách hàng", o.nhom_id), nhan("mo_hinh_id", "Mô hình hoạt động", o.mo_hinh_id),
    nhan("giai_doan_id", "Mối quan hệ", h("div", {}, moi ? (S.ch.giai_doan.find((g) => g.mac_dinh) || {}).ten || "—" : tenGd(k.giai_doan_id),
      h("div", { class: "nho" }, moi ? "Khách mới vào mối quan hệ mặc định; đổi ở trang khách." : "Đổi ở trang khách.")), true),
    phuTrach ? nhan("phu_trach_id", "Sales owner", phuTrach, true) : null,
    nhan("gioi_thieu", "Người giới thiệu", vungGt), nhan("ghi_chu", "Ghi chú", o.ghi_chu));

  const layDuLieu = () => {
    const d = {};
    for (const [f, e] of Object.entries(o)) d[f] = f.endsWith("_id") ? (e.value ? +e.value : null) : e.value;
    if (!d.sdt) d.sdt = null;
    d.nguon_ids = [...nguon.querySelectorAll("input:checked")].map((i) => +i.value);
    d.lien_he = [...dsLh.children].map((c) => c.layGiaTri());
    d.truong_rieng = Object.fromEntries(truong.filter(([t]) => t.kieu !== "nhan").map(([t, e]) => [t.ma, e.layGiaTri()]));
    if (phuTrach) d.phu_trach_id = +phuTrach.value;
    d.gioi_thieu_khach_id = gtLoai.value === "khach" && gtKhach ? gtKhach.id : null;
    d.gioi_thieu_nguoi_id = gtLoai.value === "nguoi" && gtNguoi.value ? +gtNguoi.value : null;
    for (const ma of ["sdt_phu", "dia_chi", "tinh", "quan_huyen", "phuong_xa", "quoc_gia", "gioi_tinh", "ngay_sinh", "ma_so_thue", "email", "nhom_id", "mo_hinh_id", "ghi_chu"])
      if (anTr(ma) && moi) delete d[ma];
    return d;
  };
  const luu = async (themTiep, nut) => {
    nut.disabled = true;
    try {
      const d = layDuLieu();
      const r = await thu(() => moi ? api("POST", "/api/khach", d) : api("PUT", "/api/khach/" + k.id, d));
      thongBao(moi ? `Đã thêm khách ${r.ma_kh}` : "Đã lưu");
      if (themTiep) { dieuHuong("#/khach/them"); chay(); } else dieuHuong("#/khach/" + (r.gop_vao || r.id));
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  // 10/12/2026: nút ở cả trên và DƯỚI form (phần mềm cũ để nút Lưu và thêm KH khác / Thêm mới ở góc dưới phải).
  const boNut = () => [h("button", { class: "nut", onclick: () => dieuHuong(moi ? "#/khach" : "#/khach/" + k.id) }, "Huỷ"),
    moi ? h("button", { class: "nut", onclick: (e) => luu(true, e.target) }, "Lưu và thêm KH khác") : null,
    h("button", { class: "nut chinh", onclick: (e) => luu(false, e.target) }, moi ? "Thêm mới" : "Lưu")];
  khung("khach", "Khách hàng", tabKhach("ds"), [
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, tieuDe), ...boNut()),
    h("div", { class: "form-3-cot" }, cot1, cot2, cot3),
    h("div", { class: "dau-form chan-form" }, h("div", { style: "flex:1" }), ...boNut())]);
  o.ten.focus();
}

// Hộp chờ: hộp nhỏ (tên + kênh + mã kênh), sửa hộp chờ cũng dùng hộp này.
async function formKhach(k, hopCho) {
  const moi = !k; k = k || {};
  const o = { ten: h("input", { value: k.ten || "" }), sdt: h("input", { value: k.sdt || "", inputmode: "tel", placeholder: "Có SĐT thì thành khách chính" }),
    nguon_id: chon(dangDung(S.ch.nguon), (k.nguon_ids || [])[0], "—"), ghi_chu: h("textarea", { rows: 2 }, k.ghi_chu || "") };
  const kenh = moi ? { kenh: h("select", {}, Object.entries(TEN_KENH).map(([v, t]) => h("option", { value: v }, t))), ma: h("input", { placeholder: "Mã / ID khách trên kênh" }), ten: h("input", { placeholder: "Tên hiển thị trên kênh" }) } : null;
  const nhan = (t, bb, oo, rong) => h("label", { class: rong ? "rong" : "" }, h("span", { class: bb ? "bat-buoc" : "" }, t), oo);
  const than = h("div", { class: "luoi-form" }, nhan("Tên khách", true, o.ten, true), nhan("Số điện thoại", false, h("div", {}, o.sdt, baoTrung(o.sdt, "sdt", k.id, k.sdt))),
    nhan("Nguồn", false, o.nguon_id), kenh ? [nhan("Kênh", true, kenh.kenh), nhan("Mã khách trên kênh", true, kenh.ma), nhan("Tên hiển thị", false, kenh.ten, true)] : null,
    nhan("Ghi chú", false, o.ghi_chu, true), !moi ? h("p", { class: "nho rong", style: "margin:0" }, "Thêm SĐT: số đã là khách cũ thì hộp chờ này được GỘP vào khách đó.") : null);
  await hop(moi ? "Thêm khách vào Hộp chờ" : "Sửa khách Hộp chờ", than, [{ ten: "Lưu", lam: async () => {
    const d = { ten: o.ten.value, sdt: o.sdt.value || null, ghi_chu: o.ghi_chu.value, nguon_ids: o.nguon_id.value ? [+o.nguon_id.value] : [] };
    if (kenh) d.kenh = [{ kenh: kenh.kenh.value, ma: kenh.ma.value, ten_hien_thi: kenh.ten.value }];
    const r = await thu(() => moi ? api("POST", "/api/khach", d) : api("PUT", "/api/khach/" + k.id, d));
    if (r.gop_vao !== undefined) { thongBao(`Đã gộp vào khách ${r.ma_kh} (cùng SĐT)`); dieuHuong(r.gop_vao ? "#/khach/" + r.gop_vao : "#/hop-cho"); }
    else { thongBao(moi ? "Đã thêm vào Hộp chờ" : "Đã lưu"); dieuHuong("#/khach/" + r.id); }
    chay();
  } }]);
}

// ---------------------------------------------------------------- chi tiết khách
// 05/12/2026 Lượt 1C: trang chi tiết khách — % hồ sơ, Thông tin chính / khác sửa tại chỗ (nhấp đúp), trao đổi ghim / lọc / @nhắc, tab Giới thiệu.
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
  else if (chuyenKhachDuoc() && k.sua_duoc) { oPhuTrach = chon(dangDung(S.ch.nguoi_dung), k.phu_trach_id, k.phu_trach_id ? undefined : "—"); oPhuTrach.onchange = async () => { if (!(await xacNhan(`Chuyển khách cho ${tenNguoi(+oPhuTrach.value)}?`))) { oPhuTrach.value = k.phu_trach_id; return; } await thu(() => api("POST", `/api/khach/${k.id}/phu-trach`, { nguoi_dung_id: +oPhuTrach.value })); thongBao("Đã chuyển người phụ trách"); chay(); }; }
  else oPhuTrach = h("span", {}, k.phu_trach_id ? tenNguoi(k.phu_trach_id) : "—");

  const themLq = chon(dangDung(S.ch.nguoi_dung).filter((u) => u.id !== k.phu_trach_id && !k.lien_quan.includes(u.id)), "", "+ Thêm người liên quan");
  themLq.onchange = async () => { await thu(() => api("POST", `/api/khach/${k.id}/lien-quan`, { nguoi_dung_id: +themLq.value })); chay(); };
  const lienQuan = h("div", { style: "display:flex;flex-wrap:wrap;gap:6px;align-items:center" },
    k.lien_quan.map((u) => h("span", { class: "nhan-gd", style: "background:#64748b" }, tenNguoi(u),
      k.sua_duoc ? h("a", { href: "#", style: "color:#fff;margin-left:6px", title: "Bỏ", onclick: async (e) => { e.preventDefault(); await thu(() => api("POST", `/api/khach/${k.id}/lien-quan`, { nguoi_dung_id: u, bo: true })); chay(); } }, "×") : null)),
    k.sua_duoc ? themLq : null);

  // Ô sửa tại chỗ dùng chung định nghĩa cột của danh sách (cotKhach): ô bị Quản trị ẩn thì không hiện.
  const cot = Object.fromEntries(cotKhach().map((c) => [c.ma, c]));
  const giaTri = (gt) => gt === null || gt === undefined || gt === "" ? "—" : gt;
  const oSua = (c, hien) => {
    const sp = h("span", {}, giaTri(hien !== undefined ? hien : c.gt(k)));
    if (k.sua_duoc && c.sua) {
      sp.classList.add("sua-duoc"); sp.title = "Nhấp đúp để sửa";
      sp.ondblclick = () => suaNhanh(sp, k, c, () => chay());
    }
    return sp;
  };
  const dong = (ten, gt) => [h("span", {}, ten), h("span", {}, giaTri(gt))];
  const dongMa = (ma, hien) => cot[ma] ? [h("span", {}, cot[ma].ten), oSua(cot[ma], hien)] : null;

  const ht = k.hoan_thien || { phan_tram: 100, thieu: [] };
  const mauHt = ht.phan_tram >= 80 ? "#16a34a" : ht.phan_tram >= 50 ? "#d97706" : "#dc2626";
  const khoiHt = h("div", { class: "khoi hoan-thien", title: ht.thieu.length ? "Còn thiếu: " + ht.thieu.join(", ") : "Đã điền đủ" },
    h("div", { class: "hang-ht" }, h("span", { class: "nho" }, "Hoàn thiện hồ sơ"), h("b", { style: `color:${mauHt}` }, ht.phan_tram + "%")),
    h("div", { class: "thanh-ht" }, h("div", { style: `width:${ht.phan_tram}%;background:${mauHt}` })),
    ht.thieu.length ? h("div", { class: "nho", style: "margin-top:4px" }, "Còn thiếu: " + ht.thieu.slice(0, 6).join(", ") + (ht.thieu.length > 6 ? ` và ${ht.thieu.length - 6} ô khác` : "")) : null);

  const tenKhach = cot.ten ? oSua(cot.ten, k.ten) : h("span", {}, k.ten);
  const nguoiGt = k.gioi_thieu_khach ? (k.gioi_thieu_khach.id ? h("a", { href: "#/khach/" + k.gioi_thieu_khach.id }, `${k.gioi_thieu_khach.ma_kh} — ${k.gioi_thieu_khach.ten}`) : k.gioi_thieu_khach.ma_kh)
    : k.gioi_thieu_nguoi_id ? tenNguoi(k.gioi_thieu_nguoi_id) : "";
  const truongRieng = dangDung(S.ch.truong_rieng).filter((t) => t.kieu !== "nhan").map((t) => cot["tr:" + t.ma] ? dongMa("tr:" + t.ma) : null);

  const trai = h("div", { class: "the ct-trai" },
    h("div", { class: "khoi" }, h("p", { class: "ct-ten" }, tenKhach), h("div", { class: "nho" }, k.ma_kh, hopCho ? " · HỘP CHỜ (chưa có SĐT)" : ""),
      h("div", { style: "margin-top:8px;display:grid;gap:4px" }, k.sdt ? h("a", { href: "tel:" + k.sdt }, "📞 " + k.sdt) : null, k.email ? h("span", {}, "✉ " + k.email) : null)),
    khoiHt,
    h("div", { class: "khoi dong-tt" }, h("span", {}, "Mối quan hệ"), hopCho ? h("span", { class: "nho" }, "Chưa tính (Hộp chờ)") : chonGd,
      h("span", {}, "Người phụ trách"), oPhuTrach, h("span", {}, "Người liên quan"), lienQuan),
    h("div", { class: "khoi ba-so" }, h("div", { title: "Lần ghi trao đổi / đổi mối quan hệ gần nhất" }, h("b", {}, k.lien_he_cuoi ? ngay(k.lien_he_cuoi) : "—"), h("span", { class: "nho" }, "Liên hệ lần cuối")),
      h("div", {}, h("b", {}, k.so_tuong_tac || 0), h("span", { class: "nho" }, "Tổng số tương tác")), k.ban_hang ? h("div", { title: `${k.ban_hang.so_don} đơn đã duyệt · đã thu ${tien(k.ban_hang.da_thu)} · còn nợ ${tien(k.ban_hang.con_no)}` + (k.ban_hang.mua_gan_nhat ? ` · mua gần nhất ${k.ban_hang.mua_gan_nhat.split("-").reverse().join("/")}` : "") },
        h("b", {}, k.ban_hang.so_don ? tien(k.ban_hang.tong_gia_tri) : "—"), h("span", { class: "nho" }, `Giá trị đơn hàng (${k.ban_hang.so_don} đơn)`)) : h("div", {}, h("b", {}, "—"), h("span", { class: "nho" }, "Giá trị đơn hàng"))),
    (k.lien_he || []).length ? h("div", { class: "khoi" }, h("div", { class: "nho", style: "margin-bottom:6px" }, "Người liên hệ"),
      k.lien_he.map((x) => h("div", { style: "margin-bottom:6px" }, h("b", {}, [x.danh_xung, x.ten].filter(Boolean).join(" ") || "—"), x.chinh ? h("span", { class: "nho" }, " · liên hệ chính") : "",
        x.chuc_vu ? h("div", { class: "nho" }, x.chuc_vu) : null, x.sdt ? h("div", {}, h("a", { href: "tel:" + x.sdt }, "📞 " + x.sdt)) : null, x.email ? h("div", {}, "✉ " + x.email) : null))) : null,
    h("div", { class: "khoi" }, h("div", { class: "tieu-de-khoi" }, "Thông tin chính", k.sua_duoc ? h("span", { class: "nho" }, " · nhấp đúp vào ô để sửa") : null),
      h("div", { class: "dong-tt" },
        dongMa("sdt"), dongMa("sdt_phu"), dongMa("email"),
        anTr("nguon_ids") ? null : dong(tenTr("nguon_ids", "Nguồn"), (k.nguon_ids || []).map((n, i) => tenNguon(n) + (i === 0 && n === k.nguon_id ? " (đầu tiên)" : "")).join(", ")),
        dongMa("nhom_id"), dongMa("mo_hinh_id"), dongMa("gioi_tinh"), dongMa("ngay_sinh"),
        anTr("gioi_thieu") ? null : dong(tenTr("gioi_thieu", "Người giới thiệu"), nguoiGt))),
    h("div", { class: "khoi" }, h("div", { class: "tieu-de-khoi" }, "Thông tin khác"),
      h("div", { class: "dong-tt" },
        dongMa("dia_chi"), dongMa("phuong_xa"), dongMa("quan_huyen"), dongMa("tinh"), dongMa("quoc_gia"), dongMa("ma_so_thue"),
        truongRieng, anTr("ghi_chu") ? null : dong(tenTr("ghi_chu", "Ghi chú"), k.ghi_chu),
        dong("Người tạo", k.tao_boi_id ? tenNguoi(k.tao_boi_id) : ""), dong("Ngày tạo", ngayGio(k.tao_luc)), dong("Ngày cập nhật", ngayGio(k.sua_luc)),
        k.ly_do_giai_doan ? dong("Lý do (giai đoạn)", k.ly_do_giai_doan) : null)),
    h("div", { class: "khoi", style: "display:flex;gap:8px;flex-wrap:wrap" },
      k.sua_duoc ? h("button", { class: "nut", onclick: () => hopCho ? formKhach(k) : dieuHuong(`#/khach/${k.id}/sua`) }, "Sửa thông tin") : null,
      co("merge_khach") ? h("button", { class: "nut", onclick: () => gopKhach(k) }, "Gộp khách trùng") : null,
      co("khach_hang", "xoa") || co("khach_phong_ban", "xoa") ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá khách ${k.ten}? (vào thùng rác, người có quyền khôi phục được)`))) return; await thu(() => api("DELETE", "/api/khach/" + k.id)); thongBao("Đã xoá"); dieuHuong(hopCho ? "#/hop-cho" : "#/khach"); } }, "Xoá") : null));

  const tabs = [["trao-doi", "Trao đổi"], co("cong_viec") && !hopCho ? ["cong-viec", `Công việc (${k.so_cong_viec || 0})`] : null,
    co("co_hoi") && !hopCho ? ["co-hoi", `Cơ hội (${k.so_co_hoi || 0})`] : null,
    co("don_hang") && !hopCho ? ["don-hang", `Đơn hàng (${k.so_don_hang || 0})`] : null,  // 08/12/2026 Lượt 4E
    co("bao_gia") && !hopCho ? ["bao-gia", `Báo giá (${k.so_bao_gia || 0})`] : null,
    ["gioi-thieu", `Giới thiệu (${k.so_gioi_thieu || 0})`], ["kenh", `Kênh (${k.kenh.length})`], ["nhat-ky", "Nhật ký thay đổi"]].filter(Boolean);
  const vungTab = h("div", {});
  const phai = h("div", { class: "the" }, h("nav", { class: "tab-ct" }, tabs.map(([ma, ten]) => h("a", { href: `#/khach/${k.id}/${ma}`, class: ma === tab ? "dang" : "" }, ten))), vungTab);
  khung("khach", "Khách hàng", tabKhach(hopCho ? "cho" : "ds"), [h("div", { style: "margin-bottom:10px" }, h("a", { href: hopCho ? "#/hop-cho" : "#/khach" }, "‹ Danh sách")), h("div", { class: "ct" }, trai, phai)]);
  if (tab === "kenh") vungTab.append(tabKenh(k));
  else if (tab === "nhat-ky") vungTab.append(await tabNhatKy(k));
  else if (tab === "gioi-thieu") vungTab.append(await tabGioiThieu(k));
  else if (tab === "cong-viec" && co("cong_viec")) vungTab.append(await tabCongViecKhach(k));
  else if (tab === "co-hoi" && co("co_hoi")) vungTab.append(await tabCoHoiKhach(k));
  else if (tab === "don-hang" && co("don_hang")) vungTab.append(await tabDonKhach(k));
  else if (tab === "bao-gia" && co("bao_gia")) vungTab.append(await tabBaoGiaKhach(k));
  else vungTab.append(await tabTraoDoi(k));
}

const TEN_LOAI_TD = { ghi_chu: "Ghi chú", cuoc_goi: "Cuộc gọi", he_thong: "Hệ thống" };
// Tô đậm "@Tên" của người được nhắc trong nội dung.
function ndTraoDoi(t) {
  const ten = (t.nhac || []).map((x) => "@" + x.ten).filter((x) => x.length > 1).sort((a, b) => b.length - a.length);
  if (!ten.length) return [t.noi_dung];
  const re = new RegExp("(" + ten.map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "g");
  return t.noi_dung.split(re).map((p) => ten.includes(p) ? h("span", { class: "nhac-ten" }, p) : p);
}

async function tabTraoDoi(k) {
  if (!S.locTd || S.locTd.id !== k.id) S.locTd = { id: k.id, nguoi: "", loai: "" };
  const L = S.locTd;
  const o = h("textarea", { placeholder: "Ghi chăm sóc, kết quả gọi, hẹn… Gõ @ hoặc chọn \"@ Nhắc tên\" để nhắc đồng nghiệp" });
  const loai = h("select", { "aria-label": "Loại trao đổi" }, h("option", { value: "ghi_chu" }, "Ghi chú"), h("option", { value: "cuoc_goi" }, "Cuộc gọi"));
  // 08/12/2026 Lượt 5A: cuộc gọi ghi kết quả (cho báo cáo Telesales: gọi được / gọi nhỡ).
  const kqGoi = h("select", { "aria-label": "Kết quả cuộc gọi", style: "display:none" }, h("option", { value: "duoc" }, "Gọi được"), h("option", { value: "nho" }, "Không nghe máy"));
  loai.onchange = () => { kqGoi.style.display = loai.value === "cuoc_goi" ? "" : "none"; };
  const mau = chon(S.ch.mau_trao_doi, "", "Chèn khung mẫu…");
  mau.onchange = () => { const m = timTheoId(S.ch.mau_trao_doi, +mau.value); if (m) { o.value = (o.value ? o.value + "\n" : "") + m.noi_dung; o.focus(); } mau.value = ""; };
  const nguoiNhac = dangDung(S.ch.nguoi_dung).filter((u) => u.id !== S.toi.id);
  const nhacTen = chon(nguoiNhac, "", "@ Nhắc tên…");
  nhacTen.onchange = () => { const u = timTheoId(nguoiNhac, +nhacTen.value); if (u) { o.value = (o.value && !/\s$/.test(o.value) ? o.value + " " : o.value) + "@" + u.ho_ten + " "; o.focus(); } nhacTen.value = ""; };
  const gui = async () => {
    if (!o.value.trim()) return;
    const nhac = nguoiNhac.filter((u) => o.value.includes("@" + u.ho_ten)).map((u) => u.id);
    await thu(() => api("POST", `/api/khach/${k.id}/trao-doi`, { noi_dung: o.value, loai: loai.value, nhac, ket_qua_goi: loai.value === "cuoc_goi" ? kqGoi.value : null }));
    chay();
  };
  o.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) gui(); });

  const locNguoi = h("select", { title: "Lọc theo người viết" }, h("option", { value: "" }, "Tất cả mọi người"), h("option", { value: "0" }, "Hệ thống"),
    (S.ch.nguoi_dung || []).map((u) => h("option", { value: u.id }, u.ho_ten)));
  locNguoi.value = L.nguoi;
  const locLoai = h("select", { title: "Lọc theo loại" }, h("option", { value: "" }, "Mọi loại"), Object.entries(TEN_LOAI_TD).map(([v, t]) => h("option", { value: v }, t)));
  locLoai.value = L.loai;
  const vungDs = h("div", {});
  const ve = async () => {
    const qs = new URLSearchParams(); if (L.nguoi !== "") qs.set("nguoi_dung_id", L.nguoi); if (L.loai) qs.set("loai", L.loai);
    const ds = await thu(() => api("GET", `/api/khach/${k.id}/trao-doi?` + qs));
    vungDs.replaceChildren(...(ds.length ? ds.map((t) => h("div", { class: "td " + (t.loai === "he_thong" ? "he-thong " : "") + (t.ghim ? "ghim" : "") },
      h("div", { class: "anh" }, (t.nguoi || "?").trim().slice(0, 1).toUpperCase()),
      h("div", {},
        h("div", { class: "dau-td" }, h("span", {}, h("b", {}, t.nguoi), " ", h("span", { class: "nho" }, ngayGio(t.tao_luc), t.loai === "cuoc_goi" ? " · Cuộc gọi" + (t.ket_qua_goi === "duoc" ? " (gọi được)" : t.ket_qua_goi === "nho" ? " (không nghe máy)" : "") : "")),
          k.sua_duoc ? h("button", { class: "nut-ghim" + (t.ghim ? " dang" : ""), title: t.ghim ? "Bỏ ghim" : "Ghim lên đầu", onclick: async () => {
            await thu(() => api("POST", `/api/khach/${k.id}/trao-doi/${t.id}/ghim`, { ghim: !t.ghim })); thongBao(t.ghim ? "Đã bỏ ghim" : "Đã ghim lên đầu"); ve();
          } }, t.ghim ? "📌 Bỏ ghim" : "📌 Ghim") : null),
        t.ghim ? h("div", { class: "nho nhan-ghim" }, "📌 Đã ghim" + (t.ghim_boi ? " · " + t.ghim_boi : "")) : null,
        h("div", { class: "nd" }, ...ndTraoDoi(t)),
        (t.nhac || []).length ? h("div", { class: "nho" }, "Nhắc: " + t.nhac.map((x) => x.ten).join(", ")) : null)))
      : [h("div", { class: "trong" }, L.nguoi !== "" || L.loai ? "Không có trao đổi khớp bộ lọc." : "Chưa có trao đổi.")]));
  };
  locNguoi.onchange = () => { L.nguoi = locNguoi.value; ve(); };
  locLoai.onchange = () => { L.loai = locLoai.value; ve(); };
  await ve();
  return h("div", {}, h("div", { class: "soan" }, o, h("div", { class: "hang" }, loai, kqGoi, mau, nhacTen, h("span", { class: "nho", style: "flex:1" }, "Ctrl + Enter để gửi"), h("button", { class: "nut chinh", onclick: gui }, "Gửi"))),
    h("div", { class: "loc-td" }, h("span", { class: "nho" }, "Xem:"), locNguoi, locLoai), vungDs);
}

async function tabGioiThieu(k) {
  const d = await thu(() => api("GET", `/api/khach/${k.id}/gioi-thieu`));
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("p", { class: "nho", style: "margin:0" }, "Khách hàng có ô \"Người giới thiệu\" là khách này. Muốn thêm: mở khách được giới thiệu → Sửa thông tin → Người giới thiệu."),
    d.khach.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, h("th", {}, "Mã"), h("th", {}, tenTr("ten", "Tên")), h("th", {}, "SĐT"), h("th", {}, "Mối quan hệ"), h("th", {}, "Người phụ trách"), h("th", {}, "Ngày tạo"))),
      h("tbody", {}, d.khach.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/khach/" + x.id) },
        h("td", { class: "nho" }, x.ma_kh), h("td", {}, h("b", {}, x.ten)), h("td", {}, x.sdt || ""),
        h("td", {}, h("span", { class: "nhan-gd", style: `background:${mauGd(x.giai_doan_id)}` }, tenGd(x.giai_doan_id))),
        h("td", {}, x.phu_trach_id ? tenNguoi(x.phu_trach_id) : "—"), h("td", {}, ngay(x.tao_luc)))))))
      : h("div", { class: "trong" }, "Chưa có khách nào do khách này giới thiệu."),
    d.so_khong_xem ? h("div", { class: "nho" }, `Còn ${d.so_khong_xem} khách khác do khách này giới thiệu nhưng không thuộc phạm vi bạn được xem.`) : null);
}

function tabKenh(k) {
  const kenh = h("select", {}, Object.entries(TEN_KENH).map(([v, t]) => h("option", { value: v }, t))), ma = h("input", { placeholder: "Mã / ID trên kênh" }), ten = h("input", { placeholder: "Tên hiển thị" });
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("p", { class: "nho", style: "margin:0" }, "Mã khách trên Facebook / Zalo / TikTok / Shopee… Sau này nối Pancake sẽ tự gắn lịch sử chat vào đúng khách theo mã này."),
    k.kenh.length ? h("table", { class: "bang" }, h("tbody", {}, k.kenh.map((m) => h("tr", {}, h("td", {}, TEN_KENH[m.kenh] || m.kenh), h("td", {}, m.ma), h("td", {}, m.ten_hien_thi || ""))))) : h("div", { class: "nho" }, "Chưa có mã kênh."),
    k.sua_duoc ? h("div", { class: "hang", style: "display:flex;gap:8px;flex-wrap:wrap" }, kenh, ma, ten, h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("POST", `/api/khach/${k.id}/kenh`, { kenh: kenh.value, ma: ma.value, ten_hien_thi: ten.value })); thongBao("Đã thêm"); chay(); } }, "Thêm")) : null);
}

const TEN_HD = { tao: "Tạo khách", sua: "Sửa thông tin", doi_giai_doan: "Đổi mối quan hệ", doi_phu_trach: "Đổi người phụ trách", them_lien_quan: "Thêm người liên quan", bo_lien_quan: "Bỏ người liên quan", them_kenh: "Thêm mã kênh", hoan_tac_hang_loat: "Hoàn tác hàng loạt", xoa: "Xoá", khoi_phuc: "Khôi phục", gop: "Gộp khách", ghim_trao_doi: "Ghim trao đổi", bo_ghim_trao_doi: "Bỏ ghim trao đổi" };
const TEN_TRUONG = { ten: "Tên", sdt: "SĐT", sdt_phu: "SĐT khác", email: "Email", dia_chi: "Địa chỉ", tinh: "Tỉnh", loai_khach: "Loại khách", nhom_id: "Nhóm khách hàng", nguon_id: "Nguồn đầu tiên", nguon_ids: "Nguồn", ghi_chu: "Ghi chú", trang_thai: "Trạng thái", giai_doan_id: "Mối quan hệ", phu_trach_id: "Người phụ trách", truong_rieng: "Trường riêng",
  gioi_tinh: "Giới tính", ngay_sinh: "Sinh nhật / Ngày thành lập", ma_so_thue: "Mã số thuế", quoc_gia: "Quốc gia", quan_huyen: "Quận/Huyện", phuong_xa: "Phường/Xã", mo_hinh_id: "Mô hình hoạt động", gioi_thieu_khach_id: "Khách giới thiệu", gioi_thieu_nguoi_id: "Người dùng giới thiệu", lien_he: "Người liên hệ", trao_doi_id: "Trao đổi số", noi_dung: "Nội dung" };
function moTaGiaTri(f, v) {
  if (v === null || v === undefined || v === "") return "—";
  if (f === "giai_doan_id") return tenGd(v); if (f === "phu_trach_id" || f === "nguoi_dung_id") return tenNguoi(v);
  if (f === "nguon_ids") return v.map(tenNguon).join(", "); if (f === "mo_hinh_id") return tenMoHinh(v); if (f === "gioi_thieu_nguoi_id") return tenNguoi(v);
  if (f === "gioi_tinh") return GT[v] || v; if (f === "lien_he") return v.map((x) => [x.ten, x.sdt].filter(Boolean).join(" ")).join("; ") || "—";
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

// 05/12/2026 Lượt 1D: gộp khách — bước 1 chọn hồ sơ trùng, bước 2 bảng so sánh từng ô, chọn giữ bên nào.
async function gopKhach(k) {
  const o = h("input", { placeholder: "Mã khách (KH/…) hoặc SĐT của hồ sơ trùng" }), kq = h("div");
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
  const ok = await hop(`Gộp hồ sơ trùng vào ${k.ma_kh} (${k.ten})`, [h("p", { class: "nho", style: "margin:0" }, "Bước 1: tìm hồ sơ trùng. Bước 2: so sánh từng ô và chọn giữ bên nào."), o, kq],
    [{ ten: "Tiếp: so sánh", lam: () => { if (!bo) { thongBao("Chọn hồ sơ cần gộp", true); return false; } } }]);
  if (!ok || !bo) return;
  const b = await thu(() => api("GET", "/api/khach/" + bo.id));
  await hopSoSanhGop(k, b);
}

function oGop(k) {
  const gt = (v) => v === null || v === undefined || v === "" ? "" : v;
  const ds = [
    ["ten", tenTr("ten", "Tên khách hàng"), (x) => x.ten], ["sdt", tenTr("sdt", "SĐT"), (x) => x.sdt], ["sdt_phu", tenTr("sdt_phu", "Số ĐT khác"), (x) => x.sdt_phu],
    ["email", tenTr("email", "Email"), (x) => x.email], ["dia_chi", tenTr("dia_chi", "Địa chỉ"), (x) => x.dia_chi], ["phuong_xa", tenTr("phuong_xa", "Phường/Xã"), (x) => x.phuong_xa],
    ["quan_huyen", tenTr("quan_huyen", "Quận/Huyện"), (x) => x.quan_huyen], ["tinh", tenTr("tinh", "Tỉnh/TP"), (x) => x.tinh], ["quoc_gia", tenTr("quoc_gia", "Quốc gia"), (x) => x.quoc_gia],
    ["ma_so_thue", tenTr("ma_so_thue", "Mã số thuế"), (x) => x.ma_so_thue], ["gioi_tinh", tenTr("gioi_tinh", "Giới tính"), (x) => x.gioi_tinh ? GT[x.gioi_tinh] : ""],
    ["ngay_sinh", tenTr("ngay_sinh", "Sinh nhật"), (x) => x.ngay_sinh ? x.ngay_sinh.split("-").reverse().join("/") : ""],
    ["nhom_id", tenTr("nhom_id", "Nhóm khách hàng"), (x) => x.nhom_id ? tenNhom(x.nhom_id) : ""], ["mo_hinh_id", tenTr("mo_hinh_id", "Mô hình hoạt động"), (x) => tenMoHinhDs(x.mo_hinh_id)],
    ["giai_doan_id", "Mối quan hệ", (x) => x.trang_thai === "cho" ? "" : tenGd(x.giai_doan_id)], ["phu_trach_id", "Người phụ trách", (x) => x.phu_trach_id ? tenNguoi(x.phu_trach_id) : ""],
    ["gioi_thieu", tenTr("gioi_thieu", "Người giới thiệu"), (x) => x.gioi_thieu_khach ? `${x.gioi_thieu_khach.ma_kh} ${x.gioi_thieu_khach.ten || ""}` : x.gioi_thieu_nguoi_id ? tenNguoi(x.gioi_thieu_nguoi_id) : ""],
    ["ghi_chu", tenTr("ghi_chu", "Ghi chú"), (x) => x.ghi_chu],
  ].filter(([m]) => !anTr(m) || m === "ten");
  for (const t of dangDung(S.ch.truong_rieng)) {
    if (t.kieu === "nhan") continue;
    ds.push(["tr:" + t.ma, t.ten, (x) => { const v = (x.truong_rieng || {})[t.ma]; return v === undefined || v === null ? "" : t.kieu === "hop_tich" ? (v ? "✓" : "") : Array.isArray(v) ? v.join(", ") : String(v); }]);
  }
  return ds.map(([m, ten, lay]) => [m, ten, (x) => gt(lay(x))]);
}

async function hopSoSanhGop(giu, bo) {
  const chonO = {};
  const hang = oGop().map(([m, ten, lay]) => {
    const a = lay(giu), b = lay(bo);
    if (String(a) === String(b)) return h("tr", { class: "giong" }, h("td", {}, ten), h("td", { colspan: 2 }, a || h("span", { class: "nho" }, "— (cả 2 trống)")));
    chonO[m] = a !== "" || b === "" ? "giu" : "bo";  // mặc định: giữ giá trị khách này; ô trống thì lấy bên kia
    const o = (ben, v) => h("td", {}, h("label", { class: "o-chon-gop" }, h("input", { type: "radio", name: "gop_" + m, checked: chonO[m] === ben, onchange: () => { chonO[m] = ben; } }),
      v !== "" ? v : h("span", { class: "nho" }, "(trống)")));
    return h("tr", { class: "khac" }, h("td", {}, ten), o("giu", a), o("bo", b));
  });
  const ok = await hop(`So sánh và gộp: giữ ${giu.ma_kh}, bỏ ${bo.ma_kh}`, [
    h("p", { class: "nho", style: "margin:0" }, "Ô khác nhau được tô màu — chọn giá trị muốn giữ. Trao đổi, người liên hệ, mã kênh, người liên quan, nguồn của cả 2 hồ sơ đều được gộp về khách giữ lại. Hồ sơ bị gộp vào Thùng rác."),
    h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-gop" },
      h("thead", {}, h("tr", {}, h("th", {}, "Ô"), h("th", {}, `Giữ lại: ${giu.ma_kh}`), h("th", {}, `Bị gộp: ${bo.ma_kh}`))), h("tbody", {}, hang)))],
    [{ ten: "Gộp", lam: async () => {
      if (!(await xacNhan(`Gộp ${bo.ma_kh} (${bo.ten}) vào ${giu.ma_kh}? Hồ sơ ${bo.ma_kh} sẽ vào Thùng rác.`))) return false;
      await thu(() => api("POST", `/api/khach/${giu.id}/gop`, { bo_id: bo.id, chon: chonO }));
    } }]);
  if (ok) { thongBao("Đã gộp"); chay(); }
}

// ---------------------------------------------------------------- công việc
// 06/12/2026 Lượt 2A: danh sách việc (Tất cả / Của tôi), form thêm / sửa 2 cột (trang riêng), trang xem việc, tab Công việc ở trang khách.
// Timeline / Dashboard đủ bộ lọc ở 2C; trạng thái, sao, trao đổi ở 2B.
const MUC_DO_CV = { khan_cap: ["Khẩn cấp", "#dc2626"], cao: ["Cao", "#d97706"], trung_binh: ["Trung bình", "#2563eb"], thap: ["Thấp", "#64748b"] };
const TT_CV = { moi: ["Mới giao", "#2563eb"], dang_lam: ["Đang thực hiện", "#0f766e"], cho_xac_nhan: ["Chờ xác nhận", "#7c3aed"], xong: ["Đã hoàn thành", "#16a34a"], huy: ["Huỷ", "#64748b"] };
const MAU_CV = ["#0f766e", "#2563eb", "#7c3aed", "#db2777", "#dc2626", "#d97706", "#64748b"];
const loaiCv = (id) => timTheoId(S.ch.loai_cong_viec, id);
// Ô "datetime-local" không có múi giờ: máy chủ hiểu là giờ Việt Nam. Đổi giờ UTC máy chủ trả về -> giờ VN để điền vào ô.
const gioVN = (iso) => iso ? new Date(new Date(iso).getTime() + 7 * 3600e3).toISOString().slice(0, 16) : "";
const nhanTtCv = (v) => v.cham ? h("span", { class: "nhan-gd", style: "background:#dc2626" }, "Chậm tiến độ")
  : h("span", { class: "nhan-gd", style: `background:${(TT_CV[v.trang_thai] || ["", "#64748b"])[1]}` }, (TT_CV[v.trang_thai] || [v.trang_thai])[0]);
const nhanMucDo = (m) => h("span", { class: "muc-do", style: `color:${(MUC_DO_CV[m] || ["", "#64748b"])[1]}` }, "● " + (MUC_DO_CV[m] || [m])[0]);
const nhanLoaiCv = (id) => { const l = loaiCv(id); return l ? h("span", { class: "nhan-loai", style: `border-color:${l.mau};color:${l.mau}` }, l.ten) : null; };
const gioPhut = (iso) => new Date(iso).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
const thoiGianCv = (v) => ngay(v.bat_dau) === ngay(v.ket_thuc) ? `${gioPhut(v.bat_dau)} → ${gioPhut(v.ket_thuc)} ${ngay(v.bat_dau)}` : `${ngayGio(v.bat_dau)} → ${ngayGio(v.ket_thuc)}`;
const tabViec = (dang) => [["Tổng quan", "#/cong-viec/tong-quan", dang === "tong_quan"], ["Timeline", "#/cong-viec", dang === "timeline"], ["Lịch hẹn", "#/cong-viec/lich", dang === "lich"],
  co("du_an") ? ["Dự án", "#/du-an", dang === "du_an"] : null, ["Đi tuyến", "#/cong-viec/di-tuyen", dang === "di_tuyen"]].filter(Boolean);
// 2E: dấu ★ việc quan trọng + tên dự án ở dòng việc (dự án không được xem -> chỉ mã).
const sao_qt = (v) => v.quan_trong ? h("span", { class: "dau-qt", title: "Công việc quan trọng" }, "★") : null;
const tenDaCv = (v) => v.du_an ? (v.du_an.ten || v.du_an.ma) : "";

function bangViec(ds) {
  return h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-viec" },
    h("thead", {}, h("tr", {}, ["Mã", "Công việc", "Người thực hiện", "Mức độ", "Thời gian thực hiện", "Trạng thái"].map((t) => h("th", {}, t)))),
    h("tbody", {}, ds.map((v) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/cong-viec/" + v.id) },
      h("td", { class: "nho" }, v.ma),
      h("td", { class: "o-ten-viec" }, h("span", { class: "cham-mau", style: `background:${v.mau || "transparent"}` }), sao_qt(v), h("b", {}, v.ten), " ", nhanLoaiCv(v.loai_id)),
      h("td", {}, tenNguoi(v.nguoi_lam_id)), h("td", {}, nhanMucDo(v.muc_do)),
      h("td", { class: v.cham ? "chu-do" : "" }, thoiGianCv(v)), h("td", {}, nhanTtCv(v)))))));
}

// ---------- Timeline (06/12/2026 Lượt 2C): nhóm Hôm nay / Quá hạn / Sắp tới / Hoàn thành + bộ lọc đầy đủ.
const NHOM_CV = [["hom_nay", "Hôm nay"], ["qua_han", "Quá hạn"], ["sap_toi", "Sắp tới"], ["hoan_thanh", "Hoàn thành"]];
const TRUONG_TG_CV = [["thuc_hien", "Thời gian thực hiện"], ["ket_thuc", "Hạn kết thúc"], ["tao", "Ngày tạo"], ["xong", "Ngày hoàn thành"]];
const locCv = () => (S.locCv = S.locCv || { cua_toi: false });
const thamLocCv = (L, them) => { const t = new URLSearchParams(); for (const [k, v] of Object.entries(Object.assign({}, L, them || {}))) if (v !== "" && v !== null && v !== undefined && v !== false) t.set(k, v); return t; };
// Chữ mô tả từng bộ lọc đang bật (hiện thành thẻ, bấm × để bỏ).
function moTaLocCv(L) {
  const ra = [];
  const ten = (ds, id) => (timTheoId(ds, +id) || {}).ten || (timTheoId(ds, +id) || {}).ho_ten || id;
  if (L.tg) ra.push(["tg", `${(TRUONG_TG_CV.find((x) => x[0] === (L.tg_truong || "thuc_hien")) || [])[1]}: ${L.tg === "khoang" ? `${L.tu || "…"} → ${L.den || "…"}` : (THOI_GIAN.find((x) => x[0] === L.tg) || [])[1]}`]);
  if (L.ma) ra.push(["ma", "Mã: " + L.ma]);
  if (L.loai_id) ra.push(["loai_id", "Loại: " + ten(S.ch.loai_cong_viec, L.loai_id)]);
  if (L.nguoi_giao_id) ra.push(["nguoi_giao_id", "Người giao: " + tenNguoi(+L.nguoi_giao_id)]);
  if (L.bo_phan_id) ra.push(["bo_phan_id", "Phòng: " + tenPhong(+L.bo_phan_id)]);
  if (L.nguoi_lam_id) ra.push(["nguoi_lam_id", "Người làm: " + tenNguoi(+L.nguoi_lam_id)]);
  if (L.muc_do) ra.push(["muc_do", "Mức độ: " + MUC_DO_CV[L.muc_do][0]]);
  if (L.sao) ra.push(["sao", L.sao + " sao"]);
  if (L.trang_thai) ra.push(["trang_thai", L.trang_thai === "cham" ? "Chậm tiến độ" : TT_CV[L.trang_thai][0]]);
  if (L.khach_q) ra.push(["khach_q", "Khách: " + L.khach_q]);
  if (L.khach_nhom_id) ra.push(["khach_nhom_id", "Nhóm khách: " + tenNhom(+L.khach_nhom_id)]);
  if (L.khach_giai_doan_id) ra.push(["khach_giai_doan_id", "MQH: " + tenGd(+L.khach_giai_doan_id)]);
  if (L.khach_nguon_id) ra.push(["khach_nguon_id", "Nguồn: " + tenNguon(+L.khach_nguon_id)]);
  if (L.du_an_id) ra.push(["du_an_id", "Dự án: " + ((S.duAnGon || []).find((x) => x.id === +L.du_an_id) || { ten: "#" + L.du_an_id }).ten]);
  if (L.quan_trong) ra.push(["quan_trong", "★ Quan trọng"]);
  return ra;
}
const BO_LOC_CV = ["tg", "tg_truong", "tu", "den", "ma", "loai_id", "nguoi_giao_id", "bo_phan_id", "nguoi_lam_id", "muc_do", "sao", "trang_thai", "khach_q", "khach_nhom_id", "khach_giai_doan_id", "khach_nguon_id", "du_an_id", "quan_trong"];
// 2E: danh sách dự án gọn (cho bộ lọc / ô chọn) — tải lại mỗi lần mở.
const napDuAnGon = async () => (S.duAnGon = co("du_an") ? await api("GET", "/api/du-an?gon=true").catch(() => []) : []);
async function boLocCv(L, xong) {
  await napDuAnGon();
  const sel = (ds, gt, rong, ten) => chon(ds, gt, rong, ten);
  const o = {
    tg_truong: h("select", {}, TRUONG_TG_CV.map(([v, t]) => h("option", { value: v, selected: (L.tg_truong || "thuc_hien") === v }, t))),
    tg: h("select", {}, THOI_GIAN.map(([v, t]) => h("option", { value: v, selected: (L.tg || "") === v }, t))),
    tu: h("input", { type: "date", value: L.tu || "" }), den: h("input", { type: "date", value: L.den || "" }),
    ma: h("input", { value: L.ma || "", placeholder: "CV/2026/…" }),
    loai_id: sel(S.ch.loai_cong_viec || [], L.loai_id, "Tất cả"),
    nguoi_giao_id: sel(S.ch.nguoi_dung, L.nguoi_giao_id, "Tất cả"), nguoi_lam_id: sel(S.ch.nguoi_dung, L.nguoi_lam_id, "Tất cả"),
    bo_phan_id: chonCay(S.ch.bo_phan || [], L.bo_phan_id, "Tất cả"),
    muc_do: h("select", {}, h("option", { value: "" }, "Tất cả"), Object.entries(MUC_DO_CV).map(([v, [t]]) => h("option", { value: v, selected: L.muc_do === v }, t))),
    sao: h("select", {}, h("option", { value: "" }, "Tất cả"), [5, 4, 3, 2, 1].map((n) => h("option", { value: n, selected: +L.sao === n }, "★".repeat(n)))),
    trang_thai: h("select", {}, h("option", { value: "" }, "Tất cả"), Object.entries(TT_CV).map(([v, [t]]) => h("option", { value: v, selected: L.trang_thai === v }, t)),
      h("option", { value: "cham", selected: L.trang_thai === "cham" }, "Chậm tiến độ")),
    du_an_id: chon(S.duAnGon, L.du_an_id, "Tất cả", (x) => (x.rieng_tu ? "🔒 " : "") + x.ten),
    quan_trong: h("input", { type: "checkbox", checked: !!L.quan_trong }),
  };
  const coKhach = co("khach_hang");
  if (coKhach) Object.assign(o, { khach_q: h("input", { value: L.khach_q || "", placeholder: "Tên / SĐT / mã khách" }),
    khach_nhom_id: sel(S.ch.nhom, L.khach_nhom_id, "Tất cả"), khach_giai_doan_id: sel(S.ch.giai_doan, L.khach_giai_doan_id, "Tất cả"),
    khach_nguon_id: chonCay(S.ch.nguon, L.khach_nguon_id, "Tất cả") });
  const khoang = h("div", { class: "hang-2" }, o.tu, o.den);
  const veKhoang = () => { khoang.style.display = o.tg.value === "khoang" ? "" : "none"; };
  o.tg.onchange = veKhoang; veKhoang();
  const nhan = (t, e, rong) => h("label", { class: rong ? "rong" : "" }, t, e);
  return hop("Bộ lọc công việc", h("div", { class: "luoi-form" },
    nhan("Lọc thời gian theo", o.tg_truong), nhan("Khoảng", o.tg), h("div", { class: "rong" }, khoang),
    nhan("Mã công việc", o.ma), nhan("Loại công việc", o.loai_id), nhan("Người giao", o.nguoi_giao_id), nhan("Phòng ban (người làm)", o.bo_phan_id),
    nhan("Người thực hiện", o.nguoi_lam_id), nhan("Mức độ", o.muc_do), nhan("Đánh giá", o.sao), nhan("Trạng thái", o.trang_thai),
    co("du_an") ? nhan("Dự án", o.du_an_id) : null, h("label", { class: "o-check" }, o.quan_trong, " Chỉ việc ★ quan trọng"),
    coKhach ? [h("div", { class: "rong tieu-de-khoi", style: "margin-top:6px" }, "Theo khách hàng liên quan"), nhan("Khách", o.khach_q),
      nhan("Nhóm khách", o.khach_nhom_id), nhan("Mối quan hệ", o.khach_giai_doan_id), nhan("Nguồn", o.khach_nguon_id)] : null),
    [{ ten: "Áp dụng", lam: () => {
      for (const k of BO_LOC_CV) L[k] = !o[k] ? "" : o[k].type === "checkbox" ? (o[k].checked ? "true" : "") : o[k].value.trim();
      if (L.tg !== "khoang") { L.tu = ""; L.den = ""; }
      if (!L.tg) L.tg_truong = "";
      xong();
    } }]);
}

function tienDoCv(v) {
  const mau = v.cham ? "#dc2626" : v.trang_thai === "xong" ? "#16a34a" : "#0f766e";
  return h("div", { class: "tien-do" }, h("div", { class: "nho", style: v.cham ? "color:#dc2626;font-weight:600" : "" },
    v.cham ? "Chậm tiến độ" : (TT_CV[v.trang_thai] || [v.trang_thai])[0], v.so_con ? ` · ${v.so_con_xong}/${v.so_con} việc con` : "", ` · ${v.tien_do}%`),
    h("div", { class: "thanh-ht" }, h("div", { style: `width:${Math.max(v.tien_do, 3)}%;background:${mau}` })));
}
function bangTimeline(ds) {
  return h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-viec" },
    h("thead", {}, h("tr", {}, ["Công việc", "Mức độ", "Thời gian", "Tiến độ"].map((t) => h("th", {}, t)))),
    h("tbody", {}, ds.map((v) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/cong-viec/" + v.id) },
      h("td", { class: "o-ten-viec" }, h("div", {}, h("span", { class: "cham-mau", style: `background:${v.mau || "transparent"}` }), sao_qt(v), h("b", {}, v.ten), " ", nhanLoaiCv(v.loai_id)),
        h("div", { class: "nho dong-phu-viec" }, `${v.ma} · ${tenNguoi(v.nguoi_lam_id)}`, v.du_an ? ` · 📁 ${tenDaCv(v)}` : "", v.so_trao_doi ? ` · 💬 ${v.so_trao_doi}` : "")),
      h("td", {}, nhanMucDo(v.muc_do)), h("td", { class: v.cham ? "chu-do" : "" }, thoiGianCv(v)), h("td", { style: "min-width:170px" }, tienDoCv(v)))))));
}

function thanhLocCv(L, ve, doiCuaToi) {
  const tim = h("input", { type: "search", placeholder: "Tìm tên / mã công việc…", value: L.q || "" });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); ve(true); }, 400); };
  const dang = moTaLocCv(L);
  return [h("div", { class: "thanh-loc" }, tim,
    h("div", { class: "chip-gd", style: "margin:0;padding:0" },
      h("button", { class: L.cua_toi ? "" : "dang", onclick: () => doiCuaToi(false) }, "Tất cả"),
      h("button", { class: L.cua_toi ? "dang" : "", onclick: () => doiCuaToi(true) }, "Của tôi")),
    h("button", { class: "nut", onclick: () => boLocCv(L, () => ve()) }, "Bộ lọc" + (dang.length ? ` (${dang.length})` : "")),
    h("span", { style: "flex:1" }),
    co("cong_viec", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/cong-viec/them") }, "+ Thêm công việc") : null),
    dang.length ? h("div", { class: "chip-ds", style: "margin-bottom:10px" }, dang.map(([k, t]) => h("span", { class: "chip" }, t,
      h("button", { type: "button", title: "Bỏ lọc này", onclick: () => { L[k] = ""; if (k === "tg") { L.tu = L.den = L.tg_truong = ""; } ve(); } }, "×"))),
      h("button", { class: "nut", onclick: () => { for (const k of BO_LOC_CV) L[k] = ""; ve(); } }, "Bỏ lọc")) : null];
}

async function trangTimeline(cuaToi) {
  if (!co("cong_viec")) { khung("viec", "Công việc", [], h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được dùng phần Công việc.")); return; }
  const L = locCv();
  L.cua_toi = !!cuaToi;  // địa chỉ trang quyết định: #/cong-viec = Tất cả, #/cong-viec/cua-toi = Của tôi
  const d = await thu(() => api("GET", "/api/cong-viec/timeline?" + thamLocCv(L)));
  const veLai = (giuTim) => chay().then(() => { if (giuTim) { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } } });
  const tong = NHOM_CV.reduce((a, [k]) => a + d.dem[k], 0);
  khung("viec", "Công việc", tabViec("timeline"), [
    thanhLocCv(L, veLai, (b) => dieuHuong(b ? "#/cong-viec/cua-toi" : "#/cong-viec")),
    NHOM_CV.map(([k, ten]) => h("section", { class: "the nhom-viec nhom-" + k },
      h("div", { class: "dau-nhom-viec" }, h("b", {}, ten), h("span", { class: "so-nhom" }, d.dem[k]),
        d.dem[k] > d.nhom[k].length ? h("a", { href: "#/cong-viec/nhom/" + k, style: "margin-left:auto" }, `Xem tất cả ${d.dem[k]} ›`) : null),
      d.nhom[k].length ? bangTimeline(d.nhom[k]) : h("div", { class: "trong nho", style: "padding:10px 14px" }, "Không có."))),
    d.dem.huy ? h("p", { class: "nho" }, `Có ${d.dem.huy} công việc đã huỷ khớp bộ lọc — `, h("a", { href: "#", onclick: (e) => { e.preventDefault(); L.trang_thai = "huy"; dieuHuong("#/cong-viec/nhom/tat-ca"); } }, "xem")) : null,
    !tong && !d.dem.huy ? h("p", { class: "nho" }, moTaLocCv(L).length || L.q ? "Không có công việc khớp bộ lọc." : "Chưa có công việc. Bấm \"+ Thêm công việc\" để bắt đầu.") : null]);
}

async function trangNhomViec(nhom) {
  const L = locCv();
  const ten = (NHOM_CV.find((x) => x[0] === nhom) || [null, "Tất cả công việc"])[1];
  L.trang = L.trangNhom === nhom ? L.trang || 1 : 1; L.trangNhom = nhom;
  const t = thamLocCv(L, { trangNhom: "", trang: L.trang, so_dong: 50, nhom: nhom === "tat-ca" ? "" : nhom });
  const d = await thu(() => api("GET", "/api/cong-viec?" + t));
  const soTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  khung("viec", "Công việc", tabViec("timeline"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: L.cua_toi ? "#/cong-viec/cua-toi" : "#/cong-viec" }, "‹ Timeline")),
    thanhLocCv(L, () => { L.trang = 1; chay(); }, (b) => { L.cua_toi = b; L.trang = 1; chay(); }),
    h("section", { class: "the nhom-viec nhom-" + nhom }, h("div", { class: "dau-nhom-viec" }, h("b", {}, ten), h("span", { class: "so-nhom" }, d.tong)),
      d.viec.length ? bangTimeline(d.viec) : h("div", { class: "trong nho", style: "padding:10px 14px" }, "Không có.")),
    soTrang > 1 ? h("div", { class: "chan-bang" }, h("span", {}),
      h("div", { style: "display:flex;gap:6px;align-items:center" },
        h("button", { class: "nut", disabled: d.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹ Trước"), h("span", {}, `${d.trang} / ${soTrang}`),
        h("button", { class: "nut", disabled: d.trang >= soTrang, onclick: () => { L.trang++; chay(); } }, "Sau ›"))) : null]);
}

// ---------- Tổng quan (Dashboard) công việc
async function trangTongQuanViec() {
  if (!co("cong_viec")) { khung("viec", "Công việc", [], h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được dùng phần Công việc.")); return; }
  const d = await thu(() => api("GET", "/api/cong-viec/tong-quan"));
  const L = locCv();
  const den = (them) => { for (const k of BO_LOC_CV) L[k] = ""; L.q = ""; Object.assign(L, them); };
  const o = (so, ten, mau, bam) => h("button", { class: "o-so", style: `--mau:${mau}`, onclick: bam }, h("b", {}, so), h("span", {}, ten));
  const so = h("div", { class: "bon-so" },
    o(d.so.dang_mo, "Đang mở", "#2563eb", () => { den({ cua_toi: false }); dieuHuong("#/cong-viec"); }),
    o(d.so.qua_han, "Quá hạn", "#dc2626", () => { den({ cua_toi: false }); dieuHuong("#/cong-viec/nhom/qua_han"); }),
    o(d.so.cho_toi_xac_nhan, "Chờ tôi xác nhận", "#7c3aed", () => { den({ cua_toi: false, trang_thai: "cho_xac_nhan", nguoi_giao_id: String(S.toi.id) }); dieuHuong("#/cong-viec/nhom/tat-ca"); }),
    o(d.so.xong_7_ngay, "Hoàn thành 7 ngày", "#16a34a", () => { den({ cua_toi: false, tg: "khoang", tg_truong: "xong", tu: new Date(Date.now() - 6 * 864e5).toISOString().slice(0, 10), den: "" }); dieuHuong("#/cong-viec/nhom/hoan_thanh"); }));
  const tenNhomTq = { hom_nay: "Hôm nay", qua_han: "Chậm tiến độ", sap_toi: "Sắp tới (7 ngày)", hoan_thanh: "Hoàn thành (7 ngày)" };
  const cuaToi = h("div", { class: "luoi-tq" }, NHOM_CV.map(([k]) => h("section", { class: "the nhom-viec nhom-" + k },
    h("div", { class: "dau-nhom-viec" }, h("b", {}, tenNhomTq[k]), h("span", { class: "so-nhom" }, d.cua_toi[k].dem),
      d.cua_toi[k].dem > d.cua_toi[k].viec.length ? h("a", { href: "#", style: "margin-left:auto", onclick: (e) => { e.preventDefault(); den({ cua_toi: true }); dieuHuong("#/cong-viec/nhom/" + k); } }, "Xem tất cả ›") : null),
    d.cua_toi[k].viec.length ? h("div", { class: "ds-viec-gon" }, d.cua_toi[k].viec.map((v) => h("a", { href: "#/cong-viec/" + v.id, class: "viec-gon" },
      h("span", { class: "cham-mau", style: `background:${v.mau || "var(--vien)"}` }), h("span", { class: "ten" }, v.ten),
      h("span", { class: "nho" + (v.cham ? " chu-do" : "") }, k === "hoan_thanh" ? ngay(v.xong_luc) : thoiGianCv(v)))))
      : h("div", { class: "trong nho", style: "padding:10px 14px" }, "Không có."))));
  const thu7 = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
  const lich = h("div", { class: "lich-7" }, d.lich.map((ng, i) => { const dt = new Date(ng.ngay + "T00:00:00");
    return h("div", { class: "ngay-lich" + (i === 0 ? " hom-nay" : "") }, h("div", { class: "dau-ngay" }, h("b", {}, i === 0 ? "Hôm nay" : thu7[dt.getDay()]), h("span", { class: "nho" }, ng.ngay.slice(8, 10) + "/" + ng.ngay.slice(5, 7))),
      ng.viec.length ? ng.viec.map((v) => h("a", { href: "#/cong-viec/" + v.id, class: "viec-lich" + (v.cham ? " cham" : "") + (v.trang_thai === "xong" ? " xong" : ""), style: v.mau ? `border-left-color:${v.mau}` : "" },
        h("span", { class: "nho" }, gioPhut(v.bat_dau)), " ", v.ten)) : h("div", { class: "nho", style: "padding:4px" }, "—")); }));
  khung("viec", "Công việc", tabViec("tong_quan"), [
    h("div", { class: "thanh-loc" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, "Công việc của tôi"),
      co("du_an", "them") ? h("button", { class: "nut", onclick: () => dieuHuong("#/du-an/them") }, "+ Thêm dự án") : null,
      co("cong_viec", "them") ? h("button", { class: "nut", onclick: () => dieuHuong("#/cong-viec/quy-trinh") }, "+ Theo quy trình mẫu") : null,
      co("cong_viec", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/cong-viec/them") }, "+ Thêm công việc") : null),
    cuaToi,
    h("section", { class: "the nhom-viec nhom-quan-trong", style: "margin-top:12px" },
      h("div", { class: "dau-nhom-viec" }, h("b", {}, "★ Công việc quan trọng"), h("span", { class: "so-nhom" }, d.quan_trong.dem),
        d.quan_trong.dem > d.quan_trong.viec.length ? h("a", { href: "#", style: "margin-left:auto", onclick: (e) => { e.preventDefault(); den({ cua_toi: true, quan_trong: "true" }); dieuHuong("#/cong-viec/nhom/tat-ca"); } }, "Xem tất cả ›") : null),
      d.quan_trong.viec.length ? h("div", { class: "ds-viec-gon" }, d.quan_trong.viec.map((v) => h("a", { href: "#/cong-viec/" + v.id, class: "viec-gon" },
        h("span", { class: "cham-mau", style: `background:${v.mau || "var(--vien)"}` }), h("span", { class: "ten" }, v.ten),
        h("span", { class: "nho" + (v.cham ? " chu-do" : "") }, thoiGianCv(v)))))
        : h("div", { class: "trong nho", style: "padding:10px 14px" }, "Chưa có. Mở công việc → bấm ☆ để đánh dấu quan trọng.")),
    h("h3", { class: "tieu-de-tq" }, "Thống kê (công việc bạn được xem)"), so,
    h("h3", { class: "tieu-de-tq" }, "Lịch 7 ngày của tôi"), lich]);
}

// ---------- Dự án (06/12/2026 Lượt 2E): thư mục → dự án → công việc. Dự án riêng tư chỉ người phụ trách / tham gia / người tạo
// (và người có quyền Xem tất cả) thấy. Tiến độ dự án = số việc xong / số việc (không tính việc huỷ).
const locDa = () => (S.locDa = S.locDa || { q: "", thu_muc_id: "" });
const khoangDa = (da) => da.bat_dau || da.ket_thuc ? `${da.bat_dau ? dmy(da.bat_dau) : "…"} → ${da.ket_thuc ? dmy(da.ket_thuc) : "…"}` : "Chưa đặt thời gian";
function thanhTienDoDa(tk) {
  return h("div", { class: "tien-do" }, h("div", { class: "nho so-da" },
    h("span", {}, `${tk.xong}/${tk.tong - tk.huy} việc xong · ${tk.tien_do}%`),
    tk.qua_han ? h("span", { class: "chu-do" }, `${tk.qua_han} việc quá hạn`) : null),
    h("div", { class: "thanh-ht" }, h("div", { style: `width:${Math.max(tk.tien_do, 3)}%;background:${tk.qua_han ? "#dc2626" : tk.tien_do === 100 ? "#16a34a" : "#0f766e"}` })));
}

async function hopThuMucDa(tm) {
  const o = h("input", { value: tm ? tm.ten : "", maxlength: 120, placeholder: "Vd: Lắp đặt tiệm 2026" });
  return hop(tm ? "Đổi tên thư mục" : "Thêm thư mục dự án", h("label", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Tên thư mục"), o),
    [{ ten: "Lưu", lam: async () => {
      const r = await thu(() => tm ? api("PUT", "/api/thu-muc-du-an/" + tm.id, { ten: o.value }) : api("POST", "/api/thu-muc-du-an", { ten: o.value }));
      thongBao("Đã lưu"); return r;
    } }]);
}

async function trangDsDuAn() {
  if (!co("du_an")) { khung("viec", "Công việc", tabViec(""), h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được dùng phần Dự án.")); return; }
  const L = locDa();
  const d = await thu(() => api("GET", "/api/du-an?" + new URLSearchParams({ q: L.q, thu_muc_id: L.thu_muc_id })));
  const tmDang = d.thu_muc.find((t) => String(t.id) === L.thu_muc_id);
  if (L.thu_muc_id && L.thu_muc_id !== "0" && !tmDang) { L.thu_muc_id = ""; return chay(); }
  const tim = h("input", { type: "search", placeholder: "Tìm tên / mã dự án…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const chonTm = (id) => { L.thu_muc_id = id; chay(); };
  const nutTm = (id, ten) => h("button", { class: L.thu_muc_id === id ? "dang" : "", onclick: () => chonTm(id) }, ten);
  const tenTm = (id) => (d.thu_muc.find((t) => t.id === id) || {}).ten;
  khung("viec", "Công việc", tabViec("du_an"), [
    h("div", { class: "thanh-loc" }, tim, h("span", { style: "flex:1" }),
      co("du_an", "them") ? h("button", { class: "nut", onclick: async () => { if (await hopThuMucDa(null)) chay(); } }, "+ Thư mục") : null,
      co("du_an", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/du-an/them") }, "+ Thêm dự án") : null),
    h("div", { class: "chip-gd", style: "margin-bottom:10px" }, nutTm("", "Tất cả"), d.thu_muc.map((t) => nutTm(String(t.id), "📁 " + t.ten)), nutTm("0", "Chưa xếp thư mục")),
    tmDang ? h("div", { style: "display:flex;gap:8px;margin-bottom:10px;align-items:center;flex-wrap:wrap" }, h("b", { style: "flex:1" }, "📁 " + tmDang.ten),
      co("du_an", "sua") ? h("button", { class: "nut", onclick: async () => { if (await hopThuMucDa(tmDang)) chay(); } }, "Đổi tên") : null,
      co("du_an", "xoa") ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá thư mục "${tmDang.ten}"? Các dự án trong thư mục vẫn còn, chuyển về "Chưa xếp thư mục".`))) return;
        await thu(() => api("DELETE", "/api/thu-muc-du-an/" + tmDang.id)); thongBao("Đã xoá thư mục"); L.thu_muc_id = ""; chay();
      } }, "Xoá thư mục") : null) : null,
    d.du_an.length ? h("section", { class: "the", style: "padding:0" }, d.du_an.map((da) => h("a", { class: "the-da", href: "#/du-an/" + da.id },
      h("div", { class: "dong1" }, da.rieng_tu ? h("span", { title: "Dự án riêng tư" }, "🔒") : null, h("b", {}, da.ten), h("span", { class: "nho" }, da.ma),
        da.thu_muc_id && !L.thu_muc_id ? h("span", { class: "nho" }, "📁 " + tenTm(da.thu_muc_id)) : null),
      h("div", { class: "nho" }, `Phụ trách: ${tenNguoi(da.phu_trach_id)} · ${khoangDa(da)}`),
      da.thong_ke.tong ? thanhTienDoDa(da.thong_ke) : h("div", { class: "nho" }, "Chưa có công việc."))))
      : h("div", { class: "trong" }, L.q || L.thu_muc_id ? "Không có dự án khớp." : "Chưa có dự án. Bấm \"+ Thêm dự án\" để bắt đầu."),
    d.du_an.length >= 500 ? h("p", { class: "nho" }, "Chỉ hiện 500 dự án mới nhất — gõ ô tìm để thu hẹp.") : null]);
}

async function trangFormDuAn(da) {
  const moi = !da; da = da || {};
  if (moi && !co("du_an", "them")) { dieuHuong("#/du-an"); return; }
  const tm = (await thu(() => api("GET", "/api/du-an?thu_muc_id=-1").catch(() => ({ thu_muc: [] })))).thu_muc || [];
  const nguoi = dangDung(S.ch.nguoi_dung);
  const L = locDa();
  const o = {
    ten: h("input", { value: da.ten || "", maxlength: 255, placeholder: "Vd: Lắp đặt tiệm rửa xe anh Hoà – Thủ Đức" }),
    ma: h("input", { value: da.ma || "", maxlength: 40, placeholder: "Để trống = tự sinh (DA/2026/0001)" }),
    thu_muc_id: chon(tm, moi ? (L.thu_muc_id && L.thu_muc_id !== "0" ? +L.thu_muc_id : null) : da.thu_muc_id, "— Chưa xếp thư mục —"),
    bat_dau: h("input", { type: "date", value: da.bat_dau || "" }), ket_thuc: h("input", { type: "date", value: da.ket_thuc || "" }),
    phu_trach_id: chon(nguoi.concat(da.phu_trach_id && !timTheoId(nguoi, da.phu_trach_id) ? [timTheoId(S.ch.nguoi_dung, da.phu_trach_id)].filter(Boolean) : []), da.phu_trach_id || S.toi.id),
    rieng_tu: h("input", { type: "checkbox", checked: !!da.rieng_tu }),
    mo_ta: h("textarea", { rows: 5, placeholder: "Mục tiêu, phạm vi, ghi chú…" }, da.mo_ta || ""),
  };
  const thamGia = oChonNhieu((da.tham_gia || []).map((id) => ({ id })), (x) => tenNguoi(x.id), (them) => {
    const s = chon(nguoi, "", "+ Thêm người tham gia"); s.onchange = () => { if (s.value) them({ id: +s.value }); s.value = ""; }; return s;
  });
  const nhan = (t, e, bb, ghi) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const d = { ten: o.ten.value, ma: o.ma.value.trim() || (moi ? null : da.ma), thu_muc_id: o.thu_muc_id.value ? +o.thu_muc_id.value : null,
        bat_dau: o.bat_dau.value || null, ket_thuc: o.ket_thuc.value || null, phu_trach_id: +o.phu_trach_id.value,
        rieng_tu: o.rieng_tu.checked, mo_ta: o.mo_ta.value, tham_gia: thamGia.ids() };
      if (moi && !d.ma) delete d.ma;
      const r = await thu(() => moi ? api("POST", "/api/du-an", d) : api("PUT", "/api/du-an/" + da.id, d));
      thongBao(moi ? `Đã thêm dự án ${r.ma}` : "Đã lưu");
      dieuHuong("#/du-an/" + r.id);
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  khung("viec", "Công việc", tabViec("du_an"), [
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, moi ? "Thêm dự án" : `Sửa dự án ${da.ma}`),
      h("button", { class: "nut", onclick: () => dieuHuong(moi ? "#/du-an" : "#/du-an/" + da.id) }, "Huỷ"), h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, moi ? "Thêm mới" : "Lưu")),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin dự án"),
        nhan("Tên dự án", o.ten, true),
        h("div", { class: "o-form" }, h("span", {}, "Thời gian"), h("div", { class: "hang-tg" }, o.bat_dau, h("span", {}, "→"), o.ket_thuc)),
        nhan("Mô tả", o.mo_ta)),
      h("section", { class: "the cot-form" }, h("h3", {}, "Người & phân loại"),
        nhan("Người phụ trách", o.phu_trach_id, true),
        h("div", { class: "o-form" }, h("span", {}, "Người tham gia"), thamGia.e),
        h("label", { class: "o-check" }, o.rieng_tu, " 🔒 Riêng tư — chỉ người phụ trách, người tham gia, người tạo (và quản lý được xem tất cả) thấy"),
        nhan("Thư mục", o.thu_muc_id), nhan("Mã dự án", o.ma)))]);
  o.ten.focus();
}

async function trangCtDuAn(id, tab) {
  const da = await thu(() => api("GET", "/api/du-an/" + id));
  tab = tab || "viec";
  const tk = da.thong_ke;
  const toiThamGia = da.sua_duoc || da.phu_trach_id === S.toi.id || (da.tham_gia || []).includes(S.toi.id);
  const dong = (t, gt) => [h("span", {}, t), gt instanceof Node ? gt : h("span", {}, gt === null || gt === undefined || gt === "" ? "—" : gt)];
  const trai = h("div", { class: "the ct-trai" },
    h("div", { class: "dau-da" }, h("div", { style: "flex:1;min-width:0" }, h("div", { class: "nho" }, da.ma, da.rieng_tu ? " · 🔒 Riêng tư" : ""), h("h2", {}, da.ten))),
    h("div", { class: "khoi" }, tk.tong ? thanhTienDoDa(tk) : h("span", { class: "nho" }, "Chưa có công việc trong dự án.")),
    h("div", { class: "dong-tt", style: "padding:14px" },
      dong("Người phụ trách", tenNguoi(da.phu_trach_id)),
      dong("Người tham gia", (da.tham_gia || []).map(tenNguoi).join(", ")),
      dong("Thời gian", khoangDa(da)),
      dong("Người tạo", tenNguoi(da.tao_boi_id)), dong("Ngày tạo", ngayGio(da.tao_luc))),
    h("div", { class: "khoi" }, h("div", { class: "tieu-de-khoi" }, "Mô tả"), h("div", { class: "nd-viec" }, da.mo_ta || h("span", { class: "nho" }, "(không có)"))),
    h("div", { class: "khoi", style: "display:flex;gap:8px;flex-wrap:wrap" },
      da.sua_duoc ? h("button", { class: "nut", onclick: () => dieuHuong(`#/du-an/${da.id}/sua`) }, "Sửa dự án") : null,
      da.xoa_duoc ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá dự án ${da.ma}: ${da.ten}? Các công việc trong dự án vẫn còn (chỉ bỏ gắn dự án).`))) return;
        await thu(() => api("DELETE", "/api/du-an/" + da.id)); thongBao("Đã xoá dự án"); dieuHuong("#/du-an");
      } }, "Xoá dự án") : null));
  const tabs = [["viec", `Công việc (${tk.tong})`], ["tep", `Tệp (${(da.tep || []).length})`]];
  const vung = h("div", {});
  const phai = h("div", { class: "the" }, h("nav", { class: "tab-ct" }, tabs.map(([ma, ten]) => h("a", { href: `#/du-an/${da.id}/${ma}`, class: ma === tab ? "dang" : "" }, ten))), vung);
  khung("viec", "Công việc", tabViec("du_an"), [h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/du-an" }, "‹ Danh sách dự án")), h("div", { class: "ct ct-viec" }, trai, phai)]);
  if (tab === "tep") {
    let them = null;
    if (toiThamGia) {
      const o = h("input", { type: "file", multiple: true });
      o.onchange = async () => {
        for (const f of o.files) {
          if (f.size > 10 * 1048576) { thongBao(`"${f.name}" quá 10 MB`, true); continue; }
          const fd = new FormData(); fd.append("tep", f);
          try { await thu(() => api("POST", `/api/du-an/${da.id}/tep`, fd)); } catch (_) { /* đã báo */ }
        }
        chay();
      };
      them = h("label", { class: "nut o-tai-tep" }, "+ Đính kèm tệp", o);
    }
    vung.append(h("div", { style: "padding:12px;display:grid;gap:10px" },
      h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Bản vẽ, báo giá đã duyệt, biên bản… Tối đa 10 MB / tệp, 30 tệp / dự án."), them),
      (da.tep || []).length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, da.tep.map((t) => h("tr", {},
        h("td", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); thu(() => taiTep(`/api/du-an/${da.id}/tep/${t.id}`, t.ten)); } }, "📎 " + t.ten)),
        h("td", { class: "nho" }, coTep(t.kich_thuoc)), h("td", { class: "nho" }, t.nguoi + " · " + ngayGio(t.tao_luc)),
        h("td", { style: "text-align:right" }, da.sua_duoc || t.nguoi_dung_id === S.toi.id ? h("button", { class: "nut do", onclick: async () => {
          if (!(await xacNhan(`Xoá tệp "${t.ten}"?`))) return;
          await thu(() => api("DELETE", `/api/du-an/${da.id}/tep/${t.id}`)); thongBao("Đã xoá"); chay();
        } }, "Xoá") : null)))))) : h("div", { class: "trong" }, "Chưa có tệp.")));
    return;
  }
  const d = await thu(() => api("GET", `/api/cong-viec?du_an_id=${da.id}&so_dong=200`));
  vung.append(h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" },
      h("span", { class: "nho", style: "flex:1" }, d.tong < tk.tong ? `Bạn xem được ${d.tong} / ${tk.tong} việc của dự án.` : "Các bước của dự án — giao cho từng người như công việc thường."),
      co("cong_viec", "them") ? h("button", { class: "nut", onclick: () => dieuHuong(`#/cong-viec/quy-trinh/d${da.id}`) }, "+ Theo quy trình mẫu") : null,
      co("cong_viec", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong(`#/cong-viec/them/d${da.id}`) }, "+ Thêm công việc") : null),
    d.viec.length ? bangTimeline(d.viec) : h("div", { class: "trong" }, "Chưa có công việc."),
    d.tong > d.viec.length ? h("p", { class: "nho" }, `Đang hiện ${d.viec.length} / ${d.tong} việc — xem đủ ở Timeline, lọc theo dự án này.`) : null));
}

// ---------- Quy trình mẫu (06/12/2026 Lượt 2F): các bước có người làm mặc định theo phòng ban / người + hạn (giờ / ngày sau bước trước).
// Áp mẫu -> 1 việc cha (người điều phối) + mỗi bước 1 việc con nối tiếp nhau. Sửa mẫu ở Cài đặt → Quy trình mẫu.
const DV_QT = { gio: ["giờ", 1], ngay: ["ngày", 24] };
const tgQt = (g) => { const n = Math.floor(g / 24), gi = g % 24; return [n ? n + " ngày" : "", gi ? gi + " giờ" : ""].filter(Boolean).join(" ") || "0 giờ"; };
const hanBuoc = (b) => `${b.han_so} ${DV_QT[b.han_dv][0]}`;
const ngQt = (b) => b.nguoi_id ? tenNguoi(b.nguoi_id) : b.bo_phan_id ? tenPhong(b.bo_phan_id) : "Người áp mẫu";

function oChonKhach(dau) {
  return oChonNhieu(dau, (x) => x.nhan, (them) => {
    if (!co("khach_hang")) return h("span", { class: "nho" }, "Bạn không có quyền xem khách hàng.");
    const tim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách để thêm…" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/khach?so_dong=6&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = (d && d.khach) || [];
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); them({ id: x.id, nhan: `${x.ma_kh} — ${x.ten}` }); kq.replaceChildren(); tim.value = ""; } },
        `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)) : [h("span", { class: "nho" }, "Không thấy khách.")]));
    }, 350); };
    return h("div", {}, tim, kq);
  });
}

// #/cong-viec/quy-trinh[/<id>][/k<khách>|/d<dự án>]
async function trangQuyTrinh(a, b) {
  if (!co("cong_viec", "them")) { dieuHuong("#/cong-viec"); return; }
  const id = /^\d+$/.test(a || "") ? +a : null;
  const the = [a, b].map((x) => /^([kd])(\d+)$/.exec(x || "")).find(Boolean);
  const duoi = the ? "/" + the[0] : "";
  if (!id) {
    const ds = await thu(() => api("GET", "/api/quy-trinh-mau"));
    const nhom = [...new Set(ds.map((x) => x.nhom || "Khác"))];
    khung("viec", "Công việc", tabViec(""), [
      h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, "Thêm công việc theo quy trình mẫu"),
        co("cai_dat_crm", "sua") ? h("a", { class: "nut", href: "#/cai-dat/quy_trinh" }, "Sửa mẫu ở Cài đặt") : null),
      ds.length ? nhom.map((n) => h("section", { style: "margin-bottom:14px" }, h("h3", { class: "tieu-de-tq" }, n),
        h("div", { class: "luoi-qt" }, ds.filter((x) => (x.nhom || "Khác") === n).map((x) => h("div", { class: "the the-qt" },
          h("b", {}, x.ten), x.mo_ta ? h("div", { class: "nho" }, x.mo_ta) : null,
          h("div", { class: "nho" }, `${x.buoc.length} bước · ${tgQt(x.tong_gio)}`),
          h("ol", { class: "ds-buoc-gon" }, x.buoc.map((bb) => h("li", {}, bb.ten, h("span", { class: "nho" }, ` · ${ngQt(bb)} · ${hanBuoc(bb)}`)))),
          h("button", { class: "nut chinh", onclick: () => dieuHuong(`#/cong-viec/quy-trinh/${x.id}${duoi}`) }, "Dùng mẫu này"))))))
        : h("div", { class: "trong" }, co("cai_dat_crm", "sua") ? "Chưa có quy trình mẫu. Thêm ở Cài đặt → Quy trình mẫu." : "Chưa có quy trình mẫu — nhờ bộ phận Quản trị thêm.")]);
    return;
  }
  const qt = await thu(() => api("GET", "/api/quy-trinh-mau/" + id));
  const khachSan = the && the[1] === "k" ? await thu(() => api("GET", "/api/khach/" + the[2])) : null;
  const duAnSan = the && the[1] === "d" ? await thu(() => api("GET", "/api/du-an/" + the[2])) : null;
  const duAnDs = await napDuAnGon();
  const nguoi = dangDung(S.ch.nguoi_dung);
  const bay = new Date(); bay.setSeconds(0, 0);
  const o = {
    ten: h("input", { value: qt.ten + (khachSan ? " — " + khachSan.ten : ""), maxlength: 255 }),
    bat_dau: h("input", { type: "datetime-local", value: gioVN(bay.toISOString()) }),
    dieu_phoi: chon(nguoi, S.toi.id),
    du_an_id: chon(duAnDs, duAnSan ? duAnSan.id : "", "— Không thuộc dự án —", (x) => (x.rieng_tu ? "🔒 " : "") + x.ten),
    quan_trong: h("input", { type: "checkbox" }),
    noi_dung: h("textarea", { rows: 3, placeholder: "Ghi chú riêng cho lần này (vd: khách cần gấp, địa chỉ lắp…)" }),
  };
  const khach = oChonKhach(khachSan ? [{ id: khachSan.id, nhan: `${khachSan.ma_kh} — ${khachSan.ten}` }] : []);
  const chonNg = qt.buoc.map((bb) => chon(nguoi.concat(timTheoId(nguoi, bb.nguoi_goi_y) ? [] : [timTheoId(S.ch.nguoi_dung, bb.nguoi_goi_y)].filter(Boolean)), bb.nguoi_goi_y));
  const oGio = qt.buoc.map(() => h("span", { class: "nho" }));
  const veGio = () => {
    if (!o.bat_dau.value) return;
    let t = new Date(o.bat_dau.value + ":00+07:00").getTime();
    qt.buoc.forEach((bb, i) => { const kt = t + bb.han_so * DV_QT[bb.han_dv][1] * 3600e3; oGio[i].textContent = `${ngayGio(new Date(t).toISOString())} → ${ngayGio(new Date(kt).toISOString())}`; t = kt; });
  };
  o.bat_dau.onchange = veGio; veGio();
  const nhan = (t, e, bb, ghi) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const r = await thu(() => api("POST", `/api/quy-trinh-mau/${qt.id}/ap`, { ten: o.ten.value, bat_dau: o.bat_dau.value, nguoi_dieu_phoi_id: +o.dieu_phoi.value,
        du_an_id: o.du_an_id.value ? +o.du_an_id.value : null, quan_trong: o.quan_trong.checked, noi_dung: o.noi_dung.value,
        khach: khach.ids(), nguoi: chonNg.map((s) => +s.value) }));
      thongBao(`Đã tạo ${r.ma} + ${r.con.length} việc con`);
      dieuHuong(`#/cong-viec/${r.id}/con`);
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  const ve = khachSan ? `#/khach/${khachSan.id}/cong-viec` : duAnSan ? `#/du-an/${duAnSan.id}` : "#/cong-viec/quy-trinh";
  khung("viec", "Công việc", tabViec(""), [
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, "Áp quy trình: " + qt.ten),
      h("button", { class: "nut", onclick: () => dieuHuong(ve) }, "Huỷ"), h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, "Tạo công việc")),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Việc cha (theo dõi cả quy trình)"),
        nhan("Tên công việc", o.ten, true), nhan("Bắt đầu", o.bat_dau, true, "Bước 1 bắt đầu lúc này; bước sau bắt đầu khi bước trước hết hạn."),
        nhan("Người điều phối", o.dieu_phoi, true, "Người theo dõi việc cha. Người làm các bước được thêm làm người liên quan."),
        h("div", { class: "o-form" }, h("span", {}, "Khách hàng liên quan"), khach.e),
        duAnDs.length ? nhan("Dự án", o.du_an_id) : null,
        h("label", { class: "o-check" }, o.quan_trong, " ★ Công việc quan trọng"),
        nhan("Ghi chú", o.noi_dung)),
      h("section", { class: "the cot-form" }, h("h3", {}, `Các bước (${qt.buoc.length}) · ${tgQt(qt.tong_gio)}`),
        qt.buoc.map((bb, i) => h("div", { class: "buoc-ap" }, h("div", {}, h("b", {}, `${i + 1}. ${bb.ten}`), h("span", { class: "nho" }, ` · ${hanBuoc(bb)}`)),
          h("label", { class: "o-form" }, h("span", { class: "nho" }, "Người làm" + (bb.nguoi_id ? "" : bb.bo_phan_id ? ` (gợi ý: ${tenPhong(bb.bo_phan_id)})` : "")), chonNg[i]),
          oGio[i]))))]);
}

// Cài đặt → Quy trình mẫu
async function caiDatQuyTrinh(phu) {
  const sua = co("cai_dat_crm", "sua");
  const ds = await thu(() => api("GET", "/api/quy-trinh-mau?ca_an=true"));
  if (phu) return formQuyTrinh(phu === "moi" ? null : timTheoId(ds, +phu), [...new Set(ds.map((x) => x.nhom).filter(Boolean))]);
  const nhom = [...new Set(ds.map((x) => x.nhom || "Khác"))];
  return h("div", {},
    h("div", { class: "thanh-loc" }, h("p", { class: "nho", style: "margin:0;flex:1" }, "Bộ công việc mẫu: áp 1 lần ra việc cha + các bước giao cho từng phòng. Nhân viên dùng ở Công việc → Tổng quan → \"Theo quy trình mẫu\"."),
      sua ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/cai-dat/quy_trinh/moi") }, "+ Thêm quy trình mẫu") : null),
    ds.length ? nhom.map((n) => h("section", { class: "the", style: "margin-bottom:12px;padding:0" },
      h("div", { class: "tieu-de-khoi", style: "padding:12px 14px 4px" }, n),
      h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, ds.filter((x) => (x.nhom || "Khác") === n).map((x) => h("tr", {},
        h("td", {}, h("b", {}, x.ten), x.an ? h("span", { class: "nhan-gd", style: "background:#64748b;margin-left:6px" }, "Đang ẩn") : null,
          h("div", { class: "nho" }, x.buoc.map((bb) => bb.ten).join(" → "))),
        h("td", { class: "nho", style: "white-space:nowrap" }, `${x.buoc.length} bước · ${tgQt(x.tong_gio)}`),
        h("td", { style: "text-align:right" }, sua ? h("button", { class: "nut", onclick: () => dieuHuong("#/cai-dat/quy_trinh/" + x.id) }, "Sửa") : null)))))))) : h("div", { class: "trong" }, "Chưa có quy trình mẫu."));
}

function formQuyTrinh(qt, dsNhom) {
  const moi = !qt; qt = qt || { ten: "", nhom: "", mo_ta: "", loai_id: null, an: false, buoc: [{ ten: "", bo_phan_id: null, nguoi_id: null, loai_id: null, han_so: 1, han_dv: "ngay", noi_dung: "" }] };
  const buoc = qt.buoc.map((x) => Object.assign({}, x));
  const nguoi = dangDung(S.ch.nguoi_dung), loai = dangDung(S.ch.loai_cong_viec);
  const o = {
    ten: h("input", { value: qt.ten, maxlength: 255, placeholder: "Vd: Bán hàng lắp đặt" }),
    nhom: h("input", { value: qt.nhom, maxlength: 120, placeholder: "Vd: Bán hàng, Bảo hành…", list: "ds-nhom-qt" }),
    loai_id: chon(loai, qt.loai_id, "— Chưa chọn —"),
    mo_ta: h("textarea", { rows: 3, placeholder: "Dùng khi nào, lưu ý chung… (thành nội dung việc cha)" }, qt.mo_ta || ""),
    an: h("input", { type: "checkbox", checked: !!qt.an }),
  };
  const vung = h("div", { class: "ds-buoc-qt" });
  const veBuoc = () => vung.replaceChildren(...buoc.map((b, i) => {
    const ten = h("input", { value: b.ten, maxlength: 200, placeholder: "Tên bước", oninput: (e) => { b.ten = e.target.value; } });
    const bp = chonCay(S.ch.bo_phan || [], b.bo_phan_id, "— Phòng ban —"); bp.onchange = () => { b.bo_phan_id = bp.value ? +bp.value : null; };
    const ng = chon(nguoi, b.nguoi_id, "— Theo phòng ban —"); ng.onchange = () => { b.nguoi_id = ng.value ? +ng.value : null; };
    const han = h("input", { type: "number", min: 1, max: 999, value: b.han_so, class: "o-ngay", oninput: (e) => { b.han_so = +e.target.value; } });
    const dv = h("select", { onchange: (e) => { b.han_dv = e.target.value; } }, Object.entries(DV_QT).map(([m, [t]]) => h("option", { value: m, selected: b.han_dv === m }, t)));
    const ls = chon(loai, b.loai_id, "— Loại —"); ls.onchange = () => { b.loai_id = ls.value ? +ls.value : null; };
    const nd = h("input", { value: b.noi_dung || "", placeholder: "Hướng dẫn cho người làm (tuỳ chọn)", oninput: (e) => { b.noi_dung = e.target.value; } });
    const doi = (j) => { const t = buoc[i]; buoc[i] = buoc[j]; buoc[j] = t; veBuoc(); };
    return h("div", { class: "buoc-qt" }, h("b", { class: "so-buoc" }, i + 1), ten, bp, ng, h("div", { class: "hang-han" }, han, dv), ls, nd,
      h("div", { class: "nut-buoc" },
        h("button", { type: "button", class: "nut", title: "Lên", disabled: i === 0, onclick: () => doi(i - 1) }, "↑"),
        h("button", { type: "button", class: "nut", title: "Xuống", disabled: i === buoc.length - 1, onclick: () => doi(i + 1) }, "↓"),
        h("button", { type: "button", class: "nut do", title: "Bỏ bước", disabled: buoc.length === 1, onclick: () => { buoc.splice(i, 1); veBuoc(); } }, "✕")));
  }));
  veBuoc();
  const nhan = (t, e, bb) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e);
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const d = { ten: o.ten.value, nhom: o.nhom.value, loai_id: o.loai_id.value ? +o.loai_id.value : null, mo_ta: o.mo_ta.value, an: o.an.checked, buoc };
      await thu(() => moi ? api("POST", "/api/quy-trinh-mau", d) : api("PUT", "/api/quy-trinh-mau/" + qt.id, d));
      thongBao("Đã lưu quy trình mẫu"); dieuHuong("#/cai-dat/quy_trinh");
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  return h("div", {},
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, moi ? "Thêm quy trình mẫu" : "Sửa quy trình mẫu"),
      !moi ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá quy trình mẫu "${qt.ten}"? Công việc đã tạo từ mẫu này vẫn giữ nguyên.`))) return;
        await thu(() => api("DELETE", "/api/quy-trinh-mau/" + qt.id)); thongBao("Đã xoá"); dieuHuong("#/cai-dat/quy_trinh");
      } }, "Xoá") : null,
      h("button", { class: "nut", onclick: () => dieuHuong("#/cai-dat/quy_trinh") }, "Huỷ"), h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, "Lưu")),
    h("datalist", { id: "ds-nhom-qt" }, dsNhom.map((n) => h("option", { value: n }))),
    h("section", { class: "the", style: "padding:14px;margin-bottom:12px" }, h("div", { class: "luoi-form" },
      nhan("Tên quy trình", o.ten, true), nhan("Nhóm quy trình", o.nhom), nhan("Loại cho việc cha", o.loai_id),
      h("label", { class: "o-check" }, o.an, " Ẩn (nhân viên không thấy mẫu này)"), h("div", { class: "rong" }, nhan("Mô tả", o.mo_ta)))),
    h("section", { class: "the", style: "padding:14px" },
      h("div", { class: "tieu-de-khoi" }, "Các bước"),
      h("p", { class: "nho", style: "margin:4px 0 10px" }, "Hạn = thời gian làm bước đó; bước sau bắt đầu khi bước trước hết hạn. Người làm: chọn người cố định, hoặc để \"Theo phòng ban\" (lúc áp gợi ý trưởng phòng / người trong phòng, người áp đổi được)."),
      h("div", { class: "buoc-qt dau-buoc-qt" }, ["#", "Tên bước", "Phòng ban", "Người cố định", "Hạn", "Loại", "Hướng dẫn", ""].map((t) => h("span", { class: "nho" }, t))),
      vung,
      h("button", { type: "button", class: "nut", style: "margin-top:8px", disabled: false, onclick: () => {
        if (buoc.length >= 30) { thongBao("Tối đa 30 bước", true); return; }
        buoc.push({ ten: "", bo_phan_id: null, nguoi_id: null, loai_id: null, han_so: 1, han_dv: "ngay", noi_dung: "" }); veBuoc();
        const cuoi = vung.querySelector(".buoc-qt:last-child input"); if (cuoi) cuoi.focus();
      } }, "+ Thêm bước")));
}

// ---------- Lịch đi tuyến (06/12/2026 Lượt 2G): chọn khách ở danh sách → Thứ · Tuần trong tháng · khoảng ngày → tạo sẵn việc
// "Đi tuyến: <khách>" cho người phụ trách. Tối đa 1 năm / 3.000 việc mỗi lần. Danh sách lịch để xem / huỷ các lần chưa tới.
async function hopDiTuyen(khachIds) {
  const tich = (ds, chon) => h("div", { class: "ds-tich hang-tich" }, ds.map(([v, t]) => h("label", {}, h("input", { type: "checkbox", value: v, checked: chon.includes(v) }), t)));
  const daTich = (o) => [...o.querySelectorAll("input:checked")].map((x) => +x.value);
  const oThu = tich(TEN_THU.map((t, i) => [i, t]), []), tuan = tich([1, 2, 3, 4, 5].map((n) => [n, "Tuần " + n]), [1, 2, 3, 4, 5]);
  const mai = congNgay(homNayVN(), 1);
  const o = {
    tu: h("input", { type: "date", value: mai }), den: h("input", { type: "date", value: congNgay(mai, 30) }),
    gio_bd: h("input", { type: "time", value: "08:00" }), gio_kt: h("input", { type: "time", value: "09:00" }),
    nguoi: chon(dangDung(S.ch.nguoi_dung), "", "Người phụ trách của từng khách"),
    loai_id: chon(dangDung(S.ch.loai_cong_viec), "", "— Chưa chọn —"),
    noi_dung: h("textarea", { rows: 2, placeholder: "Việc cần làm mỗi lần ghé (vd: kiểm máy, nhắc thay dầu, chào hàng mới)" }),
  };
  const nhan = (t, e, ghi) => h("label", { class: "o-form" }, h("span", {}, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  let kq = null;
  await hop(`Thêm lịch đi tuyến cho ${khachIds.length} khách`, [
    h("div", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Thứ"), oThu),
    h("div", { class: "o-form" }, h("span", {}, "Tuần trong tháng"), tuan, h("span", { class: "nho" }, "Tuần 1 = ngày 1–7, tuần 2 = ngày 8–14… Để cả 5 tuần = tuần nào cũng đi.")),
    h("div", { class: "hang-2" }, nhan("Từ ngày", o.tu), nhan("Đến ngày", o.den)),
    h("div", { class: "hang-2" }, nhan("Giờ bắt đầu", o.gio_bd), nhan("Giờ kết thúc", o.gio_kt)),
    nhan("Người thực hiện", o.nguoi, "Khách chưa có người phụ trách → giao cho bạn."), nhan("Loại công việc", o.loai_id), nhan("Ghi chú", o.noi_dung)],
  [{ ten: "Tạo lịch", lam: async () => {
    const d = { khach: khachIds, thu: daTich(oThu), tuan: daTich(tuan), tu: o.tu.value, den: o.den.value, gio_bd: o.gio_bd.value, gio_kt: o.gio_kt.value,
      nguoi_lam_id: o.nguoi.value ? +o.nguoi.value : null, loai_id: o.loai_id.value ? +o.loai_id.value : null, noi_dung: o.noi_dung.value };
    if (!d.thu.length) { thongBao("Chọn ít nhất 1 thứ", true); return false; }
    const t = await thu_(d);
    if (!t) return false;
    const ai = t.nguoi.map((x) => `${tenNguoi(x.id)} ${x.so_viec} việc`).join(", ");
    if (!(await xacNhan(`Sẽ tạo ${t.so_viec} việc (${t.so_ngay} ngày ${t.mo_ta} × ${khachIds.length} khách) — ${ai}. Ngày đầu: ${t.ngay_dau.slice(0, 4).map(dmy).join(", ")}${t.so_ngay > 4 ? "…" : ""}. Tạo?`))) return false;
    kq = await thu(() => api("POST", "/api/di-tuyen", d));
  } }]);
  async function thu_(d) { try { return await thu(() => api("POST", "/api/di-tuyen", Object.assign({ chay_thu: true }, d))); } catch (_) { return null; } }
  if (!kq) return;
  thongBao(`Đã tạo lịch đi tuyến: ${kq.so_viec} việc`);
  S.chon.clear();
  dieuHuong("#/cong-viec/di-tuyen/" + kq.id);
}

const moTaLt = (lt) => `${lt.mo_ta} · ${dmy(lt.tu)} → ${dmy(lt.den)} · ${lt.gio_bd}–${lt.gio_kt}`;
const tenKhachLt = (lt) => { const co = lt.khach.filter((k) => k.ten); return co.slice(0, 4).map((k) => k.ten).join(", ") + (lt.khach.length > 4 ? ` +${lt.khach.length - 4}` : "") + (co.length ? "" : `${lt.khach.length} khách`); };

async function trangDiTuyen(id) {
  if (!co("cong_viec")) { dieuHuong("#/khach"); return; }
  if (!id) {
    const ds = await thu(() => api("GET", "/api/di-tuyen"));
    khung("viec", "Công việc", tabViec("di_tuyen"), [
      h("p", { class: "nho" }, "Tạo lịch: vào Khách hàng → tích chọn khách → \"Lịch đi tuyến\". Mỗi lần ghé là 1 công việc riêng, hoàn thành thì khách được tính đã chăm sóc."),
      ds.length ? h("section", { class: "the", style: "padding:0" }, ds.map((lt) => h("a", { class: "the-da", href: "#/cong-viec/di-tuyen/" + lt.id },
        h("div", { class: "dong1" }, h("b", {}, tenKhachLt(lt)), lt.huy_luc ? h("span", { class: "nhan-gd", style: "background:#64748b" }, "Đã huỷ") : null),
        h("div", { class: "nho" }, moTaLt(lt)),
        h("div", { class: "nho" }, `${lt.so_viec} việc · ${lt.so_xong} xong · ${lt.so_huy} huỷ · người làm: ${lt.nguoi_lam_id ? tenNguoi(lt.nguoi_lam_id) : "người phụ trách từng khách"} · tạo bởi ${tenNguoi(lt.tao_boi_id)}`))))
        : h("div", { class: "trong" }, "Chưa có lịch đi tuyến.")]);
    return;
  }
  const lt = await thu(() => api("GET", "/api/di-tuyen/" + id));
  const d = await thu(() => api("GET", `/api/cong-viec?lich_tuyen_id=${lt.id}&so_dong=200`));
  const dong = (t, gt) => [h("span", {}, t), h("span", {}, gt)];
  khung("viec", "Công việc", tabViec("di_tuyen"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/cong-viec/di-tuyen" }, "‹ Danh sách lịch đi tuyến")),
    h("div", { class: "ct ct-viec" },
      h("div", { class: "the ct-trai" },
        h("div", { class: "dau-da" }, h("div", { style: "flex:1;min-width:0" }, h("div", { class: "nho" }, "Lịch đi tuyến" + (lt.huy_luc ? " · đã huỷ " + ngayGio(lt.huy_luc) : "")), h("h2", {}, lt.mo_ta))),
        h("div", { class: "dong-tt", style: "padding:14px" },
          dong("Thời gian", `${dmy(lt.tu)} → ${dmy(lt.den)}, ${lt.gio_bd}–${lt.gio_kt}`),
          dong("Khách", h("span", {}, lt.khach.map((k, i) => [i ? ", " : "", k.ten ? h("a", { href: "#/khach/" + k.id }, k.ten) : h("span", { class: "nho" }, "(khách không thuộc phạm vi bạn xem)")]))),
          dong("Người thực hiện", lt.nguoi_lam_id ? tenNguoi(lt.nguoi_lam_id) : "Người phụ trách từng khách"),
          dong("Loại công việc", (loaiCv(lt.loai_id) || {}).ten || "—"), dong("Ghi chú", lt.noi_dung || "—"),
          dong("Số việc", `${lt.so_viec} (xong ${lt.so_xong}, huỷ ${lt.so_huy})`), dong("Người tạo", `${tenNguoi(lt.tao_boi_id)} · ${ngayGio(lt.tao_luc)}`)),
        lt.huy_duoc ? h("div", { class: "khoi" }, h("button", { class: "nut do", onclick: async () => {
          if (!(await xacNhan("Huỷ lịch đi tuyến này? Các lần CHƯA TỚI và chưa làm sẽ chuyển sang Huỷ; lần đã qua / đang làm giữ nguyên."))) return;
          const r = await thu(() => api("POST", `/api/di-tuyen/${lt.id}/huy`)); thongBao(`Đã huỷ ${r.so_huy} việc chưa tới`); chay();
        } }, "Huỷ lịch (các lần chưa tới)")) : null),
      h("div", { class: "the" }, h("div", { style: "padding:12px;display:grid;gap:10px" },
        h("span", { class: "nho" }, d.tong < lt.so_viec ? `Bạn xem được ${d.tong} / ${lt.so_viec} việc.` : `${d.tong} việc`),
        d.viec.length ? bangViec([...d.viec].sort((a, b) => a.bat_dau.localeCompare(b.bat_dau))) : h("div", { class: "trong" }, "Không có việc."),
        d.tong > d.viec.length ? h("p", { class: "nho" }, `Đang hiện ${d.viec.length} / ${d.tong} việc mới nhất.`) : null)))]);
}

// ---------- Luật nhắc chăm sóc (06/12/2026 Lượt 2H): khách không liên hệ N ngày → tạo việc nhắc. Mới tạo luôn TẮT; bật thì hỏi
// lại kèm số việc sẽ tạo. Chống trùng ở máy chủ (khách đang có việc nhắc chưa xong thì không tạo thêm).
function bangKqNhac(kq) {
  const tenLuat = (m) => h("span", { class: "nho" }, m.luat);
  return h("div", { style: "display:grid;gap:10px" },
    h("p", { style: "margin:0" }, h("b", {}, kq.chay_thu ? `Chạy thử: sẽ tạo ${kq.so_tao} việc` : `Đã tạo ${kq.so_tao} việc`),
      kq.so_bo_qua ? ` · bỏ qua ${kq.so_bo_qua} khách` : "", kq.co_luat === false ? " · (chưa có luật nào đang bật)" : ""),
    kq.tao.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Khách", "Số ngày", "Công việc", "Giao cho", "Luật"].map((t) => h("th", {}, t)))),
      h("tbody", {}, kq.tao.map((m) => h("tr", {}, h("td", {}, h("a", { href: "#/khach/" + m.khach_id }, m.ten_khach), h("div", { class: "nho" }, m.ma_kh)),
        h("td", {}, `${m.so_ngay} ${m.chu || "ngày"}`), h("td", {}, m.cong_viec_id ? h("a", { href: "#/cong-viec/" + m.cong_viec_id }, m.ten_viec) : m.ten_viec),
        h("td", {}, m.nguoi), h("td", {}, tenLuat(m))))))) : null,
    kq.bo_qua.length ? [h("div", { class: "tieu-de-khoi" }, "Bỏ qua"), h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("tbody", {}, kq.bo_qua.map((m) => h("tr", {}, h("td", {}, m.ten_khach, h("div", { class: "nho" }, m.ma_kh)), h("td", {}, m.so_ngay + " ngày"),
        h("td", {}, m.ly_do), h("td", {}, tenLuat(m)))))))] : null,
    (kq.tao.length >= 500 || kq.bo_qua.length >= 500) ? h("p", { class: "nho" }, "Chỉ hiện 500 dòng đầu.") : null);
}

async function caiDatLuatNhac(phu) {
  const d = await thu(() => api("GET", "/api/luat-nhac"));
  if (phu) return formLuatNhac(phu === "moi" ? null : timTheoId(d.luat, +phu), d);
  const vung = h("div", {});
  const chayNhac = async (than) => {
    const kq = await thu(() => api("POST", "/api/luat-nhac/chay", than));
    vung.replaceChildren(h("section", { class: "the", style: "padding:14px;margin-top:12px" }, bangKqNhac(kq)));
    vung.scrollIntoView({ behavior: "smooth", block: "start" });
    return kq;
  };
  const dk = (l) => `${l.giai_doan_ids.length ? "MQH: " + l.giai_doan_ids.map(tenGd).join(", ") : "Mọi mối quan hệ"} · ${{ chua_mua_lai: "chưa mua lại", bao_gia_chua_don: "báo giá chưa thành đơn" }[l.dieu_kien] || "không liên hệ"} ≥ ${l.so_ngay} ngày`;
  const congTac = (l) => {
    const o = h("input", { type: "checkbox", checked: l.bat, disabled: !d.sua_duoc, "aria-label": "Bật luật " + l.ten });
    o.onchange = async () => {
      const bat = o.checked;
      try {
        if (bat) {
          const kq = await thu(() => api("POST", "/api/luat-nhac/chay", { luat_id: l.id }));
          if (!(await xacNhan(`Bật luật "${l.ten}"? Lần chạy tới (tự chạy mỗi 10 phút) sẽ tạo khoảng ${kq.so_tao} việc nhắc${kq.so_bo_qua ? `, bỏ qua ${kq.so_bo_qua} khách` : ""}.`))) { o.checked = false; return; }
        }
        await thu(() => api("PUT", "/api/luat-nhac/" + l.id, { bat })); thongBao(bat ? "Đã bật luật" : "Đã tắt luật"); chay();
      } catch (_) { o.checked = !bat; }
    };
    return h("label", { class: "o-check" }, o, bat_(l));
  };
  const bat_ = (l) => h("span", { class: "nhan-gd", style: `background:${l.bat ? "#16a34a" : "#64748b"}` }, l.bat ? "Đang bật" : "Tắt");
  return h("div", {},
    h("div", { class: "thanh-loc" }, h("p", { class: "nho", style: "margin:0;flex:1" },
      "Khách lâu không liên hệ → tự tạo việc nhắc cho người phụ trách. Luật mới luôn TẮT — chạy thử xem trước rồi mới bật. Khách đang có việc nhắc chưa xong thì không tạo thêm. Luật bật tự chạy mỗi 10 phút."),
      h("button", { class: "nut", onclick: () => chayNhac({}) }, "Chạy thử các luật đang bật"),
      d.sua_duoc ? h("button", { class: "nut", onclick: async () => {
        if (!(await xacNhan("Chạy ngay các luật đang bật (tạo việc thật)?"))) return;
        const kq = await chayNhac({ chay_thu: false }); thongBao(`Đã tạo ${kq.so_tao} việc`);
      } }, "Chạy ngay") : null,
      d.sua_duoc ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/cai-dat/luat_nhac/moi") }, "+ Thêm luật") : null),
    d.luat.length ? h("section", { class: "the", style: "padding:0" }, h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Bật", "Luật", "Tạo việc", "Giao cho · hạn", ""].map((t) => h("th", {}, t)))),
      h("tbody", {}, d.luat.map((l) => h("tr", {},
        h("td", {}, congTac(l)),
        h("td", {}, h("b", {}, l.ten), h("div", { class: "nho" }, dk(l))),
        h("td", {}, l.ten_viec),
        h("td", { class: "nho" }, `${l.giao_cho === "nguoi" ? tenNguoi(l.nguoi_id) : "Người phụ trách khách"} · hạn ${tgQt(l.han_gio)}`),
        h("td", { style: "text-align:right;white-space:nowrap" },
          h("button", { class: "nut", onclick: () => chayNhac({ luat_id: l.id }) }, "Chạy thử"), " ",
          d.sua_duoc ? h("button", { class: "nut", onclick: () => dieuHuong("#/cai-dat/luat_nhac/" + l.id) }, "Sửa") : null)))))))
      : h("div", { class: "trong" }, "Chưa có luật nhắc nào (đang TẮT hoàn toàn)."),
    vung,
    h("h3", { class: "tieu-de-tq" }, "Nhật ký chạy"),
    d.lan_chay.length ? h("section", { class: "the", style: "padding:0" }, h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, d.lan_chay.map((x) => h("tr", {},
      h("td", {}, ngayGio(x.luc)), h("td", {}, x.nguoi), h("td", {}, `Tạo ${x.so_tao} việc`), h("td", { class: "nho" }, x.so_bo_qua ? `bỏ qua ${x.so_bo_qua}` : ""),
      h("td", { style: "text-align:right" }, h("button", { class: "nut", onclick: () => hop("Lần chạy " + ngayGio(x.luc), bangKqNhac({ chay_thu: false, so_tao: x.so_tao, so_bo_qua: x.so_bo_qua,
        tao: x.chi_tiet.tao || [], bo_qua: x.chi_tiet.bo_qua || [] }), [], "Đóng") }, "Xem")))))))) : h("p", { class: "nho" }, "Chưa chạy thật lần nào."));
}

function formLuatNhac(l, d) {
  const moi = !l;
  l = l || { ten: "", giai_doan_ids: [], so_ngay: 30, ten_viec: "Gọi chăm sóc {{ten_khach}} ({{so_ngay}} ngày chưa liên hệ)", noi_dung: "",
    loai_id: null, muc_do: "trung_binh", giao_cho: "phu_trach", nguoi_id: null, han_gio: 24, dieu_kien: "khong_lien_he" };
  const dv = l.han_gio % 24 === 0 ? 24 : 1;
  // 08/12/2026 Lượt 4E: loại điều kiện (không liên hệ / chưa mua lại / báo giá chưa thành đơn)
  const DK_GHI = { khong_lien_he: "Tính từ \"Liên hệ lần cuối\" (trao đổi, đổi MQH, hoàn thành việc gắn khách); khách chưa liên hệ lần nào tính từ ngày tạo.",
    chua_mua_lai: "Khách đã từng mua (đơn Đã duyệt / Hoàn thành), đơn gần nhất đặt cách đây ≥ N ngày. Mỗi lần mua gần nhất chỉ nhắc 1 lần.",
    bao_gia_chua_don: "Khách có báo giá (chưa xoá) tạo cách đây ≥ N ngày mà chưa tạo đơn. Mỗi báo giá mới nhất quá hạn chỉ nhắc 1 lần." };
  const oDk = h("select", { "aria-label": "Loại điều kiện" }, Object.entries(d.dieu_kien || { khong_lien_he: "Không liên hệ N ngày" }).map(([v, t]) => h("option", { value: v, selected: (l.dieu_kien || "khong_lien_he") === v }, t)));
  const ghiDk = h("span", { class: "nho" });
  const TEN_MAU = { khong_lien_he: "Gọi chăm sóc {{ten_khach}} ({{so_ngay}} ngày chưa liên hệ)", chua_mua_lai: "Gọi mời mua lại {{ten_khach}} ({{so_ngay}} ngày chưa mua)",
    bao_gia_chua_don: "Chốt báo giá {{ten_khach}} ({{so_ngay}} ngày chưa thành đơn)" };
  const veDk = () => { ghiDk.textContent = DK_GHI[oDk.value] || ""; };
  oDk.onchange = () => {  // tên việc còn là chữ mẫu -> đổi theo điều kiện
    if (Object.values(TEN_MAU).includes(o.ten_viec.value)) o.ten_viec.value = TEN_MAU[oDk.value];
    veDk();
  };
  veDk();
  const o = {
    ten: h("input", { value: l.ten, maxlength: 200, placeholder: "Vd: Khách tiềm năng 30 ngày chưa liên hệ" }),
    so_ngay: h("input", { type: "number", min: 1, max: 3650, value: l.so_ngay, class: "o-ngay" }),
    ten_viec: h("input", { value: l.ten_viec, maxlength: 255 }),
    noi_dung: h("textarea", { rows: 3, placeholder: "Vd: Hỏi thăm máy đang dùng, nhắc bảo dưỡng. SĐT: {{sdt}}" }, l.noi_dung || ""),
    loai_id: chon(dangDung(S.ch.loai_cong_viec), l.loai_id, "— Chưa chọn —"),
    muc_do: h("select", {}, Object.entries(MUC_DO_CV).map(([m, [t]]) => h("option", { value: m, selected: l.muc_do === m }, t))),
    nguoi_id: chon(dangDung(S.ch.nguoi_dung), l.nguoi_id, "— Chọn người —"),
    han: h("input", { type: "number", min: 1, value: l.han_gio / dv, class: "o-ngay" }),
    han_dv: h("select", {}, [[1, "giờ"], [24, "ngày"]].map(([n, t]) => h("option", { value: n, selected: n === dv }, t))),
  };
  const mqh = h("div", { class: "ds-tich hang-tich" }, dangDung(S.ch.giai_doan).map((g) => h("label", {}, h("input", { type: "checkbox", value: g.id, checked: l.giai_doan_ids.includes(g.id) }), g.ten)));
  const giao = h("div", { class: "cach-dk" }, Object.entries(d.giao).map(([v, t]) => h("label", {}, h("input", { type: "radio", name: "giao_nhac", value: v, checked: l.giao_cho === v }), t)));
  const veGiao = () => { o.nguoi_id.style.display = giao.querySelector("input:checked").value === "nguoi" ? "" : "none"; };
  giao.onchange = veGiao; veGiao();
  let oDang = o.ten_viec;
  o.ten_viec.onfocus = () => { oDang = o.ten_viec; }; o.noi_dung.onfocus = () => { oDang = o.noi_dung; };
  const chen = (b) => { const e = oDang, v = "{{" + b + "}}", a = e.selectionStart ?? e.value.length; e.value = e.value.slice(0, a) + v + e.value.slice(e.selectionEnd ?? a); e.focus(); e.setSelectionRange(a + v.length, a + v.length); };
  const bien = h("div", { class: "chip-ds" }, Object.entries(d.bien).map(([b, t]) => h("button", { type: "button", class: "chip", title: t, onclick: () => chen(b) }, `{{${b}}} · ${t}`)));
  const nhan = (t, e, bb, ghi) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const b = { ten: o.ten.value, so_ngay: +o.so_ngay.value, dieu_kien: oDk.value, giai_doan_ids: [...mqh.querySelectorAll("input:checked")].map((x) => +x.value),
        ten_viec: o.ten_viec.value, noi_dung: o.noi_dung.value, loai_id: o.loai_id.value ? +o.loai_id.value : null, muc_do: o.muc_do.value,
        giao_cho: giao.querySelector("input:checked").value, nguoi_id: o.nguoi_id.value ? +o.nguoi_id.value : null, han_gio: Math.round(+o.han.value * +o.han_dv.value) };
      await thu(() => moi ? api("POST", "/api/luat-nhac", b) : api("PUT", "/api/luat-nhac/" + l.id, b));
      thongBao(moi ? "Đã thêm luật (đang TẮT — chạy thử rồi bật ở danh sách)" : "Đã lưu luật"); dieuHuong("#/cai-dat/luat_nhac");
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  return h("div", {},
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, moi ? "Thêm luật nhắc chăm sóc" : "Sửa luật nhắc chăm sóc"),
      !moi ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá luật "${l.ten}"? Việc nhắc đã tạo vẫn giữ nguyên.`))) return;
        await thu(() => api("DELETE", "/api/luat-nhac/" + l.id)); thongBao("Đã xoá"); dieuHuong("#/cai-dat/luat_nhac");
      } }, "Xoá") : null,
      h("button", { class: "nut", onclick: () => dieuHuong("#/cai-dat/luat_nhac") }, "Huỷ"), h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, "Lưu")),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Khi nào"),
        nhan("Tên luật", o.ten, true),
        h("div", { class: "o-form" }, h("span", {}, "Mối quan hệ"), mqh, h("span", { class: "nho" }, "Không tích = mọi mối quan hệ.")),
        nhan("Điều kiện", oDk, true), nhan("Số ngày (N)", o.so_ngay, true), ghiDk),
      h("section", { class: "the cot-form" }, h("h3", {}, "Tạo việc gì, cho ai"),
        nhan("Tên công việc", o.ten_viec, true), h("div", { class: "o-form" }, h("span", { class: "nho" }, "Bấm để chèn biến (vào ô đang chọn):"), bien),
        nhan("Nội dung", o.noi_dung),
        h("div", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Giao cho"), giao, o.nguoi_id, h("span", { class: "nho" }, "Khách chưa có người phụ trách → bỏ qua (ghi lý do trong kết quả chạy).")),
        h("div", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Hạn hoàn thành"), h("div", { class: "hang-han" }, o.han, o.han_dv)),
        h("div", { class: "hang-2" }, nhan("Loại công việc", o.loai_id), nhan("Mức độ", o.muc_do)))));
}

// ---------- Lịch hẹn (06/12/2026 Lượt 2D): công việc xem dạng lịch Tháng / Tuần / Ngày / Danh sách. Bấm ô trống -> thêm việc giờ đó.
// Mọi phép tính ngày theo giờ Việt Nam (đối tượng Date "dịch +7 giờ", đọc bằng getUTC*), không phụ thuộc múi giờ của máy.
const VN_MS = 7 * 3600e3;
const vnD = (iso) => new Date(new Date(iso).getTime() + VN_MS);
const ngayS = (d) => d.toISOString().slice(0, 10);
const homNayVN = () => ngayS(new Date(Date.now() + VN_MS));
const congNgay = (ng, n) => { const d = new Date(ng + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return ngayS(d); };
const thuCua = (ng) => (new Date(ng + "T00:00:00Z").getUTCDay() + 6) % 7;  // 0 = Thứ Hai
const TEN_THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const TEN_THU_DAI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"];
const dmy = (ng) => `${ng.slice(8, 10)}/${ng.slice(5, 7)}/${ng.slice(0, 4)}`;
const gioS = (iso) => vnD(iso).toISOString().slice(11, 16);
const CHE_DO_LICH = [["thang", "Tháng"], ["tuan", "Tuần"], ["ngay", "Ngày"], ["ds", "Danh sách"]];
const MOC_NGAY = /^\d{4}-\d{2}-\d{2}$/;

function khoangLich(cheDo, moc) {
  const dauThang = moc.slice(0, 8) + "01";
  const thangSau = (() => { const d = new Date(dauThang + "T00:00:00Z"); d.setUTCMonth(d.getUTCMonth() + 1); return ngayS(d); })();
  if (cheDo === "tuan") { const a = congNgay(moc, -thuCua(moc)); return { tu: a, den: congNgay(a, 6), truoc: congNgay(a, -7), sau: congNgay(a, 7), ten: `${dmy(a).slice(0, 5)} – ${dmy(congNgay(a, 6))}` }; }
  if (cheDo === "ngay") return { tu: moc, den: moc, truoc: congNgay(moc, -1), sau: congNgay(moc, 1), ten: `${TEN_THU_DAI[thuCua(moc)]} ${dmy(moc)}` };
  const ten = `Tháng ${+moc.slice(5, 7)}/${moc.slice(0, 4)}`;
  if (cheDo === "ds") return { tu: dauThang, den: congNgay(thangSau, -1), truoc: congNgay(dauThang, -1).slice(0, 8) + "01", sau: thangSau, ten };
  const a = congNgay(dauThang, -thuCua(dauThang));
  return { tu: a, den: congNgay(a, 41), truoc: congNgay(dauThang, -1).slice(0, 8) + "01", sau: thangSau, ten, dauThang };
}
const trongNgay = (v, ng) => ngayS(vnD(v.bat_dau)) <= ng && ng <= ngayS(vnD(v.ket_thuc));
const mauViec = (v) => v.mau || ((loaiCv(v.loai_id) || {}).mau) || "#0f766e";
const themViecLuc = (ng, gio) => { if (co("cong_viec", "them")) dieuHuong(`#/cong-viec/them/t${ng}T${String(gio).padStart(2, "0")}:00`); };

function lichThang(ds, k) {
  const thang = k.dauThang.slice(0, 7), nay = homNayVN();
  const o = [];
  for (let i = 0; i < 42; i++) {
    const ng = congNgay(k.tu, i), viec = ds.filter((v) => trongNgay(v, ng));
    const o1 = h("div", { class: "o-thang" + (ng.slice(0, 7) !== thang ? " khac-thang" : "") + (ng === nay ? " hom-nay" : ""), title: co("cong_viec", "them") ? "Bấm chỗ trống để thêm việc ngày này" : null },
      h("a", { class: "so-ngay", href: `#/cong-viec/lich/ngay/${ng}` }, +ng.slice(8, 10)),
      viec.slice(0, 3).map((v) => h("a", { href: "#/cong-viec/" + v.id, class: "viec-lich" + (v.cham ? " cham" : "") + (v.trang_thai === "xong" ? " xong" : ""), style: `border-left-color:${mauViec(v)}`, title: v.ten },
        ngayS(vnD(v.bat_dau)) === ng ? h("span", { class: "nho" }, gioS(v.bat_dau) + " ") : null, v.ten)),
      viec.length > 3 ? h("a", { class: "nho them-viec-o", href: `#/cong-viec/lich/ngay/${ng}` }, `+${viec.length - 3} việc nữa`) : null);
    o1.onclick = (e) => { if (e.target === o1) themViecLuc(ng, 9); };
    o.push(o1);
  }
  return h("div", { class: "lich-thang" }, TEN_THU.map((t) => h("div", { class: "dau-cot-lich" }, t)), o);
}

const CAO_GIO = 44;
function lichGio(ds, ngays) {
  const nay = homNayVN();
  const cot = ngays.map((ng) => {
    const dau = new Date(ng + "T00:00:00Z").getTime() - VN_MS, cuoi = dau + 864e5;  // mốc UTC thật của 0:00–24:00 giờ VN
    const doan = ds.filter((v) => trongNgay(v, ng)).map((v) => {
      const a = Math.max(new Date(v.bat_dau).getTime(), dau), b = Math.min(Math.max(new Date(v.ket_thuc).getTime(), a + 15 * 60e3), cuoi);
      return { v, a, b };
    }).sort((x, y) => x.a - y.a || y.b - x.b);
    // Chia làn cho việc trùng giờ (đặt cạnh nhau).
    const lan = [];
    for (const d of doan) { let i = lan.findIndex((cuoiLan) => cuoiLan <= d.a); if (i < 0) { i = lan.length; lan.push(0); } lan[i] = d.b; d.lan = i; }
    const soLan = Math.max(1, lan.length);
    const than = h("div", { class: "cot-gio" + (ng === nay ? " hom-nay" : "") },
      doan.map(({ v, a, b, lan: l }) => h("a", { href: "#/cong-viec/" + v.id, class: "khoi-viec" + (v.cham ? " cham" : "") + (v.trang_thai === "xong" ? " xong" : ""), title: `${gioS(v.bat_dau)}–${gioS(v.ket_thuc)} ${v.ten}`,
        style: `top:${(a - dau) / 3600e3 * CAO_GIO}px;height:${Math.max((b - a) / 3600e3 * CAO_GIO - 2, 18)}px;left:${l * 100 / soLan}%;width:calc(${100 / soLan}% - 3px);border-left-color:${mauViec(v)}` },
        h("b", {}, v.ten), h("span", { class: "nho" }, ` ${gioS(v.bat_dau)}–${gioS(v.ket_thuc)}`))));
    than.onclick = (e) => { if (e.target === than) themViecLuc(ng, Math.min(23, Math.floor(e.offsetY / CAO_GIO))); };
    return than;
  });
  const vung = h("div", { class: "cuon-gio" }, h("div", { class: "luoi-gio", style: `grid-template-columns:48px repeat(${ngays.length}, minmax(0, 1fr));height:${24 * CAO_GIO}px` },
    h("div", { class: "cot-nhan-gio" }, Array.from({ length: 24 }, (_, g) => h("div", { style: `height:${CAO_GIO}px` }, g ? String(g).padStart(2, "0") + ":00" : ""))), cot));
  setTimeout(() => { vung.scrollTop = 7 * CAO_GIO; }, 0);
  return h("div", { class: "the lich-gio" },
    h("div", { class: "dau-luoi-gio", style: `grid-template-columns:48px repeat(${ngays.length}, minmax(0, 1fr))` }, h("div", {}),
      ngays.map((ng) => h("a", { href: `#/cong-viec/lich/ngay/${ng}`, class: "dau-cot-lich" + (ng === nay ? " hom-nay" : "") }, TEN_THU[thuCua(ng)] + " " + ng.slice(8, 10) + "/" + ng.slice(5, 7)))),
    vung);
}

function lichDanhSach(ds, k) {
  const ngays = []; for (let ng = k.tu; ng <= k.den; ng = congNgay(ng, 1)) ngays.push(ng);
  const nhom = ngays.map((ng) => [ng, ds.filter((v) => trongNgay(v, ng))]).filter(([, x]) => x.length);
  if (!nhom.length) return h("div", { class: "the trong" }, "Không có công việc trong tháng này.");
  return h("div", { class: "the" }, nhom.map(([ng, viec]) => h("div", { class: "ngay-ds" + (ng === homNayVN() ? " hom-nay" : "") },
    h("div", { class: "dau-ngay-ds" }, h("b", {}, TEN_THU_DAI[thuCua(ng)]), " ", dmy(ng)),
    viec.map((v) => h("a", { href: "#/cong-viec/" + v.id, class: "dong-ds-lich" },
      h("span", { class: "cham-mau", style: `background:${mauViec(v)}` }), h("span", { class: "nho gio-ds" }, ngayS(vnD(v.bat_dau)) === ng ? `${gioS(v.bat_dau)}–${gioS(v.ket_thuc)}` : "(tiếp)"),
      h("span", { class: "ten-ds" }, v.ten), h("span", { class: "nho" }, tenNguoi(v.nguoi_lam_id)), nhanTtCv(v))))));
}

async function trangLich(cheDo, moc) {
  if (!co("cong_viec")) { khung("viec", "Công việc", [], h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được dùng phần Công việc.")); return; }
  S.lich = S.lich || { che_do: "thang" };
  if (!CHE_DO_LICH.some(([m]) => m === cheDo)) cheDo = S.lich.che_do;
  if (!MOC_NGAY.test(moc || "")) moc = S.lich.moc || homNayVN();
  S.lich.che_do = cheDo; S.lich.moc = moc;
  const k = khoangLich(cheDo, moc);
  const L = locCv();
  const t = thamLocCv(L, { tu: k.tu, den: k.den, trang: "", trangNhom: "", tg: "", tg_truong: "" });
  const d = await thu(() => api("GET", "/api/cong-viec/lich?" + t));
  const di = (cd, m) => dieuHuong(`#/cong-viec/lich/${cd}/${m}`);
  let than;
  if (cheDo === "tuan") { const ngays = []; for (let i = 0; i < 7; i++) ngays.push(congNgay(k.tu, i)); than = lichGio(d.viec, ngays); }
  else if (cheDo === "ngay") than = lichGio(d.viec, [moc]);
  else if (cheDo === "ds") than = lichDanhSach(d.viec, k);
  else than = h("div", { class: "the lich-thang-vo" }, lichThang(d.viec, k));
  khung("viec", "Công việc", tabViec("lich"), [
    thanhLocCv(L, () => chay(), (b) => { L.cua_toi = b; chay(); }),
    h("div", { class: "thanh-lich" },
      h("div", { class: "chip-gd", style: "margin:0;padding:0" }, CHE_DO_LICH.map(([m, ten]) => h("button", { class: m === cheDo ? "dang" : "", onclick: () => di(m, moc) }, ten))),
      h("div", { class: "dieu-huong-lich" }, h("button", { class: "nut", title: "Trước", onclick: () => di(cheDo, k.truoc) }, "‹"),
        h("button", { class: "nut", onclick: () => di(cheDo, homNayVN()) }, "Hôm nay"), h("button", { class: "nut", title: "Sau", onclick: () => di(cheDo, k.sau) }, "›")),
      h("b", { class: "ten-khoang-lich" }, k.ten), h("span", { class: "nho" }, `${d.viec.length} việc` + (d.con_nua ? " (chỉ hiện 1.500 việc đầu — lọc bớt)" : ""))),
    co("cong_viec", "them") && cheDo !== "ds" ? h("p", { class: "nho", style: "margin:0 0 8px" }, cheDo === "thang" ? "Bấm chỗ trống trong ô ngày để thêm việc ngày đó (9:00)." : "Bấm vào giờ trống để thêm việc giờ đó.") : null,
    than]);
}

// Ô chọn nhiều (người liên quan / khách liên quan): các thẻ đã chọn + ô thêm.
function oChonNhieu(dsDau, nhanCua, oThem) {
  const da = new Map(dsDau.map((x) => [x.id, x]));
  const vung = h("div", { class: "chip-ds" });
  const ve = () => vung.replaceChildren(...[...da.values()].map((x) => h("span", { class: "chip" }, nhanCua(x),
    h("button", { type: "button", title: "Bỏ", onclick: () => { da.delete(x.id); ve(); } }, "×"))));
  ve();
  const them = (x) => { if (x && !da.has(x.id)) { da.set(x.id, x); ve(); } };
  return { e: h("div", { style: "display:grid;gap:6px" }, vung, oThem(them)), ids: () => [...da.keys()] };
}

async function trangFormViec(v, khachSan, chaSan, gioSan, duAnSan) {
  const moi = !v; v = v || {};
  if (moi && !co("cong_viec", "them")) { dieuHuong("#/cong-viec"); return; }
  const duAnDs = (await napDuAnGon()).slice();
  // Dự án cũ mà người sửa không xem được (riêng tư) -> vẫn giữ, chỉ hiện mã.
  if (v.du_an_id && !duAnDs.some((x) => x.id === v.du_an_id)) duAnDs.push({ id: v.du_an_id, ten: (v.du_an || {}).ma || "(dự án khác)" });
  const bayGio = new Date(); bayGio.setSeconds(0, 0);
  const goc = gioSan ? new Date(gioSan + ":00+07:00") : bayGio;  // 2D: bấm ô trống ở Lịch -> điền sẵn giờ đó
  const isoBd = v.bat_dau || goc.toISOString(), isoKt = v.ket_thuc || new Date(goc.getTime() + 3600e3).toISOString();
  const nguoi = dangDung(S.ch.nguoi_dung);
  const doiNguoiDuoc = moi || v.nguoi_giao_id === S.toi.id || co("cong_viec", "xem_tat_ca") || co("cong_viec_phong_ban", "sua");
  const loaiDs = dangDung(S.ch.loai_cong_viec).concat(v.loai_id && !dangDung(S.ch.loai_cong_viec).some((x) => x.id === v.loai_id) ? [loaiCv(v.loai_id)].filter(Boolean) : []);
  const o = {
    ten: h("input", { value: v.ten || "", maxlength: 255, placeholder: "Vd: Gọi lại báo giá máy rửa xe cho anh Nam" }),
    bat_dau: h("input", { type: "datetime-local", value: gioVN(isoBd) }), ket_thuc: h("input", { type: "datetime-local", value: gioVN(isoKt) }),
    du_kien_xong: h("input", { type: "datetime-local", value: gioVN(v.du_kien_xong) }),
    muc_do: h("select", {}, Object.entries(MUC_DO_CV).map(([m, [t]]) => h("option", { value: m, selected: (v.muc_do || "trung_binh") === m }, t))),
    noi_dung: h("textarea", { rows: 6, placeholder: "Mô tả việc cần làm, kết quả mong muốn…" }, v.noi_dung || ""),
    nguoi_lam_id: chon(nguoi.concat(v.nguoi_lam_id && !timTheoId(nguoi, v.nguoi_lam_id) ? [timTheoId(S.ch.nguoi_dung, v.nguoi_lam_id)].filter(Boolean) : []), v.nguoi_lam_id || S.toi.id),
    loai_id: chon(loaiDs, v.loai_id, "— Chưa chọn —", (x) => x.ten + (x.bo_phan_id ? ` (${tenPhong(x.bo_phan_id)})` : "")),
    khoi_luong: h("input", { type: "number", min: 0, step: "any", value: v.khoi_luong ?? "", placeholder: "Vd: 2 (giờ), 10 (máy)…" }),
    du_an_id: chon(duAnDs, duAnSan ? duAnSan.id : v.du_an_id, "— Không thuộc dự án —", (x) => (x.rieng_tu ? "🔒 " : "") + x.ten),
    quan_trong: h("input", { type: "checkbox", checked: !!v.quan_trong }),
  };
  o.nguoi_lam_id.disabled = !doiNguoiDuoc;
  // Đổi giờ bắt đầu -> giữ nguyên độ dài việc (mặc định 1 giờ), như phần mềm cũ.
  let doDai = new Date(isoKt) - new Date(isoBd);
  o.bat_dau.onchange = () => { if (o.bat_dau.value) { const bd = new Date(o.bat_dau.value + ":00+07:00"); o.ket_thuc.value = gioVN(new Date(bd.getTime() + Math.max(doDai, 0)).toISOString()); } };
  o.ket_thuc.onchange = () => { if (o.bat_dau.value && o.ket_thuc.value) doDai = new Date(o.ket_thuc.value + ":00+07:00") - new Date(o.bat_dau.value + ":00+07:00"); };
  let mau = v.mau || "";
  const oMau = h("div", { class: "chon-mau" }, ["", ...MAU_CV].map((m) => h("button", { type: "button", class: "o-mau" + (m === mau ? " dang" : "") + (m ? "" : " khong-mau"), title: m || "Không màu",
    style: m ? `background:${m}` : "", onclick: (e) => { mau = m; oMau.querySelectorAll(".o-mau").forEach((b) => b.classList.remove("dang")); e.currentTarget.classList.add("dang"); } })));

  const lienQuan = oChonNhieu((v.lien_quan || []).map((id) => ({ id })), (x) => tenNguoi(x.id), (them) => {
    const s = chon(nguoi, "", "+ Thêm người liên quan"); s.onchange = () => { if (s.value) them({ id: +s.value }); s.value = ""; }; return s;
  });
  const khachDau = (v.khach || []).map((x) => ({ id: x.khach_id, nhan: x.ten ? `${x.ma_kh} — ${x.ten}` : x.ma_kh }));
  if (khachSan) khachDau.push({ id: khachSan.id, nhan: `${khachSan.ma_kh} — ${khachSan.ten}` });
  const khach = oChonNhieu(khachDau, (x) => x.nhan, (them) => {
    if (!co("khach_hang")) return h("span", { class: "nho" }, "Bạn không có quyền xem khách hàng.");
    const tim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách để thêm…" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/khach?so_dong=6&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = (d && d.khach) || [];
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); them({ id: x.id, nhan: `${x.ma_kh} — ${x.ten}` }); kq.replaceChildren(); tim.value = ""; } },
        `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)) : [h("span", { class: "nho" }, "Không thấy khách.")]));
    }, 350); };
    return h("div", {}, tim, kq);
  });
  const nhan = (t, e, bb, ghi) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);
  let cha = chaSan ? { id: chaSan.id, nhan: `${chaSan.ma} — ${chaSan.ten}` } : v.cha ? { id: v.cha.id || v.cha_id, nhan: v.cha.id ? `${v.cha.ma} — ${v.cha.ten}` : v.cha.ma } : null;
  const chaDau = cha ? cha.id : null;
  const cot1 = h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin công việc"),
    nhan("Tên công việc", o.ten, true),
    h("div", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Thời gian thực hiện"), h("div", { class: "hang-tg" }, o.bat_dau, h("span", {}, "→"), o.ket_thuc)),
    duAnDs.length ? nhan("Dự án", o.du_an_id) : null,
    h("div", { class: "hang-2" }, nhan("Dự kiến hoàn thành", o.du_kien_xong), nhan("Mức độ", o.muc_do)),
    h("label", { class: "o-check" }, o.quan_trong, " ★ Công việc quan trọng (hiện ở Tổng quan của người làm / người giao)"),
    nhan("Nội dung", o.noi_dung),
    nhan("Người thực hiện", o.nguoi_lam_id, true, doiNguoiDuoc ? (moi ? "Mặc định là bạn." : null) : "Chỉ người giao việc (hoặc quản lý) đổi được người thực hiện."),
    nhan("Người liên quan", lienQuan.e, false, "Người liên quan xem được việc này."),
    h("div", { class: "o-form" }, h("span", {}, "Khách hàng liên quan"), khach.e));
  const cot2 = h("section", { class: "the cot-form" }, h("h3", {}, "Phân loại"),
    nhan("Loại công việc", o.loai_id, false, co("cai_dat_crm") ? "Thêm / sửa loại ở Cài đặt → Loại công việc." : null),
    h("div", { class: "o-form" }, h("span", {}, "Màu"), oMau),
    nhan("Mã công việc", h("input", { value: v.ma || "(tự sinh khi lưu)", disabled: true })),
    nhan("Khối lượng", o.khoi_luong),
    cha ? h("div", { class: "o-form" }, h("span", {}, "Việc cha"), h("div", { class: "chip-ds" }, h("span", { class: "chip" }, cha.nhan,
      moi ? null : h("button", { type: "button", title: "Bỏ việc cha", onclick: (e) => { cha = null; e.currentTarget.parentElement.remove(); } }, "×")))) : null);

  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const d = { ten: o.ten.value, bat_dau: o.bat_dau.value, ket_thuc: o.ket_thuc.value, du_kien_xong: o.du_kien_xong.value || null,
        muc_do: o.muc_do.value, noi_dung: o.noi_dung.value, loai_id: o.loai_id.value ? +o.loai_id.value : null, mau,
        khoi_luong: o.khoi_luong.value === "" ? null : o.khoi_luong.value, lien_quan: lienQuan.ids(), khach: khach.ids(),
        quan_trong: o.quan_trong.checked, du_an_id: o.du_an_id.value ? +o.du_an_id.value : null };
      if (doiNguoiDuoc) d.nguoi_lam_id = +o.nguoi_lam_id.value;
      if ((cha ? cha.id : null) !== chaDau || (moi && cha)) d.cha_id = cha ? cha.id : null;
      const r = await thu(() => moi ? api("POST", "/api/cong-viec", d) : api("PUT", "/api/cong-viec/" + v.id, d));
      thongBao(moi ? `Đã thêm công việc ${r.ma}` : "Đã lưu");
      dieuHuong("#/cong-viec/" + r.id);
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  const ve = khachSan ? "#/khach/" + khachSan.id + "/cong-viec" : gioSan ? "#/cong-viec/lich" : duAnSan ? "#/du-an/" + duAnSan.id : chaSan ? `#/cong-viec/${chaSan.id}/con` : moi ? "#/cong-viec" : "#/cong-viec/" + v.id;
  khung("viec", "Công việc", tabViec(""), [
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, moi ? (chaSan ? "Thêm việc con" : "Thêm mới công việc") : `Sửa công việc ${v.ma}`),
      h("button", { class: "nut", onclick: () => dieuHuong(ve) }, "Huỷ"), h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, moi ? "Thêm mới" : "Lưu")),
    h("div", { class: "form-viec" }, cot1, cot2)]);
  o.ten.focus();
}

// 06/12/2026 Lượt 2B: trang chi tiết công việc — nút trạng thái theo vai (người làm / người giao), sửa tại chỗ (nhấp đúp),
// tab Trao đổi · Khách hàng · Việc con · Việc liên quan · Tệp đính kèm · Nhật ký.
const TEN_NUT_TT = (v, moi) => moi === "dang_lam" ? (v.trang_thai === "moi" ? "▶ Bắt đầu làm" : v.trang_thai === "xong" ? "Mở lại" : "↩ Trả lại")
  : moi === "cho_xac_nhan" ? "✓ Báo đã xong" : moi === "xong" ? (v.trang_thai === "cho_xac_nhan" ? "✓ Xác nhận hoàn thành" : "✓ Hoàn thành")
  : moi === "huy" ? "Huỷ việc" : moi === "moi" ? "Khôi phục" : moi;

async function doiTrangThaiCv(v, moi) {
  const canLyDo = moi === "huy" || (moi === "dang_lam" && ["cho_xac_nhan", "xong"].includes(v.trang_thai));
  const canSao = moi === "xong" && v.nguoi_lam_id !== S.toi.id;
  const d = { trang_thai: moi };
  if (canLyDo || canSao) {
    const lyDo = h("textarea", { rows: 3, placeholder: moi === "huy" ? "Vì sao huỷ?" : "Cần làm lại / bổ sung gì?" });
    let sao = 0;
    const oSao = h("div", { class: "chon-sao", role: "radiogroup", "aria-label": "Đánh giá" }, [1, 2, 3, 4, 5].map((n) => h("button", { type: "button", "aria-label": n + " sao", onclick: () => {
      sao = n; oSao.querySelectorAll("button").forEach((b, i) => b.classList.toggle("dang", i < n));
    } }, "★")));
    const ok = await hop(TEN_NUT_TT(v, moi).replace(/^[^A-Za-zÀ-ỹ]+/, ""), [
      canSao ? [h("p", { class: "nho", style: "margin:0" }, `Đánh giá kết quả của ${tenNguoi(v.nguoi_lam_id)} (1–5 sao):`), oSao] : null,
      canLyDo ? [h("p", { class: "nho", style: "margin:0" }, "Lý do (người làm sẽ thấy trong Trao đổi):"), lyDo] : null,
      moi === "xong" && v.so_con > v.so_con_xong ? h("p", { class: "canh-bao", style: "margin:0" }, `Còn ${v.so_con - v.so_con_xong} việc con chưa xong.`) : null,
      moi === "xong" && (v.khach || []).length ? h("p", { class: "nho", style: "margin:0" }, "Khách liên quan sẽ được tính là đã chăm sóc (cập nhật Liên hệ lần cuối).") : null],
      [{ ten: "Lưu", lam: () => {
        if (canSao && !sao) { thongBao("Chọn số sao", true); return false; }
        if (canLyDo && !lyDo.value.trim()) { thongBao("Phải ghi lý do", true); return false; }
        d.sao = sao || null; d.ly_do = lyDo.value;
      } }]);
    if (!ok) return;
  }
  await thu(() => api("POST", `/api/cong-viec/${v.id}/trang-thai`, d));
  thongBao("Đã chuyển sang \"" + TT_CV[moi][0] + "\"");
  chay();
}

// Ô sửa tại chỗ: nhấp đúp -> ô nhập; đổi xong tự lưu (PUT 1 trường).
function oSuaCv(v, truong, hien, taoO) {
  const sp = h("span", {}, hien === null || hien === undefined || hien === "" ? "—" : hien);
  if (!v.sua_duoc || !taoO) return sp;
  sp.classList.add("sua-duoc"); sp.title = "Nhấp đúp để sửa";
  sp.ondblclick = () => {
    const [o, lay] = taoO();
    const luu = async () => {
      const gt = lay();
      if (gt === undefined) { chay(); return; }
      try { await thu(() => api("PUT", "/api/cong-viec/" + v.id, { [truong]: gt })); thongBao("Đã lưu"); } catch (_) { /* đã báo */ }
      chay();
    };
    o.onchange = luu;
    o.onkeydown = (e) => { if (e.key === "Escape") chay(); };
    sp.replaceWith(o); o.focus();
  };
  return sp;
}

async function trangCtViec(id, tab) {
  const v = await thu(() => api("GET", "/api/cong-viec/" + id));
  tab = tab || "trao-doi";
  const l = loaiCv(v.loai_id);
  const dong = (t, gt) => [h("span", {}, t), gt instanceof Node ? gt : h("span", {}, gt === null || gt === undefined || gt === "" ? "—" : gt)];
  const nguoi = dangDung(S.ch.nguoi_dung);
  const thongTin = h("div", { class: "dong-tt", style: "padding:14px" },
    dong("Thời gian bắt đầu", oSuaCv(v, "bat_dau", ngayGio(v.bat_dau), () => { const o = h("input", { type: "datetime-local", value: gioVN(v.bat_dau) }); return [o, () => o.value || undefined]; })),
    dong("Thời gian kết thúc", oSuaCv(v, "ket_thuc", h("span", { class: v.cham ? "chu-do" : "" }, ngayGio(v.ket_thuc) + (v.cham ? " · Chậm tiến độ" : "")), () => { const o = h("input", { type: "datetime-local", value: gioVN(v.ket_thuc) }); return [o, () => o.value || undefined]; })),
    dong("Dự kiến hoàn thành", oSuaCv(v, "du_kien_xong", v.du_kien_xong ? ngayGio(v.du_kien_xong) : "", () => { const o = h("input", { type: "datetime-local", value: gioVN(v.du_kien_xong) }); return [o, () => o.value || null]; })),
    dong("Mức độ", oSuaCv(v, "muc_do", nhanMucDo(v.muc_do), () => { const o = h("select", {}, Object.entries(MUC_DO_CV).map(([m, [t]]) => h("option", { value: m, selected: m === v.muc_do }, t))); return [o, () => o.value]; })),
    dong("Người thực hiện", v.doi_nguoi_lam ? oSuaCv(v, "nguoi_lam_id", tenNguoi(v.nguoi_lam_id), () => { const o = chon(nguoi, v.nguoi_lam_id); return [o, () => +o.value]; }) : tenNguoi(v.nguoi_lam_id)),
    dong("Người giao", tenNguoi(v.nguoi_giao_id)),
    dong("Người liên quan", (v.lien_quan || []).map(tenNguoi).join(", ")),
    dong("Loại công việc", oSuaCv(v, "loai_id", l ? l.ten + (l.bo_phan_id ? ` · ${tenPhong(l.bo_phan_id)}` : "") : "", () => { const o = chon(dangDung(S.ch.loai_cong_viec), v.loai_id, "— Chưa chọn —"); return [o, () => o.value ? +o.value : null]; })),
    dong("Khối lượng", oSuaCv(v, "khoi_luong", v.khoi_luong ?? "", () => { const o = h("input", { type: "number", min: 0, step: "any", value: v.khoi_luong ?? "" }); return [o, () => o.value === "" ? null : o.value]; })),
    v.du_an ? dong("Dự án", v.du_an.id ? h("a", { href: "#/du-an/" + v.du_an.id }, `${v.du_an.ma} — ${v.du_an.ten}`) : h("span", { class: "nho" }, v.du_an.ma + " (dự án riêng tư, bạn không tham gia)")) : null,
    v.quy_trinh ? dong("Quy trình mẫu", v.quy_trinh.ten) : null,
    v.luat_nhac ? dong("Tạo tự động", "Luật nhắc: " + v.luat_nhac.ten) : null,
    v.lich_tuyen ? dong("Lịch đi tuyến", h("a", { href: "#/cong-viec/di-tuyen/" + v.lich_tuyen.id }, v.lich_tuyen.mo_ta + (v.lich_tuyen.huy ? " (đã huỷ)" : ""))) : null,
    v.cha ? dong("Việc cha", v.cha.id ? h("a", { href: "#/cong-viec/" + v.cha.id }, `${v.cha.ma} — ${v.cha.ten}`) : h("span", { class: "nho" }, v.cha.ma + " (không thuộc phạm vi bạn xem)")) : null,
    v.trang_thai === "xong" ? dong("Hoàn thành lúc", ngayGio(v.xong_luc)) : null,
    v.sao ? dong("Đánh giá", h("span", { class: "sao-hien", title: v.sao + " sao" }, "★".repeat(v.sao) + "☆".repeat(5 - v.sao))) : null,
    dong("Ngày tạo", ngayGio(v.tao_luc)));
  const trai = h("div", { class: "the ct-trai" },
    h("div", { class: "dau-ct-viec", style: v.mau ? `border-left-color:${v.mau}` : "" },
      v.sua_duoc ? h("button", { class: "nut-qt" + (v.quan_trong ? " dang" : ""), title: v.quan_trong ? "Bỏ đánh dấu quan trọng" : "Đánh dấu quan trọng",
        "aria-label": "Quan trọng", onclick: async () => { await thu(() => api("PUT", "/api/cong-viec/" + v.id, { quan_trong: !v.quan_trong })); chay(); } }, v.quan_trong ? "★" : "☆")
        : v.quan_trong ? h("span", { class: "nut-qt dang", title: "Công việc quan trọng" }, "★") : null,
      h("div", { style: "flex:1;min-width:0" }, h("div", { class: "nho" }, v.ma), h("h2", {}, oSuaCv(v, "ten", v.ten, () => { const o = h("input", { value: v.ten, maxlength: 255 }); return [o, () => o.value.trim() || undefined]; })),
        h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;align-items:center" }, nhanTtCv(v), nhanMucDo(v.muc_do), nhanLoaiCv(v.loai_id)))),
    (v.nut_trang_thai || []).length ? h("div", { class: "nut-tt" }, v.nut_trang_thai.map((m) => h("button", { class: "nut " + (m === "huy" ? "do" : ["xong", "cho_xac_nhan"].includes(m) ? "chinh" : ""), onclick: () => doiTrangThaiCv(v, m) }, TEN_NUT_TT(v, m)))) : null,
    h("div", { class: "khoi", style: "padding:0" }, h("div", { class: "tieu-de-khoi", style: "padding:12px 14px 0" }, "Thông tin", v.sua_duoc ? h("span", { class: "nho" }, " · nhấp đúp vào ô để sửa") : null), thongTin),
    h("div", { class: "khoi" }, h("div", { class: "tieu-de-khoi" }, "Nội dung"), h("div", { class: "nd-viec" }, v.noi_dung || h("span", { class: "nho" }, "(không có)"))),
    h("div", { class: "khoi", style: "display:flex;gap:8px;flex-wrap:wrap" },
      v.sua_duoc ? h("button", { class: "nut", onclick: () => dieuHuong(`#/cong-viec/${v.id}/sua`) }, "Sửa tất cả") : null,
      v.xoa_duoc ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá công việc ${v.ma}: ${v.ten}?`))) return;
        await thu(() => api("DELETE", "/api/cong-viec/" + v.id)); thongBao("Đã xoá"); dieuHuong("#/cong-viec");
      } }, "Xoá") : null));

  const tabs = [["trao-doi", `Trao đổi (${v.so_trao_doi || 0})`], ["khach", `Khách hàng (${(v.khach || []).length})`], ["con", `Việc con (${v.so_con || 0})`],
    ["lien-quan", `Việc liên quan (${(v.lien_ket || []).length + (v.lien_ket_an || 0)})`], ["tep", `Tệp (${(v.tep || []).length})`], ["nhat-ky", "Nhật ký"]];
  const vungTab = h("div", {});
  const phai = h("div", { class: "the" }, h("nav", { class: "tab-ct" }, tabs.map(([ma, ten]) => h("a", { href: `#/cong-viec/${v.id}/${ma}`, class: ma === tab ? "dang" : "" }, ten))), vungTab);
  khung("viec", "Công việc", tabViec(""), [h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/cong-viec" }, "‹ Danh sách công việc")), h("div", { class: "ct ct-viec" }, trai, phai)]);
  if (tab === "khach") vungTab.append(tabKhachCv(v));
  else if (tab === "con") vungTab.append(tabConCv(v));
  else if (tab === "lien-quan") vungTab.append(tabLienQuanCv(v));
  else if (tab === "tep") vungTab.append(tabTepCv(v));
  else if (tab === "nhat-ky") vungTab.append(await tabNhatKyCv(v));
  else vungTab.append(await tabTraoDoiCv(v));
}

async function tabTraoDoiCv(v) {
  const o = h("textarea", { placeholder: "Báo tiến độ, hỏi thêm, gửi kết quả… Chọn \"@ Nhắc tên\" để nhắc đồng nghiệp" });
  const mau = chon(S.ch.mau_tra_loi_cv || [], "", "Mẫu trả lời nhanh…");
  mau.onchange = () => { const m = timTheoId(S.ch.mau_tra_loi_cv, +mau.value); if (m) { o.value = (o.value ? o.value + "\n" : "") + m.noi_dung; o.focus(); } mau.value = ""; };
  const nguoiNhac = dangDung(S.ch.nguoi_dung).filter((u) => u.id !== S.toi.id);
  const nhacTen = chon(nguoiNhac, "", "@ Nhắc tên…");
  nhacTen.onchange = () => { const u = timTheoId(nguoiNhac, +nhacTen.value); if (u) { o.value = (o.value && !/\s$/.test(o.value) ? o.value + " " : o.value) + "@" + u.ho_ten + " "; o.focus(); } nhacTen.value = ""; };
  const gui = async (e) => {
    if (!o.value.trim()) return;
    const nut = e && e.target; if (nut) nut.disabled = true;
    try {
      const nhac = nguoiNhac.filter((u) => o.value.includes("@" + u.ho_ten)).map((u) => u.id);
      await thu(() => api("POST", `/api/cong-viec/${v.id}/trao-doi`, { noi_dung: o.value, nhac }));
      chay();
    } catch (_) { if (nut) nut.disabled = false; }
  };
  o.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) gui(); });
  const ds = await thu(() => api("GET", `/api/cong-viec/${v.id}/trao-doi`));
  return h("div", {}, h("div", { class: "soan" }, o, h("div", { class: "hang" }, mau, nhacTen, h("span", { class: "nho", style: "flex:1" }, "Ctrl + Enter để gửi"), h("button", { class: "nut chinh", onclick: gui }, "Gửi"))),
    ds.length ? ds.map((t) => h("div", { class: "td " + (t.loai === "he_thong" ? "he-thong" : "") },
      h("div", { class: "anh" }, (t.nguoi || "?").trim().slice(0, 1).toUpperCase()),
      h("div", {}, h("div", { class: "dau-td" }, h("span", {}, h("b", {}, t.nguoi), " ", h("span", { class: "nho" }, ngayGio(t.tao_luc)))),
        h("div", { class: "nd" }, ...ndTraoDoi(t)), (t.nhac || []).length ? h("div", { class: "nho" }, "Nhắc: " + t.nhac.map((x) => x.ten).join(", ")) : null)))
      : h("div", { class: "trong" }, "Chưa có trao đổi."));
}

function tabKhachCv(v) {
  const ids = (v.khach || []).map((x) => x.khach_id);
  const luu = async (moi) => { await thu(() => api("PUT", "/api/cong-viec/" + v.id, { khach: moi })); thongBao("Đã lưu"); chay(); };
  let them = null;
  if (v.sua_duoc && co("khach_hang")) {
    const tim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách để gắn thêm…" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/khach?so_dong=6&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = ((d && d.khach) || []).filter((x) => !ids.includes(x.id));
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); luu([...ids, x.id]); } }, `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)) : [h("span", { class: "nho" }, "Không thấy khách.")]));
    }, 350); };
    them = h("div", { class: "o-them-tab" }, tim, kq);
  }
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("p", { class: "nho", style: "margin:0" }, "Hoàn thành công việc = các khách này được tính đã chăm sóc (cập nhật Liên hệ lần cuối)."),
    (v.khach || []).length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, v.khach.map((x) => h("tr", {},
      h("td", { class: "nho" }, x.ma_kh), h("td", {}, x.id ? h("a", { href: "#/khach/" + x.id }, x.ten) : h("span", { class: "nho" }, "(không thuộc phạm vi bạn xem)")),
      h("td", {}, x.sdt || ""),
      h("td", { style: "text-align:right" }, v.sua_duoc ? h("button", { class: "nut", title: "Bỏ khách khỏi công việc", onclick: async () => {
        if (await xacNhan(`Bỏ khách ${x.ma_kh} khỏi công việc này?`)) luu(ids.filter((i) => i !== x.khach_id));
      } }, "Bỏ") : null)))))) : h("div", { class: "trong" }, "Chưa gắn khách nào."),
    them);
}

function tabConCv(v) {
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" },
      h("span", { class: "nho", style: "flex:1" }, v.so_con ? `Đã xong / huỷ ${v.so_con_xong} / ${v.so_con} việc con.` : "Chia việc lớn thành các bước nhỏ, giao cho từng người."),
      co("cong_viec", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong(`#/cong-viec/them/c${v.id}`) }, "+ Thêm việc con") : null),
    v.so_con ? h("div", { class: "thanh-ht" }, h("div", { style: `width:${Math.round(100 * v.so_con_xong / v.so_con)}%;background:#16a34a` })) : null,
    (v.con || []).length ? bangViec(v.con) : h("div", { class: "trong" }, v.so_con ? "Bạn không được xem các việc con này." : "Chưa có việc con."),
    v.so_con > (v.con || []).length && (v.con || []).length ? h("div", { class: "nho" }, `Còn ${v.so_con - v.con.length} việc con không thuộc phạm vi bạn xem.`) : null);
}

function tabLienQuanCv(v) {
  const lk = (khac, bo) => thu(() => api("POST", `/api/cong-viec/${v.id}/lien-ket`, { cong_viec_id: khac, bo })).then(() => { thongBao("Đã lưu"); chay(); });
  let them = null;
  if (v.sua_duoc) {
    const tim = h("input", { type: "search", placeholder: "Gõ tên / mã công việc để liên kết…" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/cong-viec?so_dong=8&q=" + encodeURIComponent(q)).catch(() => null);
      const da = new Set((v.lien_ket || []).map((x) => x.id));
      const ds = ((d && d.viec) || []).filter((x) => x.id !== v.id && !da.has(x.id));
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); lk(x.id); } }, `${x.ma} — ${x.ten}`)) : [h("span", { class: "nho" }, "Không thấy công việc.")]));
    }, 350); };
    them = h("div", { class: "o-them-tab" }, tim, kq);
  }
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    (v.lien_ket || []).length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, v.lien_ket.map((x) => h("tr", {},
      h("td", { class: "nho" }, x.ma), h("td", {}, h("a", { href: "#/cong-viec/" + x.id }, x.ten)), h("td", {}, tenNguoi(x.nguoi_lam_id)), h("td", {}, nhanTtCv(x)),
      h("td", { style: "text-align:right" }, v.sua_duoc ? h("button", { class: "nut", onclick: () => lk(x.id, true) }, "Bỏ") : null)))))) : h("div", { class: "trong" }, "Chưa có công việc liên quan."),
    v.lien_ket_an ? h("div", { class: "nho" }, `Còn ${v.lien_ket_an} công việc liên quan không thuộc phạm vi bạn xem.`) : null,
    them);
}

const coTep = (b) => b >= 1048576 ? (b / 1048576).toFixed(1).replace(".", ",") + " MB" : Math.max(1, Math.round(b / 1024)) + " KB";
function tabTepCv(v) {
  let them = null;
  if (v.sua_duoc) {
    const o = h("input", { type: "file", multiple: true });
    o.onchange = async () => {
      for (const f of o.files) {
        if (f.size > 10 * 1048576) { thongBao(`"${f.name}" quá 10 MB`, true); continue; }
        const fd = new FormData(); fd.append("tep", f);
        try { await thu(() => api("POST", `/api/cong-viec/${v.id}/tep`, fd)); } catch (_) { /* đã báo */ }
      }
      chay();
    };
    them = h("label", { class: "nut o-tai-tep" }, "+ Đính kèm tệp", o);
  }
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Tối đa 10 MB / tệp, 30 tệp / việc. Không nhận tệp chạy được (.exe, .bat…)."), them),
    (v.tep || []).length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, v.tep.map((t) => h("tr", {},
      h("td", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); thu(() => taiTep(`/api/cong-viec/${v.id}/tep/${t.id}`, t.ten)); } }, "📎 " + t.ten)),
      h("td", { class: "nho" }, coTep(t.kich_thuoc)), h("td", { class: "nho" }, t.nguoi + " · " + ngayGio(t.tao_luc)),
      h("td", { style: "text-align:right" }, v.sua_duoc || t.nguoi_dung_id === S.toi.id ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá tệp "${t.ten}"?`))) return;
        await thu(() => api("DELETE", `/api/cong-viec/${v.id}/tep/${t.id}`)); thongBao("Đã xoá"); chay();
      } }, "Xoá") : null)))))) : h("div", { class: "trong" }, "Chưa có tệp đính kèm."));
}

const TEN_HD_CV = { tao: "Tạo công việc", sua: "Sửa", xoa: "Xoá", doi_trang_thai: "Đổi trạng thái" };
const TEN_TRUONG_CV = { ten: "Tên", noi_dung: "Nội dung", bat_dau: "Bắt đầu", ket_thuc: "Kết thúc", du_kien_xong: "Dự kiến hoàn thành", muc_do: "Mức độ",
  loai_id: "Loại", mau: "Màu", khoi_luong: "Khối lượng", nguoi_lam_id: "Người thực hiện", cha_id: "Việc cha", trang_thai: "Trạng thái", sao: "Sao",
  lien_quan: "Người liên quan", khach: "Khách hàng", ly_do: "Lý do", du_an_id: "Dự án", quan_trong: "Quan trọng" };
function moTaCv(f, gt) {
  if (gt === null || gt === undefined || gt === "" || (Array.isArray(gt) && !gt.length)) return "—";
  if (["bat_dau", "ket_thuc", "du_kien_xong"].includes(f)) return ngayGio(gt);
  if (f === "nguoi_lam_id") return tenNguoi(gt);
  if (f === "lien_quan") return gt.map(tenNguoi).join(", ");
  if (f === "muc_do") return (MUC_DO_CV[gt] || [gt])[0];
  if (f === "trang_thai") return (TT_CV[gt] || [gt])[0];
  if (f === "loai_id") return (loaiCv(gt) || {}).ten || gt;
  if (f === "khach") return gt.length + " khách";
  if (f === "quan_trong") return gt ? "Có" : "Không";
  if (f === "du_an_id") return "#" + gt;
  if (f === "noi_dung") return String(gt).length > 80 ? String(gt).slice(0, 80) + "…" : gt;
  return String(gt);
}
async function tabNhatKyCv(v) {
  const ds = await thu(() => api("GET", `/api/cong-viec/${v.id}/nhat-ky`));
  return h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, h("th", {}, "Lúc"), h("th", {}, "Người"), h("th", {}, "Việc"), h("th", {}, "Chi tiết"))),
    h("tbody", {}, ds.map((n) => h("tr", {}, h("td", {}, ngayGio(n.luc)), h("td", {}, n.nguoi), h("td", {}, TEN_HD_CV[n.hanh_dong] || n.hanh_dong),
      h("td", { style: "white-space:normal" }, n.hanh_dong === "tao" ? "" : Object.keys(Object.assign({}, n.truoc, n.sau)).slice(0, 8).map((f) =>
        h("div", {}, h("span", { class: "nho" }, (TEN_TRUONG_CV[f] || f) + ": "), f === "ly_do" ? n.sau[f] : `${moTaCv(f, (n.truoc || {})[f])} → ${moTaCv(f, (n.sau || {})[f])}`))))))));
}

async function tabCongViecKhach(k) {
  const d = await thu(() => api("GET", `/api/cong-viec?khach_id=${k.id}&so_dong=100`));
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Công việc có gắn khách này (bạn được xem)."),
      co("cong_viec", "them") ? h("button", { class: "nut", onclick: () => dieuHuong(`#/cong-viec/quy-trinh/k${k.id}`) }, "+ Theo quy trình mẫu") : null,
      co("cong_viec", "them") ? h("button", { class: "nut chinh", onclick: () => dieuHuong(`#/cong-viec/them/k${k.id}`) }, "+ Thêm công việc") : null),
    d.viec.length ? bangViec(d.viec) : h("div", { class: "trong" }, "Chưa có công việc nào gắn khách này."));
}

// ---------------------------------------------------------------- cài đặt (05/12/2026 Lượt 0: hiện theo ô quyền của nhóm)
const DM = {
  giai_doan: ["Mối quan hệ", [["ten", "Tên", "chu"], ["mau", "Màu", "mau"], ["so_ngay_dung_quen", "Số ngày đừng quên", "so_trong"], ["dinh_nghia", "Mô tả / định nghĩa (hiện khi rê chuột)", "chu_dai"], ["thu_tu", "Thứ tự", "so"], ["mac_dinh", "Mặc định cho khách mới", "co"], ["can_ly_do", "Bắt buộc ghi lý do", "co"], ["an", "Ẩn", "co"]]],
  nguon: ["Nguồn khách hàng", [["ten", "Tên", "chu"], ["cha_id", "Nguồn cha", "nguon_cha"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  nhom: ["Nhóm khách hàng", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  mo_hinh: ["Mô hình hoạt động", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  truong_rieng: ["Định nghĩa dữ liệu", [["ten", "Tên thuộc tính", "chu"], ["ma", "Mã", "ma"], ["kieu", "Dạng dữ liệu", "kieu"], ["lua_chon", "Danh sách chọn (mỗi dòng 1 lựa chọn; dạng Nhãn: chữ hiển thị)", "ds"], ["bat_buoc", "Bắt buộc", "co"], ["an_khi_them", "Ẩn khi thêm mới", "co"], ["do_rong", "Độ rộng cột (1x = 100px)", "so"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  mau_trao_doi: ["Khung trao đổi mẫu", [["ten", "Tên", "chu"], ["noi_dung", "Nội dung", "chu_dai"]]],
  // 06/12/2026 Lượt 2A: loại công việc (gộp "nhãn" + "loại" của phần mềm cũ; mã không đổi khi đổi tên) + mẫu trả lời nhanh.
  loai_cong_viec: ["Loại công việc", [["ten", "Tên", "chu"], ["ma", "Mã", "ma"], ["bo_phan_id", "Bộ phận sở hữu", "bo_phan"], ["mau", "Màu", "mau"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  mau_tra_loi_cv: ["Mẫu trả lời nhanh", [["ten", "Tên", "chu"], ["noi_dung", "Nội dung", "chu_dai"]]],
  ly_do_that_bai: ["Lý do thất bại", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],  // 07/12/2026 Lượt 3A: dùng chung mọi chiến dịch
  // 08/12/2026 Lượt 4A: danh mục bán hàng (tách rõ, không trùng tên)
  nhom_san_pham: ["Nhóm sản phẩm", [["ten", "Tên", "chu"], ["cha_id", "Nhóm cha", "cha"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  thuong_hieu: ["Thương hiệu", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  xuat_xu: ["Xuất xứ", [["ten", "Tên quốc gia", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  don_vi_tinh: ["Đơn vị tính", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  nguon_don: ["Nguồn đơn hàng", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
  hinh_thuc_tt: ["Hình thức thanh toán", [["ten", "Tên", "chu"], ["thu_tu", "Thứ tự", "so"], ["an", "Ẩn", "co"]]],
};
const KIEU = { chu: "Chữ 1 dòng", so: "Số", chu_dai: "Chữ nhiều dòng", hop_tich: "Ô tích", chon_1: "Chọn 1", chon_nhieu: "Chọn nhiều", nhan: "Nhãn (chỉ hiện chữ)", lien_ket: "Đường link", ngay_gio: "Ngày giờ", ngay: "Ngày" };
const GIOI_TINH = { nam: "Nam", nu: "Nữ", khac: "Khác" };
const TAB_CD = [
  ["phan_quyen", "Phân quyền", () => co("quan_ly_quyen")],
  ["nguoi_dung", "Người dùng", () => co("quan_ly_nguoi_dung")],
  ["phong_ban", "Phòng ban", () => co("quan_ly_phong_ban")],
  ["he_thong", "Cấu hình hệ thống", () => co("cai_dat_crm")],
  ["thu_hoi", "Luật thu hồi khách", () => co("cai_dat_crm")],  // 06/12/2026 Lượt 1G
  ["quy_trinh", "Quy trình mẫu", () => co("cai_dat_crm")],  // 06/12/2026 Lượt 2F
  ["luat_nhac", "Luật nhắc chăm sóc", () => co("cai_dat_crm")],  // 06/12/2026 Lượt 2H
  ["luat_mqh", "Luật đổi mối quan hệ", () => co("cai_dat_crm")],  // 07/12/2026 Lượt 3F
  ["quy_trinh_ban", "Quy trình duyệt (bán hàng)", () => co("cai_dat_crm")],  // 08/12/2026 Lượt 4B
  ["phap_nhan", "Thông tin công ty (mẫu in)", () => co("cai_dat_crm")],  // 08/12/2026 Lượt 4F
  ...Object.entries(DM).map(([m, [t]]) => [m, t, () => co("cai_dat_crm")]),
  ["thung_rac", "Thùng rác", () => co("xoa_han_khach")],
  ["ket_noi", "Kết nối (tổng đài, tin nhắn)", () => !!(S.toi && S.toi.admin)],  // 09/12/2026 Lượt 6A
];
const tabCaiDatDuoc = () => TAB_CD.filter((t) => t[2]());
const tabCaiDat = (dang) => tabCaiDatDuoc().map(([m, t]) => [t, "#/cai-dat/" + m, dang === m]);
const tenPhong = (id) => (timTheoId(S.ch.bo_phan, id) || {}).ten || "—";
const tenNhomQ = (id) => (timTheoId(S.ch.nhom_quyen, id) || {}).ten || "—";

// Xếp danh sách có cha_id thành cây: [[mục, cấp], ...] theo thứ tự hiển thị.
function xepCay(ds) {
  const ids = new Set(ds.map((x) => x.id)), con = new Map(), ra = [], da = new Set();
  for (const x of ds) { const c = x.cha_id && ids.has(x.cha_id) ? x.cha_id : 0; if (!con.has(c)) con.set(c, []); con.get(c).push(x); }
  const di = (id, cap) => { for (const x of con.get(id) || []) { if (da.has(x.id)) continue; da.add(x.id); ra.push([x, cap]); di(x.id, cap + 1); } };
  di(0, 0);
  for (const x of ds) if (!da.has(x.id)) ra.push([x, 0]);
  return ra;
}
function conChau(ds, id) {
  const ra = new Set([id]); let them = true;
  while (them) { them = false; for (const x of ds) if (x.cha_id && ra.has(x.cha_id) && !ra.has(x.id)) { ra.add(x.id); them = true; } }
  return ra;
}
const chonCay = (ds, giaTri, rong, bo) => chon(xepCay(ds.filter((x) => !bo || !bo.has(x.id))).map(([x, cap]) => ({ id: x.id, ten: "   ".repeat(cap) + x.ten })), giaTri, rong);

async function trangCaiDat(tab, phu) {
  const duoc = tabCaiDatDuoc();
  if (!duoc.length) { dieuHuong("#/khach"); return; }
  if (!duoc.some((t) => t[0] === tab)) tab = duoc[0][0];
  let nd;
  if (tab === "phan_quyen") nd = caiDatQuyen(+phu || null);
  else if (tab === "nguoi_dung") nd = caiDatNguoi();
  else if (tab === "phong_ban") nd = caiDatPhongBan(phu === "so-do");
  else if (tab === "he_thong") nd = caiDatHeThong();
  else if (tab === "thung_rac") nd = await caiDatThungRac();
  else if (tab === "thu_hoi") nd = await caiDatThuHoi();
  else if (tab === "luat_mqh") nd = await caiDatLuatMqh();
  else if (tab === "quy_trinh_ban") nd = await caiDatQuyTrinhBan();
  else if (tab === "phap_nhan") nd = await caiDatPhapNhan();
  else if (tab === "quy_trinh") nd = await caiDatQuyTrinh(phu);
  else if (tab === "luat_nhac") nd = await caiDatLuatNhac(phu);
  else if (tab === "ket_noi") nd = await caiDatKetNoi();
  else nd = caiDatDanhMuc(tab);
  khung("cai_dat", "Cài đặt", tabCaiDat(tab), nd);
}

// ---------- Phân quyền: cây nhóm bên trái, bảng ô tích bên phải
function caiDatQuyen(dangId) {
  const ds = S.ch.nhom_quyen || [], bq = S.ch.bang_quyen;
  const n = timTheoId(ds, dangId) || ds[0];
  const trai = h("div", { class: "the cay-nhom" },
    h("div", { class: "cay-dau" }, h("b", {}, "Nhóm quyền"), co("quan_ly_quyen", "them") ? h("button", { class: "nut", onclick: () => formNhomQuyen() }, "+ Thêm") : null),
    xepCay(ds).map(([x, cap]) => h("a", { href: "#/cai-dat/phan_quyen/" + x.id, class: n && x.id === n.id ? "dang" : "", style: `padding-left:${10 + cap * 16}px` },
      h("span", {}, x.ten), x.canh_bao ? h("span", { class: "cham-do", title: x.canh_bao }, "!") : null, h("span", { class: "nho", title: "Số người đang dùng" }, x.so_nguoi))));
  if (!n) return h("div", { class: "phan-quyen" }, trai);
  const suaDuoc = co("quan_ly_quyen", "sua") && !n.khoa && !(n.id === S.toi.nhom_quyen_id && !S.toi.admin);
  const tich = {};
  for (const d of bq.dong) tich[d.ma] = new Set(n.khoa ? d.cot : (n.quyen[d.ma] || []));
  const tenCot = Object.fromEntries(bq.cot.map((c) => [c.ma, c.ten]));
  const bang = h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-quyen" },
    h("thead", {}, h("tr", {}, h("th", {}, "Chức năng"), bq.cot.map((c) => h("th", {}, c.ten)))),
    h("tbody", {}, bq.dong.map((d) => h("tr", { class: d.cot.length ? "" : "tieu-de" },
      h("td", { style: `padding-left:${10 + d.cap * 18}px` }, d.ten, d.ghi_chu ? h("div", { class: "nho" }, d.ghi_chu) : null),
      bq.cot.map((c) => h("td", { class: "o" }, d.cot.includes(c.ma) ? h("input", { type: "checkbox", checked: tich[d.ma].has(c.ma), disabled: !suaDuoc, "aria-label": `${d.ten} — ${c.ten}`,
        onchange: (e) => { if (e.target.checked) tich[d.ma].add(c.ma); else tich[d.ma].delete(c.ma); } }) : null)))))));
  const luu = async () => {
    const moi = {}, doi = [];
    for (const d of bq.dong) {
      if (tich[d.ma].size) moi[d.ma] = [...tich[d.ma]];
      for (const c of d.cot) { const a = (n.quyen[d.ma] || []).includes(c), b = tich[d.ma].has(c); if (a !== b) doi.push(`${b ? "Bật" : "Tắt"}: ${d.ten} — ${tenCot[c]}`); }
    }
    if (!doi.length) { thongBao("Chưa thay đổi ô nào"); return; }
    const ok = await hop(`Lưu quyền nhóm "${n.ten}"?`, [h("p", { class: "nho", style: "margin:0" }, `${n.so_nguoi} người trong nhóm sẽ đổi quyền ngay khi lưu.`),
      h("ul", { style: "margin:0;padding-left:18px" }, doi.map((x) => h("li", {}, x)))], [{ ten: "Lưu thay đổi", lam: () => true }]);
    if (!ok) return;
    await thu(() => api("PUT", "/api/nhom-quyen/" + n.id, { quyen: moi }));
    thongBao("Đã lưu phân quyền"); await napCauHinh(); chay();
  };
  const nguoiTrong = co("quan_ly_nguoi_dung") ? S.ch.nguoi_dung.filter((u) => u.nhom_quyen_id === n.id && u.dang_dung) : null;
  const phai = h("div", { class: "the" },
    h("div", { class: "dau-nhom" }, h("div", { style: "flex:1;min-width:200px" }, h("h3", { style: "margin:0" }, n.ten), n.mo_ta ? h("div", { class: "nho" }, n.mo_ta) : null),
      co("quan_ly_quyen", "sua") && !n.khoa ? h("button", { class: "nut", onclick: () => formNhomQuyen(n) }, "Sửa tên / nhóm cha") : null,
      co("quan_ly_quyen", "xoa") && !n.khoa ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá nhóm quyền "${n.ten}"? (chỉ xoá được khi không còn ai trong nhóm)`))) return; await thu(() => api("DELETE", "/api/nhom-quyen/" + n.id)); thongBao("Đã xoá nhóm"); await napCauHinh(); dieuHuong("#/cai-dat/phan_quyen"); } }, "Xoá nhóm") : null,
      suaDuoc ? h("button", { class: "nut chinh", onclick: luu }, "Lưu thay đổi") : null),
    n.khoa ? h("div", { class: "canh-bao", style: "margin:0 12px 10px" }, "Nhóm Admin luôn có đủ mọi quyền, không sửa / xoá được. Luôn phải còn ít nhất 1 người trong nhóm này.") : null,
    !n.khoa && n.id === S.toi.nhom_quyen_id && !S.toi.admin ? h("div", { class: "canh-bao", style: "margin:0 12px 10px" }, "Đây là nhóm của chính bạn — không tự sửa được (nhờ người trong Nhóm Admin).") : null,
    n.canh_bao ? h("div", { class: "canh-bao do", style: "margin:0 12px 10px" }, n.canh_bao) : null,
    bang,
    nguoiTrong ? h("div", { style: "padding:12px" }, h("b", {}, `Người trong nhóm (${nguoiTrong.length})`), h("div", { class: "nho", style: "margin-top:4px" },
      nguoiTrong.length ? nguoiTrong.map((u) => u.ho_ten).join(" · ") : "Chưa có ai.")) : null);
  return h("div", { class: "phan-quyen" }, trai, phai);
}

async function formNhomQuyen(n) {
  n = n || {};
  const ds = S.ch.nhom_quyen || [];
  const ten = h("input", { value: n.ten || "", maxlength: 150 }), moTa = h("textarea", { rows: 2 }, n.mo_ta || "");
  const cha = chonCay(ds, n.cha_id, "— (không có)", n.id ? conChau(ds, n.id) : null);
  const chep = n.id ? null : chon(ds.filter((x) => !x.khoa), "", "— (để trống, tích ô sau)");
  await hop(n.id ? "Sửa nhóm quyền" : "Thêm nhóm quyền", h("div", { class: "luoi-form" },
    h("label", { class: "rong" }, h("span", { class: "bat-buoc" }, "Tên nhóm quyền"), ten), h("label", {}, "Nhóm cha (chỉ để xếp cây)", cha),
    chep ? h("label", {}, "Chép ô quyền từ nhóm", chep) : null, h("label", { class: "rong" }, "Mô tả", moTa)),
    [{ ten: "Lưu", lam: async () => {
      const d = { ten: ten.value, mo_ta: moTa.value, cha_id: cha.value ? +cha.value : null };
      if (chep && chep.value) d.quyen = timTheoId(ds, +chep.value).quyen;
      const r = await thu(() => n.id ? api("PUT", "/api/nhom-quyen/" + n.id, d) : api("POST", "/api/nhom-quyen", d));
      thongBao("Đã lưu"); await napCauHinh(); dieuHuong("#/cai-dat/phan_quyen/" + r.id);
    } }]);
}

// ---------- Người dùng
S.locND = { bo_phan_id: "", trang_thai: "dang", q: "" };
function caiDatNguoi() {
  const L = S.locND;
  const tbody = h("tbody");
  const ve = () => {
    const phong = L.bo_phan_id ? conChau(S.ch.bo_phan, +L.bo_phan_id) : null, q = L.q.trim().toLowerCase();
    const ds = S.ch.nguoi_dung.filter((u) => (L.trang_thai === "dang" ? u.dang_dung : !u.dang_dung) && (!phong || phong.has(u.bo_phan_id))
      && (!q || `${u.ho_ten} ${u.ten_dang_nhap || ""} ${u.email || ""} ${u.di_dong || ""}`.toLowerCase().includes(q)));
    tbody.replaceChildren(...(ds.length ? ds.map((u, i) => h("tr", { onclick: () => formNguoi(u) }, h("td", {}, i + 1), h("td", {}, u.ten_dang_nhap), h("td", {}, h("b", {}, u.ho_ten)),
      h("td", {}, u.email || ""), h("td", {}, u.bo_phan_id ? tenPhong(u.bo_phan_id) : "—"), h("td", {}, u.chuc_vu || ""), h("td", {}, u.may_le || ""), h("td", {}, u.ma_tiep_thi || ""),
      h("td", {}, u.nhom_quyen_id ? tenNhomQ(u.nhom_quyen_id) : h("span", { class: "loi-o" }, "Chưa có nhóm")),
      h("td", {}, u.dang_nhap_cuoi ? [ngayGio(u.dang_nhap_cuoi), h("div", { class: "nho" }, u.ip_cuoi || "")] : "—")))
      : [h("tr", {}, h("td", { colspan: 10, class: "trong" }, "Không có người dùng nào."))]));
  };
  const sPhong = chonCay(S.ch.bo_phan, L.bo_phan_id, "Chọn phòng ban"); sPhong.onchange = () => { L.bo_phan_id = sPhong.value; ve(); };
  const sTT = h("select", {}, h("option", { value: "dang", selected: L.trang_thai === "dang" }, "Đang sử dụng"), h("option", { value: "nghi", selected: L.trang_thai === "nghi" }, "Đã nghỉ / khoá"));
  sTT.onchange = () => { L.trang_thai = sTT.value; ve(); };
  const tim = h("input", { type: "search", placeholder: "Tìm tên, tên đăng nhập, email…", value: L.q }); tim.oninput = () => { L.q = tim.value; ve(); };
  ve();
  return [co("quan_ly_nguoi_dung", "them") ? khungDangKyCho() : null, h("div", { class: "thanh-loc" }, tim, sPhong, sTT, h("div", { style: "flex:1" }),
    co("quan_ly_nguoi_dung", "them") ? h("button", { class: "nut chinh", onclick: () => formNguoi() }, "+ Thêm mới") : null),
  h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {},
    ["#", "Tên đăng nhập", "Họ và tên", "Email", "Phòng ban", "Chức vụ", "Máy lẻ", "Mã tiếp thị liên kết", "Nhóm quyền", "Lần đăng nhập cuối"].map((t) => h("th", {}, t)))), tbody)),
  h("p", { class: "nho" }, "Người đã có tài khoản ở công ty khác: chỉ cần gõ đúng tên đăng nhập + phòng ban / chức vụ / nhóm quyền, giữ mật khẩu cũ.")];
}

// 10/12/2026: yêu cầu tự đăng ký chờ duyệt (người lạ điền ở trang đăng nhập; chưa vào được CRM tới khi Quản trị duyệt)
function khungDangKyCho() {
  const kh = h("div", { class: "the", style: "display:none;margin-bottom:12px;padding:12px" });
  const ve = async () => {
    let ds = [];
    try { ds = await api("GET", "/api/dang-ky"); } catch (_) { return; }
    if (!ds.length) { kh.style.display = "none"; return; }
    kh.style.display = "";
    kh.replaceChildren(h("b", {}, `Yêu cầu đăng ký chờ duyệt (${ds.length})`),
      h("div", { class: "nho", style: "margin:4px 0 8px" }, "Những người này tự đăng ký ở trang đăng nhập, chưa vào được CRM. Duyệt = tạo tài khoản với nhóm quyền / phòng ban bạn chọn."),
      h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, ds.map((y) => h("tr", {},
        h("td", {}, h("b", {}, y.ho_ten), h("div", { class: "nho" }, y.ten_dang_nhap)), h("td", {}, [y.email, y.di_dong].filter(Boolean).join(" · ") || "—"),
        h("td", { class: "nho" }, y.ghi_chu || ""), h("td", { class: "nho" }, ngayGio(y.tao_luc)),
        h("td", {}, h("button", { class: "nut chinh", onclick: () => formDuyetDangKy(y, ve) }, "Duyệt…"), " ",
          h("button", { class: "nut", onclick: async () => {
            if (!(await xacNhan(`Từ chối đăng ký của ${y.ho_ten} (${y.ten_dang_nhap})?`))) return;
            await thu(() => api("POST", `/api/dang-ky/${y.id}/tu-choi`, {})); thongBao("Đã từ chối"); ve();
          } }, "Từ chối"))))))));
  };
  ve();
  return kh;
}

async function formDuyetDangKy(y, lamMoi) {
  const o = { bo_phan_id: chonCay(S.ch.bo_phan, "", "— Chọn phòng ban —"), chuc_vu: h("select"), nhom_quyen_id: chonCay(S.ch.nhom_quyen || [], "", "— Chọn nhóm quyền —"), may_le: h("input") };
  const veChucVu = () => {
    const b = timTheoId(S.ch.bo_phan, +o.bo_phan_id.value), ds = [...((b && b.chuc_vu) || [])];
    o.chuc_vu.replaceChildren(h("option", { value: "" }, ds.length ? "— Chọn chức vụ —" : "Phòng này chưa có chức vụ"), ...ds.map((c) => h("option", { value: c }, c)));  // 10/12/2026: phải trải mảng, không thì chức vụ thành chữ lạ
  };
  o.bo_phan_id.onchange = veChucVu; veChucVu();
  const nhan = (t, e, rong) => h("label", { class: rong ? "rong" : "" }, h("span", { class: t === "Máy lẻ (tổng đài)" ? "" : "bat-buoc" }, t), e);
  await hop(`Duyệt đăng ký: ${y.ho_ten}`, h("div", { class: "luoi-form" },
    h("div", { class: "nho rong" }, `Tên đăng nhập: ${y.ten_dang_nhap}` + (y.email ? ` · ${y.email}` : "") + (y.di_dong ? ` · ${y.di_dong}` : "") + (y.ghi_chu ? ` · "${y.ghi_chu}"` : "")),
    nhan("Phòng ban", o.bo_phan_id), nhan("Chức vụ", o.chuc_vu), nhan("Nhóm quyền", o.nhom_quyen_id, true), nhan("Máy lẻ (tổng đài)", o.may_le)),
    [{ ten: "Duyệt, tạo tài khoản", lam: async () => {
      const d = { bo_phan_id: o.bo_phan_id.value ? +o.bo_phan_id.value : null, chuc_vu: o.chuc_vu.value, nhom_quyen_id: o.nhom_quyen_id.value ? +o.nhom_quyen_id.value : null, may_le: o.may_le.value };
      await thu(() => api("POST", `/api/dang-ky/${y.id}/duyet`, d)); thongBao("Đã duyệt — người này đăng nhập được rồi"); await napCauHinh(); chay();
    } }]);
}

async function formNguoi(u) {
  const moi = !u; u = u || {};
  const sua = moi ? co("quan_ly_nguoi_dung", "them") : co("quan_ly_nguoi_dung", "sua");
  let hoDem = u.ho_dem || "", tenRieng = u.ten || "";
  if (!moi && !hoDem && !tenRieng && u.ho_ten) { const p = u.ho_ten.trim().split(/\s+/); tenRieng = p.pop(); hoDem = p.join(" "); }
  const o = {
    ten_dang_nhap: h("input", { value: u.ten_dang_nhap || "", disabled: !moi, autocomplete: "off" }),
    ho_dem: h("input", { value: hoDem }), ten: h("input", { value: tenRieng }),
    mat_khau: h("input", { type: "password", autocomplete: "new-password", placeholder: moi ? "Ít nhất 8 ký tự" : "Để trống = giữ mật khẩu cũ" }),
    nhap_lai_mat_khau: h("input", { type: "password", autocomplete: "new-password" }),
    gioi_tinh: h("select", {}, h("option", { value: "" }, "— Chọn —"), Object.entries(GIOI_TINH).map(([v, t]) => h("option", { value: v, selected: u.gioi_tinh === v }, t))),
    bo_phan_id: chonCay(S.ch.bo_phan, u.bo_phan_id, "— Chọn phòng ban —"),
    chuc_vu: h("select"), email: h("input", { type: "email", value: u.email || "" }), di_dong: h("input", { inputmode: "tel", value: u.di_dong || "" }),
    may_le: h("input", { value: u.may_le || "" }), nhom_quyen_id: chonCay(S.ch.nhom_quyen || [], u.nhom_quyen_id, "— Chọn nhóm quyền —"),
  };
  const veChucVu = () => {
    const b = timTheoId(S.ch.bo_phan, +o.bo_phan_id.value), ds = [...((b && b.chuc_vu) || [])];
    if (u.chuc_vu && !ds.includes(u.chuc_vu)) ds.push(u.chuc_vu);
    o.chuc_vu.replaceChildren(h("option", { value: "" }, ds.length ? "— Chọn chức vụ —" : "Phòng này chưa có chức vụ"), ds.map((c) => h("option", { value: c, selected: c === u.chuc_vu }, c)));
  };
  o.bo_phan_id.onchange = veChucVu; veChucVu();
  if (!sua) for (const e of Object.values(o)) e.disabled = true;
  const nhan = (t, bb, e, rong) => h("label", { class: rong ? "rong" : "" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e);
  const nut = [];
  if (sua) nut.push({ ten: "Lưu", lam: async () => {
    const d = {};
    for (const [f, e] of Object.entries(o)) if (!(f === "ten_dang_nhap" && !moi)) d[f] = f.endsWith("_id") ? (e.value ? +e.value : null) : e.value;
    if (!moi && !d.mat_khau) { delete d.mat_khau; delete d.nhap_lai_mat_khau; }
    if (!d.gioi_tinh) delete d.gioi_tinh;
    await thu(() => moi ? api("POST", "/api/nguoi-dung", d) : api("PUT", "/api/nguoi-dung/" + u.id, d));
    thongBao("Đã lưu"); await napCauHinh(); chay();
  } });
  if (!moi && sua && u.id !== S.toi.id) {
    if (u.dang_dung) nut.push({ ten: "Cho nghỉ việc", lop: "do", lam: async () => { await formNghiViec(u); return true; } });
    else nut.push({ ten: "Cho làm lại", lam: async () => { await thu(() => api("PUT", "/api/nguoi-dung/" + u.id, { dang_dung: true })); thongBao("Đã mở khoá"); await napCauHinh(); chay(); } });
  }
  await hop(moi ? "Thêm mới người dùng" : `Người dùng: ${u.ho_ten}`, h("div", { class: "luoi-form" },
    nhan("Tên đăng nhập", true, o.ten_dang_nhap, true), nhan("Họ đệm", true, o.ho_dem), nhan("Tên", true, o.ten),
    nhan(moi ? "Mật khẩu" : "Đặt lại mật khẩu", moi, o.mat_khau), nhan("Nhập lại mật khẩu", moi, o.nhap_lai_mat_khau),
    nhan("Giới tính", true, o.gioi_tinh), nhan("Phòng ban", true, o.bo_phan_id), nhan("Chức vụ", true, o.chuc_vu), nhan("Email", false, o.email),
    nhan("Di động", false, o.di_dong), nhan("Máy lẻ (tổng đài)", false, o.may_le), nhan("Nhóm quyền", true, o.nhom_quyen_id, true),
    !moi && u.ma_tiep_thi ? h("div", { class: "nho rong" }, `Mã tiếp thị liên kết: ${u.ma_tiep_thi}`, u.nghi_luc ? ` · Nghỉ từ ${ngay(u.nghi_luc)}` : "") : null), nut);
}

async function formNghiViec(u) {
  const r = await thu(() => api("GET", `/api/nguoi-dung/${u.id}/so-khach`));
  const nhan = chon(dangDung(S.ch.nguoi_dung).filter((x) => x.id !== u.id), "", "— Chọn người nhận khách —");
  await hop(`Cho ${u.ho_ten} nghỉ việc`, [
    h("p", { style: "margin:0" }, r.so_khach ? `${u.ho_ten} đang phụ trách ${r.so_khach.toLocaleString("vi-VN")} khách. Toàn bộ khách sẽ chuyển sang người nhận (ghi nhật ký từng khách).`
      : `${u.ho_ten} không còn phụ trách khách nào.`),
    r.so_khach ? h("label", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Người nhận khách"), nhan) : null,
    h("p", { class: "nho", style: "margin:0" }, "Sau đó tài khoản bị khoá ở công ty này ngay; tên vẫn còn trong lịch sử. Muốn mở lại: mở người dùng ở mục \"Đã nghỉ / khoá\" → Cho làm lại.")],
  [{ ten: "Cho nghỉ việc", lop: "do", lam: async () => {
    if (r.so_khach && !nhan.value) { thongBao("Chọn người nhận khách", true); return false; }
    const kq = await thu(() => api("POST", `/api/nguoi-dung/${u.id}/nghi-viec`, { nhan_id: nhan.value ? +nhan.value : null }));
    thongBao(`Đã cho nghỉ, chuyển ${kq.so_khach_chuyen} khách`); await napCauHinh(); chay();
  } }]);
}

// ---------- Phòng ban: danh sách thụt lề / sơ đồ
function caiDatPhongBan(soDo) {
  const ds = S.ch.bo_phan, dem = {};
  for (const u of S.ch.nguoi_dung) if (u.dang_dung && u.bo_phan_id) dem[u.bo_phan_id] = (dem[u.bo_phan_id] || 0) + 1;
  const dau = h("div", { class: "thanh-loc" }, h("div", { class: "chip-gd", style: "margin:0;padding:0" },
    h("button", { class: soDo ? "" : "dang", onclick: () => dieuHuong("#/cai-dat/phong_ban") }, "Danh sách"),
    h("button", { class: soDo ? "dang" : "", onclick: () => dieuHuong("#/cai-dat/phong_ban/so-do") }, "Sơ đồ")),
  h("div", { style: "flex:1" }), co("quan_ly_phong_ban", "them") ? h("button", { class: "nut chinh", onclick: () => formPhong() }, "+ Thêm mới") : null);
  if (soDo) {
    const con = (id) => ds.filter((b) => (b.cha_id || 0) === id || (id === 0 && b.cha_id && !timTheoId(ds, b.cha_id)));
    const nut = (b, da) => da.has(b.id) ? null : (da.add(b.id), h("li", {}, h("div", { class: "o-so-do", onclick: () => formPhong(b) }, h("b", {}, b.ten),
      h("div", { class: "nho" }, b.truong_phong_id ? tenNguoi(b.truong_phong_id) + " · " : "", `${dem[b.id] || 0} người`)),
      con(b.id).length ? h("ul", {}, con(b.id).map((c) => nut(c, da))) : null));
    const da = new Set();
    return [dau, h("div", { class: "the so-do" }, h("ul", {}, con(0).map((b) => nut(b, da))))];
  }
  return [dau, h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, ["Tên phòng ban", "Trưởng phòng", "Số người", "Điện thoại", "Thành phố"].map((t) => h("th", {}, t)))),
    h("tbody", {}, xepCay(ds).map(([b, cap]) => h("tr", { onclick: () => formPhong(b) }, h("td", { style: `padding-left:${10 + cap * 22}px` }, cap ? "└ " : "", h("b", {}, b.ten)),
      h("td", {}, b.truong_phong_id ? tenNguoi(b.truong_phong_id) : "—"), h("td", {}, dem[b.id] || 0), h("td", {}, b.dien_thoai || ""), h("td", {}, b.thanh_pho || ""))))))];
}

async function formPhong(b) {
  const moi = !b; b = b || {};
  const sua = moi ? co("quan_ly_phong_ban", "them") : co("quan_ly_phong_ban", "sua");
  const ds = S.ch.bo_phan;
  const o = {
    ten: h("input", { value: b.ten || "" }), cha_id: chonCay(ds, b.cha_id, "— (cấp cao nhất)", b.id ? conChau(ds, b.id) : null),
    truong_phong_id: chon(dangDung(S.ch.nguoi_dung), b.truong_phong_id, "— Chưa có —"),
    dia_chi: h("input", { value: b.dia_chi || "" }), thanh_pho: h("input", { value: b.thanh_pho || "" }), dien_thoai: h("input", { value: b.dien_thoai || "" }),
    chuc_vu: h("textarea", { rows: 4 }, (b.chuc_vu || (moi ? ["Trưởng phòng", "Nhân viên"] : [])).join("\n")),
    mo_ta: h("textarea", { rows: 2 }, b.mo_ta || ""), thu_tu: h("input", { type: "number", value: b.thu_tu ?? ds.length }),
  };
  if (!sua) for (const e of Object.values(o)) e.disabled = true;
  const nhan = (t, bb, e, rong) => h("label", { class: rong ? "rong" : "" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e);
  const nut = [];
  if (sua) nut.push({ ten: "Lưu", lam: async () => {
    const d = { ten: o.ten.value, cha_id: o.cha_id.value ? +o.cha_id.value : null, truong_phong_id: o.truong_phong_id.value ? +o.truong_phong_id.value : null,
      dia_chi: o.dia_chi.value, thanh_pho: o.thanh_pho.value, dien_thoai: o.dien_thoai.value, mo_ta: o.mo_ta.value, thu_tu: +o.thu_tu.value || 0,
      chuc_vu: o.chuc_vu.value.split("\n").map((x) => x.trim()).filter(Boolean) };
    await thu(() => moi ? api("POST", "/api/cai-dat/bo_phan", d) : api("PUT", "/api/cai-dat/bo_phan/" + b.id, d));
    thongBao("Đã lưu"); await napCauHinh(); chay();
  } });
  if (!moi && co("quan_ly_phong_ban", "xoa")) nut.unshift({ ten: "Xoá", lop: "do", lam: async () => {
    if (!(await xacNhan(`Xoá phòng ban "${b.ten}"? (chỉ xoá được khi không còn người và không còn phòng con)`))) return false;
    await thu(() => api("DELETE", "/api/cai-dat/bo_phan/" + b.id)); thongBao("Đã xoá"); await napCauHinh(); chay();
  } });
  await hop(moi ? "Thêm mới phòng ban" : `Phòng ban: ${b.ten}`, h("div", { class: "luoi-form" },
    nhan("Tên phòng ban", true, o.ten, true), nhan("Trực thuộc", false, o.cha_id), nhan("Trưởng phòng", false, o.truong_phong_id),
    nhan("Địa chỉ", false, o.dia_chi, true), nhan("Thành phố", false, o.thanh_pho), nhan("Điện thoại", false, o.dien_thoai),
    nhan("Chức vụ trong phòng (mỗi dòng 1 chức vụ)", false, o.chuc_vu), nhan("Mô tả", false, o.mo_ta), nhan("Thứ tự", false, o.thu_tu)), nut);
}

// ---------- Cấu hình hệ thống
function caiDatHeThong() {
  const ct = S.ch.cong_ty, sua = co("cai_dat_crm", "sua");
  const tt = h("input", { value: ct.tien_to_ma_kh, maxlength: 10, disabled: !sua });
  const ng = h("select", { disabled: !sua }, [["/", "Dấu /"], ["-", "Dấu -"], [".", "Dấu ."], ["", "Không có"]].map(([v, t]) => h("option", { value: v, selected: ct.ngan_ma_kh === v }, t)));
  const xem = h("b");
  const ve = () => { xem.textContent = `${tt.value.toUpperCase()}${ng.value}${new Date().getFullYear()}${ng.value}000001`; };
  tt.oninput = ve; ng.onchange = ve; ve();
  return h("div", { class: "the", style: "padding:16px;display:grid;gap:18px;max-width:680px" },
    h("section", { style: "display:grid;gap:10px" }, h("h3", { style: "margin:0" }, "Quy tắc sinh mã khách hàng"),
      h("div", { class: "luoi-form" }, h("label", {}, "Tiền tố", tt), h("label", {}, "Dấu ngăn", ng)),
      h("div", {}, "Mã khách mới sẽ có dạng: ", xem),
      h("div", { class: "nho" }, "Chỉ áp dụng cho khách thêm sau khi lưu; mã khách cũ giữ nguyên."),
      sua ? h("div", {}, h("button", { class: "nut chinh", onclick: async () => { await thu(() => api("PUT", "/api/quy-tac-ma", { tien_to_ma_kh: tt.value, ngan_ma_kh: ng.value })); thongBao("Đã lưu quy tắc mã"); await napCauHinh(); chay(); } }, "Lưu")) : null),
    h("section", { style: "display:grid;gap:6px" }, h("h3", { style: "margin:0" }, "Cơ chế lưu số điện thoại"),
      h("div", {}, "Luôn chuẩn hoá trước khi lưu: +84 / 84 → 0, bỏ dấu cách / chấm / gạch. Ví dụ: +84 912.345.678 → 0912345678."),
      h("div", { class: "nho" }, "Không tắt được — để 1 số điện thoại chỉ có 1 khách (chống trùng).")));
}

function bangTruongHeThong() {
  const sua = co("cai_dat_crm", "sua"), ch = S.ch.cau_hinh_truong || {};
  const o = {};
  const bang = h("table", { class: "bang" }, h("thead", {}, h("tr", {}, ["Trường hệ thống", "Tên hiển thị", "Bắt buộc", "Ẩn"].map((t) => h("th", {}, t)))),
    h("tbody", {}, Object.entries(ch).map(([ma, c]) => {
      o[ma] = { ten: h("input", { value: c.ten, disabled: !sua }), bat_buoc: h("input", { type: "checkbox", checked: c.bat_buoc, disabled: !sua || !c.doi_bat_buoc }),
        an: h("input", { type: "checkbox", checked: c.an, disabled: !sua || !c.doi_bat_buoc }) };
      return h("tr", {}, h("td", { class: "nho" }, ma), h("td", {}, o[ma].ten), h("td", {}, o[ma].bat_buoc), h("td", {}, o[ma].an));
    })));
  return h("div", { class: "the", style: "margin-bottom:14px" }, h("div", { class: "dau-nhom" }, h("b", { style: "flex:1" }, "Trường hệ thống của khách (chỉ đổi tên hiển thị / bắt buộc / ẩn)"),
    sua ? h("button", { class: "nut chinh", onclick: async () => {
      const d = Object.fromEntries(Object.entries(o).map(([ma, e]) => [ma, ch[ma].doi_bat_buoc ? { ten: e.ten.value, bat_buoc: e.bat_buoc.checked, an: e.an.checked } : { ten: e.ten.value }]));
      await thu(() => api("PUT", "/api/cau-hinh-truong", d)); thongBao("Đã lưu"); await napCauHinh(); chay();
    } }, "Lưu trường hệ thống") : null), h("div", { class: "bang-cuon" }, bang));
}

function caiDatDanhMuc(ma) {
  const [, truong] = DM[ma];
  const ds = S.ch[ma], sua = co("cai_dat_crm", "sua");
  const hien = (x, [f, , kieu]) => kieu === "nguon_cha" ? (x[f] ? tenNguon(x[f]) : "") : kieu === "cha" ? (x[f] ? (timTheoId(S.ch[ma], x[f]) || {}).ten || "" : "") : kieu === "co" ? (x[f] ? "✓" : "") : kieu === "mau" ? h("span", { class: "nhan-gd", style: `background:${x[f]}` }, x[f]) : kieu === "kieu" ? KIEU[x[f]] : kieu === "ds" ? (x[f] || []).join(", ") : kieu === "bo_phan" ? (x[f] ? tenPhong(x[f]) : "Dùng chung") : x[f];
  return [ma === "truong_rieng" ? bangTruongHeThong() : null, h("div", { class: "thanh-loc" }, h("div", { style: "flex:1" }, ma === "truong_rieng" ? h("span", { class: "nho" }, "Trường tự tạo. Xoá trường = ẩn đi (dữ liệu khách cũ vẫn giữ).") : null), sua ? h("button", { class: "nut chinh", onclick: () => formDanhMuc(ma) }, "+ Thêm") : null),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang" }, h("thead", {}, h("tr", {}, truong.map(([, t]) => h("th", {}, t)), h("th", {}))),
      h("tbody", {}, ds.map((x) => h("tr", { onclick: sua ? () => formDanhMuc(ma, x) : null }, truong.map((t) => h("td", { style: t[2] === "chu_dai" ? "white-space:normal;max-width:360px" : "" }, hien(x, t))),
        h("td", {}, sua ? h("button", { class: "nut do", onclick: async (e) => { e.stopPropagation(); if (!(await xacNhan(`Xoá "${x.ten}"? Đang có khách dùng thì chỉ ẩn đi.`))) return; await thu(() => api("DELETE", `/api/cai-dat/${ma}/${x.id}`)); await napCauHinh(); chay(); } }, "Xoá") : null))))))];
}

async function formDanhMuc(ma, x) {
  x = x || {};
  const [ten, truong] = DM[ma];
  const o = {};
  const than = h("div", { class: "luoi-form" }, truong.map(([f, t, kieu]) => {
    let e;
    if (kieu === "co") e = h("input", { type: "checkbox", checked: x[f] });
    else if (kieu === "mau") e = h("input", { type: "color", value: x[f] || "#0f766e" });
    else if (kieu === "so") e = h("input", { type: "number", value: x[f] ?? (f === "do_rong" ? 1 : S.ch[ma].length) });
    else if (kieu === "so_trong") e = h("input", { type: "number", min: 1, value: x[f] ?? "", placeholder: "Để trống = không nhắc" });
    else if (kieu === "ma") e = h("input", { value: x[f] || "(tự sinh từ tên, không đổi được)", disabled: true });
    else if (kieu === "nguon_cha") e = chonCay(S.ch.nguon, x[f], "— (không có)", x.id ? conChau(S.ch.nguon, x.id) : null);
    else if (kieu === "cha") e = chonCay(S.ch[ma], x[f], "— (không có)", x.id ? conChau(S.ch[ma], x.id) : null);
    else if (kieu === "bo_phan") e = chonCay(S.ch.bo_phan || [], x[f], "— Dùng chung (mọi phòng ban) —");
    else if (kieu === "chu_dai") e = h("textarea", { rows: 4 }, x[f] || "");
    else if (kieu === "ds") e = h("textarea", { rows: 4 }, (x[f] || []).join("\n"));
    else if (kieu === "kieu") e = h("select", {}, Object.entries(KIEU).map(([v, tt]) => h("option", { value: v, selected: (x[f] || "chu") === v }, tt)));
    else e = h("input", { value: x[f] || "" });
    o[f] = [e, kieu];
    return h("label", { class: kieu === "chu_dai" || kieu === "ds" ? "rong" : "" }, t, e);
  }));
  await hop((x.id ? "Sửa " : "Thêm ") + ten.toLowerCase(), than, [{ ten: "Lưu", lam: async () => {
    const d = {};
    for (const [f, [e, kieu]] of Object.entries(o)) {
      if (kieu === "ma") continue;
      d[f] = kieu === "co" ? e.checked : kieu === "so" ? +e.value : kieu === "so_trong" || kieu === "nguon_cha" || kieu === "cha" || kieu === "bo_phan" ? (e.value ? +e.value : null) : kieu === "ds" ? e.value.split("\n").map((s) => s.trim()).filter(Boolean) : e.value;
    }
    await thu(() => x.id ? api("PUT", `/api/cai-dat/${ma}/${x.id}`, d) : api("POST", `/api/cai-dat/${ma}`, d));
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

// ---------------------------------------------------------------- hành trình khách hàng
// 05/12/2026 Lượt 1E: thẻ mỗi mối quan hệ (màu, mô tả, số khách + %) xếp theo giai đoạn. "Bật chế độ kéo thả" (người có quyền
// sửa Cài đặt CRM): kéo thẻ giữa các giai đoạn hoặc dùng ô "Chuyển sang…" / ↑ ↓ (điện thoại), thêm / đổi tên / bỏ giai đoạn.
// Chỉ đổi cách HIỂN THỊ, không đổi mối quan hệ của khách.
async function trangHanhTrinh() {
  let d = await thu(() => api("GET", "/api/hanh-trinh"));
  let sua = null;  // đang sửa: [{ten, mqh: [id]}]
  const vung = h("div", {});
  const gdTheo = (id) => timTheoId(S.ch.giai_doan, id) || { ten: "—", mau: "#94a3b8", dinh_nghia: "" };
  const soTheo = Object.fromEntries(d.nhom.flatMap((n) => n.mqh.map((t) => [t.id, t])));

  const moDs = (id) => { Object.assign(S.loc, JSON.parse(JSON.stringify(LOC_RONG)), { q: "", nguon_id: "", nhom_id: "", phu_trach_id: "", cua_toi: false, giai_doan_id: id, trang: 1 }); dieuHuong("#/khach"); };

  let keo = null;  // id thẻ đang kéo
  const tha = (iNhom, truocId) => {
    if (keo === null) return;
    for (const n of sua) n.mqh = n.mqh.filter((x) => x !== keo);
    const ds = sua[iNhom].mqh, i = truocId === undefined ? -1 : ds.indexOf(truocId);
    if (i < 0) ds.push(keo); else ds.splice(i, 0, keo);
    keo = null; ve();
  };

  const theMqh = (id, iNhom, j) => {
    const g = gdTheo(id), t = soTheo[id] || { so: 0, phan_tram: 0 };
    const the = h("div", { class: "ht-the", style: `border-left-color:${g.mau}`, "data-id": id },
      h("div", { class: "ht-dau" }, h("span", { class: "cham", style: `background:${g.mau}` }), h("b", {}, g.ten), g.an ? h("span", { class: "nho" }, " (đã ẩn)") : null),
      g.dinh_nghia ? h("div", { class: "nho ht-mo-ta", title: g.dinh_nghia }, g.dinh_nghia) : null,
      h("div", { class: "ht-so" }, h("b", {}, (t.so || 0).toLocaleString("vi-VN")), h("span", { class: "nho" }, ` khách · ${(t.phan_tram || 0).toLocaleString("vi-VN")}%`)),
      h("div", { class: "thanh-ht" }, h("div", { style: `width:${Math.min(100, t.phan_tram)}%;background:${g.mau}` })));
    if (!sua) {
      the.classList.add("bam-duoc"); the.title = "Xem danh sách khách " + g.ten;
      the.onclick = () => moDs(id);
      return the;
    }
    the.draggable = true;
    the.addEventListener("dragstart", (e) => { keo = id; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(id)); the.classList.add("dang-keo"); });
    the.addEventListener("dragend", () => the.classList.remove("dang-keo"));
    the.addEventListener("dragover", (e) => e.preventDefault());
    the.addEventListener("drop", (e) => { e.preventDefault(); e.stopPropagation(); if (keo !== id) tha(iNhom, id); });
    const chuyen = h("select", { title: "Chuyển sang giai đoạn" }, sua.map((n, k) => h("option", { value: k, selected: k === iNhom }, n.ten || "(chưa đặt tên)")));
    chuyen.onchange = () => { keo = id; tha(+chuyen.value); };
    const doi = (b) => { const ds = sua[iNhom].mqh; [ds[j], ds[j + b]] = [ds[j + b], ds[j]]; ve(); };
    the.append(h("div", { class: "ht-sua" }, chuyen,
      h("button", { class: "nut nho-nut", title: "Lên", disabled: j === 0, onclick: () => doi(-1) }, "↑"),
      h("button", { class: "nut nho-nut", title: "Xuống", disabled: j === sua[iNhom].mqh.length - 1, onclick: () => doi(1) }, "↓")));
    return the;
  };

  const ve = () => {
    const ds = sua || d.nhom.map((n) => ({ ten: n.ten, mqh: n.mqh.map((t) => t.id), so: n.so }));
    const cot = ds.map((n, i) => {
      const dau = sua ? h("div", { class: "ht-ten-cot" },
        (() => { const o = h("input", { value: n.ten, maxlength: 60, placeholder: "Tên giai đoạn" }); o.oninput = () => { n.ten = o.value; }; return o; })(),
        h("button", { class: "nut nho-nut", title: "Bỏ giai đoạn này (thẻ chuyển sang giai đoạn đầu)", disabled: sua.length === 1, onclick: () => {
          const con = n.mqh; sua.splice(i, 1); sua[0].mqh.push(...con); ve();
        } }, "✕"))
        : h("div", { class: "ht-ten-cot" }, h("b", {}, n.ten), h("span", { class: "nho" }, `${(n.so || 0).toLocaleString("vi-VN")} khách`));
      const c = h("div", { class: "ht-cot" }, dau, n.mqh.map((id, j) => theMqh(id, i, j)),
        !n.mqh.length ? h("div", { class: "nho ht-trong" }, sua ? "Kéo thẻ vào đây" : "Chưa có mối quan hệ") : null);
      if (sua) { c.addEventListener("dragover", (e) => e.preventDefault()); c.addEventListener("drop", (e) => { e.preventDefault(); tha(i); }); }
      return c;
    });
    const nut = !d.sua_duoc ? null : sua
      ? [h("button", { class: "nut", onclick: () => { sua.push({ ten: "Giai đoạn mới", mqh: [] }); ve(); } }, "+ Thêm giai đoạn"),
        h("button", { class: "nut", onclick: () => { sua = null; ve(); } }, "Huỷ"),
        h("button", { class: "nut chinh", onclick: async () => {
          d = await thu(() => api("PUT", "/api/hanh-trinh", { nhom: sua }));
          sua = null; thongBao("Đã lưu bố cục hành trình"); ve();
        } }, "Lưu bố cục")]
      : [h("button", { class: "nut", onclick: () => { sua = d.nhom.map((n) => ({ ten: n.ten, mqh: n.mqh.map((t) => t.id) })); ve(); } }, "Bật chế độ kéo thả")];
    vung.replaceChildren(...[
      h("div", { class: "thanh-loc" }, h("span", {}, "Tổng ", h("b", {}, d.tong.toLocaleString("vi-VN")), " khách", h("span", { class: "nho" }, " (trong phạm vi bạn được xem, không tính Hộp chờ)")),
        h("div", { style: "flex:1" }), nut),
      sua ? h("p", { class: "nho", style: "margin:0 0 8px" }, "Kéo thẻ sang giai đoạn khác (máy tính) hoặc dùng ô chọn / ↑ ↓ trên thẻ. Chỉ đổi cách hiển thị cho cả công ty — không đổi mối quan hệ của khách.") : null,
      h("div", { class: "ht-bang" + (sua ? " dang-sua" : "") }, cot)].filter(Boolean));
  };
  ve();
  khung("khach", "Khách hàng", tabKhach("ht"), vung);
}

// ---------------------------------------------------------------- nhập / xuất Excel
// 06/12/2026 Lượt 1F. Nhập 4 bước: chọn tệp (+ tải tệp mẫu) -> xem trước -> kiểm tra (chạy thử, KHÔNG ghi) -> nhập thật + kết quả.
// Máy chủ kiểm lại quyền + mọi dòng; ở đây chỉ dẫn từng bước.
async function taiTep(url, tenMacDinh) {
  const r = await fetch(url, { credentials: "same-origin", headers: { "X-CRM": "1" } });
  if (!r.ok) {
    let d = null; try { d = await r.json(); } catch (_) { /* không phải JSON */ }
    if (r.status === 401) { S.toi = null; dieuHuong("#/dang-nhap"); }
    throw new LoiApi((d && typeof d.detail === "string" && d.detail) || `Lỗi ${r.status}`, r.status);
  }
  const m = /filename="([^"]+)"/.exec(r.headers.get("content-disposition") || "");
  const a = h("a", { href: URL.createObjectURL(await r.blob()), download: m ? m[1] : tenMacDinh, style: "display:none" });
  document.body.append(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
}

async function xuatExcel(tham, tong) {
  const t = new URLSearchParams(tham); t.delete("trang"); t.delete("so_dong");
  const cot = cotDangDung();
  t.set("cot", cot.map((c) => c.ma).join(","));
  if (!(await hop("Xuất Excel", h("div", {},
    h("p", { style: "margin:0 0 6px" }, "Tải ", h("b", {}, tong.toLocaleString("vi-VN")), " khách (đúng bộ lọc đang áp) với ", h("b", {}, cot.length), " cột đang hiện:"),
    h("p", { class: "nho", style: "margin:0 0 6px" }, cot.map((c) => c.ten).join(" · ")),
    h("p", { class: "nho", style: "margin:0" }, "Việc tải danh sách được ghi nhật ký (ai tải, bao nhiêu dòng). Muốn đổi cột: bấm nút \"Cột\".")),
    [{ ten: "Tải Excel", lam: () => true }]))) return;
  await thu(() => taiTep("/api/khach/xuat?" + t, "khach_hang.xlsx"));
  thongBao(`Đã tải ${tong.toLocaleString("vi-VN")} khách`);
}

const BUOC_NHAP = ["Chọn tệp", "Xem trước", "Kiểm tra", "Kết quả"];
async function trangNhapKhach() {
  if (!co("import_khach")) { khung("khach", "Khách hàng", tabKhach("ds"), h("div", { class: "the trong" }, "Nhóm quyền của bạn không được nhập khách từ Excel (quyền \"Import khách hàng\").")); return; }
  const st = { buoc: 1, tep: null, ghiDe: false, xt: null, kt: null, kq: null };
  const vung = h("div", {});
  const so = (n) => (n || 0).toLocaleString("vi-VN");
  const gui = (url, them) => { const f = new FormData(); f.append("tep", st.tep); for (const [k, v] of Object.entries(them || {})) f.append(k, String(v)); return api("POST", url, f); };
  const dangLam = (nut, chu) => { nut.disabled = true; nut.textContent = chu; };

  const thanhBuoc = () => h("ol", { class: "buoc-nhap" }, BUOC_NHAP.map((t, i) => h("li", { class: i + 1 === st.buoc ? "dang" : i + 1 < st.buoc ? "xong" : "" }, h("b", {}, i + 1), t)));
  const oSo = (ten, n, lop) => h("div", { class: "o-so " + (lop || "") }, h("b", {}, so(n)), h("span", {}, ten));
  const bangNho = (tieuDe, dong, lop) => h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-nhap " + (lop || "") }, h("thead", {}, h("tr", {}, tieuDe.map((t) => h("th", {}, t)))),
    h("tbody", {}, dong.map((r) => h("tr", {}, r.map((o) => h("td", {}, o)))))));
  const conNua = (ds, tong) => tong > ds.length ? h("p", { class: "nho" }, `… và ${so(tong - ds.length)} dòng nữa (sửa các dòng trên rồi kiểm tra lại).`) : null;
  const khachTrung = (x) => [x.ma_kh || "", x.ten || h("span", { class: "nho" }, "(khách người khác phụ trách)"), x.phu_trach || "—"];

  const chiTiet = (d) => [
    d.so_loi ? h("details", { open: true }, h("summary", {}, h("b", {}, `Dòng lỗi (${so(d.so_loi)})`), " — bỏ qua, sửa trong tệp"),
      bangNho(["Dòng", "Lỗi"], d.loi.map((x) => [x.dong, x.loi])), conNua(d.loi, d.so_loi)) : null,
    d.so_trung_cu ? h("details", { open: true }, h("summary", {}, h("b", {}, `Trùng khách đã có (${so(d.so_trung_cu)})`),
      d.ghi_de ? " — trùng email / mã số thuế / SĐT người liên hệ không ghi đè được" : " — bỏ qua (tích \"Ghi đè\" ở bước 1 nếu muốn cập nhật khách cũ)"),
      bangNho(["Dòng", "Trùng theo", "Mã khách", "Tên", "Người phụ trách"], d.trung_cu.map((x) => [x.dong, x.theo, ...khachTrung(x)])), conNua(d.trung_cu, d.so_trung_cu)) : null,
    d.so_trung_tep ? h("details", { open: true }, h("summary", {}, h("b", {}, `Trùng trong tệp (${so(d.so_trung_tep)})`), " — chỉ lấy dòng đầu tiên"),
      bangNho(["Dòng", "Trùng với dòng", "Theo"], d.trung_tep.map((x) => [x.dong, x.dong_dau, x.theo])), conNua(d.trung_tep, d.so_trung_tep)) : null];

  const ve = () => {
    let than;
    if (st.buoc === 1) {
      const oTep = h("input", { type: "file", accept: ".xlsx,.xlsm" });
      const nutTiep = h("button", { class: "nut chinh", disabled: !st.tep }, "Tiếp: Xem trước ›");
      oTep.onchange = () => { st.tep = oTep.files[0] || null; nutTiep.disabled = !st.tep; };
      nutTiep.onclick = async () => {
        if (st.tep.size > 5 * 1024 * 1024) return thongBao("Tệp quá 5 MB — chia nhỏ tệp rồi nhập từng phần.", true);
        dangLam(nutTiep, "Đang đọc tệp…");
        try { st.xt = await thu(() => gui("/api/khach/nhap/xem-truoc")); st.buoc = 2; } catch (_) { /* đã báo */ }
        ve();
      };
      than = [h("div", { class: "the khoi-nhap" },
        h("h3", {}, "1. Chọn tệp Excel"),
        h("p", {}, "Dùng ", h("b", {}, "tệp mẫu"), " để đúng tên cột (dòng 1). Tối đa ", h("b", {}, "2.000 dòng"), ", ", h("b", {}, "5 MB"), ", tệp .xlsx. Sheet \"Hướng dẫn\" trong tệp mẫu ghi cách điền từng cột."),
        h("p", {}, h("button", { class: "nut", onclick: () => thu(() => taiTep("/api/khach/nhap/mau", "mau_nhap_khach_hang.xlsx")) }, "⬇ Tải tệp mẫu")),
        h("p", {}, oTep, st.tep ? h("span", { class: "nho" }, " Đã chọn: " + st.tep.name) : null),
        h("label", { class: "dong-tich" }, h("input", { type: "checkbox", checked: st.ghiDe, onchange: (e) => { st.ghiDe = e.target.checked; } }),
          h("span", {}, h("b", {}, "Ghi đè nếu trùng Số ĐT / Mã KH"), h("br"), h("span", { class: "nho" }, "Mặc định TẮT: khách đã có được bỏ qua. Bật: cập nhật khách cũ bằng các ô CÓ chữ trong tệp (ô trống giữ nguyên), nguồn / người liên hệ được thêm vào; chỉ khách bạn có quyền sửa."))),
        h("div", { class: "chan-nhap" }, h("button", { class: "nut", onclick: () => dieuHuong("#/khach") }, "Huỷ"), nutTiep))];
    } else if (st.buoc === 2) {
      const d = st.xt;
      const cot = d.cot;
      const nutTiep = h("button", { class: "nut chinh", disabled: !!d.thieu_cot.length || !d.so_dong }, "Tiếp: Kiểm tra (chạy thử, không ghi) ›");
      nutTiep.onclick = async () => {
        dangLam(nutTiep, `Đang kiểm tra ${so(d.so_dong)} dòng…`);
        try { st.kt = await thu(() => gui("/api/khach/nhap", { ghi_de: st.ghiDe, chay_thu: true })); st.buoc = 3; } catch (_) { /* đã báo */ }
        ve();
      };
      than = [h("div", { class: "the khoi-nhap" },
        h("h3", {}, "2. Xem trước — ", st.tep.name),
        h("p", {}, h("b", {}, so(d.so_dong)), " dòng khách. Cột được nhận:"),
        h("div", { class: "cot-nhan" }, cot.map((c) => h("span", { class: c.nhan ? "nhan" : "bo", title: c.nhan ? "Vào ô: " + c.nhan : "Không có ô này — bỏ qua" },
          c.tieu_de, c.nhan && c.nhan !== c.tieu_de.replace(/\s*\*$/, "") ? ` → ${c.nhan}` : "", c.nhan ? "" : " (bỏ qua)"))),
        d.thieu_cot.length ? h("p", { class: "canh-bao-do" }, "Thiếu cột bắt buộc: " + d.thieu_cot.join(", ") + ". Dùng tệp mẫu rồi chọn lại tệp.") : null,
        !d.so_dong ? h("p", { class: "canh-bao-do" }, "Tệp chưa có dòng khách nào.") : null,
        d.dong.length ? [h("p", { class: "nho" }, `${d.dong.length} dòng đầu:`),
          bangNho(["Dòng", ...cot.map((c) => c.tieu_de)], d.dong.map((r) => [r.dong, ...r.o]), "xem-truoc")] : null,
        h("div", { class: "chan-nhap" }, h("button", { class: "nut", onclick: () => { st.buoc = 1; st.tep = null; ve(); } }, "‹ Chọn tệp khác"), nutTiep))];
    } else if (st.buoc === 3) {
      const d = st.kt, se = d.so_them + d.so_ghi_de;
      const nutNhap = h("button", { class: "nut chinh", disabled: !se }, se ? `Nhập thật ${so(se)} dòng` : "Không có dòng nào nhập được");
      nutNhap.onclick = async () => {
        if (!(await xacNhan(`Nhập thật: thêm ${so(d.so_them)} khách mới` + (d.ghi_de ? `, ghi đè ${so(d.so_ghi_de)} khách cũ` : "") +
          `? Các dòng lỗi / trùng (${so(d.so_loi + d.so_trung_cu + d.so_trung_tep)}) sẽ bị bỏ qua.`))) return;
        dangLam(nutNhap, "Đang nhập…");
        try { st.kq = await thu(() => gui("/api/khach/nhap", { ghi_de: st.ghiDe, chay_thu: false })); st.buoc = 4; } catch (_) { /* đã báo */ }
        ve();
      };
      than = [h("div", { class: "the khoi-nhap" },
        h("h3", {}, "3. Kiểm tra — đã chạy thử, CHƯA ghi gì"),
        h("div", { class: "hang-o-so" }, oSo("sẽ thêm mới", d.so_them, "xanh"), d.ghi_de ? oSo("sẽ ghi đè khách cũ", d.so_ghi_de, "xanh") : null,
          oSo("trùng khách đã có", d.so_trung_cu, d.so_trung_cu ? "vang" : ""), oSo("trùng trong tệp", d.so_trung_tep, d.so_trung_tep ? "vang" : ""),
          oSo("dòng lỗi", d.so_loi, d.so_loi ? "do" : "")),
        chiTiet(d),
        h("p", { class: "nho" }, "Sửa tệp Excel rồi bấm \"Chọn tệp khác\" để kiểm tra lại; hoặc nhập luôn các dòng hợp lệ."),
        h("div", { class: "chan-nhap" }, h("button", { class: "nut", onclick: () => { st.buoc = 1; st.tep = null; ve(); } }, "‹ Chọn tệp khác"), nutNhap))];
    } else {
      const d = st.kq;
      than = [h("div", { class: "the khoi-nhap" },
        h("h3", {}, "4. Kết quả nhập"),
        h("div", { class: "hang-o-so" }, oSo("đã thêm mới", d.so_them, "xanh"), d.ghi_de ? oSo("đã ghi đè", d.so_ghi_de, "xanh") : null,
          oSo("trùng khách đã có", d.so_trung_cu, d.so_trung_cu ? "vang" : ""), oSo("trùng trong tệp", d.so_trung_tep, d.so_trung_tep ? "vang" : ""),
          oSo("dòng lỗi (bỏ qua)", d.so_loi, d.so_loi ? "do" : "")),
        d.them.length ? h("details", {}, h("summary", {}, h("b", {}, `Khách vừa thêm (${so(d.so_them)})`)),
          h("p", {}, d.them.map((x, i) => [i ? ", " : "", h("a", { href: "#/khach/" + x.khach_id }, x.ma_kh)]))) : null,
        chiTiet(d),
        h("p", { class: "nho" }, "Việc nhập đã ghi nhật ký (ai nhập, tệp nào, bao nhiêu dòng)."),
        h("div", { class: "chan-nhap" }, h("button", { class: "nut", onclick: () => { Object.assign(st, { buoc: 1, tep: null, xt: null, kt: null, kq: null }); ve(); } }, "Nhập tệp khác"),
          h("button", { class: "nut chinh", onclick: () => { S.loc.trang = 1; S.loc.sap_xep = "moi"; dieuHuong("#/khach"); } }, "Xem danh sách khách")))];
    }
    vung.replaceChildren(thanhBuoc(), ...than);
  };
  ve();
  khung("khach", "Khách hàng", tabKhach("ds"), vung);
}

// ---------------------------------------------------------------- luật thu hồi khách
// 06/12/2026 Lượt 1G: bảng luật theo mối quan hệ (nhắc sau X -> thu hồi sau Y chưa chăm sóc, phút / giờ / ngày -> thu về), mặc định TẮT.
// Chạy thử = xem trước, không ghi. Chạy ngay = chạy thử trước, xác nhận rồi mới thu hồi thật. Tự chạy mỗi 5 phút khi có luật bật.
const DON_VI_TG = [[1, "phút"], [60, "giờ"], [1440, "ngày"]];
function bangKetQuaThuHoi(kq) {
  const so = (n) => (n || 0).toLocaleString("vi-VN");
  return h("div", {},
    h("p", { style: "margin:0 0 8px" }, h("b", {}, so(kq.so_thu_hoi)), " khách bị thu hồi",
      kq.so_bo_qua ? [", ", h("b", {}, so(kq.so_bo_qua)), " khách bỏ qua"] : null,
      kq.so_nhac !== undefined ? h("span", { class: "nho" }, ` · ${so(kq.so_nhac)} khách khác đang trong thời gian nhắc`) : null),
    (kq.thu_hoi || []).length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-nhap" },
      h("thead", {}, h("tr", {}, ["Mã", "Khách", "Mối quan hệ", "Chưa chăm sóc", "Từ", "Thu về"].map((t) => h("th", {}, t)))),
      h("tbody", {}, kq.thu_hoi.map((x) => h("tr", {}, h("td", { class: "nho" }, x.ma_kh), h("td", {}, x.ten), h("td", {}, x.mqh),
        h("td", {}, `${x.chua_cham} (luật: ${x.luat})`), h("td", {}, x.tu), h("td", {}, h("b", {}, x.ve))))))) : null,
    (kq.bo_qua || []).length ? [h("p", { class: "nho", style: "margin:10px 0 4px" }, "Bỏ qua (không thu hồi):"),
      h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-nhap" },
        h("thead", {}, h("tr", {}, ["Mã", "Khách", "Người phụ trách", "Lý do"].map((t) => h("th", {}, t)))),
        h("tbody", {}, kq.bo_qua.map((x) => h("tr", {}, h("td", { class: "nho" }, x.ma_kh), h("td", {}, x.ten), h("td", {}, x.tu), h("td", {}, x.ly_do))))))] : null,
    kq.so_thu_hoi > (kq.thu_hoi || []).length ? h("p", { class: "nho" }, `Hiện ${kq.thu_hoi.length} khách đầu.`) : null);
}

// 07/12/2026 Lượt 3F: cơ hội thành công -> đổi mối quan hệ khách (mặc định tắt)
// ---------- 09/12/2026 Lượt 6A: Kết nối — cổng NHẬN dữ liệu từ tổng đài / Chatwoot (mặc định tắt, chỉ Nhóm Admin)
const KQ_NOI = { ghi_khach: ["Đã ghi vào khách", "#16a34a"], hop_cho: ["Khách mới (Hộp chờ)", "#2563eb"], khong_khop: ["Chưa có khách", "#b45309"],
  bo_qua: ["Bỏ qua", "#64748b"], trung: ["Đã ghi trước đó", "#64748b"], loi: ["Lỗi", "#dc2626"] };
async function caiDatKetNoi() {
  const d = await thu(() => api("GET", "/api/cong-noi"));
  const nhan = (x) => x ? h("span", { class: "nhan-gd", style: "background:" + x[1] }, x[0]) : null;
  const xemDuLieu = (n) => hop("Dữ liệu nhận lúc " + ngayGio(n.luc), h("pre", { class: "pre-noi" }, JSON.stringify(n.du_lieu, null, 2)), [], "Đóng");
  const luu = async (c, b) => { await thu(() => api("PUT", "/api/cong-noi/" + c.loai, b)); thongBao("Đã lưu"); chay(); };
  const taoMa = async (c) => {
    if (c.co_ma && !(await xacNhan("Tạo mã mới? Địa chỉ cũ sẽ HẾT DÙNG ngay — phải dán địa chỉ mới vào phần mềm kia."))) return;
    const r = await thu(() => api("POST", `/api/cong-noi/${c.loai}/ma-moi`));
    const dc = location.origin + r.duong_dan;
    const o = h("input", { value: dc, readonly: true, style: "width:100%", "aria-label": "Địa chỉ nhận" });
    await hop("Địa chỉ nhận — chỉ hiện 1 lần", h("div", { style: "display:grid;gap:8px" },
      h("p", { class: "canh-bao", style: "margin:0" }, "Chép ngay và dán vào phần mềm kia. Đóng hộp này sẽ không xem lại được (quên thì tạo mã mới). Ai có địa chỉ này gửi được dữ liệu vào CRM — không gửi qua nhóm chat."),
      o, h("button", { class: "nut chinh", onclick: async () => { o.select(); try { await navigator.clipboard.writeText(dc); } catch (_) { document.execCommand("copy"); } thongBao("Đã chép"); } }, "Chép địa chỉ")), [], "Đóng");
    chay();
  };
  const guiThu = (c) => {
    const o = h("textarea", { rows: 12, style: "width:100%;font-family:monospace;font-size:12px", "aria-label": "Dữ liệu mẫu" }, JSON.stringify(c.mau, null, 2));
    const kq = h("div", {});
    return hop("Gửi thử — chạy như thật nhưng KHÔNG ghi gì", h("div", { style: "display:grid;gap:8px" },
      h("p", { class: "nho", style: "margin:0" }, "Sửa dữ liệu mẫu (vd đổi số điện thoại thành số khách có thật) hoặc dán dữ liệu thật từ nhật ký rồi bấm Chạy thử."), o, kq),
      [{ ten: "Chạy thử", lam: async () => {
        let b; try { b = JSON.parse(o.value); } catch (_) { thongBao("Dữ liệu không đúng dạng JSON.", true); return false; }
        const r = await thu(() => api("POST", `/api/cong-noi/${c.loai}/thu`, b));
        kq.replaceChildren(h("div", { class: "the", style: "padding:10px;display:grid;gap:6px" }, h("div", { class: "kq-thu" }, nhan(KQ_NOI[r.ket_qua]), " ", r.tom_tat),
          h("details", {}, h("summary", {}, "CRM đọc được"), h("pre", { class: "pre-noi" }, JSON.stringify(r.doc_duoc, null, 2)))));
        return false;
      } }], "Đóng");
  };
  const veMayLe = (c) => {
    const ds = Object.entries(c.cau_hinh.may_le || {}).map(([k, v]) => ({ k, v }));
    const bang = h("div", { style: "display:grid;gap:6px" });
    const ve = () => bang.replaceChildren(...ds.map((x, i) => {
      const o = h("input", { value: x.k, maxlength: 40, placeholder: "Máy lẻ (vd 101)", style: "width:130px", "aria-label": "Máy lẻ", oninput: (e) => { x.k = e.target.value; } });
      const n = chon(d.nguoi, x.v, "— Chọn nhân viên —"); n.onchange = () => { x.v = n.value; }; n.setAttribute("aria-label", "Nhân viên");
      return h("div", { style: "display:flex;gap:6px;flex-wrap:wrap;align-items:center" }, o, n, h("button", { class: "nut", onclick: () => { ds.splice(i, 1); ve(); } }, "Bỏ"));
    }), h("div", { style: "display:flex;gap:6px;flex-wrap:wrap" }, h("button", { class: "nut", onclick: () => { ds.push({ k: "", v: "" }); ve(); } }, "+ Thêm máy lẻ"),
      h("button", { class: "nut chinh", onclick: () => luu(c, { cau_hinh: { may_le: Object.fromEntries(ds.filter((x) => x.k.trim() && x.v).map((x) => [x.k.trim(), +x.v])) } }) }, "Lưu máy lẻ")));
    ve();
    return h("div", { style: "display:grid;gap:6px" }, h("b", {}, "Máy lẻ → nhân viên"), bang);
  };
  const veTin = (c) => {
    const hc = h("input", { type: "checkbox", checked: c.cau_hinh.tao_hop_cho !== false });
    const dc = h("input", { value: c.cau_hinh.dia_chi || "", placeholder: "https://chat.tahico.vn", maxlength: 200 });
    return h("div", { style: "display:grid;gap:6px" },
      h("label", { class: "o-check" }, hc, "Người nhắn chưa có trong CRM → tạo khách Hộp chờ"),
      nhanO("Địa chỉ Chatwoot (để trao đổi có link mở hội thoại)", dc),
      h("div", {}, h("button", { class: "nut chinh", onclick: () => luu(c, { cau_hinh: { tao_hop_cho: hc.checked, dia_chi: dc.value } }) }, "Lưu")));
  };
  const the = (c) => h("div", { class: "the the-noi", "data-loai": c.loai, style: "padding:14px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("h3", { style: "margin:0;flex:1;min-width:200px" }, c.ten),
      nhan(c.bat ? ["Đang bật", "#16a34a"] : ["Đang tắt", "#64748b"])),
    h("ul", { class: "nho", style: "margin:0;padding-left:18px;display:grid;gap:3px" }, c.huong_dan.map((x) => h("li", {}, x))),
    h("div", { style: "display:flex;gap:6px;flex-wrap:wrap" },
      h("button", { class: "nut" + (c.co_ma ? "" : " chinh"), onclick: () => taoMa(c) }, c.co_ma ? "Đổi mã (tạo địa chỉ mới)" : "Tạo mã"),
      c.co_ma ? h("button", { class: "nut" + (c.bat ? " do" : " chinh"), onclick: async () => {
        if (c.bat && !(await xacNhan("Tắt cổng này? Dữ liệu phần mềm kia gửi tới sẽ bị từ chối cho tới khi bật lại."))) return;
        luu(c, { bat: !c.bat });
      } }, c.bat ? "Tắt" : "Bật") : null,
      h("button", { class: "nut", onclick: () => guiThu(c) }, "Gửi thử")),
    h("div", { class: "nho" }, `Đã nhận ${c.so_lan} lần` + (c.nhan_cuoi_luc ? ` · lần cuối ${ngayGio(c.nhan_cuoi_luc)}` : "") +
      (Object.keys(c.dem).length ? " · 7 ngày: " + Object.entries(c.dem).map(([k, v]) => `${(KQ_NOI[k] || [k])[0]} ${v}`).join(", ") : "")),
    c.loi_cuoi ? h("div", { class: "canh-bao" }, "Lỗi gần nhất: " + c.loi_cuoi) : null,
    "may_le" in c.cau_hinh ? veMayLe(c) : veTin(c),
    h("details", {}, h("summary", {}, `Nhật ký nhận (${c.nhat_ky.length} lần gần nhất)`),
      c.nhat_ky.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
        h("thead", {}, h("tr", {}, h("th", {}, "Lúc"), h("th", {}, "Kết quả"), h("th", {}, "Chi tiết"), h("th", {}, ""))),
        h("tbody", {}, c.nhat_ky.map((n) => h("tr", {}, h("td", { style: "white-space:nowrap" }, ngayGio(n.luc)), h("td", {}, nhan(KQ_NOI[n.ket_qua] || [n.ket_qua, "#64748b"])),
          h("td", {}, n.khach_id ? h("a", { href: "#/khach/" + n.khach_id }, n.tom_tat) : n.tom_tat),
          h("td", {}, h("button", { class: "nut nho-nut", onclick: () => xemDuLieu(n) }, "Xem dữ liệu")))))))
        : h("div", { class: "trong" }, "Chưa nhận lần nào.")));
  return h("div", { style: "display:grid;gap:12px;max-width:900px" },
    h("p", { class: "nho", style: "margin:0" }, "Chỗ nối sẵn để phần mềm khác GỬI dữ liệu vào CRM. CRM chỉ nhận — không đăng nhập, không sửa / xoá gì bên phần mềm kia. Mặc định tắt; chỉ Nhóm Admin thấy trang này."),
    ...d.cong.map(the));
}

async function caiDatLuatMqh() {
  const d = await thu(() => api("GET", "/api/luat-mqh"));
  const bat = h("input", { type: "checkbox", checked: d.bat, disabled: !d.sua_duoc }), khongHa = h("input", { type: "checkbox", checked: d.khong_ha, disabled: !d.sua_duoc });
  const g = chon(dangDung(S.ch.giai_doan), d.giai_doan_id, "— Chọn mối quan hệ —"); g.disabled = !d.sua_duoc;
  const batDd = h("input", { type: "checkbox", checked: d.don_dau_bat, disabled: !d.sua_duoc });  // 08/12/2026 Lượt 4E
  const gDd = chon(dangDung(S.ch.giai_doan), d.don_dau_giai_doan_id, "— Chọn mối quan hệ —", undefined); gDd.disabled = !d.sua_duoc;
  return h("div", { class: "the", style: "padding:14px;display:grid;gap:10px;max-width:720px" },
    h("h3", { style: "margin:0" }, "Luật đổi mối quan hệ theo sự kiện"),
    h("p", { class: "nho", style: "margin:0" }, "Khi 1 cơ hội (ở bất kỳ chiến dịch nào) được ghi Thành công, hệ thống tự đổi mối quan hệ của khách. Trang khách ghi lại \"Đổi mối quan hệ … (luật: cơ hội thành công …)\". Mặc định tắt."),
    h("label", { class: "o-check" }, bat, h("b", {}, "Bật: cơ hội thành công → đổi mối quan hệ khách thành")), g,
    h("label", { class: "o-check" }, khongHa, "Không hạ cấp: khách đang ở mối quan hệ đứng sau (vd đã là VIP) thì giữ nguyên"),
    h("hr", { style: "border:0;border-top:1px solid #e2e8f0;margin:4px 0;width:100%" }),
    h("label", { class: "o-check" }, batDd, h("b", {}, "Bật: khách có đơn hàng đầu tiên (đơn được duyệt) → đổi mối quan hệ thành")), gDd,
    h("p", { class: "nho", style: "margin:0" }, "Đơn đầu tiên = khách chưa có đơn Đã duyệt / Hoàn thành nào khác (nhãn \"Đơn lần đầu\"). Ô \"Không hạ cấp\" áp dụng cho cả 2 luật."),
    d.sua_duoc ? h("div", {}, h("button", { class: "nut chinh", onclick: async () => {
      await thu(() => api("PUT", "/api/luat-mqh", { bat: bat.checked, giai_doan_id: g.value ? +g.value : null, khong_ha: khongHa.checked,
        don_dau_bat: batDd.checked, don_dau_giai_doan_id: gDd.value ? +gDd.value : null })); thongBao("Đã lưu luật"); chay();
    } }, "Lưu")) : h("p", { class: "nho" }, "Nhóm quyền của bạn chỉ xem được."));
}

async function caiDatThuHoi() {
  let d = await thu(() => api("GET", "/api/thu-hoi"));
  let doi = false;
  const vung = h("div", {});
  const nguoi = dangDung(S.ch.nguoi_dung);
  const ve = () => {
    const sua = d.sua_duoc;
    // Lưu bằng phút; hiện bằng đơn vị lớn nhất chia hết (60 -> 1 giờ, 2880 -> 2 ngày).
    const oSo = (x, ten) => {
      const p = x[ten], dv = p ? [...DON_VI_TG].reverse().find(([n]) => p % n === 0)[0] : 1440;
      const o = h("input", { type: "number", min: 1, value: p ? p / dv : "", disabled: !sua, placeholder: "—", class: "o-ngay" });
      const sDv = h("select", { disabled: !sua, title: "Đơn vị" }, DON_VI_TG.map(([n, t]) => h("option", { value: n, selected: n === dv }, t)));
      const doiGt = () => { x[ten] = o.value === "" ? null : Math.round(+o.value * +sDv.value); doi = true; };
      o.oninput = doiGt; sDv.onchange = doiGt;
      return h("div", { class: "o-thoi-gian" }, o, sDv);
    };
    const dong = d.luat.map((x) => {
      const g = timTheoId(S.ch.giai_doan, x.giai_doan_id) || { ten: "?", mau: "#94a3b8" };
      const tich = h("input", { type: "checkbox", checked: x.bat, disabled: !sua, "aria-label": "Bật luật " + g.ten });
      const sVe = h("select", { disabled: !sua }, Object.entries(d.thu_ve).map(([m, t]) => h("option", { value: m, selected: x.thu_ve === m }, t)));
      const sNguoi = chon(nguoi, x.nguoi_nhan_id, "— Chọn người —"); sNguoi.disabled = !sua;
      sNguoi.style.display = x.thu_ve === "nguoi" ? "" : "none";
      tich.onchange = () => { x.bat = tich.checked; doi = true; tr.classList.toggle("tat", !x.bat); };
      sVe.onchange = () => { x.thu_ve = sVe.value; sNguoi.style.display = x.thu_ve === "nguoi" ? "" : "none"; doi = true; };
      sNguoi.onchange = () => { x.nguoi_nhan_id = sNguoi.value ? +sNguoi.value : null; doi = true; };
      const tr = h("tr", { class: x.bat ? "" : "tat" }, h("td", {}, tich),
        h("td", {}, h("span", { class: "nhan-gd", style: `background:${g.mau}` }, g.ten)),
        h("td", { "data-nhan": "Nhắc sau" }, oSo(x, "nhac_phut")), h("td", { "data-nhan": "Thu hồi sau" }, oSo(x, "thu_hoi_phut")),
        h("td", { "data-nhan": "Thu về" }, h("div", { class: "o-thu-ve" }, sVe, sNguoi)));
      return tr;
    });
    const chayThu = async () => {
      if (doi) return thongBao("Bấm \"Lưu luật\" trước — chạy thử dùng luật đã lưu.", true);
      const kq = await thu(() => api("POST", "/api/thu-hoi/chay", { chay_thu: true }));
      await hop("Chạy thử — CHƯA ghi gì", bangKetQuaThuHoi(kq), [], "Đóng");
    };
    const chayNgay = async () => {
      if (doi) return thongBao("Bấm \"Lưu luật\" trước — chạy dùng luật đã lưu.", true);
      const kq = await thu(() => api("POST", "/api/thu-hoi/chay", { chay_thu: true }));
      if (!kq.so_thu_hoi) { await hop("Chạy ngay", bangKetQuaThuHoi(kq), [], "Đóng"); return; }
      const ok = await hop("Chạy ngay — xem trước", bangKetQuaThuHoi(kq), [{ ten: `Thu hồi ${kq.so_thu_hoi} khách ngay`, lop: "chinh", lam: () => true }]);
      if (!ok) return;
      const r = await thu(() => api("POST", "/api/thu-hoi/chay", { chay_thu: false }));
      thongBao(`Đã thu hồi ${r.so_thu_hoi} khách`);
      d = await thu(() => api("GET", "/api/thu-hoi")); ve();
    };
    vung.replaceChildren(
      h("div", { class: "the khoi-nhap" },
        h("h3", {}, "Luật thu hồi khách"),
        h("p", { class: "nho", style: "margin:0 0 10px" },
          "Khách quá thời gian ", h("b", {}, "chưa chăm sóc"), " (chưa có trao đổi / đổi mối quan hệ, tính từ lần chăm sóc cuối hoặc lúc được giao) thì: ",
          h("b", {}, "nhắc"), " người phụ trách (nút \"Sắp thu hồi\" ở danh sách khách), quá thời gian ", h("b", {}, "thu hồi"),
          " thì chuyển khách về nơi chọn. Mặc định TẮT — chỉ luật được tích mới chạy. Khi có luật bật, hệ thống tự kiểm ",
          h("b", {}, `mỗi ${d.chu_ky_phut} phút`), " (cả ngoài giờ). \"Chờ chia lại\" = bỏ trống người phụ trách, người xem được tất cả khách lọc \"Chờ chia lại\" để chia."),
        h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-thu-hoi" },
          h("thead", {}, h("tr", {}, ["Bật", "Mối quan hệ", "Nhắc sau", "Thu hồi sau", "Thu về"].map((t) => h("th", {}, t)))),
          h("tbody", {}, dong))),
        h("div", { class: "chan-nhap" },
          h("button", { class: "nut", onclick: chayThu, title: "Xem khách nào sẽ bị thu hồi — không ghi gì" }, "Chạy thử (xem trước)"),
          sua ? h("button", { class: "nut", onclick: chayNgay }, "Chạy ngay") : null,
          sua ? h("button", { class: "nut chinh", onclick: async () => {
            d = await thu(() => api("PUT", "/api/thu-hoi", { luat: d.luat })); doi = false;
            S.ch.thu_hoi_bat = d.luat.some((x) => x.bat); thongBao("Đã lưu luật thu hồi"); ve();
          } }, "Lưu luật") : null)),
      h("div", { class: "the khoi-nhap", style: "margin-top:12px" },
        h("h3", {}, "Các lần chạy gần đây"),
        d.lan_chay.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-nhap" },
          h("thead", {}, h("tr", {}, ["Lúc", "Người chạy", "Thu hồi", "Bỏ qua", ""].map((t) => h("th", {}, t)))),
          h("tbody", {}, d.lan_chay.map((x) => h("tr", {}, h("td", {}, ngayGio(x.luc)), h("td", {}, x.nguoi || "Tự động"),
            h("td", {}, x.so_thu_hoi), h("td", {}, x.so_bo_qua),
            h("td", {}, x.so_thu_hoi || x.so_bo_qua ? h("button", { class: "nut nho-nut", onclick: () => hop("Lần chạy " + ngayGio(x.luc),
              bangKetQuaThuHoi(Object.assign({ so_thu_hoi: x.so_thu_hoi, so_bo_qua: x.so_bo_qua }, x.chi_tiet)), [], "Đóng") }, "Xem") : null)))))) :
          h("p", { class: "nho", style: "margin:0" }, "Chưa chạy lần nào.")));
  };
  ve();
  return vung;
}

// ================================================================ 07/12/2026 Lượt 3A: chiến dịch (Marketing → Chiến dịch)
const tabMkt = (dang) => [co("chien_dich") ? ["Chiến dịch", "#/chien-dich", dang === "cd"] : null, co("co_hoi") ? ["Cơ hội", "#/co-hoi", dang === "ch"] : null].filter(Boolean);
const locCd = () => (S.locCd = S.locCd || { q: "", tao_boi_id: "", da_xoa: "", tg: "", tu: "", den: "", sap_xep: "moi" });
const CACH_CHIA = { tay: "Không tự chia", deu: "Chia đều số lượng", luot: "Chia theo lượt", phan_tram: "Chia theo %" };
const KIEU_TG = { tat_ca: "Tất cả", phong_ban: "Phòng ban", nhan_vien: "Nhân viên" };
const BUOC_CD_MAC_DINH = [["Thông tin khách hàng", 20], ["Tiếp cận khách hàng", 40], ["Gặp mặt và chăm sóc", 60], ["Chốt sales - Bán hàng", 80]];
const tomChu = (t, n) => { t = (t || "").replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n) + "…" : t; };
const tenLyDo = (id) => (timTheoId(S.ch.ly_do_that_bai, id) || {}).ten || "—";
const nhanO = (t, e, bb, ghi) => h("label", { class: "o-form" }, h("span", { class: bb ? "bat-buoc" : "" }, t), e, ghi ? h("span", { class: "nho" }, ghi) : null);

async function trangDsChienDich() {
  if (!co("chien_dich")) { khung("marketing", "Marketing", [], h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được vào Chiến dịch.")); return; }
  const L = locCd();
  const d = await thu(() => api("GET", "/api/chien-dich?" + new URLSearchParams(Object.entries(L).filter(([, v]) => v !== ""))));
  const tim = h("input", { type: "search", placeholder: "Tìm tên / mã chiến dịch…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const doi = (f, e) => { e.onchange = () => { L[f] = e.value; chay(); }; return e; };
  const oChon = (f, ds) => doi(f, h("select", { "aria-label": f }, ds.map(([v, t]) => h("option", { value: v, selected: L[f] === v }, t))));
  const nguoiTao = doi("tao_boi_id", chon(S.ch.nguoi_dung, L.tao_boi_id, "— Người tạo —"));
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { class: "thanh-loc" }, tim, nguoiTao, oChon("da_xoa", [["", "Đang sử dụng"], ["true", "Đã xoá"]]),
      oChon("tg", [["", "Mọi lúc"], ["thang_nay", "Tháng này"], ["thang_truoc", "Tháng trước"], ["nam_nay", "Năm nay"], ["khoang", "Khoảng ngày…"]]),
      L.tg === "khoang" ? [doi("tu", h("input", { type: "date", value: L.tu, title: "Từ ngày" })), doi("den", h("input", { type: "date", value: L.den, title: "Đến ngày" }))] : null,
      oChon("sap_xep", [["moi", "Mới tạo trước"], ["cu", "Cũ trước"], ["ten", "Theo tên"]]),
      h("span", { style: "flex:1" }),
      d.them_duoc ? h("button", { class: "nut chinh", onclick: () => dieuHuong("#/chien-dich/them") }, "+ Thêm chiến dịch") : null),
    d.chien_dich.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-cd" },
      h("thead", {}, h("tr", {}, ["#", "Tên chiến dịch", "Ngày tạo", "Người phụ trách", "Cơ hội mới trong tháng", "Tổng số khách"].map((t) => h("th", {}, t)))),
      h("tbody", {}, d.chien_dich.map((c, i) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/chien-dich/" + c.id) },
        h("td", { class: "nho" }, i + 1),
        h("td", { class: "o-ten-cd" }, h("a", { href: "#/chien-dich/" + c.id, onclick: (e) => e.stopPropagation() }, h("span", { class: "ma-cd" }, c.ma), " ", c.ten),
          c.mo_ta ? h("div", { class: "nho" }, tomChu(c.mo_ta, 140)) : null),
        h("td", {}, ngay(c.tao_luc)), h("td", {}, tenNguoi(c.quan_ly_id)),
        h("td", { class: "so" }, c.thong_ke.moi_thang), h("td", { class: "so" }, c.thong_ke.so_khach))))))
      : h("div", { class: "trong" }, L.q || L.tao_boi_id || L.tg || L.da_xoa ? "Không có chiến dịch khớp bộ lọc." : "Chưa có chiến dịch. Bấm \"+ Thêm chiến dịch\" để bắt đầu."),
    d.chien_dich.length >= 1000 ? h("p", { class: "nho" }, "Chỉ hiện 1000 chiến dịch — gõ ô tìm để thu hẹp.") : null]);
}

const BUOC_FORM_CD = ["Thông tin chiến dịch", "Cài đặt chiến dịch", "Các bước xử lý cơ hội", "Khách hàng và mục tiêu"];
async function trangFormChienDich(cd, buocDau) {
  const moi = !cd;
  if (moi ? !co("chien_dich", "them") : !cd.sua_duoc) { dieuHuong(moi ? "#/chien-dich" : "#/chien-dich/" + cd.id); return; }
  const dsCd = (await thu(() => api("GET", "/api/chien-dich?gon=true"))).filter((x) => moi || x.id !== cd.id);
  const nguoi = dangDung(S.ch.nguoi_dung);
  const d = moi ? { ten: "", ma: "", cho_giay: 0, cho_trung: true, mo_ta: "", quan_ly_id: S.toi.id, tham_gia_kieu: "nhan_vien", tham_gia_phong: [],
    xem_toan_bo: false, an_thong_tin: false, ly_do_ids: [], thanh_cong_cd_id: null, that_bai_cd_id: null, cach_chia: "tay", uu_tien_npt: false, tu_them: {},
    dat_npt_khach: false, buoc: BUOC_CD_MAC_DINH.map(([ten, xs]) => ({ ten, mo_ta: "", xac_suat: xs })), nguoi: [] } : JSON.parse(JSON.stringify(cd));
  let buocSo = Math.min(4, Math.max(1, +buocDau || 1));
  const vung = h("div"), thanhBuoc = h("div", { class: "thanh-buoc", role: "tablist" }), chan = h("div", { class: "chan-buoc" });
  const inp = (f, props) => { const e = h("input", Object.assign({ value: d[f] ?? "" }, props || {})); e.oninput = () => { d[f] = e.type === "number" ? e.value : e.value; }; return e; };
  const ta = (f, props) => { const e = h("textarea", props || {}, d[f] || ""); e.oninput = () => { d[f] = e.value; }; return e; };
  const tich = (f, t) => { const e = h("input", { type: "checkbox", checked: !!d[f] }); e.onchange = () => { d[f] = e.checked; }; return h("label", { class: "o-check" }, e, t); };
  const radio = (f, v, t, veLai) => { const e = h("input", { type: "radio", name: "cd_" + f, checked: d[f] === v }); e.onchange = () => { d[f] = v; if (veLai) ve(); }; return h("label", { class: "o-check" }, e, t); };
  const nguoiCo = (id) => nguoi.concat(id && !timTheoId(nguoi, id) ? [timTheoId(S.ch.nguoi_dung, id)].filter(Boolean) : []);

  const b1 = () => h("div", { class: "form-viec" },
    h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin chiến dịch"),
      nhanO("Tên chiến dịch", inp("ten", { maxlength: 255, placeholder: `Chiến dịch bán hàng ngày ${dmy(homNayVN())}` }), false, "Bỏ trống = tên theo ngày tạo."),
      nhanO("Mã chiến dịch", inp("ma", { maxlength: 40, placeholder: moi ? "Bỏ trống = tự sinh (CD0001)" : "" })),
      nhanO("Thời gian chờ để đăng ký được cơ hội mới (giây)", inp("cho_giay", { type: "number", min: 0, max: 86400 }), false,
        "Người tham gia vừa tự lấy 1 cơ hội ở mục \"Chưa có\" thì phải chờ bấy nhiêu giây mới lấy được cơ hội tiếp. 0 = không chờ."),
      h("div", { class: "o-form" }, h("span", {}, "Cho phép trùng cơ hội"), h("div", { class: "hang-chon" }, radio("cho_trung", true, "Có"), radio("cho_trung", false, "Không")),
        h("span", { class: "nho" }, "Không = 1 khách chỉ có 1 cơ hội đang mở trong chiến dịch này.")),
      nhanO("Mô tả chiến dịch", ta("mo_ta", { rows: 8, placeholder: "Mục tiêu, ai thực hiện, KPI đo lường, nguyên tắc…" }))),
    h("section", { class: "the cot-form ghi-chu-cd" }, h("h3", {}, "Chú thích"),
      h("p", {}, "Chiến dịch là 1 kế hoạch bán hàng thu nhỏ: khách mục tiêu, ai bán, bán theo những bước nào."),
      h("p", {}, "Mỗi khách trong chiến dịch là 1 cơ hội, mỗi cơ hội có 1 người phụ trách. Người tham gia tự lấy cơ hội ở mục \"Chưa có\", hoặc người quản lý chia."),
      h("p", {}, "Không cần tạo chiến dịch mới mỗi tháng: dùng 1 chiến dịch cố định, xem theo tháng bằng bộ lọc ngày.")));

  const b2 = () => {
    const ql = chon(nguoiCo(d.quan_ly_id), d.quan_ly_id); ql.onchange = () => { d.quan_ly_id = +ql.value; };
    const chipPhong = h("div", { class: "chip-ds" });
    const vePhong = () => chipPhong.replaceChildren(...d.tham_gia_phong.map((id) => h("span", { class: "chip" }, tenPhong(id),
      h("button", { type: "button", title: "Bỏ", onclick: () => { d.tham_gia_phong = d.tham_gia_phong.filter((x) => x !== id); vePhong(); } }, "×"))));
    vePhong();
    const themPhong = chonCay(S.ch.bo_phan || [], "", "+ Thêm phòng ban");
    themPhong.onchange = () => { const v = +themPhong.value; if (v && !d.tham_gia_phong.includes(v)) { d.tham_gia_phong.push(v); vePhong(); } themPhong.value = ""; };
    const chonCdDich = (f) => { const e = chon(dsCd, d[f], "— Không chuyển —", (x) => `${x.ma} · ${x.ten}`); e.onchange = () => { d[f] = e.value ? +e.value : null; }; return e; };
    const lyDo = dangDung(S.ch.ly_do_that_bai);
    return h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Người bán hàng"),
        nhanO("Người quản lý", ql, true, "Thấy toàn bộ cơ hội, chia / trộn cơ hội, sửa chiến dịch."),
        h("div", { class: "o-form" }, h("span", {}, "Người tham gia"),
          h("div", { class: "hang-chon" }, Object.entries(KIEU_TG).map(([v, t]) => radio("tham_gia_kieu", v, t, true))),
          h("span", { class: "nho" }, d.tham_gia_kieu === "tat_ca" ? "Mọi người trong công ty." : d.tham_gia_kieu === "phong_ban" ? "Người trong các phòng đã chọn (gồm cả phòng con)." : "Chỉ những người trong bảng nhân viên bên dưới.")),
        d.tham_gia_kieu === "phong_ban" ? h("div", { class: "o-form" }, h("span", { class: "bat-buoc" }, "Phòng ban tham gia"), chipPhong, themPhong) : null,
        bangNguoiCd(d, nguoi),
        tich("xem_toan_bo", "Cho phép người tham gia xem toàn bộ cơ hội (không tích = mỗi người chỉ thấy cơ hội của mình + mục \"Chưa có\")"),
        tich("an_thong_tin", "Ẩn thông tin cơ hội: người không phụ trách thấy SĐT / email bị che")),
      h("section", { class: "the cot-form" }, h("h3", {}, "Chia cơ hội"),  // 07/12/2026 Lượt 3C
        h("div", { class: "o-form" }, h("span", {}, "Cách chia cơ hội mới"),
          h("div", { class: "hang-chon" }, Object.entries(CACH_CHIA).map(([v, t]) => radio("cach_chia", v, t, true))),
          h("span", { class: "nho" }, {
            tay: "Cơ hội mới vào mục \"Chưa có\": người tham gia tự bấm Nhận, hoặc người quản lý bấm Trộn.",
            deu: "Ai đang giữ ít cơ hội đang mở nhất (trong chiến dịch) nhận trước; người mới vào nhận cho tới khi bằng người cũ.",
            luot: "Lần lượt từ trên xuống theo bảng nhân viên.",
            phan_tram: "Theo % ở bảng nhân viên — tổng % của người nhận tự động phải bằng 100." }[d.cach_chia])),
        d.cach_chia !== "tay" && !d.nguoi.some((x) => x.nhan_tu_dong !== false) ? h("div", { class: "canh-bao" }, "Bảng nhân viên chưa có ai \"Nhận tự động\" → cơ hội mới vẫn vào mục \"Chưa có\".") : null,
        tich("uu_tien_npt", "Ưu tiên chia cho người phụ trách khách hàng (nếu người đó đang nhận tự động)"),
        tich("dat_npt_khach", "Khi chia / giao cơ hội thì đặt luôn người phụ trách khách hàng = người nhận cơ hội"),
        h("span", { class: "nho" }, "Bảng nhân viên ở khối \"Người bán hàng\": cột \"Nhận tự động\" (không tích = chỉ tham gia, không được chia)" + (d.cach_chia === "phan_tram" ? " và cột %." : "."))),
      h("section", { class: "the cot-form" }, h("h3", {}, "Khi thành công / thất bại"),
        nhanO("Thành công → tạo cơ hội ở chiến dịch", chonCdDich("thanh_cong_cd_id")),
        nhanO("Thất bại → tạo cơ hội ở chiến dịch", chonCdDich("that_bai_cd_id"), false, "Vd: thất bại → chiến dịch nuôi dưỡng."),
        h("div", { class: "o-form" }, h("span", {}, "Lý do thất bại dùng trong chiến dịch"),
          h("div", { class: "ds-tich" }, lyDo.map((x) => { const e = h("input", { type: "checkbox", checked: d.ly_do_ids.includes(x.id) });
            e.onchange = () => { d.ly_do_ids = e.checked ? d.ly_do_ids.concat(x.id) : d.ly_do_ids.filter((i) => i !== x.id); };
            return h("label", { class: "o-check" }, e, x.ten); })),
          h("span", { class: "nho" }, "Không tích lý do nào = dùng mọi lý do. Danh mục chung ở Cài đặt → Lý do thất bại."))));
  };

  const b3 = () => {
    const ds = h("div", { class: "ds-buoc-cd" });
    const veDs = () => ds.replaceChildren(...d.buoc.map((b, i) => {
      const ten = h("input", { value: b.ten, maxlength: 120, placeholder: "Tên bước", "aria-label": `Tên bước ${i + 1}` }); ten.oninput = () => { b.ten = ten.value; };
      const mt = h("input", { value: b.mo_ta || "", maxlength: 500, placeholder: "Mô tả (không bắt buộc)", "aria-label": `Mô tả bước ${i + 1}` }); mt.oninput = () => { b.mo_ta = mt.value; };
      const xs = h("input", { type: "number", min: 0, max: 100, value: b.xac_suat ?? "", class: "o-xs", "aria-label": `Xác suất bước ${i + 1}` }); xs.oninput = () => { b.xac_suat = xs.value === "" ? null : +xs.value; };
      const doiCho = (j) => { const t = d.buoc[i]; d.buoc[i] = d.buoc[j]; d.buoc[j] = t; veDs(); };
      return h("div", { class: "dong-buoc-cd" }, h("b", { class: "so-buoc" }, i + 1), ten, h("span", { class: "o-xs-b" }, xs, "%"), mt,
        h("span", { class: "nut-buoc" },
          h("button", { type: "button", class: "nut nho-nut", title: "Lên", disabled: i === 0, onclick: () => doiCho(i - 1) }, "↑"),
          h("button", { type: "button", class: "nut nho-nut", title: "Xuống", disabled: i === d.buoc.length - 1, onclick: () => doiCho(i + 1) }, "↓"),
          h("button", { type: "button", class: "nut do nho-nut", title: "Xoá bước", disabled: d.buoc.length === 1, onclick: () => { d.buoc.splice(i, 1); veDs(); } }, "✕")));
    }));
    veDs();
    return h("section", { class: "the cot-form" }, h("h3", {}, "Các bước xử lý cơ hội"),
      h("p", { class: "nho", style: "margin:0" }, "Các bước chuyển khách từ chưa quan tâm → muốn mua. Vd: Tiềm năng › Xác định nhu cầu › Chăm sóc › Chốt sale. % = xác suất chốt khi cơ hội ở bước đó."),
      ds, h("div", {}, h("button", { type: "button", class: "nut", onclick: () => { d.buoc.push({ ten: "", mo_ta: "", xac_suat: null }); veDs(); ds.lastChild.querySelector("input").focus(); } }, "+ Thêm bước")),
      h("p", { class: "nho", style: "margin:0" }, "Không cần tạo bước \"Thành công\" / \"Thất bại\": mỗi cơ hội có kết quả Thành công (số tiền) hoặc Thất bại (chọn lý do) riêng."));
  };

  // 07/12/2026 Lượt 3F: tự động thêm khách theo điều kiện (mặc định tắt) + Chạy thử
  const b4 = () => {
    const t = d.tu_them = d.tu_them || {};
    t.danh_sach = t.danh_sach || {}; t.nhom = t.nhom || {}; t.don_hang = t.don_hang || {}; t.don_hang.san_pham = t.don_hang.san_pham || [];
    for (const f of ["nhom_ids", "tinh", "phu_trach_ids", "giai_doan_ids"]) t.nhom[f] = t.nhom[f] || [];
    const tichT = (o, f, ten) => { const e = h("input", { type: "checkbox", checked: !!o[f] }); e.onchange = () => { o[f] = e.checked; }; return h("label", { class: "o-check" }, e, ten); };
    const nhieu = (mang, ds, ten, nhan) => {
      const vung = h("div", { class: "chip-ds" });
      const ve2 = () => vung.replaceChildren(...mang.map((id) => h("span", { class: "chip" }, nhan(id),
        h("button", { type: "button", title: "Bỏ", onclick: () => { mang.splice(mang.indexOf(id), 1); ve2(); } }, "×"))));
      const them = chon(ds, "", ten); them.onchange = () => { const v = +them.value; if (v && !mang.includes(v)) mang.push(v); them.value = ""; ve2(); };
      ve2();
      return h("div", { style: "display:grid;gap:6px" }, vung, them);
    };
    const ngayO = (f) => { const e = h("input", { type: "date", value: t.danh_sach[f] || "" }); e.onchange = () => { t.danh_sach[f] = e.value; }; return e; };
    const nNgay = h("input", { type: "number", min: 1, max: 3650, value: t.danh_sach.khong_tuong_tac_ngay || "", placeholder: "Vd: 30" });
    nNgay.oninput = () => { t.danh_sach.khong_tuong_tac_ngay = nNgay.value ? +nNgay.value : null; };
    const tinh = h("input", { value: t.nhom.tinh.join(", "), placeholder: "Vd: TP.HCM, Bình Dương" });
    tinh.oninput = () => { t.nhom.tinh = tinh.value.split(",").map((x) => x.trim()).filter(Boolean); };
    // 08/12/2026 Lượt 4E: khối "Từ đơn hàng"
    const dh = t.don_hang;
    const soO = (f, ph, tienTe) => { const e = h("input", { inputmode: "numeric", value: dh[f] ?? "", placeholder: ph });
      e.oninput = () => { const v = e.value.replace(/\D/g, ""); dh[f] = v ? +v : null; }; if (tienTe) e.onblur = () => { e.value = dh[f] != null ? dh[f].toLocaleString("vi-VN") : ""; }; return e; };
    const ngayD = (f) => { const e = h("input", { type: "date", value: dh[f] || "" }); e.onchange = () => { dh[f] = e.value; }; return e; };
    const vungSp = h("div", { class: "chip-ds" });
    const veSp = () => vungSp.replaceChildren(...dh.san_pham.map((x) => h("span", { class: "chip" }, `${x.ma} — ${x.ten}`,
      h("button", { type: "button", title: "Bỏ", onclick: () => { dh.san_pham.splice(dh.san_pham.indexOf(x), 1); veSp(); } }, "×"))));
    veSp();
    const timSp = h("input", { type: "search", placeholder: "Gõ mã / tên sản phẩm…", "aria-label": "Tìm sản phẩm (tự thêm khách)" }), kqSp = h("div", { class: "kq-tim" });
    let henSp; timSp.oninput = () => { clearTimeout(henSp); henSp = setTimeout(async () => {
      const q = timSp.value.trim(); kqSp.replaceChildren(); if (q.length < 2) return;
      const r = await api("GET", "/api/san-pham?so_dong=8&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = (r && r.san_pham) || [];
      kqSp.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault();
        if (!dh.san_pham.some((y) => y.id === x.id)) dh.san_pham.push({ id: x.id, ma: x.ma, ten: x.ten }); timSp.value = ""; kqSp.replaceChildren(); veSp(); } }, `${x.ma} — ${x.ten}`))
        : [h("span", { class: "nho" }, "Không thấy sản phẩm.")]));
    }, 350); };
    const kq = h("div", { class: "nho" });
    const lc = t.lan_cuoi;
    return h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Tự động thêm khách"),
        h("p", { class: "nho", style: "margin:0" }, "Thêm tay: nút \"+ Thêm cơ hội\" trong chiến dịch, hoặc chọn nhiều khách ở danh sách khách → Thêm cơ hội."),
        tichT(t, "bat", h("b", {}, "Bật tự động thêm khách (máy chạy mỗi 10 phút)")),
        h("p", { class: "nho", style: "margin:0" }, "Khách khớp 1 trong các khối đang bật sẽ được thêm (khớp đủ mọi điều kiện đã điền trong khối). Khách đã có cơ hội trong chiến dịch (kể cả đã kết thúc), khách Hộp chờ thì bỏ qua. Cơ hội mới: nguồn Tự động, chiến dịch tự chia."),
        h("div", { class: "khoi-tu-them" }, tichT(t.danh_sach, "bat", h("b", {}, "Từ danh sách khách")),
          h("div", { class: "luoi-form" }, nhanO("Ngày tạo khách từ", ngayO("tu")), nhanO("đến", ngayO("den")),
            nhanO("Không tương tác (không liên hệ) từ … ngày", nNgay))),
        h("div", { class: "khoi-tu-them" }, tichT(t.nhom, "bat", h("b", {}, "Từ nhóm")),
          h("div", { class: "luoi-form" }, nhanO("Nhóm khách", nhieu(t.nhom.nhom_ids, dangDung(S.ch.nhom), "+ Thêm nhóm", tenNhom)),
            nhanO("Tỉnh / thành (cách nhau dấu phẩy)", tinh),
            nhanO("Người phụ trách khách", nhieu(t.nhom.phu_trach_ids, dangDung(S.ch.nguoi_dung), "+ Thêm người", tenNguoi)),
            nhanO("Mối quan hệ", nhieu(t.nhom.giai_doan_ids, dangDung(S.ch.giai_doan), "+ Thêm mối quan hệ", (id) => (timTheoId(S.ch.giai_doan, id) || {}).ten || "?")))),
        h("div", { class: "khoi-tu-them" }, tichT(dh, "bat", h("b", {}, "Từ đơn hàng")),
          h("p", { class: "nho", style: "margin:0" }, "Chỉ tính đơn Đã duyệt / Đã hoàn thành. Ngày đặt + giá trị + sản phẩm: khách có ít nhất 1 đơn khớp cùng lúc các điều kiện đã điền."),
          h("div", { class: "luoi-form" }, nhanO("Không đặt hàng từ … ngày (đã từng mua)", soO("khong_dat_hang_ngay", "Vd: 60")),
            nhanO("Ngày đặt đơn từ", ngayD("tu")), nhanO("đến", ngayD("den")),
            nhanO("Giá trị đơn từ (đồng)", soO("gia_tri_tu", "Vd: 5.000.000", true)), nhanO("đến (đồng)", soO("gia_tri_den", "", true)),
            h("div", { class: "o-form rong" }, h("span", {}, "Đơn có 1 trong các sản phẩm"), vungSp, h("div", {}, timSp, kqSp)))),
        h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;align-items:center" },
          h("button", { type: "button", class: "nut", onclick: async () => {
            const r = await thu(() => api("POST", "/api/tu-them/chay-thu", { chien_dich_id: moi ? null : cd.id, tu_them: t }));
            kq.replaceChildren(h("b", {}, `Chạy thử: sẽ thêm ${r.so} khách`), r.so > r.toi_da ? ` (mỗi lượt tối đa ${r.toi_da}, lượt sau thêm tiếp)` : "",
              r.so_xem_duoc < r.so ? ` · bạn xem được ${r.so_xem_duoc}` : "", r.mau.length ? h("div", {}, "Vd: " + r.mau.map((x) => x.ten).join(", ")) : "");
          } }, "Chạy thử (không ghi gì)"),
          !moi && cd.sua_duoc && (cd.tu_them || {}).bat ? h("button", { type: "button", class: "nut", onclick: async () => {
            const r = await thu(() => api("POST", `/api/chien-dich/${cd.id}/tu-them/chay`)); thongBao(`Đã thêm ${r.so} khách`);
          } }, "Chạy ngay (theo cài đặt đã lưu)") : null),
        kq,
        lc ? h("p", { class: "nho", style: "margin:0" }, `Lần chạy gần nhất: ${ngayGio(lc.luc)} · thêm ${lc.so} khách${lc.loi ? " · bỏ qua: " + lc.loi : ""}`) : null));
  };

  const ve = () => {
    thanhBuoc.replaceChildren(...BUOC_FORM_CD.map((t, i) => h("button", { type: "button", role: "tab", "aria-selected": buocSo === i + 1 ? "true" : "false",
      class: buocSo === i + 1 ? "dang" : "", onclick: () => { buocSo = i + 1; ve(); } }, h("b", {}, i + 1), " ", t)));
    vung.replaceChildren(buocSo === 1 ? b1() : buocSo === 2 ? b2() : buocSo === 3 ? b3() : b4());
    chan.replaceChildren(buocSo > 1 ? h("button", { class: "nut", onclick: () => { buocSo--; ve(); } }, "‹ Quay lại") : h("span"),
      buocSo < 4 ? h("button", { class: "nut", onclick: () => { buocSo++; ve(); } }, "Tiếp ›") : h("span"));
  };
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const gui = Object.assign({}, d, { cho_giay: +d.cho_giay || 0, nguoi: d.nguoi.map((x) => ({ nguoi_dung_id: x.nguoi_dung_id, nhan_tu_dong: x.nhan_tu_dong !== false, phan_tram: +x.phan_tram || 0 })) });
      for (const f of ["id", "tham_gia", "thong_ke", "sua_duoc", "xoa_duoc", "quan_ly", "la_tham_gia", "tao_luc", "tao_boi_id", "da_xoa"]) delete gui[f];
      if (!String(gui.ma || "").trim()) delete gui.ma;
      const r = await thu(() => moi ? api("POST", "/api/chien-dich", gui) : api("PUT", "/api/chien-dich/" + cd.id, gui));
      thongBao(moi ? `Đã thêm chiến dịch ${r.ma}` : "Đã lưu");
      dieuHuong("#/chien-dich/" + r.id);
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  ve();
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, moi ? "Thêm mới chiến dịch" : `Sửa chiến dịch ${cd.ma}`),
      h("button", { class: "nut", onclick: () => dieuHuong(moi ? "#/chien-dich" : "#/chien-dich/" + cd.id) }, "Huỷ"),
      h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, moi ? "Hoàn thành" : "Lưu")),
    thanhBuoc, vung, chan]);
}

function bangNguoiCd(d, nguoi) {
  const vung = h("div", { class: "o-form" });
  const ve = () => {
    const them = chon(nguoi.filter((x) => !d.nguoi.some((y) => y.nguoi_dung_id === x.id)), "", "+ Thêm nhân viên");
    them.onchange = () => { if (them.value) d.nguoi.push({ nguoi_dung_id: +them.value, nhan_tu_dong: true, phan_tram: 0 }); ve(); };
    const pt = d.cach_chia === "phan_tram", tongPt = d.nguoi.filter((x) => x.nhan_tu_dong !== false).reduce((a, x) => a + (+x.phan_tram || 0), 0);
    vung.replaceChildren(h("span", { class: d.tham_gia_kieu === "nhan_vien" ? "bat-buoc" : "" }, "Bảng nhân viên"),
      d.nguoi.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-nguoi-cd" },
        h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Nhân viên"), h("th", {}, "Nhận tự động"), pt ? h("th", {}, `% (tổng ${tongPt})`) : null, h("th", {}))),
        h("tbody", {}, d.nguoi.map((x, i) =>
        h("tr", {}, h("td", { class: "nho" }, i + 1), h("td", {}, tenNguoi(x.nguoi_dung_id)),
          h("td", {}, (() => { const e = h("input", { type: "checkbox", checked: x.nhan_tu_dong !== false, "aria-label": "Nhận cơ hội tự động" }); e.onchange = () => { x.nhan_tu_dong = e.checked; ve(); }; return e; })()),
          pt ? h("td", {}, (() => { const e = h("input", { type: "number", min: 0, max: 100, value: x.phan_tram || 0, class: "o-xs", disabled: x.nhan_tu_dong === false, "aria-label": "Phần trăm" });
            e.onchange = () => { x.phan_tram = +e.value || 0; ve(); }; return e; })()) : null,
          h("td", { class: "nut-dong" },
            h("button", { type: "button", class: "nut nho-nut", title: "Lên", disabled: i === 0, onclick: () => { [d.nguoi[i - 1], d.nguoi[i]] = [d.nguoi[i], d.nguoi[i - 1]]; ve(); } }, "↑"),
            h("button", { type: "button", class: "nut do nho-nut", title: "Bỏ", onclick: () => { d.nguoi.splice(i, 1); ve(); } }, "✕"))))))) : h("span", { class: "nho" }, "Chưa có ai."),
      them,
      h("span", { class: "nho" }, d.tham_gia_kieu === "nhan_vien" ? "Người trong bảng = người tham gia chiến dịch." : "Kiểu Tất cả / Phòng ban: bảng này chỉ dùng để chia cơ hội tự động (khối Chia cơ hội)."));
  };
  ve();
  return vung;
}

// ================================================================ 07/12/2026 Lượt 3B: cơ hội trong chiến dịch (Kanban / Danh sách)
const KQ_CH = { mo: ["Đang thực hiện", "#2563eb"], thanh_cong: ["Thành công", "#16a34a"], that_bai: ["Thất bại", "#dc2626"] };
const NGUON_CH = { du_lieu_khach: "Dữ liệu khách hàng", du_lieu_cong_ty: "Dữ liệu công ty", tu_dong: "Tự động", chien_dich: "Chuyển từ chiến dịch khác" };
const tien = (n) => (+n || 0).toLocaleString("vi-VN") + " đ";
const nhanKq = (kq) => h("span", { class: "nhan-gd", style: `background:${(KQ_CH[kq] || ["", "#64748b"])[1]}` }, (KQ_CH[kq] || [kq])[0]);
const tenBuoc = (cd, id) => ((cd.buoc || []).find((b) => b.id === id) || {}).ten || "?";
const locCh = (cd) => {
  if (!S.locCh || S.locCh.cd !== cd.id) S.locCh = { cd: cd.id, che_do: cd.quan_ly ? "tat_ca" : "toi", kieu: "kanban", q: "", trang: 1 };
  return S.locCh;
};
const BO_LOC_CH = ["phu_trach_id", "tao_boi_id", "tu", "den", "khach_nhom_id", "khach_giai_doan_id", "khach_nguon_id", "trung", "nguon", "sdt", "email", "trung_sdt", "trung_email"];
const O_TICK_CH = ["trung", "trung_sdt", "trung_email"];  // 08/12/2026 Lượt 3G
const thamCh = (L, them) => { const t = new URLSearchParams(); for (const k of ["che_do", "q", ...BO_LOC_CH]) if (L[k]) t.set(k, L[k]); for (const [k, v] of Object.entries(them || {})) if (v !== "" && v !== null && v !== undefined) t.set(k, v); return t; };

async function hopLocCh(L) {
  const o = {
    phu_trach_id: chon([{ id: 0, ten: "— Chưa có người phụ trách —" }].concat(S.ch.nguoi_dung), L.phu_trach_id, "Mọi người phụ trách"),
    tao_boi_id: chon(S.ch.nguoi_dung, L.tao_boi_id, "Mọi người tạo"),
    tu: h("input", { type: "date", value: L.tu || "" }), den: h("input", { type: "date", value: L.den || "" }),
    nguon: h("select", {}, h("option", { value: "" }, "Mọi nguồn cơ hội"), Object.entries(NGUON_CH).map(([v, t]) => h("option", { value: v, selected: L.nguon === v }, t))),
    khach_nhom_id: chon(dangDung(S.ch.nhom), L.khach_nhom_id, "Mọi nhóm khách"),
    khach_giai_doan_id: chon(dangDung(S.ch.giai_doan), L.khach_giai_doan_id, "Mọi mối quan hệ"),
    khach_nguon_id: chon(dangDung(S.ch.nguon), L.khach_nguon_id, "Mọi nguồn khách"),
    trung: h("input", { type: "checkbox", checked: !!L.trung }),
    sdt: h("input", { type: "search", value: L.sdt || "", placeholder: "Một phần số cũng được" }),
    email: h("input", { type: "search", value: L.email || "" }),
    trung_sdt: h("input", { type: "checkbox", checked: !!L.trung_sdt }), trung_email: h("input", { type: "checkbox", checked: !!L.trung_email }),
  };
  const than = h("div", { class: "luoi-form" },
    nhanO("Người phụ trách", o.phu_trach_id), nhanO("Người tạo", o.tao_boi_id), nhanO("Ngày tạo từ", o.tu), nhanO("đến", o.den), nhanO("Nguồn cơ hội", o.nguon),
    nhanO("Nhóm khách hàng", o.khach_nhom_id), nhanO("Mối quan hệ", o.khach_giai_doan_id), nhanO("Nguồn khách hàng", o.khach_nguon_id),
    nhanO("Số điện thoại", o.sdt), nhanO("Email", o.email),
    h("label", { class: "o-check rong" }, o.trung, "Chỉ cơ hội trùng khách (khách có từ 2 cơ hội — trong chiến dịch đang xem / đang lọc)"),
    h("label", { class: "o-check rong" }, o.trung_sdt, "Cơ hội trùng số điện thoại"),
    h("label", { class: "o-check rong" }, o.trung_email, "Cơ hội trùng email"));
  return hop("Bộ lọc cơ hội", than, [
    { ten: "Khôi phục mặc định", lop: "thuong", lam: () => { for (const k of BO_LOC_CH) L[k] = ""; L.trang = 1; return true; } },
    { ten: "Áp dụng", lam: () => { for (const k of BO_LOC_CH) L[k] = O_TICK_CH.includes(k) ? (o[k].checked ? "true" : "") : o[k].value.trim(); L.trang = 1; return true; } }]);
}

async function trangCtChienDich(id, tab) {
  const cd = await thu(() => api("GET", "/api/chien-dich/" + id));
  if (!co("co_hoi")) return trangTtChienDich(cd, true);
  if (tab === "thong-tin") return trangTtChienDich(cd);
  if (tab === "khach") return trangKhachChienDich(cd);
  const L = locCh(cd);
  const dsCd = await api("GET", "/api/chien-dich?gon=true").catch(() => []);
  const chuyen = chon(dsCd.some((x) => x.id === cd.id) ? dsCd : [{ id: cd.id, ma: cd.ma, ten: cd.ten }].concat(dsCd), cd.id, undefined, (x) => `${x.ma} · ${x.ten}`);
  chuyen.className = "chon-cd"; chuyen.title = "Chuyển nhanh sang chiến dịch khác";
  chuyen.onchange = () => dieuHuong("#/chien-dich/" + chuyen.value);
  const tim = h("input", { type: "search", placeholder: "Tìm cơ hội, tên / SĐT khách…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const soLoc = BO_LOC_CH.filter((k) => L[k]).length;
  let du, kb;
  const cotLoc = !L.cot ? {} : typeof L.cot === "number" ? { buoc_id: L.cot, ket_qua: "mo" } : { ket_qua: L.cot };
  if (L.kieu === "ds") du = await thu(() => api("GET", "/api/co-hoi?" + thamCh(L, { chien_dich_id: cd.id, trang: L.trang, so_dong: 50, sap_xep: "cap_nhat", ...cotLoc })));
  kb = await thu(() => api("GET", `/api/chien-dich/${cd.id}/kanban?` + thamCh(L)));
  const nutCheDo = (m, t) => h("button", { class: L.che_do === m ? "dang" : "", onclick: () => { L.che_do = m; L.trang = 1; chay(); } }, t, h("b", {}, kb.dem[m]));
  const themDuoc = co("co_hoi", "them") && !cd.da_xoa && (cd.quan_ly || cd.la_tham_gia);
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { class: "dau-cd" }, h("a", { href: "#/chien-dich", class: "nho" }, "‹ Chiến dịch"), chuyen,
      cd.da_xoa ? h("span", { class: "nhan-gd", style: "background:#64748b" }, "Đã xoá") : null,
      h("span", { class: "nho" }, `Quản lý: ${tenNguoi(cd.quan_ly_id)} · ${cd.tham_gia.length} người tham gia`)),
    h("nav", { class: "tab-ct tab-cd" }, h("a", { href: `#/chien-dich/${cd.id}`, class: "dang" }, "Cơ hội"), h("a", { href: `#/chien-dich/${cd.id}/khach` }, "Khách hàng"),
      h("a", { href: `#/chien-dich/${cd.id}/thong-tin` }, "Thông tin"), cd.sua_duoc && !cd.da_xoa ? h("a", { href: `#/chien-dich/${cd.id}/sua` }, "⚙ Cài đặt") : null),
    h("div", { class: "thanh-loc" }, themDuoc ? h("button", { class: "nut chinh", onclick: async () => { const r = await hopThemCoHoi(cd); if (r) chay(); } }, "+ Thêm cơ hội") : null,
      tim, h("button", { class: "nut" + (soLoc ? " co-loc" : ""), onclick: async () => { if (await hopLocCh(L)) chay(); } }, "Bộ lọc" + (soLoc ? ` (${soLoc})` : "")),
      cd.quan_ly && co("co_hoi", "sua") && !cd.da_xoa ? h("button", { class: "nut", title: "Chia đều cơ hội \"Chưa có\" cho người được chọn", onclick: async () => { if (await hopTron(cd, kb)) chay(); } }, "⇄ Trộn") : null,
      h("div", { class: "chip-gd nhom-nut" }, nutCheDo("toi", "Tôi"), nutCheDo("tat_ca", "Tất cả"), nutCheDo("chua_co", "Chưa có")),
      h("div", { class: "chip-gd nhom-nut" }, h("button", { class: L.kieu === "kanban" ? "dang" : "", onclick: () => { L.kieu = "kanban"; L.cot = null; chay(); } }, "Kanban"),
        h("button", { class: L.kieu === "ds" ? "dang" : "", onclick: () => { L.kieu = "ds"; chay(); } }, "Danh sách")),
      L.kieu === "ds" && L.cot ? h("span", { class: "chip" }, "Chỉ cột: " + (typeof L.cot === "number" ? tenBuoc(cd, L.cot) : KQ_CH[L.cot][0]),
        h("button", { type: "button", title: "Bỏ", onclick: () => { L.cot = null; L.trang = 1; chay(); } }, "×")) : null),
    L.kieu === "ds" ? bangCoHoi(du, cd, L) : bangKanban(kb, cd, L)]);
}

function theCoHoi(x, cd) {
  const t = h("a", { class: "the-ch", href: "#/co-hoi/" + x.id, draggable: "true", "data-id": x.id },
    h("div", { class: "ten-ch" }, x.ten),
    x.khach && x.khach.ten !== x.ten.split(" - ")[0] ? h("div", { class: "nho" }, x.khach.ten) : null,
    h("div", { class: "dong-ch" }, h("span", { class: "nho" }, x.phu_trach_id ? tenNguoi(x.phu_trach_id) : "Chưa có"),
      x.ket_qua === "thanh_cong" ? h("b", { class: "tien-ch" }, tien(x.so_tien)) : x.doanh_thu ? h("span", { class: "tien-ch nho" }, tien(x.doanh_thu)) : null,
      x.ket_qua === "that_bai" ? h("span", { class: "nho chu-do" }, tenLyDo(x.ly_do_id)) : h("span", { class: "xs-ch" }, `${x.xac_suat ?? "–"}%`)),
    !x.phu_trach_id && x.ket_qua === "mo" && cd.la_tham_gia && co("co_hoi", "sua") && !cd.da_xoa
      ? h("button", { class: "nut chinh nho-nut nut-nhan", onclick: (e) => { e.preventDefault(); e.stopPropagation(); nhanCoHoi(x); } }, "Nhận") : null);
  t.ondragstart = (e) => { e.dataTransfer.setData("text/plain", String(x.id)); e.dataTransfer.effectAllowed = "move"; S.keoCh = x; t.classList.add("dang-keo"); };
  t.ondragend = () => { t.classList.remove("dang-keo"); };
  return t;
}

function bangKanban(kb, cd, L) {
  const ve = (c) => {
    const cot = h("section", { class: "cot-kb" + (c.khoa === "thanh_cong" ? " cot-tc" : c.khoa === "that_bai" ? " cot-tb" : ""), "data-khoa": c.khoa },
      h("header", {}, h("b", {}, c.ten), c.khoa === "that_bai" ? null : h("span", { class: "nho" }, ` - ${tien(c.tien)}`), h("span", { class: "dem-kb" }, c.so)),
      h("div", { class: "ds-the" }, c.the.map((x) => theCoHoi(x, cd)), c.the.length ? null : h("div", { class: "nho trong-kb" }, "Kéo thẻ vào đây")),
      c.so > c.the.length ? h("button", { class: "nut nho-nut xem-them", onclick: () => { L.kieu = "ds"; L.cot = c.khoa; L.trang = 1; chay(); } }, `Xem tất cả ${c.so} ›`) : null);
    cot.ondragover = (e) => { if (S.keoCh) { e.preventDefault(); cot.classList.add("tha-vao"); } };
    cot.ondragleave = () => cot.classList.remove("tha-vao");
    cot.ondrop = async (e) => { e.preventDefault(); cot.classList.remove("tha-vao"); const x = S.keoCh; S.keoCh = null; if (x && await thaCoHoi(x, c.khoa, cd, kb)) chay(); };
    return cot;
  };
  return [h("div", { class: "kanban" }, kb.cot.map(ve)),
    h("p", { class: "nho" }, "Kéo thẻ sang cột khác để đổi bước (máy tính). Trên điện thoại: bấm vào thẻ để mở cơ hội rồi đổi bước / chọn kết quả.",
      kb.cot.some((c) => c.so > c.the.length) ? ` Mỗi cột hiện ${kb.moi_cot} thẻ mới cập nhật nhất.` : "")];
}

async function thaCoHoi(x, khoa, cd, kb) {
  if (khoa === "thanh_cong") return x.ket_qua === "thanh_cong" ? false : hopThanhCong(x);
  if (khoa === "that_bai") return x.ket_qua === "that_bai" ? false : hopThatBai(x, kb.ly_do);
  if (x.ket_qua !== "mo") {
    if (!(await xacNhan(`Mở lại cơ hội "${x.ten}" về bước "${tenBuoc(cd, khoa)}"?`))) return false;
    await thu(() => api("POST", `/api/co-hoi/${x.id}/ket-qua`, { ket_qua: "mo", buoc_id: khoa })); thongBao("Đã mở lại"); return true;
  }
  if (x.buoc_id === khoa) return false;
  await thu(() => api("PUT", "/api/co-hoi/" + x.id, { buoc_id: khoa }));
  thongBao(`Đã chuyển sang "${tenBuoc(cd, khoa)}"`); return true;
}

// 07/12/2026 Lượt 3C: tự nhận cơ hội "Chưa có" (chiến dịch có thể đặt thời gian chờ giữa 2 lần nhận)
async function nhanCoHoi(x) {
  const r = await thu(() => api("POST", `/api/co-hoi/${x.id}/nhan`)).catch(() => null);
  if (r) { thongBao(`Đã nhận cơ hội "${r.ten}"`); chay(); }
}

async function hopTron(cd, kb) {
  const chua = kb.dem.chua_co;
  if (!chua) { thongBao("Không có cơ hội nào ở mục \"Chưa có\" để trộn.", true); return null; }
  const chonNg = new Set();
  const ds = h("div", { class: "ds-tich" }, kb.tham_gia.map((i) => { const e = h("input", { type: "checkbox" }); e.onchange = () => { if (e.checked) chonNg.add(i); else chonNg.delete(i); };
    return h("label", { class: "o-check" }, e, tenNguoi(i)); }));
  const so = h("input", { type: "number", min: 1, max: chua, placeholder: `Bỏ trống = tất cả ${chua}` });
  const ketQua = h("div", { class: "nho" });
  const gui = (chayThu) => api("POST", `/api/chien-dich/${cd.id}/tron`, { nguoi_ids: [...chonNg], so: so.value, chay_thu: chayThu });
  return hop("Trộn cơ hội \"Chưa có\"", h("div", { class: "luoi-form" },
    h("p", { class: "rong", style: "margin:0" }, `Đang có ${chua} cơ hội chưa có người phụ trách. Chia đều cho những người được chọn — ai đang giữ ít cơ hội mở nhất nhận trước.`),
    h("div", { class: "o-form rong" }, h("span", { class: "bat-buoc" }, "Người nhận"), ds),
    nhanO("Số cơ hội trộn (cũ nhất trước)", so), h("div", { class: "rong" }, ketQua)),
  [{ ten: "Xem trước", lop: "thuong", lam: async () => {
    if (!chonNg.size) { thongBao("Chọn ít nhất 1 người nhận", true); return false; }
    const r = await thu(gui.bind(null, true));
    ketQua.replaceChildren(`Sẽ chia ${r.so} cơ hội: `, r.chia.map((x) => `${x.ten} ${x.so}`).join(" · ")); return false;
  } }, { ten: "Trộn", lam: async () => {
    if (!chonNg.size) { thongBao("Chọn ít nhất 1 người nhận", true); return false; }
    const r = await thu(gui.bind(null, false));
    thongBao(`Đã chia ${r.so} cơ hội: ` + r.chia.map((x) => `${x.ten} ${x.so}`).join(", ")); return true;
  } }]);
}

function hopThanhCong(x) {
  const o = h("input", { inputmode: "numeric", value: x.doanh_thu ? x.doanh_thu.toLocaleString("vi-VN") : "", placeholder: "Vd: 15.000.000" });
  return hop("Cơ hội thành công", h("div", { class: "luoi-form" },
    h("p", { class: "rong", style: "margin:0" }, h("b", {}, x.ten), h("br"), h("span", { class: "nho" }, `Bạn tốn: ${x.so_ngay} ngày · Người phụ trách: ${x.phu_trach_id ? tenNguoi(x.phu_trach_id) : "Chưa có"}`)),
    nhanO("Số tiền kiếm được (đồng)", o, false, "Bỏ trống = lấy doanh thu dự kiến."),
    co("don_hang", "them") ? h("p", { class: "nho rong", style: "margin:0" }, "\"Thành công & tạo đơn hàng\": mở form đơn hàng điền sẵn khách + chiến dịch + cơ hội; lưu đơn thì cơ hội thành Thành công với số tiền = tổng đơn.") : null),
  [co("don_hang", "them") ? { ten: "Thành công & tạo đơn hàng", lop: "thuong", lam: () => { dieuHuong("#/don-hang/tu-co-hoi/" + x.id); return null; } } : null,
    { ten: "Thành công", lam: async () => { await thu(() => api("POST", `/api/co-hoi/${x.id}/ket-qua`, { ket_qua: "thanh_cong", so_tien: o.value.trim() || null })); thongBao("Đã ghi thành công"); return true; } }].filter(Boolean));
}

function hopThatBai(x, lyDo) {
  const ld = chon(lyDo, "", "— Chọn lý do —"), gc = h("textarea", { rows: 3, placeholder: "Ghi thêm (không bắt buộc)" });
  return hop("Cơ hội thất bại", h("div", { class: "luoi-form" }, h("p", { class: "rong", style: "margin:0" }, h("b", {}, x.ten)),
    nhanO("Lý do thất bại", ld, true), h("label", { class: "o-form rong" }, h("span", {}, "Ghi chú"), gc)),
  [{ ten: "Ghi thất bại", lop: "do", lam: async () => {
    if (!ld.value) { thongBao("Chọn lý do thất bại", true); return false; }
    await thu(() => api("POST", `/api/co-hoi/${x.id}/ket-qua`, { ket_qua: "that_bai", ly_do_id: +ld.value, ly_do_ghi: gc.value })); thongBao("Đã ghi thất bại"); return true;
  } }]);
}

function bangCoHoi(du, cd, L) {
  const tongTrang = Math.max(1, Math.ceil(du.tong / du.so_dong));
  return [S.chonCh.size ? thanhHangLoatCh(cd) : null,
    du.co_hoi.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, h("th", {}, oChonTatCaCh(du.co_hoi)), ["Tên cơ hội", "Khách hàng", cd ? "Bước / kết quả" : "Chiến dịch", "Người phụ trách", "Xác suất", "Doanh thu dự kiến", "Ngày tạo"].map((t) => h("th", {}, t)))),
    h("tbody", {}, du.co_hoi.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/co-hoi/" + x.id) }, h("td", {}, oChonCh(x)),
      h("td", { class: "o-ten-cd" }, h("a", { href: "#/co-hoi/" + x.id, onclick: (e) => e.stopPropagation() }, x.ten)),
      h("td", {}, x.khach ? x.khach.ten : "—"),
      h("td", {}, cd ? (x.ket_qua === "mo" ? tenBuoc(cd, x.buoc_id) : nhanKq(x.ket_qua)) : (x.chien_dich ? `${x.chien_dich.ma} · ${x.chien_dich.ten}` : "")),
      h("td", {}, x.phu_trach_id ? tenNguoi(x.phu_trach_id) : h("span", { class: "nho" }, "Chưa có")),
      h("td", { class: "so" }, x.xac_suat === null ? "–" : x.xac_suat + "%"), h("td", { class: "so" }, tien(x.ket_qua === "thanh_cong" ? x.so_tien : x.doanh_thu)),
      h("td", {}, ngay(x.tao_luc)))))))
    : h("div", { class: "trong" }, "Không có cơ hội khớp."),
  du.tong > du.so_dong ? h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
    h("span", {}, `Trang ${L.trang} / ${tongTrang} · ${du.tong} cơ hội`), h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›"))
    : h("p", { class: "nho" }, `${du.tong} cơ hội`)];
}

// Hộp thêm cơ hội. cd = chiến dịch đang mở (có tham_gia, buoc, quan_ly) hoặc null; khachSan = {id, ten} điền sẵn.
async function hopThemCoHoi(cd, khachSan) {
  const dsCd = await thu(() => api("GET", "/api/chien-dich?gon=true"));
  if (cd && !dsCd.some((x) => x.id === cd.id)) dsCd.unshift({ id: cd.id, ma: cd.ma, ten: cd.ten });
  if (!dsCd.length) { thongBao("Bạn chưa tham gia chiến dịch nào.", true); return null; }
  let cdDang = cd || await thu(() => api("GET", "/api/chien-dich/" + dsCd[0].id));
  let khach = khachSan || null, lienHe = [];
  const o = { lien_he_id: h("select"), email: h("input", { type: "email", maxlength: 200 }), sdt: h("input", { inputmode: "tel", maxlength: 20 }),
    ten: h("input", { maxlength: 255, placeholder: "Bỏ trống = Tên khách - SĐT" }), noi_dung: h("textarea", { rows: 3 }),
    chien_dich_id: chon(dsCd, cdDang.id, undefined, (x) => `${x.ma} · ${x.ten}`), buoc_id: h("select"), phu_trach_id: h("select"),
    xac_suat: h("input", { type: "number", min: 0, max: 100 }), doanh_thu: h("input", { inputmode: "numeric", placeholder: "Vd: 15.000.000" }),
    nguon: h("select", {}, Object.entries(NGUON_CH).filter(([v]) => v !== "tu_dong" && v !== "chien_dich").map(([v, t]) => h("option", { value: v }, t))),
    chi_tiet_nguon: h("input", { maxlength: 255 }) };
  const veCd = () => {
    o.buoc_id.replaceChildren(...cdDang.buoc.map((b) => h("option", { value: b.id }, b.ten)));
    o.xac_suat.value = cdDang.buoc[0].xac_suat ?? "";
    const ng = cdDang.quan_ly ? cdDang.tham_gia : [S.toi.id];
    o.phu_trach_id.replaceChildren(h("option", { value: "" }, cdDang.cach_chia && cdDang.cach_chia !== "tay" ? "— Để chiến dịch tự chia —" : "— Chưa có (vào mục Chưa có) —"),
      ...ng.map((i) => h("option", { value: i, selected: !cdDang.quan_ly && i === S.toi.id }, tenNguoi(i))));
  };
  o.buoc_id.onchange = () => { const b = cdDang.buoc.find((x) => x.id === +o.buoc_id.value); if (b) o.xac_suat.value = b.xac_suat ?? ""; };
  o.chien_dich_id.onchange = async () => { cdDang = await thu(() => api("GET", "/api/chien-dich/" + o.chien_dich_id.value)); veCd(); };
  veCd();
  const vungKhach = h("div");
  const veLh = () => o.lien_he_id.replaceChildren(h("option", { value: "" }, lienHe.length ? "— Không chọn —" : "(khách chưa có người liên hệ)"), ...lienHe.map((x) => h("option", { value: x.id }, `${x.danh_xung ? x.danh_xung + " " : ""}${x.ten}${x.sdt ? " · " + x.sdt : ""}`)));
  const chonKhach = async (k) => {
    khach = k;
    const d = await thu(() => api("GET", "/api/khach/" + k.id));
    lienHe = d.lien_he || []; veLh();
    o.sdt.value = d.sdt || ""; o.email.value = d.email || "";
    veKhach();
  };
  const veKhach = () => {
    if (khach) { vungKhach.replaceChildren(h("span", { class: "chip" }, khach.ten, h("button", { type: "button", title: "Bỏ", onclick: () => { khach = null; lienHe = []; veLh(); veKhach(); } }, "×"))); return; }
    const tim = h("input", { type: "search", placeholder: "Gõ tên / SĐT / mã khách…" }), kq = h("div", { class: "kq-tim" });
    let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(async () => {
      const q = tim.value.trim(); kq.replaceChildren(); if (q.length < 2) return;
      const d = await api("GET", "/api/khach?so_dong=6&q=" + encodeURIComponent(q)).catch(() => null);
      const ds = ((d && d.khach) || []).filter((x) => x.trang_thai !== "cho");
      kq.replaceChildren(...(ds.length ? ds.map((x) => h("a", { href: "#", onclick: (e) => { e.preventDefault(); chonKhach({ id: x.id, ten: `${x.ma_kh} — ${x.ten}` }); } }, `${x.ma_kh} — ${x.ten} ${x.sdt || ""}`)) : [h("span", { class: "nho" }, "Không thấy khách (khách Hộp chờ chưa thêm được).")]));
    }, 350); };
    vungKhach.replaceChildren(tim, kq);
  };
  veLh();
  if (khach) await chonKhach(khach); else veKhach();
  const than = h("div", { class: "luoi-form" },
    h("div", { class: "o-form rong" }, h("span", { class: "bat-buoc" }, "Khách hàng"), vungKhach),
    nhanO("Người liên hệ", o.lien_he_id), nhanO("Số điện thoại", o.sdt), nhanO("Email", o.email), nhanO("Tên cơ hội", o.ten),
    h("label", { class: "o-form rong" }, h("span", {}, "Nội dung"), o.noi_dung),
    nhanO("Chiến dịch", o.chien_dich_id, true), nhanO("Trạng thái cơ hội (bước)", o.buoc_id), nhanO("Người phụ trách cơ hội", o.phu_trach_id),
    nhanO("Xác suất (%)", o.xac_suat), nhanO("Doanh thu dự kiến (đồng)", o.doanh_thu), nhanO("Nguồn", o.nguon), nhanO("Chi tiết nguồn", o.chi_tiet_nguon));
  return hop("Thêm mới cơ hội", than, [{ ten: "Thêm mới", lam: async () => {
    if (!khach) { thongBao("Chọn khách hàng", true); return false; }
    const d = { khach_id: khach.id, chien_dich_id: +o.chien_dich_id.value, buoc_id: +o.buoc_id.value, phu_trach_id: o.phu_trach_id.value ? +o.phu_trach_id.value : null,
      lien_he_id: o.lien_he_id.value ? +o.lien_he_id.value : null, sdt: o.sdt.value, email: o.email.value, ten: o.ten.value, noi_dung: o.noi_dung.value,
      xac_suat: o.xac_suat.value, doanh_thu: o.doanh_thu.value, nguon: o.nguon.value, chi_tiet_nguon: o.chi_tiet_nguon.value };
    const r = await thu(() => api("POST", "/api/co-hoi", d));
    thongBao(r.phu_trach_id ? `Đã thêm cơ hội — giao cho ${tenNguoi(r.phu_trach_id)}` : "Đã thêm cơ hội (mục Chưa có)"); return r;
  } }]);
}

// ---------- 07/12/2026 Lượt 3D: Marketing → Cơ hội (mọi chiến dịch), tab Cơ hội ở trang khách, thêm cơ hội hàng loạt
async function trangDsCoHoi() {
  const L = S.locDsCh || (S.locDsCh = { q: "", che_do: "tat_ca", ket_qua: "", phu_trach_id: "", chien_dich_id: "", tao_boi_id: "", nguon: "", tu: "", den: "", sap_xep: "moi", trang: 1 });
  const dsCd = co("chien_dich") ? await api("GET", "/api/chien-dich?gon=true").catch(() => []) : [];
  const t = new URLSearchParams();
  for (const [k, v] of Object.entries(L)) if (v !== "" && v !== null) t.set(k, v);
  t.set("so_dong", 50);
  const du = await thu(() => api("GET", "/api/co-hoi?" + t));
  const doi = (k) => (e) => { L[k] = e.target.value; L.trang = 1; chay(); };
  const sel = (k, e) => { e.value = L[k] ?? ""; e.onchange = doi(k); return e; };
  const tim = h("input", { type: "search", placeholder: "Tìm tên cơ hội, tên / SĐT khách…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const tu = h("input", { type: "date", value: L.tu, title: "Ngày đăng ký từ" }), den = h("input", { type: "date", value: L.den, title: "đến" });
  tu.onchange = doi("tu"); den.onchange = doi("den");
  const tongTrang = Math.max(1, Math.ceil(du.tong / du.so_dong));
  khung("marketing", "Marketing", tabMkt("ch"), [
    h("div", { class: "thanh-loc" },
      co("co_hoi", "them") ? h("button", { class: "nut chinh", onclick: async () => { if (await hopThemCoHoi(null)) chay(); } }, "+ Thêm cơ hội") : null,
      tim,
      sel("ket_qua", h("select", { "aria-label": "Trạng thái" }, h("option", { value: "" }, "Mọi trạng thái"), Object.entries(KQ_CH).map(([v, [ten]]) => h("option", { value: v }, ten)))),
      sel("chien_dich_id", chon(dsCd, "", "Mọi chiến dịch", (x) => `${x.ma} · ${x.ten}`)),
      sel("phu_trach_id", chon([{ id: 0, ten: "— Chưa có người phụ trách —" }].concat(S.ch.nguoi_dung), "", "Mọi người phụ trách")),
      sel("tao_boi_id", chon(S.ch.nguoi_dung, "", "Mọi người tạo")),
      sel("nguon", h("select", { "aria-label": "Nguồn" }, h("option", { value: "" }, "Mọi nguồn"), Object.entries(NGUON_CH).map(([v, ten]) => h("option", { value: v }, ten)))),
      h("span", { class: "hang-ngay" }, tu, "–", den),
      (() => { const n = ["khach_nhom_id", "khach_giai_doan_id", "khach_nguon_id", "sdt", "email", ...O_TICK_CH].filter((k) => L[k]).length;
        return h("button", { class: "nut" + (n ? " co-loc" : ""), onclick: async () => { if (await hopLocCh(L)) chay(); } }, "Bộ lọc" + (n ? ` (${n})` : "")); })(),
      sel("sap_xep", h("select", { "aria-label": "Sắp xếp" }, [["moi", "Mới đăng ký trước"], ["cu", "Cũ trước"], ["cap_nhat", "Mới cập nhật"], ["doanh_thu", "Doanh thu cao trước"]].map(([v, ten]) => h("option", { value: v }, ten)))),
      h("div", { class: "chip-gd nhom-nut" }, [["toi", "Của tôi"], ["tat_ca", "Tất cả"], ["chua_co", "Chưa có"]].map(([m, ten]) =>
        h("button", { class: L.che_do === m ? "dang" : "", onclick: () => { L.che_do = m; L.trang = 1; chay(); } }, ten)))),
    S.chonCh.size ? thanhHangLoatCh(null) : null,
    du.co_hoi.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-ch" },
      h("thead", {}, h("tr", {}, h("th", {}, oChonTatCaCh(du.co_hoi)), ["Tên cơ hội", "Thời gian đăng ký", "Người phụ trách", "Trạng thái", "Nguồn", "Chiến dịch", "Doanh thu dự kiến"].map((x) => h("th", {}, x)))),
      h("tbody", {}, du.co_hoi.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/co-hoi/" + x.id) }, h("td", {}, oChonCh(x)),
        h("td", { class: "o-ten-cd" }, h("a", { href: "#/co-hoi/" + x.id, onclick: (e) => e.stopPropagation() }, x.ten), x.khach ? h("div", { class: "nho" }, `${x.khach.ma_kh} — ${x.khach.ten}`) : null),
        h("td", {}, ngayGio(x.tao_luc)),
        h("td", {}, x.phu_trach_id ? tenNguoi(x.phu_trach_id) : h("span", { class: "nho" }, "Chưa có")),
        h("td", {}, nhanKq(x.ket_qua)),
        h("td", {}, NGUON_CH[x.nguon] || x.nguon || ""),
        h("td", {}, h("a", { href: "#/chien-dich/" + x.chien_dich.id, onclick: (e) => e.stopPropagation() }, `${x.chien_dich.ma} · ${x.chien_dich.ten}`)),
        h("td", { class: "so" }, tien(x.ket_qua === "thanh_cong" ? x.so_tien : x.doanh_thu)))))))
      : h("div", { class: "the trong" }, "Không có cơ hội khớp bộ lọc."),
    h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
      h("span", {}, `Trang ${L.trang} / ${tongTrang} · ${du.tong.toLocaleString("vi-VN")} cơ hội`),
      h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›"))]);
}

async function tabCoHoiKhach(k) {
  const d = await thu(() => api("GET", `/api/co-hoi?khach_id=${k.id}&so_dong=100`));
  return h("div", { style: "padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("span", { class: "nho", style: "flex:1" }, "Cơ hội của khách này trong các chiến dịch (bạn được xem)."),
      co("co_hoi", "them") ? h("button", { class: "nut chinh", onclick: async () => { if (await hopThemCoHoi(null, { id: k.id, ten: `${k.ma_kh} — ${k.ten}` })) chay(); } }, "+ Thêm cơ hội") : null),
    d.co_hoi.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Tên cơ hội", "Chiến dịch", "Trạng thái", "Người phụ trách", "Doanh thu", "Ngày tạo"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.co_hoi.map((x) => h("tr", { style: "cursor:pointer", onclick: () => dieuHuong("#/co-hoi/" + x.id) },
        h("td", {}, h("a", { href: "#/co-hoi/" + x.id, onclick: (e) => e.stopPropagation() }, x.ten)), h("td", {}, `${x.chien_dich.ma} · ${x.chien_dich.ten}`),
        h("td", {}, nhanKq(x.ket_qua)), h("td", {}, x.phu_trach_id ? tenNguoi(x.phu_trach_id) : "Chưa có"),
        h("td", { class: "so" }, tien(x.ket_qua === "thanh_cong" ? x.so_tien : x.doanh_thu)), h("td", {}, ngay(x.tao_luc)))))))
      : h("div", { class: "trong" }, "Khách chưa có cơ hội nào (bạn được xem)."));
}

async function hopCoHoiHangLoat(ids) {
  const dsCd = await thu(() => api("GET", "/api/chien-dich?gon=true"));
  if (!dsCd.length) { thongBao("Bạn chưa tham gia chiến dịch nào.", true); return; }
  let cd = await thu(() => api("GET", "/api/chien-dich/" + dsCd[0].id));
  const oCd = chon(dsCd, cd.id, undefined, (x) => `${x.ma} · ${x.ten}`), oBuoc = h("select"), oNg = h("select");
  const oNguon = h("select", {}, h("option", { value: "du_lieu_khach" }, NGUON_CH.du_lieu_khach), h("option", { value: "du_lieu_cong_ty" }, NGUON_CH.du_lieu_cong_ty));
  const ve = () => {
    oBuoc.replaceChildren(...cd.buoc.map((b) => h("option", { value: b.id }, `${b.ten}${b.xac_suat !== null ? ` (${b.xac_suat}%)` : ""}`)));
    const ng = cd.quan_ly ? cd.tham_gia : [S.toi.id];
    oNg.replaceChildren(h("option", { value: "" }, cd.cach_chia && cd.cach_chia !== "tay" ? `— Để chiến dịch tự chia (${CACH_CHIA[cd.cach_chia]}) —` : "— Chưa có (vào mục Chưa có) —"),
      ...ng.map((i) => h("option", { value: i }, tenNguoi(i))));
  };
  oCd.onchange = async () => { cd = await thu(() => api("GET", "/api/chien-dich/" + oCd.value)); ve(); };
  ve();
  let r = null;
  const ok = await hop(`Thêm ${ids.length} khách vào chiến dịch`, h("div", { class: "luoi-form" },
    nhanO("Chiến dịch", oCd, true), nhanO("Bước", oBuoc), nhanO("Người phụ trách cơ hội", oNg), nhanO("Nguồn", oNguon),
    h("p", { class: "nho rong", style: "margin:0" }, "Mỗi khách 1 cơ hội, tên = Tên khách - SĐT. Khách đã có cơ hội đang mở (chiến dịch không cho trùng) hoặc ở Hộp chờ thì bỏ qua và báo lại.")),
  [{ ten: "Thêm cơ hội", lam: async () => {
    r = await thu(() => api("POST", "/api/co-hoi/hang-loat", { khach_ids: ids, chien_dich_id: +oCd.value, buoc_id: +oBuoc.value, phu_trach_id: oNg.value ? +oNg.value : null, nguon: oNguon.value }));
  } }]);
  if (!ok || !r) return;
  S.chon.clear();
  const giao = r.giao.map((x) => `${x.nguoi_dung_id ? tenNguoi(x.nguoi_dung_id) : "Chưa có"} ${x.so}`).join(" · ");
  await hop("Kết quả thêm cơ hội", [h("p", { style: "margin:0" }, `Đã thêm ${r.tao} cơ hội vào ${cd.ma} · ${cd.ten}.` + (giao ? ` Giao: ${giao}.` : "")),
    r.loi.length ? h("div", { class: "nho canh-bao-do" }, `${r.loi.length} khách bỏ qua: `, r.loi.slice(0, 5).map((x) => `${TEN_KHACH_ID(x.id)} ${x.loi}`).join("; "), r.loi.length > 5 ? " …" : "") : null],
  [{ ten: "Mở chiến dịch", lam: () => { dieuHuong("#/chien-dich/" + cd.id); } }], "Đóng");
  chay();
}

// ---------- 07/12/2026 Lượt 3E: chọn nhiều cơ hội -> chuyển người phụ trách / đổi bước / sao chép / thêm công việc / xoá
S.chonCh = new Set();
window.addEventListener("hashchange", () => { if (!/^#\/(co-hoi|chien-dich\/\d+)\/?$/.test(location.hash)) S.chonCh.clear(); });
const oChonCh = (x) => h("input", { type: "checkbox", checked: S.chonCh.has(x.id), "aria-label": "Chọn cơ hội", onclick: (e) => e.stopPropagation(),
  onchange: (e) => { if (e.target.checked) S.chonCh.add(x.id); else S.chonCh.delete(x.id); chay(); } });
const oChonTatCaCh = (ds) => h("input", { type: "checkbox", "aria-label": "Chọn cả trang", checked: ds.length > 0 && ds.every((x) => S.chonCh.has(x.id)),
  onchange: (e) => { ds.forEach((x) => (e.target.checked ? S.chonCh.add(x.id) : S.chonCh.delete(x.id))); chay(); } });

function thanhHangLoatCh(cd) {
  const n = S.chonCh.size;
  const lam = async (viec, gt, cau) => {
    if (!(await xacNhan(`${cau} ${n} cơ hội đã chọn?`))) return;
    const r = await thu(() => api("POST", "/api/co-hoi/hang-loat-viec", { ids: [...S.chonCh], hanh_dong: viec, gia_tri: gt }));
    S.chonCh.clear();
    await hop("Kết quả", [h("p", { style: "margin:0" }, `Đã làm xong ${r.thanh_cong} cơ hội.`),
      r.loi.length ? h("div", { class: "nho canh-bao-do" }, `${r.loi.length} cơ hội không làm được: `, r.loi.slice(0, 5).map((x) => `#${x.id} ${x.loi}`).join("; "), r.loi.length > 5 ? " …" : "") : null], [], "Đóng");
    chay();
  };
  const hopChon = async (tieuDe, than, lay) => { let v = null; const ok = await hop(tieuDe, than, [{ ten: "Tiếp tục", lam: () => { v = lay(); return v ? true : false; } }]); return ok && v; };
  const nutPhuTrach = async () => {
    const ng = cd ? (cd.quan_ly ? cd.tham_gia : [S.toi.id]) : dangDung(S.ch.nguoi_dung).map((x) => x.id);
    const o = h("select", {}, h("option", { value: "" }, "— Chọn người —"), h("option", { value: "0" }, "— Bỏ người phụ trách (về Chưa có) —"), ng.map((i) => h("option", { value: i }, tenNguoi(i))));
    const v = await hopChon("Chuyển người phụ trách", [o, h("p", { class: "nho", style: "margin:0" }, "Người nhận phải là người tham gia chiến dịch của từng cơ hội; cơ hội nào không hợp lệ sẽ được báo lại.")],
      () => (o.value === "" ? (thongBao("Chọn người", true), null) : o.value));
    if (v) lam("phu_trach", { phu_trach_id: v === "0" ? null : +v }, v === "0" ? "Bỏ người phụ trách" : `Chuyển cho ${tenNguoi(+v)}`);
  };
  const nutBuoc = async () => {
    const o = chon(cd.buoc, "", "— Chọn bước —");
    const v = await hopChon("Đổi bước", [o, h("p", { class: "nho", style: "margin:0" }, "Cơ hội đã kết thúc (Thành công / Thất bại) giữ nguyên.")], () => (o.value ? +o.value : (thongBao("Chọn bước", true), null)));
    if (v) lam("buoc", { chien_dich_id: cd.id, buoc_id: v }, `Chuyển sang bước "${tenBuoc(cd, v)}"`);
  };
  const nutSaoChep = async () => {
    const ds = (await thu(() => api("GET", "/api/chien-dich?gon=true"))).filter((x) => !cd || x.id !== cd.id);
    const o = chon(ds, "", "— Chọn chiến dịch đích —", (x) => `${x.ma} · ${x.ten}`);
    const v = await hopChon("Sao chép sang chiến dịch khác", [o, h("p", { class: "nho", style: "margin:0" }, "Tạo cơ hội mới (cùng khách, doanh thu) ở chiến dịch đích, bước đầu tiên, chiến dịch đích tự chia. Cơ hội gốc giữ nguyên.")],
      () => (o.value ? +o.value : (thongBao("Chọn chiến dịch đích", true), null)));
    if (v) lam("sao_chep", { chien_dich_id: v }, `Sao chép sang ${(timTheoId(ds, v) || {}).ma}`);
  };
  const nutViec = async () => {
    const ten = h("input", { maxlength: 200, placeholder: "Vd: Gọi lại khách" }), han = h("input", { type: "datetime-local" });
    const v = await hopChon("Thêm công việc cho từng cơ hội", h("div", { class: "luoi-form" }, nhanO("Tên công việc", ten, true), nhanO("Hạn hoàn thành", han),
      h("p", { class: "nho rong", style: "margin:0" }, "Mỗi cơ hội 1 việc (tên việc — tên khách), người làm = người phụ trách cơ hội (chưa có thì là bạn), gắn khách.")),
      () => (ten.value.trim() ? { ten: ten.value.trim(), ket_thuc: han.value || null } : (thongBao("Nhập tên công việc", true), null)));
    if (v) lam("cong_viec", v, `Thêm việc "${v.ten}" cho`);
  };
  // 08/12/2026 Lượt 3G: thao tác trên KHÁCH của các cơ hội đã chọn (phần mềm cũ: "Tải khách hàng", "Nhóm khách hàng")
  const khachCuaChon = async () => (await thu(() => api("POST", "/api/co-hoi/khach-ids", { ids: [...S.chonCh] }))).khach_ids;
  const nutTaiKhach = async () => {
    const ids = await khachCuaChon();
    if (!ids.length) return thongBao("Không có khách nào bạn được xem", true);
    const cot = cotDangDung();
    if (!(await hop("Tải khách hàng", h("div", {}, h("p", { style: "margin:0 0 6px" }, "Tải ", h("b", {}, ids.length), ` khách (của ${n} cơ hội đã chọn, mỗi khách 1 dòng) với ${cot.length} cột đang hiện ở danh sách khách.`),
      h("p", { class: "nho", style: "margin:0" }, "Việc tải được ghi nhật ký. Muốn đổi cột: vào Khách hàng → nút \"Cột\".")), [{ ten: "Tải Excel", lam: () => true }]))) return;
    const q = new URLSearchParams({ ids: ids.join(","), cot: cot.map((c) => c.ma).join(",") });
    await thu(() => taiTep("/api/khach/xuat?" + q, "khach_hang.xlsx"));
    thongBao(`Đã tải ${ids.length} khách`);
  };
  const nutNhomKhach = async () => {
    const ids = await khachCuaChon();
    if (!ids.length) return thongBao("Không có khách nào bạn được xem", true);
    const o = chon(dangDung(S.ch.nhom), "", "— Bỏ nhóm (để trống) —");
    let ok = false;
    await hop("Nhóm khách hàng", [o, h("p", { class: "nho", style: "margin:0" }, `Đổi nhóm cho ${ids.length} khách của ${n} cơ hội đã chọn. Mỗi khách 1 nhóm: nhóm cũ được thay. Hoàn tác được trong 24 giờ (Khách hàng → Thao tác gần đây).`)],
      [{ ten: "Tiếp tục", lam: async () => { ok = await xacNhan(o.value ? `Chỉ định nhóm "${tenNhom(+o.value)}" cho ${ids.length} khách?` : `Bỏ nhóm của ${ids.length} khách?`); return ok; } }]);
    if (!ok) return;
    const r = await thu(() => api("POST", "/api/khach/hang-loat", { ids, hanh_dong: "doi_nhom", gia_tri: o.value ? +o.value : null }));
    S.chonCh.clear();
    await ketQuaHangLoat(r);
    chay();
  };
  return h("div", { class: "thanh-hang-loat" }, h("b", {}, `Đã chọn ${n}`),
    co("co_hoi", "sua") ? h("button", { class: "nut", onclick: nutPhuTrach }, "Chuyển người phụ trách") : null,
    cd && co("co_hoi", "sua") ? h("button", { class: "nut", onclick: nutBuoc }, "Đổi bước") : null,
    co("co_hoi", "them") ? h("button", { class: "nut", onclick: nutSaoChep }, "Sao chép sang chiến dịch") : null,
    co("cong_viec", "them") ? h("button", { class: "nut", onclick: nutViec }, "Thêm công việc") : null,
    co("download_khach") ? h("button", { class: "nut", onclick: nutTaiKhach }, "Tải khách hàng") : null,
    h("button", { class: "nut", onclick: nutNhomKhach }, "Nhóm khách hàng"),
    co("co_hoi", "xoa") ? h("button", { class: "nut do", onclick: () => lam("xoa", {}, "Xoá") }, "Xoá") : null,
    h("button", { class: "nut", onclick: () => { S.chonCh.clear(); chay(); } }, "Bỏ chọn"));
}

async function hopSaoChepCd(cd) {
  const ten = h("input", { maxlength: 255, value: `${cd.ten} (bản sao)` }), lay = h("input", { type: "checkbox" });
  let r = null;
  await hop("Sao chép chiến dịch", h("div", { class: "luoi-form" }, nhanO("Tên chiến dịch mới", ten),
    h("label", { class: "o-check rong" }, lay, "Lấy cơ hội: chép kèm cơ hội đang mở (cùng khách, bước, người phụ trách nếu vẫn tham gia)"),
    h("p", { class: "nho rong", style: "margin:0" }, "Chép: mô tả, cài đặt, người tham gia, bảng nhân viên, cách chia, lý do thất bại, các bước. Người quản lý chiến dịch mới = bạn; mã tự sinh.")),
  [{ ten: "Sao chép", lam: async () => { r = await thu(() => api("POST", `/api/chien-dich/${cd.id}/sao-chep`, { ten: ten.value, lay_co_hoi: lay.checked })); } }]);
  if (!r) return;
  thongBao(`Đã tạo ${r.ma}` + (r.so_co_hoi_chep ? ` (chép ${r.so_co_hoi_chep} cơ hội)` : ""));
  dieuHuong("#/chien-dich/" + r.id);
}

// #/co-hoi/<id>
async function trangCoHoi(id) {
  const x = await thu(() => api("GET", "/api/co-hoi/" + id));
  const cd = x.chien_dich;
  const sua = x.sua_duoc && !cd.da_xoa;
  const o = { ten: h("input", { value: x.ten, maxlength: 255 }), buoc_id: h("select", {}, cd.buoc.map((b) => h("option", { value: b.id, selected: b.id === x.buoc_id }, b.ten))),
    phu_trach_id: h("select", {}, h("option", { value: "" }, "— Chưa có —"), (x.quan_ly ? x.tham_gia : [S.toi.id].concat(x.phu_trach_id && x.phu_trach_id !== S.toi.id ? [x.phu_trach_id] : []))
      .map((i) => h("option", { value: i, selected: i === x.phu_trach_id }, tenNguoi(i)))),
    xac_suat: h("input", { type: "number", min: 0, max: 100, value: x.xac_suat ?? "" }), doanh_thu: h("input", { inputmode: "numeric", value: x.doanh_thu ? x.doanh_thu.toLocaleString("vi-VN") : "" }),
    sdt: h("input", { value: x.sdt || "", disabled: x.an }), email: h("input", { value: x.email || "", disabled: x.an }),
    lien_he_id: h("select", {}, h("option", { value: "" }, "— Không chọn —"), (x.lien_he || []).map((l) => h("option", { value: l.id, selected: l.id === x.lien_he_id }, `${l.ten}${l.sdt ? " · " + l.sdt : ""}`))),
    nguon: h("select", {}, Object.entries(NGUON_CH).map(([v, t]) => h("option", { value: v, selected: v === x.nguon }, t))),
    chi_tiet_nguon: h("input", { value: x.chi_tiet_nguon || "", maxlength: 255 }), noi_dung: h("textarea", { rows: 4 }, x.noi_dung || "") };
  if (!sua) Object.values(o).forEach((e) => { e.disabled = true; });
  if (x.ket_qua !== "mo") o.buoc_id.disabled = true;
  o.buoc_id.onchange = () => { const b = cd.buoc.find((y) => y.id === +o.buoc_id.value); if (b && b.xac_suat !== null) o.xac_suat.value = b.xac_suat; };
  const luu = async (nut) => {
    nut.disabled = true;
    try {
      const d = { ten: o.ten.value, phu_trach_id: o.phu_trach_id.value ? +o.phu_trach_id.value : null, xac_suat: o.xac_suat.value, doanh_thu: o.doanh_thu.value,
        lien_he_id: o.lien_he_id.value ? +o.lien_he_id.value : null, nguon: o.nguon.value, chi_tiet_nguon: o.chi_tiet_nguon.value, noi_dung: o.noi_dung.value };
      if (x.ket_qua === "mo") d.buoc_id = +o.buoc_id.value;
      if (!x.an) { d.sdt = o.sdt.value; d.email = o.email.value; }
      await thu(() => api("PUT", "/api/co-hoi/" + x.id, d)); thongBao("Đã lưu"); chay();
    } catch (_) { /* đã báo lỗi */ } finally { nut.disabled = false; }
  };
  const soan = h("textarea", { rows: 3, placeholder: "Ghi trao đổi với khách (cập nhật \"Liên hệ lần cuối\" của khách)…" });
  const dsTd = await api("GET", `/api/co-hoi/${x.id}/trao-doi`).catch(() => []);
  const ketQua = x.ket_qua === "thanh_cong" ? `Thành công · ${tien(x.so_tien)} · ${ngayGio(x.ket_thuc_luc)}`
    : x.ket_qua === "that_bai" ? `Thất bại · ${tenLyDo(x.ly_do_id)}${x.ly_do_ghi ? " — " + x.ly_do_ghi : ""} · ${ngayGio(x.ket_thuc_luc)}` : `Đang ở bước "${tenBuoc(cd, x.buoc_id)}"`;
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: "#/chien-dich/" + cd.id }, `‹ ${cd.ma} · ${cd.ten}`)),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1;min-width:200px" }, x.ten, " ", nhanKq(x.ket_qua)),
      !x.phu_trach_id && x.ket_qua === "mo" && !cd.da_xoa && co("co_hoi", "sua") && (x.tham_gia || []).includes(S.toi.id)
        ? h("button", { class: "nut chinh", onclick: () => nhanCoHoi(x) }, "Nhận cơ hội này") : null,
      sua && x.ket_qua !== "thanh_cong" ? h("button", { class: "nut chinh", onclick: async () => { if (await hopThanhCong(x)) chay(); } }, "✓ Thành công") : null,
      sua && x.ket_qua !== "that_bai" ? h("button", { class: "nut do", onclick: async () => { if (await hopThatBai(x, x.ly_do)) chay(); } }, "✕ Thất bại") : null,
      sua && x.ket_qua !== "mo" ? h("button", { class: "nut", onclick: async () => { if (!(await xacNhan("Mở lại cơ hội này?"))) return; await thu(() => api("POST", `/api/co-hoi/${x.id}/ket-qua`, { ket_qua: "mo" })); chay(); } }, "Mở lại") : null,
      x.xoa_duoc ? h("button", { class: "nut do", onclick: async () => { if (!(await xacNhan(`Xoá cơ hội "${x.ten}"?`))) return; await thu(() => api("DELETE", "/api/co-hoi/" + x.id)); thongBao("Đã xoá cơ hội"); dieuHuong("#/chien-dich/" + cd.id); } }, "Xoá") : null),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Thông tin cơ hội"),
        h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Khách hàng"), x.khach ? h("a", { href: "#/khach/" + x.khach_id }, `${x.khach.ma_kh} — ${x.khach.ten}`) : "—"),
        h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Kết quả"), h("span", {}, ketQua)),
        h("div", { class: "dong-tt" }, h("span", { class: "nho" }, "Thời gian"), h("span", {}, `Tạo ${ngayGio(x.tao_luc)} bởi ${x.tao_boi_id ? tenNguoi(x.tao_boi_id) : "Hệ thống"} · ${x.so_ngay} ngày`)),
        nhanO("Tên cơ hội", o.ten), nhanO("Trạng thái (bước)", o.buoc_id, false, x.ket_qua !== "mo" ? "Cơ hội đã kết thúc — bấm Mở lại để đổi bước." : null),
        nhanO("Người phụ trách", o.phu_trach_id), nhanO("Xác suất (%)", o.xac_suat), nhanO("Doanh thu dự kiến (đồng)", o.doanh_thu),
        nhanO("Người liên hệ", o.lien_he_id), nhanO("Số điện thoại", o.sdt, false, x.an ? "Chiến dịch ẩn thông tin — chỉ người phụ trách / quản lý thấy đủ." : null), nhanO("Email", o.email),
        nhanO("Nguồn", o.nguon), nhanO("Chi tiết nguồn", o.chi_tiet_nguon), nhanO("Nội dung", o.noi_dung),
        sua ? h("div", {}, h("button", { class: "nut chinh", onclick: (e) => luu(e.target) }, "Lưu thay đổi")) : null),
      h("section", { class: "the cot-form" }, h("h3", {}, "Trao đổi"),
        h("div", { class: "soan" }, soan, h("button", { class: "nut chinh", onclick: async () => {
          if (!soan.value.trim()) return; await thu(() => api("POST", `/api/co-hoi/${x.id}/trao-doi`, { noi_dung: soan.value })); thongBao("Đã ghi"); chay();
        } }, "Gửi")),
        h("div", { class: "ds-td-ch" }, dsTd.map((t) => h("div", { class: "td-ch" + (t.loai === "he_thong" ? " he-thong" : "") },
          h("div", { class: "nho" }, `${t.nguoi} · ${ngayGio(t.tao_luc)}`), h("div", { class: "nd-td" }, t.noi_dung)))))),
    tepCoHoi(x, sua)]);
}

function tepCoHoi(x, sua) {  // 08/12/2026 Lượt 3G: tệp đính kèm cơ hội
  let them = null;
  if (sua) {
    const o = h("input", { type: "file", multiple: true });
    o.onchange = async () => {
      for (const f of o.files) {
        if (f.size > 10 * 1048576) { thongBao(`"${f.name}" quá 10 MB`, true); continue; }
        const fd = new FormData(); fd.append("tep", f);
        try { await thu(() => api("POST", `/api/co-hoi/${x.id}/tep`, fd)); } catch (_) { /* đã báo */ }
      }
      chay();
    };
    them = h("label", { class: "nut o-tai-tep" }, "+ Đính kèm tệp", o);
  }
  const tep = x.tep || [];
  return h("section", { class: "the", style: "margin-top:12px;padding:12px;display:grid;gap:10px" },
    h("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" }, h("h3", { style: "margin:0;flex:1" }, `Tệp đính kèm (${tep.length})`), them),
    h("span", { class: "nho" }, "Tối đa 10 MB / tệp, 30 tệp / cơ hội. Không nhận tệp chạy được (.exe, .bat…)."),
    tep.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang" }, h("tbody", {}, tep.map((t) => h("tr", {},
      h("td", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); thu(() => taiTep(`/api/co-hoi/${x.id}/tep/${t.id}`, t.ten)); } }, "📎 " + t.ten)),
      h("td", { class: "nho" }, coTep(t.kich_thuoc)), h("td", { class: "nho" }, t.nguoi + " · " + ngayGio(t.tao_luc)),
      h("td", { style: "text-align:right" }, sua || t.nguoi_dung_id === S.toi.id ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá tệp "${t.ten}"?`))) return;
        await thu(() => api("DELETE", `/api/co-hoi/${x.id}/tep/${t.id}`)); thongBao("Đã xoá"); chay();
      } }, "Xoá") : null)))))) : h("div", { class: "trong" }, "Chưa có tệp đính kèm."));
}

async function trangTtChienDich(cd, chiXem) {
  const tk = cd.thong_ke;
  const dong = (t, v) => h("div", { class: "dong-tt" }, h("span", { class: "nho" }, t), h("span", {}, v));
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { style: "margin-bottom:10px" }, h("a", { href: chiXem ? "#/chien-dich" : "#/chien-dich/" + cd.id }, chiXem ? "‹ Danh sách chiến dịch" : "‹ Cơ hội của chiến dịch")),
    h("div", { class: "dau-form" }, h("h2", { style: "margin:0;font-size:17px;flex:1" }, h("span", { class: "ma-cd" }, cd.ma), " ", cd.ten,
      cd.da_xoa ? h("span", { class: "nhan-gd", style: "background:#64748b;margin-left:8px" }, "Đã xoá") : null),
      cd.sua_duoc && !cd.da_xoa ? h("button", { class: "nut", onclick: () => dieuHuong(`#/chien-dich/${cd.id}/sua`) }, "⚙ Cài đặt") : null,
      co("chien_dich", "them") ? h("button", { class: "nut", onclick: () => hopSaoChepCd(cd) }, "⧉ Sao chép") : null,
      cd.xoa_duoc && !cd.da_xoa ? h("button", { class: "nut do", onclick: async () => {
        if (!(await xacNhan(`Xoá chiến dịch "${cd.ten}"? Cơ hội vẫn giữ nguyên; khôi phục được ở bộ lọc "Đã xoá".`))) return;
        await thu(() => api("DELETE", "/api/chien-dich/" + cd.id)); thongBao("Đã xoá chiến dịch"); dieuHuong("#/chien-dich");
      } }, "Xoá") : null,
      cd.xoa_duoc && cd.da_xoa ? h("button", { class: "nut chinh", onclick: async () => {
        await thu(() => api("POST", `/api/chien-dich/${cd.id}/khoi-phuc`)); thongBao("Đã khôi phục"); chay();
      } }, "Khôi phục") : null),
    h("div", { class: "form-viec" },
      h("section", { class: "the cot-form" }, h("h3", {}, "Các bước xử lý"),
        h("ol", { class: "ds-buoc-xem" }, cd.buoc.map((b) => h("li", {}, h("b", {}, b.ten), b.xac_suat !== null ? h("span", { class: "nho" }, ` · ${b.xac_suat}%`) : null,
          b.mo_ta ? h("div", { class: "nho" }, b.mo_ta) : null))),
        cd.mo_ta ? [h("h3", {}, "Mô tả"), h("div", { class: "mo-ta-cd" }, cd.mo_ta)] : null),
      h("section", { class: "the cot-form" }, h("h3", {}, "Cài đặt"),
        dong("Người quản lý", tenNguoi(cd.quan_ly_id)),
        dong("Người tham gia", `${KIEU_TG[cd.tham_gia_kieu]}${cd.tham_gia_kieu === "phong_ban" ? ": " + cd.tham_gia_phong.map(tenPhong).join(", ") : ""} (${cd.tham_gia.length} người)`),
        dong("Xem toàn bộ cơ hội", cd.xem_toan_bo ? "Có" : "Chỉ cơ hội của mình"),
        dong("Cho phép trùng cơ hội", cd.cho_trung ? "Có" : "Không"),
        dong("Thời gian chờ đăng ký", cd.cho_giay ? `${cd.cho_giay} giây` : "Không chờ"),
        dong("Ẩn thông tin", cd.an_thong_tin ? "Có" : "Không"),
        dong("Chia cơ hội", CACH_CHIA[cd.cach_chia] + (cd.cach_chia !== "tay" ? ": " + ((cd.nguoi || []).filter((x) => x.nhan_tu_dong).map((x) => tenNguoi(x.nguoi_dung_id) + (cd.cach_chia === "phan_tram" ? ` ${x.phan_tram}%` : "")).join(", ") || "chưa có ai nhận tự động") : "")
          + (cd.uu_tien_npt ? " · ưu tiên người phụ trách khách" : "") + (cd.dat_npt_khach ? " · đặt luôn người phụ trách khách" : "")),
        dong("Lý do thất bại", cd.ly_do_ids.length ? cd.ly_do_ids.map(tenLyDo).join(", ") : "Mọi lý do"),
        dong("Thống kê", `${tk.so_co_hoi} cơ hội (${tk.dang_mo} đang mở) · ${tk.so_khach} khách · ${tk.moi_thang} mới trong tháng`),
        dong("Người tạo", `${tenNguoi(cd.tao_boi_id)} · ${ngayGio(cd.tao_luc)}`))),
    chiXem ? h("p", { class: "nho" }, "Nhóm quyền của bạn chưa được vào Cơ hội nên chỉ xem được thông tin chiến dịch.") : null]);
}

async function trangKhachChienDich(cd) {  // 07/12/2026 Lượt 3E
  const L = S.locKhCd && S.locKhCd.cd === cd.id ? S.locKhCd : (S.locKhCd = { cd: cd.id, q: "", trang: 1 });
  const d = await thu(() => api("GET", `/api/chien-dich/${cd.id}/khach?` + new URLSearchParams({ q: L.q, trang: L.trang, so_dong: 50 })));
  const tim = h("input", { type: "search", placeholder: "Tìm tên / SĐT / mã khách…", value: L.q });
  let hen; tim.oninput = () => { clearTimeout(hen); hen = setTimeout(() => { L.q = tim.value.trim(); L.trang = 1; chay().then(() => { const o = document.querySelector(".thanh-loc input[type=search]"); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }); }, 400); };
  const tongTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const gd = (id) => timTheoId(S.ch.giai_doan, id);
  khung("marketing", "Marketing", tabMkt("cd"), [
    h("div", { class: "dau-cd" }, h("a", { href: "#/chien-dich", class: "nho" }, "‹ Chiến dịch"), h("b", {}, `${cd.ma} · ${cd.ten}`)),
    h("nav", { class: "tab-ct tab-cd" }, h("a", { href: `#/chien-dich/${cd.id}` }, "Cơ hội"), h("a", { href: `#/chien-dich/${cd.id}/khach`, class: "dang" }, "Khách hàng"),
      h("a", { href: `#/chien-dich/${cd.id}/thong-tin` }, "Thông tin"), cd.sua_duoc && !cd.da_xoa ? h("a", { href: `#/chien-dich/${cd.id}/sua` }, "⚙ Cài đặt") : null),
    h("div", { class: "thanh-loc" }, tim, h("span", { class: "nho" }, `${d.tong.toLocaleString("vi-VN")} khách có cơ hội (bạn được xem)`)),
    d.khach.length ? h("div", { class: "the bang-cuon" }, h("table", { class: "bang" },
      h("thead", {}, h("tr", {}, ["Khách hàng", "SĐT", "Mối quan hệ", "Số cơ hội", "Cơ hội mới nhất", "Người phụ trách cơ hội", "Tiền thành công"].map((x) => h("th", {}, x)))),
      h("tbody", {}, d.khach.map((x) => h("tr", {},
        h("td", {}, h("a", { href: "#/khach/" + x.khach.id }, x.khach.ten), h("div", { class: "nho" }, x.khach.ma_kh)),
        h("td", {}, x.khach.sdt || "—"),
        h("td", {}, gd(x.khach.giai_doan_id) ? h("span", { class: "nhan-gd", style: `background:${gd(x.khach.giai_doan_id).mau}` }, gd(x.khach.giai_doan_id).ten) : "—"),
        h("td", { class: "so" }, x.so_co_hoi),
        h("td", {}, h("a", { href: "#/co-hoi/" + x.moi_nhat.id }, x.moi_nhat.ket_qua === "mo" ? tenBuoc(cd, x.moi_nhat.buoc_id) : (KQ_CH[x.moi_nhat.ket_qua] || [""])[0]),
          h("div", { class: "nho" }, ngayGio(x.moi_nhat.sua_luc))),
        h("td", {}, x.moi_nhat.phu_trach_id ? tenNguoi(x.moi_nhat.phu_trach_id) : h("span", { class: "nho" }, "Chưa có")),
        h("td", { class: "so" }, x.tien ? tien(x.tien) : "—"))))))
      : h("div", { class: "the trong" }, "Chưa có khách nào (hoặc không khớp tìm kiếm)."),
    d.tong > d.so_dong ? h("div", { class: "phan-trang" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹"),
      h("span", {}, `Trang ${L.trang} / ${tongTrang}`), h("button", { class: "nut", disabled: L.trang >= tongTrang, onclick: () => { L.trang++; chay(); } }, "›")) : null]);
}


function trangSapCo(ma) {
  const ten = { marketing: ["Marketing", "Chiến dịch + cơ hội (cột kéo thả, chia khách) — đợt 3"], viec: ["Công việc", "Giao việc, nhắc việc quá hạn — đợt 2"], ban: ["Bán hàng", "Sản phẩm, báo giá, đơn hàng — đợt 4"], bao_cao: ["Báo cáo", "Khách mới theo nguồn, phễu, xếp hạng sale — sau đợt 4"] }[ma] || ["", ""];
  khung(ma, ten[0], [], h("div", { class: "the trong" }, h("h2", {}, "Sắp có"), h("p", {}, ten[1])));
}

// ---------------------------------------------------------------- điều hướng
function dieuHuong(dc) { if (location.hash !== dc) location.hash = dc; else chay(); }
async function napToi() { S.toi = await api("GET", "/api/toi"); if (S.toi.cong_ty_id) await napCauHinh(); }
async function napCauHinh() { S.ch = await api("GET", "/api/cau-hinh"); }

let dangChay = 0, daXong = 0, lanVe = 0, veKhiXong = 0;
// 08/12/2026: trang cũ tải chậm (bấm chuyển trang nhanh) có thể vẽ đè trang mới đã hiện xong -> vẽ lại trang hiện tại 1 lần,
// CHỈ khi thật sự có lần vẽ (khung) sau lúc trang mới xong (không làm mất chữ đang gõ nếu lượt cũ không vẽ gì).
// Bắt được khi thử Edge: mỗi lần chạy hỏng 1 bước khác nhau. Lượt vẽ lại là lượt mới nhất nên không lặp vô tận.
async function chay() {
  const luot = ++dangChay;
  try { return await chayTrang(luot); } finally {
    if (luot === dangChay) { daXong = luot; veKhiXong = lanVe; }
    else if (daXong === dangChay && lanVe !== veKhiXong) chay();
  }
}
async function chayTrang(luot) {
  const p = (location.hash.replace(/^#\/?/, "") || "khach").split("/");
  try {
    if (p[0] === "dang-nhap") return trangDangNhap();
    if (p[0] === "dang-ky") return await trangDangKy();
    if (!S.toi) { try { await napToi(); } catch (_) { return; } }
    if (luot !== dangChay) return;
    if (!S.toi.cong_ty_id) { document.getElementById("app").replaceChildren(h("div", { class: "trong" }, "Tài khoản chưa được thêm vào công ty nào. Nhờ Quản trị thêm.")); return; }
    if (p[0] === "khach" && p[1] === "them") return await trangFormKhach(null);
    if (p[0] === "khach" && p[1] === "nhap") return await trangNhapKhach();
    if (p[0] === "khach" && p[1] && p[2] === "sua") { const k = await thu(() => api("GET", "/api/khach/" + p[1])); return k.trang_thai === "cho" ? trangCtKhach(k.id) : await trangFormKhach(k); }
    if (p[0] === "khach" && p[1]) return await trangCtKhach(+p[1], p[2]);
    if (p[0] === "hop-cho") return await trangDsKhach(true);
    if (p[0] === "cong-viec") {  // 06/12/2026 Lượt 2A
      if (p[1] === "them") {
        const kid = /^k(\d+)$/.exec(p[2] || ""), cid = /^c(\d+)$/.exec(p[2] || ""), gio = /^t(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})$/.exec(p[2] || ""), did = /^d(\d+)$/.exec(p[2] || "");
        return await trangFormViec(null, kid ? await thu(() => api("GET", "/api/khach/" + kid[1])) : null, cid ? await thu(() => api("GET", "/api/cong-viec/" + cid[1])) : null, gio ? gio[1] : null,
          did ? await thu(() => api("GET", "/api/du-an/" + did[1])) : null);
      }
      if (p[1] === "cua-toi") return await trangTimeline(true);
      if (p[1] === "tong-quan") return await trangTongQuanViec();
      if (p[1] === "lich") return await trangLich(p[2], p[3]);
      if (p[1] === "quy-trinh") return await trangQuyTrinh(p[2], p[3]);
      if (p[1] === "di-tuyen") return await trangDiTuyen(p[2] ? +p[2] : null);
      if (p[1] === "nhom") return await trangNhomViec(p[2] || "tat-ca");
      if (p[1] && p[2] === "sua") return await trangFormViec(await thu(() => api("GET", "/api/cong-viec/" + p[1])));
      if (p[1]) return await trangCtViec(+p[1], p[2]);
      return await trangTimeline(false);
    }
    if (p[0] === "du-an") {  // 06/12/2026 Lượt 2E
      if (p[1] === "them") return await trangFormDuAn(null);
      if (p[1] && p[2] === "sua") return await trangFormDuAn(await thu(() => api("GET", "/api/du-an/" + p[1])));
      if (p[1]) return await trangCtDuAn(+p[1], p[2]);
      return await trangDsDuAn();
    }
    if (p[0] === "chien-dich") {  // 07/12/2026 Lượt 3A
      if (p[1] === "them") return await trangFormChienDich(null, p[2]);
      if (p[1] && p[2] === "sua") return await trangFormChienDich(await thu(() => api("GET", "/api/chien-dich/" + p[1])), p[3]);
      if (p[1]) return await trangCtChienDich(+p[1], p[2]);
      return await trangDsChienDich();
    }
    if (p[0] === "co-hoi" && p[1]) return await trangCoHoi(+p[1]);  // 07/12/2026 Lượt 3B
    if (p[0] === "co-hoi") return await trangDsCoHoi();  // 07/12/2026 Lượt 3D
    if (p[0] === "in") return await trangIn(p[1], +p[2], p[3]);  // 08/12/2026 Lượt 4F: mẫu in
    if (p[0] === "don-hang") return p[1] === "them" ? await trangFormDonHang(null, null, null, null, +p[2] || null) : p[1] === "sao-chep" ? await trangFormDonHang(null, +p[2])  // 08/12/2026 Lượt 4B
      : p[1] === "tu-bao-gia" ? await trangFormDonHang(null, null, +p[2]) : p[1] === "tu-co-hoi" ? await trangFormDonHang(null, null, null, +p[2]) : p[1] === "sua" ? await trangFormDonHang(+p[2]) : p[1] ? await trangChiTietDon(+p[1]) : await trangDonHang();
    if (p[0] === "bao-gia") return p[1] === "them" ? await trangFormBaoGia(null, null, +p[2] || null) : p[1] === "sao-chep" ? await trangFormBaoGia(null, +p[2])  // 08/12/2026 Lượt 4D
      : p[1] === "sua" ? await trangFormBaoGia(+p[2]) : p[1] ? await trangChiTietBaoGia(+p[1]) : await trangBaoGia();
    if (p[0] === "san-pham") return p[1] === "them" ? await trangFormSanPham(null) : p[1] ? await trangFormSanPham(+p[1]) : await trangSanPham();  // 08/12/2026 Lượt 4A
    if (p[0] === "bao-cao") return await trangBaoCao(p[1], p[2]);
    if (p[0] === "trang-chu") return await trangChu();  // 08/12/2026 Lượt 5E
    if (p[0] === "thong-bao") return await trangThongBao();  // 08/12/2026 Lượt 5F
    if (p[0] === "xep-hang") return await trangXepHang();  // 08/12/2026 Lượt 5E  // 08/12/2026 Lượt 5
    if (p[0] === "hanh-trinh") return await trangHanhTrinh();
    if (p[0] === "cai-dat") return await trangCaiDat(p[1], p[2]);
    if (p[0] === "sap-co") return trangSapCo(p[1]);
    return await trangDsKhach(false);
  } catch (e) { if (e && e.ma !== 401) console.error(e); }
}
window.addEventListener("hashchange", () => { if (!location.hash.startsWith("#/khach/") && !location.hash.startsWith("#/khach?")) S.chon.clear(); chay(); });
chay();
