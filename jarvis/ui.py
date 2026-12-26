import math
import time

from PySide6.QtCore import QPoint, QPropertyAnimation, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QGuiApplication, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLineEdit, QMenu,
                               QPushButton, QStyle, QSystemTrayIcon, QVBoxLayout, QWidget)

from . import db, priority
from .theme import ACCENT, ACCENT2, AMBER, QSS, RED

ORB = 76
PANEL_W = 372
SOURCE_LABEL = {"email": "Email", "calendar": "Calendar", "jobright": "Job", "voice": "You", "manual": "You"}


def accent_for(score):
    return RED if score >= 100 else AMBER if score >= 70 else ACCENT2


def due_text(due, now=None):
    if not due:
        return ""
    now = now or time.time()
    h = (due - now) / 3600
    if h < 0:
        return "overdue"
    if h < 1:
        return f"in {max(1, int(h * 60))}m"
    if h < 24:
        return f"in {int(h)}h"
    d = int(h // 24)
    return "tomorrow" if d == 1 else f"in {d}d"


class Orb(QWidget):
    """The bot: a glowing orb with a face. States: idle, listening, alert."""
    clicked = Signal()
    moved = Signal()

    def __init__(self):
        super().__init__()
        self.setFixedSize(ORB, ORB)
        self.setCursor(Qt.PointingHandCursor)
        self.state = "idle"
        self.count = 0
        self._t = 0.0
        self._press = None
        self._dragged = False
        self._origin = QPoint()
        self._blink_until = 0.0
        self._next_blink = time.time() + 3
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    def set_state(self, state):
        self.state = state
        self.update()

    def _tick(self):
        self._t += 0.04
        now = time.time()
        if now > self._next_blink:
            self._blink_until = now + 0.14
            self._next_blink = now + 2.5 + (int(now * 1000) % 30) / 10
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = cy = ORB / 2
        r = 25
        active = self.state != "idle"
        col = {"idle": QColor(ACCENT), "listening": QColor(ACCENT2), "alert": QColor(AMBER)}[self.state]

        # soft glow that pulses faster when active
        pulse = (math.sin(self._t * (6 if active else 2)) + 1) / 2
        glow_r = r + 6 + pulse * (9 if active else 3)
        g = QRadialGradient(cx, cy, glow_r)
        glow = QColor(col)
        glow.setAlpha(110 if active else 55)
        g.setColorAt(0.6, glow)
        glow.setAlpha(0)
        g.setColorAt(1.0, glow)
        p.setBrush(QBrush(g))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(cx - glow_r, cy - glow_r, glow_r * 2, glow_r * 2))

        # body
        grad = QLinearGradient(cx - r, cy - r, cx + r, cy + r)
        grad.setColorAt(0, QColor(ACCENT))
        grad.setColorAt(1, QColor(AMBER) if self.state == "alert" else QColor(ACCENT2))
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))
        shine = QRadialGradient(cx - 8, cy - 11, 20)
        shine.setColorAt(0, QColor(255, 255, 255, 90))
        shine.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(shine))
        p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

        # face plate
        p.setBrush(QColor(14, 16, 22, 235))
        p.drawRoundedRect(QRectF(cx - 17, cy - 12, 34, 24), 11, 11)

        # eyes
        blinking = time.time() < self._blink_until
        eye_h = 2 if blinking else (11 if self.state == "listening" else 8)
        look = math.sin(self._t * 0.7) * 1.5 if self.state == "idle" else 0
        p.setBrush(QColor(AMBER) if self.state == "alert" else QColor(ACCENT2))
        for dx in (-7, 7):
            p.drawRoundedRect(QRectF(cx + dx - 2.5 + look, cy - eye_h / 2 - 1, 5, eye_h), 2.5, 2.5)

        # little audio bars while listening
        if self.state == "listening":
            p.setBrush(QColor(255, 255, 255, 200))
            for i in range(4):
                h = 2 + (math.sin(self._t * 9 + i * 1.3) + 1) * 2.2
                p.drawRoundedRect(QRectF(cx - 7 + i * 4.5, cy + 7 - h / 2, 2.5, h), 1.2, 1.2)

        # task-count badge
        if self.count:
            p.setBrush(QColor(RED))
            p.setPen(QPen(QColor(14, 16, 22), 2))
            p.drawEllipse(QRectF(cx + 13, cy - 31, 20, 20))
            p.setPen(QColor("white"))
            f = QFont("Segoe UI", 8)
            f.setBold(True)
            p.setFont(f)
            p.drawText(QRectF(cx + 13, cy - 31, 20, 20), Qt.AlignCenter, str(min(self.count, 99)))

    def mousePressEvent(self, e):
        self._press = e.globalPosition().toPoint()
        self._dragged = False
        self._origin = self.window().frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._press is None:
            return
        delta = e.globalPosition().toPoint() - self._press
        if delta.manhattanLength() > 6:
            self._dragged = True
        if self._dragged:
            self.window().move(self._origin + delta)
            self.moved.emit()

    def mouseReleaseEvent(self, e):
        if not self._dragged:
            self.clicked.emit()
        self._press = None


