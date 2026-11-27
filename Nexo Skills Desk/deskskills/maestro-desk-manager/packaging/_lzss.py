"""Compressor/descompressor LZSS compativel com o decoder embutido no Maestro 8238.

Formato (do decoder oficial):
- stream de tokens agrupados em blocos de 8, precedidos por 1 byte de flags (LSB-first).
- flag bit=1 -> match de 2 bytes: a,b ; distance=((a<<4)|(b>>4))+1 ; length=(b&15)+3
- flag bit=0 -> literal: 1 byte
Portanto: distance em 1..4096 (12 bits), length em 3..18 (4 bits).
"""

def decode_template(encoded_b64):
    import base64
    data = base64.b64decode(encoded_b64)
    out = bytearray(); i = 0
    while i < len(data):
        flags = data[i]; i += 1
        for bit in range(8):
            if i >= len(data): break
            if flags & (1 << bit):
                a, b = data[i], data[i+1]; i += 2
                distance = ((a << 4) | (b >> 4)) + 1
                length = (b & 15) + 3
                for _ in range(length): out.append(out[-distance])
            else:
                out.append(data[i]); i += 1
    return out.decode("utf-8")

MAX_DIST = 4096
MIN_MATCH = 3
MAX_MATCH = 18

def compress(text):
    import base64
    data = text.encode("utf-8")
    n = len(data)
    out = bytearray()
    tokens = []  # (is_match, ...)
    i = 0
    # janela: usa dict de trigrama -> lista de posicoes para achar matches rapido
    from collections import defaultdict
    table = defaultdict(list)
    while i < n:
        best_len = 0; best_dist = 0
        if i + MIN_MATCH <= n:
            key = data[i:i+3]
            cands = table.get(bytes(key), [])
            # procura do mais recente pro mais antigo, dentro da janela
            for pos in reversed(cands):
                dist = i - pos
                if dist > MAX_DIST: break
                l = 0
                maxl = min(MAX_MATCH, n - i)
                while l < maxl and data[pos + l] == data[i + l]:
                    l += 1
                if l > best_len:
                    best_len = l; best_dist = dist
                    if l == MAX_MATCH: break
        if best_len >= MIN_MATCH:
            tokens.append((True, best_dist, best_len))
            # indexa as posicoes cobertas
            end = i + best_len
            while i < end:
                if i + 3 <= n:
                    table[bytes(data[i:i+3])].append(i)
                i += 1
        else:
            tokens.append((False, data[i]))
            if i + 3 <= n:
                table[bytes(data[i:i+3])].append(i)
            i += 1
    # emite com flags a cada 8 tokens
    j = 0
    while j < len(tokens):
        group = tokens[j:j+8]
        flags = 0
        for bit, tk in enumerate(group):
            if tk[0]:
                flags |= (1 << bit)
        out.append(flags)
        for tk in group:
            if tk[0]:
                _, dist, length = tk
                d = dist - 1
                a = (d >> 4) & 0xFF
                b = ((d & 0xF) << 4) | ((length - 3) & 0xF)
                out.append(a); out.append(b)
            else:
                out.append(tk[1])
        j += 8
    return base64.b64encode(bytes(out)).decode()

if __name__ == "__main__":
    import glob, json
    path = sorted(glob.glob("backups/fase-proxima-*/maestro-8238.json"))[-1]
    d = json.load(open(path, encoding="utf-8"))
    fluxo = json.loads(d["TMaestro"]["Fluxo"])
    consts = {c["key"]: c.get("value","") for c in fluxo.get("constants", [])}
    orig_b64 = consts["CST_FORM_TEMPLATE_LZSS"]
    html = decode_template(orig_b64)
    # round-trip: comprimir o html e conferir que descomprime igual
    re_b64 = compress(html)
    html2 = decode_template(re_b64)
    ok = (html == html2)
    open("_lzss_check.txt","w",encoding="utf-8").write(
        "ROUNDTRIP_OK %s\nHTML_LEN %d\nORIG_B64_LEN %d\nRE_B64_LEN %d\n" % (ok, len(html), len(orig_b64), len(re_b64)))
    print("ROUNDTRIP_OK", ok)
