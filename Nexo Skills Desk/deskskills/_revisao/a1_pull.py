"""A1: pull live 8238 and 8784, dump PARSE_App source + block/const names."""
import json, os
from dm_deploy import pull

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "a1_live")
os.makedirs(OUT, exist_ok=True)

for chave in ("8238", "8784"):
    d, fluxo, token = pull(chave)
    json.dump(fluxo, open(os.path.join(OUT, "%s.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
    blocos = [b["name"] for b in fluxo["config"]]
    consts = [c["key"] for c in fluxo["constants"]]
    open(os.path.join(OUT, "%s_blocos.txt" % chave, ), "w", encoding="utf-8").write(
        "BLOCOS:\n" + "\n".join(blocos) + "\n\nCONSTS:\n" + "\n".join(consts))
    print(chave, "blocos=", len(blocos), "consts=", len(consts))
    for b in fluxo["config"]:
        if b["name"] in ("PARSE_App", "PARSE_Page_Html"):
            open(os.path.join(OUT, "%s__%s.txt" % (chave, b["name"])), "w", encoding="utf-8").write(b["jsonata"])
            print("  dumped", b["name"], len(b["jsonata"]), "bytes")
print("DONE")
