"""A movable, transparent Windows desktop companion."""
import json
import os
import random
import shutil
from pathlib import Path
import sys
import time

from PySide6.QtCore import Qt, QTimer, QRectF, QLockFile, QPoint
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QActionGroup, QIcon
from PySide6.QtWidgets import QApplication, QWidget, QMenu, QMessageBox, QFileDialog
from pynput import keyboard, mouse

from counters import Counters
from history import History, PERIODS, CURRENT
from classmates import CAST
from recess import Chalk, effects

SIZES = (50, 65, 75, 85, 100, 125)
BUNDLED = Path(__file__).resolve().parent / "frames"
POSES = ("idle", "hand", "puppet", "reach", "lift")
SLOTS = tuple(key.title() for key in CAST)

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
# Keep the original directory and single-instance lock across the rename.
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
        self.hit = time.monotonic() - .25
        self.streak = 0
        self.celebration = -10
        self.game = None
        self.hand = False
        self.listeners = []
        self.blink_until = 0
        self.next_blink = time.monotonic() + random.uniform(2, 6)
        self.second_blink = False
        try:
            pref = json.loads(self.settings.read_text(encoding="utf-8"))
            if not isinstance(pref, dict):
                pref = {}
        except (ValueError, OSError):
            pref = {}
        self.load_art(pref.get("character"))
        self.period = pref.get("period") if pref.get("period") in PERIODS else "Lifetime"
        self.display_day = self.stats.today()
        record = pref.get("best", 0)
        self.best = record if type(record) is int and record > 0 else 0
        self.extras = pref.get("extras") is not False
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

    def characters(self):
        choices = {"duo": ("Mr. Garrison && Mr. Hat", BUNDLED),
                   "hat": ("Mr. Hat solo", BUNDLED / "hat")}
        choices.update({key: (label, BUNDLED / key) for key, label in CAST.items()})
        sprites = self.root / "sprites"
        if (sprites / "idle.png").is_file():
            choices["legacy"] = ("Custom sprites", sprites)
        for base, key in [(sprites, "pack"), (self.settings.parent / "characters", "local")]:
            if base.is_dir():
                for folder in sorted(base.iterdir()):
                    if (folder / "idle.png").is_file():
                        label = folder.name.replace("&", "&&")
                        choices[f"{key}/{folder.name}"] = (f"{label} (custom)", folder)
        return choices

    def load_art(self, selected=None):
        choices = self.characters()
        if selected is None and "legacy" in choices:
            selected = "legacy"
        if not isinstance(selected, str) or selected not in choices:
            selected = "duo"
        folder = choices[selected][1]
        if selected != "duo" and QPixmap(str(folder / "idle.png")).isNull():
            selected, folder = "duo", BUNDLED
        self.character = selected
        self.custom = selected not in ("duo", "hat") and selected not in CAST
        self.frames = {name: QPixmap(str(folder / f"{name}.png")) for name in POSES}
        self.blinks = {name: QPixmap(str(folder / f"{name}_blink.png")) for name in POSES}
        if self.blinks["idle"].isNull():
            self.blinks["idle"] = QPixmap(str(folder / "blink.png"))
        self.update()

    def import_character(self, slot):
        source, _ = QFileDialog.getOpenFileName(self, f"Select {slot} artwork", "", "PNG (*.png)")
        if not source:
            return
        if QPixmap(source).isNull():
            QMessageBox.warning(self, "Character", "Choose a readable PNG image.")
            return
        directory = self.settings.parent / "characters" / slot
        target = directory / "idle.png"
        if target.exists() and QMessageBox.question(
                self, "Character", f"Replace the saved artwork for {slot}?") != QMessageBox.Yes:
            return
        try:
            directory.mkdir(exist_ok=True, parents=True)
            temp = directory / "import.tmp"
            shutil.copyfile(source, temp)
            os.replace(temp, target)
        except OSError as exc:
            QMessageBox.warning(self, "Character", str(exc))
            return
        self.load_art(f"local/{slot}")
        self.preferences()

    def advance_blink(self, now):
        if now >= self.next_blink:
            self.blink_until = now + random.uniform(.10, .15)
            self.second_blink = not self.second_blink and random.random() < .14
            delay = random.uniform(.10, .19) if self.second_blink else random.uniform(2, 6)
            self.next_blink = self.blink_until + delay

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
            tmp = self.settings.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(x=self.x(), y=self.y(), size=self.percent,
                                           best=self.best, extras=self.extras,
                                           character=self.character, period=self.period)), encoding="utf-8")
            os.replace(tmp, self.settings)
            self.pos_error = ""
        except OSError:
            self.pos_error = "Settings could not be saved"

    def set_period(self, period):
        self.period = period
        self.preferences()
        self.update()

    def show_history(self):
        dialog = History(self)
        dialog.exec()
        dialog.deleteLater()

    def shutdown(self):
        self.timer.stop()
        self.autosave.stop()
        for listener in self.listeners:
            listener.stop()
        self.save()
        self.preferences()

    def tick(self):
        now = time.monotonic()
        today = self.stats.today()
        if today != self.display_day:
            self.display_day = today
            self.update()
        old, new = total(self.last), self.stats.snapshot()
        count = total(new)
        if count > old:
            self.streak = (self.streak if now-self.hit < .65 else 0) + count-old
            if count//500 > old//500:
                self.celebration = now
            self.hand = not self.hand
            self.hit = now
            self.last = new
        idle = now-self.hit
        self.advance_blink(now)
        if idle >= .65:
            self.streak = 0
        if self.game and not self.game.lives and now > self.game.feedback+3:
            self.game = None
        moving = idle < .2 or bool(self.game)
        if self.extras:
            moving |= (self.streak >= 4 or now-self.celebration < 1.7 or
                       (not self.custom and (idle > 15 or 5 <= idle < 8)))
        # Slow down the breathing animation when the desk is otherwise still.
        sleeping = idle > 15 and not self.game and (idle-5)%23 >= 3
        state = (moving, self.problem, self.streak >= 4, bool(self.game), now < self.blink_until,
                 int(now*10) if moving and sleeping else None)
        if state != getattr(self, "_paint_state", None) or (moving and not sleeping):
            self._paint_state = state
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        now = time.monotonic()
        age = now - self.hit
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
            name = "idle"
            frame = self.frames["idle"]
            bounce = 4*depth
        asleep = self.extras and not self.game and age > 15
        if self.extras and (now < self.blink_until or (asleep and not self.custom)):
            if not self.blinks[name].isNull():
                frame = self.blinks[name]
        width, height = self.width(), self.height()-32
        if not frame.isNull():
            scale = min(width/frame.width(), height/frame.height())
            w, h = frame.width()*scale, frame.height()*scale
            p.drawPixmap(QRectF((width-w)/2, height-h+bounce, w, h), frame, QRectF(frame.rect()))
        if self.extras or self.game:
            p.save()
            p.setClipRect(0, 0, width, height)
            p.scale(width/340, height/222)
            effects(p, now, age, self.streak if self.extras else 0,
                    self.celebration if self.extras else -10, self.character, self.game)
            p.restore()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#242233"))
        p.drawRoundedRect(2, height, width-4, 31, 10, 10)
        v = self.last if self.period == "Lifetime" else self.stats.snapshot(self.period)
        keys = f"ABC {v['letters']:,}   Keys {v['keystrokes']:,}"
        if self.period != "Lifetime":
            keys = f"{self.period}   " + keys
        clicks = f"L {v['left']:,}   R {v['right']:,}   M {v['middle']:,}"
        status = self.problem or self.pos_error
        if not status and self.game:
            g = self.game
            if g.lives:
                lives = "1 life" if g.lives == 1 else f"{g.lives} lives"
                status = f"Click on green   •   {g.score} pts\n{lives}   •   Best {self.best}"
            else:
                status = f"Game over   •   {g.score} pts\nBest {self.best}   •   Click to retry"
        if not status and not self.stats.enabled:
            status = "Paused - Right-click to resume"
        label = status or f"{keys}   {clicks}"
        font = QFont("Segoe UI", -1, QFont.DemiBold)
        font.setPixelSize(min(15, max(11, width//19)))
        p.setFont(font)
        if "\n" in label or p.fontMetrics().horizontalAdvance(label) > width-14:
            font.setPixelSize(11)
            p.setFont(font)
            if not status:
                label = keys + "\n" + clicks
        p.setPen(QColor("#fff6dc"))
        if status:
            p.drawText(6, height, width-12, 31, Qt.AlignCenter | Qt.TextWordWrap, label)
        else:
            lines = label.splitlines()
            for i, text in enumerate(lines):
                p.save()
                p.translate(width/2, height+(i+.5)*31/len(lines))
                p.scale(min(1, (width-12)/max(1, p.fontMetrics().horizontalAdvance(text))), 1)
                p.drawText(-2*width, -9, 4*width, 18, Qt.AlignCenter, text)
                p.restore()
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.game:
                now = time.monotonic()
                if not self.game.lives:
                    self.game = Chalk(now)
                    return
                self.game.tap(now)
                if self.game.score > self.best:
                    self.best = self.game.score
                    self.preferences()
                if self.game.success and self.game.score and self.game.score % 5 == 0:
                    self.celebration = now
                self.update()
                return
            self.windowHandle().startSystemMove()

    def transfer(self, restore):
        try:
            if self.stats.error:
                raise ValueError(self.stats.error)
            if restore:
                path, _ = QFileDialog.getOpenFileName(self, "Load totals (keep higher counts)",
                                                      "", "Stats (*.json)")
                if path:
                    self.stats.merge(Path(path))
                    self.last = self.stats.snapshot()
            else:
                name = time.strftime("Widget-stats-%Y%m%d-%H%M%S.json")
                path, _ = QFileDialog.getSaveFileName(self, "Export totals", name,
                                                      "Stats (*.json)", options=QFileDialog.DontConfirmOverwrite)
                if path:
                    with Path(path).open("x", encoding="utf-8") as out:
                        json.dump(self.stats.export(), out, indent=2)
        except FileExistsError:
            QMessageBox.warning(self, "Export totals", "Choose a new file name to keep your existing backup.")
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Totals", str(exc))

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        history = menu.addAction("Activity history…")
        period_menu = menu.addMenu("Show counters for")
        periods = {}
        for key, label in zip(PERIODS, CURRENT):
            action = period_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self.period == key)
            periods[action] = key
        menu.addSeparator()
        play = menu.addAction("End Chalk Challenge" if self.game else
                              f"Play Chalk Challenge  (best {self.best})")
        fun = menu.addAction("Extra animations")
        fun.setCheckable(True)
        fun.setChecked(self.extras)
        menu.addSeparator()
        cast = menu.addMenu("Characters")
        actors = {}
        actors_group = QActionGroup(cast)
        for key, (label, directory) in self.characters().items():
            action = cast.addAction(QIcon(str(directory / "idle.png")), label)
            actors_group.addAction(action)
            action.setCheckable(True)
            action.setChecked(key == self.character)
            actors[action] = key
        cast.addSeparator()
        add = cast.addMenu("Add or replace from PNG")
        imports = {add.addAction(slot + "…"): slot for slot in SLOTS}
        browse = cast.addAction("Open character folders")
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
        data = menu.addMenu("My data")
        export = data.addAction("Export totals and history…")
        restore = data.addAction("Import stats (keep higher counts)…")
        folder = data.addAction("Open stats folder")
        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        chosen = menu.exec(event.globalPos())
        if chosen == history:
            self.show_history()
        elif chosen in periods:
            self.set_period(periods[chosen])
        elif chosen in actors:
            self.load_art(actors[chosen])
            self.preferences()
        elif chosen in imports:
            self.import_character(imports[chosen])
        elif chosen == browse:
            directory = self.settings.parent / "characters"
            directory.mkdir(exist_ok=True)
            os.startfile(directory)
        elif chosen == play:
            self.game = None if self.game else Chalk(time.monotonic())
        elif chosen == fun:
            self.extras = fun.isChecked()
            self.preferences()
        elif chosen == export or chosen == restore:
            self.transfer(chosen == restore)
        elif chosen in choices:
            self.set_size(choices[chosen])
        elif chosen == pause:
            self.stats.toggle()
        elif chosen == refresh:
            self.load_art(self.character)
        elif chosen == folder:
            self.save()
            os.startfile(self.settings.parent)
        elif chosen == quit_action:
            QApplication.quit()
        menu.deleteLater()
        self.update()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SouthParkWidget")
    if "--self-test" in sys.argv:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            widget = Widget(data=Path(folder))
            widget.start_hooks()
            widget.stats.key(65, True)
            widget.tick()
            app.processEvents()
            ok = all(h.is_alive() for h in widget.listeners) and not widget.frames["idle"].isNull()
            for key in ("hat", "duo", *CAST):
                widget.load_art(key)
                widget.blink_until = time.monotonic() + 1
                ok = ok and widget.character == key and not widget.grab().isNull()
                ok = ok and all(not pic.isNull() for pic in widget.frames.values())
                ok = ok and all(not pic.isNull() for pic in widget.blinks.values())
            widget.game = Chalk(time.monotonic())
            ok = ok and not widget.grab().isNull()
            history = History(widget)
            history.select("Week")
            ok = ok and len(history.bars.rows) == 7 and not history.grab().isNull()
            widget.shutdown()
            if not ok or not Counters(Path(folder) / "stats.json").values["letters"]:
                raise SystemExit(1)
        return
    DATA.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(DATA / "widget.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "SouthParkWidget", "Widget already running or data folder locked.")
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
