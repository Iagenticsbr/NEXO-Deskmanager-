# -*- coding: utf-8 -*-
"""R28: teste AO VIVO de ponta a ponta num ambiente publicado: sessao assinada real -> Central de Compradores
(estado/adiar/responder/dispensar) -> Table 21 -> Agente (satisfacao). Usuario de teste "[TESTE REG]";
os registros criados sao apagados no fim (o agente ja os ignora por serem de teste).
Uso: python r28_teste_live.py iagentics|hmg"""
import os, sys, json, time, base64, hmac, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import requests
from r28_env import amb as conectar
import r28_deploy as R
AMB = sys.argv[1]; A = conectar(AMB)
mapa = {m["Nome"]: str(m["Chave"]) for m in A.lista("/Maestro") if m.get("Nome") in (R.NOME_CC, R.NOME_AG)}
d, f = A.pull(mapa[R.NOME_CC]); URL = d["TMaestro"]["Token"]
SEC = next(c["value"] for c in f["constants"] if c["key"] == "CST_NX_SECRET")
EMAIL = "teste-reg-r28@iagentics.com.br"; NOME = "[TESTE REG] R28"
falhas = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)
def ctx():
    part = base64.urlsafe_b64encode(json.dumps({"e": EMAIL, "n": NOME, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SEC.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
def cc(op, **k):
    b = {"acao": "PesquisaSatisfacao", "op": op, "ctx": ctx()}; b.update(k)
    j = requests.post(URL, json=b, timeout=90).json(); j = j.get("resultado", j) if isinstance(j, dict) and "resultado" in j and "ok" not in j else j
    return j
def pj(r):
    return json.loads(r.get("pesquisa_json") or "{}")
H = {"Authorization": A.tok, "Content-Type": "application/json"}
def minhas():
    r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "SATISF:" + EMAIL, "Ativo": "1"}, timeout=60).json()
    return [x for x in (r.get("root") or []) if x.get("Campo26") == "SATISF:" + EMAIL]
try:
    t0 = time.time(); r = cc("estado"); e = pj(r)
    ok(r.get("ok") == "S" and e.get("mostrar") == "S" and [m["id"] for m in e["modulos"]] == ["rc", "minhas", "mia"], "estado: mostrar + 3 modulos (%.1f s) %s" % (time.time() - t0, r.get("erro") or ""))
    ok(cc("adiar", tela="home").get("ok") == "S", "adiar grava")
    ok(pj(cc("estado")).get("motivo") == "adiada", "depois de adiar: nao mostra por 24 h")
    r = cc("responder", respostas={"geral": 4, "navegacao": 3, "velocidade": 5, "nps": 8, "modulos": {"rc": 4, "minhas": 0, "torre": 5}, "comentario": "teste automatico R28"})
    ok(r.get("ok") == "S", "responder grava %s" % (r.get("erro") or ""))
    ok(pj(cc("estado")).get("motivo") == "respondida_neste_ciclo", "depois de responder: nao mostra no trimestre")
    ok(cc("dispensar").get("ok") == "S" and pj(cc("estado")).get("motivo") in ("respondida_neste_ciclo", "nao_mostrar_novamente"), "dispensar grava")
    rs = minhas(); g = [x for x in rs if x["Campo27"] == "PesquisaSatisfacao"]
    ok(len(rs) == 3 and len(g) == 1 and json.loads(g[0]["Campo31"])["modulos"] == {"rc": 4, "minhas": 0}, "Table 21: 3 registros (adiar, resposta, nunca); modulo fora do perfil descartado")
    ok(requests.post(URL, json={"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx()[:-3] + "AAA"}, timeout=60).json().get("ok") == "N", "ctx adulterado = negado")
    ag = json.load(open(os.path.join(R.INV, "agentes.json"), encoding="utf-8"))[A.prefixo]
    s = requests.post(ag["url"], json=R.assinar(ag["segredo"], "satisfacao", {"dias": 90}), timeout=240).json(); s = s.get("resultado", s)
    ok(s.get("ok") == "S" and not any(x["email"] == EMAIL for x in s["respostas"]), "agente le a T21 e ignora o usuario de teste (%s respostas reais)" % s.get("respostas_total"))
finally:
    for x in minhas():
        r = requests.delete("https://api.desk.ms/TablesMaestro21", headers=H, json={"Chave": str(x["Chave"])}, timeout=30)
    ok(not minhas(), "registros de teste apagados (residuo 0)")
print("FALHAS:", len(falhas), falhas)
sys.exit(1 if falhas else 0)
