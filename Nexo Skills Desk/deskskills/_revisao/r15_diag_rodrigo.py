# -*- coding: utf-8 -*-
"""R15 diag (leitura): perfil atual do Rodrigo na Table 21 e telas que o build_nx PUBLICADO entrega."""
import sys, re, json, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
C = {c["key"]: c["value"] for c in f["constants"]}
cfg = {"api_base": C["CST_API_BASE"], "nx_masters": C["CST_NX_MASTERS"], "nx_secret": C["CST_NX_SECRET"], "nx_frames_b64": C["CST_NX_FRAMES_B64"]}
H = {"Authorization": tok, "Content-Type": "application/json"}
ev = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=60).json().get("root", [])
print("== historico de PerfilAcesso (Table 21), mais recente por ultimo ==")
for x in sorted([e for e in ev if e.get("Campo27") == "PerfilAcesso"], key=lambda z: (str(z.get("Campo29", "")), int(z.get("Chave") or 0))):
    if "rodrigo" in str(x.get("Campo26", "")).lower():
        dd_ = json.loads(x.get("Campo31") or "{}")
        print("  ", x.get("Campo29"), x.get("Campo26"), {k: dd_.get(k) for k in ("perfis", "ativo", "alias", "nome", "email", "chave_operador")})
ops = requests.post("https://api.desk.ms/Operadores/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "Nome": "on"}, "Ordem": []}, timeout=60).json().get("root", [])
print("\n== operadores ativos ==")
for o in ops:
    print("  ", o.get("Chave"), o.get("Email"), o.get("Nome"))
code = by["PARSE_MiniApp"]["jsonata"].split("response=build_miniapp_form(memoria)")[0].split("\n", 1)[1]
print("\n== build_nx publicado ==")
for o in ops:
    g = {"memoria": {"PARSE_Config": cfg, "CRON_comprai_auth": {"access_token": tok}, "BEGIN_init": {"operador_cod": str(o.get("Chave"))}}}
    exec(code, g)
    nx = g["build_nx"](g["memoria"])
    print("  %-34s perfis=%s\n      telas=%s" % (nx["email"], nx["perfis"], sorted(nx["frames"])))
