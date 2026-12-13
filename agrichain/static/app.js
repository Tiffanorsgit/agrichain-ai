const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const rs = n => "₹" + Math.round(n).toLocaleString("en-IN");
const sgn = (v, d = 1) => `${v >= 0 ? "+" : ""}${v.toFixed(d)}%`;
const store = {get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} }, del: k => { try { localStorage.removeItem(k); } catch {} }};
let ME = JSON.parse(store.get("agri_user") || "null");
let META = null, charts = {}, pickedRole = null, chatHistory = [], RID = 0;
const pref = {crop: store.get("agri_crop") || "Tomato", market: store.get("agri_mkt") || "Salem"};
// a market saved from an older dataset may no longer exist: fall back to one that does
function fixPref() { if (META && !META.markets.includes(pref.market)) { pref.market = META.markets.includes("Salem") ? "Salem" : META.markets[0]; savePref(); } }
const savePref = () => { store.set("agri_crop", pref.crop); store.set("agri_mkt", pref.market); };

/* ---------- icons (inline SVG, stroke style) ---------- */
const P = {
  leaf: '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10Z"/><path d="M2 21c0-3 1.9-5.4 5.1-6C9.5 14.5 12 13 13 12"/>',
  plant: '<path d="M7 20h10"/><path d="M10 20c5.5-2.5.8-6.4 3-10"/><path d="M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8z"/><path d="M14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z"/>',
  building: '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
  cart: '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2 2h2l2.7 12.4a2 2 0 0 0 2 1.6h9.7a2 2 0 0 0 2-1.6L22 7H5.1"/>',
  home: '<path d="M3 10l9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
  basket: '<path d="m15 11-1 9M19 11l-4-7M2 11h20M3.5 11l1.6 7.4a2 2 0 0 0 2 1.6h9.8a2 2 0 0 0 2-1.6l1.7-7.4M4.5 15.5h15M5 11l4-7M9 11l1 9"/>',
  store: '<path d="M3 9l1.5-5h15L21 9"/><path d="M4 9v11h16V9"/><path d="M9 20v-6h6v6"/><path d="M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  camera: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/><circle cx="12" cy="13" r="3"/>',
  thermo: '<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
  bars: '<path d="M3 3v18h18"/><path d="M18 17V9M13 17V5M8 17v-3"/>',
  bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a2 2 0 0 0 3.4 0"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5M21 12H9"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  coin: '<circle cx="12" cy="12" r="9"/><path d="M14.8 9A2 2 0 0 0 13 8h-2a2 2 0 0 0 0 4h2a2 2 0 0 1 0 4h-2a2 2 0 0 1-1.8-1M12 6v2m0 8v2"/>',
  trend: '<path d="M22 7l-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
  truck: '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2M15 18H9M19 18h2a1 1 0 0 0 1-1v-3.6a1 1 0 0 0-.2-.6l-3.5-4.4a1 1 0 0 0-.8-.4H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
  box: '<path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.3 7 12 12l8.7-5M12 22V12"/>',
  sparkle: '<path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/><path d="M19 3v4M17 5h4"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  alert: '<path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  up: '<path d="M7 17 17 7M8 7h9v9"/>',
  down: '<path d="M7 7l10 10M17 8v9H8"/>',
  qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3M21 14v.01M17 21h4v-4M14 21v-3"/>',
  pin: '<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  drop: '<path d="M12 2.7s7 7.3 7 12.3a7 7 0 0 1-14 0c0-5 7-12.3 7-12.3Z"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 16v-4M12 8h.01"/>',
  scale: '<path d="M12 3v18M5 7h14M3 13l2-6 2 6a2.8 2.8 0 0 1-4 0ZM17 13l2-6 2 6a2.8 2.8 0 0 1-4 0Z"/>',
};
const ic = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ""}</svg>`;
const paintIcons = (root = document) => root.querySelectorAll("[data-i]").forEach(e => { e.innerHTML = ic(e.dataset.i); e.removeAttribute("data-i"); });
paintIcons();
const CROP_C = {Tomato: "#f87171", Onion: "#a78bfa", Potato: "#fbbf24", Brinjal: "#60a5fa", Banana: "#5eead4"};
const cropBadge = c => `<span class="crop-ic" style="color:${CROP_C[c] || "#5eead4"};background:${(CROP_C[c] || "#5eead4")}1f">${esc(c.slice(0, 2))}</span>`;

/* ---------- api ---------- */
async function api(path, opts = {}) {
  const headers = opts.body instanceof FormData ? {} : {"Content-Type": "application/json"};
  if (ME) headers["X-User-Id"] = ME.id;
  const r = await fetch(path, {...opts, headers: {...headers, ...(opts.headers || {})}});
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && ME) { logout(); throw new Error("Session ended, log in again"); }
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : (data.detail?.[0]?.msg || "Request failed"));
  return data;
}
const post = (p, b) => api(p, {method: "POST", body: b instanceof FormData ? b : JSON.stringify(b)});
function toast(m, bad = false) {
  const t = $("#toast"); t.className = "toast" + (bad ? " bad" : "");
  t.innerHTML = `<span class="fi">${ic(bad ? "alert" : "check")}</span>${esc(m)}`;
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.add("hidden"), 3400);
}
const opts = (arr, sel) => arr.map(x => `<option ${x === sel ? "selected" : ""}>${esc(x)}</option>`).join("");
const busy = async (btn, fn) => { const h = btn.innerHTML; btn.disabled = true; btn.innerHTML = "Working..."; try { await fn(); } finally { btn.disabled = false; btn.innerHTML = h; } };
const empty = (icon, title, text) => `<div class="empty"><div class="fi">${ic(icon)}</div><b>${title}</b>${text}</div>`;

/* ---------- login ---------- */
$$(".role").forEach(b => b.onclick = () => {
  $$(".role").forEach(x => x.classList.remove("sel")); b.classList.add("sel"); pickedRole = b.dataset.role;
  if (!$("#uid").value) $("#uid").placeholder = pickedRole + "1";
  $("#login-err").textContent = "";
});
async function doLogin(id, role) {
  try { ME = await post("/api/login", {user_id: id, role}); store.set("agri_user", JSON.stringify(ME)); chatHistory = [];
    if (!META) { META = await api("/api/meta"); fixPref(); }
    if (location.hash === "#dashboard") route(); else location.hash = "dashboard"; }
  catch (e) { $("#login-err").textContent = e.message; }
}
$("#login-btn").onclick = () => {
  const id = $("#uid").value.trim() || $("#uid").placeholder;
  if (!pickedRole) return $("#login-err").textContent = "Choose whether you're a farmer, buyer or seller.";
  busy($("#login-btn"), () => doLogin(id, pickedRole));
};
$$("[data-demo]").forEach(b => b.onclick = () => { const [id, role] = b.dataset.demo.split(":"); $("#uid").value = id; $(`.role[data-role=${role}]`).click(); $("#login-btn").click(); });
$("#uid").onkeydown = e => { if (e.key === "Enter") $("#login-btn").click(); };
$("#logout").onclick = () => logout();
$("#public-trace").onclick = e => { e.preventDefault(); const c = prompt("Batch code (e.g. TOM-0004)"); if (c) location.hash = "trace/" + c.trim().toUpperCase(); };
function logout() { ME = null; store.del("agri_user"); chatHistory = []; location.hash = ""; route(); }

