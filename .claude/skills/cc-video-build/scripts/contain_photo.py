"""Show a cold-open picture whole on paper instead of cropped to fill the left half (her note, Dec 15: the CC
circle for Thais's quote 3). Pads the picture onto a 960x1080 paper panel; the video adds the grain.
Usage: contain_photo.py IN OUT [--fill 0.62]   (fill = share of the panel's width the picture takes)"""
import sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
fill = float(sys.argv[sys.argv.index("--fill") + 1]) if "--fill" in sys.argv else 0.62
PAPER, W, H = (241, 239, 234), 960, 1080
im = Image.open(src).convert("RGBA")
k = min(W * fill / im.width, H * 0.8 / im.height)
im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
panel = Image.new("RGBA", (W, H), PAPER + (255,))
panel.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2))
panel.convert("RGB").save(dst, quality=95)
print(dst, im.size)
