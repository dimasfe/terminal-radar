/* ============ terminal-radar — frontend ============ */
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const SIZE_CLASS = { Mikro: "s1", Kecil: "s2", Menengah: "s3", Besar: "s4" };
const SIZE_RANK = { Mikro: 1, Kecil: 2, Menengah: 3, Besar: 4 };
const NAT = ["NATIONAL", "NASIONAL", "NATIONAL"][LI];
const SCOPE_UI = {
  "Internasional": ["intl", "INTL", ["Proven to hire foreign workers", "Terbukti menerima pekerja asing", "Stellt nachweislich ausländische Fachkräfte ein"][LI]],
  "Internasional (indikasi)": ["intl-maybe", "INTL?", ["Multinational traits, no explicit evidence of hiring foreign workers yet", "Ciri multinasional, belum ada bukti eksplisit menerima pekerja asing", "Multinationale Merkmale, noch kein ausdrücklicher Nachweis"][LI]],
  "Nasional": ["nat", NAT, ["Has requirements that exclude foreign workers", "Ada syarat yang menutup pekerja asing", "Anforderungen schließen ausländische Fachkräfte aus"][LI]],
  "Nasional (indikasi)": ["nat-maybe", NAT + "?", ["No sign of hiring foreign workers", "Tidak ditemukan tanda menerima pekerja asing", "Keine Hinweise auf ausländische Fachkräfte"][LI]],
  "Tidak diketahui": ["unk", "?", tr("Tidak ada website untuk dianalisis")],
};
const scopeBadge = (c) => { const u = SCOPE_UI[c.scope] || SCOPE_UI["Tidak diketahui"]; return `<span class="badge ${u[0]}" title="${esc(u[2])}">${u[1]}</span>`; };
const SCOPE_RANK = { "Internasional": 4, "Internasional (indikasi)": 3, "Nasional (indikasi)": 2, "Nasional": 1 };

applyI18n();
const state = {
  center: { lat: -6.2088, lng: 106.8456 },
  radiusKm: 5,
  sectors: new Set(["umum"]),
  results: [], rejected: [], history: [],
  markers: new Map(),
  tab: "results",
  sort: { key: "distance_km", dir: 1 },
  filter: "",
  band: "all",
  scanning: false, controller: null, selected: null,
  settings: {},
};

/* ---------------- preferensi UI (localStorage) ---------------- */
const prefs = Object.assign({ pad: 10, accent: "#00ffa3", light: false, sidebarW: 360, resultsH: null }, JSON.parse(localStorage.getItem("radar-prefs") || "{}"));
function savePrefs() { localStorage.setItem("radar-prefs", JSON.stringify(prefs)); }
function hexToRgb(h) { const n = parseInt(h.slice(1), 16); return `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`; }
function applyPrefs() {
  const r = document.documentElement.style;
  r.setProperty("--pad", prefs.pad + "px");
  r.setProperty("--accent", prefs.accent);
  r.setProperty("--accent-rgb", hexToRgb(prefs.accent));
  r.setProperty("--sidebar-w", prefs.sidebarW + "px");
  if (prefs.resultsH) r.setProperty("--results-h", prefs.resultsH + "px");
  document.documentElement.classList.toggle("light", prefs.light);
  $("#padVal").textContent = prefs.pad; $("#setPad").value = prefs.pad; $("#setLight").checked = prefs.light;
  $$("#swatches button").forEach((b) => b.classList.toggle("on", b.dataset.accent === prefs.accent));
  if (window.tiles && tiles._light !== prefs.light) setTiles();
  if (window.circle) circle.setStyle({ color: prefs.accent });
}

/* ---------------- toast & log ---------------- */
function toast(msg, type = "ok", ms = 3500) {
  const t = document.createElement("div");
  t.className = "toast " + type; t.innerHTML = msg;
  $("#toasts").appendChild(t); setTimeout(() => t.remove(), ms);
}
function log(msg, level = "info") {
  const body = $("#consoleBody");
  const line = document.createElement("div");
  line.className = "l-" + level;
  line.innerHTML = `<time>${new Date().toLocaleTimeString("id-ID", { hour12: false })}</time>${esc(tr(msg))}`;
  body.appendChild(line);
  while (body.children.length > 300) body.firstChild.remove();
  body.scrollTop = body.scrollHeight;
}

/* ---------------- peta & radar ---------------- */
const map = L.map("map", { zoomControl: false, attributionControl: true }).setView(state.center, 13);
L.control.zoom({ position: "bottomright" }).addTo(map);
window.tiles = null;
function setTiles() {
  if (tiles) map.removeLayer(tiles);
  // Tile OpenStreetMap gratis tanpa API key; mode gelap dibuat lewat filter CSS (.leaflet-tile-pane).
  tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>', maxZoom: 19,
  }).addTo(map);
  tiles._light = prefs.light;
}
setTiles();

window.circle = L.circle(state.center, { radius: state.radiusKm * 1000, color: prefs.accent, weight: 0, fillOpacity: 0, interactive: false }).addTo(map);

const RadarLayer = L.Layer.extend({
  onAdd(m) {
    this._map = m;
    this._el = L.DomUtil.create("div", "radar leaflet-zoom-hide", m.getPanes().overlayPane);
    this._el.innerHTML = '<div class="sweep"></div><div class="ping"></div>';
    m.on("zoomend viewreset moveend", this.update, this);
    this.update();
  },
  onRemove(m) { this._el.remove(); m.off("zoomend viewreset moveend", this.update, this); },
  update() {
    if (!this._map) return;
    const c = this._map.latLngToLayerPoint(state.center);
    const lngOff = (state.radiusKm * 1000) / (111320 * Math.cos((state.center.lat * Math.PI) / 180));
    const e = this._map.latLngToLayerPoint([state.center.lat, state.center.lng + lngOff]);
    const r = Math.max(4, e.x - c.x);
    L.DomUtil.setPosition(this._el, L.point(c.x - r, c.y - r));
    this._el.style.width = this._el.style.height = 2 * r + "px";
  },
});
const radar = new RadarLayer().addTo(map);
const SCAN_COLOR = "rgb(" + getComputedStyle(document.documentElement).getPropertyValue("--scan-rgb").trim() + ")";
const scanLayer = L.layerGroup().addTo(map);      // bayangan area yang sudah dipindai
const historyLayer = L.layerGroup().addTo(map);   // perusahaan dari pindaian sebelumnya
const historyMarkers = new Map();
state.sheetIds = new Set();
state.scans = [];

