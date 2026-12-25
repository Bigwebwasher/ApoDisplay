"""Shared limits and defaults for the native installation."""

VERSION = "0.9.1"
DEFAULTS = dict(
    effect="fade",
    corner="tr",
    size="14",
    logo="",
    visible=False,
    paused=False,
    black=False,
    reload="",
)
EFFECTS = {"none": "Direkter Wechsel", "fade": "Sanft überblenden", "slide": "Sanft einschieben"}
CORNERS = {"tl": "Oben links", "tr": "Oben rechts", "bl": "Unten links", "br": "Unten rechts"}
SIZES = ("10", "14", "20")
MAX_SECONDS = 3600
IMAGE_MP = 24
LOGO_MP = 12
UPLOAD_MIB = 256
MAX_UPLOAD = UPLOAD_MIB * 1024**2
RESERVE = 256 * 1024**2
MAX_PAGES = 50
MAX_VIDEO = 600
IDLE_SECONDS = 30 * 60
LOGIN_WINDOW = 60
LOGIN_LIMIT = 5


def valid_design(values):
    return values["effect"] in EFFECTS and values["corner"] in CORNERS and values["size"] in SIZES
