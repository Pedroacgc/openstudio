#!/usr/bin/env python3
"""Puts build/openstudio inside "build/OpenStudio.app" so it opens with a double click. macOS only.

The signature is local (ad hoc): it works on this Mac and is not meant to be handed out.
Run it after building `bdaw_app.main` and `bdaw_app.ctl.main` into build/. `--icon` draws app/icon/icon.png again
(needs numpy); otherwise only tools that come with macOS are used.
"""
import pathlib, plistlib, shutil, struct, subprocess, sys, tempfile, zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICON = ROOT / "app/icon/icon.png"


def draw_icon():
    import numpy as np
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5

    def box(cx, cy, hw, hh, r):
        """Coverage of a rounded rectangle, smoothed over one pixel."""
        dx, dy = np.abs(x - cx) - (hw - r), np.abs(y - cy) - (hh - r)
        d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
        return np.clip(0.5 - d, 0, 1), d

    img = np.zeros((n, n, 4), np.float32)

    def over(rgb, a):
        a = np.broadcast_to(a, (n, n))[..., None]
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), (n, n, 3))
        out = a + img[..., 3:] * (1 - a)
        img[..., :3] = (rgb * a + img[..., :3] * img[..., 3:] * (1 - a)) / np.maximum(out, 1e-6)
        img[..., 3:] = out

    # The same drawing as site/icono.svg, whose side is 64. The system expects the body on an 824 square with room for its shadow.
    body, d = box(512, 512, 412, 412, 186)
    _, sh = box(512, 526, 412, 412, 186)
    over([0, 0, 0], 0.32 * np.clip(1 - sh / 34, 0, 1) ** 2)
    over(np.array([0x2B, 0x2B, 0x28]) / 255, body)
    over([1, 1, 1], body * np.clip(1 - np.abs(d + 4) / 4, 0, 1) * np.clip((420 - y) / 400, 0, 1) * 0.22)
    u = 824 / 64
    at = lambda k: 100 + k * u
    for k, rgb in enumerate([(0xF2, 0x70, 0x1C), (0x46, 0xB9, 0xC4), (0xF0, 0xDC, 0x1E), (0x4D, 0x7D, 0xFF)]):
        cx = at(14 + 12 * k)
        over(np.array(rgb) / 255, box(cx, at(32), 5 * u, 16 * u, 2 * u)[0])
        over(np.array([0x1C, 0x1B, 0x12]) / 255, box(cx, at(22), 2.2 * u, 2.2 * u, 2.2 * u)[0])
    raw = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    rows = b"".join(b"\0" + raw[i].tobytes() for i in range(n))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    ICON.parent.mkdir(exist_ok=True)
    ICON.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
                     + chunk(b"sRGB", b"\0") + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def main():
    if "--icon" in sys.argv:
        draw_icon()
    if sys.platform != "darwin":
        sys.exit("Solo macOS usa .app")
    app = ROOT / "build/OpenStudio.app"
    number = (ROOT / "VERSION").read_text().strip()
    if app.exists():
        shutil.rmtree(app)
    (app / "Contents/MacOS").mkdir(parents=True)
    (app / "Contents/Resources").mkdir()
    shutil.copy2(ROOT / "build/openstudio", app / "Contents/MacOS/openstudio")
    # What a terminal or an assistant talks to the studio with.
    shutil.copy2(ROOT / "build/openstudioctl", app / "Contents/MacOS/openstudioctl")
    subprocess.run(["codesign", "--force", "--sign", "-", str(app / "Contents/MacOS/openstudioctl")], check=True, stderr=subprocess.DEVNULL)
    # Plugins run in this other program, beside the studio.
    host = app / "Contents/MacOS/au_host"
    subprocess.run(["clang", "-fobjc-arc", "-O2", "-Wall", "-Wno-unguarded-availability-new", "-o", str(ROOT / "build/au_host"), str(ROOT / "plugins/au_host.m"),
                    *(x for f in ("AVFoundation", "AudioToolbox", "Cocoa", "CoreAudioKit") for x in ("-framework", f))], check=True)
    shutil.copy2(ROOT / "build/au_host", host)
    subprocess.run(["codesign", "--force", "--sign", "-", str(host)], check=True, stderr=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory() as tmp:
        tray = pathlib.Path(tmp) / "icon.iconset"
        tray.mkdir()
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
                px = str(size * scale)
                subprocess.run(["sips", "-z", px, px, str(ICON), "--out", str(tray / name)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["iconutil", "-c", "icns", str(tray), "-o", str(app / "Contents/Resources/icon.icns")], check=True)
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps({
        "CFBundleName": "OpenStudio", "CFBundleDisplayName": "OpenStudio", "CFBundleIdentifier": "dev.fronios.openstudio",
        "CFBundleExecutable": "openstudio", "CFBundleIconFile": "icon", "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": number, "CFBundleVersion": number, "LSMinimumSystemVersion": "13.0",
        "NSHighResolutionCapable": True, "LSApplicationCategoryType": "public.app-category.music",
        "NSMicrophoneUsageDescription": "OpenStudio graba lo que entra por tu micrófono o interfaz de audio.",
    }))
    subprocess.run(["codesign", "--force", "--sign", "-", str(app)], check=True, stderr=subprocess.DEVNULL)
    subprocess.run(["codesign", "--verify", "--strict", str(app)], check=True)
    print(app)


main()