const centerMarker = L.marker(state.center, {
  draggable: true, zIndexOffset: 2000,
  icon: L.divIcon({ className: "", html: '<div class="center-dot"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }),
}).addTo(map);
centerMarker.on("drag", (e) => setCenter(e.latlng, { silent: true }));
centerMarker.on("dragend", (e) => setCenter(e.target.getLatLng()));
map.on("click", (e) => { if (!state.scanning) setCenter(e.latlng); });

let reverseTimer;
function setCenter(latlng, { silent = false, fit = false, label = null } = {}) {
  state.center = { lat: +latlng.lat, lng: +latlng.lng };
  centerMarker.setLatLng(state.center);
  circle.setLatLng(state.center);
  radar.update();
  $("#lat").value = state.center.lat.toFixed(6);
  $("#lon").value = state.center.lng.toFixed(6);
  updateHud();
  if (fit) fitRadar();
  if (silent) return;
  checkCoverage();
  localStorage.setItem("radar-center", JSON.stringify({ ...state.center, r: state.radiusKm }));
  if (label) { $("#locLabel").textContent = label; $("#locQuery").value = label.replace(/^📍\s*/, ""); return; }
  clearTimeout(reverseTimer);
  reverseTimer = setTimeout(async () => {
    try {
      const r = await fetch(`/api/reverse?lat=${state.center.lat}&lon=${state.center.lng}&lang=${LANG}`).then((x) => x.json());
      if (r.name) { $("#locLabel").textContent = "📍 " + r.name; $("#locQuery").value = r.name; }
    } catch {}
  }, 600);
}
function setRadius(km, fit = false) {
  state.radiusKm = Math.min(50, Math.max(0.5, +km));
  $("#radius").value = state.radiusKm;
  $("#radiusVal").textContent = state.radiusKm.toFixed(1);
  circle.setRadius(state.radiusKm * 1000);
  radar.update();
  $$("#radiusPresets button").forEach((b) => b.classList.toggle("on", +b.dataset.r === state.radiusKm));
  updateHud();
  if (fit) fitRadar();
  localStorage.setItem("radar-center", JSON.stringify({ ...state.center, r: state.radiusKm }));
}
function fitRadar() { map.fitBounds(circle.getBounds(), { padding: [30, 30] }); }
function updateHud() {
  $("#hudCoords").textContent = `${state.center.lat.toFixed(4)}, ${state.center.lng.toFixed(4)} · R ${state.radiusKm.toFixed(1)} km`;
}

/* ---------------- kontrol sidebar ---------------- */
$("#radius").addEventListener("input", (e) => setRadius(e.target.value));
$("#radius").addEventListener("change", () => fitRadar());
$$("#radiusPresets button").forEach((b) => b.addEventListener("click", () => setRadius(b.dataset.r, true)));
["#lat", "#lon"].forEach((id) => $(id).addEventListener("change", () => setCenter({ lat: $("#lat").value, lng: $("#lon").value }, { fit: true })));
$("#minScore").addEventListener("input", (e) => ($("#minScoreVal").textContent = e.target.value));

$("#btnMyLoc").addEventListener("click", () => {
  if (!navigator.geolocation) return toast(t("t_geo_unsupported"), "warn");
  navigator.geolocation.getCurrentPosition(
    (p) => setCenter({ lat: p.coords.latitude, lng: p.coords.longitude }, { fit: true }),
    () => toast(t("t_geo_denied"), "warn"),
  );
});

async function searchLocation() {
  const q = $("#locQuery").value.trim();
  if (!q) return;
  const list = $("#locResults");
  list.innerHTML = `<li class="dim">${t("searching")}</li>`; list.classList.add("show");
  try {
    const res = await fetch("/api/geocode?q=" + encodeURIComponent(q) + "&lang=" + LANG).then((r) => r.json());
    if (!res.length) { list.innerHTML = `<li class="dim">${t("not_found")}</li>`; return; }
    list.innerHTML = res.map((r, i) => `<li data-i="${i}">${esc(r.name)}</li>`).join("");
    list.querySelectorAll("li").forEach((li) => li.addEventListener("click", () => {
      const r = res[li.dataset.i];
      setCenter({ lat: r.lat, lng: r.lon }, { fit: true, label: "📍 " + r.name });
      list.classList.remove("show");
    }));
  } catch { list.innerHTML = `<li class="dim">${t("search_failed")}</li>`; }
}
$("#btnLocSearch").addEventListener("click", searchLocation);
$("#locQuery").addEventListener("keydown", (e) => { if (e.key === "Enter") searchLocation(); });
document.addEventListener("click", (e) => { if (!e.target.closest(".search-box")) $("#locResults").classList.remove("show"); });

/* ---------------- dropdown chip (komponen umum) ---------------- */
// opts: { label, options:[{key,label,hint,short}], selected:Set, onChange(set), block, emptyText }
function makeDropdown(opts) {
  const el = document.createElement("div");
  el.className = "dchip" + (opts.block ? " block" : "");
  el.innerHTML = `<button type="button" class="dchip-btn"><span class="lbl"></span><b class="cnt"></b><span class="caret">▾</span></button>
    <div class="dmenu">${opts.options.map((o) => `<label><input type="checkbox" value="${esc(o.key)}" />${esc(o.label)}${o.hint ? `<small>${esc(o.hint)}</small>` : ""}</label>`).join("")}
      <div class="dmenu-actions"><button type="button" data-a="all">${t("select_all")}</button><button type="button" data-a="none">${t("clear")}</button></div></div>`;
  const sync = () => {
    const n = opts.selected.size;
    el.classList.toggle("on", n > 0);
    let text = opts.label;
    if (opts.block) text = n ? opts.options.filter((o) => opts.selected.has(o.key)).map((o) => o.short || o.label).join(", ") : opts.emptyText;
    el.querySelector(".lbl").textContent = text;
    el.querySelector(".cnt").textContent = !opts.block && n ? n : "";
    el.querySelectorAll("input").forEach((inp) => (inp.checked = opts.selected.has(inp.value)));
  };
  el.querySelector(".dchip-btn").addEventListener("click", (e) => {
    e.stopPropagation();
    const willOpen = !el.classList.contains("open");
    $$(".dchip.open").forEach((d) => d.classList.remove("open"));
    if (willOpen) {
      el.classList.add("open");
      el.querySelector(".dmenu").classList.toggle("right", !opts.block && el.offsetLeft > el.parentElement.clientWidth / 2);
    }
  });
  el.querySelector(".dmenu").addEventListener("click", (e) => e.stopPropagation());
  el.querySelectorAll("input").forEach((inp) => inp.addEventListener("change", () => {
    if (inp.checked) opts.selected.add(inp.value); else opts.selected.delete(inp.value);
    sync(); opts.onChange(opts.selected);
  }));
  el.querySelectorAll(".dmenu-actions button").forEach((b) => b.addEventListener("click", () => {
    opts.selected.clear();
    if (b.dataset.a === "all") opts.options.forEach((o) => opts.selected.add(o.key));
    sync(); opts.onChange(opts.selected);
  }));
  sync();
  return el;
}
document.addEventListener("click", () => $$(".dchip.open").forEach((d) => d.classList.remove("open")));

/* ---------------- sektor ---------------- */
state.subsectors = {};
function saveSectors() {
  localStorage.setItem("radar-sectors", JSON.stringify([...state.sectors]));
  const subs = Object.fromEntries(Object.entries(state.subsectors).map(([k, v]) => [k, [...v]]));
  localStorage.setItem("radar-subsectors", JSON.stringify(subs));
  const n = state.sectors.size;
  $("#sectorCount").textContent = n ? t("selected_n", { n }) : t("none_selected");
}
function toggleSector(key, on) { if (on) state.sectors.add(key); else state.sectors.delete(key); }
async function loadSectors() {
  const list = await fetch("/api/sectors").then((r) => r.json());
  const box = $("#sectorChips");
  box.innerHTML = "";
  const saved = JSON.parse(localStorage.getItem("radar-sectors") || "null");
  if (saved?.length) state.sectors = new Set(saved);
  const savedSubs = JSON.parse(localStorage.getItem("radar-subsectors") || "{}");
  list.forEach((s) => {
    if (s.subs) {
      const sel = new Set(savedSubs[s.key] || []);
      if (state.sectors.has(s.key) && !sel.size) s.default_subs.forEach((x) => sel.add(x));
      state.subsectors[s.key] = sel;
      const dd = makeDropdown({
        label: tr(s.label), options: s.subs.map((o) => ({ ...o, label: tr(o.label) })), selected: sel,
        onChange: (set) => { toggleSector(s.key, set.size > 0); saveSectors(); },
      });
      dd.title = t("pick_subs");
      box.appendChild(dd);
    } else {
      const b = document.createElement("button");
      b.dataset.k = s.key; b.title = s.keywords.join(", "); b.textContent = tr(s.label);
      b.classList.toggle("on", state.sectors.has(s.key));
      b.addEventListener("click", () => {
        toggleSector(s.key, !state.sectors.has(s.key));
        b.classList.toggle("on", state.sectors.has(s.key)); saveSectors();
      });
      box.appendChild(b);
    }
  });
  saveSectors();
}
$("#grpCompany .group-head").addEventListener("click", () => $("#grpCompany").classList.toggle("open"));

/* ---------------- skala (dropdown multi-pilih) ---------------- */
state.sizes = new Set(JSON.parse(localStorage.getItem("radar-sizes") || "[]"));
$("#sizeDropdown").appendChild(makeDropdown({
  block: true, label: t("size"), emptyText: t("all_sizes"), selected: state.sizes,
  options: [
    { key: "Mikro", label: t("sz_micro"), hint: t("emp", { r: "1–10" }) },
    { key: "Kecil", label: t("sz_small"), hint: t("emp", { r: "11–50" }) },
    { key: "Menengah", label: t("sz_medium"), hint: t("emp", { r: "51–250" }) },
    { key: "Besar", label: t("sz_large"), hint: t("emp", { r: "250+" }) },
  ],
  onChange: (set) => localStorage.setItem("radar-sizes", JSON.stringify([...set])),
}));

/* ---------------- marker ---------------- */
function blipIcon(cls) { return L.divIcon({ className: "", html: `<div class="blip ${cls}"></div>`, iconSize: [12, 12], iconAnchor: [6, 6] }); }
function addContact(ev) {
  if (state.markers.has(ev.id)) return;
  const m = L.marker([ev.lat, ev.lon], { icon: blipIcon("contact") }).addTo(map);
  m.bindTooltip(esc(ev.name), { direction: "top", offset: [0, -6] });
  state.markers.set(ev.id, m);
}
function markCompany(c) {
  let m = state.markers.get(c.id);
  if (!m) { m = L.marker([c.lat, c.lon]).addTo(map); state.markers.set(c.id, m); }
  const hm = historyMarkers.get(c.id);
  if (hm) { historyLayer.removeLayer(hm); historyMarkers.delete(c.id); }
  m.setIcon(blipIcon(`${SIZE_CLASS[c.size_label]} ${c.email_hr ? "hr" : ""} ${sheetClass(c.id, true)}`));
  m.setZIndexOffset(SIZE_RANK[c.size_label] * 100);
  m.unbindTooltip();
  m.bindTooltip(`<b>${esc(c.name)}</b><br><span class="dim">${esc(tr(c.sector))} · ${esc(tr(c.size_label))}</span>`, { direction: "top", offset: [0, -6] });
  m.off("click").on("click", () => selectCompany(c.id, false));
}
function markRejected(id) {
  const m = state.markers.get(id);
  if (!m) return;
  m.setIcon(blipIcon("dead"));
  setTimeout(() => { map.removeLayer(m); state.markers.delete(id); }, 1300);
}
function clearMarkers() { state.markers.forEach((m) => map.removeLayer(m)); state.markers.clear(); drawHistory(); }
const markerOf = (id) => state.markers.get(id) || historyMarkers.get(id);
function sheetClass(id, fresh) { return state.sheetIds.has(id) ? "insheet" : fresh ? "fresh" : "known"; }

/* ---------------- lapisan: area dipindai & riwayat ---------------- */
function drawScans() {
  scanLayer.clearLayers();
  state.scans.forEach((s) => L.circle([s.lat, s.lon], {
    radius: s.radius_m, color: SCAN_COLOR, weight: 1, dashArray: "5 5", opacity: 0.7,
    fillColor: SCAN_COLOR, fillOpacity: 0.1, interactive: false,
  }).addTo(scanLayer));
  $("#cntScans").textContent = state.scans.length;
}
function drawHistory() {
  historyLayer.clearLayers(); historyMarkers.clear();
  (state.history || []).forEach((c) => {
    if (c.lat == null || state.markers.has(c.id)) return;
    const m = L.marker([c.lat, c.lon], { icon: blipIcon(`${SIZE_CLASS[c.size_label] || "s1"} ${sheetClass(c.id, false)}`), zIndexOffset: -500 });
    m.bindTooltip(`<b>${esc(c.name)}</b><br><span class="dim">${esc(tr(c.sector))} · ${state.sheetIds.has(c.id) ? t("in_sheets") : t("not_in_sheets")}</span>`, { direction: "top", offset: [0, -6] });
    m.on("click", () => selectCompany(c.id, false));
    m.addTo(historyLayer); historyMarkers.set(c.id, m);
  });
  const all = new Map((state.history || []).map((c) => [c.id, c]));
  state.results.forEach((c) => all.set(c.id, c));
  let inSheet = 0; all.forEach((c, id) => { if (state.sheetIds.has(id)) inSheet++; });
  $("#cntSheet").textContent = inSheet;
  $("#cntKnown").textContent = all.size - inSheet;
}
function refreshScanMarkers() { state.results.forEach(markCompany); applyMarkerBand(); }
function checkCoverage() {
  const here = L.latLng(state.center);
  const hits = state.scans.filter((s) => here.distanceTo([s.lat, s.lon]) <= s.radius_m);
  const el = $("#coverageHint");
  el.hidden = !hits.length;
  if (hits.length) {
    const last = hits.reduce((a, b) => (a.created_at > b.created_at ? a : b));
    el.textContent = t("coverage", { n: hits.length, at: last.created_at, r: (last.radius_m / 1000).toFixed(1), v: last.valid });
  }
}
async function loadMapState(refresh = false) {
  try {
    const d = await fetch("/api/map-state" + (refresh ? "?refresh=true" : "")).then((r) => r.json());
    state.sheetIds = new Set(d.sheet_ids);
    state.scans = d.scans;
    state.history = d.companies;
    if (d.sheet_error) log(t("l_sheet_unreadable") + d.sheet_error, "warn");
    drawScans(); drawHistory(); refreshScanMarkers(); checkCoverage(); renderTable();
  } catch (e) { log(t("l_layers_failed") + e, "warn"); }
}
$("#lyScans").addEventListener("change", (e) => (e.target.checked ? map.addLayer(scanLayer) : map.removeLayer(scanLayer)));
$("#lyHistory").addEventListener("change", (e) => (e.target.checked ? map.addLayer(historyLayer) : map.removeLayer(historyLayer)));

/* ---------------- pemindaian ---------------- */
function setStat(id, v) { $(id).textContent = v; }
function refreshStats() {
  setStat("#stValid", state.results.length);
  setStat("#stRejected", state.rejected.length);
  setStat("#stEmail", state.results.filter((c) => c.email || c.email_hr).length);
  setStat("#stHr", state.results.filter((c) => c.email_hr).length);
  setStat("#stIntl", state.results.filter((c) => (c.scope || "").startsWith("Internasional")).length);
  $("#tabCountResults").textContent = state.results.length;
  $("#tabCountRejected").textContent = state.rejected.length;
}

function payload() {
  const sources = [];
  if ($("#srcOsm").checked) sources.push("osm");
  if ($("#srcGoogle").checked && !$("#srcGoogle").closest("[hidden]")) sources.push("google");
  return {
    lat: state.center.lat, lon: state.center.lng, radius_m: state.radiusKm * 1000,
    sources, sectors: [...state.sectors],
    keywords: $("#keywords").value.split(",").map((s) => s.trim()).filter(Boolean),
    min_score: +$("#minScore").value, sizes: [...state.sizes],
    subsectors: Object.fromEntries(Object.entries(state.subsectors).map(([k, v]) => [k, [...v]])),
    require_email: $("#reqEmail").checked, scope: $("#scope").value, hr_only: $("#hrOnly").checked,
    crawl_websites: $("#optCrawl").checked, auto_sheet: $("#autoSheet").checked,
    max_results: +$("#maxResults").value || 300,
  };
}

async function startScan() {
  if (state.scanning) { state.controller?.abort(); return; }
  const body = payload();
  if (!body.sources.length) return toast(t("t_need_source"), "warn");
  if (!body.sectors.length && !body.keywords.length) return toast(t("t_need_sector"), "warn");

  state.results = []; state.rejected = []; state.selected = null;
  clearMarkers(); closeDetail(); refreshStats(); setStat("#stContacts", 0);
  $("#progressBar").style.width = "0%";
  switchTab("results");
  setScanning(true);
  fitRadar();

  state.controller = new AbortController();
  try {
    const res = await fetch("/api/scan", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body), signal: state.controller.signal,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let idx;
      while ((idx = buf.indexOf("\n\n")) >= 0) {
        const chunk = buf.slice(0, idx); buf = buf.slice(idx + 2);
        const line = chunk.split("\n").find((l) => l.startsWith("data: "));
        if (line) handleEvent(JSON.parse(line.slice(6)));
      }
    }
  } catch (e) {
    if (e.name === "AbortError") { log(t("l_stopped"), "warn"); toast(t("t_stopped"), "warn"); }
    else { log(String(e), "error"); toast(t("t_failed") + esc(e.message), "error"); }
  } finally {
    setScanning(false);
  }
}

let renderTimer;
function scheduleRender() { clearTimeout(renderTimer); renderTimer = setTimeout(renderTable, 120); }

function handleEvent(ev) {
  switch (ev.type) {
    case "log": log(ev.msg, ev.level); break;
    case "phase":
      $("#hudPhase").textContent = t(ev.phase === "collect" ? "ph_collect" : "ph_analyze");
      log(ev.msg, "ok");
      break;
    case "contact":
      addContact(ev);
      setStat("#stContacts", state.markers.size);
      break;
    case "company":
      ev.data._new = true;
      state.results.push(ev.data); markCompany(ev.data); refreshStats(); scheduleRender();
      break;
    case "rejected":
      state.rejected.push(ev); markRejected(ev.id); refreshStats();
      if (state.tab === "rejected") scheduleRender();
      break;
    case "update": {
      const c = state.results.find((x) => x.id === ev.id);
      if (c) { Object.assign(c, ev.patch); scheduleRender(); if (state.selected === c.id) selectCompany(c.id, false); }
      break;
    }
    case "progress":
      $("#progressBar").style.width = ((ev.done / Math.max(1, ev.total)) * 100).toFixed(1) + "%";
      $("#hudPhase").textContent = t("ph_progress", { d: ev.done, t: ev.total });
      state.analysing = ev.done < ev.total;
      break;
    case "done": {
      const s = ev.stats || {};
      setTimeout(() => loadMapState(!!s.sheet), 300);
      state.scanStatus = "done"; state.lastStats = s;
      $("#hudPhase").textContent = t("ph_done");
      if (!s.valid) {
        toast(s.contacts ? t("t_none_valid", { r: s.rejected }) : t("t_no_signal"), "warn", 9000);
        $("#progressBar").style.width = "100%";
        renderTable();
        break;
      }
      $("#progressBar").style.width = "100%";
      toast(t("t_done", { v: s.valid ?? 0, h: s.with_hr ?? 0, i: s.international ?? 0 }) +
        (s.sheet ? t("t_done_sheet", { a: s.sheet.added, b: s.sheet.branches }) : ""), "ok", 9000);
      renderTable();
      break;
    }
  }
}

let timerId = null;
function fmtElapsed(ms) { const s = Math.floor(ms / 1000); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; }
function setScanning(on) {
  state.scanning = on;
  clearInterval(timerId);
  if (on) {
    state.scanStart = Date.now(); state.scanStatus = "running";
    const tick = () => ($("#hudTimer").textContent = "⏱ " + fmtElapsed(Date.now() - state.scanStart));
    tick(); timerId = setInterval(tick, 1000);
    state.lastStats = null; renderTable();
  } else {
    if (state.scanStatus === "running") state.scanStatus = "stopped";
    if (state.scanStart) $("#hudTimer").textContent = "⏱ " + fmtElapsed(Date.now() - state.scanStart) + " " + t("total");
    renderTable();
  }
  document.body.classList.toggle("scanning", on);
  $("#scanLabel").textContent = t(on ? "scan_stop" : "scan_start");
  centerMarker.dragging[on ? "disable" : "enable"]();
  if (!on && state.analysing) { state.analysing = false; $("#hudPhase").textContent = t("idle"); }
}
$("#btnScan").addEventListener("click", startScan);

/* ---------------- tabel ---------------- */
const COLUMNS = {
  results: [
    { key: "name", label: t("col_company") },
    { key: "size_label", label: t("col_size"), sort: (c) => SIZE_RANK[c.size_label] },
    { key: "scope", label: t("col_scope"), sort: (c) => SCOPE_RANK[c.scope] || 0 },
    { key: "phone", label: t("col_phone") },
    { key: "email_hr", label: t("col_email"), sort: (c) => (c.email_hr ? 3 : c.email_mgmt ? 2 : c.email ? 1 : 0) },
    { key: "address", label: t("col_address") },
    { key: "reviews", label: t("col_reviews"), sort: (c) => c.reviews ?? -1 },
    { key: "legit_score", label: t("col_score") },
    { key: "distance_km", label: t("col_distance") },
    { key: "maps_url", label: "Maps", nosort: true },
  ],
  rejected: [
    { key: "name", label: t("col_name") },
    { key: "reason", label: t("col_reason") },
    { key: "legit_score", label: t("col_score") },
    { key: "address", label: t("col_address") },
    { key: "maps_url", label: "Maps", nosort: true },
  ],
};
COLUMNS.history = COLUMNS.results;

const scoreBand = (s) => (s >= 70 ? "hi" : s >= 50 ? "mid" : "lo");
const BAND_LABEL = { hi: t("band_lbl_hi"), mid: t("band_lbl_mid"), lo: t("band_lbl_lo") };

function textFiltered() {
  const src = state.tab === "results" ? state.results : state.tab === "rejected" ? state.rejected : state.history;
  const f = state.filter.toLowerCase();
  return f ? src.filter((r) => [r.name, r.sector, tr(r.sector), r.category, r.email, r.email_hr, r.address, r.reason, tr(r.reason), r.scope, tr(r.scope)].join(" ").toLowerCase().includes(f)) : src.slice();
}

function updateBandCounts(rows) {
  const n = { hi: 0, mid: 0, lo: 0 };
  rows.forEach((r) => n[scoreBand(r.legit_score)]++);
  $("#cntAll").textContent = rows.length;
  $("#cntHi").textContent = n.hi; $("#cntMid").textContent = n.mid; $("#cntLo").textContent = n.lo;
}

function applyMarkerBand() {
  // redupkan blip di peta yang tidak masuk kategori skor terpilih
  state.results.forEach((c) => {
    const m = state.markers.get(c.id);
    if (m) m.setOpacity(state.band === "all" || scoreBand(c.legit_score) === state.band ? 1 : 0.12);
  });
}

function currentRows() {
  const base = textFiltered();
  updateBandCounts(base);
  let rows = state.band === "all" ? base : base.filter((r) => scoreBand(r.legit_score) === state.band);
  const col = COLUMNS[state.tab].find((c) => c.key === state.sort.key);
  if (col) {
    const get = col.sort || ((r) => r[col.key] ?? "");
    rows.sort((a, b) => { const x = get(a), y = get(b); return (x > y ? 1 : x < y ? -1 : 0) * state.sort.dir; });
  }
  return rows;
}

function scoreCls(s) { return s >= 70 ? "hi" : s >= 50 ? "mid" : "lo"; }
const isWeb = (u) => /^https?:\/\//i.test(u || "");  // tolak javascript: dll. dari data hasil crawl
const mapLink = (u) => (isWeb(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener" onclick="event.stopPropagation()">${t("open")}</a>` : "");

function renderTable() {
  const cols = COLUMNS[state.tab];
  $("#thead").innerHTML = "<tr>" + cols.map((c) =>
    `<th data-k="${c.key}" class="${state.sort.key === c.key ? "sorted" : ""}">${c.label}${state.sort.key === c.key ? (state.sort.dir > 0 ? " ↑" : " ↓") : ""}</th>`).join("") + "</tr>";
  $$("#thead th").forEach((th) => th.addEventListener("click", () => {
    const col = cols.find((c) => c.key === th.dataset.k);
    if (col.nosort) return;
    state.sort = { key: col.key, dir: state.sort.key === col.key ? -state.sort.dir : 1 };
    renderTable();
  }));

  const rows = currentRows();
  applyMarkerBand();
  $("#empty").classList.toggle("hide", rows.length > 0);
  if (!rows.length) $("#emptyText").innerHTML = emptyMessage();
  if (state.tab === "rejected") {
    $("#tbody").innerHTML = rows.map((r) => `<tr data-id="${esc(r.id)}">
      <td><div class="name">${esc(r.name)}</div></td>
      <td>${esc(tr(r.reason))}</td>
      <td><span class="score ${scoreCls(r.legit_score)}">${r.legit_score}</span></td>
      <td class="addr">${esc(r.address)}</td>
      <td>${mapLink(r.maps_url)}</td></tr>`).join("");
    return;
  }
  $("#tbody").innerHTML = rows.map((c) => `<tr data-id="${esc(c.id)}" class="${c._new ? "new" : ""} ${state.selected === c.id ? "active" : ""}">
    <td><div class="name">${esc(c.name)}${state.sheetIds.has(c.id) ? `<span class="badge sheet" title="${t("in_sheets_badge_t")}">✓ Sheets</span>` : ""}</div><div class="sub">${esc(tr(c.sector))}${c.category ? " · " + esc(c.category) : ""}</div></td>
    <td><span class="badge ${SIZE_CLASS[c.size_label]}">${esc(tr(c.size_label))}</span><div class="sub">${esc(tr(c.employee_estimate))}</div></td>
    <td>${scopeBadge(c)}</td>
    <td class="mono">${esc(c.phone) || '<span class="dim">—</span>'}</td>
    <td>${c.email_hr ? `<div><span class="badge hr">${t("st_hr")}</span> ${esc(c.email_hr)}</div>` : ""}${c.email_mgmt ? `<div class="sub">${t("mgmt")}: ${esc(c.email_mgmt)}</div>` : ""}${c.email ? `<div class="${c.email_hr || c.email_mgmt ? "sub" : ""}">${esc(c.email)}</div>` : ""}${!c.email && !c.email_hr && !c.email_mgmt ? '<span class="dim">—</span>' : ""}</td>
    <td class="addr">${esc(c.address)}</td>
    <td class="mono">${c.rating ? "★ " + c.rating + " · " : ""}${c.reviews ?? "—"}</td>
    <td><span class="score ${scoreCls(c.legit_score)}">${c.legit_score}</span></td>
    <td class="mono">${c.distance_km} km</td>
    <td>${mapLink(c.maps_url)}</td></tr>`).join("");
  rows.forEach((c) => delete c._new);
  $$("#tbody tr").forEach((tr) => tr.addEventListener("click", () => selectCompany(tr.dataset.id, true)));
}

function emptyMessage() {
  if (state.band !== "all" && textFiltered().length)
    return t("em_band", { b: BAND_LABEL[state.band] });
  if (state.filter) return t("em_filter", { f: esc(state.filter) });
  if (state.tab === "history") return t("em_history");
  if (state.tab === "rejected") return t(state.scanning ? "em_rej_running" : "em_rej_none");
  if (state.scanning) return t("em_scanning");
  const s = state.lastStats || {};
  if (state.scanStatus === "done" && !s.contacts && s.source_failed)
    return t("em_src_failed");
  if (state.scanStatus === "done" && !s.contacts)
    return t("em_no_signal");
  if (state.scanStatus === "done")
    return t("em_none_valid", { c: s.contacts, r: s.rejected });
  if (state.scanStatus === "stopped") return t("em_stopped");
  return t("em_idle");
}

function switchTab(tab) {
  state.tab = tab;
  $$("#tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  if (tab === "rejected" && state.sort.key === "distance_km") state.sort = { key: "legit_score", dir: -1 };
  if (tab !== "rejected" && !COLUMNS.results.some((c) => c.key === state.sort.key)) state.sort = { key: "distance_km", dir: 1 };
  $("#btnClearHistory").hidden = tab !== "history";
  if (tab === "history") loadHistory(); else renderTable();
}
$$("#tabs button").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
$("#tableFilter").addEventListener("input", (e) => { state.filter = e.target.value; renderTable(); });
$$("#scoreFilter button[data-band]").forEach((b) => b.addEventListener("click", () => {
  state.band = b.dataset.band;
  $$("#scoreFilter button[data-band]").forEach((x) => x.classList.toggle("on", x === b));
  renderTable();
}));
$("#btnScoreInfo").addEventListener("click", () => $("#scoreInfo").showModal());

function updateMinScoreHint() {
  const v = +$("#minScore").value;
  const txt = t(v >= 70 ? "ms_hi" : v >= 50 ? "ms_mid" : v > 0 ? "ms_lo" : "ms_zero");
  $("#minScoreHint").innerHTML = `${t("ms_line", { v, txt })} <a href="#" id="lnkScoreInfo" style="color:var(--accent)">${t("ms_link")}</a>`;
  $("#lnkScoreInfo").onclick = (e) => { e.preventDefault(); $("#scoreInfo").showModal(); };
}
$("#minScore").addEventListener("input", updateMinScoreHint);
updateMinScoreHint();

async function loadHistory() {
  state.history = await fetch("/api/companies").then((r) => r.json());
  renderTable();
}

/* ---------------- detail ---------------- */
function findCompany(id) { return state.results.find((c) => c.id === id) || state.history.find((c) => c.id === id); }
function selectCompany(id, fly) {
  const c = findCompany(id);
  if (!c) return;
  markerOf(state.selected)?.getElement()?.querySelector(".blip")?.classList.remove("selected");
  state.selected = id;
  markerOf(id)?.getElement()?.querySelector(".blip")?.classList.add("selected");
  $$("#tbody tr").forEach((tr) => tr.classList.toggle("active", tr.dataset.id === id));
  if (fly) map.flyTo([c.lat, c.lon], Math.max(map.getZoom(), 16), { duration: 0.8 });
  const link = (u, t) => (isWeb(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || u)}</a>` : '<span class="dim">—</span>');
  $("#detail").innerHTML = `
    <div class="detail-head">
      <div><h3>${esc(c.name)}</h3><div class="dim">${esc(tr(c.sector))}${c.category ? " · " + esc(c.category) : ""}</div></div>
      <button class="icon-btn" onclick="closeDetail()">✕</button>
    </div>
    <div class="detail-body">
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <span class="badge ${SIZE_CLASS[c.size_label]}">${esc(tr(c.size_label))} · ${esc(tr(c.employee_estimate))}</span>
        ${c.email_hr ? `<span class="badge hr">${t("hr_found")}</span>` : ""}
        <span class="badge" style="color:var(--muted)">${esc(c.source)}</span>
      </div>
      <dl class="kv">
        <dt>${t("d_phone")}</dt><dd>${c.phone ? `<a href="tel:${esc(c.phone)}">${esc(c.phone)}</a>` : '<span class="dim">—</span>'}</dd>
        <dt>${t("d_hr")}</dt><dd>${c.email_hr ? `<a href="mailto:${esc(c.email_hr)}">${esc(c.email_hr)}</a>` : '<span class="dim">—</span>'}</dd>
        <dt>${t("d_mgmt")}</dt><dd>${c.email_mgmt ? `<a href="mailto:${esc(c.email_mgmt)}">${esc(c.email_mgmt)}</a>` : '<span class="dim">—</span>'}</dd>
        <dt>${t("d_main")}</dt><dd>${c.email ? `<a href="mailto:${esc(c.email)}">${esc(c.email)}</a>` : '<span class="dim">—</span>'}</dd>
        ${otherEmails(c).length ? `<dt>${t("d_other")}</dt><dd>${otherEmails(c).map(esc).join("<br>")}</dd>` : ""}
        <dt>${t("d_address")}</dt><dd>${esc(c.address) || '<span class="dim">—</span>'}</dd>
        <dt>Website</dt><dd>${link(c.website)}</dd>
        <dt>${t("d_careers")}</dt><dd>${link(c.careers_url, t("d_careers_l"))}</dd>
        <dt>LinkedIn</dt><dd>${link(c.linkedin, t("d_linkedin_l"))}</dd>
        <dt>Google Sheets</dt><dd>${state.sheetIds.has(c.id) ? `<span class="badge sheet" style="margin:0">${t("d_recorded")}</span>` : `<span class="dim">${t("d_not_sent")}</span>`}</dd>
        <dt>Google Maps</dt><dd>${link(c.maps_url, t("d_maps_l"))}</dd>
        ${c.group_note ? `<dt>${t("d_group")}</dt><dd><span class="badge group">${t("group_badge")}</span><div class="dim" style="font-size:12px;margin-top:4px">${esc(c.group_note.split("; ").map(tr).join("; "))}</div></dd>` : ""}
        <dt>Rating</dt><dd>${c.rating ? `★ ${c.rating} (${t("d_reviews", { r: c.reviews })})` : '<span class="dim">—</span>'}</dd>
        <dt>${t("d_distance")}</dt><dd>${t("d_from_center", { d: c.distance_km })}</dd>
      </dl>
      <div class="section-label">${t("d_scope")} · ${esc(tr(c.scope || "Tidak diketahui"))}${c.scope_confidence && c.scope_confidence !== "-" ? ` · ${t("d_confidence")} ` + esc(tr(c.scope_confidence)) : ""}</div>
      <div>${scopeBadge(c)} <span class="dim" style="font-size:12px">${esc((SCOPE_UI[c.scope] || SCOPE_UI["Tidak diketahui"])[2])}</span></div>
      <ul class="signals">${(c.scope_signals || []).map((s) => `<li>${esc(tr(s))}</li>`).join("")}</ul>
      <div class="section-label">${t("d_legit")} · ${c.legit_score}/100</div>
      <div class="meter"><i style="width:${c.legit_score}%"></i></div>
      <ul class="signals">${(c.legit_signals || []).map((s) => `<li>${esc(tr(s))}</li>`).join("")}</ul>
      <div class="section-label">${t("d_size_sig")}</div>
      <ul class="signals">${(c.size_signals || []).map((s) => `<li>${esc(tr(s))}</li>`).join("") || `<li>${t("d_size_none")}</li>`}</ul>
    </div>`;
  $("#detail").classList.add("open");
}
function otherEmails(c) { return (c.emails || []).filter((e) => ![c.email, c.email_hr, c.email_mgmt].includes(e)); }
function closeDetail() { $("#detail").classList.remove("open"); }
window.closeDetail = closeDetail;
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDetail(); });

/* ---------------- ekspor & sheets ---------------- */
function rowsForExport() {
  // ikuti tampilan yang sedang difilter (teks & kategori skor); tab Ditolak → ekspor tab Hasil
  if (state.tab === "rejected") return state.results;
  return currentRows();
}
$("#btnExport").addEventListener("click", (e) => {
  e.stopPropagation();
  const wrap = $("#exportMenu");
  wrap.classList.toggle("up", innerHeight - wrap.getBoundingClientRect().bottom < 200);  // panel hasil terlalu pendek
  wrap.classList.toggle("open");
});
document.addEventListener("click", () => $("#exportMenu").classList.remove("open"));
$$("#exportMenu .menu button").forEach((b) => b.addEventListener("click", async (e) => {
  e.stopPropagation();
  $("#exportMenu").classList.remove("open");
  const rows = rowsForExport();
  if (!rows.length) return toast(t("t_no_export"), "warn");
  const fmt = b.dataset.fmt;
  const btn = $("#btnExport"); btn.disabled = true;
  try {
    const r = await fetch("/api/export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ fmt, companies: rows }) });
    if (!r.ok) throw new Error((await r.json()).detail || r.status);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob());
    a.download = `terminal-radar-${new Date().toISOString().slice(0, 10)}.${fmt}`;
    a.click();
    toast(t("t_exported", { n: rows.length, f: fmt }));
  } catch (err) { toast(t("t_export_failed") + esc(err.message), "error"); }
  finally { btn.disabled = false; }
}));

/* ---------------- riwayat: hapus ---------------- */
$("#btnClearHistory").addEventListener("click", async () => {
  if (!confirm(t("confirm_clear"))) return;
  await fetch("/api/companies", { method: "DELETE" });
  await fetch("/api/scans", { method: "DELETE" });
  state.history = [];
  toast(t("t_cleared"));
  await loadMapState();
  loadHistory();
});

/* ---------------- arti penanda & versi ---------------- */
$("#btnLegend").addEventListener("click", () => $("#legendInfo").showModal());
async function loadVersion() {
  try {
    const v = await fetch("/api/version").then((r) => r.json());
    $("#appVersion").textContent = v.version;
    if (v.copyright_url) { $("#copyLink").href = v.copyright_url; $("#copyLink").textContent = v.copyright; }
    $("#changelogBody").innerHTML = `<p class="hint">${esc(v.name)} v${esc(v.version)} · ${t("made_by")} ${esc(v.author)} · ${esc(v.copyright)}</p>` +
      v.changelog.map((c) => `<div class="cl-ver"><h3>v${esc(c.version)}<small>${esc(c.date)} · ${esc(c.title)}</small></h3><ul>${c.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul></div>`).join("");
  } catch {}
}
$("#btnVersion").addEventListener("click", () => $("#changelog").showModal());

/* ---------------- pengaturan ---------------- */
async function loadSettings() {
  const s = await fetch("/api/settings").then((r) => r.json());
  state.settings = s;
  $("#keyHint").textContent = s.google_api_key_set ? t("key_saved", { h: s.google_api_key_hint }) : t("key_unset");
  $("#setMaxCalls").value = s.max_google_calls;
  $("#setSheet").value = s.sheet_id || "";
  $("#setCreds").value = s.credentials_path || "";
  $("#saHint").innerHTML = s.credentials_found
    ? t("creds_found", { e: esc(s.service_account_email) })
    : t("creds_missing");
  const gb = $("#googleBadge");
  gb.textContent = s.google_api_key_set ? "API key ✓" : t("needs_key");
  gb.classList.toggle("ok", s.google_api_key_set);
  $("#ckCreds").classList.toggle("done", !!s.credentials_found);
  $("#ckSheet").classList.toggle("done", !!s.sheet_id);
  $("#ckTest").classList.toggle("done", !!state.sheetTested);
  $("#credsPath").textContent = s.credentials_dir || "credentials";
  $("#saEmail").textContent = s.service_account_email || t("sa_pending");
  if (!s.credentials_found || !s.sheet_id) $("#sheetGuide").open = true;
  const sheetOk = s.sheet_id && s.credentials_found;
  $("#sheetHint").textContent = t(sheetOk ? "sheet_hint_ok" : "sheet_hint_unset");
}
$$("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
  const txt = $("#" + b.dataset.copy).textContent.trim();
  try { await navigator.clipboard.writeText(txt); toast(t("t_copied") + esc(txt)); } catch { toast(t("t_copy_failed"), "warn"); }
}));
$("#btnSettings").addEventListener("click", () => { loadSettings(); $("#settings").showModal(); });
$("#btnSaveSettings").addEventListener("click", async () => {
  const body = {
    sheet_id: $("#setSheet").value.trim(),
    credentials_path: $("#setCreds").value.trim(), max_google_calls: +$("#setMaxCalls").value || 60,
  };
  if ($("#setKey").value.trim()) body.google_api_key = $("#setKey").value.trim();
  await fetch("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  $("#setKey").value = "";
  await loadSettings();
  toast(t("t_saved"));
  $("#settings").close();
});
$("#btnTestSheet").addEventListener("click", async () => {
  const btn = $("#btnTestSheet"); btn.disabled = true; btn.textContent = t("testing");
  try {
    await fetch("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sheet_id: $("#setSheet").value.trim(), credentials_path: $("#setCreds").value.trim() }) });
    const r = await fetch("/api/sheets/test", { method: "POST" });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail);
    state.sheetTested = true;
    toast(t("t_connected", { t: esc(d.title) }) + (d.worksheet ? " · tab: " + esc(d.worksheet) : ""));
  } catch (e) { toast(t("t_conn_failed") + esc(e.message), "error", 7000); }
  finally { btn.disabled = false; btn.textContent = t("test_conn"); loadSettings(); }
});
$("#setPad").addEventListener("input", (e) => { prefs.pad = +e.target.value; applyPrefs(); savePrefs(); });
$("#setLight").addEventListener("change", (e) => { prefs.light = e.target.checked; applyPrefs(); savePrefs(); });
$$("#swatches button").forEach((b) => b.addEventListener("click", () => { prefs.accent = b.dataset.accent; applyPrefs(); savePrefs(); }));

/* ---------------- splitter & panel ---------------- */
function dragSplitter(el, onMove) {
  el.addEventListener("pointerdown", (e) => {
    e.preventDefault(); el.classList.add("drag"); el.setPointerCapture(e.pointerId);
    const move = (ev) => { onMove(ev); map.invalidateSize({ pan: false }); };
    const up = () => { el.classList.remove("drag"); el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); savePrefs(); radar.update(); };
    el.addEventListener("pointermove", move); el.addEventListener("pointerup", up);
  });
}
dragSplitter($("#splitV"), (e) => { prefs.sidebarW = Math.min(560, Math.max(280, e.clientX)); applyPrefs(); });
dragSplitter($("#splitH"), (e) => { prefs.resultsH = Math.min(window.innerHeight - 160, Math.max(90, window.innerHeight - e.clientY)); applyPrefs(); });
$("#btnSidebar").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
$("#btnConsole").addEventListener("click", () => { $("#console").classList.toggle("min"); $("#btnConsole").textContent = $("#console").classList.contains("min") ? "+" : "–"; });
window.addEventListener("resize", () => map.invalidateSize());

/* ---------------- simpan pengaturan sidebar ---------------- */
const PERSIST_IDS = ["minScore", "scope", "reqEmail", "hrOnly", "maxResults", "autoSheet", "srcOsm", "optCrawl"];
function restoreFilters() {
  const saved = JSON.parse(localStorage.getItem("radar-filters") || "{}");
  PERSIST_IDS.forEach((id) => {
    const el = $("#" + id);
    if (!(id in saved)) return;
    if (el.type === "checkbox") el.checked = saved[id]; else el.value = saved[id];
  });
  $("#minScoreVal").textContent = $("#minScore").value;
  updateMinScoreHint();
}
PERSIST_IDS.forEach((id) => $("#" + id).addEventListener("change", () => {
  const out = {};
  PERSIST_IDS.forEach((k) => { const el = $("#" + k); out[k] = el.type === "checkbox" ? el.checked : el.value; });
  localStorage.setItem("radar-filters", JSON.stringify(out));
}));

/* ---------------- init ---------------- */
applyPrefs();
restoreFilters();
const savedCenter = JSON.parse(localStorage.getItem("radar-center") || "null");
if (savedCenter) { state.radiusKm = savedCenter.r || 5; setCenter({ lat: savedCenter.lat, lng: savedCenter.lng }, { silent: true }); }
setRadius(state.radiusKm);
setCenter(state.center, { fit: true });
loadSectors();
loadSettings();
loadVersion();
loadMapState();
renderTable();
log(t("l_ready"), "ok");

/* ---------------- bahasa ---------------- */
$("#langSel").innerHTML = Object.entries(LANGS).map(([k, v]) => `<option value="${k}"${k === LANG ? " selected" : ""}>${v}</option>`).join("");
$("#langSel").addEventListener("change", (e) => {
  if (state.scanning) { e.target.value = LANG; return toast(t("t_lang_busy"), "warn"); }
  localStorage.setItem("radar-lang", e.target.value);
  location.reload();  // teks dinamis dibangun ulang dengan bahasa baru
});
