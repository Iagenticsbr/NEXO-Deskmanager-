"""IAG-40 teste E2E real contra 8784 ao vivo. Cria RC [TESTE REG] na Table 1, lista via
ListarMinhasRequisicoes (ctx assinado), edita (EditarRC) enquanto pendente, confirma trilha
na Table 21, muda status para 'Aberto'+ (aprovada) e confirma que a API recusa edicao. Limpa tudo.
"""
import sys, json, time, base64, hmac, hashlib, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, ssl
from dm_deploy import pull

d, f, tok = pull("8784")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET = C["CST_NX_SECRET"]
# frame adm = 8784 webhook; pega do 8238
d8, f8, _ = pull("8238")
C8 = {c["key"]: c["value"] for c in f8["constants"]}
FR = json.loads(base64.b64decode(C8["CST_NX_FRAMES_B64"]).decode())
URL = FR["adm"]
ctx = ssl.create_default_context()

from _dm_conn import login
TOKEN = login()
EMAIL = "teste.reg.iag40@teste.local"
NOME = "Teste Reg IAG40"
TH = {"Authorization": TOKEN, "Content-Type": "application/json"}


def tbl(path, payload, method="POST"):
    r = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
    return urllib.request.urlopen(r, context=ctx, timeout=60).read().decode("utf-8", "replace")


def tbl_lista(n, pesquisa=""):
    return (json.loads(tbl("TablesMaestro%d/lista" % n, {"Pesquisa": pesquisa, "Ativo": "1"})).get("root") or [])


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def call(payload):
    payload["ctx"] = sign(EMAIL, NOME)
    r = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(urllib.request.urlopen(r, context=ctx, timeout=170).read().decode("utf-8", "replace"))
    except Exception as e:
        return {"_erro": str(e)}


def t1_put(row):
    return tbl("TablesMaestro1", {"TTableMaestro": row}, "PUT").strip().strip('"')


def t1_del(chave):
    tbl("TablesMaestro1", {"Chave": chave}, "DELETE")


o = io.open("iag40_e2e_out.txt", "w", encoding="utf-8")
res = {}
sfx = hex(int(time.time()))[2:].upper()[:8]
pac = "PAC-REGIAG40" + sfx
rc = "RC-REGIAG40" + sfx + "-01"
chave = None
chaves21 = []
try:
    row = {"Chave": "", "Campo26": rc, "Campo27": "[TESTE REG] Monitor 24 polegadas", "Campo28": "2", "Campo29": "media",
           "Campo30": "1800.00", "Campo31": "TI-100", "Campo32": NOME, "Campo33": "Aguardando Aprovador Indicado",
           "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo35": "2026-12-20", "Campo38": "UN", "Campo42": "Jesse Guimarães",
           "Campo48": "[TESTE REG] reposicao", "Campo51": EMAIL, "Campo52": pac}
    chave = t1_put(row)
    res["criou_rc"] = bool(chave)
    o.write("RC criada chave=%s rc=%s\n" % (chave, rc))
    time.sleep(3)

    # 1) listar minhas requisicoes
    L = call({"acao": "ListarMinhasRequisicoes"})
    o.write("\nListarMinhasRequisicoes -> %s\n" % json.dumps(L, ensure_ascii=False)[:900])
    reqs = json.loads(L.get("requisicoes_json") or "[]") if L.get("ok") == "S" else []
    minha = next((x for x in reqs if x.get("pacote") == pac), None)
    res["listou_minha"] = minha is not None
    res["tem_trilha"] = bool(minha and minha.get("trilha"))
    res["pode_editar_pendente"] = bool(minha and minha.get("pode_editar") is True)
    o.write("\nminha=%s\n" % json.dumps(minha, ensure_ascii=False)[:600])

    # 2) sem ctx -> negado
    r_sem = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps({"acao": "ListarMinhasRequisicoes"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        sem = json.loads(urllib.request.urlopen(r_sem, context=ctx, timeout=90).read().decode())
    except Exception as e:
        sem = {"_erro": str(e)}
    res["sem_ctx_negado"] = sem.get("ok") == "N"
    o.write("\nsem ctx -> %s\n" % json.dumps(sem, ensure_ascii=False)[:200])

    # 3) editar enquanto pendente
    E = call({"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "3", "valor": "2700.00", "justificativa": "[TESTE REG] reposicao revisada", "need": "25/12/2026"}})
    o.write("\nEditarRC pendente -> %s\n" % json.dumps(E, ensure_ascii=False)[:600])
    res["editou_pendente"] = E.get("ok") == "S"
    res["avisou_aprovador"] = E.get("aprovador_avisado") == "S"
    mud = json.loads(E.get("mudancas_json") or "{}") if E.get("ok") == "S" else {}
    res["mudancas_registradas"] = "qtd" in mud and "valor" in mud

    # 4) confirma persistencia e trilha RCEditada na Table 21
    time.sleep(3)
    linha = next((x for x in tbl_lista(1, rc) if str(x.get("Chave")) == chave), {})
    res["qtd_persistida"] = str(linha.get("Campo28", "")).startswith("3")
    evs = [x for x in tbl_lista(21, pac) if str(x.get("Campo26")) == pac]
    for x in evs:
        chaves21.append(str(x.get("Chave")))
    res["historico_rceditada"] = any(str(x.get("Campo27")) == "RCEditada" for x in evs)
    res["aviso_aprovador_evento"] = any(str(x.get("Campo27")) == "AvisoAprovadorEdicao" for x in evs)
    o.write("\neventos Table21: %s\n" % [x.get("Campo27") for x in evs])

    # 5) aprova (status 'Aberto') -> EditarRC deve recusar no backend
    linha2 = dict(linha)
    linha2["Campo33"] = "Aprovada"
    t1_put(linha2)
    time.sleep(3)
    E2 = call({"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "9"}})
    o.write("\nEditarRC apos aprovada -> %s\n" % json.dumps(E2, ensure_ascii=False)[:300])
    res["recusa_apos_aprovada"] = E2.get("ok") == "N"

    # 6) editar RC de outro usuario -> negado (ctx de outro email)
    other = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps({"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "1"}, "ctx": sign("outro.usuario@teste.local", "Outro")}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        oth = json.loads(urllib.request.urlopen(other, context=ctx, timeout=90).read().decode())
    except Exception as e:
        oth = {"_erro": str(e)}
    res["recusa_outro_usuario"] = oth.get("ok") == "N"
    o.write("\nEditarRC outro usuario -> %s\n" % json.dumps(oth, ensure_ascii=False)[:200])
finally:
    if chave:
        try:
            t1_del(chave)
        except Exception as e:
            o.write("\nlimpeza RC falhou: %s\n" % e)
    for k in chaves21:
        try:
            tbl("TablesMaestro21", {"Chave": k}, "DELETE")
        except Exception:
            pass
    o.write("\nLIMPEZA: RC chave=%s + %d eventos Table21\n" % (chave, len(chaves21)))

o.write("\n== RESULTADO ==\n")
todos = all(res.get(k) for k in ("criou_rc", "listou_minha", "tem_trilha", "pode_editar_pendente", "sem_ctx_negado", "editou_pendente", "avisou_aprovador", "mudancas_registradas", "qtd_persistida", "historico_rceditada", "aviso_aprovador_evento", "recusa_apos_aprovada", "recusa_outro_usuario"))
for k, v in res.items():
    o.write("  %s: %s\n" % (k, v))
o.write("\nTODOS OS CRITERIOS: %s\n" % todos)
o.close()
print("DONE todos=%s" % todos)
