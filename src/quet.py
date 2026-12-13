"""Quét tin + viết bài bằng Gemini (miễn phí), chạy trên GitHub Actions.
  python src/quet.py '<cấu hình JSON>' <rid>
Cấu hình: {"channels":[{"id":"bds","n":2,"topics":[...],"keyword":""},...], "label":"..."}; rỗng = data/settings.json (lượt 8h sáng).
Ra: data/batches/<batchId>.json + ảnh img/<batchId>__<id>-<k>.jpg (Pixabay), trạng thái data/req/<rid>.json."""
import html, json, os, re, sys, time, unicodedata, urllib.request, urllib.error, urllib.parse, email.utils
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho

VN = timezone(timedelta(hours=7))
NOW = datetime.now(VN)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"] if m]

FEEDS = {
    "bds": ["https://vnexpress.net/rss/bat-dong-san.rss", "https://dantri.com.vn/rss/bat-dong-san.rss", "https://cafef.vn/bat-dong-san.rss",
            "https://vietnamnet.vn/rss/bat-dong-san.rss", "https://thanhnien.vn/rss/kinh-te/dia-oc.rss", "https://tuoitre.vn/rss/nha-dat.rss",
            "https://baoquangninh.vn/rss/kinh-te.rss", "https://vnexpress.net/rss/kinh-doanh.rss", "https://cafef.vn/tai-chinh-ngan-hang.rss"],
    "oto": ["https://vnexpress.net/rss/oto-xe-may.rss", "https://dantri.com.vn/rss/o-to-xe-may.rss", "https://vietnamnet.vn/rss/oto-xe-may.rss",
            "https://thanhnien.vn/rss/xe.rss", "https://tuoitre.vn/rss/xe.rss"],
}
TUOI = {"bds": 3, "oto": 7}
TEN = {"vnexpress": "VnExpress", "dantri": "Dân trí", "cafef": "CafeF", "vietnamnet": "VietNamNet", "thanhnien": "Thanh Niên", "tuoitre": "Tuổi Trẻ", "baoquangninh": "Báo Quảng Ninh", "znews": "Znews"}
XESANG = ["lexus", "mercedes", "maybach", "bmw", "audi", "porsche", "land rover", "range rover", "land cruiser", "bentley", "rolls-royce", "rolls royce", "ferrari", "lamborghini", "mclaren", "volvo xc90", "genesis", "cadillac", "lucid", "siêu xe", "xe sang", "siêu sang", "biển số", "đấu giá", "lx 600", "gls", "prado", "sequoia", "maserati", "aston martin", "lotus", "zeekr 9x", "yangwang", "hongqi"]
LUAT = {
    "chung": """Bạn viết bài ảnh cuộn TikTok (carousel dọc 9:16) tiếng Việt cho khách giàu 35–60 tuổi (mua BĐS cao cấp như Vinhomes Global Gate Hạ Long / KĐT Hạ Long Xanh, đi xe sang). Viết theo góc nhìn người có tiền: giữ và tăng tài sản, đẳng cấp sống, quyết định lớn.
QUY TẮC:
- 5 thẻ (slides), mạch: Mở đầu (style "cover") → Bối cảnh → Nút thắt/Cao trào → Bài học → Kết. Thẻ cuối KHÔNG có style và không có hook kiểu "follow đi".
- Mỗi thẻ: "tag" (2–3 chữ, tên giai đoạn), "h" tiêu đề ≤ 48 ký tự, bọc 2–4 chữ đắt giá bằng <em>...</em>; thẻ cover có "lead" (1 câu ≤ 60 ký tự); thẻ giữa có "li" = 2 cặp ["Nhãn:", "nội dung ≤ 45 ký tự"] HOẶC "lead"; có thể thêm "big" (con số ngắn ≤ 9 ký tự, vd "−9%", "7,61 tỷ") và "bigl" (chú thích ≤ 32 ký tự). Thẻ 1–4 có "hook" (câu hỏi ngắn ≤ 28 ký tự gợi lướt tiếp).
- "v" = lời đọc 1–2 câu (số đọc thành chữ kiểu "7 phẩy 5 phần trăm").
- "q" = từ khoá TIẾNG ANH cụ thể để tìm ẢNH CHỤP THẬT trên Pixabay (vd "Halong Bay Vietnam", "luxury villa pool", "kumquat tree"). Ô tô: dùng từ chung không lộ hãng (black luxury suv night, luxury car interior, car headlights) trừ khi chắc có đúng mẫu.
- "big" chỉ dùng khi con số đó có NGUYÊN VĂN trong bài nguồn, luôn kèm "bigl" giải thích. Phong thuỷ hầu như không dùng "big".
- CHỈ dùng số liệu có trong bài nguồn. Không bịa, không hứa hẹn lợi nhuận, không giật tít sai.
- "caption" = đúng 3 dòng nối bằng \\n: (1) câu móc ≤ 80 ký tự có CON SỐ hoặc điều bất ngờ + từ khoá khách hay tìm, giọng đời thường, có thể 1 emoji cuối; (2) người xem được gì khi lướt ("Lướt xem ...", thêm "(theo báo dd/mm, tham khảo)" nếu là tin); (3) câu hỏi chọn A/B trả lời 1 chữ ("Comment CÓ hoặc KHÔNG") hoặc "Lưu lại ..." với phong thuỷ.
- "hashtags" = 4–5 cái: 1 rộng (#batdongsan / #phongthuy / #xesang) + 2 đúng ngách + 1 theo tệp khách (#secondhome, #bietthu, #doanhnhan...). Không #fyp.
- "title" = tiêu đề bài ≤ 70 ký tự. "id" = chữ thường không dấu nối gạch, ≤ 40 ký tự.
Trả về JSON đúng cấu trúc bài như ví dụ (không có img); nếu được yêu cầu nhiều bài thì bọc trong {"bai":[...]}.""",
    "bds": "Kênh BĐS: ưu tiên Hạ Long/Quảng Ninh, Vinhomes Global Gate Hạ Long (tên pháp lý KĐT Hạ Long Xanh), second home, BĐS hàng hiệu, hạ tầng, lãi suất, dòng tiền, pháp lý.",
    "oto": "Kênh 'Chuyện xe sang': CHỈ xe sang/siêu sang (Lexus, Land Cruiser, Mercedes, Maybach, BMW, Audi, Porsche, Range Rover, Rolls-Royce, Bentley...). Có thông số thì thêm \"spec\" = tối đa 3 cặp [\"giá trị\", \"nhãn\"] vào 1 thẻ, và \"model\" (tên đời xe) chỉ khi chắc.",
    "phongthuy": "Kênh 'Chuyện Phong Thuỷ': kiến thức VĂN HOÁ dân gian (nhà ở, biệt thự, văn phòng, ngày lễ, mệnh ngũ hành, vật phẩm). Không phán vận hạn, không doạ, không bán dịch vụ tâm linh, ghi 'tham khảo' khi cần. Không cần nguồn báo: \"sources\": []. Caption dòng 3 thường là \"Lưu lại ...\".",
}


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def get(u, n=600000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25) as r:
        return r.read(n).decode("utf-8", "ignore")


