import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/fase-proxima-*/maestro-8495.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
out = []
for nome in ["PARSE_Mapa", "PARSE_EnviarNegociacao", "PARSE_FUP"]:
    b = next(x for x in f["config"] if x["name"] == nome)
    src = b["jsonata"]
    ci = src.find("_cfg(H)")
    out.append("=== %s ===" % nome)
    out.append("[inicio ate _cfg(H)]:")
    out.append(src[:ci + 20])
    out.append("")
open("_blk_ini.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
