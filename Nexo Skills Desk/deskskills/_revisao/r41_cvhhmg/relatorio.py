# -*- coding: utf-8 -*-
"""Relatorio de conferencia (dados lidos ao vivo do cvhhmg): 38 solicitantes x embed 000005 x perfil Nexo. Gera PNG + CSV."""
import sys, os, json, csv, html, time, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__)); SH = os.path.join(AQUI, "prints")
A = Amb("cvhhmg"); A.login()
emb = A.um("/EmbedMaestro", "000005")["TEmbedMaestro"]
perm = {}
for x in json.loads(emb.get("PermUsu") or "[]"):
    perm.update(x)
pessoas = json.load(open(os.path.join(AQUI, "sonda2.json"), encoding="utf-8"))["pessoas"]
p21 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers={"Authorization": A.tok, "Content-Type": "application/json"}, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=60).json().get("root") or []
com_perfil = {str(x.get("Campo26", "")).replace("PERFIL:", "").lower() for x in p21}
linhas = []
for p in pessoas:
    u = A.post("/Usuarios", {"Chave": str(p["achados"][0]["Chave"])}) if False else None
    h = p["achados"][0]; cod = str(h["Chave"])
    linhas.append({"depto": p["depto"], "nome": p["nome"], "email": p["email"], "cod_desk": cod, "ativo": h.get("Ativo"),
                   "no_embed": "S" if cod in perm else "N", "perfil_nexo": "solicitante" if p["email"] not in com_perfil else "ELEVADO"})
with open(os.path.join(AQUI, "solicitantes_cvhhmg_conferencia.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()), delimiter=";"); w.writeheader(); w.writerows(linhas)
ok = sum(1 for l in linhas if l["ativo"] == "S" and l["no_embed"] == "S" and l["perfil_nexo"] == "solicitante")
trs = "".join("<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class=%s>%s</td><td class=%s>%s</td><td>%s</td></tr>" % (
    i + 1, html.escape(l["depto"]), html.escape(l["nome"]), html.escape(l["email"]), l["cod_desk"],
    "ok" if l["ativo"] == "S" else "bad", "Ativo" if l["ativo"] == "S" else "Inativo",
    "ok" if l["no_embed"] == "S" else "bad", "Liberado" if l["no_embed"] == "S" else "Sem acesso", l["perfil_nexo"]) for i, l in enumerate(linhas))
doc = """<html><head><meta charset=utf-8><style>body{font:13px system-ui;margin:24px;color:#0b1430;background:#f4f6fb}
h1{font-size:20px;margin:0 0 4px}p{margin:2px 0 12px;color:#4a5578}table{border-collapse:collapse;width:100%%;background:#fff}
th,td{border:1px solid #dce3f0;padding:5px 8px;text-align:left}th{background:#e8edfa}.ok{color:#0a7a3d;font-weight:600}.bad{color:#b00020;font-weight:700}
.kpi{display:inline-block;background:#fff;border:1px solid #dce3f0;border-radius:10px;padding:8px 14px;margin:0 8px 12px 0}</style></head><body>
<h1>Nexo &middot; Solicitantes no ambiente cvhhmg (homologação)</h1>
<p>Conferência lida ao vivo da API do Desk Manager em %s. Menu do portal: <b>%s</b> (embed %s, Maestro NEXO %s).</p>
<div class=kpi><b>%d</b> pessoas na planilha</div><div class=kpi><b>%d</b> ativas no Desk</div><div class=kpi><b>%d</b> liberadas no menu do Nexo</div><div class=kpi><b>%d</b> usuários no embed (total)</div><div class=kpi><b>%d</b> com perfil elevado</div>
<table><tr><th>#</th><th>Departamento</th><th>Nome (planilha)</th><th>E-mail</th><th>Cód. Desk</th><th>Cadastro</th><th>Menu Nexo</th><th>Perfil Nexo</th></tr>%s</table></body></html>""" % (
    time.strftime("%d/%m/%Y %H:%M"), html.escape(emb.get("NomeMenuPortal", "")), emb.get("Chave"), emb.get("CodMaestro"),
    len(linhas), sum(1 for l in linhas if l["ativo"] == "S"), sum(1 for l in linhas if l["no_embed"] == "S"), len(perm),
    sum(1 for l in linhas if l["perfil_nexo"] != "solicitante"), trs)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1300, "height": 900})
    pg.set_content(doc); pg.screenshot(path=os.path.join(SH, "conferencia_38_solicitantes.png"), full_page=True); br.close()
print("ok completos:", ok, "/", len(linhas), "| usuarios no embed:", len(perm), "| fora da planilha no embed:", [k for k in perm if k not in {l["cod_desk"] for l in linhas}])
