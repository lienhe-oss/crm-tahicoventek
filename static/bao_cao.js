// CRM — Báo cáo (08/12/2026 Lượt 5). Dùng chung phạm vi toàn cục với app.js / ban_hang.js (h, api, thu, khung, co, S...).
// Biểu đồ vẽ bằng SVG riêng (không thư viện ngoài): nét mảnh, rê chuột thấy số, ≥ 2 dãy có chú thích; mỗi biểu đồ kèm bảng số.
"use strict";

// ---------------------------------------------------------------- tab + khung
const TAB_BC = [
  ["khach-hang", "Khách hàng", "bao_cao_khach"], ["phong-ban", "Phòng ban", "bao_cao_nhan_vien"], ["nhan-vien", "Nhân viên", "bao_cao_nhan_vien"],
  ["san-pham", "Sản phẩm", "bao_cao_san_pham"], ["chien-dich", "Chiến dịch", "bao_cao_chien_dich"], ["cong-viec", "Công việc", "bao_cao_cong_viec"],
  ["telesales", "Telesales", "bao_cao_telesales"], ["muc-tieu", "Mục tiêu doanh số", "muc_tieu"],
];
const BC_TRANG = {};  // mã tab -> hàm vẽ (5A: telesales, muc-tieu; 5B–5D thêm)
const tabBcDuoc = () => TAB_BC.filter(([ma, , q]) => co(q) && BC_TRANG[ma]);
function linkBaoCao() { const t = tabBcDuoc()[0]; return t ? "#/bao-cao/" + t[0] : "#/sap-co/bao_cao"; }
const tabBc = (dang) => tabBcDuoc().map(([ma, ten]) => [ten, "#/bao-cao/" + ma, ma === dang]);

async function trangBaoCao(ma, them) {
  const ds = tabBcDuoc();
  if (!ds.length) { khung("bao_cao", "Báo cáo", [], h("div", { class: "trong" }, "Nhóm quyền của bạn chưa được xem báo cáo nào.")); return; }
  if (!ma || !ds.some(([m]) => m === ma)) ma = ds[0][0];
  return BC_TRANG[ma](them);
}

// ---------------------------------------------------------------- tiện ích
const soVn = (n) => (+n || 0).toLocaleString("vi-VN");
const tienBc = (n) => soVn(n) + " đ";
const tienGon = (n) => { const a = Math.abs(+n || 0); return a >= 1e9 ? (n / 1e9).toLocaleString("vi-VN", { maximumFractionDigits: 1 }) + " tỷ"
  : a >= 1e6 ? (n / 1e6).toLocaleString("vi-VN", { maximumFractionDigits: 1 }) + " tr" : a >= 1e3 ? Math.round(n / 1e3).toLocaleString("vi-VN") + " k" : soVn(n); };
const ptBc = (a, b) => b ? Math.round(a * 1000 / b) / 10 : 0;
const ngayVn = (iso) => iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4) : "";
function locBc(ma, macDinh) { S.bc = S.bc || {}; if (!S.bc[ma]) S.bc[ma] = Object.assign({ tg: "thang_nay" }, macDinh || {}); return S.bc[ma]; }
const qsBc = (L) => new URLSearchParams(Object.entries(L).filter(([, v]) => v !== "" && v !== null && v !== undefined));

// Ô chọn thời gian: [Tháng này ▾] (+ 2 ô ngày khi "Khoảng ngày…"). khoa = "tg" / "tg_goi"...; rong = chữ cho "không giới hạn".
function chonKyBc(L, khoa, nhan, doi, rong) {
  const ds = (rong ? [["moi_luc", rong]] : []).concat(THOI_GIAN.filter(([v]) => v));
  const sel = h("select", { "aria-label": nhan, title: nhan }, ds.map(([v, t]) => h("option", { value: v, selected: (L[khoa] || (rong ? "moi_luc" : "thang_nay")) === v }, t)));
  const tu = h("input", { type: "date", "aria-label": nhan + " từ ngày", value: L[khoa + "_tu"] || "" });
  const den = h("input", { type: "date", "aria-label": nhan + " đến ngày", value: L[khoa + "_den"] || "" });
  const ngay2 = h("span", { class: "hang-ngay", style: sel.value === "khoang" ? "" : "display:none" }, tu, "→", den);
  sel.onchange = () => { L[khoa] = sel.value; ngay2.style.display = sel.value === "khoang" ? "" : "none"; if (sel.value !== "khoang") doi(); };
  tu.onchange = () => { L[khoa + "_tu"] = tu.value; doi(); };
  den.onchange = () => { L[khoa + "_den"] = den.value; doi(); };
  return h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, nhan), sel, ngay2);
}
function chonBc(L, khoa, nhan, ds, rong, doi) {
  const sel = h("select", { "aria-label": nhan, title: nhan }, h("option", { value: "" }, rong),
    ds.map(([v, t]) => h("option", { value: v, selected: String(L[khoa] ?? "") === String(v) }, t)));
  sel.onchange = () => { L[khoa] = sel.value; doi(); };
  return sel;
}
const nguoiBc = () => (S.ch.nguoi_dung || []).map((u) => [u.id, u.ho_ten + (u.dang_dung === false ? " (đã nghỉ)" : "")]);
function nutTaiBc(loai, L, duoc) {
  if (!duoc) return null;
  return h("a", { class: "nut", href: `/api/bao-cao/${loai}/xuat?` + qsBc(L), download: "", title: "Tải bảng ra Excel" }, "⬇ Tải Excel");
}

// ---------------------------------------------------------------- biểu đồ (SVG)
const NS_SVG = "http://www.w3.org/2000/svg";
function sv(tag, at, ...con) {
  const e = document.createElementNS(NS_SVG, tag);
  for (const [k, v] of Object.entries(at || {})) if (v !== null && v !== undefined) e.setAttribute(k, v);
  for (const c of con.flat()) if (c !== null && c !== undefined) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return e;
}
// Bề rộng thật (px) để chữ trục không bị phóng to / thu nhỏ theo màn hình. phan = 1 (cả hàng) / 0.5 (nửa hàng).
function rongBd(phan) {
  const w = window.innerWidth, noi = w <= 700 ? w - 46 : Math.min(1400, w - 140);
  return Math.max(300, Math.round(w <= 900 ? noi : noi * (phan || 1) - (phan < 1 ? 40 : 0)));
}
const mauDay = (i) => `var(--day-${(i % 8) + 1})`;  // màu dãy theo thứ tự cố định (không xoay vòng theo hạng)
let hopGoi = null;
function goiY(e, noiDung) {  // hộp số nổi theo chuột
  if (!hopGoi) { hopGoi = h("div", { class: "goi-y-bd", role: "tooltip" }); document.body.append(hopGoi); }
  if (!noiDung) { hopGoi.style.display = "none"; return; }
  hopGoi.replaceChildren(...noiDung);
  hopGoi.style.display = "block";
  const x = Math.min(e.clientX + 14, window.innerWidth - hopGoi.offsetWidth - 8), y = Math.max(8, e.clientY - hopGoi.offsetHeight - 10);
  hopGoi.style.left = x + "px"; hopGoi.style.top = y + "px";
}
const dongGoi = (mau, ten, gt) => h("div", { class: "dong-goi" }, mau ? h("span", { class: "cham-goi", style: `background:${mau}` }) : null, h("span", {}, ten), h("b", {}, gt));
function chuThich(day) {
  if (day.length < 2) return null;
  return h("div", { class: "chu-thich-bd" }, day.map((d, i) => h("span", {}, h("span", { class: "cham-goi", style: `background:${d.mau || mauDay(i)}` }, ""), d.ten)));
}
function trucY(max) {  // vạch trục Y tròn số: bước 1 / 2 / 2,5 / 5 × 10^n, 3–5 khoảng, đỉnh vừa trên số lớn nhất
  if (max <= 0) return [0, 1, 2, 3, 4];
  const mu = Math.pow(10, Math.floor(Math.log10(max / 4)));
  const buoc = [1, 2, 2.5, 5, 10].map((x) => x * mu).find((x) => max / x <= 5);
  const n = Math.max(1, Math.ceil(max / buoc - 1e-9));
  return [...Array(n + 1).keys()].map((i) => i * buoc);
}

// Đường theo thời gian. nhan: ["01/12", ...]; day: [{ten, gt: [..], mau?}]; dinhDang(v) -> chữ.
function bdDuong(nhan, day, dinhDang, cao, phan) {
  const W = rongBd(phan), H = cao || 220, L0 = 56, R0 = 12, T0 = 10, B0 = 26;
  const max = Math.max(0, ...day.flatMap((d) => d.gt)), vach = trucY(max), top = vach[vach.length - 1] || 1;
  const x = (i) => L0 + (nhan.length <= 1 ? (W - L0 - R0) / 2 : i * (W - L0 - R0) / (nhan.length - 1));
  const y = (v) => T0 + (H - T0 - B0) * (1 - v / top);
  const g = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "bd", role: "img", "aria-label": day.map((d) => d.ten).join(", "), width: W, height: H });
  vach.forEach((v) => g.append(sv("line", { x1: L0, x2: W - R0, y1: y(v), y2: y(v), class: "luoi-bd" }), sv("text", { x: L0 - 6, y: y(v) + 4, class: "chu-truc", "text-anchor": "end" }, tienGonHoacSo(v, dinhDang))));
  const buocNhan = Math.max(1, Math.ceil(nhan.length / 8));
  nhan.forEach((n, i) => { if (i % buocNhan === 0 || i === nhan.length - 1) g.append(sv("text", { x: x(i), y: H - 8, class: "chu-truc", "text-anchor": "middle" }, n)); });
  day.forEach((d, j) => {
    const mau = d.mau || mauDay(j);
    if (d.gt.length > 1) g.append(sv("polyline", { points: d.gt.map((v, i) => `${x(i)},${y(v)}`).join(" "), fill: "none", stroke: mau, "stroke-width": 2, "stroke-linejoin": "round" }));
    else g.append(sv("circle", { cx: x(0), cy: y(d.gt[0] || 0), r: 4, fill: mau }));
  });
  const doc = sv("line", { y1: T0, y2: H - B0, class: "doc-bd", style: "display:none" });
  const cham = day.map((d, j) => sv("circle", { r: 4, fill: d.mau || mauDay(j), stroke: "var(--the)", "stroke-width": 2, style: "display:none" }));
  g.append(doc, ...cham);
  const nen = sv("rect", { x: L0, y: T0, width: W - L0 - R0, height: H - T0 - B0, fill: "transparent" });
  nen.addEventListener("mousemove", (e) => {
    const r = g.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(nhan.length - 1, Math.round((px - L0) / ((W - L0 - R0) / Math.max(1, nhan.length - 1)))));
    doc.setAttribute("x1", x(i)); doc.setAttribute("x2", x(i)); doc.style.display = "";
    cham.forEach((c, j) => { c.setAttribute("cx", x(i)); c.setAttribute("cy", y(day[j].gt[i] || 0)); c.style.display = ""; });
    goiY(e, [h("div", { class: "nho" }, nhan[i]), ...day.map((d, j) => dongGoi(d.mau || mauDay(j), d.ten, dinhDang(d.gt[i] || 0)))]);
  });
  nen.addEventListener("mouseleave", () => { doc.style.display = "none"; cham.forEach((c) => { c.style.display = "none"; }); goiY(null, null); });
  g.append(nen);
  return h("div", { class: "khung-bd" }, chuThich(day), g);
}
function tienGonHoacSo(v, dd) { return dd === tienBc ? tienGon(v) : soVn(v); }

