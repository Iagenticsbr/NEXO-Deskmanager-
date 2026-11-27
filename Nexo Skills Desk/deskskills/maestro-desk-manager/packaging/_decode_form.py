import json, glob, base64, re

path = sorted(glob.glob("backups/fase-proxima-*/maestro-8238.json"))[-1]
d = json.load(open(path, encoding="utf-8"))
fluxo = json.loads(d["TMaestro"]["Fluxo"])
consts = {c["key"]: c.get("value","") for c in fluxo.get("constants", [])}
enc = consts.get("CST_FORM_TEMPLATE_LZSS","")

def decode_template(encoded):
    data = base64.b64decode(encoded)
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

html = decode_template(enc)
open("_form_template.html","w",encoding="utf-8").write(html)
print("TEMPLATE_LEN", len(html))

hits=[]
for term in ["Resquisi","Requisi","sucesso","criad","atualizad","aprovad","reprovad","toast","banner","message","msg(","Solicita"]:
    idxs = [m.start() for m in re.finditer(re.escape(term), html)]
    for i in idxs[:6]:
        hits.append("%-12s | ...%s..." % (term, html[max(0,i-45):i+70].replace("\n"," ")))
open("_form_hits.txt","w",encoding="utf-8").write("\n".join(hits) if hits else "NENHUM")
print("hits", len(hits))
