import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/fase-proxima-*/maestro-8495.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
out = []
for nome in ["BEGIN_init", "IF_Existe_Tipo_de_Acao", "TRUE_Existe_Tipo_de_Acao", "FALSE_Existe_Tipo_de_Acao", "PARSE_Authorization"]:
    b = next((x for x in f["config"] if x["name"] == nome), None)
    out.append("===== %s =====" % nome)
    if b:
        for k, v in b.items():
            if k == "name": continue
            s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            out.append("  [%s] %s" % (k, s[:900]))
    out.append("")
out.append("TREE (len=%d):" % len(f["tree"]))
out.append(f["tree"][:1600])
open("_r8495.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
