import sys
from PIL import Image
ts = sys.argv[1:]
cols = 3; w, h = 560, 315
W = Image.new("RGB", (w * cols, h * ((len(ts) + cols - 1) // cols)))
for i, t in enumerate(ts):
    W.paste(Image.open(f"stills/t_{t}.png").resize((w, h)), ((i % cols) * w, (i // cols) * h))
W.save("/tmp/claude-0/s/455383610716/scratchpad/sheet.png")
