import json, glob, re
f = json.loads(json.load(open(sorted(glob.glob("backups/fase-proxima-*/maestro-8451.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
out = []
for b in f["config"]:
    src = b.get("jsonata") or ""
    marks = []
    for pat in ["TablesMaestro8", "prazo_resposta", "_cfg(", "TablesMaestro9", "template", "prazo_resposta"]:
        if pat in src:
            marks.append(pat)
    # como le a config global (Table 8)?
    cfg8 = re.findall(r"_rows\([^,]+,\s*8\)|TablesMaestro8", src)
    if marks or cfg8:
        out.append("%s -> marks=%s cfg8refs=%s" % (b["name"], set(marks), len(cfg8)))
open("_8451_cfg.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
