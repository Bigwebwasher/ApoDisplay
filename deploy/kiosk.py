"""Supervise the local WebKit player inside Cage's dedicated process group."""
import os
import select
import signal
import struct
import subprocess
import sys
from pathlib import Path
from threading import Thread


def prepare_cursor(root):
    # One Xcursor image: nominal size 24, 1x1 transparent ARGB pixel.
    image = 0xfffd0002
    data = struct.pack("<4s16I", b"Xcur", 16, 0x10000, 1,
                       image, 24, 28,
                       36, image, 24, 1, 1, 1, 0, 0, 0, 0)
    # Cage 0.2.1 requests a theme named left_ptr even with XCURSOR_THEME set.
    for theme in ("left_ptr", "default"):
        folder = root / theme / "cursors"
        folder.mkdir(parents=True, exist_ok=True)
        for name in ("left_ptr", "default", "arrow"):
            (folder / name).write_bytes(data)


def park_pointer():
    try:
        subprocess.run(["/usr/bin/wlrctl", "pointer", "move", "10000", "10000"],
                       check=True, timeout=3, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Mauszeiger konnte nicht verschoben werden. {exc}", file=sys.stderr, flush=True)


def park_once():
    # Keep GTK responsive even if the compositor does not answer.
    Thread(target=park_pointer, daemon=True).start()
    return False


def supervise():
    # A stopped renderer can keep Cage alive even after the GTK window dies.
    # Only ever terminate the group created for this kiosk service.
    group = os.getpgrp()
    if group != os.getppid() or os.getsid(0) != group:
        sys.exit("Kiosk benötigt eine eigene Cage-Sitzung")
    reader, writer = os.pipe()
    if os.fork() == 0:
        os.close(reader)
        return writer
    os.close(writer)
    timeout = 30
    while select.select([reader], [], [], timeout)[0]:
        if not os.read(reader, 4096):
            break
        timeout = 20
    print("Kiosk beendet oder ohne Rückmeldung. Neustart wird eingeleitet.", file=sys.stderr, flush=True)
    os.killpg(group, signal.SIGKILL)


def run(heartbeat):
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("WebKit", "6.0")
    from gi.repository import GLib, Gtk, WebKit

    def start(app):
        window = Gtk.ApplicationWindow(application=app)
        window.set_decorated(False)
        view = WebKit.WebView()
        window.set_cursor_from_name("none")
        view.set_cursor_from_name("none")
        view.get_settings().set_media_playback_requires_user_gesture(False)
        view.connect("context-menu", lambda *_: True)
        view.connect("web-process-terminated", lambda *_: app.quit())
        view.connect("load-failed", lambda *_: app.quit() or True)
        manager = view.get_user_content_manager()
        manager.connect("script-message-received::heartbeat", lambda *_: os.write(heartbeat, b"."))
        manager.register_script_message_handler("heartbeat", None)
        window.set_child(view)
        window.present()
        GLib.timeout_add(2000, park_once)
        view.load_uri("http://127.0.0.1:8080/display")

    application = Gtk.Application()
    application.connect("activate", start)
    application.run()


if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare-cursor"]:
        prepare_cursor(Path(os.environ["XCURSOR_PATH"]))
    else:
        run(supervise())
