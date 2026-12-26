# Contributing

1. Fork and create a branch.
2. `pip install -e ".[dev]"`
3. Make changes; keep pure logic in `geometry.py`/`config.py` with tests.
4. Run `ruff check . && ruff format . && pytest && bandit -r src` before opening a PR.
5. Describe the change and how you tested it.

UI changes: run `python tools/render_assets.py` and include the updated screenshots in your PR.
Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

Maths changes: after editing `geometry.py` or `physics.py`, port the change to Kotlin in `android/` and run
`python tools/make_parity.py`. Android checks: `cd android && ./gradlew testDebugUnitTest lintDebug`.

**Not accepted:** reading a game's screen or memory, detecting balls, automated aiming or shooting, changing a game,
hiding the tool from a game, or adding tracking, ads or network access. See the [disclaimer](DISCLAIMER.md).

By contributing you agree that your work is released under the [MIT License](LICENSE).
