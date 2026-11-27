import json, requests, time
from _dm_conn import login, HOST_API
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
achados = []
for chave in range(1, 400):
    try:
        r = requests.post(HOST_API + "/TablesMaestro5", headers=H, json={"Chave": chave}, timeout=15)
    except Exception:
        time.sleep(1)
        continue
    try:
        j = r.json()
    except Exception:
        continue
    row = j.get("TTableMaestro") if isinstance(j, dict) else None
    if row and row.get("Campo26"):
        achados.append(row)
with open("_iag31_scan_singular.txt", "w", encoding="utf-8") as f:
    f.write("total achados: %d\n" % len(achados))
    for a in achados:
        f.write(json.dumps(a, ensure_ascii=False)[:600] + "\n")
print("scan concluido, achados=", len(achados))
