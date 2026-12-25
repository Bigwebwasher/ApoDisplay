"""Build offline 16:9 offer previews. Monetary values are integer cents."""

import io
import re
from pathlib import Path
from PIL import Image, ImageChops
from jinja2 import Environment, FileSystemLoader, StrictUndefined

templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
)


def money(n):
    return f"{n//100:,}".replace(",", ".") + f",{n%100:02d}"


def split_title(title):
    title = " ".join(title.split())
    if title.endswith(" Hyaluron Feuchtigkeitskomplex"):
        return (
            title.removesuffix(" Hyaluron Feuchtigkeitskomplex"),
            "Feuchtigkeitskomplex mit Hyaluron",
        )
    match = re.search(
        r"\s+(?=\d+(?:[.,]\d+)?\s*(?:mg|g|ml)(?:[/+ ]|$)|bei |sterile |samtweich|zuckerfrei|Trinkfläschchen|Mentholgeschmack|Zitrus-Honig)",
        title,
    )
    if match:
        return title[: match.start()], title[match.end() :]
    return title, ""


def layout(photo):
    # Estimate the package's occupied area without altering the source image.
    with Image.open(io.BytesIO(photo)) as img:
        flat = Image.new("RGB", img.size, "white")
        flat.paste(img, mask=img.getchannel("A"))
        box = (
            ImageChops.difference(flat, Image.new("RGB", img.size, "white"))
            .convert("L")
            .point(lambda v: 255 if v > 22 else 0)
            .getbbox()
        )
        x, y, r, b = box or (0, 0, *img.size)
        w, h = r - x, b - y
        tall = w / h < 0.56
        angle = -9 if tall else (-4 if w / h < 0.95 else 0)
        factor = min((770 if tall else 590) / h, 720 / w, 2.8)
        cy = 476 if tall else 548
        return dict(
            width=round(img.width * factor),
            height=round(img.height * factor),
            left=round(431 - (x + r) * factor / 2),
            top=round(cy - (y + b) * factor / 2),
            ox=round((x + r) * factor / 2),
            oy=round((y + b) * factor / 2),
            angle=angle,
            floor=round(cy + h * factor / 2 - 39),
            shadow=round(w * factor * 1.25),
            badge_top=105 if tall else 0,
            badge_left=600 if tall else 657,
        )


def generate(row, picture):
    sku, title, pack, price, old, *_ = row
    name, details = split_title(title)
    ref = old if old and old > price else None
    return templates.get_template("angebot-folie.html").render(
        sku=sku,
        title=title,
        name=name,
        details=details,
        pack=re.sub(r"(?<=\d)[xX](?=\d)", " × ", pack),
        price=money(price),
        old=money(ref) if ref else "",
        discount=(ref - price) * 100 // ref if ref else 0,
        art=layout(picture),
    )
