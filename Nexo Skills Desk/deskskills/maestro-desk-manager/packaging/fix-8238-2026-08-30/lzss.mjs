// LZSS codec compatível com decode_template() do Maestro 8238 (PARSE_App / PARSE_MiniApp).
// Formato: [1 byte de flags][até 8 tokens]; bit b (LSB primeiro) setado => match de 2 bytes, senão literal de 1 byte.
// match: distance = ((a<<4)|(b>>4))+1  (1..4096) ; length = (b&15)+3  (3..18) ; cópia byte-a-byte de out[-distance] (permite overlap/RLE).

export function decode(b64) {
  const data = Buffer.from(b64, 'base64');
  const out = [];
  let i = 0;
  while (i < data.length) {
    const flags = data[i]; i++;
    for (let bit = 0; bit < 8; bit++) {
      if (i >= data.length) break;
      if (flags & (1 << bit)) {
        const a = data[i], b = data[i + 1]; i += 2;
        const distance = ((a << 4) | (b >> 4)) + 1;
        const length = (b & 15) + 3;
        for (let k = 0; k < length; k++) out.push(out[out.length - distance]);
      } else {
        out.push(data[i]); i++;
      }
    }
  }
  return Buffer.from(out).toString('utf8');
}

export function encode(str) {
  const data = Buffer.from(str, 'utf8');
  const n = data.length;
  const MAXD = 4096, MINM = 3, MAXM = 18, MAX_CHAIN = 1024;
  const head = new Map();        // hash(3 bytes) -> última posição
  const prev = new Int32Array(n).fill(-1);
  const hash = (p) => (p + 2 < n) ? ((data[p] << 16) | (data[p + 1] << 8) | data[p + 2]) : -1;
  const insert = (p) => { const h = hash(p); if (h < 0) return; prev[p] = head.has(h) ? head.get(h) : -1; head.set(h, p); };

  const tokens = [];
  let pos = 0;
  while (pos < n) {
    let bestLen = 0, bestDist = 0;
    const h = hash(pos);
    if (h >= 0 && head.has(h)) {
      let cand = head.get(h);
      let chain = 0;
      const maxLen = Math.min(MAXM, n - pos);
      while (cand >= 0 && chain < MAX_CHAIN) {
        const d = pos - cand;
        if (d > MAXD) break;
        if (d >= 1) {
          let l = 0;
          while (l < maxLen && data[cand + l] === data[pos + l]) l++;
          if (l > bestLen) { bestLen = l; bestDist = d; if (l === maxLen) break; }
        }
        cand = prev[cand];
        chain++;
      }
    }
    if (bestLen >= MINM) {
      tokens.push({ match: true, dist: bestDist, len: bestLen });
      const end = pos + bestLen;
      while (pos < end) { insert(pos); pos++; }
    } else {
      tokens.push({ match: false, byte: data[pos] });
      insert(pos); pos++;
    }
  }

  const out = [];
  for (let g = 0; g < tokens.length; g += 8) {
    const group = tokens.slice(g, g + 8);
    let flags = 0;
    group.forEach((t, j) => { if (t.match) flags |= (1 << j); });
    out.push(flags);
    for (const t of group) {
      if (t.match) {
        const dm1 = t.dist - 1;
        out.push((dm1 >> 4) & 0xFF);
        out.push(((dm1 & 15) << 4) | ((t.len - 3) & 15));
      } else {
        out.push(t.byte);
      }
    }
  }
  return Buffer.from(out).toString('base64');
}