/* ---------- navigation ---------- */
const ALL = ["farmer", "buyer", "seller"];
const VIEWS = {
  dashboard: ["Dashboard", "home", ALL, "Overview"], chat: ["Agri AI", "sparkle", ALL, "Overview"],
  sell: ["Sell produce", "basket", ["farmer"], "Trade"], market: ["Marketplace", "store", ["buyer", "seller"], "Trade"], batches: ["Traceability", "link", ALL, "Trade"],
  demand: ["Seasonal outlook", "bars", ALL, "Insights"], alerts: ["Price alerts", "bell", ALL, "Insights"], models: ["Model performance", "cpu", ALL, "Insights"],
  quality: ["Quality grading", "camera", ALL, "Tools"], spoilage: ["Spoilage check", "thermo", ALL, "Tools"],
};
const TAB_ORDER = ["dashboard", "sell", "market", "batches", "chat"];
window.onhashchange = () => route();
async function start() { if (!META) { META = await api("/api/meta"); fixPref(); } route(); }
const greet = () => { const h = new Date().getHours(); return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening"; };

function route() {
  const h = decodeURIComponent(location.hash.slice(1));
  $("#public").classList.add("hidden");
  if (h.startsWith("trace/")) return publicTrace(h.slice(6));
  if (!ME) { $("#app").classList.add("hidden"); $("#login").classList.remove("hidden"); return; }
  $("#login").classList.add("hidden"); $("#app").classList.remove("hidden");
  const allowed = Object.entries(VIEWS).filter(([, v]) => v[2].includes(ME.role));
  const view = allowed.find(([k]) => k === h) ? h : "dashboard";
  let grp = "";
  $("#nav").innerHTML = allowed.map(([k, [l, i, , g]]) => (g !== grp ? `<div class="grp">${grp = g}</div>` : "")
    + `<a href="#${k}" class="${k === view ? "on" : ""}" title="${l}">${ic(i)}<span>${l}</span>${k === "chat" ? '<em class="tag">AI</em>' : ""}</a>`).join("");
  const main = TAB_ORDER.map(k => allowed.find(([x]) => x === k)).filter(Boolean).slice(0, 4);
  $("#tabbar").innerHTML = main.map(([k, [l, i]]) => `<a href="#${k}" class="${k === view ? "on" : ""}">${ic(i)}${l.split(" ")[0]}</a>`).join("")
    + `<button id="more-btn" class="${main.find(([k]) => k === view) ? "" : "on"}">${ic("more")}More</button>`;
  $("#more-list").innerHTML = allowed.filter(a => !main.includes(a)).map(([k, [l, i]]) => `<a href="#${k}">${ic(i)}${l}</a>`).join("") + `<a href="#" id="more-out">${ic("logout")}Sign out</a>`;
  $("#more-btn").onclick = () => $("#more").classList.add("open");
  $("#more").onclick = e => { if (e.target.id === "more" || e.target.closest("a")) $("#more").classList.remove("open"); };
  $("#more-out").onclick = e => { e.preventDefault(); logout(); };
  const ini = ME.id.slice(0, 2).toUpperCase(), role = ME.role[0].toUpperCase() + ME.role.slice(1);
  $("#avatar").textContent = $("#avatar2").textContent = ini;
  $("#me-name").textContent = ME.id; $("#me-role").textContent = role;
  $("#hello").textContent = `${greet()}, ${ME.id}`;
  $("#today").textContent = `${new Date().toLocaleDateString("en-IN", {weekday: "long", day: "numeric", month: "long"})} · ${role} workspace`;
  $("#fab").classList.toggle("hidden", view === "chat");
  RID++; Object.values(charts).forEach(c => c.destroy()); charts = {};
  $("#view").innerHTML = `<div class="grid dash"><div class="sk span3" style="height:56px"></div><div class="sk span2" style="height:260px"></div><div class="sk" style="height:260px"></div><div class="sk" style="height:200px"></div><div class="sk span2" style="height:200px"></div></div>`;
  window.scrollTo(0, 0);
  RENDER[view]().catch(e => $("#view").innerHTML = `<div class="card">${empty("alert", "Something went wrong", esc(e.message))}</div>`);
  refreshBell(false);
}
$("#fab").onclick = () => location.hash = "chat";
window.addEventListener("scroll", () => $(".top")?.classList.toggle("scrolled", scrollY > 8), {passive: true});

/* ---------- top bar: search, notifications, account ---------- */
$("#q").oninput = () => {
  const q = $("#q").value.trim().toLowerCase(), box = $("#sres");
  if (!q || !META) return box.classList.add("hidden");
  const items = [
    ...Object.entries(VIEWS).filter(([, v]) => v[2].includes(ME.role)).map(([k, [l, i]]) => ({l, i, go: () => location.hash = k})),
    ...META.crops.map(c => ({l: `${c} prices and forecast`, i: "plant", go: () => { pref.crop = c; savePref(); location.hash === "#dashboard" ? route() : location.hash = "dashboard"; }})),
    ...META.markets.map(m => ({l: `${m} mandi`, i: "pin", go: () => { pref.market = m; savePref(); location.hash === "#dashboard" ? route() : location.hash = "dashboard"; }})),
  ].filter(x => x.l.toLowerCase().includes(q)).slice(0, 7);
  box.innerHTML = items.length ? items.map((x, n) => `<a href="#" data-n="${n}" class="${n ? "" : "act"}">${ic(x.i)}${esc(x.l)}</a>`).join("") : `<a class="muted">No results for "${esc(q)}"</a>`;
  box.classList.remove("hidden");
  box.querySelectorAll("a[data-n]").forEach(a => a.onclick = e => { e.preventDefault(); items[+a.dataset.n].go(); $("#q").value = ""; box.classList.add("hidden"); });
};
$("#q").onkeydown = e => { if (e.key === "Enter") $("#sres a[data-n]")?.click(); if (e.key === "Escape") { $("#sres").classList.add("hidden"); $("#q").blur(); } };
document.addEventListener("keydown", e => { if (e.key === "/" && ME && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); $("#q").focus(); } });
async function refreshBell(open) {
  if (!ME) return;
  const n = await api("/api/notifications" + (open ? "" : "?peek=1")).catch(() => []);
  $("#bell-dot").classList.toggle("hidden", !n.some(x => !x.seen) || open);
  const icon = m => /alert/i.test(m) ? "bell" : /bid/i.test(m) ? "coin" : /batch|sold/i.test(m) ? "box" : /spoil/i.test(m) ? "thermo" : "info";
  $("#notif").innerHTML = `<div class="nh">Notifications <span class="muted small">${n.length}</span></div>` + (n.length ? n.map(x => `<div class="n ${x.seen ? "" : "new"}"><span class="fi">${ic(icon(x.msg))}</span><div>${esc(x.msg)}<div class="dim small" style="margin-top:3px">${esc(x.ts)}</div></div></div>`).join("")
    : empty("bell", "You're all caught up", "Bids, sales and price alerts show up here."));
}
$("#bell").onclick = e => { e.stopPropagation(); $("#menu").classList.add("hidden"); const n = $("#notif"); n.classList.toggle("hidden"); if (!n.classList.contains("hidden")) refreshBell(true); };
$("#me").onclick = e => {
  e.stopPropagation(); $("#notif").classList.add("hidden");
  $("#menu").innerHTML = `<div class="hd"><span class="avatar">${esc(ME.id.slice(0, 2).toUpperCase())}</span><div><b>${esc(ME.id)}</b><div class="muted small">${esc(ME.role[0].toUpperCase() + ME.role.slice(1))}</div></div></div>
    <button id="m-ai">${ic("sparkle")}Ask Agri AI</button><button id="m-out">${ic("logout")}Sign out</button>`;
  $("#menu").classList.toggle("hidden"); $("#m-out").onclick = () => logout(); $("#m-ai").onclick = () => location.hash = "chat";
};
document.addEventListener("click", e => {
  if (!e.target.closest("#notif,#bell")) $("#notif").classList.add("hidden");
  if (!e.target.closest("#menu,#me")) $("#menu").classList.add("hidden");
  if (!e.target.closest(".search")) $("#sres").classList.add("hidden");
});

/* ---------- shared ---------- */
const head = (title, crumb, extra = "") => `<div class="page-h"><div><div class="crumb">${crumb}</div><h1>${title}</h1></div>${extra}</div>`;
function pickers(id, withMarket = true) {
  return `<div class="pickers"><div class="sel">${ic("plant")}<select id="${id}-crop" aria-label="Crop">${opts(META.crops, pref.crop)}</select></div>
    ${withMarket ? `<div class="sel">${ic("pin")}<select id="${id}-mkt" aria-label="Market">${opts(META.markets, pref.market)}</select></div>` : ""}</div>`;
}
function bindPickers(id, fn) {
  const c = $(`#${id}-crop`), m = $(`#${id}-mkt`);
  const go = () => { pref.crop = c.value; if (m) pref.market = m.value; savePref(); Promise.resolve(fn()).catch(e => toast(e.message, true)); };
  c.onchange = go; if (m) m.onchange = go; go();
}
Chart.defaults.color = "#8e95a6"; Chart.defaults.borderColor = "rgba(255,255,255,.06)";
Chart.defaults.font.family = "'Plus Jakarta Sans', system-ui, sans-serif"; Chart.defaults.font.size = 11;
Object.assign(Chart.defaults.plugins.tooltip, {backgroundColor: "#151922", borderColor: "rgba(255,255,255,.12)", borderWidth: 1, padding: 10, cornerRadius: 10,
  titleColor: "#eef1f6", bodyColor: "#c5cbd6", titleFont: {weight: "700"}, boxPadding: 4, usePointStyle: true});
