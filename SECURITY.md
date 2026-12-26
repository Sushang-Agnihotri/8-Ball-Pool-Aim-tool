# Security Policy

## Supported versions

Only the latest release on `main` receives security fixes.

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub's private
[Security Advisories](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/security/advisories/new)
to report privately. Expect an acknowledgement within 7 days.

## Security design

- Passive overlay: no network access, no subprocesses, no `eval`/`exec`, no pickle, no process injection.
- Settings live in a per-user config directory, are size-capped (64 KB), strictly validated (types, ranges,
  finite numbers) and written atomically with owner-only permissions.
- Dependencies are minimal (PyQt5 only) and monitored by Dependabot, `pip-audit` and CodeQL in CI.
- The Android app has no internet, accessibility, screen capture or storage permission, no third-party libraries, and
  backups are off. CI fails if an internet permission is ever added.
- While the Android overlay is locked, its window is not touchable, so the app cannot observe your taps.

## Safe downloads

Use only the [Releases](https://github.com/Sushang-Agnihotri/8-Ball-Pool-Aim-tool/releases) page. The signing
certificate of the official APK has this SHA-256 fingerprint:

`c5347f6cf372a7863dbc4f01c8329a4092bfa16e58945ead3c42fd546fafc036`
