"""Chạy thử riêng phần ảnh."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho, anh, quet
f = kho.p("data", "batches", "2027-01-02-1347.json")
d = kho.rj(f)
for st in d["stories"]:
    for s in st["slides"]:
        for k in ("img", "credit", "imgsrc"):
            s.pop(k, None)
    quet.hop_le(st, st["channel"])
for g in glob.glob(kho.p("img", "2027-01-02-1347__*")):
    os.remove(g)
anh.pixabay(d, d["id"])
kho.wj(f, d)
# lần 2