def rss(u):
    try:
        x = get(u)
    except Exception as e:
        print("RSS lỗi", u, type(e).__name__); return []
    out = []
    for it in re.findall(r"<item>(.*?)</item>", x, re.S):
        def tag(t):
            m = re.search(rf"<{t}[^>]*>(.*?)</{t}>", it, re.S)
            v = m.group(1) if m else ""
            v = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", v, flags=re.S)
            return html.unescape(re.sub(r"<[^>]+>", " ", v)).strip()
        try:
            d = email.utils.parsedate_to_datetime(tag("pubDate")).astimezone(VN)
        except Exception:
            continue
        link = tag("link") or tag("guid")
        if link.startswith("http"):
            out.append({"t": re.sub(r"\s+", " ", tag("title")), "u": link.split("?")[0], "d": d, "m": re.sub(r"\s+", " ", tag("description"))[:300],
                        "src": re.sub(r"^www\.", "", urllib.parse.urlparse(link).netloc)})
    return out


def bai_viet(u):
    """Lấy chữ trong bài báo (các đoạn <p>)."""
    try:
        x = get(u, 1500000)
    except Exception:
        return ""
    x = re.sub(r"<(script|style|figure|figcaption)[^>]*>.*?</\1>", " ", x, flags=re.S | re.I)
    ps = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.findall(r"<p[^>]*>(.*?)</p>", x, re.S | re.I)]
    ps = [re.sub(r"\s+", " ", p) for p in ps if len(p) > 40]
    return "\n".join(ps)[:7000]