// Cột nhóm (mỗi nhãn 1 nhóm, mỗi dãy 1 cột). Dùng cho "Mục tiêu · Doanh số · Doanh thu · Đã thu" theo nhân viên.
function bdCot(nhan, day, dinhDang, cao, phan) {
  const H = cao || 240, L0 = 56, R0 = 8, T0 = 10, B0 = 30, nhomW = Math.max(48, day.length * 14 + 18), W = Math.max(rongBd(phan), L0 + R0 + nhan.length * nhomW);
  const max = Math.max(0, ...day.flatMap((d) => d.gt)), vach = trucY(max), top = vach[vach.length - 1] || 1;
  const y = (v) => T0 + (H - T0 - B0) * (1 - v / top);
  const g = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "bd", role: "img", "aria-label": day.map((d) => d.ten).join(", "), width: W, height: H });
  vach.forEach((v) => g.append(sv("line", { x1: L0, x2: W - R0, y1: y(v), y2: y(v), class: "luoi-bd" }), sv("text", { x: L0 - 6, y: y(v) + 4, class: "chu-truc", "text-anchor": "end" }, tienGonHoacSo(v, dinhDang))));
  const rong = (W - L0 - R0) / Math.max(1, nhan.length), cot = Math.min(22, (rong - 14) / day.length - 2);
  nhan.forEach((n, i) => {
    const x0 = L0 + i * rong + (rong - day.length * (cot + 2)) / 2;
    g.append(sv("text", { x: L0 + i * rong + rong / 2, y: H - 10, class: "chu-truc", "text-anchor": "middle" }, n.length > 14 ? n.slice(0, 13) + "…" : n));
    day.forEach((d, j) => {
      const v = d.gt[i] || 0, yy = y(v), cao1 = Math.max(0, H - B0 - yy);
      const r = cao1 > 0 ? sv("path", { d: duongCot(x0 + j * (cot + 2), yy, cot, cao1), fill: d.mau || mauDay(j) }) : null;
      const vung = sv("rect", { x: x0 + j * (cot + 2) - 1, y: T0, width: cot + 2, height: H - T0 - B0, fill: "transparent" });
      vung.addEventListener("mousemove", (e) => goiY(e, [h("div", { class: "nho" }, n), dongGoi(d.mau || mauDay(j), d.ten, dinhDang(v))]));
      vung.addEventListener("mouseleave", () => goiY(null, null));
      if (r) g.append(r);
      g.append(vung);
    });
  });
  return h("div", { class: "khung-bd" }, chuThich(day), h("div", { class: "cuon-bd" }, g));
}
function duongCot(x, y, w, hh) {  // cột bo 4px đầu trên, đáy vuông (bám trục)
  const r = Math.min(4, w / 2, hh);
  return `M${x},${y + hh} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + hh} Z`;
}

// Thanh ngang (1 màu) — "Khách theo mối quan hệ", "Top 5"... ds: [{ten, gt, mau?, phu?}]. Có số + % ngay cạnh thanh.
function bdThanh(ds, dinhDang, tong) {
  const max = Math.max(1, ...ds.map((x) => x.gt)), t = tong ?? ds.reduce((a, x) => a + x.gt, 0);
  if (!ds.length) return h("div", { class: "trong nho" }, "Chưa có số liệu.");
  return h("div", { class: "bd-thanh" }, ds.map((x) => h("div", { class: "dong-thanh",
    onmousemove: (e) => goiY(e, [h("div", { class: "nho" }, x.ten), dongGoi(x.mau || "var(--day-1)", dinhDang === tienBc ? "Số tiền" : "Số lượng", dinhDang(x.gt)), x.phu ? h("div", { class: "nho" }, x.phu) : null]),
    onmouseleave: () => goiY(null, null) },
    h("span", { class: "ten-thanh", title: x.ten }, x.ten),
    h("span", { class: "ray-thanh" }, h("span", { class: "thanh", style: `width:${Math.max(x.gt > 0 ? 1.5 : 0, x.gt * 100 / max)}%;background:${x.mau || "var(--day-1)"}` })),
    h("span", { class: "so-thanh" }, dinhDang(x.gt), h("span", { class: "nho" }, " · " + ptBc(x.gt, t) + "%")))));
}

// Ô số lớn (Mục tiêu / Doanh số / Doanh thu / Đã thu ...)
const oSoBc = (ten, gt, phu, mau) => h("div", { class: "o-so-bc", style: mau ? `--mau:${mau}` : "" }, h("span", { class: "nho" }, ten), h("b", {}, gt), phu ? h("span", { class: "nho" }, phu) : null);

// Hộp danh sách khách sau 1 ô số
async function hopDsKhachBc(url, tieuDePhu) {
  const d = await thu(() => api("GET", url));
  const bang = d.khach.length ? h("div", { class: "bang-cuon", style: "max-height:60vh" }, h("table", { class: "bang" },
    h("thead", {}, h("tr", {}, h("th", {}, "Mã"), h("th", {}, "Khách hàng"), h("th", {}, "Người phụ trách"), h("th", { class: "so" }, "Đơn"), h("th", { class: "so" }, "Giá trị"))),
    h("tbody", {}, d.khach.map((k) => h("tr", { onclick: () => { document.querySelector(".lop-phu")?.remove(); dieuHuong("#/khach/" + k.id); } },
      h("td", { class: "nho" }, k.ma), h("td", {}, h("a", { href: "#/khach/" + k.id }, k.ten)), h("td", {}, k.phu_trach || "—"),
      h("td", { class: "so" }, k.don || ""), h("td", { class: "so" }, k.gia_tri ? tienBc(k.gia_tri) : "")))))) : h("div", { class: "trong" }, "Không có khách.");
  hop(`${d.tieu_de}${tieuDePhu ? " — " + tieuDePhu : ""} (${soVn(d.so)})`, [d.so > d.khach.length ? h("p", { class: "nho" }, `Hiện ${d.khach.length} khách đầu.`) : null, bang], [], "Đóng");
}

// ================================================================ 5A. Báo cáo Telesales
const NHOM_COT_TS = [
  [null, [["khach", "Khách hàng", "khach"]]],
  ["Gọi điện", [["goi", "Đã gọi", "khach"], ["duoc", "Gọi được", "goi"], ["nho", "Gọi nhỡ", "goi"], ["chua_goi", "Chưa gọi", "khach"]]],
  ["Lịch hẹn", [["hen", "Đã đặt lịch hẹn", "khach"], ["hen_xong", "Hoàn thành", "hen"], ["chua_hen", "Chưa có lịch hẹn", "khach"]]],
  ["Đơn hàng", [["don", "Đơn hàng", null], ["gia_tri", "Giá trị", null], ["da_thu", "Đã thu", "gia_tri"], ["cong_no", "Công nợ", "gia_tri"], ["chua_don", "Chưa có đơn hàng", "khach"]]],
];
const TIEN_TS = new Set(["gia_tri", "da_thu", "cong_no"]);
BC_TRANG.telesales = async function () {
  const L = locBc("telesales", { theo: "nguoi", tg_goi: "moi_luc", tg_don: "moi_luc", tg_hen: "moi_luc" });
  const d = await thu(() => api("GET", "/api/bao-cao/telesales?" + qsBc(L)));
  const doi = () => chay();
  const loc = h("div", { class: "thanh-loc loc-bc" },
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Báo cáo theo"), chonBc(L, "theo", "Báo cáo theo", [["phong_ban", "Phòng ban"]], "Người phụ trách", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Người phụ trách"), chonBc(L, "phu_trach_id", "Người phụ trách", [[0, "Chưa phụ trách"], ...nguoiBc()], "Tất cả", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nguồn khách"), chonBc(L, "nguon_id", "Nguồn khách", (S.ch.nguon || []).map((x) => [x.id, x.ten]), "Tất cả", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nhóm khách"), chonBc(L, "nhom_id", "Nhóm khách", (S.ch.nhom || []).map((x) => [x.id, x.ten]), "Tất cả", doi)),
    chonKyBc(L, "tg", "Thời gian tạo KH", doi),
    chonKyBc(L, "tg_goi", "Thời gian gọi điện", doi, "Mọi lúc"),
    chonKyBc(L, "tg_hen", "Thời gian có lịch hẹn", doi, "Mọi lúc"),
    chonKyBc(L, "tg_don", "Thời gian tạo đơn", doi, "Mọi lúc"),
    h("span", { style: "flex:1" }), nutTaiBc("telesales", L, d.tai_duoc));
  const o = (x, ma, goc, nhom) => {
    const v = x[ma], co_pt = goc && x[goc];
    const chu = TIEN_TS.has(ma) ? tienBc(v) : soVn(v);
    const bam = v && ma !== "don" ? () => hopDsKhachBc(`/api/bao-cao/telesales/chi-tiet?` + qsBc(Object.assign({}, L, { o: ma, nhom })), x.ten) : null;
    return h("td", { class: "so" }, bam ? h("a", { href: "#", onclick: (e) => { e.preventDefault(); e.stopPropagation(); bam(); } }, chu) : chu,
      co_pt ? h("div", { class: "nho" }, ptBc(v, x[goc]) + "%") : null);
  };
  const tenCot = d.theo === "phong_ban" ? "Phòng ban" : "Người phụ trách";
  const bang = h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
    h("thead", {},
      h("tr", {}, h("th", { rowspan: 2 }, tenCot), NHOM_COT_TS.map(([t, c]) => t ? h("th", { colspan: c.length, class: "nhom-cot" }, t) : h("th", { rowspan: 2, class: "so" }, c[0][1]))),
      h("tr", {}, NHOM_COT_TS.filter(([t]) => t).flatMap(([, c]) => c.map(([, t]) => h("th", { class: "so" }, t))))),
    h("tbody", {}, d.dong.length ? d.dong.map((x) => h("tr", {}, h("td", {}, h("b", {}, x.ten)), NHOM_COT_TS.flatMap(([, c]) => c.map(([m, , g]) => o(x, m, g, x.ma)))))
      : h("tr", {}, h("td", { colspan: 14, class: "trong" }, "Không có khách tạo trong kỳ này."))),
    d.dong.length ? h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng")), NHOM_COT_TS.flatMap(([, c]) => c.map(([m, , g]) => o(d.tong, m, g, "tat_ca"))))) : null));
  const t = d.tong;
  const pheu = bdThanh([{ ten: "Khách mới", gt: t.khach }, { ten: "Đã gọi", gt: t.goi }, { ten: "Gọi được", gt: t.duoc },
    { ten: "Có lịch hẹn", gt: t.hen }, { ten: "Có đơn hàng", gt: t.khach_co_don }], soVn, t.khach);
  khung("bao_cao", "Báo cáo", tabBc("telesales"), [loc,
    h("p", { class: "nho", style: "margin:0 0 10px" }, `Khách tạo ${d.tu ? "từ " + ngayVn(d.tu) + " đến " + ngayVn(d.den) : "mọi lúc"} — theo người phụ trách hiện tại. `,
      "Gọi được / Gọi nhỡ lấy từ kết quả cuộc gọi ghi ở trao đổi khách. Lịch hẹn = công việc gắn khách (không tính việc đã huỷ). Bấm số để xem danh sách khách."),
    h("div", { class: "luoi-bc" }, h("section", { class: "the khoi-bc" }, h("h3", {}, "Phễu khách mới (tổng)"), pheu)),
    bang]);
};

