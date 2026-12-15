"""CHẠY THỬ BĐS góc nhìn cố vấn tài sản (demo, không đụng data/): viết lại 2 bài BĐS gần nhất từ cùng nguồn + thử bộ lọc tin."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quet, kho
mau = json.load(open(kho.p("src", "mau.json"), encoding="utf-8"))
log = []
# 1) bộ lọc tin trên RSS thật
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as ex:
    items = [i for lst in ex.map(quet.rss, quet.FEEDS["bds"]) for i in lst]
han = quet.NOW - quet.timedelta(days=quet.TUOI["bds"])
items = [i for i in items if i["d"] >= han]
giu = [i for i in items if quet.hop_tep_bds(i)]
bo = [i for i in items if not quet.hop_tep_bds(i)]
log.append(f"Tin BĐS {quet.TUOI['bds']} ngày: {len(items)}; giữ {len(giu)}; loại {len(bo)}")
log += ["GIỮ: " + i["t"] for i in giu[:25]] + ["LOẠI: " + i["t"] for i in bo[:40]]
out = []
for u in ["https://cafef.vn/co-10-ty-dong-dau-tu-nhung-phai-di-vay-ca-ngan-hang-lan-cong-ty-chung-khoan-chuyen-gia-canh-bao-mot-sai-lam-18826121415270101.chn",
          "https://dantri.com.vn/bat-dong-san/buoc-tien-quan-trong-cua-du-an-thap-trump-tower-von-du-kien-23866-ty-dong-20261214223821643.htm"]:
    body = quet.bai_viet(u)
    lab = ("CafeF" if "cafef" in u else "Dân trí") + " 14/12/2026"
    pr = f"""BÀI NGUỒN ({lab}):
{body}
Viết 1 bài từ bài nguồn trên theo GÓC NHÌN cố vấn tài sản cho người có 10–50 tỷ, KHÔNG viết lại thành tin. "sources": [["{lab}", "{u}"]]."""
    st = quet.hop_le(quet.viet("bds", mau, pr), "bds")
    if st:
        st["sources"] = [[lab, u]]; st["_loi"] = quet.loi_bds(st); out.append(st)
data = {"date": quet.NOW.strftime("%d/%m/%Y"), "stories": out, "log": log}
if out and os.environ.get("PIXABAY_KEY"):
    import anh
    anh.pixabay(data, "demo-bds")
kho.wj(kho.p("demo-bds", "stories.json"), data)
print("\n".join(log)); print(json.dumps(out, ensure_ascii=False, indent=1)[:5000])
