# -*- coding: utf-8 -*-
"""S2 Suporte: montagem dos codigos (usada pelo deploy e pelos testes). Nao grava nada."""
import os, re, json, base64, zlib
AQUI = os.path.dirname(os.path.abspath(__file__))
EST = os.path.join(AQUI, "r20_inv", "suporte_deploy.json")
NOME_SUP, NOME_COR = "Nexo Manager - Suporte", "Nexo - Agente de Correcao"
TIPOS = [("bug", "Nexo - Suporte - Bug", "000001"), ("duvida", "Nexo - Suporte - Duvida", "000009"), ("configuracao", "Nexo - Suporte - Configuracao", "000009"),
         ("acesso", "Nexo - Suporte - Acesso", "000009"), ("melhoria", "Nexo - Suporte - Melhoria", "000009")]
ANC_LOGO = "    Nexo\n  </button>\n  <span class=\"sp\"></span>"
ANC_CSS = "</style>\n</head>"
ANC_INIT = "\npqInit();\n</script>"
TAG_CASCA = "/* ---- S2 suporte: botao ao lado da logo + chamados do usuario ---- */"
BOTAO = ('\n  <button class="sup-b0" id="bsup" type="button" aria-label="Suporte: abrir ou acompanhar chamados" title="Suporte do Nexo">'
         '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/><path d="M5.6 5.6l3.9 3.9M14.5 14.5l3.9 3.9M18.4 5.6l-3.9 3.9M9.5 14.5l-3.9 3.9"/></svg>'
         '<span class="lbl">Suporte</span></button>')


def ler(n):
    return open(os.path.join(AQUI, n), encoding="utf-8-sig").read()


def estado():
    return json.load(open(EST, encoding="utf-8")) if os.path.exists(EST) else {}


def salvar_estado(st):
    json.dump(st, open(EST, "w", encoding="utf-8"), indent=1)