// ================================================================ 5A. Mục tiêu doanh số
BC_TRANG["muc-tieu"] = async function () {
  const L = locBc("muc_tieu", { nam: new Date().getFullYear() });
  const d = await thu(() => api("GET", "/api/muc-tieu?nam=" + L.nam));
  const T = new Date(), thangNay = T.getFullYear() === d.nam ? T.getMonth() : -1;
  const nam = h("select", { "aria-label": "Năm" }, [-1, 0, 1].map((x) => T.getFullYear() + x).map((y) => h("option", { value: y, selected: y === d.nam }, "Năm " + y)));
  nam.onchange = () => { L.nam = +nam.value; chay(); };
  const o = new Map();  // "người-tháng" -> ô nhập
  const luu = async () => {
    const dong = d.nguoi.map((n) => ({ nguoi_id: n.id, thang: [...Array(12).keys()].map((i) => soTien(o.get(n.id + "-" + i).value)) }));
    const r = await thu(() => api("PUT", "/api/muc-tieu", { nam: d.nam, dong }));
    thongBao(r.so_o ? `Đã lưu ${r.so_o} ô` : "Không có gì thay đổi"); chay();
  };
  const tongThang = (k) => [...Array(12).keys()].map((i) => d.nguoi.reduce((a, n) => a + n[k][i], 0));
  const tMt = tongThang("thang"), tTt = tongThang("thuc_te");
  const o1 = (n, i) => {
    const tt = n.thuc_te[i], mt = n.thang[i];
    const nho = h("div", { class: "nho" + (mt && tt >= mt ? " chu-xanh" : "") }, tt || mt ? `Thực: ${tienGon(tt)}${mt ? " · " + ptBc(tt, mt) + "%" : ""}` : "");
    if (!d.sua_duoc) return h("td", { class: "so" + (i === thangNay ? " cot-nay" : "") }, mt ? tienGon(mt) : "—", nho);
    const e = oTien(mt, { "aria-label": `Mục tiêu ${n.ho_ten} tháng ${i + 1}`, class: "o-muc-tieu" });
    o.set(n.id + "-" + i, e);
    return h("td", { class: i === thangNay ? "cot-nay" : "" }, e, nho);
  };
  const ca = (n) => n.thang.reduce((a, x) => a + x, 0), caTt = (n) => n.thuc_te.reduce((a, x) => a + x, 0);
  const bang = h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-muc-tieu" },
    h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), [...Array(12).keys()].map((i) => h("th", { class: "so" + (i === thangNay ? " cot-nay" : "") }, "Tháng " + (i + 1))), h("th", { class: "so" }, "Cả năm"))),
    h("tbody", {}, d.nguoi.length ? d.nguoi.map((n) => h("tr", {}, h("td", {}, h("b", {}, n.ho_ten), n.dang_dung ? null : h("span", { class: "nho" }, " (đã nghỉ)"), h("div", { class: "nho" }, n.bo_phan || "")),
      [...Array(12).keys()].map((i) => o1(n, i)), h("td", { class: "so" }, h("b", {}, tienGon(ca(n))), h("div", { class: "nho" }, "Thực: " + tienGon(caTt(n))))))
      : h("tr", {}, h("td", { colspan: 14, class: "trong" }, "Chưa có nhân viên."))),
    h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng")), tMt.map((v, i) => h("td", { class: "so" + (i === thangNay ? " cot-nay" : "") }, h("b", {}, tienGon(v)), h("div", { class: "nho" }, "Thực: " + tienGon(tTt[i])))),
      h("td", { class: "so" }, h("b", {}, tienGon(tMt.reduce((a, x) => a + x, 0))), h("div", { class: "nho" }, "Thực: " + tienGon(tTt.reduce((a, x) => a + x, 0))))))));
  const chiTieu = bdCot([...Array(12).keys()].map((i) => "T" + (i + 1)), [{ ten: "Mục tiêu", gt: tMt }, { ten: "Doanh thu thực tế", gt: tTt }], tienBc, 200);
  khung("bao_cao", "Báo cáo", tabBc("muc-tieu"), [
    h("div", { class: "thanh-loc" }, nam, h("span", { class: "nho", style: "flex:1" },
      "Mục tiêu doanh thu từng người theo tháng (đồng). Mục tiêu phòng ban = tổng người trong phòng. \"Thực\" = doanh thu đơn đã duyệt / hoàn thành theo ngày đặt."),
      d.sua_duoc ? h("button", { class: "nut chinh", onclick: luu }, "Lưu mục tiêu") : null),
    h("section", { class: "the khoi-bc", style: "margin-bottom:12px" }, h("h3", {}, `Mục tiêu và doanh thu thực tế — năm ${d.nam} (cả bảng)`), chiTieu),
    bang]);
};

// ================================================================ 5B. Báo cáo Khách hàng
const KIEU_KH = [["tong_quan", "Tổng quan khách hàng"], ["chuyen_doi", "Tỷ lệ chuyển đổi"], ["chan_dung", "Chân dung khách hàng"],
  ["chu_ky", "Chu kỳ khách hàng"], ["mua_hang", "Thời gian mua hàng"]];
function nutKieuBc(L, ds) {  // hàng nút chọn kiểu báo cáo (như phần mềm cũ)
  return h("div", { class: "chip-gd kieu-bc", role: "tablist" }, ds.map(([m, t]) => h("button", { class: L.kieu === m ? "dang" : "", role: "tab",
    "aria-selected": L.kieu === m ? "true" : "false", onclick: () => { L.kieu = m; chay(); } }, t)));
}
const khoiBc = (tieuDe, ...noi) => h("section", { class: "the khoi-bc" }, h("h3", {}, tieuDe), ...noi);
const dongKy = (d, chu) => h("p", { class: "nho", style: "margin:0 0 10px" }, `${chu || "Khách tạo"} ${d.tu ? "từ " + ngayVn(d.tu) + " đến " + ngayVn(d.den) : "mọi lúc"}.`);

BC_TRANG["khach-hang"] = async function () {
  const L = locBc("khach_hang", { kieu: "tong_quan" });
  const d = await thu(() => api("GET", "/api/bao-cao/khach-hang?" + qsBc(L)));
  const doi = () => chay();
  const loc = h("div", { class: "thanh-loc loc-bc" },
    chonKyBc(L, "tg", "Thời gian tạo KH", doi, "Mọi lúc"),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Người phụ trách"), chonBc(L, "phu_trach_id", "Người phụ trách", [[0, "Chưa phụ trách"], ...nguoiBc()], "Tất cả", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nguồn khách"), chonBc(L, "nguon_id", "Nguồn khách", (S.ch.nguon || []).map((x) => [x.id, x.ten]), "Tất cả", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nhóm khách"), chonBc(L, "nhom_id", "Nhóm khách", (S.ch.nhom || []).map((x) => [x.id, x.ten]), "Tất cả", doi)),
    h("span", { style: "flex:1" }), nutTaiBc("khach-hang", L, d.tai_duoc));
  const ve = { tong_quan: veKhTongQuan, chuyen_doi: veKhChuyenDoi, chan_dung: veKhChanDung, chu_ky: veKhChuKy, mua_hang: veKhMuaHang }[d.kieu];
  khung("bao_cao", "Báo cáo", tabBc("khach-hang"), [nutKieuBc(L, KIEU_KH), loc, ...ve(d, L)]);
};

