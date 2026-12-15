import os
import random

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
from pygame import mixer
from win32com.client import Dispatch

MODES = ("No-Overlap", "Rapid-Fire Chaos", "Chill Milestones", "Mute")
LINES = ("Class, take notes!", "That counts for extra credit.",
         "Excellent form!", "Pop quiz!", "Who taught the duck to type?")


class Voice:
    def __init__(self, folder, mode):
        self.folder = folder
        self.mode = mode if mode in MODES else MODES[0]
        self.next_time = 0
        self.voices = []
        self.reload()

    def reload(self):
        self.clips = list(self.folder.glob("*.wav"))

    def stop(self):
        if mixer.get_init():
            mixer.stop()
        for voice in self.voices:
            try:
                voice.Speak("", 3)
            except Exception:
                pass
        self.voices.clear()
        self.next_time = 0

    def play(self, now, before, after, preview=False):
        if self.mode == MODES[3] or now < self.next_time:
            return ""
        chaos = self.mode == MODES[1]
        if not preview and self.mode == MODES[2] and before // 100 == after // 100:
            return ""
        self.voices = [v for v in self.voices if not v.WaitUntilDone(0)]
        busy = len(self.voices) + (sum(mixer.Channel(i).get_busy() for i in range(4))
                                   if mixer.get_init() else 0)
        if busy >= (4 if chaos else 1):
            return ""
        self.next_time = now + (0.14 if chaos else 3.5 if self.mode == MODES[0] else 0)
        if self.clips:
            path = random.choice(self.clips)
            try:
                if not mixer.get_init():
                    mixer.init()
                    mixer.set_num_channels(4)
                sound = mixer.Sound(str(path))
                if sound.play() is not None:
                    return path.stem.replace("_", " ").replace("-", " ")
            except (OSError, RuntimeError, ValueError):
                pass
        line = random.choice(LINES)
        try:
            voice = Dispatch("SAPI.SpVoice")
            voice.Speak(line, 1)
            self.voices.append(voice)
        except Exception:
            return "Speech unavailable"
        return line