def gemini(prompt, js=True):
    key = os.environ.get("GEMINI_KEY")
    if not key:
        raise SystemExit("Thiếu GEMINI_KEY trong GitHub Secrets")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
    if js:
        body["generationConfig"]["responseMimeType"] = "application/json"
    last = ""
    for m in MODELS:
        for lan in range(4):
            r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                                       data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
            try:
                d = json.load(urllib.request.urlopen(r, timeout=180))
                t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                return json.loads(re.sub(r"^```(json)?|```$", "", t.strip(), flags=re.M)) if js else t
            except urllib.error.HTTPError as e:
                last = f"{m} HTTP {e.code} {e.read()[:200]!r}"
                if e.code == 429 or e.code >= 500:
                    time.sleep(20 + 20 * lan); continue
                break  # 404 = model không có -> thử model sau
            except Exception as e:
                last = f"{m} {type(e).__name__} {e}"; time.sleep(5)
        print("Gemini:", last)
    raise SystemExit("Gemini lỗi: " + last)


def da_dung():
    """Link và tiêu đề đã làm (chống trùng)."""
    links, titles = set(), {"bds": [], "oto": [], "phongthuy": []}
    for f in sorted(os.listdir(kho.p("data", "batches"))):
        b = kho.rj(kho.p("data", "batches", f), {}) or {}
        for st in b.get("stories", []):
            titles.setdefault(st.get("channel"), []).append(st.get("title", ""))
            for _, u in st.get("sources", []):
                links.add(u.split("?")[0])
    for x in (kho.rj(kho.p("data", "da-dung.json"), {}) or {}).get("links", []):
        links.add(x)
    return links, titles


def ung_vien(ch, kw, links):
    with ThreadPoolExecutor(8) as ex:
        items = [i for lst in ex.map(rss, FEEDS[ch]) for i in lst]
    han = NOW - timedelta(days=TUOI[ch])
    seen, out = set(), []
    for i in sorted(items, key=lambda i: i["d"], reverse=True):
        if i["d"] < han or i["u"] in links or i["u"] in seen:
            continue
        seen.add(i["u"])
        txt = bo_dau(i["t"] + " " + i["m"])
        if ch == "oto" and not any(bo_dau(w) in txt for w in XESANG):
            continue
        i["kw"] = bool(kw) and bo_dau(kw) in txt
        out.append(i)
    out.sort(key=lambda i: (not i["kw"], -i["d"].timestamp()))
    return out[:60]


def chon(ch, n, topics, kw, cands, titles):
    lst = "\n".join(f"{k}. [{i['d']:%d/%m}] {i['t']} — {i['m'][:160]}" for k, i in enumerate(cands))
    pr = f"""{LUAT[ch]}
Chủ đề anh muốn: {", ".join(topics) or "tuỳ chọn"}. {"Từ khoá ưu tiên: " + kw if kw else ""}
Bài đã làm gần đây (KHÔNG chọn tin trùng ý): {"; ".join(titles[-25:])}
Danh sách tin mới:
{lst}
Chọn tối đa {n} tin HAY NHẤT cho khách giàu 35–60 (có số liệu cụ thể, khác nhau). Không đủ tin tốt thì chọn ít hơn. Trả JSON: {{"chon":[số thứ tự,...]}}"""
    r = gemini(pr)
    return [cands[k] for k in r.get("chon", []) if isinstance(k, int) and 0 <= k < len(cands)][:n]


def viet(ch, mau, extra):
    pr = f"""{LUAT["chung"]}
{LUAT[ch]}
VÍ DỤ ĐÚNG MẪU (chỉ học cấu trúc và giọng văn, KHÔNG chép nội dung):
{json.dumps(mau[ch], ensure_ascii=False)}
{extra}"""
    st = gemini(pr)
    if isinstance(st, list):
        st = st[0]
    return st


def hop_le(st, ch):
    if not isinstance(st, dict) or not isinstance(st.get("slides"), list) or len(st["slides"]) < 3:
        return None
    st["channel"] = ch
    st["id"] = re.sub(r"[^a-z0-9-]+", "-", bo_dau(st.get("id") or st.get("title", "bai")))[:40].strip("-") or "bai"
    st["slides"] = [s for s in st["slides"] if isinstance(s, dict) and s.get("h")][:6]
    st["slides"][0]["style"] = "cover"
    for s in st["slides"][1:]:
        if s.get("style") == "cover":
            s.pop("style")
    for s in st["slides"]:
        if s.get("big") and not s.get("bigl"):
            s.pop("big")
        for f in ("li", "spec"):
            if f in s and not (isinstance(s[f], list) and all(isinstance(x, list) and len(x) == 2 for x in s[f])):
                s.pop(f)
    st["caption"] = "\n".join(l.strip() for l in str(st.get("caption", "")).split("\n") if l.strip())[:600]
    st["hashtags"] = [h if h.startswith("#") else "#" + h for h in st.get("hashtags", [])][:5]
    st.setdefault("sources", [])
    return st


