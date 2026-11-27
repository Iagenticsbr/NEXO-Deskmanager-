import json, urllib.request, ssl, time, sys, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

CTX = ssl.create_default_context()
TOK = login()
d95 = json.loads(api_post(TOK, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}))
import re as _re
html = next(b for b in json.loads(d95["TMaestro"]["Fluxo"])["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
OPS = _re.search(r'OPS="([^"]+)"', html).group(1)
W95 = _re.search(r'W95="([^"]+)"', html).group(1)


def hj(url, payload, t=150):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))


def tbl(path, payload, method="POST"):
    Hh = {"Authorization": TOK, "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=Hh, method=method)
    return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")


def lst(tid, q=""):
    return json.loads(tbl("TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []


buf = io.StringIO()
def log(*a): buf.write(" ".join(str(x) for x in a) + "\n")

REPLY = "responder a este e-mail"
tpl_chave = ""
try:
    # 1) gerar a partir de uma frase
    g = hj(OPS, {"acao": "GerarTemplateEmail", "modo": "gerar", "descricao": "convite cordial para cotar 100 notebooks com prazo curto"})
    log("GerarTemplateEmail =>", json.dumps({"ok": g.get("ok"), "fonte": g.get("fonte"), "assunto": g.get("assunto")}, ensure_ascii=False))
    assert g.get("ok") == "S", "gerar: %s" % g.get("erro")
    corpo = g["corpo"]; assunto = g["assunto"]
    tudo = assunto + "\n" + corpo
    assert "{link}" in corpo, "sem {link}"
    assert "{fornecedor}" in tudo and "{rfq}" in tudo, "sem variaveis obrigatorias"
    assert REPLY in corpo.lower(), "sem bloco de resposta direta (IAG-180)"
    log("CRITERIO: template gerado contem {link}, variaveis obrigatorias e bloco de resposta direta OK (fonte=%s)" % g.get("fonte"))

    # 2) validar: um template incompleto deve ser detectado
    v_bad = hj(OPS, {"acao": "ValidarTemplateEmail", "corpo": "<p>Ola, cotacao sem link nem reply</p>", "assunto": "Teste"})
    assert v_bad.get("ok") == "S" and v_bad.get("valido") == "N", "validacao nao detectou incompleto"
    falt = json.loads(v_bad.get("faltando_json") or "[]")
    assert any("link" in x for x in falt) and any("responder" in x.lower() for x in falt), "faltando incompleto: %s" % falt
    log("CRITERIO: validacao detecta template incompleto (falta: %s) OK" % falt)

    # 3) validar o gerado => valido
    v_ok = hj(OPS, {"acao": "ValidarTemplateEmail", "corpo": corpo, "assunto": assunto})
    assert v_ok.get("ok") == "S" and v_ok.get("valido") == "S", "gerado deveria ser valido: %s" % v_ok.get("faltando_json")
    log("CRITERIO: template gerado passa na validacao OK")

    # 4) melhorar um texto cru
    m = hj(OPS, {"acao": "GerarTemplateEmail", "modo": "melhorar", "corpo": "<p>oi manda proposta ai</p>", "assunto": "cotacao"})
    assert m.get("ok") == "S" and "{link}" in m["corpo"] and REPLY in m["corpo"].lower(), "melhorar nao garantiu link/reply"
    log("CRITERIO: 'melhorar' garante link e bloco de resposta direta OK (fonte=%s)" % m.get("fonte"))

    # 5) salvar para reuso e aparecer na lista (Table 9) + Setup template selector le a mesma base
    nome = "[TESTE REG] Template IAG41 " + hex(int(time.time()))[2:].upper()[:6]
    sv = hj(OPS, {"acao": "SalvarTemplate", "chave": "", "nome": nome, "categoria": "RFQ", "assunto": assunto, "corpo": corpo, "ativo": "S"})
    assert sv.get("ok") == "S", "SalvarTemplate: %s" % sv.get("erro")
    tpl_chave = sv.get("chave", "")
    time.sleep(2)
    achou = [t for t in lst(9, "[TESTE REG] Template IAG41") if str(t.get("Campo26", "")) == nome]
    assert achou, "template salvo nao aparece na Table 9"
    log("CRITERIO: template salvo para reuso aparece na base (apareceria na proxima RFQ) OK")

    log("\n==== TODOS OS CRITERIOS IAG-41 OK ====")
finally:
    # limpa o template de teste (Table 9)
    for t in lst(9, "[TESTE REG] Template IAG41"):
        if str(t.get("Campo26", "")).startswith("[TESTE REG] Template IAG41"):
            try:
                urllib.request.urlopen(urllib.request.Request("https://api.desk.ms/TablesMaestro9", data=("Chave=" + str(t.get("Chave")) + "&Json=%7B%7D&App=Panel").encode(), headers={"Authorization": TOK, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="DELETE"), context=CTX, timeout=30)
            except Exception:
                pass
    log("cleanup done")
open("b3_iag41_e2e_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written; tail:")
print("\n".join(buf.getvalue().splitlines()[-10:]))
