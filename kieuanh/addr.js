// Đổi địa chỉ cũ (63 tỉnh, có quận/huyện) sang địa chỉ mới sau sáp nhập 2025 (34 tỉnh, bỏ cấp huyện).
// Dữ liệu: addr-data.js (globalThis.ADDR_DATA). Chạy cả trong trình duyệt lẫn Node.
(function (G) {
  const D = () => G.ADDR_DATA;
  // Chuẩn hóa: bỏ dấu, chữ thường, bỏ khoảng trắng; giữ dấu phẩy. Giữ map vị trí về chuỗi gốc.
  function norm(s, keepAccent) {
    s = String(s || '').normalize('NFC');
    let k = '', map = [];
    for (let i = 0; i < s.length; i++) {
      let ch = s[i].toLowerCase();
      if (!keepAccent) ch = ch.replace('đ', 'd').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      if (/[,;\n]/.test(ch)) ch = ',';
      for (const c of ch) if (c === ',' || /[\p{L}\p{N}]/u.test(c)) { k += c; map.push(i); }
    }
    return { k, map };
  }
  // Tìm từ khóa xuất hiện cuối cùng (bên phải nhất), ưu tiên từ khóa dài
  function lastHit(key, list, short) {
    let best = null;
    for (const [kw, val] of list) {
      if (!kw) continue;
      let from = key.length, at;
      while ((at = key.lastIndexOf(kw, from)) >= 0) {
        const end = at + kw.length;
        const ok = !short || kw.length > 3 || end === key.length || key[end] === ',';
        if (ok) {
          if (!best || end > best.end || (end === best.end && kw.length > best.kw.length)) best = { at, end, kw, val };
          break;
        }
        from = at - 1; if (from < 0) break;
      }
    }
    return best;
  }
  const cut = (o, h) => (o.k = o.k.slice(0, h.at) + ','.repeat(h.end - h.at) + o.k.slice(h.end), o);
  const TYPED = /^(phuong|xa|thitran|ward|p\d|f\d|phường|xã|thịtrấn)/;
  let cache;
  function idx() {
    if (cache) return cache;
    const A = D(); if (!A) return null;
    const prov = [], provNew = [];
    const more = { thanhphohochiminh: ['saigon', 'sg', 'tphcm', 'hochiminhcity'], thanhphohanoi: ['tphn'] };
    const pk = p => p[1][0];
    A.P.forEach((p, i) => p[1].concat(more[pk(p)] || []).forEach(kw => prov.push([kw, i])));
    A.NP.forEach((p, i) => p[1].concat(more[pk(p)] || []).forEach(kw => provNew.push([kw, i])));
    const nwBy = A.NP.map(() => []);
    A.NW.forEach((w, i) => w[2].forEach(kw => nwBy[w[1]].push([kw, i, w[3]])));
    const dist = A.P.map(p => { const l = []; p[3].forEach((d, j) => d[1].forEach(kw => l.push([kw, j]))); return l; });
    const uniq = {}; A.P.forEach((p, i) => p[3].forEach(d => d[1].forEach(kw => { if (kw.length >= 6) (uniq[kw] = uniq[kw] || []).push(i); })));
    const uDist = Object.entries(uniq).filter(([, v]) => v.length === 1).map(([k, v]) => [k, v[0]]);
    return cache = { A, prov, provNew, nwBy, dist, uDist };
  }
  function streetFrom(orig, map, at) {
    if (at == null || at <= 0) return '';
    let s = orig.slice(0, map[at]);
    s = s.replace(/[\s,.;:\-–]*(phường|phuong|xã|xa|thị trấn|thi tran|tt|p|x|f)[\s.]*$/i, '');
    return s.replace(/^[\s,.;:\-–]+|[\s,.;:\-–]+$/g, '');
  }
  const join = (...a) => a.filter(Boolean).join(', ');
  // Trả về {ok, kind:'cu'|'moi', addr (địa chỉ mới đầy đủ), street, ward, province, old:{ward,district,province}}
  function convert(text) {
    const X = idx(); const orig = String(text || '').normalize('NFC').trim();
    if (!X || !orig) return { ok: false, addr: orig };
    const { A } = X;
    const base = norm(orig), acc = norm(orig, true);
    // 1) Thử đọc theo địa chỉ CŨ: tỉnh > quận/huyện > phường/xã
    let o = { k: base.k }, pi = -1, oldDist = '';
    let hp = lastHit(o.k, X.prov, true);
    if (hp) { pi = hp.val; cut(o, hp); }
    else { const hd = lastHit(o.k, X.uDist); if (hd) pi = hd.val; }
    if (pi >= 0) {
      const P = A.P[pi];
      const hd = lastHit(o.k, X.dist[pi]);
      if (hd) {
        const Dd = P[3][hd.val]; cut(o, hd);
        const wl = []; Dd[2].forEach(w => w[0].forEach(kw => wl.push([kw, w])));
        const plain = wl.filter(x => !x[1][2]), accl = wl.filter(x => x[1][2]);
        const okAcc = { k: acc.k.slice(0, hd.at) };
        let hw = lastHit(o.k.slice(0, hd.at), plain); const ha = accl.length ? lastHit(okAcc.k, accl) : null;
        if (ha && (!hw || ha.end >= hw.end)) hw = ha;
        // "88 Lê Lợi" là tên đường, không phải phường Lê Lợi
        if (hw && !TYPED.test(hw.kw) && /\d/.test(o.k[hw.at - 1] || '')) hw = null;
        if (hw && hw.val[1] >= 0) {
          const nw = A.NW[hw.val[1]], np = A.NP[nw[1]];
          const street = streetFrom(orig, base.map, hw.at);
          // Xã cũ bị tách sang nhiều xã mới: không tự chọn, đưa danh sách để hỏi khách
          if (hw.val[4]) return { ok: false, kind: 'tach', addr: orig, why: hw.val[3] + ' cũ đã tách ra nhiều nơi', alts: hw.val[4].map(i => join(street, A.NW[i][0], A.NP[A.NW[i][1]][0])), old: { ward: hw.val[3], district: Dd[0], province: P[0] } };
          return { ok: true, kind: 'cu', street, ward: nw[0], province: np[0], addr: join(street, nw[0], np[0]), old: { ward: hw.val[3], district: Dd[0], province: P[0] } };
        }
        if (Dd[3] >= 0) { // huyện đảo không có xã
          const nw = A.NW[Dd[3]], np = A.NP[nw[1]]; const street = streetFrom(orig, base.map, hd.at);
          return { ok: true, kind: 'cu', street, ward: nw[0], province: np[0], addr: join(street, nw[0], np[0]), old: { district: Dd[0], province: P[0] } };
        }
        // Có quận/huyện cũ mà không thấy phường/xã: không đoán bừa
        if (/^(quan|huyen|thixa|thanhpho|district|q\d)/.test(hd.kw)) return { ok: false, addr: orig, why: 'Chưa rõ phường/xã (' + Dd[0] + ')' };
        oldDist = Dd[0];
      }
    }
    // 2) Thử đọc theo địa chỉ MỚI: tỉnh mới (hoặc tỉnh cũ đã gộp) > phường/xã mới
    o = { k: base.k }; let npi = -1;
    const hn = lastHit(o.k, X.provNew, true);
    if (hn) { npi = hn.val; cut(o, hn); }
    else if (hp) { npi = A.P[hp.val][2]; }
    if (npi >= 0) {
      const lim = hn ? hn.at : (hp ? hp.at : o.k.length);
      const L = X.nwBy[npi];
      let hw = lastHit(o.k.slice(0, lim), L.filter(x => !x[2]).map(x => [x[0], x[1]]));
      const ha = lastHit(acc.k.slice(0, lim), L.filter(x => x[2]).map(x => [x[0], x[1]]));
      if (ha && (!hw || ha.end >= hw.end)) hw = ha;
      if (hw) {
        const nw = A.NW[hw.val], np = A.NP[npi]; const street = streetFrom(orig, base.map, hw.at);
        if (!TYPED.test(hw.kw) && /\d/.test(o.k[hw.at - 1] || '')) return { ok: false, addr: orig, why: 'Chưa rõ phường/xã' };
        // Có tên quận/huyện cũ mà không ghi phường: chỉ là đoán, cần hỏi lại khách
        if (oldDist && !TYPED.test(hw.kw)) return { ok: false, addr: orig, guess: join(street, nw[0], np[0]), why: 'Chưa rõ phường/xã (' + oldDist + ')' };
        return { ok: true, kind: 'moi', street, ward: nw[0], province: np[0], addr: join(street, nw[0], np[0]) };
      }
    }
    return { ok: false, addr: orig, why: oldDist ? 'Chưa rõ phường/xã (' + oldDist + ')' : 'Không đọc được tỉnh, phường/xã' };
  }
  G.KAAddr = { convert };
  if (typeof module !== 'undefined') module.exports = G.KAAddr;
})(typeof window !== 'undefined' ? window : globalThis);
