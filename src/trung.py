"""Kiểm tra tin mới / trùng trước khi ghi đợt tin lên giao diện.

Dùng: python3 -I trung.py runs/<batchId>/stories.json [--ngay N] [--thay <batchId>]
- --thay: bỏ qua đợt cũ mà đợt này thay thế.
- CŨ: nguồn có ngày đăng cũ hơn N ngày (mặc định BĐS 3 ngày, xe sang 7 ngày vì ít tin) so với ngày đợt tin (phong thuỷ bỏ qua).
- KHÔNG NGÀY: nguồn không ghi ngày (trừ phong thuỷ) -> phải mở bài kiểm tra ngày đăng.
- TRÙNG: cùng link nguồn, hoặc tiêu đề/caption gần giống bài trong các đợt trước hoặc trong cùng đợt.
Thoát mã 1 nếu có lỗi, để biết phải thay tin trước khi ghi db.
"""
import json, glob, os, re, sys, unicodedata, difflib
from datetime import date

def bo_dau(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()

STOP = set("dieu dan xua phong thuy nguoi thang gia ty trieu xe nha dat va cua cho the la co khong nhung mot cac tu den voi trong tai nay do thi ma de nen hay hoac theo ve da se dang duoc bi rat qua anh chi minh nha".split())
def tu(s):
    return {w for w in re.findall(r"[a-z0-9]+(?:[.,][0-9]+)?", bo_dau(s)) if w not in STOP and len(w) > 1}

def so(s):
    return {x for x in re.findall(r"\d+(?:[.,]\d+)+|\d{3,}", s) if x not in ("2026", "2027")}

def giong(a, b):
    ta, tb = tu(a), tu(b)
    if not ta or not tb: return 0.0
    jac = len(ta & tb) / len(ta | tb)
    seq = difflib.SequenceMatcher(None, bo_dau(a), bo_dau(b)).ratio()
    return jac if seq < 0.8 else max(jac, seq)

def ngay_nguon(label):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", label)
    return date(int(m[3]), int(m[2]), int(m[1])) if m else None

def mo_ta(st):
    cap = (st.get("caption") or "").split("\n")[0]
    return st.get("title", "") + " | " + cap

def main():
    p = sys.argv[1]; ep = int(sys.argv[sys.argv.index("--ngay") + 1]) if "--ngay" in sys.argv else None
    NGAY = {"bds": ep or 3, "oto": ep or 7}
    goc = os.path.dirname(os.path.dirname(os.path.abspath(p)))
    moi = json.load(open(p, encoding="utf-8"))
    d, m, y = map(int, moi["date"].split("/")); hom_nay = date(y, m, d)
    cu = []
    for f in sorted(glob.glob(os.path.join(goc, "*", "stories.json"))):
        if os.path.abspath(f) == os.path.abspath(p): continue
        if "--thay" in sys.argv and os.path.basename(os.path.dirname(f)) == sys.argv[sys.argv.index("--thay") + 1]: continue
        try: b = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        for st in b.get("stories", []): cu.append((os.path.basename(os.path.dirname(f)), st))
    loi = 0
    for i, st in enumerate(moi["stories"], 1):
        ghi = []
        for lab, url in st.get("sources", []):
            nd = ngay_nguon(lab)
            if st.get("channel") != "phongthuy":
                if nd is None: ghi.append(f"KHÔNG NGÀY: {lab}")
                elif (hom_nay - nd).days > NGAY.get(st.get("channel"), 3): ghi.append(f"CŨ {(hom_nay - nd).days} ngày: {lab}")
            for b, o in cu:
                if url in [u for _, u in o.get("sources", [])]: ghi.append(f"TRÙNG LINK với {b}: {o['title']}")
        for b, o in cu + [("cùng đợt", x) for x in moi["stories"][:i - 1]]:
            if o.get("channel") != st.get("channel"): continue
            g = giong(mo_ta(st), mo_ta(o)); g2 = giong(st["title"], o["title"])
            chung_so = so(st["title"]) & so(o["title"])
            if max(g, g2) >= 0.5 or (chung_so and max(g, g2) >= 0.25):
                ghi.append(f"GẦN GIỐNG ({max(g, g2):.0%}) {b}: {o['title']}")
        tt = "OK" if not ghi else "SỬA"
        loi += bool(ghi)
        print(f"{i}. [{st.get('channel')}] {st['title']} -> {tt}")
        for g in dict.fromkeys(ghi): print("   - " + g)
    print(f"\n{len(moi['stories']) - loi}/{len(moi['stories'])} tin đạt. Ngưỡng tin mới: BĐS {NGAY['bds']} ngày, xe sang {NGAY['oto']} ngày.")
    sys.exit(1 if loi else 0)

main()