function fillGrad(ctx, color, a = "66") {
  const area = ctx.chart.chartArea; if (!area) return color + "22";
  const g = ctx.chart.ctx.createLinearGradient(0, area.top, 0, area.bottom);
  g.addColorStop(0, color + a); g.addColorStop(1, color + "00"); return g;
}
const COLORS = ["#5eead4", "#fbbf24", "#60a5fa", "#f472b6", "#a78bfa", "#f87171"];
function spark(canvas, data, color) {
  return new Chart(canvas, {type: "line", data: {labels: data.map((_, i) => i), datasets: [{data, borderColor: color, borderWidth: 1.8, tension: .4, pointRadius: 0, fill: true, backgroundColor: c => fillGrad(c, color, "40")}]},
    options: {responsive: false, animation: false, plugins: {legend: {display: false}, tooltip: {enabled: false}}, scales: {x: {display: false}, y: {display: false}}}});
}
const gauge = (pct, label = "") => {
  const r = 70, c = Math.PI * r, v = Math.max(0, Math.min(100, pct)) / 100, id = "g" + Math.random().toString(36).slice(2, 7);
  return `<svg viewBox="0 0 180 110" width="220" role="img" aria-label="${pct}%">
    <defs><linearGradient id="${id}" x1="0" x2="1"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#a3e635"/></linearGradient></defs>
    <path d="M20 95 A70 70 0 0 1 160 95" fill="none" stroke="rgba(255,255,255,.06)" stroke-width="16" stroke-linecap="round"/>
    <path d="M20 95 A70 70 0 0 1 160 95" fill="none" stroke="url(#${id})" stroke-width="16" stroke-linecap="round" stroke-dasharray="${c * v} ${c}"/>
    <text x="90" y="86" text-anchor="middle" fill="#eef1f6" font-size="28" font-weight="800" letter-spacing="-1">${pct}%</text>
    <text x="90" y="104" text-anchor="middle" fill="#8e95a6" font-size="10" font-weight="600">${label}</text></svg>`;
};
const delta = v => `<span class="delta ${v >= 0 ? "up" : "down"}">${ic(v >= 0 ? "up" : "down")}${sgn(v)}</span>`;

/* ---------- views ---------- */
const RENDER = {};

