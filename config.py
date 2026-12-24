"""Shared limits and defaults for the native installation."""

VERSION = "0.8.1"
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
MAX_UPLOAD = 256 * 1024**2
RESERVE = 256 * 1024**2
MAX_PAGES = 50
MAX_VIDEO = 600
IDLE_SECONDS = 30 * 60
LOGIN_WINDOW = 60
LOGIN_LIMIT = 5
