import sys, os, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

OUT = r"C:\Users\Bueno\Documents\deskskills\_revisao\a2_live"
os.makedirs(OUT, exist_ok=True)

tok = None
for chave in ("8784", "8162", "8238"):
    d, fluxo, tok = dd.pull(chave, tok)
    names = [b["name"] for b in fluxo["config"]]
    # dump block names + tree
    open(os.path.join(OUT, "%s_blocks.txt" % chave), "w", encoding="utf-8").write(
        "TREE:\n" + fluxo.get("tree", "") + "\n\nBLOCKS:\n" + "\n".join(names) +
        "\n\nCONSTANTS:\n" + "\n".join(c.get("key","") for c in fluxo.get("constants", []))
    )
    # dump each block jsonata to file
    bd = os.path.join(OUT, chave)
    os.makedirs(bd, exist_ok=True)
    for b in fluxo["config"]:
        nm = b["name"].replace("/", "_")
        txt = b.get("jsonata", "")
        if txt:
            open(os.path.join(bd, nm + ".txt"), "w", encoding="utf-8").write(txt)
    print(chave, "blocks:", len(names))
print("DONE")
