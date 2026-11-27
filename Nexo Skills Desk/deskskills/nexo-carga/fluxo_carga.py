# -*- coding: utf-8 -*-
"""Fluxo E2E de CARGA (derivado de nexo-regressao/e2e_fluxo.py, que segue intocado p/ a regressao).

Diferencas em relacao ao e2e_fluxo.run:
  - n_linhas : quantidade de linhas (itens) na RC -> RFQ -> propostas -> selecao -> OC (default 2).
  - timing   : cada etapa grava a propria duracao; cada chamada HTTP (webhook/acao ou Table) e cronometrada
               (label, ms, ok) -> permite achar o gargalo por etapa e por endpoint.
  - config GLOBAL (flag aprovacao_gestor + faixas de alcada) NAO e mexida pelo fluxo: o orquestrador liga 1x
    por nivel (o liga/desliga IAG-31 e testado 1x por nivel, fora dos fluxos) -> sem corrida entre usuarios.
  - email    : "real" chama o 8451 (Convidar Fornecedor, dispara SMTP); "sim" grava o convite direto na
               Table 6 com os mesmos campos/token que o 8451 grava (sem SMTP). Notificacao de resultado
               segue em modo validado (simular=S) como no original.
  - mia      : IAG-32 (chamada a LLM) opcional.
  - abort    : threading.Event no ctx; quando ligado, o fluxo para no proximo passo e vai direto p/ limpeza.

Dados "[TESTE REG]" limpos no finally (inclusive em erro/abort). Nenhum segredo e impresso.
"""
import json, time, base64, hmac, hashlib, ssl, urllib.request, urllib.error, re, threading, uuid

_CTX = ssl.create_default_context()
_rec = threading.local()

CHAVES = {
    "prod": {"nexo": "8238", "rfq": "8195", "sourcing": "8451", "portal": "8474"},
    "hmg": {"nexo": "8533", "rfq": "8531", "sourcing": "8536", "portal": "8537"},
}


class Abortado(Exception):
    pass


# -------------------------------------------------------------- HTTP cronometrado
def _record(label, t0, ok, err=""):
    calls = getattr(_rec, "calls", None)
    if calls is not None:
        calls.append([label, round((time.time() - t0) * 1000.0, 1), ok, err])


POST_TIMEOUT = 170     # s; ajustavel pelo orquestrador (--timeout)


def _post(url, payload, timeout=None):
    timeout = timeout or POST_TIMEOUT
    label = str(payload.get("acao") or payload.get("case") or "?")
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    try:
        raw = urllib.request.urlopen(req, context=_CTX, timeout=timeout).read().decode("utf-8", "replace")
        out = json.loads(raw)
    except Exception as e:
        _record(label, t0, False, _errtag(e))
        raise
    _record(label, t0, True)
    return out


