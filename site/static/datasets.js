// The dataset table: sorting, opening a row, and keeping units apart. filter.js decides which rows show.
(() => {
  const form = document.querySelector("[data-filters]"), table = document.querySelector(".grid table"), rows = [...table.tBodies];
  const heads = [...table.querySelectorAll("th button[data-sort]")], { sort, up } = form.elements;
  const groups = new Map(JSON.parse(document.getElementById("groups").textContent)), order = [...groups.keys()];
  const column = (key) => (key === "name" ? 0 : heads.find((b) => b.dataset.sort === key).closest("th").cellIndex);
  const cell = (body, key) => body.rows[0].cells[column(key)];
  const byName = (a, b) => a.dataset.name.localeCompare(b.dataset.name, "en", { numeric: true });

  function draw() {
    const key = sort.value || "papers", asc = up.checked;
    const value = (b) => (cell(b, key).dataset.v === undefined ? null : +cell(b, key).dataset.v);
    // Clips, sentences and tokens are not the same thing, so samples are ranked within their own unit group.
    const rank = (b) => (key === "samples" ? (order.indexOf(cell(b, key).dataset.group) + 1 || order.length + 1) : 0);
    rows.sort((a, b) => {
      if (key === "name") return asc ? byName(b, a) : byName(a, b);
      const x = value(a), y = value(b);
      if (x === null || y === null) return (x === null) - (y === null) || byName(a, b);
      return rank(a) - rank(b) || (asc ? x - y : y - x) || byName(a, b);
    });
    for (const g of table.querySelectorAll(".grp")) g.remove();
    const out = [];
    let last;
    for (const b of rows) {
      const missing = key !== "name" && value(b) === null, g = missing ? "none" : key === "samples" ? cell(b, key).dataset.group : "";
      if (!b.hidden) {
        if (g !== last && g) {
          const t = document.createElement("tbody"), th = document.createElement("th");
          t.className = "grp"; th.colSpan = 13; th.scope = "rowgroup"; th.innerHTML = "<span></span>";
          th.firstChild.textContent = missing ? `${heads.find((h) => h.dataset.sort === key).textContent} not stated` : groups.get(g);
          t.insertRow().append(th);
          out.push(t);
        }
        last = g;
      }
      out.push(b);
    }
    table.append(...out);
    for (const h of heads) {
      const on = h.dataset.sort === key, th = h.closest("th");
      if (on) th.setAttribute("aria-sort", (key === "name") !== asc ? "ascending" : "descending"); else th.removeAttribute("aria-sort");
    }
  }
  for (const h of heads) h.onclick = () => {
    const key = h.dataset.sort === "papers" ? "" : h.dataset.sort;
    up.checked = sort.value === key ? !up.checked : false;
    sort.value = key;
    sort.dispatchEvent(new Event("input", { bubbles: true }));
  };
  // A new choice in the menu starts from its natural direction.
  sort.addEventListener("change", () => { if (up.checked) { up.checked = false; sort.dispatchEvent(new Event("input", { bubbles: true })); } });

  const open = (body, on) => { body.rows[1].hidden = !on; body.querySelector(".more-btn").setAttribute("aria-expanded", String(on)); };
  table.addEventListener("click", (e) => {
    const body = e.target.closest("tbody[id]");
    if (!body || e.target.closest("a, input, .more") || String(getSelection())) return;
    open(body, body.rows[1].hidden);
  });
  // An address that names a dataset opens it.
  const here = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (here && here.matches("tbody")) open(here, true);

  // The column names stay in view below the filters, whatever height those have.
  const bar = () => table.style.setProperty("--bar", form.offsetHeight + "px");
  new ResizeObserver(bar).observe(form);
  document.addEventListener("filtered", draw);
  bar();
  draw();
})();
