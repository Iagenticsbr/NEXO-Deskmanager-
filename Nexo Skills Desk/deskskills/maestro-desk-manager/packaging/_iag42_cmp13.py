import json
from _dm_conn import login, _req, HOST_API

t = login()
def schema(ch):
    body = "Chave=%s&OrigemID=&App=Panel" % str(ch).zfill(6)
    return json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST"))

s1 = schema(1); s3 = schema(3)
t1 = s1["TTableCMaestro"]; t3 = s3["TTableCMaestro"]

out = []
out.append("=== TODOS os campos TTableCMaestro ===")
for k in sorted(set(t1) | set(t3)):
    v1 = t1.get(k); v3 = t3.get(k)
    flag = "  <<< DIFERENTE" if v1 != v3 else ""
    out.append("%-20s | T1=%r | T3=%r%s" % (k, str(v1)[:40], str(v3)[:40], flag))

out.append("")
out.append("=== Top-level keys ===")
out.append("T1: %s" % sorted(s1.keys()))
out.append("T3: %s" % sorted(s3.keys()))
out.append("")
out.append("=== TPerms ===")
out.append("T1 perms: %s" % json.dumps(s1.get("TPerms"), ensure_ascii=False)[:300])
out.append("T3 perms: %s" % json.dumps(s3.get("TPerms"), ensure_ascii=False)[:300])
out.append("N colunas T1=%d T3=%d" % (len(s1.get("TColunas", [])), len(s3.get("TColunas", []))))
open("_iag42_cmp13.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
