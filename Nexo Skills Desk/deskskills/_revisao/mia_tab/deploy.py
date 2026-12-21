# -*- coding: utf-8 -*-
"""IAG-322 Tab no menu de comandos: publica PARSE_External_MiniApp no Maestro 8533 (NEXO, iagenticshmg). So hmg.

Sem --aplicar: dry-run. Puxa o fluxo atual, troca so PARSE_External_MiniApp,
confere que o resto ficou igual e mostra o tamanho do PUT. Nao grava nada.
Com --aplicar: grava backup, faz o PUT (mesmo encoding do deskmail/tools/dm.py), puxa de novo e confere.
Com --voltar <arquivo_backup.json>: republica o fluxo do backup.
Nunca imprime chaves.
"""
import os, sys, json, base64, urllib.parse, time, datetime, copy
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
ENV = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg"
CHAVE = "8533"
NOME_ESPERADO = "NEXO"
LIMITE_PUT = 148000
BLOCOS = ["PARSE_External_MiniApp"]

env = dict(l.strip().split("=", 1) for l in open(ENV, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg", "este script so publica no hmg"
HOST = "https://iagenticshmg.desk.ms"


def login():
    r = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                      json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60)
    t = r.json()
    assert isinstance(t, str) and len(t) > 20, "login falhou"
    return t


TOK = login()
HF = {"Authorization": TOK, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}


def pull():
    corpo = urllib.parse.urlencode({"Dados": json.dumps({"Chave": CHAVE}), "Origem": "Construtor", "App": "Ticket"})
    d = requests.post(HOST + "/Maestro", data=corpo, headers=HF, timeout=90).json()
    assert d["TMaestro"]["Nome"] == NOME_ESPERADO, "Maestro inesperado"
    return d, json.loads(d["TMaestro"]["Fluxo"])


def corpo_put(fluxo):
    enc = urllib.parse.quote(json.dumps(fluxo, ensure_ascii=False), safe="")
    assert "+" not in enc
    fb64 = base64.b64encode(enc.encode()).decode()
    dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
    return "Dados=" + urllib.parse.quote(dados, safe="") + "&Menu=FluxoMConstrutor&App=Ticket"


def put(fluxo):
    corpo = corpo_put(fluxo)
    ult = None
    for t in range(60):
        try:
            r = requests.put(HOST + "/Maestro", data=corpo.encode("utf-8"), headers=HF, timeout=300)
            ult = (r.status_code, r.text[:150])
            if r.status_code == 200 and "erro" not in r.text.lower()[:40]:
                time.sleep(4)
                return len(corpo)
        except requests.exceptions.RequestException as e:
            ult = (0, str(e)[:120])
        time.sleep(1 + t * 0.5)
    raise RuntimeError("PUT falhou: %r" % (ult,))


def conferir(esperado):
    _, f2 = pull()
    ok = [b.get("jsonata") for b in f2["config"]] == [b.get("jsonata") for b in esperado["config"]] and f2.get("tree") == esperado["tree"]
    return ok


args = sys.argv[1:]
if args[:1] == ["--voltar"]:
    bk = json.load(open(args[1], encoding="utf-8"))
    fl = json.loads(bk["TMaestro"]["Fluxo"])
    for ciclo in range(4):
        n = put(fl)
        if conferir(fl):
            print("rollback publicado (%d bytes); conferencia OK" % n)
            break
    else:
        print("rollback NAO persistiu")
    sys.exit(0)

d, atual = pull()
novo = copy.deepcopy(atual)
orig_local = json.loads(json.load(open(os.path.join(AQUI, "live", "8533_original.json"), encoding="utf-8"))["TMaestro"]["Fluxo"])
for nome in BLOCOS:
    b_at = [b for b in atual["config"] if b["name"] == nome][0]
    b_or = [b for b in orig_local["config"] if b["name"] == nome][0]
    txt = open(os.path.join(AQUI, "novo", nome + ".txt"), encoding="utf-8").read()
    ja_meu = "--base-publicado" in args and "IAG-322-TAB" in b_at["jsonata"]
    assert b_at["jsonata"] == b_or["jsonata"] or ja_meu, "%s mudou no Desk desde que foi baixado; refazer o patch" % nome
    txt.encode("cp1252")
    assert txt.count("{{") == 2 == b_at["jsonata"].count("{{")
    [b for b in novo["config"] if b["name"] == nome][0]["jsonata"] = txt
iguais = [a["name"] for a, b in zip(atual["config"], novo["config"]) if a == b]
mudou = [a["name"] for a, b in zip(atual["config"], novo["config"]) if a != b]
assert mudou and set(mudou) <= set(BLOCOS) and novo["tree"] == atual["tree"]
tam = len(corpo_put(novo))
print("blocos alterados:", mudou)
print("blocos iguais   :", len(iguais))
print("fluxo: %d -> %d chars | PUT %d bytes (limite %d)" % (len(json.dumps(atual, ensure_ascii=False)), len(json.dumps(novo, ensure_ascii=False)), tam, LIMITE_PUT))
if tam >= LIMITE_PUT:
    print("aviso: PUT acima de %d; a plataforma costuma responder 413 e o script repete ate persistir" % LIMITE_PUT)
if "--aplicar" not in args:
    print("dry-run ok (nada publicado)")
    sys.exit(0)

pasta = os.path.join(AQUI, "backups")
os.makedirs(pasta, exist_ok=True)
arq = os.path.join(pasta, "8533-antes-%s.json" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
json.dump(d, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
print("backup:", arq)
for ciclo in range(4):
    n = put(novo)
    if conferir(novo):
        print("publicado (%d bytes) no ciclo %d; conferencia OK" % (n, ciclo + 1))
        break
    print("ciclo %d: PUT respondeu mas nao persistiu, repetindo" % (ciclo + 1))
    time.sleep(5)
else:
    raise SystemExit("NAO persistiu; o Desk continua com a versao anterior (backup: %s)" % arq)
