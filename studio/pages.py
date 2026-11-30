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
    "stories": ("フォトストーリー", "Photo Stories"),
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
                subtitle=c.get("subtitle",{}), order=c.get("displayOrder",[]))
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


class Page:
    def __init__(self, lang, route, ctx):
        self.lang = lang
        self.route = route
        self.base = "../" * (1 + len(route.strip("/").split("/")) if route else 1)
        self.cfg = ctx["cfg"]
        self.tax = ctx["tax"]
        self.photos = ctx["photos"]
        self.collections = ctx["collections"]
        self.sample = ctx["sample"]
        self.groups = ctx["groups"]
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
        country = self.l(self.tax["countries"].get(p.get("country"), {}))
        v = [self.l(p.get("place")), self.l(p.get("city")), self.l(p.get("region")), country]
        return " · ".join(dict.fromkeys(x for x in v if x))

    def image(self, p, sizes, hero=False):
        v = p["variants"]
        src = next((i for i in v if i["w"] >= 800), v[-1])
        srcset = ", ".join(
            self.base + esc(i["path"]) + " " + str(i["w"]) + "w" for i in v
        )
        x, y = p.get("focalPoint", [50, 50])
        return (
            f'<img src="{self.base}{esc(src["path"])}" srcset="{srcset}" sizes="{esc(sizes)}" width="{p["width"]}" height="{p["height"]}" alt="{esc(self.l(p["alt"]))}" style="object-position:{int(x)}% {int(y)}%" '
            + ('loading="eager" fetchpriority="high"' if hero else 'loading="lazy"')
            + ' decoding="async">'
        )

    def button(self, path, label, icon="", solid=False, analytics=""):
        event = f' data-event="{esc(analytics)}"' if analytics else ""
        external = ' target="_blank" rel="noopener noreferrer"' if path.startswith("https://") else ""
        return (f'<a class="button {"primary" if solid else "secondary"}" href="{esc(path)}"{event}{external}>'
                f'{ico(icon) if icon else ""}<span>{esc(label)}</span></a>')

    def samplelabel(self):
        return self.t("仮展示", "Sample")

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

    def sister_links(self):
        brands = []
        for code, name in (("horami", "HORAMI CINEMA"), ("torami", "TORAMI TRAVEL")):
            site = self.external_link(code + "Url", name, "sister_click/" + code)
            ig = self.external_link(code + "InstagramUrl", "Instagram", "sister_click/" + code + "/instagram", "instagram")
            if site or ig:
                brands.append(f'<div class="sister-pair" role="group" aria-label="{name}">{site or esc(name)}{ig}</div>')
        return "".join(brands)

    def header(self):
        t = self.t
        routes = [("", "Home"), ("gallery", "Gallery"), ("collections", "Collections"),
                  ("stories", "Photo Stories"), ("work-with-me", "Work with me")]
        nav, drawer = [], []
        for route, label in routes:
            active = self.key == (route or "home")
            active |= route == "gallery" and self.key == "photos"
            active |= route == "collections" and self.key in ("subjects", "moods", "destinations")
            selected = ' aria-current="page"' if self.route == route else (' class="section-active"' if active else "")
            event = ' data-event="work_click"' if route == "work-with-me" else ""
            nav.append(f'<a href="{self.href(route)}"{selected}{event} title="{esc(self.nav(route or "home"))}">{label}</a>')
            drawer.append(f'<a href="{self.href(route)}"{selected}{event}>{self.nav(route or "home")}</a>')
        for route in ("about", "contact", "privacy"):
            drawer.append(f'<a href="{self.href(route)}">{self.nav(route)}</a>')
        ig = self.cfg.get("instagramUrl")
        instagram = (f'<a class="icon-button social-icon" href="{esc(ig)}" target="_blank" rel="noopener noreferrer" '
                     f'aria-label="Instagram" data-event="instagram_click">{ico("instagram")}</a>') if ig else ""
        return f'''<a class="skip" href="#main">{t("本文へ移動","Skip to content")}</a>
<header class="head"><div class="head-inner"><a class="brand" href="{self.href()}" aria-label="PHOTOMI GALLERY {self.nav("home")}">{self.mark()}</a>
<nav class="desktop-nav" aria-label="{t("メインメニュー","Main navigation")}">{"".join(nav)}</nav>
<div class="head-tools"><a class="lang" id="language" href="{self.href(self.route,self.other)}" hreflang="{self.other}" lang="{self.other}" aria-label="{t("Switch to English","日本語に切り替え")}">{t("EN","JP")} {ico("down")}</a>{instagram}
<button class="icon-button hamburger" type="button" id="menu-trigger" aria-expanded="false" aria-controls="main-menu" aria-label="{t("メニュー","Menu")}">{ico("menu")}</button></div>
<nav id="main-menu" class="menu-drawer" aria-label="{t("サイトメニュー","Site menu")}">{"".join(drawer)}{self.instagram()}</nav></div></header>'''

    def footer(self):
        t = self.t
        email = self.cfg.get("contactEmail")
        mail = f'<a href="mailto:{esc(email)}" data-event="inquiry_click/email">{esc(email)}</a>' if email else ""
        return f'''<footer><div class="wrap"><div class="footer-top"><a class="brand" href="{self.href()}">{self.mark()}</a>
<nav class="footer-links" aria-label="{t("フッターメニュー","Footer navigation")}"><a href="{self.href("about")}">{self.nav("about")}</a><a href="{self.href("work-with-me")}" data-event="work_click">{self.nav("work-with-me")}</a><a href="{self.href("contact")}">{self.nav("contact")}</a>{self.instagram()}</nav></div>
<div class="foot-lower"><div class="sisters"><span>Sister Brands</span>{self.sister_links()}</div><div class="footer-links">{mail}<a href="{self.href("privacy")}">{t("プライバシー","Privacy")}</a><a href="{self.href("privacy")}#copyright">{t("写真利用条件","Image usage")}</a><small>© PHOTOMI GALLERY</small></div></div></div></footer>'''

    def shell(
        self,
        body,
        title,
        desc,
        og="assets/brand/share.jpg",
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
            if not base or self.sample and (work or collection)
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
        }
        assets = self.base + "assets/"
        doc_title = (title + " · " + BRAND) if title != BRAND else BRAND
        meta_extra = f'<meta property="og:url" content="{esc(canon)}">' if base else ""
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
        return f"""<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#d9e4fa"><meta name="referrer" content="no-referrer"><title>{esc(doc_title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{esc(canon)}">{hreflangs}<link rel="alternate" hreflang="x-default" href="{esc(default)}"><meta property="og:type" content="{'article' if structured.get('@type')=='Article' else 'website'}"><meta property="og:site_name" content="{BRAND}"><meta property="og:locale" content="{self.t('ja_JP','en_US')}">{meta_extra}<meta property="og:title" content="{esc(doc_title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="{esc((base or self.base)+og)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(title)} · {BRAND}"><meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/png" href="{assets}brand/icon-32.png"><link rel="apple-touch-icon" href="{assets}brand/icon-180.png"><link rel="preload" href="{assets}fonts/cormorant.ttf" as="font" type="font/ttf" crossorigin><link rel="stylesheet" href="{assets}style.css"><script type="application/ld+json">{json_html(structured)}</script><script type="application/json" id="page-config">{json_html(cfg)}</script><script src="{assets}analytics.js" defer></script><script src="{assets}site.js" defer></script>{f'<script src="{assets}gallery.js" defer></script>' if has_gallery else ''}</head><body data-base="{self.base}" data-page="{self.key}"><div class="aurora-backdrop" aria-hidden="true"></div>{self.header()}<main id="main">{body}</main>{self.footer()}</body></html>"""

    def intro(self, eyebrow, title, copy=""):
        return (
            f'<div class="intro wrap"><div class="kicker">{esc(eyebrow)}</div><h1>{esc(title)}</h1>'
            + (f"<p>{esc(copy)}</p>" if copy else "")
            + "</div>"
        )

    def number(self, items):
        n = len(items)
        return f"{n}作品" if self.lang == "ja" else f"{n} photograph" + ("" if n == 1 else "s")

    def crumb(self, route, label, last=""):
        return (f'<nav class="crumb" aria-label="{self.t("パンくず","Breadcrumb")}"><a href="{self.href(route)}">'
                f'{ico("chev-l")}{esc(label)}</a>{(" <span>/</span> "+esc(last)) if last else ""}</nav>')

    def tile(self, p, priority=False):
        title = self.l(p["title"])
        return (f'<article class="photo-tile" data-id="{esc(p["id"])}"><a href="{self.href("photos/"+p["slug"])}" '
                f'aria-label="{esc(title)}">{self.image(p,"(max-width:700px) 47vw, (max-width:1200px) 31vw, 355px",priority)}'
                f'<span class="tile-caption">{esc(title)}</span></a></article>')

    def destination(self, p):
        for g in self.groups.values():
            if g["kind"] == "city" and g["country"] == p.get("country") and g["title"].get("en") == p.get("city", {}).get("en"):
                return g
        return self.groups.get("destinations/" + p.get("country", "").lower())

    def latest(self):
        for p in self.photos:
            group = self.groups.get("collections/" + p.get("trip", "")) or self.destination(p)
            if group:
                return group
        return None

    def drop_card(self, g):
        photo = g["photo"]
        subtitle = self.l(g.get("subtitle")) or self.number(g["items"])
        img = self.image(photo, "(max-width:700px) 55vw, 220px").replace("<img ", '<img class="drop-image" ')
        return f'''<a class="drop-card" data-event="latest_drop" href="{self.href(g["route"])}" aria-label="{esc("Latest Drops · "+self.l(g["title"]))}">{img}<div class="drop-copy"><p class="kicker">Latest Drops</p><h2 lang="en">{esc(g["title"]["en"])}</h2><p>{esc(subtitle)}</p></div><span class="drop-arrow" aria-hidden="true">{ico("arrow")}</span></a>'''

    def explorer(self, items, home=False):
        t = self.t
        latest = self.latest() if home else None
        ranks = {slug: i for i, slug in enumerate((latest or {}).get("order", []))}
        ordered = sorted(items, key=lambda p: ranks.get(p["slug"], len(ranks)))
        # New batches always appear above older features.
        ordered.sort(key=lambda p: p.get("publishedAt", ""), reverse=True)
        drop = self.drop_card(latest) if latest else ""
        countries = {p["country"]: self.tax["countries"][p["country"]] for p in items if p.get("country")}
        cities = {p["city"]["en"]: p["city"] for p in items if p.get("city", {}).get("en")}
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
            return f'<button class="chip" type="button" {controls} {aria} aria-label="{esc(translation)}"><span lang="en">{label}</span>{"" if action else ico("down")}</button>'

        chips = (chip("all", "All", t("すべての作品","All photographs"), True)
                 + chip("destinations", "Destinations", t("国・都市","Destinations"))
                 + chip("subjects", "Subjects", t("被写体","Subjects"))
                 + chip("moods", "Moods", t("雰囲気","Moods"))
                 + chip("latest", "Latest", t("新着順","Latest"), True))
        nations = sorted(((code, self.l(v)) for code,v in countries.items()), key=lambda pair: pair[1])
        places = sorted(((code, self.l(v)) for code,v in cities.items()), key=lambda pair: pair[1])
        locations = (select("area", t("撮影地域","Region"), [("overseas",t("海外","Outside Japan")),("japan",t("日本国内","Japan"))])
                     + select("trip", t("旅行先の写真集","Travel album"), [(g["slug"],self.l(g["title"])) for g in self.groups.values() if g["kind"]=="trip" and any(p.get("trip")==g["slug"] for p in items)])
                     + select("country", t("国","Country"), nations) + select("city", t("都市","City"), places))
        all_tags = {tag: self.l(self.tax["tags"][tag]) for p in items for tag in p.get("tags", [])}
        all_tags.update({"custom:"+tag["en"]:self.l(tag) for p in items for tag in p.get("extraTags", [])})
        years = sorted({p["captureDate"][:4] for p in items if p.get("captureDate")}, reverse=True)
        advanced = (select("year", t("撮影年","Capture year"), [(y,y) for y in years])
                    + select("tag", t("タグ","Tag"), sorted(all_tags.items(), key=lambda v: v[1])))
        rule = t("同じ項目の選択はいずれかに一致。異なる項目はすべてに一致します。","Match any selection within a group and all selections across groups.")
        panels = (panel("destinations", t("撮影地域・国・都市","Region, country & city"), locations)
                  + panel("subjects", t("被写体","Subjects"), checks("cat", "categories", "categories")+f'<small>{rule}</small>')
                  + panel("moods", t("雰囲気","Moods"), checks("mood", "moods", "moods")+f'<small>{rule}</small>')
                  + panel("advanced", t("詳細フィルター","More filters"), advanced))
        sorts = "".join(f'<option value="{key}">{t(ja,en)}</option>' for key,ja,en in (
            ("new","追加日順","Recently added"),("date","撮影日順","Capture date"),("title","タイトル順","Title"),("featured","代表作品優先","Featured first")))
        search_label = t("作品・都市・雰囲気を検索…","Search photos, destinations, moods…")
        cols = [[], [], []]
        heights = [0,0,0]
        if drop:
            cols[0].append(drop)
            heights[0] = .78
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
        data = {"terms": {p["id"]:collection_names[p["id"]] for p in items}, "ids":[p["id"] for p in items],"homeOrder":[p["id"] for p in ordered] if home else [],
                "drop": bool(drop), "countries":countries,"categories":self.tax["categories"],"moods":self.tax["moods"],
                "tags":self.tax["tags"],"photos":[{k:v for k,v in p.items() if k not in ("variants","exif","focalPoint")} for p in items]}
        return f'''<section id="explorer" class="gallery-module wrap" data-home="{int(home)}" aria-label="{self.nav("gallery")}"><form id="filters" class="discovery" role="search" method="get">
<div class="search-row"><div class="search-field"><button type="submit" aria-label="{t("検索","Search")}">{ico("search")}</button><input type="search" name="q" autocomplete="off" enterkeyhint="search" placeholder="{search_label}" aria-label="{search_label}"></div>
<button class="icon-button" type="button" data-panel="advanced" aria-expanded="false" aria-controls="panel-advanced" aria-label="{t("詳細フィルター","More filters")}">{ico("filter")}</button></div>
<div class="chip-strip">{chips}</div>{panels}</form><div id="active-filters" class="active-row"></div>
<div class="gallery-toolbar" {"hidden" if home else ""}><div class="result-meta"><strong id="result-count" aria-live="polite">{self.number(items)}</strong><button type="button" id="reset-filters" class="plain" hidden>{t("すべて解除","Clear all")}</button></div><label>{t("並び替え","Sort by")} <select id="sort" name="sort">{sorts}</select></label></div>
<noscript><p>{t("絞り込みにはJavaScriptを有効にしてください。","Enable JavaScript to filter the gallery.")}</p></noscript><div class="mobile-drop"></div><div class="masonry" id="gallery-results">{cards}</div>
<div id="no-results" class="glass empty" {"" if not items else "hidden"}><h2>{t("該当する作品がありません","No photographs found")}</h2><p>{t("条件を減らすか、別のキーワードでお試しください。","Try a different keyword or remove a filter.")}</p><button class="button" type="button" data-clear>{t("絞り込みを解除","Clear filters")}</button></div>
<div class="load-wrap"><button class="button" type="button" id="load-more" hidden>{t("さらに表示","Show more")}</button></div><script type="application/json" id="explorer-data">{json_html(data)}</script></section>'''

    def home(self):
        t = self.t
        surprise = (f'<button class="button surprise" type="button" id="surprise" data-event="surprise_me" '
                    f'aria-label="{t("ランダムに作品を見る","Surprise me with a photograph")}" '
                    + ("" if self.photos else "disabled ") + f'>Surprise Me {ico("spark")}</button>')
        body = f'''<section class="home-hero wrap"><p class="kicker">Aurora Crystal Gallery</p><h1 lang="en">The World <span class="hero-line">Through <em>My Lens.</em></span></h1><p class="hero-sub">{t("写真で、世界とつながる。","Connecting with the world through photography.")}</p><div class="hero-actions"><a class="button primary" href="{self.href("gallery")}" aria-label="{t("ギャラリーを見る","Explore Gallery")}">Explore Gallery {ico("arrow")}</a>{surprise}</div></section>'''
        return self.shell(body + self.explorer(self.photos, True), BRAND, self.t(*DESC["home"]))

    def gallery(self):
        return self.shell(self.intro("Photo Archive", "Gallery", self.t("世界の瞬間を、好きな視点から。","Discover the world by place, subject and mood."))
                          + self.explorer(self.photos), self.nav("gallery"), self.t(*DESC["gallery"]))
    def card_link(self, route, title, subtitle, photo):
        thumb = self.image(photo, "(max-width:700px) 44vw, 350px") if photo else ""
        return (f'<a class="collection-card" href="{self.href(route)}">{thumb}<div class="card-copy">'
                f'<h3>{esc(title)}</h3><p>{esc(subtitle)}</p></div></a>')

    def section(self, title, content, anchor=""):
        ident = f' id="{esc(anchor)}"' if anchor else ""
        return f'<section class="wrap section"{ident}><h2 class="section-title">{esc(title)}</h2>{content}</section>'

    def featured_panel(self, photo, content, extra=""):
        img = self.image(photo, "(max-width:700px) 93vw, 525px", True) if photo else ""
        return (f'<div class="split-feature glass {extra}">' + (f'<div class="feature-image">{img}</div>' if img else "")
                + f'<div class="feature-copy">{content}</div></div>')

    def index_cards(self, groups):
        return '<div class="collection-cards">' + "".join(
            self.card_link(g["route"], g["title"]["en"],
                           (self.l(g["title"]) + " · " if self.lang == "ja" else "") + self.number(g["items"]), g["photo"])
            for g in groups if g["items"]) + "</div>"

    def collection(self):
        t = self.t
        sections = [("destinations","Destinations",t("国・都市","Countries & cities"),["country","city"]),
                    ("trips","Travel Albums",t("旅行先の写真集","Trip collections"),["trip"]),
                    ("subjects","Subjects",t("被写体","By subject"),["subject"]),
                    ("moods","Moods",t("雰囲気","By mood"),["mood"]),
                    ("editorial","Editorial",t("テーマ別の写真集","Editorial collections"),["editorial"])]
        body = self.intro("Curated Photo Collections","Collections",t("場所、被写体、世界観から写真の旅へ。","Find a collection by destination, subject or mood."))
        links, blocks = [], []
        for key,label,sub,kinds in sections:
            gs = [g for g in self.groups.values() if g["kind"] in kinds and g["items"]]
            if not gs:
                continue
            links.append(f'<a class="chip" href="#{key}" aria-label="{esc(sub)}">{label}</a>')
            if key == "destinations":
                contents = ""
                for country in (g for g in gs if g["kind"] == "country"):
                    cities = [g for g in gs if g["kind"] == "city" and g["country"] == country["country"]]
                    contents += f'<h3 class="country-label"><a href="{self.href(country["route"])}">{esc(self.l(country["title"]))} · {self.number(country["items"])} {ico("arrow")}</a></h3>'
                    contents += self.index_cards(cities or [country])
            else:
                contents = self.index_cards(gs)
            blocks.append(self.section(label + (f" · {sub}" if self.lang == "ja" else ""), contents, key))
        body += '<nav class="taxonomy-links wrap" aria-label="'+self.nav("collections")+'">'+"".join(links)+"</nav>"+"".join(blocks)
        return self.shell(body, self.nav("collections"), self.t(*DESC["collections"]))

    def group(self, g):
        t = self.t
        title = self.l(g["title"])
        types = {"trip":"Travel Album","city":"Destination","country":"Destination","editorial":"Editorial Collection","subject":"Subject","mood":"Mood"}
        subtitle = self.l(g.get("subtitle"))
        description = self.l(g["description"]) or t(f"「{title}」に分類された写真を集めました。",f"Explore the photographs in {title}.")
        country = self.l(self.tax["countries"].get(g.get("country")))
        crumb = self.crumb("collections",self.nav("collections"),country or title)
        intro = (f'<p class="kicker">{types[g["kind"]]}{(" · "+esc(g["country"])) if g.get("country") else ""}</p>'
                 f'<h1>{esc(g["title"]["en"])}</h1>' + (f'<p class="feature-sub">{esc(subtitle)}</p>' if subtitle else "")
                 + f'<p>{esc(description)}</p><p class="meta">{self.number(g["items"])}</p>')
        for s in self.stories:
            associated = self.destination(self.by_id[s["cover"]])
            if ((g["kind"]=="trip" and s.get("collection")==g.get("slug")) or
                (g["kind"]=="city" and associated and associated["route"] == g["route"])):
                intro += self.button(self.href("stories/"+s["slug"]),t("フォトストーリーを読む","Read the photo story"),"book")
        if g["kind"] == "country":
            cities = [v for v in self.groups.values() if v["kind"]=="city" and v.get("country")==g["country"] and v["items"]]
            if cities:
                intro += '<div class="tag-list">'+"".join(self.button(self.href(v["route"]),self.l(v["title"]),"pin") for v in cities)+"</div>"
        body = '<div class="wrap">'+crumb+self.featured_panel(g["photo"],intro)+'</div>'+self.explorer(g["items"])
        og = "share/"+g["photo"]["id"]+".jpg" if g["photo"] else "assets/brand/share.jpg"
        return self.shell(body,title,description,og,collection=True)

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
                links.append(f'<a class="icon-button" id="{"light" if zoom else "art"}-{direction}" href="{href}" rel="{direction}" aria-label="{name}">{ico(icon)}</a>')
            return links

        def controls(zoom):
            ar = arrows(zoom)
            if zoom:
                return "".join(ar)
            return (ar[0] if ar else "")+f'<a class="button" id="zoom-button" href="{self.base}{p["variants"][-1]["path"]}">{ico("zoom")}{t("拡大","Enlarge")}</a>'+(ar[1] if ar else "")

        date_label=t("カメラの記録日（EXIF）","Camera date (EXIF)") if p.get("captureDateBasis")=="exif" else t("撮影日","Capture date")
        facts = [(t("撮影地","Location"),loc),(date_label,p.get("captureDate"))]
        for key,ja,en in (("camera","カメラ","Camera"),("lens","レンズ","Lens"),("aperture","F値","Aperture"),("iso","ISO","ISO"),
                          ("shutter","シャッター","Shutter speed"),("focalLength","焦点距離","Focal length")):
            facts.append((t(ja,en),p.get("exif",{}).get(key)))
        facts_html = '<dl class="facts">'+"".join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k,v in facts if v)+"</dl>"
        tags = []
        for axis,param in (("categories","cat"),("moods","mood"),("tags","tag")):
            for k in p[axis]:
                tags.append((self.l(self.tax[axis][k]), {param:k}))
        for tag in p["extraTags"]:
            tags.append((self.l(tag),{"tag":"custom:"+tag["en"]}))
        tag_html = "".join(f'<a class="chip" href="{self.href("gallery")}?{esc(urlencode(query))}">{esc(label)}</a>' for label,query in tags)
        right = (f'<p class="kicker">{esc((p.get("city",{}).get("en") or "") + (" · "+p["country"] if p.get("country") else ""))}</p>'
                 f'<h1>{esc(title)}</h1><p class="local-title" lang="{self.other}">{esc(alt_title)}</p><p>{esc(desc)}</p>')
        if self.l(p.get("story")):
            right += f'<p>{esc(self.l(p["story"]))}</p>'
        if city:
            right += f'<a class="text-link" href="{self.href(city["route"])}">{ico("pin")}{esc(self.l(city["title"]))}</a>'
        trip = self.groups.get("collections/" + p.get("trip", ""))
        if trip:
            right += f'<p class="trip-label">{t("旅行先の写真集","Travel album")} · <a href="{self.href(trip["route"])}">{esc(self.l(trip["title"]))}</a></p>'
        right += f'<div class="tag-list">{tag_html}</div>{facts_html}<p class="meta">{t("作品ID","Photo ID")} · {p["id"]}</p>'
        if p.get("sample"):
            c=p.get("credit",{})
            right += f'<p>{self.samplelabel()} · <a href="{esc(c.get("url",""))}" target="_blank" rel="noopener noreferrer">{esc(c.get("name",""))}</a> · {esc(c.get("license",""))}</p>'
        right += ('<div class="button-row">'+self.share("share_click/"+p["id"])
                  +self.button(self.href("contact")+"?photo="+p["id"],t("写真の利用を相談","Enquire about image use"),"mail",False,"inquiry_click/photo")
                  +'</div><p id="share-status" class="share-status" role="status"></p>')
        img = self.image(p,"(max-width:700px) 93vw, (max-width:1200px) 58vw, 620px",True)
        href = self.base + p["variants"][-1]["path"]
        art = f'<div class="art-panel glass"><a class="art-image" id="open-light" href="{href}" aria-label="{t("写真を拡大","Enlarge photograph")}">{img}</a><div class="art-controls">{controls(False)}</div></div>'
        modal = f'''<dialog id="lightbox" aria-label="{t("拡大表示","Enlarged photograph")}"><div class="light-top"><span>{esc(title)}</span><button id="close-light" class="icon-button" autofocus aria-label="{t("閉じる","Close")}">{ico("close")}</button></div><img data-src="{href}" width="{p["width"]}" height="{p["height"]}" alt="{esc(self.l(p["alt"]))}"><div class="light-controls">{controls(True)}</div></dialog>'''
        body = f'<div class="wrap">{self.crumb("gallery",self.nav("gallery"),self.l(p.get("city")))}<div class="detail-grid">{art}<div class="detail-copy glass">{right}</div></div>{modal}</div>'
        def related_score(q):
            same_city = bool(p.get("city",{}).get("en") and q.get("city")==p.get("city") and q.get("country")==p.get("country"))
            return (4*same_city + 3*len(set(p["categories"]) & set(q["categories"]))
                    + 2*len(set(p["moods"]) & set(q["moods"])) + len(set(p["tags"]) & set(q["tags"])))
        related = sorted((q for q in self.photos if q["id"]!=p["id"]),key=related_score,reverse=True)[:3]
        if related:
            body += self.section(t("関連作品 · Related Works","Related Works"),'<div class="collection-cards">'+"".join(self.tile(q) for q in related)+"</div>")
        s = {"@type":"ImageObject","name":title,"description":desc,"identifier":p["id"],
             "contentUrl":(self.cfg["publicBaseUrl"] or self.base)+p["variants"][-1]["path"],
             "creator":{"@type":"Organization","name":BRAND}}
        if loc: s["contentLocation"]={"@type":"Place","name":loc}
        if p.get("captureDate") and p.get("captureDateBasis")!="exif": s["dateCreated"]=p["captureDate"]
        seo=p.get("seo",{})
        seo_title=self.l(seo.get("title")).removesuffix(" | "+BRAND).strip() or " · ".join(x for x in (title,self.l(p.get("city"))) if x)
        return self.shell(body, seo_title, self.l(seo.get("description")) or " — ".join(x for x in (loc,desc) if x),"share/"+p["id"]+".jpg",s,p)

    def stories_index(self):
        t = self.t
        desc=t("写真で読む、旅の記録。","Journeys told in photographs.")
        body=self.intro("Editorial Journal","Photo Stories",desc)
        for s in self.stories:
            route="stories/"+s["slug"]
            copy=(f'<p class="kicker">Photo Story</p><h2>{esc(self.l(s["title"]))}</h2><p>{esc(self.l(s["description"]))}</p>'
                  +self.button(self.href(route),t("記事を読む","Read the story"),"book"))
            body+='<div class="wrap section">'+self.featured_panel(self.by_id[s["cover"]],copy)+'</div>'
        if self.stories:
            article=self.stories[0]
            cards="".join(self.tile(self.by_id[v["photo"]]) for v in article["sections"] if v["photo"]!=article["cover"])
            if cards: body+=self.section(t("記事の作品 · Explore the Story","Explore the Story"),'<div class="collection-cards">'+cards+'</div>')
        else:
            body += '<p class="wrap empty">'+t("公開中の記事はありません。","There are no published stories yet.")+'</p>'
        og="share/story-"+self.stories[0]["slug"]+".jpg" if self.stories else "assets/brand/share.jpg"
        return self.shell(body, self.nav("stories"), desc, og)

    def story(self,s):
        t=self.t
        title,desc=self.l(s["title"]),self.l(s["description"])
        p=self.by_id[s["cover"]]
        route=self.href("photos/"+p["slug"])
        body=f'<div class="wrap">{self.crumb("stories","Photo Stories")}</div>'+self.intro("Photo Story · "+s["country"],s["heading"]["en"],title)
        body+=f'<article class="wrap story-body"><a class="story-hero-image" href="{route}">{self.image(p,"(max-width:700px) 93vw, 840px",True)}</a><div class="glass story-prose"><p class="story-intro">{esc(self.l(s["intro"]))}</p>'
        for section in s["sections"]:
            q=self.by_id[section["photo"]];url=self.href("photos/"+q["slug"])
            body+=f'<section><h2><a href="{url}">{esc(self.l(q["title"]))}</a></h2><p>{esc(self.l(section["text"]))}</p>'
            if p["id"]!=q["id"]:
                body+=f'<a class="story-hero-image" href="{url}">{self.image(q,"(max-width:700px) 86vw, 680px")}</a>'
            body += "</section>"
        city=self.groups.get("collections/"+s.get("collection","")) or self.destination(p)
        body+='<div class="button-row">'+(self.button(self.href(city["route"]),t("この写真集の全作品","View the full collection"),"pin") if city else "")+self.share("story_share")+'</div><p id="share-status" class="share-status" role="status"></p></div></article>'
        og="share/story-"+s["slug"]+".jpg"
        article={"@type":"Article","headline":title,"description":desc,"author":{"@type":"Organization","name":BRAND},"image":(self.cfg["publicBaseUrl"] or self.base)+og}
        return self.shell(body,title,desc,og,article)

    def about(self):
        t=self.t
        desc=t("Sony α7Cと歩く、旅と日常の写真ギャラリー。","Travel and everyday photography with a Sony α7C.")
        profile=t("水面に映る空、路地に差す光、動物がこちらを向く一瞬。旅先でも日常でも、そんな小さな出会いを写真に残すために、PHOTOMI GALLERYをつくりました。","A patch of sky reflected in water, light falling across a lane, an animal turning its head. Photomi Gallery is a place to keep these small encounters from journeys and everyday life.")
        image=f'<img class="profile-image" width="650" height="650" src="{self.base}assets/brand/photomi.webp" alt="{t("カメラを持つフォトみちゃんのブランド画像","Photomi brand portrait with a camera")}">'
        body=self.intro("The Photographer","About PHOTOMI",t("レンズ越しに見つける、世界のきらめき。","The world through my lens."))
        body+=f'<div class="wrap"><div class="split-feature glass"><div class="feature-image profile-image">{image}</div><div class="feature-copy"><p class="kicker">Photomi</p><h2>{desc}</h2><p>{profile}</p><div class="button-row">{self.instagram()}{self.button(self.href("work-with-me"),self.nav("work-with-me"),"brief",False,"work_click")}</div></div></div></div>'
        cover_photo=next((p for p in self.photos if p["featured"]),self.photos[0] if self.photos else None)
        cards=self.card_link("gallery","Gallery",self.number(self.photos),cover_photo)
        if self.stories:
            cards+=self.card_link("stories","Photo Stories",self.l(self.stories[0]["title"]),self.by_id[self.stories[0]["cover"]])
        body+=self.section("Explore my world",'<div class="collection-cards">'+cards+'</div>')
        return self.shell(body,self.nav("about"),desc)

    def work(self):
        t=self.t
        desc=t("写真で伝える、場所の魅力。","Photographs that give a place its own voice.")
        body=self.intro("Collaborations","Work with PHOTOMI",desc)
        selected=[p for p in self.photos if p["featured"]]
        cover_photo=next(iter(selected or self.photos),None)
        services=[
            ("Hotel & Tourism",t("ホテル・観光PR","Hotels & destination campaigns"),("nature","architecture","streets")),
            ("Brand Photography",t("商品・店舗・ブランド","Retail, interiors & brand imagery"),("architecture","food")),
            ("Photo Licensing",t("出版・Web・SNSへの写真提供","Image licensing for print, web and social"),()),
            ("Content Creation",t("SNSビジュアル・姉妹ブランドとの共同企画","Social visuals and sister-brand collaborations"),())]
        summary=t("観光・ホテルの撮影、ブランドとの企画、写真提供について、用途・掲載媒体・ご希望の時期を添えてご相談ください。","For destination shoots, brand collaborations and image licensing, tell us about the intended use, publication and timing.")
        email=self.cfg.get("contactEmail")
        cta=self.button("mailto:"+email,t("メールで企画を相談する","Email a project enquiry"),"mail",True,"inquiry_click/email") if email else self.button(self.href("contact"),self.nav("contact"),"mail",True,"inquiry_click/work")
        body+='<div class="wrap">'+self.featured_panel(cover_photo,'<h2>Let’s create something beautiful.</h2><p>'+summary+'</p><div class="button-row">'+cta+self.button(self.href("contact"),self.nav("contact"),"",False,"inquiry_click/work")+'</div>')+'</div>'
        cards=[]
        for name,blurb,categories in services:
            works=[p for p in self.photos if not categories or set(p["categories"]) & set(categories)]
            if not works: continue
            path=self.href("gallery")+("?"+urlencode([("cat",k) for k in categories]) if categories else "")
            cards.append(f'<article class="work-card"><h3>{name}</h3><p>{blurb}</p><a class="text-link" href="{esc(path)}">{t("作品を見る","View photographs")} {ico("arrow")}</a></article>')
        if cards: body+=self.section("Services",'<div class="service-grid">'+"".join(cards)+'</div>')
        if selected: body+=self.section("Selected Portfolio",'<div class="collection-cards">'+"".join(self.tile(p) for p in selected)+'</div>')
        return self.shell(body,self.nav("work-with-me"),self.t(*DESC["work-with-me"]))

    def contact(self):
        t=self.t
        if self.cfg.get("contactSubmitEndpoint") or self.cfg.get("contactFormUrl"):
            return self.form_contact()
        desc=t("撮影・写真提供・コラボレーションのご相談。","Photography, image licensing and collaborations.")
        email=self.cfg.get("contactEmail")
        body=self.intro("Let’s connect","Contact",desc)
        copy=t("ご希望の媒体、掲載期間、撮影場所や作品名を添えてご連絡ください。","Tell us about the intended media, usage period and location or photograph.")
        body+=f'<div class="wrap"><section class="contact-card glass prose"><p class="kicker">PHOTOMI GALLERY</p><h2>{t("お問い合わせ","Project enquiries")}</h2><p>{copy}</p><p id="contact-photo" hidden></p>'
        if email:
            body+=f'<div class="button-row"><a class="button primary" id="contact-mail" href="mailto:{esc(email)}" data-event="inquiry_click/email">{ico("mail")}{esc(email)}</a></div><p>{t("メールアプリで内容を入力してお送りください。","Your email app will open so you can compose and send your message.")}</p>'
        if self.cfg.get("instagramUrl"):
            body+='<div class="button-row">'+self.button(self.cfg["instagramUrl"],t("InstagramのDMで相談","Message on Instagram"),"instagram",False,"instagram_click")+'</div>'
        body+=self.button(self.href("privacy"),self.nav("privacy"))+'</section></div>'
        return self.shell(body,self.nav("contact"),self.t(*DESC["contact"]))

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
                t("仮展示とブランド素材", "Preview and brand artwork"),
                t(
                    "「仮展示」の写真は記載された外部撮影者の作品です。それぞれの出典・ライセンスが適用されます。お問い合わせいただける写真提供の対象はPHOTOMIのオリジナル作品です。ブランドのプロフィール画像は撮影作品とは区別して掲載しています。",
                    "Photographs marked Sample belong to the credited photographers and are subject to their respective licences. Licensing enquiries here concern original PHOTOMI work. The brand portrait is presented separately from photographic work.",
                ),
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
                    "言語設定をお使いのブラウザ内に保存します。Instagramや姉妹サイト、外部フォームには各サービスのポリシーが適用されます。",
                    "Your language preference is stored in this browser. Instagram, sister sites and external forms are governed by their respective policies.",
                ),
            ),
        ]
        body = (
            self.intro("Site Policy", "Privacy & Usage", self.nav("privacy"))
            + '<section class="wrap narrow glass prose">'
            + "".join(f'<h2 id="{anchor}">{a}</h2><p>{b}</p>' for anchor, (a,b) in zip(("copyright","samples","analytics","enquiries","preferences"), sections))
            + self.button(self.href("contact"), self.nav("contact"), "mail")
            + "</section>"
        )
        return self.shell(body, self.nav("privacy"), self.t(*DESC["privacy"]))