RENDER.dashboard = async () => {
  $("#view").innerHTML = head("Market overview", `${ic("home")} Dashboard`, pickers("d")) + `
  <div class="grid dash anim">
    <div class="card hero span3">
      <div><div class="card-h"><div><h3 id="d-title">Today</h3><div class="sub" id="d-sub" style="margin-bottom:0"></div></div><span class="pill c-green live">Live</span></div>
        <div class="price num" id="d-price"><div class="sk" style="height:46px;width:60%"></div></div><div id="d-delta"></div><div class="advice" id="d-advice"><div class="sk" style="height:38px;width:100%"></div></div></div>
      <div><div class="card-h"><span class="muted small" style="font-weight:600">Last 30 days and the next 7</span><span class="muted small" id="d-range"></span></div><div class="chart"><canvas id="d-hero"></canvas></div></div>
    </div>
    <div class="tiles span3" id="d-tiles">${'<div class="sk" style="height:132px"></div>'.repeat(4)}</div>
    <div class="card span2"><div class="card-h"><div><h3><span class="hi c-amber">${ic("trend")}</span>Price insights</h3><div class="sub">Last 120 days, 14-day forecast and confidence band</div></div>
      <div class="legend" style="border:0;margin:0;padding:0;gap:14px"><span><i style="background:#5eead4"></i>Actual</span><span><i style="background:#fbbf24"></i>Forecast</span></div></div><div class="chart"><canvas id="d-ins"></canvas></div></div>
    <div class="card"><h3><span class="hi c-mint">${ic("sparkle")}</span>Selling advice</h3><div class="sub">Expected value for 10 quintals</div><div class="big num" id="d-earn"></div><div class="muted small" id="d-adv"></div><div class="gauge" id="d-gauge"></div></div>
    <div class="card span2"><h3><span class="hi c-pink">${ic("truck")}</span>Top mandis to sell</h3><div class="sub">Net price after loading and transport, for 10 quintals</div><div class="tbl" id="d-top"></div></div>
    <div class="card"><h3><span class="hi c-blue">${ic("bars")}</span>Price range</h3><div class="sub">Weekly low and high quotes, last 6 weeks</div><div class="chart sm"><canvas id="d-level"></canvas></div></div>
    <div class="card"><h3><span class="hi c-violet">${ic("clock")}</span>This month vs last</h3><div class="sub">Daily modal price</div><div class="chart sm"><canvas id="d-month"></canvas></div><div class="legend" id="d-mleg"></div></div>
    <div class="card span2"><h3><span class="hi c-green">${ic("pin")}</span>All crops at <span id="d-mk"></span></h3><div class="sub">Today's modal price and 7-day change</div><div class="tbl" id="d-crops"></div></div>
  </div>`;
  bindPickers("d", loadDash);
};
async function loadDash() {
  const {crop, market} = pref, rid = RID;
  const [f, best, hist, dem, met, today] = await Promise.all([
    api(`/api/forecast?crop=${crop}&market=${market}`), api(`/api/best-mandis?crop=${crop}&origin=${market}`),
    api(`/api/history?crop=${crop}&market=${market}&days=130`), api(`/api/demand?crop=${crop}`), api("/api/metrics"), api("/api/prices/today")]);
  if (rid !== RID || !$("#d-hero")) return;
  Object.values(charts).forEach(c => c.destroy()); charts = {};
  const p7 = f.forecast.prices[6], ch = (p7 / f.current - 1) * 100;
  const wk = hist.prices.length >= 8 ? (f.current / hist.prices[hist.prices.length - 8] - 1) * 100 : 0;
  const top = best[0], home = best.find(b => b.market === market), a = f.advice;

  // hero
  $("#d-title").innerHTML = `${cropBadge(crop)} <span>${esc(crop)}</span>`;
  $("#d-sub").textContent = `${market} mandi · modal price per quintal`;
  $("#d-price").innerHTML = `${rs(f.current)}<small> /qtl</small>`;
  $("#d-delta").innerHTML = `${delta(wk)} <span class="muted small">vs last week</span>`;
  const hold = a.days > 0;
  $("#d-advice").innerHTML = `<span class="fi" style="background:${hold ? "rgba(251,191,36,.14)" : "rgba(94,234,212,.14)"};color:${hold ? "#fbbf24" : "#5eead4"}">${ic(hold ? "clock" : "check")}</span>
    <div><b>${esc(a.action)}</b>${a.gain_pct ? ` <span class="c-green small" style="font-weight:700">+${a.gain_pct}%</span>` : ""}<div>${esc(a.reason)}</div></div>`;
  const hd30 = hist.dates.slice(-30), hp30 = hist.prices.slice(-30), fd7 = f.forecast.dates.slice(0, 7), fp7 = f.forecast.prices.slice(0, 7);
  $("#d-range").textContent = `${rs(Math.min(...hp30, ...fp7))} – ${rs(Math.max(...hp30, ...fp7))}`;
  charts.hero = new Chart($("#d-hero"), {type: "line", data: {labels: [...hd30, ...fd7], datasets: [
    {label: "Actual", data: hp30, borderColor: "#5eead4", borderWidth: 2.4, tension: .4, pointRadius: 0, fill: true, backgroundColor: c => fillGrad(c, "#5eead4", "55")},
    {label: "Forecast", data: [...Array(29).fill(null), f.current, ...fp7], borderColor: "#fbbf24", borderDash: [4, 4], borderWidth: 2.4, tension: .4, pointRadius: 0}]},
    options: {maintainAspectRatio: false, interaction: {mode: "index", intersect: false}, plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => c.raw == null ? "" : `${c.dataset.label}: ${rs(c.raw)}`}, filter: i => i.raw != null}},
      scales: {x: {display: false}, y: {display: false, grace: "8%"}}}});

  // tiles with sparklines
  const tile = (icon, color, hex, v, k, d, data) => `<div class="tile"><div class="top-row"><div class="ic ${color}">${ic(icon)}</div></div>
    <div class="v num" style="${String(v).length > 9 ? "font-size:17px" : ""}">${v}</div><div class="k">${k}</div><div class="d ${color}">${d}</div>${data ? `<canvas class="spark" width="160" height="34" data-c="${hex}" data-v="${data.join(",")}"></canvas>` : ""}</div>`;
  const netSeries = best.map(b => b.net_per_qtl).reverse();
  $("#d-tiles").innerHTML =
    tile("coin", "c-amber", "#fbbf24", rs(f.current), "Today / quintal", `${sgn(wk)} from last week`, hist.prices.slice(-21)) +
    tile("trend", "c-mint", "#5eead4", rs(p7), "7-day forecast", `${sgn(ch)} expected`, f.forecast.prices) +
    tile("truck", "c-pink", "#f472b6", esc(top.market), "Best mandi", `${rs(top.net_per_qtl)} net / qtl`, netSeries) +
    tile("box", "c-blue", "#60a5fa", sgn(dem.change_pct), "Past years, next 3 months", dem.change_pct > 5 ? "Prices rose then" : dem.change_pct < -5 ? "Prices fell then" : "Steady then", dem.markets.find(x => x.market === market)?.prices);
  $$("#d-tiles canvas.spark").forEach((cv, i) => charts["sp" + i] = spark(cv, cv.dataset.v.split(",").map(Number), cv.dataset.c));

  // price insights
  const hd = hist.dates.slice(-120), hp = hist.prices.slice(-120);
  const labels = [...hd, ...f.forecast.dates], pad = Array(hd.length - 1).fill(null), todayIdx = hd.length - 1;
  charts.ins = new Chart($("#d-ins"), {type: "line", data: {labels, datasets: [
    {label: "Actual", data: hp, borderColor: "#5eead4", backgroundColor: c => fillGrad(c, "#5eead4", "44"), fill: true, tension: .3, borderWidth: 2,
      pointRadius: hp.map((_, i) => i === todayIdx ? 5 : 0), pointBackgroundColor: "#0b0d12", pointBorderColor: "#5eead4", pointBorderWidth: 2.5},
    {label: "Forecast", data: [...pad, f.current, ...f.forecast.prices], borderColor: "#fbbf24", borderDash: [5, 4], tension: .3, pointRadius: 0, borderWidth: 2.2},
    {label: "Upper", data: [...pad, f.current, ...f.forecast.upper], borderColor: "transparent", backgroundColor: "rgba(251,191,36,.12)", pointRadius: 0, fill: "+1"},
    {label: "Lower", data: [...pad, f.current, ...f.forecast.lower], borderColor: "transparent", pointRadius: 0, fill: false}]},
    options: {maintainAspectRatio: false, interaction: {mode: "index", intersect: false},
      plugins: {legend: {display: false}, tooltip: {filter: i => i.datasetIndex < 2 && i.raw != null, callbacks: {label: c => `${c.dataset.label}: ${rs(c.raw)}`}}},
      scales: {x: {grid: {display: false}, ticks: {maxTicksLimit: 7, callback(v) { const d = new Date(this.getLabelForValue(v)); return d.toLocaleString("en", {month: "short", day: "numeric"}); }}},
        y: {border: {display: false}, ticks: {callback: v => "₹" + v.toLocaleString("en-IN")}}}},
    plugins: [{id: "today", afterDraw(c) { const x = c.scales.x.getPixelForValue(todayIdx), {top, bottom} = c.chartArea, g = c.ctx;
      g.save(); g.strokeStyle = "rgba(251,191,36,.6)"; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(x, top); g.lineTo(x, bottom); g.stroke();
      g.fillStyle = "#fbbf24"; g.font = "700 10px 'Plus Jakarta Sans'"; g.fillText("TODAY", x + 6, top + 10); g.restore(); }}]});

  // advice + gauge
  const bestPrice = a.days ? f.forecast.prices[a.days - 1] : f.current;
  $("#d-earn").textContent = rs(bestPrice * 10);
  $("#d-adv").textContent = hold ? `Hold ${a.days} day${a.days > 1 ? "s" : ""}, then sell at about ${rs(bestPrice)}/qtl.` : `Sell now at about ${rs(f.current)}/qtl.`;
  const mape = met.price.results[met.price.best]["7-day"].MAPE;
  $("#d-gauge").innerHTML = gauge(Math.round(100 - mape), "7-DAY ACCURACY");

  // top mandis
  const maxNet = Math.max(...best.map(b => b.net_per_qtl));
  $("#d-top").innerHTML = `<table><thead><tr><th>#</th><th>Mandi</th><th style="width:36%">Net price</th><th>Transport</th><th>vs ${esc(market)}</th></tr></thead><tbody>${best.slice(0, 5).map((b, i) => {
    const pct = ((b.net_per_qtl / home.net_per_qtl - 1) * 100), c = COLORS[i % 5];
    return `<tr><td><span class="rank r${i + 1}">${i + 1}</span></td><td><b>${esc(b.market)}</b>${b.market === market ? ' <span class="pill c-blue" style="margin-left:4px">Home</span>' : ""}<div class="muted small">${b.distance_km} km · ${b.eta_hours} h</div></td>
      <td><div style="display:flex;align-items:center;gap:10px"><div class="bar" style="flex:1"><i style="width:${b.net_per_qtl / maxNet * 100}%;background:${c}"></i></div><b class="num">${rs(b.net_per_qtl)}</b></div></td>
      <td class="muted num">${b.transport_per_qtl ? rs(b.transport_per_qtl) : "-"}</td>
      <td><span class="pct ${pct >= 0 ? "c-green" : "c-red"}">${sgn(pct)}</span></td></tr>`;
  }).join("")}</tbody></table>`;

  // weekly price range: average of the daily low and high quotes
  const weeks = [], wavg = a => a.reduce((s, x) => s + x, 0) / a.length;
  for (let w = 6; w >= 1; w--) {
    const sl = arr => arr.slice(-w * 7, -(w - 1) * 7 || undefined);
    weeks.push({lo: wavg(sl(hist.min)), hi: wavg(sl(hist.max))});
  }
  charts.level = new Chart($("#d-level"), {type: "bar", data: {labels: weeks.map((_, i) => `W${i + 1}`), datasets: [
    {label: "Low", data: weeks.map(w => Math.round(w.lo)), backgroundColor: "#60a5fa", borderRadius: 6, barPercentage: .55, categoryPercentage: .7},
    {label: "High", data: weeks.map(w => Math.round(w.hi)), backgroundColor: "rgba(255,255,255,.14)", borderRadius: 6, barPercentage: .55, categoryPercentage: .7}]},
    options: {maintainAspectRatio: false, plugins: {legend: {position: "bottom", labels: {boxWidth: 8, boxHeight: 8, usePointStyle: true, pointStyle: "rectRounded"}},
      tooltip: {callbacks: {label: c => `${c.dataset.label}: ${rs(c.raw)}`}}},
      scales: {x: {grid: {display: false}, border: {display: false}}, y: {display: false, beginAtZero: true}}}});

  // month comparison
  const byMonth = {};
  hist.dates.forEach((d, i) => (byMonth[d.slice(0, 7)] ||= []).push(hist.prices[i]));
  const months = Object.keys(byMonth).sort().slice(-2), [lm, tm] = months.map(m => byMonth[m]);
  const len = Math.max(lm.length, tm.length);
  charts.month = new Chart($("#d-month"), {type: "line", data: {labels: Array.from({length: len}, (_, i) => i + 1), datasets: [
    {label: "Last month", data: lm, borderColor: "#a78bfa", backgroundColor: c => fillGrad(c, "#a78bfa", "44"), fill: true, tension: .4, pointRadius: 0, borderWidth: 2},
    {label: "This month", data: tm, borderColor: "#f472b6", backgroundColor: c => fillGrad(c, "#f472b6", "44"), fill: true, tension: .4, pointRadius: 0, borderWidth: 2}]},
    options: {maintainAspectRatio: false, plugins: {legend: {display: false}, tooltip: {callbacks: {title: c => `Day ${c[0].label}`, label: c => `${c.dataset.label}: ${rs(c.raw)}`}}}, scales: {x: {display: false}, y: {display: false}}, interaction: {mode: "index", intersect: false}}});
  const avg = x => x.reduce((s, v) => s + v, 0) / x.length;
  $("#d-mleg").innerHTML = `<div><i style="background:#a78bfa"></i>Last month<b class="num">${rs(avg(lm))}</b></div><div><i style="background:#f472b6"></i>This month<b class="num">${rs(avg(tm))}</b></div>`;

  // all crops at this mandi
  $("#d-mk").textContent = market;
  const rowsHere = today.filter(r => r.market === market);
  $("#d-crops").innerHTML = `<table><thead><tr><th>Crop</th><th>Today</th><th>7-day change</th><th></th></tr></thead><tbody>${rowsHere.map(r => `<tr style="cursor:pointer" data-crop="${esc(r.crop)}">
    <td><div style="display:flex;align-items:center;gap:10px">${cropBadge(r.crop)}<b>${esc(r.crop)}</b></div></td><td class="num"><b>${rs(r.price)}</b></td>
    <td>${delta(r.change_pct)}</td><td style="text-align:right" class="muted">${ic("arrow")}</td></tr>`).join("")}</tbody></table>`;
  $$("#d-crops tr[data-crop]").forEach(tr => tr.onclick = () => { $("#d-crop").value = tr.dataset.crop; $("#d-crop").dispatchEvent(new Event("change")); window.scrollTo({top: 0, behavior: "smooth"}); });
}

