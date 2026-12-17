"""Bilingual, crawlable HTML. All paths are relative to the Pages project root."""

from html import escape
from urllib.parse import quote, urlencode
import json
import hashlib
import re
import unicodedata
from collections import defaultdict

BRAND = "PHOTOMI GALLERY"
LANGS = ("ja", "en")
NAV = {
    "home": ("ホーム", "Home"),
    "gallery": ("ギャラリー", "Gallery"),
    "collections": ("写真集", "Collections"),
    "about": ("プロフィール", "About"),
    "stories": ("旅の物語", "Photo Stories"),
    "work-with-me": ("お仕事のご相談", "Work with me"),
    "contact": ("お問い合わせ", "Contact"),
    "privacy": ("プライバシー・写真利用条件", "Privacy & copyright"),
}
DESC = {
    "home": (
        "フォトみちゃんの旅と自然の写真ギャラリー。テーマ別の写真集や撮影・写真提供の相談窓口をご覧いただけます。",
        "Travel and nature photography by Photomi. Explore the collections, selected photographs and collaboration enquiries.",
    ),
    "gallery": (
        "国や街、季節、被写体から写真を探せます。",
        "Find photographs by country, city, season and subject.",
    ),
    "collections": (
        "風景、街、動物。テーマをたどって写真と出会う編集写真集。",
        "Explore photographic collections of landscapes, cities and wildlife.",
    ),
    "about": (
        "フォトみちゃんとSony α7C。撮影の視点と姉妹ブランドを紹介します。",
        "Meet Photomi, discover the Sony α7C and explore the sister brands.",
    ),
    "work-with-me": (
        "観光、ホテル、ブランドのための撮影や写真提供。代表作品と相談の流れをご紹介します。",
        "Selected photography and collaboration enquiries for travel, hospitality, brands and editorial licensing.",
    ),
    "contact": (
        "撮影・コラボレーション・写真利用についての専用窓口。",
        "Contact Photomi about shoots, collaborations and image licensing.",
    ),
    "privacy": (
        "写真の利用条件、アクセス解析、お問い合わせ情報の取り扱いについて。",
        "How photographs may be used and how analytics and enquiries are handled.",
    ),
}
ICONS = {
    "down": '<path d="m6 9 6 6 6-6"/>',
    "spark": '<path d="M12 2c.7 6 3.5 8.8 9.5 10-6 1.2-8.8 4-9.5 10-.8-6-3.5-8.8-9.5-10 6-1.2 8.7-4 9.5-10Z"/>',
    "bookmark": '<path d="M6 3h12v18l-6-4-6 4z"/>',
    "copy": '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 8V3H3v13h5"/>',
    "capsule": '<path d="M4.7 10.7l6-6a6 6 0 0 1 8.6 8.6l-6 6a6 6 0 0 1-8.6-8.6ZM8 7.5l8.5 8.5"/>',
    "aperture": '<circle cx="12" cy="12" r="9.5"/><path d="m14.3 8 5.75 9.94M9.7 8h11.48M7.38 12l5.74-9.94M9.7 16 3.95 6.06M14.3 16H2.82m13.8-4-5.74 9.94"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.4" cy="6.8" r=".8" fill="currentColor" stroke="none"/>',
    "arrow": '<path d="M3 12h17m-6-6 6 6-6 6"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.7 4.7"/>',
    "pin": '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.4"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "brief": '<rect x="2.6" y="7" width="18.8" height="13.5" rx="2"/><path d="M8 7V4.5h8V7M3 12c6 3 12 3 18 0m-10 1v2h2v-2"/>',
    "menu": '<path d="M3 7h18M3 12h18M3 17h18"/>',
    "chev-l": '<path d="m14.3 5.5-6.5 6.5 6.5 6.5"/>',
    "chev-r": '<path d="m9.7 5.5 6.5 6.5-6.5 6.5"/>',
    "zoom": '<path d="M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6"/>',
    "close": '<path d="m5 5 14 14M19 5 5 19"/>',
    "share": '<path d="M12 15V2m-4 4 4-4 4 4M6 10H4v11h16V10h-2"/>',
    "mail": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
    "camera": '<path d="M3 7h4l2-3h6l2 3h4v13H3Z"/><circle cx="12" cy="13" r="4"/>',
    "filter": '<path d="M3 7h6m5 0h7M3 17h11m5 0h2"/><circle cx="11" cy="7" r="2"/><circle cx="16" cy="17" r="2"/>',
    "book": '<path d="M3 4q5-1 9 2 4-3 9-2v15q-5-1-9 2-4-3-9-2zM12 6v15"/>',
}


def ico(name):
    return (
        '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round">'
        + ICONS[name]
        + "</svg>"
    )


def esc(s):
    return escape(str(s), quote=True)


