"""A movable, transparent Windows desktop companion."""
import json
import os
from pathlib import Path
import sys
import time

from PySide6.QtCore import Qt, QTimer, QRectF, QLockFile, QPoint
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QActionGroup
from PySide6.QtWidgets import QApplication, QWidget, QMenu, QMessageBox
from pynput import keyboard, mouse

from counters import Counters
SIZES = (50, 65, 75, 85, 100, 125)
BUNDLED = Path(__file__).resolve().parent / "frames"

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
DATA = Path(os.environ["LOCALAPPDATA"]) / "MrGarrisonWidget"


def total(values):
    return sum(values.values()) - values["letters"]


class Widget(QWidget):
    def __init__(self, root=ROOT, data=DATA):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.root = root
        self.settings = data / "settings.json"
        self.stats = Counters(data / "stats.json")
        self.last = self.stats.snapshot()
        self.problem = self.stats.error
        self.pos_error = ""
        self.hit = 0
        self.hand = False
        self.listeners = []
        self.load_art()
        try:
            pref = json.loads(self.settings.read_text(encoding="utf-8"))
            if not isinstance(pref, dict):
                pref = {}
        except (ValueError, OSError):
            pref = {}
        self.set_size(pref.get("size", 75), initial=True)
        area = QApplication.primaryScreen().availableGeometry()
        x, y = pref.get("x"), pref.get("y")
        if not all(type(n) is int and abs(n) < 100000 for n in (x, y)):
            x, y = area.right()-self.width()-12, area.bottom()-self.height()+1
        elif "size" not in pref:
            # Migrate the old speech bubble layout, keeping the desk anchored.
            x += 340-self.width()
            y += 308-self.height()
        screen = QApplication.screenAt(self.rect().center() + QPoint(x, y))
        self.place(x, y, screen.availableGeometry() if screen else area)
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

    def place(self, x, y, area):
        self.move(max(area.left(), min(x, area.right()-self.width()+1)),
                  max(area.top(), min(y, area.bottom()-self.height()+1)))

    def set_size(self, size, initial=False):
        self.percent = size if type(size) is int and size in SIZES else 75
        anchor = self.geometry().bottomRight()
        screen = self.screen().availableGeometry()
        self.resize(round(340*self.percent/100), round(222*self.percent/100)+32)
        if not initial:
            self.place(anchor.x()-self.width()+1, anchor.y()-self.height()+1, screen)
            self.preferences()

    def load_art(self):
        folder = self.root / "sprites"
        self.custom = not QPixmap(str(folder / "idle.png")).isNull()
        folder = folder if self.custom else BUNDLED
        self.frames = {name: QPixmap(str(folder / (name + ".png")))
                       for name in ("idle", "hand", "puppet", "reach", "lift")}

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
                                                     size=self.percent)), encoding="utf-8")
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

    def tick(self):
        now = time.monotonic()
        old, new = total(self.last), self.stats.snapshot()
        count = total(new)
        if count > old:
            self.hand = not self.hand
            self.hit = now
            self.last = new
        state = (now-self.hit < .2, self.problem)
        if state != getattr(self, "_paint_state", None) or state[0]:
            self._paint_state = state
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        age = time.monotonic() - self.hit
        depth = max(0, min(1, age/.035, (.18-age)/.11))
        name = "hand" if self.hand else "puppet"
        mid = "reach" if self.hand else "lift"
        if depth < .24:
            name = "idle"
        elif depth < .77 and not self.frames[mid].isNull():
            name = mid
        frame = self.frames[name]
        bounce = 0
        if frame.isNull():
            frame = self.frames["idle"]
            bounce = 4*depth
        width, height = self.width(), self.height()-32
        if not frame.isNull():
            scale = min(width/frame.width(), height/frame.height())
            w, h = frame.width()*scale, frame.height()*scale
            p.drawPixmap(QRectF((width-w)/2, height-h+bounce, w, h), frame, QRectF(frame.rect()))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#242233"))
        p.drawRoundedRect(2, height, width-4, 31, 10, 10)
        v = self.last
        keys = f"ABC {v['letters']:,}   Keys {v['keystrokes']:,}"
        clicks = f"L {v['left']:,}   R {v['right']:,}   M {v['middle']:,}"
        status = self.problem or self.pos_error
        if not status and not self.stats.enabled:
            status = "Paused - Right-click to resume"
        label = status or f"{keys}   {clicks}"
        font = QFont("Segoe UI", -1, QFont.DemiBold)
        font.setPixelSize(min(15, max(11, width//19)))
        p.setFont(font)
        if p.fontMetrics().horizontalAdvance(label) > width-14:
            font.setPixelSize(11)
            p.setFont(font)
            if not status:
                label = keys + "\n" + clicks
        p.setPen(QColor("#fff6dc"))
        p.drawText(6, height, width-12, 31, Qt.AlignCenter | Qt.TextWordWrap, label)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        group = QActionGroup(menu)
        choices = {}
        sizes = menu.addMenu("Size")
        for size in SIZES:
            action = sizes.addAction(f"{size}%" + (" (default)" if size == 75 else ""))
            group.addAction(action)
            action.setCheckable(True)
            action.setChecked(size == self.percent)
            choices[action] = size
        menu.addSeparator()
        pause = menu.addAction("Pause counting" if self.stats.enabled else "Resume counting")
        refresh = menu.addAction("Reload sprites")
        folder = menu.addAction("Open stats folder")
        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        chosen = menu.exec(event.globalPos())
        if chosen in choices:
            self.set_size(choices[chosen])
        elif chosen == pause:
            self.stats.toggle()
        elif chosen == refresh:
            self.load_art()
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
            widget.stats.key(65, True)
            widget.tick()
            app.processEvents()
            ok = all(h.is_alive() for h in widget.listeners) and not widget.frames["idle"].isNull() and not widget.grab().isNull()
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