function maTranMqh(ds, cot, tenCot, bam) {
  if (!ds.length) return h("div", { class: "trong nho" }, "Chưa có khách.");
  const tong = cot.map((_, i) => ds.reduce((a, x) => a + x.o[i], 0)), tt = ds.reduce((a, x) => a + x.tong, 0);
  const o = (x, v, i) => h("td", { class: "so" }, v ? (bam ? h("a", { href: "#", onclick: (e) => { e.preventDefault(); bam(x, i); } }, soVn(v)) : soVn(v)) : h("span", { class: "nho" }, "0"),
    v ? h("div", { class: "nho" }, ptBc(v, x.tong) + "%") : null);
  return h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-bc" },
    h("thead", {}, h("tr", {}, h("th", {}, tenCot), h("th", { class: "so" }, "Tổng KH"), cot.map((c) => h("th", { class: "so" }, h("span", { class: "cham-goi", style: `background:${c.mau};margin-right:4px` }), c.ten)))),
    h("tbody", {}, ds.map((x) => h("tr", {}, h("td", {}, h("b", {}, x.ten)), h("td", { class: "so" }, soVn(x.tong)), x.o.map((v, i) => o(x, v, i))))),
    h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng cộng")), h("td", { class: "so" }, h("b", {}, soVn(tt))), tong.map((v) => h("td", { class: "so" }, soVn(v), h("div", { class: "nho" }, ptBc(v, tt) + "%")))))));
}
function veKhTongQuan(d, L) {
  const bam = (x, i) => hopDsKhachBc("/api/bao-cao/khach-hang/chi-tiet?" + qsBc(Object.assign({}, L, { nguoi: x.ma, mqh: d.cot_mqh[i].id })), `${x.ten} · ${d.cot_mqh[i].ten}`);
  return [dongKy(d),
    h("div", { class: "bon-so-bc" }, oSoBc("Tổng khách mới", soVn(d.tong), null, "var(--day-1)")),
    h("div", { class: "luoi-bc" },
      khoiBc("Tăng trưởng số lượng khách hàng", bdDuong(d.tang_truong.nhan, [{ ten: "Khách mới", gt: d.tang_truong.gt }], soVn, 200, 0.5)),
      khoiBc("Số lượng khách theo mối quan hệ", bdThanh(d.theo_mqh, soVn))),
    khoiBc("Phân bổ mối quan hệ khách hàng của nhân viên (bấm số để xem khách)", maTranMqh(d.nhan_vien, d.cot_mqh, "Nhân viên", bam)),
    h("div", { style: "height:12px" }),
    khoiBc("Phân bổ mối quan hệ khách hàng của phòng ban", maTranMqh(d.phong_ban, d.cot_mqh, "Phòng ban"))];
}
function veKhChuyenDoi(d) {
  const dau = d.buoc[0].so;
  return [dongKy(d, "Khách mới tạo"),
    h("p", { class: "nho", style: "margin:-4px 0 10px" }, "Mỗi bước đếm số khách (trong số khách mới) đã tới bước đó — tương tác / đơn tính mọi lúc sau khi tạo khách. % so với số khách mới."),
    h("div", { class: "pheu-5" }, d.buoc.map((b, i) => h("section", { class: "the buoc-pheu", style: `--mau:var(--day-${i + 1})` },
      h("div", { class: "so-buoc" }, i + 1), h("h3", {}, b.ten),
      h("b", { class: "so-lon" }, b.tien ? tienBc(b.so) : soVn(b.so)),
      !b.tien && i ? h("div", { class: "nho" }, ptBc(b.so, dau) + "% khách mới") : null,
      b.tien ? h("div", { class: "nho" }, "Đã thu: " + tienBc(b.da_thu)) : null,
      i === 3 ? h("div", { class: "nho" }, "Bình quân " + d.ty_le_don_khach.toLocaleString("vi-VN") + " đơn / khách mua") : null,
      h("div", { class: "ct-buoc" }, b.chi_tiet.length ? b.chi_tiet.map((c) => h("div", { class: "dong-ct-buoc" }, h("span", {}, c.ten),
        h("b", {}, b.tien ? tienBc(c.gt) : soVn(c.gt)), c.phu ? h("span", { class: "nho" }, c.phu) : null)) : h("div", { class: "nho" }, "—")))))];
}
function veKhChanDung(d) {
  const nv = d.nhan_vien;
  return [dongKy(d), h("p", { class: "nho", style: "margin:-4px 0 10px" }, "Số lượng = khách tạo trong kỳ. Doanh thu = đơn đặt trong kỳ (mọi khách), chia theo đặc điểm của khách."),
    h("div", { class: "luoi-bc" },
      khoiBc("Số lượng khách theo nguồn", bdThanh(d.so_nguon, soVn)), khoiBc("Doanh thu theo nguồn", bdThanh(d.tien_nguon, tienBc)),
      khoiBc("Số lượng khách theo nhóm", bdThanh(d.so_nhom, soVn)), khoiBc("Doanh thu theo nhóm", bdThanh(d.tien_nhom, tienBc)),
      khoiBc("Số lượng theo loại khách", bdThanh(d.so_loai, soVn)), khoiBc("Doanh thu theo loại khách", bdThanh(d.tien_loai, tienBc)),
      khoiBc("Phân bổ theo tỉnh / thành (top 10)", bdThanh(d.so_tinh, soVn)), khoiBc("Doanh thu theo tỉnh / thành (top 10)", bdThanh(d.tien_tinh, tienBc)),
      khoiBc("Theo giới tính", bdThanh(d.gioi_tinh, soVn)),
      khoiBc("Phân bổ theo độ tuổi (khách cá nhân)", bdThanh(d.tuoi, soVn), d.tuoi_khong_ro ? h("p", { class: "nho" }, `${d.tuoi_khong_ro} khách cá nhân chưa có ngày sinh.`) : null),
      khoiBc("Số lượng khách theo chiến dịch (top 10)", bdThanh(d.chien_dich, soVn))),
    khoiBc("So sánh khách tạo mới và khách đã mua theo nhân viên", nv.length ? bdCot(nv.map((x) => x.ten), [{ ten: "Khách tạo mới", gt: nv.map((x) => x.moi) }, { ten: "Đã mua", gt: nv.map((x) => x.da_mua) }], soVn, 220) : h("div", { class: "trong nho" }, "Chưa có khách."))];
}
function veKhChuKy(d, L) {
  const gd = (S.ch.giai_doan || []).filter((g) => !g.an);
  const dich = h("select", { "aria-label": "Cho đến khi đổi sang" }, h("option", { value: "" }, "— Chọn mối quan hệ —"), gd.map((g) => h("option", { value: g.id, selected: String(L.mqh_dich || "") === String(g.id) }, g.ten)));
  const soNgay = h("input", { type: "number", min: 1, max: 90, value: L.so_ngay || 30, "aria-label": "Giám sát số ngày", style: "width:80px" });
  const tim = () => { L.mqh_dich = dich.value; L.so_ngay = soNgay.value; chay(); };
  const loc = h("div", { class: "the khoi-bc giai-thich-bc" },
    h("p", { style: "margin:0 0 8px" }, "Mất bao lâu để khách (tạo trong kỳ đã lọc ở trên) đổi sang 1 mối quan hệ? Mốc lấy từ nhật ký đổi mối quan hệ; khách tạo ra đã ở mối quan hệ đó = 0 ngày."),
    h("div", { class: "thanh-loc", style: "margin:0" }, h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Cho đến khi đổi sang"), dich),
      h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Giám sát (ngày)"), soNgay), h("button", { class: "nut chinh", onclick: tim }, "Xem")));
  if (!d.mqh_dich) return [loc, h("div", { class: "trong" }, "Chọn mối quan hệ đích rồi bấm Xem.")];
  const mauO = (v) => v === null ? "" : `background:rgba(37,125,224,${(0.08 + v / 100 * 0.8).toFixed(2)});color:${v > 55 ? "#fff" : "var(--chu)"}`;
  return [loc, h("p", { class: "cau-tom-bc" }, d.tb_ngay === null ? `Chưa có khách nào (trong ${soVn(d.tong)} khách) đổi sang "${d.ten_dich}".`
      : `Trung bình, khách tạo trong kỳ mất ${d.tb_ngay.toLocaleString("vi-VN")} ngày để chuyển sang "${d.ten_dich}" (${soVn(d.da_chuyen)} / ${soVn(d.tong)} khách đã chuyển).`),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-chu-ky" },
      h("thead", {}, h("tr", {}, h("th", {}, d.theo_tuan ? "Tuần tạo" : "Ngày tạo"), h("th", { class: "so" }, "Số KH"), d.dong[0] ? d.dong[0].o.map((_, i) => h("th", { class: "so" }, "Ngày " + (i + 1))) : null)),
      h("tbody", {}, d.dong.map((x) => h("tr", {}, h("td", {}, x.nhan), h("td", { class: "so" }, soVn(x.so)),
        x.o.map((v) => h("td", { class: "so o-nhiet", style: mauO(v), title: v === null ? "Chưa tới ngày này" : v + "% đã chuyển" }, v === null ? "" : v + "%")))))))];
}
function veKhMuaHang(d, L) {
  const tt = h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Trạng thái"), chonBc(L, "trang_thai", "Trạng thái mua", [["chua_mua", "Chưa mua (khách tạo trong kỳ)"]], "Đã mua (đơn đặt trong kỳ)", () => chay()));
  const bang = h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
    h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Khách hàng"), h("th", {}, "Nguồn KH"), h("th", {}, "Nhóm KH"), h("th", {}, "Người phụ trách"),
      h("th", { class: "so" }, "Doanh thu"), h("th", { class: "so" }, "Tổng đơn hàng"), h("th", {}, "Mua lần đầu"), h("th", {}, "Mua gần nhất"))),
    h("tbody", {}, d.khach.length ? d.khach.map((k, i) => h("tr", {}, h("td", { class: "nho" }, i + 1), h("td", {}, h("a", { href: "#/khach/" + k.id }, k.ten), h("div", { class: "nho" }, k.ma)),
      h("td", {}, k.nguon || "—"), h("td", {}, k.nhom || "—"), h("td", {}, k.phu_trach || "—"), h("td", { class: "so" }, tienBc(k.doanh_thu)),
      h("td", { class: "so" }, soVn(k.so_don)), h("td", {}, ngayVn(k.dau) || "—"), h("td", {}, ngayVn(k.cuoi) || "—")))
      : h("tr", {}, h("td", { colspan: 9, class: "trong" }, "Không có khách."))),
    d.khach.length ? h("tfoot", {}, h("tr", {}, h("td", {}), h("td", {}, h("b", {}, `Tổng cộng (${soVn(d.so)} khách)`)), h("td", { colspan: 3 }),
      h("td", { class: "so" }, h("b", {}, tienBc(d.tong_doanh_thu))), h("td", { class: "so" }, h("b", {}, soVn(d.tong_don))), h("td", { colspan: 2 }))) : null));
  return [h("div", { class: "thanh-loc" }, tt), dongKy(d, d.trang_thai === "chua_mua" ? "Khách tạo" : "Đơn đặt"),
    d.so > d.khach.length ? h("p", { class: "nho" }, `Hiện ${soVn(d.khach.length)} / ${soVn(d.so)} khách — tải Excel để xem đủ.`) : null, bang];
}

