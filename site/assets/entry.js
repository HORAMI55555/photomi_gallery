(() => {
  const url = new URL(location.href);
  let choice = url.searchParams.get("lang");
  if (!["ja", "en"].includes(choice)) {
    try {
      choice = localStorage.getItem("photomi.language");
    } catch {}
  }
  if (!["ja", "en"].includes(choice))
    choice = (navigator.language || "ja").startsWith("en") ? "en" : "ja";
  url.searchParams.delete("lang");
  const next = new URL(choice + "/", url);
  next.search = url.search;
  next.hash = url.hash;
  location.replace(next.href);
})();
