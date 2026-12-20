"""Turn tools/splash/splash.svg into the start-up picture, src/splash.bin.

    uv run --with pillow tools/make_splash.py

Needs Google Chrome to draw the SVG. The output is 240 x 320 pixels of
RGB565, high byte first: exactly what the display buffer holds.
"""
import pathlib
import subprocess
import tempfile

from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H, SCALE = 240, 320, 3
here = pathlib.Path(__file__).resolve().parent
svg = here / "splash" / "splash.svg"

with tempfile.TemporaryDirectory() as tmp:
    page = pathlib.Path(tmp) / "page.html"
    shot = pathlib.Path(tmp) / "shot.png"
    page.write_text(
        '<body style="margin:0;background:#000"><img src="%s" style="display:block;width:%dpx;height:%dpx"></body>'
        % (svg.as_uri(), W * SCALE, H * SCALE)
    )
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--window-size=%d,%d" % (W * SCALE, H * SCALE), "--screenshot=%s" % shot, page.as_uri()],
        check=True, capture_output=True,
    )
    image = Image.open(shot).convert("RGB").crop((0, 0, W * SCALE, H * SCALE)).resize((W, H), Image.LANCZOS)

image.save(here / "splash" / "preview.png")
out = bytearray()
rgb = image.tobytes()
for i in range(0, len(rgb), 3):
    r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    out += bytes((c >> 8, c & 0xFF))
(here.parent / "src" / "splash.bin").write_bytes(out)
print("wrote src/splash.bin (%d bytes) and tools/splash/preview.png" % len(out))
