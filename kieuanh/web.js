// Khóa công khai: chỉ dùng để gọi máy chủ, không đọc được dữ liệu nếu chưa đăng nhập.
window.KA_CFG = { url: 'https://twvqcttbrmzwevspypmt.supabase.co', key: 'sb_publishable_i6UwRMfpH3sNZqZoEf3F2w_v5T4npOE', user: 'shop@kieuanhkids.invalid' };
// Nhận diện comment chốt đơn: mã mẫu, size, màu, số lượng, số điện thoại.
function normalize(s) {
  return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
}
const SIZE_WORDS = new Set(['s', 'sz', 'size', 'sai', 'si', 'co']);
// Không có danh sách mẫu thì mọi mã dạng chữ + số (V01, k3, A12) chị đọc trên live đều được nhận.
// Các chữ dưới đây hay đứng trước số nhưng không phải mã mẫu.
const NOT_CODE = new Set([...SIZE_WORDS, 'ck', 'coc', 'bank', 'be', 'bo', 'x', 'sl', 'so', 'sdt', 'dt', 'kg', 'cm', 'tuoi', 'th', 'thang', 'lay', 'chot', 'dat', 'mua', 'cho', 'ib', 'ok', 'e', 'c', 'a', 'em', 'chi', 'anh', 'con', 'mau', 'ma', 'tr', 'ng', 'gia', 'bn', 'ngay', 'luc', 'xl', 'xs', 'xxl', 'lan', 'cai', 'chiec', 'set', 'sp', 'nam', 'nu', 'top', 'mx', 'dc', 'nha', 'nhe', 'voi', 'va', 'ship', 'tang', 'so', 'stk']);
for (const c of ['ngo', 'ngach', 'hem', 'kiet', 'ql', 'tl', 'dt', 'quan', 'phuong', 'khu', 'toa', 'thon', 'xom', 'ap', 'doi', 'km', 'block', 'phong', 've', 'lop', 'tam', 'hon', 'gan', 'cao', 'dai', 'nang', 'duoi', 'tren', 'qua', 'cok', 'koc', 'kg', 'ki', 'ky', 'hai', 'ba']) NOT_CODE.add(c); // chữ hay gặp trong địa chỉ
for (const c of ['hong', 'trang', 'den', 'do', 'vang', 'xanh', 'mint', 'kem', 'nau', 'xam', 'ghi', 'tim', 'cam', 'ruoc', 'reu', 'hoa', 'ke', 'than', 'duong', 'la', 'ngoc', 'size', 'mau', 'pastel', 'caro']) NOT_CODE.add(c);
const KID_SIZE = n => n >= 50 && n <= 170;
const COLORS = ['hồng', 'trắng', 'đen', 'đỏ', 'đô', 'vàng', 'xanh dương', 'xanh lá', 'xanh ngọc', 'xanh than', 'xanh', 'mint', 'be', 'kem', 'nâu', 'xám', 'ghi', 'tím', 'cam', 'ruốc', 'rêu', 'bò', 'pastel', 'kẻ', 'caro', 'hoa'];
const fmtCode = (l, d) => l.toUpperCase() + String(Number(d)).padStart(2, '0');

// Mã 3 số khách gõ trơ trọi ("325 còn k", "335 73"): lớn hơn mọi size nên không lẫn, chỉ cần loại số tiền, cân nặng, số nhà
function bareCode(raw) {
  const n = normalize(raw);
  if (/(^|[^a-z])(duong|phuong|xa|huyen|quan\s?\d+|tinh|thon|xom|ngo|ngach|hem|kiet|tp|thanh pho|so nha|toa|can ho)([^a-z]|$)/.test(n)) return null;
  for (const m of String(raw).matchAll(/(?<![\p{L}\d.,\/])(17[1-9]|1[89]\d|[2-9]\d\d)(?![\d\/]|[.,]\d|\s*(?:k|kg|cm|gr?|nghìn|ngàn|nghin|ngan|đ|tr|vnd|người|like|tim)(?!\p{L}))/giu)) {
    const next = String(raw).slice(m.index + 3).match(/^\s+(\p{L}+)/u)?.[1] || '';
    if (/^\p{Lu}\p{Ll}/u.test(next) && !/^(size|sz|mau|nha|nhe|den|do|trang|con|cho|bao|co|chot|lay|de|a)$/.test(normalize(next))) continue; // "345 Trần Hưng Đạo"
    return m;
  }
  return null;
}
// Cân nặng khách ghi thay cho size: 11kg, 10kí, 10ki5, 12-14kg
function weightOf(n) {
  let m = n.match(/(?<![0-9.,])(\d{1,2})\s*(?:-|,|den|toi)\s*(\d{2})\s*(?:kg|ki|ky|kilo)(?![a-z])/); if (m) return m[1] + '-' + m[2] + 'kg';
  m = n.match(/(?<![0-9.,])(\d{1,2})(?:[.,](\d))?\s*(?:kg|ki|ky|kilo)(\d)?(?![a-z0-9])/); if (!m) return '';
  return Number(m[1]) >= 3 && Number(m[1]) <= 60 ? m[1] + (m[2] || m[3] ? '.' + (m[2] || m[3]) : '') + 'kg' : '';
}
// Mã chị vừa đọc trên live, lấy từ chữ máy nghe được: "mã ba hai lăm", "mẫu 325", "set 325"
function heardCode(text) {
  const D = { 'không': 0, 'một': 1, 'mốt': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'tư': 4, 'năm': 5, 'lăm': 5, 'nhăm': 5, 'sáu': 6, 'bảy': 7, 'bẩy': 7, 'tám': 8, 'chín': 9, 'linh': 0, 'lẻ': 0 };
  const w = String(text || '').normalize('NFC').toLowerCase().replace(/[.,!?:]/g, ' ').split(/\s+/).filter(Boolean); let got = '';
  for (let i = 0; i < w.length; i++) {
    const strongWord = /^(mã|mẫu)$/.test(w[i]); if (!strongWord && !/^(set|sét|sett|bộ|con|em)$/.test(w[i])) continue;
    let j = i + 1, d = ''; if (w[j] === 'số') j++;
    for (; j < w.length && d.length < 4; j++) {
      if (/^\d+$/.test(w[j])) d += w[j]; else if (w[j] in D) d += D[w[j]];
      else if (w[j] === 'mười') d += D[w[j + 1]] !== undefined ? '1' : '10';
      else if (w[j] === 'mươi') { if (D[w[j + 1]] === undefined) d += '0'; } else if (w[j] === 'trăm') { if (D[w[j + 1]] === undefined && !/^\d/.test(w[j + 1] || '')) d += '00'; } else break;
    }
    if (!d || d.length > 3 || /^(k|nghìn|ngàn|cành|triệu|kg|ký|kí|cân|cái|bộ|màu|món|size|chi|lớp|người|tuổi|tháng)$/.test(w[j] || '')) continue;
    if (!strongWord && !(d.length === 3 && Number(d) > 170)) continue;
    got = String(Number(d));
  }
  return got === '0' ? '' : got;
}

