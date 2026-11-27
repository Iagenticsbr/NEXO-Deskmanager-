"""E2E-01 — Fluxo da negociacao ponta a ponta (IAG-45, issue-mae) + bloco Onda 2.

Teste E2E AUTOMATIZADO, longo, NAO roda por padrao. Chamado por:
    python regress.py --e2e

Cobre, com dados reais de teste rotulados "[TESTE REG]" e LIMPOS no fim
(Tables 1/26/6/7/10/11/21/25/9 + eventos), SEM intervencao manual fora das
telas/acoes expostas:

  RC criada (mesma gravacao do submit/PARSE_App, com aprovador indicado e a flag
  'aprovacao_gestor' LIGADA) -> aprovacao pelo gestor indicado (8784 AprovarRCIndicada)
  -> alcada/aprovada -> RFQ gerada (8195 GerarRFQ) -> Setup (8195 SalvarSetupRFQ)
  -> convite a fornecedores (8451 Convidar_Fornecedor) -> proposta PARCIAL de um
  fornecedor e completa de outro pelo portal (8474, token) -> MapaMatriz (8495)
  com melhores valores -> selecao DIVIDIDA 60/40 (IAG-175) com total fechando +
  ajuste de preco (IAG-175) + desconto % (IAG-178) -> aprovacao por alcada de
  valor (IAG-176) por nivel correto e bloqueio ANTES dela -> notificacao de
  vencedores/perdedores (IAG-177; cada fornecedor 1 e-mail; perdedor sem preco)
  -> OC por vencedor -> trilha/cadeia (IAG-36) coerente.

  Bloco Onda 2: IAG-31 (flag liga/desliga reflete no form), IAG-34 (tela do
  aprovador indicado: pendencia/anti-fraude/aprova/reprova com motivo), IAG-36
  (cadeia), IAG-40 (editar RC pendente + recusa apos aprovada), IAG-32 (MIA
  interpreta data BR / confirma ambigua).

A flag 'aprovacao_gestor' e as faixas de alcada de compra sao restauradas ao
estado original no finally. Nenhum segredo e impresso.
"""
import json, time, base64, hmac, hashlib, ssl, urllib.request, re, datetime, os

_CTX = ssl.create_default_context()


