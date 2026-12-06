"""Private library and the explicit subset of fields allowed in a public work."""

from pathlib import Path
from datetime import date
import hashlib
import io
import json
import os
import re
import tempfile
from urllib.parse import urlsplit

from PIL import Image, ImageCms, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path(
    os.environ.get("PHOTOMI_PRIVATE_DIR", ROOT.parent / (ROOT.name + "-private"))
).resolve()
if PRIVATE == ROOT or ROOT in PRIVATE.parents:
    raise ValueError("Place the private library outside the project folder.")
DOCS = ROOT / "docs"
CATALOG = ROOT / "site/catalog/photos.json"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PHOTO_ID = re.compile(r"(?:ph-[a-f0-9]{12}|northern-img[0-9]{4})")
EXIF_FIELDS = ("camera", "lens", "aperture", "iso", "shutter", "focalLength")
PAIRS = ("title", "description", "alt", "city", "place", "story", "animal")
LANGS = ("ja", "en")


def read(path, fallback=None):
    return json.loads(path.read_text("utf-8")) if path.exists() else fallback


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        name = f.name
        f.write(json_text(obj).encode())
    os.replace(name, path)


def https(value):
    if not value:
        return ""
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.username
        or u.password
        or any(c.isspace() for c in value)
    ):
        raise ValueError("https:// で始まる公開用URLを指定してください。")
    return value


