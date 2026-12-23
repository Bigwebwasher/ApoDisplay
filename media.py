"""Convert local uploads to browser-ready files in a private staging directory."""

import math
import os
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageOps
from config import MAX_UPLOAD, MAX_PAGES, MAX_VIDEO
from storage import require_space


def run(*args, timeout=60):
    return subprocess.run(
        args,
        check=True,
        timeout=timeout,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env={**os.environ, "LC_ALL": "C"},
    ).stdout.decode()


def convert(upload, folder, uid):
    source = folder / "source"
    upload.stream.seek(0, 2)
    size = upload.stream.tell()
    upload.stream.seek(0)
    require_space(folder, size * 2)
    upload.save(source)
    if source.stat().st_size > MAX_UPLOAD:
        raise ValueError("Bitte eine Datei bis 256 MiB wählen.")
    suffix = Path(upload.filename).suffix.lower()
    if suffix == ".pdf":
        info = run("pdfinfo", source, timeout=10)
        match = re.search(r"^Pages:\s+(\d+)", info, re.M)
        if not match or not 1 <= int(match[1]) <= MAX_PAGES:
            raise ValueError("Bitte ein PDF mit maximal 50 Seiten wählen.")
        pages = int(match[1])
        require_space(folder, pages * 12 * 1024**2)
        run(
            "pdftoppm",
            "-scale-to",
            "2560",
            "-jpeg",
            "-jpegopt",
            "quality=92",
            source,
            folder / "page",
            timeout=150,
        )
        for n in range(1, pages + 1):
            page = folder / f"page-{n:0{len(str(pages))}d}.jpg"
            page.rename(folder / (uid + (f"-{n}" if n > 1 else "") + ".jpg"))
        return "pdf", pages, 10

    if suffix in (".mp4", ".mov", ".webm", ".m4v"):
        video = folder / (uid + ".mp4")
        probe = (
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
        )
        safe = ("-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm")
        length = float(run(*probe, *safe, source, timeout=15))
        if not 0 < length <= MAX_VIDEO:
            raise ValueError("Bitte ein Video mit maximal 10 Minuten Länge wählen.")
        require_space(folder, int(length * 1050000) + 8 * 1024**2)
        ffmpeg = ("ffmpeg", "-nostdin", "-v", "error", "-threads", "2")
        run(
            *ffmpeg,
            *safe,
            "-i",
            source,
            "-map",
            "0:V:0",
            "-an",
            "-map_metadata",
            "-1",
            "-vf",
            "scale=w='min(1920,iw)':h='min(1080,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2:reset_sar=1",
            "-t",
            "601",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "22",
            "-maxrate",
            "8M",
            "-bufsize",
            "16M",
            "-movflags",
            "+faststart",
            video,
            timeout=600,
        )
        seconds = math.ceil(float(run(*probe, video)))
        if not 1 <= seconds <= MAX_VIDEO:
            raise ValueError("Ungültige Videolänge.")
        run(*ffmpeg, "-i", video, "-frames:v", "1", folder / (uid + ".jpg"))
        return "video", 1, seconds

    with Image.open(source, formats=["JPEG", "PNG", "WEBP"]) as img:
        if img.width * img.height > 24000000:
            raise ValueError("Bitte ein Bild mit maximal 24 Megapixeln wählen.")
        img.thumbnail((3840, 3840))
        image = ImageOps.exif_transpose(img).convert("RGBA")
        background = Image.new("RGB", image.size, "white")
        background.paste(image, mask=image.getchannel("A"))
        background.save(folder / (uid + ".jpg"), quality=93)
    return "image", 1, 10
