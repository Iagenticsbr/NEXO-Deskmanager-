"""Testa mais rotas alternativas de leitura da Table 3, incluindo exportacao,
GET direto por Chave de linha, e a API de Files (caso os dados estejam la).
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_API, HOST_ENV

t = login()
H_FORM = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
H_JSON = {"Authorization": t, "Content-Type": "application/json"}

def tenta(nome, fn):
    try:
        out = fn()
        print("== %s ==\n%s\n" % (nome, str(out)[:400]))
    except Exception as e:
        print("== %s == ERRO: %s\n" % (nome, str(e)[:250]))

# GET direto de uma linha especifica por Chave (sabemos que existem chaves,
# ex: da extracao anterior via Dossie tinhamos "chave" nas rfqs)
def r1():
    return _req(HOST_API + "/TablesMaestro3?Chave=1", data=None, headers=H_JSON, method="GET")
tenta("GET /TablesMaestro3?Chave=1", r1)

# rota singular (nao lista) via POST com Chave
def r2():
    import requests
    r = requests.post(HOST_API + "/TablesMaestro3", headers=H_JSON, json={"Chave": "1"}, timeout=20)
    return "%d | %s" % (r.status_code, r.text[:300])
tenta("POST /TablesMaestro3 {Chave:1}", r2)

# exportar CSV/Excel
def r3():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return _req(HOST_API + "/TablesMaestro3/exportar", data=body, headers=H_FORM, method="POST")
tenta("POST /TablesMaestro3/exportar", r3)

# variante com tid em minusculo/maiusculo diferente ou plural
def r4():
    import requests
    r = requests.post(HOST_API + "/TableMaestro3/lista", headers=H_JSON, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
    return "%d | %s" % (r.status_code, r.text[:300])
tenta("POST /TableMaestro3/lista (singular)", r4)

# tentar com App=Panel no JSON (as vezes o backend distingue chamada externa vs interna por esse campo)
def r5():
    import requests
    r = requests.post(HOST_API + "/TablesMaestro3/lista", headers=H_JSON, json={"Pesquisa": "", "Ativo": "1", "App": "Panel"}, timeout=20)
    return "%d | %s" % (r.status_code, r.text[:300])
tenta("POST /TablesMaestro3/lista {App:Panel}", r5)

# rota do proprio host do ambiente em vez de api.desk.ms
def r6():
    import requests
    r = requests.post(HOST_ENV + "/TablesMaestro3/lista", headers=H_JSON, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
    return "%d | %s" % (r.status_code, r.text[:300])
tenta("POST (host ENV) /TablesMaestro3/lista", r6)

# X-Requested-With + form-encoded (como o painel faz de fato) em vez de JSON puro
def r7():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    return _req(HOST_API + "/TablesMaestro3/lista", data=body, headers=H_FORM, method="POST")
tenta("POST form-encoded (como painel) /TablesMaestro3/lista", r7)

def r8():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    return _req(HOST_ENV + "/TablesMaestro3/lista", data=body, headers=H_FORM, method="POST")
tenta("POST form-encoded host ENV /TablesMaestro3/lista", r8)
