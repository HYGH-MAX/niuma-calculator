# -*- coding: utf-8 -*-
"""把赞助码图片注入 app_ui.html（构建中间产物）。

用法：
    py inject_qr.py [html_path] [png_path]

默认读取 assets/sponsor.png，注入到 app_ui.html。
源码里的 牛马计算器.html 只保留 __SPONSOR_QR__ 占位符，个人收款码不进仓库。
"""
import base64
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "app_ui.html")
IMG = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "assets", "sponsor.png")

if not os.path.exists(IMG):
    print("跳过：没有赞助码图片", IMG)
    sys.exit(0)
if not os.path.exists(HTML):
    print("跳过：没有目标 html", HTML)
    sys.exit(0)

raw = open(IMG, "rb").read()
data = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")

html = open(HTML, encoding="utf-8").read()
if '"__SPONSOR_QR__"' in html:
    html = html.replace('"__SPONSOR_QR__"', '"%s"' % data)
    n = 1
else:
    html, n = re.subn(r'var SPONSOR_QR = "data:image/png;base64,[^"]*";',
                      'var SPONSOR_QR = "%s";' % data, html, count=1)

open(HTML, "w", encoding="utf-8", newline="\n").write(html)
print("已注入 %s -> %s（%d 处，图片 %d 字节）" % (os.path.basename(IMG), os.path.basename(HTML), n, len(raw)))
