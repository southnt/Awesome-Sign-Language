// Filters lists in the page and keeps the choice in the address, so a filtered view can be shared.
(() => {
  const form = document.querySelector("[data-filters]");
  if (form) {
    const items = [...document.querySelectorAll("[data-item]")].map((el) => ({
      el, cat: el.dataset.cat, tags: el.dataset.tags.split(" "), lang: el.dataset.lang.split(" "),
      year: +el.dataset.year, ok: el.dataset.ok === "1", major: el.dataset.major === "1", code: el.dataset.code === "1", text: fold(el.dataset.text + " " + el.dataset.lang),
    }));
    const out = form.querySelector("[data-result]"), reset = form.querySelector("[type=reset]");
    const panel = form.querySelector("[data-tagpanel]"), opener = form.querySelector("[data-tagbutton]");
    const tags = (open) => { panel.hidden = !open; opener.setAttribute("aria-expanded", String(open)); };
    opener.onclick = () => tags(panel.hidden);
    // The category bar and the select are the same choice.
    const segs = [...document.querySelectorAll("[data-rail] [data-cat]")];
    for (const s of segs) s.addEventListener("click", (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); const c = form.elements.cat; c.value = c.value === s.dataset.cat ? "" : s.dataset.cat; apply(true); });
    const only = form.querySelector("[data-only]");
    const empty = document.querySelector("[data-empty]"), tagCount = form.querySelector("[data-tagcount]");

    function fold(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }

    function read(params) {
      for (const el of form.elements) {
        if (!el.name) continue;
        if (el.type === "checkbox") el.checked = params.getAll(el.name).includes(el.value);
        else if (params.has(el.name)) el.value = params.get(el.name);
        if (el.tagName === "SELECT" && el.selectedIndex < 0) el.selectedIndex = 0;
      }
      if (params.has("tag")) tags(true);
    }

    function apply(updateUrl) {
      // Ticked rows stay ticked while other filters hide them; the pill shows nothing but those rows.
      const ticked = only ? [...form.elements].filter((el) => el.name === "pick" && el.checked).map((el) => el.value) : [];
      if (only) { only.hidden = !ticked.length; only.querySelector("[data-picks]").textContent = ticked.length; if (!ticked.length) form.elements.only.checked = false; }
      const f = new FormData(form);
      const words = fold(f.get("q") || "").split(/\s+/).filter(Boolean);
      const cat = f.get("cat"), lang = f.get("lang"), year = +f.get("year"), ok = f.has("ok"), major = f.has("major"), code = f.has("code"), few = f.has("only"), picked = f.getAll("tag");
      let n = 0;
      for (const i of items) {
        const show = (!cat || i.cat === cat) && (!lang || i.lang.includes(lang)) && (!year || i.year >= year) &&
          (!ok || i.ok) && (!major || i.major) && (!code || i.code) && (!few || ticked.includes(i.el.id)) && picked.every((t) => i.tags.includes(t)) && words.every((w) => i.text.includes(w));
        i.el.hidden = !show;
        n += show;
      }
      const kept = [...f].filter(([, v]) => v), active = kept.filter(([k]) => !["sort", "up", "pick"].includes(k));
      out.textContent = active.length ? `${n} of ${items.length} ${form.dataset.noun}` : `${items.length} ${form.dataset.noun}`;
      reset.hidden = !active.length && !ticked.length;
      empty.hidden = n > 0;
      tagCount.textContent = picked.length || "";
      for (const s of segs) s.setAttribute("aria-current", String(s.dataset.cat === cat));
      if (updateUrl) {
        const q = new URLSearchParams(kept).toString();
        try { history.replaceState(null, "", q ? "?" + q : location.pathname); } catch { /* embedded page */ }
      }
      document.dispatchEvent(new Event("filtered"));
    }

    read(new URLSearchParams(location.search));
    apply(false);
    document.addEventListener("input", (e) => { if (e.target.form === form) apply(true); });
    form.addEventListener("reset", () => setTimeout(() => apply(true)));
    form.addEventListener("submit", (e) => e.preventDefault());
  }

  // Days left. A deadline without a stated time zone is counted by its calendar date.
  const now = new Date(), today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  for (const el of document.querySelectorAll("[data-count]")) {
    const { count, time, zone } = el.dataset;
    const days = time ? Math.floor((Date.parse(`${count}T${time}:00Z`) + (zone === "AoE" ? 432e5 : 0) - now) / 864e5) : Math.round((Date.parse(count) - today) / 864e5);
    el.querySelector("b").textContent = days < 0 ? "Past" : days || "Today";
    el.querySelector("span").textContent = days <= 0 ? "" : days === 1 ? "day" : "days";
  }

  const scope = document.querySelector("[data-scope]");
  scope?.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    for (const x of scope.children) x.setAttribute("aria-pressed", x === b);
    for (const li of document.querySelectorAll("[data-scope-item]")) li.hidden = !!b.value && li.dataset.scopeItem !== b.value;
  });
})();
