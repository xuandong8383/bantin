#!/usr/bin/env python3
"""Tạo app/index.html (trang tool trên GitHub Pages) từ app.tpl.html + app.js + CSS thẻ của render.py"""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from illos import ILL
from render import CSS, FONT
t = open(os.path.join(H, "app.tpl.html"), encoding="utf-8").read()
js = open(os.path.join(H, "app.js"), encoding="utf-8").read()
i = t.index("function items(){"); j = t.index("</script></body></html>")
t = t[:i] + js + t[j:]
t = re.sub(r"const AS=p=>\{.*?\};", 'const AS=p=>/^(img|anh)\\//.test(p||"")?"../"+p:p;', t, count=1, flags=re.S)
t = re.sub(r'<div class="go" id="dgBox".*?</div></div>\n', "", t, count=1, flags=re.S)
t = re.sub(r'<section class="view" id="v-tt".*?</section>', '<section class="view" id="v-cai" role="tabpanel"><h2 class="h">Cài đặt</h2><div id="cai"></div></section>', t, count=1, flags=re.S)
t = t.replace('<span id="bPost" hidden></span>', '<button role="tab" data-t="cai" aria-selected="false">Cài đặt</button>')
t = t.replace("Lịch đăng TikTok</div>", "Đang gửi</div>")
t = t.replace("— tự quét 8h sáng mỗi ngày", "— tự quét 8h sáng, chạy riêng không qua chat")
t = re.sub(r"let caps=\{\}.*?\n", "", t, count=1)
t = re.sub(r"let pick=\{bds.*?\n", "", t, count=1)
t = re.sub(r'<meta name="claude:search"[^>]*>\n?', "", t)
t = t.replace("/*CARD_CSS*/", CSS).replace("<!--FONT-->", FONT).replace("/*ILL_JSON*/{}", json.dumps(ILL, ensure_ascii=False).replace("<", "\\u003c"))
os.makedirs(os.path.join(H, "..", "app"), exist_ok=True)
open(os.path.join(H, "..", "app", "index.html"), "w", encoding="utf-8").write(t)
print("ok", len(t))