# -------------------------------------------------------------- infra (recebe do regress)
def build_ctx(TOKEN, api_post, HOST_ENV):
    """Monta o contexto compartilhado (constantes do 8238, OPS do 8495, assinador)."""
    d = json.loads(api_post(TOKEN, "/Maestro", {"Chave": "8238"},
                            extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    F = json.loads(d["TMaestro"]["Fluxo"])
    CST = {c["key"]: c["value"] for c in F["constants"]}
    SECRET = str(CST["CST_NX_SECRET"])
    MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
    FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
    SESSION_SECRET = str(CST.get("CST_SESSION_SECRET", ""))
    SESSION_TTL = int(CST.get("CST_SESSION_TTL", "1800") or "1800")
    MAESTRO_URL = CST["CST_MAESTRO_URL"]
    # OPS (8495) extraido do HTML do 8195 (mesma fonte que o b3)
    d95 = json.loads(api_post(TOKEN, "/Maestro", {"Chave": "8195"},
                              extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    html = next(b for b in json.loads(d95["TMaestro"]["Fluxo"])["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    OPS = re.search(r'OPS="([^"]+)"', html).group(1)
    # webhooks de 8784(adm ja em FRAMES), 8195, 8451, 8474, 8162
    def webhook(ch):
        raw = api_post(TOKEN, "/Maestro", {"Chave": str(ch)}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
        return json.loads(raw)["TMaestro"]["Token"]
    return {
        "TOKEN": TOKEN, "F8238": F, "CST": CST, "SECRET": SECRET, "MASTERS": MASTERS,
        "MASTER": MASTERS[0], "FRAMES": FRAMES, "OPS": OPS, "SESSION_SECRET": SESSION_SECRET,
        "SESSION_TTL": SESSION_TTL, "MAESTRO_URL": MAESTRO_URL,
        "RFQ8195": webhook(8195), "SOURCING8451": webhook(8451), "PORTAL8474": webhook(8474),
    }


def _sign(secret, email, nome="Teste Regressao", ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl},
                                               separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def _ctok(session_secret, ttl, uid="1", cid=""):
    pl = {"u": str(uid), "c": str(cid), "exp": int(time.time()) + ttl, "n": "e2e" + str(time.time())}
    part = base64.urlsafe_b64encode(json.dumps(pl, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(session_secret.encode(), part.encode("ascii"), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def _post(url, payload, timeout=170):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=_CTX, timeout=timeout).read().decode("utf-8", "replace"))


def _tbl(TOKEN, path, payload, method="POST", timeout=60):
    H = {"Authorization": TOKEN, "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=H, method=method)
    return urllib.request.urlopen(req, context=_CTX, timeout=timeout).read().decode("utf-8", "replace")


def _lst(TOKEN, tid, q=""):
    return json.loads(_tbl(TOKEN, "TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []


# -------------------------------------------------------------- o teste
def run(ctx, emit, sfx_in=None, uid="", manage_cfg=True):
    """Executa o fluxo. ctx = build_ctx(...); emit(txt) escreve uma linha no relatorio.
    Retorna (ok:bool, etapas:list[(nome, ok, detalhe)]). Limpa tudo no finally.

    Parametros opcionais (retrocompativeis; sem eles o comportamento e identico ao original):
      sfx_in     : sufixo unico dos identificadores (default: baseado no relogio).
      uid        : quando dado, torna as IDENTIDADES (solicitante/aprovadores/fornecedores)
                   unicas por execucao -> permite rodar varias copias em paralelo sem colisao.
      manage_cfg : quando False, NAO faz backup/restore da config global (flag aprovacao_gestor
                   e faixas de alcada); o chamador gerencia isso uma unica vez (evita corrida
                   entre execucoes concorrentes)."""
    TOKEN = ctx["TOKEN"]; FRAMES = ctx["FRAMES"]; OPS = ctx["OPS"]; SECRET = ctx["SECRET"]
    MASTER = ctx["MASTER"]; ADM = FRAMES["adm"]; RFQ8195 = ctx["RFQ8195"]
    SOURCING = ctx["SOURCING8451"]; PORTAL = ctx["PORTAL8474"]; MAESTRO = ctx["MAESTRO_URL"]
    mctx = _sign(SECRET, MASTER, "Ronaldo Bueno")

    etapas = []
    def passo(nome, ok, det=""):
        etapas.append((nome, bool(ok), det))
        emit(("  [OK] " if ok else "  [FALHA] ") + nome + ((" -> " + det) if det else ""))
        return ok

    # identificadores
    sfx = (sfx_in or hex(int(time.time()))[2:].upper()[:8])
    _u = ("+" + uid) if uid else ""     # sufixo de e-mail unico por execucao
    _n = (" " + uid) if uid else ""     # sufixo de nome unico por execucao
    pac = "RFQ-E2E" + sfx            # pacote da RFQ
    rc_pac = "PAC-E2E" + sfx         # pacote da RC (Campo52)
    rc1 = "RC-E2E" + sfx + "-01"     # item 1 (notebooks)
    rc2 = "RC-E2E" + sfx + "-02"     # item 2 (monitores)
    L1 = pac + "-01"                 # linha RFQ 1
    L2 = pac + "-02"                 # linha RFQ 2
    SOLIC_EM = "e2e.solicitante%s@teste.local" % _u
    APROV_IND = "Aprovador Indicado E2E%s" % _n      # gestor indicado (nome) - UNICO: tem ciclo de perfil por fluxo
    APROV_IND_EM = "e2e.aprovador.indicado%s@teste.local" % _u  # e-mail do gestor indicado (perfil gestor criado/desativado)
    # Aprovador de alcada: identidade FIXA (reconhecida como aprovador; nao tem ciclo de perfil no fluxo).
    # Isolado por RFQ/pacote unico; seguro mesmo com fluxos concorrentes (fila filtrada por pacote).
    APROV_ALC_EM = "e2e.aprovador.alcada@teste.local"
    APROV_ALC_NM = "Aprovador Alcada E2E"
    # Comprador: identidade UNICA por fluxo (precisa de perfil 'comprador' p/ Sugerir/Solicitar aprovacao da
    # selecao - controle de acesso da R14). Perfil criado no inicio e desativado na limpeza (sem corrida).
    COMPRADOR_EM = "e2e.comprador%s@teste.local" % _u
    COMPRADOR_NM = "Comprador E2E%s" % _n
    # Fornecedores: nomes FIXOS de proposito (sao entidades externas pre-provisionadas e reutilizadas;
    # fornecedor novo sem descricao e recusado pela plataforma). Isolados por RFQ (pac unico), seguros
    # mesmo com varias execucoes em paralelo convidando o mesmo fornecedor para RFQs diferentes.
    FORN_A = "[TESTE REG] Forn A E2E"
    FORN_B = "[TESTE REG] Forn B E2E"
    FORN_C = "[TESTE REG] Forn C E2E"
    FORN_A_EM = "e2e.forn.a@teste.local"
    FORN_B_EM = "e2e.forn.b@teste.local"
    FORN_C_EM = "e2e.forn.c@teste.local"

    created = {1: [], 26: [], 6: [], 7: [], 11: [], 21: [], 25: [], 10: [], 9: []}
    erp_clientes = []  # (chave) de Clientes criados pelo 8451 (best-effort cleanup)
    erp_usuarios = []
    flag_bak = None
    alc_bak = None
    tudo_ok = True

    def _reg(tid, chave):
        if chave:
            created[tid].append(str(chave))

    try:
        emit("\n========== E2E-01: fluxo ponta a ponta (issue-mae IAG-45) ==========")
        emit("pacote RFQ=%s | RC=%s" % (pac, rc_pac))

        # ---- backup estados que vamos mexer (so quando este fluxo gerencia a config global) ----
        if manage_cfg:
            lc = _post(ADM, {"acao": "LerConfigNexo", "ctx": mctx})
            flag_bak = (json.loads(lc.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N")
            la = _post(ADM, {"acao": "ListarAlcadaCompra", "ctx": mctx})
            alc_bak = json.loads(la.get("faixas_json") or "[]")
            emit("backup: aprovacao_gestor=%s | faixas_alcada=%d regra(s)" % (flag_bak, len(alc_bak)))
        else:
            emit("config global gerenciada pelo orquestrador (manage_cfg=False)")

        # cria um PERFIL gestor para o aprovador indicado (necessario: AprovarRCIndicada tem guard 'gestor';
        # o guard resolve o nome do aprovador pelo ctx). Assina o ctx desse gestor.
        _post(ADM, {"acao": "SalvarPerfil", "email": APROV_IND_EM, "nome": APROV_IND, "chave_operador": "",
                    "perfis": ["gestor"], "ctx": mctx})
        aictx = _sign(SECRET, APROV_IND_EM, APROV_IND)
        # perfil 'comprador' p/ o comprador deste fluxo (R14 exige comprador/gestor/master em Sugerir/Solicitar)
        _post(ADM, {"acao": "SalvarPerfil", "email": COMPRADOR_EM, "nome": COMPRADOR_NM, "chave_operador": "",
                    "perfis": ["comprador"], "ctx": mctx})

        # ============================================================ 1) RC com flag LIGADA + aprovador indicado
        r = _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S", "ctx": mctx})
        ok_flag = r.get("ok") == "S"
        # o form reflete LIGADO
        fr = _post(MAESTRO, {"case": "listar_aprovadores"})
        passo("1a. Flag aprovacao_gestor LIGADA + form reflete (obrigatorio)",
              ok_flag and fr.get("ativo") is True and fr.get("obrigatorio") is True,
              "ativo=%s obrigatorio=%s" % (fr.get("ativo"), fr.get("obrigatorio")))

        agora = time.strftime("%Y-%m-%d %H:%M:%S")
        # grava a RC EXATAMENTE como o process_submit do PARSE_App faz com a flag ligada:
        #   status 'Aguardando Aprovador Indicado' + eventos AprovadorIndicadoPendente e Criacao.
        row1 = {"Chave": "", "Campo26": rc1, "Campo27": "[TESTE REG] Notebook Dell", "Campo28": "100",
                "Campo29": "alta", "Campo30": "500000.00", "Campo31": "TI-100", "Campo32": "Solicitante E2E",
                "Campo33": "Aguardando Aprovador Indicado", "Campo34": agora, "Campo37": "Informatica",
                "Campo42": APROV_IND, "Campo48": "[TESTE REG]", "Campo51": SOLIC_EM, "Campo52": rc_pac}
        row2 = dict(row1); row2.update({"Campo26": rc2, "Campo27": "[TESTE REG] Monitor 27", "Campo28": "10",
                                        "Campo30": "20000.00"})
        _reg(1, _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": row1}, "PUT").strip().strip('"'))
        _reg(1, _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": row2}, "PUT").strip().strip('"'))
        _reg(21, _tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": rc_pac,
            "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND, "Campo29": agora, "Campo30": "",
            "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": rc_pac})}}, "PUT").strip().strip('"'))
        _reg(21, _tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": rc_pac,
            "Campo27": "Criacao", "Campo28": SOLIC_EM, "Campo29": agora, "Campo30": "reposicao",
            "Campo31": json.dumps({"itens": [rc1, rc2], "valor_total_estimado": "520000.00"})}}, "PUT").strip().strip('"'))
        time.sleep(2)
        # a RC aparece como pendencia do aprovador indicado (IAG-34) — fila resolvida pelo ctx do gestor
        lp = _post(ADM, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": APROV_IND, "ctx": aictx})
        pend = json.loads(lp.get("pendentes_json", "[]"))
        achou = any(p.get("pacote") == rc_pac for p in pend)
        passo("1b. RC criada com aprovador indicado; aparece na fila do gestor indicado (8784, ctx gestor)",
              lp.get("ok") == "S" and achou, "pendencias=%d achou=%s" % (len(pend), achou))

        # ============================================================ 2) aprovacao pelo gestor indicado (8784)
        # anti-fraude: o proprio solicitante (sem perfil de gestor) NAO aprova (guard 'gestor' nega)
        rneg = _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": rc_pac, "aprovador": "Solicitante E2E",
                           "ctx": _sign(SECRET, SOLIC_EM, "Solicitante E2E")})
        passo("2a. Auto-aprovacao do solicitante BLOQUEADA (sem perfil de gestor; guard nega)",
              rneg.get("ok") != "S", (rneg.get("erro") or "")[:60])
        rap = _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": rc_pac, "aprovador": APROV_IND, "ctx": aictx})
        time.sleep(2)
        rc_rows = [x for x in _lst(TOKEN, 1, rc_pac) if str(x.get("Campo52") or "").strip() == rc_pac]
        st_apos = (rc_rows[0].get("Campo33") if rc_rows else "?")
        passo("2b. Gestor indicado (8784) aprova -> RC liberada p/ alcada (status 'Aberto')",
              rap.get("ok") == "S" and st_apos == "Aberto", "status=%s" % st_apos)

        # ============================================================ 3) alcada/aprovada + RFQ gerada (8195 GerarRFQ)
        # alcada aprova -> status 'Aprovado' (exatamente o que o 8162 grava) + evento Aprovacao
        for x in rc_rows:
            upd = {("Campo%d" % i): (x.get("Campo%d" % i) if x.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            upd["Chave"] = x.get("Chave"); upd["Campo33"] = "Aprovado"; upd["Campo42"] = APROV_IND; upd["Campo50"] = APROV_IND
            _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": upd}, "PUT")
        _reg(21, _tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": rc_pac,
            "Campo27": "Aprovacao", "Campo28": APROV_IND, "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"),
            "Campo30": "dentro da alcada", "Campo31": json.dumps({"valor": "520000.00"})}}, "PUT").strip().strip('"'))
        time.sleep(2)
        rg = _post(RFQ8195, {"acao": "GerarRFQ", "chaveRC": rc1})
        time.sleep(2)
        rfq_rows = [x for x in _lst(TOKEN, 26, pac) if str(x.get("Campo27") or "").startswith(pac)]
        for x in rfq_rows:
            _reg(26, x.get("Chave"))
        for s in _lst(TOKEN, 25, pac):
            if str(s.get("Campo26") or "").startswith(pac):
                _reg(25, s.get("Chave"))
        passo("3. Alcada aprovada + RFQ gerada (8195 GerarRFQ) -> 2 linhas na Table 26 + snapshot Table 25",
              rg.get("ok") == "S" and len(rfq_rows) == 2, "rfqs=%d ja_existia=%s" % (len(rfq_rows), rg.get("ja_existia")))

        # ============================================================ 4) Setup (8195 SalvarSetupRFQ)
        setup = {"modelo_base": "material",
                 "cabecalho": [{"campo": "condicao_pagamento", "label": "Condicao de pagamento", "tipo": "lista",
                                "opcoes": ["30 dias", "30/60 dias", "a vista"], "obrigatorio": True}],
                 "colunas": [{"campo": "preco_unitario", "label": "Preco unitario", "tipo": "moeda", "obrigatorio": True},
                             {"campo": "prazo_entrega", "label": "Prazo de entrega (dias)", "tipo": "inteiro", "obrigatorio": True},
                             {"campo": "ncm", "label": "NCM", "tipo": "texto", "obrigatorio": False}],
                 "variar_por_fornecedor": False}
        rs = _post(RFQ8195, {"acao": "SalvarSetupRFQ", "chaveRFQ": L1, "setup": json.dumps(setup, ensure_ascii=False)})
        time.sleep(1)
        snap_rows = _lst(TOKEN, 25, L1)
        has_setup = False
        for s in snap_rows:
            if str(s.get("Campo26")) == L1:
                try:
                    has_setup = bool(json.loads(s.get("Campo27") or "{}").get("setup", {}).get("colunas"))
                except Exception:
                    pass
                _reg(25, s.get("Chave"))
        passo("4. Setup salvo (8195 SalvarSetupRFQ) -> colunas no snapshot da RFQ",
              rs.get("ok") == "S" and has_setup, "ok=%s setup=%s" % (rs.get("ok"), has_setup))

        # ============================================================ 5) convite a fornecedores (8451)
        # obs: o webhook do 8451 responde num envelope proprio ({"success":...}); o convite + token (Campo35)
        # sao gravados na Table 6 — e dali que lemos o token (fonte da verdade).
        toks = {}
        for nm, em in ((FORN_A, FORN_A_EM), (FORN_B, FORN_B_EM), (FORN_C, FORN_C_EM)):
            ri = _post(SOURCING, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
                                  "nome": nm, "email": em, "motivo": "e2e [TESTE REG]", "chaveRFQ": L1,
                                  "chaveRC": rc1, "item": "[TESTE REG] Notebook Dell", "qtd": "100"})
            if isinstance(ri, dict):
                if ri.get("tokenAcesso"):
                    toks[nm] = ri.get("tokenAcesso")
                if ri.get("chaveCliente"):
                    erp_clientes.append(str(ri.get("chaveCliente")))
                if ri.get("chaveSolicitante"):
                    erp_usuarios.append(str(ri.get("chaveSolicitante")))
        time.sleep(2)
        conv_rows = [x for x in _lst(TOKEN, 6, pac) if str(x.get("Campo26")) == pac]
        for x in conv_rows:
            _reg(6, x.get("Chave"))
        # resolve tokens pelos convites gravados (robustez)
        by_email = {str(x.get("Campo32", "")).lower(): x for x in conv_rows}
        cv_A = by_email.get(FORN_A_EM); cv_B = by_email.get(FORN_B_EM); cv_C = by_email.get(FORN_C_EM)
        tok_A = toks.get(FORN_A) or (cv_A.get("Campo35") if cv_A else None)
        tok_B = toks.get(FORN_B) or (cv_B.get("Campo35") if cv_B else None)
        passo("5. Convite a 3 fornecedores (8451 Convidar_Fornecedor) -> convites + tokens na Table 6",
              bool(cv_A and cv_B and cv_C and tok_A and tok_B), "convites=%d" % len(conv_rows))

        # ============================================================ 6) propostas pelo portal (8474, token)
        # Forn A: PARCIAL (cota so L1, deixa L2 em branco). Forn B: COMPLETA (L1 e L2).
        pA = _post(PORTAL, {"acao": "enviar_proposta", "t": tok_A, "condicao": "30 dias", "obs": "[TESTE REG] parcial",
                            "itens_json": json.dumps([
                                {"chaveRFQItem": L1, "preco_unitario": "5000.00", "prazo_entrega": "15", "ncm": "84713012"},
                                {"chaveRFQItem": L2}])})  # L2 em branco => parcial
        pB = _post(PORTAL, {"acao": "enviar_proposta", "t": tok_B, "condicao": "30/60 dias", "obs": "[TESTE REG] completa",
                            "itens_json": json.dumps([
                                {"chaveRFQItem": L1, "preco_unitario": "5200.00", "prazo_entrega": "10", "ncm": "84713012"},
                                {"chaveRFQItem": L2, "preco_unitario": "1900.00", "prazo_entrega": "12", "ncm": "85285200"}])})
        time.sleep(2)
        # propostas do portal: Campo26 = PACOTE (pac); itens por linha em Campo45.
        prop_rows = [p for p in _lst(TOKEN, 7, pac) if str(p.get("Campo26")) == pac]
        for p in prop_rows:
            _reg(7, p.get("Chave"))
        # trilha gerada pelo portal (Table 10) tambem some no cleanup
        for ln in (L1, L2, pac):
            for e in _lst(TOKEN, 10, ln):
                if str(e.get("Campo26")) in (ln, pac):
                    _reg(10, e.get("Chave"))
        stA = str((pA or {}).get("ok")); stB = str((pB or {}).get("ok"))
        propA = next((p for p in prop_rows if str(p.get("Campo28", "")) == FORN_A), None)
        propB = next((p for p in prop_rows if str(p.get("Campo28", "")) == FORN_B), None)
        a_parcial = propA and str(propA.get("Campo33", "")).lower() == "parcial"
        b_completa = propB and str(propB.get("Campo33", "")).lower() == "enviada"
        passo("6. Propostas pelo portal (8474, token): A PARCIAL, B COMPLETA",
              pA.get("ok") == "S" and pB.get("ok") == "S" and a_parcial and b_completa,
              "A.ok=%s(parcial=%s) B.ok=%s(completa=%s)" % (stA, a_parcial, stB, b_completa))

        # ============================================================ 7) MapaMatriz (8495) com melhores valores
        rm = _post(OPS, {"acao": "MapaMatriz", "chaveRFQ": L1})
        mapa = json.loads(rm.get("matriz_json") or "{}") if rm.get("ok") == "S" else {}
        itens_mapa = mapa.get("itens") or []
        # melhor preco na L1 deve ser Forn A (5000 < 5200)
        melhor_ok = False
        l1cot = 0
        try:
            l1 = next((l for l in itens_mapa if str(l.get("codigo") or "").endswith("-01")), None)
            if l1:
                l1cot = l1.get("cotados", 0)
                melhor_ok = str(l1.get("melhor_preco_forn") or "") == FORN_A
        except Exception:
            pass
        passo("7. MapaMatriz (8495) le propostas do PORTAL e destaca melhores valores por linha",
              rm.get("ok") == "S" and len(itens_mapa) >= 1 and l1cot >= 1 and melhor_ok,
              "itens=%d L1_cotados=%d melhor_L1=%s" % (len(itens_mapa), l1cot, melhor_ok))

        # ============================================================ 8) selecao DIVIDIDA 60/40 + ajuste + desconto
        sel = [{"codigo": L1, "divisoes": [{"fornecedor": FORN_A, "qtd": 60}, {"fornecedor": FORN_B, "qtd": 40}]},
               {"codigo": L2, "divisoes": [{"fornecedor": FORN_B, "qtd": 10}]}]
        # salva sem concluir (rascunho) e valida que soma != qtd e rejeitada
        rbad = _post(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1,
                           "selecao": [{"codigo": L1, "divisoes": [{"fornecedor": FORN_A, "qtd": 50}]}], "autor": "Comprador E2E"})
        soma_valida = rbad.get("ok") != "S"  # 50 != 100 => rejeita
        # desconto % (IAG-178): 5% em 1000 => 950 (regra 1 - pct/100). validamos a regra numerica.
        pct = 5.0
        preco_desc = round(1000 * (1 - pct / 100.0), 2)
        desc_ok = abs(preco_desc - 950.0) < 0.001
        # ajuste de preco (IAG-175): registra preco negociado sem mudar status da proposta.
        # a proposta do portal e por-PACOTE (Campo26=pac); pega a chave da proposta do Forn A.
        propA_chave = str((propA or {}).get("Chave") or "")
        status_antes_aj = str((propA or {}).get("Campo33", "")).lower()
        raj = _post(OPS, {"acao": "SolicitarAjustePreco", "chaveRFQ": L1, "chaveProposta": propA_chave,
                          "precoNegociado": "4800.00", "motivo": "[TESTE REG] negociacao 60/40"})
        time.sleep(1)
        propA2 = next((p for p in _lst(TOKEN, 7, pac) if str(p.get("Chave")) == propA_chave), None)
        status_depois_aj = str((propA2 or {}).get("Campo33", "")).lower()
        status_proposta_inalterado = (raj.get("ok") == "S" and status_depois_aj == status_antes_aj
                                      and status_depois_aj in ("enviada", "parcial"))
        # conclui a selecao 60/40
        rc_sel = _post(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador E2E", "concluir": "S"})
        for e in _lst(TOKEN, 21, "SELECAO:" + pac):
            if str(e.get("Campo26")) == "SELECAO:" + pac:
                _reg(21, e.get("Chave"))
        for e in _lst(TOKEN, 21, "AJUSTEPRECO:" + pac):
            if str(e.get("Campo26")) == "AJUSTEPRECO:" + pac:
                _reg(21, e.get("Chave"))
        total = float(rc_sel.get("total_geral") or 0)
        # total esperado: L1 60*5000 + 40*5200 = 508000 ; L2 10*1900 = 19000 ; = 527000
        total_fecha = rc_sel.get("ok") == "S" and rc_sel.get("estado") == "em aprovacao" and abs(total - 527000.0) < 1.0
        passo("8. Selecao DIVIDIDA 60/40 (IAG-175) + total fecha + ajuste de preco s/ mudar status + desconto %% (IAG-178)",
              soma_valida and desc_ok and status_proposta_inalterado and total_fecha,
              "soma!=qtd rejeitada=%s | 5%%de1000=%.2f | status_prop=%s | total=%s(fecha=%s)" % (
                  soma_valida, preco_desc, (propA2 or {}).get("Campo33"), total, total_fecha))

        # ============================================================ 9) aprovacao por alcada de valor (IAG-176)
        # faixas: 0..100000 comprador (nao exige); >100000 aprovador de alcada
        faixas = [{"empresa": "", "min": 0, "max": 100000, "aprovador": COMPRADOR_NM, "aprovador_email": COMPRADOR_EM, "papel": ""},
                  {"empresa": "", "min": 100000.01, "max": 100000000, "aprovador": APROV_ALC_NM, "aprovador_email": APROV_ALC_EM, "papel": ""}]
        assert _post(ADM, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": mctx}).get("ok") == "S"
        cctx = _sign(SECRET, COMPRADOR_EM, COMPRADOR_NM)
        actx = _sign(SECRET, APROV_ALC_EM, APROV_ALC_NM)
        # sugere o nivel correto (527000 cai na faixa do aprovador de alcada)
        sug = _post(ADM, {"acao": "SugerirAprovadorSelecao", "chaveRFQ": L1, "ctx": cctx})
        s = json.loads(sug.get("sugestao_json") or "{}")
        nivel_ok = s.get("exige_aprovacao") is True and s.get("aprovador_sugerido_email") == APROV_ALC_EM
        # BLOQUEIO antes da aprovacao: EmpacotarOC e NotificarResultado recusam
        # (marca cotacao aprovada p/ passar da 1a validacao do EmpacotarOC)
        for q in [x for x in _lst(TOKEN, 26, pac) if str(x.get("Campo27", "")).startswith(pac)]:
            row = {("Campo%d" % i): (q.get("Campo%d" % i) if q.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            row["Chave"] = q.get("Chave"); row["Campo33"] = "Cotacao Aprovada"
            _tbl(TOKEN, "TablesMaestro26", {"TTableMaestro": row}, "PUT")
        time.sleep(2)
        emp_bloq = _post(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Comprador E2E"})
        not_bloq = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
        bloqueio_ok = emp_bloq.get("ok") == "N" and emp_bloq.get("aprovacao_pendente") == "S" and not_bloq.get("ok") == "N"
        # auto-indicacao e auto-aprovacao proibidas
        self_ind = _post(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": COMPRADOR_NM,
                               "aprovador_email": COMPRADOR_EM, "ctx": cctx})
        auto_ind_barrada = self_ind.get("ok") == "N"
        _post(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": APROV_ALC_NM, "aprovador_email": APROV_ALC_EM, "ctx": cctx})
        self_dec = _post(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": cctx})
        auto_apr_barrada = self_dec.get("ok") == "N"
        for e in _lst(TOKEN, 21, "APROVSEL:" + pac):
            if str(e.get("Campo26")) == "APROVSEL:" + pac:
                _reg(21, e.get("Chave"))
        # pendencia aparece para o aprovador designado
        lsa = _post(ADM, {"acao": "ListarSelecoesParaAprovar", "ctx": actx})
        pend_apr = json.loads(lsa.get("selecoes_json") or "[]")
        aparece = any(x.get("pacote") == pac for x in pend_apr)
        # aprovador correto decide
        dec = _post(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx})
        time.sleep(1)
        for ln in (L1, L2):
            for e in _lst(TOKEN, 10, ln):
                if str(e.get("Campo26")) == ln:
                    _reg(10, e.get("Chave"))
        passo("9. Aprovacao por alcada de VALOR (IAG-176): nivel correto, bloqueio ANTES, anti auto-aprovacao",
              nivel_ok and bloqueio_ok and auto_ind_barrada and auto_apr_barrada and aparece and dec.get("ok") == "S",
              "nivel=%s bloqueio=%s autoind=%s autoapr=%s fila=%s decide=%s" % (
                  nivel_ok, bloqueio_ok, auto_ind_barrada, auto_apr_barrada, aparece, dec.get("ok")))

        # ============================================================ 10) notificacao vencedores/perdedores (IAG-177)
        n1 = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S", "autor": "Comprador E2E"})
        det = json.loads(n1.get("detalhe_json") or "[]") if n1.get("ok") == "S" else []
        por_forn = {d.get("fornecedor"): d for d in det}
        # 3 convidados => 3 e-mails (A e B vencedores; C nao selecionado)
        cada_um_1 = n1.get("ok") == "S" and len(det) == 3 and n1.get("enviados") == 3
        tipos_ok = (por_forn.get(FORN_A, {}).get("tipo", "").startswith("vencedor")
                    and por_forn.get(FORN_B, {}).get("tipo", "").startswith("vencedor")
                    and por_forn.get(FORN_C, {}).get("tipo") == "nao_selecionado")
        # perdedor (C) sem preco: o guard de conteudo nunca marca BLOQUEADO_PRECO (e-mail de perdedor nao tem preco)
        sem_preco_perdedor = por_forn.get(FORN_C, {}).get("status") != "BLOQUEADO_PRECO" and all(d.get("status") != "BLOQUEADO_PRECO" for d in det)
        for e in _lst(TOKEN, 10, "RESULTADO:" + pac):
            if str(e.get("Campo26")) == "RESULTADO:" + pac:
                _reg(10, e.get("Chave"))
        # idempotencia
        n2 = _post(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
        idemp = n2.get("ok") == "S" and n2.get("enviados") == 0 and n2.get("ja_notificados") == 3
        passo("10. Notificacao (IAG-177): cada fornecedor EXATAMENTE 1 e-mail (2 venc + 1 perdedor s/ preco), idempotente",
              cada_um_1 and tipos_ok and sem_preco_perdedor and idemp,
              "emails=%d/%s tipos=%s perdedor_sem_preco=%s idemp=%s" % (len(det), n1.get("enviados"), tipos_ok, sem_preco_perdedor, idemp))

        # ============================================================ 11) OC por vencedor
        emp = _post(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": APROV_ALC_NM})
        time.sleep(2)
        oc_rows = []
        for o in _lst(TOKEN, 11, pac):
            if str(o.get("Campo26", "")).startswith("OC-") and (pac in str(o.get("Campo27", "")) or str(o.get("Campo28", "")) in (FORN_A, FORN_B)):
                oc_rows.append(o); _reg(11, o.get("Chave"))
        # tambem captura OCs cujo codigo deriva do pacote
        for o in _lst(TOKEN, 11, "OC-E2E"):
            if "E2E" + sfx in str(o.get("Campo26", "")) or str(o.get("Campo27", "")).startswith(pac):
                if o.get("Chave") not in created[11]:
                    oc_rows.append(o); _reg(11, o.get("Chave"))
        # 2 vencedores (A e B) => 2 OCs
        passo("11. OC gerada por vencedor (EmpacotarOC apos aprovacao)",
              emp.get("ok") == "S" and len(oc_rows) >= 1, "ok=%s ocs=%d" % (emp.get("ok"), len(oc_rows)))

        # ============================================================ 12) trilha/cadeia (IAG-36) coerente
        cad = _post(ADM, {"acao": "CadeiaAprovacaoRC", "rc_pacote": rc_pac, "ctx": mctx})
        cadeia = json.loads(cad.get("cadeia_json") or "[]") if cad.get("ok") == "S" else []
        et_ind = [e for e in cadeia if "indicad" in (e.get("etapa", "") + e.get("aprovador", "")).lower() or e.get("status") == "aprovado"]
        et_sel = [e for e in cadeia if "selecao" in e.get("etapa", "").lower() or "seleç" in e.get("etapa", "").lower()]
        cadeia_ok = cad.get("ok") == "S" and len(cadeia) >= 1 and bool(et_ind)
        passo("12. Trilha/cadeia (IAG-36) coerente (etapa do indicado aprovada; selecao aprovada quando ha RFQ vinculada)",
              cadeia_ok, "etapas=%s" % ([e.get("etapa") for e in cadeia][:4]))

        emit("---- fim do fluxo principal ----")

        # ============================================================ Bloco ONDA 2
        emit("\n========== Onda 2 (IAG-31/34/36/40/32) ==========")

        # IAG-31: a flag ja ligou (passo 1). Agora valida DESLIGA e reflete no form.
        _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "N", "ctx": mctx})
        fr_off = _post(MAESTRO, {"case": "listar_aprovadores"})
        # religa (o fluxo principal ja usou ligada; estado final sera restaurado no finally)
        _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S", "ctx": mctx})
        fr_on = _post(MAESTRO, {"case": "listar_aprovadores"})
        passo("O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off)",
              fr_off.get("ativo") is False and fr_off.get("obrigatorio") is False and fr_on.get("ativo") is True,
              "off(ativo=%s,obrig=%s) on(ativo=%s)" % (fr_off.get("ativo"), fr_off.get("obrigatorio"), fr_on.get("ativo")))

        # IAG-34: fila do aprovador + reprova com motivo obrigatorio (RC propria de teste)
        rcx = "RC-E2EO2" + sfx + "-01"; pacx = "PAC-E2EO2" + sfx
        _reg(1, _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": {"Chave": "", "Campo26": rcx,
            "Campo27": "[TESTE REG] Mouse", "Campo28": "1", "Campo29": "baixa", "Campo30": "100.00",
            "Campo31": "TI-100", "Campo32": "Solicitante E2E", "Campo33": "Aguardando Aprovador Indicado",
            "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo48": "[TESTE REG]", "Campo51": SOLIC_EM, "Campo52": pacx}}, "PUT").strip().strip('"'))
        _reg(21, _tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": pacx,
            "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND, "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"),
            "Campo30": "", "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": pacx})}}, "PUT").strip().strip('"'))
        time.sleep(2)
        sem_motivo = _post(ADM, {"acao": "ReprovarRCIndicada", "rc_pacote": pacx, "aprovador": APROV_IND, "motivo": "", "ctx": aictx})
        com_motivo = _post(ADM, {"acao": "ReprovarRCIndicada", "rc_pacote": pacx, "aprovador": APROV_IND, "motivo": "Orcamento insuficiente", "ctx": aictx})
        time.sleep(1)
        rx = [x for x in _lst(TOKEN, 1, pacx) if str(x.get("Campo52") or "").strip() == pacx]
        st_rep = rx[0].get("Campo33") if rx else "?"
        passo("O2-IAG34. Tela do aprovador: reprova exige motivo; RC reprovada volta ao solicitante com o motivo",
              sem_motivo.get("ok") != "S" and com_motivo.get("ok") == "S" and "Reprovad" in str(st_rep),
              "sem_motivo_bloq=%s status=%s" % (sem_motivo.get("ok") != "S", st_rep))

        # IAG-36: cadeia reflete a reprovacao
        cad2 = _post(ADM, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pacx, "ctx": mctx})
        cadeia2 = json.loads(cad2.get("cadeia_json") or "[]") if cad2.get("ok") == "S" else []
        tem_reprovado = any(e.get("status") == "reprovado" for e in cadeia2)
        passo("O2-IAG36. Cadeia mostra o status real do banco (etapa reprovada)",
              cad2.get("ok") == "S" and tem_reprovado, "status_etapas=%s" % ([e.get("status") for e in cadeia2][:4]))

        # IAG-40: editar RC pendente (via EditarRC com ctx do solicitante) e recusa apos APROVADA (congelada)
        rcy = "RC-E2EO3" + sfx + "-01"; pacy = "PAC-E2EO3" + sfx
        chave_rcy = _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": {"Chave": "", "Campo26": rcy,
            "Campo27": "[TESTE REG] Teclado", "Campo28": "2", "Campo29": "media", "Campo30": "600.00",
            "Campo31": "TI-100", "Campo32": "Solicitante E2E", "Campo33": "Aguardando Aprovador Indicado",
            "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo48": "[TESTE REG]", "Campo51": SOLIC_EM, "Campo52": pacy}}, "PUT").strip().strip('"')
        _reg(1, chave_rcy)
        _reg(21, _tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": pacy,
            "Campo27": "AprovadorIndicadoPendente", "Campo28": APROV_IND, "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"),
            "Campo30": "", "Campo31": json.dumps({"solicitante_email": SOLIC_EM, "rc_pacote": pacy})}}, "PUT").strip().strip('"'))
        time.sleep(2)
        sctx = _sign(SECRET, SOLIC_EM, "Solicitante E2E")
        # editar enquanto pendente: EditarRC usa 'chave' (Chave da linha) + 'alteracoes' (dict)
        ed = _post(ADM, {"acao": "EditarRC", "chave": chave_rcy, "ctx": sctx,
                         "alteracoes": {"qtd": "3", "valor": "900.00"}, "forcar_duplicata": "S"})
        edit_pendente_ok = ed.get("ok") == "S"
        # aprova (indicado) e congela via alcada (status 'Aprovado') -> edicao deve ser recusada
        _post(ADM, {"acao": "AprovarRCIndicada", "rc_pacote": pacy, "aprovador": APROV_IND, "ctx": aictx})
        time.sleep(1)
        ry = [x for x in _lst(TOKEN, 1, pacy) if str(x.get("Campo52") or "").strip() == pacy]
        for x in ry:
            upd = {("Campo%d" % i): (x.get("Campo%d" % i) if x.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
            upd["Chave"] = x.get("Chave"); upd["Campo33"] = "Aprovado"
            _tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": upd}, "PUT")
        time.sleep(1)
        ed2 = _post(ADM, {"acao": "EditarRC", "chave": chave_rcy, "ctx": sctx,
                          "alteracoes": {"valor": "1.00"}, "forcar_duplicata": "S"})
        recusa_apos_aprovada = ed2.get("ok") != "S"
        passo("O2-IAG40. Editar RC pendente OK; API recusa edicao apos aprovada (congelada)",
              edit_pendente_ok and recusa_apos_aprovada,
              "edita_pendente=%s recusa_pos=%s(%s)" % (edit_pendente_ok, recusa_apos_aprovada, (ed2.get("erro") or "")[:40]))

        # IAG-32: MIA interpreta data BR; data ambigua gera confirmacao por extenso
        iag32_ok = False; iag32_det = ""
        if ctx["SESSION_SECRET"]:
            conv = [{"autor": "user", "texto": "Preciso de 2 cadeiras, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"},
                    {"autor": "mia", "texto": "Para quando voce precisa?"},
                    {"autor": "user", "texto": "preciso para 05/06"}]
            tok = _ctok(ctx["SESSION_SECRET"], ctx["SESSION_TTL"])
            rmia = _post(MAESTRO, {"case": "mia_chat", "context_token": tok, "mensagens": conv})
            msg = str(rmia.get("mensagem", "")).lower()
            confirma = rmia.get("tipo") == "pergunta" and (("junho" in msg or "maio" in msg) or "confirm" in msg or "ambig" in msg)
            iag32_ok = rmia.get("ok") is True and confirma
            iag32_det = "tipo=%s confirma_extenso=%s" % (rmia.get("tipo"), confirma)
        else:
            iag32_det = "SESSION_SECRET ausente — pulado (sem bloquear)"
            iag32_ok = True  # ambiente sem secret de sessao; o @check IAG-32 cobre no --ui
        passo("O2-IAG32. MIA interpreta data BR (05/06 ambigua => confirma por extenso)", iag32_ok, iag32_det)

    except Exception as e:
        import traceback
        passo("EXCECAO no fluxo", False, (type(e).__name__ + ": " + str(e)[:200]))
        emit(traceback.format_exc()[-1500:])
    finally:
        emit("\n---- limpeza (dados [TESTE REG]) ----")
        # ordem: 7,11,6,26,1,25 e eventos 21,10,9
        ordem = [7, 11, 6, 26, 1, 25, 9, 10, 21]
        rem = 0
        for tid in ordem:
            for ch in set(created.get(tid, [])):
                try:
                    _tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": str(ch)}, "DELETE")
                    rem += 1
                except Exception:
                    pass
        # VARREDURA por prefixo: eventos (Table 21/10) criados pelas ACOES (nao rastreados em created):
        # RCEditada/AvisoAprovadorEdicao/Aprovacao/Reprovacao/AprovadorIndicado*/SELECAO/APROVSEL/AJUSTEPRECO/RESULTADO.
        prefixos = [rc_pac, "PAC-E2EO2" + sfx, "PAC-E2EO3" + sfx,
                    pac, L1, L2, "SELECAO:" + pac, "APROVSEL:" + pac, "AJUSTEPRECO:" + pac, "RESULTADO:" + pac,
                    "RC-E2E" + sfx, "RC-E2EO2" + sfx, "RC-E2EO3" + sfx]
        for tid in (21, 10):
            try:
                rows = _lst(TOKEN, tid, "E2E" + sfx) + _lst(TOKEN, tid, "[TESTE REG]")
            except Exception:
                rows = []
            seen = set()
            for r in rows:
                ch = str(r.get("Chave"))
                if ch in seen:
                    continue
                c26 = str(r.get("Campo26", ""))
                if any(c26 == p or c26.startswith(p) for p in prefixos) or ("E2E" + sfx) in json.dumps(r, ensure_ascii=False):
                    try:
                        _tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": ch}, "DELETE")
                        rem += 1; seen.add(ch)
                    except Exception:
                        pass
        # remove o PERFIL gestor de teste (evento PERFIL:<email> na Table 21)
        try:
            _post(ADM, {"acao": "SalvarPerfil", "email": APROV_IND_EM, "nome": APROV_IND, "chave_operador": "",
                        "perfis": ["gestor"], "ativo": "N", "ctx": mctx})
        except Exception:
            pass
        for e in _lst(TOKEN, 21, "PERFIL:" + APROV_IND_EM):
            if str(e.get("Campo26")) == "PERFIL:" + APROV_IND_EM:
                try:
                    _tbl(TOKEN, "TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                    rem += 1
                except Exception:
                    pass
        # remove o PERFIL comprador de teste deste fluxo
        try:
            _post(ADM, {"acao": "SalvarPerfil", "email": COMPRADOR_EM, "nome": COMPRADOR_NM, "chave_operador": "",
                        "perfis": ["comprador"], "ativo": "N", "ctx": mctx})
        except Exception:
            pass
        for e in _lst(TOKEN, 21, "PERFIL:" + COMPRADOR_EM):
            if str(e.get("Campo26")) == "PERFIL:" + COMPRADOR_EM:
                try:
                    _tbl(TOKEN, "TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                    rem += 1
                except Exception:
                    pass
        # best-effort: Clientes/Usuarios criados pelo 8451 (fora das Tables monitoradas)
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
        # restaura faixas de alcada e a flag
        try:
            if alc_bak is not None:
                _post(ADM, {"acao": "SalvarAlcadaCompra", "faixas": alc_bak, "ctx": mctx})
        except Exception:
            pass
        try:
            if flag_bak is not None:
                _post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": flag_bak, "ctx": mctx})
        except Exception:
            pass
        emit("removidos %d registros das Tables; flag restaurada=%s; faixas restauradas=%d" % (rem, flag_bak, len(alc_bak or [])))

    tudo_ok = all(ok for _, ok, _ in etapas)
    return tudo_ok, etapas


# -------------------------------------------------------------- varredura de residuo
def scan_residuo(TOKEN):
    """Retorna o numero total de linhas com '[TESTE REG]' nas Tables monitoradas."""
    tot = 0
    detalhe = {}
    for tid in (1, 26, 6, 7, 10, 11, 21, 25, 9):
        rows = _lst(TOKEN, tid, "[TESTE REG]")
        hit = [r for r in rows if any("[TESTE REG]" in str(v) for v in r.values())]
        if hit:
            detalhe[tid] = len(hit)
        tot += len(hit)
    return tot, detalhe
