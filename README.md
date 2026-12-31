# Pixel Buddy

A tiny lynx-point Siamese cat that lives on your Windows desktop. 128 × 128 px, always on top, works offline.

## Install it

Run `release/PixelBuddy-Setup-1.2.0.exe`. The installer is not code-signed, so Windows SmartScreen may say
"Windows protected your PC": choose **More info**, then **Run anyway**.

## Run or build it from source

You need Node.js 22.12 or newer. In this folder:

```bash
npm install
```

```bash
npm start
```

Build the Windows installer (written to `release/`):

```bash
npm run dist
```

Run the tests:

```bash
npm test
```

## Living with your buddy

| You do | Buddy does |
| --- | --- |
| Click | Follows your cursor. Click it again and it stops and stays there |
| Double-click | Gets affectionate and purrs |
| Click and hold | Leans into a head rub until you let go |
| Drag | Dangles, then lands where you drop it. Shake it and it gets scared |
| Move the cursor nearby | Looks at it, sometimes bats at it or chases it |
| Right-click | Opens the menu |

- **Interactions** in the menu makes the cat do any of its interactions right away.
- **Move Buddy** in the menu lifts the cat onto the cursor; click to put it down.
- **Hide Buddy**, and closing with Alt+F4, send it to the tray. Click the tray icon to bring it back. Only **Exit** quits.
- Clicks on the empty area around the cat go through to whatever is underneath.
- Happiness, energy, affection and hunger change over time and steer what it does. They are saved with your settings and
  the cat's position in `%APPDATA%\pixel-buddy\buddy.json`.

## How it is organised

```
main.js                 windows, tray, native menu, saving, everything that touches Windows
preload.js              the short list of calls the pages may make
lib/                    screen maths and the settings file (unit-tested)
src/app.js              page start-up and clock
src/buddy.js            the cat: ties the engine parts together
src/engine/             animation, state-machine, personality, movement, interactions, autonomous, sound
src/ui/                 menu, settings window
src/assets/animations.json   every animation: frames, fps, looping, priority, effect, transitions
src/assets/<group>/<animation>/*.png   64 × 64 transparent frames
tools/                  scripts that generate the sprites, icon and sounds
tests/                  unit tests, and an end-to-end test that drives the real app
```

### Animations

`animations.json` is the single source of truth. Per animation: `status`, `category`, `fps`, `loop`, `priority`, `frames`,
and optionally `hold` (how many ticks each frame lasts), `repeat`, `effect`, `faces` and `flips`.

To add one that is not drawn yet, use `"status": "pending"` with `"frames": []`. The app then skips it; it never substitutes
another sprite. The same happens, with a console warning, if a PNG is missing. Nothing is pending at the moment.

"Random wandering" is a behaviour (`wander` in `autonomous.js`) made of the walk, turn and sit animations.

### Regenerating art and sound

Only needed if you change them. Requires Python with `pillow numpy scipy`:

```bash
npm run sprites
```

```bash
npm run sounds
```

The sprites are cut from `tools/sprites/reference-sheet.webp`, posed frame by frame, and reduced to 64 × 64 with one shared
palette. `python tools/sprites/check.py sheet.png` draws every frame on one page. The sounds are synthesised, not recorded.
