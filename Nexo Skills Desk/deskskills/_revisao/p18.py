import json, base64, re
f = json.load(open("live/8238.json", encoding="utf-8"))
cs = {c["key"]: c["value"] for c in f.get("constants", [])}
print(sorted(cs.keys()))
def dec(encoded):
    data = base64.b64decode(encoded); out = bytearray(); i = 0
    while i < len(data):
        flags = data[i]; i += 1
        for bit in range(8):
            if i >= len(data): break
            if flags & (1 << bit):
                a, b = data[i], data[i+1]; i += 2; distance = ((a << 4) | (b >> 4)) + 1; length = (b & 15) + 3
                for _ in range(length): out.append(out[-distance])
            else:
                out.append(data[i]); i += 1
    return out.decode("utf-8")
tpl = dec(cs["CST_FORM_TEMPLATE_LZSS"])
open("live/8238_form_template.html", "w", encoding="utf-8").write(tpl)
print(len(tpl))
for m in re.finditer(r"(?i)mia", tpl):
    print(m.start(), tpl[max(0, m.start()-60): m.start()+80].replace("\n", " "))
    break
print(len(re.findall(r"(?i)\bmia\b", tpl)))
print("CST_VALIDADOR_URL" in cs, cs.get("CST_VALIDADOR_URL", "")[:40])
