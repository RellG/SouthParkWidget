# MrGarrisonWidget

Mr. Garrison and Mr. Hat take turns hitting the mouse and keyboard as you work. This small Windows desktop widget is silent and has no speech bubbles.

**Special thanks to my colleague [Ronald W Sudol (@ObiRonKenobi)](https://github.com/ObiRonKenobi)** for creating [bongoStonks](https://github.com/ObiRonKenobi/bongoStonks), the inspiration for this widget.

![Mr. Garrison and Mr. Hat at their desk with input counters](widget.png)

## Run on Windows x64

1. Download [MrGarrisonWidget.exe](https://github.com/RellG/MrGarrisonWidget/releases/latest/download/MrGarrisonWidget.exe) and put it in its own folder. Python is bundled. The executable is unsigned and may be blocked by Windows or workplace policy.
2. Quit any older copy, then double-click the new executable. Drag the character to move it.
3. Right-click the character and choose **Size**. Choose 50%, 65%, 75%, 85%, 100% or 125%. The default is 75% (255 × 198 logical pixels). The widget remembers your size and position. You can also pause counting, reload sprites, open the stats folder or quit.

## Switch characters

Right-click the widget and open **Characters**. Choose the original **Mr. Garrison & Mr. Hat** duo, **Mr. Hat solo**, or one of the nine characters below. All 11 choices include random blinks during idle and typing, with occasional double blinks. Turn off **Extra animations** to disable blinking. Changing characters keeps your counters and game record, and the widget remembers your choice.

![Stan, Kyle and Cartman in row one. Kenny, Butters and Tweek in row two. Bebe, Jimmy and Chef in row three.](lineup.png)

Use **Characters → Add or replace from PNG** to add your own version of any of the nine characters. A transparent PNG gives you a bouncing character. Your import appears separately as a custom option, so you can switch back to the bundled artwork at any time.

For more characters, choose **Characters → Open character folders**. Create a folder named after each character and add `idle.png`. Reopen the menu to select it. For a blinking character, add a matching closed-eye `blink.png`. To blink during strikes, include the corresponding `hand_blink.png`, `puppet_blink.png`, `reach_blink.png` and `lift_blink.png`. Choose **Reload sprites** after changing files in the current folder.

## Take a break

Right-click and choose **Play Chalk Challenge**. Click anywhere on the widget when the center of the moving chalk crosses the green zone. Each hit makes the next one harder. You get three lives. Click the result to retry or wait three seconds to see your totals again. Right-click and choose **End Chalk Challenge** to stop early. Dragging is disabled during a round. Game clicks count like other mouse clicks unless counting is paused.

Keep less than 0.65 seconds between presses or clicks to fill the meter. At 12 in a row, Mr. Garrison puts on sunglasses. Every 500 combined keystrokes and clicks brings confetti. Leave the desk alone for five seconds to spot a paper airplane, or 15 seconds to catch him sleeping. Uncheck **Extra animations** for the original quiet desk. Custom sprites skip the face and paper plane effects.

## Keep your totals

Quit the old widget from its right-click menu before starting the update. On the same PC and Windows account, your counters load automatically. The first time this version reads an existing valid stats file it saves a separate copy as `stats.before-1.2.json`. Find both files under **My data → Open stats folder**.

To move your five totals to another PC, choose **My data → Export totals** and save a new JSON file. On the other PC, choose **My data → Import totals** and select that file. Import also accepts an old stats.json. It keeps the larger value for each counter, so repeated imports never add duplicate counts. The game record and preferences stay on the original PC.

## Artwork

The original duo and Mr. Hat solo use parts of a supplied screenshot. The nine additional characters are Qt vector drawings adapted from a second supplied lineup. This is an unofficial fan project. The characters belong to their respective rights holders. All frames in `frames/` are ready to use. Run `python render_frames.py --classmates` to rebuild the nine newer sets. Rebuilding the first two sets requires the original reference sheet, which is not distributed.

To replace the artwork, put full-scene transparent PNGs in `sprites/` beside the executable or script. Use matching canvases, ideally 680 × 444 pixels. **idle.png** activates custom art. **hand.png** and **puppet.png** are the alternating strikes. Optional **reach.png** and **lift.png** are the intermediate frames. Missing strikes use a slight bounce. Right-click and choose **Reload sprites** to see changes.

## What gets counted

While running, pynput hooks observe keyboard and mouse activity across Windows applications. **ABC** counts A–Z virtual-key presses including shortcuts. **Keys** counts all key presses including modifiers. Holding a key counts once until release. **L**, **R** and **M** count mouse button presses. The animation can combine simultaneous inputs into one frame. Counters still include each press.

Only five totals are saved to `%LOCALAPPDATA%\MrGarrisonWidget\stats.json` every two seconds when changed and on normal exit. Held key IDs stay in memory until release. The widget does not record typed text, sequences, mouse positions or application names. It makes no network requests. Position, size, animation preference and the best game score live in settings.json in the same directory.

## Run from source or develop

If Windows blocks the unsigned build, leave Application Control enabled. Use the source version where permitted. After setup, double-click `Launch.cmd` to start the widget without a console.

Use Python 3.12 on Windows. From PowerShell in this directory run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v tests
.\.venv\Scripts\python.exe garrison_widget.py
```

For a standalone build run

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name MrGarrisonWidget --add-data "frames;frames" --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 garrison_widget.py
Start-Process .\dist\MrGarrisonWidget.exe -ArgumentList '--self-test' -Wait -PassThru
```

The self-test starts both hooks, renders a frame and verifies a temporary stats file. Exit code 0 indicates success.
