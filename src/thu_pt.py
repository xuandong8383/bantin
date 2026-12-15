"""CHẠY THỬ phong thuỷ không gian sống (demo, không đụng data/)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quet, kho
mau = json.load(open(kho.p("src", "mau.json"), encoding="utf-8"))
links, titles = quet.da_dung()
pr = f"""Viết 2 bài KHÁC NHAU. Chủ đề anh chọn: Sân vườn, mặt nước, ánh sáng, Lưu ý từ bản vẽ.
Hôm nay {quet.NOW:%d/%m/%Y}. Không trùng ý các bài đã làm: {"; ".join(titles.get("phongthuy", [])[-30:])}
Mỗi bài một góc khác nhau trong 6 góc. Trả về JSON {{"bai":[object bài 1, ...]}}."""
r = quet.viet("phongthuy", mau, pr)
out = []
for st in (r.get("bai") if isinstance(r, dict) and "bai" in r else [r])[:2]:
    st = quet.hop_le(st, "phongthuy")
    if st:
        st["sources"] = []; st["_loi"] = quet.loi_pt(st); out.append(st)
data = {"date": quet.NOW.strftime("%d/%m/%Y"), "stories": out}
if out and os.environ.get("PIXABAY_KEY"):
    import anh
    anh.pixabay(data, "demo-pt")
kho.wj(kho.p("demo-pt", "stories.json"), data)
print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])
