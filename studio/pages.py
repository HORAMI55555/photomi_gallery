"""Bilingual, crawlable HTML. All paths are relative to the Pages project root."""

from html import escape
from urllib.parse import quote, urlencode
import json

BRAND = "PHOTOMI GALLERY"
LANGS = ("ja", "en")
NAV = {
    "home": ("ホーム", "Home"),
    "gallery": ("ギャラリー", "Gallery"),
    "collections": ("写真集", "Collections"),
    "about": ("プロフィール", "About"),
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
        v = [self.l(p.get("place")), self.l(p.get("city")), country]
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
        return (f'<img class="wordmark" src="{self.base}assets/brand/wordmark.webp" '
                'width="332" height="74" alt="PHOTOMI GALLERY">')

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
            ig = self.external_link(code + "InstagramUrl", "Instagram", "sister_click/" + code, "instagram")
            if site or ig:
                brands.append(f'<div class="sister-pair" role="group" aria-label="{name}">{site or esc(name)}{ig}</div>')
        return "".join(brands)

    def header(self):
        links = []
        for k in ("gallery", "collections", "about", "work-with-me", "contact"):
            active = self.key == k or (k == "gallery" and self.key == "photos")
            current = ' aria-current="page"' if active else ""
            links.append(f'<a href="{self.href(k)}"{current}>{self.nav(k)}</a>')
        return f"""<a class="skip" href="#main">{self.t('本文へ移動','Skip to content')}</a>
<header class="head"><div class="head-inner">
<a class="brand" href="{self.href()}" aria-label="PHOTOMI GALLERY {self.nav('home')}">{self.mark()}</a>
<div class="head-tools"><a class="lang" id="language" href="{self.href(self.route,self.other)}" hreflang="{self.other}" lang="{self.other}" aria-label="{self.t('Switch to English','日本語に切り替え')}">{ico('globe')}<span>{self.t('EN','JP')}</span></a>
<button class="hamburger icon-button" type="button" id="menu-trigger" aria-expanded="false" aria-controls="main-menu" aria-label="{self.t('メニュー','Menu')}">{ico('menu')}</button></div>
<nav class="head-nav" id="main-menu" aria-label="{self.t('メインメニュー','Main navigation')}">{''.join(links)}{self.instagram()}</nav>
</div></header>"""

    def footer(self):
        sisters = self.sister_links()
        return f"""<footer><div class="wrap footer-grid">
<a href="{self.href()}" class="brand footmark">{self.mark()}</a>
<nav aria-label="{self.t('フッターメニュー','Footer navigation')}">
<a href="{self.href('contact')}">{self.nav('contact')}</a><a href="{self.href('privacy')}">{self.t('プライバシー','Privacy')}</a>
<a href="{self.href('privacy')}#copyright">{self.t('写真利用条件','Image usage')}</a>{self.instagram()}</nav></div>
<div class="wrap foot-lower">{('<div class="sisters"><h2>'+self.t('姉妹ブランド','Sister Brands')+'</h2>'+sisters+'</div>') if sisters else ''}<small>© PHOTOMI GALLERY</small></div></footer>"""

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
        other = self.href(self.route, self.other)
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
                if self.key in ("gallery", "collections")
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
        return f"""<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#d9e4fa"><meta name="referrer" content="strict-origin-when-cross-origin"><title>{esc(doc_title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{esc(canon)}">{hreflangs}<link rel="alternate" hreflang="x-default" href="{esc(default)}"><meta property="og:type" content="website"><meta property="og:site_name" content="{BRAND}"><meta property="og:locale" content="{self.t('ja_JP','en_US')}">{meta_extra}<meta property="og:title" content="{esc(doc_title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="{esc((base or self.base)+og)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(title)} · {BRAND}"><meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/png" href="{assets}brand/icon-32.png"><link rel="apple-touch-icon" href="{assets}brand/icon-180.png"><link rel="preload" href="{assets}fonts/cormorant.ttf" as="font" type="font/ttf" crossorigin><link rel="stylesheet" href="{assets}style.css"><script type="application/ld+json">{json_html(structured)}</script><script type="application/json" id="page-config">{json_html(cfg)}</script><script src="{assets}site.js" defer></script>{f'<script src="{assets}gallery.js" defer></script>' if self.key=='gallery' else ''}</head><body data-base="{self.base}" data-page="{self.key}">{self.header()}<main id="main">{body}</main>{self.footer()}</body></html>"""

    def intro(self, eyebrow, title, copy=""):
        return (
            f'<div class="intro wrap"><div class="kicker">{esc(eyebrow)}</div><h1>{esc(title)}</h1>'
            + (f"<p>{esc(copy)}</p>" if copy else "")
            + "</div>"
        )

    def section_head(self, en, ja, path=None, label=None):
        local = (
            '<div class="local-title">' + esc(ja) + "</div>"
            if self.lang == "ja"
            else ""
        )
        return (
            f'<div class="section-head"><div>{local}<h2 lang="en">{esc(en)}</h2></div>'
            + (f'<a class="text-link" href="{path}">{esc(label)}{ico("arrow")}</a>' if path else "")
            + "</div>"
        )

    def card(self, p):
        label = self.samplelabel() + " · " if p.get("sample") else ""
        loc = self.loc(p)
        return f'<article class="photo-card"><a href="{self.href("photos/"+p["slug"])}"><div class="card-image">{self.image(p,"(max-width: 600px) 85vw, (max-width: 950px) 44vw, 31vw")}</div><h3>{esc(self.l(p["title"]))}</h3><p class="meta">{esc(label+loc).strip(" ·")}</p></a></article>'

    def empt(self):
        return (
            '<p class="empty-inline">'
            + self.t(
                "写真の公開を準備しています。",
                "Photographs are being prepared for this selection.",
            )
            + "</p>"
        )

    def collections_grid(self, homepage=False):
        cards = []
        for c in self.collections:
            ls = members(c, self.photos)
            if homepage and not ls:
                continue
            p = cover(c, ls)
            vis = (
                self.image(p, "(max-width: 480px) 32vw, (max-width: 1280px) 28vw, 360px")
                if p
                else '<span class="empty-art">' + ico("book") + "</span>"
            )
            n = self.t(
                f"{len(ls)}作品",
                f"{len(ls)} " + ("photograph" if len(ls) == 1 else "photographs"),
            )
            caption = (esc(c["title"]["ja"]) + '<span class="collection-divider"> · </span>') if self.lang == "ja" else ""
            cards.append(
                f'<a class="collection-card" href="{self.href("collections/"+c["slug"])}"><div class="collection-img">{vis}</div><div class="collection-cap"><div><h3 lang="en">{esc(c["title"]["en"])}</h3><p>{caption}<span class="collection-count">{esc(n)}</span></p></div></div></a>'
            )
        return '<div class="collection-grid">' + ("".join(cards[:3] if homepage else cards) or self.empt()) + "</div>"

    def slide(self, p, first=False):
        title = self.l(p["title"])
        # The second line repeats neither language nor title on the English page.
        secondary = p["title"].get("en", "") if self.lang == "ja" else self.loc(p)
        subtitle = f'<span class="caption-sub" lang="en">{esc(secondary)}</span>' if secondary and secondary != title else ""
        credit = p.get("credit", {})
        credit_line = ""
        if p.get("sample"):
            credit_line = (f'<a class="slide-credit" target="_blank" rel="noopener noreferrer" href="{esc(credit["url"])}">'
                           f'{self.samplelabel()} · {esc(credit["name"])}</a>')
        return (f'<a class="hero-image" href="{self.href("photos/"+p["slug"])}">'
                + self.image(p, "(max-width: 680px) 92vw, (max-width: 1280px) 84vw, 1080px", first)
                + f'<span class="slide-caption"><span class="caption-cat" lang="en">Featured Work</span>'
                  f'<span class="caption-title">{esc(title)}</span>{subtitle}</span></a>{credit_line}')

    def featured(self, slides):
        if not slides:
            return (f'<div class="brand-mount"><img src="{self.base}assets/brand/photomi.webp" width="650" height="650" alt="">'
                    f'<p>{self.t("最初の作品を準備しています。","The first photographs are being prepared.")}</p></div>')
        controls = dots = ""
        if len(slides) > 1:
            controls = (f'<div class="slide-controls"><button type="button" data-slide-dir="-1" aria-label="{self.t("前の写真","Previous photograph")}">{ico("chev-l")}</button>'
                        f'<span class="counter" aria-hidden="true"><b id="slide-num">01</b> / {len(slides):02}</span>'
                        f'<button type="button" data-slide-dir="1" aria-label="{self.t("次の写真","Next photograph")}">{ico("chev-r")}</button></div>')
            buttons = []
            for i, p in enumerate(slides):
                label = self.t(f'{i + 1}枚目', f'Photograph {i + 1}') + ' · ' + self.l(p["title"])
                buttons.append(f'<button type="button" data-slide-index="{i}" aria-label="{esc(label)}" aria-current="{str(i == 0).lower()}"></button>')
            dots = f'<div class="slide-dots" role="group" aria-label="{self.t("代表写真を選ぶ","Choose a featured photograph")}">{"".join(buttons)}</div>'
        templates = "".join(f'<template data-slide>{self.slide(p)}</template>' for p in slides[1:])
        return (f'<div class="photo-mount"><div id="slide-content" aria-live="polite" aria-atomic="true">{self.slide(slides[0], True)}</div>{controls}{templates}</div>{dots}')

    def home(self):
        t = self.t
        selected = [p for p in self.photos if p.get("featured")]
        slides = (selected or self.photos)[:6]
        hero = f"""<section class="hero wrap"><div class="hero-type">
<p class="kicker" lang="en">Travel &amp; nature photography</p>
<h1 lang="en">The world<br>through <em>my lens.</em></h1>
<p class="hero-tag">{t('レンズ越しに見つける、世界のきらめき。','Landscapes, wildlife and the light in between.')}</p>
<div class="actions">{self.button(self.href('gallery'),t('ギャラリーを見る','Explore the gallery'),'grid',True)}
{self.button(self.href('work-with-me'),t('お仕事のご相談','Work with me'),'brief')}</div></div>
<div class="hero-mat" role="region" aria-label="{t('代表写真','Featured photographs')}">{self.featured(slides)}</div></section>"""
        collections = (f'<section class="wrap home-section">{self.section_head("Collections","テーマ別の写真集",self.href("collections"),t("写真集一覧","All collections"))}'
                       f'{self.collections_grid(homepage=True)}</section>')
        cards = []
        for p in selected[:2]:
            caption = self.l(p["title"])
            cards.append(f'<a class="selected-photo" href="{self.href("photos/"+p["slug"])}">'
                         + self.image(p, "(max-width: 680px) 44vw, (max-width: 1280px) 42vw, 530px")
                         + f'<span>{esc(caption)}</span></a>')
        # The archive's default sort is newest; the sorting link also works without script.
        works = (f'<section class="wrap home-section home-selected">{self.section_head("Selected Works","代表作品",self.href("gallery"),t("作品一覧","All photographs"))}'
                 f'{self.sample_note()}<div class="selected-grid">{"".join(cards) or self.empt()}</div></section>')
        about = f"""<section class="wrap author-strip"><a class="portrait-link" href="{self.href('about')}" aria-label="{self.nav('about')}"><img width="88" height="88" alt="" src="{self.base}assets/brand/photomi.webp"></a>
<div><h2>{t('フォトみちゃんについて','About Photomi')}</h2><p>{t('Sony α7Cと歩く、旅と日常の写真ギャラリー。','Travel and everyday photographs, made with the Sony α7C.')}</p></div>
{self.button(self.href('about'),self.nav('about'))}</section>"""
        return self.shell(hero + collections + works + about + self.collab(), BRAND, t(*DESC["home"]))

    def sample_note(self):
        return (
            (
                '<p class="sample-note">'
                + self.t(
                    "仮展示には外部撮影者の写真を使用しています。各作品に出典を掲載しています。",
                    "This preview uses credited photographs by other photographers. Each photograph links to its source.",
                )
                + "</p>"
            )
            if self.sample
            else ""
        )

    def collab(self):
        return f'<section class="collab wrap"><div class="collab-inner"><div><div class="kicker">Work with Photomi</div><h2>{self.t("写真で伝える、場所の魅力。","Tell a place’s story in photographs.")}</h2><p>{self.t("観光・ホテルの撮影、ブランドとの企画、写真提供のご相談はこちらから。","Explore travel and hospitality photography, editorial licensing and brand collaborations.")}</p></div>{self.button(self.href("work-with-me"),self.nav("work-with-me"),"brief",True)}</div></section>'

    def gallery(self):
        t = self.t
        tax = self.tax
        any_ = t("すべて", "All")
        known_countries = {p.get("country") for p in self.photos}
        cities = {
            self.l(p.get("city")): (p["city"]["en"], p.get("country", ""))
            for p in self.photos
            if self.l(p.get("city"))
        }
        years = sorted(
            {p["captureDate"][:4] for p in self.photos if p.get("captureDate")},
            reverse=True,
        )

        def select(name, label, opts):
            return (
                "<label>"
                + label
                + f'<select name="{name}">'
                + "".join(
                    f'<option value="{esc(k)}">{esc(v)}</option>' for k, v in opts
                )
                + "</select></label>"
            )

        country = [("", any_)] + sorted(
            [
                (k, self.l(v))
                for k, v in tax["countries"].items()
                if k in known_countries
            ],
            key=lambda x: x[1],
        )
        city = [("", any_)] + [(v[0], k) for k, v in sorted(cities.items())]
        tags = {
            k: self.l(v)
            for k, v in tax["tags"].items()
            if any(k in p["tags"] for p in self.photos)
        }
        for p in self.photos:
            for tag in p.get("extraTags", []):
                tags["custom:" + tag["en"]] = self.l(tag)
        filters = (
            select(
                "area",
                t("撮影地域", "Region"),
                [
                    ("", any_),
                    ("world", t("海外", "International")),
                    ("japan", t("日本国内", "Japan")),
                ],
            )
            + select("country", t("国・地域", "Country"), country)
            + select("city", t("都市", "City"), city)
            + select(
                "year",
                t("撮影年", "Capture year"),
                [("", any_)] + [(y, y) for y in years],
            )
            + select(
                "tag",
                t("タグ", "Tag"),
                [("", any_)] + sorted(tags.items(), key=lambda i: i[1]),
            )
        )
        cats = "".join(
            f'<label class="check-chip"><input type="checkbox" name="cat" value="{k}"><span>{esc(self.l(v))}</span></label>'
            for k, v in tax["categories"].items()
        )
        sorts = select(
            "sort",
            t("並び替え", "Sort by"),
            [
                ("new", t("投稿順", "Newest posts")),
                ("date", t("撮影日順", "Capture date")),
                ("title", t("タイトル順", "Title")),
                ("featured", t("代表作品優先", "Featured first")),
            ],
        )
        count = t(f"{len(self.photos)}作品", f"{len(self.photos)} photographs")
        cards = "".join(self.card(p) for p in self.photos[:24])
        body = (
            self.intro(
                "Photo archive", t("ギャラリー", "Gallery"), self.t(*DESC["gallery"])
            )
            + f"""<div class="wrap gallery-page"><form id="filters" role="search" method="get"><label class="search-field">{ico('search')}<span class="sr">{t('キーワード検索','Search keywords')}</span><input type="search" name="q" placeholder="{t('作品名、街、動物、雪…','Title, city, animal, snow…')}"><button class="button primary" type="submit">{t('検索','Search')}</button></label><fieldset class="cat-field"><legend>{t('カテゴリー（複数選択可）','Categories (select any)')}</legend><div class="chips">{cats}</div></fieldset><div class="filter-grid">{filters}</div></form><div class="active-row" id="active-filters"></div><div class="gallery-toolbar"><div><strong id="result-count" aria-live="polite">{count}</strong><button class="plain" id="reset-filters" type="button" hidden>{t('すべて解除','Clear all')}</button></div>{sorts}</div>{self.sample_note()}<noscript><p>{t('検索・絞り込みにはJavaScriptを有効にしてください。','Enable JavaScript to search and filter.')}</p></noscript><div id="gallery-results" class="masonry">{cards}</div><div id="no-results" class="empty" {'' if not self.photos else 'hidden'}><h2>{t('該当する作品がありません','No photographs found')}</h2><p>{t('条件を減らすか、別のキーワードで探してみてください。','Try fewer filters or a different keyword.')}</p><button data-clear class="button secondary">{t('絞り込みを解除','Clear filters')}</button></div><div class="load-wrap"><button id="load-more" class="button secondary" {'hidden' if len(self.photos)<=24 else ''}>{t('さらに24件表示','Show 24 more')}</button></div></div>"""
        )
        return self.shell(body, self.nav("gallery"), self.t(*DESC["gallery"]))

    def collection(self, c=None):
        if c:
            ls = members(c, self.photos)
            p = cover(c, ls)
            body = (
                self.intro(
                    "Photomi collections", self.l(c["title"]), self.l(c["description"])
                )
                + '<section class="section compact wrap">'
                + self.button(self.href("collections"), self.nav("collections"), "book")
                + self.sample_note()
                + '<div class="masonry">'
                + ("".join(self.card(p) for p in ls) or self.empt())
                + "</div></section>"
            )
            return self.shell(
                body,
                self.l(c["title"]),
                self.l(c["description"]),
                f'share/{p["id"]}.jpg' if p else "assets/brand/share.jpg",
                collection=True,
            )
        return self.shell(
            self.intro(
                "The collections", self.nav("collections"), self.t(*DESC["collections"])
            )
            + '<section class="section compact wrap">'
            + self.sample_note()
            + self.collections_grid()
            + "</section>",
            self.nav("collections"),
            self.t(*DESC["collections"]),
        )

    def detail(self, p):
        t = self.t
        title = self.l(p["title"])
        desc = self.l(p["description"])
        loc = self.loc(p)
        ps = self.photos
        i = ps.index(p)
        sl = self.href("photos/" + p["slug"])
        credit = p.get("credit", {})
        is_sample = p.get("sample")
        cat = " · ".join(self.l(self.tax["categories"][k]) for k in p["categories"])
        pid = esc(p["id"])
        related = sorted(
            (x for x in ps if x["id"] != p["id"]),
            key=lambda x: len(set(x["categories"]).intersection(p["categories"])) * 3
            + len(set(x["tags"]).intersection(p["tags"]))
            + (1 if p.get("country") and p.get("country") == x.get("country") else 0),
            reverse=True,
        )
        info = [
            (t("撮影地", "Location"), loc),
            (t("撮影日", "Capture date"), p.get("captureDate", "")),
        ]
        ex = p.get("exif", {})
        info.extend(
            (t(j, e), ex.get(k, ""))
            for k, j, e in [
                ("camera", "カメラ", "Camera"),
                ("lens", "レンズ", "Lens"),
                ("aperture", "F値", "Aperture"),
                ("iso", "ISO", "ISO"),
                ("shutter", "シャッター", "Shutter speed"),
                ("focalLength", "焦点距離", "Focal length"),
            ]
        )
        info = [(a, b) for a, b in info if b]
        facts = (
            '<dl class="facts">'
            + "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in info)
            + "</dl>"
            if info
            else ""
        )
        story = self.l(p.get("story"))
        rights = (
            f'<p class="sample-note">{t("仮展示用の写真", "Sample photograph")} · <a href="{esc(credit.get("url",""))}" target="_blank" rel="noopener noreferrer">{esc(credit.get("name",""))}</a> · {esc(credit.get("license",""))}</p>'
            if is_sample
            else f'<p class="meta">© {BRAND} · <a href="{self.href("privacy")}#copyright">{t("写真の利用条件","Image usage terms")}</a></p>'
        )
        actions = (
            '<button id="share" class="button secondary">'
            + ico("share")
            + t("この写真を共有", "Share photograph")
            + "</button>"
        )
        inquire = (
            self.button(
                self.href("contact") + "?photo=" + pid,
                t("この作品の利用を相談", "Enquire about this image"),
                "mail",
                True,
                "inquiry_click/photo",
            )
            if not is_sample
            else ""
        )
        tags = "".join(
            f'<a class="tag" href="{self.href("gallery")}?tag={quote(k)}">{esc(self.l(self.tax["tags"][k]))}</a>'
            for k in p["tags"]
        ) + "".join(
            f'<a class="tag" href="{self.href("gallery")}?tag={quote("custom:"+v["en"])}">{esc(self.l(v))}</a>'
            for v in p.get("extraTags", [])
        )
        controls = ""
        if len(ps) > 1:
            for shift, key, ja, en in [
                (-1, "prev", "前の写真", "Previous photograph"),
                (1, "next", "次の写真", "Next photograph"),
            ]:
                target = ps[(i + shift) % len(ps)]
                controls += f'<a class="icon-button" id="light-{key}" href="{self.href("photos/"+target["slug"])}?view=zoom" aria-label="{t(ja,en)}">{ico("chev-l" if shift<0 else "chev-r")}</a>'
        body = f"""<div class="wrap detail"><nav class="crumb"><a href="{self.href('gallery')}">{self.nav('gallery')}</a><span>/</span>{esc(title)}</nav><div class="detail-grid"><figure class="detail-img"><a id="open-light" href="{self.base}{p['variants'][-1]['path']}" aria-label="{t('写真を拡大','Enlarge photograph')}">{self.image(p,'(max-width:800px) 95vw, 61vw',True)}<span class="zoom-mark">{ico('zoom')}</span></a></figure><div class="detail-text"><p class="kicker">{esc(t('仮展示','Sample photograph') if is_sample else t('写真作品','Photograph'))}</p><h1>{esc(title)}</h1><p class="local-title">{esc(cat)}</p><p class="lede">{esc(desc)}</p>{facts}{('<h2>'+t('撮影エピソード','Behind the photograph')+'</h2><p>'+esc(story)+'</p>') if story else ''}<div class="chips">{tags}</div>{rights}<p class="meta">{t('作品ID','Photo ID')} · {pid}</p><div class="actions">{inquire}{actions}</div><p id="share-status" role="status"></p></div></div><dialog id="lightbox" aria-label="{t('写真の拡大表示','Enlarged photograph')}"><div class="light-top"><span>{esc(title)}</span><button class="icon-button" autofocus id="close-light" aria-label="{t('閉じる','Close')}">{ico('close')}</button></div><img data-src="{self.base}{p['variants'][-1]['path']}" alt="{esc(self.l(p['alt']))}" width="{p['width']}" height="{p['height']}"><div class="light-nav">{controls}</div></dialog></div>"""
        if related:
            body += (
                '<section class="section tonal"><div class="wrap">'
                + self.section_head("Related Photographs", "関連作品")
                + '<div class="work-grid">'
                + "".join(self.card(q) for q in related[:3])
                + "</div></div></section>"
            )
        s = {
            "@type": "ImageObject",
            "name": title,
            "description": desc,
            "contentUrl": (self.cfg["publicBaseUrl"] or self.base)
            + p["variants"][-1]["path"],
            "creator": {
                "@type": "Person" if is_sample else "Organization",
                "name": credit["name"] if is_sample else BRAND,
            },
        }
        if loc:
            s["contentLocation"] = {"@type": "Place", "name": loc}
        if p.get("captureDate"):
            s["dateCreated"] = p["captureDate"]
        city = self.l(p.get("city"))
        seo_title = f"{title} · {city}" if city else title
        seo_desc = f"{loc} — {desc}" if loc else desc
        return self.shell(body, seo_title, seo_desc, f'share/{p["id"]}.jpg', s, p)

    def about(self):
        t = self.t
        body = (
            self.intro(
                "Behind the lens",
                t("フォトみちゃんについて", "About Photomi"),
                t(
                    "旅と日常のあいだで、目に留まった光を。",
                    "Finding light in travel and everyday life.",
                ),
            )
            + f"""<section class="wrap bio"><img class="portrait" src="{self.base}assets/brand/photomi.webp" width="650" height="650" alt="{t('カメラを持つフォトみちゃんのブランドイメージ','Photomi brand portrait with a camera')}"><div><div class="kicker">Photomi Gallery</div><h2>{t('レンズ越しに見つける、世界のきらめき。','The world through my lens.')}</h2><p>{t('水面に映る空、路地に差す光、動物がこちらを向く一瞬。旅先でも日常でも、そんな小さな出会いを写真に残すために、PHOTOMI GALLERYをつくりました。','A patch of sky reflected in water, light falling across a lane, an animal turning its head. Photomi Gallery is a place to keep these small encounters from journeys and everyday life.')}</p><dl class="facts"><div><dt>{t('使用カメラ','Camera')}</dt><dd>Sony α7C</dd></div><div><dt>{t('サイトの言語','Site languages')}</dt><dd>{t('日本語・英語','Japanese & English')}</dd></div></dl><div class="actions bio-links">{self.button(self.href('gallery'),self.nav('gallery'),'grid')}{self.instagram()}</div></div></section><section class="wrap section narrow"><h2>{t('姉妹ブランド','Sister brands')}</h2><p>{t('映画をめぐるHORAMI CINEMA（ほらみちゃん）、旅を扱うTORAMI TRAVEL（とらみちゃん）、そして写真のPHOTOMI GALLERY（フォトみちゃん）。それぞれの視点で世界を見つめる姉妹ブランドです。','HORAMI CINEMA explores film, TORAMI TRAVEL explores travel, and PHOTOMI GALLERY looks at the world through photography. Each sister brand offers its own way of seeing.')}</p><div class="out-links">{self.sister_links()}</div></section>"""
        )
        return self.shell(body, self.nav("about"), self.t(*DESC["about"]))

    def work(self):
        t = self.t
        features = [
            (
                "Travel & hospitality",
                "旅・宿泊施設",
                "ホテル、リゾート、観光施設の空間と滞在体験を写真で伝える企画。",
                "Photographic stories about destinations, hotels, resorts and the experience of staying there.",
            ),
            (
                "Brand & editorial",
                "ブランド・店舗",
                "カフェ、店舗、商品の撮影や、ブランドの視点に合わせたSNS用ビジュアル。",
                "Café, retail and product photography, with visual stories for brand social channels.",
            ),
            (
                "Image licensing",
                "写真提供",
                "記事・Web・SNSへの写真提供。用途、掲載期間、地域、独占性を個別に相談。",
                "Image use for editorial, web and social. Discuss media, duration, territories and exclusivity.",
            ),
            (
                "Creative collaboration",
                "共同企画",
                "HORAMI CINEMA・TORAMI TRAVELと連携した旅、写真、映画の横断企画。",
                "Collaborative stories across travel, photography and film with TORAMI TRAVEL and HORAMI CINEMA.",
            ),
        ]
        sel = [p for p in self.photos if p.get("featured")][:12]
        body = (
            self.intro(
                "Work with Photomi",
                t("撮影・コラボレーション", "Work with me"),
                t(
                    "旅先の空気、空間の個性、ブランドの視点を写真で伝えるために。",
                    "Photographs that convey the atmosphere of a destination, a space or a brand.",
                ),
            )
            + f'<div class="wrap actions lead-actions">{self.button(self.href("contact"),t("企画を相談する","Discuss a project"),"mail",True,"inquiry_click/work")}{self.button("#selected",t("代表作品を見る","Selected portfolio"),"grid")}</div><section class="section wrap" id="selected">{self.section_head("Selected Portfolio","厳選ポートフォリオ")}{self.sample_note()}<div class="work-grid">'
            + ("".join(self.card(p) for p in sel) or self.empt())
            + '</div></section><section class="section tonal"><div class="wrap">'
            + self.section_head("Collaborations", "ご相談いただける企画")
            + '<div class="service-grid">'
            + "".join(
                f"<article><h3>{esc(t(j,e))}</h3><p>{esc(t(d,h))}</p></article>"
                for e, j, d, h in features
            )
            + "</div></div></section>"
        )
        steps = [
            t(
                "撮影場所・用途・希望時期を共有",
                "Share the location, intended use and timing",
            ),
            t(
                "企画内容・地域・言語・納品形式を確認",
                "Agree on the brief, location, language and format",
            ),
            t(
                "見積もりと写真の利用範囲に合意",
                "Confirm the estimate and usage rights",
            ),
            t(
                "撮影・納品後、合意した範囲で調整",
                "Shoot, deliver and make agreed revisions",
            ),
        ]
        body += (
            '<section class="section wrap narrow">'
            + self.section_head("Working Together", "ご相談の流れ")
            + '<ol class="steps">'
            + "".join("<li>" + s + "</li>" for s in steps)
            + "</ol>"
            + self.button(
                self.href("contact"),
                self.nav("contact"),
                "mail",
                True,
                "inquiry_click/work",
            )
            + "</section>"
        )
        return self.shell(body, self.nav("work-with-me"), self.t(*DESC["work-with-me"]))

    def contact(self):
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
            + '<section class="contact-box wrap narrow">'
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
                        "専用メールが設定されている場合、メールアプリから送信した内容を返信と相談対応に使用します。",
                        "When email is configured, information sent from your mail app is used to respond to and discuss your enquiry.",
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
            self.intro("Gallery policies", self.nav("privacy"))
            + '<section class="wrap narrow prose">'
            + "".join(f'<h2 id="{anchor}">{a}</h2><p>{b}</p>' for anchor, (a,b) in zip(("copyright","samples","analytics","enquiries","preferences"), sections))
            + self.button(self.href("contact"), self.nav("contact"), "mail")
            + "</section>"
        )
        return self.shell(body, self.nav("privacy"), self.t(*DESC["privacy"]))
