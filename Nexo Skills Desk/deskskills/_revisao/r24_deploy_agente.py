# -*- coding: utf-8 -*-
"""R24: instala/atualiza o 'Nexo - Agente de Gestao' num ambiente e confere com um pedido assinado.
So cria/atualiza o Maestro do agente (nada mais no ambiente). Segredo por ambiente em r20_inv/agentes.json (local).
Uso: python r24_deploy_agente.py iagentics|hmg [--apply]"""
import os, sys, json, re, time, secrets, hmac, hashlib, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
NOME = "Nexo - Agente de Gestao"
DESC = "Agente do Nexo Manager: responde so a pedidos assinados do Manager (leitura de inventario, fluxograma e saude)."
EST = os.path.join(AQUI, "r20_inv", "agentes.json")
AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
src = open(os.path.join(AQUI, "r24_agente_backend.py"), encoding="utf-8").read()
A = Amb(AMB); A.login()
st = json.load(open(EST, encoding="utf-8")) if os.path.exists(EST) else {}
e = st.get(A.prefixo) or {}
e.setdefault("segredo", secrets.token_hex(32))
import s2_build; _s2 = s2_build.estado(); code = s2_build.agente(A.prefixo, e["segredo"], _s2.get("sup_url", ""), (_s2.get("nexo") or {}).get(A.prefixo, "0"))
compile(code.split("\n", 1)[1], "agente", "exec"); assert "{{" not in code and not re.search(r"__(AGENTE|PREFIXO)", code), "placeholder"
code.encode("cp1252")
print("[%s] agente compila (%d bytes)" % (A.prefixo, len(code)))
if not APPLY:
    print("dry-run"); sys.exit(0)
ex = [m for m in A.lista("/Maestro") if m.get("Nome") == NOME]
if ex:
    e["chave"] = str(ex[0]["Chave"])
else:
    dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": NOME, "Descricao": DESC, "PermPerf": [""]}, "TMaestroConstante": []}
    c, resp = A.raw("PUT", "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel")
    e["chave"] = re.search(r"(\d+)\s*$", resp.strip()).group(1)
st[A.prefixo] = e; json.dump(st, open(EST, "w", encoding="utf-8"), indent=1)
d, f = A.pull(e["chave"]); assert d["TMaestro"]["Nome"] == NOME
if f.get("config"):
    print("backup:", A.backup(e["chave"], d, "R24-AGENTE"))
fluxo = {"config": [{"name": "BEGIN_init", "response_model": []},
                    {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_comprai_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
                    {"name": "PARSE_Agente", "jsonata": code, "response_model": {}}],
         "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.PARSE_Agente;",
         "constants": [], "cron": ["CRON_comprai_auth"]}
A.put_fluxo(e["chave"], fluxo)
d2, f2 = A.pull(e["chave"])
assert [x.get("jsonata") for x in f2["config"]] == [x.get("jsonata") for x in fluxo["config"]] and f2.get("cron") == ["CRON_comprai_auth"], "conferencia falhou"
e["url"] = d2["TMaestro"]["Token"]; st[A.prefixo] = e; json.dump(st, open(EST, "w", encoding="utf-8"), indent=1)
def chamar(acao, params=None, segredo=None):
    params = params or {}; ts = str(int(time.time()))
    base = "%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    sig = hmac.new((segredo or e["segredo"]).encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()
    j = requests.post(e["url"], json={"acao": acao, "ts": ts, "sig": sig, "params": params}, timeout=240).json()
    return j.get("resultado", j) if isinstance(j, dict) else j
r = chamar("info"); print("info assinado:", r)
assert r.get("ok") == "S" and r.get("prefixo") == A.prefixo
r2 = chamar("info", segredo="errado" * 8); assert r2.get("ok") == "N", r2
r3 = requests.post(e["url"], json={"acao": "info"}, timeout=60).json(); r3 = r3.get("resultado", r3)
assert r3.get("ok") == "N", r3
print("[%s] agente %s publicado; assinatura errada e pedido sem assinatura = negados" % (A.prefixo, e["chave"]))