RENDER.sell = async () => {
  $("#view").innerHTML = head("Sell produce", `${ic("basket")} Trade`) + `<div class="grid g2 anim">
    <div class="card"><h3><span class="hi c-mint">${ic("basket")}</span>List your produce</h3><div class="sub">Buyers and retailers will bid on it</div>${pickers("s")}
      <div class="row"><div><label>Quantity (quintals)</label><input id="s-qty" type="number" inputmode="decimal" value="20" min="1"></div>
      <div><label>Minimum price (₹/qtl)</label><input id="s-min" type="number" inputmode="decimal"></div>
      <div><label>Grade</label><select id="s-grade"><option value="">Not graded</option><option>A</option><option>B</option><option>C</option></select></div></div>
      <div id="s-sugg" class="note"><div class="sk" style="height:40px;width:100%"></div></div>
      <div class="err" id="s-err"></div><button class="primary wide" id="s-go">List on marketplace ${ic("arrow")}</button></div>
    <div class="card"><div class="card-h"><div><h3><span class="hi c-amber">${ic("coin")}</span>Your listings and bids</h3><div class="sub">Accepting a bid creates a traceable batch</div></div><span class="pill c-blue" id="s-count"></span></div><div id="s-list"></div></div></div>`;
  bindPickers("s", async () => {
    const f = await api(`/api/forecast?crop=${pref.crop}&market=${pref.market}&days=7`);
    const s = Math.max(...f.forecast.prices.slice(0, 3));
    $("#s-min").value = Math.round(f.current * 0.95);
    $("#s-sugg").innerHTML = `${ic("sparkle")}<div><b>AI suggested asking price: <span class="c-mint num">${rs(s)}/qtl</span></b><div class="muted small" style="margin-top:3px">Today ${rs(f.current)}. ${esc(f.advice.action)}: ${esc(f.advice.reason)}</div></div>`;
  });
  $("#s-go").onclick = () => busy($("#s-go"), async () => {
    try { const r = await post("/api/listings", {crop: pref.crop, market: pref.market, qty: +$("#s-qty").value, min_price: +$("#s-min").value, grade: $("#s-grade").value});
      toast(`Listed. Suggested price ${rs(r.suggested)}`); loadMine(); $("#s-err").textContent = ""; }
    catch (e) { $("#s-err").textContent = e.message; }
  });
  loadMine();
};
async function loadMine() {
  const ls = await api("/api/listings?mine=true");
  $("#s-count").textContent = `${ls.filter(l => l.status === "open").length} open`;
  $("#s-list").innerHTML = ls.length ? ls.map(l => `<div class="list-item">
    <div class="lh"><div style="display:flex;gap:12px;align-items:center">${cropBadge(l.crop)}<div><b>${esc(l.crop)}</b> · ${l.qty} qtl · ${esc(l.market)}<div class="muted small">Min ${rs(l.min_price)} · AI price ${rs(l.suggested)}${l.grade ? " · Grade " + esc(l.grade) : ""}</div></div></div>
    <span class="pill ${l.status === "open" ? "c-blue" : "c-green"}">${esc(l.status)}</span></div>
    <div style="margin-top:10px">${l.bids.length ? l.bids.map((b, i) => `<div class="bidrow"><span class="avatar" style="width:28px;height:28px;border-radius:9px;font-size:10px">${esc(b.bidder_id.slice(0, 2).toUpperCase())}</span>
      <div style="flex:1"><b>${esc(b.bidder_id)}</b>${i === 0 && l.status === "open" ? ' <span class="pill c-amber">Top bid</span>' : ""}<div class="muted small">${rs(b.price * l.qty)} total</div></div><b class="num">${rs(b.price)}</b>
      ${l.status === "open" ? `<button class="primary" style="padding:7px 12px" onclick="acceptBid(${b.id})">Accept</button>` : `<span class="pill ${b.status === "accepted" ? "c-green" : "c-red"}">${esc(b.status)}</span>`}</div>`).join("")
      : `<div class="muted small" style="display:flex;gap:6px;align-items:center">${ic("clock")} Waiting for bids</div>`}</div>
  </div>`).join("") : empty("basket", "No listings yet", "List your first lot on the left. Buyers get notified straight away.");
}
window.acceptBid = async id => { try { const r = await post(`/api/bids/${id}/accept`, {}); toast(`Sold. Batch ${r.batch} created`); loadMine(); refreshBell(false); } catch (e) { toast(e.message, true); } };

RENDER.market = async () => {
  const ls = await api("/api/listings");
  $("#view").innerHTML = head("Marketplace", `${ic("store")} Trade`, `<span class="pill c-green live">${ls.length} open listing${ls.length === 1 ? "" : "s"}</span>`) + (ls.length ? `<div class="mk-grid anim">
    ${ls.map(l => { const vsAi = l.top_bid ? (l.top_bid / l.suggested - 1) * 100 : null; return `<div class="card mk">
      <div class="card-h"><div style="display:flex;gap:12px;align-items:center">${cropBadge(l.crop)}<div><h3>${esc(l.crop)}</h3><div class="muted small">${ic("pin", "")} ${esc(l.market)} · by ${esc(l.farmer_id)}</div></div></div>${l.grade ? `<span class="pill c-mint">Grade ${esc(l.grade)}</span>` : ""}</div>
      <div class="meta"><div><span>Quantity</span><b class="num">${l.qty} qtl</b></div><div><span>Min price</span><b class="num">${rs(l.min_price)}</b></div><div><span>AI fair price</span><b class="num c-mint">${rs(l.suggested)}</b></div></div>
      <div class="muted small">Top bid: <b style="color:var(--text)">${l.top_bid ? rs(l.top_bid) : "none yet"}</b> · ${l.bid_count} bid${l.bid_count === 1 ? "" : "s"}${vsAi != null ? ` · ${sgn(vsAi)} vs AI price` : ""}</div>
      <div class="bidbox"><input id="bid-${l.id}" type="number" inputmode="decimal" aria-label="Your bid per quintal" value="${Math.round(l.top_bid ? l.top_bid + 10 : l.min_price)}"><button class="primary" onclick="placeBid(${l.id}, this)">Place bid</button></div>
      ${l.my_bid ? `<div class="small c-amber">Your last bid: ${rs(l.my_bid.price)}/qtl</div>` : ""}</div>`; }).join("")}</div>`
    : `<div class="card">${empty("store", "No open listings right now", "When farmers list produce it appears here, with an AI fair price to guide your bid.")}</div>`);
};
window.placeBid = async (id, btn) => busy(btn, async () => { try { await post(`/api/listings/${id}/bids`, {price: +$("#bid-" + id).value}); toast("Bid placed. The farmer was notified"); RENDER.market(); } catch (e) { toast(e.message, true); } });

