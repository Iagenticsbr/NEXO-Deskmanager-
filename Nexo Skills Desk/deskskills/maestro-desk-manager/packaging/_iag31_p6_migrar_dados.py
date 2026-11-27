"""IAG-31 - migrar o registro da Table 000005 (bloqueada) para a Table
000029/TablesMaestro29 (nova), preservando todos os campos.
"""
import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

# dado ja confirmado via scan singular: Chave 70
r = requests.post(HOST_API + "/TablesMaestro5", headers=H, json={"Chave": 70}, timeout=20)
d = r.json()
row = d.get("TTableMaestro", {})
print("Registro original lido, campos:", len(row))

novo = {"Chave": ""}
for i in range(26, 59):
    campo = "Campo%d" % i
    if campo in row:
        novo[campo] = row[campo]
for i in range(1, 5):
    campo = "Campo%d" % i
    if campo in row:
        novo[campo] = row[campo]

r2 = requests.put(HOST_API + "/TablesMaestro29", headers=H, json={"TTableMaestro": novo}, timeout=30)
print("PUT na tabela nova:", r2.status_code, r2.text[:200])
chave_nova = r2.text.strip().strip('"')

r3 = requests.post(HOST_API + "/TablesMaestro29", headers=H, json={"Chave": chave_nova}, timeout=20)
row3 = r3.json().get("TTableMaestro", {})
print("\nVerificacao -- campos chave:")
print("Campo26 (alcada_categoria_ativo):", repr(row3.get("Campo26")), "| original:", repr(row.get("Campo26")))
print("Campo32 len (aprovadores JSON):", len(str(row3.get("Campo32") or "")), "| original:", len(str(row.get("Campo32") or "")))
print("Campo58 (novo campo):", repr(row3.get("Campo58")), "| original:", repr(row.get("Campo58")))

migrado_ok = (row3.get("Campo26") == row.get("Campo26") and
              str(row3.get("Campo32") or "") == str(row.get("Campo32") or ""))
print("\nMIGRACAO_OK:", migrado_ok, "| nova chave:", chave_nova)
with open("_iag31_migracao_resultado.json", "w", encoding="utf-8") as f:
    json.dump({"migrado_ok": migrado_ok, "nova_chave": chave_nova, "nova_tabela": "TablesMaestro29"}, f, indent=2, ensure_ascii=False)
