"""Turn rendered frames into the clips and previews used in the README.

    python tools/video/compose.py <frames_root> [--android recording.mp4]

``frames_root`` holds the folders written by scene.py (v_cut, v_draw, v_break, v_top).
The overlay clip is painted by the real desktop overlay (``Overlay.paint_scene``) on top of the render.
Needs PyQt5, Pillow and ffmpeg (``pip install imageio-ffmpeg`` or set the FFMPEG variable).
"""

from __future__ import annotations

import argparse
import os
import subprocess  # noqa: S404 - runs ffmpeg only
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
if sys.platform.startswith("linux"):  # elsewhere the offscreen platform has no fonts; no window is shown anyway
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["POOL_AIM_CONFIG"] = str(Path(tempfile.mkdtemp()) / "config.json")

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from PyQt5 import QtCore, QtGui, QtWidgets  # noqa: E402

from pool_aim.app import Overlay  # noqa: E402

OUT = ROOT / "docs/video"
W, H, FPS = 1280, 720, 24
AMBER, WHITE, SOFT = (255, 211, 77), (245, 246, 250), (190, 198, 210)


def ffmpeg() -> str:
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    names = ("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit("no usable font found")


def caption(img: Image.Image, text: str, note: str = "3D simulation of the app's physics engine") -> Image.Image:
    img = img.convert("RGBA")
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    if text:
        wide = d.textlength(text, font=font(30))
        d.rounded_rectangle([36, H - 92, 36 + wide + 44, H - 36], 16, fill=(12, 15, 20, 215))
        d.rectangle([36, H - 78, 41, H - 50], fill=(*AMBER, 255))
        d.text((58, H - 64), text, font=font(30), fill=(*WHITE, 255), anchor="lm")
    if note:
        d.text(
            (W - 20, 16),
            note,
            font=font(16, False),
            fill=(*SOFT, 230),
            anchor="ra",
            stroke_width=2,
            stroke_fill="black",
        )
    return Image.alpha_composite(img, layer).convert("RGB")


def card(lines: list[tuple[str, int, tuple]]) -> Image.Image:
    img = Image.new("RGB", (W, H), (13, 17, 23))
    d = ImageDraw.Draw(img)
    y = H / 2 - sum(size * 1.6 for _, size, _ in lines) / 2
    for text, size, colour in lines:
        d.text((W / 2, y + size * 0.8), text, font=font(size, size > 24), fill=colour, anchor="mm")
        y += size * 1.6
    return img


def clip(folder: Path, captions: list[tuple[int, str]]) -> list[Image.Image]:
    """Captions are (first frame, text)."""
    frames = []
    for i, path in enumerate(sorted(folder.glob("*.png"))):
        text = [t for start, t in captions if i >= start][-1]
        frames.append(caption(Image.open(path).convert("RGB"), text))
    return frames


def to_pil(img: QtGui.QImage) -> Image.Image:
    img = img.convertToFormat(QtGui.QImage.Format_RGB888)
    data = img.constBits().asstring(img.sizeInBytes())
    return Image.frombuffer("RGB", (img.width(), img.height()), data, "raw", "RGB", img.bytesPerLine(), 1)


def overlay_clip(folder: Path) -> list[Image.Image]:
    """Set up the overlay by hand, lock it, then watch the shot follow the predicted line."""
    paths = [str(p) for p in sorted(folder.glob("*.png"))]
    inch = W / 118  # matches the orthographic camera in scene.py
    table = QtCore.QRectF((W - 100 * inch) / 2, (H - 50 * inch) / 2, 100 * inch, 50 * inch)

    def spot(x, y):
        return QtCore.QPointF(table.left() + x * inch, table.top() + y * inch)

    w = Overlay(animate=True)
    w.resize(W, H)
    w.set_theme((0, 229, 255))
    for name, value in {"lines": False, "double_bank": False, "bank": False, "tangent": False}.items():
        w.set_flag(name, value)
    cue, ball = spot(30, 36), spot(66, 20)
    home_cue, home_ball = spot(46, 30), spot(54, 30)
    small = QtCore.QRectF(table.left() + 150, table.top() + 110, table.width() - 290, table.height() - 200)

    def mix(a, b, t):
        t = min(max(t, 0), 1)
        t = t * t * (3 - 2 * t)
        return a + (b - a) * t

    setup = round(8.2 * FPS)
    frames = []
    for i in range(setup + len(paths)):
        s = i / FPS
        w._t0 = time.monotonic() - s
        t1, t2 = (s - 0.8) / 0.9, (s - 1.9) / 0.9
        w.table_rect = QtCore.QRectF(
            QtCore.QPointF(mix(small.left(), table.left(), t1), mix(small.top(), table.top(), t1)),
            QtCore.QPointF(mix(small.right(), table.right(), t2), mix(small.bottom(), table.bottom(), t2)),
        )
        w.p1, w.p2 = mix(home_cue, cue, (s - 3.4) / 1), mix(home_ball, ball, (s - 5) / 1)
        w.carrying = "p1" if 3.4 < s < 4.4 else "p2" if 5 < s < 6 else None
        w.locked = s > 7
        points = [
            (0.0, spot(50, 45)), (0.7, small.topLeft()), (0.8, small.topLeft()), (1.7, table.topLeft()),
            (1.9, small.bottomRight()), (2.8, table.bottomRight()), (3.3, home_cue), (3.4, home_cue), (4.4, cue),
            (4.9, home_ball), (5.0, home_ball), (6.0, ball), (7.0, spot(80, 45)), (99, spot(80, 45)),
        ]  # fmt: skip
        k = max(j for j, (at, _) in enumerate(points) if at <= s)
        mouse = mix(points[k][1], points[k + 1][1], (s - points[k][0]) / (points[k + 1][0] - points[k][0]))

        img = QtGui.QImage(paths[max(0, i - setup)]).convertToFormat(QtGui.QImage.Format_RGB32)
        p = QtGui.QPainter(img)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        w.paint_scene(p)
        if s < 8.2:
            arrow = [(0, 0), (0, 22), (5, 17), (9, 26), (13, 24), (9, 16), (16, 16)]
            p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0), 1.5))
            p.setBrush(QtGui.QColor(255, 255, 255))
            p.drawPolygon(QtGui.QPolygonF([mouse + QtCore.QPointF(x, y) for x, y in arrow]))
        p.end()
        text = (
            "1. Drag the corners to fit the table" if s < 3.2
            else "2. Put C on the cue ball" if s < 4.8
            else "3. Put 8 on the ball you want" if s < 6.6
            else "4. Press Enter to lock, then read the line" if s < 10.4
            else "The ball follows the dashed line"
        )  # fmt: skip
        frames.append(caption(to_pil(img), text, "Real overlay on a 3D simulated table"))
    return frames


