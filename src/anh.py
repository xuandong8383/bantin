#!/usr/bin/env python3
"""Ảnh thật cho thẻ.
  NHANH: python3 -I anh.py px <stories.json> <batchId> [id1,id2]  (Pixabay, key ở ~/.config/bantin/pixabay-key, chép từ Desktop\\BanTin\\pixabay-key.txt)
  Ảnh thật cho thẻ (anh duyệt 09/12). Máy anh tải ảnh (Desktop\\BanTin\\_anh\\lay-anh.ps1), cloud ghép.
  python3 -I anh.py job   <stories.json> <batchId>            -> in JSON việc tải (mỗi thẻ có "q" một ảnh)
  python3 -I anh.py apply <stories.json> <batchId> <thư_mục_ảnh_đã_stage>
      -> nén ảnh vào img/<batchId>__<id>-<k>.jpg (rộng ≤1280), ghi img/credit/imgsrc vào stories.json
"""
import json, os, re, sys, time
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # gốc kho bantin (img/ nằm ở đó)
def name(b, st, k): return f"{b}__{st['id']}-{k}"
KEYF = os.path.expanduser("~/.config/bantin/pixabay-key")
BRANDS = ["toyota", "lexus", "mercedes", "bmw", "audi", "porsche", "ferrari", "lamborghini", "bentley", "rolls", "land rover", "range rover", "volvo", "hyundai", "kia", "mazda", "honda", "ford", "tesla", "vinfast", "mg ", "haval", "subaru", "nissan", "mitsubishi", "volkswagen", "vw", "jeep", "chevrolet", "peugeot", "maserati", "mini", "jaguar", "cadillac", "byd", "gwm", "great wall"]
# --- 14/12 chọn ảnh ô tô: nhiều từ khoá/thẻ, loại ảnh lạc đề, chấm điểm xe sang ---
XE = ("car", "suv", "auto", "vehicle", "automobile", "sedan", "limousine", "interior", "steering", "dashboard", "cockpit", "porsche", "mercedes", "bmw", "audi", "lexus", "toyota", "land rover", "range rover", "bentley", "rolls", "maybach")
XAU = ("umbrella", "rain", "snow", "winter", "mud", "dirt", "accident", "crash", "wreck", "rust", "abandoned", "oldtimer", "vintage", "classic", "retro", "antique", "toy", "miniature", "lego", "model car", "cushion", "accessories", "illustration", "drawing", "render", "3d", "cartoon", "police", "taxi", "truck", "bus", "tractor", "ambulance", "race", "racing", "rally", "tuning", "junk", "scrap", "broken", "repair", "mechanic", "tire", "wheel rim", "flood", "fire", "smoke", "camper", "caravan", "convertible", "cabrio", "roadster", "sports car", "supercar", "stretch", "wedding", "rendering", "architecture", "construction", "exhibition", "motor show", "auto show", "salon", "gt3", "hotel sign", "engine", "motor", "hood", "stance", "tuning", "rims", "show", "parts", "sports", "posing", "legs", "beauty", "long hair", "chassis", "female", "woman", "girl", "dodge", "challenger", "mustang", "camaro", "corvette", "yellow", "orange", "green car", "pink", "pickup", "van", "motorcycle", "bike", "parking lot", "traffic jam", "toddler", "child", "dog", "cat")
SANG = ("luxury", "luxurious", "premium", "elegant", "limousine", "leather", "mercedes", "benz", "maybach", "bmw", "audi", "lexus", "bentley", "rolls", "range rover", "land rover", "land cruiser", "porsche", "black car", "black suv", "chauffeur", "villa", "mansion", "hotel", "night")
TRONG = ("interior", "seat", "steering", "dashboard", "cockpit", "cabin", "leather")
CHU_DE = [  # (chữ trong mô tả ảnh tiếng Việt, từ khoá Pixabay dự phòng, cần tag nội thất?)
    (("ghế sau", "hàng ghế sau", "khoang sau", "băng sau"), ["luxury car rear seat", "limousine interior rear", "car back seat leather", "rear seat"], True),
    (("vô lăng",), ["luxury car steering wheel", "car steering wheel leather"], True),
    (("nội thất", "cabin", "khoang lái", "taplo", "màn hình", "ghế da"), ["luxury car interior", "car interior leather"], True),
    (("biệt thự", "garage", "nhà xe", "sảnh", "khách sạn", "cổng"), ["luxury car villa", "luxury car mansion", "black car hotel"], False),
    (("tài xế", "bước xuống", "bước lên", "mở cửa", "doanh nhân"), ["chauffeur car door", "businessman luxury car"], False),
    (("đèn",), ["luxury car headlights night"], False),
    (("chạy", "cung đường", "đường", "cao tốc", "ven biển"), ["luxury suv road", "luxury car driving highway"], False),
]
MAU = {"land cruiser": "toyota land cruiser", "lx": "lexus lx", "lexus": "lexus", "maybach": "mercedes maybach", "s-class": "mercedes s class", "s class": "mercedes s class", "g63": "mercedes g class", "g-class": "mercedes g class", "gls": "mercedes gls", "mercedes": "mercedes benz", "range rover": "range rover", "x7": "bmw x7", "7 series": "bmw 7 series", "bmw": "bmw", "q7": "audi q7", "q8": "audi q8", "a8": "audi a8", "audi": "audi", "cayenne": "porsche cayenne", "porsche": "porsche", "bentley": "bentley", "rolls": "rolls royce", "volvo": "volvo"}

