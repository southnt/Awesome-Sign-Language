// Three columns: deadlines or categories | list | details of the chosen entry.
// The chosen entry is in the address after #, the filters after ?, so both can be shared.
(async () => {
  const STAMP = new URL(document.currentScript.src).search;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const meta = JSON.parse($("#meta").textContent);
  const cols = $(".cols"), form = $(".finder"), list = $("[data-list]"), detail = $("[data-detail]"), more = $("[data-more]");
  const PAGE = 50, KINDS = ["papers", "datasets", "events"], LABEL = { paper: "Paper", doi: "DOI", arxiv: "arXiv", code: "Code", project: "Page", download: "Download", website: "Website" };
  const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const tag = Object.fromEntries(meta.facets.flatMap((f) => f.values.map((v) => [v.id, v])));
  const tagName = Object.fromEntries(Object.values(tag).map((v) => [v.id, v.name]));
  const venue = Object.fromEntries(meta.venues.flatMap((f) => f.values.map((v) => [v.id, v])));
  const cat = Object.fromEntries(KINDS.map((k) => [k, Object.fromEntries(meta.tax[k].map((c) => [c.id, c]))]));

  // Everything from the data goes in as text, never as markup.
  const el = (tag, props = {}, ...kids) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) if (v != null && v !== false) k in n && k !== "list" ? (n[k] = v) : n.setAttribute(k, v === true ? "" : v);
    // Links that leave the site open in a new tab; #newtab says so to screen readers.
    if (tag === "a" && /^https?:/.test(props.href || "")) { n.target = "_blank"; n.rel = "noopener"; n.setAttribute("aria-describedby", "newtab"); }
    n.append(...kids.flat().filter((x) => x != null && x !== ""));
    return n;
  };
  const fold = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const nice = (iso) => { const [y, m, d] = iso.split("-"); return `${+d} ${MONTH[m - 1]} ${y}`; };
  const store = { get: (k) => { try { return localStorage.getItem("asl-" + k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem("asl-" + k, v); } catch { /* private window */ } } };

  store.set("test", "1");
  const keeps = store.get("test") === "1";

  let db;
  try {
    const r = await fetch("data.json" + STAMP);
    if (!r.ok) throw new Error(r.status);
    db = await r.json();
  } catch {
    $("[data-result]").textContent = "";
    list.replaceChildren(el("li", { className: "none" }, "The entries did not load. Check your connection, then ", el("button", { type: "button", className: "button second", onclick: () => location.reload() }, "Try again")));
    return;
  }
  const byId = {};
  for (const k of KINDS) for (const e of db[k]) {
    e.kind = k;
    e.label = e.title || e.name;
    e.text = fold([e.label, e.full_name, (e.authors || []).join(" "), e.venue, e.year, e.location, ...(e.sign_languages || []).flatMap((s) => meta.langs[s])].join(" "));
    byId[e.id] = e;
  }
  // A paper names the datasets it uses; the way back is worked out here. Both can be searched for, and so can task names.
  const usedBy = {};
  for (const p of db.papers) for (const d of p.datasets || []) (usedBy[d] ||= []).push(p);
  for (const k of KINDS) for (const e of db[k]) e.text += " " + fold([...(e.tags || []).filter((t) => tag[t].full).flatMap((t) => [tag[t].name, tag[t].full]), ...(e.datasets || []).map((d) => byId[d].name)].join(" "));

  // ---- dates
  const AOE = 12 * 36e5;
  const instant = (d) => (d.time && /^(AoE|UTC)$/.test(d.timezone || "") ? Date.parse(`${d.date}T${d.time}:00Z`) + (d.timezone === "AoE" ? AOE : 0) : null);
  const midnight = () => { const n = new Date(); return Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()); };
  const daysLeft = (d) => { const t = instant(d); return t == null ? Math.round((Date.parse(d.date) - midnight()) / 864e5) : Math.floor((t - Date.now()) / 864e5); };
  const isPast = (d) => { const t = instant(d); return t == null ? daysLeft(d) < 0 : t < Date.now(); };
  const left = (n) => (n <= 0 ? "Today" : n === 1 ? "1 day" : `${n} days`);
  const local = (d) => { const t = instant(d); return t == null ? null : new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(t); };
  const range = (e) => (!e.start ? e.dates_text || "Dates not announced" : !e.end || e.end === e.start ? nice(e.start) : `${e.start.slice(0, 7) === e.end.slice(0, 7) ? +e.start.slice(8) : nice(e.start).replace(e.start.slice(0, 4) === e.end.slice(0, 4) ? / \d{4}$/ : /$^/, "")} to ${nice(e.end)}`);
  const upcoming = () => meta.deadlines.filter((d) => !isPast(d));
  const nextDue = (e) => meta.deadlines.find((d) => d.id === e.id && !isPast(d));

  const count = (d) => { const n = daysLeft(d); return el("b", { className: "count" + (d.tentative ? " maybe" : n <= 30 ? " soon" : "") }, n <= 0 ? "Today" : String(n), n > 0 ? el("small", {}, n === 1 ? "day" : "days") : null); };

  // ---- left column
  function drawDue() {
    const only = $("[data-slonly]").checked, box = $("[data-duelist]");
    const rows = upcoming().filter((d) => !only || byId[d.id].scope === "sign-language");
    const line = (d, cls) => el("li", { className: cls || "" }, el("a", { href: "#" + d.id }, count(d), el("span", {}, el("strong", {}, byId[d.id].name), el("small", {}, d.label), el("small", {}, nice(d.date)))));
    const group = (title, some, cls) => some.length ? [el("h2", {}, title), el("ol", { className: "due" }, some.map((d) => line(d, cls)))] : [];
    const waiting = meta.undated.map((id) => byId[id]).filter((e) => !only || e.scope === "sign-language");
    const later = waiting.length ? [el("h2", {}, "Deadline not announced"), el("ol", { className: "due" }, waiting.map((e) => el("li", {}, el("a", { href: "#" + e.id }, el("b", { className: "count date" }, "TBA"), el("span", {}, el("strong", {}, e.name), el("small", {}, e.start ? range(e) : "Dates to be announced"))))))] : [];
    const [first, ...rest] = rows;
    box.replaceChildren(...group("Next deadline", first ? [first] : [], "first"), ...group("In 30 days", rest.filter((d) => daysLeft(d) <= 30)), ...group("Later", rest.filter((d) => daysLeft(d) > 30)), ...(rows.length ? [] : [el("p", {}, "No open deadlines in the list right now.")]), ...later);
  }
  function drawCats() {
    const count = {};
    for (const e of db[state.kind]) count[e.category] = (count[e.category] || 0) + 1;
    const max = Math.max(...Object.values(count));
    const row = (id, name, n, hue) => el("li", { className: hue ? "h-" + hue : "" }, el("button", { type: "button", "aria-pressed": String(form.cat.value === id), onclick: () => { form.cat.value = id; changed(); showPane("mid"); } }, el("span", {}, name), el("small", {}, String(n)), hue ? el("i", { style: `width:${(n / max) * 100}%` }) : null));
    $("[data-cats]").replaceChildren(el("ul", { className: "catlist" }, row("", "All " + state.kind, db[state.kind].length), meta.tax[state.kind].filter((c) => count[c.id]).map((c) => row(c.id, c.name, count[c.id], c.hue))));
    const seg = (id, short, name, n, hue) => el("button", { type: "button", className: "seg " + (hue ? "h-" + hue : "all"), style: `--n:${n}`, title: hue ? name : null, "aria-label": `${name}, ${n}`, "aria-pressed": String(form.cat.value === id), "data-cat": id, onclick: () => { form.cat.value = form.cat.value === id ? "" : id; changed(); showPane("mid"); $(`[data-rail] [data-cat="${id}"]`).focus(); } }, el("i"), el("b", {}, short), el("small", {}, String(n)));
    const rail = $("[data-rail]"), at = rail.scrollLeft;
    rail.replaceChildren(seg("", "All", "All " + state.kind, db[state.kind].length), ...meta.tax[state.kind].filter((c) => count[c.id]).map((c) => seg(c.id, c.short, c.name, count[c.id], c.hue)));
    rail.scrollLeft = at;
  }

  // ---- middle column
  const params = new URLSearchParams(location.search);
  const state = { kind: KINDS.includes(params.get("show")) ? params.get("show") : byId[decodeURIComponent(location.hash.slice(1))]?.kind || "papers", shown: PAGE };
  const option = (v, t) => el("option", { value: v }, t);

  function openPanel(name) {
    for (const b of $$("[data-open]")) { const on = b.dataset.open === name; b.setAttribute("aria-expanded", String(on)); $(`[data-options=${b.dataset.open}]`).hidden = !on; }
  }
  function drawControls() {
    const all = db[state.kind], n = (f) => { const c = {}; for (const e of all) for (const x of f(e)) c[x] = (c[x] || 0) + 1; return c; };
    const data = n((e) => e.datasets || []), cats = n((e) => [e.category]), langs = n((e) => e.sign_languages || []), tags = n((e) => e.tags || []), venues = n((e) => (e.venue_id ? [e.venue_id] : [])), years = n((e) => [e.year]);
    form.cat.replaceChildren(option("", "All categories"), ...meta.tax[state.kind].filter((c) => cats[c.id]).map((c) => option(c.id, `${c.name} (${cats[c.id]})`)));
    form.lang.replaceChildren(option("", "All sign languages"), ...Object.keys(meta.langs).filter((s) => langs[s]).map((s) => option(s, `${meta.langs[s][1]} (${langs[s]})`)));
    form.lang.hidden = !Object.keys(langs).length;
    const options = (name, groups, count) => {
      const some = groups.map((g) => ({ ...g, values: g.values.filter((v) => count[v.id]) })).filter((g) => g.values.length);
      $(`[data-open=${name}]`).hidden = !some.length;
      $(`[data-options=${name}]`).replaceChildren(...some.map((g) => el("fieldset", { className: g.values[0].full ? "tasks" : "" }, el("legend", {}, g.name), g.values.map((v) => el("label", {}, el("input", { type: "checkbox", name, value: v.id }), el("span", { className: v.major ? "major" : "" }, v.name + " ", v.full ? el("em", {}, v.full + " ") : null, el("small", {}, String(count[v.id]))))))));
    };
    openPanel(null);
    options("venue", meta.venues, venues);
    $("[data-options=venue]").prepend(el("p", { className: "hint" }, "Bold: this project's own short list of major venues, not a ranking. An event counts under the conference that hosts it."));
    options("year", [{ name: "Published or held in", values: Object.keys(years).sort().reverse().map((y) => ({ id: y, name: y })) }], years);
    options("data", meta.tax.datasets.map((c) => ({ name: c.name, values: db.datasets.filter((d) => d.category === c.id && data[d.id]).sort((a, b) => data[b.id] - data[a.id]).map((d) => ({ id: d.id, name: d.name })) })), data);
    options("tag", meta.facets, tags);
    // A toggle that does not apply to this kind is disabled as well as hidden, so it cannot filter out of sight.
    const toggle = (box, on) => { box.closest("label").hidden = !on; box.disabled = !on; };
    toggle(form.major, Object.keys(venues).length > 0);
    toggle(form.code, all.some((e) => e.links?.code));
    for (const b of $$("[data-kind]")) b.setAttribute("aria-pressed", String(b.dataset.kind === state.kind));
  }
  // Figures in the order people compare them, each with its own unit.
  const languages = (e) => (e.language_count ? `${e.language_count} sign languages` : (e.sign_languages || []).map((s) => meta.langs[s][1]).join(", "));
  const unit = (v, one) => (v == null ? "" : `${v} ${one}${String(v) === "1" ? "" : "s"}`);
  const sizes = (e) => [unit(e.hours, "hour"), e.samples, ...(e.vocabulary || "").split("; "), unit(e.signers, "signer")].filter(Boolean);
  const by = (e) => e.kind === "papers" ? [(e.authors || []).slice(0, 3).join(", ") + ((e.authors || []).length > 3 ? ", et al." : "")]
    : e.kind === "datasets" ? [languages(e), ...sizes(e), usedBy[e.id] ? `used by ${usedBy[e.id].length} paper${usedBy[e.id].length > 1 ? "s" : ""}` : ""].filter(Boolean).join(", ")
    : [range(e), e.location].filter(Boolean).join(", ");
  // The first cell of a row: what people scan for before the title.
  const where = (e) => {
    if (e.kind === "papers") return el("p", { className: isMajor(e) ? "where major" : "where", title: isMajor(e) ? "On this project's list of major venues" : null }, el("b", {}, e.venue), " ", el("span", {}, String(e.year)));
    if (e.kind === "datasets") return el("p", { className: "where" }, el("b", {}, e.language_count ? `${e.language_count} languages` : (e.sign_languages || []).length === 1 ? meta.langs[e.sign_languages[0]][0] : e.sign_languages?.length ? `${e.sign_languages.length} languages` : ""), " ", el("span", {}, String(e.year)));
    const d = nextDue(e);
    return el("p", { className: "where" }, d ? count(d) : e.start ? el("b", { className: "count date" }, String(+e.start.slice(8)), el("small", {}, nice(e.start).split(" ").slice(1).join(" "))) : el("b", { className: "count date" }, "TBA"));
  };
  const codeLink = (e) => (e.links?.code ? el("a", { className: "codelink", href: e.links.code, "aria-label": "Code for " + e.label }, "Code") : null);
  const isMajor = (e) => !!venue[e.venue_id]?.major;
  function item(e) {
    const due = e.kind === "events" && nextDue(e);
    return el("li", { className: "row", "data-id": e.id }, where(e), el("a", { href: "#" + e.id }, e.label), el("div", { className: "acts" }, codeLink(e), saveButton(e)), el("p", { className: "by" }, by(e), e.summary ? el("span", { className: "sum" }, e.summary) : null),
      el("ul", { className: "chips" }, el("li", { className: "cat h-" + cat[e.kind][e.category].hue, title: cat[e.kind][e.category].name }, cat[e.kind][e.category].short), due ? el("li", { className: "duechip" }, `${due.label}, ${nice(due.date)}`) : null, e.kind === "papers" ? (e.sign_languages || []).map((s) => el("li", { className: "lang", title: meta.langs[s][1] }, meta.langs[s][0])) : null, (e.tags || []).filter((t) => t !== cat[e.kind][e.category].task).map((t) => el("li", { className: tag[t].full ? "task" : "", title: tag[t].full || null }, tagName[t]))));
  }
  const today = new Date().toISOString().slice(0, 10);
  const group = (e) => (state.kind !== "events" ? String(e.year) : nextDue(e) ? "Deadline ahead" : e.end >= today || meta.undated.includes(e.id) || (!e.end && e.year > +today.slice(0, 4)) ? "Coming up" : "Past");
  let found = [];
  function drawList() {
    const f = new FormData(form), words = fold(f.get("q") || "").split(/\s+/).filter(Boolean), c = f.get("cat"), lang = f.get("lang"), ok = f.has("ok"), major = f.has("major"), code = f.has("code"), tags = f.getAll("tag"), venues = f.getAll("venue"), years = f.getAll("year"), data = f.getAll("data");
    found = db[state.kind].filter((e) => (!c || e.category === c) && (!lang || (e.sign_languages || []).includes(lang)) && (!ok || e.verification.status === "verified") && (!major || isMajor(e)) && (!code || e.links?.code) && (!venues.length || venues.includes(e.venue_id)) && (!years.length || years.includes(String(e.year))) && tags.every((t) => (e.tags || []).includes(t)) && data.every((d) => (e.datasets || []).includes(d)) && words.every((w) => e.text.includes(w)));
    if (state.kind === "events") {
      const key = (e) => nextDue(e)?.date || (e.end >= new Date().toISOString().slice(0, 10) ? "5" + e.start : e.start || e.year > new Date().getFullYear() ? "7" + (e.start ? 9999 - +e.start.slice(0, 4) : "") : "8");
      found.sort((a, b) => (key(a) < key(b) ? -1 : 1));
    }
    const active = [...f].filter(([, v]) => v);
    $("[data-result]").textContent = active.length ? `${found.length} of ${db[state.kind].length} ${state.kind}` : `${found.length} ${state.kind}`;
    $("[type=reset]", form).hidden = !active.length;
    $("[data-table]").hidden = state.kind !== "datasets";
    $("[data-chosen]").hidden = !(venues.length + years.length + tags.length + data.length);
    // What is chosen in the three panels, each with its own way out.
    const chosen = [["venue", venues, (v) => venue[v].name], ["year", years, String], ["data", data, (d) => byId[d].name], ["tag", tags, (t) => tagName[t]]];
    for (const [name, ids] of chosen) $(`[data-open=${name}] [data-count]`).textContent = ids.length ? ` ${ids.length}` : "";
    $("[data-active]").replaceChildren(...chosen.flatMap(([name, ids, text]) => ids.map((id) => el("button", { type: "button", "aria-label": "Remove filter " + text(id), onclick: () => { $(`[name=${name}][value="${id}"]`).checked = false; changed(); } }, text(id)))));
    let last;
    list.replaceChildren(...found.slice(0, state.shown).flatMap((e) => { const g = group(e), head = g !== last; last = g; return head ? [el("li", { className: "head" }, el("h2", {}, g)), item(e)] : [item(e)]; }));
    if (!found.length) list.append(el("li", { className: "none" }, el("strong", {}, `No ${state.kind} match all of these filters.`), el("p", {}, el("button", { type: "button", className: "button second", onclick: () => form.reset() }, "Clear all filters"), " or ", el("a", { href: "contribute.html" }, "suggest what is missing"), ".")));
    more.hidden = found.length <= state.shown;
    mark();
    const q = new URLSearchParams([...(state.kind === "papers" ? [] : [["show", state.kind]]), ...active]).toString();
    try { history.replaceState(null, "", (q ? "?" + q : location.pathname) + location.hash); } catch { /* embedded page */ }
  }
  function changed() { state.shown = PAGE; $("[data-scroll]").scrollTop = 0; drawList(); drawCats(); }
  function setKind(k) { state.kind = k; form.reset(); drawControls(); changed(); }

  // ---- right column
  const mini = (rows) => el("ul", { className: "mini" }, rows.map((e) => el("li", {}, el("a", { href: "#" + e.id }, e.label), el("span", {}, e.kind === "papers" ? `${e.venue} ${e.year}` : by(e), codeLink(e)))));
  let rightTab = "new", resting = "new";
  function showRight(tab) {
    rightTab = tab;
    if (tab !== "detail") resting = tab;
    for (const b of $$("[data-right]")) b.setAttribute("aria-pressed", String(b.dataset.right === tab));
    detail.hidden = tab !== "detail"; $("[data-new]").hidden = tab !== "new"; $("[data-saved]").hidden = tab !== "saved";
  }
  function drawNew() {
    $("[data-new]").replaceChildren(el("h2", {}, "Newest datasets"), mini(db.datasets.slice(0, 5)), el("h2", {}, "Newest papers with code"), mini(db.papers.filter((e) => e.links.code).slice(0, 10)), el("p", {}, el("a", { href: "contribute.html" }, "Suggest something that is missing")));
  }
  // Saved entries stay in this browser only.
  let saved = new Set((store.get("saved") || "").split(" ").filter((id) => byId[id]));
  const label = (b, e) => { const on = saved.has(e.id); b.textContent = on ? "Saved" : "Save"; b.setAttribute("aria-pressed", String(on)); b.setAttribute("aria-label", `${on ? "Remove from saved" : "Save"}: ${e.label}`); };
  function saveButton(e) {
    const b = el("button", { type: "button", className: "save", "data-save": e.id });
    label(b, e);
    return b;
  }
  function drawSaved() {
    $("[data-savedcount]").textContent = saved.size || "";
    const all = [...saved].map((id) => byId[id]).reverse();
    $("[data-saved]").replaceChildren(...(all.length ? KINDS.map((k) => [k, all.filter((e) => e.kind === k)]).filter(([, r]) => r.length).flatMap(([k, r]) => [el("h2", {}, k[0].toUpperCase() + k.slice(1)), mini(r)]) : [el("h2", {}, "Nothing saved yet")]), el("p", {}, (all.length ? "" : "Press Save on an entry to keep it here for later. ") + (keeps ? "The list stays in this browser." : "This browser does not allow storage here, so the list is gone when you close the page.")));
  }
  cols.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-save]");
    if (!b) return;
    const e = byId[b.dataset.save];
    saved.has(e.id) ? saved.delete(e.id) : saved.add(e.id);
    store.set("saved", [...saved].join(" "));
    for (const x of $$("[data-save]")) if (x.dataset.save === e.id) label(x, e);
    drawSaved();
  });
  const current = () => byId[decodeURIComponent(location.hash.slice(1))];
  function mark() { const e = current(); for (const li of list.children) li.classList.toggle("on", !!e && li.dataset.id === e.id); }
  const urls = (e) => { const l = e.links || {}, o = []; for (const [k, v] of [["paper", l.paper], ["code", l.paper && l.code], ["doi", l.doi && "https://doi.org/" + l.doi], ["arxiv", l.arxiv && "https://arxiv.org/abs/" + l.arxiv], ["website", e.website], ["code", !l.paper && l.code], ["project", l.project], ["download", l.download]]) if (v) o.push([LABEL[k], v]); return o; };
  const facts = (rows) => el("dl", { className: "facts" }, rows.filter(([, v]) => v && (!Array.isArray(v) || v.length)).map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, v))));
  const filterButton = (name, value, text) => el("button", { type: "button", className: "chip", onclick: () => { form.reset(); if (form[name]?.tagName === "SELECT") form[name].value = value; else { const b = $(`[name=${name}][value="${value}"]`); if (b) b.checked = true; } changed(); close(); showPane("mid"); } }, text);
  function bibtex(e) {
    const names = (e.authors || []).map((a) => (a === "et al." ? "others" : a)).join(" and "), first = fold((e.authors || ["anon"])[0].split(" ").pop()).replace(/[^a-z]/g, "");
    const row = (k, v) => (v ? `  ${k} = {${v}},\n` : ""), pre = e.venue === "arXiv";
    return `@${pre ? "misc" : "inproceedings"}{${first}${e.year}${fold(e.title).split(/[^a-z0-9]+/).find((w) => w.length > 3) || ""},\n` + row("title", `{${e.title}}`) + row("author", names) + row(pre ? "howpublished" : "booktitle", e.venue) + row("year", e.year) + row("doi", e.links.doi) + row("eprint", e.links.arxiv) + row("archivePrefix", e.links.arxiv && "arXiv") + "}";
  }
  function similar(e) {
    const score = (x) => (x.category === e.category ? 2 : 0) + (x.tags || []).filter((t) => (e.tags || []).includes(t)).length * 2 + (x.datasets || []).filter((d) => (e.datasets || []).includes(d)).length + (x.sign_languages || []).filter((s) => (e.sign_languages || []).includes(s)).length;
    return db[e.kind].filter((x) => x !== e).map((x) => [score(x), x]).filter(([s]) => s > 2).sort((a, b) => b[0] - a[0] || b[1].year - a[1].year).slice(0, 5).map(([, x]) => x);
  }
  function checked(e) {
    const v = e.verification;
    return v.status === "verified" ? `Compared with its official page on ${nice(v.checked)}.${v.tags === "page" ? " Tags, languages and datasets were taken from that page by a tool." : v.tags === "auto" && e.kind === "papers" ? " Tags were guessed from the title." : ""}` : v.status === "partial" ? `Partly checked${v.checked ? " on " + nice(v.checked) : ""}.` : v.status === "submitted" ? "Suggested by a contributor, not checked yet." : "Imported from another list, not checked yet.";
  }
  function drawDetail(move) {
    const e = current();
    cols.classList.toggle("open", !!e);
    mark();
    if (!e) {
      detail.replaceChildren(el("div", { className: "scroll" }, el("h2", {}, "Pick an entry"), el("p", {}, "Its links, tags and related work show here.")));
      if (rightTab === "detail") showRight(resting);
      return;
    }
    const chips = el("div", { className: "chipset" }, filterableChips(e)), kin = e.kind === "events" ? [] : similar(e), path = e.kind === "papers" ? `papers/${e.year}/${e.id}.yaml` : `${e.kind}/${e.id}.yaml`;
    const body = el("div", { className: "scroll" },
      el("button", { type: "button", className: "back", onclick: close }, "Close"),
      el("h2", { tabIndex: -1 }, e.label),
      e.kind === "papers" ? el("p", { className: "by" }, (e.authors || []).join(", ")) : e.full_name ? el("p", { className: "by" }, e.full_name) : null,
      e.summary ? el("p", { className: "sum" }, e.summary) : null,
      el("p", { className: "go" }, urls(e).map(([t, u], i) => el("a", { href: u, className: i ? "button second" : "button" }, i ? t : "Open " + (t === "DOI" || t === "arXiv" ? t : t.toLowerCase()))), saveButton(e)),
      chips,
      e.kind === "papers" ? facts([["Venue", `${e.venue} ${e.year}`], ["Sign language", (e.sign_languages || []).map((s) => meta.langs[s][1]).join(", ")], ["Datasets", (e.datasets || []).flatMap((d, i) => [i ? ", " : "", el("a", { href: "#" + d }, byId[d].name)])]])
        : e.kind === "datasets" ? facts([["Sign language", languages(e)], ["Hours", e.hours], ["Samples", e.samples], ["Vocabulary", e.vocabulary], ["Signers", e.signers], ["Good to know", e.about], ["Licence", [e.license, e.terms].filter(Boolean).join(". ")], ["Access", { open: "Open", "on-request": "On request", restricted: "Restricted", unreleased: "Unreleased" }[e.access]], ["Year", String(e.year)]])
        : facts([["Dates", range(e)], ["Place", e.location], ["Part of", byId[e.parent] ? el("a", { href: "#" + e.parent }, byId[e.parent].name) : e.parent]]),
      e.kind === "events" ? [el("h3", {}, "Deadlines"), e.deadlines.length ? el("ul", { className: "mini" }, e.deadlines.map((d) => el("li", { className: isPast(d) ? "gone" : "" }, el("strong", {}, d.label), el("span", {}, [nice(d.date), d.time, d.timezone].filter(Boolean).join(" ") + (isPast(d) ? "" : ` (${left(daysLeft(d))})`)), !isPast(d) && local(d) ? el("span", {}, `Your time: ${local(d)}`) : null))) : el("p", {}, "None published when we looked.")] : null,
      usedBy[e.id] ? [el("h3", {}, "Papers that use it"), mini(usedBy[e.id].slice(0, 6)), usedBy[e.id].length > 6 ? el("p", {}, el("button", { type: "button", className: "button second", onclick: () => usersOf(e.id) }, `Show all ${usedBy[e.id].length} papers`)) : null] : null,
      kin.length ? [el("h3", {}, "Related " + e.kind), el("ul", { className: "mini" }, kin.map((x) => el("li", {}, el("a", { href: "#" + x.id }, x.label), el("span", {}, x.kind === "papers" ? `${x.venue} ${x.year}` : by(x)))))] : null,
      e.kind === "papers" ? cite(e) : null,
      el("h3", {}, "About this entry"),
      el("p", {}, checked(e), " ", e.verification.note || "", (e.verification.unconfirmed || []).length ? ` From another list and not found on that page: ${e.verification.unconfirmed.join(", ")}.` : ""),
      (e.sources || []).length ? el("p", {}, "Found in ", e.sources.flatMap((s, i) => [i ? ", " : "", el("a", { href: meta.sources[s][1] }, meta.sources[s][0])]), ".") : null,
      el("p", {}, el("a", { href: meta.edit + path }, "Correct this entry on GitHub")));
    detail.replaceChildren(body);
    showRight("detail");
    if (move) $("h2", body).focus({ preventScroll: true });
  }
  function usersOf(id) {
    state.kind = "papers"; form.reset(); drawControls();
    const b = $(`[name=data][value="${id}"]`);
    if (b) b.checked = true;
    changed(); close(); showPane("mid");
  }
  function filterableChips(e) {
    const same = e.kind === state.kind;
    const mk = (n, v, t, c) => { const x = same ? filterButton(n, v, t) : el("span", { className: "chip" }, t); if (c) x.classList.add("cat", "h-" + c); return x; };
    return [mk("cat", e.category, cat[e.kind][e.category].name, cat[e.kind][e.category].hue), e.venue_id && e.venue_id !== "other" ? mk("venue", e.venue_id, venue[e.venue_id].name) : null, mk("year", e.year, String(e.year)), ...(e.tags || []).map((t) => { const x = mk("tag", t, tagName[t]); if (tag[t].full) x.title = tag[t].full; return x; })];
  }
  function cite(e) {
    const text = bibtex(e), pre = el("pre", {}, el("code", {}, text)), note = el("span", { role: "status" });
    return el("details", { className: "cite" }, el("summary", {}, "BibTeX"), pre, el("button", { type: "button", className: "button second", onclick: async () => { try { await navigator.clipboard.writeText(text); note.textContent = " Copied"; } catch { getSelection().selectAllChildren(pre); note.textContent = " Selected, copy it with your keyboard"; } } }, "Copy"), note);
  }
  let opener = null;
  function close() {
    if (!location.hash) return;
    try { history.pushState(null, "", location.pathname + location.search); } catch { location.hash = ""; }
    drawDetail(false);
    opener?.isConnected && opener.focus({ preventScroll: true });
  }

  // ---- panes, folding, events
  function showPane(p) { cols.dataset.pane = p; for (const b of $$(".panes button")) b.setAttribute("aria-pressed", String(b.dataset.pane === p)); }
  function foldCol(side, hide) {
    cols.classList.toggle("no-" + side, hide);
    const b = $(`[data-fold=${side}]`);
    b.setAttribute("aria-expanded", String(!hide));
    b.setAttribute("aria-label", `${hide ? "Show" : "Hide"} the ${side} column`);
  }
  for (const b of $$(".panes button")) b.onclick = () => showPane(b.dataset.pane);
  for (const b of $$("[data-fold]")) { const s = b.dataset.fold; foldCol(s, store.get(s) === "1"); b.onclick = () => { const h = !cols.classList.contains("no-" + s); foldCol(s, h); store.set(s, h ? "1" : "0"); }; }
  for (const b of $$("[data-left]")) b.onclick = () => { for (const x of $$("[data-left]")) x.setAttribute("aria-pressed", String(x === b)); $("[data-due]").hidden = b.dataset.left !== "due"; $("[data-cats]").hidden = b.dataset.left !== "cat"; };
  for (const b of $$("[data-right]")) b.onclick = () => showRight(b.dataset.right);

  // Width of the side columns: drag, or arrow keys; double click puts the default back.
  const size = (s, px) => { px ? cols.style.setProperty("--w" + s[0], px + "px") : cols.style.removeProperty("--w" + s[0]); };
  const width = (s) => $("." + s, cols).getBoundingClientRect().width;
  for (const g of $$("[data-grip]")) {
    const s = g.dataset.grip, sign = s === "left" ? 1 : -1;
    const set = (px) => { size(s, Math.round(Math.max(200, Math.min(px, cols.clientWidth * (s === "left" ? 0.28 : 0.48))))); g.setAttribute("aria-valuenow", String(Math.round(width(s)))); };
    const keep = () => store.set("w-" + s, String(Math.round(width(s))));
    const was = +store.get("w-" + s);
    if (was) set(was);
    g.onpointerdown = (e) => {
      if (e.button) return;
      e.preventDefault();
      if (cols.classList.contains("no-" + s)) foldCol(s, false);
      const x0 = e.clientX, w0 = width(s);
      g.setPointerCapture(e.pointerId);
      cols.classList.add("sizing");
      g.onpointermove = (m) => set(w0 + sign * (m.clientX - x0));
      g.onpointerup = g.onpointercancel = () => { g.onpointermove = null; cols.classList.remove("sizing"); keep(); };
    };
    g.ondblclick = () => { size(s, 0); store.set("w-" + s, ""); };
    g.onkeydown = (e) => { const d = { ArrowRight: 24, ArrowLeft: -24 }[e.key]; if (d) { e.preventDefault(); set(width(s) + sign * d); keep(); } };
  }

  // One column across the whole page, until it is pressed again.
  function widen(c) {
    if (c) cols.dataset.full = c; else delete cols.dataset.full;
    for (const b of $$("[data-wide]")) { const on = b.dataset.wide === c, n = { left: "left", mid: "middle", right: "right" }[b.dataset.wide]; b.setAttribute("aria-pressed", String(on)); b.setAttribute("aria-label", on ? "Show all columns again" : `Show only the ${n} column`); b.title = b.getAttribute("aria-label"); }
  }
  for (const b of $$("[data-wide]")) b.onclick = () => widen(b.dataset.wide === cols.dataset.full ? null : b.dataset.wide);
  widen(null);
  for (const b of $$("[data-open]")) b.onclick = () => openPanel(b.getAttribute("aria-expanded") === "true" ? null : b.dataset.open);
  for (const b of $$("[data-kind]")) b.onclick = () => setKind(b.dataset.kind);
  $("[data-slonly]").onchange = drawDue;
  form.addEventListener("input", changed);
  form.addEventListener("reset", () => setTimeout(changed));
  form.addEventListener("submit", (e) => e.preventDefault());
  more.onclick = () => { state.shown += PAGE; drawList(); };
  cols.addEventListener("click", (e) => { const a = e.target.closest('a[href^="#"]'); if (a) opener = a; const li = e.target.closest(".items li[data-id]"); if (li && !e.target.closest("a, button") && !String(getSelection())) $("a", li).click(); });
  addEventListener("hashchange", () => { if (current() && cols.dataset.full && cols.dataset.full !== "right") widen(null); if (cols.classList.contains("no-right") && current()) foldCol("right", false); drawDetail(true); });
  addEventListener("popstate", () => drawDetail(false));
  addEventListener("keydown", (e) => {
    if (e.key === "Escape") { if (cols.dataset.full) widen(null); else if (current()) close(); }
    if (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); form.q.focus(); }
  });

  drawControls();
  for (const k of ["q", "cat", "lang"]) if (params.has(k)) form[k].value = params.get(k);
  for (const c of [form.cat, form.lang]) if (c.selectedIndex < 0) c.selectedIndex = 0;
  for (const k of ["ok", "major", "code"]) form[k].checked = params.has(k);
  for (const k of ["tag", "venue", "year", "data"]) for (const t of params.getAll(k)) { const b = $$(`[name=${k}]`, form).find((x) => x.value === t); if (b) b.checked = true; }
  drawNew();
  drawSaved();
  drawDue();
  drawList();
  drawCats();
  drawDetail(false);
})();