def main():
    cfg = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].strip() else {}
    rid = sys.argv[2] if len(sys.argv) > 2 else ""
    sang = not cfg.get("channels")
    if sang:
        cfg = kho.rj(kho.p("data", "settings.json"), {}) or {}
        cfg.setdefault("channels", [{"id": c, "n": 2, "topics": [], "keyword": ""} for c in ("bds", "phongthuy", "oto")])
    rf = kho.p("data", "req", rid + ".json") if rid else None

    def tt(state, **kw):
        if rf:
            kho.wj(rf, {**(kho.rj(rf, {}) or {}), "state": state, **kw, "at": int(time.time() * 1000)})
    tt("dang", cfg=cfg); kho.day("Bắt đầu quét " + rid, ["data/req"]) if rf else None

    bid = NOW.strftime("%Y-%m-%d") if sang else NOW.strftime("%Y-%m-%d-%H%M")
    while os.path.exists(kho.p("data", "batches", bid + ".json")):
        bid += "b"
    mau = json.load(open(kho.p("src", "mau.json"), encoding="utf-8"))
    links, titles = da_dung()
    stories, ghichu = [], []
    for c in cfg["channels"]:
        ch, n = c["id"], max(1, min(3, int(c.get("n", 2))))
        topics, kw = c.get("topics", []), c.get("keyword", "")
        try:
            if ch == "phongthuy":
                pr = f"""Viết {n} bài KHÁC NHAU. Chủ đề anh chọn: {", ".join(topics) or "phong thuỷ nhà ở, biệt thự, làm ăn"}. {"Từ khoá: " + kw if kw else ""}
Hôm nay {NOW:%d/%m/%Y}. Không trùng ý các bài đã làm: {"; ".join(titles.get("phongthuy", [])[-30:])}
Trả về JSON {{"bai":[object bài 1, ...]}}."""
                r = viet(ch, mau, pr)
                for st in (r.get("bai") if isinstance(r, dict) and "bai" in r else [r])[:n]:
                    st = hop_le(st, ch)
                    if st:
                        st["sources"] = []  # phong thuỷ viết từ kiến thức, không gắn link
                        stories.append(st)
                continue
            cands = ung_vien(ch, kw, links)
            if not cands:
                ghichu.append(f"{kho.KENH[ch]}: không có tin mới"); continue
            for it in chon(ch, n, topics, kw, cands, titles.get(ch, [])):
                body = bai_viet(it["u"]) or it["m"]
                lab = f"{TEN.get(it['src'].split('.')[0], it['src'].split('.')[0].capitalize())} {it['d']:%d/%m/%Y}"
                pr = f"""BÀI NGUỒN ({lab}): {it['t']}
{body}
Viết 1 bài từ bài nguồn trên. "sources": [["{lab}", "{it['u']}"]]."""
                st = hop_le(viet(ch, mau, pr), ch)
                if st:
                    nguon = re.sub(r"\s", "", body + it["t"])
                    for s in st["slides"]:  # số lớn phải có nguyên văn trong bài báo, không thì bỏ
                        so_ = re.findall(r"\d+(?:[.,]\d+)?", s.get("big", ""))
                        if s.get("big") and (not so_ or any(x not in nguon for x in so_)):
                            s.pop("big", None); s.pop("bigl", None)
                    st["sources"] = [[lab, it["u"]]]
                    stories.append(st)
        except SystemExit as e:
            ghichu.append(f"{kho.KENH.get(ch, ch)}: {e}")
        except Exception as e:
            ghichu.append(f"{kho.KENH.get(ch, ch)}: lỗi {type(e).__name__}")
    ids = set()
    for st in stories:
        while st["id"] in ids:
            st["id"] += "-2"
        ids.add(st["id"])
    if stories and os.environ.get("PIXABAY_KEY"):
        import anh
        data = {"stories": stories}
        try:
            anh.pixabay(data, bid)
        except Exception as e:
            ghichu.append(f"Ảnh: lỗi {type(e).__name__}")
    if stories:
        label = ("Sáng " if sang else "Quét tay " + NOW.strftime("%H:%M ")) + NOW.strftime("%d/%m")
        kho.wj(kho.p("data", "batches", bid + ".json"), {"id": bid, "label": label, "date": NOW.strftime("%d/%m/%Y"), "stories": stories})
    tt("xong" if stories else "loi", batch=bid if stories else "", n=len(stories), note="; ".join(ghichu))
    kho.day(f"Quét {bid}: {len(stories)} bài", ["data", "img"])
    print(len(stories), "bài;", "; ".join(ghichu))


if __name__ == "__main__":
    main()
