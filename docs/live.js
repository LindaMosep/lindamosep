// The newest measured counts, for both pages. Nothing is estimated here: a number changes when a measurement arrives.
// First choice is the stream: every answer a model writes to a log reaches this page as an event, no polling.
// While the stream is away the page reads the copy that is saved to GitHub once a minute and says so:
// the `live` branch holds live.json and the same file as n/<unix time / 30>.json. GitHub's CDN keeps any file for
// 300 s and ignores query strings, so the page asks for the name of the current half minute, which it has not cached yet.
const Live = (() => {
  const RAW = "https://raw.githubusercontent.com/LindaMosep/lindamosep/live/", STEP = 30, SHIFT = 20, OLD = 600, STREAM = "https://sayac.185-196-21-109.sslip.io/stream";   // counts reach GitHub 7 to 15 s after each minute: ask just after that
  const subs = new Set(); let data = null, failed = false, timer = 0, busy = false, es = null, on = false, tries = 0, again = 0;
  const TEXT = {
    flow: ["Live stream: this number moves the moment a model answers. Last answer {ago} ago", "Canlı akış: bir model yanıt verdiği anda sayı değişir. Son yanıt {ago} önce", "Live-Stream: Die Zahl springt, sobald ein Modell antwortet. Letzte Antwort vor {ago}", "En vivo: el número cambia en cuanto un modelo responde. Última respuesta hace {ago}", "En direct : le chiffre bouge dès qu'un modèle répond. Dernière réponse il y a {ago}"],
    away: ["Live stream is open, but my computer has been offline for {ago}. Only the server counts right now", "Canlı akış açık ama bilgisayarım {ago} önce ayrıldı. Şu an yalnız sunucu sayılıyor", "Live-Stream offen, aber mein Rechner ist seit {ago} offline. Gerade zählt nur der Server", "El directo está abierto, pero mi ordenador lleva {ago} sin conexión. Ahora solo cuenta el servidor", "Le direct est ouvert, mais mon ordinateur est hors ligne depuis {ago}. Seul le serveur compte"],
    cut: ["Live stream is away, showing the copy saved every minute. ", "Canlı akış kesik, dakikada bir kaydedilen kopya gösteriliyor. ", "Live-Stream unterbrochen, gezeigt wird die Kopie von jeder Minute. ", "Directo interrumpido, se muestra la copia de cada minuto. ", "Direct interrompu, voici la copie enregistrée chaque minute. "],
    wait: ["reading the counters", "sayaçlar okunuyor", "Zähler werden gelesen", "leyendo los contadores", "lecture des compteurs"],
    now: ["Last measured at {t}, {ago} ago", "Son ölçüm {t}, {ago} önce", "Letzte Messung um {t}, vor {ago}", "Última medición a las {t}, hace {ago}", "Dernière mesure à {t}, il y a {ago}"],
    old: ["OLD DATA: last measured {t}, {ago} ago. The computer that counts is off or busy.", "ESKİ VERİ: son ölçüm {t}, {ago} önce. Sayan bilgisayar kapalı ya da meşgul.", "ALTE DATEN: letzte Messung {t}, vor {ago}. Der zählende Rechner ist aus oder beschäftigt.", "DATOS ANTIGUOS: última medición {t}, hace {ago}. El ordenador que cuenta está apagado u ocupado.", "DONNÉES ANCIENNES : dernière mesure {t}, il y a {ago}. L'ordinateur qui compte est éteint ou occupé."],
    off: ["The live counters cannot be read right now, these are the last saved numbers", "Canlı sayaçlar şu an okunamıyor, bunlar kayıtlı son sayılar", "Die Live-Zähler sind gerade nicht lesbar, das sind die zuletzt gespeicherten Zahlen", "Ahora no se pueden leer los contadores en vivo, estos son los últimos números guardados", "Compteurs en direct illisibles pour le moment, voici les derniers chiffres enregistrés"],
    s: ["{n} s", "{n} sn", "{n} s", "{n} s", "{n} s"], m: ["{n} min", "{n} dk", "{n} Min.", "{n} min", "{n} min"], h: ["{n} h", "{n} saat", "{n} Std.", "{n} h", "{n} h"], d: ["{n} days", "{n} gün", "{n} Tagen", "{n} días", "{n} jours"] };
  const ok = (d) => d && d.at > 0 && d.total && ["tokens", "msgs", "tools", "sessions"].every(k => Number.isFinite(d.total[k])) && d.today && /^\d{4}-\d\d-\d\d$/.test(d.day) &&
    d.hours && Object.values(d.hours).every(v => Array.isArray(v) && v.every(Number.isFinite));
  const grab = (u, o) => fetch(RAW + u, o).then(r => { if (!r.ok) throw r.status; return r.json(); }).then(d => { if (!ok(d)) throw "shape"; return d; });
  const tell = () => subs.forEach(f => f(data));
  async function load() {
    if (busy) return; busy = true;
    try {
      const d = await grab(`n/${Math.floor((Date.now() / 1000 - SHIFT) / STEP)}.json`).catch(() => grab("live.json", {cache: "no-cache"}));
      failed = false; if (!on && (!data || d.at > data.at)) data = d;
    } catch { failed = true; }
    busy = false; tell();
  }
  function open() { clearTimeout(again); if (es || document.hidden) return;
    const s = es = new EventSource(STREAM); let quiet = setTimeout(lost, 8000);
    function lost() { clearTimeout(quiet); if (es !== s) return; s.close(); es = null; const had = on; on = false;      // our own retry: a browser gives up for good after an error page
      if (!document.hidden) { again = setTimeout(open, Math.min(30, 2 ** tries++) * 1000 + Math.random() * 500); if (had || !data) load().finally(plan); else { if (!timer) plan(); tell(); } } }
    s.onerror = lost;
    s.addEventListener("beat", () => { clearTimeout(quiet); quiet = setTimeout(lost, 40000); });
    s.onmessage = (e) => { let d; try { d = JSON.parse(e.data); d.at = Math.floor(d.at / 1000); } catch { return; } if (!ok(d) || es !== s) return;
      clearTimeout(quiet); quiet = setTimeout(lost, 40000); clearTimeout(timer); timer = 0; on = true; failed = false; tries = 0; data = d; tell(); }; }
  function plan() { clearTimeout(timer); timer = 0; if (document.hidden || on) return;   // just after the next half minute, spread out a little
    timer = setTimeout(() => { timer = 0; load().finally(plan); }, STEP * 1000 - (Date.now() - SHIFT * 1000) % (STEP * 1000) + 300 + Math.random() * 2000); }
  document.addEventListener("visibilitychange", () => { if (document.hidden) { clearTimeout(timer); timer = 0; clearTimeout(again); es?.close(); es = null; on = false; } else { tries = 0; open(); } });
  const age = () => data ? Math.max(0, Math.round(Date.now() / 1000 - data.at)) : null;
  function line(L = 0, lang = "en") {      // the sentence under the numbers, and whether they are current
    const say = (k, o = {}) => TEXT[k][L].replace(/\{(\w+)\}/g, (_, x) => o[x]);
    const span = (a) => { const [k, n] = a < 100 ? ["s", a] : a < 5400 ? ["m", Math.round(a / 60)] : a < 172800 ? ["h", Math.round(a / 3600)] : ["d", Math.round(a / 86400)]; return say(k, {n}); };
    const since = (s) => span(Math.max(0, Math.round(Date.now() / 1000 - s)));
    if (on) return data.pc || !data.seen ? {state: "now", text: say("flow", {ago: since(data.last?.ts ?? data.at)})} : {state: Date.now() / 1000 - data.seen > OLD ? "old" : "now", text: say("away", {ago: since(data.seen)})};
    if (!data) return {state: failed ? "off" : "wait", text: say(failed ? "off" : "wait")};
    const a = age();
    const at = new Date(data.at * 1000), t = a < 43200 ? at.toLocaleTimeString(lang, {hour: "2-digit", minute: "2-digit", second: "2-digit"}) : at.toLocaleString(lang, {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"});
    const old = a > OLD; return {state: old ? "old" : "now", text: say("cut") + say(old ? "old" : "now", {t, ago: span(a)})}; }
  addEventListener("load", () => setTimeout(() => { const i = document.createElement("link"); i.rel = "icon"; i.href = RAW + "face.jpg"; document.head.append(i); }, 1500));   // the portrait of this hour
  open(); setTimeout(() => { if (!on && !data) load().finally(plan); }, 1500);      // the saved copy only when the stream is slow
  return {RAW, get streaming() { return on; }, line, age, get data() { return data; }, on(f) { subs.add(f); if (data || failed) f(data); return () => subs.delete(f); }};
})();
