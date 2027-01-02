"""Quét tin + viết bài bằng Gemini (miễn phí), chạy trên GitHub Actions.
  python src/quet.py '<cấu hình JSON>' <rid>
Cấu hình: {"channels":[{"id":"bds","n":2,"topics":[...],"keyword":""},...], "label":"..."}; rỗng = data/settings.json (lượt 8h sáng).
Ra: data/batches/<batchId>.json + ảnh img/<batchId>__<id>-<k>.jpg (Pixabay), trạng thái data/req/<rid>.json."""
import html, json, os, re, sys, time, unicodedata, urllib.request, urllib.error, urllib.parse, email.utils
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho, baimau

VN = timezone(timedelta(hours=7))
NOW = datetime.now(VN)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
# Mỗi mẫu Gemini có hạn mức miễn phí RIÊNG theo ngày (23/12: bản flash mới nhất chỉ 20 lượt/ngày), nên xếp nhiều mẫu, hay nhất trước.
MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-flash-latest", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash",
                      "gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"] if m]
HAN_CHOT = time.time() + 17 * 60  # quá mốc này thôi gọi Gemini, để kịp lưu trước khi GitHub ngắt (quet.yml: 25 phút)
HET = set()  # mẫu đã hết lượt trong ngày hoặc không còn: bỏ qua luôn, không chờ

FEEDS = {
    "bds": ["https://vnexpress.net/rss/bat-dong-san.rss", "https://dantri.com.vn/rss/bat-dong-san.rss", "https://cafef.vn/bat-dong-san.rss",
            "https://vietnamnet.vn/rss/bat-dong-san.rss", "https://thanhnien.vn/rss/kinh-te/dia-oc.rss", "https://tuoitre.vn/rss/nha-dat.rss",
            "https://baoquangninh.vn/rss/kinh-te.rss", "https://vnexpress.net/rss/kinh-doanh.rss", "https://cafef.vn/tai-chinh-ngan-hang.rss"],
    "oto": ["https://vnexpress.net/rss/oto-xe-may.rss", "https://dantri.com.vn/rss/o-to-xe-may.rss", "https://vietnamnet.vn/rss/oto-xe-may.rss",
            "https://thanhnien.vn/rss/xe.rss", "https://tuoitre.vn/rss/xe.rss"],
}
TUOI = {"bds": 5, "oto": 7}  # 15/12: BĐS lọc chặt hơn nên lấy tin 5 ngày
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
    "oto": "",  # kênh ô tô dùng LUAT_OTO riêng (14/12 anh duyệt: bàn luận góc nhìn, không đưa tin)
    "phongthuy": "Kênh 'Chuyện Phong Thuỷ': kiến thức VĂN HOÁ dân gian (nhà ở, biệt thự, văn phòng, ngày lễ, mệnh ngũ hành, vật phẩm). Không phán vận hạn, không doạ, không bán dịch vụ tâm linh, ghi 'tham khảo' khi cần. Không cần nguồn báo: \"sources\": []. Caption dòng 3 thường là \"Lưu lại ...\".",
}

# 14/12: kênh "Chuyện xe sang" đổi từ ĐƯA TIN sang BÀN LUẬN GÓC NHÌN. Tin báo chỉ là cái cớ/chất liệu.
GOC = ["So sánh tầm tiền & gu", "Tâm lý & vị thế người giàu", "Chi phí & trải nghiệm thực tế", "Lối sống & không gian đỗ/sống"]
GOC_NGAN = {GOC[0]: "Tầm tiền & gu", GOC[1]: "Tâm lý & vị thế", GOC[2]: "Chi phí thật", GOC[3]: "Lối sống"}
CAM = ["bảng giá", "giá mới nhất", "mới nhất", "hot", "tậu", "đại gia", "kỷ lục", "gây sốt", "choáng", "sốc", "khủng", "đỉnh chóp",
       "rẻ bất ngờ", "giảm sốc", "chốt đơn", "ưu đãi", "khuyến mãi", "siêu phẩm", "cực phẩm", "xôn xao", "náo loạn", "dân mạng"]
LUAT_OTO = """Bạn là người viết kênh TikTok ảnh cuộn "Chuyện xe sang" (carousel dọc 9:16, tiếng Việt).
NGƯỜI ĐỌC: chủ doanh nghiệp, nhà đầu tư, người giàu 35–60 tuổi (tệp mua biệt thự, liền kề). Họ KHÔNG quan tâm tin giật gân, drama, bảng giá niêm yết kiểu báo mạng. Họ quan tâm: vị thế ngầm, sự kín tiếng, trải nghiệm thực tế, độ bền và giá trị sử dụng, sự thoải mái cho gia đình và hàng ghế sau, góc nhìn sắc sảo, đồng cảm.
TƯ DUY: KHÔNG ĐƯA TIN mà BÀN LUẬN GÓC NHÌN. Tin báo (nếu có) chỉ là cái cớ. Đặt câu hỏi góc nhìn, so sánh 2 trường phái, chỉ ra nghịch lý, hoặc kể trải nghiệm thực tế khiến người có tiền thấy "đúng mình" hoặc muốn vào phản biện.
GIỌNG: điềm tĩnh, sắc sảo, thực tế, tôn trọng gu người đọc. Không sáo rỗng, không phô trương rẻ tiền, không dạy đời, không chê hay hạ thấp hãng/nước nào để nâng lựa chọn kia. Xưng "anh chị" khi hỏi.
CẤM: kiểu "Bảng giá mới nhất...", "Hot: đại gia tậu...", "Kỷ lục đấu giá...", "giá sốc", "siêu phẩm", "gây sốt", "dân mạng xôn xao". Không nêu tên người thật (đại gia, ca sĩ) trên thẻ hay caption. Không liệt kê thông số khô khan; tối đa 1 con số trên cả bài và chỉ khi nó phục vụ luận điểm.
CHỌN ĐÚNG 1 GÓC "angle" trong 4 góc: "So sánh tầm tiền & gu" | "Tâm lý & vị thế người giàu" | "Chi phí & trải nghiệm thực tế" | "Lối sống & không gian đỗ/sống".
CẤU TRÚC 5 thẻ (slides):
- Thẻ 1 (style "cover"): "h" = HOOK tối đa 10 chữ (đếm cả chữ trong <em>), gây tò mò hoặc tạo đối lập rõ và PHẢI nêu tên 2 mẫu xe để so, hoặc 1 vật cụ thể trên xe (vd "Cùng tầm tiền: LX 600 hay Range Rover?", "Ghế da sáng màu: sang hay phiền?"), bọc 2–4 chữ đắt bằng <em>...</em>; "lead" 1 câu ≤ 60 ký tự đặt vấn đề.
- Thẻ 2–4: mỗi thẻ MỘT luận điểm rõ. "tag" = 2–3 chữ tên luận điểm (vd "Hàng ghế sau", "Giữ giá", "Chỗ đỗ"); "h" ≤ 48 ký tự là câu luận điểm, có <em>; thêm "lead" (1 câu ≤ 80 ký tự, trải nghiệm thật, chi tiết đời thường) HOẶC "li" = 2 cặp ["Nhãn:", "nội dung ≤ 45 ký tự"] (dùng cho so sánh 2 trường phái, vd ["Trường phái A:", "..."],["Trường phái B:", "..."]). Thẻ 2–4 có "hook" (≤ 28 ký tự, gợi lướt tiếp).
- Thẻ 5 (chốt): "tag" "Góc nhìn"; "h" = câu chốt quan điểm ≤ 48 ký tự; "lead" = CÂU HỎI THẢO LUẬN ngắn (= "cta"). Không "follow đi", không hook.
- Mỗi thẻ: "v" = lời đọc 1–2 câu tự nhiên (số đọc thành chữ).
- Mỗi thẻ: "anh" = mô tả ẢNH CHỤP THẬT tiếng Việt cần dùng (xe thật/nội thất/hàng ghế sau/garage biệt thự/sảnh khách sạn/phong cách sống sang trọng, rõ nét). Không phong cảnh mờ, không ảnh minh hoạ lạc đề, không hình vẽ.
- Mỗi thẻ: "q" = 2–5 từ khoá TIẾNG ANH để tìm đúng ảnh đó trên Pixabay (vd "luxury car rear seat", "black suv villa driveway", "chauffeur opening car door", "car interior leather"). Từ khoá PHẢI có chữ "car" hoặc "suv" (hoặc tên hãng khi thẻ nói đúng hãng đó), không tìm nhà, phong cảnh, người không có xe.
- "xe" = 1–2 tên mẫu xe TIẾNG ANH mà bài đang bàn (vd ["toyota land cruiser","lexus lx"], ["mercedes s class"]); bài bàn chung thì ghi 2 mẫu tiêu biểu đúng phân khúc. Dùng để tìm ảnh đúng mẫu.
- "angle" = 1 trong 4 góc ở trên (ghi đúng chữ). "cta" = câu hỏi thảo luận ≤ 90 ký tự, mở (không phải CÓ/KHÔNG), kéo người đúng tệp vào tranh luận (bài so 2 xe thì gọi lại đúng tên 2 xe, vd "LX 600 hay Range Rover, anh chị chọn chiếc nào?").
- CHỈ dùng sự thật có trong bài nguồn hoặc kiến thức phổ thông chắc chắn đúng; không bịa số, không bịa giá. Trải nghiệm thì viết dạng quan sát chung ("nhiều chủ xe kể…", "ngồi sau 2 tiếng mới thấy…").
- "caption" = đúng 3 dòng nối bằng \\n: (1) câu móc góc nhìn ≤ 80 ký tự có từ khoá khách hay tìm (tên dòng xe hoặc "xe sang"), có thể 1 emoji cuối, không giật tít; (2) lý do lướt ("Lướt xem 3 điều …"); (3) đúng câu "cta".
- "hashtags" = 4–5 cái: #xesang + 2 đúng ngách (dòng xe/chủ đề) + 1 theo tệp (#doanhnhan, #nguoithanhdat, #bietthu...). Không #fyp.
- "title" = tiêu đề bài ≤ 70 ký tự theo kiểu góc nhìn (không phải tít báo). "id" = chữ thường không dấu nối gạch, ≤ 40 ký tự.
Trả về JSON đúng cấu trúc bài như ví dụ (không có img); nếu được yêu cầu nhiều bài thì bọc trong {"bai":[...]}."""


