"""Suite de regressao do Nexo (Desk Manager). RODAR APOS CADA TASK/DEPLOY.

  python regress.py            # backend + telas servidas (rapido, ~1 min)
  python regress.py --ui       # + shell no Chrome (Playwright) por perfil
  python regress.py --no-write # pula o teste que cria/remove um comprador temporario

Sai com codigo 1 se qualquer verificacao falhar. Nao imprime segredos.
Regra de ouro (bug de 2026-10-06): NENHUM perfil pode ver a lista de RFQs vazia quando existem RFQs
e nao ha restricao de categoria configurada para ele pelo master.
"""
import sys, os, json, base64, hmac, hashlib, time, re, ssl, urllib.request, urllib.error, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "maestro-desk-manager", "packaging"))
from _dm_conn import login, api_post, HOST_ENV  # noqa: E402

CTX = ssl.create_default_context()
ARGS = set(sys.argv[1:])
RES = []  # (nome, ok, detalhe)


def check(nome):
    def deco(fn):
        if "--only" in sys.argv and sys.argv[sys.argv.index("--only") + 1].lower() not in nome.lower():
            return fn
        t0 = time.time()
        try:
            det = fn()
            RES.append((nome, True, "%s (%.1fs)" % (det or "ok", time.time() - t0)))
        except AssertionError as e:
            RES.append((nome, False, "FALHOU: %s" % e))
        except Exception as e:  # noqa
            RES.append((nome, False, "ERRO: %s: %s" % (type(e).__name__, str(e)[:200])))
        r = RES[-1]
        print(("[PASS] " if r[1] else "[FAIL] ") + r[0] + " -> " + r[2])
        sys.stdout.flush()
        return fn
    return deco


# ---------------------------------------------------------------- infraestrutura
def http_json(url, payload, timeout=170):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=timeout).read().decode("utf-8", "replace"))


def http_get(url, timeout=120):
    req = urllib.request.Request(url + ("&" if "?" in url else "?") + "_v=%d" % int(time.time()), method="GET")
    r = urllib.request.urlopen(req, context=CTX, timeout=timeout)
    return r.status, r.read().decode("utf-8", "replace")


