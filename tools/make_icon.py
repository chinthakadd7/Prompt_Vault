"""Generate assets/icons/promptvault.ico (+ png). Needs Pillow:  python tools/make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 512
out = Path(__file__).resolve().parent.parent / "assets" / "icons"
out.mkdir(parents=True, exist_ok=True)

img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((16, 16, SIZE - 16, SIZE - 16), radius=110, fill=(59, 108, 246, 255))
# ">_" prompt symbol
d.line([(150, 175), (255, 256), (150, 337)], fill="white", width=44, joint="curve")
d.rounded_rectangle((285, 322, 380, 354), radius=14, fill="white")

img.save(out / "promptvault.png")
img.save(out / "promptvault.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("wrote", out)