function parseComment(text, products, settings = {}) {
  const raw = String(text || '');
  const n = normalize(raw);
  const out = { product: '', size: '', color: '', qty: 1, phone: '', isOrder: false, keyword: false, missing: [] };

  // 1. Số điện thoại (cho phép cách bằng dấu cách, chấm, gạch)
  const pm = raw.match(/(?:\+?84|0)(?:[\s.\-]?\d){9}/);
  let rest = n;
  if (pm) { const ph = pm[0].replace(/\D/g, '').replace(/^84/, '0'); if (/^0[35789]\d{8}$/.test(ph)) { out.phone = ph; rest = normalize(raw.replace(pm[0], ' ')); } }

  // 2. Mã mẫu: V01, v1, v 01, K03...
  const byKey = new Map();
  for (const p of products) {
    const m = normalize(p.code).match(/^([a-z]+)\s*0*(\d+)$/);
    if (m) byKey.set(m[1] + Number(m[2]), p); else byKey.set(normalize(p.code), p);
  }
  let codeSpan = null;
  for (const m of rest.matchAll(/(^|[^a-z0-9])([a-z]{1,3})\s?0*(\d{1,3})(?![0-9])/g)) {
    if (SIZE_WORDS.has(m[2])) continue;
    const p = byKey.get(m[2] + Number(m[3]));
    if (p) { out.product = p.code; codeSpan = m[0]; break; }
  }
  if (!out.product) { const m = rest.match(/(^|[^a-z0-9])(?:ma|mau)\s*(?:so\s*)?(\d{1,3})(?![0-9])|(^|[^a-z0-9])so\s+(\d{1,2})(?![0-9])/); if (m) { out.product = '' + Number(m[2] || m[4]); out.freeCode = true; codeSpan = m[0]; } }
  if (!out.product) { const m = bareCode(pm && out.phone ? raw.replace(pm[0], ' ') : raw); if (m) { out.product = '' + Number(m[1]); out.freeCode = true; codeSpan = m[1]; } }
  // "sp 5", "set 3", "15 sz 100", "7 size 130": số đứng một mình trước size cũng là mã chị đọc
  if (!out.product) { const m = rest.match(/(^|[^a-z0-9])(?:sp|set|kieu)\s*(?:so\s*)?(\d{1,2})(?![0-9])/) || rest.match(/(^)\s*(\d{1,2})(?=\s*(?:size|sz)\s*\d)/) || rest.match(/(^|[^a-z0-9])([1-4]\d)(?=\s*(?:size|sz)\s*\d)/); if (m) { out.product = '' + Number(m[2]); out.freeCode = true; codeSpan = m[0]; } }
  if (!out.product) for (const m of rest.matchAll(/(^|[^a-z0-9])([a-z]{1,3})\s?(\d{1,3})(?![0-9])/g)) {
    if (NOT_CODE.has(m[2]) && !(['a', 'c', 'e', 'em', 'chi'].includes(m[2]) && /[a-z]\d/.test(m[0]))) continue;
    out.product = fmtCode(m[2], m[3]); out.freeCode = true; codeSpan = m[0]; break;
  }
  // Mã không có số (vd: mẫu đặt tên chữ) hoặc gọi theo tên mẫu
  if (!out.product) for (const p of products) {
    const key = normalize(p.code); const nm = normalize(p.name);
    if ((key && new RegExp('(^|[^a-z0-9])' + key + '([^a-z0-9]|$)').test(rest)) || (nm.length > 3 && rest.includes(nm))) { out.product = p.code; break; }
  }
  if (codeSpan) rest = rest.replace(codeSpan, ' ');
  const prod = products.find(p => p.code === out.product);

  // 3. Size: ưu tiên số đứng sau "size/sz/s", sau đó số trùng với size của mẫu
  const allSizes = new Set(out.freeCode ? [] : (prod ? prod.sizes : products.flatMap(p => p.sizes)).map(s => normalize(s)));
  const sm = rest.match(/(?:size|sai|sz|si|s|co)\s*[:.]?\s*(\d{2,3}|xs|s|m|l|xl|xxl)(?![0-9a-z]|[.,]\d|\s*(?:-\s*\d+\s*)?(?:kg|ki|ky|kilo)(?![a-z]))/);
  if (sm && (allSizes.size === 0 || allSizes.has(sm[1]))) out.size = sm[1].toUpperCase();
  else {
    for (const m of rest.matchAll(/(?<![0-9.,])(\d{2,3})(?![0-9]|k(?![a-z])|\s?(?:kg|ki|ky|nghin|ngan|tuoi|thang|phut|vnd|tr)(?![a-z])|[.,]\d)/g)) if (allSizes.size ? allSizes.has(m[1]) : KID_SIZE(Number(m[1]))) { out.size = m[1]; break; }
    if (!out.size) { const lm = rest.match(/(?:^|\s)(xs|xl|xxl|m|l)(?:\s|$)/); if (lm && allSizes.has(lm[1])) out.size = lm[1].toUpperCase(); }
  }

  out.sizeSaid = /^\s*(?:(?:e|em|c|chi)\s+)?(?:lay\s+)?(?:size|sz|sai)\s*\d/.test(rest);
  if (!out.size) { const kg = weightOf(rest); if (kg) out.size = kg; }

  // 4. Màu
  // Khách gõ có dấu thì so có dấu (tránh nhầm "bé" với màu "be"), gõ không dấu thì so không dấu.
  const accented = /[^\x00-\x7F]/.test(raw.replace(/[\u{1F000}-\u{1FFFF}\u2600-\u27BF\uFE0F]/gu, ''));
  const hay = accented ? raw.toLowerCase().normalize('NFC') : rest;
  const W = '[^a-z\u00C0-\u1EF9]';
  const colorList = prod && prod.colors.length ? prod.colors : COLORS.filter(c => accented || c !== 'be');
  for (const c of colorList) { const k = accented ? c.toLowerCase().normalize('NFC') : normalize(c); if (k && new RegExp('(^|' + W + ')' + k + '(' + W + '|$)', 'u').test(hay)) { out.color = c; break; } }

  // 5. Số lượng: "x2", "2 cái", "2 bộ", "lấy 2"
  const qm = rest.match(/x\s?(\d{1,2})(?![0-9])/) || rest.match(/(?<![0-9])(\d{1,2})\s?(?:c|cai|bo|chiec|sp|set)(?![a-z])/) || rest.match(/(?:lay|chot|dat|mua)\s+(\d)(?![0-9])/);
  if (qm) { const q = Number(qm[1]); if (q >= 1 && q <= 20 && String(q) !== out.size) out.qty = q; }

  // 6. Có phải comment chốt đơn không
  const kws = String(settings.keywords || '').split(',').map(k => normalize(k).trim()).filter(Boolean);
  out.keyword = kws.some(k => new RegExp('(^|[^a-z])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([^a-z]|$)').test(n));
  const priceAsk = /(^|[^a-z])(gia|bao nhieu|bn)([^a-z]|$)/.test(n);
  const question = priceAsk || (/\?|(^|[^a-z0-9])(ko|khong|k|hok|nao a)([^a-z0-9]|$)/.test(n) && !out.keyword);
  // "hủy V01", "k lấy V01 nữa": không lên đơn, để chị xem
  out.cancel = /(^|[^a-z])(huy|xa don|xa hang)([^a-z]|$)|(^|[^a-z0-9])(k|ko|khong|hok|hong)\s+(lay|chot|mua|dat)([^a-z]|$)/.test(accented ? n.replace(/(^|[^a-z])hong(?=[^a-z]|$)/g, '$1') : n);
  // Khách hay ghi "để em", "để c size 100" thay cho chữ chốt
  const keepMe = /(^|[^a-z])de\s+(?:cho\s+)?(e|em|c|chi|m|minh)(?![a-z])(?!\s+(xem|hoi|nghi|tinh|coi|do|suy|ngam|ib|nhan|can|ck|coc))/.test(n);
  const strong = /(^|[^a-z])(chot|lay|dat|mua)([^a-z]|$)/.test(n) || keepMe;
  const asking = question || /(^|\s)(đâu|j)(\s|$)/.test(raw.toLowerCase().normalize('NFC')) || /\?|(^|[^a-z0-9])(ha|nao|sao|may|gi|bn|nhiu|bnhieu|bnh|chua|k|ko|khong|hk|hok|khg|kh|dk k|dc k)([^a-z0-9]|$)/.test(n);
  // TikTok chặn chữ "cọc" nên khách né đủ kiểu: cok, cốc, cóc, kọc, c.ọ.c, c0c, cooc, "chủ động rồi"
  const PAY = '(?:[ck][o0]{1,3}[ck]h?|[ck][\\s.*_-][o0][\\s.*_-][ck]|ck|chuyen khoan|chuyen tien|bank|bak|chu dong|thanh toan|tt)', DONE = '(?:r|roi|ruj|roj|rui|xong|oy|oi roi)', END = '(?![a-z0-9])';
  out.paid = !/\?|(^|[^a-z0-9])(chua|ha|bn|bao nhieu|nhiu|may|stk|sao|nao|k|ko|khong|hk|hok)([^a-z0-9]|$)/.test(n)
    && new RegExp('(^|[^a-z0-9])(?:(?:da|vua|moi)\\s+' + PAY + '|' + PAY + '(?:\\s+[a-z0-9]+){0,3}?\\s*' + DONE + ')' + END).test(n);
  // Chỉ nói chốt, không kèm mã hay size: máy sẽ ghép với mã khách hỏi trước đó hoặc mã chị vừa đọc
  out.buy = strong && !asking && !out.cancel && (/(^|[^a-z])chot([^a-z]|$)/.test(n) || keepMe || n.trim().split(/\s+/).length <= 5);
  // "chốt size 100" lúc chị đang giới thiệu một mẫu: vẫn lên thẻ, ghi rõ là chưa biết mẫu
  const vague = !out.product && strong && !!out.size && !asking && !/(^|[^a-z0-9])con([^a-z0-9]|$)/.test(n);
  if (vague) out.missing.push('mẫu');
  out.want = strong && !asking;
  out.isOrder = !out.cancel && (vague || !!out.product && !question && (strong || !/(^|[^a-z0-9])(xem|ha|nao|sao|may|gi|chua|hk|khg|nhiu|bnhieu|con)([^a-z0-9]|$)/.test(n)) && (out.keyword || keepMe || !!out.size || !!out.phone));
  if (out.isOrder && out.product) { if (prod && prod.sizes.length && !out.size) out.missing.push('size'); if (prod && prod.colors.length > 1 && !out.color) out.missing.push('màu'); }
  out.question = question;
  return out;
}

