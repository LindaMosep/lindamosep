// A bar chart over real time that zooms from months to days to hours. Bars are sums of counted values, never in between.
// Wheel (after a click, or with Ctrl), pinch, drag, double click and keys. One finger up or down still scrolls the page.
function ZoomChart(root, {fmt, words, colors, lang = "en", height = 260, onTip = () => {}}) {
  const H = 3600, D = 86400, MIN = 12 * H, still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cv = document.createElement("canvas"), cx = cv.getContext("2d"), hint = document.createElement("div"), said = document.createElement("p");
  root.classList.add("zoom"); cv.tabIndex = 0; cv.setAttribute("role", "img"); cv.style.height = height + "px"; hint.className = "zhint"; said.className = "note"; said.setAttribute("aria-live", "polite");
  root.append(cv, hint, said);
  let days = [], hours = null, lo = 0, hi = 1, a = 0, b = 1, ta = 0, tb = 1, top = 1, on = null, bars = [], unit = "day", hot = -1, engaged = false, raf = 0, W = 0, talk = 0, hintT = 0;
  const P = 56, FOOT = 24, HEAD = 10, clamp = (x, l, h) => Math.max(l, Math.min(h, x));
  const plot = () => Math.max(1, W - P);
  const pickUnit = (x, y) => y - x >= 150 * D ? "month" : y - x >= 4 * D || !hours || x < hours.t0 - H ? "day" : "hour";
  const monthStart = (t, add = 0) => { const d = new Date(t * 1000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + add, 1) / 1000; };
  const vals = (v) => on ? v.map((x, i) => on.has(i) ? x : 0) : v;
  function collect(u, x, y) {         // every bar that touches [x, y]
    const out = [], add = (t0, t1, v) => { const w = vals(v); out.push({t0, t1, v: w, sum: w.reduce((p, q) => p + q, 0)}); };
    if (u == "hour") hours.v.forEach((v, i) => { const t = hours.t0 + i * H; if (t + H > x && t < y) add(t, t + H, v); });
    else if (u == "day") days.forEach(([t, v]) => { if (t + D > x && t < y) add(t, t + D, v); });
    else { const m = new Map(); days.forEach(([t, v]) => { const k = monthStart(t), s = m.get(k); if (s) v.forEach((q, i) => s[i] += q); else m.set(k, [...v]); });
      [...m].sort((p, q) => p[0] - q[0]).forEach(([t, v]) => { const e = monthStart(t, 1); if (e > x && t < y) add(t, e, v); }); }
    return out; }
  const nice = (v) => { if (!(v > 0)) return 1; const e = 10 ** Math.floor(Math.log10(v)); return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].find(m => m * e >= v) * e; };
  const f = (t, o) => new Date(t * 1000).toLocaleString(lang, {timeZone: "UTC", ...o});
  const name = (r, u = unit) => u == "month" ? f(r.t0, {month: "long", year: "numeric"}) : u == "day" ? f(r.t0, {weekday: "short", day: "numeric", month: "long", year: "numeric"}) : f(r.t0, {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"}) + " UTC";
  const css = (n) => getComputedStyle(root).getPropertyValue(n).trim() || "#888";
  const X = (t) => P + (t - a) / (b - a) * plot(), T = (x) => a + (x - P) / plot() * (b - a);
  function draw() {
    raf = 0; const go = still ? 1 : .28; a += (ta - a) * go; b += (tb - b) * go; const near = (tb - ta) / 2000;
    if (Math.abs(a - ta) < near && Math.abs(b - tb) < near) { a = ta; b = tb; }
    unit = pickUnit(ta, tb); bars = collect(unit, a, b);
    const want = nice(Math.max(0, ...collect(unit, ta, tb).map(r => r.sum))); top += (want - top) * (still ? 1 : .3); if (Math.abs(top - want) < want / 500) top = want;
    const dpr = Math.min(3, devicePixelRatio || 1), h = height; if (cv.width != Math.round(W * dpr) || cv.height != Math.round(h * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(h * dpr); }
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, h); const y0 = h - FOOT, mut = css("--mut"), dim = css("--dim"), col = colors.map(c => c.startsWith("--") ? css(c) : c);
    cx.font = '500 12px "Inter Tight",system-ui,sans-serif'; cx.textBaseline = "middle"; cx.lineWidth = 1;
    for (const q of [0, .5, 1]) { const y = Math.round(y0 - (y0 - HEAD) * q) + .5; cx.strokeStyle = dim; cx.beginPath(); cx.moveTo(P, y); cx.lineTo(W, y); cx.stroke(); if (q) { cx.fillStyle = mut; cx.textAlign = "right"; cx.fillText(fmt(want * q), P - 8, y); } }
    cx.save(); cx.beginPath(); cx.rect(P, 0, W - P, h); cx.clip();
    bars.forEach((r, i) => { const x0 = X(r.t0), w = X(r.t1) - x0, gap = Math.min(3, w * .22); let y = y0;
      cx.globalAlpha = hot >= 0 && hot != i ? .45 : 1;
      r.v.forEach((v, j) => { if (!(v > 0)) return; const bh = Math.max(.7, v / top * (y0 - HEAD)); y -= bh; cx.fillStyle = col[j]; cx.fillRect(x0 + gap / 2, y, Math.max(1, w - gap), bh); }); });
    cx.globalAlpha = 1; cx.fillStyle = mut; cx.textAlign = "center"; let edge = P - 9;    // labels: as many as fit
    const lab = (r) => unit == "month" ? f(r.t0, {month: "short", year: "2-digit"}) : unit == "day" ? f(r.t0, {day: "numeric", month: "short"}) : new Date(r.t0 * 1000).getUTCHours() ? f(r.t0, {hour: "2-digit", minute: "2-digit"}) : f(r.t0, {day: "numeric", month: "short"});
    const step = unit == "hour" ? [1, 2, 3, 6, 12, 24].find(s => s * H / (b - a) * plot() > 52) ?? 24 : 0;
    for (const r of bars) { if (step && new Date(r.t0 * 1000).getUTCHours() % step) continue; const s = lab(r), w = cx.measureText(s).width, x = (X(r.t0) + X(r.t1)) / 2; if (x - w / 2 < edge + 10 || x + w / 2 > W) continue; cx.fillText(s, x, h - 9); edge = x + w / 2; }
    cx.restore();
    if (a != ta || b != tb || top != want) paint(); }
  const paint = () => { raf ||= requestAnimationFrame(draw); };
  function speak() { clearTimeout(talk); talk = setTimeout(() => { const u = pickUnit(ta, tb), r = collect(u, ta, tb); if (!r.length) { said.textContent = words("empty"); return; }
    const day = {day: "numeric", month: "short", year: "numeric"}, x = Math.max(ta, r[0].t0), y = Math.min(tb, r.at(-1).t1) - 1, long = {...day, hour: "2-digit", minute: "2-digit"};
    const range = f(x, u == "hour" ? long : day) + " – " + f(y, u == "hour" ? long : day), sum = r.reduce((p, q) => p + q.sum, 0);
    said.textContent = words("said", {range, unit: words(u), sum: fmt(sum)}) + (u == "hour" ? ". " + words("hournote") : ""); cv.setAttribute("aria-label", said.textContent + " " + words("keys")); }, 180); }
  function view(x, y) { const full = hi - lo; let w = clamp(y - x, Math.min(MIN, full), full); const mid = (x + y) / 2; x = clamp(mid - w / 2, lo, hi - w); 
    if (w < 4 * D && (!hours || x < hours.t0 - H)) { w = Math.min(full, Math.max(w, 4 * D)); x = clamp(mid - w / 2, lo, hi - w); }     // no hours that far back
    ta = x; tb = x + w; hot = -1; onTip(null); paint(); speak(); }
  const zoomAt = (k, t = (ta + tb) / 2) => view(t - (t - ta) / k, t + (tb - t) / k);
  const isFull = () => tb - ta >= (hi - lo) * .999, reset = () => view(lo, hi);
  const showHint = (s) => { hint.textContent = s; hint.classList.add("on"); clearTimeout(hintT); hintT = setTimeout(() => hint.classList.remove("on"), 1600); };

  // ---- mouse, pen and fingers. touch-action: pan-y leaves up and down to the page.
  const ps = new Map(); let grab = null, moved = false;
  const px = (e) => e.clientX - cv.getBoundingClientRect().left;
  function regrab() { const xs = [...ps.values()]; a = ta; b = tb; grab = xs.length ? {x: xs.reduce((p, q) => p + q, 0) / xs.length, d: xs.length > 1 ? Math.max(24, Math.abs(xs[0] - xs[1])) : 0, a: ta, b: tb} : null; }
  cv.addEventListener("pointerdown", e => { if (e.button) return; if (e.pointerType == "mouse") { cv.setPointerCapture(e.pointerId); } engaged = true; moved = false; ps.set(e.pointerId, px(e)); regrab(); });
  cv.addEventListener("pointermove", e => {
    if (!ps.has(e.pointerId)) { if (e.pointerType == "mouse") point(e); return; }
    ps.set(e.pointerId, px(e)); const xs = [...ps.values()], x = xs.reduce((p, q) => p + q, 0) / xs.length, g = grab; if (Math.abs(x - g.x) > 4 || xs.length > 1) moved = true; if (!moved) return;
    const k = xs.length > 1 && g.d ? Math.max(24, Math.abs(xs[0] - xs[1])) / g.d : 1, w = (g.b - g.a) / k, t = g.a + (g.x - P) / plot() * (g.b - g.a), n = t - (x - P) / plot() * w;
    view(n, n + w); if (xs.length == 1) { a = ta; b = tb; } });
  const up = (e) => { if (!ps.delete(e.pointerId)) return; if (e.type == "pointerup" && !moved && !ps.size) point(e); regrab(); };
  for (const k of ["pointerup", "pointercancel"]) cv.addEventListener(k, up);
  cv.addEventListener("pointerleave", e => { if (e.pointerType != "mouse") return up(e); if (!ps.size) { hot = -1; onTip(null); paint(); } });
  cv.addEventListener("touchmove", e => { if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, {passive: false});
  function point(e) { const t = T(px(e)), i = px(e) < P ? -1 : bars.findIndex(r => t >= r.t0 && t < r.t1); if (i != hot) { hot = i; paint(); } onTip(i < 0 ? null : {e, text: `${name(bars[i])}: ${fmt(bars[i].sum)}`}); }
  cv.addEventListener("wheel", e => { const side = Math.abs(e.deltaX) > Math.abs(e.deltaY), out = e.deltaY > 0; if (!engaged && !e.ctrlKey && !e.metaKey) { if (!side) showHint(words("wheel")); return; }
    if (side) { e.preventDefault(); const s = e.deltaX / plot() * (tb - ta); return view(ta + s, tb + s); }
    if (out && isFull() && !e.ctrlKey) return;      // already all of it: the page scrolls on
    e.preventDefault(); zoomAt(Math.exp(-clamp(e.deltaY * (e.deltaMode ? 30 : 1), -240, 240) * (e.ctrlKey ? .01 : .0025)), clamp(T(px(e)), ta, tb)); }, {passive: false});
  cv.addEventListener("dblclick", e => zoomAt(3, clamp(T(px(e)), ta, tb)));
  cv.addEventListener("blur", () => { engaged = false; });
  addEventListener("pointerdown", e => { if (!root.contains(e.target)) engaged = false; });
  cv.addEventListener("keydown", e => { if (e.altKey || e.ctrlKey || e.metaKey) return; const w = tb - ta, k = {ArrowLeft: () => view(ta - w / 5, tb - w / 5), ArrowRight: () => view(ta + w / 5, tb + w / 5), "+": () => zoomAt(1.6), "=": () => zoomAt(1.6), "-": () => zoomAt(1 / 1.6), "0": reset, Home: reset, Escape: reset}[e.key]; if (k) { e.preventDefault(); k(); } });
  new ResizeObserver(() => { const w = root.clientWidth; if (w != W) { W = w; paint(); } }).observe(root);
  matchMedia("(prefers-color-scheme: light)").addEventListener("change", paint);
  document.fonts?.ready.then(paint);
  return {
    // days: Map or object "YYYY-MM-DD" -> [v per colour]; hours: {t0, v: [[...], ...]} or null
    set(d, hr) { const first = !days.length, wasFull = isFull(), atEnd = tb >= hi - 1, w = tb - ta; days = Object.entries(d).map(([k, v]) => [Date.parse(k + "T00:00:00Z") / 1000, v]).sort((p, q) => p[0] - q[0]); hours = hr;
      if (!days.length) return speak(); lo = days[0][0]; hi = days.at(-1)[0] + D; if (first) { a = ta = lo; b = tb = hi; top = 1; } else if (wasFull) { ta = lo; tb = hi; } else if (atEnd) { ta = Math.max(lo, hi - w); tb = hi; } paint(); speak(); },
    only(s) { on = s; paint(); speak(); }, colors(c) { colors = c; paint(); }, lang(l) { lang = l; paint(); speak(); },
    in: () => zoomAt(2), out: () => zoomAt(.5), reset, last(n) { const e = n < 4 && hours ? Math.min(hi, hours.t0 + hours.v.length * H) : hi; view(e - n * D, e); }, view: () => ({a: ta, b: tb, lo, hi, unit: pickUnit(ta, tb)}), bars: () => collect(pickUnit(ta, tb), ta, tb), settled: () => a == ta && b == tb && !raf };
}
