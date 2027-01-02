"""Chạy thử quét trên nhánh, không ghi vào main."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho, quet
kho.day = lambda *a, **k: True
import json
st = json.load(open(kho.p("data", "settings.json"), encoding="utf-8"))
sys.argv = ["quet.py", json.dumps({"channels": [c for c in st["channels"] if c["id"] != "phongthuy"]}), ""]
quet.main()
