import sys, json, os
from dm_deploy import pull

for chave in ("8495", "8195"):
    d, fluxo, token = pull(chave)
    outdir = "b2_live"
    os.makedirs(outdir, exist_ok=True)
    json.dump(fluxo, open(os.path.join(outdir, "%s_fluxo.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
    print("=== %s === tree paths: %d" % (chave, len(fluxo["tree"].split(";"))))
    for b in fluxo["config"]:
        nm = b["name"]
        body = b.get("jsonata", "")
        open(os.path.join(outdir, "%s__%s.txt" % (chave, nm)), "w", encoding="utf-8").write(body)
        print("  %-34s %6d" % (nm, len(body)))
    print("  CONSTANTS:", [c["key"] for c in fluxo.get("constants", [])])
    print("  TREE:", fluxo["tree"][:1500])