def _khoa_oto(st, s):
    """Danh sách từ khoá thử lần lượt cho 1 thẻ ô tô (đúng mẫu xe trước, rồi từ khoá Gemini, rồi chủ đề)."""
    txt = (s.get("anh", "") + " " + s.get("h", "") + " " + st.get("title", "")).lower()
    mo = (s.get("anh", "") + " " + re.sub(r"<[^>]+>", "", s.get("h", ""))).lower()
    qs, noi = [], False
    xe = [x.lower() for x in st.get("xe", []) if isinstance(x, str)]
    for k, v in MAU.items():
        if k in txt and v not in xe: xe.append(v)
    for tu, kws, nt in CHU_DE:
        if any(t in mo for t in tu):
            noi = noi or nt
            if xe and not nt: qs.append(f"{xe[0]} {kws[0].replace('luxury car', '').replace('luxury suv', '').strip()}".strip())
            qs += kws; break
    else:
        if xe: qs += xe[:2]
    qs.insert(0 if not xe else len(qs) // 2, s["q"])
    suv = "suv" in txt or "gầm cao" in txt
    qs = qs[:4] + xe[:2] + (["black suv", "luxury suv"] if suv else ["black luxury sedan"]) + qs[4:]
    out = []
    for q in qs:
        if q and q not in out: out.append(q)
    out = out[:8]
    can = SAU if any(t in mo for t in ("ghế sau", "khoang sau", "băng sau")) else LAI if "vô lăng" in mo else () if noi else GAM if suv else ()
    return out, noi, xe, can

SAU = ("rear", "back seat", "backseat", "limousine", "s-class", "maybach", "rolls")
LAI = ("steering", "dashboard", "cockpit")
GAM = ("suv", "land cruiser", "range rover", "land rover", "jeep", "4x4", "lexus", "x5", "x7", "gls", "g-class", "q7", "q8", "cayenne", "volvo")

def _diem(h, ws, xe, noi, can=(), muc=2, den=False):
    """muc 2: chặt (xe là chủ thể ở 2 tag đầu + đúng loại thẻ); 1: bỏ yêu cầu đúng loại; 0: xe trong 3 tag đầu."""
    t = h.get("tags", "").lower(); tg = [x.strip() for x in t.split(",")]
    if not any(x in t for x in XE) or any(x in t for x in XAU) or "limo" in tg: return None
    if noi and not any(x in t for x in TRONG): return None
    if not noi and not any(x in ", ".join(tg[:2 if muc else 3]) for x in XE): return None
    if not noi and any(x in ", ".join(tg[:2]) for x in TRONG + LAI + ("console",)): return None  # thẻ ngoại thất không lấy ảnh nội thất
    if muc == 2 and can and not any(x in t for x in can): return None
    mau = sum((" ".join(m.split()[1:]) in t) * 15 + (m.split()[0] in t) * 5 for m in xe if " " in m)
    return (sum(w in t for w in ws) * 10 + sum(x in t for x in SANG) * 6 + mau
            + (den and "black" in t) * 8 + min(h.get("likes", 0), 300) / 60 + (h.get("imageWidth", 0) >= 1600) * 2)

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
    def search(qc):
        q, cat = qc; extra = {"category": "transportation"} if cat else {}
        u = "https://pixabay.com/api/?" + urllib.parse.urlencode({**extra, "key": key, "q": q[:100], "image_type": "photo", "orientation": "horizontal", "safesearch": "true", "per_page": 50 if cat else 20, "order": "popular"})
        for lan in range(4):  # 02/01: Pixabay chỉ cho khoảng 100 lượt/phút, quá thì chờ rồi hỏi lại
          try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return json.load(r).get("hits", [])
          except urllib.error.HTTPError as e:
            print("Pixabay lỗi", e.code)
            if e.code != 429 or lan == 3: return []
            time.sleep(25)
          except Exception as e:
            print("Pixabay lỗi", type(e).__name__); return []
    # mỗi thẻ: danh sách từ khoá; ô tô thử nhiều từ khoá (đúng mẫu xe → Gemini → chủ đề → xe sang chung)
    plan = []
    for st, k, s in jobs:
        if st["channel"] == "oto": qs, noi, xe, can = _khoa_oto(st, s)
        else: qs, noi, xe, can = [s["q"]], False, [], ()
        plan.append((qs, noi, xe, can))
    keys = sorted({(q, st["channel"] == "oto") for (st, k, s), (qs, *_) in zip(jobs, plan) for q in qs})
    with ThreadPoolExecutor(8) as ex: cache = dict(zip(keys, ex.map(search, keys)))
    picks = []
    for (st, k, s), (qs, noi, xe, can) in zip(jobs, plan):
        oto = st["channel"] == "oto"
        hits, seen = [], set()
        for q in qs:
            for h in cache.get((q, oto), []):
                if h["id"] not in seen: seen.add(h["id"]); hits.append(h)
        cand = [h for h in hits if h["id"] not in used]
        if oto:  # 10/12 anh: ảnh phải đúng hãng; loại ảnh có hãng xe KHÁC với chữ trên thẻ
            # 02/01: chỉ tính chữ người xem thấy (không tính từ khoá tìm ảnh "q"), soi cả tên trong link ảnh
            txt = (json.dumps({x: s.get(x) for x in ("h", "lead", "li", "tag")}, ensure_ascii=False) + " " + st.get("title", "") + " " + " ".join(st.get("xe") or [])).lower()
            if any(x in txt for x in ("range rover", "land rover", "defender", "discovery")): txt += " land rover range rover"
            if "maybach" in txt or "g 63" in txt or "gls" in txt: txt += " mercedes"
            if "land cruiser" in txt or "prado" in txt: txt += " toyota"
            la = lambda h: h.get("tags", "").lower() + " " + h.get("pageURL", "").lower().replace("-", " ")
            cand = [h for h in cand if not any(re.search(r"\b" + b.strip() + r"\b", la(h)) and b not in txt for b in BRANDS)]
            if not noi:  # ảnh ngoại thất: phải ghi rõ đúng 1 trong các hãng của bài; không có thì mới lấy xe không rõ hãng
                dung = [h for h in cand if any(re.search(r"\b" + b.strip() + r"\b", la(h)) for b in BRANDS if b in txt)]
                cand = dung or cand
            ws = [w for w in " ".join(qs[:3]).lower().split() if len(w) > 2]
            den = "đen" in s.get("anh", "").lower()
            for muc in (2, 1, 0):
                sc = [(d, h) for h in cand for d in [_diem(h, ws, xe, noi, can, muc, den)] if d is not None]
                if sc: break
            if os.environ.get("ANH_DEBUG"):
                print("DBG", st["id"], k, "muc", muc, len(hits), [(round(d), x["id"], x["tags"]) for d, x in sorted(sc, key=lambda y: -y[0])[:3]])
            h = max(sc, key=lambda x: x[0])[1] if sc else None
        else:
            if st["channel"] in ("bds", "phongthuy"):  # 15/12: BĐS chỉ ảnh chụp thật kiến trúc/cảnh quan, bỏ mô hình, đồ chơi, tiền, hình vẽ
                XAU_BDS = ("new york", "manhattan", "empire state", "quarry", "abandoned", "miniature", "model", "toy", "3d", "render", "illustration", "drawing", "sketch", "piggy", "money", "coins", "dollar", "euro", "clipart", "puzzle", "monopoly", "zodiac", "horoscope", "amulet", "talisman", "buddha statue", "figurine", "souvenir", "shop")
                cand = [h for h in cand if not any(x in h.get("tags", "").lower() for x in XAU_BDS)]
            ws = [w for w in s["q"].lower().split() if len(w) > 2]
            sc = lambda h: sum(w in h.get("tags", "").lower() for w in ws) * 10 + (h.get("imageWidth", 0) >= 1200)
            h = max(cand, key=sc) if cand else None
        if h: used.add(h["id"]); picks.append((st, k, s, h))
    def get(p):
        st, k, s, h = p; n = name(b, st, k)
        for lan in range(4):  # 23/12: Pixabay hay từ chối khi tải dồn dập -> chờ rồi tải lại
            try:
                with urllib.request.urlopen(urllib.request.Request(h["largeImageURL"], headers=UA), timeout=60) as r: im = Image.open(io.BytesIO(r.read())).convert("RGB")
                break
            except Exception as e:
                print("tải ảnh lỗi", n, getattr(e, "code", type(e).__name__), "lần", lan + 1)
                if lan == 3: raise
                time.sleep(4 * 2 ** lan)
        if im.width > 1280: im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
        im.save(os.path.join(BASE, "img", n + ".jpg"), "JPEG", quality=85, optimize=True)
        s["img"] = f"img/{n}.jpg"; s["credit"] = f"{h.get('user','')} / Pixabay"; s["imgsrc"] = h.get("pageURL", "")
    def safe(p):
        try: get(p)
        except Exception as e: print("tải lỗi", name(b, p[0], p[1]), type(e).__name__)
    with ThreadPoolExecutor(3) as ex: list(ex.map(safe, picks))
    print(f"ảnh Pixabay: {sum(bool(s.get('img')) for _, _, s in jobs)}/{len(jobs)}")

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
