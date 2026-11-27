import json, glob, re

# junta o backup mais recente de cada maestro
files = {}
for f in glob.glob("backups/fase-proxima-*/maestro-*.json"):
    m = re.search(r"maestro-(\d+)\.json", f)
    if m:
        files.setdefault(m.group(1), []).append(f)

terms = ["Resquisi", "com sucesso", "criada", "criado com", "Requisicao criada",
         "Requisição criada", "atualizada", "sucesso!"]
out = []
for chave, fs in sorted(files.items()):
    path = sorted(fs)[-1]
    blob = open(path, encoding="utf-8").read()
    for term in terms:
        idxs = [mm.start() for mm in re.finditer(re.escape(term), blob)]
        for i in idxs[:5]:
            snippet = blob[max(0,i-60):i+80].replace("\n"," ")
            out.append("%s | %-16s | ...%s..." % (chave, term, snippet))

open("_msg_hits.txt","w",encoding="utf-8").write("\n".join(out) if out else "NENHUM HIT")
print("hits", len(out))
