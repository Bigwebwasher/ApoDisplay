"""Local offer catalogue. Only the dedicated worker contacts the shop."""

import io
import json
import os
import re
import sqlite3
import sys
import time
from tempfile import TemporaryFile
from contextlib import contextmanager, suppress
from datetime import datetime, timedelta
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
from zoneinfo import ZoneInfo
from PIL import Image

# The isolated systemd worker only imports local code from its installation.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import VERSION

HOST = "https://www.meineapotheke.de"
CDN = "https://image.live.productservice.production.curacado.cloud/api/images/"
ZONE = ZoneInfo("Europe/Berlin")


def shop_url(raw):
    match = re.fullmatch(
        r"https://(?:www\.)?meineapotheke\.de/shop/([a-z0-9-]{1,140})/?", raw.strip()
    )
    if not match:
        raise ValueError("Bitte die vollständige Shop-Adresse von meineapotheke.de eingeben.")
    return HOST + "/shop/" + match[1] + "/"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, limit):
    if not (url.startswith(HOST + "/shop/") or url.startswith(CDN)):
        raise ValueError("Unerwartete Quelle")
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(
        Request(url, headers={"User-Agent": f"ApoDisplay/{VERSION} (local offers)"}), timeout=12
    ) as res:
        data = res.read(limit + 1)
        if res.status != 200 or not data or len(data) > limit:
            raise ValueError("Unvollständige oder zu große Antwort")
        return data


class Page(HTMLParser):
    def __init__(self, url, read):
        super().__init__()
        self.links, self.blocks, self.totals = set(), [], set()
        self.ld = False
        self.feed(read(url, 4_000_000).decode("utf-8"))
        self.close()

    def handle_starttag(self, name, attrs):
        attr = dict(attrs)
        if name == "a" and attr.get("href"):
            self.links.add(urljoin(HOST, attr["href"]))
        if name == "script":
            self.ld = attr.get("type") == "application/ld+json"

    def handle_endtag(self, name):
        if name == "script":
            self.ld = False

    def handle_data(self, text):
        if self.ld:
            d = json.loads(text, parse_float=Decimal)
            if isinstance(d, dict) and d.get("@type") in ("Product", "CollectionPage"):
                self.blocks.append(d)
        m = re.fullmatch(r"\s*(\d+)\s+Produkte?\s+anzeigen\s*", text)
        if m:
            self.totals.add(int(m[1]))


def cents(v):
    if (
        type(v) not in (int, Decimal)
        or not 0 < v < 100000
        or abs(v * 100 - round(v * 100)) > Decimal("0.000001")
    ):
        raise ValueError("Ungültiger Preis")
    return round(v * 100)


