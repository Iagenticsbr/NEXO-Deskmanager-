import json, requests
from _dm_conn import login, HOST_API
t = login()
H = {'Authorization': t, 'Content-Type': 'application/json'}
row = {'Chave':'', 'Campo26':'999', 'Campo27':'Teste Schema', 'Campo28':'teste@example.com',
       'Campo29': json.dumps([{"categoria":"TI","padrao":True}]), 'Campo30': json.dumps(["Compras TI"]),
       'Campo31':'S', 'Campo32':'2026-10-02'}
r = requests.put(HOST_API + '/TablesMaestro28', headers=H, json={'TTableMaestro': row}, timeout=20)
chave = r.text.strip().strip('"')
r2 = requests.post(HOST_API + '/TablesMaestro28/lista', headers=H, json={'Pesquisa':'', 'Ativo':'1'}, timeout=20)
rows = (r2.json() or {}).get('root', [])
with open("_iag38_teste_schema_resultado.txt", "w", encoding="utf-8") as f:
    f.write("PUT status=%d resp=%s\n\n" % (r.status_code, r.text[:200]))
    f.write("LISTA: %s\n" % json.dumps(rows, ensure_ascii=False))
requests.delete(HOST_API + '/TablesMaestro28', headers=H, json={'Chave': chave}, timeout=20)
print("ok, chave_criada=", chave, "total_rows=", len(rows))
