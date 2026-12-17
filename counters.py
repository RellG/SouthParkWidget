"""Local aggregate counters. The hook never translates a key into text."""
import json
import os
from datetime import date, timedelta
from calendar import monthrange
from pathlib import Path
from threading import Lock

FIELDS = ("letters", "keystrokes", "left", "right", "middle")


def validate(data):
    if not isinstance(data, dict) or any(
        type(data.get(k)) is not int or data[k] < 0 for k in FIELDS
    ):
        raise ValueError("Invalid counters")
    return {k: data[k] for k in FIELDS}


def read_stats(path):
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Unexpected stats file size")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    totals = validate(data)
    days = data.get("days", {})
    if not isinstance(days, dict):
        raise ValueError("Invalid daily history")
    for key, row in days.items():
        if date.fromisoformat(key).isoformat() != key:
            raise ValueError("Invalid date")
        days[key] = validate(row)
    if any(sum(row[k] for row in days.values()) > totals[k] for k in FIELDS):
        raise ValueError("Daily history exceeds lifetime counts")
    return totals, days


def bounds(period, day):
    if period == "Week":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6)
    if period == "Month":
        return day.replace(day=1), day.replace(day=monthrange(day.year, day.month)[1])
    return day, day


def write_totals(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


class Counters:
    def __init__(self, path: Path, today=date.today):
        self.path = path
        self.today = today
        self.days = {}
        self.lock = Lock()
        self.down = set()
        self.enabled = True
        self.dirty = False
        self.error = ""
        self.values = dict.fromkeys(FIELDS, 0)
        try:
            self.values, self.days = read_stats(path)
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            self.error = "Cannot read stats.json. Saving disabled to protect it."
        else:
            backup = path.with_name("stats.before-history.json")
            if not self.days and not backup.exists():
                try:
                    write_totals(backup, self.values)
                except OSError:
                    self.error = "Backup failed. Saving disabled."

    def merge(self, path):
        if self.error:
            raise ValueError(self.error)
        incoming, history = read_stats(path)
        with self.lock:
            for day, row in history.items():
                current = self.days.setdefault(day, dict.fromkeys(FIELDS, 0))
                for key in FIELDS:
                    current[key] = max(current[key], row[key])
            for key in FIELDS:
                self.values[key] = max(self.values[key], incoming[key],
                                       sum(row[key] for row in self.days.values()))
            self.dirty = True
        self.save()

    def _count(self, field, letter=False):
        day = self.today().isoformat()
        row = self.days.setdefault(day, dict.fromkeys(FIELDS, 0))
        for counts in (self.values, row):
            counts[field] += 1
            if letter:
                counts["letters"] += 1
        self.dirty = True

    def key(self, vk, pressed):
        with self.lock:
            if not pressed:
                self.down.discard(vk)
            elif self.enabled and vk not in self.down:
                self.down.add(vk)
                self._count("keystrokes", 65 <= vk <= 90)

    def keyboard_filter(self, message, data):
        if message in (0x100, 0x101, 0x104, 0x105):
            self.key(data.vkCode, message in (0x100, 0x104))
        # Skip pynput's character conversion. Windows still receives the event.
        return False

    def click(self, x, y, button, pressed):
        if pressed and button.name in ("left", "right", "middle"):
            with self.lock:
                if self.enabled:
                    self._count(button.name)

    def toggle(self):
        with self.lock:
            self.enabled = not self.enabled
            self.down.clear()

    def snapshot(self, period="Lifetime", day=None):
        with self.lock:
            if period == "Lifetime":
                return self.values.copy()
            first, last = bounds(period, day or self.today())
            counts = dict.fromkeys(FIELDS, 0)
            while first <= last:
                row = self.days.get(first.isoformat())
                if row:
                    for key in FIELDS:
                        counts[key] += row[key]
                first += timedelta(days=1)
            return counts

    def export(self):
        with self.lock:
            return {**self.values, "days": {day: row.copy() for day, row in self.days.items()}}

    def save(self):
        if self.error or not self.dirty:
            return
        data = self.export()
        write_totals(self.path, data)
        with self.lock:
            self.dirty = any(data[k] != self.values[k] for k in FIELDS) or data["days"] != self.days
