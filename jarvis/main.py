import sys
import threading
from PySide6.QtWidgets import QApplication
from . import actions, config, db, intent, ui
from .service import Service
from .voice import Voice


def main():
    cfg = config.load()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    popup = ui.Popup(db.connect, name=cfg.get("name", ""))
    tray = ui.make_tray(app, popup)

    svc = Service(cfg, on_nudge=lambda t, m: popup.toast.emit(t, m),
                  on_error=lambda m: popup.toast.emit("Jarvis", m))
    svc.start()

    def handle(text):
        # runs off the UI thread (voice thread or a typed-command worker), so it gets its own connection
        con = db.connect()
        try:
            reply = actions.run(con, intent.parse(cfg, text))
        finally:
            con.close()
        popup.toast.emit("You said: " + text, reply)

    popup.command.connect(lambda t: threading.Thread(target=handle, args=(t,), daemon=True).start())

    voice = Voice(cfg, on_wake=popup.wake.emit, on_text=handle,
                  on_error=lambda m: popup.toast.emit('Jarvis', m),
                  on_partial=popup.partial.emit)
    voice.start()
    popup.show()
    code = app.exec()
    svc.stop()
    voice.stop()
    sys.exit(code)


if __name__ == "__main__":
    main()