def phone_clip(video: Path) -> list[Image.Image]:
    """Read an emulator recording and centre it on a plain background."""
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(  # noqa: S603
        [ffmpeg(), "-v", "error", "-i", str(video), "-r", str(FPS), "-vf", f"scale={W}:-2", str(tmp / "%05d.png")],
        check=True,
    )
    frames = []
    for path in sorted(tmp.glob("*.png")):
        shot = Image.open(path).convert("RGB")
        page = Image.new("RGB", (W, H), (13, 17, 23))
        page.paste(shot, (0, (H - shot.height) // 2 - 20))
        frames.append(caption(page, "Android app: practice table and drills", ""))
    return frames


def write_mp4(name: str, frames: list[Image.Image], folder: Path = OUT) -> Path:
    path = folder / f"{name}.mp4"
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24"]
    cmd += ["-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "slow"]
    cmd += ["-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:  # noqa: S603
        for f in frames:
            proc.stdin.write(f.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("ffmpeg failed")
    print(path.name, f"{path.stat().st_size / 1e6:.1f} MB, {len(frames) / FPS:.0f} s", flush=True)
    return path


def write_preview(name: str, frames: list[Image.Image], width=800, every=2, quality=70) -> None:
    small = [f.resize((width, width * H // W), Image.LANCZOS) for f in frames[::every]]
    path = OUT / f"{name}.webp"
    timing = {"duration": 1000 * every // FPS, "loop": 0}
    small[0].save(path, save_all=True, append_images=small[1:], quality=quality, method=4, **timing)
    print(path.name, f"{path.stat().st_size / 1e6:.1f} MB", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--android", type=Path)
    ap.add_argument("--only", nargs="*", help="make just these clips, and no showreel")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    _app = QtWidgets.QApplication([])
    root = args.frames
    cut = [(0, "Aim at the ghost ball, not at the ball"), (66, "The cut goes in where the line says")]
    draw = [(0, "Hit low: the dashed line shows the way back"), (76, "Draw: the cue ball comes back")]
    clips = {  # made one at a time to keep memory use low
        "cut-shot": lambda: clip(root / "v_cut", cut),
        "draw-shot": lambda: clip(root / "v_draw", draw),
        "overlay": lambda: overlay_clip(root / "v_top"),
        "android": lambda: phone_clip(args.android),
        "break": lambda: clip(root / "v_break", [(0, "Full-power break, all 16 balls simulated")]),
    }
    if not args.android:
        del clips["android"]
    tmp = Path(tempfile.mkdtemp())
    title = [("Pool Aim", 84, WHITE), ("Free, open-source aiming practice", 32, AMBER)]
    title += [("Windows, macOS, Linux and Android", 24, SOFT)]
    end = [("For practice and fair play", 52, WHITE)]
    end += [("Many online games ban aiming aids. Follow the rules of the game you play.", 24, SOFT)]
    end += [("Not affiliated with Miniclip or any game company.", 24, SOFT)]
    end += [("No screen reading. No internet. Free.", 28, AMBER)]
    parts = [write_mp4("title", [card(title)] * 48, tmp)]
    for name, make in clips.items():
        if args.only and name not in args.only:
            continue
        frames = make()
        parts.append(write_mp4(name, frames))
        write_preview(name, frames)
    if args.only:
        return
    parts.append(write_mp4("end", [card(end)] * 96, tmp))
    listing = tmp / "parts.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy"]
    subprocess.run([*cmd, "-movflags", "+faststart", str(OUT / "showreel.mp4")], check=True)  # noqa: S603
    print("showreel.mp4", f"{(OUT / 'showreel.mp4').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
