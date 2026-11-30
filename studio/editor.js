(() => {
  "use strict";
  const $ = (s) => document.querySelector(s),
    edit = $("#edit"),
    setting = $("#setting-form"),
    notice = $("#message");
  let state,
    current = null,
    dirty = false,
    settingsDirty = false,
    uploading = false;
  const bilingual = {
    title: "タイトル",
    description: "作品説明",
    alt: "代替テキスト（写真に写っているもの）",
    city: "撮影都市（確認済みのみ）",
    region: "州・地域（確認済みのみ）",
    place: "スポット",
    animal: "動物名",
    story: "撮影エピソード",
  };
  const optics = {
    camera: "カメラ",
    lens: "レンズ",
    aperture: "F値",
    iso: "ISO",
    shutter: "シャッタースピード",
    focalLength: "焦点距離",
  };
  const configLabels = {
    publicBaseUrl: "公開URL（末尾に /）",
    instagramUrl: "PHOTOMIのInstagram URL",
    horamiUrl: "HORAMIのURL",
    horamiInstagramUrl: "HORAMIのInstagram URL",
    toramiUrl: "TORAMIのURL",
    toramiInstagramUrl: "TORAMIのInstagram URL",
    contactEmail: "専用メール",
    contactFormUrl: "外部フォームURL",
    contactSubmitEndpoint: "Formspree送信先（任意）",
    goatCounterEndpoint: "PHOTOMI専用GoatCounter /count",
  };
  function status(text, err = false) {
    notice.textContent = text;
    notice.classList.toggle("error", err);
  }
  function safe(fn) {
    return async (e) => {
      try {
        await fn(e);
      } catch (error) {
        status(error.message, true);
      }
    };
  }
  async function api(action, body, headers = {}) {
    const binary = body instanceof Blob;
    const r = await fetch("/studio/api/" + action, {
      method: "POST",
      headers: {
        "X-Photomi-Studio": "1",
        "Content-Type": binary
          ? "application/octet-stream"
          : "application/json",
        ...headers,
      },
      body: binary ? body : JSON.stringify(body || {}),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || "操作に失敗しました。");
    return data;
  }
  function field(name, label, multi = false) {
    const wrap = document.createElement("label");
    wrap.textContent = label;
    const el = document.createElement(multi ? "textarea" : "input");
    el.name = name;
    if (multi) el.rows = 2;
    wrap.append(el);
    return wrap;
  }
  function checks(name, data) {
    const box = $("#" + name);
    for (const [key, v] of Object.entries(data)) {
      const label = document.createElement("label"),
        el = document.createElement("input");
      el.type = "checkbox";
      el.name = name;
      el.value = key;
      label.append(el, document.createTextNode(v.ja));
      box.append(label);
    }
  }
  function addFields() {
    for (const [key, name] of Object.entries(bilingual)) {
      const box = document.createElement("div");
      box.className = "field-pair";
      for (const lang of ["ja", "en"])
        box.append(
          field(
            key + "-" + lang,
            name + " · " + (lang === "ja" ? "日本語" : "English"),
            ["story", "description", "alt"].includes(key),
          ),
        );
      $("#bilingual").append(box);
    }
    for (const [key, label] of Object.entries(optics))
      $("#exif-fields").append(field(key, label));
    for (const [k, v] of Object.entries(configLabels))
      $("#settings-fields").append(field(k, v));
    const campaigns = field("campaignValues", "計測するUTM一覧（JSON）", true);
    $("#settings-fields").append(campaigns);
    checks("categories", state.taxonomy.categories);
    checks("tags", state.taxonomy.tags);
    checks("moods", state.taxonomy.moods);
    checks("serviceTags", state.taxonomy.services);
    edit.elements.country.add(new Option("未入力", ""));
    Object.entries(state.taxonomy.countries)
      .sort((a, b) => a[1].ja.localeCompare(b[1].ja, "ja"))
      .forEach(([key, v]) =>
        edit.elements.country.add(new Option(v.ja + " · " + key, key)),
      );
  }
  function renderSettings() {
    for (const k of Object.keys(configLabels))
      setting.elements[k].value = state.config[k] || "";
    setting.elements.campaignValues.value = JSON.stringify(
      state.config.campaignValues,
      null,
      2,
    );
    settingsDirty = false;
  }
  function dirtyOK() {
    return !dirty || confirm("保存していない編集内容を破棄して続けますか？");
  }
  function focusCrop() {
    const img = $("#focal-img");
    img.style.objectPosition =
      edit.elements.focalX.value + "% " + edit.elements.focalY.value + "%";
  }
  function select(id) {
    current = state.records.find((p) => p.id === id) || null;
    dirty = false;
    edit.hidden = !current;
    $("#empty-editor").hidden = !!current;
    if (!current) {
      list();
      return;
    }
    const p = current;
    for (const k of [
      "slug",
      "status",
      "country",
      "captureDate",
      "publishedAt",
      "locationVisibility",
      "trip",
      "captureDateBasis",
    ])
      edit.elements[k].value = p[k] || "";
    edit.elements.homeOrder.value = p.homeOrder ?? "";
    edit.elements.slug.readOnly = p.status === "published";
    edit.elements.featured.checked = p.featured;
    edit.elements.extraTags.value = (p.extraTags || [])
      .map((t) => t.ja + " | " + t.en)
      .join("\n");
    for (const k of Object.keys(bilingual))
      for (const l of ["ja", "en"])
        edit.elements[k + "-" + l].value = p[k]?.[l] || "";
    for (const k of Object.keys(optics))
      edit.elements[k].value = p.exif?.[k] || "";
    for (const k of ["tags", "categories", "moods", "serviceTags"])
      for (const c of edit.querySelectorAll("[name=" + k + "]"))
        c.checked = (p[k] || []).includes(c.value);
    [edit.elements.focalX.value, edit.elements.focalY.value] = p.focalPoint || [
      50, 50,
    ];
    const src =
      "/studio/" + (p.variants.find((v) => v.w >= 800) || p.variants[0]).path;
    $("#preview").src = src;
    $("#focal-img").src = src;
    focusCrop();
    $("#photo-id").textContent = p.id + " · " + p.width + " × " + p.height;
    list();
  }
  function list() {
    const q = $("#record-search").value.normalize("NFKC").toLowerCase().trim();
    const box = $("#records");
    box.replaceChildren();
    const matches = state.records.filter((p) =>
      [
        p.id,
        p.title.ja,
        p.title.en,
        p.status,
        p.status === "draft" ? "下書き" : "公開用",
      ]
        .join(" ")
        .toLowerCase()
        .includes(q),
    );
    $("#library-count").textContent =
      matches.length + " / " + state.records.length + "作品";
    for (const p of matches) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "record";
      b.setAttribute("aria-current", String(current?.id === p.id));
      const img = new Image(40, 40);
      img.alt = "";
      img.loading = "lazy";
      img.src = "/studio/" + p.variants[0].path;
      const label = document.createElement("span");
      label.textContent = p.title.ja || p.title.en || p.id;
      const meta = document.createElement("small");
      meta.textContent =
        (p.status === "draft" ? "下書き" : "公開用") +
        (p.featured ? " · Featured" : "");
      label.append(meta);
      b.append(img, label);
      b.onclick = () => {
        if (p.id !== current?.id && dirtyOK()) select(p.id);
      };
      box.append(b);
    }
  }
  edit.addEventListener("input", (e) => {
    if (e.target.id !== "replace") dirty = true;
    focusCrop();
  });
  setting.addEventListener("input", () => (settingsDirty = true));
  $("#record-search").addEventListener("input", list);
  edit.addEventListener(
    "submit",
    safe(async (e) => {
      e.preventDefault();
      const d = new FormData(edit),
        p = { id: current.id, revision: current.revision };
      for (const k of [
        "slug",
        "status",
        "country",
        "locationVisibility",
        "trip",
        "captureDateBasis",
        "captureDate",
        "publishedAt",
      ])
        p[k] = d.get(k);
      for (const k of Object.keys(bilingual))
        p[k] = { ja: d.get(k + "-ja"), en: d.get(k + "-en") };
      p.exif = Object.fromEntries(
        Object.keys(optics).map((k) => [k, d.get(k)]),
      );
      p.categories = d.getAll("categories");
      p.tags = d.getAll("tags");
      p.homeOrder = d.get("homeOrder") || null;
      p.serviceTags = d.getAll("serviceTags");
      p.moods = d.getAll("moods");
      p.featured = d.has("featured");
      p.focalPoint = [Number(d.get("focalX")), Number(d.get("focalY"))];
      p.extraTags = d
        .get("extraTags")
        .split("\n")
        .filter((s) => s.trim())
        .map((s) => {
          const a = s.split("|");
          if (a.length !== 2)
            throw Error(
              "追加タグは「日本語 | English」の形式で入力してください。",
            );
          return { ja: a[0].trim(), en: a[1].trim() };
        });
      const saved = await api("save", p);
      state.records[state.records.findIndex((x) => x.id === p.id)] = saved;
      select(saved.id);
      status(
        "作品を保存しました。サイトへの反映は「公開用ファイルを生成」から行えます。",
      );
    }),
  );
  $("#files").addEventListener(
    "change",
    safe(async (e) => {
      if (uploading) return;
      const files = [...e.target.files];
      if (!files.length) return;
      if (!dirtyOK()) {
        e.target.value = "";
        return;
      }
      uploading = true;
      e.target.disabled = true;
      let last = null,
        errors = [];
      try {
        for (const [i, f] of files.entries()) {
          status(i + 1 + " / " + files.length + " 枚を処理中…");
          try {
            if (f.size > 64 * 1024 * 1024) throw Error("64 MBを超えています。");
            const p = await api("import", f);
            state.records.push(p);
            last = p;
          } catch (err) {
            errors.push(f.name + " — " + err.message);
          }
        }
        if (last) select(last.id);
        status(
          files.length -
            errors.length +
            "枚を下書きに追加しました。" +
            (errors.length ? "\n" + errors.join("\n") : ""),
          !!errors.length,
        );
      } finally {
        uploading = false;
        e.target.disabled = false;
        e.target.value = "";
      }
    }),
  );
  $("#replace").addEventListener(
    "change",
    safe(async (e) => {
      const file = e.target.files[0];
      e.target.value = "";
      if (!file || !current || !dirtyOK()) return;
      if (
        !confirm(
          "選択中の画像を差し替えますか？ 撮影日と撮影情報を新しいファイルから読み直します。",
        )
      )
        return;
      status("画像を差し替えています…");
      const r = await api("replace/" + current.id, file, {
        "X-Photomi-Revision": current.revision,
      });
      state.records[state.records.findIndex((p) => p.id === r.id)] = r;
      select(r.id);
      status(
        "差し替えました。日付や撮影情報を確認し、公開用ファイルを生成してください。",
      );
    }),
  );
  $("#remove").addEventListener(
    "click",
    safe(async () => {
      if (
        !current ||
        !confirm(
          "「" +
            (current.title.ja || current.id) +
            "」を作品一覧から削除しますか？ 次の書き出しで公開ページからも取り除きます。",
        )
      )
        return;
      await api("delete", { id: current.id, revision: current.revision });
      state.records = state.records.filter((p) => p.id !== current.id);
      select(state.records[0]?.id);
      status("一覧から削除しました。次の書き出しで反映します。");
    }),
  );
  setting.addEventListener(
    "submit",
    safe(async (e) => {
      e.preventDefault();
      const d = new FormData(setting),
        p = Object.fromEntries(
          Object.keys(configLabels).map((k) => [k, d.get(k).trim()]),
        );
      p.showPreviewSamples = false;
      try {
        p.campaignValues = JSON.parse(d.get("campaignValues"));
      } catch {
        throw Error("UTM一覧のJSONを確認してください。");
      }
      p.revision = state.config.revision;
      await api("settings", p);
      state.config = (await (await fetch("/studio/api/state")).json()).config;
      renderSettings();
      status("設定を保存しました。公開用ファイルを生成すると反映されます。");
    }),
  );
  $("#build").addEventListener(
    "click",
    safe(async (e) => {
      if (dirty || settingsDirty)
        throw Error(
          "未保存の変更があります。作品または設定を保存してから書き出してください。",
        );
      if (uploading)
        throw Error("写真の処理が終わってから書き出してください。");
      const b = e.currentTarget;
      b.disabled = true;
      status("公開用画像とページを確認しています…");
      try {
        const r = await api("build");
        status(
          "書き出し完了 · " +
            r.photos +
            "作品" +
            " / 日英" +
            r.pages +
            "ページ。変更 " +
            r.changed.length +
            "件、削除 " +
            r.removed.length +
            "件。",
        );
        $("#changes").textContent =
          [
            ...r.changed.map((s) => "追加・更新　docs/" + s),
            ...r.removed.map((s) => "削除　docs/" + s),
          ].join("\n") || "変更はありません。";
      } finally {
        b.disabled = false;
      }
    }),
  );
  window.addEventListener("beforeunload", (e) => {
    if (dirty || settingsDirty) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
  safe(async () => {
    const r = await fetch("/studio/api/state");
    if (!r.ok) throw Error("ローカル編集室を起動し直してください。");
    state = await r.json();
    addFields();
    renderSettings();
    select(state.records[0]?.id);
  })();
})();
