import os, sys, time
sys.path.insert(0, "src")
import kho, quet
t0 = time.time()
kho.day = lambda msg, paths: print(f"[{time.time()-t0:.0f}s] LƯU (giả):", msg, flush=True)
sys.argv = ["quet.py", "", ""]
quet.main()
import glob, json
b = json.load(open(sorted(glob.glob("data/batches/*.json"), key=os.path.getmtime)[-1]))
for s in b["stories"]: print(s["channel"], s["title"], "| ảnh", sum(os.path.exists(x.get("img") or "-") for x in s["slides"]), "/", len(s["slides"]))
