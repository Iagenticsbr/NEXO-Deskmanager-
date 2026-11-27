import json, glob, re
f = json.loads(json.load(open(sorted(glob.glob("backups/*/maestro-8195.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
blob = json.dumps(f, ensure_ascii=False)
out = []
for m in re.finditer(r"8495", blob):
    s = m.start()
    out.append(blob[max(0, s-120):s+120])
    out.append("")
# tambem procurar como o front resolve a URL dos backends (constantes, tokens)
out.append("=== referencias a webhook/lambda/token no 8195 ===")
for kw in ["lambda-url", "webhook", "8495", "BACKEND", "url_operacoes", "op_url", "URL_OP"]:
    i = blob.find(kw)
    if i >= 0:
        out.append("[%s] %s" % (kw, blob[max(0, i-60):i+100]))
open("_8195_calls.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out[:20]))
