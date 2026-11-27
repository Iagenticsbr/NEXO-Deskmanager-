import json, os, glob

# pega o backup mais recente do 8238
bks = sorted(glob.glob("backups/fase-proxima-*/maestro-8238.json"))
path = bks[-1]
d = json.load(open(path, encoding="utf-8"))
fluxo = json.loads(d["TMaestro"]["Fluxo"])
outdir = "_fase_extract"
os.makedirs(outdir, exist_ok=True)
for b in fluxo["config"]:
    name = b.get("name")
    code = b.get("jsonata")
    if code is None:
        # blocos HTTP/IF etc
        code = json.dumps({k:v for k,v in b.items() if k!="name"}, ensure_ascii=False, indent=2)
    fn = os.path.join(outdir, "8238__%s.txt" % name)
    with open(fn, "w", encoding="utf-8") as f:
        f.write(code if isinstance(code, str) else str(code))
    print(name, "->", len(code), "chars")