# 15/12 anh duyệt: kênh "Xuân Đông BĐS" viết theo góc nhìn CỐ VẤN TÀI SẢN cho người có 10–50 tỷ, không đưa tin thời sự.
BDS_BO = ["nhà ở xã hội", "noxh", "nhà xã hội", "chung cư giá rẻ", "chung cư bình dân", "căn hộ giá rẻ", "nhà giá rẻ", "thu nhập thấp",
          "người thu nhập thấp", "công nhân", "nhà trọ", "phòng trọ", "ký túc xá", "vay mua nhà lần đầu", "gói vay 120", "gói 120.000",
          "người trẻ mua nhà", "người trẻ", "mua nhà dưới", "voucher", "nội thất", "cây cảnh", "tái định cư", "tranh chấp thừa kế", "chia thừa kế", "anh em", "ly hôn", "vợ chồng", "mẹ chồng", "con dâu",
          "đánh nhau", "hàng xóm", "cưỡng chế", "lừa đảo", "bắt tạm giam", "khởi tố", "truy nã", "chết", "tử vong", "cháy", "sập",
          "nhà ống", "đất nền tỉnh lẻ", "chung cư mini", "sổ hồng chung cư cũ"]
BDS_GIU = ["lãi suất", "tỷ giá", "tín dụng", "dòng tiền", "ngân hàng nhà nước", "trái phiếu", "lạm phát", "vàng", "chứng khoán", "fdi", "gdp",
           "cao tốc", "đường sắt", "metro", "sân bay", "cảng", "cây cầu", "cầu vượt", "vành đai", "hạ tầng", "quốc lộ 18", "hà nội - hải phòng", "hải phòng",
           "quảng ninh", "hạ long", "vân đồn", "quảng yên", "móng cái", "quy hoạch", "đại đô thị", "khu đô thị", "đô thị biển", "siêu dự án",
           "biệt thự", "liền kề", "shophouse", "thấp tầng", "nhà phố", "dinh thự", "nghỉ dưỡng", "second home", "ngôi nhà thứ hai", "resort",
           "hàng hiệu", "branded", "vinhomes", "vingroup", "tập đoàn", "tháp", "cao ốc", "văn phòng hạng a", "global gate", "hạ long xanh", "sun group", "masterise", "đấu giá đất", "đấu giá",
           "giá đất", "bảng giá đất", "thuế", "luật đất đai", "sổ đỏ", "pháp lý dự án", "khách nước ngoài", "người nước ngoài", "siêu giàu", "giới giàu"]
GOC_BDS = ["Dòng tiền & lãi suất", "Hạ tầng & quy hoạch", "Chọn tài sản thấp tầng", "Second home & nghỉ dưỡng"]
CAM_BDS = ["sốc", "gây sốt", "sốt đất", "cháy hàng", "hot", "chốt ngay", "chốt đơn", "mua ngay", "liên hệ", "inbox", "hotline", "zalo",
           "giá tốt nhất", "suất ngoại giao", "cơ hội vàng", "có một không hai", "x2", "x3", "lãi khủng", "khủng", "đổ xô", "xôn xao", "dân mạng",
           "đừng bỏ lỡ", "nhanh tay", "kỷ lục", "choáng", "bùng nổ"]
