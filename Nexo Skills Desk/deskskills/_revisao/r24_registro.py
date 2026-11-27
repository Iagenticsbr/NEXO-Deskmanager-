# -*- coding: utf-8 -*-
"""R24: cria (uma vez) a Table 'Nexo_Manager_Ambientes' no iagentics e cadastra os ambientes com agente instalado.
Colunas: Campo26 prefixo | Campo27 nome | Campo28 url do agente | Campo29 segredo do agente | Campo30 observacao.
Uso: python r24_registro.py [--apply]"""
import os, sys, json, re, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
TITULO = "Nexo_Manager_Ambientes"
APPLY = "--apply" in sys.argv
A = Amb("iagentics"); A.login()
ag = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))
NOMES = {"iagentics": "iAgentics (producao / origem)", "iagenticshmg": "iAgentics HMG (homologacao)"}
tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == TITULO]
print("table existente:", tb[0]["Chave"] if tb else "nao")
if not APPLY:
    print("dry-run"); sys.exit(0)
if not tb:
    pf = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel")
    perfis = dict((str(x.get("text") or "").strip().lower(), str(x.get("id"))) for x in pf.get("root") or [])
    adm = perfis.get("administradores") or perfis.get("administrador") or "4"
    cols = [{"name": "", "type": "text", "label": l, "description": d, "grid": "S", "import": "N", "export": "N", "required": "N", "Ex": "0"}
            for l, d in (("prefixo", "prefixo do ambiente (x de x.desk.ms)"), ("nome", "nome do cliente/ambiente"), ("agente_url", "webhook do Nexo - Agente de Gestao"),
                         ("agente_segredo", "segredo HMAC do agente (nao exibir)"), ("observacao", "observacao"))]
    cab = {"Chave": "", "Titulo": TITULO, "App": "Panel", "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""}
    perms = [{"CodPerfil": adm, "criar": "S", "editar": "S", "excluir": "S", "exportar": "N", "tipoview": "0", "operador": "", "Ex": "0"}]
    c, resp = A.raw("PUT", "/TablesCMaestro", {"Dados": json.dumps({"TTableCMaestro": cab, "TPerms": perms, "TColunas": cols}, ensure_ascii=False), "Menu": "TablesCMaestro", "App": "Panel"})
    print("criacao:", c, resp[:80])
    tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == TITULO]
tid = int(str(tb[0]["Chave"]))
lida = A.um("/TablesCMaestro", "%06d" % tid)
print("Table %d colunas:" % tid, [(x.get("name"), x.get("label"), x.get("type")) for x in lida.get("TColunas") or []])
assert [x.get("name") for x in lida.get("TColunas") or []] == ["Campo26", "Campo27", "Campo28", "Campo29", "Campo30"], "colunas fora do esperado"
H = {"Authorization": A.tok, "Content-Type": "application/json"}
ex = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json().get("root") or []
for pref, e in ag.items():
    row = [x for x in ex if str(x.get("Campo26")) == pref]
    reg = {"Chave": str(row[0]["Chave"]) if row else "", "Campo26": pref, "Campo27": NOMES.get(pref, pref), "Campo28": e["url"], "Campo29": e["segredo"], "Campo30": "agente %s" % e["chave"]}
    r = requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": reg}, timeout=40)
    print("registro", pref, r.status_code, r.text[:60])
ex = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json().get("root") or []
print("cadastrados:", [(x.get("Chave"), x.get("Campo26"), x.get("Campo27")) for x in ex])
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8")); st["mgr_tid"] = tid
json.dump(st, open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), "w", encoding="utf-8"))
