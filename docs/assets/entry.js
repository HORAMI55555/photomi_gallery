(() => {
  const url = new URL(location.href);
  let choice = url.searchParams.get("lang");
  if (["ja", "en"].includes(choice)) {
    try { localStorage.setItem("photomi.language", choice); } catch {}
  } else {
    try {
      choice = localStorage.getItem("photomi.language");
    } catch {}
  }
  if (!["ja", "en"].includes(choice)) choice = "ja";
  url.searchParams.delete("lang");
  const next = new URL(choice + "/", url);
  next.search = url.search;
  next.hash = url.hash;
  location.replace(next.href);
})();
