# -*- coding: utf-8 -*-
"""生成应用图标 assets/app.ico（深底 + 铜色表盘 + 米白 ¥ 笔画）。"""

import os
from PIL import Image, ImageDraw

S = 256
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT_DIR, exist_ok=True)

BG = (15, 20, 23, 255)
AMBER = (233, 178, 94, 255)
CREAM = (239, 233, 219, 255)

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# 底板
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.2), fill=BG)

# 表盘
ring = int(S * 0.055)
d.ellipse([S * 0.13, S * 0.13, S * 0.87, S * 0.87], outline=AMBER, width=ring)

# ¥ 笔画
w = int(S * 0.048)
cx = S * 0.5
d.line([(S * 0.355, S * 0.315), (cx, S * 0.50)], fill=CREAM, width=w)
d.line([(S * 0.645, S * 0.315), (cx, S * 0.50)], fill=CREAM, width=w)
d.line([(cx, S * 0.50), (cx, S * 0.705)], fill=CREAM, width=w)
d.line([(S * 0.375, S * 0.565), (S * 0.625, S * 0.565)], fill=CREAM, width=w)
d.line([(S * 0.375, S * 0.655), (S * 0.625, S * 0.655)], fill=CREAM, width=w)

ico_path = os.path.join(OUT_DIR, "app.ico")
img.save(ico_path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.save(os.path.join(OUT_DIR, "app.png"))
print("ok:", ico_path, os.path.getsize(ico_path), "bytes")