LUAT_BDS = """Bạn viết kênh TikTok ảnh cuộn "Xuân Đông BĐS" (carousel dọc 9:16, tiếng Việt).
NGƯỜI ĐỌC: người giàu, chủ doanh nghiệp, nhà đầu tư 35–60 tuổi, đang có 10–50 tỷ, quan tâm biệt thự, liền kề, shophouse, đô thị biển như Vinhomes Global Gate Hạ Long (tên pháp lý KĐT Hạ Long Xanh), second home.
TƯ DUY: KHÔNG viết bản tin thời sự. Mọi thông tin vĩ mô (lãi suất, tỷ giá, tín dụng, đường sắt, cao tốc, đấu giá, quy hoạch…) phải được diễn giải dưới câu hỏi: "Người có 10–50 tỷ nên nhìn tín hiệu này thế nào cho bài toán tài sản thấp tầng?". Tin báo chỉ là chất liệu. Phân tích cơ hội, rủi ro hoặc nguyên tắc chọn tài sản.
GIỌNG: như một nhà cố vấn tài sản riêng (Private Wealth Advisor): điềm tĩnh, sắc sảo, tôn trọng trí tuệ người đọc. Tuyệt đối không hô hào, không giật tít rẻ tiền, không chào bán, không số điện thoại, không "liên hệ/inbox/zalo", không hứa lợi nhuận, không dự đoán giá chắc chắn. Xưng "anh chị" khi hỏi.
CẤM chữ kiểu môi giới/báo mạng: "sốc", "gây sốt", "sốt đất", "cháy hàng", "hot", "chốt ngay", "cơ hội vàng", "suất ngoại giao", "x2 tài sản", "lãi khủng", "đổ xô", "dân mạng xôn xao", "đừng bỏ lỡ", "nhanh tay". Không nêu tên người thật.
CHỌN ĐÚNG 1 GÓC "angle": "Dòng tiền & lãi suất" | "Hạ tầng & quy hoạch" | "Chọn tài sản thấp tầng" | "Second home & nghỉ dưỡng".
CẤU TRÚC 5 thẻ (slides):
- Thẻ 1 (style "cover"): "h" = HOOK 8–12 chữ (đếm cả chữ trong <em>), PHẢI có TÊN RIÊNG của dự án/tuyến đường/địa danh hoặc 1 CON SỐ có trong bài nguồn, rồi chạm vào điều người có tài sản quan tâm (vd "Hà Nội về Hạ Long 23 phút: đất nào hưởng lợi?", "Trump Tower 86 tầng: Hà Nội đổi khác ra sao?"). Không mở bằng câu chung chung kiểu "dòng tiền lớn nên đi đâu", bọc 2–4 chữ đắt bằng <em>...</em>; "lead" 1 câu ≤ 60 ký tự đặt vấn đề.
- Thẻ 2–4: mỗi thẻ MỘT luận điểm sắc bén (cơ hội / rủi ro / nguyên tắc chọn tài sản). "tag" = 2–3 chữ tên luận điểm (vd "Cơ hội", "Rủi ro", "Nguyên tắc"); "h" = câu luận điểm ≤ 55 ký tự, có <em>; "lead" = 1–2 câu phân tích. TỔNG chữ "h" + "lead" mỗi thẻ 30–45 chữ (đếm từng tiếng). Có thể thêm "big" + "bigl" (tối đa 1 con số cả bài, phải có NGUYÊN VĂN trong bài nguồn). Thẻ 2–4 có "hook" (≤ 28 ký tự, gợi lướt tiếp).
- Thẻ 5 (chốt): "tag" "Góc nhìn"; "h" = 1 nhận định đắt giá ≤ 55 ký tự; "lead" = 1 CÂU HỎI MỞ tinh tế (= "cta") kéo nhà đầu tư vào bình luận tranh luận (không phải CÓ/KHÔNG, không mời mua). Không hook, không "follow".
- Mỗi thẻ: "v" = lời đọc 1–2 câu tự nhiên (số đọc thành chữ, vd "6 phẩy 5 phần trăm").
- Mỗi thẻ: "anh" = mô tả ẢNH CHỤP THẬT tiếng Việt (kiến trúc biệt thự, đô thị ven biển, vịnh Hạ Long, cảnh quan sang trọng, ánh sáng tự nhiên đẹp, hạ tầng thật như cầu/cao tốc khi thẻ nói về hạ tầng). Không hình vẽ, không mô hình nhà/đồ chơi, không ảnh tiền, không người mẫu, không ảnh văn phòng chung chung, không ảnh quá tối.
- Mỗi thẻ: "q" = 2–5 từ khoá TIẾNG ANH để tìm đúng ảnh đó trên Pixabay (vd "luxury villa exterior", "modern villa pool sunset", "coastal city aerial", "Halong Bay Vietnam", "highway bridge aerial").
- "angle" = 1 trong 4 góc trên (đúng chữ). "cta" = câu hỏi mở ≤ 90 ký tự (vd "Với anh chị, biệt thự biển là nơi nghỉ hay là nơi giữ tài sản?").
- CHỈ dùng số liệu có trong bài nguồn. Không bịa số, không bịa giá, không khẳng định giá sẽ tăng.
- "caption" = đúng 3 dòng nối bằng \\n: (1) câu móc góc nhìn ≤ 80 ký tự có từ khoá khách hay tìm (biệt thự, Hạ Long, lãi suất, second home…), có thể 1 emoji cuối, không giật tít; (2) lý do lướt ("Lướt xem 3 điều …", thêm "(theo báo dd/mm)" nếu dùng tin); (3) đúng câu "cta".
- "hashtags" = 4–5 cái: #batdongsan + 2 đúng ngách (#bietthu, #halong, #secondhome, #laisuat…) + 1 theo tệp (#nhadautu, #doanhnhan). Không #fyp.
- "title" = tiêu đề bài ≤ 70 ký tự kiểu góc nhìn (không phải tít báo). "id" = chữ thường không dấu nối gạch, ≤ 40 ký tự.
Trả về JSON đúng cấu trúc bài như ví dụ (không có img); nếu được yêu cầu nhiều bài thì bọc trong {"bai":[...]}."""


# 15/12 anh duyệt: kênh "Chuyện Phong Thuỷ" = PHONG THUỶ THỰC TẾ & GÓC NHÌN KHÔNG GIAN SỐNG cho chủ biệt thự/liền kề 35–60.
GOC_PT = ["Chọn thế đất & chọn căn", "Lưu ý từ bản vẽ", "Sân vườn, mặt nước & ánh sáng", "Gia đạo & không gian sinh hoạt", "Vượng khí làm ăn", "Chuẩn bị năm Đinh Mùi 2027"]
CAM_PT = ["bùa", "bùa chú", "trấn yểm", "yểm", "đại kỵ", "đại hung", "rước họa", "rước hoạ", "tai họa", "tai hoạ", "xui xẻo", "xui", "tán gia bại sản",
          "phá sản", "mất của", "chết", "tử vong", "bệnh tật", "ly tán", "vận hạn", "giải hạn", "cúng giải", "kích tài lộc", "hút tài lộc", "tiền vào như nước",
          "giàu sụ", "phát tài ngay", "đổi đời", "linh ứng", "thỉnh vật phẩm", "mua ngay", "liên hệ", "inbox", "zalo", "hotline", "sốc", "cấm kỵ", "tuyệt đối không được", "người xưa dặn", "tụ lộc", "rước lộc",
          "kẻo", "coi chừng", "nguy hiểm"]
