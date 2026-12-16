"""Build the bilingual static site. Replace a complete staged tree on success."""

from discovery import recommendations
import contextlib
import csv
import fcntl
import hashlib
import html
import io
import json
import os
import re
from pathlib import Path
import shutil
import tempfile
from xml.etree import ElementTree as ET
from social import SocialCards, VERSION
from model import (
    ROOT,
    CATALOG,
    PRIVATE,
    DOCS,
    LANGS,
    read,
    save,
    json_text,
    scrub,
    public_record,
    read_library,
    validate_config,
    SLUG,
)
from pages import Page, make_groups, HOME_SEO, home_identity, json_html



@contextlib.contextmanager
def lock():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with (PRIVATE / "studio.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(guard, fcntl.LOCK_UN)


def hashfile(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(256 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class Output:
    def __init__(self, stage):
        self.stage = stage
        self.changed = []

    def put(self, rel, data=None, source=None):
        path = self.stage / rel
        old = DOCS / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            data = data.encode("utf-8")
        if old.is_file() and (
            (
                source
                and (
                    source == old
                    or (
                        source.stat().st_size == old.stat().st_size
                        and hashfile(source) == hashfile(old)
                    )
                )
            )
            or (
                data is not None
                and old.stat().st_size == len(data)
                and old.read_bytes() == data
            )
        ):
            try:
                os.link(old, path)
            except OSError:
                shutil.copy2(old, path)
        else:
            self.changed.append(rel)
            if source:
                shutil.copyfile(source, path)
            else:
                path.write_bytes(data)

    def image(self, key, layout, sources, renderer, fingerprint, cache, prior):
        stamp = hashlib.sha256("|".join([fingerprint, layout, *(hashfile(src) for src in sources)]).encode()).hexdigest()
        rel = f"share/{VERSION}/{key}-{stamp[:12]}.jpg"
        cache[rel] = stamp
        if prior.get(rel) == stamp and (DOCS / rel).is_file():
            self.put(rel, source=DOCS / rel)
        else:
            self.put(rel, renderer.render(layout, sources))
        return rel


def home_alias(base, image, instagram):
    doc = """<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HOME_TITLE</title><meta name="description" content="HOME_DESC"><meta property="og:title" content="HOME_TITLE"><meta property="og:description" content="HOME_DESC"><meta property="og:image" content="BASEassets/brand/crystal-share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:type" content="website"><meta name="twitter:card" content="summary_large_image"><meta property="og:locale" content="ja_JP"><meta property="og:site_name" content="PHOTOMI GALLERY"><link rel="apple-touch-icon" href="assets/brand/icon-180.png"><link rel="icon" href="assets/brand/icon-32.png"><link rel="canonical" href="BASEja/"><link rel="alternate" hreflang="ja" href="BASEja/"><link rel="alternate" hreflang="en" href="BASEen/"><link rel="alternate" hreflang="x-default" href="BASE"><script src="assets/entry.js"></script></head><body><main><h1>PHOTOMI GALLERY</h1><p>The world through my lens.</p><a href="ja/" lang="ja">日本語</a> · <a href="en/" lang="en">English</a></main></body></html>"""
    title, desc = HOME_SEO["ja"]
    doc = doc.replace("HOME_TITLE", html.escape(title)).replace("HOME_DESC", html.escape(desc))
    if base:
        graph = {"@context": "https://schema.org", "@graph": home_identity(base, desc, instagram)}
        doc = doc.replace("</head>", f'<script type="application/ld+json">{json_html(graph)}</script></head>')
    doc = doc.replace("BASEassets/brand/crystal-share.jpg", "BASE" + image)
    doc = doc.replace('<meta name="twitter:card" content="summary_large_image">',
                      '<meta property="og:image:alt" content="PHOTOMI GALLERYの代表作品">'
                      f'<meta name="twitter:image" content="BASE{image}">'
                      '<meta name="twitter:card" content="summary_large_image">')
    for field in ("title", "description"):
        tag = re.search(fr'<meta property="og:{field}" content="[^"]*">', doc)[0]
        doc = doc.replace(tag, tag + tag.replace(f'property="og:{field}"', f'name="twitter:{field}"'))
    if not base:
        doc = doc.replace(
            "<title>", '<meta name="robots" content="noindex, follow"><title>'
        )
    else:
        doc = doc.replace("<title>", '<meta property="og:url" content="BASE"><title>')
    return doc.replace("BASE", html.escape(base or "./", quote=True))


def not_found(base, cfg, style_version, analytics_version):
    url = html.escape(base or "./", quote=True)
    config=json.dumps({"route":"ja/404/","base":base,"endpoint":cfg["goatCounterEndpoint"]},ensure_ascii=True).replace("<","\\u003c")
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><title>404 · PHOTOMI GALLERY</title><link rel="stylesheet" href="{url}assets/style.css?v={style_version}"><link rel="stylesheet" href="{url}assets/mobile-background.css"><script type="application/json" id="page-config">{config}</script><script defer src="{url}assets/analytics.js?v={analytics_version}"></script></head><body data-page="404"><div class="aurora-backdrop" aria-hidden="true"></div><main class="wrap intro"><a href="{url}"><img class="error-brand" src="{url}assets/brand/photomi-header-lockup.webp" width="703" height="178" alt="PHOTOMI GALLERY"></a><p class="kicker">Page not found</p><h1>404</h1><p>ページが見つかりません。<br><span lang="en">This page could not be found.</span></p><div class="hero-actions"><a class="button" href="{url}ja/gallery/">ギャラリーへ</a><a class="button" href="{url}en/gallery/" lang="en">Open gallery</a></div></main></body></html>"""


def verify_editorial_output(stage, services, versions):
    """Check the initial Home cards and portfolio routes in the staged output."""
    for asset, version in versions.items():
        if hashfile(stage / "assets" / asset)[:12] != version:
            raise ValueError(f"Published asset differs from its version: {asset}")
    for lang in LANGS:
        home = stage / lang / "index.html"
        live, separator, templates = home.read_text().partition('<template class="feature-option">')
        if not separator:
            continue  # A new catalogue may not have enough published photos.
        cards = re.findall(r'<a class="drop-card"[^>]+href="([^"]+)"', live)
        candidates = re.findall(r'<a class="drop-card"[^>]+href="([^"]+)"', templates)
        if not 1 <= len(cards) <= min(3, len(set(candidates))):
            raise ValueError(f"Unexpected number of initial editorial cards: {home}")
        for href in candidates:
            if not (home.parent / href / "index.html").is_file():
                raise ValueError(f"Missing editorial destination: {href}")
        if f'gallery.js?v={versions["gallery.js"]}"' not in live:
            raise ValueError(f"Missing versioned gallery script: {home}")
    for lang in LANGS:
        contact = stage / lang / "contact/index.html"
        for service in ("", *services):
            page = stage / lang / "work-with-me" / service / "index.html"
            source = page.read_text()
            link = re.search(r'class="work-enquiry-details" href="([^"]+)"', source)
            href, _, query = link[1].partition("?") if link else ("", "", "")
            destination = page.parent / href / "index.html"
            if ('class="work-enquiry-methods"' not in source or not destination.is_file()
                    or destination.resolve() != contact.resolve() or query != (f"service={service}" if service else "")):
                raise ValueError(f"Missing enquiry component or destination: {page}")


def generate():
    cfg = validate_config(read(ROOT / "config/site.json"))
    tax = read(ROOT / "config/taxonomy.json")
    cols = read(ROOT / "config/collections.json")
    base = cfg["publicBaseUrl"]
    slugs = set()
    seen = set()
    for c in cols:
        if (
            not SLUG.fullmatch(c["slug"])
            or c["slug"] in slugs
            or not all(c["title"].get(k) and c["description"].get(k) for k in LANGS)
            or any(cat not in tax["categories"] for cat in c.get("categories", []))
        ):
            raise ValueError("写真集のURL・日英タイトル・分類を確認してください。")
        slugs.add(c["slug"])
    backup = ROOT / ".photomi-previous"
    if not DOCS.exists() and backup.exists():
        os.replace(backup, DOCS)
    editorial = read(ROOT / "config/editorial.json")
    publication_holds = set(editorial.get("publicationHolds", []))
    real = [
        public_record(scrub(r, tax))
        for r in read_library()
        if r["status"] == "published" and r["slug"] not in publication_holds
    ]
    real.sort(key=lambda x: x.get("publishedAt", ""), reverse=True)
    photos, media_root = real, PRIVATE
    for p in photos:
        if p["slug"] in seen:
            raise ValueError("作品URLが重複しています。")
        seen.add(p["slug"])
    by_id = {p["id"]:p for p in photos}
    if len(by_id) != len(photos):
        raise ValueError("公開作品のIDが重複しています。")
    for slug, theme in editorial["dropThemes"].items():
        if any(c["slug"] == slug for c in cols):
            continue
        ids = [p["id"] for p in photos if set(theme["tags"]).intersection(p["tags"])]
        if len(ids) >= editorial["dropMinimum"]:
            cols.append(dict(slug=slug, title=theme["title"], description=theme["title"], ids=ids))
    pet_ids = [p["id"] for p in photos
               if any(tag["en"].casefold() in {"pet", "pets"} for tag in p["extraTags"])]
    if pet_ids:
        title = {"ja": "愛おしい日常", "en": "Little Companions"}
        cols.append(dict(slug="pet-edit", title=title, description=title, ids=pet_ids))
    groups = make_groups(photos, cols, tax)
    stories = []
    story_slugs = set()
    for s in read(ROOT / "config/stories.json", []):
        if s.get("status") != "published":
            continue
        if not SLUG.fullmatch(s["slug"]) or s["slug"] in story_slugs:
            raise ValueError("フォトストーリーのURLを確認してください。")
        if s.get("cover") not in by_id or not s.get("sections") or any(v["photo"] not in by_id for v in s["sections"]):
            continue  # A withdrawn image also withdraws its illustrated article.
        stories.append(s)
        story_slugs.add(s["slug"])
    versions = {name: hashfile(ROOT / "site/assets" / name)[:12] for name in ("gallery.js", "site.js", "style.css", "analytics.js", "contact.css", "capsule.js")}
    ctx = {
        "asset_versions": versions,
        "drop_copy": read(ROOT / "config/drop-copy.json"),
        "editorial": editorial,
        "by_id": by_id,
        "groups": groups,
        "stories": stories,
        "cfg": cfg,
        "tax": tax,
        "collections": cols,
        "photos": photos,
    }
    color_path=PRIVATE/"palette-v1.json"
    colors=read(color_path,{})
    light_path = PRIVATE / "thumbnail-brightness-v1.json"
    light_cache = read(light_path, {})
    ctx["brightness"] = {}
    ctx["recommendations"] = recommendations(photos, media_root, editorial["similarityWeights"],
                                             colors, light_cache, ctx["brightness"])
    if light_cache != read(light_path, {}):
        save(light_path, light_cache)
    if colors!=read(color_path,{}): save(color_path,colors)
    stage = Path(tempfile.mkdtemp(prefix=".photomi-stage-", dir=ROOT))
    out = Output(stage)
    cache = {}
    prior = read(PRIVATE / "share-cache.json", {})
    routes = []
    try:
        for path in sorted((ROOT / "site/assets").rglob("*")):
            if path.is_file() and not any(
                s.startswith(".") for s in path.relative_to(ROOT / "site").parts
            ):
                out.put(path.relative_to(ROOT / "site").as_posix(), source=path)
        for p in photos:
            for v in p["variants"]:
                rel = v["path"]
                src = media_root / rel
                if not re_media(rel, p["id"], v["w"]) or not src.is_file():
                    raise ValueError("公開用画像が見つかりません：" + str(p["id"]))
                out.put(rel, source=src)
        for verification in DOCS.glob("google*.html"):
            if re.fullmatch(r"google[a-f0-9]+\.html", verification.name):
                out.put(verification.name, source=verification)
        # Keep previously shared URLs (including the legacy brand image) available.
        for old_image in sorted((DOCS / "share").glob("*.jpg")):
            out.put("share/" + old_image.name, source=old_image)
        for previous in (DOCS / "share").glob("*/*.jpg"):
            if previous.parent.name == VERSION:
                continue
            out.put(previous.relative_to(DOCS).as_posix(), source=previous)
        legacy_brand = DOCS / "assets/brand/share.jpg"
        if legacy_brand.is_file():
            out.put("assets/brand/share.jpg", source=legacy_brand)
        renderer = SocialCards(ROOT / "site/assets")
        fingerprint = "|".join([VERSION, hashfile(ROOT / "studio/social.py"), *(hashfile(p) for p in renderer.dependencies)])
        share = ctx["social"] = {}
        by_slug = {p["slug"]: p for p in photos}

        def publish(route, key, layout, works=(), sources=()):
            paths = [media_root / p["variants"][-1]["path"] for p in works]
            share[route] = out.image(key, layout, [*paths, *sources], renderer, fingerprint, cache, prior)

        def selected(slugs):
            return [by_slug[slug] for slug in dict.fromkeys(slugs) if slug in by_slug]

        def board_works(cover, members):
            # Lead with the board cover, then favour contrasting subjects and places.
            chosen = [cover] if cover else []
            def contrast(work):
                facets = set(work["categories"] + work["tags"])
                return min((len(facets.symmetric_difference(p["categories"] + p["tags"])) /
                            max(1, len(facets.union(p["categories"] + p["tags"]))) +
                            .25 * (p.get("country") != work.get("country")) for p in chosen), default=0)
            remaining = [p for p in members if p != cover]
            while remaining and len(chosen) < 3:
                pick = max(remaining, key=contrast)
                chosen.append(pick)
                remaining.remove(pick)
            return chosen

        publish("contact", "contact", "brand")
        publish("", "home", "home", selected(("peniche-hidden-blue", "zoorasia-dsc02797-penguin",
                                              "northern-img4727", "a-shadow-on-pink")))
        publish("gallery", "gallery", "mosaic", selected(("a-shadow-on-pink", "cebu-giant-of-the-blue",
                                                          "northern-img4727")))
        publish("collections", "collections", "mosaic", selected(("a-caribbean-day", "grand-canyon-layers-of-time",
                                                                  "hoian-lantern-boats")))
        publish("work-with-me", "work", "mosaic", selected(("terrace-in-the-sea-breeze", "pink-at-the-crossing",
                                                            "rabbit-curious-gaze")))
        publish("capsule", "capsule", "capsule", sources=(ROOT / "site/assets/capsule/machine.webp",))
        for work in photos:
            publish("photos/" + work["slug"], work["id"], "photograph", (work,))
        for route, group in groups.items():
            if group["photo"]:
                publish(route, "board-" + route.replace("/", "-"), "mosaic", board_works(group["photo"], group["items"]))
        if stories:
            publish("stories", "stories", "mosaic", [by_id[s["cover"]] for s in stories[:3]])
        for story in stories:
            route = "stories/" + story["slug"]
            publish(route, "story-" + story["slug"], "photograph", (by_id[story["cover"]],))
        for code in tax["services"]:
            works = [p for p in photos if code in p.get("serviceTags", [])]
            cover = next((p for p in works if p["slug"] == editorial["services"].get(code)), next(iter(works), None))
            publish("work-with-me/" + code, "service-" + code, "mosaic", board_works(cover, works))

        # A catalogue edit may change a board's content-addressed cover even within
        # the current template version. Keep old public share URLs reachable.
        for previous in (DOCS / "share" / VERSION).glob("*.jpg"):
            rel = previous.relative_to(DOCS).as_posix()
            if not (stage / rel).is_file():
                out.put(rel, source=previous)

        out.put("data/photos.json", json_text(photos))
        out.put("data/collections.json", json_text(cols))
        out.put("data/stories.json", json_text(stories))
        out.put(
            "data/taxonomy.json",
            json_text(
                {
                    **tax,
                    "countries": {
                        c: v
                        for c, v in tax["countries"].items()
                        if any(p.get("country") == c for p in photos)
                    },
                }
            ),
        )
        out.put(".nojekyll", "")
        out.put("index.html", home_alias(base, share[""], cfg["instagramUrl"]))
        out.put("404.html", not_found(base, cfg, versions["style.css"], versions["analytics.js"]))
        for name, header, rows in [
            (
                "works",
                [
                    "photo_id",
                    "slug",
                    "title_ja",
                    "title_en",
                    "country_code",
                    "capture_date",
                    "published_at",
                    "featured",
                    "sample",
                    "country_ja", "country_en", "city_ja", "city_en", "region_ja", "region_en",
                    "trip_collection", "capture_date_basis", "pageview_ja", "pageview_en",
                ],
                [
                    (
                        p["id"],
                        p["slug"],
                        p["title"]["ja"],
                        p["title"]["en"],
                        p.get("country", ""),
                        p.get("captureDate", ""),
                        p.get("publishedAt", ""),
                        int(p.get("featured", False)),
                        int(p.get("sample", False)),
                        tax["countries"].get(p.get("country"),{}).get("ja",""),
                        tax["countries"].get(p.get("country"),{}).get("en",""),
                        p.get("city",{}).get("ja",""), p.get("city",{}).get("en",""),
                        p.get("region",{}).get("ja",""), p.get("region",{}).get("en",""),
                        p.get("trip",""), p.get("captureDateBasis",""),
                        "/ja/photos/"+p["id"]+"/", "/en/photos/"+p["id"]+"/",
                    )
                    for p in photos
                ],
            ),
            (
                "work-categories",
                ["photo_id", "category_code", "category_ja", "category_en"],
                [
                    (p["id"], k, tax["categories"][k]["ja"], tax["categories"][k]["en"])
                    for p in photos
                    for k in p["categories"]
                ],
            ),
            ("work-services", ["photo_id", "service_code", "service_ja", "service_en"],
             [(p["id"], code, tax["services"][code]["ja"], tax["services"][code]["en"])
              for p in photos for code in p.get("serviceTags", [])]),
            ("work-tags", ["photo_id", "tag_code", "tag_ja", "tag_en"],
             [(p["id"], code, tax["tags"][code]["ja"], tax["tags"][code]["en"])
              for p in photos for code in p["tags"]]),
            ("work-moods", ["photo_id", "mood_code", "mood_ja", "mood_en"],
             [(p["id"], code, tax["moods"][code]["ja"], tax["moods"][code]["en"]) for p in photos for code in p["moods"]]),
            ("work-collections", ["photo_id", "kind", "route", "label_ja", "label_en"],
             [(p["id"], g["kind"], route, g["title"]["ja"], g["title"]["en"]) for route,g in groups.items()
              if g["kind"] in ("trip","city","country","editorial") for p in g["items"]]),
        ]:
            data = io.StringIO(newline="")
            writer = csv.writer(data, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
            out.put("data/" + name + ".csv", data.getvalue())
        for lang in LANGS:

            def page(route, method, *args):
                site = Page(lang, route, ctx)
                rel = lang + "/" + (route + "/" if route else "")
                out.put(rel + "index.html", getattr(site, method)(*args))
                routes.append(rel)

            for route, method in [
                ("", "home"),
                ("gallery", "gallery"),
                ("collections", "collection"),
                ("about", "about"),
                ("stories", "stories_index"),
                ("work-with-me", "work"),
                ("contact", "contact"),
                ("privacy", "privacy"),
                ("capsule", "capsule"),
            ]:
                page(route, method)
            for service in tax["services"]:
                page("work-with-me/" + service, "service", service)
            for route, group in groups.items():
                page(route, "group", group)
            for story in stories:
                page("stories/"+story["slug"], "story", story)
            for p in photos:
                page("photos/" + p["slug"], "detail", p)
        ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
        ET.register_namespace("xhtml", "http://www.w3.org/1999/xhtml")
        sm = ET.Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
        if base:
            for route in routes:
                item = ET.SubElement(sm, "url")
                ET.SubElement(item, "loc").text = base + route
                suffix = route.split("/", 1)[1]
                for lng in LANGS:
                    ET.SubElement(
                        item,
                        "{http://www.w3.org/1999/xhtml}link",
                        {
                            "rel": "alternate",
                            "hreflang": lng,
                            "href": base + lng + "/" + suffix,
                        },
                    )
        out.put("sitemap.xml", ET.tostring(sm, encoding="utf-8", xml_declaration=True))
        out.put(
            "robots.txt",
            (
                ("User-agent: *\nAllow: /\nSitemap: " + base + "sitemap.xml\n")
                if base
                else "User-agent: *\nDisallow: /\n"
            ),
        )
        if (DOCS / "CNAME").is_file():
            out.put("CNAME", source=DOCS / "CNAME")
        verify_editorial_output(stage, tax["services"], versions)
        removed = (
            sorted(
                p.relative_to(DOCS).as_posix()
                for p in DOCS.rglob("*")
                if p.is_file() and not (stage / p.relative_to(DOCS)).exists()
            )
            if DOCS.exists()
            else []
        )
        if out.changed or removed:
            if backup.exists():
                shutil.rmtree(backup)
            if DOCS.exists():
                os.replace(DOCS, backup)
            try:
                os.replace(stage, DOCS)
            except OSError:
                if backup.exists():
                    os.replace(backup, DOCS)
                raise
            if backup.exists():
                shutil.rmtree(backup)
        if read(CATALOG) != real:
            save(CATALOG, real)
        if prior != cache:
            save(PRIVATE / "share-cache.json", cache)
        return {
            "changed": out.changed,
            "removed": removed,
            "photos": len(photos),
            "samples": False,
            "pages": len(routes),
            "base": base,
        }
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def re_media(path, pid, width):
    return bool(
        re.fullmatch(
            r"media/"
            + re.escape(pid)
            + r"(?:-[a-f0-9]{12})?/"
            + str(int(width))
            + r"\.webp",
            path,
        )
    )


if __name__ == "__main__":
    with lock():
        result = generate()
    print(
        f'{result["photos"]} photos · {result["pages"]} pages · {len(result["changed"])} changed · {len(result["removed"])} removed · docs/'
    )
