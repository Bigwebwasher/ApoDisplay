"""Supervise the local WebKit player inside Cage's dedicated process group."""
import os
import select
import signal
import sys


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
    from gi.repository import Gtk, WebKit

    def start(app):
        window = Gtk.ApplicationWindow(application=app)
        window.set_decorated(False)
        view = WebKit.WebView()
        view.get_settings().set_media_playback_requires_user_gesture(False)
        view.connect("context-menu", lambda *_: True)
        view.connect("web-process-terminated", lambda *_: app.quit())
        view.connect("load-failed", lambda *_: app.quit() or True)
        manager = view.get_user_content_manager()
        manager.connect("script-message-received::heartbeat", lambda *_: os.write(heartbeat, b"."))
        manager.register_script_message_handler("heartbeat", None)
        window.set_child(view)
        window.present()
        view.load_uri("http://127.0.0.1:8080/display")

    application = Gtk.Application()
    application.connect("activate", start)
    application.run()


if __name__ == "__main__":
    run(supervise())
