(() => {
  const cfg = JSON.parse(document.querySelector("#page-config").textContent);
  const url = new URL(location.href);
  const id = url.searchParams.get("photo");
  const photo = Object.hasOwn(cfg.enquiryPhotos, id) ? cfg.enquiryPhotos[id] : null;
  const ja = document.documentElement.lang === "ja";
  const preview = document.querySelector("#enquiry-photo");
  const mail = document.querySelector("#enquiry-mail");
  const mailBase = mail.href;
  const copyPhoto = document.querySelector("#copy-photo");
  const services = [...document.querySelectorAll("[data-service]")];
  let selected = services.find(button => button.dataset.service === url.searchParams.get("service"));
  let details = "";
  let workUrl = "";
  if (photo) {
    const img = preview.querySelector("img");
    img.src = photo.thumb;
    img.alt = photo.alt;
    preview.querySelector("h2").textContent = photo.title;
    preview.querySelector("p").textContent = photo.place;
    preview.querySelector("a").href = photo.url;
    workUrl = new URL(photo.url, document.querySelector('link[rel="canonical"]').href).href;
    preview.hidden = false;
    copyPhoto.hidden = false;
  }
  function update() {
    services.forEach(button => button.setAttribute("aria-pressed", String(button === selected)));
    const lines = [];
    if (photo) lines.push(photo.title, photo.place, "ID: " + id, workUrl);
    if (selected) lines.push((ja ? "相談分野：" : "Service: ") + selected.textContent);
    details = lines.filter(Boolean).join("\n");
    const prompt = ja ? "ご相談内容：\n使用媒体：\nご希望の時期：" : "Project details:\nIntended use:\nTiming:";
    const subject = photo?.title || selected?.textContent || (ja ? "撮影・写真利用のご相談" : "Photography enquiry");
    mail.href = mailBase + "?subject=" + encodeURIComponent("PHOTOMI GALLERY · " + subject)
      + "&body=" + encodeURIComponent([details, prompt].filter(Boolean).join("\n\n"));
  }
  for (const button of services) button.addEventListener("click", () => {
    selected = selected === button ? null : button;
    if (selected) url.searchParams.set("service", selected.dataset.service);
    else url.searchParams.delete("service");
    history.replaceState(history.state, "", url);
    document.dispatchEvent(new Event("photomi:filters"));
    update();
  });
  async function copy(value) {
    const status = document.querySelector("#enquiry-status");
    const manual = document.querySelector("#enquiry-manual");
    manual.hidden = true;
    try {
      await navigator.clipboard.writeText(value);
      status.textContent = ja ? "コピーしました。" : "Copied.";
    } catch {
      manual.value = value;
      manual.hidden = false;
      manual.focus();
      manual.select();
      status.textContent = ja ? "選択した内容をコピーしてください。" : "Copy the selected text.";
    }
  }
  document.querySelector("#copy-address").onclick = () => copy(document.querySelector("#enquiry-address").textContent);
  copyPhoto.onclick = () => copy(details);
  update();
})();
