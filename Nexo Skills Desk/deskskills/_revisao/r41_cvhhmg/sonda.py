# -*- coding: utf-8 -*-
"""SO LEITURA no cvhhmg: usuarios (solicitantes), clientes, embeds do Nexo."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb("cvhhmg"); A.login()
def api(path, body):
    r = requests.post("https://api.desk.ms" + path, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json=body, timeout=60)
    try: return r.json()
    except Exception: return {"_raw": r.text[:300]}
u = api("/Usuarios/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "CodigoCliente": "on", "Cliente": "on", "Email": "on", "Nome": "on"}, "Ordem": []})
rows = u.get("root") or []
print("usuarios ativos:", u.get("total"))
for r in rows[:15]: print("  ", {k: r.get(k) for k in ("Chave", "Nome", "Email", "CodigoCliente", "Cliente")})
cvh = [r for r in rows if "@cvh.com.br" in str(r.get("Email", "")).lower()]
print("usuarios @cvh.com.br:", len(cvh))
if rows:
    d = api("/Usuarios", {"Chave": str(rows[0].get("Chave"))})
    print("detalhe exemplo:", json.dumps(d, ensure_ascii=False)[:2500])
c = api("/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "NomeFantasia": "on", "RazaoSocial": "on"}, "Ordem": []})
print("clientes:", c.get("total"), [(x.get("Chave"), x.get("NomeFantasia") or x.get("RazaoSocial")) for x in (c.get("root") or [])[:20]])
for path in ("/Embeds", "/Embed", "/EmbedsCMaestro"):
    try:
        e = A.post(path + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
        print(path, json.dumps(e, ensure_ascii=False)[:2000]); break
    except Exception as ex:
        print(path, "falhou", str(ex)[:120])
