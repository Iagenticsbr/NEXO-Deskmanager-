import json, os, sys
D = r"C:\Users\Bueno\Documents\deskskills\_revisao\r20_inv"
for n in sys.argv[1:]:
    t = json.load(open(os.path.join(D, "table_%06d.json" % int(n)), encoding="utf-8"))
    print("== T%s %s" % (n, (t.get("TTableCMaestro") or {}).get("Titulo")))
    print("   ", [(c.get("name"), c.get("label"), c.get("type")) for c in t.get("TColunas") or []])