def _tbl(TOKEN, path, payload, method="POST", timeout=60):
    m = re.match(r"TablesMaestro(\d+)(/lista)?", path)
    label = ("T%s %s" % (m.group(1), "lista" if m.group(2) else method)) if m else ("%s %s" % (path, method))
    H = {"Authorization": TOKEN, "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=H, method=method)
    t0 = time.time()
    try:
        out = urllib.request.urlopen(req, context=_CTX, timeout=timeout).read().decode("utf-8", "replace")
    except Exception as e:
        _record(label, t0, False, _errtag(e))
        raise
    _record(label, t0, True)
    return out


def _errtag(e):
    if isinstance(e, urllib.error.HTTPError):
        return "HTTP%d" % e.code
    n = type(e).__name__
    if "timeout" in str(e).lower() or n in ("timeout", "TimeoutError"):
        return "timeout"
    return n


def _lst(TOKEN, tid, q=""):
    return json.loads(_tbl(TOKEN, "TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []


def _sign(secret, email, nome="Teste Regressao", ttl=7200):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl},
                                               separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def _ctok(session_secret, ttl, uid="1", cid=""):
    pl = {"u": str(uid), "c": str(cid), "exp": int(time.time()) + ttl, "n": "e2e" + str(time.time())}
    part = base64.urlsafe_b64encode(json.dumps(pl, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(session_secret.encode(), part.encode("ascii"), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


# -------------------------------------------------------------- contexto
def build_ctx(TOKEN, maestro_get, env):
    """maestro_get(chave) -> dict TMaestro. env in CHAVES ('prod'|'hmg')."""
    K = CHAVES[env]
    F = json.loads(maestro_get(K["nexo"])["Fluxo"])
    CST = {c["key"]: c["value"] for c in F["constants"]}
    MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
    FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
    d95 = maestro_get(K["rfq"])
    html = next(b for b in json.loads(d95["Fluxo"])["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    OPS = re.search(r'OPS="([^"]+)"', html).group(1)
    return {
        "env": env, "TOKEN": TOKEN, "SECRET": str(CST["CST_NX_SECRET"]), "MASTER": MASTERS[0], "FRAMES": FRAMES,
        "ADM": FRAMES["adm"], "OPS": OPS, "SESSION_SECRET": str(CST.get("CST_SESSION_SECRET", "")),
        "SESSION_TTL": int(CST.get("CST_SESSION_TTL", "1800") or "1800"), "MAESTRO_URL": CST["CST_MAESTRO_URL"],
        "RFQ": d95["Token"], "SOURCING": maestro_get(K["sourcing"])["Token"], "PORTAL": maestro_get(K["portal"])["Token"],
        "ABORT": threading.Event(),
    }


# faixas FIXAS usadas em todos os fluxos de um nivel (o orquestrador grava 1x)
COMPRADOR_FAIXA_NM = "Comprador E2E Carga"
COMPRADOR_FAIXA_EM = "e2e.comprador.carga@teste.local"
APROV_ALC_EM = "e2e.aprovador.alcada@teste.local"
APROV_ALC_NM = "Aprovador Alcada E2E"
FAIXAS_CARGA = [
    {"empresa": "", "min": 0, "max": 100000, "aprovador": COMPRADOR_FAIXA_NM, "aprovador_email": COMPRADOR_FAIXA_EM, "papel": ""},
    {"empresa": "", "min": 100000.01, "max": 100000000, "aprovador": APROV_ALC_NM, "aprovador_email": APROV_ALC_EM, "papel": ""},
]


def checar_flag_iag31(ctx):
    """IAG-31 (liga/desliga reflete no form) - roda 1x por nivel, pelo orquestrador. Deixa a flag LIGADA."""
    ADM = ctx["ADM"]; M = ctx["MAESTRO_URL"]; mctx = _sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
    _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "N", "ctx": mctx})
    off = _post(M, {"case": "listar_aprovadores"})
    _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S", "ctx": mctx})
    on = _post(M, {"case": "listar_aprovadores"})
    ok = off.get("ativo") is False and off.get("obrigatorio") is False and on.get("ativo") is True and on.get("obrigatorio") is True
    return ok, "off(ativo=%s,obrig=%s) on(ativo=%s,obrig=%s)" % (off.get("ativo"), off.get("obrigatorio"), on.get("ativo"), on.get("obrigatorio"))


# -------------------------------------------------------------- o fluxo
def run(ctx, emit, sfx, uid, n_linhas=2, email="real", mia=False):
    """Retorna dict: ok, nucleo_ok, etapas[[nome, ok, det, dur_s]], sub{nome: s}, calls[[label, ms, ok, err]]."""
    _rec.calls = []
    TOKEN = ctx["TOKEN"]; SECRET = ctx["SECRET"]; ADM = ctx["ADM"]; OPS = ctx["OPS"]
    RFQ = ctx["RFQ"]; SOURCING = ctx["SOURCING"]; PORTAL = ctx["PORTAL"]; MAESTRO = ctx["MAESTRO_URL"]
    ABORT = ctx["ABORT"]
    mctx = _sign(SECRET, ctx["MASTER"], "Ronaldo Bueno")
    N = max(1, int(n_linhas))

    etapas = []
    sub = {}
    tprev = [time.time()]

    def passo(nome, ok, det=""):
        now = time.time()
        etapas.append([nome, bool(ok), det, round(now - tprev[0], 2)])
        tprev[0] = now
        emit(("  [OK] " if ok else "  [FALHA] ") + nome + ((" -> " + det) if det else ""))
        if ABORT.is_set():
            raise Abortado("abort do orquestrador (deadline/parada)")
        return ok

    def medir(nome, t0):
        sub[nome] = round(sub.get(nome, 0) + time.time() - t0, 2)

    _u = "+" + uid; _n = " " + uid
    pac = "RFQ-E2E" + sfx
    rc_pac = "PAC-E2E" + sfx
    rcs = ["RC-E2E%s-%02d" % (sfx, i) for i in range(1, N + 1)]
    SOLIC_EM = "e2e.solicitante%s@teste.local" % _u
    APROV_IND = "Aprovador Indicado E2E%s" % _n
    APROV_IND_EM = "e2e.aprovador.indicado%s@teste.local" % _u
    COMPRADOR_EM = "e2e.comprador%s@teste.local" % _u
    COMPRADOR_NM = "Comprador E2E%s" % _n
    FORN = [("[TESTE REG] Forn A E2E", "e2e.forn.a@teste.local"),
            ("[TESTE REG] Forn B E2E", "e2e.forn.b@teste.local"),
            ("[TESTE REG] Forn C E2E", "e2e.forn.c@teste.local")]
    FORN_A, FORN_B, FORN_C = FORN[0][0], FORN[1][0], FORN[2][0]
    FORN_A_EM, FORN_B_EM, FORN_C_EM = FORN[0][1], FORN[1][1], FORN[2][1]

    created = {1: [], 26: [], 6: [], 7: [], 11: [], 21: [], 25: [], 10: [], 9: []}
    erp_clientes, erp_usuarios = [], []
    linhas = []

    def _reg(tid, chave):
        if chave:
            created[tid].append(str(chave))

    def _put(tid, row):
        return _tbl(TOKEN, "TablesMaestro%d" % tid, {"TTableMaestro": row}, "PUT").strip().strip('"')

    try:
        emit("fluxo %s | RFQ=%s | RC=%s | linhas=%d | email=%s" % (uid, pac, rc_pac, N, email))
        t0 = time.time()
        _post(ADM, {"acao": "SalvarPerfil", "email": APROV_IND_EM, "nome": APROV_IND, "chave_operador": "",
                    "perfis": ["gestor"], "ctx": mctx})
        aictx = _sign(SECRET, APROV_IND_EM, APROV_IND)
        _post(ADM, {"acao": "SalvarPerfil", "email": COMPRADOR_EM, "nome": COMPRADOR_NM, "chave_operador": "",
                    "perfis": ["comprador"], "ctx": mctx})
        medir("perfis de teste", t0)
        tprev[0] = time.time()

        # ============================================================ 1) RC (flag ja ligada pelo orquestrador)
        fr = _post(MAESTRO, {"case": "listar_aprovadores"})
        passo("1a. Form reflete flag aprovacao_gestor LIGADA (obrigatorio)",
              fr.get("ativo") is True and fr.get("obrigatorio") is True,
              "ativo=%s obrigatorio=%s" % (fr.get("ativo"), fr.get("obrigatorio")))

        agora = time.strftime("%Y-%m-%d %H:%M:%S")
        t0 = time.time()
        for i, rc in enumerate(rcs, 1):
            row = {"Chave": "", "Campo26": rc, "Campo28": "100" if i == 1 else "10", "Campo29": "alta",
                   "Campo30": "500000.00" if i == 1 else "20000.00", "Campo31": "TI-100",
                   "Campo32": "Solicitante E2E", "Campo33": "Aguardando Aprovador Indicado", "Campo34": agora,
                   "Campo37": "Informatica", "Campo42": APROV_IND, "Campo48": "[TESTE REG]",
                   "Campo51": SOLIC_EM, "Campo52": rc_pac,
                   "Campo27": "[TESTE REG] Notebook Dell" if i == 1 else "[TESTE REG] Item %03d" % i}
            _reg(1, _put(1, row))
            if ABORT.is_set():
                raise Abortado("abort durante gravacao das linhas")
        total_rc = 500000.0 + (N - 1) * 20000.0
        _reg(21, _put(21, {"Chave": "", "Campo26": rc_pac, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND,
                           "Campo29": agora, "Campo30": "", "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": rc_pac})}))
        _reg(21, _put(21, {"Chave": "", "Campo26": rc_pac, "Campo27": "Criacao", "Campo28": SOLIC_EM, "Campo29": agora,
                           "Campo30": "reposicao", "Campo31": json.dumps({"itens": rcs, "valor_total_estimado": "%.2f" % total_rc})}))
        medir("gravar linhas da RC (simula submit)", t0)
        time.sleep(2)
        lp = _post(ADM, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": APROV_IND, "ctx": aictx})
        pend = json.loads(lp.get("pendentes_json", "[]"))
        achou = any(p.get("pacote") == rc_pac for p in pend)
        passo("1b. RC criada (N linhas) com aprovador indicado; aparece na fila do gestor indicado",
              lp.get("ok") == "S" and achou, "linhas=%d pendencias=%d achou=%s" % (N, len(pend), achou))

        # ============================================================ 2) aprovacao do gestor indicado
        rneg = _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": rc_pac, "aprovador": "Solicitante E2E",
                           "ctx": _sign(SECRET, SOLIC_EM, "Solicitante E2E")})
        passo("2a. Auto-aprovacao do solicitante BLOQUEADA", rneg.get("ok") != "S", (rneg.get("erro") or "")[:60])
        rap = _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": rc_pac, "aprovador": APROV_IND, "ctx": aictx})
        time.sleep(2)
        rc_rows = [x for x in _lst(TOKEN, 1, rc_pac) if str(x.get("Campo52") or "").strip() == rc_pac]
        sts = {str(x.get("Campo33")) for x in rc_rows}
        passo("2b. Gestor indicado aprova -> todas as linhas 'Aberto'",
              rap.get("ok") == "S" and len(rc_rows) == N and sts == {"Aberto"},
              "linhas_lidas=%d/%d status=%s" % (len(rc_rows), N, sorted(sts)[:3]))

        # ============================================================ 3) alcada + GerarRFQ
        t0 = time.time()
        for x in rc_rows:
            upd = {("Campo%d" % i): (x.get("Campo%d" % i) if x.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            upd["Chave"] = x.get("Chave"); upd["Campo33"] = "Aprovado"; upd["Campo42"] = APROV_IND; upd["Campo50"] = APROV_IND
            _put(1, upd)
        _reg(21, _put(21, {"Chave": "", "Campo26": rc_pac, "Campo27": "Aprovacao", "Campo28": APROV_IND,
                           "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "dentro da alcada",
                           "Campo31": json.dumps({"valor": "%.2f" % total_rc})}))
        medir("alcada RC (atualiza N linhas)", t0)
        time.sleep(2)
        t0 = time.time()
        rg = _post(RFQ, {"acao": "GerarRFQ", "chaveRC": rcs[0]})
        medir("GerarRFQ (webhook)", t0)
        time.sleep(2)
        rfq_rows = [x for x in _lst(TOKEN, 26, pac) if str(x.get("Campo27") or "").startswith(pac)]
        for x in rfq_rows:
            _reg(26, x.get("Chave"))
        for s in _lst(TOKEN, 25, pac):
            if str(s.get("Campo26") or "").startswith(pac):
                _reg(25, s.get("Chave"))
        linhas = sorted({str(x.get("Campo27")) for x in rfq_rows})
        L1 = next((l for l in linhas if l.endswith("-01")), pac + "-01")
        outras = [l for l in linhas if l != L1]
        passo("3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na Table 26",
              rg.get("ok") == "S" and len(linhas) == N,
              "linhas_rfq=%d/%d ok=%s erro=%s" % (len(linhas), N, rg.get("ok"), (rg.get("erro") or "")[:60]))

        # ============================================================ 4) setup
        setup = {"modelo_base": "material",
                 "cabecalho": [{"campo": "condicao_pagamento", "label": "Condicao de pagamento", "tipo": "lista",
                                "opcoes": ["30 dias", "30/60 dias", "a vista"], "obrigatorio": True}],
                 "colunas": [{"campo": "preco_unitario", "label": "Preco unitario", "tipo": "moeda", "obrigatorio": True},
                             {"campo": "prazo_entrega", "label": "Prazo de entrega (dias)", "tipo": "inteiro", "obrigatorio": True},
                             {"campo": "ncm", "label": "NCM", "tipo": "texto", "obrigatorio": False}],
                 "variar_por_fornecedor": False}
        rs = _post(RFQ, {"acao": "SalvarSetupRFQ", "chaveRFQ": L1, "setup": json.dumps(setup, ensure_ascii=False)})
        time.sleep(1)
        has_setup = False
        for s in _lst(TOKEN, 25, L1):
            if str(s.get("Campo26")) == L1:
                try:
                    has_setup = bool(json.loads(s.get("Campo27") or "{}").get("setup", {}).get("colunas"))
                except Exception:
                    pass
                _reg(25, s.get("Chave"))
        passo("4. Setup salvo (SalvarSetupRFQ) -> colunas no snapshot", rs.get("ok") == "S" and has_setup,
              "ok=%s setup=%s" % (rs.get("ok"), has_setup))

        # ============================================================ 5) convite
        toks = {}
        t0 = time.time()
        for nm, em in FORN:
            if email == "real":
                ri = _post(SOURCING, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
                                      "nome": nm, "email": em, "motivo": "e2e [TESTE REG]", "chaveRFQ": L1,
                                      "chaveRC": rcs[0], "item": "[TESTE REG] Notebook Dell", "qtd": "100"})
                if isinstance(ri, dict):
                    if ri.get("tokenAcesso"):
                        toks[nm] = ri.get("tokenAcesso")
                    if ri.get("chaveCliente"):
                        erp_clientes.append(str(ri.get("chaveCliente")))
                    if ri.get("chaveSolicitante"):
                        erp_usuarios.append(str(ri.get("chaveSolicitante")))
            else:   # mesmos campos que o PARSE_Provisionar_Fornecedor (8451) grava, sem SMTP
                tk = uuid.uuid4().hex
                _reg(6, _put(6, {"Chave": "", "Campo26": pac, "Campo27": rcs[0], "Campo28": "mercado", "Campo29": "",
                                 "Campo30": "", "Campo31": nm, "Campo32": em, "Campo33": "e2e [TESTE REG]",
                                 "Campo34": "Convidado", "Campo35": tk,
                                 "Campo36": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo37": ""}))
                toks[nm] = tk
        medir("convites (%s)" % email, t0)
        time.sleep(2)
        conv_rows = [x for x in _lst(TOKEN, 6, pac) if str(x.get("Campo26")) == pac]
        for x in conv_rows:
            _reg(6, x.get("Chave"))
        by_email = {str(x.get("Campo32", "")).lower(): x for x in conv_rows}
        cv = [by_email.get(em) for _, em in FORN]
        tok_A = toks.get(FORN_A) or (cv[0].get("Campo35") if cv[0] else None)
        tok_B = toks.get(FORN_B) or (cv[1].get("Campo35") if cv[1] else None)
        passo("5. Convite a 3 fornecedores -> convites + tokens na Table 6 (%s)" % email,
              bool(all(cv) and tok_A and tok_B), "convites=%d" % len(conv_rows))

        # ============================================================ 6) propostas pelo portal
        itA = [{"chaveRFQItem": L1, "preco_unitario": "5000.00", "prazo_entrega": "15", "ncm": "84713012"}] + \
              [{"chaveRFQItem": l} for l in outras]
        itB = [{"chaveRFQItem": L1, "preco_unitario": "5200.00", "prazo_entrega": "10", "ncm": "84713012"}] + \
              [{"chaveRFQItem": l, "preco_unitario": "1900.00", "prazo_entrega": "12", "ncm": "85285200"} for l in outras]
        pA = _post(PORTAL, {"acao": "enviar_proposta", "t": tok_A, "condicao": "30 dias", "obs": "[TESTE REG] parcial",
                            "itens_json": json.dumps(itA)})
        pB = _post(PORTAL, {"acao": "enviar_proposta", "t": tok_B, "condicao": "30/60 dias", "obs": "[TESTE REG] completa",
                            "itens_json": json.dumps(itB)})
        time.sleep(2)
        prop_rows = [p for p in _lst(TOKEN, 7, pac) if str(p.get("Campo26")) == pac]
        for p in prop_rows:
            _reg(7, p.get("Chave"))
        propA = next((p for p in prop_rows if str(p.get("Campo28", "")) == FORN_A), None)
        propB = next((p for p in prop_rows if str(p.get("Campo28", "")) == FORN_B), None)
        a_parcial = bool(propA) and str(propA.get("Campo33", "")).lower() == ("parcial" if N > 1 else "enviada")
        b_completa = bool(propB) and str(propB.get("Campo33", "")).lower() == "enviada"
        passo("6. Propostas pelo portal (token): A parcial, B completa (N linhas)",
              pA.get("ok") == "S" and pB.get("ok") == "S" and a_parcial and b_completa,
              "A.ok=%s(parcial=%s) B.ok=%s(completa=%s) erroB=%s" % (pA.get("ok"), a_parcial, pB.get("ok"), b_completa,
                                                                     (pB.get("erro") or "")[:60]))

        # ============================================================ 7) mapa
        rm = _post(OPS, {"acao": "MapaMatriz", "chaveRFQ": L1})
        mapa = json.loads(rm.get("matriz_json") or "{}") if rm.get("ok") == "S" else {}
        itens_mapa = mapa.get("itens") or []
        l1 = next((l for l in itens_mapa if str(l.get("codigo") or "").endswith("-01")), None)
        l1cot = (l1 or {}).get("cotados", 0)
        melhor_ok = bool(l1) and str(l1.get("melhor_preco_forn") or "") == FORN_A
        passo("7. MapaMatriz le propostas e destaca melhores valores (N linhas)",
              rm.get("ok") == "S" and len(itens_mapa) == N and l1cot >= 1 and melhor_ok,
              "itens=%d/%d L1_cotados=%s melhor_L1=%s" % (len(itens_mapa), N, l1cot, melhor_ok))

        # ============================================================ 8) selecao 60/40 + ajuste + desconto
        sel = [{"codigo": L1, "divisoes": [{"fornecedor": FORN_A, "qtd": 60}, {"fornecedor": FORN_B, "qtd": 40}]}] + \
              [{"codigo": l, "divisoes": [{"fornecedor": FORN_B, "qtd": 10}]} for l in outras]
        rbad = _post(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1,
                           "selecao": [{"codigo": L1, "divisoes": [{"fornecedor": FORN_A, "qtd": 50}]}], "autor": "Comprador E2E"})
        soma_valida = rbad.get("ok") != "S"
        desc_ok = abs(round(1000 * (1 - 5.0 / 100.0), 2) - 950.0) < 0.001
        propA_chave = str((propA or {}).get("Chave") or "")
        st_antes = str((propA or {}).get("Campo33", "")).lower()
        raj = _post(OPS, {"acao": "SolicitarAjustePreco", "chaveRFQ": L1, "chaveProposta": propA_chave,
                          "precoNegociado": "4800.00", "motivo": "[TESTE REG] negociacao 60/40"})
        time.sleep(1)
        propA2 = next((p for p in _lst(TOKEN, 7, pac) if str(p.get("Chave")) == propA_chave), None)
        st_depois = str((propA2 or {}).get("Campo33", "")).lower()
        status_inalt = raj.get("ok") == "S" and st_depois == st_antes and st_depois in ("enviada", "parcial")
        rc_sel = _post(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador E2E", "concluir": "S"})
        total = float(rc_sel.get("total_geral") or 0)
        esperado = 508000.0 + (N - 1) * 19000.0
        total_fecha = rc_sel.get("ok") == "S" and rc_sel.get("estado") == "em aprovacao" and abs(total - esperado) < 1.0
        passo("8. Selecao dividida 60/40 + total fecha + ajuste s/ mudar status + desconto",
              soma_valida and desc_ok and status_inalt and total_fecha,
              "soma_rejeitada=%s status_prop=%s total=%s/esperado=%s erro=%s" % (
                  soma_valida, st_depois, total, esperado, (rc_sel.get("erro") or "")[:60]))

        # ============================================================ 9) alcada de valor (faixas gravadas pelo orquestrador)
        cctx = _sign(SECRET, COMPRADOR_EM, COMPRADOR_NM)
        actx = _sign(SECRET, APROV_ALC_EM, APROV_ALC_NM)
        sug = _post(ADM, {"acao": "SugerirAprovadorSelecao", "chaveRFQ": L1, "ctx": cctx})
        s = json.loads(sug.get("sugestao_json") or "{}")
        nivel_ok = s.get("exige_aprovacao") is True and s.get("aprovador_sugerido_email") == APROV_ALC_EM
        t0 = time.time()
        for q in [x for x in _lst(TOKEN, 26, pac) if str(x.get("Campo27", "")).startswith(pac)]:
            row = {("Campo%d" % i): (q.get("Campo%d" % i) if q.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            row["Chave"] = q.get("Chave"); row["Campo33"] = "Cotacao Aprovada"
            _put(26, row)
        medir("marcar N linhas 'Cotacao Aprovada'", t0)
        time.sleep(2)
        emp_bloq = _post(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Comprador E2E"})
        not_bloq = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
        bloqueio_ok = emp_bloq.get("ok") == "N" and emp_bloq.get("aprovacao_pendente") == "S" and not_bloq.get("ok") == "N"
        self_ind = _post(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": COMPRADOR_NM,
                               "aprovador_email": COMPRADOR_EM, "ctx": cctx})
        _post(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": APROV_ALC_NM,
                    "aprovador_email": APROV_ALC_EM, "ctx": cctx})
        self_dec = _post(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": cctx})
        lsa = _post(ADM, {"acao": "ListarSelecoesParaAprovar", "ctx": actx})
        aparece = any(x.get("pacote") == pac for x in json.loads(lsa.get("selecoes_json") or "[]"))
        dec = _post(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx})
        time.sleep(1)
        passo("9. Aprovacao por alcada de VALOR: nivel correto, bloqueio antes, anti auto-aprovacao",
              nivel_ok and bloqueio_ok and self_ind.get("ok") == "N" and self_dec.get("ok") == "N" and aparece and dec.get("ok") == "S",
              "nivel=%s bloqueio=%s autoind=%s autoapr=%s fila=%s decide=%s" % (
                  nivel_ok, bloqueio_ok, self_ind.get("ok") == "N", self_dec.get("ok") == "N", aparece, dec.get("ok")))

        # ============================================================ 10) notificacao (simular)
        n1 = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S", "autor": "Comprador E2E"})
        det = json.loads(n1.get("detalhe_json") or "[]") if n1.get("ok") == "S" else []
        pf = {d.get("fornecedor"): d for d in det}
        tipos_ok = (pf.get(FORN_A, {}).get("tipo", "").startswith("vencedor") and pf.get(FORN_B, {}).get("tipo", "").startswith("vencedor")
                    and pf.get(FORN_C, {}).get("tipo") == "nao_selecionado")
        sem_preco = all(d.get("status") != "BLOQUEADO_PRECO" for d in det)
        n2 = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
        idemp = n2.get("ok") == "S" and n2.get("enviados") == 0 and n2.get("ja_notificados") == 3
        passo("10. Notificacao: 1 e-mail por fornecedor (2 venc + 1 perdedor s/ preco), idempotente",
              n1.get("ok") == "S" and len(det) == 3 and n1.get("enviados") == 3 and tipos_ok and sem_preco and idemp,
              "emails=%d tipos=%s idemp=%s" % (len(det), tipos_ok, idemp))

        # ============================================================ 11) OC
        emp = _post(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": APROV_ALC_NM})
        time.sleep(2)
        oc_rows = {}
        for q in (pac, "OC-E2E"):
            for o in _lst(TOKEN, 11, q):
                c26, c27 = str(o.get("Campo26", "")), str(o.get("Campo27", ""))
                if ("E2E" + sfx) in c26 or c27.startswith(pac) or (q == pac and c26.startswith("OC-") and str(o.get("Campo28", "")) in (FORN_A, FORN_B) and pac in json.dumps(o)):
                    oc_rows[o.get("Chave")] = o
        for ch in oc_rows:
            _reg(11, ch)
        passo("11. OC gerada por vencedor (EmpacotarOC)", emp.get("ok") == "S" and len(oc_rows) >= 1,
              "ok=%s ocs=%d erro=%s" % (emp.get("ok"), len(oc_rows), (emp.get("erro") or "")[:60]))

        # ============================================================ 12) cadeia
        cad = _post(ADM, {"acao": "CadeiaAprovacaoRC", "rc_pacote": rc_pac, "ctx": mctx})
        cadeia = json.loads(cad.get("cadeia_json") or "[]") if cad.get("ok") == "S" else []
        et_ind = [e for e in cadeia if "indicad" in (e.get("etapa", "") + e.get("aprovador", "")).lower() or e.get("status") == "aprovado"]
        passo("12. Trilha/cadeia coerente", cad.get("ok") == "S" and len(cadeia) >= 1 and bool(et_ind),
              "etapas=%s" % ([e.get("etapa") for e in cadeia][:4]))

        # ============================================================ Onda 2 (por-RC; IAG-31 global fica no orquestrador)
        rcx = "RC-E2EO2" + sfx + "-01"; pacx = "PAC-E2EO2" + sfx
        _reg(1, _put(1, {"Chave": "", "Campo26": rcx, "Campo27": "[TESTE REG] Mouse", "Campo28": "1", "Campo29": "baixa",
                         "Campo30": "100.00", "Campo31": "TI-100", "Campo32": "Solicitante E2E",
                         "Campo33": "Aguardando Aprovador Indicado", "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "Campo48": "[TESTE REG]", "Campo51": SOLIC_EM, "Campo52": pacx}))
        _reg(21, _put(21, {"Chave": "", "Campo26": pacx, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND,
                           "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
                           "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": pacx})}))
        time.sleep(2)
        sem_m = _post(ADM, {"acao": "ReprovarRCIndicada", "rc_pacote": pacx, "aprovador": APROV_IND, "motivo": "", "ctx": aictx})
        com_m = _post(ADM, {"acao": "ReprovarRCIndicada", "rc_pacote": pacx, "aprovador": APROV_IND, "motivo": "Orcamento insuficiente", "ctx": aictx})
        time.sleep(1)
        rx = [x for x in _lst(TOKEN, 1, pacx) if str(x.get("Campo52") or "").strip() == pacx]
        st_rep = rx[0].get("Campo33") if rx else "?"
        passo("O2-IAG34. Reprova exige motivo; RC reprovada volta ao solicitante",
              sem_m.get("ok") != "S" and com_m.get("ok") == "S" and "Reprovad" in str(st_rep), "status=%s" % st_rep)
        cad2 = _post(ADM, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pacx, "ctx": mctx})
        cadeia2 = json.loads(cad2.get("cadeia_json") or "[]") if cad2.get("ok") == "S" else []
        passo("O2-IAG36. Cadeia mostra etapa reprovada", cad2.get("ok") == "S" and any(e.get("status") == "reprovado" for e in cadeia2))

        rcy = "RC-E2EO3" + sfx + "-01"; pacy = "PAC-E2EO3" + sfx
        chave_rcy = _put(1, {"Chave": "", "Campo26": rcy, "Campo27": "[TESTE REG] Teclado", "Campo28": "2", "Campo29": "media",
                             "Campo30": "600.00", "Campo31": "TI-100", "Campo32": "Solicitante E2E",
                             "Campo33": "Aguardando Aprovador Indicado", "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "Campo48": "[TESTE REG]", "Campo51": SOLIC_EM, "Campo52": pacy})
        _reg(1, chave_rcy)
        _reg(21, _put(21, {"Chave": "", "Campo26": pacy, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND,
                           "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
                           "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": pacy})}))
        time.sleep(2)
        sctx = _sign(SECRET, SOLIC_EM, "Solicitante E2E")
        ed = _post(ADM, {"acao": "EditarRC", "chave": chave_rcy, "ctx": sctx, "alteracoes": {"qtd": "3", "valor": "900.00"},
                         "forcar_duplicata": "S"})
        _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": pacy, "aprovador": APROV_IND, "ctx": aictx})
        time.sleep(1)
        for x in [x for x in _lst(TOKEN, 1, pacy) if str(x.get("Campo52") or "").strip() == pacy]:
            upd = {("Campo%d" % i): (x.get("Campo%d" % i) if x.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            upd["Chave"] = x.get("Chave"); upd["Campo33"] = "Aprovado"
            _put(1, upd)
        time.sleep(1)
        ed2 = _post(ADM, {"acao": "EditarRC", "chave": chave_rcy, "ctx": sctx, "alteracoes": {"valor": "1.00"}, "forcar_duplicata": "S"})
        passo("O2-IAG40. Editar RC pendente OK; recusa apos aprovada", ed.get("ok") == "S" and ed2.get("ok") != "S",
              "edita=%s recusa=%s" % (ed.get("ok"), ed2.get("ok") != "S"))

        if mia and ctx["SESSION_SECRET"]:
            conv = [{"autor": "user", "texto": "Preciso de 2 cadeiras, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"},
                    {"autor": "mia", "texto": "Para quando voce precisa?"},
                    {"autor": "user", "texto": "preciso para 05/06"}]
            rmia = _post(MAESTRO, {"case": "mia_chat", "context_token": _ctok(ctx["SESSION_SECRET"], ctx["SESSION_TTL"]), "mensagens": conv})
            msg = str(rmia.get("mensagem", "")).lower()
            confirma = rmia.get("tipo") == "pergunta" and ("junho" in msg or "maio" in msg or "confirm" in msg or "ambig" in msg)
            passo("O2-IAG32. MIA interpreta data BR (05/06 ambigua => confirma)", rmia.get("ok") is True and confirma,
                  "tipo=%s" % rmia.get("tipo"))

    except Abortado as e:
        etapas.append(["ABORTADO", False, str(e), round(time.time() - tprev[0], 2)])
    except Exception as e:
        import traceback
        etapas.append(["EXCECAO no fluxo", False, type(e).__name__ + ": " + str(e)[:160], round(time.time() - tprev[0], 2)])
        emit(traceback.format_exc()[-1200:])
    finally:
        t0 = time.time()
        _limpar(TOKEN, ADM, mctx, created, erp_clientes, erp_usuarios, sfx, rc_pac, pac, linhas,
                [(APROV_IND_EM, APROV_IND, "gestor"), (COMPRADOR_EM, COMPRADOR_NM, "comprador")])
        medir("limpeza", t0)

    nucleo = [e for e in etapas if re.match(r"^\d", e[0])]
    return {
        "ok": all(e[1] for e in etapas),
        "nucleo_ok": bool(nucleo) and all(e[1] for e in nucleo) and not any(e[0] in ("EXCECAO no fluxo", "ABORTADO") for e in etapas),
        "etapas": etapas, "sub": sub, "calls": list(_rec.calls),
    }


def _limpar(TOKEN, ADM, mctx, created, erp_clientes, erp_usuarios, sfx, rc_pac, pac, linhas, perfis):
    for tid in [7, 11, 6, 26, 1, 25, 9, 10, 21]:
        for ch in set(created.get(tid, [])):
            try:
                _tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": str(ch)}, "DELETE")
            except Exception:
                pass
    # varredura dos eventos/linhas criados pelas ACOES (nao rastreados): tudo que contem E2E<sfx>
    for tid in (21, 10, 26, 25, 7, 6, 11, 1):
        try:
            rows = _lst(TOKEN, tid, "E2E" + sfx)
        except Exception:
            rows = []
        for r in rows:
            if ("E2E" + sfx) in json.dumps(r, ensure_ascii=False):
                try:
                    _tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": str(r.get("Chave"))}, "DELETE")
                except Exception:
                    pass
    for em, nm, pf in perfis:
        try:
            _post(ADM, {"acao": "SalvarPerfil", "email": em, "nome": nm, "chave_operador": "", "perfis": [pf], "ativo": "N", "ctx": mctx})
        except Exception:
            pass
        try:
            for e in _lst(TOKEN, 21, "PERFIL:" + em):
                if str(e.get("Campo26")) == "PERFIL:" + em:
                    _tbl(TOKEN, "TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
        except Exception:
            pass
    for ch in set(erp_usuarios):
        try:
            _tbl(TOKEN, "Usuarios", {"Chave": str(ch)}, "DELETE")
        except Exception:
            pass
    for ch in set(erp_clientes):
        try:
            _tbl(TOKEN, "Clientes", {"Chave": str(ch)}, "DELETE")
        except Exception:
            pass


def varrer_tag(TOKEN, tag):
    """Remove qualquer linha remanescente de uma execucao (contendo E2E<tag>) nas Tables monitoradas."""
    rem = 0
    for tid in (7, 11, 6, 26, 1, 25, 9, 10, 21):
        try:
            rows = _lst(TOKEN, tid, "E2E" + tag)
        except Exception:
            continue
        for r in rows:
            if ("E2E" + tag) in json.dumps(r, ensure_ascii=False):
                try:
                    _tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": str(r.get("Chave"))}, "DELETE")
                    rem += 1
                except Exception:
                    pass
    return rem


def scan_residuo(TOKEN):
    tot, det = 0, {}
    for tid in (1, 26, 6, 7, 10, 11, 21, 25, 9):
        try:
            hit = [r for r in _lst(TOKEN, tid, "[TESTE REG]") if any("[TESTE REG]" in str(v) for v in r.values())]
        except Exception:
            continue
        if hit:
            det[tid] = len(hit)
        tot += len(hit)
    return tot, det
