"""Tenta rotas alternativas de LEITURA de dados da Table 000003, que nao sejam
o endpoint /TablesMaestroN/lista (que sabemos bloqueado)."""
import json, urllib.parse, urllib.request, ssl, urllib.error
from _dm_conn import login, _req, HOST_API, HOST_ENV

t = login()
CTX = ssl.create_default_context()
H_FORM = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
          "X-Requested-With": "XMLHttpRequest"}
H_JSON = {"Authorization": t, "Content-Type": "application/json"}

def tenta(nome, fn):
    try:
        out = fn()
        print("== %s ==\n%s\n" % (nome, str(out)[:400]))
    except urllib.error.HTTPError as e:
        print("== %s == HTTPError %s: %s\n" % (nome, e.code, e.read().decode('utf-8', 'replace')[:200]))
    except Exception as e:
        print("== %s == ERRO: %s\n" % (nome, str(e)[:200]))

# 1) rota generica /TablesMaestro/lista com Chave=000003 no corpo (em vez de endpoint numerado)
def r1():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Chave": "000003", "Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return _req(HOST_API + "/TablesMaestro/lista", data=body, headers=H_FORM, method="POST")
tenta("POST /TablesMaestro/lista {Chave:000003}", r1)

# 2) rota do painel Menu=TablesMaestro
def r2():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Chave": "000003", "Pesquisa": "", "Ativo": "1"})) + "&Menu=TablesMaestro&App=Panel"
    return _req(HOST_ENV + "/TablesMaestro3/lista", data=body, headers=H_FORM, method="POST")
tenta("POST /TablesMaestro3/lista Menu=TablesMaestro (host env)", r2)

# 3) rota de export
def r3():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return _req(HOST_API + "/TablesMaestro3/exportar", data=body, headers=H_FORM, method="POST")
tenta("POST /TablesMaestro3/exportar", r3)

# 4) GET em vez de POST
def r4():
    return _req(HOST_API + "/TablesMaestro3/lista", data=None, headers=H_JSON, method="GET")
tenta("GET /TablesMaestro3/lista", r4)

# 5) rota generica /Tables/lista (sem Maestro) com id da tabela
def r5():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Chave": "000003", "Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return _req(HOST_ENV + "/Tables/lista", data=body, headers=H_FORM, method="POST")
tenta("POST /Tables/lista (host env)", r5)

# 6) dados via /TablesCMaestro (definicao) - ja sabemos que funciona, so para confirmar TRegs
def r6():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    raw = _req(HOST_ENV + "/TablesCMaestro/lista", data=body, headers=H_FORM, method="POST")
    j = json.loads(raw)
    achou = [x for x in j.get("root", []) if str(x.get("Chave")) == "000003"]
    return achou
tenta("TablesCMaestro/lista -> registro 000003 (TRegs)", r6)
