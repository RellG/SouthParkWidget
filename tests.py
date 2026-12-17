import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from garrison_widget import QApplication, Widget, QPixmap, total
from counters import Counters, bounds
from history import History
from classmates import CAST
from recess import Chalk
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "stats.json"

    def test_counts(self):
        c = Counters(self.path)
        for code in (160, 65, 49, 65):
            key = SimpleNamespace(vkCode=code)
            for _ in range(12):
                self.assertFalse(c.keyboard_filter(0x100, key))
            c.keyboard_filter(0x101, key)
        for name in ("left", "middle", "right", "x1"):
            for down in (True, False):
                c.click(10, 20, SimpleNamespace(name=name), down)
        c.toggle()
        c.key(65, True)
        c.click(0, 0, SimpleNamespace(name="left"), True)
        c.save()
        expected = dict(letters=2, keystrokes=4, left=1, right=1, middle=1)
        self.assertEqual(json.loads(self.path.read_text())["days"], {date.today().isoformat(): expected})
        self.assertEqual(Counters(self.path).snapshot(), expected)
        self.assertEqual(total(expected), 7)

    def test_bad_file(self):
        self.path.write_text("{")
        c = Counters(self.path)
        c.key(65, True)
        c.save()
        self.assertTrue(c.error)
        self.assertEqual(self.path.read_text(), "{")

    def test_size_and_legacy_settings(self):
        settings = self.root / "settings.json"
        settings.write_text('{"mode": "Mute", "x": 10, "y": 10}')
        widget = Widget(self.root, self.root)
        self.assertEqual(widget.width(), 255)
        self.assertEqual(widget.height(), 198)
        for size in (50, 65, 75, 85, 100, 125):
            widget.set_size(size)
            self.assertEqual(widget.width(), round(340*size/100))
            self.assertFalse(widget.grab().isNull())
        widget.set_size(65)
        widget.shutdown()
        self.assertEqual(set(json.loads(settings.read_text())),
                         {"x", "y", "size", "best", "extras", "character", "period"})
        restored = Widget(self.root, self.root)
        self.assertEqual(restored.percent, 65)
        self.assertEqual(restored.pos(), widget.pos())
        restored.shutdown()

    def test_upgrade_and_transfer(self):
        original = dict(letters=1200, keystrokes=2345, left=910, right=90, middle=4)
        self.path.write_text(json.dumps(original))
        widget = Widget(self.root, self.root)
        self.assertEqual(widget.last, original)
        widget.stats.key(65, True)
        widget.save()
        backup = self.root / "stats.before-history.json"
        self.assertEqual(json.loads(backup.read_text()), original)
        export = self.root / "transfer.json"
        with patch("garrison_widget.QFileDialog.getSaveFileName", return_value=(str(export), "")):
            widget.transfer(False)
        self.assertEqual(json.loads(export.read_text()), widget.stats.export())
        export.write_text(json.dumps(dict(original, left=950)))
        with patch("garrison_widget.QFileDialog.getOpenFileName", return_value=(str(export), "")):
            widget.transfer(True)
            widget.transfer(True)
        widget.shutdown()
        self.assertEqual(Counters(self.path).snapshot(),
                         dict(original, left=950, letters=1201, keystrokes=2346))
        self.assertEqual(json.loads(backup.read_text()), original)
        export.write_text('{"letters": -1}')
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            widget.stats.merge(export)
        self.assertEqual(self.path.read_bytes(), before)

    def test_calendar_boundaries(self):
        day = date(2024, 12, 29)
        c = Counters(self.path, lambda: day)
        c.key(65, True)
        day = date(2024, 12, 30)
        c.key(65, True)
        c.key(66, True)
        self.assertEqual(c.snapshot("Week")["letters"], 1)
        self.assertEqual(c.snapshot("Month")["letters"], 2)
        day = date(2025, 1, 1)
        c.click(0, 0, SimpleNamespace(name="middle"), True)
        self.assertEqual(c.snapshot("Day")["letters"], 0)
        self.assertEqual(c.snapshot("Week")["letters"], 1)
        self.assertEqual(c.snapshot("Month")["letters"], 0)
        self.assertEqual(c.snapshot("Month")["middle"], 1)
        self.assertEqual(c.snapshot()["letters"], 2)
        self.assertEqual(bounds("Month", date(2024, 2, 1))[1], date(2024, 2, 29))
        c.save()
        restored = Counters(self.path, lambda: day)
        self.assertEqual(restored.export(), c.export())
        restored.merge(self.path)
        self.assertEqual(restored.export(), c.export())

    def test_history_view_and_upgrade(self):
        original = dict(letters=1000, keystrokes=1500, left=600, right=13, middle=6)
        self.path.write_text(json.dumps(original))
        widget = Widget(self.root, self.root)
        widget.stats.today = lambda: date(2024, 3, 1)
        self.assertEqual(total(widget.stats.snapshot("Month")), 0)
        widget.stats.key(65, True)
        h = History(widget)
        h.select("Week")
        self.assertEqual(len(h.bars.rows), 7)
        h.select("Month")
        h.shift(-1)
        self.assertEqual(len(h.bars.rows), 29)
        self.assertEqual(h.numbers["letters"].text(), "0")
        h.shift(1)
        self.assertEqual(h.numbers["letters"].text(), "1")
        h.pin_period()
        widget.shutdown()
        restored = Widget(self.root, self.root)
        self.assertEqual(restored.period, "Month")
        self.assertEqual(restored.last["letters"], 1001)
        self.assertEqual(restored.stats.snapshot("Day", date(2024, 3, 1))["letters"], 1)
        restored.shutdown()

    def test_bad_history_keeps_file(self):
        data = dict.fromkeys(("letters", "keystrokes", "left", "right", "middle"), 1)
        data["days"] = {"2023-02-29": data.copy()}
        self.path.write_text(json.dumps(data))
        c = Counters(self.path)
        c.key(65, True)
        c.save()
        self.assertTrue(c.error)
        self.assertEqual(json.loads(self.path.read_text()), data)

    def test_chalk(self):
        g = Chalk(0)
        self.assertAlmostEqual(g.position(.675), 170)
        g.tap(.675)
        self.assertEqual(g.score, 1)
        g.tap(.68)
        self.assertEqual(g.lives, 3)
        for _ in range(3):
            g.tap(g.start)
        self.assertEqual(g.lives, 0)

    def test_game_and_effects(self):
        widget = Widget(self.root, self.root)
        with patch("garrison_widget.time.monotonic", return_value=100):
            widget.game = Chalk(99.325)
            QTest.mouseClick(widget, Qt.LeftButton)
            self.assertEqual(widget.best, 1)
            self.assertFalse(widget.grab().isNull())
            widget.game = None
            widget.hit = 99.95
            widget.streak = 15
            widget.celebration = 99.6
            active = widget.grab().toImage()
            widget.extras = False
            self.assertNotEqual(widget.grab().toImage(), active)
        widget.shutdown()
        restored = Widget(self.root, self.root)
        self.assertEqual(restored.best, 1)
        self.assertFalse(restored.extras)
        restored.shutdown()

    def test_bundled_art(self):
        widget = Widget(self.root, self.root)
        for frame in widget.frames.values():
            self.assertFalse(frame.isNull())
            self.assertTrue(frame.hasAlphaChannel())
            self.assertEqual(frame.width(), 680)
        self.assertFalse(widget.custom)
        widget.shutdown()

    def test_blink_cycle(self):
        widget = Widget(self.root, self.root)
        widget.hit = 99
        widget.next_blink = 100
        with patch("garrison_widget.time.monotonic", return_value=100), \
                patch("garrison_widget.random.random", return_value=0):
            for key in ("duo", "hat", *CAST):
                widget.load_art(key)
                self.assertTrue(all(not f.isNull() for f in widget.blinks.values()))
                widget.blink_until = 0
                normal = widget.grab().toImage()
                widget.blink_until = 101
                self.assertNotEqual(normal, widget.grab().toImage())
            widget.advance_blink(100)
            self.assertTrue(100.10 <= widget.blink_until <= 100.15)
            self.assertTrue(100.20 <= widget.next_blink <= 100.34)
            widget.advance_blink(widget.next_blink)
            self.assertGreaterEqual(widget.next_blink-widget.blink_until, 2)
        widget.shutdown()

    def test_full_cast(self):
        widget = Widget(self.root, self.root)
        self.assertEqual(len(widget.characters()), 11)
        widget.stats.key(65, True)
        widget.best = 17
        for key in CAST:
            with self.subTest(character=key):
                widget.load_art(key)
                self.assertEqual(widget.character, key)
                self.assertFalse(widget.custom)
                self.assertEqual(widget.stats.snapshot()["letters"], 1)
                for name, frame in widget.frames.items():
                    self.assertTrue(frame.hasAlphaChannel())
                    self.assertEqual((frame.width(), frame.height()), (680, 444))
                    self.assertNotEqual(frame.toImage(), widget.blinks[name].toImage())
                widget.streak = 12
                self.assertFalse(widget.grab().isNull())
        widget.shutdown()
        restored = Widget(self.root, self.root)
        self.assertEqual(restored.character, "chef")
        self.assertEqual(restored.best, 17)
        self.assertEqual(restored.last["letters"], 1)
        restored.shutdown()

    def test_switch_and_import(self):
        widget = Widget(self.root, self.root)
        widget.stats.key(65, True)
        widget.best = 8
        widget.load_art("hat")
        widget.shutdown()
        widget = Widget(self.root, self.root)
        self.assertEqual(widget.character, "hat")
        self.assertEqual(widget.best, 8)
        self.assertEqual(widget.last["letters"], 1)
        png = self.root / "sample.png"
        widget.frames["idle"].save(str(png))
        with patch("garrison_widget.QFileDialog.getOpenFileName", return_value=(str(png), "")):
            widget.import_character("Stan")
        self.assertEqual(widget.character, "local/Stan")
        self.assertTrue(widget.custom)
        png.unlink()
        folder = self.root / "characters" / "Stan"
        self.assertTrue((folder / "idle.png").exists())
        widget.shutdown()
        widget = Widget(self.root, self.root)
        self.assertEqual(widget.character, "local/Stan")
        (folder / "idle.png").unlink()
        widget.load_art(widget.character)
        self.assertEqual(widget.character, "duo")
        widget.shutdown()

    def test_frames(self):
        widget = Widget(self.root, self.root)
        widget.stats.key(65, True)
        widget.tick()
        self.assertTrue(widget.hand)
        widget.stats.key(66, True)
        widget.tick()
        self.assertFalse(widget.hand)
        (self.root / "sprites").mkdir()
        pic = QPixmap(100, 100)
        pic.fill()
        pic.save(str(self.root / "sprites/idle.png"))
        widget.load_art()
        self.assertTrue(widget.custom)
        self.assertFalse(widget.frames["idle"].isNull())
        self.assertFalse(widget.grab().isNull())
        widget.shutdown()


if __name__ == "__main__":
    unittest.main()