def validate_config(cfg):
    for field in (
        "publicBaseUrl",
        "instagramUrl",
        "horamiUrl",
        "toramiUrl",
        "horamiInstagramUrl",
        "toramiInstagramUrl",
        "contactFormUrl",
        "goatCounterEndpoint",
    ):
        https(cfg.get(field, ""))
    base = urlsplit(cfg["publicBaseUrl"])
    if (
        base.query
        or base.fragment
        or (cfg["publicBaseUrl"] and not cfg["publicBaseUrl"].endswith("/"))
    ):
        raise ValueError("公開URLの末尾を / にし、クエリや # を外してください。")
    endpoint = cfg["goatCounterEndpoint"]
    if endpoint and (
        not re.fullmatch(
            r"https://[a-z0-9][a-z0-9-]*\.goatcounter\.com/count", endpoint
        )
        or urlsplit(endpoint).hostname == "horami-cinema.goatcounter.com"
    ):
        raise ValueError(
            "PHOTOMI専用の https://サイトコード.goatcounter.com/count を入力してください。"
        )
    if cfg.get("contactSubmitEndpoint") and not re.fullmatch(
        r"https://formspree\.io/f/[a-zA-Z0-9]+", cfg["contactSubmitEndpoint"]
    ):
        raise ValueError("Formspreeの公開フォームURLを確認してください。")
    if cfg["contactEmail"] and not re.fullmatch(
        r"[^\s@?&#<>]+@[^\s@?&#<>]+\.[^\s@?&#<>]+", cfg["contactEmail"]
    ):
        raise ValueError("専用メールのアドレスを確認してください。")
    for key, values in cfg["campaignValues"].items():
        if (
            key not in ("utm_source", "utm_medium", "utm_campaign")
            or not isinstance(values, list)
            or not all(re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", v) for v in values)
        ):
            raise ValueError(
                "UTMには個人情報を含まない英数字の施策コードを登録してください。"
            )
    return cfg


def location_level(photo):
    for key in ("place", "city", "region"):
        if any((photo.get(key) or {}).values()):
            return key
    return "country" if photo.get("country") else "none"


def fresh():
    return dict(
        {k: {"ja": "", "en": ""} for k in PAIRS},
        country="",
        region={"ja": "", "en": ""},
        trip="", captureDateBasis="", seo={},
        captureDate="",
        publishedAt="",
        categories=[],
        moods=[],
        tags=[],
        extraTags=[],
        homeOrder=None,
        serviceTags=[],
        featured=False,
        status="draft",
        locationVisibility="country",
        focalPoint=[50, 50],
        exif={},
    )


def scrub(record, taxonomy):
    def pair(values):
        return {l: str(values.get(l, "")).strip()[:4500] for l in LANGS}

    r = fresh()
    for name in PAIRS:
        r[name] = pair(record.get(name) or {})
    for key in (
        "id",
        "slug",
        "status",
        "country",
        "captureDate",
        "publishedAt",
        "locationVisibility",
    ):
        r[key] = str(record.get(key, "")).strip()
    if (
        not PHOTO_ID.fullmatch(r["id"])
        or not SLUG.fullmatch(r["slug"])
        or len(r["slug"]) > 72
        or r["slug"].startswith("sample-")
    ):
        raise ValueError(
            "作品URLは半角小文字・数字・ハイフン（最大72文字）で指定してください。"
        )
    if r["status"] not in ("draft", "published") or r["locationVisibility"] not in (
        "none",
        "country",
        "region",
        "city",
        "place",
    ):
        raise ValueError("公開状態または撮影地の公開範囲を確認してください。")
    if r["country"] and r["country"] not in taxonomy["countries"]:
        raise ValueError("国・地域のコードを確認してください。")
    for key in ("tags", "categories", "moods"):
        values = record.get(key, [])
        if not isinstance(values, list) or any(v not in taxonomy[key] for v in values):
            raise ValueError("分類に未登録の値が含まれています。")
        r[key] = list(dict.fromkeys(values))
    r["region"] = pair(record.get("region") or {})
    r["trip"] = str(record.get("trip") or "")
    if r["trip"] and not SLUG.fullmatch(r["trip"]):
        raise ValueError("旅行先の写真集には英数字のスラッグを指定してください。")
    r["captureDateBasis"] = record.get("captureDateBasis") or ""
    if r["captureDateBasis"] not in ("", "exif", "confirmed"):
        raise ValueError("撮影日の根拠を確認してください。")
    r["seo"] = {key: pair(labels) for key, labels in (record.get("seo") or {}).items()
                if key in ("title", "description") and isinstance(labels, dict) and all(labels.get(l) for l in LANGS)}
    r["extraTags"] = [
        pair(x) for x in record.get("extraTags", []) if x.get("ja") or x.get("en")
    ]
    services = record.get("serviceTags") or []
    if not isinstance(services, list) or any(key not in taxonomy.get("services", {}) for key in services):
        raise ValueError("ポートフォリオの種別を確認してください。")
    r["serviceTags"] = list(dict.fromkeys(services))
    order = record.get("homeOrder")
    if order not in (None, ""):
        if isinstance(order, bool) or not str(order).isdigit() or int(order) < 1:
            raise ValueError("表示順には1以上の整数を指定してください。")
        r["homeOrder"] = int(order)
    r["featured"] = bool(record.get("featured"))
    r["exif"] = {
        k: str(v).strip()[:120]
        for k, v in (record.get("exif") or {}).items()
        if k in EXIF_FIELDS and str(v).strip()
    }
    focal = record.get("focalPoint", [50, 50])
    r["focalPoint"] = [max(0, min(100, int(focal[i]))) for i in range(2)]
    for key in ("captureDate", "publishedAt"):
        if r[key] and date.fromisoformat(r[key]).isoformat() != r[key]:
            raise ValueError("日付は YYYY-MM-DD で指定してください。")
    if r["status"] == "published":
        for key in ("title", "description", "alt"):
            if not all(r[key].values()):
                raise ValueError(
                    "公開には日英のタイトル・説明・代替テキストが必要です。"
                )
        for values in [r[k] for k in ("city", "place", "story", "animal")] + r[
            "extraTags"
        ]:
            if any(values.values()) and not all(values.values()):
                raise ValueError(
                    "任意項目も入力する場合は、日本語・英語の両方を入力してください。"
                )
        if not r["categories"]:
            raise ValueError("カテゴリーを1件以上選んでください。")
        if not r["publishedAt"]:
            r["publishedAt"] = date.today().isoformat()
    for key in ("variants", "width", "height", "digest"):
        if key in record:
            r[key] = record[key]
    return r


def public_record(r):
    p = {
        k: v
        for k, v in r.items()
        if k not in ("digest", "status", "locationVisibility")
    }
    level = r.get("locationVisibility", "country")
    if level != "place":
        p.pop("place", None)
    if level not in ("place", "city"):
        p.pop("city", None)
    if level not in ("region", "city", "place"):
        p.pop("region", None)
    if level == "none":
        p.pop("country", None)
    return p


def read_library():
    # The local library owns drafts, edits and withdrawals. Import only previously
    # unseen published IDs delivered by a repository update. Callers hold studio.lock.
    library_path = PRIVATE / "library.json"
    imported_path = PRIVATE / "imported-public-ids.json"
    local = read(library_path)
    seen = set(read(imported_path, [])) if local is not None else set()
    records = list(local or [])
    existing = {r["id"] for r in records}
    published = read(CATALOG) if CATALOG.is_file() else read(DOCS / "data/photos.json", [])
    public_by_id = {p["id"]: p for p in published}
    revision = read(ROOT / "config/editorial.json", {}).get("classificationRevision")
    revision_path = PRIVATE / "classification-revision.json"
    apply_review = revision and read(revision_path) != revision
    migrated = False
    for record in records:
        catalog = public_by_id.get(record["id"], {})
        if apply_review and catalog and record.get("status") == "published":
            # Apply the reviewed public classifications once, keeping local drafts and future edits.
            for key in ("serviceTags", "extraTags"):
                record[key] = catalog[key]
            migrated = True
        for key in ("homeOrder", "serviceTags"):
            if key not in record and key in catalog:
                record[key] = catalog[key]
                migrated = True
        if "trip" not in record and catalog.get("trip"):
            for key in ("trip", "region", "moods", "seo", "captureDateBasis"):
                if key in catalog:
                    record[key] = catalog[key]
            for key in ("tags", "categories", "extraTags"):
                for value in catalog.get(key, []):
                    if value not in record.setdefault(key, []):
                        record[key].append(value)
            # The previous LA batch used the travel album as its city. Apply the
            # verified location once, preserving an explicitly hidden location.
            legacy_city = (record.get("city") or {}).get("en", "")
            local_place = any((record.get("place") or {}).values())
            if (record.get("locationVisibility") in ("city", "place") and not local_place
                    and legacy_city == "Los Angeles" and catalog["trip"] == "los-angeles"):
                for key in ("city", "place"):
                    record[key] = catalog.get(key, {"ja":"", "en":""})
                record["locationVisibility"] = location_level(catalog)
            migrated = True
    imported = []
    added_to_seen = set()
    for public in published:
        key = public["id"]
        if public.get("sample") or key in seen:
            continue
        added_to_seen.add(key)
        if key in existing:
            continue
        if not PHOTO_ID.fullmatch(key):
            raise ValueError("公開カタログの作品IDを確認してください。")
        r = fresh()
        r.update(public, status="published", locationVisibility=location_level(public))
        for variant in r["variants"]:
            rel = variant["path"]
            if not re.fullmatch(r"media/" + re.escape(key) + r"(?:-[a-f0-9]{12})?/[0-9]{1,4}\.webp", rel):
                raise ValueError("公開画像のパスを確認してください。")
            dest = PRIVATE / rel
            if not dest.is_file():
                source = DOCS / rel
                content = source.read_bytes()
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                    tmp.write(content)
                os.replace(tmp.name, dest)
        existing.add(key)
        imported.append(r)
    if imported:
        records = imported + records
    if imported or migrated:
        save(library_path, records)
    if added_to_seen:
        save(imported_path, sorted(seen | added_to_seen))
    if apply_review:
        save(revision_path, revision)
    return records


def clean_image(im):
    oriented = ImageOps.exif_transpose(im)
    profile = oriented.info.get("icc_profile")
    if profile:
        try:
            oriented = ImageCms.profileToProfile(
                oriented,
                ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                ImageCms.createProfile("sRGB"),
                outputMode="RGB",
            )
        except (ValueError, OSError, ImageCms.PyCMSError):
            pass
    if "A" in oriented.getbands() or "transparency" in oriented.info:
        rgba = oriented.convert("RGBA")
        base = Image.new("RGBA", rgba.size, "white")
        base.alpha_composite(rgba)
        oriented = base
    rgb = oriented.convert("RGB")
    rgb.info.clear()
    return rgb


def variants(image, folder, identifier):
    result = []
    sizes = sorted({min(image.width, v) for v in (480, 800, 1280, 1920)})
    for width in sizes:
        height = max(1, round(image.height * width / image.width))
        rel = f"media/{identifier}/{width}.webp"
        out = folder / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        scaled = image.resize((width, height), Image.Resampling.LANCZOS)
        scaled.info.clear()
        scaled.save(out, "WEBP", quality=83, method=5)
        result.append({"w": width, "h": height, "path": rel})
    return result


def read_exposure(im):
    meta = im.getexif()
    child = meta.get_ifd(34665) if 34665 in meta else {}
    info = {**meta, **child}
    d = {}
    model = info.get(272)
    make = info.get(271)
    if model:
        d["camera"] = (
            " ".join([str(make), str(model)])
            if make and str(make).casefold() not in str(model).casefold()
            else str(model)
        )
    if info.get(42036):
        d["lens"] = str(info[42036])
    for tag, key, prefix, suffix in (
        (33437, "aperture", "f/", ""),
        (34855, "iso", "", ""),
        (37386, "focalLength", "", " mm"),
    ):
        if info.get(tag):
            try:
                d[key] = prefix + format(float(info[tag]), ".6g") + suffix
            except (ValueError, TypeError, OverflowError):
                pass
    if info.get(33434):
        try:
            v = info[33434]
            d["shutter"] = (
                str(v.numerator) + "/" + str(v.denominator) + " s"
                if getattr(v, "numerator", 0) == 1 and v.denominator > 1
                else f"{float(v):.5g} s"
            )
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    capture = ""
    raw = str(info.get(36867, ""))[:10].replace(":", "-")
    try:
        capture = date.fromisoformat(raw).isoformat()
    except ValueError:
        pass
    return d, capture