// ================================================================ 5C. Báo cáo Phòng ban + Nhân viên
const KIEU_PB = [["tong_quan", "Tổng quan phòng ban"], ["tong_hop", "Thống kê tổng hợp"], ["khach_moi", "Khách hàng tạo mới"]];
const KIEU_NV = [["tong_quan", "Tổng quan nhân viên"], ["cong_viec", "Báo cáo công việc"], ["tong_hop", "Thống kê tổng hợp"], ["khach_moi", "Khách hàng tạo mới"]];
const ptDat = (dt, mt) => mt ? `Đạt ${ptBc(dt, mt).toLocaleString("vi-VN")}% mục tiêu` : "Chưa đặt mục tiêu";
function bonSoTien(t) {
  return h("div", { class: "bon-so-bc" }, oSoBc("Mục tiêu", tienBc(t.muc_tieu), t.muc_tieu ? null : "Đặt ở tab Mục tiêu doanh số", "var(--day-7)"),
    oSoBc("Doanh số", tienBc(t.doanh_so), "Trước chiết khấu", "var(--day-1)"), oSoBc("Doanh thu", tienBc(t.doanh_thu), ptDat(t.doanh_thu, t.muc_tieu), "var(--day-3)"),
    oSoBc("Đã thu", tienBc(t.da_thu), `${soVn(t.don)} đơn`, "var(--day-2)"));
}
function bangTongHop(d) {
  return h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
    h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), d.cot.map(([, t]) => h("th", { class: "so" }, t)))),
    h("tbody", {}, d.dong.length ? d.dong.map((x) => h("tr", {}, h("td", {}, h("b", {}, x.ten), h("div", { class: "nho" }, x.phong)),
      d.cot.map(([c]) => h("td", { class: "so" }, ["doanh_thu", "da_thu"].includes(c) ? tienBc(x[c]) : soVn(x[c])))))
      : h("tr", {}, h("td", { colspan: 10, class: "trong" }, "Không có nhân viên."))),
    d.dong.length > 1 ? h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng")), d.cot.map(([c]) => { const v = d.dong.reduce((a, x) => a + x[c], 0);
      return h("td", { class: "so" }, h("b", {}, ["doanh_thu", "da_thu"].includes(c) ? tienBc(v) : soVn(v))); }))) : null),
    h("p", { class: "nho", style: "padding:0 12px" }, "Tìm mới = khách người đó tạo trong kỳ · Ghi chú / Cuộc gọi = trao đổi người đó ghi trong kỳ · Công việc = việc người đó làm có hạn trong kỳ (không tính việc huỷ) · KH phụ trách = hiện tại."));
}
function veKhachMoiNv(d) {
  return [h("div", { class: "bon-so-bc" }, oSoBc("Tổng số khách mới", soVn(d.tong), null, "var(--day-1)")),
    h("div", { class: "luoi-bc" }, khoiBc("Khách tạo mới theo nguồn", bdThanh(d.theo_nguon, soVn)),
      khoiBc("Số lượng khách tạo mới", bdDuong(d.theo_ngay.nhan, [{ ten: "Khách mới", gt: d.theo_ngay.gt }], soVn, 200, 0.5)))];
}

BC_TRANG["phong-ban"] = async function () {
  const L = locBc("phong_ban", { kieu: "tong_quan" });
  const d = await thu(() => api("GET", "/api/bao-cao/phong-ban?" + qsBc(L)));
  const doi = () => chay();
  const loc = h("div", { class: "thanh-loc loc-bc" },
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Phòng ban"), chonBc(L, "phong_ban_id", "Phòng ban", d.lua_chon.phong_ban.map((x) => [x.id, x.ten]), "Tất cả (trong phạm vi được xem)", doi)),
    chonKyBc(L, "tg", "Thời gian", doi), h("span", { style: "flex:1" }), nutTaiBc("phong-ban", L, d.tai_duoc));
  let noi;
  if (d.kieu === "tong_quan") {
    const nv = d.nhan_vien;
    noi = [bonSoTien(d.tong),
      khoiBc("Biến động doanh số theo nhân viên", nv.length ? bdCot(nv.map((x) => x.ten), [{ ten: "Mục tiêu", gt: nv.map((x) => x.muc_tieu), mau: "var(--day-7)" },
        { ten: "Doanh số", gt: nv.map((x) => x.doanh_so), mau: "var(--day-1)" }, { ten: "Doanh thu", gt: nv.map((x) => x.doanh_thu), mau: "var(--day-3)" },
        { ten: "Đã thu", gt: nv.map((x) => x.da_thu), mau: "var(--day-2)" }], tienBc, 240) : h("div", { class: "trong nho" }, "Không có nhân viên.")),
      h("div", { style: "height:12px" }),
      d.so_sanh ? khoiBc("So sánh doanh thu theo ngày: kỳ này và kỳ trước", bdDuong(d.so_sanh.nhan, [{ ten: "Kỳ này", gt: d.so_sanh.ky_nay }, { ten: "Kỳ trước (cùng số ngày)", gt: d.so_sanh.ky_truoc }], tienBc, 220)) : null,
      h("div", { style: "height:12px" }),
      h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
        h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), ["Mục tiêu", "Doanh số", "Doanh thu", "% đạt", "Đã thu", "Số đơn"].map((t) => h("th", { class: "so" }, t)))),
        h("tbody", {}, nv.map((x) => h("tr", {}, h("td", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); const N = locBc("nhan_vien", { kieu: "tong_quan" }); N.nguoi_id = x.id; N.tg = L.tg; N.tg_tu = L.tg_tu; N.tg_den = L.tg_den; dieuHuong("#/bao-cao/nhan-vien"); } }, x.ten)),
          h("td", { class: "so" }, tienBc(x.muc_tieu)), h("td", { class: "so" }, tienBc(x.doanh_so)), h("td", { class: "so" }, tienBc(x.doanh_thu)),
          h("td", { class: "so" + (x.muc_tieu && x.doanh_thu >= x.muc_tieu ? " chu-xanh" : "") }, x.muc_tieu ? ptBc(x.doanh_thu, x.muc_tieu) + "%" : "—"),
          h("td", { class: "so" }, tienBc(x.da_thu)), h("td", { class: "so" }, soVn(x.don))))),
        h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng")), [d.tong.muc_tieu, d.tong.doanh_so, d.tong.doanh_thu].map((v) => h("td", { class: "so" }, h("b", {}, tienBc(v)))),
          h("td", { class: "so" }, d.tong.muc_tieu ? ptBc(d.tong.doanh_thu, d.tong.muc_tieu) + "%" : "—"), h("td", { class: "so" }, h("b", {}, tienBc(d.tong.da_thu))), h("td", { class: "so" }, soVn(d.tong.don))))))];
  } else if (d.kieu === "tong_hop") noi = [bangTongHop(d)];
  else noi = veKhachMoiNv(d);
  khung("bao_cao", "Báo cáo", tabBc("phong-ban"), [nutKieuBc(L, KIEU_PB), loc, dongKy(d, "Kỳ báo cáo:"), ...noi]);
};

BC_TRANG["nhan-vien"] = async function () {
  const L = locBc("nhan_vien", { kieu: "tong_quan" });
  const d = await thu(() => api("GET", "/api/bao-cao/nhan-vien?" + qsBc(L)));
  const doi = () => chay();
  const chonNv = h("select", { "aria-label": "Nhân viên" }, d.lua_chon.nguoi.map((x) => h("option", { value: x.id, selected: x.id === d.nguoi_id }, x.ten + (x.bo_phan ? " — " + x.bo_phan : "") + (x.dang_dung ? "" : " (đã nghỉ)"))));
  chonNv.onchange = () => { L.nguoi_id = chonNv.value; chay(); };
  const loc = h("div", { class: "thanh-loc loc-bc" }, h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nhân viên"), chonNv),
    chonKyBc(L, "tg", "Thời gian", doi), h("span", { style: "flex:1" }), nutTaiBc("nhan-vien", L, d.tai_duoc));
  let noi;
  if (d.kieu === "tong_quan") {
    const t = d.thang;
    noi = [bonSoTien(d.tong), khoiBc(`Mục tiêu và doanh thu từng tháng — năm ${t.nam}`,
      bdCot([...Array(12).keys()].map((i) => "T" + (i + 1)), [{ ten: "Mục tiêu", gt: t.muc_tieu, mau: "var(--day-7)" }, { ten: "Doanh thu", gt: t.doanh_thu, mau: "var(--day-3)" }], tienBc, 220))];
  } else if (d.kieu === "cong_viec") {
    const bangViec = (x) => x.viec.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-bc" },
      h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Công việc thực hiện"), h("th", {}, "Khách hàng"), h("th", {}, "Hạn"), h("th", {}, "Trạng thái"))),
      h("tbody", {}, x.viec.map((v, i) => h("tr", {}, h("td", { class: "nho" }, i + 1), h("td", {}, h("a", { href: "#/cong-viec/" + v.id }, v.ten), h("div", { class: "nho" }, v.ma)),
        h("td", {}, v.khach.length ? v.khach.map((k, j) => [j ? ", " : "", h("a", { href: "#/khach/" + k.id }, k.ten)]) : "—"),
        h("td", { class: v.cham ? "chu-do" : "" }, ngayGio(v.ket_thuc)), h("td", {}, v.ten_tt + (v.cham ? " · chậm tiến độ" : ""))))))) : h("div", { class: "trong nho" }, "Không có việc.");
    const tieuDe = (ten, x) => `${ten} — ${soVn(x.so)} việc` + (x.pt === null ? "" : ` · Đã hoàn thành ${x.pt.toLocaleString("vi-VN")}%`);
    noi = [h("p", { class: "nho", style: "margin:0 0 10px" }, "Kế hoạch = việc đã tạo TRƯỚC ngày đầu kỳ và có hạn trong kỳ. Phát sinh = việc tạo trong kỳ. % hoàn thành không tính việc huỷ."),
      khoiBc(tieuDe(`Kế hoạch làm việc tạo trước ngày ${ngayVn(d.tu)}`, d.ke_hoach), bangViec(d.ke_hoach)), h("div", { style: "height:12px" }),
      khoiBc(tieuDe("Phát sinh trong kỳ", d.phat_sinh), bangViec(d.phat_sinh)), h("div", { style: "height:12px" }),
      khoiBc(`Khách được chăm sóc trong kỳ (có ghi chú / cuộc gọi): ${soVn(d.cham_soc.so)} khách — theo mối quan hệ`, bdThanh(d.cham_soc.theo_mqh, soVn))];
  } else if (d.kieu === "tong_hop") noi = [bangTongHop(d)];
  else noi = veKhachMoiNv(d);
  khung("bao_cao", "Báo cáo", tabBc("nhan-vien"), [nutKieuBc(L, KIEU_NV), loc, dongKy(d, `${d.ten} · kỳ báo cáo:`), ...noi]);
};

