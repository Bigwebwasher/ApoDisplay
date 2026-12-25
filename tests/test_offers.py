"""Offline tests using generated product lists, prices and images."""

import json
import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import patch, Mock

from PIL import Image

import angebote as offers
from . import test_app

SHOP = offers.HOST + "/shop/test/"
CATEGORY = SHOP + "kategorie/1-monatsangebote/"


def timestamp(text):
    return int(datetime.fromisoformat(text).replace(tzinfo=offers.ZONE).timestamp())


class OffersTest(unittest.TestCase):
    post = test_app.DisplayTest.post

    def setUp(self):
        test_app.DisplayTest.setUp(self)
        self.root = Path(self.folder)
        self.clock = Mock()
        self.clock.time.return_value = timestamp("2026-12-31 03:00")
        self.enterContext(patch("angebote.time", self.clock))
        self.enterContext(patch("playlist.time", self.clock))
        data = BytesIO()
        Image.new("RGB", (80, 50), "green").save(data, "PNG")
        self.image = data.getvalue()
        self.count = 2
        self.change("sync", SHOP)
        self.refresh()
        self.post("/change/offers", action="toggle")

    def read(self, url, limit):
        if url == SHOP:
            return f'<a href="{CATEGORY}"></a>'.encode()
        if url.startswith(offers.CDN):
            return self.image
        if "/produkt/" in url:
            return b""
        self.assertEqual(url, CATEGORY)
        items = []
        for i in range(self.count):
            price = dict(
                price=9.95,
                priceCurrency="EUR",
                seller=dict(name="Test"),
                eligibleQuantity=dict(name="10 ml"),
                availability="InStock",
                priceSpecification=dict(
                    price=12.50, priceType="/StrikethroughPrice", priceCurrency="EUR"
                ),
            )
            product = {
                "@type": "Product",
                "sku": f"{i:08}",
                "name": "Produkt <Test>",
                "offers": [price],
                "image": [offers.CDN + str(i) + ".png"],
                "url": SHOP + "produkt/" + str(i),
            }
            items.append(dict(item=product))
        block = {
            "@type": "CollectionPage",
            "name": "Monatsangebote",
            "isPartOf": dict(name="Test", url=SHOP),
            "itemListElement": items,
            "mainEntity": dict(numberOfItems=len(items)),
        }
        return f'<p>{self.count} Produkte anzeigen</p><script type="application/ld+json">{json.dumps(block)}</script>'.encode()

    def state(self):
        with offers.database(self.root) as db:
            return offers.source(db)

    def change(self, action, value):
        self.post("/angebote", action=action, value=value, rev=self.state()["rev"])

    def refresh(self):
        offers.sync(self.root, self.read)

    def items(self):
        return self.viewer.get("/state").json["items"]

    def test_request_without_worker(self):
        self.change("sync", SHOP)
        self.assertIn("location.reload()", self.client.get("/angebote").text)
        self.clock.time.return_value += 60
        page = self.client.get("/angebote").text
        self.assertNotIn("location.reload()", page)
        self.assertIn("Abruf unterbrochen", page)
        self.assertIn("Jetzt aktualisieren", page)
        self.assertTrue(self.items())
        self.refresh()
        self.assertIn("Angebote aktuell", self.client.get("/angebote").text)

    def test_worker_timeout(self):
        self.change("sync", SHOP)
        with self.assertRaises(SystemExit):
            offers.sync(self.root, Mock(side_effect=SystemExit))
        start = self.clock.time.return_value
        self.assertEqual(self.state()["due"], start + 3600)
        self.clock.time.return_value += 599
        self.assertIn("location.reload()", self.client.get("/angebote").text)
        self.clock.time.return_value += 1
        self.assertIn("Abruf unterbrochen", self.client.get("/angebote").text)
        self.refresh()
        self.assertTrue(self.state()["running"])
        self.change("sync", SHOP)
        self.refresh()
        self.assertFalse(self.state()["running"])

    def test_titles_preserve_words(self):
        from folien import split_title
        for title in ("Pflege Hyaluron Feuchtigkeitskomplex", "Produkt 500 mg Tabletten",
                      "Ein beliebiger langer Produktname mit mehreren Wörtern", "A"*60):
            name, detail = split_title(title)
            self.assertEqual((name + " " + detail).strip(), title)
        self.assertEqual(split_title("Produkt 500 mg Tabletten"), ("Produkt", "500 mg Tabletten"))
        self.assertTrue(split_title("Ein beliebiger langer Produktname mit mehreren Wörtern")[1])

    def test_slide_access(self):
        self.assertEqual(self.items()[0]["offers"], ["00000000", "00000001"])
        path = "/display/offer/00000000"
        html = self.viewer.get(path).text
        for expected in ["9,95", "12,50", "data:image/png;base64,", "&lt;Test&gt;"]:
            self.assertIn(expected, html)
        self.assertNotIn("€ je", html)
        self.assertEqual(self.viewer.get("/angebote/folie/00000000").status_code, 302)
        self.assertEqual(self.client.get("/angebote/folie/00000000").status_code, 200)
        self.post("/change/offers", action="toggle")
        self.assertEqual(self.viewer.get(path).status_code, 404)
        self.assertEqual(self.items(), [])

    def test_player_expiry(self):
        self.assertEqual(self.items()[0]["expires"], timestamp("2027-01-01 00:00"))
        self.clock.time.return_value = timestamp("2027-01-01 03:00")
        self.refresh()
        self.assertEqual(self.items()[0]["expires"], self.clock.time.return_value + 48*3600)

    def test_space_failure_keeps_previous_batch(self):
        self.change("sync", SHOP)
        original = self.items()
        with patch("storage.require_space", side_effect=[None, OSError("disk full")]):
            self.refresh()
        self.assertTrue(self.state()["error"])
        self.assertEqual(self.items(), original)
        self.assertEqual(self.viewer.get("/display/offer/00000001").status_code, 200)

    def test_same_version_skips_product_list(self):
        import sqlite3
        queries = []
        connect = sqlite3.connect

        def traced(*args, **kwargs):
            conn = connect(*args, **kwargs)
            conn.set_trace_callback(queries.append)
            return conn

        headers = {"X-Display-Version": self.viewer.get("/state").json["version"]}
        with patch.object(sqlite3, "connect", traced):
            self.assertEqual(self.viewer.get("/state", headers=headers).status_code, 204)
        self.assertFalse(any("FROM slides" in query for query in queries))
        self.change("delete", "00000001")
        result = self.viewer.get("/state", headers=headers)
        self.assertEqual(result.json["items"][0]["offers"], ["00000000"])

    def test_midnight_and_buffer(self):
        version = self.viewer.get("/state").json["version"]
        self.clock.time.return_value = timestamp("2027-01-01 00:00")
        self.assertEqual(
            self.viewer.get("/state", headers={"X-Display-Version": version}).json["items"], []
        )
        self.assertEqual(self.viewer.get("/display/offer/00000000").status_code, 404)
        self.clock.time.return_value += 10799
        self.change("sync", SHOP)
        offers.sync(self.root, self.fail)
        self.assertFalse(self.items())
        self.clock.time.return_value += 1
        self.refresh()
        self.assertTrue(self.items())

    def test_error_and_expiry(self):
        start = timestamp("2027-01-01 03:00")
        self.clock.time.return_value = start
        self.refresh()
        self.clock.time.return_value += 86400
        offers.sync(self.root, Mock(side_effect=TimeoutError))
        self.assertEqual(self.state()["due"], start + 90000)
        self.assertIn("Aktualisierung fehlgeschlagen", self.client.get("/angebote").text)
        self.clock.time.return_value = start + 172799
        self.assertTrue(self.items())
        self.clock.time.return_value += 1
        self.assertFalse(self.items())
        self.refresh()
        self.assertTrue(self.items())

    def test_empty_confirmation(self):
        self.change("delete", "00000000")
        self.count = 0
        self.clock.time.return_value = self.state()["due"]
        self.refresh()
        self.assertFalse(self.items())
        preview = "/angebote/folie/00000001"
        self.clock.time.return_value += 3599
        self.change("sync", SHOP)
        self.refresh()
        self.assertEqual(self.client.get(preview).status_code, 200)
        self.clock.time.return_value += 1
        self.refresh()
        self.assertEqual(self.client.get(preview).status_code, 404)
        self.count = 2
        self.clock.time.return_value = self.state()["due"]
        self.refresh()
        self.assertEqual(self.items()[0]["offers"], ["00000001"])

    def test_invalid_image_and_clear(self):
        self.change("sync", SHOP)
        self.image = b"invalid"
        self.refresh()
        self.assertTrue(self.state()["error"])
        self.assertEqual(len(self.items()[0]["offers"]), 2)
        self.change("clear", "")
        offers.sync(self.root, self.fail)
        self.assertFalse(self.items())

    def test_duration_and_persistence(self):
        self.post("/change/offers", action="duration", seconds=12)
        app = test_app.create_app(self.folder)
        self.assertEqual(app.test_client().get("/playlist").json[0]["seconds"], 12)

    def test_clock_change(self):
        for day in ("2026-03-29", "2026-10-25"):
            self.assertEqual(offers.next_run(timestamp(day + " 01:00")), timestamp(day + " 03:00"))

    def zip_backup(self):
        self.post("/system", action="backup")
        return max((self.root / "backups").glob("*.zip"), key=lambda x: x.stat().st_mtime_ns)

    def test_backup_offline(self):
        self.change("delete", "00000001")
        self.post("/change/offers", action="duration", seconds=26)
        old = self.state()
        saved = self.zip_backup()
        self.change("clear", "")
        self.post("/change/offers", action="toggle")
        self.post("/change/offers", action="duration", seconds=9)
        self.post("/system", action="restore", name=saved.name)
        for k in ("shop", "seller", "success", "due"):
            self.assertEqual(self.state()[k], old[k])
        self.assertEqual(self.items()[0]["seconds"], 26)
        self.assertEqual(self.items()[0]["offers"], ["00000000"])
        self.assertEqual(self.viewer.get("/display/offer/00000000").status_code, 200)
        self.change("sync", SHOP)
        self.refresh()
        self.assertEqual(self.items()[0]["offers"], ["00000000"])

    def test_restore_does_not_extend_validity(self):
        saved = self.zip_backup()
        self.change("clear", "")
        self.clock.time.return_value += 48 * 3600
        self.post("/system", action="restore", name=saved.name)
        self.assertEqual(self.state()["shop"], SHOP)
        self.assertFalse(self.items())

    def test_backup_empty_pending(self):
        self.count = 0
        self.clock.time.return_value = self.state()["due"]
        self.refresh()
        saved = self.zip_backup()
        self.change("clear", "")
        self.post("/system", action="restore", name=saved.name)
        self.assertTrue(self.state()["empty_since"])
        self.assertFalse(self.items())
        self.assertEqual(self.client.get("/angebote/folie/00000001").status_code, 200)

    def test_invalid_archive_rollback(self):
        from zipfile import ZipFile

        saved = self.zip_backup()
        self.change("delete", "00000000")
        current = self.items()
        with ZipFile(saved) as z:
            files = {p: z.read(p) for p in z.namelist()}
        for name, value in [
            ("offers/00000001.png", b"invalid image"),
            ("data.json", files["data.json"].replace(SHOP.encode(), b"https://invalid.invalid/")),
        ]:
            with ZipFile(saved, "w") as z:
                for p, blob in files.items():
                    z.writestr(p, value if p == name else blob)
            self.post("/system", action="restore", name=saved.name)
            self.assertEqual(self.items(), current)
            self.assertIn("fehlgeschlagen", self.client.get("/system").text)

    def test_offer_log(self):
        self.change("sync", SHOP)
        offers.sync(self.root, Mock(side_effect=TimeoutError))
        self.assertIn("TimeoutError", self.client.get("/system").text)
        self.post("/system", action="clear_logs")
        self.assertNotIn("TimeoutError", self.client.get("/system").text)
        self.assertTrue(self.state()["error"])