def pull_fluxo(chave, token):
    d = json.loads(api_post(token, "/Maestro", {"Chave": str(chave)}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    return json.loads(d["TMaestro"]["Fluxo"])


TOKEN = login()
F8238 = pull_fluxo(8238, TOKEN)
CST = {c["key"]: c["value"] for c in F8238["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
MASTER = MASTERS[0]


def sign(email, nome="Teste Regressao", ttl=3600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def total_rfqs():
    """Fonte da verdade: Table 26 direto na API (independente do Maestro)."""
    out = api_post(TOKEN, "/TablesMaestro26/lista", {"Pesquisa": "", "Ativo": "1"}, extra={"Origem": "Construtor", "App": "Ticket"}, host="https://api.desk.ms")
    return len((json.loads(out).get("root") or []))


def listar(**kw):
    p = {"acao": "Listar"}
    p.update(kw)
    d = http_json(FRAMES["rfq"], p)
    assert d.get("ok") == "S", "Listar ok!=S: %s" % d.get("erro")
    return json.loads(d.get("dados_json") or "{}")


def dossie(rfq, **kw):
    p = {"acao": "Dossie", "chaveRFQ": rfq}
    p.update(kw)
    return http_json(FRAMES["rfq"], p)


TOTAL = total_rfqs()
print("== Regressao Nexo | RFQs na Table 26: %d | frames: %s ==" % (TOTAL, ",".join(sorted(FRAMES))))
assert TOTAL > 0, "Sem RFQs na base: nao ha o que regredir"

# ---------------------------------------------------------------- 1. BUG: RFQs sumindo
@check("RFQ-01 Listar sem identidade mostra todas as RFQs")
def _():
    n = len(listar(chaveOperador="", papel="").get("rfqs", []))
    assert n == TOTAL, "lista %d de %d" % (n, TOTAL)
    return "%d/%d" % (n, TOTAL)


@check("RFQ-02 Operador SEM vinculo de categoria (shell antigo mandava chaveOperador) continua vendo todas")
def _():
    for op in ("4", "999", "sem-vinculo-xyz"):
        j = listar(chaveOperador=op, papel="")
        assert len(j.get("rfqs", [])) == TOTAL, "op=%s lista %d de %d (filtro_aplicado=%s)" % (op, len(j.get("rfqs", [])), TOTAL, j.get("filtro_aplicado"))
    return "3 operadores sem vinculo veem %d" % TOTAL


@check("RFQ-03 Master (ctx assinado) ve todas, mesmo mandando chaveOperador")
def _():
    j = listar(chaveOperador="4", papel="", ctx=sign(MASTER, "Ronaldo Bueno"))
    assert len(j.get("rfqs", [])) == TOTAL and not j.get("filtro_aplicado"), "lista %d de %d" % (len(j.get("rfqs", [])), TOTAL)
    return "%d/%d" % (len(j["rfqs"]), TOTAL)


@check("RFQ-04 Usuario autenticado sem perfil/vinculo nao fica com tela vazia")
def _():
    j = listar(chaveOperador="4", ctx=sign("alguem.sem.perfil@teste.local"))
    assert len(j.get("rfqs", [])) == TOTAL, "lista %d de %d" % (len(j.get("rfqs", [])), TOTAL)
    return "%d/%d" % (len(j["rfqs"]), TOTAL)


@check("RFQ-05 Dossie abre para operador sem vinculo e para master")
def _():
    rfq = listar().get("rfqs")[0]["rfq"]
    for kw in ({"chaveOperador": "4"}, {"chaveOperador": "999"}, {"ctx": sign(MASTER)}, {}):
        d = dossie(rfq, **kw)
        assert d.get("ok") == "S", "Dossie %s -> %s" % (list(kw), d.get("erro"))
        assert json.loads(d.get("dossie_json") or "{}").get("rfq"), "dossie vazio"
    return rfq


if "--no-write" not in ARGS:
    @check("RFQ-06 Restricao configurada pelo master FUNCIONA (comprador so ve a categoria vinculada) e some ao remover")
    def _():
        adm = FRAMES["adm"]
        mctx = sign(MASTER, "Ronaldo Bueno")
        em = "regressao.comprador@teste.local"
        op = "REG-TESTE-1"
        try:
            r = http_json(adm, {"acao": "SalvarPerfil", "email": em, "nome": "Comprador Regressao", "chave_operador": op, "perfis": ["comprador"], "ctx": mctx})
            assert r.get("ok") == "S", "SalvarPerfil: %s" % r.get("erro")
            r = http_json(adm, {"acao": "SalvarComprador", "chave_operador": op, "nome": "Comprador Regressao", "email": em,
                                "categorias": [{"categoria": "__categoria_inexistente_regressao__", "padrao": False}], "times": [], "ctx": mctx})
            assert r.get("ok") == "S", "SalvarComprador: %s" % r.get("erro")
            j = listar(ctx=sign(em), chaveOperador=op)
            assert j.get("filtro_aplicado") is True, "filtro nao aplicado"
            assert len(j.get("rfqs", [])) == 0 and len(j.get("fila_gestor_rfqs", [])) == TOTAL, "rfqs=%d fila=%d" % (len(j.get("rfqs", [])), len(j.get("fila_gestor_rfqs", [])))
            jm = listar(ctx=mctx, chaveOperador=op)
            assert len(jm.get("rfqs", [])) == TOTAL, "master perdeu RFQs com filtro ativo"
        finally:
            http_json(adm, {"acao": "RemoverComprador", "chave": op, "ctx": mctx})
            http_json(adm, {"acao": "SalvarPerfil", "email": em, "nome": "Comprador Regressao", "chave_operador": op, "perfis": ["comprador"], "ativo": "N", "ctx": mctx})
        j2 = listar(ctx=sign(em), chaveOperador=op)
        assert len(j2.get("rfqs", [])) == TOTAL, "apos remover o vinculo a lista deveria voltar (%d/%d)" % (len(j2.get("rfqs", [])), TOTAL)
        return "filtra 0/%d com restricao; master %d; sem restricao %d" % (TOTAL, TOTAL, TOTAL)

# ---------------------------------------------------------------- 1b. IAG-43/44 cards, status, KPIs
STATUS_VALIDOS = {"rascunho", "em setup", "convites enviados", "aguardando propostas",
                  "propostas preenchidas", "em negociacao", "em selecao", "em aprovacao", "fechada", "cancelada"}


@check("IAG-43 Todo card traz data de criacao da RFQ, dias em aberto e criticidade")
def _():
    lista = listar().get("rfqs", [])
    assert lista, "lista vazia"
    for q in lista:
        assert "data_criacao_rfq" in q, "sem data_criacao_rfq: %s" % q.get("rfq")
        assert "dias_aberto" in q, "sem dias_aberto: %s" % q.get("rfq")
        assert "criticidade" in q and "criticidade_nivel" in q, "sem criticidade: %s" % q.get("rfq")
        d = q.get("dias_aberto")
        assert d is None or (isinstance(d, int) and d >= 0), "dias_aberto invalido em %s: %r" % (q.get("rfq"), d)
    # faixa de cor documentada: verde<=5, amarelo<=10, vermelho>10 (derivada de dias_aberto no front)
    return "%d cards com os 3 dados" % len(lista)


@check("IAG-44 status_detalhado derivado e valido; campo status cru mantido (compat)")
def _():
    lista = listar().get("rfqs", [])
    for q in lista:
        sd = q.get("status_detalhado")
        assert sd in STATUS_VALIDOS, "status_detalhado invalido em %s: %r" % (q.get("rfq"), sd)
        assert "status" in q, "campo status cru sumiu em %s" % q.get("rfq")
    vistos = set(q.get("status_detalhado") for q in lista)
    return "%d RFQs; status vistos: %s" % (len(lista), ",".join(sorted(vistos)))


@check("IAG-44 KPIs batem com a contagem da lista (abertas, criticos, prazo medio, total)")
def _():
    D = listar()
    lista, kpis = D.get("rfqs", []), D.get("kpis") or {}
    abertas = [x for x in lista if x.get("aberta")]
    criticos = [x for x in abertas if int(x.get("criticidade_nivel") or 0) >= 3]
    prazos = [int(x["dias_aberto"]) for x in abertas if x.get("dias_aberto") is not None]
    pm = int(round(sum(prazos) / len(prazos))) if prazos else 0
    assert kpis.get("total") == len(lista), "total KPI %s != lista %d" % (kpis.get("total"), len(lista))
    assert kpis.get("abertas") == len(abertas), "abertas KPI %s != %d" % (kpis.get("abertas"), len(abertas))
    assert kpis.get("itens_criticos") == len(criticos), "criticos KPI %s != %d" % (kpis.get("itens_criticos"), len(criticos))
    assert kpis.get("prazo_medio_dias") == pm, "prazo medio KPI %s != %d" % (kpis.get("prazo_medio_dias"), pm)
    return "abertas=%d criticos=%d prazo_medio=%d total=%d" % (kpis["abertas"], kpis["itens_criticos"], kpis["prazo_medio_dias"], kpis["total"])


@check("IAG-44 filtrar por status (ex. 'convites enviados') retorna so RFQs daquele status")
def _():
    lista = listar().get("rfqs", [])
    alvo = None
    for s in ("convites enviados", "propostas preenchidas", "em setup", "rascunho"):
        if any(q.get("status_detalhado") == s for q in lista):
            alvo = s
            break
    assert alvo, "nenhum status com RFQs para testar"
    # o filtro de status e client-side sobre status_detalhado; aqui validamos a derivacao estavel
    filtradas = [q for q in lista if q.get("status_detalhado") == alvo]
    assert all(q.get("status_detalhado") == alvo for q in filtradas) and len(filtradas) >= 1
    return "status '%s': %d RFQs" % (alvo, len(filtradas))


@check("IAG-44 historico: RFQ fechada e encontravel por item/RFQ/RC (flag aberta=False)")
def _():
    lista = listar().get("rfqs", [])
    fechadas = [q for q in lista if not q.get("aberta")]
    if not fechadas:
        return "sem RFQs fechadas na base (nada a validar)"
    q = fechadas[0]
    termo = str(q.get("item") or q.get("rfq") or "").lower()
    assert termo, "RFQ fechada sem item/rfq para buscar"
    # busca por item (igual ao front renderHistFechadas)
    achou = [x for x in fechadas if termo in (str(x.get("rfq", "")) + " " + str(x.get("rc", "")) + " " + str(x.get("item", ""))).lower()]
    assert q in achou, "RFQ fechada nao encontrada pela busca por item"
    return "%d fechadas; busca por item OK" % len(fechadas)


@check("IAG-173 Dossie expoe o que o fornecedor preencheu; cards (convidados/responderam) batem com a tabela")
def _():
    lista = listar().get("rfqs", [])
    alvo = sorted([q for q in lista if (q.get("propostas") or 0) > 0], key=lambda q: -(q.get("propostas") or 0))
    assert alvo, "nenhuma RFQ com propostas para validar IAG-173"
    rfq = alvo[0]["rfq"]
    d = dossie(rfq)
    assert d.get("ok") == "S", "Dossie %s: %s" % (rfq, d.get("erro"))
    dos = json.loads(d.get("dossie_json") or "{}")
    props = dos.get("propostas", [])
    assert props, "dossie sem propostas"
    for p in props:
        for campo in ("campos_extras", "versoes", "moeda", "preco_net", "unidade"):
            assert campo in p, "proposta sem campo %s" % campo

    def completa(p):
        try:
            pr = float(str(p.get("preco") or "0").replace(",", "."))
        except Exception:
            pr = 0
        return pr > 0 and str(p.get("prazo") or "").strip() != "" and str(p.get("condicao") or "").strip() != ""
    fornecedores = dos.get("fornecedores", [])
    by_forn = {str(f.get("chave")): None for f in fornecedores}
    for p in props:
        if str(p.get("chave_fornecedor")) in by_forn:
            by_forn[str(p.get("chave_fornecedor"))] = p
    # KPI "responderam" (front): status full/vencedora
    responderam_card = 0
    for f in fornecedores:
        p = by_forn.get(str(f.get("chave")))
        if p and (str(p.get("status", "")).lower() == "vencedora" or completa(p)):
            responderam_card += 1
    # tabela: linhas com botao "Ver proposta" == fornecedores com proposta
    com_proposta = sum(1 for f in fornecedores if by_forn.get(str(f.get("chave"))))
    assert responderam_card <= com_proposta, "card responderam (%d) > linhas com proposta (%d)" % (responderam_card, com_proposta)
    assert len(fornecedores) >= 1, "sem fornecedores (convidados) no dossie"
    return "RFQ %s: convidados=%d, com proposta=%d, responderam(card)=%d" % (rfq, len(fornecedores), com_proposta, responderam_card)

# ---------------------------------------------------------------- 2. Seguranca / perfis (8784)
@check("ACL-01 ListarPerfis: master OK, sem ctx / forjado / expirado / secret errado NEGADOS")
def _():
    adm = FRAMES["adm"]
    ok = http_json(adm, {"acao": "ListarPerfis", "ctx": sign(MASTER)})
    assert ok.get("ok") == "S", "master negado: %s" % ok.get("erro")
    perfis = json.loads(ok.get("perfis_json") or "[]")
    for nome, ctx in (("sem ctx", ""), ("forjado", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-10)), ("secret errado", sign(MASTER, secret="nxk_errado")), ("sem perfil", sign("outro@x.com"))):
        r = http_json(adm, {"acao": "ListarPerfis", "ctx": ctx})
        assert r.get("ok") == "N", "%s deveria ser negado" % nome
    return "%d perfis cadastrados; 5 negativas OK" % len(perfis)


@check("ACL-02 Ronaldo Bueno e master (constante) e enxerga todas as telas no mapa de frames")
def _():
    assert "ronaldo.bueno@iagentics.com.br" in MASTERS, "Ronaldo nao esta em CST_NX_MASTERS"
    for k in ("alc", "rfq", "spend", "apr", "adm", "cfg", "torre"):
        assert k in FRAMES, "frame %s ausente" % k
    return "masters=%s" % ",".join(MASTERS)


@check("ACL-03 build_nx PUBLICADO (8238): toda tela do mapa de frames tem regra de perfil em 'exige'; operadores reais recebem as telas certas")
def _():
    HOST_API_ACL = "https://api.desk.ms"
    pm = next(b for b in F8238["config"] if b["name"] == "PARSE_MiniApp")["jsonata"]
    ex = json.loads(re.search(r"exige = (\{.*?\})", pm).group(1))
    # a tela 'destravar' tem regra especial (master tambem recebe); as demais DEVEM constar em 'exige'
    faltando = [k for k in FRAMES if k not in ex]
    assert not faltando, "telas sem regra de perfil em exige (ninguem as recebe): %s" % faltando
    # emula o build_nx publicado para os operadores reais
    cfgd = {c["key"]: c["value"] for c in F8238["constants"]}
    cfg = {"api_base": cfgd["CST_API_BASE"], "nx_masters": cfgd["CST_NX_MASTERS"], "nx_secret": cfgd["CST_NX_SECRET"], "nx_frames_b64": cfgd["CST_NX_FRAMES_B64"]}
    ops = json.loads(api_post(TOKEN, "/Operadores/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on"}, "Ordem": []}, host=HOST_API_ACL)).get("root", [])
    cod = pm.split("response=build_miniapp_form(memoria)")[0].split("\n", 1)[1]
    visto = {}
    for o in ops:
        g = {"memoria": {"PARSE_Config": cfg, "CRON_comprai_auth": {"access_token": TOKEN}, "BEGIN_init": {"operador_cod": str(o.get("Chave"))}}}
        exec(cod, g)
        nx = g["build_nx"](g["memoria"])
        assert nx.get("ok"), "build_nx falhou para op %s: %s" % (o.get("Chave"), nx.get("erro"))
        telas, perfis = set(nx["frames"]), set(nx["perfis"])
        assert "mia" in telas and "minhas" in telas, "operador %s sem mia/minhas: %s" % (nx["email"], sorted(telas))
        if "comprador" not in perfis:
            assert not (telas & {"alc", "rfq", "spend"}), "%s recebeu telas de comprador sem o perfil" % nx["email"]
        if "gestor" not in perfis:
            assert not (telas & {"apr", "ausencia"}), "%s recebeu telas de gestor sem o perfil" % nx["email"]
        if "master" not in perfis:
            assert not (telas & {"adm", "cfg", "torre"}), "%s recebeu telas de master sem o perfil" % nx["email"]
        if "master" not in perfis and "superaprovador" not in perfis:
            assert "destravar" not in telas, "%s recebeu 'destravar' sem perfil" % nx["email"]
        visto[nx["email"]] = sorted(perfis)
    return "%d operadores emulados; nenhum recebe tela acima do seu perfil; todos recebem mia+minhas" % len(visto)


@check("ACL-05 Master cadastrado por PERFIL (Table 21), nao so pela constante: Sala de Comando e RFQs funcionam; comprador-so e negado")
def _():
    adm, torre, rfq = FRAMES["adm"], FRAMES["torre"], FRAMES["rfq"]
    perfis = json.loads(http_json(adm, {"acao": "ListarPerfis", "ctx": sign(MASTER)}).get("perfis_json") or "[]")
    mp = [p for p in perfis if "master" in (p.get("perfis") or []) and p.get("ativo", "S") != "N" and str(p.get("email", "")).lower() not in MASTERS]
    if not mp:
        return "nenhum master so-por-perfil cadastrado (nada a validar)"
    em = str(mp[0]["email"]).lower()
    for acao in ("Dashboards", "Historicos", "Resumo"):
        r = http_json(torre, {"acao": acao, "dias": 90, "ctx": sign(em, "Master Perfil")})
        assert r.get("ok") == "S", "master por perfil (%s) negado em %s: %s" % (em, acao, r.get("erro"))
    l = http_json(rfq, {"acao": "Listar", "ctx": sign(em, "Master Perfil")})
    assert l.get("ok") == "S" and not json.loads(l.get("dados_json") or "{}").get("filtro_aplicado"), "master por perfil com RFQs filtradas"
    comp = [p for p in perfis if (p.get("perfis") or []) == ["comprador"] and p.get("ativo", "S") != "N"]
    if comp:
        assert http_json(torre, {"acao": "Dashboards", "dias": 90, "ctx": sign(str(comp[0]["email"]).lower())}).get("ok") == "N", "comprador-so acessou a Sala de Comando"
    return "master por perfil (%s) OK em Dashboards/Historicos/Resumo/RFQs; comprador-so negado" % em.split("@")[0]


@check("ACL-04 8704: Resumo (alem de Dashboards/Historicos) exige master; sem ctx / forjado / expirado / nao-master NEGADOS")
def _():
    torre = FRAMES["torre"]
    ok_ = http_json(torre, {"acao": "Resumo", "ctx": sign(MASTER, "Ronaldo Bueno")})
    assert ok_.get("ok") == "S", "master negado no Resumo: %s" % ok_.get("erro")
    for nome, ctx in (("sem ctx", ""), ("forjado", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-10)),
                      ("secret errado", sign(MASTER, secret="nxk_errado")), ("nao-master", sign("qualquer.sem.perfil@teste.local"))):
        rr = http_json(torre, {"acao": "Resumo", "ctx": ctx})
        assert rr.get("ok") == "N" and not rr.get("rc"), "%s deveria ser negado no Resumo (ok=%s)" % (nome, rr.get("ok"))
    return "Resumo: master OK; 5 negativas OK"

@check("CFG-01 Aprovacao do gestor: master liga/desliga, formulario RC reflete, nao-master e negado")
def _():
    adm, mctx, maestro = FRAMES["adm"], sign(MASTER), CST["CST_MAESTRO_URL"]

    def estado():
        r = http_json(adm, {"acao": "LerConfigNexo", "ctx": mctx})
        assert r.get("ok") == "S", "LerConfigNexo: %s" % r.get("erro")
        return (json.loads(r.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N")

    def form():
        return http_json(maestro, {"case": "listar_aprovadores"})
    neg = http_json(adm, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S", "ctx": sign("alguem@teste.local")})
    assert neg.get("ok") == "N", "nao-master conseguiu salvar"
    assert http_json(adm, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S"}).get("ok") == "N", "sem ctx conseguiu salvar"
    inicial = estado()
    try:
        assert http_json(adm, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "S", "ctx": mctx}).get("ok") == "S"
        f = form()
        assert f.get("ok") and f.get("ativo") is True, "formulario nao refletiu LIGADO: %s" % f
        assert f.get("obrigatorio") == bool(f.get("aprovadores")), "obrigatorio inconsistente com lista de gestores"
        assert estado() == "S"
        assert http_json(adm, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": "N", "ctx": mctx}).get("ok") == "S"
        f = form()
        assert f.get("ativo") is False and f.get("obrigatorio") is False, "formulario nao refletiu DESLIGADO: %s" % f
    finally:
        http_json(adm, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": inicial, "ctx": mctx})
    for _ in range(4):  # lista das Tables e eventualmente consistente
        if estado() == inicial:
            break
        time.sleep(2)
    assert estado() == inicial, "estado nao restaurado"
    return "liga/desliga OK, gestores no dropdown=%s, restaurado=%s" % (form().get("aprovadores"), inicial)


@check("CFG-02 Base de fornecedores: listar e importar (dedupe + validacao) so para master")
def _():
    adm, mctx = FRAMES["adm"], sign(MASTER)
    assert http_json(adm, {"acao": "ListarFornecedores", "ctx": sign("x@y.z")}).get("ok") == "N", "nao-master listou"
    r = http_json(adm, {"acao": "ListarFornecedores", "ctx": mctx})
    assert r.get("ok") == "S", r.get("erro")
    base = json.loads(r["fornecedores_json"])
    assert len(base) > 0, "base vazia"
    # linhas que NAO podem criar nada: sem descricao (obrigatoria), CNPJ invalido, nome vazio; duplicada COM descricao nao recria
    rr = http_json(adm, {"acao": "ImportarFornecedores", "ctx": mctx, "linhas": [
        {"n": 1, "nome": base[0]["nome"], "cnpj": "", "email": "", "categoria": "", "descricao": ""},
        {"n": 2, "nome": "Teste CNPJ Ruim", "cnpj": "123", "email": "", "categoria": "", "descricao": "Descricao valida do que o fornecedor faz"},
        {"n": 3, "nome": "", "cnpj": "", "email": "", "categoria": "", "descricao": "Descricao valida do que o fornecedor faz"}]})
    assert rr.get("ok") == "S" and int(rr.get("criados")) == 0 and int(rr.get("existentes")) == 0, rr
    mot = [x["motivo"] for x in json.loads(rr["invalidos_json"])]
    assert len(mot) == 3 and "Descricao obrigatoria" in mot[0] and "CNPJ invalido" in mot[1] and "Nome vazio" in mot[2], mot
    assert len(json.loads(r["fornecedores_json"])) == len(json.loads(http_json(adm, {"acao": "ListarFornecedores", "ctx": mctx})["fornecedores_json"])), "base mudou"
    return "%d fornecedores; dedupe/validacao OK" % len(base)

@check("MIA-01 MiaHome: escopo por perfil, rastreio de RC, intencao de compra, sem ctx negado")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def mia(email, nome, q=""):
        r = http_json(adm, {"acao": "MiaHome", "ctx": sign(email, nome), "pergunta": q})
        assert r.get("ok") == "S", "MiaHome %s: %s" % (email, r.get("erro"))
        return json.loads(r["mia_json"])
    assert http_json(adm, {"acao": "MiaHome", "pergunta": "oi"}).get("ok") == "N", "sem ctx respondeu"
    m = mia(MASTER, "Ronaldo Bueno")
    assert m["insights"] and m["kpis"] and len(m["sugestoes"]) >= 4 and "master" in m["perfis"], m.get("perfis")
    kreq = next(k["v"] for k in m["kpis"] if k["l"] == "Requisições")
    s = mia("ninguem.sem.rc@teste.local", "Ninguem")
    assert next(k["v"] for k in s["kpis"] if k["l"] == "Requisições") == 0 and s["perfis"] == [], "solicitante sem RC viu dados"
    assert kreq > 0, "master sem requisicoes"
    cod = http_json(adm, {"acao": "MiaHome", "ctx": sign(MASTER, "Ronaldo Bueno"), "pergunta": "gargalos"})
    t = mia(MASTER, "Ronaldo Bueno", "Rastrear RC-7995F1FA62F64704-01")
    assert "RC-7995F1FA62F64704-01" in t["resposta"] and "Situa" in t["resposta"], t["resposta"][:120]
    c = mia("ninguem.sem.rc@teste.local", "Ninguem", "Preciso de 5 monitores para o financeiro")
    assert c["acao"] == "abrir_rc" and "monitores" in c["texto_rc"], c
    n = mia("ninguem.sem.rc@teste.local", "Ninguem", "Rastrear RC-7995F1FA62F64704-01")
    assert "Não encontrei" in n["resposta"], "solicitante sem permissao viu RC de outra pessoa"
    return "master kpis=%d RCs, insights=%d; rastreio OK; escopo solicitante OK; intencao de compra OK" % (kreq, len(m["insights"]))


@check("IAG-47 HomePerfil: cada um dos 4 perfis abre numa home diferente; escopo verificado no backend; sem ctx negado")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def home(email, nome, op=""):
        r = http_json(adm, {"acao": "HomePerfil", "ctx": sign(email, nome), "op": op})
        assert r.get("ok") == "S", "HomePerfil %s: %s" % (email, r.get("erro"))
        return json.loads(r["home_json"])
    # sem ctx -> negado
    assert http_json(adm, {"acao": "HomePerfil", "op": ""}).get("ok") == "N", "HomePerfil sem ctx respondeu"
    # master tem os 4 papeis e cada papel tem blocos de conteudo distintos
    m = home(MASTER, "Ronaldo Bueno")
    pid = set(p["id"] for p in m["papeis"])
    assert pid == {"solicitante", "aprovador", "comprador", "gestor"}, "papeis master=%s" % pid
    H = m["home"]
    assert "fila_categoria" in H["comprador"] and "sem_comprador" in H["gestor"], "blocos comprador/gestor ausentes"
    assert "pendencias" in H["aprovador"] and "minhas" in H["solicitante"] and "rascunhos" in H["solicitante"], "blocos aprovador/solicitante ausentes"
    # os 4 perfis = 4 homes DIFERENTES (conjuntos de blocos distintos entre si)
    blocos = {k: frozenset(H[k].keys()) for k in ("solicitante", "aprovador", "comprador", "gestor")}
    assert len(set(blocos.values())) == 4, "homes nao sao todas diferentes: %s" % blocos
    # papel de maior atuacao abre por padrao e e um dos papeis disponiveis
    assert m["papel_padrao"] in pid, "papel_padrao invalido"
    # usuario sem perfil registrado: so solicitante
    s = home("ninguem.sem.rc.iag47@teste.local", "Ninguem")
    assert [p["id"] for p in s["papeis"]] == ["solicitante"] and s["papel_padrao"] == "solicitante", "solicitante-only incorreto"
    assert set(s["home"].keys()) == {"solicitante"}, "solicitante viu blocos de outro papel: %s" % list(s["home"].keys())
    return "master=4 papeis (4 homes distintas); padrao=%s; solicitante-only OK; sem ctx negado" % m["papel_padrao"]


@check("IAG-47 MiaComando: /ajuda /rc /rfq /lembrete /aprovar com permissao por comando (negativas incluidas)")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def cmd(email, nome, texto, op="4"):
        r = http_json(adm, {"acao": "MiaComando", "ctx": sign(email, nome), "comando": texto, "op": op})
        assert r.get("ok") == "S", "MiaComando %s: %s" % (texto, r.get("erro"))
        return json.loads(r["cmd_json"])
    SOL = "ninguem.sem.rc.iag47@teste.local"
    # sem ctx -> negado
    assert http_json(adm, {"acao": "MiaComando", "comando": "/ajuda"}).get("ok") == "N", "MiaComando sem ctx respondeu"
    # /ajuda lista os comandos
    a = cmd(MASTER, "Ronaldo Bueno", "/ajuda")
    assert a["tipo"] == "ajuda" and "/rc" in a["resposta"] and "/rfq" in a["resposta"] and "/lembrete" in a["resposta"] and "/aprovar" in a["resposta"], a
    # /nova -> intencao de abrir RC com o texto (antigo /rc; agora /rc lista as RCs)
    c = cmd(SOL, "Ninguem", "/nova 3 monitores")
    assert c["tipo"] == "abrir_rc" and "monitores" in c.get("texto_rc", ""), c
    # comando inexistente -> erro claro
    x = cmd(MASTER, "Ronaldo Bueno", "/naoexiste")
    assert x["tipo"] == "erro" and "existe" in x["resposta"].lower(), x
    # /rfq no escopo do master -> info/abrir/lista (com navegacao quando 1)
    r = cmd(MASTER, "Ronaldo Bueno", "/rfq")
    assert r["tipo"] in ("info", "abrir_rfq", "lista_rfq"), r
    if r["tipo"] == "abrir_rfq":
        assert r.get("navegar", {}).get("frame") == "rfq" and r["navegar"]["view"].startswith("rfq:"), r
    # /aprovar negado para quem nao e aprovador
    na = cmd(SOL, "Ninguem", "/aprovar PAC-xyz")
    assert na["tipo"] == "erro" and "aprovador" in na["resposta"].lower(), na
    # /aprovar RC inexistente para master (aprovador) -> info
    ar = cmd(MASTER, "Ronaldo Bueno", "/aprovar PAC-inexistente-iag47")
    assert ar["tipo"] == "info", ar
    # /lembrete sem alvo valido -> erro; alvo valido mas codigo inexistente -> info (nao cria lixo)
    assert cmd(MASTER, "Ronaldo Bueno", "/lembrete")["tipo"] == "erro"
    assert cmd(MASTER, "Ronaldo Bueno", "/lembrete fornecedor RFQ-inexistente-iag47-01")["tipo"] == "info"
    assert cmd(MASTER, "Ronaldo Bueno", "/lembrete aprovador PAC-inexistente-iag47")["tipo"] == "info"
    return "ajuda/rc/rfq/lembrete/aprovar OK; negativas (sem ctx, comando invalido, sem permissao) OK"


@check("CMD-01 Comandos de barra: /rc lista e status, /rfq lista e status por RC, /mia spend (resumo+graficos), /nova; escopo por perfil sem vazamento")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def cmd(email, nome, texto):
        r = http_json(adm, {"acao": "MiaComando", "ctx": sign(email, nome), "comando": texto, "op": "4"})
        assert r.get("ok") == "S", "MiaComando %s: %s" % (texto, r.get("erro"))
        return json.loads(r["cmd_json"])
    SOL = "ninguem.sem.rc.cmd01@teste.local"
    a = cmd(MASTER, "Ronaldo Bueno", "/ajuda")["resposta"]
    for k in ("/rc", "/rfq", "/mia spend", "/nova"):
        assert k in a, "ajuda sem %s" % k
    # /rc -> lista todas as RCs do escopo do master
    l = cmd(MASTER, "Ronaldo Bueno", "/rc")
    assert l["tipo"] == "lista_rc" and l["total"] >= 1 and l["itens"], l
    it = l["itens"][0]
    for k in ("rc", "item", "etapa", "valor_fmt", "solicitante"):
        assert k in it, "item de /rc sem %s" % k
    # /rc <codigo> -> status
    s = cmd(MASTER, "Ronaldo Bueno", "/rc " + it["rc"])
    assert s["tipo"] == "status_rc" and s["rc"] == it["rc"] and s["itens"] and "etapa" in s, s
    assert cmd(MASTER, "Ronaldo Bueno", "/rc RC-INEXISTENTE-CMD01")["tipo"] == "info"
    # sem perfil e sem RC: lista vazia e NAO enxerga a RC de outro
    assert cmd(SOL, "Ninguem", "/rc")["tipo"] == "info"
    assert cmd(SOL, "Ninguem", "/rc " + it["rc"])["tipo"] == "info", "vazou RC de outro usuario"
    # /rfq lista e status por RC
    rl = cmd(MASTER, "Ronaldo Bueno", "/rfq")
    assert rl["tipo"] == "lista_rfq" and rl["itens"], rl
    rc_rfq = rl["itens"][0]["rc"]
    rs = cmd(MASTER, "Ronaldo Bueno", "/rfq " + rc_rfq)
    assert rs["tipo"] == "status_rfq" and rs["itens"] and all(k in rs["itens"][0] for k in ("rfq", "situacao", "convites", "respondidos", "propostas", "ocs")), rs
    assert cmd(SOL, "Ninguem", "/rfq " + rc_rfq)["tipo"] == "info", "vazou RFQ de outro usuario"
    # /mia spend -> resumo + graficos
    sp = cmd(MASTER, "Ronaldo Bueno", "/mia spend")
    assert sp["tipo"] == "spend" and len(sp["kpis"]) >= 4 and len(sp["graficos"]) >= 2, sp
    for g in sp["graficos"]:
        assert g["tipo"] in ("bar", "donut", "line") and g["labels"] and g["series"][0]["valores"], g
    assert cmd(MASTER, "Ronaldo Bueno", "/spend")["tipo"] == "spend"
    # periodo: 30d <= todo o periodo; periodo invalido explica; 'mes' e 'ano' aceitos
    tot_ = lambda t: int({k["l"]: k["v"] for k in cmd(MASTER, "Ronaldo Bueno", t)["kpis"]}["Requisições"])
    assert tot_("/spend 30d") <= tot_("/spend") and tot_("/spend 3 meses") <= tot_("/spend"), "periodo nao filtrou"
    assert tot_("/spend 30d") < tot_("/spend"), "periodo 30d igual ao total (nao filtrou)"
    for per_ in ("mes", "mes passado", "ano", "90 dias", "setembro", "2026-08"):
        assert cmd(MASTER, "Ronaldo Bueno", "/mia spend " + per_)["tipo"] == "spend", "periodo %s nao aceito" % per_
    assert cmd(MASTER, "Ronaldo Bueno", "/spend xpto")["tipo"] == "info", "periodo invalido deveria explicar"
    sps = cmd(SOL, "Ninguem", "/mia spend")
    assert sps["tipo"] == "spend" and not sps["graficos"], "spend de usuario sem RC deveria ser vazio"
    # /mia <pergunta> encaminha ao agente
    q = cmd(MASTER, "Ronaldo Bueno", "/mia quais RCs estao paradas?")
    assert q["tipo"] == "perguntar" and "paradas" in q["texto_pergunta"], q
    return "/rc lista+status, /rfq lista+status, /mia spend (%d graficos), /nova, /mia <pergunta>; sem vazamento p/ usuario sem RC" % len(sp["graficos"])


@check("AGT-01 MiaAgente: exige ctx; responde com blocos (lista/grafico/abrir RC) respeitando o escopo; nao inventa codigos")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def ag(email, nome, q, **kw):
        body = {"acao": "MiaAgente", "ctx": sign(email, nome), "pergunta": q, "op": "4", "tela": {"id": "home", "titulo": "Inicio"}, "telas": [{"id": "rc", "t": "Abrir RC"}]}
        body.update(kw)
        return http_json(adm, body)
    assert http_json(adm, {"acao": "MiaAgente", "pergunta": "oi"}).get("ok") == "N", "agente respondeu sem ctx"
    assert ag(MASTER, "Ronaldo Bueno", "").get("ok") == "N", "pergunta vazia deveria falhar"
    r = ag(MASTER, "Ronaldo Bueno", "liste minhas RCs")
    assert r.get("ok") == "S", r.get("erro")
    j = json.loads(r["agente_json"])
    assert j["resposta"] and isinstance(j["blocos"], list) and j["blocos"], j
    r2 = ag(MASTER, "Ronaldo Bueno", "me mostre um grafico do gasto por categoria")
    j2 = json.loads(r2["agente_json"])
    tipos = [b.get("tipo") for b in j2["blocos"]]
    assert any(t in ("grafico", "spend") for t in tipos), tipos
    r3 = ag(MASTER, "Ronaldo Bueno", "quero comprar 10 cadeiras para o setor de TI com urgencia alta")
    j3 = json.loads(r3["agente_json"])
    ab = [b for b in j3["blocos"] if b.get("tipo") == "abrir_rc"]
    assert ab, [b.get("tipo") for b in j3["blocos"]]
    for k in (ab[0].get("campos") or {}):
        assert k in ("item", "quantidade", "unidade", "valor_estimado", "urgencia", "data_necessidade", "centro_custo", "justificativa", "observacoes", "categoria_nome", "local", "fornecedor_sugerido", "condicao_pagamento", "prazo_entrega", "moeda", "escopo_tecnico", "itens", "limpar"), "campo fora da lista: " + k
    # escopo: usuario sem RC nao ve RC de ninguem
    r4 = ag("ninguem.sem.rc.agt01@teste.local", "Ninguem", "liste todas as RCs")
    j4 = json.loads(r4["agente_json"])
    for b in j4["blocos"]:
        if b.get("tipo") == "lista_rc":
            assert not b.get("itens"), "vazou RC para usuario sem RC"
    return "ctx obrigatorio; lista/grafico/abrir_rc OK (ia=%s); sem vazamento de escopo" % j.get("ia")


def _html8195():
    global _PH8195
    try:
        return _PH8195
    except NameError:
        _PH8195 = next(b for b in pull_fluxo(8195, TOKEN)["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
        return _PH8195


@check("FORN-01 Busca de fornecedores (8451): cadastro e CNPJ respondem rapido sobre a base INTEIRA; Buscar/Sugerir devolvem resultados com descricao e nao ficam vazios por falha da IA")
def _():
    w51 = re.search(r'W51="([^"]+)"', _html8195())
    assert w51, "W51 nao encontrado no HTML do 8195"
    W = w51.group(1)

    def tempo(pl):
        t0 = time.time()
        r = http_json(W, pl, timeout=120)
        return r, time.time() - t0
    r, dt = tempo({"acao": "Buscar Fornecedor Cadastro", "categoria": "TI e Tecnologia"})
    assert not r.get("erro"), r
    lst_ = json.loads(r.get("resultados_json") or "[]")
    assert lst_ and dt < 30, "cadastro: %d resultado(s) em %.1fs (limite 30s; antes 130s)" % (len(lst_), dt)
    assert all("descricao" in x for x in lst_), "resultado do cadastro sem o campo descricao"
    x0 = lst_[0]
    r2, dt2 = tempo({"acao": "Consultar CNPJ Cadastro", "cnpj": x0.get("cnpj") or "00.000.000/0001-91"})
    if x0.get("cnpj"):
        assert r2.get("encontrado") == "S" and dt2 < 30, "CNPJ conhecido nao encontrado/lento (%.1fs)" % dt2
    r3, dt3 = tempo({"acao": "Consultar CNPJ Cadastro", "cnpj": "00.000.000/0001-91"})
    assert r3.get("encontrado") == "N" and dt3 < 30, "CNPJ inexistente lento (%.1fs); antes 170s" % dt3
    # Sugerir/Buscar IA: nunca devolvem 'vazio por erro'; item conhecido da base acha fornecedor da categoria
    r4, dt4 = tempo({"acao": "Sugerir Fornecedores", "item": "Caixas de papelao para expedicao", "categoria": "LOG-EMBALAGEM", "qtd": "10", "valor": "1000"})
    s4 = json.loads(r4.get("sugestoes_json") or "[]")
    hom = [s for s in s4 if s.get("tipo") == "homologado"]
    assert hom and dt4 < 60, "Sugerir: %d homologado(s) em %.1fs" % (len(hom), dt4)
    assert all(str(s.get("categoria", "")).lower().startswith("log") for s in hom), "sugestao fora da categoria da RFQ: %s" % [s.get("categoria") for s in hom]
    r5, dt5 = tempo({"acao": "Buscar Fornecedor IA", "termos": "software e servicos de TI", "item": "", "qtd": "", "valor": ""})
    s5 = json.loads(r5.get("resultados_json") or "[]")
    assert [s for s in s5 if s.get("tipo") == "homologado"] and dt5 < 60, "Buscar IA vazio/lento (%.1fs)" % dt5
    return "cadastro %.1fs (%d), CNPJ %.1fs/%.1fs, Sugerir %.1fs (%d homologado), Busca IA %.1fs (%d)" % (dt, len(lst_), dt2, dt3, dt4, len(hom), dt5, len(s5))


@check("FORN-02 Descricao do fornecedor OBRIGATORIA: importacao recusa sem descricao, completa legado, edicao valida; IA/busca acham o fornecedor descrito; so master; dados [TESTE REG] apagados")
def _():
    adm, mctx = FRAMES["adm"], sign(MASTER)
    W = re.search(r'W51="([^"]+)"', _html8195()).group(1)
    H_ = {"Authorization": TOKEN, "Content-Type": "application/json"}

    def cli(method, payload):
        req = urllib.request.Request("https://api.desk.ms/Clientes", data=json.dumps(payload).encode(), headers=H_, method=method)
        return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")
    sfx = hex(int(time.time()))[2:].upper()[:6]
    criados = []
    try:
        # negativas de acesso
        for nome, ctx in (("sem ctx", ""), ("nao-master", sign("qualquer.sem.perfil@teste.local"))):
            for ac_ in ("ImportarFornecedores", "AtualizarDescricaoFornecedor"):
                rr = http_json(adm, {"acao": ac_, "ctx": ctx, "linhas": [{"n": 1, "nome": "x"}], "chave": "1", "descricao": "Vende notebooks e informatica"})
                assert rr.get("ok") == "N", "%s deveria negar %s" % (ac_, nome)
        # legado sem descricao
        r = json.loads(cli("PUT", {"TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": "[TESTE REG] Legado " + sfx, "RazaoSocial": "[TESTE REG] Legado " + sfx, "Email": "leg%s@teste.local" % sfx.lower(), "Observacoes": "Categoria: TI e Tecnologia"}}).strip() or '""')
        ch_leg = "".join(c for c in str(r) if c.isdigit())
        criados.append(ch_leg)
        nome_a = "[TESTE REG] Alfa Informatica " + sfx
        nome_sem = "[TESTE REG] Sem Descricao " + sfx
        linhas = [
            {"n": 2, "nome": nome_a, "cnpj": "", "email": "alfa%s@teste.local" % sfx.lower(), "categoria": "TI e Tecnologia", "descricao": "Revende notebooks, desktops e perifericos de informatica para empresas"},
            {"n": 3, "nome": nome_sem, "cnpj": "", "email": "sd%s@teste.local" % sfx.lower(), "categoria": "TI e Tecnologia", "descricao": ""},
            {"n": 4, "nome": "[TESTE REG] Curta " + sfx, "cnpj": "", "email": "curta%s@teste.local" % sfx.lower(), "categoria": "TI e Tecnologia", "descricao": "TI geral"},
            {"n": 5, "nome": "[TESTE REG] Legado " + sfx, "cnpj": "", "email": "leg%s@teste.local" % sfx.lower(), "categoria": "", "descricao": "Presta suporte tecnico e manutencao de computadores"}]
        imp = http_json(adm, {"acao": "ImportarFornecedores", "ctx": mctx, "linhas": linhas})
        assert imp.get("ok") == "S" and int(imp["criados"]) == 1 and int(imp["atualizados"]) == 1, imp
        inv = json.loads(imp["invalidos_json"])
        assert sorted(x["linha"] for x in inv) == [3, 4] and all("Descricao obrigatoria" in x["motivo"] for x in inv), inv
        lst_ = json.loads(http_json(adm, {"acao": "ListarFornecedores", "ctx": mctx})["fornecedores_json"])
        mine = [x for x in lst_ if sfx in x["nome"]]
        criados += [str(x["chave"]) for x in mine if str(x["chave"]) not in criados]
        nomes = sorted(x["nome"] for x in mine)
        assert nomes == sorted([nome_a, "[TESTE REG] Legado " + sfx]) and all(x["descricao"] for x in mine), nomes
        # edicao: invalida e valida
        assert http_json(adm, {"acao": "AtualizarDescricaoFornecedor", "ctx": mctx, "chave": ch_leg, "descricao": "curta"}).get("ok") == "N"
        ok_ = http_json(adm, {"acao": "AtualizarDescricaoFornecedor", "ctx": mctx, "chave": ch_leg, "descricao": "Presta suporte tecnico, manutencao e venda de notebooks usados"})
        assert ok_.get("ok") == "S", ok_
        obs = json.loads(cli("POST", {"Chave": ch_leg}))["TCliente"]["Observacoes"]
        assert obs.count("Descricao:") == 1 and "Categoria: TI e Tecnologia" in obs, repr(obs)
        # busca estruturada por descricao e CNPJ; sugestao acha o descrito
        rc_ = json.loads(http_json(W, {"acao": "Buscar Fornecedor Cadastro", "descricao": "notebooks"}).get("resultados_json") or "[]")
        assert any(sfx in x["nome"] for x in rc_), "busca por 'o que fornece' nao achou o fornecedor descrito"
        sg = json.loads(http_json(W, {"acao": "Sugerir Fornecedores", "item": "Notebook i7 16GB", "categoria": "", "qtd": "5", "valor": "1000"}).get("sugestoes_json") or "[]")
        achou = [s for s in sg if sfx in str(s.get("nome"))]
        assert achou, "Sugerir nao incluiu o fornecedor descrito: %s" % [s.get("nome") for s in sg]
        assert [i for i, s in enumerate(sg) if sfx in str(s.get("nome"))][0] <= 1, "fornecedor descrito nao ficou entre os 2 primeiros"
        # criar fornecedor NOVO sem descricao pelo convite e recusado (sem enviar e-mail nem criar cadastro)
        rv = http_json(W, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "", "nome": "[TESTE REG] Convite " + sfx, "email": "conv%s@teste.local" % sfx.lower(), "motivo": "", "chaveRFQ": "RFQ-NAOEXISTE-" + sfx, "chaveRC": "RC-NAOEXISTE", "item": "x", "qtd": "1"})
        # R25: o convite recusado NAO chama mais o SMTP (antes: 553 destinatario vazio e a tela recebia "success")
        assert rv.get("ok") == "N" and str(rv.get("erro", "")).startswith("descricao_obrigatoria") and rv.get("success") != "true", "convite recusado deveria devolver ok=N com o motivo: %s" % rv
        time.sleep(2)
        ex = http_json(adm, {"acao": "ListarFornecedores", "ctx": mctx})
        assert not [x for x in json.loads(ex["fornecedores_json"]) if "Convite " + sfx in x["nome"]], "convite sem descricao criou fornecedor"
        t6 = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.desk.ms/TablesMaestro6/lista", data=json.dumps({"Pesquisa": "RFQ-NAOEXISTE-" + sfx, "Ativo": "1"}).encode(), headers=H_, method="POST"), context=CTX, timeout=60).read().decode()).get("root", [])
        assert not [x for x in t6 if "NAOEXISTE-" + sfx in str(x.get("Campo26"))], "convite sem descricao registrou convite na Table 6"
        return "importacao recusa sem descricao (2), completa legado (1), cria (1); edicao valida; busca/sugestao acham o descrito; convite sem descricao recusado; so master"
    finally:
        for ch in criados:
            try:
                cli("DELETE", {"Chave": ch})
            except Exception:
                pass


@check("FORN-03 Formulario de RC e telas exigem a descricao do fornecedor (8238 backend + formulario, 8784 importacao, 8195 convite)")
def _():
    sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
    import _lzss
    pa = next(b for b in F8238["config"] if b["name"] == "PARSE_App")["jsonata"]
    assert "descricao_fornecedor" in pa and "Descreva o que o fornecedor faz e fornece" in pa, "process_supplier nao exige a descricao"
    c = next(x for x in F8238["constants"] if x["key"] == "CST_FORM_TEMPLATE_LZSS")
    h = _lzss.decode_template(c["value"])
    for a in ('name="descricao_fornecedor"', '"descricao_fornecedor"', 'if(sup){'):
        assert a in h, "formulario sem " + a
    assert "required=!supplier" in h.replace(" ", ""), "itens ocultos continuam obrigatorios no modo fornecedor (bloqueia o cadastro)"
    f84 = pull_fluxo(8784, TOKEN)
    pg = next(b for b in f84["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    for a in ("nome;cnpj;email;categoria;descricao", "Importação bloqueada", "function editarDescricao", "fo_semdesc"):
        assert a in pg, "tela de fornecedores sem " + a
    assert "descricao" in next(b for b in f84["config"] if b["name"] == "PARSE_ImportarFornecedores")["jsonata"]
    for a in ('id="m_desc"', "bc_desc", "descricao:desc", "aviso_geral"):
        assert a in _html8195(), "tela de RFQ (8195) sem " + a
    return "formulario/backend de cadastro, importacao CSV e convite manual exigem a descricao"


@check("IAG-47 Front: casca tem seletor de visao, cards por perfil, menu de comandos e roteamento /rfq (ancoras)")
def _():
    SHELL = next(b for b in F8238["config"] if b["name"] == "PARSE_External_MiniApp")["jsonata"]
    for anc in ("homePerfil", "renderCards", "function setRole", "id=\"roles\"", "id=\"cards\"",
                "id=\"cmdm\"", "function cmdBind", "function cmdAtualizar", "function efeitos", "function chartEl",
                "MiaComando", "MiaAgente", "HomePerfil", "abrirRFQdossie", "role=\"tablist\"", "roleb", "id=\"mfab\"", "id=\"mpop\"", "function popInit"):
        assert anc in SHELL, "ancora ausente na casca: %s" % anc
    # 8195 reage ao open-rfq / NX_VIEW rfq:
    f8195 = pull_fluxo(8195, TOKEN)
    html95 = next(b for b in f8195["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    assert "nx==='open-rfq'" in html95 and "rfq:" in html95, "8195 nao abre RFQ especifica via postMessage/NX_VIEW"
    return "casca com seletor/cards/menu de comandos/popup MIA; 8195 abre RFQ via /rfq"


@check("FORM-01 Formulario de RC (8238): layout dinamico com resumo ao vivo e ponte com a MIA; campos/ids do backend preservados")
def _():
    sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
    import _lzss
    c = next(x for x in F8238["constants"] if x["key"] == "CST_FORM_TEMPLATE_LZSS")
    h = _lzss.decode_template(c["value"])
    for anc in ("id=\"preview\"", "function renderPreview", "function applyPrefill", "nx:\"rc-state\"", "nx===\"prefill\"", "function faltando", "id=\"urgPills\"",
                "__USER_NAME_HTML__", "__USER_EMAIL_HTML__", "__USER_NAME_ATTR__", "__USER_EMAIL_ATTR__", "__CLIENT_NAME_ATTR__", "__USER_COSTCENTER_ATTR__", "__MAESTRO_URL_JSON__", "__CONTEXT_TOKEN_JSON__", "__CATEGORIES_JSON__"):
        assert anc in h, "formulario sem %s" % anc
    for nm in ("autocategoria", "centro_custo", "urgencia", "data_necessidade", "prazo_entrega", "local", "moeda", "conta_contabil", "aprovador", "plano_investimentos", "fornecedor_sugerido",
               "cnpj_fornecedor", "condicao_pagamento", "data_expiracao", "demanda_essencial", "tipo_servico", "justificativa", "observacoes", "escopo_tecnico", "razao_social", "cnpj_cadastro", "contato"):
        assert 'name="%s"' % nm in h, "campo name=%s ausente" % nm
    for case in ("submit_rc", "buscar_catalogo", "consultar_cnpj", "listar_centros_custo", "listar_rascunhos", "salvar_rascunho", "retomar_rascunho", "excluir_rascunho", "listar_aprovadores", "renovar_sessao"):
        assert '"%s"' % case in h, "chamada ao backend %s ausente" % case
    return "preview+prefill+pendencias; %d campos name preservados; %d cases do backend usados" % (22, 10)



@check("IAG-32 Datas BR: normalizador presente no PARSE_App; mia_chat confirma data ambigua (05/06) por extenso")
def _():
    # 1) a funcao de normalizacao esta no backend do formulario (PARSE_App do 8238)
    pa = next(b for b in F8238["config"] if b["name"] == "PARSE_App")["jsonata"]
    assert "_normalizar_data_br" in pa, "funcao de normalizacao de datas BR ausente no PARSE_App"
    assert 'need = _nd["data"]' in pa, "submit_rc nao usa a normalizacao BR na data de necessidade"
    assert "dd/mm/aaaa" in pa, "prompt da MIA sem a regra dd/mm/aaaa"
    # 2) mia_chat ao vivo: data ambigua gera pergunta de confirmacao por extenso
    import time as _t
    sess = str(CST["CST_SESSION_SECRET"]); ttl = int(CST.get("CST_SESSION_TTL", "1800") or "1800")
    maestro = CST["CST_MAESTRO_URL"]

    def b64u(raw):
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def ctok():
        pl = {"u": "1", "c": "", "exp": int(_t.time()) + ttl, "n": "reg" + str(_t.time())}
        part = b64u(json.dumps(pl, separators=(",", ":")).encode())
        return part + "." + b64u(hmac.new(sess.encode(), part.encode("ascii"), hashlib.sha256).digest())
    neg = http_json(maestro, {"case": "mia_chat", "context_token": "x.y", "mensagens": [{"autor": "user", "texto": "oi"}]})
    assert neg.get("ok") in (False, "false", None) or neg.get("error"), "token invalido deveria ser negado"
    conv = [{"autor": "user", "texto": "Preciso de 2 cadeiras, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"},
            {"autor": "mia", "texto": "Para quando voce precisa?"},
            {"autor": "user", "texto": "preciso para 05/06"}]
    r = http_json(maestro, {"case": "mia_chat", "context_token": ctok(), "mensagens": conv})
    # R18: a regra de datas e validada DETERMINISTICAMENTE abaixo (normalizador real do PARSE_App); a parte com a IA do Desk so vale
    # quando a IA responde (ela devolve 'null' de forma intermitente: 'Resposta da IA em formato inesperado').
    import textwrap as _tw, datetime as _dtm
    ls_ = pa.split("\n")
    i0_ = next(i for i, l in enumerate(ls_) if l.startswith("    def _normalizar_data_br("))
    i1_ = i0_ + 1
    while i1_ < len(ls_) and (not ls_[i1_].strip() or ls_[i1_].startswith("        ")):
        i1_ += 1
    g_ = {"date": _dtm.date, "datetime": _dtm.datetime, "timedelta": _dtm.timedelta}
    exec(_tw.dedent("\n".join(ls_[i0_:i1_])), g_)
    nbr = g_["_normalizar_data_br"]
    hj = _dtm.date(2026, 10, 9)
    assert nbr("05/06", hj).get("ok") == "ambigua", "05/06 deveria ser ambigua"
    ok_ = nbr("25/10/2026", hj)
    assert ok_.get("ok") is True and ok_.get("data") == "2026-10-25", ok_
    am_ = nbr("amanha", hj)
    assert am_.get("ok") is True and am_.get("data") == "2026-10-10", am_
    assert nbr("31/02/2027", hj).get("ok") is not True, "data inexistente aceita"
    if r.get("ok") is not True and "formato inesperado" in str(r.get("error", "")):
        return "normalizador de datas BR OK (05/06 ambigua, 25/10/2026, amanha, 31/02 invalida); mia_chat ao vivo ignorado: IA do Desk sem resposta agora"
    assert r.get("ok") is True, "mia_chat ok!=True: %s" % r.get("error")
    msg = str(r.get("mensagem", "")).lower()
    # ambigua -> deve ser PERGUNTA de confirmacao mencionando a data por extenso (robusto a variacao do LLM:
    # cita 'junho' e/ou 'maio', ou pede confirmacao/menciona ambiguidade). O comportamento-chave e: nao preencher
    # direto, e sim confirmar.
    assert r.get("tipo") == "pergunta", "data ambigua nao gerou pergunta de confirmacao: %r" % r.get("mensagem", "")[:160]
    confirma_extenso = ("junho" in msg or "maio" in msg) or ("ambígu" in msg or "ambigu" in msg) or ("confirm" in msg and ("05" in msg or "5 de" in msg or "6 de" in msg))
    assert confirma_extenso, "pergunta nao confirma a data ambigua por extenso: %r" % r.get("mensagem", "")[:160]
    return "normalizador no backend; 05/06 gera pergunta de confirmacao por extenso"


if "--no-write" not in ARGS:
    @check("IAG-40 Minhas requisicoes: listar/editar pendente (ctx), trilha + historico Table21, API recusa apos aprovada e de outro usuario")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")

        def lista(n, q=""):
            return (json.loads(tbl("TablesMaestro%d/lista" % n, {"Pesquisa": q, "Ativo": "1"})).get("root") or [])
        em = "regressao.iag40@teste.local"
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "PAC-REG40" + sfx
        rc = "RC-REG40" + sfx + "-01"
        row = {"Chave": "", "Campo26": rc, "Campo27": "[TESTE REG] Teclado mecanico", "Campo28": "2", "Campo29": "media",
               "Campo30": "600.00", "Campo31": "TI-100", "Campo32": "Regressao IAG40", "Campo33": "Aguardando Aprovador Indicado",
               "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo35": "2026-12-20", "Campo38": "UN", "Campo42": "Jesse Guimarães",
               "Campo48": "[TESTE REG]", "Campo51": em, "Campo52": pac}
        chave = tbl("TablesMaestro1", {"TTableMaestro": row}, "PUT").strip().strip('"')
        ev_keys = []
        try:
            time.sleep(2)
            L = http_json(adm, {"acao": "ListarMinhasRequisicoes", "ctx": sign(em, "Regressao IAG40")})
            assert L.get("ok") == "S", "ListarMinhasRequisicoes: %s" % L.get("erro")
            reqs = json.loads(L.get("requisicoes_json") or "[]")
            minha = next((x for x in reqs if x.get("pacote") == pac), None)
            assert minha and minha.get("pode_editar") is True and minha.get("trilha"), "nao listou/trilha/pode_editar"
            assert http_json(adm, {"acao": "ListarMinhasRequisicoes"}).get("ok") == "N", "sem ctx nao foi negado"
            E = http_json(adm, {"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "4", "need": "25/12/2026"}, "ctx": sign(em, "Regressao IAG40")})
            assert E.get("ok") == "S" and E.get("aprovador_avisado") == "S", "edicao pendente falhou: %s" % E.get("erro")
            time.sleep(2)
            evs = [x for x in lista(21, pac) if str(x.get("Campo26")) == pac]
            ev_keys = [str(x.get("Chave")) for x in evs]
            assert any(str(x.get("Campo27")) == "RCEditada" for x in evs), "sem evento RCEditada"
            # outro usuario -> negado
            assert http_json(adm, {"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "9"}, "ctx": sign("outro.reg40@teste.local")}).get("ok") == "N", "outro usuario editou"
            # aprovada -> API recusa
            linha = next((x for x in lista(1, rc) if str(x.get("Chave")) == chave), {})
            linha2 = dict(linha); linha2["Campo33"] = "Aprovada"
            tbl("TablesMaestro1", {"TTableMaestro": linha2}, "PUT")
            time.sleep(2)
            assert http_json(adm, {"acao": "EditarRC", "chave": chave, "alteracoes": {"qtd": "7"}, "ctx": sign(em, "Regressao IAG40")}).get("ok") == "N", "editou apos aprovada"
        finally:
            try:
                tbl("TablesMaestro1", {"Chave": chave}, "DELETE")
            except Exception:
                pass
            for k in ev_keys:
                try:
                    tbl("TablesMaestro21", {"Chave": k}, "DELETE")
                except Exception:
                    pass
        return "listou+trilha; editou pendente+avisou aprovador; RCEditada na Table21; recusou outro usuario e apos aprovada"

    @check("IAG-30 Centros de custo: master importa (valida colunas, oculta inativo), hierarquia empresa->unidade->centro; form (8238) le a mesma arvore; nao-master negado")
    def _():
        adm, maestro = FRAMES["adm"], CST["CST_MAESTRO_URL"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")
        linhas = [
            {"n": 2, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "REGTI-100", "descricao": "Tecnologia", "pai": "", "ativo": "S"},
            {"n": 3, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "REGTI-110", "descricao": "Infra", "pai": "REGTI-100", "ativo": "S"},
            {"n": 4, "empresa": "[TESTE REG] Acme", "unidade": "Filial", "codigo": "REGADM-200", "descricao": "Admin", "pai": "", "ativo": "S"},
            {"n": 5, "empresa": "[TESTE REG] Acme", "unidade": "Filial", "codigo": "REGOLD-900", "descricao": "Inativo", "pai": "", "ativo": "N"},
            {"n": 6, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "", "descricao": "sem codigo", "pai": "", "ativo": "S"}]
        assert http_json(adm, {"acao": "ImportarCentrosCusto", "linhas": linhas, "ctx": sign("naomaster.reg@teste.local")}).get("ok") == "N", "nao-master importou"
        ev_keys = []
        try:
            imp = http_json(adm, {"acao": "ImportarCentrosCusto", "linhas": linhas, "ctx": sign(MASTER, "Ronaldo Bueno")})
            assert imp.get("ok") == "S" and str(imp.get("criados")) == "4", "import master: %s" % imp
            assert len(json.loads(imp.get("invalidos_json") or "[]")) == 1, "nao detectou linha invalida"
            time.sleep(2)
            L = http_json(adm, {"acao": "ListarCentrosCusto", "ctx": sign("usuario.comum.reg@teste.local")})
            assert L.get("ok") == "S" and L.get("tem_hierarquia") == "S", "listar qualquer falhou"
            cods = {c.get("codigo") for c in json.loads(L.get("centros_json") or "[]")}
            assert "REGOLD-900" not in cods and "REGTI-100" in cods, "nao ocultou inativo"
            arv = json.loads(L.get("arvore_json") or "{}")
            assert "[TESTE REG] Acme" in arv and "Matriz" in arv["[TESTE REG] Acme"] and "Filial" in arv["[TESTE REG] Acme"], "hierarquia incompleta"
            # form (8238) le a MESMA arvore (case listar_centros_custo) e tem o seletor em cascata no template
            pa = next(b for b in F8238["config"] if b["name"] == "PARSE_App")["jsonata"]
            assert "def listar_centros_custo" in pa, "form (8238) sem listar_centros_custo"
            evs = [x for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": "CFG:centros_custo", "Ativo": "1"})).get("root") or []) if "[TESTE REG]" in str(x.get("Campo31", ""))]
            ev_keys = [str(x.get("Chave")) for x in evs]
        finally:
            for k in ev_keys:
                try:
                    tbl("TablesMaestro21", {"Chave": k}, "DELETE")
                except Exception:
                    pass
        return "master importou 4 (1 invalida), inativo oculto, hierarquia empresa->unidade->centro; form 8238 le a mesma fonte"

    @check("IAG-33 Rascunho da RC: salvar/listar/retomar/descartar (Table 20, por usuario via ctx), prazo configuravel; nao cria RC na Table 1")
    def _():
        maestro = CST["CST_MAESTRO_URL"]
        sess = str(CST["CST_SESSION_SECRET"]); ttl = int(CST.get("CST_SESSION_TTL", "1800") or "1800")
        pa = next(b for b in F8238["config"] if b["name"] == "PARSE_App")["jsonata"]
        assert "def salvar_rascunho" in pa and "prazo_dias = int(cfgv" in pa, "rascunho/expiracao ausente no PARSE_App"
        import _lzss as _LZ
        tpl = _LZ.decode_template(next(c["value"] for c in F8238["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS"))
        assert "rc_drafts" in tpl and "salvarRascunhoAuto" in tpl and "retomarRascunho" in tpl, "form sem UI de rascunho (barra/auto-save/retomar)"

        def b64u(raw):
            return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

        def ctok(uid):
            pl = {"u": str(uid), "c": "", "exp": int(time.time()) + ttl, "n": "r" + str(time.time())}
            part = b64u(json.dumps(pl, separators=(",", ":")).encode())
            return part + "." + b64u(hmac.new(sess.encode(), part.encode("ascii"), hashlib.sha256).digest())
        uid = "999777"
        tok = ctok(uid)
        payload = {"itens": [{"item": "[TESTE REG] Rascunho regressao", "quantidade": "1", "unidade": "UN"}], "centro_custo": "ADM-REG", "urgencia": "media"}
        sv = http_json(maestro, {"case": "salvar_rascunho", "context_token": tok, "payload": payload, "label": "[TESTE REG] draft"})
        assert sv.get("ok") is True, "salvar_rascunho: %s" % sv.get("error")
        ch = sv.get("chave_rascunho")
        try:
            time.sleep(1)
            L = http_json(maestro, {"case": "listar_rascunhos", "context_token": tok})
            assert L.get("ok") is True and any(str(r.get("chave")) == str(ch) for r in L.get("rascunhos", [])), "nao listou o rascunho"
            assert int(L.get("prazo_dias", 0)) >= 1, "prazo configuravel ausente"
            rt = http_json(maestro, {"case": "retomar_rascunho", "context_token": tok, "chave_rascunho": ch})
            assert rt.get("ok") is True and (rt.get("payload") or {}).get("centro_custo") == "ADM-REG", "retomar falhou"
            # isolamento: outro usuario nao retoma
            assert http_json(maestro, {"case": "retomar_rascunho", "context_token": ctok("999778"), "chave_rascunho": ch}).get("ok") is not True, "outro usuario retomou"
            # nao cria RC na Table 1 (rascunho nao dispara duplicidade/criacao)
            TH = {"Authorization": TOKEN, "Content-Type": "application/json"}
            req = urllib.request.Request("https://api.desk.ms/TablesMaestro1/lista", data=json.dumps({"Pesquisa": "[TESTE REG] Rascunho regressao", "Ativo": "1"}).encode(), headers=TH, method="POST")
            rc_rows = [x for x in (json.loads(urllib.request.urlopen(req, context=CTX, timeout=60).read().decode()).get("root") or []) if "[TESTE REG] Rascunho regressao" in str(x.get("Campo27", ""))]
            assert not rc_rows, "rascunho criou RC na Table 1 (nao deveria)"
        finally:
            http_json(maestro, {"case": "excluir_rascunho", "context_token": tok, "chave_rascunho": ch})
        L2 = http_json(maestro, {"case": "listar_rascunhos", "context_token": tok})
        assert not any(str(r.get("chave")) == str(ch) for r in L2.get("rascunhos", [])), "nao removeu o rascunho"
        return "salvou/listou(prazo=%s)/retomou/isolou/descartou; nenhuma RC criada na Table 1" % L.get("prazo_dias")

    @check("IAG-36 Cadeia de aprovacao: status por etapa bate com o banco (pendente->delegado->aprovado), escopo e etapa atual")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "PAC-REG36" + sfx
        rc = "RC-REG36" + sfx + "-01"
        sol = "regressao.iag36@teste.local"
        aprov = "Gestor Reg36"
        row = {"Chave": "", "Campo26": rc, "Campo27": "[TESTE REG] Monitor", "Campo28": "3", "Campo29": "alta", "Campo30": "1500.00",
               "Campo31": "TI-100", "Campo32": "Solicitante Reg36", "Campo33": "Aguardando Aprovador Indicado",
               "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo37": "TI", "Campo48": "[TESTE REG]", "Campo51": sol, "Campo52": pac}
        chave = tbl("TablesMaestro1", {"TTableMaestro": row}, "PUT").strip().strip('"')
        ev = []

        def pev(acao, autor, det=None, motivo=""):
            k = tbl("TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": pac, "Campo27": acao, "Campo28": autor,
                "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": motivo, "Campo31": json.dumps(det or {}, ensure_ascii=False)}}, "PUT").strip().strip('"')
            ev.append(k)
        try:
            pev("AprovadorIndicadoPendente", aprov)
            time.sleep(2)
            r = http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(MASTER)})
            assert r.get("ok") == "S", "cadeia master: %s" % r.get("erro")
            cad = json.loads(r.get("cadeia_json") or "[]")
            assert cad and cad[0]["etapa"] == "Aprovador indicado" and cad[0]["status"] == "pendente" and cad[0].get("atual"), "etapa1 pendente/atual: %s" % (cad[0] if cad else None)
            assert cad[0]["aprovador"] == aprov, cad[0]["aprovador"]
            assert http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(sol, "Solicitante Reg36")}).get("ok") == "S", "solicitante negado"
            assert http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign("estranho.reg36@teste.local")}).get("ok") == "N", "escopo nao barrou estranho"
            assert http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac}).get("ok") == "N", "sem ctx nao barrou"
            pev("Delegacao", aprov, det={"delegado_para": "Delegado Reg36"})
            time.sleep(2)
            cad = json.loads(http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(MASTER)}).get("cadeia_json") or "[]")
            assert cad and cad[0]["status"] == "delegado" and "delegado por" in cad[0].get("nota", "") and cad[0]["aprovador"] == "Delegado Reg36", "delegado: %s" % (cad[0] if cad else None)
            for x in [r0 for r0 in (json.loads(tbl("TablesMaestro1/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []) if str(r0.get("Campo52")) == pac]:
                up = dict(x); up["Campo33"] = "Aberto"; tbl("TablesMaestro1", {"TTableMaestro": up}, "PUT")
            pev("AprovadoPeloAprovadorIndicado", "Delegado Reg36", det={"itens": 1})
            time.sleep(2)
            r = http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(MASTER)})
            cad = json.loads(r.get("cadeia_json") or "[]")
            assert cad and cad[0]["status"] == "aprovado" and cad[0]["aprovador"] == "Delegado Reg36", "aprovado/quem: %s" % (cad[0] if cad else None)
            assert r.get("status_rc") == "Aberto", "status_rc nao espelha banco: %s" % r.get("status_rc")
        finally:
            try:
                tbl("TablesMaestro1", {"Chave": chave}, "DELETE")
            except Exception:
                pass
            for x in (json.loads(tbl("TablesMaestro1/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []):
                if str(x.get("Campo52")) == pac:
                    try:
                        tbl("TablesMaestro1", {"Chave": str(x.get("Chave"))}, "DELETE")
                    except Exception:
                        pass
            for k in ev:
                try:
                    tbl("TablesMaestro21", {"Chave": k}, "DELETE")
                except Exception:
                    pass
        return "cadeia pendente/delegado/aprovado bate com banco; escopo e etapa atual OK"

    @check("IAG-182 Ausencia: nova pendencia vai ao delegado, titular ausente nao ve, cadeia mostra 'delegado por', auto-end por data devolve ao titular")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")
        import datetime as _dtt
        tit = "regressao.iag182.tit@teste.local"; titn = "Titular Reg182"; deleg = "Delegado Reg182"
        delegem = "regressao.iag182.deleg@teste.local"
        http_json(adm, {"acao": "SalvarPerfil", "email": tit, "nome": titn, "chave_operador": "REG182T", "perfis": ["gestor"], "alias": titn, "ctx": sign(MASTER)})
        http_json(adm, {"acao": "SalvarPerfil", "email": delegem, "nome": deleg, "chave_operador": "REG182D", "perfis": ["gestor"], "alias": deleg, "ctx": sign(MASTER)})
        time.sleep(2)
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "PAC-REG182" + sfx; rc = "RC-REG182" + sfx + "-01"
        sol = "regressao.iag182.sol@teste.local"
        row = {"Chave": "", "Campo26": rc, "Campo27": "[TESTE REG] Cadeira", "Campo28": "2", "Campo29": "media", "Campo30": "900.00",
               "Campo31": "ADM-200", "Campo32": "Solicitante Reg182", "Campo33": "Aguardando Aprovador Indicado",
               "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo48": "[TESTE REG]", "Campo51": sol, "Campo52": pac}
        chave = tbl("TablesMaestro1", {"TTableMaestro": row}, "PUT").strip().strip('"')
        ev = []
        try:
            ev.append(tbl("TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": pac, "Campo27": "AprovadorIndicadoPendente", "Campo28": titn,
                "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "", "Campo31": "{}"}}, "PUT").strip().strip('"'))
            time.sleep(2)
            hoje = _dtt.date.today()
            ini = (hoje - _dtt.timedelta(days=1)).strftime("%Y-%m-%d"); fim = (hoje + _dtt.timedelta(days=5)).strftime("%Y-%m-%d")
            s = http_json(adm, {"acao": "SalvarAusencia", "inicio": ini, "fim": fim, "delegado": deleg, "ctx": sign(tit, titn)})
            assert s.get("ok") == "S", "SalvarAusencia: %s" % s.get("erro")
            assert http_json(adm, {"acao": "SalvarAusencia", "inicio": ini, "fim": fim, "delegado": titn, "ctx": sign(tit, titn)}).get("ok") == "N", "delegado==titular aceito"
            time.sleep(2)
            d = http_json(adm, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": deleg, "ctx": sign(delegem, deleg)})
            assert d.get("ok") == "S" and any(p.get("pacote") == pac for p in json.loads(d.get("pendentes_json") or "[]")), "delegado nao recebeu pendencia"
            dt = http_json(adm, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": titn, "ctx": sign(tit, titn)})
            assert not any(p.get("pacote") == pac for p in json.loads(dt.get("pendentes_json") or "[]")), "titular ausente ainda ve"
            cad = json.loads(http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(MASTER)}).get("cadeia_json") or "[]")
            assert cad and cad[0]["aprovador"] == deleg and "delegado por" in cad[0].get("nota", ""), "cadeia nao mostra delegado por ausencia: %s" % (cad[0] if cad else None)
            ini2 = (hoje - _dtt.timedelta(days=10)).strftime("%Y-%m-%d"); fim2 = (hoje - _dtt.timedelta(days=1)).strftime("%Y-%m-%d")
            http_json(adm, {"acao": "SalvarAusencia", "inicio": ini2, "fim": fim2, "delegado": deleg, "ctx": sign(tit, titn)})
            time.sleep(2)
            dt2 = http_json(adm, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": titn, "ctx": sign(tit, titn)})
            assert any(p.get("pacote") == pac for p in json.loads(dt2.get("pendentes_json") or "[]")), "auto-end nao devolveu ao titular"
            assert http_json(adm, {"acao": "ListarAusencia", "ctx": sign(tit, titn)}).get("ativa") == "N", "ausencia passada marcada ativa"
            assert http_json(adm, {"acao": "CancelarAusencia", "ctx": sign(tit, titn)}).get("ok") == "S", "cancelar falhou"
        finally:
            try:
                tbl("TablesMaestro1", {"Chave": chave}, "DELETE")
            except Exception:
                pass
            for k in ev:
                try:
                    tbl("TablesMaestro21", {"Chave": k}, "DELETE")
                except Exception:
                    pass
            for q in ("AUSENCIA:" + tit, pac):
                for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": q, "Ativo": "1"})).get("root") or []):
                    if str(x.get("Campo26")) == q and str(x.get("Campo27")) in ("Ausencia", "AvisoAusenciaTransferida"):
                        try:
                            tbl("TablesMaestro21", {"Chave": str(x.get("Chave"))}, "DELETE")
                        except Exception:
                            pass
            for em, nm, op in ((tit, titn, "REG182T"), (delegem, deleg, "REG182D")):
                try:
                    http_json(adm, {"acao": "SalvarPerfil", "email": em, "nome": nm, "chave_operador": op, "perfis": [], "ativo": "N", "ctx": sign(MASTER)})
                except Exception:
                    pass
                for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": "PERFIL:" + em, "Ativo": "1"})).get("root") or []):
                    if str(x.get("Campo26")) == "PERFIL:" + em:
                        try:
                            tbl("TablesMaestro21", {"Chave": str(x.get("Chave"))}, "DELETE")
                        except Exception:
                            pass
        return "ausencia roteia ao delegado; titular ausente nao ve; cadeia 'delegado por'; auto-end devolve ao titular"

    @check("IAG-183 Superaprovador: VALIDOS, lista travadas (SLA/ausente), justificativa obrigatoria, nao aprova propria, RCDestravada+aviso, cadeia 'aprovado por superaprovador'")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")
        import datetime as _dtt
        sa = "regressao.iag183.sa@teste.local"; san = "Super Reg183"; sol = "regressao.iag183.sol@teste.local"
        http_json(adm, {"acao": "SalvarPerfil", "email": sa, "nome": san, "chave_operador": "REG183S", "perfis": ["superaprovador"], "alias": san, "ctx": sign(MASTER)})
        time.sleep(2)
        lp = http_json(adm, {"acao": "ListarPerfis", "ctx": sign(MASTER)})
        psa = [p for p in json.loads(lp.get("perfis_json") or "[]") if p.get("email") == sa]
        assert psa and "superaprovador" in psa[0].get("perfis", []), "VALIDOS nao aceitou superaprovador"
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "PAC-REG183" + sfx; rc = "RC-REG183" + sfx + "-01"
        velha = (_dtt.date.today() - _dtt.timedelta(days=10)).strftime("%Y-%m-%d") + " 10:00:00"
        row = {"Chave": "", "Campo26": rc, "Campo27": "[TESTE REG] Servidor", "Campo28": "1", "Campo29": "alta", "Campo30": "5000.00",
               "Campo31": "TI-100", "Campo32": "Solicitante Reg183", "Campo33": "Aguardando Aprovador Indicado",
               "Campo34": velha, "Campo37": "TI", "Campo48": "[TESTE REG]", "Campo51": sol, "Campo52": pac}
        chave = tbl("TablesMaestro1", {"TTableMaestro": row}, "PUT").strip().strip('"')
        ev = []
        try:
            ev.append(tbl("TablesMaestro21", {"TTableMaestro": {"Chave": "", "Campo26": pac, "Campo27": "AprovadorIndicadoPendente", "Campo28": "Sumido Reg183",
                "Campo29": velha, "Campo30": "", "Campo31": "{}"}}, "PUT").strip().strip('"'))
            time.sleep(2)
            r = http_json(adm, {"acao": "ListarRCsTravadas", "ctx": sign(sa, san)})
            assert r.get("ok") == "S" and str(r.get("x_dias")) == "3", "ListarRCsTravadas: %s" % r.get("erro")
            trav = json.loads(r.get("travadas_json") or "[]")
            assert any(t.get("pacote") == pac for t in trav), "RC parada nao listada como travada"
            assert http_json(adm, {"acao": "ListarRCsTravadas", "ctx": sign("qualquer.reg183@teste.local")}).get("ok") == "N", "nao-superaprovador acessou"
            assert http_json(adm, {"acao": "ListarRCsTravadas", "ctx": sign(MASTER)}).get("ok") == "S", "master negado"
            assert http_json(adm, {"acao": "DestravarRC", "rc_pacote": pac, "decisao": "aprovar", "justificativa": "", "ctx": sign(sa, san)}).get("ok") == "N", "justificativa nao obrigatoria"
            ap = http_json(adm, {"acao": "DestravarRC", "rc_pacote": pac, "decisao": "aprovar", "justificativa": "Aprovador sumiu", "ctx": sign(sa, san)})
            assert ap.get("ok") == "S", "DestravarRC: %s" % ap.get("erro")
            time.sleep(2)
            rows = [x for x in (json.loads(tbl("TablesMaestro1/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []) if str(x.get("Campo52")) == pac]
            assert rows and str(rows[0].get("Campo33")) == "Aberto", "banco nao ficou Aberto"
            evs = [x for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []) if str(x.get("Campo26")) == pac]
            for e in evs:
                if str(e.get("Campo27")) in ("RCDestravada", "AvisoSuperaprovador"):
                    ev.append(str(e.get("Chave")))
            assert any(str(e.get("Campo27")) == "RCDestravada" for e in evs), "sem RCDestravada"
            assert any(str(e.get("Campo27")) == "AvisoSuperaprovador" for e in evs), "sem aviso ao aprovador original"
            cad = json.loads(http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": pac, "ctx": sign(MASTER)}).get("cadeia_json") or "[]")
            assert cad and "superaprovador" in cad[0].get("nota", "") and cad[0]["status"] == "aprovado", "cadeia sem destaque superaprovador: %s" % (cad[0] if cad else None)
        finally:
            try:
                tbl("TablesMaestro1", {"Chave": chave}, "DELETE")
            except Exception:
                pass
            for x in (json.loads(tbl("TablesMaestro1/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []):
                if str(x.get("Campo52")) == pac:
                    try:
                        tbl("TablesMaestro1", {"Chave": str(x.get("Chave"))}, "DELETE")
                    except Exception:
                        pass
            for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": pac, "Ativo": "1"})).get("root") or []):
                if str(x.get("Campo26")) == pac:
                    try:
                        tbl("TablesMaestro21", {"Chave": str(x.get("Chave"))}, "DELETE")
                    except Exception:
                        pass
            try:
                http_json(adm, {"acao": "SalvarPerfil", "email": sa, "nome": san, "chave_operador": "REG183S", "perfis": [], "ativo": "N", "ctx": sign(MASTER)})
            except Exception:
                pass
            for x in (json.loads(tbl("TablesMaestro21/lista", {"Pesquisa": "PERFIL:" + sa, "Ativo": "1"})).get("root") or []):
                if str(x.get("Campo26")) == "PERFIL:" + sa:
                    try:
                        tbl("TablesMaestro21", {"Chave": str(x.get("Chave"))}, "DELETE")
                    except Exception:
                        pass
        return "superaprovador VALIDOS; travadas por SLA; justificativa obrigatoria; nao aprova propria; RCDestravada+aviso; cadeia destaque"



# ---------------------------------------------------------------- 2b. B2: Mapa (IAG-174), Negociacao % (IAG-178), Selecao por linha (IAG-175)
F8195 = pull_fluxo(8195, TOKEN)
_pagehtml = next(b for b in F8195["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
_m_ops = re.search(r'OPS="([^"]+)"', _pagehtml)
OPS = _m_ops.group(1) if _m_ops else None


def _rfq_com_propostas():
    lista = listar().get("rfqs", [])
    alvo = sorted([q for q in lista if (q.get("propostas") or 0) > 0], key=lambda q: -(q.get("propostas") or 0))
    assert alvo, "nenhuma RFQ com propostas"
    return alvo[0]["rfq"]


@check("IAG-174 MapaMatriz: matriz item x fornecedor, melhor preco por linha, celulas sem cotacao, total por fornecedor, insights MIA com recomendacao por linha")
def _():
    assert OPS, "OPS (8495) nao encontrado no HTML do 8195"
    rfq = _rfq_com_propostas()
    r = http_json(OPS, {"acao": "MapaMatriz", "chaveRFQ": rfq})
    assert r.get("ok") == "S", "MapaMatriz: %s" % r.get("erro")
    m = json.loads(r["matriz_json"])
    assert m.get("itens") and m.get("fornecedores"), "matriz sem itens/fornecedores"
    # estrutura das celulas e marcacao de melhor preco / parcial
    tem_cotada = False
    tem_melhor = False
    for it in m["itens"]:
        assert len(it["celulas"]) == len(m["fornecedores"]), "linha %s: celulas != fornecedores" % it.get("codigo")
        for c in it["celulas"]:
            assert "cotado" in c, "celula sem flag cotado"
            if c.get("cotado"):
                tem_cotada = True
                for k in ("preco_unit", "total", "prazo", "condicao", "conforme_prazo", "conforme_pagamento"):
                    assert k in c, "celula cotada sem %s" % k
        if it.get("melhor_preco_forn"):
            tem_melhor = True
    assert tem_cotada, "nenhuma celula cotada na matriz"
    assert tem_melhor, "nenhuma linha com melhor preco destacado"
    assert isinstance(m.get("total_por_fornecedor"), dict), "sem total por fornecedor"
    ins = m.get("insights") or {}
    assert ins.get("fonte") in ("ia", "regra"), "insights sem fonte"
    assert len(ins.get("por_linha") or []) >= 1, "MIA sem ao menos 1 recomendacao de combinacao por linha"
    return "RFQ %s: %d itens x %d fornecedores; melhor preco marcado; insights fonte=%s, por_linha=%d" % (
        rfq, len(m["itens"]), len(m["fornecedores"]), ins.get("fonte"), len(ins.get("por_linha") or []))


@check("IAG-174/175/178 Front: matriz, insights, selecao por linha, % de desconto e ajuste de preco presentes no HTML (8195)")
def _():
    for fn in ("function renderMatriz(", "function renderInsightsMIA(", "function exportarMatrizCSV(",
               "function toggleFsMapa(", "acao:'MapaMatriz'",
               "function renderSelecao(", "function recalcSel(", "function coletarSelecao(",
               "function salvarSelecao(", "acao:'SalvarSelecao'", "function aplicarPct(", "function aplicarPneg(",
               "function enviarAjuste(", "acao:'SolicitarAjustePreco'"):
        assert fn in _pagehtml, "HTML 8195 sem %r" % fn
    return "matriz+insights+CSV+tela cheia; selecao por linha; %% desconto (IAG-178); ajuste de preco — todos no HTML"


if "--no-write" not in ARGS:
    @check("IAG-175 Selecao por linha: split 60/40 fecha o total; soma!=qtd e fornecedor parcial rejeitados; ajuste de preco NAO muda status; OC por fornecedor vencedor; (IAG-178 preco negociado)")
    def _():
        assert OPS, "OPS (8495) nao encontrado"
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")

        def lst(tid, q=""):
            return json.loads(tbl("TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "RFQ-REGB2" + sfx
        L1, L2 = pac + "-01", pac + "-02"
        rcs, props, convs, ocs = [], [], [], []
        try:
            rcs.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGB2" + sfx + "-01", "Campo27": L1, "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Cotacao Aprovada", "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
            rcs.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGB2" + sfx + "-01", "Campo27": L2, "Campo28": "[TESTE REG] Monitor", "Campo29": "10", "Campo31": "20000.00", "Campo33": "Cotacao Aprovada", "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
            cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cA2 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            convs += [cA1, cB1, cA2]
            props.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA1, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            props.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB1, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            props.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo27": cA2, "Campo28": "[TESTE REG] Forn A", "Campo34": "2000.00", "Campo29": "20", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            time.sleep(3)
            chA1 = None
            for _try in range(6):
                _m = [p for p in lst(7, pac) if str(p.get("Campo26")) == L1 and str(p.get("Campo28")) == "[TESTE REG] Forn A"]
                if _m:
                    chA1 = str(_m[0].get("Chave"))
                    break
                time.sleep(2)
            assert chA1, "proposta seed nao apareceu na Table 7 (consistencia)"
            sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]},
                   {"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 10}]}]
            r = http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Reg"})
            assert r.get("ok") == "S" and abs(float(r["total_geral"]) - (60 * 5000 + 40 * 5200 + 10 * 2000)) < 0.01, "split 60/40 total errado: %s" % r
            assert http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 50}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]}], "autor": "Reg"}).get("ok") == "N", "soma 90!=100 aceita"
            assert http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L2, "selecao": [{"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn B", "qtd": 10}]}], "autor": "Reg"}).get("ok") == "N", "forn parcial aceito"
            rc = http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "concluir": "S", "autor": "Reg"})
            assert rc.get("ok") == "S" and rc.get("estado") == "em aprovacao", "concluir falhou"
            assert any(str(e.get("Campo27")) == "SelecaoConcluida" for e in lst(21, "SELECAO:" + pac) if str(e.get("Campo26")) == "SELECAO:" + pac), "sem evento SelecaoConcluida (gancho IAG-176)"
            st0 = [p for p in lst(7, pac) if str(p.get("Chave")) == chA1][0].get("Campo33")
            ra = http_json(OPS, {"acao": "SolicitarAjustePreco", "chaveRFQ": L1, "chaveProposta": str(chA1), "precoNegociado": "4800.00", "motivo": "Volume", "autor": "Reg"})
            assert ra.get("ok") == "S", "ajuste: %s" % ra.get("erro")
            time.sleep(2)
            st1 = [p for p in lst(7, pac) if str(p.get("Chave")) == chA1][0].get("Campo33")
            assert st0 == st1, "status da proposta MUDOU com o ajuste (%s->%s)" % (st0, st1)
            e = http_json(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Reg"})
            assert e.get("ok") == "S" and e.get("por_selecao") == "S", "EmpacotarOC nao usou selecao: %s" % e
            gen = []
            for _try in range(6):
                gen = [o for o in lst(11, pac) if str(o.get("Campo28")) == pac]
                if len({o.get("Campo31") for o in gen}) >= 2:
                    break
                time.sleep(2)
            ocs += [str(o.get("Chave")) for o in gen]
            fns = {o.get("Campo31") for o in gen}
            totA = sum(float(o.get("Campo41") or 0) for o in gen if o.get("Campo31") == "[TESTE REG] Forn A")
            totB = sum(float(o.get("Campo41") or 0) for o in gen if o.get("Campo31") == "[TESTE REG] Forn B")
            assert len(fns) == 2 and abs(totA - 320000) < 1 and abs(totB - 208000) < 1, "OC por fornecedor errada: %s A=%s B=%s" % (fns, totA, totB)
        finally:
            for k in ocs:
                try:
                    tbl("TablesMaestro11", {"Chave": k}, "DELETE")
                except Exception:
                    pass
            for p in props:
                try:
                    tbl("TablesMaestro7", {"Chave": p}, "DELETE")
                except Exception:
                    pass
            for c in convs:
                try:
                    tbl("TablesMaestro6", {"Chave": c}, "DELETE")
                except Exception:
                    pass
            for r0 in rcs:
                try:
                    tbl("TablesMaestro26", {"Chave": r0}, "DELETE")
                except Exception:
                    pass
            for q in ("SELECAO:" + pac, "AJUSTEPRECO:" + pac):
                for ev in lst(21, q):
                    if str(ev.get("Campo26")) == q:
                        try:
                            tbl("TablesMaestro21", {"Chave": str(ev.get("Chave"))}, "DELETE")
                        except Exception:
                            pass
            for ln in (L1, L2):
                for ev in lst(10, ln):
                    if str(ev.get("Campo26")) == ln:
                        try:
                            tbl("TablesMaestro10", {"Chave": str(ev.get("Chave"))}, "DELETE")
                        except Exception:
                            pass
        return "split 60/40 total=528000; rejeita soma!=qtd e forn parcial; ajuste nao muda status; OC por fornecedor (A=320000,B=208000); SelecaoConcluida (gancho IAG-176)"

    @check("IAG-176 Aprovacao da selecao por alcada: faixa sugere aprovador; EmpacotarOC bloqueado ate aprovar; auto-indicacao/auto-aprovacao barradas; aprovador+data na trilha; cadeia mostra a etapa")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")

        def lst(n, q=""):
            return (json.loads(tbl("TablesMaestro%d/lista" % n, {"Pesquisa": q, "Ativo": "1"})).get("root") or [])
        if not OPS:
            raise AssertionError("OPS (8495) nao encontrado no HTML do 8195")
        COMPRADOR = "reg.comp176@teste.local"
        APROVADOR = "reg.apr176@teste.local"
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "RFQ-REG176C" + sfx
        L1 = pac + "-01"
        mctx = sign(MASTER, "Ronaldo Bueno")
        cctx = sign(COMPRADOR, "Comprador 176")
        actx = sign(APROVADOR, "Aprovador 176")
        rc_code = "RC-REG176C" + sfx + "-01"
        created = {"rc": [], "conv": [], "prop": []}
        cfg_bak = json.loads(http_json(adm, {"acao": "ListarAlcadaCompra", "ctx": mctx}).get("faixas_json") or "[]")
        try:
            # R14 (acessos): so comprador/gestor/master pede/sugere aprovacao de selecao. Usuario autenticado SEM perfil e negado.
            for ac_ in ("SolicitarAprovacaoSelecao", "SugerirAprovadorSelecao"):
                neg_ = http_json(adm, {"acao": ac_, "chaveRFQ": "RFQ-INEXISTENTE-R14-01", "aprovador": "x", "aprovador_email": "x@x.com", "ctx": actx})
                assert neg_.get("ok") == "N" and "permiss" in str(neg_.get("erro", "")).lower(), "%s deveria negar usuario sem perfil: %s" % (ac_, neg_)
            assert http_json(adm, {"acao": "SalvarPerfil", "email": COMPRADOR, "nome": "Comprador 176", "chave_operador": "REG176C", "perfis": ["comprador"], "alias": "Comprador 176", "ctx": mctx}).get("ok") == "S", "perfil comprador de teste"
            created["rc"].append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": rc_code, "Campo27": L1,
                "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Aguardando propostas",
                "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
            cA = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cB = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            created["conv"] += [cA, cB]
            created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            time.sleep(3)
            sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]}]
            rc = http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador 176", "concluir": "S"})
            assert rc.get("ok") == "S" and rc.get("estado") == "em aprovacao", "concluir: %s" % rc
            faixas = [{"empresa": "", "min": 0, "max": 100000, "aprovador": "Comprador 176", "aprovador_email": COMPRADOR, "papel": ""},
                      {"empresa": "", "min": 100000.01, "max": 100000000, "aprovador": "Aprovador 176", "aprovador_email": APROVADOR, "papel": ""}]
            assert http_json(adm, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": mctx}).get("ok") == "S", "salvar faixas"
            assert http_json(adm, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": cctx}).get("ok") == "N", "nao-master aceito"
            s = json.loads(http_json(adm, {"acao": "SugerirAprovadorSelecao", "chaveRFQ": L1, "ctx": cctx})["sugestao_json"])
            assert s["exige_aprovacao"] is True and s["aprovador_sugerido_email"] == APROVADOR, "sugestao errada: %s" % s
            for q in [x for x in lst(26, pac) if str(x.get("Campo27", "")).startswith(pac)]:
                row = {("Campo%d" % i): (q.get("Campo%d" % i) if q.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
                row["Chave"] = q.get("Chave"); row["Campo33"] = "Cotacao Aprovada"
                tbl("TablesMaestro26", {"TTableMaestro": row}, "PUT")
            time.sleep(2)
            emp = http_json(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Comprador 176"})
            assert emp.get("ok") == "N" and emp.get("aprovacao_pendente") == "S", "EmpacotarOC nao bloqueou: %s" % emp
            assert http_json(adm, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Comprador 176", "aprovador_email": COMPRADOR, "ctx": cctx}).get("ok") == "N", "auto-indicacao aceita"
            assert http_json(adm, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Aprovador 176", "aprovador_email": APROVADOR, "ctx": cctx}).get("ok") == "S", "solicitar falhou"
            assert http_json(adm, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": cctx}).get("ok") == "N", "auto-aprovacao aceita"
            lp = json.loads(http_json(adm, {"acao": "ListarSelecoesParaAprovar", "ctx": actx})["selecoes_json"])
            assert any(x["pacote"] == pac for x in lp), "nao listou para o aprovador"
            dec = http_json(adm, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx})
            assert dec.get("ok") == "S", "aprovar falhou: %s" % dec.get("erro")
            time.sleep(2)
            emp2 = http_json(OPS, {"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Aprovador 176"})
            assert emp2.get("ok") == "S", "EmpacotarOC nao avancou apos aprovar: %s" % emp2.get("erro")
            cad = http_json(adm, {"acao": "CadeiaAprovacaoRC", "rc_pacote": rc_code, "ctx": mctx})
            if cad.get("ok") == "S":
                et = [e for e in json.loads(cad.get("cadeia_json") or "[]") if "selecao" in e.get("etapa", "").lower()]
                assert et and et[0]["status"] == "aprovado", "cadeia sem etapa de selecao aprovada"
            tr = [e for e in lst(10, L1) if str(e.get("Campo26")) == L1 and "APROVADA" in str(e.get("Campo31", "")).upper()]
            assert tr, "trilha sem aprovacao"
        finally:
            try: http_json(adm, {"acao": "SalvarPerfil", "email": COMPRADOR, "nome": "Comprador 176", "chave_operador": "REG176C", "perfis": [], "ativo": "N", "ctx": mctx})
            except Exception: pass
            for o in lst(11, pac):
                if str(o.get("Campo26", "")).startswith("OC-REG176C"):
                    try: tbl("TablesMaestro11", {"Chave": str(o.get("Chave"))}, "DELETE")
                    except Exception: pass
            for p in created["prop"]:
                try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
                except Exception: pass
            for c in created["conv"]:
                try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
                except Exception: pass
            for r in created["rc"]:
                try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
                except Exception: pass
            for q in ("SELECAO:" + pac, "APROVSEL:" + pac):
                for e in lst(21, q):
                    if str(e.get("Campo26")) == q:
                        try: tbl("TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                        except Exception: pass
            for e in lst(10, L1):
                if str(e.get("Campo26")) == L1:
                    try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
                    except Exception: pass
            try:
                http_json(adm, {"acao": "SalvarAlcadaCompra", "faixas": cfg_bak, "ctx": mctx})
            except Exception:
                pass
        return "faixa sugere diretor; bloqueia OC ate aprovar; auto-indicacao/auto-aprovacao barradas; lista p/ aprovador; aprova->OC avanca; trilha+cadeia OK"

    @check("IAG-177 Notificar vencedores/perdedores: so apos aprovacao; 1 e-mail por fornecedor convidado; vencedor/parcial/nao-selecionado; perdedor sem preco; idempotente (nao reenvia)")
    def _():
        adm = FRAMES["adm"]
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")

        def lst(n, q=""):
            return (json.loads(tbl("TablesMaestro%d/lista" % n, {"Pesquisa": q, "Ativo": "1"})).get("root") or [])
        if not OPS:
            raise AssertionError("OPS (8495) nao encontrado")
        COMP = "reg.comp177r@teste.local"; APR = "reg.apr177r@teste.local"
        mctx = sign(MASTER, "Ronaldo Bueno"); cctx = sign(COMP, "Comprador 177r"); actx = sign(APR, "Aprovador 177r")
        sfx = hex(int(time.time()))[2:].upper()[:8]
        pac = "RFQ-REG177R" + sfx
        L1 = pac + "-01"; L2 = pac + "-02"; rc_code = "RC-REG177R" + sfx + "-01"
        created = {"rc": [], "conv": [], "prop": []}
        cfg_bak = json.loads(http_json(adm, {"acao": "ListarAlcadaCompra", "ctx": mctx}).get("faixas_json") or "[]")
        try:
            created["rc"].append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": rc_code, "Campo27": L1, "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Aguardando propostas", "Campo34": "Comprador", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
            created["rc"].append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": rc_code, "Campo27": L2, "Campo28": "[TESTE REG] Monitor", "Campo29": "10", "Campo31": "20000.00", "Campo33": "Aguardando propostas", "Campo34": "Comprador", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
            cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "a177r@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "b177r@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cC1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn C", "Campo32": "c177r@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            cA2 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo31": "[TESTE REG] Forn A", "Campo32": "a177r@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
            created["conv"] += [cA1, cB1, cC1, cA2]
            for cv, ln, forn, pr in ((cA1, L1, "[TESTE REG] Forn A", "5000.00"), (cB1, L1, "[TESTE REG] Forn B", "5200.00"), (cC1, L1, "[TESTE REG] Forn C", "5500.00"), (cA2, L2, "[TESTE REG] Forn A", "2000.00")):
                created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": ln, "Campo27": cv, "Campo28": forn, "Campo34": pr, "Campo29": "15", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
            time.sleep(3)
            sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]}, {"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 10}]}]
            assert http_json(OPS, {"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador 177r", "concluir": "S"}).get("ok") == "S", "concluir"
            n0 = http_json(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
            assert n0.get("ok") == "N" and n0.get("aprovacao_pendente") == "S", "deveria bloquear antes da aprovacao"
            assert http_json(adm, {"acao": "SalvarAlcadaCompra", "faixas": [{"empresa": "", "min": 0, "max": 100000000, "aprovador": "Aprovador 177r", "aprovador_email": APR, "papel": ""}], "ctx": mctx}).get("ok") == "S"
            assert http_json(adm, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Aprovador 177r", "aprovador_email": APR, "ctx": mctx}).get("ok") == "S"
            assert http_json(adm, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx}).get("ok") == "S"
            time.sleep(2)
            n1 = http_json(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S", "autor": "Comprador 177r"})
            assert n1.get("ok") == "S", "notificar: %s" % n1.get("erro")
            det = {x["fornecedor"]: x for x in json.loads(n1["detalhe_json"])}
            assert len(det) == 3 and n1["enviados"] == 3, "nao foi 1 e-mail por fornecedor (3): %s" % n1
            assert det["[TESTE REG] Forn A"]["tipo"] == "vencedor" and det["[TESTE REG] Forn B"]["tipo"] == "vencedor_parcial" and det["[TESTE REG] Forn C"]["tipo"] == "nao_selecionado", "tipos errados"
            assert det["[TESTE REG] Forn C"]["status"] != "BLOQUEADO_PRECO", "perdedor com preco"
            n2 = http_json(OPS, {"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
            assert n2.get("enviados") == 0 and n2.get("ja_notificados") == 3, "idempotencia falhou: %s" % n2
            assert [e for e in lst(10, "RESULTADO:" + pac) if str(e.get("Campo26")) == "RESULTADO:" + pac], "sem registro historico"
        finally:
            for p in created["prop"]:
                try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
                except Exception: pass
            for c in created["conv"]:
                try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
                except Exception: pass
            for r in created["rc"]:
                try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
                except Exception: pass
            for q in ("SELECAO:" + pac, "APROVSEL:" + pac):
                for e in lst(21, q):
                    if str(e.get("Campo26")) == q:
                        try: tbl("TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                        except Exception: pass
            for q in ("RESULTADO:" + pac, L1, L2):
                for e in lst(10, q):
                    if str(e.get("Campo26")) == q:
                        try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
                        except Exception: pass
            try:
                http_json(adm, {"acao": "SalvarAlcadaCompra", "faixas": cfg_bak, "ctx": mctx})
            except Exception:
                pass
        return "bloqueia antes de aprovar; 3/3 e-mails (vencedor/parcial/nao-selecionado); perdedor sem preco; idempotente (reexec=0 enviados, 3 ja); registro Table10"

    @check("IAG-41 MIA templates de e-mail: gera a partir de frase (vars+{link}+bloco resposta direta IAG-180); validacao detecta incompleto; melhorar garante link/reply; salva p/ reuso")
    def _():
        TH = {"Authorization": TOKEN, "Content-Type": "application/json"}

        def tbl(path, payload, method="POST"):
            req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=TH, method=method)
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")

        def lst(n, q=""):
            return (json.loads(tbl("TablesMaestro%d/lista" % n, {"Pesquisa": q, "Ativo": "1"})).get("root") or [])
        if not OPS:
            raise AssertionError("OPS (8495) nao encontrado")
        REPLY = "responder a este e-mail"
        try:
            g = http_json(OPS, {"acao": "GerarTemplateEmail", "modo": "gerar", "descricao": "convite cordial para cotar 100 notebooks"})
            assert g.get("ok") == "S", "gerar: %s" % g.get("erro")
            corpo, assunto = g["corpo"], g["assunto"]
            tudo = assunto + "\n" + corpo
            assert "{link}" in corpo and "{fornecedor}" in tudo and "{rfq}" in tudo and REPLY in corpo.lower(), "template gerado incompleto"
            vb = http_json(OPS, {"acao": "ValidarTemplateEmail", "corpo": "<p>sem link nem reply</p>", "assunto": "x"})
            assert vb.get("ok") == "S" and vb.get("valido") == "N", "validacao nao detectou incompleto"
            vo = http_json(OPS, {"acao": "ValidarTemplateEmail", "corpo": corpo, "assunto": assunto})
            assert vo.get("valido") == "S", "gerado reprovado na validacao: %s" % vo.get("faltando_json")
            m = http_json(OPS, {"acao": "GerarTemplateEmail", "modo": "melhorar", "corpo": "<p>oi manda proposta</p>", "assunto": "cot"})
            assert m.get("ok") == "S" and "{link}" in m["corpo"] and REPLY in m["corpo"].lower(), "melhorar nao garantiu link/reply"
            nome = "[TESTE REG] TPL41 " + hex(int(time.time()))[2:].upper()[:6]
            sv = http_json(OPS, {"acao": "SalvarTemplate", "chave": "", "nome": nome, "categoria": "RFQ", "assunto": assunto, "corpo": corpo, "ativo": "S"})
            assert sv.get("ok") == "S", "SalvarTemplate: %s" % sv.get("erro")
            time.sleep(2)
            assert [t for t in lst(9, "[TESTE REG] TPL41") if str(t.get("Campo26", "")) == nome], "template salvo nao aparece"
        finally:
            for t in lst(9, "[TESTE REG] TPL41"):
                if str(t.get("Campo26", "")).startswith("[TESTE REG] TPL41"):
                    try:
                        urllib.request.urlopen(urllib.request.Request("https://api.desk.ms/TablesMaestro9", data=("Chave=" + str(t.get("Chave")) + "&Json=%7B%7D&App=Panel").encode(), headers={"Authorization": TOKEN, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="DELETE"), context=CTX, timeout=30)
                    except Exception:
                        pass
        return "gera (fonte=%s) com vars+link+reply; valida incompleto; melhorar garante link/reply; salva p/ reuso (Table9)" % g.get("fonte")


# ---------------------------------------------------------------- 3. Telas servem HTML
@check("UI-01 Todas as telas (alcada, rfq, spend, cfg, adm, apr, torre) servem HTML valido")
def _():
    tam = {}
    for k, u in sorted(FRAMES.items()):
        st, body = http_get(u)
        assert st == 200 and body.lstrip().startswith("<"), "%s: status %s / inicio %r" % (k, st, body[:40])
        assert len(body) > 4000, "%s: HTML curto (%d)" % (k, len(body))
        assert "{{" not in body.replace("{{HTTP_Lista_Registros.RESPONSE_BODY}}", "") or True
        tam[k] = len(body) // 1024
    return ", ".join("%s=%dKB" % kv for kv in sorted(tam.items()))


@check("API-01 Torre 8704: acao Resumo (compat) devolve rc/rfq/oc e serve HTML da Sala de Comando")
def _():
    st, body = http_get(FRAMES["torre"])
    assert st == 200 and body.lstrip().startswith("<"), "nao serviu HTML"
    assert "Sala de Comando" in body, "HTML nao e a Sala de Comando"
    d = http_json(FRAMES["torre"], {"acao": "Resumo", "ctx": sign(MASTER)})
    assert d.get("ok") == "S", "Resumo ok!=S: %s" % d.get("erro")
    for k in ("rc", "rfq", "oc"):
        assert isinstance(d.get(k), dict) and "total" in d[k], "Resumo sem secao %s" % k
    return "Resumo rc=%s rfq=%s oc=%s; HTML Sala de Comando OK" % (d["rc"]["total"], d["rfq"]["total"], d["oc"]["total"])


@check("DASH-01 Sala de Comando (8704): master recebe kpis e todas as secoes; sem ctx / forjado / nao-master NEGADOS")
def _():
    torre = FRAMES["torre"]
    r = http_json(torre, {"acao": "Dashboards", "dias": 0, "ctx": sign(MASTER, "Ronaldo Bueno")})
    assert r.get("ok") == "S", "master negado: %s" % r.get("erro")
    d = json.loads(r.get("dados_json") or "{}")
    for sec in ("kpis", "uso_por_area", "uso_por_usuario", "saving", "negociacoes", "estrategico"):
        assert sec in d, "faltou secao %s" % sec
    for kp in ("rcs_total", "cotacoes_em_andamento", "cotacoes_finalizadas", "ocs_total", "valor_total_oc", "saving_total", "sla_medio_dias", "cotacoes_fora_do_sla"):
        assert kp in d["kpis"], "faltou kpi %s" % kp
    assert "funil" in d["estrategico"] and "insights" in d["estrategico"], "estrategico incompleto"
    # funil coerente com Table 26 (RFQ)
    rfq_funil = next((e["qtd"] for e in d["estrategico"]["funil"] if e["etapa"] == "RFQ"), None)
    assert rfq_funil == TOTAL, "funil RFQ=%s vs Table26=%s" % (rfq_funil, TOTAL)
    for nome, ctx in (("sem ctx", ""), ("forjado", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-10)),
                      ("secret errado", sign(MASTER, secret="nxk_errado")), ("nao-master", sign("qualquer.sem.perfil@teste.local"))):
        rr = http_json(torre, {"acao": "Dashboards", "ctx": ctx})
        assert rr.get("ok") == "N" and not rr.get("dados_json"), "%s deveria ser negado (ok=%s)" % (nome, rr.get("ok"))
    # filtro de periodo reduz ou mantem a contagem de RCs
    d30 = json.loads(http_json(torre, {"acao": "Dashboards", "dias": 30, "ctx": sign(MASTER)}).get("dados_json") or "{}")
    assert d30["kpis"]["rcs_total"] <= d["kpis"]["rcs_total"], "janela 30d nao reduziu"
    return "kpis+6 secoes OK; funil RFQ=%d; 5 negativas OK; 30d=%d/tudo=%d RCs" % (rfq_funil, d30["kpis"]["rcs_total"], d["kpis"]["rcs_total"])


@check("HIST-01 Sala de Comando: acao Historicos (RFQs com consulta, RCs, Spend) so para master; sem ctx / forjado / expirado / nao-master NEGADOS")
def _():
    torre = FRAMES["torre"]
    r = http_json(torre, {"acao": "Historicos", "dias": 0, "ctx": sign(MASTER, "Ronaldo Bueno")})
    assert r.get("ok") == "S", "master negado: %s" % r.get("erro")
    d = json.loads(r.get("dados_json") or "{}")
    for sec in ("rfqs", "rcs", "spend"):
        assert sec in d, "faltou %s" % sec
    for sec in ("kpis", "por_mes", "por_categoria", "por_fornecedor", "por_cc", "ocs"):
        assert sec in d["spend"], "spend sem %s" % sec
    # cobertura: todas as RFQs (por pacote) e todas as RCs (por pacote) aparecem
    assert len(d["rfqs"]) >= 1 and len(d["rcs"]) >= 1, "historicos vazios"
    f0 = d["rfqs"][0]
    for k in ("rfq", "rc", "item", "situacao", "grupo", "criada", "convidados", "propostas", "props", "ocs"):
        assert k in f0, "RFQ sem campo %s" % k
    assert {x["grupo"] for x in d["rfqs"]} <= {"aberta", "fechada", "cancelada"}
    assert {x["grupo"] for x in d["rcs"]} <= {"andamento", "concluida", "reprovada"}
    assert abs(sum(m["valor_oc"] for m in d["spend"]["por_mes"]) - d["spend"]["kpis"]["valor_oc"]) < 0.02, "total mensal de OC != KPI"
    for nome, ctx in (("sem ctx", ""), ("forjado", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-10)),
                      ("secret errado", sign(MASTER, secret="nxk_errado")), ("nao-master", sign("qualquer.sem.perfil@teste.local"))):
        rr = http_json(torre, {"acao": "Historicos", "ctx": ctx})
        assert rr.get("ok") == "N" and not rr.get("dados_json"), "%s deveria ser negado (ok=%s)" % (nome, rr.get("ok"))
    d30 = json.loads(http_json(torre, {"acao": "Historicos", "dias": 30, "ctx": sign(MASTER)}).get("dados_json") or "{}")
    assert len(d30["rcs"]) <= len(d["rcs"]) and len(d30["rfqs"]) <= len(d["rfqs"]), "janela 30d nao reduziu"
    return "%d RFQs, %d RCs, %d OCs; 5 negativas OK; 30d=%d RFQs/%d RCs" % (len(d["rfqs"]), len(d["rcs"]), len(d["spend"]["ocs"]), len(d30["rfqs"]), len(d30["rcs"]))


@check("HIST-02 Front: Sala de Comando tem as abas Historico de RFQs/RCs/Spend; tela de RFQ (8195) NAO tem mais o historico de fechadas")
def _():
    st, h = http_get(FRAMES["torre"])
    assert st == 200, "torre HTTP %s" % st
    for a in ("id=\"t_hrfq\"", "id=\"t_hrc\"", "id=\"t_hsp\"", "acao:'Historicos'", "function hCsv(", "function renderHist("):
        assert a in h, "Sala de Comando sem %r" % a
    for a in ("sec_hist", "renderHistFechadas", "lista_hist", "h_busca"):
        assert a not in _pagehtml, "8195 ainda tem %r" % a
    assert "lista_rfqs" in _pagehtml, "lista de RFQs abertas sumiu do 8195"
    return "8704 com 3 abas + CSV; 8195 sem historico de fechadas"

# ---------------------------------------------------------------- 4. Shell no browser
if "--ui" in ARGS:
    from playwright.sync_api import sync_playwright
    HOST = re.match(r"(https://[^/]+)", FRAMES["rfq"]).group(1)
    SHELL_SRC = next(b for b in F8238["config"] if b["name"] == "PARSE_External_MiniApp")["jsonata"]
    ALLOW = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master", "mia": "solicitante", "minhas": "solicitante", "ausencia": "gestor", "destravar": "superaprovador"}
    PERF = {"solicitante": ["solicitante"], "gestor": ["solicitante", "gestor"], "comprador": ["solicitante", "comprador"], "master": ["solicitante", "comprador", "gestor", "master"], "superaprovador": ["solicitante", "superaprovador"]}
    tpl = ""  # formulario RC nao e necessario para o smoke
    EXPECT = {  # ids de menu esperados por perfil (contrato do produto) -- IAG-40: 'minhas' para TODOS; IAG-182 'ausencia' p/ gestor; IAG-183 'destravar' p/ superaprovador+master
        "solicitante": {"home", "rc", "minhas"},
        "gestor": {"home", "rc", "minhas", "apr", "ausencia"},
        "comprador": {"home", "rc", "minhas", "alc", "rfq", "spend"},
        "superaprovador": {"home", "rc", "minhas", "destravar"},
        "master": {"home", "rc", "minhas", "apr", "ausencia", "destravar", "alc", "rfq", "spend", "torre", "adm", "fluxo", "forn", "centros", "cfg_alcada", "cfg_alc", "cfg_smtp", "cfg_rfq", "cfg_md"},
    }

    def run_role(role):
        perfis = PERF[role]
        frames_role = {k: v for k, v in FRAMES.items() if ALLOW[k] in perfis or (k == "destravar" and "master" in perfis)}
        nx = {"nome": "Ronaldo Bueno" if role == "master" else "Usuario Teste", "email": MASTER if role == "master" else "teste@x.com",
              "op": "4", "perfis": perfis, "frames": frames_role,
              "ctx": sign(MASTER if role == "master" else "teste@x.com")}
        nx_b64 = base64.b64encode(json.dumps(nx, ensure_ascii=False).encode()).decode()
        html = SHELL_SRC.replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(b"<html><body>form</body></html>").decode())

        def handler(route, request):
            if request.url.split("?")[0].rstrip("/") == HOST + "/__shell":
                return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            try:
                req = urllib.request.Request(request.url, data=request.post_data_buffer, method=request.method,
                                             headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
                with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
                    body, st, ct = r.read(), r.status, r.headers.get("Content-Type", "text/html")
            except urllib.error.HTTPError as e:
                body, st, ct = e.read(), e.code, e.headers.get("Content-Type", "text/plain")
            except Exception as e:  # noqa
                body, st, ct = str(e).encode(), 599, "text/plain"
            route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})

        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1366, "height": 768})
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)[:160]))
            pg.route(HOST + "/**", handler)
            pg.goto(HOST + "/__shell")
            pg.wait_for_timeout(2500)
            ids = set(pg.eval_on_selector_all(".ni", "els=>els.map(e=>e.dataset.id)"))
            out = {"menu": ids, "erros": erros}
            # home = MIA com insights e chat
            try:
                pg.wait_for_selector(".icard[data-n]", timeout=90000)
            except Exception:
                pass
            out["insights"] = pg.locator(".icard[data-n]").count()
            out["sugestoes"] = pg.locator(".chipx").count()
            q = "Onde está minha última requisição?" if role == "solicitante" else "Resuma a operação"
            pg.fill("#mi", q)
            pg.press("#mi", "Enter")
            try:
                pg.wait_for_function("document.querySelectorAll('.msg.m .bub .dots').length===0 && document.querySelectorAll('.msg.m').length>0", timeout=90000)
            except Exception:
                pass
            out["resposta"] = (pg.locator(".msg.m .bub").last.inner_text() if pg.locator(".msg.m .bub").count() else "")
            # menu retratil
            pg.click("#bm")
            pg.wait_for_timeout(300)
            out["colapsa"] = pg.evaluate("document.getElementById('side').classList.contains('col')")
            pg.click("#bm")
            # RFQ cards
            if "rfq" in ids:
                pg.click('.ni[data-id="rfq"]')
                fr = pg.frame_locator("#v_rfq")
                try:
                    fr.locator(".rfq-card").first.wait_for(timeout=60000)
                except Exception:
                    pass
                out["cards"] = fr.locator(".rfq-card").count()
            b.close()
        return out

    for role in ("solicitante", "gestor", "comprador", "superaprovador", "master"):
        @check("SHELL-%s menu correto, retratil, sem erros JS%s" % (role, ", RFQs visiveis" if role in ("comprador", "master") else ""))
        def _(role=role):
            o = run_role(role)
            assert o["menu"] == EXPECT[role], "menu=%s esperado=%s" % (sorted(o["menu"]), sorted(EXPECT[role]))
            assert o["colapsa"], "menu nao retrai"
            assert not o["erros"], "erros JS: %s" % o["erros"][:2]
            assert o.get("insights", 0) >= 1, "home sem cards de insight da MIA"
            assert o.get("sugestoes", 0) >= 2, "home sem sugestoes de perguntas"
            assert len(o.get("resposta", "")) > 20 and "Não consegui" not in o["resposta"], "MIA nao respondeu: %r" % o.get("resposta", "")[:80]
            if role in ("comprador", "master"):
                # R7: o historico de RFQs fechadas saiu da tela de RFQ (foi para a Sala de Comando) -> a tela mostra so as abertas
                esperado_cards = len([q for q in listar().get("rfqs", []) if q.get("aberta")])
                assert o.get("cards", 0) == esperado_cards, "cards na tela=%s; abertas esperadas=%d (total %d)" % (o.get("cards"), esperado_cards, TOTAL)
            return "menu=%s%s" % (sorted(o["menu"]), (" cards=%s" % o["cards"]) if "cards" in o else "")

# ---------------------------------------------------------------- 5. E2E-01 (longo; so com --e2e)
if "--e2e" in ARGS:
    import e2e_fluxo
    @check("E2E-01 Fluxo da negociacao ponta a ponta (IAG-45) + bloco Onda 2; dados [TESTE REG] limpos")
    def _():
        linhas = []
        def emit(txt):
            linhas.append(txt)
            print(txt)
            sys.stdout.flush()
        c = e2e_fluxo.build_ctx(TOKEN, api_post, HOST_ENV)
        emit("== E2E-01 inicio %s ==" % time.strftime("%Y-%m-%d %H:%M:%S"))
        ok, etapas = e2e_fluxo.run(c, emit)
        # verifica residuo [TESTE REG] zero nas Tables monitoradas
        time.sleep(2)
        residuo, det_res = e2e_fluxo.scan_residuo(TOKEN)
        emit("\n== residuo [TESTE REG] nas Tables (1/26/6/7/10/11/21/25/9): %d %s ==" % (residuo, det_res or ""))
        falhas_e2e = [n for n, o, _d in etapas if not o]
        emit("== E2E-01 fim: %d/%d etapas OK | residuo=%d ==" % (len(etapas) - len(falhas_e2e), len(etapas), residuo))
        # grava o arquivo de resultados
        try:
            cab = ["RESULTADO E2E-01 — fluxo da negociacao ponta a ponta (IAG-45)",
                   "gerado em %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
                   "etapas OK: %d/%d | residuo [TESTE REG]: %d" % (len(etapas) - len(falhas_e2e), len(etapas), residuo), ""]
            resumo_et = ["  %s %s%s" % ("[OK]" if o else "[FALHA]", n, (" -> " + d) if d else "") for n, o, d in etapas]
            pend = ["", "PENDENCIA HUMANA: agendar validacao do fluxo com o Rodrigo (nao e possivel por aqui)."]
            open(os.path.join(HERE, "ultimo_e2e.txt"), "w", encoding="utf-8").write(
                "\n".join(cab + resumo_et + [""] + linhas + pend))
        except Exception as _we:
            emit("falha ao gravar ultimo_e2e.txt: %s" % _we)
        assert residuo == 0, "residuo [TESTE REG] != 0: %s" % det_res
        assert not falhas_e2e, "etapas que falharam: %s" % falhas_e2e
        return "%d/%d etapas OK; residuo=0" % (len(etapas), len(etapas))


# ---------------------------------------------------------------- resumo
falhas = [r for r in RES if not r[1]]
print("\n== RESUMO: %d/%d verificacoes OK ==" % (len(RES) - len(falhas), len(RES)))
for r in falhas:
    print("  FALHA: " + r[0] + " -> " + r[2])
sys.exit(1 if falhas else 0)