LUAT_PT = """Bạn viết kênh TikTok ảnh cuộn "Chuyện Phong Thuỷ" (carousel dọc 9:16, tiếng Việt).
NGƯỜI ĐỌC: người giàu, chủ doanh nghiệp, nhà đầu tư 35–60 tuổi đang có hoặc sắp mua biệt thự, liền kề, nhà có sân vườn/mặt nước. Họ quan tâm phong thuỷ dưới góc: vượng khí làm ăn, sự an tâm, gia đạo thuận hoà, kiến trúc – công năng thực tế, và tránh sai lầm tốn kém khi xây/sửa/chọn căn.
TƯ DUY: PHONG THUỶ THỰC TẾ & GÓC NHÌN KHÔNG GIAN SỐNG, KHÔNG liệt kê mẹo cũ. Mỗi nguyên tắc phải giải thích VÌ SAO nó có ý nghĩa thực tế: ánh sáng, gió/thông khí, nhiệt, độ ẩm, tiếng ồn, tầm nhìn, sự riêng tư, luồng di chuyển, cảm giác của người ở và khách. Ưu tiên: biệt thự, liền kề, sân vườn, hồ/mặt nước, không gian lớn, chọn căn/chọn thế đất (lô góc, mặt thoáng, hướng nhìn), lưu ý từ bản vẽ (cửa chính, cầu thang, bếp, phòng ngủ master, phòng thờ, phòng làm việc), chuẩn bị không gian/vận khí cho năm Đinh Mùi 2027 (dạng văn hoá, tham khảo).
GIỌNG: điềm tĩnh, chín chắn, thấu hiểu, có chiều sâu. Không phán xét cực đoan, không doạ (cấm "đại kỵ", "rước hoạ", "xui xẻo", "tán gia bại sản", "coi chừng"...), không bùa chú, trấn yểm, giải hạn, không hứa "kích tài lộc/hút tài lộc/đổi đời", không bán vật phẩm hay dịch vụ, không số điện thoại. Không mẹo vặt rẻ tiền thiếu lập luận. Khi nói tới quan niệm dân gian thì ghi rõ là quan niệm, kèm lý giải thực tế.
CHỌN ĐÚNG 1 GÓC "angle": "Chọn thế đất & chọn căn" | "Lưu ý từ bản vẽ" | "Sân vườn, mặt nước & ánh sáng" | "Gia đạo & không gian sinh hoạt" | "Vượng khí làm ăn" | "Chuẩn bị năm Đinh Mùi 2027".
CẤU TRÚC 5–7 thẻ (slides):
- Thẻ 1 (style "cover"): "h" = HOOK 8–12 chữ (đếm cả chữ trong <em>): nêu đúng 1 vật hoặc 1 lựa chọn cụ thể trong nhà, dạng câu hỏi (vd "Mua nhà liền kề: chọn căn nào để vượng khí?", "Lối đi sân vườn: thẳng hay uốn lượn mới tụ khí?"), bọc 2–4 chữ đắt bằng <em>...</em>; "lead" 1 câu ≤ 60 ký tự.
- Thẻ giữa (3–5 thẻ, mỗi thẻ 1 ý): "tag" = 2–3 chữ tên ý (vd "Mặt nước", "Cửa chính", "Cầu thang"); "h" = luận điểm ≤ 55 ký tự, có <em>; "lead" = 1–2 câu giải thích VÌ SAO trong sinh hoạt/dòng khí ngôi nhà. TỔNG chữ "h" + "lead" mỗi thẻ 25–45 chữ. Thẻ giữa có "hook" (≤ 28 ký tự, gợi lướt tiếp).
- Thẻ cuối: "tag" "Góc nhìn"; "h" = câu chốt nhẹ nhàng, sâu sắc ≤ 55 ký tự; "lead" = CÂU HỎI gợi mở (= "cta") mời người đọc chia sẻ trải nghiệm/góc nhìn (không phải CÓ/KHÔNG). Không hook, không "follow".
- Mỗi thẻ: "v" = lời đọc 1–2 câu tự nhiên.
- Mỗi thẻ: "anh" = mô tả ẢNH CHỤP THẬT tiếng Việt sát nội dung thẻ: không gian biệt thự, kiến trúc ánh sáng, sân vườn, hồ/mặt nước, sảnh, cầu thang, nội thất sang trọng tinh tế. Không hình vẽ, không la bàn/bát quái minh hoạ, không tượng/vật phẩm bày bán, không người mẫu.
- Mỗi thẻ: "q" = 2–5 từ khoá TIẾNG ANH tìm đúng ảnh đó trên Pixabay (vd "luxury villa garden pond", "villa entrance door", "modern staircase natural light", "living room skylight", "villa courtyard water feature").
- "angle" = 1 trong 6 góc trên (đúng chữ). "cta" = câu hỏi ≤ 90 ký tự (vd "Ngôi nhà của anh chị, góc nào khiến cả nhà muốn ngồi lại lâu nhất?").
- Không bịa số liệu, không bịa trích dẫn sách cổ. Năm 2027 là năm Đinh Mùi (âm lịch); chỉ nói ở mức văn hoá, tham khảo, không phán tuổi xấu.
- "caption" = đúng 3 dòng nối bằng \\n: (1) câu móc ≤ 80 ký tự có từ khoá khách hay tìm (phong thuỷ biệt thự, nhà vườn, cửa chính…), có thể 1 emoji cuối, không doạ; (2) lý do lướt ("Lướt xem 4 điều …"); (3) đúng câu "cta".
- "hashtags" = 4–5 cái: #phongthuy + 2 đúng ngách (#phongthuybietthu, #nhavuon, #kientruc…) + 1 theo tệp (#bietthu, #doanhnhan). Không #fyp.
- "title" = tiêu đề ≤ 70 ký tự kiểu góc nhìn. "id" = chữ thường không dấu nối gạch, ≤ 40 ký tự. "sources": [].
Trả về JSON đúng cấu trúc bài như ví dụ (không có img); nếu được yêu cầu nhiều bài thì bọc trong {"bai":[...]}."""


