import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/fase-proxima-*/maestro-8451.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
src = next(x for x in f["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")["jsonata"]
out = []
for kw in ["TablesMaestro8", "prazo_resposta", "chave_rfq", "chaveRFQ", "TablesMaestro4", "smtp_servidor", "cfg"]:
    i = src.find(kw)
    if i >= 0:
        out.append("--- %s @ %d ---" % (kw, i))
        out.append(src[max(0, i-150):i+220])
        out.append("")
open("_8451_trechos.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
