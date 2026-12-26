# Changelog

## 2.0.0
### Added
- **Android app:** offline practice table, 8 drills and a hand-placed overlay. No internet permission, about 75 KB.
- **Practice table** (`P` or `--practice`): real pool physics with draw, follow and side spin, 8-ball, 9-ball and random
  layouts, 8 drills, undo and three guide levels.
- **Cue ball path** after contact, from draw to follow (`[` and `]`).
- **Bank finder** (`B`): every one-rail bank with the exact point on the rail.
- **Blocking balls** (right-click): blocked shots are skipped when the easiest pocket is picked.
- **Click-through mode** (`T`), named **profiles**, and undo / redo.
- Option to bounce lines at the ball edge, which is more accurate than the rail line.
- First-run notice that has to be accepted, plus DISCLAIMER, TERMS, PRIVACY and THIRD_PARTY_NOTICES.
- 3D videos rendered from the app's own physics engine (`tools/video`).
### Changed
- The cut angle is measured to the ghost ball, which is correct for close shots.
### Fixed
- `Esc` could leave a hidden process running.
- The theme swatches in the settings panel lost their styling.
- The release now includes the GPL text and notices that the bundled PyQt5 requires.

## 1.1.0
### Added
- **Ghost ball + cut angle:** picks the easiest pocket for the object ball, draws the ghost position and angle.
- **Shot HUD** with lock state, cut angle, pocket, difficulty, bank count and "pocketed" indicator.
- **7 colour themes** with one-click swatches (`C` to cycle) plus the custom colour picker.
- **Animations:** flowing light pulses, pulsing pocket lock-on ring, animated ghost guide, toast notifications.
- Hotkeys: `X` swap balls, `G` ghost, `H` HUD, `A` animations, `R` reset, `F1`/`?` help overlay, `F11` fullscreen.
- Redesigned dark settings panel; "C"/"8" labels on the markers.
- CLI flags: `--version`, `--no-animation`, `--fullscreen`, `--reset-config`.
- `tools/render_assets.py` regenerates all README screenshots and the demo GIF.
- Windows `.exe` release workflow, issue/PR templates, Code of Conduct, `.editorconfig`.
### Changed
- README rewritten with banner, demo GIF, gallery, FAQ, maths explainer and roadmap.
- Settings panel now stays in sync when settings are loaded; high-DPI scaling enabled.
- `app.py` simplified (shared flags dict, grip helpers); geometry helpers reused for snapping.
- Config accepts the new toggles (`ghost`, `hud`, `animate`, `snap`).
### Fixed
- Config permission test no longer fails on Windows.

## 1.0.0
### Security
- Config moved from `./pf_config.json` (working-directory dependent) to a per-user directory.
- Config is now size-limited, type/range validated, NaN/Inf rejected, and written atomically with 0600 perms.
- Loaded geometry is clamped so a bad file can't produce an unusable overlay.
- Replaced broad `except Exception` handling with specific exceptions and logging.
### Changed
- Restructured into `src/pool_aim` package (`geometry`, `config`, `app`); `python aim.py` still works.
- Menu switches now reflect loaded settings.
- Screenshots compressed (7 MB -> ~1 MB) and renamed.
### Added
- pyproject.toml, requirements.txt, unit/smoke tests, CI (ruff, pytest, bandit, pip-audit, CodeQL),
  Dependabot, SECURITY.md, CONTRIBUTING.md, .gitignore.
