"""Mac-only loopback editor. The public site is built to docs/ without this server."""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import mimetypes
from pathlib import Path
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
from urllib.parse import urlsplit, unquote
import webbrowser
import warnings
from datetime import datetime, timezone
from PIL import Image, UnidentifiedImageError
from model import (
    ROOT,
    PHOTO_ID,
    PRIVATE,
    DOCS,
    read,
    save,
    json_text,
    fresh,
    scrub,
    clean_image,
    read_exposure,
    variants,
    read_library,
    validate_config,
)
from build import generate, lock

ASSETS = Path(__file__).resolve().parent
MAX_FILE = 64 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 64_000_000
warnings.simplefilter("error", Image.DecompressionBombWarning)


def commit_records(records):
    location = PRIVATE / "library.json"
    if location.exists():
        backups = PRIVATE / "backups"
        backups.mkdir(exist_ok=True)
        suffix = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        shutil.copyfile(location, backups / ("library-" + suffix + ".json"))
        for old in sorted(backups.glob("library-*.json"))[:-30]:
            old.unlink()
    save(location, records)


def revision(r):
    return hashlib.sha256(json_text(r).encode()).hexdigest()


def public_for_studio(r):
    return {**r, "revision": revision(r)}


def import_image(binary, existing_id=None, expected=None):
    with Image.open(io.BytesIO(binary)) as source:
        if source.format not in ("JPEG", "PNG", "WEBP") or getattr(
            source, "is_animated", False
        ):
            raise ValueError(
                "JPEG・PNG・WebPの静止画を選んでください。RAWはMacで現像してください。"
            )
        exif, when = read_exposure(source)
        rgb = clean_image(source)
    h = hashlib.sha256(f"{rgb.width}x{rgb.height}:".encode())
    h.update(rgb.tobytes())
    digest = h.hexdigest()
    key = "ph-" + digest[:12]
    records = read_library()
    old = (
        next((r for r in records if r["id"] == existing_id), None)
        if existing_id
        else None
    )
    if existing_id and (not old or expected != revision(old)):
        raise ValueError("作品が変更されています。再読み込みしてください。")
    if any(
        r["id"] == key
        or r.get("digest") == digest
        or r["variants"][0]["path"].split("/")[1].endswith(digest[:12])
        for r in records
    ):
        raise ValueError("この画像はすでに登録されています。")
    r = dict(old) if old else {**fresh(), "id": key, "slug": "photo-" + digest[:12]}
    key = (old["id"] + "-" + digest[:12]) if old else key
    r.update(
        digest=digest, width=rgb.width, height=rgb.height, exif=exif, captureDate=when,
        captureDateBasis="exif" if when else ""
    )
    with tempfile.TemporaryDirectory(dir=PRIVATE) as temp:
        here = Path(temp)
        r["variants"] = variants(rgb, here, key)
        target = PRIVATE / "media" / key
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            os.replace(here / "media" / key, target)
        else:
            for new in (here / "media" / key).iterdir():
                os.replace(new, target / new.name)
    if old:
        records[records.index(old)] = r
    else:
        records.append(r)
    commit_records(records)
    return public_for_studio(r)


def update_record(data, delete=False):
    records = read_library()
    old = next((r for r in records if r["id"] == data.get("id")), None)
    if old is None:
        raise ValueError("作品が見つかりません。画面を再読み込みしてください。")
    if data.get("revision") != revision(old):
        raise ValueError(
            "別の画面から更新されました。画面を再読み込みして最新の内容を確認してください。"
        )
    idx = records.index(old)
    if delete:
        records.pop(idx)
        commit_records(records)
        return {"deleted": old["id"]}
    # Image pointers and the stable identifier are owned by the library.
    value = {**old, **{k: v for k, v in data.items() if k in fresh() or k == "slug"}}
    r = scrub(value, read(ROOT / "config/taxonomy.json"))
    if any(i != idx and item["slug"] == r["slug"] for i, item in enumerate(records)):
        raise ValueError("同じ作品URLがすでにあります。")
    if old.get("status") == "published" and old["slug"] != r["slug"]:
        raise ValueError("公開済み作品のURLは固定です。")
    if old.get("status") != "published" and r["status"] == "published":
        # Stable sort by post date retains newest-first order for same-day releases.
        records.pop(idx)
        records.insert(0, r)
    else:
        records[idx] = r
    commit_records(records)
    return public_for_studio(r)


