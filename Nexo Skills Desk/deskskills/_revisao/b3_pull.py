import sys, json, os
from dm_deploy import pull

for chave in ("8495", "8784", "8195", "8451"):
    d, fluxo, token = pull(chave)
    outdir = "b3_live"
    os.makedirs(outdir, exist_ok=True)
    json.dump(fluxo, open(os.path.join(outdir, "%s_fluxo.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
    print("=== %s === tree paths: %d  blocos: %d" % (chave, len(fluxo["tree"].split(";")), len(fluxo["config"])))
    for b in fluxo["config"]:
        nm = b["name"]
        body = b.get("jsonata", b.get("statement", ""))
        open(os.path.join(outdir, "%s__%s.txt" % (chave, nm)), "w", encoding="utf-8").write(body)
    print("  CONSTANTS:", [c["key"] for c in fluxo.get("constants", [])])