const STAGE_LIST = () => Object.keys(META.stages);
RENDER.batches = async () => {
  const bs = await api("/api/batches");
  window._stages = Object.entries(META.stages).filter(([, r]) => r.includes(ME.role)).map(([s]) => s);
  const st = STAGE_LIST();
  $("#view").innerHTML = head("Traceability", `${ic("link")} Trade`, `<span class="pill c-mint">${ic("shield")} SHA-256 hash chain</span>`) + `<div class="grid g2 anim" style="grid-template-columns:minmax(300px,.8fr) 1.2fr">
    <div class="card"><h3><span class="hi c-mint">${ic("box")}</span>Your batches</h3><div class="sub">A batch is created when a farmer accepts a bid</div>
      <div class="bidbox"><input id="b-code" placeholder="Batch code, e.g. TOM-0004" autocapitalize="characters"><button id="b-open">${ic("search")}Open</button></div>
      <div style="margin-top:12px" id="b-list">${bs.length ? bs.map(b => { const k = st.indexOf(b.stage) + 1; return `<div class="batch" data-code="${esc(b.code)}">${cropBadge(b.crop)}<div style="flex:1;min-width:0"><b class="c-mint">${esc(b.code)}</b> <span class="muted small">· ${esc(b.crop)} · ${b.qty} qtl</span>
        <div class="muted small">${esc(b.stage)}</div><div class="stepper">${st.map((_, i) => `<i class="${i < k ? "on" : ""}"></i>`).join("")}</div></div></div>`; }).join("")
        : empty("box", "No batches yet", "Accept a bid (farmer) or win one (buyer) to start a traceable batch.")}</div></div>
    <div class="card" id="b-detail">${empty("qr", "Select a batch", "See its farm-to-market journey, QR code and chain check.")}</div></div>`;
  $("#b-open").onclick = () => openBatch($("#b-code").value.trim().toUpperCase());
  $$(".batch").forEach(b => b.onclick = () => openBatch(b.dataset.code));
  if (bs.length) openBatch(bs[0].code);
};
window.openBatch = async code => {
  try {
    const t = await api(`/api/trace/${encodeURIComponent(code)}`);
    $$(".batch").forEach(b => b.classList.toggle("on", b.dataset.code === t.batch.code));
    $("#b-detail").innerHTML = traceHTML(t) + (window._stages.length ? `<div style="border-top:1px solid var(--line);margin-top:8px;padding-top:16px"><h3>${ic("plant")} Log next step</h3>
      <div class="row"><div><label>Stage</label><select id="e-stage">${opts(window._stages)}</select></div><div><label>Location</label><input id="e-loc" placeholder="Koyambedu"></div></div>
      <div class="row"><div><label>Temperature °C</label><input id="e-temp" type="number" inputmode="decimal" placeholder="28"></div><div><label>Humidity %</label><input id="e-hum" type="number" inputmode="decimal" placeholder="70"></div></div>
      <label>Note</label><input id="e-note" placeholder="Truck number, weight, etc.">
      <div class="err" id="e-err"></div><button class="primary wide" id="e-go">${ic("link")}Add to chain</button></div>` : "");
    drawQR(t.batch.code);
    const go = $("#e-go"); if (go) go.onclick = () => busy(go, async () => {
      const num = v => v === "" ? null : +v;
      try { await post(`/api/trace/${t.batch.code}/events`, {stage: $("#e-stage").value, location: $("#e-loc").value, temp: num($("#e-temp").value), humidity: num($("#e-hum").value), note: $("#e-note").value});
        toast("Step added to the chain"); openBatch(t.batch.code); refreshBell(false); }
      catch (e) { $("#e-err").textContent = e.message; }
    });
  } catch (e) { toast(e.message, true); }
};
function traceHTML(t) {
  const b = t.batch, sp = t.spoilage, lv = sp ? (sp.level === "High" ? "c-red" : sp.level === "Medium" ? "c-amber" : "c-green") : "";
  return `<div style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap">
    <div style="flex:1;min-width:220px"><div class="muted small" style="font-weight:700;letter-spacing:.06em">BATCH</div><h3 style="font-size:22px;letter-spacing:-.02em">${esc(b.code)}</h3>
      <div class="sub" style="margin-bottom:10px">${esc(b.crop)} · ${b.qty} qtl · Grade ${esc(b.grade || "-")} · ${rs(b.price)}/qtl<br>${esc(b.farmer_id)} ${ic("arrow")} ${esc(b.buyer_id)}</div>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><span class="pill ${t.chain_valid ? "c-green" : "c-red"}">${t.chain_valid ? "Chain verified" : "Chain tampered"}</span>
      ${sp ? `<span class="pill ${lv}">Spoilage ${esc(sp.level)} · ${sp.risk}%</span>` : ""}</div></div><div class="qr" id="qr"></div></div>
    ${sp ? `<div class="note" style="${sp.level === "High" ? "background:rgba(248,113,113,.08);border-color:rgba(248,113,113,.25)" : ""}">${ic("thermo")}<div>${t.hours_since_harvest} h since harvest · about <b>${sp.remaining_hours} h</b> shelf life left<div class="muted small">${esc(sp.tip)}</div></div></div>` : ""}
    <ul class="timeline">${t.events.map(e => `<li><span class="dotc">${ic("check")}</span><b>${esc(e.stage)}</b> <span class="muted">· ${esc(e.location)}</span>
      <div class="small muted">${esc(e.ts)} · by ${esc(e.actor_id)}${e.temp != null ? ` · ${e.temp}°C` : ""}${e.humidity != null ? ` / ${e.humidity}%` : ""}</div>
      ${e.note ? `<div class="small" style="margin-top:2px">${esc(e.note)}</div>` : ""}<div class="hash">${esc(e.hash.slice(0, 24))}… ← ${esc(e.prev_hash.slice(0, 10))}…</div></li>`).join("")}</ul>`;
}
function drawQR(code) { const el = $("#qr"); if (el && window.QRCode) new QRCode(el, {text: `${location.origin}${location.pathname}#trace/${code}`, width: 108, height: 108}); }
async function publicTrace(code) {
  $("#app").classList.add("hidden"); $("#login").classList.add("hidden");
  const pg = $("#public"); pg.classList.remove("hidden");
  pg.innerHTML = `<div class="page-h"><div class="logo"><b>${ic("leaf")}</b><span>Agrichain AI</span></div><a href="#" id="pt-back" class="muted small">${ME ? "Back to app" : "Sign in"} ${ic("arrow")}</a></div>
    <div class="card"><div class="crumb muted small" style="display:flex;gap:6px;align-items:center;margin-bottom:12px">${ic("shield")} Public product trace</div><div id="pt-body"><div class="sk" style="height:220px"></div></div></div>`;
  $("#pt-back").onclick = e => { e.preventDefault(); location.hash = ME ? "batches" : ""; };
  try { const t = await api(`/api/trace/${encodeURIComponent(code)}`); $("#pt-body").innerHTML = traceHTML(t); drawQR(t.batch.code); }
  catch (e) { $("#pt-body").innerHTML = empty("alert", "Batch not found", esc(e.message)); }
}