def z_enc(o):
    return "z:" + base64.urlsafe_b64encode(zlib.compress(json.dumps(o, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")


PROIBIDAS = ("exec(", "eval(", "__import__", "subprocess", "os.system", "statistics", "importlib", "pickle", "marshal")


def checar(t, nome, chaves=0):
    assert t.count("{{") == chaves, "%s: '{{' inesperado (%d)" % (nome, t.count("{{"))
    if "<html" not in t[:2000].lower():
        pr = [w for w in PROIBIDAS if w in t]
        assert not pr, "%s contem palavras que a plataforma recusa: %s" % (nome, pr)
    try:
        t.encode("cp1252")
    except UnicodeEncodeError as e:
        raise AssertionError("%s fora do cp1252: %r" % (nome, t[e.start:e.end]))


def comum():
    return ler("s2_comum_fix.py")


def suporte(segredo, operadores, mgr_tid, sup_tid, self_url, autocats):
    code = (ler("s2_suporte_backend.py").replace("__SEGREDO__", segredo).replace("__OPERADORES__", operadores).replace("__MGR_TID__", str(mgr_tid))
            .replace("__SUP_TID__", str(sup_tid)).replace("__SELF_URL__", self_url).replace("__AUTOCATS__", json.dumps(autocats)))
    assert not re.search(r"__(SEGREDO|OPERADORES|MGR_TID|SUP_TID|SELF_URL|AUTOCATS)__", code), "placeholder no suporte"
    compile(code.split("\n", 1)[1], "suporte", "exec")
    checar(code, "suporte")
    return code


def agente(prefixo, segredo, sup_url, nexo_chave):
    code = ler("r24_agente_backend.py")
    assert code.count("# __COMUM_FIX__") == 1, "agente sem o marcador do codigo comum"
    code = (code.replace("# __COMUM_FIX__", comum()).replace("__AGENTE_SEGREDO__", segredo).replace("__PREFIXO__", prefixo)
            .replace("__SUP_URL__", sup_url).replace("__NEXO_CHAVE__", str(nexo_chave)))
    assert not re.search(r"__(AGENTE_SEGREDO|PREFIXO|SUP_URL|NEXO_CHAVE)__", code), "placeholder no agente"
    compile(code.split("\n", 1)[1], "agente", "exec")
    checar(code, "agente")
    return code


def corretor(prefixo, segredo):
    code = ler("s2_corretor_backend.py").replace("# __COMUM_FIX__", comum()).replace("__FIX_SEGREDO__", segredo).replace("__PREFIXO__", prefixo)
    assert not re.search(r"__(FIX_SEGREDO|PREFIXO|COMUM_FIX)__", code), "placeholder no corretor"
    compile(code.split("\n", 1)[1], "corretor", "exec")
    checar(code, "corretor")
    return code


def js_esc(s):
    s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), s)
    assert not re.search(r"(?<!&)&(?!&)", s), "'&' isolado no JS"
    return s


def sem_suporte(h):
    """remove as insercoes S2 da casca (CSS, botao e JS) para reaplicar uma versao nova"""
    h = re.sub(r"/\* S2 suporte \*/.*?(?=</style>\n</head>)", "", h, count=1, flags=re.S)
    h = re.sub(r'\n  <button class="sup-b0" id="bsup".*?</button>', "", h, count=1, flags=re.S)
    h = re.sub(re.escape(TAG_CASCA) + r".*?supInit\(\);\n", "", h, count=1, flags=re.S)
    return h


def casca(antes, agente_url):
    assert TAG_CASCA not in antes, "casca ja tem o suporte"
    for a in (ANC_LOGO, ANC_CSS, ANC_INIT):
        assert antes.count(a) == 1, "ancora da casca nao unica: %r" % a[:40]
    js = js_esc(ler("s2_casca_suporte.js").replace("__SUP_AGENTE_URL__", agente_url))
    h = antes.replace(ANC_CSS, ler("s2_casca_suporte.css") + ANC_CSS, 1)
    h = h.replace(ANC_LOGO, ANC_LOGO.replace("  </button>", "  </button>" + BOTAO), 1)
    h = h.replace(ANC_INIT, "\npqInit();\n" + js + "supInit();\n</script>", 1)
    checar(h, "casca", 2)
    return h


MGR_CSS = """
.tabs button[aria-pressed=true]{background:var(--az);color:#fff;border-color:var(--az)}
.kb{display:grid;grid-template-columns:150px 1fr 34px;gap:8px;align-items:center;font-size:13px;margin:3px 0}.kb div{background:#eef1f7;border-radius:6px;height:12px;overflow:hidden}.kb i{display:block;height:100%}
.kbn{display:flex;gap:10px;overflow-x:auto;padding-bottom:8px;align-items:flex-start}
.kcol{flex:0 0 230px;background:#f6f8fd;border:1px solid var(--bd);border-radius:10px;padding:8px;min-height:120px}
.kcol h3{font-size:13px;margin:0 0 8px;padding-top:6px;border-top:4px solid var(--az);display:flex;justify-content:space-between}.kcol h3 span{color:var(--mut)}
.kcard{display:flex;flex-direction:column;gap:3px;width:100%;text-align:left;background:#fff;border:1px solid var(--bd);border-radius:9px;padding:8px 9px;margin-bottom:8px;font:inherit;font-size:13px;cursor:pointer;color:var(--tx)}
.kcard:hover,.kcard.on{border-color:var(--az);box-shadow:0 0 0 1px var(--az) inset}.kcard:focus-visible{outline:3px solid #9db6f5}
.kc1{display:flex;justify-content:space-between;align-items:center}.kt{font-weight:600}
.pr{font-size:11px;font-weight:700;padding:1px 7px;border-radius:10px;background:var(--az2);color:var(--az)}.pr.P1{background:var(--erb);color:var(--er)}.pr.P2{background:var(--wab);color:var(--wa)}
.kh{font-size:.95rem;margin:0 0 6px}.kta{width:100%;padding:8px 10px;border:1px solid var(--bd);border-radius:8px;font:inherit}
.kdiff pre{background:#0e1b3d;color:#d6e0ff;border-radius:8px;padding:10px;font:12px/1.5 ui-monospace,Consolas,monospace;overflow:auto;max-height:360px;white-space:pre-wrap;margin:4px 0 10px}
.kdiff del{color:#ffb4ab;text-decoration:none;display:block}.kdiff ins{color:#9ff0b5;text-decoration:none;display:block}.kdiff .kx{color:#8a97b3}
#k_det:focus{outline:none}
"""
MGR_BTN_ANC = """<button type="button" role="tab" id="mt_amb" aria-selected="true" aria-controls="aba_amb" onclick="mtab('amb')">Ambientes</button>\n"""
MGR_BTN = """<button type="button" role="tab" id="mt_tkt" aria-selected="false" aria-controls="aba_tkt" onclick="mtab('tkt')">Tickets</button>\n"""
MGR_TAB_ANC = """<div id="aba_tst" role="tabpanel\""""
MGR_MTAB_A = "['amb','tst','uso','bug','sat','mig']"
MGR_MTAB_N = "['amb','tkt','tst','uso','bug','sat','mig']"
MGR_INIT = "if(TICKET)carregarAmbientes(true);\n</script>"
MGR_SUB_A = "Gestão de todos os ambientes com Nexo: cadastro, testes"
MGR_SUB_N = "Gestão de todos os ambientes com Nexo: cadastro, tickets de suporte, testes"


def pagina_manager(page, sup_url):
    if "s2_tickets" in page or 'id="aba_tkt"' in page:
        raise AssertionError("pagina ja tem a aba Tickets")
    for a in (ANC_CSS, MGR_BTN_ANC, MGR_TAB_ANC, MGR_MTAB_A, MGR_INIT, MGR_SUB_A):
        assert page.count(a) == 1, "ancora do Manager nao unica: %r" % a[:50]
    js = ler("s2_mgr_tickets.js").replace("__SUP_URL__", sup_url)
    js += "\nvar _mtab0=mtab;mtab=function(x){_mtab0(x);if(x==='tkt'&&!TK.carregou){TK.carregou=1;tkCarregar()}};\n"
    p = page.replace(ANC_CSS, MGR_CSS + ANC_CSS, 1).replace(MGR_BTN_ANC, MGR_BTN_ANC + MGR_BTN, 1)
    p = p.replace(MGR_TAB_ANC, ler("s2_mgr_tickets.html") + "\n" + MGR_TAB_ANC, 1).replace(MGR_MTAB_A, MGR_MTAB_N, 1).replace(MGR_SUB_A, MGR_SUB_N, 1)
    p = p.replace(MGR_INIT, js + MGR_INIT, 1)
    return p


ROUTER_A = 'NAO_MIGRAR_MAESTROS = {"Nexo - Agente de Gestao"}'
ROUTER_N = 'NAO_MIGRAR_MAESTROS = {"Nexo - Agente de Gestao", "Nexo - Agente de Correcao", "Nexo Manager - Suporte"}'


def backend_manager(back):
    if ROUTER_N in back:
        return back
    assert back.count(ROUTER_A) == 1, "ancora do Router nao encontrada"
    return back.replace(ROUTER_A, ROUTER_N, 1)
