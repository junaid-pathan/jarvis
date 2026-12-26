from PySide6.QtCore import Qt, QTimer, Signal, QPoint
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QSystemTrayIcon, QVBoxLayout, QWidget, QMenu, QStyle)
from . import db, priority
from .theme import QSS


class Row(QFrame):
    def __init__(self, task, on_done, on_snooze):
        super().__init__()
        self.setObjectName("row")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 8, 8)
        label = QLabel(task["title"])
        label.setObjectName("rowtitle")
        label.setWordWrap(True)
        lay.addWidget(label, 1)
        sn = QPushButton("1h")
        sn.setToolTip("Snooze 1 hour")
        sn.clicked.connect(lambda: on_snooze(task["id"]))
        ok = QPushButton("Done")
        ok.setObjectName("done")
        ok.clicked.connect(lambda: on_done(task["id"]))
        lay.addWidget(sn)
        lay.addWidget(ok)


class Popup(QWidget):
    toast = Signal(str, str)
    voice_text = Signal(str)
    wake = Signal()

    def __init__(self, con_factory):
        super().__init__()
        self.con = con_factory()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet(QSS)
        self.setFixedWidth(380)
        outer = QVBoxLayout(self)
        card = QFrame()
        card.setObjectName("card")
        outer.addWidget(card)
        self.lay = QVBoxLayout(card)
        self.lay.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        t = QLabel("Jarvis")
        t.setObjectName("title")
        self.sub = QLabel("")
        self.sub.setObjectName("sub")
        x = QPushButton("×")
        x.setObjectName("close")
        x.clicked.connect(self.hide)
        head.addWidget(t)
        head.addWidget(self.sub, 1)
        head.addWidget(x)
        self.lay.addLayout(head)
        self.reply = QLabel("")
        self.reply.setObjectName("reply")
        self.reply.setWordWrap(True)
        self.lay.addWidget(self.reply)
        self.list = QVBoxLayout()
        self.lay.addLayout(self.list)
        self._drag = None
        self._moved = False
        self.toast.connect(self.show_toast)
        self.wake.connect(lambda: self.say("Listening…", show=True))
        t = QTimer(self)
        t.timeout.connect(self.refresh)
        t.start(15000)
        self.refresh()
        self.place()

    def place(self):
        r = QGuiApplication.primaryScreen().availableGeometry()
        if self._drag is None and not self._moved:
            self.move(r.right() - self.width() - 16, r.bottom() - self.height() - 16)

    def refresh(self):
        while self.list.count():
            w = self.list.takeAt(0).widget()
            if w:
                w.setParent(None)  # leave the layout now, not on the next event loop pass
                w.deleteLater()
        tasks = priority.ranked(db.open_tasks(self.con))
        self.sub.setText(f"{len(tasks)} open")
        for tk in tasks[:6]:
            self.list.addWidget(Row(tk, self.finish, self.snooze_task))
        if not tasks:
            self.list.addWidget(QLabel("All clear."))
        self.adjustSize()
        self.place()

    def finish(self, tid):
        db.set_status(self.con, tid, "done")
        self.refresh()

    def snooze_task(self, tid):
        db.snooze(self.con, tid, 60)
        self.refresh()

    def say(self, text, show=False):
        self.reply.setText(text)
        if show:
            self.refresh()
            self.show()
            self.raise_()

    def show_toast(self, title, msg):
        self.say(f"{title}: {msg}", show=True)

    def mousePressEvent(self, e):
        self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self._moved = True
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e):
        self._drag = None


def make_tray(app, popup):
    tray = QSystemTrayIcon(app.style().standardIcon(QStyle.SP_ComputerIcon), app)
    menu = QMenu()
    menu.addAction("Show", popup.show)
    menu.addAction("Quit", app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda r: popup.show() if r == QSystemTrayIcon.Trigger else None)
    tray.show()
    return tray
