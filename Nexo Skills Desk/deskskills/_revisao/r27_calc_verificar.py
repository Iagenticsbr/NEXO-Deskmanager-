# -*- coding: utf-8 -*-
"""R27 (SO LEITURA + 1 fotografia na Table propria): verificacao ao vivo da Calculadora publicada, como o Painel abre.
Uso: python r27_calc_verificar.py [iagentics|hmg]"""
import os, sys, json, re, base64, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics"); A.login()
st = json.load(open(os.path.join(AQUI, "r20_inv", "calc_deploy.json"), encoding="utf-8"))[A.prefixo]
d, f = A.pull(st["chave"]); url = d["TMaestro"]["Token"]
falhas = []
def ok(c, t):
    print(("  OK   " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)
def res(j):
    return j.get("resultado", j) if isinstance(j, dict) else j
def post(body, t=240):
    return requests.post(url, json=body, timeout=t).json()
# GET direto (fora do Painel): pagina sem ticket (HTML ou {"BASE64": html})
g = requests.get(d["TMaestro"]["TokenGet"], timeout=90)
h = g.text
if "json" in (g.headers.get("content-type") or ""):
    j = g.json(); h = base64.b64decode(j.get("BASE64") or j.get("base64") or "").decode("utf-8", "replace")
ok("<title>Calculadora Maestro e IA" in h and 'var TICKET=""' in h, "GET direto: pagina sem ticket (%s)" % g.headers.get("content-type"))
def painel(op):
    j = post({"prefixo": A.prefixo, "operador_cod": op, "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, 90)
    if j.get("type") != "text/html":
        return None, "resposta: %r" % str(j)[:160]
    hh = base64.b64decode(j["base64"]).decode("utf-8")
    return hh, re.search(r'var TICKET="([^"]*)"', hh).group(1)
op0 = st["operadores"].split(",")[0]
hh, tk = painel(op0)
ok(hh is not None and tk.startswith(op0 + "|"), "Painel (operador %s) recebe {type,base64} com ticket" % op0)
_, tkx = painel("999999"); ok(tkx == "", "operador nao autorizado nao recebe ticket")
r = res(post({"acao": "inicio"})); ok(r.get("ok") == "N", "sem ticket = negado (%s)" % r.get("erro"))
r = res(post({"acao": "inicio", "ticket": tk[:-2] + ("00" if not tk.endswith("00") else "11")})); ok(r.get("ok") == "N", "ticket adulterado = negado")
r = res(post({"acao": "salvar_config", "config": {"preco_ia": 1}, "ticket": tk[:-2] + "00"})); ok(r.get("ok") == "N", "salvar com ticket adulterado = negado")
r1 = res(post({"acao": "inicio", "ticket": tk}))
ok(r1.get("ok") == "S" and r1.get("prefixo") == A.prefixo, "inicio: %d Maestros, plano %s" % (len(r1.get("maestros") or []), (r1.get("plano") or {}).get("texto")))
t = time.time(); r2 = res(post({"acao": "tempo_real", "ticket": tk}))
ok(r2.get("ok") == "S" and r2.get("maestros"), "tempo_real %.1fs: foto_gravada=%s fotos=%s" % (time.time() - t, r2.get("foto_gravada"), r2.get("fotos")))
self_l = [m for m in r2.get("maestros") or [] if m.get("self")]
ok(len(self_l) == 1 and self_l[0]["chave"] == st["chave"], "a propria calculadora aparece marcada")
t = time.time(); r3 = res(post({"acao": "ia_resumo", "ticket": tk}, 300))
ok(r3.get("ok") == "S", "ia_resumo %.1fs: %d Maestros com IA" % (time.time() - t, sum(1 for m in r3.get("maestros") or [] if m.get("pontos"))))
pend = [m["chave"] for m in r3.get("maestros") or [] if m.get("pendente")]
ok(not pend, "ia_resumo sem Maestros pendentes por tempo (%s)" % pend)
tb = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % st["tid"], headers={"Authorization": A.tok, "Content-Type": "application/json"}, json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json().get("root") or []
ok(all(str(x.get("Campo26")) in ("SNAP", "CONFIG") for x in tb), "Table %d so tem SNAP/CONFIG (%d registro(s))" % (st["tid"], len(tb)))
print("FALHAS:", len(falhas), falhas)
