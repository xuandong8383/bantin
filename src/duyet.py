"""Anh bấm Duyệt -> GitHub Actions chạy: python src/duyet.py <batch>_<k>
Làm ảnh 1080x1920, đưa lên GitHub Pages, gửi vào Hộp thư TikTok của đúng nick, ghi data/saved/<key>.json."""
import glob, hashlib, json, os, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho
from PIL import Image

key = sys.argv[1].strip()
lai = "--lai" in sys.argv
b, k = key.rsplit("_", 1)
k = int(k)
svf = kho.p("data", "saved", key + ".json")
sv = kho.rj(svf, {}) or {}


def ghi(**kw):
    sv.update(kw, at=int(time.time() * 1000))
    kho.wj(svf, sv)


if sv.get("tiktok", {}).get("ok") and not lai:
    print("Bài đã gửi rồi, bỏ qua"); sys.exit(0)

bt = kho.rj(kho.p("data", "batches", b + ".json"))
if not bt or k > len(bt["stories"]):
    raise SystemExit("Không thấy bài " + key)
st = bt["stories"][k - 1]
ch = st["channel"]
ghi(state="dang", step="Đang làm ảnh")
kho.day(f"Duyệt {key}: bắt đầu", ["data/saved"])

# 1. Làm ảnh
tmp = tempfile.mkdtemp()
sj = os.path.join(tmp, "s.json")
kho.wj(sj, {"date": bt.get("date", ""), "stories": [st]})
subprocess.run([sys.executable, kho.p("src", "render.py"), sj, tmp, "--png"], check=True)
d = os.path.join(tmp, f"tin-1-{ch}")
sl = sorted(glob.glob(os.path.join(d, "slide-*.png")))
if not sl:
    ghi(state="loi", err="Không làm được ảnh"); kho.day(f"Duyệt {key}: lỗi", ["data/saved"]); sys.exit(1)
sub = f"anh/{b}/tin-{k}-{ch}"
os.makedirs(kho.p(sub), exist_ok=True)
files = []
for f in sl:
    im = Image.open(f).convert("RGB")
    h = hashlib.md5(im.tobytes()).hexdigest()[:6]
    fn = os.path.basename(f)[:-4] + "-" + h + ".jpg"
    im.save(kho.p(sub, fn), quality=90)
    files.append(sub + "/" + fn)
cap = open(os.path.join(d, "caption.txt"), encoding="utf-8").read().strip()
for x in ("caption.txt", "nguon.txt"):
    open(kho.p(sub, x), "w", encoding="utf-8").write(open(os.path.join(d, x), encoding="utf-8").read())
files += [sub + "/caption.txt", sub + "/nguon.txt"]
ghi(step="Đang đưa ảnh lên mạng", files=files, caption=cap)
kho.day(f"Ảnh {sub}", [sub, "data/saved"])

# 2. Chờ GitHub Pages có ảnh (TikTok kéo ảnh từ đây)
urls = [kho.SITE + f for f in files if f.endswith(".jpg")]
t0 = time.time()
while time.time() - t0 < 420:
    try:
        if all(urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=20).status == 200 for u in (urls[0], urls[-1])):
            break
    except Exception:
        pass
    time.sleep(8)
time.sleep(5)

# 3. Gửi vào Hộp thư TikTok
ghi(step="Đang gửi vào Hộp thư TikTok")
for lan in range(2):
    r = kho.gui_nhap(ch, urls, cap)
    pid = (r.get("data") or {}).get("publish_id")
    err = (r.get("error") or {})
    if not pid:
        msg = err.get("code", "") + " " + err.get("message", "")
        if "spam_risk_too_many_pending_share" in msg:
            msg = "Nick còn nhiều bài chưa đăng trong Hộp thư TikTok, anh đăng hoặc xoá bớt rồi bấm Gửi lại"
        ghi(state="loi", err=msg.strip() or json.dumps(r)[:300], tiktok={"ok": False})
        break
    stt = ""
    for _ in range(20):
        time.sleep(6)
        s = (kho.trang_thai(ch, pid).get("data") or {})
        stt = s.get("status", "")
        if stt in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"):
            break
    if stt == "FAILED" and lan == 0:
        time.sleep(30); continue
    if stt == "FAILED":
        ghi(state="loi", err="TikTok không kéo được ảnh: " + str(s.get("fail_reason", "")), tiktok={"ok": False, "id": pid})
    else:
        ghi(state="xong", step="", err="", tiktok={"ok": True, "id": pid, "status": stt or "đã gửi"})
    break
kho.day(f"Duyệt {key}: {sv.get('state')}", ["data/saved", "secret"])
print(sv.get("state"), sv.get("err", ""))
if sv.get("state") == "loi":
    sys.exit(1)
