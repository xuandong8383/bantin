"""Bài dựng thẳng bằng code, không tốn lượt Gemini (02/01/2027, theo dạng đang nhiều view ở các kênh cùng ngách).
  tra_cuu()  : Phong thuỷ, bảng tra theo năm sinh (tuổi làm nhà, hướng nhà, màu xe) và bài riêng cho một năm sinh.
  doan_gia() : BĐS, "Đoán giá" căn có nhãn SIÊU HOT ở Hạ Long trên quycan.com. KHÔNG ghi giá ở bất kỳ đâu.
Phong thuỷ: chỉ nêu tuổi/hướng THUẬN theo quan niệm dân gian, không liệt kê tuổi xấu, không doạ."""
import html, io, os, re, urllib.parse, urllib.request
import kho

CAN = ["Canh", "Tân", "Nhâm", "Quý", "Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ"]
CHI = ["Thân", "Dậu", "Tuất", "Hợi", "Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi"]
NAM_SINH = list(range(1965, 1991))  # tệp khách 37–62 tuổi
HUONG_TOT = {  # bát trạch: Sinh Khí, Thiên Y, Diên Niên, Phục Vị
    1: ["Đông Nam", "Đông", "Nam", "Bắc"], 2: ["Đông Bắc", "Tây", "Tây Bắc", "Tây Nam"], 3: ["Nam", "Bắc", "Đông Nam", "Đông"],
    4: ["Bắc", "Nam", "Đông", "Đông Nam"], 6: ["Tây", "Đông Bắc", "Tây Nam", "Tây Bắc"], 7: ["Tây Bắc", "Tây Nam", "Đông Bắc", "Tây"],
    8: ["Tây Nam", "Tây Bắc", "Tây", "Đông Bắc"], 9: ["Đông", "Đông Nam", "Bắc", "Nam"]}
CUNG = {1: "Khảm", 2: "Khôn", 3: "Chấn", 4: "Tốn", 6: "Càn", 7: "Đoài", 8: "Cấn", 9: "Ly"}
MAU_XE = {"Kim": "trắng, bạc, vàng cát", "Thuỷ": "đen, xanh đậm, bạc", "Mộc": "xanh lá, đen, xanh đậm", "Hoả": "đỏ, nâu đỏ, xanh lá", "Thổ": "nâu, vàng cát, đỏ"}
TAM_TAI = {0: (2, 3, 4), 1: (11, 0, 1), 2: (8, 9, 10), 3: (5, 6, 7)}  # nhóm tam hợp (chi % 4, Tý=0) -> 3 năm


def can_chi(y):
    return f"{CAN[y % 10]} {CHI[y % 12]}"


def menh(y):
    c = {"Giáp": 1, "Ất": 1, "Bính": 2, "Đinh": 2, "Mậu": 3, "Kỷ": 3, "Canh": 4, "Tân": 4, "Nhâm": 5, "Quý": 5}[CAN[y % 10]]
    s = c + ((y - 4) % 12 % 6) // 2
    return {1: "Kim", 2: "Thuỷ", 3: "Hoả", 4: "Thổ", 5: "Mộc"}[s - 5 if s > 5 else s]


def cung(y, nam=True):  # năm sinh 19xx
    a = (y % 100 - 1) % 9 + 1
    c = (10 - a) if nam else (5 + a - 1) % 9 + 1
    return (2 if nam else 8) if c == 5 else c