def catalog(shop, read=fetch):
    shop = shop_url(shop)
    candidates = {
        u.rstrip("/") + "/"
        for u in Page(shop, read).links
        if re.fullmatch(re.escape(shop) + r"kategorie/\d+-monatsangebote/?", u)
    }
    if len(candidates) != 1:
        raise ValueError("Kategorie Monatsangebote nicht eindeutig gefunden")
    (category,) = candidates
    todo, seen, products = {1}, set(), {}
    total = seller = None
    while todo:
        n = min(todo)
        todo.remove(n)
        seen.add(n)
        page = Page(category + ("" if n == 1 else f"?page={n}"), read)
        for link in page.links:
            m = re.fullmatch(re.escape(category) + r"\?page=(\d+)", link)
            if m:
                k = int(m[1])
                if not 1 <= k <= 40:
                    raise ValueError("Ungültige Seitenzahl")
                if k not in seen:
                    todo.add(k)
        (block,) = page.blocks
        (count,) = page.totals
        if total is None:
            total, seller = count, block["isPartOf"]["name"]
        if (
            count != total
            or total > 300
            or block["name"] != "Monatsangebote"
            or block["isPartOf"]["url"].rstrip("/") + "/" != shop
            or block["isPartOf"]["name"] != seller
            or not seller
        ):
            raise ValueError("Shop oder Produktzahl inkonsistent")
        items = block["itemListElement"]
        if len(items) != block["mainEntity"]["numberOfItems"] or (total and not items):
            raise ValueError("Unvollständige Angebotsseite")
        for el in items:
            p = el["item"]
            (offer,) = p["offers"]
            sku, image, link = p["sku"], p["image"][0], p["url"]
            if (
                not re.fullmatch(r"\d{8}", sku)
                or not p["name"].strip()
                or not re.fullmatch(
                    re.escape(CDN) + r"[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|webp)", image, re.I
                )
                or not link.startswith(shop + "produkt/")
                or offer["seller"]["name"] != seller
                or offer["priceCurrency"] != "EUR"
                or p["@type"] != "Product"
            ):
                raise ValueError("Unvollständige Produktdaten")
            ref = offer.get("priceSpecification") or {}
            old = (
                cents(ref["price"])
                if ref.get("priceType", "").endswith("/StrikethroughPrice")
                and ref.get("priceCurrency") == "EUR"
                else None
            )
            row = (
                sku,
                p["name"],
                offer["eligibleQuantity"]["name"],
                cents(offer["price"]),
                old,
                offer["availability"].rsplit("/", 1)[-1],
                link,
                image,
            )
            if products.setdefault(sku, row) != row:
                raise ValueError("Widersprüchliche PZN")
    if len(products) != total or seen != set(range(1, max(seen) + 1)):
        raise ValueError("Angebote unvollständig")
    return seller, products


def photo(url, read=fetch):
    with Image.open(io.BytesIO(read(url, 3_000_000)), formats=["JPEG", "PNG", "WEBP"]) as img:
        if img.width * img.height > 10_000_000:
            raise ValueError("Bild zu groß")
        img.load()
        img.thumbnail((1200, 1200))
        out = io.BytesIO()
        img.convert("RGBA").save(out, "PNG")
        return out.getvalue()


def product_photo(row, read):
    sku, *_, link, thumbnail = row
    try:
        detail = Page(link, read)
        item = next(p for p in detail.blocks if p.get("sku") == sku and p.get("@type") == "Product")
        url = item["image"][0]
        if re.fullmatch(re.escape(CDN) + r"[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|webp)", url, re.I):
            return url, photo(url, read)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        StopIteration,
        IndexError,
        Image.DecompressionBombError,
    ):
        pass
    return thumbnail, photo(thumbnail, read)


def next_run(stamp):
    now = datetime.fromtimestamp(stamp, ZONE)
    run = now.replace(hour=3, minute=0, second=0, microsecond=0)
    if run <= now:
        run += timedelta(days=1)
    return int(run.timestamp())


def buffered(stamp):
    local = datetime.fromtimestamp(stamp, ZONE)
    return local.day == 1 and local.hour < 3


