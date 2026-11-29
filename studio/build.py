"""Build the bilingual static site. Replace a complete staged tree on success."""

import contextlib
import csv
import fcntl
import hashlib
import html
import io
import os
import re
from pathlib import Path
import shutil
import tempfile
from xml.etree import ElementTree as ET
from PIL import Image, ImageDraw, ImageFont, ImageOps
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
from pages import Page, members, cover, json_html

SAMPLES = ROOT.parent / "preview_samples"
FONTS = ROOT / "site/assets/fonts"
CARD_VERSION = "photomi-aurora-2"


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


def og(image_path, title, credit="", brand=False):
    brand_dir = ROOT / "site/assets/brand"
    with Image.open(brand_dir / "aurora.webp") as sky:
        im = ImageOps.fit(sky.convert("RGB"), (1200, 630), centering=(0.5, 0.16))
    d = ImageDraw.Draw(im)
    serif = lambda size: ImageFont.truetype(str(FONTS / "cormorant.ttf"), size)
    sans = lambda size: ImageFont.truetype(str(FONTS / "dm-sans.ttf"), size)
    with Image.open(brand_dir / "wordmark.webp") as logo:
        mark = logo.convert("RGBA").resize((382, 85), Image.Resampling.LANCZOS)
        im.paste(mark, (37, 75), mark)
    with Image.open(image_path) as pic:
        fit = ImageOps.contain(pic.convert("RGB"), (674, 544), method=Image.Resampling.LANCZOS)
    x, y = 846 - fit.width // 2, 315 - fit.height // 2
    d.rounded_rectangle((x-5, y-5, x+fit.width+4, y+fit.height+4), radius=6, fill="#f6faff")
    im.paste(fit, (x, y))
    d.line((39, 227, 435, 227), fill="#91aec4", width=2)
    text = "The world through my lens." if brand else title
    font = serif(49)
    lines = []
    line = ""
    for word in text.split():
        proposed = (line + " " + word).strip()
        if d.textlength(proposed, font=font) > 424 and line:
            lines.append(line)
            line = word
        else:
            line = proposed
    if line:
        lines.append(line)
    for i, line in enumerate(lines[:3]):
        while d.textlength(line, font=font) > 422 and len(line) > 1:
            line = line[:-2] + "…"
        d.text((39, 265 + i * 51), line, font=font, fill="#2d506c")
    if credit:
        d.text((36, 540), "SAMPLE / " + credit, font=sans(18), fill="#365771")
    else:
        d.text((36, 540), "PHOTOMI GALLERY", font=sans(17), fill="#365771")
    data = io.BytesIO()
    im.save(data, "JPEG", quality=88, optimize=True)
    return data.getvalue()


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

    def image(self, rel, source, title, credit, cache, prior, brand=False):
        stamp = "|".join([CARD_VERSION, hashfile(source), title, credit, str(brand)])
        cache[rel] = stamp
        if prior.get(rel) == stamp and (DOCS / rel).exists():
            self.put(rel, source=DOCS / rel)
        else:
            self.put(rel, og(source, title, credit, brand))


def home_alias(base):
    doc = """<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PHOTOMI GALLERY · The world through my lens.</title><meta name="description" content="旅と自然の写真ギャラリー。Travel and nature photography."><meta property="og:title" content="PHOTOMI GALLERY"><meta property="og:description" content="The world through my lens. レンズ越しに見つける、世界のきらめき。"><meta property="og:image" content="BASEassets/brand/share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:type" content="website"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="assets/brand/icon-32.png"><link rel="canonical" href="BASEja/"><link rel="alternate" hreflang="ja" href="BASEja/"><link rel="alternate" hreflang="en" href="BASEen/"><link rel="alternate" hreflang="x-default" href="BASE"><script src="assets/entry.js"></script></head><body><main><h1>PHOTOMI GALLERY</h1><p>The world through my lens.</p><a href="ja/" lang="ja">日本語</a> · <a href="en/" lang="en">English</a></main></body></html>"""
    if not base:
        doc = doc.replace(
            "<title>", '<meta name="robots" content="noindex, follow"><title>'
        )
    else:
        doc = doc.replace("<title>", '<meta property="og:url" content="BASE"><title>')
    return doc.replace("BASE", html.escape(base or "./", quote=True))


def not_found(base):
    url = html.escape(base or "./", quote=True)
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>404 · PHOTOMI GALLERY</title><style>body{{font:18px/1.8 Georgia,serif;background:#eaf8f6;color:#20545b;max-width:700px;margin:12vh auto;padding:24px}}h1{{font-weight:400;font-size:3em}}a{{display:inline-block;color:inherit;padding:10px}}</style></head><body><main><p>PHOTOMI GALLERY</p><h1>404</h1><p>ページが見つかりません。<br><span lang="en">This page could not be found.</span></p><a data-l="ja" href="{url}ja/gallery/">ギャラリーへ</a> <a data-l="en" href="{url}en/gallery/" lang="en">Open gallery</a></main></body></html>"""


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
    real = [
        public_record(scrub(r, tax))
        for r in read_library()
        if r["status"] == "published"
    ]
    real.sort(key=lambda x: x.get("publishedAt", ""), reverse=True)
    photos, media_root = real, PRIVATE
    # A fresh clone already contains the credited public examples, even when
    # the optional sample pack from the first delivery isn't beside the repo.
    if not real and not base and cfg["showPreviewSamples"]:
        if (SAMPLES / "examples.json").is_file():
            photos, media_root = read(SAMPLES / "examples.json"), SAMPLES
        else:
            photos = [p for p in read(DOCS / "data/photos.json", []) if p.get("sample")]
            media_root = DOCS
    sample = bool(photos) and media_root != PRIVATE
    for p in photos:
        if p["slug"] in seen:
            raise ValueError("作品URLが重複しています。")
        seen.add(p["slug"])
    ctx = {
        "cfg": cfg,
        "tax": tax,
        "collections": cols,
        "photos": photos,
        "sample": bool(sample),
    }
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
            out.image(
                "share/" + p["id"] + ".jpg",
                media_root / p["variants"][-1]["path"],
                p["title"]["en"],
                p.get("credit", {}).get("name", ""),
                cache,
                prior,
            )
        featured = next(
            (p for p in photos if p.get("featured")), photos[0] if photos else None
        )
        brand_src = (
            (media_root / featured["variants"][-1]["path"])
            if featured
            else ROOT / "site/assets/brand/photomi.webp"
        )
        credit = featured.get("credit", {}).get("name", "") if featured else ""
        out.image(
            "assets/brand/share.jpg",
            brand_src,
            "The world through my lens.",
            credit,
            cache,
            prior,
            True,
        )
        out.put("data/photos.json", json_text(photos))
        out.put("data/collections.json", json_text(cols))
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
        out.put("index.html", home_alias(base))
        out.put("404.html", not_found(base))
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
                ("work-with-me", "work"),
                ("contact", "contact"),
                ("privacy", "privacy"),
            ]:
                page(route, method)
            for c in cols:
                page("collections/" + c["slug"], "collection", c)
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
        if not sample and read(CATALOG) != real:
            save(CATALOG, real)
        if prior != cache:
            save(PRIVATE / "share-cache.json", cache)
        return {
            "changed": out.changed,
            "removed": removed,
            "photos": len(photos),
            "samples": bool(sample),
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
