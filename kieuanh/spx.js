// Xuất file Excel (.xlsx) để tải lên SPX "tạo đơn hàng loạt". Chạy trong trình duyệt, không cần thư viện ngoài.
// - Có file mẫu của SPX: tool đọc dòng tiêu đề, điền đúng cột theo tên cột.
// - Chưa có file mẫu: dùng bộ cột mặc định.
(function (G) {
  const flat = s => String(s || '').toLowerCase().replace(/đ/g, 'd').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  // Thứ tự quan trọng: luật cụ thể đứng trước
  const RULES = [
    ['', /\b(nguoi gui|ma van don|tracking)\b/],
    ['stt', /^(stt|so thu tu|no)$/],
    ['ref', /\b(ma don|ma tham chieu|ma don hang rieng|ma khach hang|reference|order id|ma noi bo)\b/],
    ['phone', /\b(so dien thoai|sdt|dien thoai|phone|so dt)\b/],
    ['addr', /\b(dia chi|address)\b/],
    ['ward', /\b(phuong|xa|ward)\b/],
    ['district', /\b(quan|huyen|district)\b/],
    ['province', /\b(tinh|thanh pho|province|city)\b/],
    ['name', /\b(ten nguoi nhan|nguoi nhan|ho ten|ho va ten|receiver|recipient|ten khach)\b/],
    ['qty', /\b(so luong|quantity|sl)\b/],
    ['weight', /\b(khoi luong|trong luong|can nang|weight)\b/],
    ['cod', /\b(thu ho|cod|tien thu)\b/],
    ['value', /\b(gia tri|khai gia|value|bao hiem)\b/],
    ['items', /\b(ten san pham|san pham|hang hoa|noi dung|ten hang|product|item)\b/],
    ['note', /\b(ghi chu|luu y|note|yeu cau)\b/],
    ['length', /\b(dai|length)\b/], ['width', /\b(rong|width)\b/], ['height', /\b(cao|height)\b/],
  ];
  const fieldOf = h => { const f = flat(h); if (!f) return ''; for (const [k, re] of RULES) if (re.test(f)) return k; return ''; };
  const DEFAULT_HEAD = ['Mã đơn hàng riêng', 'Tên người nhận', 'Số điện thoại', 'Địa chỉ', 'Phường/Xã', 'Tỉnh/Thành phố', 'Tên sản phẩm', 'Số lượng', 'Khối lượng (gram)', 'Tiền thu hộ (COD)', 'Ghi chú'];

  // ---------- đọc file .xlsx mẫu ----------
  async function inflate(bytes) {
    const ds = new DecompressionStream('deflate-raw');
    const out = await new Response(new Blob([bytes]).stream().pipeThrough(ds)).arrayBuffer();
    return new Uint8Array(out);
  }
  async function unzip(buf) {
    const u = new Uint8Array(buf), dv = new DataView(u.buffer, u.byteOffset, u.byteLength), files = {};
    let e = u.length - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) throw new Error('Không phải file Excel .xlsx');
    let p = dv.getUint32(e + 16, true); const n = dv.getUint16(e + 10, true);
    for (let i = 0; i < n; i++) {
      const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true), nl = dv.getUint16(p + 28, true), xl = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), off = dv.getUint32(p + 42, true);
      const name = new TextDecoder().decode(u.subarray(p + 46, p + 46 + nl));
      const lnl = dv.getUint16(off + 26, true), lxl = dv.getUint16(off + 28, true), data = u.subarray(off + 30 + lnl + lxl, off + 30 + lnl + lxl + csize);
      files[name] = { method, data }; p += 46 + nl + xl + cl;
    }
    return async name => { const f = files[name]; if (!f) return null; const b = f.method === 0 ? f.data : await inflate(f.data); return new TextDecoder().decode(b); };
  }
  const xmlText = s => s.replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
  const colIdx = ref => { let n = 0; for (const ch of ref.replace(/\d/g, '')) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  async function readTemplate(buf) {
    const get = await unzip(buf);
    const ss = []; const sx = await get('xl/sharedStrings.xml');
    if (sx) for (const m of sx.matchAll(/<si>([\s\S]*?)<\/si>/g)) ss.push(xmlText(m[1].replace(/<rPh[\s\S]*?<\/rPh>/g, '')));
    let sheet = 'xl/worksheets/sheet1.xml';
    const wb = await get('xl/workbook.xml'), rel = await get('xl/_rels/workbook.xml.rels');
    if (wb && rel) { const rid = (wb.match(/<sheet [^>]*r:id="([^"]+)"/) || [])[1]; const t = rid && (rel.match(new RegExp('<Relationship [^>]*Id="' + rid + '"[^>]*Target="([^"]+)"')) || rel.match(new RegExp('<Relationship [^>]*Target="([^"]+)"[^>]*Id="' + rid + '"')) || [])[1]; if (t) sheet = 'xl/' + t.replace(/^\/?xl\//, '').replace(/^\//, ''); }
    const sh = await get(sheet); if (!sh) throw new Error('Không đọc được trang đầu của file');
    const rows = [];
    for (const r of sh.matchAll(/<row\b([^>]*)>([\s\S]*?)<\/row>/g)) {
      const ri = (+((r[1].match(/\br="(\d+)"/) || [])[1]) || rows.length + 1) - 1; if (ri > 15) break; const row = [];
      for (const c of r[2].matchAll(/<c ([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
        const ref = (c[1].match(/r="([A-Z]+\d+)"/) || [])[1]; const t = (c[1].match(/t="(\w+)"/) || [])[1]; const body = c[2] || '';
        let v = ''; if (t === 's') v = ss[+xmlText((body.match(/<v>([\s\S]*?)<\/v>/) || [, ''])[1])] || ''; else if (t === 'inlineStr') v = xmlText(body); else v = xmlText((body.match(/<v>([\s\S]*?)<\/v>/) || [, ''])[1]);
        row[ref ? colIdx(ref) : row.length] = v;
      }
      rows[ri] = Array.from(row, x => x || '');
    }
    // Dòng tiêu đề = dòng có nhiều cột nhận ra được nhất
    let best = -1, score = 0;
    rows.forEach((r, i) => { if (!r) return; const s = new Set(r.map(fieldOf).filter(Boolean)).size; if (s > score) { score = s; best = i; } });
    if (best < 0 || score < 3) throw new Error('Không thấy dòng tiêu đề (tên người nhận, SĐT, địa chỉ...) trong file');
    const above = []; for (let i = 0; i <= best; i++) above.push(rows[i] || []);
    return { above, headers: rows[best], fields: rows[best].map(fieldOf), name: '' };
  }

  // ---------- ghi file .xlsx ----------
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = b => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  function zip(entries) { // không nén (stored), Excel mở bình thường
    const enc = new TextEncoder(), parts = [], cen = []; let off = 0;
    for (const [name, text] of entries) {
      const nb = enc.encode(name), db = enc.encode(text), crc = crc32(db);
      const h = new DataView(new ArrayBuffer(30)); h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint32(14, crc, true); h.setUint32(18, db.length, true); h.setUint32(22, db.length, true); h.setUint16(26, nb.length, true);
      parts.push(new Uint8Array(h.buffer), nb, db);
      const c = new DataView(new ArrayBuffer(46)); c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint32(16, crc, true); c.setUint32(20, db.length, true); c.setUint32(24, db.length, true); c.setUint16(28, nb.length, true); c.setUint32(42, off, true);
      cen.push(new Uint8Array(c.buffer), nb); off += 30 + nb.length + db.length;
    }
    const cl = cen.reduce((a, b) => a + b.length, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, entries.length, true); e.setUint16(10, entries.length, true); e.setUint32(12, cl, true); e.setUint32(16, off, true);
    return new Blob([...parts, ...cen, new Uint8Array(e.buffer)], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
  }
  const X = s => String(s ?? '').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const colName = i => { let s = ''; i++; while (i) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = (i - m - 1) / 26; } return s; };
  function xlsx(rows, boldRows) {
    const sheet = rows.map((r, ri) => `<row r="${ri + 1}">${r.map((v, ci) => v === '' || v == null ? '' : typeof v === 'number' ? `<c r="${colName(ci)}${ri + 1}"${boldRows.has(ri) ? ' s="1"' : ''}><v>${v}</v></c>` : `<c r="${colName(ci)}${ri + 1}" t="inlineStr"${boldRows.has(ri) ? ' s="1"' : ''}><is><t xml:space="preserve">${X(v)}</t></is></c>`).join('')}</row>`).join('');
    const w = Math.max(...rows.map(r => r.length), 1);
    const cols = '<cols>' + Array.from({ length: w }, (_, i) => `<col min="${i + 1}" max="${i + 1}" width="${i < 1 ? 16 : 24}" customWidth="1"/>`).join('') + '</cols>';
    return zip([
      ['[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'],
      ['_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
      ['xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Don hang" sheetId="1" r:id="rId1"/></sheets></workbook>'],
      ['xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'],
      ['xl/styles.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>'],
      ['xl/worksheets/sheet1.xml', `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">${cols}<sheetData>${sheet}</sheetData></worksheet>`],
    ]);
  }
  // orders: [{ref,name,phone,addr,street,ward,district,province,items,qty,weight,cod,value,note}]
  function build(orders, tpl) {
    const t = tpl && tpl.headers ? tpl : { above: [DEFAULT_HEAD], headers: DEFAULT_HEAD, fields: DEFAULT_HEAD.map(fieldOf) };
    const hasWard = t.fields.includes('ward'), hasProv = t.fields.includes('province');
    // Mẫu còn cột Quận/Huyện (kiểu địa chỉ cũ 3 cấp): điền theo địa chỉ cũ nếu có
    const old3 = t.fields.includes('district');
    const rows = t.above.map(r => r.slice());
    orders.forEach((o, i) => rows.push(t.fields.map(f => {
      if (f === 'stt') return i + 1;
      if (old3 && o.oldDistrict && (f === 'ward' || f === 'district' || f === 'province')) return { ward: o.oldWard, district: o.oldDistrict, province: o.oldProvince }[f] || '';
      if (f === 'addr') return hasWard || hasProv ? (o.street || o.addr) : o.addr;
      if (f === 'qty' || f === 'weight') return Number(o[f]) || '';
      return o[f] ?? '';
    })));
    return xlsx(rows, new Set([t.above.length - 1]));
  }
  G.KASpx = { readTemplate, build, fieldOf, DEFAULT_HEAD };
})(typeof window !== 'undefined' ? window : globalThis);