RENDER.chat = async () => {
  const st = await api("/api/ai-status");
  const mine = ME?.role === "farmer" ? "What was my last sale?" : "What did I buy last, and are my bids pending?";
  const sugg = [["coin", mine], ["trend", "Should I sell tomato now or wait?"], ["pin", "Best mandi for onion from Salem?"], ["sparkle", "நாளை மதுரை தக்காளி விலை?"], ["sparkle", "कल सेलम में प्याज का भाव?"], ["thermo", "How do I store onions longer?"]];
  $("#view").innerHTML = head("Agri AI", `${ic("sparkle")} Overview`, `<span class="pill ${st.enabled ? "c-green live" : "c-amber"}">${st.enabled ? "Online · " + esc(st.models[0]) : "Basic mode: add GEMINI_API_KEY"}</span>`) + `
    <div class="chatwrap anim"><div class="card chat-card">
      <div class="chat-head"><span class="bot-av">${ic("sparkle")}</span><div><b>Agri</b><div class="muted small">Answers from live forecasts and your own sales, bids and batches · English, தமிழ், हिंदी</div></div></div>
      <div class="chat" id="c-log"></div>
      <div class="composer"><input id="c-in" placeholder="Ask about prices, where to sell, storage..." enterkeyhint="send"><button class="primary" id="c-go" aria-label="Send">${ic("send")}</button></div></div>
      <div class="card"><h3>Try asking</h3><div class="sub">Tap a question to send it</div><div class="chips">${sugg.map(([i, q]) => `<button>${ic(i)}${esc(q)}</button>`).join("")}</div>
        <div class="note" style="font-size:12px">${ic("info")}<div>Prices and forecasts come from Agrichain's own models, not from the AI's memory.</div></div></div></div>`;
  const fmt = t => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^\s*[*-] /gm, "• ");
  const log = (t, who, src) => { $("#c-log").insertAdjacentHTML("beforeend", `<div class="msg ${who}">${who === "b" ? `<span class="mav">${ic("sparkle")}</span>` : ""}<div class="bub">${fmt(t)}${src ? `<span class="src">${ic(src.startsWith("AI") ? "sparkle" : "cpu")}${esc(src)}</span>` : ""}</div></div>`); $("#c-log").scrollTop = 1e9; };
  if (!chatHistory.length) log(`Hi ${ME.id}! I'm Agri, your market assistant. Ask me about prices, forecasts, the best mandi, storage or selling, in English, தமிழ் or हिंदी.`, "b");
  else chatHistory.forEach(m => log(m.content, m.role === "user" ? "u" : "b"));
  let sending = false;
  const send = async text => {
    const m = (text ?? $("#c-in").value).trim(); if (!m || sending) return; sending = true; $("#c-in").value = ""; log(m, "u");
    $("#c-log").insertAdjacentHTML("beforeend", `<div class="msg b typing" id="typing"><span class="mav">${ic("sparkle")}</span><div class="bub"><span></span><span></span><span></span></div></div>`); $("#c-log").scrollTop = 1e9;
    try { const r = await post("/api/chat", {message: m, market: pref.market, history: chatHistory});
      $("#typing")?.remove(); log(r.reply, "b", r.source); chatHistory.push({role: "user", content: m}, {role: "assistant", content: r.reply}); chatHistory = chatHistory.slice(-12); }
    catch (e) { $("#typing")?.remove(); log(e.message, "b"); }
    sending = false; $("#c-in").focus();
  };
  $("#c-go").onclick = () => send(); $("#c-in").onkeydown = e => { if (e.key === "Enter") send(); };
  $$(".chips button").forEach(b => b.onclick = () => send(b.textContent));
};

RENDER.alerts = async () => {
  $("#view").innerHTML = head("Price alerts", `${ic("bell")} Insights`) + `<div class="grid g2 anim"><div class="card"><h3><span class="hi c-amber">${ic("bell")}</span>New price alert</h3><div class="sub">Checks today's price and the 7-day AI forecast</div>${pickers("al")}
    <div class="row"><div><label>When price goes</label><select id="al-dir"><option value="above">Above</option><option value="below">Below</option></select></div>
    <div><label>Target ₹/qtl</label><input id="al-t" type="number" inputmode="decimal"></div></div><div id="al-now" class="note">${ic("info")}<div class="muted">Loading today's price...</div></div><div class="err" id="al-err"></div><button class="primary wide" id="al-go">${ic("bell")}Create alert</button></div>
    <div class="card"><h3><span class="hi c-mint">${ic("check")}</span>Your alerts</h3><div class="sub">You get a notification when one triggers</div><div id="al-list"></div></div></div>`;
  bindPickers("al", async () => { const f = await api(`/api/forecast?crop=${pref.crop}&market=${pref.market}&days=7`); $("#al-t").value = Math.round(f.current * 1.1);
    $("#al-now").innerHTML = `${ic("info")}<div>${esc(pref.crop)} at ${esc(pref.market)} is <b>${rs(f.current)}</b> today; the 7-day forecast ranges ${rs(Math.min(...f.forecast.prices))} – ${rs(Math.max(...f.forecast.prices))}.</div>`; });
  $("#al-go").onclick = () => busy($("#al-go"), async () => {
    try { await post("/api/alerts", {crop: pref.crop, market: pref.market, target: +$("#al-t").value, direction: $("#al-dir").value}); toast("Alert created"); loadAlerts(); }
    catch (e) { $("#al-err").textContent = e.message; }
  });
  loadAlerts();
};
async function loadAlerts() {
  const a = await api("/api/alerts");
  $("#al-list").innerHTML = a.length ? `<div class="tbl"><table><thead><tr><th>Alert</th><th>Now</th><th>Status</th><th></th></tr></thead><tbody>${a.map(x => `<tr><td><div style="display:flex;gap:10px;align-items:center">${cropBadge(x.crop)}<div><b>${esc(x.crop)}</b> · ${esc(x.market)}<div class="muted small">${esc(x.direction)} ${rs(x.target)}</div></div></div></td>
    <td class="num">${rs(x.current)}</td><td><span class="pill ${x.hit_day === 0 ? "c-green" : x.hit_day ? "c-amber" : "c-blue"}">${esc(x.status)}</span></td>
    <td style="text-align:right"><button class="ghost iconbtn" style="width:34px;height:34px" aria-label="Delete alert" onclick="delAlert(${x.id})">${ic("x")}</button></td></tr>`).join("")}</tbody></table></div>`
    : empty("bell", "No alerts yet", "Set a target price and we'll tell you when the market gets there.");
  refreshBell(false);
}
window.delAlert = async id => { await api(`/api/alerts/${id}`, {method: "DELETE"}); toast("Alert deleted"); loadAlerts(); };

RENDER.demand = async () => {
  $("#view").innerHTML = head("Seasonal outlook", `${ic("bars")} Insights`, pickers("dm", false)) + `<div class="grid g2 anim" style="grid-template-columns:1.4fr 1fr">
    <div class="card"><h3><span class="hi c-blue">${ic("bars")}</span>Expected price by month</h3><div class="sub" id="dm-sub">Same months in past years applied to today’s price, ₹ per quintal</div><div class="chart" style="height:320px"><canvas id="dm-chart"></canvas></div></div><div class="card" id="dm-res"><div class="sk" style="height:300px"></div></div></div>`;
  bindPickers("dm", async () => {
    const d = await api(`/api/demand?crop=${pref.crop}`);
    if (!$("#dm-chart")) return;
    charts.dm?.destroy();
    charts.dm = new Chart($("#dm-chart"), {type: "bar", data: {labels: d.markets.map(m => m.market),
      datasets: d.markets[0].months.map((mo, i) => ({label: mo, data: d.markets.map(m => m.prices[i]), backgroundColor: ["#5eead4", "#60a5fa", "#a78bfa"][i], borderRadius: 6, barPercentage: .8, categoryPercentage: .7}))},
      options: {maintainAspectRatio: false, plugins: {legend: {position: "bottom", labels: {boxWidth: 8, boxHeight: 8, usePointStyle: true, pointStyle: "rectRounded"}}}, scales: {x: {grid: {display: false}}, y: {border: {display: false}}}}});
    const c = d.change_pct < -5 ? "c-amber" : d.change_pct > 5 ? "c-blue" : "c-mint";
    const mx = Math.max(...d.markets.map(m => Math.abs(m.vs_now_pct)), 1);
    $("#dm-res").innerHTML = `<h3><span class="hi ${c}">${ic("trend")}</span>Market signal</h3><div class="sub">${esc(pref.crop)}, change vs last 30 days</div>
      <div class="big ${c} num">${sgn(d.change_pct)}</div><div style="font-weight:700;margin-bottom:14px">${esc(d.signal)}</div>
      <table><tbody>${d.markets.map(m => `<tr><td>${esc(m.market)}</td><td style="width:45%"><div class="bar"><i style="width:${Math.abs(m.vs_now_pct) / mx * 100}%;background:${m.vs_now_pct < 0 ? "#fbbf24" : "#5eead4"}"></i></div></td>
        <td class="num ${m.vs_now_pct < 0 ? "c-amber" : "c-mint"}" style="text-align:right;font-weight:700">${sgn(m.vs_now_pct)}</td></tr>`).join("")}</tbody></table>
      <div class="small muted" style="margin-top:12px">${esc(d.basis)}</div>`;
  });
};