// ================================================================ 5D. Báo cáo Công việc · Sản phẩm · Chiến dịch
const KIEU_CV_BC = [["tong_quan", "Tổng quan công việc"], ["trang_thai", "Theo trạng thái"], ["khoi_luong", "Theo khối lượng"]];
const TEN_LOAI_CV = { xong: "Hoàn thành", xong_cham: "Hoàn thành chậm", cham: "Chậm tiến độ", dang_lam: "Đang thực hiện", cho_xac_nhan: "Chờ xác nhận", huy: "Huỷ" };
function locNguoiPhong(L, d, doi) {  // ô Phòng ban + Nhân viên (theo phạm vi được xem)
  return [h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Phòng ban"), chonBc(L, "phong_ban_id", "Phòng ban", d.lua_chon.phong_ban.map((x) => [x.id, x.ten]), "Tất cả", doi)),
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Nhân viên"), chonBc(L, "nguoi_id", "Nhân viên", d.lua_chon.nguoi.map((x) => [x.id, x.ten + (x.dang_dung ? "" : " (đã nghỉ)")]), "Tất cả", doi))];
}
function chonNamBc(L, doi) {
  const nam = new Date().getFullYear(), sel = h("select", { "aria-label": "Năm" }, [nam + 1, nam, nam - 1, nam - 2, nam - 3].map((y) => h("option", { value: y, selected: String(L.nam || nam) === String(y) }, "Năm " + y)));
  sel.onchange = () => { L.nam = sel.value; doi(); };
  return h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Năm"), sel);
}

BC_TRANG["cong-viec"] = async function () {
  const L = locBc("cong_viec", { kieu: "tong_quan" });
  const d = await thu(() => api("GET", "/api/bao-cao/cong-viec?" + qsBc(L)));
  const doi = () => chay();
  const loc = h("div", { class: "thanh-loc loc-bc" }, ...locNguoiPhong(L, d, doi),
    d.kieu === "khoi_luong" ? chonNamBc(L, doi) : chonKyBc(L, "tg", "Hạn hoàn thành", doi), h("span", { style: "flex:1" }), nutTaiBc("cong-viec", L, d.tai_duoc));
  let noi;
  if (d.kieu === "tong_quan") {
    const l = d.loai, mau = { xong: "var(--day-3)", xong_cham: "var(--day-6)", cham: "var(--day-2)", dang_lam: "var(--day-1)", cho_xac_nhan: "var(--day-5)", huy: "var(--day-8)" };
    noi = [h("div", { class: "bon-so-bc" }, oSoBc("Tổng số việc", soVn(d.tong), `Chưa ai làm (Mới giao): ${soVn(d.chua_ai_lam)}`, "var(--day-1)"),
      oSoBc("Đã hoàn thành", soVn(l.xong + l.xong_cham), `Trong đó chậm: ${soVn(l.xong_cham)}`, "var(--day-3)"),
      oSoBc("Chậm tiến độ", soVn(l.cham), "Quá hạn, chưa xong", "var(--day-2)"), oSoBc("Đang thực hiện", soVn(l.dang_lam + l.cho_xac_nhan), `Chờ xác nhận: ${soVn(l.cho_xac_nhan)}`, "var(--day-5)")),
      h("div", { class: "luoi-bc" }, khoiBc("Việc theo trạng thái", bdThanh(Object.keys(TEN_LOAI_CV).map((k) => ({ ten: TEN_LOAI_CV[k], gt: l[k], mau: mau[k] })), soVn)),
        khoiBc("Việc theo mức độ", bdThanh(d.muc_do.map((x) => ({ ten: x.ten, gt: x.gt })), soVn))),
      h("div", { style: "height:12px" }),
      khoiBc("Theo phòng ban", d.phong_ban.length ? h("div", { class: "bang-cuon" }, h("table", { class: "bang bang-bc" },
        h("thead", {}, h("tr", {}, h("th", {}, "Phòng ban"), ["Số việc", "Đã xong", "% xong", "Chậm tiến độ", "Sao trung bình"].map((t) => h("th", { class: "so" }, t)))),
        h("tbody", {}, d.phong_ban.map((x) => h("tr", {}, h("td", {}, x.ten), h("td", { class: "so" }, soVn(x.so)), h("td", { class: "so" }, soVn(x.xong)),
          h("td", { class: "so" }, x.pt_xong.toLocaleString("vi-VN") + "%"), h("td", { class: "so" + (x.cham ? " chu-do" : "") }, soVn(x.cham)),
          h("td", { class: "so" }, x.sao_tb === null ? "—" : "★ " + x.sao_tb.toLocaleString("vi-VN"))))))) : h("div", { class: "trong nho" }, "Không có việc."))];
  } else if (d.kieu === "trang_thai") {
    noi = [h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
      h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), h("th", { class: "so" }, "Tổng"), d.cot.map(([, t]) => h("th", { class: "so" }, t)))),
      h("tbody", {}, d.dong.length ? d.dong.map((x) => h("tr", {}, h("td", {}, h("b", {}, x.ten), h("div", { class: "nho" }, x.phong)), h("td", { class: "so" }, h("b", {}, soVn(x.tong))),
        d.cot.map(([c]) => h("td", { class: "so" + (c === "cham" && x[c] ? " chu-do" : "") }, x[c] ? soVn(x[c]) : h("span", { class: "nho" }, "0")))))
        : h("tr", {}, h("td", { colspan: 13, class: "trong" }, "Không có việc."))),
      d.dong.length > 1 ? h("tfoot", {}, h("tr", {}, h("td", {}, h("b", {}, "Tổng")), h("td", { class: "so" }, h("b", {}, soVn(d.dong.reduce((a, x) => a + x.tong, 0)))),
        d.cot.map(([c]) => h("td", { class: "so" }, h("b", {}, soVn(d.dong.reduce((a, x) => a + x[c], 0))))))) : null),
      h("p", { class: "nho", style: "padding:0 12px" }, "Mỗi việc nằm ở đúng 1 cột trạng thái (Hoàn thành chậm = xong sau hạn; Chậm tiến độ = quá hạn chưa xong). Cột sao đếm việc được chấm sao. Tổng không cộng cột sao."))];
  } else {
    const nhan = [...Array(12).keys()].map((i) => "T" + (i + 1));
    noi = [khoiBc(`Số việc theo tháng (hạn hoàn thành) — năm ${d.nam}`, bdCot(nhan, [{ ten: "Số việc", gt: d.tong_thang }], soVn, 200)), h("div", { style: "height:12px" }),
      h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
        h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), nhan.map((t) => h("th", { class: "so" }, t)), h("th", { class: "so" }, "Cả năm"))),
        h("tbody", {}, d.dong.length ? d.dong.map((x) => h("tr", {}, h("td", {}, h("b", {}, x.ten), h("div", { class: "nho" }, x.phong)),
          x.thang.map((v) => h("td", { class: "so" }, v ? soVn(v) : h("span", { class: "nho" }, "·"))), h("td", { class: "so" }, h("b", {}, soVn(x.tong)))))
          : h("tr", {}, h("td", { colspan: 14, class: "trong" }, "Không có việc."))),
        h("p", { class: "nho", style: "padding:0 12px" }, "Không tính việc huỷ.")))];
  }
  khung("bao_cao", "Báo cáo", tabBc("cong-viec"), [nutKieuBc(L, KIEU_CV_BC), loc, d.kieu === "khoi_luong" ? null : dongKy(d, "Việc có hạn"), ...noi]);
};

BC_TRANG["san-pham"] = async function () {
  const L = locBc("san_pham", {});
  const d = await thu(() => api("GET", "/api/bao-cao/san-pham?" + qsBc(L)));
  const doi = () => chay(), lc = d.lua_chon;
  const o = (nhan, khoa, ds) => h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, nhan), chonBc(L, khoa, nhan, ds, "Tất cả", doi));
  const loc = h("div", { class: "thanh-loc loc-bc" }, chonKyBc(L, "tg", "Thời gian", doi),
    o("Sản phẩm", "san_pham_id", lc.san_pham.map((x) => [x.id, `${x.ma} — ${x.ten}`])), o("Nhóm sản phẩm", "nhom_sp_id", lc.nhom_sp.map((x) => [x.id, x.ten])),
    o("Nguồn đơn", "nguon_don_id", lc.nguon_don.map((x) => [x.id, x.ten])), o("Nguồn khách", "nguon_id", lc.nguon_khach.map((x) => [x.id, x.ten])),
    o("Nhóm khách", "nhom_id", lc.nhom_khach.map((x) => [x.id, x.ten])), o("Phòng ban", "phong_ban_id", lc.phong_ban.map((x) => [x.id, x.ten])),
    h("span", { style: "flex:1" }), nutTaiBc("san-pham", L, d.tai_duoc));
  const t = d.tong;
  const bangBd = (ten, ds) => khoiBc(ten, ds.length ? h("table", { class: "bang bang-bc" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", { class: "so" }, "Kỳ này"), h("th", { class: "so" }, "Kỳ trước"), h("th", { class: "so" }, "Thay đổi"))),
    h("tbody", {}, ds.map((x) => h("tr", {}, h("td", {}, x.ten), h("td", { class: "so" }, tienBc(x.ky_nay)), h("td", { class: "so" }, tienBc(x.ky_truoc)),
      h("td", { class: "so" + (x.doi === null ? "" : x.doi >= 0 ? " chu-xanh" : " chu-do") }, x.doi === null ? "mới" : (x.doi > 0 ? "▲ +" : x.doi < 0 ? "▼ " : "") + x.doi.toLocaleString("vi-VN") + "%")))))
    : h("div", { class: "trong nho" }, "Chưa có số liệu."));
  const noi = [h("div", { class: "bon-so-bc" }, oSoBc("Doanh số", tienBc(t.doanh_so), "SL × đơn giá (trước chiết khấu)", "var(--day-1)"),
      oSoBc("Doanh thu", tienBc(t.doanh_thu), "Thành tiền dòng (sau CK dòng, gồm VAT dòng)", "var(--day-3)"), oSoBc("Số đơn", soVn(t.so_don), `${soVn(t.so_dong)} dòng hàng`, "var(--day-5)")),
    h("div", { class: "luoi-bc" }, khoiBc("Top 5 bán chạy (số lượng)", bdThanh(d.top_ban_chay, soVn)), khoiBc("Top 5 doanh thu", bdThanh(d.top_doanh_thu, tienBc)),
      khoiBc("Top 5 nhóm sản phẩm (doanh thu)", bdThanh(d.top_nhom, tienBc))),
    d.bien_dong ? [h("div", { style: "height:12px" }), h("p", { class: "nho", style: "margin:0 0 6px" }, `Biến động doanh thu so kỳ trước (${ngayVn(d.ky_truoc.tu)} – ${ngayVn(d.ky_truoc.den)}), top 3 của kỳ này:`),
      h("div", { class: "luoi-bc" }, bangBd("Sản phẩm", d.bien_dong.san_pham), bangBd("Nhóm sản phẩm", d.bien_dong.nhom), bangBd("Tỉnh / thành của khách", d.bien_dong.tinh))] : null,
    h("div", { style: "height:12px" }),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
      h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Sản phẩm"), ["Số lượng", "Số đơn", "Chiết khấu dòng", "Doanh số", "Doanh thu", "Tỷ trọng"].map((x) => h("th", { class: "so" }, x)))),
      h("tbody", {}, d.bang.length ? d.bang.map((x, i) => h("tr", {}, h("td", { class: "nho" }, i + 1),
        h("td", {}, x.san_pham_id ? h("a", { href: "#/san-pham/" + x.san_pham_id }, x.ten) : x.ten, h("div", { class: "nho" }, (x.ma || "Gõ tay") + (x.don_vi ? " · " + x.don_vi : ""))),
        h("td", { class: "so" }, soVn(x.so_luong)), h("td", { class: "so" }, soVn(x.so_don)), h("td", { class: "so" }, tienBc(x.ck)), h("td", { class: "so" }, tienBc(x.doanh_so)),
        h("td", { class: "so" }, h("b", {}, tienBc(x.doanh_thu))), h("td", { class: "so" }, x.ty_trong.toLocaleString("vi-VN") + "%")))
        : h("tr", {}, h("td", { colspan: 8, class: "trong" }, "Không có sản phẩm bán trong kỳ."))),
      d.bang.length > 1 ? h("tfoot", {}, h("tr", {}, h("td", {}), h("td", {}, h("b", {}, "Tổng")), h("td", {}), h("td", { class: "so" }, soVn(t.so_don)),
        h("td", { class: "so" }, tienBc(d.bang.reduce((a, x) => a + x.ck, 0))), h("td", { class: "so" }, h("b", {}, tienBc(t.doanh_so))), h("td", { class: "so" }, h("b", {}, tienBc(t.doanh_thu))), h("td", { class: "so" }, "100%"))) : null),
      h("p", { class: "nho", style: "padding:0 12px" }, "Chiết khấu cả đơn, phí vận chuyển / lắp đặt không chia vào từng sản phẩm. Chưa có hàng trả lại."))];
  khung("bao_cao", "Báo cáo", tabBc("san-pham"), [loc, dongKy(d, "Đơn đặt"), ...noi.flat()]);
};

