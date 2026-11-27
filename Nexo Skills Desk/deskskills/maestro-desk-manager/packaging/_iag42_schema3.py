import json
from _dm_conn import login, _req, HOST_API

t = login()
def schema(chave):
    body = "Chave=%s&OrigemID=&App=Panel" % str(chave).zfill(6)
    return json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
        method="POST"))

j = schema(3)
out = []
tt = j.get("TTableCMaestro", {})
out.append("TITULO: %s" % tt.get("Titulo"))
out.append("CHAVES TTableCMaestro: %s" % sorted(tt.keys()))
cols = j.get("TColunas", [])
out.append("N COLUNAS: %d" % len(cols))
for c in cols:
    out.append("  " + json.dumps(c, ensure_ascii=False))
out.append("")
out.append("TOP-LEVEL KEYS: %s" % sorted(j.keys()))
open("_schema3.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok - %d colunas" % len(cols))