RENDER.quality = async () => {
  $("#view").innerHTML = head("Quality grading", `${ic("camera")} Tools`) + `<div class="grid g2 anim"><div class="card"><h3><span class="hi c-pink">${ic("camera")}</span>Grade produce from a photo</h3><div class="sub">Colour match and defect analysis</div>${pickers("q", false)}
    <label>Photo</label><label class="drop" id="q-drop" for="q-file" style="margin:0"><span class="fi">${ic("upload")}</span><b style="color:var(--text)">Tap to upload or drop a photo</b><span class="small">Close, well-lit, plain background</span></label>
    <input type="file" id="q-file" accept="image/*" class="hidden"><img id="q-prev" class="preview hidden" alt="Selected produce"><div class="err" id="q-err"></div>
    <button class="primary wide" id="q-go">${ic("sparkle")}Grade it</button></div><div class="card" id="q-res">${empty("camera", "No photo graded yet", "Upload a photo to get grade A, B or C with a score.")}</div></div>`;
  bindPickers("q", () => {});
  const setFile = f => { if (!f) return; const dt = new DataTransfer(); dt.items.add(f); $("#q-file").files = dt.files; $("#q-prev").src = URL.createObjectURL(f); $("#q-prev").classList.remove("hidden"); };
  $("#q-file").onchange = () => setFile($("#q-file").files[0]);
  const dz = $("#q-drop");
  dz.ondragover = e => { e.preventDefault(); dz.classList.add("over"); }; dz.ondragleave = () => dz.classList.remove("over");
  dz.ondrop = e => { e.preventDefault(); dz.classList.remove("over"); setFile(e.dataTransfer.files[0]); };
  $("#q-go").onclick = () => busy($("#q-go"), async () => {
    const f = $("#q-file").files[0]; if (!f) return $("#q-err").textContent = "Choose a photo first.";
    $("#q-err").textContent = ""; const fd = new FormData(); fd.append("crop", pref.crop); fd.append("image", f);
    try { const r = await post("/api/quality", fd), c = r.grade === "A" ? "c-green" : r.grade === "B" ? "c-amber" : "c-red";
      $("#q-res").innerHTML = `<h3>Result</h3><div class="sub">${esc(pref.crop)}</div><div class="big ${c}">Grade ${esc(r.grade)} <span class="muted" style="font-size:16px;letter-spacing:0">${r.score}/100</span></div><p class="muted">${esc(r.detail)}</p>
        ${r.colour_match != null ? `<div class="gauge">${gauge(r.score, "QUALITY SCORE")}</div><div class="kv"><div><span>Colour match</span><b class="num">${r.colour_match}%</b></div><div><span>Defect area</span><b class="num">${r.defect_pct}%</b></div></div>` : ""}`; }
    catch (e) { $("#q-err").textContent = e.message; }
  });
};

RENDER.spoilage = async () => {
  $("#view").innerHTML = head("Spoilage check", `${ic("thermo")} Tools`) + `<div class="grid g2 anim"><div class="card"><h3><span class="hi c-red">${ic("thermo")}</span>Transit or storage conditions</h3><div class="sub">Gradient Boosting risk model + Q10 shelf-life rule</div>${pickers("sp", false)}
    <div class="row"><div><label>${ic("thermo")} Temperature °C</label><input id="sp-t" type="number" inputmode="decimal" value="32"></div><div><label>${ic("drop")} Humidity %</label><input id="sp-h" type="number" inputmode="decimal" value="60"></div>
    <div><label>${ic("clock")} Hours since harvest</label><input id="sp-hr" type="number" inputmode="decimal" value="36"></div></div><div class="err" id="sp-err"></div>
    <button class="primary wide" id="sp-go">Check risk</button></div><div class="card" id="sp-res"><div class="sk" style="height:260px"></div></div></div>`;
  bindPickers("sp", () => $("#sp-go")?.click());
  $("#sp-go").onclick = async () => {
    try { const r = await post("/api/spoilage", {crop: pref.crop, temp: +$("#sp-t").value, humidity: +$("#sp-h").value, hours: +$("#sp-hr").value});
      const c = r.level === "High" ? "c-red" : r.level === "Medium" ? "c-amber" : "c-green";
      $("#sp-res").innerHTML = `<h3>Spoilage risk</h3><div class="sub">${esc(pref.crop)} at ${$("#sp-t").value}°C, ${$("#sp-h").value}% RH</div><div class="big ${c} num">${r.risk}% <span style="font-size:18px">${esc(r.level)}</span></div>
        <div class="meter"><i style="left:${Math.min(100, Math.max(0, r.risk))}%"></i></div><div class="muted small" style="display:flex;justify-content:space-between"><span>Low</span><span>Medium</span><span>High</span></div>
        <div class="kv"><div><span>Shelf life here</span><b class="num">${r.shelf_life_hours} h</b></div><div><span>Remaining</span><b class="num ${c}">${r.remaining_hours} h</b></div></div>
        <div class="note">${ic(r.level === "Low" ? "check" : "alert")}<div>${esc(r.tip)}</div></div>`; $("#sp-err").textContent = ""; }
    catch (e) { $("#sp-err").textContent = e.message; }
  };
  ["#sp-t", "#sp-h", "#sp-hr"].forEach(s => $(s).oninput = () => { clearTimeout(window._spT); window._spT = setTimeout(() => $("#sp-go").click(), 350); });
  $("#sp-go").click();
};

RENDER.models = async () => {
  const m = await api("/api/metrics");
  const best = m.price.best;
  const table = (res, cols, hi) => `<div class="tbl"><table><thead><tr><th>Model</th>${cols.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>${Object.entries(res).map(([k, v]) => `<tr><td><b>${esc(k)}</b>${k === hi ? ' <span class="pill c-green">Best</span>' : ""}</td>${cols.map(c => { const [a, b] = c.split(" "); return `<td class="num">${b ? v[a][b] : v[a]}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div>`;
  const tile = (icon, color, v, k, d) => `<div class="tile"><div class="top-row"><div class="ic ${color}">${ic(icon)}</div></div><div class="v num">${v}</div><div class="k">${k}</div><div class="d ${color}">${d}</div></div>`;
  $("#view").innerHTML = head("Model performance", `${ic("cpu")} Insights`) + `<div class="grid anim">
    <div class="tiles">${tile("box", "c-amber", m.data.rows.toLocaleString("en-IN"), "Dataset rows", esc(m.data.source))}
    ${tile("clock", "c-mint", `${esc(m.data.from.slice(0, 4))}–${esc(m.data.to.slice(0, 4))}`, "Period", `${esc(m.data.from)} to ${esc(m.data.to)}`)}
    ${tile("plant", "c-pink", `${m.data.crops} × ${m.data.markets}`, "Crops × mandis", "Tamil Nadu")}
    ${tile("cpu", "c-blue", `${m.price.results[best]["7-day"].MAPE}%`, "7-day error (MAPE)", esc(best))}</div>
    <div class="grid g2" style="grid-template-columns:1.3fr 1fr"><div class="card"><h3><span class="hi c-amber">${ic("trend")}</span>Price forecasting</h3><div class="sub">Test set: last ${m.price.test_days} days, ${m.price.test_rows.toLocaleString("en-IN")} rows</div>${table(m.price.results, ["1-day MAPE", "7-day MAE", "7-day RMSE", "7-day MAPE"], best)}</div>
      <div class="card"><h3><span class="hi c-mint">${ic("bars")}</span>7-day MAPE by model</h3><div class="sub">Lower is better</div><div class="chart"><canvas id="m-chart"></canvas></div></div></div>
    <div class="grid g2">
      <div class="card"><h3><span class="hi c-blue">${ic("box")}</span>Seasonal outlook</h3><div class="sub">Monthly price 1–3 months ahead, ${m.demand.test_months} test origins (reference only)</div>${table(m.demand.results, ["MAE", "RMSE", "MAPE"], m.demand.best)}</div>
      <div class="card"><h3><span class="hi c-red">${ic("thermo")}</span>Spoilage classifier</h3><div class="sub">${m.spoilage.samples.toLocaleString("en-IN")} samples</div>${table(m.spoilage.results, ["Accuracy", "F1", "ROC_AUC"])}</div></div></div>`;
  const names = Object.keys(m.price.results);
  charts.m = new Chart($("#m-chart"), {type: "bar", data: {labels: names, datasets: [{data: names.map(n => m.price.results[n]["7-day"].MAPE),
    backgroundColor: names.map(n => n === best ? "#5eead4" : "rgba(255,255,255,.12)"), borderRadius: 6, barPercentage: .65}]},
    options: {indexAxis: "y", maintainAspectRatio: false, plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => `MAPE ${c.raw}%`}}},
      scales: {x: {beginAtZero: true, border: {display: false}, ticks: {callback: v => v + "%"}}, y: {grid: {display: false}}}}});
};

if (ME || location.hash.startsWith("#trace/")) start().catch(() => logout());
else { api("/api/meta").then(m => { META = m; fixPref(); }).catch(() => {}); route(); }