def loi_pt(st):
    """Kiểm bài phong thuỷ theo chuẩn 15/12. Trả về danh sách lỗi (rỗng = đạt)."""
    if not isinstance(st, dict) or not isinstance(st.get("slides"), list) or len(st["slides"]) < 4:
        return ["sai cấu trúc (cần 5–7 thẻ)"]
    loi, sl = [], st["slides"]
    if st.get("angle") not in GOC_PT:
        loi.append("angle phải là 1 trong 6 góc")
    if so_chu(sl[0].get("h")) > 12:
        loi.append(f"hook {so_chu(sl[0].get('h'))} chữ, tối đa 12")
    if not 3 <= len(sl) - 2 <= 5:
        loi.append(f"{len(sl) - 2} ý giữa, cần 3–5")
    for k, x in enumerate(sl[1:-1], 2):
        c = so_chu(x.get("h")) + so_chu(x.get("lead")) + sum(so_chu(a) + so_chu(b) for a, b in x.get("li", []) if isinstance(a, str) and isinstance(b, str))
        if not x.get("lead"):
            loi.append(f"thẻ {k} thiếu câu giải thích vì sao")
        elif not 20 <= c <= 50:
            loi.append(f"thẻ {k} có {c} chữ, cần 25–45")
    chu = unicodedata.normalize("NFC", " ".join([st.get("title", ""), st.get("caption", "")] + [re.sub(r"<[^>]+>", "", x.get("h", "") + " " + x.get("lead", "")) for x in sl])).lower()
    bad = [w for w in CAM_PT if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", chu)]
    if bad:
        loi.append("có chữ mê tín/doạ/bán hàng: " + ", ".join(bad))
    if not st.get("cta"):
        loi.append("thiếu cta")
    return loi


HUONG = kho.rj(kho.p("src", "huong.json"), {}) or {}


def huong(ch):
    """Hướng rút từ số liệu thật của nick (rà soát 02/01/2027). Sửa trong src/huong.json, không cần đụng code."""
    h = HUONG.get(ch) or {}
    if not h.get("thang"):
        return ""
    ds = lambda k: "\n".join("- " + x for x in h.get(k, []))
    mua = [m["y"] for m in h.get("mua", []) if f"{NOW:%Y-%m-%d}" <= m.get("den", "")]
    vu = ("Đang vào mùa, mỗi lượt nên có 1 bài gắn vào:\n" + "\n".join("- " + x for x in mua) + "\n") if mua else ""
    return f"""
SỐ LIỆU THẬT CỦA KÊNH NÀY (ưu tiên cao hơn sở thích chung, nhưng không được phá luật ở trên):
Dạng NHIỀU VIEW, làm theo:
{ds("thang")}
Dạng ÍT VIEW, tránh:
{ds("tranh")}
{vu}{h.get("su_that", "")}
"""


# 02/01/2027: bài so 2 mẫu xe có tên là dạng chạy nhất của "Chuyện xe sang". Mỗi lượt quét dùng cặp chưa làm.
CAP_XE = [("Lexus LX 600", "Mercedes GLS"), ("Mercedes S-Class", "BMW 7 Series"), ("Range Rover", "Mercedes G 63"), ("Porsche Cayenne", "BMW X5"),
          ("Land Cruiser", "Lexus GX"), ("Lexus LM", "Mercedes V-Class"), ("Maybach GLS", "Range Rover"), ("Lexus ES", "Mercedes E-Class"),
          ("BMW X7", "Lexus LX 600"), ("Audi Q8", "Porsche Cayenne"), ("Mercedes S-Class", "Lexus LS"), ("Volvo XC90", "Audi Q7"),
          ("Lexus RX", "Mercedes GLC"), ("Defender", "Mercedes G-Class"), ("Porsche Panamera", "Mercedes S-Class"), ("Range Rover Sport", "Porsche Cayenne"),
          ("BMW 5 Series", "Mercedes E-Class"), ("Maybach S-Class", "Lexus LM"), ("Land Cruiser", "Defender"), ("Audi A8", "BMW 7 Series")]
TEN_XE = ["lexus", "mercedes", "maybach", "bmw", "audi", "porsche", "range rover", "land rover", "defender", "land cruiser", "prado", "patrol", "bentley", "rolls",
          "volvo", "cayenne", "macan", "panamera", "s-class", "e-class", "g-class", "v-class", "gls", "glc", "g 63", "g63", "lx 600", "lx600", "lx", "gx", "rx", "lm", "x5", "x7", "q7", "q8", "escalade", "genesis", "bugatti", "ferrari", "lamborghini", "maserati"]
VAT_XE = ["ghế", "nội thất", "khoang", "vô lăng", "cửa", "garage", "gara", "màu xe", "tài xế", "biển số", "xe gia đình"]


def so_la(st):
    """Bài không dựa vào tin: mọi con số từ 10 trở lên phải nằm trong dữ kiện đã kiểm."""
    chu = re.sub(r"<[^>]+>", "", " ".join([st.get("title", ""), st.get("caption", "")] + [" ".join(str(x.get(k, "")) for k in ("h", "lead", "li", "big", "bigl", "v")) for x in st["slides"]]))
    dk = set(re.findall(r"\d+(?:[.,]\d+)*", HUONG.get("bds", {}).get("su_that", "")))
    la = [x for x in re.findall(r"\d+(?:[.,]\d+)*", chu) if x not in dk and x not in ("2026", "2027", "2028", "2030") and not (x.isdigit() and int(x) < 10)]
    return ["số chưa kiểm: " + ", ".join(la)] if la else []


def so_sai_nguon(st, nguon):
    """Bài viết từ báo: số từ 10 trở lên trên thẻ/caption phải có trong bài báo (bỏ dấu chấm, phẩy khi so)."""
    chu = re.sub(r"<[^>]+>", "", " ".join([st.get("title", ""), st.get("caption", "")] + [" ".join(str(x.get(k, "")) for k in ("h", "lead", "li")) for x in st["slides"]]))
    so = lambda t: {re.sub(r"[.,]", "", x) for x in re.findall(r"\d+(?:[.,]\d+)*", t)}
    la = [x for x in so(chu) - so(nguon) if len(x) > 1 and x not in ("2026", "2027") and not re.search(r"\b0?" + x + r"/\d|/" + x + r"\b", chu)]
    return ["số không có trong báo: " + ", ".join(la)] if la else []


def cap_chua_lam(titles, n):
    """n cặp xe chưa từng so với nhau; hết cặp mới thì quay lại từ cặp lâu nhất."""
    t = [x.lower() for x in titles]
    def lan(c):
        v = [i for i, x in enumerate(t) if all(y.lower() in x for y in c)]
        return v[-1] if v else -1
    return sorted(CAP_XE, key=lan)[:n]


def trung_y(st, titles):
    """Tiêu đề gần như trùng bài cũ (so chữ, bỏ chữ đệm)."""
    dem = set("biệt thự phong thuỷ thủy của và để cho là mà hay nên có không thế nào sao điểm lưu ý từ khi chọn người với các những làm".split())
    tu = lambda s: {w for w in re.findall(r"\w+", unicodedata.normalize("NFC", s).lower()) if w not in dem and not w.isdigit()}
    a = tu(st.get("title", ""))
    for x in titles:
        b = tu(x)
        if a and b and len(a & b) / len(a | b) >= 0.6:
            return x
    return ""


def so_chu(x):
    return len(re.sub(r"<[^>]+>", "", x or "").split())


# 02/01/2027: bài có tên riêng/con số được xem gấp 1,5–3 lần bài nói chung chung về dòng tiền.
MON_BDS = ["dòng tiền lớn", "tiền lớn", "vốn lớn", "10–50 tỷ", "10-50 tỷ", "người cầm", "giới đầu tư"]


def co_cu_the(x):
    """Câu có con số, hoặc tên riêng (từ viết hoa không đứng đầu câu, hoặc 2 từ viết hoa liền nhau)."""
    x = unicodedata.normalize("NFC", x)
    if re.search(r"\d", x):
        return True
    w = re.findall(r"[^\s:;,.?!–—\"“”()]+|[:.?!]", x)
    hoa = [t[:1].isupper() for t in w]
    return any(hoa[i] and (hoa[i - 1] or w[i - 1] not in (":", ".", "?", "!")) for i in range(1, len(w)))


def loi_bds(st):
    """Kiểm bài BĐS theo chuẩn 15/12. Trả về danh sách lỗi (rỗng = đạt)."""
    if not isinstance(st, dict) or not isinstance(st.get("slides"), list) or len(st["slides"]) < 3:
        return ["sai cấu trúc"]
    loi, sl = [], st["slides"]
    if st.get("angle") not in GOC_BDS:
        loi.append("angle phải là 1 trong 4 góc")
    if so_chu(sl[0].get("h")) > 12:
        loi.append(f"hook {so_chu(sl[0].get('h'))} chữ, tối đa 12")
    moc = re.sub(r"<[^>]+>", "", sl[0].get("h", ""))
    if not co_cu_the(moc):
        loi.append("hook phải có tên riêng (dự án, tuyến đường, địa danh) hoặc con số")
    if any(w in unicodedata.normalize("NFC", moc).lower() for w in MON_BDS):
        loi.append("hook chung chung kiểu 'dòng tiền lớn', 'tiền lớn', '10–50 tỷ'")
    for k, x in enumerate(sl[1:-1], 2):
        c = so_chu(x.get("h")) + so_chu(x.get("lead")) + sum(so_chu(a) + so_chu(b) for a, b in x.get("li", []) if isinstance(a, str) and isinstance(b, str))
        if not 26 <= c <= 50:
            loi.append(f"thẻ {k} có {c} chữ, cần 30–45")
    chu = unicodedata.normalize("NFC", " ".join([st.get("title", ""), st.get("caption", "")] + [re.sub(r"<[^>]+>", "", x.get("h", "") + " " + x.get("lead", "")) for x in sl])).lower()
    bad = [w for w in CAM_BDS if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", chu)]
    if bad:
        loi.append("có chữ hô hào/chào bán: " + ", ".join(bad))
    if re.search(r"(?<![\d.,])(?:0|\+84)\d{2,3}[ .]?\d{3}[ .]?\d{3,4}(?![\d.,])", chu):
        loi.append("có số điện thoại")
    if not st.get("cta"):
        loi.append("thiếu cta")
    return loi


def hop_tep_bds(i):
    """Lọc tin BĐS lệch tệp (15/12): bỏ NOXH, chung cư bình dân, vay thu nhập thấp, drama; chỉ giữ 5 nhóm tin."""
    txt = unicodedata.normalize("NFC", i["t"] + " " + i["m"]).lower()  # so CÓ DẤU, nguyên từ: "cảng" khác "càng", "sập" khác "sắp"
    co = lambda w: re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", txt)
    if any(co(w) for w in BDS_BO):
        return False
    return any(co(w) for w in BDS_GIU)


def loi_oto(st):
    """Kiểm bài ô tô theo luật 14/12. Trả về danh sách lỗi (rỗng = đạt)."""
    loi = []
    if not isinstance(st, dict) or not isinstance(st.get("slides"), list) or not st["slides"]:
        return ["sai cấu trúc"]
    if st.get("angle") not in GOC:
        loi.append("angle phải là 1 trong 4 góc")
    hook = re.sub(r"<[^>]+>", "", st["slides"][0].get("h", ""))
    if len(hook.split()) > 10:
        loi.append(f"hook {len(hook.split())} chữ, tối đa 10")
    if not any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", unicodedata.normalize("NFC", hook).lower()) for w in TEN_XE + VAT_XE):
        loi.append("hook phải nêu tên mẫu xe (tốt nhất 2 mẫu để so) hoặc 1 vật cụ thể như ghế, khoang sau")
    chu = unicodedata.normalize("NFC", " ".join([st.get("title", ""), st.get("caption", "")] + [re.sub(r"<[^>]+>", "", x.get("h", "") + " " + x.get("lead", "")) for x in st["slides"]])).lower()
    bad = [w for w in CAM if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", chu)]  # so có dấu: "tậu" khác "tàu", "khủng" khác "khung"
    if bad:
        loi.append("có chữ kiểu báo mạng: " + ", ".join(bad))
    if not st.get("cta"):
        loi.append("thiếu cta")
    return loi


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
    last = "các mẫu đều hết lượt miễn phí hôm nay (có lại lúc 15h)"
    for vong in range(3):
        for m in [m for m in MODELS if m not in HET]:
            con = HAN_CHOT - time.time()
            if con < 10:
                raise SystemExit("Gemini chậm quá, dừng để kịp lưu các bài đã xong")
            r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                                       data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
            t0 = time.time()
            try:
                d = json.load(urllib.request.urlopen(r, timeout=min(120, con)))
                t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                kq = json.loads(re.sub(r"^```(json)?|```$", "", t.strip(), flags=re.M)) if js else t
                print(f"Gemini: {m} xong {time.time() - t0:.0f}s")
                return kq
            except urllib.error.HTTPError as e:
                loi = e.read().decode("utf-8", "ignore")
                if e.code in (400, 401, 403) and "API key" in loi:
                    raise SystemExit("Khoá Gemini sai hoặc hết hạn")
                het = e.code == 429 and re.search(r"per ?day", loi, re.I)
                if het or e.code in (400, 403, 404):
                    HET.add(m)
                last = "hết lượt miễn phí hôm nay (có lại lúc 15h)" if het else "đang quá tải, thử lại sau"
                print(f"Gemini: {m} HTTP {e.code}{' hết lượt ngày' if het else ''}")
            except Exception as e:
                last = "đang quá tải, thử lại sau"
                print(f"Gemini: {m} {type(e).__name__} {time.time() - t0:.0f}s")
        if all(m in HET for m in MODELS):
            break
        if vong < 2:
            time.sleep(max(0, min(15 + 15 * vong, HAN_CHOT - time.time())))
    raise SystemExit("Gemini " + last)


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
        gan = ch == "bds" and any(w in unicodedata.normalize("NFC", i["t"] + " " + i["m"]).lower() for w in GAN)
        if i["d"] < (NOW - timedelta(days=14) if gan else han) or i["u"] in links or i["u"] in seen:
            continue
        seen.add(i["u"])
        txt = bo_dau(i["t"] + " " + i["m"])
        if ch == "oto" and not any(bo_dau(w) in txt for w in XESANG):
            continue
        if ch == "bds" and not hop_tep_bds(i):
            continue
        i["kw"] = bool(kw) and bo_dau(kw) in txt
        out.append(i)
    out.sort(key=lambda i: (not i["kw"], -i["d"].timestamp()))
    return out[:60]


LAI = ["lãi suất", "lãi vay", "lãi tiết kiệm", "tiền gửi", "tín dụng", "thanh khoản", "tỷ giá", "dư nợ", "trái phiếu"]
GAN = ["hạ long", "quảng ninh", "quảng yên", "vân đồn", "đường sắt", "global gate"]  # đề tài kênh ăn view: lấy tin tới 14 ngày


def la_lai(t):
    t = unicodedata.normalize("NFC", t).lower()
    return any(w in t for w in LAI + ["dòng tiền"])


def bot_lai(cands, titles, kw):
    """Tối đa 1 bài lãi suất/dòng tiền trong 4 bài gần nhất (22/49 bài tháng 12 là đề tài này, không bài nào quá 135 view)."""
    if kw or not any(la_lai(t) for t in titles[-3:]):
        return cands
    return [i for i in cands if not la_lai(i["t"])] or cands


def chon(ch, n, topics, kw, cands, titles):
    if ch == "bds":
        cands = bot_lai(cands, titles, kw)
    lst = "\n".join(f"{k}. [{i['d']:%d/%m}] {i['t']} — {i['m'][:160]}" for k, i in enumerate(cands))
    if ch == "oto":
        pr = f"""{LUAT_OTO}{huong("oto")}
Chủ đề anh muốn: {", ".join(topics) or "tuỳ chọn"}. {"Từ khoá ưu tiên: " + kw if kw else ""}
Bài đã làm gần đây (KHÔNG chọn tin trùng ý): {"; ".join(titles[-25:])}
Danh sách tin mới:
{lst}
Chọn tối đa {n} tin làm CHẤT LIỆU tốt nhất để BÀN LUẬN GÓC NHÌN theo 1 trong 4 góc (so sánh 2 lựa chọn, trải nghiệm dùng xe, chi phí giữ xe, lối sống). Ưu tiên tin về mẫu xe sang/SUV lớn có chất liệu trải nghiệm, so sánh, độ bền, giữ giá, hàng ghế sau. Bỏ qua tin drama, tai nạn, vi phạm, tin chỉ có bảng giá trơn. Các tin khác nhau. Không đủ tin tốt thì chọn ít hơn. Trả JSON: {{"chon":[số thứ tự,...]}}"""
        r = gemini(pr)
        return [cands[k] for k in r.get("chon", []) if isinstance(k, int) and 0 <= k < len(cands)][:n]
    if ch == "bds":
        pr = f"""{LUAT_BDS}{huong("bds")}
Chủ đề anh muốn: {", ".join(topics) or "tuỳ chọn"}. {"Từ khoá ưu tiên: " + kw if kw else ""}
Bài đã làm gần đây (KHÔNG chọn tin trùng ý): {"; ".join(titles[-25:])}
Danh sách tin mới:
{lst}
Chọn tối đa {n} tin làm CHẤT LIỆU tốt nhất để phân tích cho người có 10–50 tỷ. Xếp ưu tiên: (1) hạ tầng có TÊN gắn với Hạ Long/Quảng Ninh, nhất là đường sắt Hà Nội – Quảng Ninh; (2) Global Gate Hạ Long/Hạ Long Xanh có con số mới; (3) công trình biểu tượng, dự án lớn có tên và con số; (4) còn lại. Tối đa 1 tin lãi suất/dòng tiền. CHỈ chọn tin thuộc: vĩ mô/lãi suất/tỷ giá/tín dụng/dòng tiền lớn; hạ tầng giao thông trọng điểm (ưu tiên trục Hà Nội – Hải Phòng – Quảng Ninh); quy hoạch đại đô thị; phân khúc thấp tầng (biệt thự, liền kề, shophouse); nghỉ dưỡng/second home. LOẠI: drama đời tư, tranh chấp thừa kế nhỏ lẻ, nhà ở xã hội, chung cư bình dân, hướng dẫn vay mua nhà cho thu nhập thấp, tai nạn, hình sự. Các tin khác nhau. Không đủ tin tốt thì chọn ít hơn. Trả JSON: {{"chon":[số thứ tự,...]}}"""
        r = gemini(pr)
        return [cands[k] for k in r.get("chon", []) if isinstance(k, int) and 0 <= k < len(cands)][:n]
    pr = f"""{LUAT[ch]}
Chủ đề anh muốn: {", ".join(topics) or "tuỳ chọn"}. {"Từ khoá ưu tiên: " + kw if kw else ""}
Bài đã làm gần đây (KHÔNG chọn tin trùng ý): {"; ".join(titles[-25:])}
Danh sách tin mới:
{lst}
Chọn tối đa {n} tin HAY NHẤT cho khách giàu 35–60 (có số liệu cụ thể, khác nhau). Không đủ tin tốt thì chọn ít hơn. Trả JSON: {{"chon":[số thứ tự,...]}}"""
    r = gemini(pr)
    return [cands[k] for k in r.get("chon", []) if isinstance(k, int) and 0 <= k < len(cands)][:n]


def viet(ch, mau, extra):
    if ch in ("oto", "bds", "phongthuy"):
        luat, kiem = {"oto": (LUAT_OTO, loi_oto), "bds": (LUAT_BDS, loi_bds), "phongthuy": (LUAT_PT, loi_pt)}[ch]
        pr = f"""{luat}{huong(ch)}
VÍ DỤ ĐÚNG MẪU (chỉ học cấu trúc và giọng văn, KHÔNG chép nội dung):
{json.dumps(mau[ch], ensure_ascii=False)}
{extra}"""
        for lan in range(2):
            st = gemini(pr)
            if isinstance(st, dict) and "bai" in st:
                if lan:
                    return st  # nhiều bài: kiểm từng bài ở main
                loi = [f"bài {k}: " + "; ".join(kiem(hop_le(dict(b), ch) or {})) for k, b in enumerate(st.get("bai") or [], 1) if isinstance(b, dict) and kiem(hop_le(dict(b), ch) or {})]
                if not loi:
                    return st
                print(ch, "viết lại:", loi)
                pr += "\nBẢN TRƯỚC SAI LUẬT (" + " | ".join(loi) + "). Viết lại TẤT CẢ các bài cho đúng."
                continue
            if isinstance(st, list):
                st = st[0]
            loi = kiem(st)
            if not loi:
                return st
            print(ch, "viết lại:", loi)
            pr += "\nBẢN TRƯỚC SAI LUẬT (" + "; ".join(loi) + "). Viết lại cho đúng."
        return st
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
    st["slides"] = [s for s in st["slides"] if isinstance(s, dict) and s.get("h")][:7 if ch == "phongthuy" else 6]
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
    if ch == "oto":
        if st.get("angle") not in GOC:
            st["angle"] = GOC[0]
        st["slides"][0]["tag"] = GOC_NGAN[st["angle"]]
        for s in st["slides"]:
            s.pop("spec", None)  # 14/12: bỏ ô thông số khô khan
            s.pop("model", None)
        bigs = [s for s in st["slides"] if s.get("big")]
        for s in bigs[1:]:  # tối đa 1 con số lớn cả bài
            s.pop("big", None); s.pop("bigl", None)
        st["slides"][-1].pop("hook", None)
        if st.get("cta") and not st["slides"][-1].get("lead"):
            st["slides"][-1]["lead"] = st["cta"]
    if ch == "phongthuy":
        if st.get("angle") not in GOC_PT:
            st["angle"] = GOC_PT[0]
        st["slides"][0]["tag"] = st["angle"]
        st["slides"][-1].pop("hook", None)
        st["slides"][-1]["tag"] = "Góc nhìn"
        if st.get("cta") and not st["slides"][-1].get("lead"):
            st["slides"][-1]["lead"] = st["cta"]
    if ch == "bds":
        if st.get("angle") not in GOC_BDS:
            st["angle"] = GOC_BDS[0]
        st["slides"][0]["tag"] = st["angle"]
        for s in st["slides"]:
            s.pop("spec", None)
            if "Hạ Long" in s["h"] and not re.search(r"(?i)đường sắt|tàu|ga |biệt thự|phút", re.sub(r"<[^>]+>", "", s["h"])):
                s["q"] = "Halong Bay Vietnam"  # thẻ nói về Hạ Long thì không lấy ảnh vịnh nước khác
        for s in [s for s in st["slides"] if s.get("big")][1:]:
            s.pop("big", None); s.pop("bigl", None)
        st["slides"][-1].pop("hook", None)
        st["slides"][-1]["tag"] = "Góc nhìn"
        if st.get("cta") and not st["slides"][-1].get("lead"):
            st["slides"][-1]["lead"] = st["cta"]
    st["caption"] = "\n".join(l.strip() for l in str(st.get("caption", "")).split("\n") if l.strip())[:600]
    st["hashtags"] = [h if h.startswith("#") else "#" + h for h in st.get("hashtags", []) if not re.search(r"20\d\d", h) or re.search(f"{NOW.year}|{NOW.year + 1}", h)][:5]  # bỏ thẻ ghi năm cũ kiểu #tet2025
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
    ids, da_luu = set(), 0

    def luu():
        """Tìm ảnh và đẩy lên ngay các bài vừa xong. Gọi sau từng kênh: kênh sau có hỏng thì kênh trước vẫn còn."""
        nonlocal da_luu
        moi = stories[da_luu:]
        if not moi:
            return
        for st in moi:
            while st["id"] in ids:
                st["id"] += "-2"
            ids.add(st["id"])
        if os.environ.get("PIXABAY_KEY"):
            import anh
            try:
                anh.pixabay({"stories": moi}, bid)
            except Exception as e:
                ghichu.append(f"Ảnh: lỗi {type(e).__name__}")
        label = ("Sáng " if sang else "Quét tay " + NOW.strftime("%H:%M ")) + NOW.strftime("%d/%m")
        kho.wj(kho.p("data", "batches", bid + ".json"), {"id": bid, "label": label, "date": NOW.strftime("%d/%m/%Y"), "stories": stories})
        kho.day(f"Quét {bid}: {len(stories)} bài", ["data", "img"])
        da_luu = len(stories)

    for c in cfg["channels"]:
        ch, n = c["id"], max(1, min(3, int(c.get("n", 2))))
        topics, kw = c.get("topics", []), c.get("keyword", "")
        try:
            da = titles.setdefault(ch, [])
            if ch == "phongthuy" and ((n > 1 and not kw) or "Bảng tra theo năm sinh" in topics or re.search(r"\b19[6-9]\d\b", kw)):
                st = baimau.tra_cuu(max(2027, NOW.year), da, kw)  # 02/01: mỗi lượt 1 bài tra theo năm sinh, dựng bằng code
                if st:
                    stories.append(st); da.append(st["title"]); n -= 1
                    if not n:
                        continue
            ma = re.search(r"(?i)\b(?:BM|TĐ)\d+-\d+\b", kw)
            if ch == "bds" and (ma or ("Đoán giá căn HOT" in topics and (topics == ["Đoán giá căn HOT"] or not any(t.startswith("Đoán giá") for t in da[-3:])))):
                try:  # 02/01: Đoán giá, không quá 1 bài trong 4 bài gần nhất; hỏng thì viết bài thường
                    st = baimau.doan_gia(bid, da, ma[0] if ma else "")
                except Exception as e:
                    st = None; ghichu.append(f"Đoán giá: lỗi {type(e).__name__}")
                if st:
                    stories.append(st); da.append(st["title"]); n -= 1
                elif ma:
                    ghichu.append(f"Đoán giá: không thấy căn {ma[0]} trong nhóm SIÊU HOT")
                if not n or ma:
                    continue
            topics = [t for t in topics if t not in ("Đoán giá căn HOT", "Bảng tra theo năm sinh")]
            if ch == "phongthuy":
                pr = f"""Viết {n} bài KHÁC NHAU. Chủ đề anh chọn: {", ".join(topics) or "phong thuỷ biệt thự, liền kề, sân vườn, mặt nước"}. {"Từ khoá: " + kw if kw else ""}
Hôm nay {NOW:%d/%m/%Y}. Không trùng ý các bài đã làm: {"; ".join(titles.get("phongthuy", [])[-30:])}
Mỗi bài một góc khác nhau trong 6 góc. Trả về JSON {{"bai":[object bài 1, ...]}}."""
                r = viet(ch, mau, pr)
                for st in (r.get("bai") if isinstance(r, dict) and "bai" in r else [r])[:n]:
                    st = hop_le(st, ch)
                    if st and loi_pt(st):
                        ghichu.append("Phong thuỷ: bỏ 1 bài chưa đạt chuẩn (" + "; ".join(loi_pt(st))[:80] + ")"); st = None
                    if st and trung_y(st, titles.get("phongthuy", [])):
                        ghichu.append("Phong thuỷ: bỏ 1 bài trùng ý bài cũ"); st = None
                    if st:
                        st["sources"] = []  # phong thuỷ viết từ kiến thức, không gắn link
                        stories.append(st)
                continue
            cands = ung_vien(ch, kw, links)
            if ch == "oto":
                chon_ = chon(ch, n if kw else n // 2, topics, kw, cands, titles.get(ch, [])) if cands and (kw or n > 1) else []  # ít nhất nửa số bài là so 2 mẫu xe
                for it in chon_:
                    body = bai_viet(it["u"]) or it["m"]
                    lab = f"{TEN.get(it['src'].split('.')[0], it['src'].split('.')[0].capitalize())} {it['d']:%d/%m/%Y}"
                    pr = f"""CHẤT LIỆU (tin {lab}, chỉ là cái cớ để bàn luận, KHÔNG viết lại thành tin): {it['t']}
{body}
Viết 1 bài GÓC NHÌN từ chất liệu trên. "sources": [["{lab}", "{it['u']}"]]."""
                    st = hop_le(viet(ch, mau, pr), ch)
                    if st and not loi_oto(st):
                        st["sources"] = [[lab, it["u"]]]
                        stories.append(st)
                con = n - len([x for x in stories if x["channel"] == "oto"])
                if con > 0:  # thiếu tin hợp -> viết bài góc nhìn không cần tin (không số liệu cụ thể)
                    so = not kw and (not topics or any(x.startswith("So ") for x in topics))
                    cap = "" if not so else "MỖI BÀI SO ĐÚNG 1 CẶP XE sau, nêu đủ 2 tên ở hook, title và dòng 1 caption: " + "; ".join(f"{a} và {b}" for a, b in cap_chua_lam(titles.get("oto", []), con)) + "."
                    pr = f"""{cap}
Viết {con} bài GÓC NHÌN KHÁC NHAU, không dựa vào tin báo, KHÔNG nêu giá hay số liệu cụ thể. Chủ đề anh chọn: {", ".join(topics) or "xe sang cho doanh nhân"}. {"Từ khoá: " + kw if kw else ""}
Mỗi bài một góc khác nhau trong 4 góc. Không trùng ý các bài đã làm: {"; ".join(titles.get("oto", [])[-30:])}
Trả về JSON {{"bai":[object bài 1, ...]}}, "sources": []."""
                    r = viet(ch, mau, pr)
                    for st in (r.get("bai") if isinstance(r, dict) and "bai" in r else [r])[:con]:
                        st = hop_le(st, ch)
                        if st and not loi_oto(st) and not trung_y(st, titles.get("oto", [])):
                            st["sources"] = []
                            stories.append(st)
                if not any(x["channel"] == "oto" for x in stories):
                    ghichu.append("Ô tô: chưa có bài đạt luật góc nhìn")
                continue
            if not cands and ch != "bds":
                ghichu.append(f"{kho.KENH[ch]}: không có tin mới"); continue
            chon_ = chon(ch, n, topics, kw, cands, titles.get(ch, [])) if cands else []
            if ch == "bds" and not chon_ and not kw:  # Gemini không ưng tin nào: lấy tin gắn Hạ Long/đường sắt nếu có
                chon_ = [i for i in bot_lai(cands, titles.get(ch, []), kw) if any(w in unicodedata.normalize("NFC", i["t"]).lower() for w in GAN)][:n]
            for it in chon_:
                body = bai_viet(it["u"]) or it["m"]
                lab = f"{TEN.get(it['src'].split('.')[0], it['src'].split('.')[0].capitalize())} {it['d']:%d/%m/%Y}"
                pr = f"""BÀI NGUỒN ({lab}): {it['t']}
{body}
Viết 1 bài từ bài nguồn trên{" theo GÓC NHÌN cố vấn tài sản cho người có 10–50 tỷ, KHÔNG viết lại thành tin" if ch == "bds" else ""}. "sources": [["{lab}", "{it['u']}"]]."""
                st = hop_le(viet(ch, mau, pr), ch)
                if st and ch == "bds" and trung_y(st, titles.get("bds", [])):
                    ghichu.append("BĐS: bỏ 1 bài trùng ý bài cũ"); st = None
                if st and ch == "bds" and loi_bds(st):
                    ghichu.append("BĐS: bỏ 1 bài chưa đạt chuẩn (" + "; ".join(loi_bds(st))[:80] + ")"); st = None
                if st and ch == "bds" and so_sai_nguon(st, it["t"] + " " + it["m"] + " " + body):
                    ghichu.append("BĐS: bỏ 1 bài (" + so_sai_nguon(st, it["t"] + " " + it["m"] + " " + body)[0][:60] + ")"); st = None
                if st:
                    nguon = re.sub(r"\s", "", body + it["t"])
                    for s in st["slides"]:  # số lớn phải có nguyên văn trong bài báo, không thì bỏ
                        so_ = re.findall(r"\d+(?:[.,]\d+)?", s.get("big", ""))
                        if s.get("big") and (not so_ or any(x not in nguon for x in so_)):
                            s.pop("big", None); s.pop("bigl", None)
                    st["sources"] = [[lab, it["u"]]]
                    stories.append(st)
            con = n - len([x for x in stories if x["channel"] == ch and x.get("mau") != "doan-gia"]) if ch == "bds" and not kw else 0
            if con > 0:  # 02/01: thiếu tin hợp -> bài góc nhìn theo dạng nhiều view, chỉ dùng dữ kiện đã kiểm trong huong.json
                r = viet(ch, mau, f"""Viết {con} bài GÓC NHÌN KHÁC NHAU, không dựa vào tin mới, theo dạng nhiều view nhất của kênh (đường sắt Hà Nội – Quảng Ninh, Hạ Long Xanh, chọn biệt thự Hạ Long). CHỈ được nêu con số có trong mục DỮ KIỆN ĐÃ KIỂM. Chủ đề anh chọn: {", ".join(topics) or "tuỳ chọn"}.
Không trùng ý các bài đã làm: {"; ".join(titles.get(ch, [])[-30:])}
Trả về JSON {{"bai":[object bài 1, ...]}}, "sources": [].""")
                for st in (r.get("bai") if isinstance(r, dict) and "bai" in r else [r])[:con]:
                    st = hop_le(st, ch)
                    if st and (loi_bds(st) or so_la(st)):
                        ghichu.append("BĐS: bỏ 1 bài chưa đạt chuẩn (" + "; ".join(loi_bds(st) + so_la(st))[:80] + ")"); continue
                    if st and not trung_y(st, titles.get(ch, [])):
                        st["sources"] = []
                        stories.append(st)
                if not any(x["channel"] == ch for x in stories):
                    ghichu.append("BĐS: chưa có bài đạt")
        except SystemExit as e:
            ghichu.append(f"{kho.KENH.get(ch, ch)}: {e}")
        except Exception as e:
            ghichu.append(f"{kho.KENH.get(ch, ch)}: lỗi {type(e).__name__}")
        finally:  # chạy cả khi "continue" ở trên
            luu()
    tt("xong" if stories else "loi", batch=bid if stories else "", n=len(stories), note="; ".join(ghichu))
    kho.day(f"Quét {bid}: xong {len(stories)} bài", ["data", "img"])
    print(len(stories), "bài;", "; ".join(ghichu))


if __name__ == "__main__":
    main()