def settings(data):
    current = read(ROOT / "config/site.json")
    version = data.pop("revision", None)
    if version != revision(current):
        raise ValueError("別の画面で設定が変わりました。再読み込みしてください。")
    for k in current:
        if k in data:
            current[k] = data[k]
    validate_config(current)
    save(ROOT / "config/site.json", current)
    return {"saved": True}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, code, data, kind="application/json; charset=utf-8"):
        if isinstance(data, (dict, list)):
            data = json.dumps(data, ensure_ascii=False).encode()
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") in (
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        )

    def file(self, base, relative):
        path = (base / relative).resolve()
        if not path.is_relative_to(base.resolve()) or any(
            k.startswith(".") or k == ".." for k in Path(relative).parts
        ):
            return self.reply(404, {"error": "Not found"})
        if path.is_dir():
            path = path / "index.html"
        if not path.is_file():
            return self.reply(
                404,
                (
                    (DOCS / "404.html").read_bytes()
                    if (DOCS / "404.html").exists()
                    else "404"
                ),
                "text/html; charset=utf-8",
            )
        return self.reply(
            200,
            path.read_bytes(),
            mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        )

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if not self.local():
            return self.reply(403, {"error": "Localhost only"})
        if path == "/studio" or (
            path != "/studio/"
            and not path.endswith("/")
            and (DOCS / path.lstrip("/")).is_dir()
        ):
            self.send_response(302)
            self.send_header(
                "Location",
                path
                + "/"
                + (
                    "?" + urlsplit(self.path).query if urlsplit(self.path).query else ""
                ),
            )
            self.end_headers()
            return
        if path == "/studio/":
            return self.file(ASSETS, "editor.html")
        if path in ("/studio/editor.js", "/studio/editor.css"):
            return self.file(ASSETS, path.split("/")[-1])
        if path == "/studio/api/state":
            with lock():
                rs = read_library()
                cfg = read(ROOT / "config/site.json")
                return self.reply(
                    200,
                    {
                        "records": [public_for_studio(r) for r in rs],
                        "taxonomy": read(ROOT / "config/taxonomy.json"),
                        "config": {**cfg, "revision": revision(cfg)},
                    },
                )
        if re.fullmatch(
            r"/studio/media/" + PHOTO_ID.pattern + r"(?:-[a-f0-9]{12})?/[0-9]{1,4}\.webp", path
        ):
            return self.file(PRIVATE, path.removeprefix("/studio/"))
        if path == "/studio/export.json":
            with lock():
                return self.reply(200, read_library())
        return self.file(DOCS, path.lstrip("/"))

    def do_POST(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin", "")
        path = urlsplit(self.path).path
        if (
            not self.local()
            or origin != "http://" + host
            or self.headers.get("X-Photomi-Studio") != "1"
        ):
            return self.reply(403, {"error": "このMacの編集画面から実行してください。"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 0 or size > (
                MAX_FILE
                if path == "/studio/api/import"
                or path.startswith("/studio/api/replace/")
                else 2 * 1024 * 1024
            ):
                return self.reply(
                    413, {"error": "画像は64 MB以下で書き出してください。"}
                )
            raw = self.rfile.read(size)
            with lock():
                if path == "/studio/api/import":
                    reply = import_image(raw)
                elif re.fullmatch(r"/studio/api/replace/" + PHOTO_ID.pattern, path):
                    reply = import_image(
                        raw, path.split("/")[-1], self.headers.get("X-Photomi-Revision")
                    )
                elif path == "/studio/api/build":
                    reply = generate()
                elif path == "/studio/api/save":
                    reply = update_record(json.loads(raw))
                elif path == "/studio/api/delete":
                    reply = update_record(json.loads(raw), True)
                elif path == "/studio/api/settings":
                    reply = settings(json.loads(raw))
                else:
                    return self.reply(404, {"error": "Not found"})
            return self.reply(200, reply)
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            OSError,
            UnidentifiedImageError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as e:
            return self.reply(
                400,
                {
                    "error": (
                        str(e)
                        if isinstance(e, ValueError)
                        else "ファイル形式、サイズ、入力内容、保存先の空き容量を確認してください。"
                    )
                },
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not DOCS.exists():
        with lock():
            generate()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{server.server_port}/studio/"
    print("Photomi Studio  " + url + "   終了：Control + C", flush=True)
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
