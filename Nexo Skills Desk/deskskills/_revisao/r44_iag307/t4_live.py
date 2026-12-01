# -*- coding: utf-8 -*-
"""R44 / IAG-307 - teste ao vivo no hmg (webhook real da Central de Compradores 8545).
Cria dados [TESTE REG] proprios (RFQ T26 + RC T1 + 2 propostas T7), roda o fluxo completo e LIMPA tudo no finally
(linhas das Tables 1/7/26 e eventos PARECER:<rfq de teste> da T21). Requisitante autorizado x outro usuario sem acesso.
Uso: python t4_live.py [--manter]   (--manter nao apaga, para olhar a tela)"""
import base64, json, os, sys, time
from _nx import Nexo
from _env import OUT

N = Nexo("hmg")
RES = []
TS = str(int(time.time()))
RFQ = "RFQ-TESTEREG307-%s-01" % TS
RC = "RC-TESTEREG307-%s-01" % TS
REQ_EM, REQ_NM = "regressao.iag307.req@teste.local", "Requisitante Reg307"
OUT_EM = "regressao.iag307.outro@teste.local"
CRIADOS = []  # (tid, chave)


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:220]) if det else ""))
    sys.stdout.flush()


def call(payload, ctx):
    p = dict(payload, acao="ParecerTecnico", ctx=ctx)
    r = N.call("minhas", p)
    try:
        r["_d"] = json.loads(r.get("dados_json") or "{}")
    except Exception:
        r["_d"] = {}
    return r


def criar(tid, row):
    c, t = N.put(tid, dict(row, Chave=""))
    assert c == 200 and "erro" not in t[:40], "PUT T%d falhou (permissao da chave de API?): %s %s" % (tid, c, t)
    try:
        ch = json.loads(t).get("Chave") or (json.loads(t).get("TTableMaestro") or {}).get("Chave")
    except Exception:
        ch = None
    return ch, t


def achar_chave(tid, campo, valor, ini, n=80):
    for k in range(ini, ini + n):
        r = N.um(tid, k)
        if r and str(r.get(campo, "")) == valor:
            return k
    return None


