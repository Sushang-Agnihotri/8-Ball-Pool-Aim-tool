<div align="center">

<img src="docs/images/banner.svg" alt="Pool Aim" width="100%">

[![CI](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/actions/workflows/ci.yml/badge.svg)](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/actions/workflows/ci.yml)
[![CodeQL](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/actions/workflows/codeql.yml/badge.svg)](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Android-lightgrey)
[![Downloads](https://img.shields.io/github/downloads/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/total)](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/releases)
![Passive](https://img.shields.io/badge/passive%20overlay-no%20screen%20reading-brightgreen)

**Learn to see the shot: a practice table with real physics, and a transparent overlay with lines you place by hand.**
Free for Windows, macOS, Linux and Android. No ads, no account, no internet access.

[**⬇ Download for Windows or Android**](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/releases/latest)

[<img src="docs/video/cut-shot.webp" alt="A cut shot played by the physics engine: the 8 ball goes in where the guide line says" width="800">](docs/video/showreel.mp4)

<sub>3D render of the app's own physics engine, not a real table or a game. [Watch the full video](docs/video/showreel.mp4)</sub>

</div>

> **Please read before use.** This is a practice tool. Many online games, **including 8 Ball Pool**, forbid aiming
> aids and may ban accounts that use them. Use it for training, offline play, or where the rules allow it, never for
> money or prizes. You are responsible for how you use it. This project is **not affiliated with or endorsed by
> Miniclip** or any game company. Full text: [Disclaimer](DISCLAIMER.md) · [Terms](TERMS.md) · [Privacy](PRIVACY.md).

**What it never does:** read the screen, detect balls, move the mouse or tap, change a game, or connect to the internet.

## Contents

[Videos](#videos) · [Android app](#android-app) · [Practice table](#practice-table) · [Overlay features](#overlay-features) ·
[Gallery](#gallery) · [Install](#install) · [Quick start](#quick-start) · [Controls](#controls) ·
[How the maths works](#how-the-maths-works) · [Configuration](#configuration) · [FAQ](#faq) ·
[Development](#development) · [Legal](#legal)

## Videos

| Overlay: set it up, lock it, play the shot | Android app |
|---|---|
| [![Overlay on a 3D table](docs/video/overlay.webp)](docs/video/overlay.mp4) | [![Android practice table](docs/video/android.webp)](docs/video/android.mp4) |
| **Draw shot: the cue ball comes back** | **Full-power break** |
| [![Draw shot](docs/video/draw-shot.webp)](docs/video/draw-shot.mp4) | [![Break](docs/video/break.webp)](docs/video/break.mp4) |

<sub>Click a clip for the full-quality file. The 3D scenes are rendered in Blender, and every ball movement comes from
[`physics.py`](src/pool_aim/physics.py). The Android clip is a recording of the app in an emulator.</sub>

## Android app

<img src="docs/images/android-home.png" alt="Home screen" width="200"> <img src="docs/images/android-practice.png" alt="Practice table on Android" width="560">

- **Practice table** with aiming guides, spin, power, fine aim and undo. Works fully offline.
- **8 drills**, from a straight pot to banks and traffic, with saved progress.
- **Overlay** with lines you line up by hand: ghost ball, cut angle, banks, bank finder. Lock it and touches go to the
  app underneath.
- **About 75 KB.** No ads, no account, and **no internet permission**, so it cannot send anything.

**Install:** download `PoolAim-android.apk` from [Releases](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/releases/latest), open it, and allow
installing from your browser or file app when Android asks. Needs Android 7 or newer. It is not on the Play Store, so
Play Protect may show a warning for an unknown app. The SHA-256 of the file is in the release notes, and you can
[build it yourself](android/README.md).

## Practice table

Press `P` in the desktop app, or start it with `--practice`.

![Practice table](docs/images/practice.png)

- Real pool physics: sliding and rolling cloth friction, draw, stun, follow, side spin off the cushions, pocket jaws.
- Drag back and release to shoot, or set the power with the wheel and press `Space`.
- 8-ball, 9-ball and random layouts, 8 drills, undo, and three guide levels to wean yourself off the lines.

## Overlay features

| | |
|---|---|
| 🎯 **Aim line + banks** | Direct line, single bank and double bank (up to 4 rails) with rail-impact markers. |
| 👻 **Ghost ball + cut angle** | Picks the easiest *open* pocket, draws the ghost ball and shows the cut angle. |
| ↩️ **Cue ball path** *(new)* | Where the cue ball goes after contact, from full draw to full follow. |
| 🪞 **Bank finder** *(new)* | Every one-rail bank for the object ball, with the exact point on the rail. |
| 🚧 **Blocking balls** *(new)* | Right-click to mark balls in the way. Blocked shots are skipped. |
| 🖱️ **Click-through mode** *(new)* | Keep the lines visible while the mouse works in the window below. |
| 🗂️ **Profiles** *(new)* | Save a layout per screen or table size. |
| ⏪ **Undo / redo** *(new)* | `Ctrl+Z` / `Ctrl+Y`. |
| 📊 **Shot HUD** | Lock state, cut angle → pocket, difficulty, bank count. |
| 🎨 **7 colour themes** | Plus any colour you like. Press `C` to cycle. |
| 💾 **Safe settings** | Per-user, validated, atomically written. A bad file can never break the overlay. |
| 🧪 **Tested & scanned** | Unit tests, ruff, bandit, pip-audit, CodeQL and Dependabot in CI. |

## Gallery

| Ghost ball + cut angle | Bank shot |
|---|---|
| ![Ghost ball](docs/images/ghost-ball.png) | ![Bank shot](docs/images/bank-shot.png) |
| **Double bank** | **Pocket lines** |
| ![Double bank](docs/images/double-bank.png) | ![Pocket lines](docs/images/pocket-lines.png) |
| **Bank finder with a blocking ball** | **Aim line and banks together** |
| ![Bank finder](docs/images/bank-finder.png) | ![Overview](docs/images/hero.png) |
| **Settings panel** | **Built-in help (F1)** |
| ![Settings](docs/images/menu.png) | ![Help](docs/images/help.png) |

**Themes**

![Themes](docs/images/themes.png)

<sub>Screenshots are rendered over a synthetic table with `python tools/render_assets.py`, so they can be
regenerated after any visual change.</sub>

## Over another window

An early version on top of a live game window, to show how an overlay sits over another program. This is not a
recommendation to use it there, see the [disclaimer](DISCLAIMER.md). Game artwork belongs to its owner.

| Aim line | Bank shot | Double bank | Settings |
|---|---|---|---|
| ![](docs/images/real/single-aim.png) | ![](docs/images/real/bank-shot.png) | ![](docs/images/real/double-bank.png) | ![](docs/images/real/menu.png) |

## Install

| | |
|---|---|
| **Windows** | Download `PoolAim.exe` from [Releases](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/releases/latest) and run it |
| **Android** | Download `PoolAim-android.apk`, see [Android app](#android-app) |
| **macOS, Linux, or from source** | Python 3.9+ and the commands below |

```bash
git clone https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool.git
cd 8-Ball-Pool-Aim-tool
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download only from this repository. The app never asks for a game login, a password or a payment.

## Quick start

```bash
python aim.py                 # or: python -m pool_aim  /  pool-aim  (after `pip install -e .`)
python aim.py --practice      # the offline practice table
python aim.py --fullscreen    # overlay covers the whole screen
python aim.py --no-animation  # lighter on old machines
python aim.py --reset-config  # ignore the saved settings for this run
```

The first start shows a short notice that you have to accept. Then:

1. Drag the table and its white grips so the outline matches the real table's playing area.
2. Put **C** (cue ball marker) and **8** (object ball marker) on top of your balls.
3. Read the lines and the HUD. Press **Enter** to lock the table once aligned.
4. Press **F1** any time for the shortcut list.

## Controls

| Action | Input |
|---|---|
| Move table (unlocked) | Drag inside the table |
| Resize table (unlocked) | Drag the white grips |
| Pick up / drop cue (C) or object (8) ball | Click it, move, click again |
| Lock / unlock | `Enter` |
| Send last-moved ball to a pocket | `1`-`3` top row, `4`-`6` bottom row |
| Swap cue and object ball | `X` |
| Add / remove a blocking ball | Right-click |
| Bank finder | `B` |
| Cue ball: less / more follow | `[` / `]` |
| Undo / redo | `Ctrl+Z` / `Ctrl+Y` |
| Practice table | `P` |
| Click-through mode | `T`, leave with the small pill at the top |
| Toggle ghost ball + cut angle / HUD / animations | `G` / `H` / `A` |
| Cycle colour theme | `C` |
| Reset table and balls | `R` |
| Settings menu | `O` or the ☰ button |
| Cover the whole screen | `F11` |
| Save / load settings | `Ctrl+S` / `Ctrl+L` |
| Help overlay | `F1` or `?` |
| Cancel carry / close help / quit | `Esc` |

## How the maths works

```mermaid
flowchart LR
    A[Cue ball C] -->|aim direction| B[Object ball 8]
    B -->|reflect off rails| C[Bank 1]
    C --> D[Bank 2 ... up to 4]
    B -->|ghost ball method| E[Best pocket]
```

- **Banks:** the ray from the object ball is reflected off the four rails of your table rectangle (angle in = angle
  out), up to four times. If the last leg ends near a pocket it locks on.
- **Ghost ball:** to send the object ball to a pocket, the cue ball must arrive exactly two ball radii behind it on
  the pocket-to-object line. That point is drawn as the dotted ghost ball.
- **Cut angle:** the angle between *cue → ghost ball* and *object → pocket*. 0° is straight in; pockets needing more than
  80° are ignored.
- **Difficulty:** a rough score from cut angle (70%) and travel distance (30%).

- **Bank finder:** the pocket is mirrored in the rail. The straight line to the mirror image crosses the rail at the
  point to aim for.
- **Cue ball path:** a stunned ball leaves along the tangent line. Follow bends it forward, draw bends it back
  (5/7 tangent, 2/7 roll).

This lives in the pure, unit-tested [`geometry.py`](src/pool_aim/geometry.py). The practice table uses
[`physics.py`](src/pool_aim/physics.py). The Android app is a port, and its tests replay recorded desktop shots to
prove that both agree.

## Configuration

Settings are saved to a per-user config file, **not** the working directory:

| OS | Path |
|---|---|
| Windows | `%APPDATA%\pool-aim\config.json` |
| macOS | `~/Library/Application Support/pool-aim/config.json` |
| Linux | `$XDG_CONFIG_HOME/pool-aim/config.json` (default `~/.config/...`) |

Override with the `POOL_AIM_CONFIG` environment variable. The file is size-limited and every value is validated
on load; invalid values are ignored. Delete the file to reset to defaults.

## FAQ

**Will I get banned?** You can be, if the game forbids aiming aids, and many online games do. That the tool is only a
drawing does not change a game's rules. Nobody can promise that it is safe there. Practise with it instead.

**Can it aim or shoot for me, or detect the balls?** No, and such features are not accepted.

**Does it read my screen or the game?** No. It only draws. You line it up by eye.

**Why is the overlay not on top?** Toggle lock/unlock or click it. Some exclusive-fullscreen games hide all
overlays; use borderless/windowed mode.

**It looks tiny/huge on my 4K display.** High-DPI scaling is on by default. Resize the table with the grips and
save with `Ctrl+S`.

**Can I use my own colours?** Yes, the `…` swatch in the menu opens a colour picker.

**`ModuleNotFoundError: PyQt5`** Activate your virtualenv and `pip install -r requirements.txt`.

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
QT_QPA_PLATFORM=offscreen pytest      # PowerShell: $env:QT_QPA_PLATFORM="offscreen"; pytest
bandit -r src
pip-audit -r requirements.txt
python tools/render_assets.py         # regenerate docs/images
# videos: see the notes at the top of tools/video/scene.py and tools/video/compose.py
```

Project layout: `geometry.py` and `physics.py` (pure maths), `config.py`, `profiles.py` (safe persistence),
`legal.py` (first-run notice), `app.py` (overlay), `practice.py` (table), [`android/`](android/README.md) (Android app),
`tools/` (images, videos, Android test data). See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and
[CHANGELOG.md](CHANGELOG.md).

## Roadmap

- [x] Ghost ball, cut angle, difficulty HUD
- [x] Themes, animations, help overlay
- [x] Profiles, click-through mode, spin, practice table
- [x] Android app
- [ ] Pre-built macOS and Linux bundles
- [ ] More drills and your own saved layouts
- [ ] Translations

Ideas welcome via [issues](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/issues). If the project helps
you, a ⭐ makes my day.

## Legal

| | |
|---|---|
| [Disclaimer](DISCLAIMER.md) | Purpose, game rules, no affiliation, accuracy, liability |
| [Terms of use](TERMS.md) | What you acknowledge when you use the apps |
| [Privacy policy](PRIVACY.md) | Nothing is collected. What is stored on your device |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Licences of the parts inside the downloads |
| [License](LICENSE) | The source code is MIT. The Windows `.exe` as a whole is GPL v3 because it contains PyQt5 |

"8 Ball Pool" and "Miniclip" are trademarks of their owners and are used only to describe the type of game. Rights
holders can open an [issue](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/issues) and reasonable requests are handled quickly.