def json_html(x):
    return (
        json.dumps(x, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def members(c, photos):
    ids = c.get("ids", [])
    cats = set(c.get("categories", []))
    countries = c.get("countries", [])
    cities = c.get("cities", [])
    tags = set(c.get("tags", []))
    found = []
    for p in photos:
        by_rule = (
            bool(cats or countries or cities or tags)
            and (not cats or cats.intersection(p["categories"]))
            and (not countries or p.get("country") in countries)
            and (not cities or p.get("city", {}).get("en") in cities)
            and (not tags or tags.intersection(p["tags"]))
        )
        if p["id"] in ids or by_rule:
            found.append(p)
    return sorted(
        found, key=lambda p: ids.index(p["id"]) if p["id"] in ids else len(ids)
    )


def cover(c, items):
    return next(
        (p for p in items if c.get("cover") in (p["slug"], p["id"])),
        items[0] if items else None,
    )


def city_key(name):
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    if not slug or not name.isascii():
        suffix = hashlib.sha256(name.encode()).hexdigest()[:8]
        return (slug + "-" if slug else "city-") + suffix
    return slug


def make_groups(photos, collections, tax):
    """Keep established editorial URLs and derive destination/facet routes from published IDs."""
    groups = {}
    locations = {}
    by_country = defaultdict(list)
    by_city = defaultdict(list)
    for p in photos:
        country = p.get("country")
        city = p.get("city", {}).get("en")
        if country:
            by_country[country].append(p)
            if city:
                by_city[country, city].append(p)

    def add(route, kind, title, items, description=None, **extra):
        group = dict(route=route, kind=kind, title=title, items=items,
                     description=description or {}, **extra)
        group["photo"] = cover(group, items)
        groups[route] = group
        return group

    for c in collections:
        local = c.get("kind") == "destination"
        if local and len(c.get("cities", [])) == len(c.get("countries", [])) == 1:
            locations[c["countries"][0], c["cities"][0]] = c
        elif c.get("kind") == "trip":
            rows = [p for p in photos if p.get("trip") == c["slug"] or p["id"] in c.get("ids", [])]
            add("collections/" + c["slug"], "trip", c["title"], rows, c.get("description"),
                cover=c.get("cover",""), slug=c["slug"], country=next(iter(c.get("countries",[])),""),
                subtitle=c.get("subtitle",{}), order=c.get("displayOrder",[]),
                localized_title=c.get("localizedTitle",False))
        elif not local:
            add("collections/" + c["slug"], "editorial", c["title"], members(c, photos),
                c["description"], cover=c.get("cover", ""), slug=c["slug"])
    for code, items in by_country.items():
        add("destinations/" + code.lower(), "country", tax["countries"][code], items, country=code)
    for (code, city), items in by_city.items():
        c = locations.pop((code, city), {})
        route = "collections/" + c["slug"] if c else "destinations/" + code.lower() + "/" + city_key(city)
        if route in groups:
            route += "-" + hashlib.sha256(city.encode()).hexdigest()[:8]
        add(route, "city", items[0]["city"], items, c.get("description"), country=code,
            cover=c.get("cover", ""), subtitle=c.get("subtitle", {}), order=c.get("displayOrder", []))
    # Keep existing links working if the last photograph is withdrawn.
    for (code, city), c in locations.items():
        add("collections/" + c["slug"], "city", c["title"], [], c["description"], country=code)
    for axis, kind, prefix, key in (("categories", "subject", "subjects", "categories"),
                                    ("moods", "mood", "moods", "moods")):
        for code, title in tax[axis].items():
            items = [p for p in photos if code in p.get(key, [])]
            if items:
                add(prefix + "/" + code, kind, title, items)
    return groups


HOME_SEO = {
    "ja": (
        "PHOTOMI GALLERY｜世界の風景・旅写真・フォトギャラリー",
        "レンズ越しに見つける、世界のきらめき。世界各地の美しい風景や建築、自然を写真で巡るフォトギャラリー。",
    ),
    "en": (
        "PHOTOMI GALLERY | Travel Photography, Landscapes & Visual Stories",
        "Discover the beauty of the world through photography. Explore curated galleries of destinations, landscapes, architecture, nature, and visual travel stories.",
    ),
}


def home_identity(base, description, instagram):
    organization = {"@id": base + "#organization"}
    return [
        {"@type": "Organization", **organization, "name": BRAND, "url": base,
         "logo": base + "assets/brand/photomi-header-lockup.webp",
         "description": description, "sameAs": [instagram]},
        {"@type": "WebSite", "@id": base + "#website", "name": BRAND, "url": base,
         "description": description, "inLanguage": ["ja", "en"], "publisher": organization},
    ]


class Page:
    def __init__(self, lang, route, ctx):
        self.lang = lang
        self.route = route
        self.base = "../" * (1 + len(route.strip("/").split("/")) if route else 1)
        self.cfg = ctx["cfg"]
        self.tax = ctx["tax"]
        self.photos = ctx["photos"]
        self.collections = ctx["collections"]
        self.groups = ctx["groups"]
        self.recommendations = ctx["recommendations"]
        self.brightness = ctx["brightness"]
        self.editorial = ctx["editorial"]
        self.asset_versions = ctx["asset_versions"]
        self.drop_copy = ctx["drop_copy"]
        self.social = ctx["social"]
        self.stories = ctx["stories"]
        self.by_id = ctx["by_id"]
        self.key = (route or "home").split("/")[0]
        self.other = "en" if lang == "ja" else "ja"

    def t(self, ja, en):
        return ja if self.lang == "ja" else en

    def l(self, p):
        return p.get(self.lang, "") if isinstance(p, dict) else ""

    def href(self, route="", lang=None):
        return (
            self.base
            + (lang or self.lang)
            + "/"
            + (route.strip("/") + "/" if route else "")
        )

    def nav(self, key):
        return self.t(*NAV[key])

    def loc(self, p):
        country = self.tax["countries"].get(p.get("country"), {}).get("en","")
        v = [p.get("place",{}).get("en",""), p.get("city",{}).get("en",""), p.get("region",{}).get("en",""), country]
        return " · ".join(dict.fromkeys(x for x in v if x))

    def image(self, p, sizes, hero=False, *, eager=False):
        v = p["variants"]
        src = next((i for i in v if i["w"] >= 800), v[-1])
        srcset = ", ".join(
            self.base + esc(i["path"]) + " " + str(i["w"]) + "w" for i in v
        )
        x, y = p.get("focalPoint", [50, 50])
        return (
            f'<img src="{self.base}{esc(src["path"])}" srcset="{srcset}" sizes="{esc(sizes)}" width="{p["width"]}" height="{p["height"]}" alt="{esc(self.l(p["alt"]))}" style="object-position:{int(x)}% {int(y)}%" '
            + ('loading="eager" fetchpriority="high"' if hero else 'loading="eager"' if eager else 'loading="lazy"')
            + ' decoding="async">'
        )

    def button(self, path, label, icon="", solid=False, analytics=""):
        event = f' data-event="{esc(analytics)}"' if analytics else ""
        external = ' target="_blank" rel="noopener noreferrer"' if path.startswith("https://") else ""
        return (f'<a class="button {"primary" if solid else "secondary"}" href="{esc(path)}"{event}{external}>'
                f'{ico(icon) if icon else ""}<span>{esc(label)}</span></a>')

    def mark(self):
        return (f'<img class="wordmark" src="{self.base}assets/brand/photomi-header-lockup.webp" '
                'width="703" height="178" alt="PHOTOMI GALLERY">')

    def external_link(self, key, label, event, icon=""):
        url = self.cfg.get(key)
        if not url:
            return ""
        return (f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer" '
                f'data-event="{esc(event)}">{ico(icon) if icon else ""}<span>{esc(label)}</span></a>')

    def instagram(self):
        return self.external_link("instagramUrl", "Instagram", "instagram_click", "instagram")

    def header(self):
        t = self.t
        links = []
        for route in ("", "gallery", "collections", "stories", "work-with-me"):
            current = self.key == (route or "home")
            current |= route == "gallery" and self.key == "photos"
            current |= route == "collections" and self.key in ("subjects", "moods", "destinations")
            active = ' aria-current="page"' if self.route == route else (' class="section-active"' if current else "")
            event = ' data-event="work_click"' if route == "work-with-me" else ""
            label = t("写真雑誌","Magazine") if route == "stories" else self.nav(route or "home")
            links.append(f'<a href="{self.href(route)}"{active}{event}>{label}</a>')
        instagram = self.cfg.get("instagramUrl")
        social = (f'<a class="icon-button social-icon" href="{esc(instagram)}" target="_blank" rel="noopener noreferrer" '
                  f'aria-label="Instagram" data-event="instagram_click">{ico("instagram")}</a>') if instagram else ""
        return f'''<a class="skip" href="#main">{t("本文へ移動","Skip to content")}</a>
<header class="head"><div class="head-inner"><a class="brand" href="{self.href()}" aria-label="PHOTOMI GALLERY {self.nav("home")}">{self.mark()}</a>
<nav class="desktop-nav" aria-label="{t("メインメニュー","Main navigation")}">{"".join(links)}</nav>
<div class="head-tools"><a class="icon-button saved-shortcut" href="{self.href("gallery")}?favorites=1" aria-label="{t("お気に入り","Saved Photos")}" title="{t("お気に入り","Saved Photos")}" data-event="cta/favorites">{ico("bookmark")}</a><a class="lang" id="language" href="{self.href(self.route,self.other)}" hreflang="{self.other}" aria-label="{t("英語に切り替え","Switch to Japanese")}">{t("EN","JP")}</a>{social}
<button class="icon-button hamburger" type="button" id="menu-trigger" aria-expanded="false" aria-controls="main-menu" aria-label="{t("メニュー","Menu")}">{ico("menu")}</button></div>
<nav id="main-menu" class="menu-drawer" aria-label="{t("メインメニュー","Main navigation")}">{"".join(links)}<div class="menu-extra"><a href="{self.href("capsule")}" data-event="cta/capsule">{ico("capsule")}{t("旅のカプセル","Photo Capsule")}</a></div></nav></div></header>'''

    def footer(self):
        t = self.t
        return f'''<footer><div class="wrap"><div class="footer-top"><a class="brand" href="{self.href()}">{self.mark()}</a>
<nav class="footer-links" aria-label="{t("フッターメニュー","Footer navigation")}"><a href="{self.href("about")}">{self.nav("about")}</a><a href="{self.href("contact")}">{self.nav("contact")}</a><a href="{self.href("privacy")}">{t("プライバシー","Privacy")}</a><a href="{self.href("privacy")}#copyright">{t("写真利用条件","Image usage")}</a><a href="{self.href("capsule")}" data-event="cta/capsule">{t("旅のカプセル","Photo Capsule")}</a>{self.instagram()}</nav><small>© PHOTOMI GALLERY</small></div></div></footer>'''

    def shell(
        self,
        body,
        title,
        desc,
        obj=None,
        work=None,
        collection=False,
    ):
        route = self.lang + "/" + (self.route + "/" if self.route else "")
        base = self.cfg["publicBaseUrl"]
        canon = base + route if base else "./"
        has_gallery = 'id="explorer"' in body
        robots = (
            "noindex, follow"
            if not base
            else "index, follow"
        )
        hreflangs = "".join(
            f'<link rel="alternate" hreflang="{l}" href="{esc(base+l+"/"+(self.route+"/" if self.route else "") if base else self.href(self.route,l))}">'
            for l in LANGS
        )
        default = (
            (base or self.base)
            if not self.route
            else (
                base + "ja/" + self.route + "/" if base else self.href(self.route, "ja")
            )
        )
        cfg = {
            "base": base,
            "endpoint": self.cfg["goatCounterEndpoint"],
            "campaignValues": self.cfg["campaignValues"],
            "sisters": {
                k: self.cfg[k + "Url"]
                for k in ("horami", "torami")
                if self.cfg.get(k + "Url")
            },
            "route": route,
            "workId": work["id"] if work else "",
            "genres": work["categories"] if work else [],
            **({"workServices": work.get("serviceTags", [])} if work else {}),
        }
        if self.key=="contact": cfg["photoIds"]=list(self.by_id)
        assets = self.base + "assets/"
        versions = self.asset_versions
        style_url = assets + "style.css?v=" + versions["style.css"]
        site_url = assets + "site.js?v=" + versions["site.js"]
        gallery_url = assets + "gallery.js?v=" + versions["gallery.js"]
        analytics_url = assets + "analytics.js?v=" + versions["analytics.js"]
        capsule_assets = ""
        if not self.route:
            capsule_assets = f'<link rel="stylesheet" href="{assets}capsule/capsule.css">'
        if self.key == "contact" and not (self.cfg.get("contactSubmitEndpoint") or self.cfg.get("contactFormUrl")):
            capsule_assets = f'<link rel="stylesheet" href="{assets}contact.css?v={versions['contact.css']}"><script defer src="{assets}contact.js"></script>'
            cfg["enquiryPhotos"] = {
                p["id"]: {"title": self.l(p["title"]), "place": self.loc(p),
                          "thumb": self.base + p["variants"][0]["path"], "alt": self.l(p["alt"]),
                          "url": self.href("photos/"+p["slug"])}
                for p in self.photos
            }
        if self.key == "capsule":
            capsule_assets = f'<link rel="stylesheet" href="{assets}capsule/capsule.css"><script defer src="{assets}capsule.js?v={versions['capsule.js']}"></script>'
        doc_title = (title + " · " + BRAND) if title != BRAND else BRAND
        if not self.route:
            doc_title, desc = HOME_SEO[self.lang]
        meta_extra = f'<meta property="og:url" content="{esc(canon)}">' if base else ""
        social = self.social
        image_url = (base or self.base) + social.get(self.route, social["contact"])
        image_alt = (self.l(work["alt"]) if work else "") or self.t(
            f"{title}の共有画像 · {BRAND}", f"{title} share image · {BRAND}")
        structured = obj or {
            "@type": (
                "CollectionPage"
                if self.key in ("gallery", "collections", "destinations", "moods", "subjects", "stories")
                else "WebPage"
            ),
            "name": title,
            "description": desc,
        }
        structured = {
            "@context": "https://schema.org",
            **structured,
            "inLanguage": self.lang,
        }
        if base:
            structured["url"] = canon
            if not self.route:
                structured["isPartOf"] = {"@id": base + "#website"}
                page_node = {k: v for k, v in structured.items() if k != "@context"}
                structured = {"@context": "https://schema.org", "@graph": [
                    *home_identity(base, desc, self.cfg["instagramUrl"]), page_node]}

        return f"""<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#d9e4fa"><meta name="referrer" content="no-referrer"><title>{esc(doc_title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{esc(canon)}">{hreflangs}<link rel="alternate" hreflang="x-default" href="{esc(default)}"><meta property="og:type" content="{'article' if structured.get('@type')=='Article' else 'website'}"><meta property="og:site_name" content="{BRAND}"><meta property="og:locale" content="{self.t('ja_JP','en_US')}">{meta_extra}<meta property="og:title" content="{esc(doc_title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="{esc(image_url)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(image_alt)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{esc(image_url)}"><meta name="twitter:title" content="{esc(doc_title)}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image:alt" content="{esc(image_alt)}"><link rel="icon" type="image/png" href="{assets}brand/icon-32.png"><link rel="apple-touch-icon" href="{assets}brand/icon-180.png"><link rel="preload" href="{assets}fonts/cormorant.ttf" as="font" type="font/ttf" crossorigin><link rel="stylesheet" href="{style_url}"><link rel="stylesheet" href="{assets}mobile-background.css"><link rel="stylesheet" href="{assets}worlds.css"><script type="application/ld+json">{json_html(structured)}</script><script type="application/json" id="page-config">{json_html(cfg)}</script><script src="{analytics_url}" defer></script><script src="{site_url}" defer></script>{capsule_assets}{f'<script src="{gallery_url}" defer></script>' if has_gallery else ''}</head><body data-base="{self.base}" data-page="{self.key}"><div class="aurora-backdrop" aria-hidden="true"></div>{self.header()}<main id="main">{body}</main>{self.footer()}</body></html>"""

    def intro(self, eyebrow, title, copy=""):
        label = f'<p class="kicker">{esc(eyebrow)}</p>' if eyebrow else ""
        sub = f'<p>{esc(copy)}</p>' if copy else ""
        return f'<div class="intro wrap">{label}<h1>{esc(title)}</h1>{sub}</div>'

    def number(self, items):
        n = len(items)
        return f"{n}作品" if self.lang == "ja" else f"{n} photograph" + ("" if n == 1 else "s")

    def crumb(self, route, label, last=""):
        return (f'<nav class="crumb" aria-label="{self.t("パンくず","Breadcrumb")}"><a href="{self.href(route)}">'
                f'{ico("chev-l")}{esc(label)}</a>{(" <span>/</span> "+esc(last)) if last else ""}</nav>')

    def tile(self, p, priority=False, event="", service=""):
        suffix = "?service=" + service if service else ""
        title = self.l(p["title"])
        attr = f' data-event="{esc(event)}"' if event else ""
        return (f'<article class="photo-tile" data-id="{esc(p["id"])}"><a href="{self.href("photos/"+p["slug"])}{suffix}"{attr} '
                f'aria-label="{esc(title)}">{self.image(p,"(max-width:700px) 47vw, (max-width:1200px) 31vw, 355px",priority)}'
                f'<span class="tile-caption">{esc(title)}</span></a>{self.favorite_button(p,True)}</article>')

    def destination(self, p):
        for g in self.groups.values():
            if g["kind"] == "city" and g["country"] == p.get("country") and g["title"].get("en") == p.get("city", {}).get("en"):
                return g
        return self.groups.get("destinations/" + p.get("country", "").lower())

    def latest(self):
        newest = next(iter(self.photos), None)
        if not newest:
            return None
        for board in self.collections:
            if board.get("featureNewArrivals"):
                group = self.groups.get("collections/" + board["slug"])
                if group and newest in group["items"]:
                    return group
        return self.groups.get("collections/" + newest.get("trip", "")) or self.destination(newest)

    def drop_cards(self, latest):
        themes = {"trip": "DESTINATION EDIT", "editorial": "EDITOR’S PICK", "city": "CITY EDIT",
                  "subject": "SUBJECT EDIT", "mood": "MOOD EDIT", "country": "DESTINATION EDIT"}
        curated = {"collections/" + row[0]: row[1:] for row in self.editorial["features"]}
        cards = []
        for route, group in self.groups.items():
            is_latest = group is latest
            if len(group["items"]) < (1 if is_latest or route=="collections/pet-edit" else self.editorial["dropMinimum"]):
                continue
            slug = route.rsplit("/", 1)[-1]
            settings = curated.get(route)
            photo = group["photo"] if group.get("cover") else min(group["items"], key=lambda p: (not p.get("featured"),p.get("homeOrder") or 99999))
            title = self.l(group["title"]) if group.get("localized_title") or group["kind"] in {"editorial", "mood", "subject"} else group["title"]["en"]
            subtitle = self.l(self.drop_copy["captionsByKind"][group["kind"]])
            label = themes[group["kind"]]
            if settings:
                cover_slug, title, english, japanese, label = settings
                photo = next((p for p in group["items"] if p["slug"] == cover_slug), photo)
                subtitle = self.t(japanese, english)
            overrides = {"subjects/wildlife":"ANIMAL EDIT", "subjects/nature":"NATURE EDIT",
                         "subjects/architecture":"ARCHITECTURE EDIT", "collections/pet-edit":"PET EDIT"}
            theme = self.editorial["dropThemes"].get(slug, {})
            label = theme.get("label", overrides.get(route,label))
            if theme: title = self.l(theme["title"])
            label = "LATEST DROPS" if is_latest else label
            # Keep the theme key used for selection and analytics independent of the visible label.
            theme_key = city_key(label)
            copy = self.drop_copy["routes"].get(route, {})
            place_caption = self.drop_copy["places"].get(title) if group["kind"] in {"country", "city", "trip"} else None
            title = self.l(copy.get("title")) or title
            subtitle = self.l(copy.get("caption")) or self.l(place_caption) or subtitle
            label = label if is_latest else copy.get("label", label)
            feature = route.replace("/", "-")
            months = ",".join(map(str, self.editorial.get("featureMonths", {}).get(slug, []))) if settings else ""
            img = self.image(photo, "(max-width:700px) 46vw, 32vw")
            card = (f'<a class="drop-card" data-feature="{esc(feature)}" data-theme="{esc(theme_key)}" data-members="{hashlib.sha256(",".join(sorted(p["id"] for p in group["items"])).encode()).hexdigest()[:16]}" '
                    f'data-months="{months}" data-cover="{esc(photo["id"])}" href="{self.href(route)}">{img}'
                    f'<div class="drop-copy"><p class="kicker" lang="en">{esc(label)}</p>'
                    f'<h2>{esc(title)}</h2><p>{esc(subtitle)}</p></div><span class="drop-arrow">{ico("arrow")}</span></a>')
            if is_latest:
                cards.insert(0, card)
            else:
                cards.append(card)
        return cards

    def feature_templates(self, cards):
        return "".join(f'<template class="feature-option">{card}</template>' for card in cards)

    def explorer(self, items, home=False):
        t = self.t
        latest = self.latest() if home else None
        ordered = sorted(items, key=lambda p: (p.get("homeOrder") or float("inf"), not p.get("featured")))
        if home or self.route=="gallery":
            ranks={slug:i for i,slug in enumerate(self.editorial["order"])}
            tiers = self.editorial.get("workTiers", {})
            def placement(photo):
                slug = photo["slug"]
                tier = next((i for i,key in enumerate(("signature","editorial","captured")) if slug in tiers.get(key, [])), 1)
                return tier, ranks.get(slug,len(ranks))
            ordered.sort(key=placement)
        drops = self.drop_cards(latest) if latest else []
        if home:
            # Home uses a compact index. Full search metadata stays on Gallery.
            keys = ("id", "slug", "width", "height", "trip", "country", "publishedAt")
            data = {"photos": [
                {**{k: p.get(k) for k in keys},
                 "tier": placement(p)[0],
                 "city": p.get("city", {}).get("en", ""),
                 "subjects": p["categories"],
                 "brightness": self.brightness[p["id"]],
                 "similar": self.recommendations[p["id"]][:4]}
                for p in ordered
            ]}
            columns = [[], [], []]
            heights = [0, 0, 0]
            promo = (f'<a class="capsule-edit" data-event="cta/capsule" href="{self.href("capsule")}">'
                     f'<div class="mini-machine" aria-hidden="true">{self.capsule_machine()}</div>'
                     f'<div class="capsule-edit-copy"><small lang="en">PHOTO CAPSULE</small><strong>{t("旅のカプセル","Photo Capsule")}</strong>'
                     f'<span>{t("まだ知らない一枚に出会う。","Discover an unexpected moment.")}</span></div>{ico("arrow")}</a>')
            # Put real links in the first render, even when the explorer script is unavailable.
            fallback = {}
            used = [set() for _ in range(3)]
            for card in drops:
                keys = [re.search(f'data-{name}="([^"]+)"', card)[1] for name in ("theme", "members", "cover")]
                if any(key in previous for key, previous in zip(keys, used)):
                    continue
                slot = (1, 11, 22)[len(fallback)]
                fallback[slot] = card
                for key, previous in zip(keys, used):
                    previous.add(key)
                if len(fallback) == 3:
                    break
            overflow = []
            for i, p in enumerate(ordered):
                if i in fallback:
                    col = heights.index(min(heights))
                    columns[col].append(fallback[i])
                    heights[col] += 1
                if i == min(5, len(ordered)-1):
                    col = heights.index(min(heights))
                    columns[col].append(promo)
                    heights[col] += 1.15
                tile = self.tile(p, event="home_photo/" + p["id"])
                if i >= 30:
                    overflow.append(tile)
                    continue
                col = heights.index(min(heights))
                columns[col].append(tile)
                heights[col] += p["height"] / p["width"] + .045
            cards = "".join('<div class="masonry-col">'+"".join(col)+'</div>' for col in columns)
            placeholder = t("写真を探す…","Discover photos…")
            return (f'<section id="explorer" class="gallery-module wrap" data-home="1" aria-label="{self.nav("gallery")}">'
                    f'<form id="filters" class="discovery" role="search" method="get" action="{self.href("gallery")}">'
                    f'<div class="search-row"><div class="search-field"><button aria-label="{t("検索","Search")}">{ico("search")}</button>'
                    f'<input type="search" name="q" enterkeyhint="search" placeholder="{placeholder}" aria-label="{placeholder}"></div></div>'
                    '</form>'
                    f'<div class="masonry" id="gallery-results">{cards}</div>'
                    '<script>{const grid=document.getElementById("gallery-results");grid.style.visibility="hidden";'
                    'document.addEventListener("DOMContentLoaded",()=>grid.style.removeProperty("visibility"),'
                    '{once:true});}</script>'
                    f'{self.feature_templates(drops)}'
                    f'<template id="more-photos">{"".join(overflow)}</template><div class="load-wrap"><button class="button" id="load-more" hidden>{t("もっと見る","Load more")}</button></div>'
                    f'<script type="application/json" id="explorer-data">{json_html(data)}</script></section>')
        countries = {p["country"]: self.tax["countries"][p["country"]] for p in items if p.get("country")}
        trip_areas = {c["slug"]: c["filterArea"] for c in self.collections if c.get("filterArea")}
        def area(photo):
            return next((label for label in (photo.get("city"), photo.get("region"), trip_areas.get(photo.get("trip")))
                         if label and label.get("en")), {})
        areas = {p["id"]: area(p) for p in items}
        cities = {label["en"]: label for label in areas.values() if label}
        def select(name, label, choices):
            options = "".join(f'<option value="{esc(k)}">{esc(v)}</option>' for k, v in choices)
            return f'<label class="select-field">{esc(label)}<select name="{name}"><option value="">{t("すべて","All")}</option>{options}</select></label>'

        def checks(name, axis, data_key):
            values = {v for p in items for v in p.get(data_key, [])}
            return "".join(f'<label class="choice"><input type="checkbox" name="{name}" value="{esc(code)}"><span>{esc(self.l(labels))}</span></label>'
                           for code, labels in self.tax[axis].items() if code in values)

        def panel(name, label, controls):
            return f'<fieldset hidden id="panel-{name}" class="filter-panel" data-filter-panel="{name}"><legend>{esc(label)}</legend><div class="filter-options">{controls}</div></fieldset>'

        def chip(key, label, translation, action=False):
            controls = ('data-action' if action else 'data-panel') + f'="{key}"'
            aria = ('aria-pressed="true"' if key == "all" else 'aria-pressed="false"') if action else f'aria-expanded="false" aria-controls="panel-{key}"'
            return f'<button class="chip" type="button" {controls} {aria} aria-label="{esc(translation)}"><span>{esc(translation)}</span>{"" if action else ico("down")}</button>'

        chips = (chip("all", "All", t("すべて","All"), True)
                 + chip("destinations", "Destinations", t("旅先","Destinations"))
                 + chip("subjects", "Subjects", t("被写体","Subjects"))
                 + chip("moods", "Moods", t("雰囲気","Moods"))
                 + chip("latest", "Latest", t("新着","Latest"), True))
        nations = sorted(((code, v["en"]) for code,v in countries.items()), key=lambda pair: pair[1])
        places = sorted(((code, v["en"]) for code,v in cities.items()), key=lambda pair: pair[1])
        trips = {g["slug"]:g["title"] for g in self.groups.values() if g["kind"] == "trip" and any(p.get("trip")==g["slug"] for p in items)}
        locations = (select("area", t("地域","Region"), [("overseas",t("海外","Outside Japan")),("japan",t("日本国内","Japan"))])
                     + select("country", t("国","Country"), nations)
                     + select("trip", t("旅先・周辺エリア","Destination & surroundings"), [(k,v["en"]) for k,v in trips.items()])
                     + select("city", t("都市・エリア","City / Area"), places))
        all_tags = {tag: self.l(self.tax["tags"][tag]) for p in items for tag in p.get("tags", [])}
        all_tags.update({"custom:"+tag["en"]:self.l(tag) for p in items for tag in p.get("extraTags", [])})
        years = sorted({p["captureDate"][:4] for p in items if p.get("captureDate")}, reverse=True)
        advanced = (select("year", t("撮影年","Capture year"), [(y,y) for y in years])
                    + select("tag", t("タグ","Tag"), sorted(all_tags.items(), key=lambda v: v[1])))
        motifs = [tag for tag in ("aurora", "snow", "rainbow") if tag in all_tags]
        if motifs:
            opts = "".join(f'<label class="choice"><input type="checkbox" name="motif" value="{key}"><span>{esc(all_tags[key])}</span></label>' for key in motifs)
            advanced += '<fieldset class="motif-choices"><legend>'+t("すべてを含むタグ","Include all these tags")+'</legend>'+opts+'</fieldset>'
        rule = t("同じ項目の選択はいずれかに一致。異なる項目はすべてに一致します。","Match any selection within a group and all selections across groups.")
        panels = (panel("destinations", t("撮影地域・国・都市","Region, country & city"), locations)
                  + panel("subjects", t("被写体","Subjects"), checks("cat", "categories", "categories")+f'<small>{rule}</small>')
                  + panel("moods", t("雰囲気","Moods"), checks("mood", "moods", "moods")+f'<small>{rule}</small>')
                  + panel("advanced", t("詳細フィルター","More filters"), advanced))
        sorts = "".join(f'<option value="{key}">{t(ja,en)}</option>' for key,ja,en in (
            ("curated","おすすめ順","Curated order"),("new","追加日順","Recently added"),("date","撮影日順","Capture date"),("title","タイトル順","Title"),("featured","代表作品優先","Featured first")))
        quick = ""
        if self.route == "gallery":
            # The quick pick values mirror the existing tag, country and mood controls.
            # Exact counts and selected states are supplied by the existing explorer.
            palette = {"blue":"#659bc5", "turquoise":"#54b8bc", "green":"#749c77", "pink":"#d58eb0", "orange":"#df995d"}
            def quick_chip(axis, key, label):
                swatch = (f'<span class="quick-swatch" style="--swatch:{palette[key]}" aria-hidden="true"></span>'
                          if axis == "tag" else "")
                return (f'<button type="button" class="quick-chip" data-quick="{axis}" data-value="{esc(key)}" aria-pressed="false">'
                        f'{swatch}<span>{esc(label)}</span><small data-quick-count></small></button>')
            def quick_row(label, children):
                return f'<div class="quick-row"><span class="quick-label">{label}</span><div class="quick-options">{children}</div></div>' if children else ""
            country_keys = sorted(countries, key=lambda k: -sum(p.get("country") == k for p in items))[:4]
            mood_keys = sorted(self.tax["moods"], key=lambda k: -sum(k in p["moods"] for p in items))
            mood_keys = [k for k in mood_keys if any(k in p["moods"] for p in items)][:4]
            quick = (f'<details class="smart-discovery" hidden><summary><span>{ico("spark")}{t("色・旅先・雰囲気","Colour, place & mood")}</span>{ico("down")}</summary>'
                     + '<div class="quick-content">'
                     + quick_row(t("色","Colour"), "".join(quick_chip("tag",k,self.l(self.tax["tags"][k])) for k in palette if k in self.tax["tags"]))
                     + quick_row(t("旅先","Place"), "".join(quick_chip("country",k,countries[k]["en"]) for k in country_keys))
                     + quick_row(t("雰囲気","Mood"), "".join(quick_chip("mood",k,self.l(self.tax["moods"][k])) for k in mood_keys))
                     + f'<div class="quick-foot"><small>{t("件数は全掲載作品を対象に集計","Counts across all photographs")}</small>'
                     + f'<button type="button" class="quick-featured" data-featured-sort>{t("代表作品を先に見る","Browse featured first")} {ico("arrow")}</button></div></div></details>')
        search_label = t("作品・都市・雰囲気を検索…","Search photos, destinations, moods…")
        cols = [[], [], []]
        heights = [0,0,0]
        for i,p in enumerate(ordered):
            col = heights.index(min(heights))
            cols[col].append(self.tile(p, i < 3))
            heights[col] += p["height"] / p["width"] + .04
        cards = "".join('<div class="masonry-col">'+"".join(col)+'</div>' for col in cols)
        collection_names = defaultdict(list)
        for g in self.groups.values():
            if g["kind"] in ("editorial", "trip"):
                for photo in g["items"]:
                    collection_names[photo["id"]].extend(g["title"].values())
        data = {"trips":trips, "areas":areas, "aliases":self.tax.get("aliases",{}), "terms": {p["id"]:collection_names[p["id"]] for p in items}, "ids":[p["id"] for p in items],"homeOrder":[p["id"] for p in ordered],
                "drop": False, "countries":countries,"categories":self.tax["categories"],"moods":self.tax["moods"],
                "tags":self.tax["tags"],"photos":[{k:v for k,v in p.items() if k not in ("variants","exif","focalPoint")} for p in items]}
        save_view = f'<button type="button" class="chip favorites-toggle" data-favorites aria-pressed="false">{ico("bookmark")}{t("お気に入り","Favorites")}</button>'
        if home:
            save_view = ""
        return f'''<section id="explorer" class="gallery-module wrap" data-home="{int(home)}" aria-label="{self.nav("gallery")}"><form id="filters" class="discovery" role="search" method="get">
<div class="search-row"><div class="search-field"><button type="submit" aria-label="{t("検索","Search")}">{ico("search")}</button><input type="search" name="q" autocomplete="off" enterkeyhint="search" placeholder="{t(search_label,"Search photos…")}" aria-label="{search_label}"></div>
<button class="icon-button" type="button" data-panel="advanced" aria-expanded="false" aria-controls="panel-advanced" aria-label="{t("詳細フィルター","More filters")}">{ico("filter")}</button></div>
<div class="chip-strip">{chips}</div>{panels}{quick}</form><div id="active-filters" class="active-row"></div>
<div class="gallery-toolbar" {"hidden" if home else ""}><div class="result-meta">{save_view}<strong id="result-count" aria-live="polite">{self.number(items)}</strong><button type="button" id="reset-filters" class="plain" hidden>{t("絞り込みを解除","Clear filters")}</button></div><label><span class="sort-caption">{t("並び替え","Sort by")}</span> <select id="sort" name="sort">{sorts}</select></label></div>
<div class="saved-heading" hidden><h2>{t("お気に入りの写真","Saved Photos")}</h2><p class="favorite-note">{t("このブラウザだけに保存されています。","Saved only in this browser.")}</p></div><noscript><p>{t("絞り込みにはJavaScriptを有効にしてください。","Enable JavaScript to filter the gallery.")}</p></noscript><div class="mobile-drop"></div><div class="masonry" id="gallery-results">{cards}</div>
<div id="no-results" class="glass empty" {"" if not items else "hidden"}><h2 data-empty-title>{t("該当する作品がありません","No photographs found")}</h2><p data-empty-help>{t("条件を減らすか、別のキーワードでお試しください。","Try a different keyword or remove a filter.")}</p><button class="button" type="button" data-clear>{t("絞り込みを解除","Clear filters")}</button><a class="button secondary" data-empty-gallery hidden href="{self.href("gallery")}">{t("ギャラリーで写真を探す","Explore the gallery")}</a></div>
<div class="load-wrap">{self.button(self.href("gallery"),t("ギャラリーで続きを見る","Continue in the gallery"),"grid",False,"cta/gallery").replace("<a ", "<a data-gallery-link ") if home else ""}<button class="button" type="button" id="load-more" hidden>{t("もっと写真に出会う","Discover More")}</button></div><script type="application/json" id="explorer-data">{json_html(data)}</script></section>'''

    def home(self):
        t = self.t
        body = f'''<section class="home-hero wrap"><p class="kicker">Aurora Crystal Gallery</p><h1 lang="en">The World <span class="hero-line">Through <em>My Lens.</em></span></h1><p class="hero-sub">{t("レンズ越しに見つける、世界のきらめき。","Connecting with the world through photography.")}</p></section>'''
        body += self.explorer(self.photos, True)
        if self.stories:
            # Stories are appended in editorial addition order; dates are not recorded.
            body+='<section class="wrap section journal"><div class="journal-head"><h2 lang="en">Photo <i>Magazine</i></h2>'+self.button(self.href("stories"),t("写真雑誌を読む","All stories"))+'</div>'+self.journal_cards(list(reversed(self.stories))[:3])+'</section>'
        return self.shell(body+self.worlds(),BRAND,t(*DESC["home"]))

    def gallery(self):
        return self.shell(self.intro("",self.nav("gallery"), self.t("気になる色や旅先から、次の一枚へ。","Find your next photograph by place, subject or mood."))
                          + self.explorer(self.photos), self.nav("gallery"), self.t(*DESC["gallery"]))

    def card_link(self, route, title, subtitle, photo, *, eager=False, hero=False, note=""):
        thumb = self.image(photo, "(max-width:700px) 44vw, 350px", hero, eager=eager) if photo else ""
        usage = f'<small class="board-note">{esc(note)}</small>' if note else ""
        return (f'<a class="collection-card" href="{self.href(route)}">{thumb}<div class="card-copy">'
                f'<h3>{esc(title)}</h3><p>{esc(subtitle)}</p>{usage}</div></a>')

    def section(self, title, content, anchor=""):
        ident = f' id="{esc(anchor)}"' if anchor else ""
        return f'<section class="wrap section"{ident}><h2 class="section-title">{esc(title)}</h2>{content}</section>'

    def featured_panel(self, photo, content, extra=""):
        img = self.image(photo, "(max-width:700px) 93vw, 525px", True) if photo else ""
        return (f'<div class="split-feature glass {extra}">' + (f'<div class="feature-image">{img}</div>' if img else "")
                + f'<div class="feature-copy">{content}</div></div>')

    def group_title(self, group):
        if group["kind"] in ("country", "city", "trip") and not group.get("localized_title"):
            return group["title"]["en"]
        return self.l(group["title"])

    def destination_children(self, group, kind):
        ids = {p["id"] for p in group["items"]}
        return [g for g in self.groups.values() if g["kind"] == kind
                and any(p["id"] in ids for p in g["items"])]

    def index_cards(self, groups, *, first_view=False):
        cards = []
        for g in groups:
            if not g["items"]:
                continue
            note = self.t("旅・日常", "Journeys & moments") if g["kind"] == "trip" else ""
            if g["kind"] == "country":
                trips = self.destination_children(g, "trip")
                cities = self.destination_children(g, "city")
                # Prefer destination names, including cities that have no trip board.
                names = list(dict.fromkeys(self.group_title(v) for v in trips + cities
                                           if self.group_title(v) != self.group_title(g)))
                note = " · ".join(names[:2])
                if len(names) > 2:
                    note += self.t(f" ほか{len(names)-2}件", f" +{len(names)-2} more")
            i = len(cards)
            cards.append(self.card_link(g["route"], self.group_title(g), self.number(g["items"]), g["photo"],
                                        eager=first_view and i < 3, hero=first_view and i == 0, note=note))
        return '<div class="board-grid">' + "".join(cards) + "</div>"

    def collection(self):
        t = self.t
        sections = [("destinations",t("旅先","Destinations"),t("国・旅先・撮影都市","Countries, destinations and cities"),["country","trip","city"]),
                    ("subjects",t("被写体","Subjects"),t("被写体別","By subject"),["subject"]),
                    ("moods",t("雰囲気","Moods"),t("雰囲気別","By mood"),["mood"]),
                    ("editorial",t("編集写真集","Editorial collections"),t("テーマ別","By theme"),["editorial"])]
        body=self.intro("",self.nav("collections"),t("旅先、被写体、雰囲気から、ひとつの写真集へ。","Choose a board by destination, subject or mood."))
        links, blocks = [], []
        for key,label,sub,kinds in sections:
            gs = [g for g in self.groups.values() if g["kind"] in kinds and g["items"]]
            if not gs:
                continue
            links.append(f'<a class="chip" href="#{key}" aria-label="{esc(sub)}">{label}</a>')
            if key == "destinations":
                countries = [g for g in gs if g["kind"] == "country"]
                # Some existing trip boards deliberately have no public country
                # (e.g. airborne or private pet photographs). Keep them reachable.
                standalone = [g for g in gs if g["kind"] == "trip"
                              and not any(p.get("country") for p in g["items"])]
                contents = self.index_cards(countries + standalone, first_view=True)
            else:
                contents = self.index_cards(gs)
            blocks.append(self.section(label, contents, key))
        discover = []
        # Use existing nonempty editorial/subject boards, plus the existing featured sort.
        for target in ("collections/shades-of-blue", "moods/serene", "subjects/animals"):
            group = self.groups.get(target)
            if group and group["items"]:
                discover.append(f'<a href="{self.href(target)}">{esc(self.group_title(group))} {ico("arrow")}</a>')
        discover.append(f'<a href="{self.href("gallery")}?sort=featured">{t("代表作品を先に見る","Browse featured first")} {ico("arrow")}</a>')
        body += '<nav class="taxonomy-links wrap" aria-label="'+self.nav("collections")+'">'+"".join(links)+"</nav>"
        body += f'<nav class="wrap discover-links" aria-label="{t("写真の発見","Discover photographs")}">{"".join(discover)}</nav>'+"".join(blocks)
        return self.shell(body, self.nav("collections"), self.t(*DESC["collections"]))

    def group(self, g):
        t = self.t
        title = self.group_title(g)
        types = {"trip":t("旅先","Destination"),"city":t("撮影都市","City"),"country":t("国","Country"),"editorial":t("編集写真集","Editorial Collection"),"subject":t("被写体","Subject"),"mood":t("雰囲気","Mood")}
        subtitle = self.l(g.get("subtitle"))
        description = self.l(g["description"]) or t(f"「{title}」に分類された写真を集めました。",f"Explore the photographs in {title}.")
        country = self.tax["countries"].get(g.get("country"),{}).get("en","")
        crumb = self.crumb("collections",self.nav("collections"),country or title)
        intro = (f'<p class="kicker">{types[g["kind"]]}{(" · "+esc(country)) if g.get("country") else ""}</p>'
                 f'<h1>{esc(title)}</h1>' + (f'<p class="feature-sub">{esc(subtitle)}</p>' if subtitle else "")
                 + f'<p>{esc(description)}</p><p class="meta">{self.number(g["items"])}</p>')
        for s in self.stories:
            associated = self.destination(self.by_id[s["cover"]])
            if ((g["kind"]=="trip" and s.get("collection")==g.get("slug")) or
                (g["kind"]=="city" and associated and associated["route"] == g["route"])):
                intro += self.button(self.href("stories/"+s["slug"]),t("写真雑誌で読む","Read in the magazine"),"book")
        if g["kind"] in ("country", "trip"):
            targets = ("trip", "city") if g["kind"] == "country" else ("city",)
            for target in targets:
                children = self.destination_children(g, target)
                if children:
                    label = t("旅先", "Destinations") if target == "trip" else t("撮影都市・エリア", "Cities / areas")
                    intro += f'<div class="collection-children"><p class="meta">{label}</p><div class="tag-list">' + "".join(
                        self.button(self.href(v["route"]), self.group_title(v), "pin") for v in children) + "</div></div>"
        body = '<div class="wrap collection-intro">'+crumb+self.featured_panel(g["photo"],intro)+'</div>'+self.explorer(g["items"])
        return self.shell(body,title,description,collection=True)

    def share(self, event):
        return (f'<button type="button" class="button" id="share" data-event="{esc(event)}">'
                f'{ico("share")}{self.t("共有","Share")}</button>')

    def detail(self, p):
        t = self.t
        title, alt_title, desc = self.l(p["title"]),p["title"][self.other],self.l(p["description"])
        city, loc = self.destination(p),self.loc(p)
        i = self.photos.index(p)
        def arrows(zoom=False):
            if len(self.photos)<2:
                return ""
            links = []
            for step, direction, icon, name in [(-1,"prev","chev-l",t("前の写真","Previous photograph")),(1,"next","chev-r",t("次の写真","Next photograph"))]:
                q = self.photos[(i+step) % len(self.photos)]
                href = self.href("photos/"+q["slug"])+("?view=zoom" if zoom else "")
                preview = f' data-preview="{self.base}{esc(q["variants"][-1]["path"])}"' if zoom else ""
                links.append(f'<a class="icon-button" id="{"light" if zoom else "art"}-{direction}" href="{href}" rel="{direction}" aria-label="{name}"{preview}>{ico(icon)}</a>')
            return links

        date_label=t("カメラの記録日（EXIF）","Camera date (EXIF)") if p.get("captureDateBasis")=="exif" else t("撮影日","Capture date")
        facts = [(t("撮影地","Location"),loc),(date_label,p.get("captureDate"))]
        for key,ja,en in (("camera","カメラ","Camera"),("lens","レンズ","Lens"),("aperture","F値","Aperture"),("iso","ISO","ISO"),
                          ("shutter","シャッター","Shutter speed"),("focalLength","焦点距離","Focal length")):
            facts.append((t(ja,en),p.get("exif",{}).get(key)))
        facts_html = '<dl class="facts">'+"".join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k,v in facts if v)+"</dl>"
        seen=set()
        primary, remaining = [], []
        for axis,param,limit in (("categories","cat",1),("moods","mood",1),("tags","tag",3)):
            entries=[(key,self.tax[axis][key]) for key in p[axis]]
            if axis=="tags":
                entries.extend(("custom:"+tag["en"],tag) for tag in p["extraTags"])
            links=[]
            for key,labels in entries:
                names={unicodedata.normalize("NFKC",v).strip().casefold() for v in labels.values() if v}
                if not names or names & seen: continue
                seen.update(names)
                links.append(f'<a href="{self.href("gallery")}?{esc(urlencode({param:key}))}">#{esc(self.l(labels))}</a>')
            primary.extend(links[:limit])
            remaining.extend(links[limit:])
        while remaining and len(primary)<5:
            primary.append(remaining.pop(0))
        tag_html='<div class="keyword-list">'+"".join(primary)+'</div>'
        if remaining:
            tag_html+=f'<details class="keyword-more"><summary>{t("すべてのタグを見る","View all tags")}</summary><div class="keyword-list">{"".join(remaining)}</div></details>'
        info=f'<details class="capture-info"><summary>{t("撮影情報","Photo details")}</summary>{facts_html}</details>' if any(v for _,v in facts) else ""
        trip=self.groups.get("collections/"+p.get("trip",""))
        article=next((s for s in self.stories if any(x["photo"]==p["id"] for x in s["sections"]) or p in self.groups.get("collections/"+s.get("collection",""),{}).get("items",[])),None)
        journal=(f'<a class="story-note" data-event="journal_click/{p["id"]}" href="{self.href("stories/"+article["slug"])}"><small>{t("写真雑誌","PHOTO MAGAZINE")}</small><span>{esc(self.l(article["title"]))}</span><span>{t("記事を読む","Read the story")} →</span></a>' if article else "")
        extra = self.l(p.get("story"))
        board = trip if trip and p in trip["items"] else city
        board_link = (f'<a class="detail-collection-link" href="{self.href(board["route"])}">{ico("book")}'
                      f'{t("関連写真集", "Collection")}: {esc(self.group_title(board))} {ico("arrow")}</a>') if board and board["items"] else ""
        services = p.get("serviceTags", [])
        enquiry_params = {"photo": p["id"]}
        if services:
            enquiry_params["service"] = "photo-licensing" if "photo-licensing" in services else services[0]
        enquire = self.button(self.href("contact") + "?" + urlencode(enquiry_params),
                              t("この写真について相談する", "Enquire about this photograph"),
                              "mail", False, "inquiry_click/photo")
        enquire = enquire.replace("<a ", "<a data-photo-enquiry ", 1)
        enquire += '<p class="kicker">' + t("広告・記事・ブランドコンテンツなどへの写真利用についてご相談いただけます。","For enquiries about using this photograph in advertising, editorial or brand content.") + "</p>"
        featured_services = ("animals-nature", "pets", "hotels-resorts")
        service_links = []
        for code in featured_services:
            if code in p.get("serviceTags", []) and code in self.tax["services"]:
                label = self.l(self.tax["services"][code])
                service_links.append(f'<a href="{self.href("work-with-me/" + code)}" data-event="service_click/{code}">{esc(label)} {ico("arrow")}</a>')
        if service_links:
            enquire += '<p class="work-photo-services">' + " ".join(service_links) + '</p>'
        right=(f'<h1>{esc(title)}</h1><p class="kicker">{esc(loc)}</p>{board_link}<p>{esc(desc)}</p>'
               + '<div class="photo-actions button-row">'+self.favorite_button(p)+self.share("share_click/"+p["id"])+'</div><p id="share-status" role="status"></p>'
               + f'{tag_html}{info}{journal}{enquire}')
        img = self.image(p,"(max-width:700px) 93vw, (max-width:1200px) 58vw, 620px",True)
        href = self.base + p["variants"][-1]["path"]
        art = f'<div class="art-panel glass"><a class="art-image" id="open-light" href="{href}" aria-label="{t("写真を拡大","Enlarge photograph")}">{img}<span class="zoom-cue" aria-hidden="true">{ico("zoom")}</span></a><div class="art-controls">{"".join(arrows(False))}</div></div>'
        light_arrows = arrows(True)
        modal = f'''<dialog id="lightbox" aria-label="{t("拡大表示","Enlarged photograph")}"><div class="light-top"><span class="light-title">{esc(title)}</span><button id="close-light" class="icon-button" autofocus aria-label="{t("閉じる","Close")}">{ico("close")}</button></div><div class="light-image"><img data-src="{href}" width="{p["width"]}" height="{p["height"]}" alt="{esc(self.l(p["alt"]))}"></div><div class="light-controls">{light_arrows[0] if light_arrows else ""}{self.favorite_button(p)}{light_arrows[1] if light_arrows else ""}</div><span class="light-position sr-only" aria-live="polite"></span></dialog>'''
        body = f'<div class="wrap">{self.crumb("gallery",self.nav("gallery"),p.get("city",{}).get("en",""))}<div class="detail-grid">{art}<div class="detail-copy glass detail-summary">{right}</div></div>{modal}</div>'
        related=self.recommendations[p["id"]]
        if related:
            cards=[]
            for rank,pid in enumerate(related,1):
                event=f'discovery_click/{p["id"]}/{pid}/{rank}'
                cards.append(self.tile(self.by_id[pid],event=event))
            feed='<div class="related-feed">'+"".join(cards[:12])+'</div>'
            if len(cards)>12:
                feed+='<details id="more-related"><summary>'+t("もっと見る","Discover more")+'</summary><div class="related-feed">'+"".join(cards[12:])+'</div></details>'
            saved_control = (f'<div class="related-saved-bar" hidden><button class="chip" data-related-saved type="button" aria-pressed="false">'
                             f'{ico("bookmark")}<span>{t("保存済みの関連写真","Saved related photos")}</span><small data-related-count></small></button></div>')
            body+=self.section(t("似ている写真","More Like This"),saved_control+feed,"related")
        if extra:
            body += '<div class="wrap section"><p>' + esc(extra) + '</p></div>'
        s = {"@type":"ImageObject","name":title,"description":desc,"identifier":p["id"],
             "contentUrl":(self.cfg["publicBaseUrl"] or self.base)+p["variants"][-1]["path"],
             "creator":{"@type":"Organization","name":BRAND}}
        if loc: s["contentLocation"]={"@type":"Place","name":loc}
        if p.get("captureDate") and p.get("captureDateBasis")!="exif": s["dateCreated"]=p["captureDate"]
        seo=p.get("seo",{})
        seo_title=self.l(seo.get("title")).removesuffix(" | "+BRAND).strip() or " · ".join(x for x in (title,p.get("city",{}).get("en","")) if x)
        return self.shell(body, seo_title, self.l(seo.get("description")) or " — ".join(x for x in (loc,desc) if x),obj=s,work=p)

    def journal_cards(self, stories, *, first_view=False):
        by_slug = {p["slug"]:p for p in self.photos}
        cards = []
        for i,s in enumerate(stories):
            lead = first_view and i == 0
            photo = by_slug.get(s.get("listCover")) or self.by_id[s["cover"]]
            title = s.get("shortTitle") or s["title"]["en"]
            start, space, end = title.rpartition(" ")
            label = s.get("heading",{}).get("en","")
            deck = self.l(s.get("deck") or s["description"])
            level = "h2" if first_view else "h3"
            wide_mobile = lead or (not first_view and i == 0)
            sizes = f'(max-width:740px) {"94vw" if wide_mobile else "46vw"}, {"495px" if lead else "355px"}'
            details = ""
            if lead:
                inside = [self.by_id[r["photo"]] for r in s["sections"] if r["photo"] != photo["id"]]
                if inside:
                    details = ('<span class="folio-insets" aria-hidden="true">'
                               + "".join(self.image(q, "(max-width:740px) 1px, 166px") for q in inside[:2]) + '</span>')
            cards.append(
                f'<a class="journal-card{" cover-lead" if lead else ""}" href="{self.href("stories/"+s["slug"])}">'
                f'<div class="folio-print">{self.image(photo,sizes,lead,eager=lead)}</div>'
                f'<div class="folio-title" lang="en"><small>{esc(label)}</small>'
                f'<{level}>{esc(start+space)}<i>{esc(end)}</i></{level}></div>'
                f'<div class="folio-copy"><p>{esc(deck)}</p>'
                + (f'<span class="read-feature">{self.t("特集を読む","Read the feature")} {ico("arrow")}</span>' if lead else "")
                + details + '</div></a>')
        return '<div class="magazine-shelf">'+"".join(cards)+'</div>'

    def stories_index(self):
        desc=self.t("写真で読む、旅の記録。","Journeys told in photographs.")
        # Feature the same story that opens the Home journal, without inventing issue dates.
        content = self.journal_cards(list(reversed(self.stories)), first_view=True) if self.stories else self.t("記事を準備しています。","Stories are being prepared.")
        body = (f'<section class="wrap magazine"><header class="magazine-head">'
                f'<h1 lang="en">Photo <i>Magazine</i></h1><p>{desc}</p></header>{content}</section>')
        return self.shell(body,self.nav("stories"),desc)

    def story(self,s):
        t=self.t
        title,desc=self.l(s["title"]),self.l(s["description"])
        p=self.by_id[s["cover"]]
        route=self.href("photos/"+p["slug"])
        body=f'<div class="wrap">{self.crumb("stories",t("写真雑誌","Magazine"))}</div>'
        shape = "wide" if p["width"] > p["height"] else "portrait"
        heading = esc(title)
        if self.lang == "ja" and "、" in title:
            place, rest = title.split("、",1)
            heading = f'<span>{esc(place)}、</span>{esc(rest)}'
        elif self.lang == "en" and " — " in title:
            place, rest = title.split(" — ",1)
            heading = f'<span>{esc(place)} — </span><i>{esc(rest)}</i>'
        body+=(f'<article class="wrap story-body editorial-story"><header class="story-opening {shape}">'
               f'<a class="story-hero-image" href="{route}">{self.image(p,"(max-width:740px) 94vw, 640px" if shape=="portrait" else "100vw",True)}</a>'
               f'<div class="opening-copy"><small lang="en">{esc(s.get("shortTitle") or self.tax["countries"][s["country"]]["en"]) if self.lang=="ja" else "Photo Magazine"}</small>'
               f'<h1>{heading}</h1><p>{esc(desc)}</p></div></header>'
               f'<p class="story-intro story-text">{esc(self.l(s["intro"]))}</p>')
        for section in s["sections"]:
            q=self.by_id[section["photo"]];url=self.href("photos/"+q["slug"])
            shape = "wide" if q["width"] > q["height"] else "portrait"
            body+=f'<section class="story-spread {shape}">'
            if p["id"]!=q["id"]:
                sizes = "(max-width:740px) 94vw, 600px" if shape=="portrait" else "100vw"
                body+=f'<a class="story-hero-image" href="{url}">{self.image(q,sizes)}</a>'
            body+=f'<div class="story-text"><h2><a href="{url}">{esc(self.l(q["title"]))} {ico("arrow")}</a></h2><p>{esc(self.l(section["text"]))}</p></div></section>'
        city = (self.groups.get("collections/" + s["collection"]) if s.get("collection")
                else self.groups.get("destinations/" + s.get("country", "").lower())) or self.destination(p)
        body+='<div class="story-text story-end"><div class="button-row">'+(self.button(self.href(city["route"]),t("この写真集の全作品","View the full collection"),"pin") if city else "")+self.share("story_share")+'</div><p id="share-status" class="share-status" role="status"></p></div></article>'
        if len(self.stories) > 1:
            def facets(story):
                return {v for row in story["sections"] for axis in ("categories","moods","tags") for v in self.by_id[row["photo"]][axis]}
            current = facets(s)
            def proximity(other):
                comparable = facets(other)
                return (2 * (other["country"] == s["country"])
                        + len(current & comparable) / max(1, len(current | comparable)))
            nxt = max((other for other in self.stories if other != s), key=proximity)
            cover = self.by_id[nxt["cover"]]
            next_link = (f'<a class="story-next" href="{self.href("stories/"+nxt["slug"])}">{self.image(cover,"(max-width:700px) 37vw, 320px")}'
                         f'<span><small>{t("あわせて読む","Read next")}</small><strong>{esc(self.l(nxt["title"]))}</strong>{ico("arrow")}</span></a>')
            body += '<div class="wrap story-next-wrap">'+next_link+'</div>'
        article={"@type":"Article","headline":title,"description":desc,"author":{"@type":"Organization","name":BRAND},"image":(self.cfg["publicBaseUrl"] or self.base)+self.social[self.route]}
        return self.shell(body,title,desc,obj=article)

    def about(self):
        t=self.t
        desc=t("Sony α7Cと歩く、旅と日常の写真ギャラリー。","Travel and everyday photography with a Sony α7C.")
        profile=t("水面に映る空、路地に差す光、動物がこちらを向く一瞬。旅先でも日常でも、そんな小さな出会いを写真に残すために、PHOTOMI GALLERYをつくりました。","A patch of sky reflected in water, light falling across a lane, an animal turning its head. Photomi Gallery is a place to keep these small encounters from journeys and everyday life.")
        image=f'<img class="profile-image" width="650" height="650" src="{self.base}assets/brand/photomi.webp" alt="{t("カメラを持つフォトみちゃんのブランド画像","Photomi brand portrait with a camera")}">'
        body=self.intro("",t("フォトみちゃんについて","About PHOTOMI"),t("レンズ越しに見つける、世界のきらめき。","The world through my lens."))
        body+=f'<div class="wrap"><div class="split-feature glass"><div class="feature-image profile-image">{image}</div><div class="feature-copy"><p class="kicker">Photomi</p><h2>{desc}</h2><p>{profile}</p><div class="button-row">{self.instagram()}{self.button(self.href("work-with-me"),self.nav("work-with-me"),"brief",False,"work_click")}</div></div></div></div>'
        cover_photo=next((p for p in self.photos if p["featured"]),self.photos[0] if self.photos else None)
        cards=self.card_link("gallery",self.nav("gallery"),self.number(self.photos),cover_photo)
        if self.stories:
            cards+=self.card_link("stories",self.t("写真雑誌","Photo Magazine"),self.l(self.stories[0]["title"]),self.by_id[self.stories[0]["cover"]])
        body+=self.section(t("写真から広がる世界","Explore my world"),'<div class="collection-cards">'+cards+'</div>')
        return self.shell(body,self.nav("about"),desc)

    def work(self):
        t=self.t
        desc=t("写真で伝える、場所の魅力。","Photographs that give a place its own voice.")
        body=self.intro("",self.nav("work-with-me"),desc)
        body+='<div class="wrap work-intro"><p>'+t("提供可能なサービス別に個人作品をご紹介します。","Explore personal work by commissioning and licensing service.")+'</p>'+self.button("#enquiries",t("企画のご相談へ","Discuss a project"),"mail")+'</div>'
        cards=[]
        for code,labels in self.tax["services"].items():
            works=[p for p in self.photos if code in p.get("serviceTags",[])]
            if not works:
                continue
            cover = next((p for p in works if p["slug"] == self.editorial["services"].get(code)), works[0])
            example = self.l(self.editorial.get("serviceExamples", {}).get(code))
            example = example.split("、" if self.lang == "ja" else ",", 1)[0]
            cards.append(self.card_link("work-with-me/"+code, self.l(labels), self.number(works), cover,
                                        eager=len(cards) < 3, hero=not cards, note=example).replace("<a ",f'<a data-event="service_click/{code}" ',1))
        if cards:
            body+=self.section(t("ご相談内容から作品を探す","Explore by service"),'<div class="board-grid service-grid">'+"".join(cards)+'</div>')
        catalogue={p["slug"]:p for p in self.photos}
        portfolio = self.editorial["portfolio"] or self.editorial.get("workTiers", {}).get("signature", [])
        selected=[catalogue[slug] for slug in portfolio if slug in catalogue]
        if selected:
            tiles="".join(self.tile(p,event="portfolio_photo/"+p["id"]) for p in selected)
            body+=self.section(t("代表作品","Selected Works"),'<div class="portfolio-grid">'+tiles+'</div>')
        body += self.contact_actions()
        return self.shell(body,self.nav("work-with-me"),desc)

    def contact(self):
        if self.cfg.get("contactSubmitEndpoint") or self.cfg.get("contactFormUrl"):
            return self.form_contact()
        t = self.t
        desc = t("撮影・写真提供・ブランドコラボレーションのご相談を承ります。",
                 "Photography, image licensing and creative collaborations.")
        email = esc(self.cfg["contactEmail"])
        services = self.tax["services"]
        tags = "".join(f'<button type="button" data-service="{esc(code)}" aria-pressed="false">{esc(self.l(name))}</button>'
                       for code, name in services.items())
        def method(href, icon, label, subtitle, action, attrs=""):
            return (f'<a class="enquiry-method" href="{esc(href)}" data-event="inquiry_click/{action}" {attrs}>'
                    f'{ico(icon)}<span><b>{esc(label)}</b><small lang="en">{esc(subtitle)}</small></span>{ico("arrow")}</a>')
        mail = method("mailto:"+self.cfg["contactEmail"], "mail", t("メールで相談する","Email us"),
                      "Photography & Business Enquiries", "email", 'id="enquiry-mail"')
        instagram = method("https://ig.me/m/photomi.camera25", "instagram", t("Instagramで相談する","Message on Instagram"),
                           "@photomi.camera25", "instagram", 'target="_blank" rel="noopener noreferrer"')
        subtitle = '<p class="enquiry-sub">美しい瞬間を、次の物語へ。</p>' if self.lang=="ja" else ""
        body = f'''<article class="enquiry">
<header class="enquiry-hero"><p class="kicker">{self.nav("contact")}</p><h1 lang="en">Let's Create <i>Together.</i></h1>{subtitle}<p>{esc(desc)}</p></header>
<section id="enquiry-photo" hidden><img alt=""><div><small class="kicker" lang="en">SELECTED PHOTOGRAPH</small><h2></h2><p></p><a>{t("作品ページに戻る","Back to photograph")} →</a></div></section>
<section class="enquiry-services" aria-labelledby="enquiry-topics"><h2 id="enquiry-topics" class="kicker" lang="en">OPEN FOR COLLABORATIONS</h2><p>{t("相談テーマ（任意）。選ぶとメールの本文に相談分野が入ります。選ばずにご相談いただくこともできます。","Choose an optional topic to include in the email body, or contact me without one.")}</p><div>{tags}</div></section>
<section class="enquiry-channels"><h2 lang="en">Get in Touch</h2><p class="enquiry-draft-note">{t("メールは下書きが開きます。内容を確認してから送信してください。","Email opens a draft for you to review before sending.")}</p><div class="enquiry-methods">{mail}{instagram}</div>
<div class="enquiry-tools"><span id="enquiry-address">{email}</span><button id="copy-address" aria-label="{t("メールアドレスをコピー","Copy email address")}" data-event="inquiry_click/copy">{ico("copy")}</button>
<button hidden id="copy-photo" data-event="inquiry_click/copy">{ico("copy")}{t("作品情報をコピー","Copy photo details")}</button></div>
<p id="enquiry-status" role="status"></p><textarea id="enquiry-manual" aria-label="{t("コピーする内容","Text to copy")}" readonly hidden></textarea></section></article>'''
        return self.shell(body, self.nav("contact"), desc)

    def form_contact(self):
        t = self.t
        cfg = self.cfg
        external = cfg["contactFormUrl"]
        endpoint = cfg.get("contactSubmitEndpoint", "")
        email = cfg["contactEmail"]
        enabled = bool(endpoint or email)
        body = (
            self.intro(
                "Contact",
                self.nav("contact"),
                t(
                    "撮影のご依頼、コラボレーション、写真の利用についてお聞かせください。",
                    "Get in touch about a shoot, a collaboration or the use of a photograph.",
                ),
            )
            + '<section class="contact-card wrap narrow glass prose">'
        )
        if external and not endpoint:
            body += (
                f'<h2>{t("専用フォームで相談","Project enquiries")}</h2><p>{t("用途・希望時期・作品IDが分かると、ご相談がスムーズです。下のリンクから専用フォームを開けます。","Include your intended use, timing and photo ID if available. Open the dedicated form below.")}</p><p id="contact-photo" hidden></p>'
                + self.button(
                    external,
                    t("専用フォームを開く", "Open enquiry form"),
                    "mail",
                    True,
                    "inquiry_click/form",
                )
            )
        else:
            mode = "post" if endpoint else "mail" if email else "off"
            action = (
                t("問い合わせを送信", "Send enquiry")
                if endpoint
                else (
                    t("メールの下書きを開く", "Open email draft")
                    if email
                    else t("受付準備中", "Enquiries opening soon")
                )
            )
            note = (
                t(
                    "送信先で受け付けた結果をここに表示します。",
                    "The result from the form service will appear here.",
                )
                if endpoint
                else (
                    t(
                        "メールアプリが開きます。内容を確認し、メールアプリから送信してください。",
                        "Your mail app will open with a draft. Review and send it in the app.",
                    )
                    if email
                    else t(
                        "専用窓口は準備中です。受付開始後にこちらからご相談いただけます。",
                        "The enquiry channel is being prepared. This page will accept enquiries once it opens.",
                    )
                )
            )
            options = [
                t("撮影の依頼", "Photography"),
                t("写真の利用", "Image licensing"),
                t("コラボレーション", "Collaboration"),
                t("その他", "Other"),
            ]
            options = "".join("<option>" + v + "</option>" for v in options)

            def field(key, label, required=False, typ="text", autocomplete="off"):
                return (
                    f'<label>{label}<input name="{key}" type="{typ}" autocomplete="{autocomplete}" '
                    + ("required" if required else "")
                    + (" readonly" if key == "photo" else "")
                    + "></label>"
                )

            body += (
                f'<p class="contact-note">{note}</p><form id="contact-form" data-mode="{mode}" data-dest="{esc(endpoint or email)}" method="post"><fieldset '
                + "disabled"
                + '><legend class="sr">'
                + self.nav("contact")
                + '</legend><div class="field-pair">'
                + field(
                    "name",
                    t("お名前（必須）", "Name (required)"),
                    True,
                    autocomplete="name",
                )
                + field(
                    "company",
                    t("会社名（任意）", "Company (optional)"),
                    autocomplete="organization",
                )
                + "</div>"
                + field(
                    "email",
                    t("メールアドレス（必須）", "Email (required)"),
                    True,
                    "email",
                    "email",
                )
                + f'<label>{t("相談種別","Enquiry type")}<select name="type">{options}</select></label><div class="field-pair">'
                + field("timing", t("希望時期（任意）", "Timing (optional)"))
                + field("budget", t("予算（任意）", "Budget (optional)"))
                + "</div>"
                + field(
                    "photo",
                    t(
                        "作品ID（作品ページから自動入力）",
                        "Photo ID (from photograph page)",
                    ),
                )
                + f'<label>{t("ご相談内容（必須）","Message (required)")}<textarea name="message" rows="5" required></textarea></label><label class="consent"><input type="checkbox" name="consent" required>{t("情報の取り扱いに同意します","I agree to the privacy terms")}</label><button type="submit" class="button primary">{action}</button></fieldset></form><p id="contact-status" role="status"></p>'
            )
        body += f'<a class="text-link" href="{self.href("privacy")}">{self.nav("privacy")}</a></section>'
        return self.shell(body, self.nav("contact"), self.t(*DESC["contact"]))

    def privacy(self):
        t = self.t
        on = bool(self.cfg["goatCounterEndpoint"] and self.cfg["publicBaseUrl"])
        form = self.cfg.get("contactSubmitEndpoint") or self.cfg["contactFormUrl"]
        sections = [
            (
                t("写真の利用", "Photograph usage"),
                t(
                    "PHOTOMI GALLERYのオリジナル作品の著作権は撮影者に帰属します。転載、加工、商用利用をご希望の場合は、媒体・用途・利用期間・対象作品IDを添えて事前にご相談ください。作品ページのリンクは共有できます。",
                    "Copyright in original PHOTOMI photographs belongs to the photographer. Please request permission before reproducing, modifying or commercially using a photograph. Include the photo ID, intended media, use and duration. Links to photograph pages may be shared.",
                ),
            ),
            (
                t("ブランド素材", "Brand artwork"),
                t("ロゴ、プロフィール画像などのブランド素材の転載・利用には、事前にご相談ください。",
                  "Please contact us before reproducing the logo, brand portrait or other brand artwork."),
            ),
            (
                t("アクセス解析", "Visitor analytics"),
                (
                    t(
                        "この公開サイトでは専用のGoatCounterを利用しています。",
                        "This public site uses a dedicated GoatCounter site. ",
                    )
                    if on
                    else t(
                        "この版ではGoatCounterは無効です。",
                        "GoatCounter is disabled in this edition. ",
                    )
                )
                + t(
                    "有効時はページ、作品ID、分類、検索操作の回数、共有・相談ボタン、登録済みキャンペーンを集計します。検索語、メールアドレス、問い合わせ本文は計測対象外です。",
                    "When enabled, measurement covers pages, photo IDs, categories, search actions, sharing, enquiry actions and approved campaign codes. Search text, email addresses and enquiry contents are excluded.",
                ),
            ),
            (
                t("お問い合わせ情報", "Enquiry information"),
                (
                    t(
                        "専用フォームに入力した情報は、フォームの運営サービスが受け付け、PHOTOMIが返信と企画の調整に使用します。",
                        "The configured form provider receives your submission. Photomi uses it to reply and discuss the project.",
                    )
                    if form
                    else t(
                        "ブランドの専用メールで受け取った内容は、返信とご相談への対応に使用します。",
                        "PHOTOMI uses information sent to its brand email address to reply to and discuss your enquiry.",
                    )
                ),
            ),
            (
                t("端末の設定と外部リンク", "Device preferences and external links"),
                t(
                    "言語設定とお気に入りは、このブラウザに保存されます。端末間の同期はありません。Instagramや姉妹サイト、外部フォームには各サービスのポリシーが適用されます。",
                    "Your language preference and favorite photographs stay in this browser. They do not sync between devices. Instagram, sister sites and external forms are governed by their respective policies.",
                ),
            ),
        ]
        body = (
            self.intro("", self.nav("privacy"))
            + '<section class="wrap narrow glass prose">'
            + "".join(f'<h2 id="{anchor}">{a}</h2><p>{b}</p>' for anchor, (a,b) in zip(("copyright","brand","analytics","enquiries","preferences"), sections))
            + self.button(self.href("contact"), self.nav("contact"), "mail")
            + "</section>"
        )
        return self.shell(body, self.nav("privacy"), self.t(*DESC["privacy"]))

    def worlds(self):
        t = self.t
        cards = []
        for key, category, art, copy in (
            ("horami","CINEMA","og-cover-v22",t("映画の世界へ、もう一歩。","Step deeper into cinema.")),
            ("torami","TRAVEL","torami-share",t("まだ知らない世界へ。","Discover a world yet unseen.")),
        ):
            site = self.cfg.get(key+"Url")
            if not site:
                continue
            brand = key.upper()+" "+category
            ig = self.cfg.get(key+"InstagramUrl")
            social = (f'<a class="icon-button" href="{esc(ig)}" target="_blank" rel="noopener noreferrer" aria-label="{brand} Instagram" data-event="sister_click/{key}/instagram">{ico("instagram")}</a>') if ig else ""
            cta = self.button(site,t("サイトを見る","Visit site"),"",False,"sister_click/"+key+"/site")
            cards.append(f'<article class="world-card world-{key}"><div class="world-visual"><img src="{self.base}assets/worlds/{art}.png" width="1200" height="630" alt="{brand}" loading="lazy"></div><div class="world-copy"><p>{copy}</p><div class="world-actions">{cta}{social}</div></div></article>')
        if not cards:
            return ""
        return f'<section class="wrap section worlds"><h2 class="section-title">{t("もっと、世界を楽しむ。","Discover Our Worlds")}</h2><div class="world-grid">{"".join(cards)}</div></section>'

    def favorite_button(self, p, compact=False):
        label = self.t("お気に入りに保存", "Save to favorites")
        name = self.l(p["title"])
        cls = "gallery-pin" if compact else "button save-work"
        caption = "" if compact else f'<span>{label}</span>'
        return (f'<button type="button" hidden class="{cls}" data-save="{esc(p["id"])}" data-title="{esc(name)}" '
                f'aria-pressed="false" aria-label="{esc(name)} · {label}">{ico("bookmark")}{caption}</button>')

    def contact_actions(self, code=""):
        t = self.t
        email = self.cfg["contactEmail"]
        subject = self.l(self.tax["services"].get(code)) or t("撮影・写真利用のご相談", "Photography enquiry")
        template = t("ご相談内容：\n使用媒体：\nご希望の時期：", "Project details:\nIntended use:\nTiming:")
        mail = "mailto:" + email + "?" + urlencode({"subject": "PHOTOMI GALLERY · " + subject, "body": template}, quote_via=quote)
        contact = self.href("contact") + ("?service=" + code if code else "")
        event = "service_enquiry/" + code if code else "inquiry_click/contact"

        def method(href, icon, title, note, action):
            return (f'<a class="work-enquiry-method" href="{esc(href)}" data-event="inquiry_click/{action}">'
                    f'{ico(icon)}<span><strong lang="en">{title}</strong><small>{note}</small></span>{ico("arrow")}</a>')

        return f'''<section id="enquiries" class="wrap work-enquiry">
<p class="kicker" lang="en">Creative Collaborations</p>
<h2 lang="en">Let's Create <i>Together.</i></h2>
<p>{t("美しい瞬間を、次の物語へ。", "Beautiful moments, ready for their next story.")}</p>
<p class="work-enquiry-note">{t("ご希望の用途・使用媒体・時期をお聞かせください。写真の利用条件はご相談内容に応じて確認します。","Tell me about the intended use, media and timing. Image usage conditions will be checked for your project.")}</p>
<div class="work-enquiry-methods">
{method(mail, "mail", "Email", t("メールで相談", "Start a conversation"), "email")}
{method("https://ig.me/m/photomi.camera25", "instagram", "Instagram", t("DMで相談", "Send a DM"), "instagram")}
</div>
<div class="work-enquiry-address"><span id="work-email">{esc(email)}</span>
<button class="icon-button" type="button" data-copy-email="{esc(email)}" data-copy-source="work-email" data-event="inquiry_click/copy" aria-label="{t("メールアドレスをコピー", "Copy email address")}">{ico("copy")}</button></div>
<p role="status" id="copy-status"></p>
<a class="work-enquiry-details" href="{esc(contact)}" data-event="{event}">{t("お問い合わせの詳細", "Contact details")} {ico("arrow")}</a>
</section>'''

    def service(self,code):
        t=self.t
        name=self.l(self.tax["services"][code])
        desc=t("撮影や写真利用をご検討の方へ。テーマに合わせて選んだフォトみちゃんの個人作品です。","A selection of personal photographs for commissioning and licensing enquiries.")
        desc=self.l(self.editorial["serviceDescriptions"].get(code,{})) or desc
        works = [p for p in self.photos if code in p.get("serviceTags", [])]
        cover_slug = self.editorial["services"].get(code)
        works.sort(key=lambda p: (p["slug"] != cover_slug, not p.get("featured")))
        body='<div class="wrap">'+self.crumb("work-with-me",self.nav("work-with-me"),name)+'</div>'+self.intro("",name,desc)
        examples = self.l(self.editorial.get("serviceExamples", {}).get(code))
        if examples:
            body += self.section(t("写真の活用例","Ways to use these photographs"), f'<p>{esc(examples)}</p>')
        body+=self.section(self.number(works),'<div class="related-feed service-results">'+"".join(self.tile(p, service=code) for p in works)+'</div>' if works else t("作品準備中です。","Photographs are being prepared."))
        body += self.contact_actions(code)
        return self.shell(body,name,desc)

    def capsule_machine(self, turn=""):
        photos = [p for p in self.photos if not p.get("sample")]
        covers = [next((p for p in photos if p["slug"]==slug),None) for slug in self.editorial["order"]]
        covers = list(dict.fromkeys(p["id"] for p in covers if p))
        covers = [self.by_id[key] for key in covers] + [p for p in photos if p["id"] not in covers]
        # The back row sits higher inside the globe and is painted first.
        slots = [(37,25,14,-14), (52,23,14,7), (66,27,15,-9),
                 (24,34,16,-15), (43,34,18,11), (61,35,18,-9), (76,36,15,13),
                 (20,42,16,-10), (34,45,21,-14), (51,42,21,8), (68,46,21,-11), (51,50,19,12)]
        balls=""
        for i,(x,y,w,angle) in enumerate(slots):
            if not covers: break
            src=self.base+covers[i%len(covers)]["variants"][0]["path"]
            balls+=f'<span aria-hidden="true" class="globe-ball" style="left:{x}%;top:{y}%;width:{w}%;--tilt:{angle}deg;--delay:{i*24}ms"><img src="{esc(src)}" alt=""></span>'
        handle = (f'<button type="button" class="capsule-handle" aria-label="{esc(turn)}"></button>'
                  if turn else '<span class="capsule-handle"></span>')
        prize = '<span class="capsule-prize" aria-hidden="true"><img class="prize-photo" alt=""><i class="capsule-top"></i><i class="capsule-bottom"></i></span>' if turn else ""
        return f'<div class="photo-capsule-machine" data-phase="idle"><img class="capsule-body" src="{self.base}assets/capsule/machine.webp" alt="" width="1024" height="1536">{balls}{handle}{prize}</div>'

    def capsule(self):
        t=self.t
        title=t("旅のカプセル","Photo Capsule")
        desc=t("ハンドルを回すと、旅の写真がひとつ届きます。","Turn the handle to discover a photograph from a journey.")
        turn=t("カプセルを回す","Turn the handle")
        machine=self.capsule_machine(turn)
        pool=[{"id":p["id"],"url":self.href("photos/"+p["slug"]),"title":self.l(p["title"]),"location":self.loc(p),"description":self.l(p["description"]),"thumb":self.base+p["variants"][0]["path"],"image":self.image(p,"(max-width:700px) 88vw, 390px",True)} for p in self.photos if not p.get("sample")]
        controls=f'<div class="capsule-console"><h1>{title}</h1><p>{desc}</p><p class="sr-only" role="status" id="capsule-status"></p><div id="capsule-result" hidden tabindex="-1" aria-labelledby="capsule-title"><div id="capsule-image"></div><h2 id="capsule-title"></h2><p class="capsule-place"></p><div class="button-row capsule-result-actions"><a class="button primary" id="capsule-detail">{t("作品を見る","View photo")}</a><button type="button" class="button save-work" data-save="" id="capsule-save">{ico("bookmark")}<span></span></button></div><p class="capsule-description"></p><a class="text-link capsule-related-link" id="capsule-related">{t("関連作品へ","Related photographs")} {ico("arrow")}</a></div><button type="button" class="button primary" id="capsule-action">{turn}</button></div>'
        body=f'<section class="wrap capsule-page"><div class="capsule-stage">{machine}{controls}</div></section><script type="application/json" id="capsule-data">{json_html(pool)}</script>'
        return self.shell(body,title,desc)
