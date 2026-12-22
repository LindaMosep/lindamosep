// Every repository of the account, searchable. Loaded when the section comes near; the list is rebuilt from GitHub
// every 10 minutes on the `live` branch, docs/projects.json is the copy of the last daily run.
const Repos = (() => {
  const W = {
    all: ["All", "Tümü", "Alle", "Todos", "Tous"], public: ["public", "açık", "öffentlich", "públicos", "publics"], private: ["private", "özel", "privat", "privados", "privés"], forks: ["forks", "fork", "Forks", "forks", "forks"],
    find: ["Search by name, kind or language", "Ad, tür ya da dil ara", "Name, Art oder Sprache suchen", "Buscar nombre, tipo o lenguaje", "Chercher un nom, un type, un langage"], lang: ["Language", "Dil", "Sprache", "Lenguaje", "Langage"], kindl: ["Kind", "Tür", "Art", "Tipo", "Type"], any: ["any", "hepsi", "alle", "todos", "tous"],
    shown: ["{n} of {all}", "{all} içinden {n}", "{n} von {all}", "{n} de {all}", "{n} sur {all}"], none: ["Nothing matches. Clear the search.", "Eşleşen yok. Aramayı temizle.", "Kein Treffer. Suche leeren.", "Sin resultados. Borra la búsqueda.", "Aucun résultat. Effacez la recherche."],
    read: ["list read {t}", "liste okundu: {t}", "Liste gelesen: {t}", "lista leída: {t}", "liste lue : {t}"],
    err: ["The list cannot be read right now.", "Liste şu an okunamıyor.", "Die Liste ist gerade nicht lesbar.", "Ahora no se puede leer la lista.", "La liste est illisible pour le moment."],
    tagp: ["private", "özel", "privat", "privado", "privé"], tago: ["public", "açık", "öffentlich", "público", "public"], tagf: ["fork", "fork", "Fork", "fork", "fork"], taga: ["archived", "arşiv", "archiviert", "archivado", "archivé"],
    span: ["{a} to {b}", "{a} – {b}", "{a} bis {b}", "{a} a {b}", "{a} à {b}"],
    kind: { mod: ["Game mod", "Oyun modu", "Spiel-Mod", "Mod de juego", "Mod de jeu"], discord: ["Discord bot", "Discord botu", "Discord-Bot", "Bot de Discord", "Bot Discord"], telegram: ["Telegram bot", "Telegram botu", "Telegram-Bot", "Bot de Telegram", "Bot Telegram"],
      ai: ["AI and voice", "Yapay zekâ ve ses", "KI und Sprache", "IA y voz", "IA et voix"], trading: ["Trading and crypto", "Borsa ve kripto", "Trading und Krypto", "Trading y cripto", "Trading et crypto"], api: ["API", "API", "API", "API", "API"], game: ["Game", "Oyun", "Spiel", "Juego", "Jeu"], bot: ["Bot", "Bot", "Bot", "Bot", "Bot"],
      app: ["App", "Uygulama", "App", "Aplicación", "Application"], site: ["Website", "Web sitesi", "Website", "Sitio web", "Site web"], tool: ["Tool", "Araç", "Werkzeug", "Herramienta", "Outil"], code: ["Code", "Kod", "Code", "Código", "Code"] } };
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const fold = (s) => s.toLocaleLowerCase("en").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/[-_]/g, " ");
  let root, L = 0, lang = "en", data = null, bad = false, q = "", show = "all", pl = "", kind = "";
  const w = (k, o = {}) => (W[k][L]).replace(/\{(\w+)\}/g, (_, x) => o[x]);
  const month = (s) => new Date(s.slice(0, 7) + "-01T00:00:00Z").toLocaleDateString(lang, {month: "short", year: "numeric", timeZone: "UTC"});
  const good = (d) => { if (!d || !Array.isArray(d.repos) || !d.repos.length) return Promise.reject("shape");
    d.repos.forEach(r => { if (r.private) { delete r.name; delete r.url; } }); return d; };      // repo_list.py never writes them, this is the second lock
  const grab = (u) => fetch(u).then(r => r.ok ? r.json() : Promise.reject(r.status)).then(good);
  const title = (r) => r.name ?? W.kind[r.kind]?.[L] ?? w("kindl");
  const hit = (r) => (show == "all" || (show == "private" ? r.private : show == "forks" ? r.fork : !r.private)) && (!pl || r.lang == pl) && (!kind || r.kind == kind) &&
    fold([r.name, ...(W.kind[r.kind] ?? []), r.lang, r.since, r.push, ...(r.private ? W.tagp : W.tago), r.fork ? "fork" : ""].join(" ")).includes(fold(q.trim()));
  function list() {
    const box = root.querySelector(".rlist"), rows = data.repos.filter(hit); root.querySelector(".rcount").textContent = w("shown", {n: rows.length, all: data.repos.length}) + (data.at ? " · " + w("read", {t: new Date(data.at * 1000).toLocaleString(lang, {day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"})}) : "");
    box.replaceChildren(...rows.map(r => { const a = el(r.url ? "a" : "div", "repo"); if (r.url) a.href = r.url; const tags = el("span", "rtags"), a0 = month(r.since), b0 = month(r.push);
      tags.append(el("em", r.private ? "p" : "o", w(r.private ? "tagp" : "tago"))); if (r.fork) tags.append(el("em", "f", w("tagf"))); if (r.archived) tags.append(el("em", "f", w("taga")));
      a.append(el("b", "", title(r)), el("span", "rmeta", [r.name ? W.kind[r.kind]?.[L] : null, r.lang, a0 == b0 ? a0 : w("span", {a: a0, b: b0})].filter(Boolean).join(" · ")), tags); return a; }));
    if (!rows.length) box.append(el("p", "lead", w("none"))); }
  function draw() {
    if (!root) return; if (!data) { root.replaceChildren(el("p", "lead", bad ? w("err") : "…")); return; }
    const bar = el("div", "rbar"), find = el("input"), seg = el("div", "rseg"), count = el("p", "rcount"); find.type = "search"; find.value = q; find.placeholder = w("find"); find.setAttribute("aria-label", w("find")); find.oninput = () => { q = find.value; list(); };
    seg.setAttribute("role", "group"); for (const [k, n] of [["all", data.all], ["public", data.public], ["private", data.private], ["forks", data.forks]]) { const b = el("button", "", `${w(k)} ${n}`); b.type = "button"; b.setAttribute("aria-pressed", show == k); b.onclick = () => { show = k; [...seg.children].forEach(x => x.setAttribute("aria-pressed", x == b)); list(); }; seg.append(b); }
    const pick = (label, opts, cur, set) => { const s = el("select"); s.setAttribute("aria-label", label); s.append(new Option(`${label}: ${w("any")}`, "")); opts.forEach(([v, n]) => s.append(new Option(n, v, false, v == cur))); s.onchange = () => { set(s.value); list(); }; return s; };
    const count1 = (k) => { const m = new Map(); data.repos.forEach(r => r[k] && m.set(r[k], (m.get(r[k]) ?? 0) + 1)); return [...m].sort((a, b) => b[1] - a[1]); };
    count.setAttribute("aria-live", "polite"); bar.append(find, seg, pick(w("lang"), count1("lang").map(([v, n]) => [v, `${v} (${n})`]), pl, v => pl = v), pick(w("kindl"), count1("kind").map(([v, n]) => [v, `${W.kind[v]?.[L] ?? v} (${n})`]), kind, v => kind = v), count);
    root.replaceChildren(bar, el("div", "rlist")); list(); }
  const load = () => grab("https://raw.githubusercontent.com/LindaMosep/lindamosep/live/projects.json").catch(() => grab("projects.json")).then(d => { data = d; draw(); }).catch(() => { bad = true; draw(); });
  return { mount(r) { root = r; draw(); return load(); }, speak(i, l) { L = i; lang = l; draw(); }, get data() { return data; } };
})();