// Tách một tin nhắn thành từng món: "K03 size 90, B02 size 80", "V01 V02 size 100", "V01 90 và 100"
function parseItems(text, products, settings = {}) {
  const src = String(text || '').normalize('NFC').replace(/(?:\+?84|0)(?:[\s.\-]?\d){9}/g, ' ');
  const out = [];
  const CODE = /(?<![\p{L}\d])(?:(?:mã|mẫu|ma|mau)\s*(?:số\s*|so\s*)?\d{1,3}|\p{L}{1,3}\d{1,3}|(?<![.,\/])(?:17[1-9]|1[89]\d|[2-9]\d\d)(?!\s*(?:k|kg|cm|nghìn|ngàn|đ)(?!\p{L})))(?!\d)/giu;
  for (const piece of src.split(/\n|,|;|\+|(?<=\s)(?:và|va|với|voi)(?=\s)/i)) {
    const cuts = [...piece.matchAll(CODE)].filter(m => parseComment(m[0], products, settings).product).map(m => m.index);
    const parts = cuts.length < 2 ? [piece] : cuts.map((c, i) => (i ? '' : piece.slice(0, c)) + piece.slice(c, cuts[i + 1]));
    for (const t of parts) {
      const x = parseComment(t, products, settings), last = out[out.length - 1];
      if (x.product) out.push({ product: x.product, size: x.size, color: x.color, qty: x.qty || 1 });
      else if (last && x.size && /^\s*(?:size|sz|s)?\s*\d{2,3}\s*(?:cm)?\s*(?:nha|nhé|nhe|ạ|a)?\s*$/i.test(t)) { if (last.size) out.push({ ...last, size: x.size }); else last.size = x.size; }
    }
  }
  const sz = [...new Set(out.map(x => x.size).filter(Boolean))];
  if (sz.length === 1) out.forEach(x => { if (!x.size) x.size = sz[0]; });
  return out;
}

// Dò xem tiền vừa về là của khách nào, dựa vào nội dung chuyển khoản trong thông báo ngân hàng.
// Nguyên tắc: chỉ tự chốt khi khớp đúng MỘT khách; còn phân vân thì để chị chọn.
function payContent(text) {
  const t = String(text || '').normalize('NFC').replace(/\s+/g, ' ');
  const m = t.match(/(?:^|[\s.;,|])(?:ND|N[ộôoọ]i dung)(?:\s*(?:GD|CK|giao dịch|chuyển khoản))?\s*[:;.]\s*(.+)$/i);
  return (m ? m[1] : t).replace(/(?:Số dư|So du|SD|Số tài khoản)\s*[:;].*$/i, '').trim();
}
function isIncoming(text) {
  const t = String(text || '');
  if (/\+\s*\d/.test(t)) return true;
  return !/(?:^|\s)[-−–]\s*\d{1,3}(?:[.,]\d{3})+/.test(t) && /ghi có|nhận tiền|nhận được|tiền vào/i.test(t);
}
const words = s => normalize(s).split(/[^a-z0-9]+/).filter(Boolean);
const flatKey = s => words(s).join('');
// Bỏ các chữ đệm để còn lại phần nhận ra người gửi ("NGUYEN THI LAN chuyen tien coc" -> "nguyenthilan")
function payerKey(content) {
  const DROP = new Set('ck coc cok koc tien chuyen khoan ct tu den cho shop kieu anh kids mua hang do ao quan bo set ma mau size sz nha nhe a c e em chi roi r dat don gd ref ft mbvcb ibft napas vnd tk stk'.split(' '));
  const k = words(content).filter(w => !DROP.has(w) && !/\d/.test(w)).join(''); return k.length >= 6 ? k : '';
}
// Sai tối đa một ký tự (máy đọc chữ trên màn hình có khi nhầm l/1, o/0)
function near(a, b) {
  if (a === b) return true; if (Math.abs(a.length - b.length) > 1 || Math.min(a.length, b.length) < 7) return false;
  let i = 0; while (i < a.length && a[i] === b[i]) i++;
  return a.slice(i + 1) === b.slice(i + 1) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i);
}
function matchPay(content, people) {
  const w = words(content), joined = [];
  for (let i = 0; i < w.length; i++) for (let j = i + 1, s = ''; j <= w.length && j <= i + 6; j++) { s += w[j - 1]; joined.push(s); }
  const hits = [];
  for (const p of people) {
    const codes = (p.codes || []).map(flatKey);
    if (codes.some(c => c && joined.includes(c))) { hits.push({ p, len: 99 }); continue; }
    const keys = [...new Set([p.uniqueId, p.nickname, p.name, p.phone, ...(p.payNames || [])].map(flatKey))].filter(k => k.length >= 5);
    const exact = keys.filter(k => joined.includes(k)), close = exact.length ? exact : keys.filter(k => joined.some(x => near(x, k)));
    if (close.length) hits.push({ p, len: Math.max(...close.map(k => k.length)) - (exact.length ? 0 : .5) });
  }
  if (!hits.length) return null;
  hits.sort((a, b) => b.len - a.len);
  return hits.length === 1 || hits[0].len > hits[1].len + 1 ? hits[0].p : null; // hai khách trùng tên: không đoán
}