BC_TRANG["chien-dich"] = async function () {
  const L = locBc("chien_dich", { tg: "moi_luc" });
  const d = await thu(() => api("GET", "/api/bao-cao/chien-dich?" + qsBc(L)));
  const doi = () => chay();
  const loc = h("div", { class: "thanh-loc loc-bc" },
    h("label", { class: "o-loc-bc" }, h("span", { class: "nho" }, "Chiến dịch"), (() => {
      const s = h("select", { "aria-label": "Chiến dịch" }, d.lua_chon.chien_dich.map((x) => h("option", { value: x.id, selected: x.id === d.chien_dich_id }, `${x.ma} — ${x.ten}`)));
      s.onchange = () => { L.chien_dich_id = s.value; chay(); }; return s; })()),
    ...locNguoiPhong(L, d, doi), chonKyBc(L, "tg", "Thời gian tạo cơ hội", doi, "Mọi lúc"), h("span", { style: "flex:1" }), d.chien_dich_id ? nutTaiBc("chien-dich", L, d.tai_duoc) : null);
  if (!d.chien_dich_id) return khung("bao_cao", "Báo cáo", tabBc("chien-dich"), [h("div", { class: "the trong" }, "Chưa có chiến dịch nào.")]);
  const k = d.ket_qua;
  const noi = [h("div", { class: "bon-so-bc" }, oSoBc("Cơ hội", soVn(d.tong_co_hoi), null, "var(--day-1)"), oSoBc("Đang mở", soVn(k.mo), null, "var(--day-5)"),
      oSoBc("Thành công", soVn(k.thanh_cong), d.tong_co_hoi ? ptBc(k.thanh_cong, d.tong_co_hoi) + "%" : null, "var(--day-3)"),
      oSoBc("Thất bại", soVn(k.that_bai), d.tong_co_hoi ? ptBc(k.that_bai, d.tong_co_hoi) + "%" : null, "var(--day-2)"),
      oSoBc("Doanh thu", tienBc(d.doanh_thu), `${soVn(d.so_don)} đơn gắn chiến dịch`, "var(--day-7)")),
    h("div", { class: "luoi-bc" }, khoiBc("Cơ hội đang mở theo bước", bdThanh(d.buoc.map((x) => ({ ten: x.ten, gt: x.so, phu: x.pt + "% cơ hội đang mở" })), soVn)),
      khoiBc("Doanh thu theo ngày", bdDuong(d.theo_ngay.nhan, [{ ten: "Doanh thu", gt: d.theo_ngay.gt }], tienBc, 200, 0.5))),
    h("div", { style: "height:12px" }),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
      h("thead", {}, h("tr", {}, h("th", {}, "Nhân viên"), ["Doanh thu", "Số đơn", "Cơ hội nhận", "Đang mở", "Thành công", "Thất bại", "% thành công"].map((x) => h("th", { class: "so" }, x)))),
      h("tbody", {}, d.nhan_vien.length ? d.nhan_vien.map((x) => h("tr", {}, h("td", {}, x.ten), h("td", { class: "so" }, h("b", {}, tienBc(x.doanh_thu))), h("td", { class: "so" }, soVn(x.don)),
        h("td", { class: "so" }, soVn(x.nhan)), h("td", { class: "so" }, soVn(x.dang_mo)), h("td", { class: "so chu-xanh" }, soVn(x.thanh_cong)), h("td", { class: "so" + (x.that_bai ? " chu-do" : "") }, soVn(x.that_bai)),
        h("td", { class: "so" }, x.nhan ? x.pt_thanh_cong.toLocaleString("vi-VN") + "%" : "—")))
        : h("tr", {}, h("td", { colspan: 8, class: "trong" }, "Chưa có cơ hội.")))),
      h("p", { class: "nho", style: "padding:0 12px" }, "Cơ hội tính cho người phụ trách; doanh thu = đơn Đã duyệt / Hoàn thành gắn chiến dịch, tính cho người thực hiện đơn."))];
  khung("bao_cao", "Báo cáo", tabBc("chien-dich"), [loc, h("p", { class: "nho", style: "margin:0 0 10px" }, `${d.ma} — ${d.ten} · cơ hội tạo ${d.tu ? "từ " + ngayVn(d.tu) + " đến " + ngayVn(d.den) : "mọi lúc"}.`), ...noi]);
};

// ================================================================ 5E. Trang chủ + Người bán hàng xuất sắc
const thangVn = (m) => m ? `tháng ${+m.slice(5)}/${m.slice(0, 4)}` : "";
function baMocTien(ten, x, mt) {  // 3 mốc: tháng này · cao nhất năm · kỷ lục
  return h("div", { class: "ba-moc" }, h("h3", {}, ten),
    h("div", { class: "moc" }, h("span", { class: "nho" }, "Tháng này"), h("b", {}, tienBc(x.thang_nay)),
      mt ? h("span", { class: "nho" + (x.thang_nay >= mt ? " chu-xanh" : "") }, `${ptBc(x.thang_nay, mt).toLocaleString("vi-VN")}% mục tiêu ${tienGon(mt)}`) : null),
    h("div", { class: "moc" }, h("span", { class: "nho" }, "Tháng cao nhất năm"), h("b", {}, x.cao_nhat_nam ? tienBc(x.cao_nhat_nam.gt) : "—"), x.cao_nhat_nam ? h("span", { class: "nho" }, thangVn(x.cao_nhat_nam.thang)) : null),
    h("div", { class: "moc" }, h("span", { class: "nho" }, "Kỷ lục"), h("b", {}, x.ky_luc ? tienBc(x.ky_luc.gt) : "—"), x.ky_luc ? h("span", { class: "nho" }, thangVn(x.ky_luc.thang)) : null));
}

