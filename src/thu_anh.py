"""CHẠY THỬ chọn ảnh mới (demo, không đụng data/): lấy 2 bài ô tô demo 14/12, chọn lại ảnh Pixabay."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho, anh, quet
d = json.load(open(kho.p("demo-anh", "cu", "stories.json"), encoding="utf-8"))
for st in d["stories"]:
    for s in st["slides"]:
        s.pop("img", None); s.pop("credit", None); s.pop("imgsrc", None)
    if not st.get("xe"):
        try:
            r = quet.gemini(f'Bài TikTok về xe sang: "{st["title"]}". Trả JSON {{"xe": [1–2 tên mẫu xe tiếng Anh đúng bài, vd "toyota land cruiser"]}}')
            st["xe"] = r.get("xe", [])[:2]
        except BaseException as e:
            print("gemini", e)
    print(st["title"], st.get("xe"))
    for s in st["slides"]: print("  ", anh._khoa_oto(st, s)[0::3])
anh.pixabay(d, "demo-anh")
kho.wj(kho.p("demo-anh", "stories.json"), d)
for st in d["stories"]:
    for s in st["slides"]: print(s.get("imgsrc"))