// Bản web: thay máy chủ cũ (server.js) bằng mã chạy ngay trong trình duyệt.
// Đơn và khách lưu ở Supabase, chỉ đọc ghi được sau khi đăng nhập. Comment live đến qua Euler Stream.
window.WEB = (() => {
  const CFG = window.KA_CFG, $ = s => document.querySelector(s);
  const REST = CFG.url + '/rest/v1/', AUTH = CFG.url + '/auth/v1/', FN = CFG.url + '/functions/v1/';
  const ME = sessionStorage.ka_dev || (sessionStorage.ka_dev = Math.random().toString(36).slice(2, 10));
  const store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch {} } };

  // ---------- Hẹn giờ: chạy trong Worker để thẻ bị che (chị mở Zalo đè lên) vẫn đều nhịp ----------
  const jobs = [];
  const later = (fn, ms) => { const j = { fn, at: Date.now() + ms }; jobs.push(j); return j; };
  const cancel = j => { const i = jobs.indexOf(j); if (i >= 0) jobs.splice(i, 1); };
  let onTick = () => {};
  const tick = () => { const now = Date.now(); for (const j of jobs.filter(j => j.at <= now)) { cancel(j); j.fn(); } onTick(); };
  try { const w = new Worker(URL.createObjectURL(new Blob(['setInterval(()=>postMessage(0),500)'], { type: 'text/javascript' }))); w.onmessage = tick; w.onerror = () => setInterval(tick, 500); } catch { setInterval(tick, 500); }

  // ---------- Đăng nhập ----------
  let ses = store.get('ka_ses'), openGate; let gate = new Promise(r => openGate = r);
  const authCall = (path, body, method = 'POST', tok) => fetch(AUTH + path, { method, headers: { apikey: CFG.key, 'Content-Type': 'application/json', ...(tok ? { Authorization: 'Bearer ' + tok } : {}) }, body: body && JSON.stringify(body) });
  const keep = j => { ses = { access: j.access_token, refresh: j.refresh_token, exp: Date.now() + j.expires_in * 1000 }; store.set('ka_ses', ses); };
  class NeedLogin extends Error {}
  let refreshing = null;
  function refresh() {
    return refreshing = refreshing || (async () => {
      const run = async () => {
        const cur = store.get('ka_ses'); if (cur && cur.exp - Date.now() > 60000 && cur.access !== ses?.access) { ses = cur; return; }
        const rt = (cur || ses)?.refresh; if (!rt) throw new NeedLogin('Chưa đăng nhập');
        const r = await authCall('token?grant_type=refresh_token', { refresh_token: rt });
        if (r.status === 400 || r.status === 401 || r.status === 403) { ses = null; store.set('ka_ses', null); throw new NeedLogin('Hết phiên đăng nhập'); }
        if (!r.ok) throw new Error('Máy chủ bận');
        keep(await r.json());
      };
      await (navigator.locks ? navigator.locks.request('ka_ses', run) : run());
    })().finally(() => refreshing = null);
  }
  async function call(url, opt = {}, again = true) {
    if (!ses) throw new NeedLogin('Chưa đăng nhập');
    if (ses.exp - Date.now() < 60000) await refresh();
    const r = await fetch(url, { ...opt, headers: { apikey: CFG.key, Authorization: 'Bearer ' + ses.access, 'Content-Type': 'application/json', ...opt.headers } });
    if (r.status === 401 && again) { await refresh(); return call(url, opt, false); }
    return r;
  }
  const need = async (url, opt) => { const r = await call(url, opt); if (!r.ok) throw new Error((await r.text().catch(() => '')).slice(0, 200) || 'Lỗi ' + r.status); return r; };
  function loginPage(msg) {
    let el = $('#kaLogin'); if (!el) { el = document.createElement('div'); el.id = 'kaLogin'; document.body.appendChild(el); }
    el.innerHTML = `<form class="lgbox"><span class="logo">K</span><h2>Kiều Anh Kids</h2><p>Nhập mật khẩu của shop để mở tool</p>
      <input type="text" name="username" value="shop" autocomplete="username" hidden>
      <input class="inp" type="password" name="pw" placeholder="Mật khẩu" autocomplete="current-password" aria-label="Mật khẩu" required>
      <p class="lgerr" role="alert"></p><button class="btn full ink">Đăng nhập</button></form>`;
    const f = el.querySelector('form'), er = el.querySelector('.lgerr'); er.textContent = msg || ''; f.pw.focus();
    f.onsubmit = async e => {
      e.preventDefault(); const b = f.querySelector('button'); b.disabled = true; er.textContent = '';
      try {
        const r = await authCall('token?grant_type=password', { email: CFG.user, password: f.pw.value.trim() });
        if (r.status === 429) throw new Error('Thử sai nhiều lần quá, đợi vài phút rồi nhập lại');
        if (r.status === 400) throw new Error('Mật khẩu chưa đúng');
        if (!r.ok) throw new Error('Máy chủ đang bận, thử lại sau ít phút');
        keep(await r.json()); el.remove(); openGate();
      } catch (x) { er.textContent = x instanceof TypeError ? 'Không có mạng' : x.message; b.disabled = false; }
    };
  }
  function logoutLocal(msg) { ses = null; store.set('ka_ses', null); gate = new Promise(r => openGate = r); loginPage(msg); }
  if (ses) openGate(); else loginPage();

  // ---------- Dữ liệu trong bộ nhớ ----------
  const H = {}, copy = o => JSON.parse(JSON.stringify(o));
  const emit = (t, d) => { const f = H[t]; if (f) { const v = copy(d); queueMicrotask(() => f(v)); } };
  const DEF = { username: '', shopName: 'Kiều Anh Kids', deposit: 100000, ship: 30000, bankName: 'BIDV', bankAcc: '', bankHolder: '', zaloGroup: '', msgTpl: '', qrImage: '', setupDone: '', codePrefix: 'KA', spxTpl: '', spxWeight: '300', spxProduct: 'Quần áo trẻ em', keywords: 'chốt, chot, lấy, lay, đặt, dat, mua, ib, inbox, ship, gom' };
  const db = { settings: { ...DEF }, products: [], customers: {}, orders: [], payments: [] };
  const live = { status: 'idle', message: 'Chưa kết nối', viewers: 0, likes: 0, comments: [], startedAt: null, mode: '' };
  let meta = { liveId: '', lastLive: null, reader: '', n: 0 }, liveId = '', remoteSeen = 0;
  const simOn = () => liveId.endsWith('-thu');
  const amReader = () => live.mode === 'tiktok' && wantConnected;

  // ---------- Lưu: gom thay đổi, đẩy lên mỗi giây, mất mạng thì giữ lại trên máy và thử tiếp ----------
  const dirty = new Map(), flying = new Set(), ver = new Map();
  let lastFlush = 0, flushing = null, failSince = 0;
  const keyOf = (k, id) => k + '\n' + id;
  const clean = o => { const r = {}; for (const k in o) if (k[0] !== '_') r[k] = o[k]; return r; };
  function touch(kind, id, obj, gone = false) {
    if (kind === 'order' && String(obj.live).endsWith('-thu')) return;
    if (kind === 'customer' && (obj._sim || !worth(obj))) return;
    if (kind === 'cmt' && simOn()) return;
    dirty.set(keyOf(kind, id), { kind, id: String(id), obj, gone });
  }
  // Khách chỉ comment chơi thì không cần lưu lâu dài
  const worth = c => c.totalOrders > 0 || c.phone || c.name || c.addr || c.boom || c.note;
  const rows = L => L.map(d => ({ kind: d.kind, id: d.id, data: clean(d.obj), gone: !!d.gone }));
  function warn() { const on = failSince && Date.now() - failSince > 6000; let el = $('#kaWarn'); if (on && !el) { el = document.createElement('div'); el.id = 'kaWarn'; el.textContent = 'Mạng yếu: đơn đang giữ trên máy này, tool sẽ tự lưu khi có mạng. Đừng tắt trang.'; document.body.appendChild(el); } else if (!on && el) el.remove(); }
  function flush() {
    if (flushing) return flushing;
    if (!dirty.size || !ses) return Promise.resolve();
    lastFlush = Date.now();
    const batch = [...dirty.entries()].slice(0, 400); for (const [k] of batch) { dirty.delete(k); flying.add(k); }
    return flushing = (async () => {
      try {
        await need(REST + 'docs?on_conflict=kind,id', { method: 'POST', headers: { Prefer: 'resolution=merge-duplicates,return=minimal' }, body: JSON.stringify(rows(batch.map(b => b[1]))) });
        failSince = 0; if (!dirty.size) store.set('ka_dirty', null);
      } catch (e) {
        for (const [k, d] of batch) if (!dirty.has(k)) dirty.set(k, d);
        failSince = failSince || Date.now(); stash();
        if (e instanceof NeedLogin) logoutLocal('Phiên đăng nhập đã hết, chị nhập lại mật khẩu');
        else console.error('Chưa lưu được:', e.message);
      } finally { for (const [k] of batch) flying.delete(k); flushing = null; warn(); }
    })();
  }
  const stash = () => store.set('ka_dirty', dirty.size ? rows([...dirty.values()].slice(0, 2000)) : null);
  addEventListener('pagehide', () => { if (dirty.size) stash(); });
  addEventListener('beforeunload', e => { if (dirty.size && failSince) { stash(); e.preventDefault(); } });

  // ---------- Nhận thay đổi từ máy khác ----------
  let mark = '', pulling = false, lastPull = 0, pullFails = 0;
  const put = (o, d) => { for (const k in o) if (k[0] !== '_' && !(k in d)) delete o[k]; return Object.assign(o, d); };
  function apply(r, quiet) {
    const k = keyOf(r.kind, r.id); if (ver.get(k) === r.updated_at) return; ver.set(k, r.updated_at);
    if (dirty.has(k) || flying.has(k)) return;
    const d = r.data, out = quiet ? () => {} : emit;
    if (r.kind === 'order') { let o = db.orders.find(x => x.code === r.id); if (o) { if (JSON.stringify(clean(o)) === JSON.stringify(d)) return; put(o, d); } else db.orders.unshift(o = d); if (o.msgId) see(o.msgId); out('order', o); }
    else if (r.kind === 'customer') { const c = db.customers[r.id] = db.customers[r.id] ? put(db.customers[r.id], d) : d; c.lives = c.lives || []; out('customer', withStats(c)); }
    else if (r.kind === 'cmt') { if (d.live !== liveId) return; see(r.id); const i = live.comments.findIndex(x => x.id === r.id); if (i >= 0) live.comments[i] = d; else live.comments.push(d); out('comment', d); }
    else if (r.kind === 'setting') { db.settings = { ...DEF, ...d }; if (!quiet) emit('reset', {}); }
    else if (r.kind === 'product') { db.products = d.list || []; out('products', db.products); }
    else if (r.kind === 'live') onMeta(d, quiet);
  }
  const page = async q => (await need(REST + 'docs?select=kind,id,data,gone,updated_at&' + q)).json();
  async function first() {
    const back = store.get('ka_dirty') || [], all = [];
    for (let off = 0; ; off += 1000) { const L = await page(`kind=neq.cmt&order=kind,id&limit=1000&offset=${off}`); all.push(...L); if (L.length < 1000) break; }
    all.sort((a, b) => (a.kind === 'live' ? 0 : 1) - (b.kind === 'live' ? 0 : 1)); all.forEach(r => apply(r, true));
    const cm = await page('kind=eq.cmt&order=updated_at.desc&limit=400'); cm.reverse().forEach(r => apply(r, true));
    live.comments.sort((a, b) => a.time - b.time);
    db.orders.sort((a, b) => b.time - a.time);
    mark = [...all, ...cm].reduce((m, r) => r.updated_at > m ? r.updated_at : m, '1970-01-01T00:00:00+00:00');
    for (const r of back) { ver.delete(keyOf(r.kind, r.id)); apply({ ...r, updated_at: 'may-nay' }, true); const o = r.kind === 'order' ? db.orders.find(x => x.code === r.id) : r.kind === 'customer' ? db.customers[r.id] : r.kind === 'setting' ? db.settings : r.kind === 'product' ? { list: db.products } : r.kind === 'cmt' ? r.data : null; if (o) touch(r.kind, r.id, o); }
    lastPull = Date.now();
    if (!meta.reader || meta.reader === ME) catchUp();
    // Lỡ tải lại trang giữa buổi live: tự đọc tiếp, không bắt chị bấm lại
    if (meta.reader === ME && (meta.status === 'waiting' || meta.lastLive && Date.now() - meta.lastLive.at < 10 * 60000)) later(() => { if (!wantConnected && live.mode !== 'sim') connect().catch(e => console.error(e)); }, 300);
  }
  async function pull() {
    if (pulling || !mark || !ses) return; pulling = true; lastPull = Date.now();
    try {
      // Lùi 5 giây để không sót dòng ghi xong muộn; dòng đã nhận rồi thì apply tự bỏ qua
      for (let from = new Date(Date.parse(mark) - 5000).toISOString(); ;) {
        const L = await page(`updated_at=gt.${encodeURIComponent(from)}&order=updated_at&limit=500`);
        L.forEach(r => apply(r)); if (L.length) mark = L[L.length - 1].updated_at > mark ? L[L.length - 1].updated_at : mark;
        if (L.length < 500) break; from = L[L.length - 1].updated_at;
      }
      if (pullFails >= 2 && H.up) { H.up(); emit('status', status()); } pullFails = 0;
    } catch (e) {
      if (e instanceof NeedLogin) logoutLocal('Phiên đăng nhập đã hết, chị nhập lại mật khẩu');
      else if (++pullFails === 2 && !amReader() && H.down) H.down();
    } finally { pulling = false; }
  }

  // ---------- Chỉ một máy đọc live; máy khác xem theo ----------
  function saveMeta(p) { Object.assign(meta, p); meta.n = (meta.n || 0) + 1; dirty.set(keyOf('live', 'main'), { kind: 'live', id: 'main', obj: { ...meta } }); }
  function onMeta(d, quiet) {
    const before = meta; meta = { ...d }; remoteSeen = Date.now();
    if (amReader()) { if (d.reader !== ME) { hangUp(); if (d.reader) follow(); else set('idle', 'Đã dừng đọc comment'); } return; }
    if (simOn()) return;
    if (d.liveId !== liveId) { liveId = d.liveId || ''; live.comments = []; if (!quiet) emit('reset', {}); }
    if (d.reader && d.reader !== ME) { if (quiet) remoteSeen = before.n === undefined ? 0 : Date.now(); follow(); } else if (live.mode === 'xem') { live.mode = ''; set('idle', 'Chưa kết nối'); }
  }
  function follow() { live.mode = 'xem'; live.viewers = meta.viewers || 0; live.likes = meta.likes || 0; live.startedAt = meta.startedAt; set(meta.status || 'live', 'Đang đọc comment ở máy khác'); }

  // ---------- Khách và đơn (giữ nguyên cách làm của tool cũ) ----------
  const status = () => ({ status: live.status, message: live.message, viewers: live.viewers, likes: live.likes, mode: live.mode, username: db.settings.username, startedAt: live.startedAt, ear: SR && live.mode && live.mode !== 'xem' ? { on: earOn, code: heard && Date.now() - heard.at < HEARD ? heard.code : '', msg: earMsg } : null });
  const set = (s, m) => { live.status = s; live.message = m; emit('status', status()); if (amReader()) saveMeta({ status: s }); if (s === 'live') later(listenLoop, 0); else if (ear && !['reconnecting', 'connecting'].includes(s)) { const r = ear; ear = null; try { r.abort(); } catch {} } };
  function customer(u) {
    const id = u.uniqueId || 'u' + (u.userId || Math.random());
    let c = db.customers[id];
    if (!c) { c = db.customers[id] = { uniqueId: id, nickname: u.nickname || id, phone: '', name: '', addr: '', boom: false, note: '', totalOrders: 0, comments: 0, shares: 0, firstSeen: Date.now(), lives: [] }; if (simOn()) c._sim = true; }
    if (u.nickname) c.nickname = u.nickname;
    if (liveId && !c.lives.includes(liveId) && !simOn()) { c.lives.push(liveId); if (c.lives.length > 50) c.lives.shift(); }
    return c;
  }
  const withStats = c => ({ ...c, liveOrders: db.orders.filter(o => o.uniqueId === c.uniqueId && o.live === liveId && o.status !== 'huy').length, liveComments: c._lc || 0, liveShares: c._ls || 0 });
  function nextCode() {
    const d = new Date(), pre = (db.settings.codePrefix || 'KA') + String(d.getDate()).padStart(2, '0') + String(d.getMonth() + 1).padStart(2, '0');
    if (amReader() || simOn()) { const n = db.orders.reduce((m, o) => o.code.startsWith(pre) && /^\d+$/.test(o.code.slice(pre.length)) ? Math.max(m, +o.code.slice(pre.length)) : m, 0); return pre + String(n + 1).padStart(3, '0'); }
    // Máy không đọc live dùng đuôi chữ, để không trùng mã với máy đang đọc
    const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ', r = n => Math.floor(Math.random() * n); let c; do c = pre + A[r(24)] + r(10) + A[r(24)] + r(10); while (db.orders.some(o => o.code === c)); return c;
  }
  function parseMany(text) {
    const all = parseComment(text, db.products, db.settings);
    const items = parseItems(text, db.products, db.settings);
    return { phone: all.phone, items };
  }
  function createOrder(c, p, comment, manual = false, msgId = '', now = Date.now()) {
    const dup = db.orders.find(o => o.uniqueId === c.uniqueId && o.product === p.product && (o.size || '') === (p.size || '') && o.live === liveId && now - o.time < (manual ? 90000 : 600000) && o.status !== 'huy');
    if (dup && !manual) { dup.repeats = (dup.repeats || 0) + 1; emit('order', dup); touch('order', dup.code, dup); return null; }
    const prod = db.products.find(x => x.code === p.product) || {};
    const o = { code: nextCode(), uniqueId: c.uniqueId, nickname: c.nickname, product: p.product || '', name: prod.name || p.product || '(chưa rõ mẫu)', size: p.size || '', color: p.color || '', qty: p.qty || 1, price: prod.price || 0, phone: p.phone || c.phone || '', status: 'cho', comment: comment || '', time: now, live: liveId, missing: p.missing || [], manual, repeats: 0, paid: 0, msgId };
    if (p.from) o.from = p.from;
    const open = db.orders.find(x => x.uniqueId === c.uniqueId && x.live === liveId && x.status === 'cho');
    o.payCode = open ? open.payCode : o.code; o.deposit = open ? (open.deposit || db.settings.deposit) : db.settings.deposit;
    db.orders.unshift(o); c.totalOrders++;
    touch('order', o.code, o); touch('customer', c.uniqueId, c); emit('order', o); emit('customer', withStats(c));
    return o;
  }
  const seen = new Set(store.get('ka_seen') || []);
  function see(id) { seen.add(id); if (seen.size > 3000) { const L = [...seen].slice(-1500); seen.clear(); L.forEach(x => seen.add(x)); } }
  // ---------- Tự ghép đơn: khách hay nói làm nhiều câu ("215 ạ", "11kg size gì", "e chốt nhé", "cok rồi") ----------
  const minds = new Map(), FRESH = 15 * 60000, HEARD = 3 * 60000;
  let heard = null; // mã chị vừa đọc trên live, khi bật nghe
  const heardAt = t => heard && t >= heard.at && t - heard.at < HEARD ? heard.code : '';
  function think(c, item, act) {
    const p = item.parsed, t = item.time, m = minds.get(c.uniqueId) || {}; minds.set(c.uniqueId, m);
    const mine = () => db.orders.filter(o => o.uniqueId === c.uniqueId && o.live === liveId && o.status !== 'huy').sort((a, b) => b.time - a.time);
    const learn = () => { if (p.product && !p.cancel) { m.code = p.product; m.codeAt = t; m.codeText = item.comment; } if (p.size && !p.cancel) { m.size = p.size; m.sizeAt = t; } };
    if (!act || item.orderCode || p.cancel) return learn();
    const oldCode = m.code && t - m.codeAt < FRESH ? m.code : '', oldSize = m.size && t - m.sizeAt < FRESH ? m.size : '';
    // Bù mẫu và size còn thiếu từ lời khách nói trước đó, không có thì lấy mã chị vừa đọc
    const fill = (x, guess = true) => {
      x = { ...x };
      if (!x.product) { if (oldCode) { x.product = oldCode; x.from = 'Khách nhắc mẫu này trước đó: “' + String(m.codeText).slice(0, 80) + '”'; } else if (guess && heardAt(t)) { x.product = heardAt(t); x.from = 'Theo mã chị vừa đọc trên live'; } }
      if (!x.size && oldSize && (!m.codeAt || x.product === m.code || !m.code)) x.size = oldSize;
      x.missing = [!x.product && 'mẫu', !x.size && 'size'].filter(Boolean); return x;
    };
    const change = (o, d) => { Object.assign(o, d); if ('product' in d) o.name = db.products.find(x => x.code === o.product)?.name || o.product; o.missing = [!o.product && 'mẫu', !o.size && 'size'].filter(Boolean); touch('order', o.code, o); emit('order', o); };
    const last = mine().find(o => o.status === 'cho');
    const blank = last && !last.product && t - last.time < FRESH ? last : null;
    let hit = null;
    if (p.isOrder) {
      // Một comment chốt nhiều mẫu ("lấy K03 size 90, B02 size 80") thì lên đủ từng món, chung một thẻ khách
      let its = parseItems(item.comment, db.products, db.settings);
      its = (its.length > 1 ? its.map(x => ({ ...x, phone: p.phone })) : [p]).map(x => fill(x));
      const x = its[0];
      if (its.length === 1 && blank && (!x.product || !blank.size || !x.size || blank.size === x.size)) { change(blank, { product: x.product || '', size: x.size || blank.size, color: x.color || blank.color, ...(x.from ? { from: x.from } : {}) }); hit = blank.code; }
      else { const same = its.length === 1 && x.product && last && last.product === x.product && !last.size && x.size ? last : null;
        if (same) { change(same, { size: x.size, color: x.color || same.color }); hit = same.code; }
        else { const o = its.map(y => createOrder(c, y, item.comment, false, item.id, t)).find(Boolean); hit = o ? o.code : 'dup'; } }
    } else if (p.product && !p.question && blank) { change(blank, { product: p.product, size: p.size || blank.size }); hit = blank.code; }
    else if (p.sizeSaid && last && !last.manual && t - last.time < FRESH && (!last.size || /kg$/.test(last.size)) && !p.product) { change(last, { size: p.size }); hit = last.code; }
    else if (p.buy) {
      const all = mine(), done = all.find(o => t - o.time < 30 * 60000), x = fill({ product: '', size: '', color: p.color, qty: 1, phone: p.phone });
      // Vừa có đơn rồi mà nói "chốt nha", "để e" thì là nhắc lại, trừ khi khách mới nhắc sang mẫu khác
      if (done && (!oldCode || m.codeAt <= done.time || all.some(o => o.product === oldCode))) { if (!done.product && x.product) change(done, { product: x.product, size: done.size || x.size, from: x.from }); hit = done.code; }
      else { const o = createOrder(c, x, item.comment, false, item.id, t); hit = o ? o.code : 'dup'; }
    }
    if (p.paid) {
      let g = mine();
      if (!g.length) { const o = createOrder(c, fill({ product: '', size: '', qty: 1, phone: p.phone }, false), item.comment, false, item.id, t); if (o) g = [o]; }
      g.filter(o => o.status === 'cho').forEach(o => change(o, { saidAt: t })); item.said = true; if (g.length) hit = hit || g[0].code;
    }
    if (hit) item.orderCode = hit;
    learn(); return hit;
  }
  // Tải lại trang: đọc lại comment của buổi này để nhớ ai đang hỏi mẫu nào; bản mới thì lên bù đơn bị sót
  const BRAIN = 2;
  function catchUp() {
    if (!liveId || simOn()) return; minds.clear(); const act = meta.brain !== BRAIN;
    for (const cm of [...live.comments].sort((a, b) => a.time - b.time)) {
      const c = db.customers[cm.uniqueId] || customer({ uniqueId: cm.uniqueId, nickname: cm.nickname });
      if (act && !cm.orderCode) { cm.parsed = parseComment(cm.comment, db.products, db.settings); think(c, cm, true); touch('cmt', cm.id, cm); } else think(c, cm, false);
    }
    if (act) saveMeta({ brain: BRAIN });
  }
  function onChat({ user, comment, msgId }) {
    if (msgId) { if (seen.has(msgId)) return; see(msgId); }
    const c = customer(user); c.comments++; c._lc = (c._lc || 0) + 1;
    const parsed = parseComment(comment, db.products, db.settings);
    if (parsed.phone && !c.phone) { c.phone = parsed.phone; touch('customer', c.uniqueId, c); }
    const item = { id: msgId || ME + Date.now() + Math.random().toString(36).slice(2, 6), uniqueId: c.uniqueId, nickname: c.nickname, comment, time: Date.now(), parsed, orderCode: null, live: liveId };
    think(c, item, true);
    const o = simOn() && db.orders.find(x => x.code === item.orderCode);
    if (o && o.payCode === o.code && Math.random() < .67) later(() => simOn() && live.status === 'live' && markPaid(o.payCode), 8000 + Math.random() * 12000);
    live.comments.push(item); if (live.comments.length > 600) live.comments.shift();
    touch('cmt', item.id, item); emit('comment', item); emit('customer', withStats(c));
  }

  // ---------- Nghe chị đọc mã (micro của máy, tiếng Việt, chức năng có sẵn của Chrome) ----------
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let ear = null, earOn = store.get('ka_nghe') === true, earMsg = '', earJob = null;
  const earLive = () => earOn && live.status === 'live' && live.mode !== 'xem' && live.mode !== '';
  function listenLoop() {
    if (!SR || ear || !earLive()) return;
    const r = ear = new SR(); r.lang = 'vi-VN'; r.continuous = true; r.interimResults = true;
    r.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) { const x = heardCode(e.results[i][0].transcript); if (x) { const changed = !heard || heard.code !== x; heard = { code: x, at: Date.now() }; if (changed) emit('status', status()); } } };
    r.onerror = e => { if (e.error === 'not-allowed' || e.error === 'service-not-allowed' || e.error === 'audio-capture') { earOn = false; store.set('ka_nghe', null); earMsg = e.error === 'audio-capture' ? 'Máy này không có micro' : 'Chrome chưa cho dùng micro'; } else earMsg = e.error === 'network' ? 'Mạng yếu, chưa nghe được' : ''; emit('status', status()); };
    r.onend = () => { if (ear === r) ear = null; cancel(earJob); if (earLive()) earJob = later(listenLoop, earMsg ? 5000 : 300); };
    try { r.start(); earMsg = ''; } catch { ear = null; }
  }
  function setEar(on) { earOn = !!on; earMsg = ''; store.set('ka_nghe', earOn ? true : null); if (!earOn) { heard = null; const r = ear; ear = null; try { r?.abort(); } catch {} } else listenLoop(); emit('status', status()); }

  function onShare(user) { const c = customer(user); c.shares++; c._ls = (c._ls || 0) + 1; emit('customer', withStats(c)); }
  function markPaid(payCode) {
    const g = db.orders.filter(o => o.payCode === payCode && o.status === 'cho'); if (!g.length) return false;
    g.forEach(o => { o.status = 'chot'; o.paidAt = Date.now(); o.payId = 'tay'; touch('order', o.code, o); emit('order', o); });
    const c = db.customers[g[0].uniqueId]; if (c) emit('customer', withStats(c));
    return true;
  }

  // ---------- Tiền về đọc từ thông báo ngân hàng: khớp đúng một khách thì tự chốt, không thì hỏi chị ----------
  const paySeen = new Map();
  function money(text) {
    const content = payContent(text), key = flatKey(text), now = Date.now();
    if (!isIncoming(text) || !flatKey(content)) return { skip: true };
    if (paySeen.has(key)) return { skip: true, dup: true }; paySeen.set(key, now);
    const people = new Map();
    for (const o of [...db.orders].sort((a, b) => b.time - a.time)) if (o.status === 'cho' && now - o.time < 3 * 864e5) { const g = people.get(o.uniqueId) || { ...(db.customers[o.uniqueId] || {}), uniqueId: o.uniqueId, nickname: o.nickname, payCode: o.payCode, codes: [] }; g.codes.push(o.payCode); people.set(o.uniqueId, g); }
    const who = matchPay(content, [...people.values()]);
    const p = { id: 'tb' + now + Math.random().toString(36).slice(2, 6), content, time: now, payCode: null };
    if (who && markPaid(who.payCode)) p.payCode = who.payCode;
    db.payments.unshift(p); emit('payment', p);
    return { content, payCode: p.payCode, nickname: p.payCode ? who.nickname : '' };
  }
  // Chị chỉ một lần tiền này của ai, lần sau người đó chuyển là tool tự nhận
  function assignPay(id, payCode) {
    const p = db.payments.find(x => x.id === id); if (!p) throw new Error('Không thấy khoản này');
    if (payCode !== 'bo') {
      const o = db.orders.find(x => x.payCode === payCode); if (!markPaid(payCode)) throw new Error('Không thấy đơn đang chờ');
      const c = db.customers[o.uniqueId], k = payerKey(p.content); if (c && k) { c.payNames = [...new Set([...(c.payNames || []), k])].slice(-5); touch('customer', c.uniqueId, c); }
    }
    p.payCode = payCode; emit('payment', p); return { ok: true };
  }

  // ---------- Đọc live ----------
  let ws = null, waited = 0, wantConnected = false, everLive = false, tries = 0, retryJob = null, waitJob = null, gen = 0, lastBeat = 0;
  const cleanName = s => String(s || '').trim().replace(/^https?:\/\/(www\.)?tiktok\.com\//i, '').replace(/[/?].*$/, '').replace(/^@/, '').trim();
  function clearSim() {
    if (!simOn()) return; cancel(simJob); simJob = null;
    db.orders = db.orders.filter(o => !String(o.live).endsWith('-thu')); for (const k in db.customers) if (db.customers[k]._sim) delete db.customers[k];
    liveId = meta.liveId || ''; live.comments = [];
  }
  function newLive(mode) {
    liveId = new Date().toISOString().slice(0, 16) + (mode === 'sim' ? '-thu' : '');
    Object.assign(live, { comments: [], viewers: 0, likes: 0, startedAt: Date.now(), mode });
    for (const c of Object.values(db.customers)) { c._lc = 0; c._ls = 0; }
  }
  async function connect(name) {
    name = cleanName(name || db.settings.username);
    if (!name) throw new Error('Chưa có tên TikTok');
    hangUp(); clearSim(); await pull();
    if (name !== db.settings.username) { db.settings.username = name; touch('setting', 'main', db.settings); }
    const L = meta.lastLive;
    if (liveId && L && L.username === name && Date.now() - L.at < 90 * 60000) { live.mode = 'tiktok'; live.startedAt = meta.startedAt || Date.now(); } else { newLive('tiktok'); tidy(); minds.clear(); meta.brain = BRAIN; }
    wantConnected = true; everLive = false; tries = 0; waited = 0;
    saveMeta({ reader: ME, liveId, startedAt: live.startedAt, viewers: 0 }); emit('reset', {});
    catchUp(); dial();
  }
  const tidy = () => call(REST + 'docs?kind=eq.cmt&updated_at=lt.' + encodeURIComponent(new Date(Date.now() - 2 * 864e5).toISOString()), { method: 'DELETE' }).catch(() => {});
  function hangUp() { wantConnected = false; gen++; cancel(retryJob); cancel(waitJob); if (ws) { try { ws.close(1000); } catch {} ws = null; } if (live.mode === 'tiktok') live.mode = ''; }
  function stopWith(s, m) { set(s, m); const mode = live.mode; hangUp(); live.mode = mode === 'sim' ? '' : live.mode; saveMeta({ reader: '', status: s }); }
  function retry(why) {
    tries++; const s = [3, 5, 10, 20, 30][tries - 1] || 60; set('reconnecting', `${why} Tự nối lại sau ${s} giây…`);
    cancel(retryJob); retryJob = later(() => wantConnected && dial(), s * 1000);
  }
  async function dial() {
    const g = ++gen, name = db.settings.username, mine = () => g === gen && wantConnected;
    if (ws) { try { ws.close(1000); } catch {} ws = null; }
    if (!everLive && !waited) set('connecting', `Đang vào phòng live @${name}…`);
    let j;
    try { const r = await call(FN + 'ma-live', { method: 'POST', body: JSON.stringify({ username: name }) }); j = await r.json(); if (!r.ok) j = { error: j.error || 'loi', detail: j.detail }; }
    catch (e) { if (mine()) { if (e instanceof NeedLogin) { stopWith('error', 'Hết phiên đăng nhập'); return logoutLocal(); } retry('Mạng yếu.'); } return; }
    if (!mine()) return;
    if (j.error) {
      if (j.error === 'chua-co-ma') return stopWith('error', 'Chưa có mã đọc live. Bấm Menu (góc phải) > Mã đọc live để dán vào.');
      if (j.error === 'ten-sai') return stopWith('error', `Tên TikTok @${name} chưa đúng. Sửa ở Menu > Cài đặt lại từ đầu.`);
      if (j.error === 'ma-sai') return stopWith('error', 'Mã đọc live không đúng hoặc đã bị xóa. Dán lại ở Menu > Mã đọc live.');
      if (j.error === 'khong-quyen') return stopWith('error', 'Gói Euler Stream của mã này chưa cho đọc live trên web. Báo anh Đông giúp em nhé.');
      console.error('[ma-live]', j.error, j.detail || ''); return retry('Dịch vụ đọc live đang bận.');
    }
    const q = new URLSearchParams({ uniqueId: name, jwtKey: j.token, 'features.schemaVersion': 'v3', 'features.bundleEvents': 'true' });
    const s = ws = new WebSocket((CFG.ws || 'wss://ws.eulerstream.com') + '?' + q);
    const ok = () => { if (live.status !== 'live') { cancel(waitJob); tries = 0; waited = 0; everLive = true; set('live', `Đang đọc comment @${name}`); } };
    waitJob = later(() => { if (mine() && ws === s && live.status !== 'live') { try { s.close(); } catch {} ended(0); } }, 40000);
    s.onmessage = e => {
      if (!mine() || ws !== s || typeof e.data !== 'string') return;
      let m; try { m = JSON.parse(e.data); } catch { return; }
      for (const x of m.messages || (Array.isArray(m) ? m : [m])) try { onEvent(x, ok); } catch (er) { console.error('[xử lý]', er); }
      if (Date.now() - lastFlush > 1000) flush();
    };
    let done = false;
    const ended = (code, why) => { if (done || !mine() || ws !== s) return; done = true; cancel(waitJob); ws = null; console.warn('[live] đóng', code, why || ''); closed(code); };
    s.onclose = e => ended(e.code, e.reason);
  }
  function closed(code) {
    const name = db.settings.username;
    if (code === 4005) return stopWith('ended', 'Buổi live đã kết thúc');
    if (code === 4404) { if (everLive && tries < 5) return retry('Chưa thấy live.'); if (everLive) return stopWith('ended', 'Buổi live đã tắt');
      // Chưa lên live: cứ để đó, 10 phút đầu xem lại mỗi 30 giây, sau đó mỗi phút (gói đọc live miễn phí có giới hạn lượt gọi mỗi ngày), chị lên live là tool tự vào (tối đa 3 giờ)
      waited = waited || Date.now(); if (Date.now() - waited > 3 * 3600e3) return stopWith('error', `Chờ lâu mà @${name} chưa live nên tool đã dừng. Lên live rồi bấm Thử lại nhé.`);
      set('waiting', `Chờ @${name} lên live`); cancel(retryJob); retryJob = later(() => wantConnected && dial(), Date.now() - waited < 10 * 60e3 ? 30000 : 60000); return; }
    if (code === 4400) return stopWith('error', `Tên TikTok @${name} chưa đúng. Kiểm tra lại trong Menu > Cài đặt lại từ đầu.`);
    if (code === 4403) return stopWith('error', 'Gói Euler Stream của mã này chưa cho đọc live trên web. Báo anh Đông giúp em nhé.');
    if (code === 4429) { if (tries < 4) tries = 3; return retry('Đang có quá nhiều kết nối.'); }
    if (!everLive && !waited && tries >= 4) return stopWith('error', `Chưa vào được phòng live @${name} (mã ${code}). Kiểm tra mạng và tên TikTok rồi bấm Thử lại.`);
    retry('Mất kết nối.');
  }
  // Tên trường khác nhau giữa các bản định dạng của TikTok nên nhận cả hai kiểu
  const ttUser = u => ({ uniqueId: u?.displayId || u?.uniqueId, nickname: u?.nickname, userId: u?.id || u?.userId });
  function onEvent(m, ok) {
    const d = m.data || {}, t = m.type || '';
    if (t === 'tiktok.connect' || t === 'roomInfo' || t.startsWith('Webcast')) ok();
    if (t === 'WebcastChatMessage') onChat({ user: ttUser(d.user), comment: d.content || d.comment || '', msgId: d.common?.msgId ? String(d.common.msgId) : undefined });
    else if (t === 'WebcastRoomUserSeqMessage') { live.viewers = Number(d.total ?? d.viewerCount) || live.viewers; emit('status', status()); }
    else if (t === 'WebcastLikeMessage') live.likes = Number(d.total ?? d.totalLikeCount) || live.likes;
    else if (t === 'WebcastSocialMessage' && d.user && /share/i.test(d.common?.displayText?.key || d.common?.displayText?.displayType || '')) onShare(ttUser(d.user));
    else if (t === 'room.status' && d.state === 'connected') ok();
  }

  // ---------- Tập thử ----------
  let simJob = null;
  const SU = [['thuha.mebi', 'Thu Hà Mẹ Bi'], ['vanpham88', 'Vân Phạm'], ['ngoctram_kids', 'Ngọc Trâm'], ['maianh.tran', 'Mai Anh'], ['linhdo.hp', 'Phương Linh'], ['huong_me_bo', 'Hương mẹ Bơ'], ['quynhanh.92', 'Quỳnh Anh'], ['thao.nguyen', 'Thảo Nguyễn']];
  const STX = ['chốt V01 size 100', 'lấy B02 màu nâu sz 80', 'K03 vàng 120 chốt nha c', 'đẹp quá', 'ib em giá K03 với ạ', 'chot v1 sz110 hồng', 'c ơi bé 3 tuổi mặc size nào ạ', 'lấy 2 bộ B02 size 90', 'shop ơi còn size 130 V01 ko', 'chốt k3 mint 100', '❤️❤️❤️', 'xin giá', 'đặt B02 be 73 cho bé sơ sinh', 'chốt K03 size 150'];
  function startSim() {
    if (amReader()) throw new Error('Đang đọc live thật. Bấm Dừng trước khi tập thử');
    clearSim(); newLive('sim'); live.viewers = 120; set('live', 'Đang tập'); emit('reset', {});
    let i = 0; const go = () => { const u = SU[Math.floor(Math.random() * SU.length)]; onChat({ user: { uniqueId: 'tap.' + u[0], nickname: u[1] }, comment: STX[i++ % STX.length] }); live.viewers += Math.round(Math.random() * 6 - 2); emit('status', status()); simJob = later(go, 1500); };
    simJob = later(go, 600);
  }

  // ---------- Nhịp chính ----------
  onTick = () => {
    const now = Date.now(); if (!mark || !ses) return;
    if (amReader() && now - lastBeat > 10000) { lastBeat = now; saveMeta({ viewers: live.viewers, likes: live.likes, status: live.status, lastLive: everLive ? { username: db.settings.username, at: now } : meta.lastLive }); store.set('ka_seen', [...seen].slice(-1500)); }
    if (dirty.size && now - lastFlush > (failSince ? 4000 : 1000)) flush();
    if (now - lastPull > (document.hidden && !amReader() ? 20000 : 4000)) pull();
    if (live.mode === 'xem' && now - remoteSeen > 45000) { live.mode = ''; set('idle', 'Máy đọc live đã tắt'); }
    if (failSince) warn();
    if (heard && now - heard.at > HEARD) { heard = null; emit('status', status()); }
  };
  // Giữ khóa để trình duyệt không cho thẻ này ngủ trong lúc live
  if (navigator.locks) navigator.locks.request('ka_awake_' + ME, () => new Promise(() => {})).catch(() => {});
  addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });

  // ---------- Các lệnh giao diện gọi ----------
  let loaded = null;
  async function state() {
    for (; ;) {
      await gate;
      try { await (loaded = loaded || first()); break; }
      catch (e) { loaded = null; if (e instanceof NeedLogin) { logoutLocal(); continue; } throw e instanceof TypeError ? new Error('không có mạng') : e; }
    }
    return { bank: { ok: null, msg: '' }, payments: db.payments, settings: db.settings, products: db.products, customers: Object.values(db.customers).map(withStats), orders: db.orders.slice(0, 4000), comments: live.comments, status: status(), liveId };
  }
  const groupAll = pc => db.orders.filter(o => o.payCode === pc && o.status !== 'huy');
  const R = {
    'GET /api/state': state,
    'POST /api/connect': b => connect(b.username).then(() => ({ ok: true })),
    'POST /api/simulate': () => { startSim(); return { ok: true }; },
    'POST /api/stop': () => { if (live.mode === 'sim') { cancel(simJob); simJob = null; live.mode = ''; set('idle', 'Đã dừng'); } else stopWith('idle', 'Đã dừng đọc comment'); return { ok: true }; },
    'POST /api/settings': b => { for (const k of Object.keys(DEF)) if (k in b) db.settings[k] = k === 'deposit' || k === 'ship' ? Number(String(b[k]).replace(/\D/g, '')) || 0 : k === 'username' ? cleanName(b[k]) : String(b[k]).trim(); touch('setting', 'main', db.settings); flush(); return { ok: true }; },
    'POST /api/nghe': b => { setEar(b.on); return { ok: true }; },
    'POST /api/pay': b => { if (!markPaid(b.payCode)) throw new Error('Không thấy đơn đang chờ'); return { ok: true }; },
    'POST /api/products': b => { db.products = b.products.filter(x => x.code).map(x => ({ code: normalize(x.code).toUpperCase().replace(/\s/g, ''), name: String(x.name || ''), price: Number(x.price) || 0, colors: [].concat(x.colors || []).map(String).filter(Boolean), sizes: [].concat(x.sizes || []).map(String).filter(Boolean), stock: null })); touch('product', 'all', { list: db.products }); emit('products', db.products); return { ok: true }; },
    'POST /api/parse': b => parseMany(b.text || ''),
    'POST /api/order': b => {
      const c = customer({ uniqueId: b.uniqueId || 'tay-' + Date.now(), nickname: b.nickname || b.name || 'Khách' });
      const o = createOrder(c, { product: b.product, size: b.size, color: b.color, qty: Number(b.qty) || 1, phone: b.phone }, b.comment || '', true);
      const cm = live.comments.find(x => x.id === b.commentId); if (cm) { cm.orderCode = o.code; touch('cmt', cm.id, cm); emit('comment', cm); }
      return o;
    }
  };
  async function api(url, body) {
    const p = url.split('?')[0], f = R[(body === undefined ? 'GET ' : 'POST ') + p]; let m;
    if (f) return copy(await f(body || {}));
    const b = body || {};
    if (m = p.match(/^\/api\/order\/([^/]+)$/)) {
      const o = db.orders.find(x => x.code === decodeURIComponent(m[1])); if (!o) throw new Error('Không thấy đơn');
      for (const k of ['product', 'size', 'color', 'qty', 'price', 'status', 'phone', 'note', 'paid', 'deposit']) if (k in b) o[k] = ['qty', 'price', 'paid', 'deposit'].includes(k) ? Number(b[k]) || 0 : String(b[k]);
      if ('product' in b) { const pr = db.products.find(x => x.code === o.product); o.name = pr ? pr.name : o.product; delete o.from; }
      o.missing = [!o.product && 'mẫu', !o.size && 'size'].filter(Boolean);
      const c = db.customers[o.uniqueId]; if (c) { if (b.phone && !c.phone) c.phone = b.phone; if (b.status === 'hoan') c.boom = true; touch('customer', c.uniqueId, c); emit('customer', withStats(c)); }
      touch('order', o.code, o); emit('order', o); return copy(o);
    }
    if (m = p.match(/^\/api\/group\/([^/]+)(\/deposit)?$/)) {
      const g = groupAll(decodeURIComponent(m[1])); if (!g.length) throw new Error('Không thấy đơn');
      g.forEach(o => {
        if (m[2]) o.deposit = Number(b.deposit) || 0;
        else {
          if (['cho', 'chot', 'goi', 'gui', 'xong', 'hoan', 'huy'].includes(b.status)) { o.status = b.status; o[b.status + 'At'] = Date.now(); }
          for (const k of ['zaloAt', 'remindAt']) if (k in b) o[k] = Number(b[k]) || 0;
          for (const k of ['tracking', 'gnote', 'carrier']) if (k in b) o[k] = String(b[k]).slice(0, 300);
        }
        touch('order', o.code, o); emit('order', o);
      });
      const c = db.customers[g[0].uniqueId]; if (c && b.status === 'hoan') { c.boom = true; touch('customer', c.uniqueId, c); emit('customer', withStats(c)); }
      return { ok: true };
    }
    if (m = p.match(/^\/api\/customer\/(.+)$/)) {
      const c = db.customers[decodeURIComponent(m[1])]; if (!c) throw new Error('Không thấy khách');
      for (const k of ['phone', 'name', 'addr', 'addrOld', 'note']) if (k in b) c[k] = String(b[k]);
      if ('boom' in b) c.boom = !!b.boom;
      touch('customer', c.uniqueId, c); emit('customer', withStats(c)); return copy(clean(c));
    }
    if (m = p.match(/^\/api\/payment\/(.+)\/assign$/)) return assignPay(decodeURIComponent(m[1]), b.payCode);
    throw new Error('Chức năng này chưa có trên bản web');
  }
  const VI = { cho: 'Chờ cọc', chot: 'Đã cọc, cần gửi hàng', gui: 'Đang giao', xong: 'Khách đã nhận', huy: 'Hủy', hoan: 'Hoàn (boom)' };
  function csv() {
    // Chặn ô bắt đầu bằng = + - @ để Excel không chạy như công thức (comment là do khách gõ)
    const cell = v => { let s = String(v ?? ''); if (/^[=+\-@\t]/.test(s)) s = "'" + s; return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    const head = ['Mã đơn', 'Mã CK', 'Giờ', 'TikTok', 'Tên TikTok', 'Tên khách', 'SĐT', 'Địa chỉ', 'Mã mẫu', 'Tên mẫu', 'Màu', 'Size', 'SL', 'Trạng thái', 'Mã vận đơn', 'Ghi chú', 'Comment gốc'];
    const L = db.orders.map(o => { const c = db.customers[o.uniqueId] || {}; return [o.code, o.payCode, new Date(o.time).toLocaleString('vi-VN'), o.uniqueId, o.nickname, c.name, o.phone || c.phone, c.addr, o.product, o.name, o.color, o.size, o.qty, VI[o.status] || o.status, o.tracking, o.gnote, o.comment]; });
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + [head, ...L].map(r => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv' })); a.download = 'don-kieu-anh-kids.csv'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  }
  document.addEventListener('click', e => { const a = e.target.closest('a[href^="/api/export.csv"]'); if (a) { e.preventDefault(); csv(); } }, true);

  return {
    api, money, listen(h) { Object.assign(H, h); },
    async hasKey() { return (await need(REST + 'rpc/live_key_ready', { method: 'POST', body: '{}' })).json(); },
    async setKey(k) { await need(REST + 'rpc/set_live_key', { method: 'POST', body: JSON.stringify({ k: String(k).trim() }) }); },
    async setPassword(p) { if (ses.exp - Date.now() < 60000) await refresh(); const r = await authCall('user', { password: p }, 'PUT', ses.access); if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Error(j.error_code === 'same_password' ? 'Mật khẩu mới đang trùng mật khẩu cũ' : j.error_code === 'weak_password' ? 'Mật khẩu ngắn hoặc dễ đoán quá' : 'Chưa đổi được, thử đăng xuất rồi đăng nhập lại'); } },
    async logout() { if (wantConnected) stopWith('idle', 'Đã dừng'); await flush(); if (dirty.size) throw new Error('Còn đơn chưa lưu do mạng yếu, chờ có mạng rồi đăng xuất'); await authCall('logout?scope=local', {}, 'POST', ses.access).catch(() => {}); for (const k of ['ka_ses', 'ka_dirty', 'ka_seen', 'ka_nghe']) store.set(k, null); location.reload(); },
    _t: { flush, pull, dirty, db }
  };
})();
