import sys
from PySide6.QtWidgets import QApplication
from . import actions, config, db, intent, ui
from .service import Service
from .voice import Voice


def main():
    cfg = config.load()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    popup = ui.Popup(db.connect)
    tray = ui.make_tray(app, popup)

    svc = Service(cfg, on_nudge=lambda t, m: popup.toast.emit(t, m),
                  on_error=lambda m: popup.toast.emit("Jarvis", m))
    svc.start()

    # voice handler runs in the voice thread, so it needs its own db connection
    voice_con = {}

    def handle(text):
        con = voice_con.setdefault("c", db.connect())
        reply = actions.run(con, intent.parse(cfg, text))
        popup.toast.emit("You said: " + text, reply)

    voice = Voice(cfg, on_wake=popup.wake.emit, on_text=handle,
                  on_error=lambda m: popup.toast.emit('Jarvis', m))
    voice.start()
    popup.show()
    code = app.exec()
    svc.stop()
    voice.stop()
    sys.exit(code)


if __name__ == "__main__":
    main()
