import json
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from garrison_widget import QApplication, Widget, QPixmap, total
from counters import Counters
from voice import Voice, MODES, mixer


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

    @patch("voice.Dispatch")
    def test_modes(self, dispatch):
        dispatch.return_value.WaitUntilDone.return_value = False
        v = Voice(self.root, MODES[0])
        self.assertTrue(v.play(1, 0, 1))
        self.assertFalse(v.play(6, 1, 2))
        v.stop()
        v.mode = MODES[1]
        self.assertEqual(sum(bool(v.play(i, i, i+1)) for i in range(5)), 4)
        v.stop()
        v.mode = MODES[2]
        self.assertFalse(v.play(1, 98, 99))
        self.assertTrue(v.play(2, 99, 101))
        v.mode = MODES[3]
        self.assertFalse(v.play(3, 199, 200))

    def test_clip(self):
        with wave.open(str(self.root / "Hello_class.wav"), "wb") as f:
            f.setparams((1, 2, 22050, 0, "NONE", ""))
            f.writeframes(bytes(22050))
        with patch.dict("os.environ", SDL_AUDIODRIVER="dummy"):
            v = Voice(self.root, MODES[0])
            self.assertEqual(v.play(1, 0, 1), "Hello class")
            self.assertTrue(mixer.get_busy())
            v.stop()
            mixer.quit()

    def test_frames(self):
        widget = Widget(self.root, self.root)
        widget.voice.mode = "Mute"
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
        self.assertFalse(widget.frames["idle"].isNull())
        self.assertFalse(widget.grab().isNull())
        widget.shutdown()


if __name__ == "__main__":
    unittest.main()
