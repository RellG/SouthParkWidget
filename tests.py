import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from garrison_widget import QApplication, Widget, QPixmap, total
from counters import Counters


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
        self.assertEqual(json.loads(self.path.read_text()), expected)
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
        self.assertEqual(set(json.loads(settings.read_text())), {"x", "y", "size"})
        restored = Widget(self.root, self.root)
        self.assertEqual(restored.percent, 65)
        self.assertEqual(restored.pos(), widget.pos())
        restored.shutdown()

    def test_bundled_art(self):
        widget = Widget(self.root, self.root)
        for frame in widget.frames.values():
            self.assertFalse(frame.isNull())
            self.assertTrue(frame.hasAlphaChannel())
            self.assertEqual(frame.width(), 680)
        self.assertFalse(widget.custom)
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