async function trangChu() {
  const d = await thu(() => api("GET", "/api/trang-chu"));
  const n = d.nhanh;
  const nut = (hien, chu, link) => hien ? h("a", { class: "nut", href: link }, chu) : null;
  const trai = h("div", { class: "cot-tc" },
    h("section", { class: "the the-chao" }, h("div", { class: "nho" }, new Date().toLocaleDateString("vi-VN", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric" })),
      h("h2", {}, `${d.chao}, ${d.ten}!`)),
    h("section", { class: "the khoi-bc" }, h("h3", {}, "Truy cập nhanh"), h("div", { class: "nhanh-tc" },
      nut(n.tao_viec, "+ Tạo công việc", "#/cong-viec/them"), nut(n.them_khach, "+ Thêm khách hàng", "#/khach/them"),
      nut(n.tao_don, "+ Tạo đơn hàng", "#/don-hang/them"), nut(n.muc_tieu, "◎ Mục tiêu của tôi", "#/bao-cao/muc-tieu"))));
  const dsTc = (tieuDe, so, ds, dong, link, rong) => h("section", { class: "the khoi-bc" },
    h("h3", {}, tieuDe, " ", h("span", { class: "dem-tc" }, soVn(so))),
    ds.length ? h("ul", { class: "ds-tc" }, ds.map(dong)) : h("div", { class: "trong nho" }, rong),
    so > ds.length && link ? h("a", { href: link, class: "nho" }, `Xem tất cả ${soVn(so)} →`) : link && ds.length ? h("a", { href: link, class: "nho" }, "Mở danh sách →") : null);
  const giua = h("div", { class: "cot-tc" },
    dsTc("Việc hôm nay và quá hạn", d.viec.so, d.viec.ds, (v) => h("li", {}, h("a", { href: "#/cong-viec/" + v.id }, v.ten),
      h("span", { class: "nho" + (v.qua_han ? " chu-do" : "") }, (v.qua_han ? "Quá hạn · " : "Hạn ") + ngayGio(v.ket_thuc))), "#/cong-viec", "Không có việc nào hôm nay. 🎉"),
    dsTc("Khách \"Đừng quên\"", d.dung_quen.so, d.dung_quen.ds, (k) => h("li", {}, h("a", { href: "#/khach/" + k.id }, k.ten),
      h("span", { class: "nho" }, `${k.giai_doan ? k.giai_doan + " · " : ""}${soVn(k.so_ngay)} ngày chưa liên hệ`)),
      null, "Không có khách quá hạn liên hệ."),
    dsTc("Khách mới được chia (7 ngày)", d.khach_chia.so, d.khach_chia.ds, (k) => h("li", {}, h("a", { href: "#/khach/" + k.id }, k.ten),
      h("span", { class: "nho" }, ngayGio(k.luc))), null, "Chưa có khách mới được chia."));
  const phai = h("div", { class: "cot-tc" }, d.doanh_thu ? h("section", { class: "the khoi-bc" }, baMocTien("Doanh thu của tôi", d.doanh_thu, d.doanh_thu.muc_tieu),
    d.doanh_thu.muc_tieu ? h("div", { class: "thanh-mt", title: "% mục tiêu tháng này" }, h("i", { style: `width:${Math.min(100, d.doanh_thu.pt)}%` })) : h("p", { class: "nho" }, "Chưa đặt mục tiêu tháng này."),
    nut(true, "Xem xếp hạng →", "#/xep-hang")) : null);
  khung("trang_chu", "Trang chủ", [], h("div", { class: "luoi-tc" }, trai, giua, phai));
}

async function trangXepHang() {
  const L = locBc("xep_hang", {});
  const d = await thu(() => api("GET", "/api/ban-hang/xep-hang?" + qsBc(L)));
  const huy = ["🥇", "🥈", "🥉"];
  const noi = [h("div", { class: "thanh-loc loc-bc" }, chonKyBc(L, "tg", "Thời gian", () => chay()), h("span", { class: "nho" }, `Đơn đặt ${d.tu ? "từ " + ngayVn(d.tu) + " đến " + ngayVn(d.den) : "mọi lúc"} · đơn Đã duyệt / Hoàn thành.`)),
    h("div", { class: "luoi-bc" }, h("section", { class: "the khoi-bc" }, baMocTien("Doanh thu của tôi" + (d.toi.hang ? ` · hạng ${d.toi.hang}` : ""), d.toi)),
      h("section", { class: "the khoi-bc" }, baMocTien("Doanh thu công ty", d.cong_ty))),
    h("div", { class: "top-3" }, d.top.length ? d.top.map((x, i) => h("div", { class: "the o-top" }, h("span", { class: "huy" }, huy[i]), h("b", {}, x.ten),
      h("span", { class: "tien-top" }, tienBc(x.doanh_thu)), h("span", { class: "nho" }, `${soVn(x.don)} đơn · đã thu ${tienGon(x.da_thu)}`)))
      : h("div", { class: "the trong" }, "Chưa có đơn trong kỳ.")),
    khoiBc("Doanh thu công ty theo ngày", bdDuong(d.theo_ngay.nhan, [{ ten: "Doanh thu", gt: d.theo_ngay.gt }], tienBc, 200)),
    h("div", { style: "height:12px" }),
    h("div", { class: "the bang-cuon" }, h("table", { class: "bang bang-bc" },
      h("thead", {}, h("tr", {}, h("th", {}, "Hạng"), h("th", {}, "Nhân viên"), ["Doanh số", "Doanh thu", "Đã thu", "Số đơn"].map((t) => h("th", { class: "so" }, t)))),
      h("tbody", {}, d.bang.map((x) => h("tr", { class: x.id === S.toi.id ? "dong-toi" : "" }, h("td", {}, x.hang <= 3 ? huy[x.hang - 1] : x.hang), h("td", {}, x.id ? x.ten : h("i", {}, x.ten)),
        h("td", { class: "so" }, tienBc(x.doanh_so)), h("td", { class: "so" }, h("b", {}, tienBc(x.doanh_thu))), h("td", { class: "so" }, tienBc(x.da_thu)), h("td", { class: "so" }, soVn(x.don))))),
      d.bang.length > 1 ? h("tfoot", {}, h("tr", {}, h("td", {}), h("td", {}, h("b", {}, "Tổng")), ["doanh_so", "doanh_thu", "da_thu"].map((k) => h("td", { class: "so" }, h("b", {}, tienBc(d.tong[k])))),
        h("td", { class: "so" }, soVn(d.tong.don)))) : null),
      h("p", { class: "nho", style: "padding:0 12px" }, "Doanh số = SL × đơn giá (trước chiết khấu); doanh thu = tổng cộng đơn; đã thu = phiếu thu có ngày thu trong kỳ. \"Hệ thống\" = đơn không có người thực hiện."))];
  khung("ban", "Bán hàng", tabBan("xep_hang"), noi);
}

// ================================================================ 5F. Thông báo (chuông)
const TAB_TB = [["quan_trong", "Quan trọng"], ["khach", "Khách hàng"], ["cong_viec", "Công việc"], ["ban_hang", "Bán hàng"], ["tat_ca", "Tất cả"]];
const TEN_NHOM_TB = { khach: "KHÁCH HÀNG", cong_viec: "CÔNG VIỆC", ban_hang: "BÁN HÀNG" };
let demTb = null, henTb = null;
function nutChuong() {
  const so = h("span", { class: "so-chuong", style: demTb ? "" : "display:none" }, demTb > 99 ? "99+" : String(demTb || ""));
  const nut = h("button", { class: "nut nut-chuong", title: "Thông báo", "aria-label": "Thông báo", onclick: () => moBangTb() }, "🔔", so);
  const cap = (n) => { demTb = n; so.textContent = n > 99 ? "99+" : String(n); so.style.display = n ? "" : "none"; };
  api("GET", "/api/thong-bao/dem").then((r) => cap(r.chua_doc)).catch(() => {});
  if (!henTb) henTb = setInterval(() => { const b = document.querySelector(".nut-chuong .so-chuong"); if (!b || document.hidden) return;
    api("GET", "/api/thong-bao/dem").then((r) => { demTb = r.chua_doc; b.textContent = r.chua_doc > 99 ? "99+" : String(r.chua_doc); b.style.display = r.chua_doc ? "" : "none"; }).catch(() => {}); }, 60000);
  return nut;
}
function dongTb(x, xong) {  // 1 dòng thông báo
  const mo = async (e) => { e.preventDefault(); if (!x.da_doc) await api("POST", "/api/thong-bao/doc", { ids: [x.id] }).catch(() => {}); if (xong) xong(); dieuHuong(x.link); };
  return h("li", { class: "dong-tb" + (x.da_doc ? "" : " chua-doc") },
    h("a", { href: x.link, onclick: mo },
      h("div", {}, h("b", { class: "loai-tb" }, (TEN_NHOM_TB[x.nhom] || "") + ": "), h("span", {}, x.tieu_de), x.so > 1 && !x.tieu_de.startsWith(String(x.so)) ? h("span", { class: "nho" }, ` (${x.so} lần)`) : null),
      x.noi_dung ? h("div", { class: "nho noi-tb" }, x.noi_dung) : null,
      h("div", { class: "nho" }, ngayGio(x.luc) + (x.tu ? " · " + x.tu : ""))),
    x.da_doc ? null : h("button", { class: "nut-doc", title: "Đánh dấu đã đọc", "aria-label": "Đánh dấu đã đọc", onclick: async (e) => {
      e.stopPropagation(); await api("POST", "/api/thong-bao/doc", { ids: [x.id] }); x.da_doc = true; e.target.closest("li").classList.remove("chua-doc"); e.target.remove();
      demTb = Math.max(0, (demTb || 1) - 1); const b = document.querySelector(".nut-chuong .so-chuong"); if (b) { b.textContent = demTb; b.style.display = demTb ? "" : "none"; } } }, "✓"));
}
async function moBangTb(tab) {
  document.querySelector(".bang-tb")?.remove();
  tab = tab || "tat_ca";
  const d = await thu(() => api("GET", "/api/thong-bao?" + new URLSearchParams({ tab, so_dong: 30 })));
  const dong = () => { bang.remove(); nen.remove(); };
  const nen = h("div", { class: "nen-tb", onclick: dong });
  const bang = h("aside", { class: "bang-tb", role: "dialog", "aria-label": "Thông báo" },
    h("div", { class: "dau-tb" }, h("b", {}, "Thông báo"), h("span", { style: "flex:1" }),
      h("button", { class: "nut", onclick: async () => { await api("POST", "/api/thong-bao/doc", { tab }); dong(); demTb = null; chay(); } }, "Đọc tất cả"),
      h("button", { class: "nut", "aria-label": "Đóng", onclick: dong }, "✕")),
    h("div", { class: "tab-tb", role: "tablist" }, TAB_TB.map(([m, t]) => h("button", { class: m === tab ? "dang" : "", role: "tab", onclick: () => { dong(); moBangTb(m); } },
      t, d.chua_doc[m] ? h("span", { class: "dem-tc" }, d.chua_doc[m]) : null))),
    d.ds.length ? h("ul", { class: "ds-tb" }, d.ds.map((x) => dongTb(x, dong))) : h("div", { class: "trong nho" }, "Không có thông báo."),
    h("a", { class: "xem-het-tb", href: "#/thong-bao", onclick: dong }, "Xem danh sách thông báo →"));
  document.body.append(nen, bang);
}
async function trangThongBao() {
  const L = locBc("thong_bao", { tab: "tat_ca", chua_doc: "", trang: 1 });
  const [d, cd] = await Promise.all([thu(() => api("GET", "/api/thong-bao?" + new URLSearchParams({ tab: L.tab, chua_doc: L.chua_doc ? "true" : "false", trang: L.trang, so_dong: 50 }))),
    thu(() => api("GET", "/api/thong-bao/cai-dat"))]);
  const soTrang = Math.max(1, Math.ceil(d.tong / d.so_dong));
  const loc = h("div", { class: "thanh-loc loc-bc" },
    h("div", { class: "chip-gd kieu-bc" }, TAB_TB.map(([m, t]) => h("button", { class: L.tab === m ? "dang" : "", onclick: () => { L.tab = m; L.trang = 1; chay(); } }, t,
      d.chua_doc[m] ? h("span", { class: "dem-tc" }, d.chua_doc[m]) : null))),
    h("label", { class: "o-co" }, (() => { const c = h("input", { type: "checkbox", checked: !!L.chua_doc }); c.onchange = () => { L.chua_doc = c.checked ? "1" : ""; L.trang = 1; chay(); }; return c; })(), " Chỉ chưa đọc"),
    h("span", { style: "flex:1" }), h("button", { class: "nut", onclick: async () => { await api("POST", "/api/thong-bao/doc", { tab: L.tab }); chay(); } }, "Đọc tất cả"));
  const caiDat = h("section", { class: "the khoi-bc" }, h("h3", {}, "Cài đặt thông báo của tôi"),
    h("p", { class: "nho", style: "margin:0 0 8px" }, "Bỏ tích loại không muốn nhận. Thông báo đã đọc quá 90 ngày tự xoá."),
    h("div", { class: "luoi-cd-tb" }, cd.loai.map((x) => h("label", { class: "o-co" }, h("input", { type: "checkbox", checked: x.bat, "data-ma": x.ma }), " " + x.ten))),
    h("button", { class: "nut chinh", onclick: async (e) => {
      const tat = [...e.target.closest("section").querySelectorAll("input[data-ma]")].filter((c) => !c.checked).map((c) => c.dataset.ma);
      await thu(() => api("PUT", "/api/thong-bao/cai-dat", { tat })); thongBao("Đã lưu cài đặt thông báo"); } }, "Lưu cài đặt"));
  khung("trang_chu", "Thông báo", [], [loc,
    h("div", { class: "the" }, d.ds.length ? h("ul", { class: "ds-tb" }, d.ds.map((x) => dongTb(x))) : h("div", { class: "trong" }, "Không có thông báo."),
      soTrang > 1 ? h("div", { class: "phan-trang", style: "padding:8px 12px" }, h("button", { class: "nut", disabled: L.trang <= 1, onclick: () => { L.trang--; chay(); } }, "‹ Trước"),
        h("span", { class: "nho" }, ` Trang ${L.trang} / ${soTrang} `), h("button", { class: "nut", disabled: L.trang >= soTrang, onclick: () => { L.trang++; chay(); } }, "Sau ›")) : null),
    h("div", { style: "height:12px" }), caiDat]);
}
