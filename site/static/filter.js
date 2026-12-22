// Filters lists in the page and keeps the choice in the address, so a filtered view can be shared.
(() => {
  const form = document.querySelector("[data-filters]");
  if (form) {
    const items = [...document.querySelectorAll("[data-item]")].map((el) => ({
      el, cat: el.dataset.cat, tags: el.dataset.tags.split(" "), lang: el.dataset.lang.split(" "),
      year: +el.dataset.year, ok: el.dataset.ok === "1", major: el.dataset.major === "1", code: el.dataset.code === "1", text: fold(el.dataset.text + " " + el.dataset.lang),
    }));
    const out = form.querySelector("[data-result]"), reset = form.querySelector("[type=reset]");
    const empty = document.querySelector("[data-empty]"), tagCount = form.querySelector("[data-tagcount]");

    function fold(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }

    function read(params) {
      for (const el of form.elements) {
        if (!el.name) continue;
        if (el.type === "checkbox") el.checked = params.getAll(el.name).includes(el.value);
        else if (params.has(el.name)) el.value = params.get(el.name);
        if (el.tagName === "SELECT" && el.selectedIndex < 0) el.selectedIndex = 0;
      }
      if (params.has("tag")) form.querySelector("details").open = true;
    }

    function apply(updateUrl) {
      const f = new FormData(form);
      const words = fold(f.get("q") || "").split(/\s+/).filter(Boolean);
      const cat = f.get("cat"), lang = f.get("lang"), year = +f.get("year"), ok = f.has("ok"), major = f.has("major"), code = f.has("code"), tags = f.getAll("tag");
      let n = 0;
      for (const i of items) {
        const show = (!cat || i.cat === cat) && (!lang || i.lang.includes(lang)) && (!year || i.year >= year) &&
          (!ok || i.ok) && (!major || i.major) && (!code || i.code) && tags.every((t) => i.tags.includes(t)) && words.every((w) => i.text.includes(w));
        i.el.hidden = !show;
        n += show;
      }
      const active = [...f].filter(([, v]) => v);
      out.textContent = active.length ? `${n} of ${items.length} ${form.dataset.noun}` : `${items.length} ${form.dataset.noun}`;
      reset.hidden = !active.length;
      empty.hidden = n > 0;
      tagCount.textContent = tags.length ? `(${tags.length} chosen, entries must have all)` : "";
      if (updateUrl) {
        const q = new URLSearchParams(active).toString();
        try { history.replaceState(null, "", q ? "?" + q : location.pathname); } catch { /* embedded page */ }
      }
    }

    read(new URLSearchParams(location.search));
    apply(false);
    form.addEventListener("input", () => apply(true));
    form.addEventListener("reset", () => setTimeout(() => apply(true)));
    form.addEventListener("submit", (e) => e.preventDefault());
  }

  // Days left. A deadline without a stated time zone is counted by its calendar date.
  const now = new Date(), today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  for (const el of document.querySelectorAll("[data-date]")) {
    const days = Math.round((Date.parse(el.dataset.date) - today) / 864e5);
    el.classList.toggle("gone", days < 0);
    if (days >= 0 && days <= 60) el.querySelector("[data-left]").textContent = days === 0 ? "today" : days === 1 ? "1 day left" : `${days} days left`;
  }

  const scope = document.querySelector("[data-scope]");
  scope?.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    for (const x of scope.children) x.setAttribute("aria-pressed", x === b);
    for (const li of document.querySelectorAll("[data-scope-item]")) li.hidden = !!b.value && li.dataset.scopeItem !== b.value;
  });
})();
