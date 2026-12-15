"""A movable, transparent Windows desktop companion."""
import json
import math
import os
from pathlib import Path
import sys
import time

from PySide6.QtCore import Qt, QTimer, QRectF, QLockFile
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QActionGroup
from PySide6.QtWidgets import QApplication, QWidget, QMenu, QMessageBox
from pynput import keyboard, mouse

import art
from counters import Counters
from voice import Voice, MODES

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
DATA = Path(os.environ["LOCALAPPDATA"]) / "MrGarrisonWidget"


def total(values):
    return sum(values.values()) - values["letters"]


class Widget(QWidget):
    def __init__(self, root=ROOT, data=DATA):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(340, 308)
        self.root = root
        self.settings = data / "settings.json"
        self.stats = Counters(data / "stats.json")
        self.last = self.stats.snapshot()
        self.problem = self.stats.error
        self.pos_error = ""
        self.hit = self.until = 0
        self.hand = False
        self.caption = ""
        self.listeners = []
        self.load_art()
        try:
            pref = json.loads(self.settings.read_text(encoding="utf-8"))
            if not isinstance(pref, dict):
                pref = {}
        except (ValueError, OSError):
            pref = {}
        self.voice = Voice(root / "sounds", pref.get("mode"))
        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.right()-self.width()-12, area.bottom()-self.height()+1)
        x, y = pref.get("x"), pref.get("y")
        if all(type(n) is int and abs(n) < 100000 for n in (x, y)):
            if any(s.availableGeometry().contains(x+170, y+183) for s in QApplication.screens()):
                self.move(x, y)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(25)
        self.autosave = QTimer(self)
        self.autosave.timeout.connect(self.save)
        self.autosave.start(2000)

    def start_hooks(self):
        self.listeners = [keyboard.Listener(win32_event_filter=self.stats.keyboard_filter),
                          mouse.Listener(on_click=self.stats.click)]
        for listener in self.listeners:
            listener.start()
            listener.wait()

    def load_art(self):
        self.frames = {name: QPixmap(str(self.root / "sprites" / (name + ".png")))
                       for name in ("idle", "hand", "puppet")}

    def save(self):
        try:
            self.stats.save()
            self.problem = self.stats.error
        except OSError:
            self.problem = "Stats could not be saved"
        if any(not hook.is_alive() for hook in self.listeners):
            self.problem = "Input hook stopped. Restart widget."

    def preferences(self):
        try:
            self.settings.write_text(json.dumps(dict(x=self.x(), y=self.y(),
                                                     mode=self.voice.mode)), encoding="utf-8")
            self.pos_error = ""
        except OSError:
            self.pos_error = "Settings could not be saved"

    def shutdown(self):
        self.timer.stop()
        self.autosave.stop()
        for listener in self.listeners:
            listener.stop()
        self.save()
        self.preferences()
        self.voice.stop()

    def tick(self):
        now = time.monotonic()
        old, new = total(self.last), self.stats.snapshot()
        count = total(new)
        if count > old:
            self.hand = not self.hand
            self.hit = now
            self.last = new
            self.speak(now, old, count)
        state = (now-self.hit < .2, now < self.until, now % 4 < .11, self.problem)
        if state != getattr(self, "_paint_state", None) or any(state[:2]):
            self._paint_state = state
            self.update()

    def speak(self, now, old, count, preview=False):
        line = self.voice.play(now, old, count, preview)
        if line:
            self.caption = line
            self.until = now + 2.4
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        now = time.monotonic()
        age = now - self.hit
        depth = max(0, min(1, age/.035, (.18-age)/.11))
        speaking = now < self.until
        p.save()
        p.translate(0, 56)
        if self.frames["idle"].isNull():
            art.draw(p, depth if self.hand else 0, 0 if self.hand else depth,
                     now % 4 < .11, speaking and math.sin(now*26) > 0)
        else:
            frame = self.frames["hand" if self.hand else "puppet"]
            if depth < .35 or frame.isNull():
                frame = self.frames["idle"]
            scale = min(336/frame.width(), 216/frame.height())
            w, h = frame.width()*scale, frame.height()*scale
            p.drawPixmap(QRectF(170-w/2, 216-h+depth*5, w, h), frame, QRectF(frame.rect()))
        p.restore()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(art.INK))
        p.drawRoundedRect(10, 276, 320, 31, 12, 12)
        v = self.last
        label = (f"ABC {v['letters']:,}   Keys {v['keystrokes']:,}   "
                 f"L {v['left']:,}   R {v['right']:,}   M {v['middle']:,}")
        if not self.stats.enabled:
            label = "Paused   •   Right-click to resume"
        label = self.problem or self.pos_error or label
        p.setPen(QColor("#fff6dc"))
        for size in range(10, 5, -1):
            p.setFont(QFont("Segoe UI", size, QFont.DemiBold))
            if p.fontMetrics().horizontalAdvance(label) <= 308:
                break
        p.drawText(14, 276, 312, 30, Qt.AlignCenter, label)
        if speaking:
            p.setBrush(QColor("#fff8df"))
            p.setPen(QColor(art.INK))
            p.drawRoundedRect(14, 3, 312, 48, 16, 16)
            p.setFont(QFont("Segoe UI", 11, QFont.Bold))
            p.drawText(21, 4, 298, 46, Qt.AlignCenter,
                       p.fontMetrics().elidedText(self.caption, Qt.ElideRight, 294))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        group = QActionGroup(menu)
        choices = {}
        for mode in MODES:
            action = menu.addAction(mode)
            group.addAction(action)
            action.setCheckable(True)
            action.setChecked(mode == self.voice.mode)
            choices[action] = mode
        menu.addSeparator()
        sample = menu.addAction("Play sample")
        sample.setEnabled(self.voice.mode != MODES[3])
        pause = menu.addAction("Pause counting" if self.stats.enabled else "Resume counting")
        refresh = menu.addAction("Reload sprites and sounds")
        folder = menu.addAction("Open stats folder")
        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        chosen = menu.exec(event.globalPos())
        if chosen in choices:
            self.voice.stop()
            self.until = 0
            self.voice.mode = choices[chosen]
            self.preferences()
        elif chosen == sample:
            self.voice.stop()
            self.speak(time.monotonic(), 0, 1, True)
        elif chosen == pause:
            self.stats.toggle()
        elif chosen == refresh:
            self.load_art()
            self.voice.reload()
        elif chosen == folder:
            self.save()
            os.startfile(self.settings.parent)
        elif chosen == quit_action:
            QApplication.quit()
        menu.deleteLater()
        self.update()


def main():
    app = QApplication(sys.argv)
    if "--self-test" in sys.argv:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            widget = Widget(data=Path(folder))
            widget.start_hooks()
            widget.voice.mode = "Mute"
            widget.stats.key(65, True)
            widget.tick()
            app.processEvents()
            ok = all(h.is_alive() for h in widget.listeners) and not widget.grab().isNull()
            widget.shutdown()
            if not ok or not Counters(Path(folder) / "stats.json").values["letters"]:
                raise SystemExit(1)
        return
    DATA.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(DATA / "widget.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "MrGarrisonWidget", "Widget already running or data folder locked.")
        return
    widget = Widget()
    widget.start_hooks()
    app.aboutToQuit.connect(widget.shutdown)
    app.commitDataRequest.connect(lambda manager: widget.save())
    widget.show()
    app.exec()
    lock.unlock()


if __name__ == "__main__":
    main()