MASTER = N.sign(N.master, "Master Reg307")
REQ = N.sign(REQ_EM, REQ_NM)
OUTRO = N.sign(OUT_EM, "Outro Reg307")
manter = "--manter" in sys.argv
base_chave = None
try:
    # ------------------------------------------------------------ smoke das acoes existentes (nao quebrou nada)
    r = N.call("minhas", {"acao": "ListarMinhasRequisicoes", "ctx": MASTER})
    ok("existente: ListarMinhasRequisicoes ok", r.get("ok") == "S", r.get("erro"))
    r = N.call("minhas", {"acao": "HomePerfil", "ctx": MASTER})
    ok("existente: HomePerfil ok", r.get("ok") == "S", r.get("erro"))
    r = N.call("minhas", {"acao": "ListarPerfis", "ctx": MASTER})
    ok("existente: ListarPerfis ok", r.get("ok") == "S", r.get("erro"))
    import requests
    pg = requests.get(N.frames["minhas"] + "&_v=%s" % TS, timeout=90).text
    if pg.strip().startswith("{"):
        try:
            j = json.loads(pg)
            pg = base64.b64decode(j.get("BASE64") or j.get("base64") or "").decode("utf-8", "replace") or pg
        except Exception:
            pass
    ok("tela servida tem a aba Parecer tecnico", "tb_parecer" in pg and "ptCarregar" in pg and "tb_minhas" in pg, len(pg))

    # ------------------------------------------------------------ so leitura (nada gravado): guard e negativas numa RFQ real
    d0 = N.call("rfq", {"acao": "Listar", "ctx": MASTER})
    reais = json.loads(d0.get("dados_json") or "{}").get("rfqs", [])
    real = next((x["rfq"] for x in reais if x.get("propostas")), reais[0]["rfq"] if reais else "")
    for nome, c in (("sem ctx", ""), ("forjado", MASTER + "x"), ("expirado", N.sign(N.master, ttl=-10)), ("segredo errado", N.sign(N.master, secret="nxk_errado"))):
        r = call({"op": "consultar", "chaveRFQ": real}, c)
        ok("[leitura] guard nega %s" % nome, r.get("ok") == "N" and "Sessao" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "listar"}, OUTRO)
    ok("[leitura] listar de usuario sem parecer vem vazio", r.get("ok") == "S" and r["_d"].get("pareceres") == [], r.get("erro") or r["_d"])
    r = call({"op": "abrir", "chaveRFQ": real}, OUTRO)
    ok("[leitura] usuario sem acesso NAO abre parecer", r.get("ok") == "N" and "acesso" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "solicitar", "chaveRFQ": real}, OUTRO)
    ok("[leitura] usuario sem perfil de Compras NAO solicita", r.get("ok") == "N" and "permiss" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "consultar", "chaveRFQ": "RFQ-NAO-EXISTE-307"}, MASTER)
    ok("[leitura] consultar RFQ inexistente", r.get("ok") == "N" and "nao encontrada" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "consultar", "chaveRFQ": real}, MASTER)
    ok("[leitura] Compras consulta RFQ real", r.get("ok") == "S" and r["_d"].get("existe") in (True, False), r.get("erro") or {k: r["_d"].get(k) for k in ("existe", "status")})
    r = call({"op": "remover_anexo", "chaveRFQ": real, "id": "x"}, OUTRO)
    ok("[leitura] usuario sem acesso NAO remove anexo", r.get("ok") == "N" and "acesso" in str(r.get("erro")), r.get("erro"))
    if "--leitura" in sys.argv:
        raise SystemExit("so leitura")

    # ------------------------------------------------------------ dados de teste
    ch26, raw = criar(26, {"Campo26": RC, "Campo27": RFQ, "Campo28": "[TESTE REG] Notebook para parecer", "Campo29": "1", "Campo30": "media",
                           "Campo31": "5000.00", "Campo33": "Aprovado", "Campo34": REQ_NM, "Campo38": "TI e Tecnologia", "Campo39": "UN", "Campo52": REQ_EM})
    print("  PUT T26 resposta:", raw[:120])
    if not ch26:
        d0 = N.call("rfq", {"acao": "Listar", "ctx": MASTER})
        rf = [x for x in json.loads(d0.get("dados_json") or "{}").get("rfqs", []) if x.get("rfq") == RFQ]
        ch26 = rf[0]["chave"] if rf else None
    assert ch26, "nao achei a chave da RFQ de teste"
    ch26 = int(ch26)
    base_chave = ch26
    CRIADOS.append((26, ch26))
    ch1, _ = criar(1, {"Campo26": RC, "Campo27": "[TESTE REG] Notebook para parecer", "Campo28": "1", "Campo30": "5000.00", "Campo32": REQ_NM,
                       "Campo33": "Aprovado", "Campo51": REQ_EM, "Campo52": RC})
    ch1 = int(ch1 or achar_chave(1, "Campo26", RC, ch26))
    CRIADOS.append((1, ch1))
    chp = []
    for nm, preco, prazo in (("[TESTE REG] Fornecedor Alfa", "4800.00", "10 dias"), ("[TESTE REG] Fornecedor Beta", "4300.00", "25 dias")):
        c, _ = criar(7, {"Campo26": RFQ, "Campo27": "", "Campo28": nm, "Campo29": prazo, "Campo30": "30 dias", "Campo31": "proposta de teste",
                         "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada", "Campo34": preco, "Campo39": "BRL"})
        c = int(c or achar_chave(7, "Campo28", nm, ch26))
        CRIADOS.append((7, c))
        chp.append(str(c))
    print("  dados de teste: T26 %s | T1 %s | T7 %s" % (ch26, ch1, chp))

    # ------------------------------------------------------------ guard / acesso
    for nome, c in (("sem ctx", ""), ("forjado", REQ + "x"), ("expirado", N.sign(REQ_EM, ttl=-10)), ("segredo errado", N.sign(REQ_EM, secret="nxk_errado"))):
        r = call({"op": "abrir", "chaveRFQ": RFQ}, c)
        ok("guard nega %s" % nome, r.get("ok") == "N" and "Sessao" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "solicitar", "chaveRFQ": RFQ, "ambiente": "iagenticshmg"}, REQ)
    ok("requisitante (sem perfil) NAO solicita parecer", r.get("ok") == "N" and "permiss" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "abrir", "chaveRFQ": RFQ}, REQ)
    ok("abrir antes da solicitacao e negado", r.get("ok") == "N", r.get("erro"))

    # ------------------------------------------------------------ Compras solicita
    r = call({"op": "solicitar", "chaveRFQ": RFQ, "mensagem": "[TESTE REG] Avalie se atende a norma <NR-10>", "ambiente": "iagenticshmg"}, MASTER)
    ok("Compras (master) solicita o parecer", r.get("ok") == "S" and r["_d"].get("ciclo") == 1 and r["_d"].get("requisitante_email") == REQ_EM, r)
    ok("sem SMTP no hmg: notificacao simulada", r["_d"].get("notificacao") in ("simulado", "email"), r["_d"].get("notificacao"))
    r = call({"op": "solicitar", "chaveRFQ": RFQ}, MASTER)
    ok("solicitar de novo e idempotente", r.get("ok") == "S" and r["_d"].get("ja_pendente") == "S", r["_d"])

    # ------------------------------------------------------------ requisitante autorizado x outro
    r = call({"op": "listar"}, REQ)
    ok("Minhas requisicoes/listar: requisitante ve o pendente", r.get("ok") == "S" and any(x["rfq"] == RFQ and x["status"] == "pendente" for x in r["_d"].get("pareceres", [])), r.get("erro"))
    r = call({"op": "listar"}, OUTRO)
    ok("outro usuario nao ve o parecer na lista", r.get("ok") == "S" and not any(x["rfq"] == RFQ for x in r["_d"].get("pareceres", [])))
    for opx in ("abrir", "salvar", "anexar", "devolver"):
        r = call({"op": opx, "chaveRFQ": RFQ, "resultado": "aprovado", "nome": "a.pdf", "base64": "QUJD", "alvo": "GERAL"}, OUTRO)
        ok("outro usuario sem acesso NAO faz '%s'" % opx, r.get("ok") == "N" and "acesso" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "consultar", "chaveRFQ": RFQ}, REQ)
    ok("requisitante NAO usa a consulta de Compras", r.get("ok") == "N")
    r = call({"op": "abrir", "chaveRFQ": RFQ}, REQ)
    props = r["_d"].get("propostas", [])
    ok("requisitante abre e ve as 2 propostas", r.get("ok") == "S" and sorted(p["chave"] for p in props) == sorted(chp), [p["fornecedor"] for p in props])
    ok("mensagem de Compras preservada (com < >)", "<NR-10>" in r["_d"].get("parecer", {}).get("mensagem", ""), r["_d"].get("parecer", {}).get("mensagem"))

    # ------------------------------------------------------------ comentario por fornecedor + anexos
    a, b = chp
    r = call({"op": "salvar", "chaveRFQ": RFQ, "geral": "[TESTE REG] rascunho", "forn": {a: {"comentario": "Atende"}, b: {"comentario": "Prazo longo"}}}, REQ)
    ok("salvar rascunho com comentario por fornecedor", r.get("ok") == "S" and r["_d"].get("fornecedores_comentados") == 2, r)
    pdf = base64.b64encode(b"%PDF-1.4\n% [TESTE REG] laudo tecnico\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n").decode()
    r = call({"op": "anexar", "chaveRFQ": RFQ, "alvo": b, "nome": "Laudo técnico Beta.pdf", "tipo": "application/pdf", "base64": "data:application/pdf;base64," + pdf}, REQ)
    ok("anexar laudo no fornecedor Beta", r.get("ok") == "S" and any(x["alvo"] == b for x in r["_d"].get("anexos", [])), r.get("erro") or r["_d"])
    r = call({"op": "anexar", "chaveRFQ": RFQ, "alvo": "GERAL", "nome": "especificacao.txt", "tipo": "text/plain", "base64": base64.b64encode(b"[TESTE REG] especificacao").decode()}, REQ)
    ok("anexar especificacao geral", r.get("ok") == "S" and len(r["_d"].get("anexos", [])) == 2, r.get("erro") or r["_d"])
    r = call({"op": "anexar", "chaveRFQ": RFQ, "alvo": "GERAL", "nome": "x.exe", "base64": pdf}, REQ)
    ok("tipo .exe recusado", r.get("ok") == "N", r.get("erro"))
    r = call({"op": "abrir", "chaveRFQ": RFQ}, REQ)
    an = r["_d"].get("anexos", [])
    ok("reabrir traz rascunho e 2 anexos com link", r["_d"].get("parecer", {}).get("geral") == "[TESTE REG] rascunho" and len(an) == 2 and all(x.get("url", "").startswith("https://") for x in an), an)
    if an:
        try:
            dl = requests.get(an[0]["url"], timeout=60)
            ok("link do anexo baixa o arquivo", dl.status_code == 200 and len(dl.content) > 0, "%s %d bytes" % (dl.status_code, len(dl.content)))
        except Exception as e:
            ok("link do anexo baixa o arquivo", False, e)

    # ------------------------------------------------------------ devolver
    r = call({"op": "devolver", "chaveRFQ": RFQ, "resultado": "reprovado", "geral": ""}, REQ)
    ok("reprovado sem comentario geral recusado", r.get("ok") == "N" and "comentario" in str(r.get("erro")), r.get("erro"))
    r = call({"op": "devolver", "chaveRFQ": RFQ, "resultado": "aprovado_ressalvas", "geral": "[TESTE REG] Beta atende, mas o prazo e longo",
              "forn": {a: {"comentario": "Atende"}, b: {"comentario": "Prazo longo; ver laudo"}}}, REQ)
    ok("devolver para Compras: aprovado com ressalvas", r.get("ok") == "S" and r["_d"].get("resultado") == "aprovado_ressalvas", r)
    r = call({"op": "devolver", "chaveRFQ": RFQ, "resultado": "aprovado"}, REQ)
    ok("segundo envio recusado", r.get("ok") == "N", r.get("erro"))
    r = call({"op": "salvar", "chaveRFQ": RFQ, "geral": "mudar"}, REQ)
    ok("nao edita depois de devolver", r.get("ok") == "N", r.get("erro"))
    r = call({"op": "consultar", "chaveRFQ": RFQ}, MASTER)
    d = r["_d"]
    ok("Compras ve resultado, comentarios por fornecedor e anexos", r.get("ok") == "S" and d.get("status") == "devolvido" and d.get("resultado") == "aprovado_ressalvas"
       and d.get("forn", {}).get(b, {}).get("comentario") == "Prazo longo; ver laudo" and len(d.get("anexos", [])) == 2, d)
    r = call({"op": "consultar", "chaveRFQ": RFQ}, OUTRO)
    ok("usuario sem perfil de Compras nao consulta", r.get("ok") == "N", r.get("erro"))
    dz = N.call("rfq", {"acao": "Dossie", "chaveRFQ": RFQ, "ctx": MASTER})
    ok("dossie existente continua abrindo a RFQ de teste", dz.get("ok") == "S", dz.get("erro"))