def expires(last):
    # The next local midnight at the end of the month can precede the 48 h limit.
    local = datetime.fromtimestamp(last, ZONE)
    next_month = (local.replace(day=28) + timedelta(days=4)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    return min(last + 48 * 3600, int(next_month.timestamp()))


def available(state, now):
    last = state["success"]
    return bool(
        last and not state["empty_since"] and last <= now < expires(last) and not buffered(last)
    )


def status(state, now, rows):
    if buffered(now):
        return "paused", "Monatswechsel · Abruf ab 03:00 Uhr"
    if state["empty_since"]:
        return "paused", "Shop meldet keine Angebote · Bestätigung steht aus"
    if not available(state, now):
        return "paused", "Kein aktueller Angebotsbestand"
    if state["error"]:
        return "warning", "Gespeicherte Angebote werden weiterhin angezeigt."
    return ("ok", "") if rows else ("empty", "")


@contextmanager
def database(root, *, write=False):
    db = sqlite3.connect(root / "angebote.sqlite", timeout=8 if write else 1)
    db.row_factory = sqlite3.Row
    try:
        with db:
            if write:
                db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    finally:
        db.close()


def initialize(root):
    with database(root, write=True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS source(
            id INTEGER PRIMARY KEY, shop TEXT, seller TEXT, success INTEGER, due INTEGER,
            error TEXT, running INTEGER, rev INTEGER, empty_since INTEGER NOT NULL DEFAULT 0)""")
        db.execute("INSERT OR IGNORE INTO source VALUES(1,'','',0,0,'',0,0,0)")
        db.execute("""CREATE TABLE IF NOT EXISTS offers(
            sku TEXT PRIMARY KEY, title TEXT, pack TEXT, price INTEGER, old INTEGER,
            stock TEXT, link TEXT, image_url TEXT, picture BLOB)""")
        db.execute("CREATE TABLE IF NOT EXISTS hidden(sku TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE IF NOT EXISTS slides(sku TEXT PRIMARY KEY, html TEXT NOT NULL)")
        db.execute("""CREATE TRIGGER IF NOT EXISTS remove_slide AFTER DELETE ON offers
                      BEGIN DELETE FROM slides WHERE sku=OLD.sku; END""")


def source(db):
    return db.execute("SELECT * FROM source").fetchone()


def change(root, action, value, rev):
    with database(root, write=True) as db:
        state = source(db)
        if state["rev"] != rev:
            raise ValueError("Liste wurde geändert. Bitte erneut prüfen.")
        if action == "delete":
            if not db.execute("DELETE FROM offers WHERE sku=?", (value,)).rowcount:
                raise ValueError("Angebot nicht mehr vorhanden.")
            db.execute("INSERT OR IGNORE INTO hidden VALUES(?)", (value,))
        elif action == "clear":
            db.execute("DELETE FROM offers")
            db.execute("DELETE FROM hidden")
            db.execute(
                "UPDATE source SET shop='',seller='',empty_since=0,success=0,due=0,error='',running=0"
            )
        elif action in ("sync", "unhide"):
            url = shop_url(value)
            if state["shop"] and state["shop"] != url:
                raise ValueError("Vor einem Shopwechsel die bisherige Quelle entfernen.")
            if action == "unhide":
                db.execute("DELETE FROM hidden")
            db.execute("UPDATE source SET shop=?,due=0,error='',running=?", (url, int(time.time())))
        else:
            raise ValueError("Ungültige Aktion")
        db.execute("UPDATE source SET rev=rev+1")
    if action in ("sync", "unhide"):
        (root / "angebote.request").touch()


def sync(root, read=fetch):
    now = int(time.time())
    with database(root, write=True) as db:
        state = source(db)
        shop = state["shop"]
        if not shop or state["due"] > now:
            return
        if buffered(now):
            db.execute("UPDATE source SET running=0,due=?", (next_run(now),))
            return
        db.execute("UPDATE source SET running=?,due=?", (now, now + 3600))
    try:
        import folien
        from storage import require_space

        seller, products = catalog(shop, read)
        with database(root) as db:
            hidden = {r[0] for r in db.execute("SELECT sku FROM hidden")}
        # Keep network I/O out of the write transaction and only one PNG in memory.
        with TemporaryFile(dir=root) as photos:
            loaded, slides = [], []
            for sku, row in products.items():
                if sku in hidden:
                    continue
                url, picture = product_photo(row, read)
                require_space(root, len(picture))
                photos.write(picture)
                loaded.append((*row[:-1], url, len(picture)))
                slides.append((sku, folien.generate(row, picture)))
            require_space(root, photos.tell())
            photos.seek(0)
            with database(root, write=True) as db:
                current = source(db)
                if (
                    current["shop"] != shop
                    or current["running"] != now
                    or current["rev"] != state["rev"]
                ):
                    if current["running"] == now:
                        db.execute("UPDATE source SET running=0,due=0")
                    return
                done = int(time.time())
                if not products:
                    first = current["empty_since"] or done
                    if done < first + 3600:
                        retry = first + 3600
                        if buffered(retry):
                            retry = next_run(retry)
                        db.execute(
                            """UPDATE source SET empty_since=?,due=?,running=0,
                                      error='',rev=rev+1""",
                            (first, retry),
                        )
                        return
                db.execute("DELETE FROM offers")
                db.executemany(
                    "INSERT INTO offers VALUES(?,?,?,?,?,?,?,?,?)",
                    ((*r[:-1], photos.read(r[-1])) for r in loaded),
                )
                db.executemany("INSERT INTO slides VALUES(?,?)", slides)
                if products:
                    db.executemany(
                        "DELETE FROM hidden WHERE sku=?",
                        [(key,) for key in hidden - products.keys()],
                    )
                db.execute(
                    """UPDATE source SET seller=?,success=?,due=?,running=0,
                              error='',empty_since=0,rev=rev+1""",
                    (seller, now, next_run(now)),
                )
        print(f"Abruf abgeschlossen. {len(loaded)} Angebote mit Bildern.")
    except Exception as exc:
        print(f"Abruf fehlgeschlagen: {type(exc).__name__} {str(exc)[:160]}", flush=True)
        stamp = datetime.now(ZONE).strftime("%d.%m.%Y %H:%M")
        with suppress(OSError):
            (root / "offers-error.log").write_text(
                f"{stamp} Monatsangebote · Abruf fehlgeschlagen ({type(exc).__name__})"
            )
        with database(root, write=True) as db:
            retry = min(int(time.time()) + 3600, next_run(now))
            if buffered(retry):
                retry = next_run(retry)
            db.execute(
                """UPDATE source SET running=0,due=?,error='Abruf fehlgeschlagen.'
                          WHERE running=? AND shop=?""",
                (retry, now, shop),
            )


if __name__ == "__main__":
    root = Path(os.environ["APO_DATA"])
    (root / "angebote.request").unlink(missing_ok=True)
    if (root / "angebote.sqlite").is_file():
        sync(root)


def register(app, root):
    from flask import abort, flash, redirect, render_template, request, Response

    def when(stamp):
        return (
            datetime.fromtimestamp(stamp, ZONE).strftime("%d.%m.%Y · %H:%M Uhr") if stamp else "–"
        )

    @app.route("/angebote", methods=["GET", "POST"])
    def offers():
        if request.method == "POST":
            action = request.form["action"]
            try:
                change(
                    root, action, request.form.get("value", ""), request.form.get("rev", type=int)
                )
            except ValueError as exc:
                flash(str(exc))
            except (OSError, sqlite3.Error):
                app.logger.exception("Angebotsverwaltung")
                flash("Aktion fehlgeschlagen. Bitte den Stand prüfen.")
            return redirect("/angebote")
        with database(root) as db:
            state = source(db)
            rows = db.execute(
                "SELECT sku,title,pack,price,old,stock,link,sku IN (SELECT sku FROM slides) AS ready FROM offers ORDER BY rowid"
            ).fetchall()
            hidden = db.execute("SELECT count(*) FROM hidden").fetchone()[0]
        now = int(time.time())
        level, message = status(state, now, rows)
        # A queued request gets one minute to start, a running worker up to ten.
        busy = state["running"] and 0 <= now - state["running"] < (600 if state["due"] else 60)
        if state["running"] and not busy:
            level, message = "warning", "Abruf nicht abgeschlossen. Bitte erneut versuchen oder Dienst prüfen."
        return render_template(
            "admin.html",
            angebote=True,
            feed=state,
            products=rows,
            busy=busy,
            hidden_count=hidden,
            when=when,
            level=level,
            message=message,
            waiting=buffered(now),
        )

    @app.get("/angebote/bild/<sku>")
    def offer_image(sku):
        with database(root) as db:
            row = db.execute("SELECT picture FROM offers WHERE sku=?", (sku,)).fetchone()
        if not row:
            abort(404)
        return Response(row[0], mimetype="image/png")

    @app.get("/angebote/folie/<sku>")
    def offer_slide(sku):
        with database(root) as db:
            row = db.execute("SELECT html FROM slides WHERE sku=?", (sku,)).fetchone()
        if not row:
            abort(404)
        return Response(row[0], mimetype="text/html")
