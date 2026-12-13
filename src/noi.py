"""Nối nick TikTok: python src/noi.py <kênh> <code>  (chạy từ trang callback.html qua GitHub Actions)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho
kenh, code = sys.argv[1], sys.argv[2]
if kenh not in kho.KENH:
    raise SystemExit("Kênh không đúng")
f = kho.p("data", "nick", kenh + ".json")
try:
    info = kho.doi_ma(kenh, code)
    kho.wj(f, {"ok": True, "name": info.get("display_name", ""), "avatar": info.get("avatar_url", ""), "at": int(time.time() * 1000)})
except SystemExit as e:
    kho.wj(f, {**(kho.rj(f, {}) or {}), "ok": False, "err": str(e), "at": int(time.time() * 1000)})
kho.day(f"Nối nick {kenh}", ["data/nick", "secret"])
print(kho.rj(f))