except SystemExit:
    pass
except Exception as e:
    ok("execucao do teste", False, "%s: %s" % (type(e).__name__, str(e)[:300]))
finally:
    if manter:
        print("--manter: dados de teste mantidos:", CRIADOS, RFQ)
    else:
        # eventos PARECER:<rfq de teste> na T21 (chaves maiores que a primeira linha criada)
        ev = []
        if base_chave:
            vazio = 0
            k = base_chave
            while vazio < 40 and k < base_chave + 400:
                k += 1
                row = N.um(21, k)
                if not row:
                    vazio += 1
                    continue
                vazio = 0
                if str(row.get("Campo26", "")) == "PARECER:" + RFQ:
                    ev.append(k)
        for k in ev:
            CRIADOS.append((21, k))
        apagados = []
        for tid, k in CRIADOS:
            c, t = N.delete(tid, k)
            apagados.append((tid, k, c))
        resid = [(tid, k) for tid, k in CRIADOS if N.um(tid, k)]
        ok("limpeza: %d linhas de teste apagadas (eventos T21: %d), residuo 0" % (len(CRIADOS), len(ev)), not resid, resid or apagados)
    falhas = [n for n, c in RES if not c]
    print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
    open(os.path.join(OUT, "t4_live_ultimo.txt"), "w", encoding="utf-8").write(
        "\n".join(("[PASS] " if c else "[FAIL] ") + n for n, c in RES) + "\n%d/%d PASS\n" % (len(RES) - len(falhas), len(RES)))
    sys.exit(1 if falhas else 0)
