# MrGarrisonWidget

A small Windows desktop companion inspired by [bongoStonks](https://github.com/ObiRonKenobi/bongoStonks). An original professor and a duck puppet take turns hitting the keyboard and mouse as you work.

![The widget with its speech bubble and input counters](widget.png)

## Run on Windows x64

1. Download [MrGarrisonWidget.exe](https://github.com/RellG/MrGarrisonWidget/releases/latest/download/MrGarrisonWidget.exe) and put it in its own folder. Python is bundled. The executable is unsigned.
2. Double-click it. The transparent widget starts just above the taskbar. Drag the character to move it.
3. Right-click the character to change audio modes, play a sample, pause counting, reload files, open the stats folder or quit. Quit saves the position.

## Add your own artwork and sound

Place these optional folders beside the executable or beside `garrison_widget.py` when running from source. Select **Reload sprites and sounds** after changing files.

- **sprites/idle.png** replaces the built-in drawing. **sprites/hand.png** and **sprites/puppet.png** are alternating action frames. Use full scenes on matching transparent canvases, ideally 340 × 222 pixels or a multiple. Missing action frames bounce the idle image.
- **sounds/Hello_class.wav** displays “Hello class” during playback. Use short PCM WAV files with descriptive names. A random clip plays on each audio trigger. Without a playable clip the widget uses Windows SAPI and original lines. No TV character artwork or recorded show dialogue is bundled.

| Mode | Behavior |
| --- | --- |
| No-Overlap | One voice at a time, at least 3.5 seconds between starts |
| Rapid-Fire Chaos | Up to four voices, at least 140 ms between starts |
| Chill Milestones | Every 100 combined keystrokes and clicks, skipping busy periods |
| Mute | Silent with animation and counting active |

## What gets counted

While running, pynput hooks observe keyboard and mouse activity across Windows applications. **ABC** counts A–Z virtual-key presses including shortcuts. **Keys** counts all key presses including modifiers. Holding a key counts once until release. **L**, **R** and **M** count mouse button presses. The animation can combine simultaneous inputs into one frame. Counters still include each press.

Only five totals are saved to `%LOCALAPPDATA%\MrGarrisonWidget\stats.json` every two seconds when changed and on normal exit. Held key IDs stay in memory until release. The widget does not record typed text, sequences, mouse positions or application names. It makes no network requests. Position and audio mode live in settings.json in the same directory. To reset counts, quit and rename stats.json.

## Run from source or develop

If Windows blocks the unsigned build, leave Application Control enabled. Use the source version where permitted. After setup, double-click `Launch.cmd` to start the widget without a console.

Use Python 3.12 on Windows. From PowerShell in this directory run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v tests
.\.venv\Scripts\python.exe garrison_widget.py
```

For a standalone build run

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name MrGarrisonWidget --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 garrison_widget.py
Start-Process .\dist\MrGarrisonWidget.exe -ArgumentList '--self-test' -Wait -PassThru
```

The self-test starts both hooks, renders a frame and verifies a temporary stats file. Exit code 0 indicates success.
