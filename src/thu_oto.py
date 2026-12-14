"""CHẠY THỬ (demo cho anh duyệt, không đụng data/ và không đẩy lên main):
viết 2 bài ô tô theo luật góc nhìn 14/12 bằng Gemini thật + ảnh Pixabay, ghi vào demo-oto/."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quet, kho
mau = json.load(open(kho.p("src", "mau.json"), encoding="utf-8"))
links, titles = quet.da_dung()
links = set()  # demo: được dùng lại tin cũ để so cũ/mới
out, log = [], []
cands = quet.ung_vien("oto", "", links)
log.append(f"{len(cands)} tin xe sang trong 7 ngày")
for it in quet.chon("oto", 2, ["So sánh tầm tiền & gu", "Chi phí & trải nghiệm thực tế"], "", cands, []):
    body = quet.bai_viet(it["u"]) or it["m"]
    lab = f"{quet.TEN.get(it['src'].split('.')[0], it['src'])} {it['d']:%d/%m/%Y}"
    pr = f"""CHẤT LIỆU (tin {lab}, chỉ là cái cớ để bàn luận, KHÔNG viết lại thành tin): {it['t']}
{body}
Viết 1 bài GÓC NHÌN từ chất liệu trên. "sources": [["{lab}", "{it['u']}"]]."""
    st = quet.hop_le(quet.viet("oto", mau, pr), "oto")
    if st:
        st["sources"] = [[lab, it["u"]]]; st["_tin_goc"] = it["t"]; st["_loi"] = quet.loi_oto(st)
        out.append(st)
data = {"date": quet.NOW.strftime("%d/%m/%Y"), "stories": out, "log": log}
if out and os.environ.get("PIXABAY_KEY"):
    import anh
    anh.pixabay(data, "demo-oto")
os.makedirs(kho.p("demo-oto"), exist_ok=True)
kho.wj(kho.p("demo-oto", "stories.json"), data)
print(json.dumps(data, ensure_ascii=False, indent=1)[:6000])
