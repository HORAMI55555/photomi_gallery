(async () => {
  "use strict";
  const form = document.querySelector("#filters");
  const root = document.body.dataset.base,
    lang = document.documentElement.lang,
    ja = lang === "ja";
  const sort = document.querySelector("[name=sort]"),
    count = document.querySelector("#result-count"),
    grid = document.querySelector("#gallery-results"),
    empty = document.querySelector("#no-results"),
    more = document.querySelector("#load-more"),
    clear = document.querySelector("#reset-filters"),
    active = document.querySelector("#active-filters");
  const all = ja ? "すべて" : "All",
    keys = ["q", "area", "country", "city", "year", "tag"],
    normal = (s) => (s || "").normalize("NFKC").trim().toLocaleLowerCase(),
    collator = new Intl.Collator(lang, { numeric: true });
  const get = async (path) => {
    const r = await fetch(root + "data/" + path);
    if (!r.ok) throw Error();
    return r.json();
  };
  let photos, tax;
  try {
    [photos, tax] = await Promise.all([
      get("photos.json"),
      get("taxonomy.json"),
    ]);
  } catch {
    const p = document.createElement("p");
    p.className = "sample-note";
    p.textContent = ja
      ? "検索データを読み込めませんでした。ページを再読み込みしてください。"
      : "Search data could not be loaded. Please reload this page.";
    form.before(p);
    return;
  }
  const l = (p) => p?.[lang] || "",
    values = (o) => Object.values(o || {}),
    index = new Map();
  for (const p of photos) {
    const arr = [p.id, p.slug, p.country, ...values(tax.countries[p.country])];
    for (const k of [
      "title",
      "description",
      "alt",
      "city",
      "place",
      "animal",
      "story",
    ])
      arr.push(...values(p[k]));
    for (const k of p.categories) arr.push(k, ...values(tax.categories[k]));
    for (const k of p.tags) arr.push(k, ...values(tax.tags[k]));
    for (const v of p.extraTags || []) arr.push(...values(v));
    index.set(p.id, normal(arr.filter(Boolean).join(" ")));
  }
  let shown = 24;
  function cityOptions(selected) {
    const region = form.elements.area.value,
      country = form.elements.country.value;
    const cities = new Map();
    for (const p of photos) {
      if (
        (!country || country === p.country) &&
        (!region ||
          (region === "japan"
            ? p.country === "JP"
            : p.country && p.country !== "JP")) &&
        p.city?.en
      )
        cities.set(p.city.en, l(p.city));
    }
    const select = form.elements.city;
    select.replaceChildren(new Option(all, ""));
    for (const [k, v] of [...cities.entries()].sort((a, b) =>
      collator.compare(a[1], b[1]),
    ))
      select.add(new Option(v, k));
    select.value = cities.has(selected) ? selected : "";
  }
  function countryOptions(selected) {
    const area = form.elements.area.value;
    const countries = [
      ...new Set(
        photos
          .map((p) => p.country)
          .filter(
            (c) => c && (!area || (area === "japan" ? c === "JP" : c !== "JP")),
          ),
      ),
    ].sort((a, b) =>
      collator.compare(l(tax.countries[a]), l(tax.countries[b])),
    );
    const el = form.elements.country;
    el.replaceChildren(new Option(all, ""));
    for (const k of countries) el.add(new Option(l(tax.countries[k]), k));
    el.value = countries.includes(selected) ? selected : "";
  }
  function restore() {
    const p = new URLSearchParams(location.search);
    for (const key of keys) form.elements[key].value = p.get(key) || "";
    countryOptions(p.get("country"));
    cityOptions(p.get("city"));
    for (const el of form.querySelectorAll("[name=cat]"))
      el.checked = p.getAll("cat").includes(el.value);
    sort.value = ["new", "date", "title", "featured"].includes(p.get("sort"))
      ? p.get("sort")
      : "new";
    shown = 24;
    draw();
  }
  function state() {
    return Object.fromEntries(
      keys.map((k) => [k, form.elements[k].value.trim()]),
    );
  }
  function cats() {
    return [...form.querySelectorAll("[name=cat]:checked")].map((x) => x.value);
  }
  function update() {
    const u = new URL(location.href);
    for (const k of [...keys, "cat", "sort"]) u.searchParams.delete(k);
    for (const [k, v] of Object.entries(state()))
      if (v) u.searchParams.set(k, v);
    for (const k of cats()) u.searchParams.append("cat", k);
    if (sort.value !== "new") u.searchParams.set("sort", sort.value);
    if (u.href !== location.href) history.pushState(null, "", u);
    shown = 24;
    draw();
    document.dispatchEvent(new Event("photomi:filters"));
  }
  function buildCard(p) {
    const card = document.createElement("article");
    card.className = "photo-card";
    const link = document.createElement("a");
    link.href = root + lang + "/photos/" + p.slug + "/";
    const box = document.createElement("div");
    box.className = "card-image";
    const img = new Image();
    img.loading = "lazy";
    img.decoding = "async";
    img.width = p.width;
    img.height = p.height;
    img.sizes = "(max-width:360px) 90vw, (max-width:800px) 44vw, 30vw";
    img.srcset = p.variants
      .map((v) => root + v.path + " " + v.w + "w")
      .join(",");
    img.src = root + (p.variants.find((v) => v.w >= 480) || p.variants[0]).path;
    img.alt = l(p.alt);
    box.append(img);
    const h = document.createElement("h3"),
      meta = document.createElement("p");
    h.textContent = l(p.title);
    meta.className = "meta";
    meta.textContent = [
      p.sample ? (ja ? "仮展示" : "Sample") : "",
      ...new Set([l(p.place), l(p.city), l(tax.countries[p.country])]),
    ]
      .filter(Boolean)
      .join(" · ");
    link.append(box, h, meta);
    card.append(link);
    return card;
  }
  function chip(label, remove) {
    const el = document.createElement("button");
    el.type = "button";
    el.className = "active-chip";
    el.textContent = label + " ×";
    el.setAttribute("aria-label", (ja ? "解除：" : "Remove: ") + label);
    el.addEventListener("click", () => {
      remove();
      update();
      window.photomiEvent("filter_remove");
    });
    active.append(el);
  }
  function draw() {
    const s = state(),
      selected = cats(),
      terms = normal(s.q).split(/\s+/).filter(Boolean);
    const results = photos.filter(
      (p) =>
        (!s.area ||
          (s.area === "japan"
            ? p.country === "JP"
            : p.country && p.country !== "JP")) &&
        (!s.country || s.country === p.country) &&
        (!s.city || s.city === p.city?.en) &&
        (!s.year || p.captureDate?.startsWith(s.year)) &&
        (!s.tag ||
          p.tags.includes(s.tag) ||
          (p.extraTags || []).some((x) => "custom:" + x.en === s.tag)) &&
        (!selected.length || selected.some((k) => p.categories.includes(k))) &&
        terms.every((term) => index.get(p.id).includes(term)),
    );
    results.sort((a, b) => {
      if (sort.value === "title")
        return collator.compare(l(a.title), l(b.title));
      if (sort.value === "featured" && a.featured !== b.featured)
        return Number(b.featured) - Number(a.featured);
      if (sort.value === "date") {
        const d = (b.captureDate || "").localeCompare(a.captureDate || "");
        if (d) return d;
      }
      return (b.publishedAt || "").localeCompare(a.publishedAt || "");
    });
    count.textContent = ja
      ? results.length + "作品"
      : results.length +
        (results.length === 1 ? " photograph" : " photographs");
    empty.hidden = results.length > 0;
    more.hidden = results.length <= shown;
    grid.replaceChildren(...results.slice(0, shown).map(buildCard));
    active.replaceChildren();
    for (const [k, v] of Object.entries(s)) {
      if (!v) continue;
      const input = form.elements[k];
      chip(k === "q" ? v : input.selectedOptions[0]?.textContent || v, () => {
        input.value = "";
        if (k === "area") countryOptions(s.country);
        if (k === "area" || k === "country") cityOptions(s.city);
      });
    }
    for (const k of selected)
      chip(l(tax.categories[k]), () => {
        form.querySelector('[value="' + k + '"]').checked = false;
      });
    clear.hidden = !active.childElementCount && sort.value === "new";
  }
  function reset() {
    form.reset();
    sort.value = "new";
    countryOptions("");
    cityOptions("");
    update();
    window.photomiEvent("filter_reset");
  }
  clear.addEventListener("click", reset);
  document.querySelector("[data-clear]").addEventListener("click", reset);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    update();
    if (form.elements.q.value.trim()) window.photomiEvent("search");
  });
  form.addEventListener("change", (e) => {
    const el = e.target;
    if (el.name === "q") return;
    if (el.name === "area") countryOptions(form.elements.country.value);
    if (el.name === "country" || el.name === "area")
      cityOptions(form.elements.city.value);
    update();
    let v = el.value || "all";
    if (["city", "tag"].includes(el.name)) v = v === "all" ? "all" : "selected";
    window.photomiEvent(
      "filter_apply/" +
        el.name +
        "/" +
        v +
        (el.name === "cat" ? (el.checked ? "/on" : "/off") : ""),
    );
  });
  sort.addEventListener("change", () => {
    update();
    window.photomiEvent("sort/" + sort.value);
  });
  more.addEventListener("click", () => {
    const prev = shown;
    shown += 24;
    draw();
    grid.children[prev]?.querySelector("a")?.focus();
  });
  window.addEventListener("popstate", restore);
  restore();
})();
