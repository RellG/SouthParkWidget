"""Local aggregate counters. The hook never translates a key into text."""
import json
import os
from pathlib import Path
from threading import Lock

FIELDS = ("letters", "keystrokes", "left", "right", "middle")


class Counters:
    def __init__(self, path: Path):
        self.path = path
        self.lock = Lock()
        self.down = set()
        self.enabled = True
        self.dirty = False
        self.error = ""
        self.values = dict.fromkeys(FIELDS, 0)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or any(
                type(data.get(k, 0)) is not int or data.get(k, 0) < 0 for k in FIELDS
            ):
                raise ValueError
            self.values.update({k: data.get(k, 0) for k in FIELDS})
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            self.error = "Cannot read stats.json. Saving disabled to protect it."

    def key(self, vk, pressed):
        with self.lock:
            if not pressed:
                self.down.discard(vk)
            elif self.enabled and vk not in self.down:
                self.down.add(vk)
                self.values["keystrokes"] += 1
                self.values["letters"] += int(65 <= vk <= 90)
                self.dirty = True

    def keyboard_filter(self, message, data):
        if message in (0x100, 0x101, 0x104, 0x105):
            self.key(data.vkCode, message in (0x100, 0x104))
        # Skip pynput's character conversion. Windows still receives the event.
        return False

    def click(self, x, y, button, pressed):
        if pressed and button.name in ("left", "right", "middle"):
            with self.lock:
                if self.enabled:
                    self.values[button.name] += 1
                    self.dirty = True

    def toggle(self):
        with self.lock:
            self.enabled = not self.enabled
            self.down.clear()

    def snapshot(self):
        with self.lock:
            return self.values.copy()

    def save(self):
        if self.error or not self.dirty:
            return
        data = self.snapshot()
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)
        with self.lock:
            self.dirty = data != self.values
