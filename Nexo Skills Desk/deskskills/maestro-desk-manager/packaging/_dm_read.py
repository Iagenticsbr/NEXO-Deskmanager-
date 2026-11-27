import json, sys, os, datetime
from _dm_conn import login, api_post, HOST_ENV

def ler_maestro(token, chave):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    return json.loads(raw)

chave = sys.argv[1]
token = login()
d = ler_maestro(token, chave)
tm = d.get("TMaestro", {})
fluxo = tm.get("Fluxo")
fluxo_obj = json.loads(fluxo) if isinstance(fluxo, str) else fluxo

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "fase-proxima-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-%s.json" % chave), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# extrai blocos
outdir = "_fase_extract"
os.makedirs(outdir, exist_ok=True)
lines = []
lines.append("MAESTRO %s Nome=%r Versao=%s Ativo=%s" % (chave, tm.get("Nome"), tm.get("Versao"), tm.get("Ativo")))
lines.append("PLUS_COUNT %s" % (fluxo.count("+") if isinstance(fluxo, str) else "n/a"))
lines.append("BLOCOS %d" % len(fluxo_obj.get("config", [])))
for b in fluxo_obj.get("config", []):
    name = b.get("name")
    code = b.get("jsonata")
    if code is None:
        code = json.dumps({k:v for k,v in b.items() if k!="name"}, ensure_ascii=False, indent=2)
    open(os.path.join(outdir, "%s__%s.txt" % (chave, name)), "w", encoding="utf-8").write(code if isinstance(code,str) else str(code))
    lines.append("  - %s (%d chars)" % (name, len(code) if isinstance(code,str) else 0))
lines.append("CONSTS %s" % [c.get("key") for c in fluxo_obj.get("constants", [])])
lines.append("BACKUP %s" % os.path.join(bkdir, "maestro-%s.json" % chave))
open("_last_read.txt","w",encoding="utf-8").write("\n".join(lines))
