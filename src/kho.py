"""Hàm dùng chung cho tool chạy trên GitHub Actions: git, TikTok, mã hoá token.
Khoá bí mật lấy từ biến môi trường (GitHub Secrets), không bao giờ in ra log."""
import json, os, subprocess, time, urllib.request, urllib.parse, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://xuandong8383.github.io/bantin/"
API = "https://open.tiktokapis.com"
KENH = {"bds": "Tin tức BĐS", "phongthuy": "Phong thuỷ", "oto": "Ô tô"}


def p(*a):
    return os.path.join(ROOT, *a)


def rj(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def git(*a, check=True):
    return subprocess.run(["git", "-C", ROOT, *a], check=check, capture_output=True, text=True)


def day(msg, paths):
    """Commit đúng các file đã đổi trong paths rồi đẩy lên main. Bị từ chối thì lấy bản mới nhất,
    đặt lại đúng các file của mình lên trên và thử lại (không rebase, an toàn với clone nông)."""
    st = git("status", "--porcelain", "-uall", "--", *paths).stdout.splitlines()
    files = sorted({l[3:].split(" -> ")[-1].strip('"') for l in st if l.strip()})
    if not files:
        return False
    keep = {f: (open(p(f), "rb").read() if os.path.exists(p(f)) else None) for f in files}
    for i in range(10):
        git("fetch", "-q", "--depth=1", "origin", "main")
        git("reset", "-q", "--hard", "FETCH_HEAD")
        for f, data in keep.items():
            if data is None:
                if os.path.exists(p(f)):
                    os.remove(p(f))
            else:
                os.makedirs(os.path.dirname(p(f)), exist_ok=True)
                open(p(f), "wb").write(data)
        git("add", "-A", "--", *files)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            return False
        git("-c", "user.name=Ban tin tu dong", "-c", "user.email=xuandong8383@users.noreply.github.com", "commit", "-qm", msg)
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            return True
        time.sleep(2 + i * 2)
    raise SystemExit("Không đẩy được lên GitHub")


# ---------- TikTok ----------
def _req(path, data, token=None, form=False):
    h = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json; charset=UTF-8"}
    if token:
        h["Authorization"] = "Bearer " + token
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    r = urllib.request.Request(API + path, data=body, headers=h, method="POST")
    try:
        return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read() or b"{}") | {"http": e.code}
        except Exception:
            return {"http": e.code}


def _app():
    k, s = os.environ.get("TIKTOK_CLIENT_KEY"), os.environ.get("TIKTOK_CLIENT_SECRET")
    if not k or not s:
        raise SystemExit("Thiếu TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET trong GitHub Secrets")
    return k, s, os.environ.get("TIKTOK_REDIRECT") or SITE + "callback.html"


def _pass():
    return "bantin|" + _app()[1]


def _tokf(kenh):
    return p("secret", f"tiktok-{kenh}.enc")


def luu_token(kenh, t):
    t["at"] = int(time.time())
    os.makedirs(p("secret"), exist_ok=True)
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", "env:BT_PASS", "-out", _tokf(kenh)],
                   input=json.dumps(t).encode(), check=True, env={**os.environ, "BT_PASS": _pass()})


def doc_token(kenh):
    if not os.path.exists(_tokf(kenh)):
        raise SystemExit(f"Nick kênh {KENH.get(kenh, kenh)} chưa nối TikTok")
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", "env:BT_PASS", "-in", _tokf(kenh)],
                       capture_output=True, check=True, env={**os.environ, "BT_PASS": _pass()})
    return json.loads(r.stdout)


def access_token(kenh):
    """Trả access token; tự làm mới (24h) và lưu lại file mã hoá. Trả (token, có_đổi_file)."""
    t = doc_token(kenh)
    if time.time() < t["at"] + t.get("expires_in", 0) - 600:
        return t["access_token"], False
    k, s, _ = _app()
    r = _req("/v2/oauth/token/", {"client_key": k, "client_secret": s, "grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, form=True)
    if "access_token" not in r:
        raise SystemExit("Nick hết hạn, cần nối lại: " + str(r.get("error_description") or r.get("error") or r))
    luu_token(kenh, r)
    return r["access_token"], True


def doi_ma(kenh, code):
    k, s, redir = _app()
    r = _req("/v2/oauth/token/", {"client_key": k, "client_secret": s, "code": code, "grant_type": "authorization_code", "redirect_uri": redir}, form=True)
    if "access_token" not in r:
        raise SystemExit("Đổi mã lỗi: " + str(r.get("error_description") or r.get("error") or r))
    luu_token(kenh, r)
    info = {}
    try:
        q = urllib.request.Request(API + "/v2/user/info/?fields=open_id,display_name,avatar_url", headers={"Authorization": "Bearer " + r["access_token"]})
        info = json.load(urllib.request.urlopen(q, timeout=30)).get("data", {}).get("user", {})
    except Exception:
        pass
    return info


def gui_nhap(kenh, urls, caption):
    tok, _ = access_token(kenh)
    title = caption.split("\n")[0][:85]
    body = {"post_info": {"title": title, "description": caption[:3900]},
            "source_info": {"source": "PULL_FROM_URL", "photo_cover_index": 0, "photo_images": urls},
            "post_mode": "MEDIA_UPLOAD", "media_type": "PHOTO"}
    return _req("/v2/post/publish/content/init/", body, tok)


def trang_thai(kenh, pid):
    tok, _ = access_token(kenh)
    return _req("/v2/post/publish/status/fetch/", {"publish_id": pid}, tok)
