import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "src")
import quet
K = os.environ["GEMINI_KEY"]
mau = json.load(open("src/mau.json", encoding="utf-8"))
pr = quet.LUAT_PT + "\nVÍ DỤ:\n" + json.dumps(mau["phongthuy"], ensure_ascii=False) + '\nViết 1 bài về giếng trời trong nhà liền kề. Trả JSON.'
def thu(a):
    m, lv = a; t0 = time.time()
    g = {"temperature": 0.7, "responseMimeType": "application/json"}
    if lv: g["thinkingConfig"] = {"thinkingLevel": lv}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=json.dumps({"contents": [{"parts": [{"text": pr}]}], "generationConfig": g}).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": K})
    try:
        d = json.load(urllib.request.urlopen(r, timeout=240))
        t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]); st = json.loads(t)
        st = st[0] if isinstance(st, list) else st
        out = ["OK", d.get("modelVersion"), d.get("usageMetadata", {}).get("thoughtsTokenCount"), quet.loi_pt(st)]
    except urllib.error.HTTPError as e: out = [e.code, e.read()[:700].decode("utf-8", "ignore").replace("\n", " ")]
    except Exception as e: out = [type(e).__name__, str(e)[:200]]
    print(m, lv, f"{time.time()-t0:.0f}s", out, flush=True)
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": K})
print([x["name"][7:] for x in json.load(urllib.request.urlopen(req))["models"] if "flash" in x["name"]])
with ThreadPoolExecutor(5) as ex:
    list(ex.map(thu, [("gemini-flash-latest", None), ("gemini-flash-latest", "low"), ("gemini-flash-lite-latest", None), ("gemini-flash-lite-latest", "low"), ("gemini-3.5-flash-lite", None)]))
