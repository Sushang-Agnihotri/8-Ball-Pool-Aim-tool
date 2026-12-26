# Pool Aim for Android

A native Kotlin app: an offline practice table, 8 drills, and an optional overlay with lines you place by hand.
No third-party libraries, no internet permission, about 75 KB.

```bash
./gradlew testDebugUnitTest lintDebug assembleDebug   # needs JDK 17 and the Android SDK
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

| File | Job |
|---|---|
| `Geometry.kt`, `Physics.kt` | Ports of the desktop `geometry.py` and `physics.py`. `ParityTest` replays recorded desktop results, so both apps agree |
| `PracticeActivity.kt`, `PracticeView.kt` | The table: drawing, touch, spin, drills, undo |
| `OverlayService.kt`, `OverlayView.kt` | The overlay and its tool bubble. While locked, touches never reach the app |
| `Ui.kt` | Shared look and the first-run notice |
| `Prefs.kt`, `Sfx.kt` | Local settings and scores, generated sounds |

After changing `geometry.py` or `physics.py`, port the change and run `python tools/make_parity.py`.

**Release signing:** create `android/keystore.properties` (ignored by git) with `storeFile`, `storePassword`,
`keyAlias` and `keyPassword`, then run `./gradlew assembleRelease`. Without it the release APK is unsigned.