class TaskRow(QFrame):
    def __init__(self, task, score, on_done, on_snooze):
        super().__init__()
        self.setObjectName("row")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 8, 8)
        lay.setSpacing(8)
        dot = QLabel("●")
        dot.setStyleSheet(f"color: {accent_for(score)}; font-size: 9px;")
        lay.addWidget(dot)
        title = QLabel(task["title"])
        title.setObjectName("rowtitle")
        title.setWordWrap(True)
        lay.addWidget(title, 1)
        chip = QLabel(due_text(task["due"]) or SOURCE_LABEL.get(task["source"], ""))
        chip.setObjectName("chip")
        lay.addWidget(chip)
        for text, fn, name in (("✓", on_done, "done"), ("1h", on_snooze, "")):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            if name:
                b.setObjectName(name)
            b.setFixedWidth(30)
            b.clicked.connect(lambda _=False, f=fn, i=task["id"]: f(i))
            lay.addWidget(b)


class Popup(QWidget):
    toast = Signal(str, str)
    wake = Signal()
    command = Signal(str)
    partial = Signal(str)

    def __init__(self, con_factory, name=""):
        super().__init__()
        self.con = con_factory()
        self.name = name
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet(QSS)
        self.expanded = False
        self.auto_opened = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)
        root.setSizeConstraint(QVBoxLayout.SetFixedSize)

        self.panel = QFrame()
        self.panel.setObjectName("panel")
        self.panel.setFixedWidth(PANEL_W)
        self.fx = QGraphicsOpacityEffect(self.panel)
        self.panel.setGraphicsEffect(self.fx)
        self.fade = QPropertyAnimation(self.fx, b"opacity", self)
        self.fade.setDuration(180)
        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(10)

        head = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(0)
        self.greet = QLabel("")
        self.greet.setObjectName("greet")
        self.status = QLabel("")
        self.status.setObjectName("status")
        col.addWidget(self.greet)
        col.addWidget(self.status)
        head.addLayout(col, 1)
        x = QPushButton("×")
        x.setObjectName("close")
        x.setCursor(Qt.PointingHandCursor)
        x.clicked.connect(self.collapse)
        head.addWidget(x, 0, Qt.AlignTop)
        pl.addLayout(head)

        self.bubble = QLabel("")
        self.bubble.setObjectName("bubble")
        self.bubble.setWordWrap(True)
        self.bubble.hide()
        pl.addWidget(self.bubble)

        self.content = QVBoxLayout()
        self.content.setSpacing(6)
        pl.addLayout(self.content)

        inrow = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask Jarvis or type a command…")
        self.input.returnPressed.connect(self.submit)
        send = QPushButton("Send")
        send.setObjectName("send")
        send.setCursor(Qt.PointingHandCursor)
        send.clicked.connect(self.submit)
        inrow.addWidget(self.input, 1)
        inrow.addWidget(send)
        pl.addLayout(inrow)

        self.orb = Orb()
        self.orb.clicked.connect(self.toggle)
        self.orb.moved.connect(self._remember_anchor)
        root.addWidget(self.panel, 0, Qt.AlignRight)
        root.addWidget(self.orb, 0, Qt.AlignRight)
        self.panel.hide()

        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.anchor = QPoint(screen.right() - 14, screen.bottom() - 14)
        self.toast.connect(self.on_toast)
        self.wake.connect(self.on_wake)
        self.partial.connect(lambda t: self.say("🎙  " + t + " ..."))

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start(15000)
        self.collapse_timer = QTimer(self)
        self.collapse_timer.setSingleShot(True)
        self.collapse_timer.timeout.connect(self._auto_collapse)
        self.refresh()
        self._reposition()

    # ---- position
    def _remember_anchor(self):
        self.anchor = self.frameGeometry().bottomRight()

    def _reposition(self):
        self.adjustSize()
        self.move(self.anchor - QPoint(self.width() - 1, self.height() - 1))

    # ---- expand / collapse
    def open_panel(self, auto=False):
        self.auto_opened = auto
        if not self.expanded:
            self.expanded = True
            self.refresh()
            self.panel.show()
            self.fx.setOpacity(0)
            self._reposition()
            self.fade.stop()
            self.fade.setStartValue(0.0)
            self.fade.setEndValue(1.0)
            self.fade.start()
        self.show()
        self.raise_()
        if auto:
            self.collapse_timer.start(14000)
        else:
            self.collapse_timer.stop()

    def collapse(self):
        self.expanded = False
        self.collapse_timer.stop()
        self.panel.hide()
        self.orb.set_state("idle")
        self._reposition()

    def toggle(self):
        if self.expanded:
            self.collapse()
        else:
            self.open_panel()

    def _auto_collapse(self):
        if not (self.auto_opened and self.expanded):
            return
        if self.underMouse() or self.input.hasFocus():
            self.collapse_timer.start(6000)
        else:
            self.collapse()

    def enterEvent(self, e):
        self.collapse_timer.stop()

    def leaveEvent(self, e):
        if self.expanded and self.auto_opened:
            self.collapse_timer.start(8000)

    # ---- events from voice / service
    def on_wake(self):
        self.orb.set_state("listening")
        self.say("Listening…")
        self.open_panel(auto=True)

    def on_toast(self, title, msg):
        self.say(f"{title}: {msg}" if title else msg)
        self.orb.set_state("alert" if title in ("Jarvis", "Jobright") else "idle")
        self.refresh()
        self.open_panel(auto=True)

    def say(self, text):
        self.bubble.setText(text)
        self.bubble.show()
        if self.expanded:
            self._reposition()

    def submit(self):
        text = self.input.text().strip()
        if text:
            self.input.clear()
            self.orb.set_state("idle")
            self.say("Thinking…")
            self.command.emit(text)

    # ---- data
    def refresh(self):
        while self.content.count():
            w = self.content.takeAt(0).widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        tasks = priority.ranked(db.open_tasks(self.con))
        scored = [(t, priority.score(t)) for t in tasks]
        self.orb.count = len(tasks)
        hour = time.localtime().tm_hour
        hello = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        self.greet.setText(f"{hello}{', ' + self.name if self.name else ''}")
        self.status.setText(f"{len(tasks)} open" if tasks else "Nothing pending")

        if not scored:
            e = QLabel("All clear. Nice work.")
            e.setObjectName("empty")
            self.content.addWidget(e)
        else:
            t, s = scored[0]
            hero = QFrame()
            hero.setObjectName("hero")
            hero.setStyleSheet(f"#hero {{ border-left: 3px solid {accent_for(s)}; }}")
            hl = QVBoxLayout(hero)
            hl.setContentsMargins(14, 12, 12, 12)
            hl.setSpacing(8)
            sec = QLabel("UP NEXT")
            sec.setObjectName("section")
            title = QLabel(t["title"])
            title.setObjectName("herotitle")
            title.setWordWrap(True)
            meta = QLabel(" · ".join(x for x in (SOURCE_LABEL.get(t["source"], ""), due_text(t["due"])) if x))
            meta.setObjectName("status")
            btns = QHBoxLayout()
            done = QPushButton("✓  Done")
            done.setObjectName("done")
            done.setCursor(Qt.PointingHandCursor)
            done.clicked.connect(lambda _=False, i=t["id"]: self.finish(i))
            sn = QPushButton("Snooze 1h")
            sn.setCursor(Qt.PointingHandCursor)
            sn.clicked.connect(lambda _=False, i=t["id"]: self.snooze_task(i))
            btns.addWidget(done)
            btns.addWidget(sn)
            btns.addStretch(1)
            for w in (sec, title, meta):
                hl.addWidget(w)
            hl.addLayout(btns)
            self.content.addWidget(hero)
            rest = scored[1:6]
            if rest:
                lab = QLabel("LATER")
                lab.setObjectName("section")
                self.content.addWidget(lab)
                for t2, s2 in rest:
                    self.content.addWidget(TaskRow(t2, s2, self.finish, self.snooze_task))
            if len(scored) > 6:
                more = QLabel(f"+ {len(scored) - 6} more")
                more.setObjectName("empty")
                self.content.addWidget(more)
        if self.expanded:
            self._reposition()
        self.orb.update()

    def finish(self, tid):
        db.set_status(self.con, tid, "done")
        self.refresh()

    def snooze_task(self, tid):
        db.snooze(self.con, tid, 60)
        self.refresh()


def make_tray(app, popup):
    tray = QSystemTrayIcon(app.style().standardIcon(QStyle.SP_ComputerIcon), app)
    menu = QMenu()
    menu.addAction("Open Jarvis", popup.open_panel)
    menu.addAction("Quit", app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda r: popup.open_panel() if r == QSystemTrayIcon.Trigger else None)
    tray.show()
    return tray
