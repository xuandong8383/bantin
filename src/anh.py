#!/usr/bin/env python3
"""Ảnh thật cho thẻ.
  NHANH: python3 -I anh.py px <stories.json> <batchId> [id1,id2]  (Pixabay, key ở ~/.config/bantin/pixabay-key, chép từ Desktop\\BanTin\\pixabay-key.txt)
  Ảnh thật cho thẻ (anh duyệt 09/12). Máy anh tải ảnh (Desktop\\BanTin\\_anh\\lay-anh.ps1), cloud ghép.
  python3 -I anh.py job   <stories.json> <batchId>            -> in JSON việc tải (mỗi thẻ có "q" một ảnh)
  python3 -I anh.py apply <stories.json> <batchId> <thư_mục_ảnh_đã_stage>
      -> nén ảnh vào img/<batchId>__<id>-<k>.jpg (rộng ≤1280), ghi img/credit/imgsrc vào stories.json
"""
import json, os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # gốc kho bantin (img/ nằm ở đó)
def name(b, st, k): return f"{b}__{st['id']}-{k}"
KEYF = os.path.expanduser("~/.config/bantin/pixabay-key")
BRANDS = ["toyota", "lexus", "mercedes", "bmw", "audi", "porsche", "ferrari", "lamborghini", "bentley", "rolls", "land rover", "range rover", "volvo", "hyundai", "kia", "mazda", "honda", "ford", "tesla", "vinfast", "mg ", "haval", "subaru", "nissan", "mitsubishi", "volkswagen", "vw", "jeep", "chevrolet", "peugeot", "maserati", "mini", "jaguar", "cadillac", "byd", "gwm", "great wall"]
def pixabay(data, b, only=None):
    """Cách nhanh (anh chọn 09/12): cloud tự tìm + tải ảnh Pixabay bằng key của anh. Không in key."""
    import urllib.request, urllib.parse, io
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    import urllib.error
    key = os.environ.get("PIXABAY_KEY") or open(KEYF).read().strip()
    UA = {"User-Agent": "BanTinTool/1.0 (+https://claude.ai)"}
    os.makedirs(os.path.join(BASE, "img"), exist_ok=True)
    used = set(); jobs = []
    for st in data["stories"]:
        if only and st["id"] not in only: continue
        for k, s in enumerate(st["slides"], 1):
            if s.get("q") and not (s.get("img") and os.path.exists(os.path.join(BASE, s["img"]))): jobs.append((st, k, s))
    def search(j):
        q = j[2]["q"]; extra = {"category": "transportation"} if j[0]["channel"] == "oto" else {}
        u = "https://pixabay.com/api/?" + urllib.parse.urlencode({**extra, "key": key, "q": q[:100], "image_type": "photo", "orientation": "horizontal", "safesearch": "true", "per_page": 20, "order": "popular"})
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return json.load(r).get("hits", [])
        except urllib.error.HTTPError as e:
            print("Pixabay lỗi", e.code); return []
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(search, jobs))
    picks = []
    for (st, k, s), hits in zip(jobs, res):
        ws = [w for w in s["q"].lower().split() if len(w) > 2]
        sc = lambda h: sum(w in h.get("tags", "").lower() for w in ws) * 10 + (h.get("imageWidth", 0) >= 1200)
        cand = [h for h in hits if h["id"] not in used]
        if st["channel"] == "oto":  # 10/12 anh: ảnh phải đúng hãng; loại ảnh có hãng xe KHÁC với chữ trên thẻ
            txt = json.dumps(s, ensure_ascii=False).lower()
            other = lambda h: any(b in h.get("tags", "").lower() and b not in txt for b in BRANDS)
            cand = [h for h in cand if not other(h)]
        if st["channel"] == "oto":  # 14/12: ảnh ô tô phải có xe/nội thất xe thật, không lấy nhà, phong cảnh
            XE = ("car", "suv", "auto", "vehicle", "automobile", "jeep", "sedan", "limousine", "interior", "steering", "dashboard", "porsche", "mercedes", "bmw", "audi", "lexus", "toyota", "land rover", "range rover", "bentley", "rolls", "maybach")
            cand = [h for h in cand if any(x in h.get("tags", "").lower() for x in XE)]
        h = max(cand, key=sc) if cand else None
        if h: used.add(h["id"]); picks.append((st, k, s, h))
    def get(p):
        st, k, s, h = p; n = name(b, st, k)
        with urllib.request.urlopen(urllib.request.Request(h["largeImageURL"], headers=UA), timeout=90) as r: im = Image.open(io.BytesIO(r.read())).convert("RGB")
        if im.width > 1280: im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
        im.save(os.path.join(BASE, "img", n + ".jpg"), "JPEG", quality=85, optimize=True)
        s["img"] = f"img/{n}.jpg"; s["credit"] = f"{h.get('user','')} / Pixabay"; s["imgsrc"] = h.get("pageURL", "")
    def safe(p):
        try: get(p)
        except Exception as e: print("tải lỗi", name(b, p[0], p[1]), type(e).__name__)
    if any(st["channel"] == "oto" for st, k, s in jobs):  # thẻ ô tô chưa có ảnh: tìm lại bằng từ khoá ngắn "<2 chữ đầu> car"
        lo = [(st, k, s) for st, k, s in jobs if st["channel"] == "oto" and not any(p[0] is st and p[1] == k for p in picks)]
        for (st, k, s) in lo:
            q0 = s["q"]; s["q"] = " ".join([w for w in q0.split() if w.lower() not in ("car", "suv")][:2] + ["car"])
            hits = search((st, k, s)); s["q"] = q0
            cand = [h for h in hits if h["id"] not in used and any(x in h.get("tags", "").lower() for x in ("car", "suv", "auto", "vehicle", "interior"))]
            if cand: used.add(cand[0]["id"]); picks.append((st, k, s, cand[0]))
    with ThreadPoolExecutor(8) as ex: list(ex.map(safe, picks))
    print(f"ảnh Pixabay: {len(picks)}/{len(jobs)}")