def hop_lam_nha(y, nam_lam):
    """Tránh Kim Lâu, Hoang Ốc, Tam Tai theo cách tính phổ biến."""
    t = nam_lam - y + 1
    return t % 9 not in (1, 3, 6, 8) and (t // 10 + t % 10 - 1) % 6 + 1 in (1, 2, 4) and (nam_lam - 4) % 12 not in TAM_TAI[(y - 4) % 12 % 4]


def nam_thuan(y, tu):
    return [n for n in range(tu, tu + 9) if hop_lam_nha(y, n)][:3]


LUU_Y = "Tính theo năm âm lịch, quan niệm dân gian, để tham khảo."
THE = ["#phongthuy", "#tuoilamnha", "#huongnha", "#dinhmui2027", "#bietthu"]


def _bai(id_, title, cap, slides, tags=THE):
    return {"id": id_, "channel": "phongthuy", "angle": "Chuẩn bị năm Đinh Mùi 2027", "title": title, "caption": "\n".join(cap), "hashtags": tags, "sources": [],
            "cta": cap[-1], "mau": "tra-cuu", "slides": slides}


def _bang(id_, title, hook, lead, h_bang, cot, hang, doc, chot, cap, q=("luxury villa pool evening", "villa courtyard garden"), tags=THE, moi=9):
    sl = [{"style": "cover", "tag": "Tra cứu", "h": hook, "lead": lead, "v": re.sub(r"<[^>]+>", "", hook) + " " + lead, "q": q[0], "hook": ""}]
    k = -(-len(hang) // moi); c = -(-len(hang) // k)
    for i in range(k):
        p = hang[i * c:(i + 1) * c]
        sl.append({"tag": "Bảng tra", "h": h_bang + (f" <em>{p[0][0][:4]}–{p[-1][0][:4]}</em>" if k > 1 else ""), "bang": {"cot": cot, "hang": p},
                   "hook": "", "v": doc})
    sl.append({"tag": "Góc nhìn", "h": chot, "lead": cap[-1], "v": re.sub(r"<[^>]+>", "", chot) + " " + cap[-1], "q": q[1]})
    return _bai(id_, title, cap, sl, tags)


ANH_NHA = ["modern villa facade lights", "luxury villa pool evening", "luxury mansion exterior", "villa garden house", "modern house architecture exterior"]
ANH_XAY = ["architect blueprint house", "house construction site", "architecture floor plan desk"]
ANH_TRONG = ["luxury living room interior", "modern living room sofa", "villa interior design", "elegant dining room interior"]
ANH_CUOI = ["villa living room natural light", "house garden terrace", "villa courtyard garden", "living room window garden"]


def _mot_tuoi(y, nam):
    cc, m, a, b = can_chi(y), menh(y), cung(y), cung(y, False)
    th = nam_thuan(y, nam)
    dau = f"Năm {nam} thuận để động thổ" if nam in th else f"Năm thuận gần nhất: {th[0]}"
    cta = f"Nhà mình có ai {cc} {y} không, đang ở nhà hướng nào?"
    sl = [{"style": "cover", "tag": "Tuổi & nhà", "h": f"{cc} {y}: <em>làm nhà năm nào thuận?</em>", "lead": f"Mệnh {m}, hướng nhà và năm làm nhà hợp tuổi.", "q": ANH_NHA[y % 5], "hook": "",
           "v": f"Người sinh năm {y}, tuổi {cc}, làm nhà năm nào thuận và chọn hướng nào?"},
          {"tag": "Năm làm nhà", "h": f"Động thổ: <em>{', '.join(map(str, th))}</em>", "lead": f"{dau}. Cách tính phổ biến xét Kim Lâu, Hoang Ốc và Tam Tai.", "q": ANH_XAY[y % 3], "hook": "Hướng nào hợp?",
           "v": f"{dau}, theo cách tính dân gian phổ biến."},
          {"tag": "Hướng nhà", "h": "Hướng hợp: <em>nam và nữ khác nhau</em>", "bang": {"cot": ["", f"Nam ({CUNG[a]})", f"Nữ ({CUNG[b]})"], "hang": [[t, HUONG_TOT[a][i], HUONG_TOT[b][i]] for i, t in enumerate(["Sinh Khí", "Thiên Y", "Diên Niên", "Phục Vị"])]},
           "hook": "Còn màu xe?", "v": f"Nam {cc} hợp nhất hướng {HUONG_TOT[a][0]}, nữ {cc} hợp nhất hướng {HUONG_TOT[b][0]}."},
          {"tag": "Màu sắc", "h": f"Mệnh {m}: <em>màu xe, màu nhà</em>", "lead": f"Nhóm màu hợp: {MAU_XE[m]}. Dùng làm điểm nhấn, không cần sơn kín cả nhà.", "q": ANH_TRONG[y % 4], "hook": "", "v": f"Mệnh {m} hợp các màu {MAU_XE[m]}."},
          {"tag": "Góc nhìn", "h": "Nhà thoáng, đủ sáng <em>vẫn là gốc</em>", "lead": cta, "q": ANH_CUOI[y % 4], "v": f"Tuổi để tham khảo, nhà thoáng và đủ sáng vẫn là gốc. {cta}"}]
    return _bai(f"tuoi-{y}-lam-nha", f"{cc} {y}: làm nhà năm nào thuận, hướng nào hợp", [f"{cc} {y} làm nhà năm nào thuận, chọn hướng nào? 🏡", f"Lướt xem năm động thổ, hướng nhà và màu hợp mệnh {m}. {LUU_Y}", cta], sl,
                ["#phongthuy", f"#tuoi{kho_dau(CHI[y % 12])}", f"#sinhnam{y}", "#tuoilamnha", "#bietthu"])


def kho_dau(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("đ", "d")) if unicodedata.category(c) != "Mn")


def _ds_tra_cuu(nam):
    ten = lambda y: f"{y} {can_chi(y)}"
    hop = [y for y in range(1960, 1991) if hop_lam_nha(y, nam)]
    hg = lambda g: [[ten(y), HUONG_TOT[cung(y, g)][0], HUONG_TOT[cung(y, g)][1]] for y in NAM_SINH]
    hoi = "Anh chị sinh năm nào, nhà đang quay hướng gì?"
    ds = [(f"tuoi-lam-nha-{nam}", lambda: _bang(f"tuoi-lam-nha-{nam}", f"Bảng tuổi hợp làm nhà năm {nam}", f"{len(hop)} tuổi <em>thuận làm nhà {nam}</em>", "Sinh từ 1960 đến 1990, xem có tuổi mình không.",
            f"Tuổi thuận <em>động thổ {nam}</em>", ["Năm sinh", "Nam: hướng", "Nữ: hướng"], [[ten(y), HUONG_TOT[cung(y)][0], HUONG_TOT[cung(y, False)][0]] for y in hop],
            f"Các năm sinh thuận động thổ năm {nam} theo cách tính dân gian: " + ", ".join(map(str, hop)) + ".", "Không có tên mình? <em>Nhờ người hợp tuổi động thổ</em>",
            [f"{len(hop)} tuổi thuận làm nhà năm {nam}, có anh chị không? 🏡", f"Lưu lại bảng này để khi cần có ngay. {LUU_Y}", "Anh chị sinh năm nào? Để lại năm sinh, mình xem giúp năm thuận."])),
          ("huong-nha-nam", lambda: _bang("huong-nha-nam", "Bảng hướng nhà hợp tuổi nam 1965–1990", "Nam 1965–1990: <em>nhà hướng nào hợp?</em>", "Tra đúng năm sinh, xem 2 hướng hợp nhất.", "Nam sinh", ["Năm sinh", "Hợp nhất", "Hợp nhì"], hg(True),
            "Anh tra năm sinh ở cột đầu, hai cột sau là hai hướng hợp nhất.", "Hướng hợp tuổi, <em>nhưng nhà phải thoáng</em>", ["Nam sinh 1965–1990: nhà hướng nào hợp tuổi? 🧭", f"Lưu lại bảng tra theo năm sinh. {LUU_Y}", hoi])),
          ("mau-xe", lambda: _bang("mau-xe-hop-menh", "Bảng màu xe hợp mệnh theo năm sinh 1965–1990", "Sinh năm nào, <em>đi xe màu gì?</em>", "Tra năm sinh ra mệnh và màu xe hợp.", "Sinh năm", ["Năm sinh", "Mệnh", "Màu xe hợp"], [[ten(y), menh(y), ", ".join(MAU_XE[menh(y)].split(", ")[:2])] for y in NAM_SINH],
            "Tra năm sinh để biết mệnh và nhóm màu xe hợp.", "Hợp mệnh là một phần, <em>hợp gu mới đi lâu</em>", ["Sinh năm nào, đi xe màu gì cho hợp mệnh? 🚘", f"Lưu lại bảng tra trước khi chọn màu xe. {LUU_Y}", "Anh chị sinh năm nào, đang đi xe màu gì?"],
            ("black luxury car villa", "luxury car driveway"), ["#phongthuy", "#mauxehopmenh", "#xesang", "#dinhmui2027", "#doanhnhan"])),
          ("huong-nha-nu", lambda: _bang("huong-nha-nu", "Bảng hướng nhà hợp tuổi nữ 1965–1990", "Nữ 1965–1990: <em>nhà hướng nào hợp?</em>", "Tra đúng năm sinh, xem 2 hướng hợp nhất.", "Nữ sinh", ["Năm sinh", "Hợp nhất", "Hợp nhì"], hg(False),
            "Chị tra năm sinh ở cột đầu, hai cột sau là hai hướng hợp nhất.", "Hướng hợp tuổi, <em>nhưng nhà phải thoáng</em>", ["Nữ sinh 1965–1990: nhà hướng nào hợp tuổi? 🧭", f"Lưu lại bảng tra theo năm sinh. {LUU_Y}", hoi])),
          ("ban-lam-viec", lambda: _bang("huong-ban-lam-viec", "Bảng hướng bàn làm việc hợp tuổi 1965–1990", "Bàn làm việc: <em>ngồi quay hướng nào?</em>", "Tra năm sinh, nam và nữ khác nhau.", "Sinh năm", ["Năm sinh", "Nam", "Nữ"], [[ten(y), HUONG_TOT[cung(y)][0], HUONG_TOT[cung(y, False)][0]] for y in NAM_SINH],
            "Tra năm sinh để biết hướng ngồi hợp nhất cho nam và nữ.", "Ngồi có điểm tựa, <em>nhìn thấy cửa ra vào</em>", ["Bàn làm việc nên quay hướng nào cho hợp tuổi? 💼", f"Lưu lại để kê bàn đầu năm. {LUU_Y}", "Bàn làm việc của anh chị đang quay hướng nào?"],
            ("luxury home office desk", "modern office desk window")))]
    # một năm sinh, một bài: tuổi thuận làm nhà năm nay lên trước, rồi tới các tuổi còn lại
    tt = [y for y in hop if y in NAM_SINH] + [y for y in reversed(NAM_SINH) if y not in hop]
    don = [(f"tuoi-{y}", lambda y=y: _mot_tuoi(y, nam)) for y in tt]
    ra = []
    while ds or don:  # xen kẽ: 1 bảng, 2 bài một tuổi
        ra += ds[:1] + don[:2]; ds, don = ds[1:], don[2:]
    return ra


def tra_cuu(nam, titles, tu_khoa=""):
    """Bài tra cứu kế tiếp chưa làm (None nếu hết). Từ khoá có năm sinh 19xx thì làm đúng tuổi đó."""
    m = re.search(r"\b(19[6-9]\d)\b", tu_khoa or "")
    if m and int(m[1]) in NAM_SINH:
        return _mot_tuoi(int(m[1]), nam)
    for _, f in _ds_tra_cuu(nam):
        st = f()
        if st["title"] not in titles:
            return st
    return None


# ---------- Đoán giá ----------
DA_LAM = ("BM24-63", "BM58-03")  # đã làm ở bản tool cũ
WEB = "https://quycan.com/"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
# Dấu vân ảnh của 2 phối cảnh đã soi tận mắt: chỉ ảnh khớp mới được dùng, để không bao giờ lọt phần có giá.
VAN = {"Liền kề": "3fff7fff1fff1fff1fff3fff7f77ffffdfe7fb1e060003000000000000400000", "Song lập": "fff0ffffffffffffffffffffffeffffcf6740430007000000000000000000600"}


def _tai(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?=&%"), headers=UA), timeout=30) as r:
        return r.read()


def van_anh(im):
    g = list(im.convert("L").resize((16, 16)).getdata()); tb = sum(g) / 256
    return f"{int(''.join('1' if x > tb else '0' for x in g), 2):064x}"


def cat_anh(im):
    w, h = im.size
    return im.crop((int(.465 * w), int(.105 * h), int(.95 * w), int(.86 * h)))


def loai_can(im):
    v = int(van_anh(im), 16)
    kc = {k: bin(v ^ int(x, 16)).count("1") for k, x in VAN.items()}
    k = min(kc, key=kc.get)
    return k if kc[k] <= 30 else ""


def can_hot(s):
    """[(mã, link, phân khu)] các căn SIÊU HOT thuộc Hạ Long trên trang chủ quycan.com."""
    ra = []
    for it in s.split('<div class="item">')[1:]:
        it = it[:9000]
        a = re.search(r'href="(https://quycan\.com/quy-can/\d+)" title="([^"]+)"', it)
        b = re.search(r'du-an/[^"]+" title="([^"]+)"', it)
        if a and b and "SIÊU HOT" in it and re.search(r"(?i)vịnh bình minh|thiên đường", html.unescape(b[1])) and a[2] not in [x[0] for x in ra]:
            ra.append((a[2], a[1], html.unescape(b[1]).title()))
    return ra


def doan_gia(bid, titles, ma=""):
    """Một bài Đoán giá cho căn HOT chưa làm. None nếu không lấy được."""
    from PIL import Image
    ds = can_hot(_tai(WEB).decode("utf-8", "ignore"))
    for c, u, pk in ds:
        if (ma and ma.upper() != c.upper()) or (not ma and (c in DA_LAM or any(c in t for t in titles))):
            continue
        s = _tai(u).decode("utf-8", "ignore")
        t = re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"(?s)<(script|style).*?</\1>", "", s))))
        lay = lambda k: (re.search(re.escape(k) + r":[ \n]*([^\n]+)", t) or ["", ""])[1].strip()
        dat, xd, bg = lay("Diện tích đất"), lay("Diện tích xây dựng"), lay("Tiêu chuẩn bàn giao")
        dat = re.sub(r"\s*m2?$", "", dat).replace(".", ","); xd = re.sub(r"\s*m2?$", "", xd).replace(".", ",")
        if bg.lower() not in ("thô", "hoàn thiện", "giãn xây"):
            bg = ""
        if not re.fullmatch(r"\d+(,\d+)?", dat):
            continue
        anh = re.search(r"uploads/images/apartment/[\d/]+/" + re.escape(c) + r"\.jpg", html.unescape(s)) or re.search(r"uploads/images/apartment/[\d/]+/" + re.escape(c) + r"\.jpg", html.unescape(_tai(WEB).decode("utf-8", "ignore")))
        ten, id_ = "", "doan-gia-" + re.sub(r"[^a-z0-9]+", "-", kho_dau(c))
        os.makedirs(kho.p("img"), exist_ok=True)
        luu = lambda im, k: im.convert("RGB").save(kho.p("img", f"{bid}__{id_}-{k}.jpg"), "JPEG", quality=86, optimize=True)
        tc = Image.open(io.BytesIO(_tai(WEB + "uploads/images/project/2026/04/14/hlx.jpg"))).convert("RGB")
        w, h = tc.size
        luu(tc.crop((int(.3 * w), 0, int(.3 * w) + int(h * 9 / 16), h)), 1); luu(tc, 3)
        can = None
        if anh:
            can = cat_anh(Image.open(io.BytesIO(_tai(WEB + anh[0]))).convert("RGB")); ten = loai_can(can)
        if ten:
            can = can.resize((can.width * 2, can.height * 2), Image.LANCZOS) if can.width < 900 else can
            luu(can, 2); luu(can, 4)
        ten2 = ten.lower() or "nhà thấp tầng"
        img = lambda k: {"img": f"img/{bid}__{id_}-{k if ten or k in (1, 3) else 3}.jpg", "credit": "Phối cảnh dự án"}
        co_xd = bool(re.fullmatch(r"\d+(,\d+)?", xd)) and xd != "0"
        li = ([["Diện tích xây dựng:", f"{xd} m²"]] if co_xd else []) + ([["Bàn giao:", bg.lower()]] if bg else [])
        cta = "Anh chị đoán bao nhiêu tỷ? Gõ 1 con số thôi."
        return {"id": id_, "channel": "bds", "angle": "Chọn tài sản thấp tầng", "mau": "doan-gia", "title": f"Đoán giá: {ten2} {c} {pk}", "cta": cta,
                "caption": f"{ten2[0].upper() + ten2[1:]} {dat} m² ở Hạ Long Xanh: giá bao nhiêu? 🤔\nLướt xem diện tích, vị trí rồi đoán thử nhé.\n{cta}",
                "hashtags": ["#batdongsan", "#vinhomesglobalgate", "#halongxanh", "#doangia", "#bietthu"], "sources": [["Thông tin căn: quycan.com", u]],
                "slides": [{"style": "cover", "tag": "Đoán giá", "h": f"{dat} m² bên vịnh: <em>giá bao nhiêu?</em>", "lead": "Vinhomes Global Gate Hạ Long. Xem hết rồi đoán thử.", "hook": "", "v": f"Căn {ten2} {dat} mét vuông ở Hạ Long, giá bao nhiêu? Xem hết rồi đoán thử nhé.", **img(1)},
                           {"tag": "Căn " + c, "h": f"{ten2[0].upper() + ten2[1:]} <em>{dat} m² đất</em>", **({"li": li} if li else {"lead": "Căn thấp tầng trong khu đô thị ven vịnh."}), "hook": "Nằm ở đâu?", "v": f"Căn {ten2}, {dat} mét vuông đất" + (f", {xd} mét vuông xây dựng" if co_xd else "") + ".", **img(2)},
                           {"tag": "Vị trí", "h": f"Phân khu <em>{pk}</em>", "li": [["Dự án:", "Vinhomes Global Gate Hạ Long"], ["Khu đô thị:", "Hạ Long Xanh, Quảng Ninh"]], "hook": "Vậy giá bao nhiêu?", "v": f"Căn nằm ở phân khu {pk}, Vinhomes Global Gate Hạ Long.", **img(3)},
                           {"tag": "Góc nhìn", "big": "? tỷ", "bigl": "Giá căn " + c, "h": "Anh chị đoán <em>bao nhiêu tỷ?</em>", "lead": "Gõ 1 con số ở bình luận, mình trả lời từng người.", "v": cta, **img(4)}]}
    return None