def main():
    mode, src, b = sys.argv[1], sys.argv[2], sys.argv[3]
    data = json.load(open(src, encoding="utf-8"))
    if mode == "px":
        pixabay(data, b, sys.argv[4].split(",") if len(sys.argv) > 4 else None)
        json.dump(data, open(src, "w", encoding="utf-8"), ensure_ascii=False, indent=1); return
    if mode == "job":
        print(json.dumps([{"name": name(b, st, k), "q": s["q"]} for st in data["stories"] for k, s in enumerate(st["slides"], 1) if s.get("q")], ensure_ascii=False)); return
    from PIL import Image
    d = sys.argv[4]; os.makedirs(os.path.join(BASE, "img"), exist_ok=True); ok = miss = 0
    for st in data["stories"]:
        for k, s in enumerate(st["slides"], 1):
            n = name(b, st, k); jp, js = os.path.join(d, n + ".jpg"), os.path.join(d, n + ".json")
            if not (os.path.exists(jp) and os.path.exists(js)): miss += s.get("q") is not None; continue
            meta = json.load(open(js, encoding="utf-8-sig"))
            if meta.get("miss"): miss += 1; continue
            try:
                im = Image.open(jp).convert("RGB")
                if im.width > 1280: im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
                im.save(os.path.join(BASE, "img", n + ".jpg"), "JPEG", quality=85, optimize=True)
            except Exception as e:
                print("lỗi", n, e); miss += 1; continue
            s["img"] = f"img/{n}.jpg"; s["credit"] = meta.get("credit", ""); s["imgsrc"] = meta.get("page", ""); ok += 1
    json.dump(data, open(src, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"ảnh: {ok} có, {miss} thiếu")
if __name__ == "__main__": main()
