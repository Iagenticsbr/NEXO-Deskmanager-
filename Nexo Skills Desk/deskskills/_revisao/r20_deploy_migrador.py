# -*- coding: utf-8 -*-
"""Implanta o 'Migrador de Ambiente' (Maestro + Embed no menu do operador do Painel) no ambiente atual.
Origem = SEMPRE o ambiente atual (token do CRON_comprai_auth, so no servidor); o operador informa so o destino.
Acesso: ao abrir pelo Painel, o Maestro entrega um ticket assinado (12 h) apenas para os operadores autorizados.
So mexe no Maestro do migrador e no embed dele (state em r20_inv/migrador_deploy.json).
Uso: python r20_deploy_migrador.py                       -> checagens (dry-run)
     python r20_deploy_migrador.py --apply [--operadores 4,10]
"""
import os, sys, re, json, time, secrets, base64, urllib.parse, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login, api_post, raw_post, raw_put, HOST_ENV, PREFIXO
import dm_deploy as dd
AQUI = os.path.dirname(os.path.abspath(__file__))
NOME = "Nexo Manager"
NOMES_ANTIGOS = ("Migrador de Ambiente", "Nexo - Migrador de Ambiente")
DESC = "Painel: Nexo Manager (ambientes, testes com fluxograma e migracao). Migrar clona este ambiente (Tables sem registros, Maestros, Crons, Embeds/mini apps do Space) em outro ambiente Desk Manager. O ambiente atual so e lido."
ESTADO = os.path.join(AQUI, "r20_inv", "migrador_deploy.json")
APPLY = "--apply" in sys.argv

st = json.load(open(ESTADO, encoding="utf-8")) if os.path.exists(ESTADO) else {}
if "--operadores" in sys.argv:
    st["operadores"] = sys.argv[sys.argv.index("--operadores") + 1]
st.setdefault("operadores", "4")
assert st.get("mgr_tid"), "rode antes r24_registro.py --apply (cria a Table do cadastro)"
assert re.match(r"^\d+(,\d+)*$", st["operadores"]), "--operadores deve ser lista de codigos: 4,10"

back = open(os.path.join(AQUI, "r20_migrador_backend.py"), encoding="utf-8").read()
page = open(os.path.join(AQUI, "r20_migrador_page.html"), encoding="utf-8").read()

def js_ascii(html):
    """A plataforma converte acentos em entidades HTML; dentro de <script> todo nao-ASCII vira \\uXXXX
    e todo '&' isolado vira \\x26 (a plataforma troca '&' por '&amp;')."""
    def conv(m):
        s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
        return re.sub(r"(?<!&)&(?!&)", r"\\x26", s)
    out = re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
    fora = re.sub(r"<script>.*?</script>", "", out, flags=re.S)
    assert "&" not in fora, "HTML fora do script contem '&' (a plataforma reescreve)"
    return out

def checar(chave="0", url="https://exemplo", segredo="x" * 64):
    b2 = (back.replace("__SELF_CHAVE__", str(chave)).replace("__PREFIXO_ORIGEM__", PREFIXO)
              .replace("__SEGREDO__", segredo).replace("__OPERADORES__", st["operadores"]).replace("__MGR_TID__", str(st.get("mgr_tid") or 0)))
    tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", PREFIXO).replace("__SUP_URL__", json.load(open(os.path.join(AQUI, "r20_inv", "suporte_deploy.json"), encoding="utf-8")).get("sup_url", "")))
    assert tpl.count('var TICKET="__TICKET__"') == 1, "marcador do ticket ausente"
    p2 = tpl.replace("__TICKET__", "")  # GET direto (fora do Painel): sem ticket = sem acesso
    compile(b2, "backend", "exec")
    for nome, t in (("backend", b2), ("pagina", p2)):
        assert "{{" not in t, "%s contem '{{' (a plataforma substituiria)" % nome
        assert not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|TICKET|MGR_TID)", t), "%s com placeholder" % nome
        try:
            t.encode("cp1252")
        except UnicodeEncodeError as e:
            raise AssertionError("%s com caractere fora do cp1252: %r" % (nome, t[e.start:e.end]))
    n = dd.node_check(p2, "migrador")
    return b2, tpl, p2, n

def bloco_embed(tpl, segredo):
    """O Painel monta o iframe do embed com src = "data:" + type + ";base64," + base64 (formato do 8653).
    HTML cru vira "data:undefined;base64,undefined" (tela em branco). Aqui a pagina ganha o ticket do operador."""
    b64 = base64.b64encode(tpl.encode("utf-8")).decode("ascii")
    src = ("#python,response!\n"
           "def pagina_embed(memoria):\n"
           " import base64, hmac, hashlib, time\n"
           " b = memoria.get(\"BEGIN_init\", {}) or {}\n"
           " op = str(b.get(\"operador_cod\") or \"\").strip()\n"
           " permitidos = set(x for x in \"%s\".split(\",\") if x)\n"
           " tk = \"\"\n"
           " if op in permitidos:\n"
           "  m = \"%%s|%%d\" %% (op, int(time.time()) + 43200)\n"
           "  tk = m + \"|\" + hmac.new(\"%s\".encode(), m.encode(), hashlib.sha256).hexdigest()\n"
           " html = base64.b64decode(\"%s\").decode(\"utf-8\").replace('var TICKET=\"__TICKET__\"', 'var TICKET=\"' + tk + '\"')\n"
           " return {\"type\": \"text/html\", \"base64\": base64.b64encode(html.encode(\"utf-8\")).decode(\"ascii\")}\n\n"
           "response = pagina_embed(memoria)\n") % (st["operadores"], segredo, b64)
    compile(src.split("\n", 1)[1], "embed", "exec")
    assert "{{" not in src
    return src

def montar_fluxo(b2, tpl, p2, segredo):
    A = "BEGIN_init.PARSE_Authorization"
    R = A + ".IF_Existe_Tipo_de_Acao"
    F = R + ".FALSE_Existe_Tipo_de_Acao"
    P = F + ".IF_Chamada_do_Painel"
    return {
        "config": [
            {"name": "BEGIN_init", "response_model": []},
            {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_comprai_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
            {"name": "IF_Existe_Tipo_de_Acao", "statement": "$exists({{BEGIN_init.acao}})"},
            {"name": "TRUE_Existe_Tipo_de_Acao", "return": {"msg": "", "pass": True}},
            {"name": "FALSE_Existe_Tipo_de_Acao", "return": {"msg": "", "pass": True}},
            {"name": "PARSE_Router", "jsonata": b2, "response_model": {}},
            {"name": "IF_Chamada_do_Painel", "statement": "$exists({{BEGIN_init.operador_cod}})"},
            {"name": "TRUE_Chamada_do_Painel", "return": {"msg": "", "pass": True}},
            {"name": "FALSE_Chamada_do_Painel", "return": {"msg": "", "pass": True}},
            {"name": "PARSE_Page_Embed", "jsonata": bloco_embed(tpl, segredo), "response_model": []},
            {"name": "PARSE_Page_Html", "jsonata": p2, "response_model": {}},
        ],
        "tree": "BEGIN_init;" + A + ";" + R + ";" + R + ".TRUE_Existe_Tipo_de_Acao;" + R + ".TRUE_Existe_Tipo_de_Acao.PARSE_Router;"
                + F + ";" + P + ";" + P + ".TRUE_Chamada_do_Painel;" + P + ".TRUE_Chamada_do_Painel.PARSE_Page_Embed;"
                + P + ".FALSE_Chamada_do_Painel;" + P + ".FALSE_Chamada_do_Painel.PARSE_Page_Html;",
        "constants": [],
        "cron": ["CRON_comprai_auth"],  # sem isso a plataforma nao injeta o token do cron na memoria do Maestro
    }

b2, tpl, p2, n = checar()
fx = montar_fluxo(b2, tpl, p2, "x" * 64)
print("checagens OK: python compila, %d script(s) passam no node --check, sem '{{', tudo em cp1252; %d blocos; operadores autorizados: %s"
      % (n, len(fx["config"]), st["operadores"]))
if not APPLY:
    print("dry-run: nada foi gravado. Use --apply para implantar.")
    sys.exit(0)

tok = login()
st.setdefault("segredo", secrets.token_hex(32))
# 1) Maestro (cria uma vez; reaproveita pelo nome atual ou antigo)
if not st.get("chave"):
    r = json.loads(api_post(tok, "/Maestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV))
    ex = [x for x in r.get("root") or [] if x.get("Nome") in (NOME,) + NOMES_ANTIGOS]
    if ex:
        st["chave"] = str(ex[0]["Chave"])
    else:
        dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": NOME, "Descricao": DESC, "PermPerf": [""]}, "TMaestroConstante": []}
        resp = raw_put(tok, "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel", host=HOST_ENV)
        st["chave"] = re.search(r"(\d+)\s*$", resp.strip()).group(1)
json.dump(st, open(ESTADO, "w", encoding="utf-8"))
d, f, tok = dd.pull(st["chave"], tok)
assert d["TMaestro"]["Nome"] in (NOME,) + NOMES_ANTIGOS, "chave nao corresponde ao migrador"
print("Maestro do migrador:", st["chave"], "| backup:", dd.backup(st["chave"], d, "R22-MIGRADOR"))
tok_antes = d["TMaestro"]["Token"]
if d["TMaestro"]["Nome"] != NOME or d["TMaestro"].get("Descricao") != DESC:
    dados = {"TMaestro": {"Chave": st["chave"], "UrlIcone": d["TMaestro"].get("UrlIcone") or "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": NOME, "Descricao": DESC, "PermPerf": [""]}, "TMaestroConstante": []}
    print("renomeando Maestro:", raw_put(tok, "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel", host=HOST_ENV)[:80])
    d, f, tok = dd.pull(st["chave"], tok)
    assert d["TMaestro"]["Nome"] == NOME, "renomear falhou"
url = d["TMaestro"]["Token"]
print("token do Maestro", "inalterado" if url == tok_antes else "MUDOU (a pagina usa o novo)")
b2, tpl, p2, n = checar(st["chave"], url, st["segredo"])
fluxo = montar_fluxo(b2, tpl, p2, st["segredo"])
dd.put(st["chave"], fluxo, tok)
d2, f2, _ = dd.pull(st["chave"], tok)
assert [x["name"] for x in f2["config"]] == [x["name"] for x in fluxo["config"]] and f2.get("tree") == fluxo["tree"], "blocos/arvore diferentes apos o PUT"
for nb in ("PARSE_Router", "PARSE_Page_Html", "PARSE_Page_Embed"):
    assert dd.bloco(f2, nb)["jsonata"] == dd.bloco(fluxo, nb)["jsonata"], "conteudo de %s diferente apos o PUT" % nb
json.dump(st, open(ESTADO, "w", encoding="utf-8"))
print("Fluxo publicado e conferido (%d bytes de backend, %d de pagina)." % (len(b2), len(p2)))

# 2) Embed no menu do operador do Painel
emb = {"Chave": st.get("embed") or "", "Titulo": NOME, "CodMaestro": st["chave"], "NomeMenuPortal": "", "NomeMenuPortalEnUs": "", "NomeMenuPortalEs": "", "OrdemMenuPortal": "",
       "NomeMenuOper": "Nexo Manager", "NomeMenuOperEnUs": "Nexo Manager", "NomeMenuOperEs": "", "OrdemMenuOper": "",
       "App": "Panel", "NomeAbaOper": "", "NomeAbaOperEnUs": "", "NomeAbaOperEs": "", "OrdemAbaOper": "", "Modal": "1"}
resp = raw_put(tok, "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False)) + "&Menu=EmbedMaestro&App=Panel", host=HOST_ENV)
if not st.get("embed"):
    m = re.search(r"(\d+)", resp); st["embed"] = m.group(1) if m else "?"
json.dump(st, open(ESTADO, "w", encoding="utf-8"))
e = json.loads(raw_post(tok, "/EmbedMaestro", {"Chave": st["embed"], "OrigemID": "", "App": "Panel"}, host=HOST_ENV)).get("TEmbedMaestro") or {}
assert e.get("Titulo") == NOME and st["chave"] in str(e.get("CodMaestro")) and e.get("NomeMenuOper") == "Nexo Manager" and not e.get("NomeAbaOper") and not e.get("NomeMenuPortal"), "embed nao ficou como esperado: %r" % e
assert str(e.get("TokenMaestro")) in url, "o embed aponta para outro token"
print("Embed %s: '%s' no menu do operador do Painel (sem aba no Space, sem portal)." % (st["embed"], e.get("Titulo")))

# 3) Verificacao ao vivo (somente leitura)
_c = ssl.create_default_context()
def post(body):
    rq = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return urllib.request.urlopen(rq, context=_c, timeout=120).read().decode("utf-8")
g = urllib.request.urlopen(d2["TMaestro"]["TokenGet"], context=_c, timeout=90).read().decode("utf-8", "replace")
assert "<title>Nexo Manager" in g and 'var TICKET=""' in g, "GET direto: pagina sem ticket esperada"
def pagina_painel(op):
    j = json.loads(post({"prefixo": PREFIXO, "operador_cod": op, "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}))
    assert j.get("type") == "text/html", "Painel nao recebeu {type, base64}: %r" % str(j)[:200]
    h = base64.b64decode(j["base64"]).decode("utf-8")
    return h, re.search(r'var TICKET="([^"]*)"', h).group(1)
op0 = st["operadores"].split(",")[0]
h, tk = pagina_painel(op0)
assert tk.startswith(op0 + "|"), "operador autorizado sem ticket"
_, tk_x = pagina_painel("999999")
assert tk_x == "", "operador NAO autorizado recebeu ticket"
def res(j):
    j = json.loads(j); return j.get("resultado", j) if isinstance(j, dict) else j
r1 = res(post({"acao": "origem", "ticket": tk}))
assert r1.get("ok") == "S" and r1.get("prefixo") == PREFIXO.lower(), "origem automatica falhou: %r" % r1
r2 = res(post({"acao": "origem"}))
assert r2.get("ok") == "N" and "negado" in r2.get("erro", "").lower(), "sem ticket deveria negar: %r" % r2
r3 = res(post({"acao": "origem", "ticket": tk[:-2] + ("00" if not tk.endswith("00") else "11")}))
assert r3.get("ok") == "N", "ticket adulterado deveria negar"
r4 = res(post({"acao": "conectar", "lado": "destino", "prefixo": PREFIXO, "chave_operador": "x", "chave_ambiente": "y", "ticket": tk}))
assert r4.get("ok") == "N" and "OUTRO ambiente" in r4.get("erro", ""), "destino = ambiente atual deveria bloquear: %r" % r4
r5 = res(post({"acao": "mgr_ambientes", "ticket": tk}))
assert r5.get("ok") == "S" and r5.get("ambientes"), "mgr_ambientes falhou: %r" % r5
assert all("agente_segredo" not in a and not any(len(str(v)) == 64 and re.match(r"^[0-9a-f]+$", str(v)) for v in a.values()) for a in r5["ambientes"]), "segredo vazou para o navegador"
for a in r5["ambientes"]:
    ri = res(post({"acao": "mgr_agente", "prefixo": a["prefixo"], "acao_agente": "info", "params": {}, "ticket": tk}))
    print("  agente %s: %s" % (a["prefixo"], {k: ri.get(k) for k in ("ok", "erro", "maestros", "tables", "versao_agente")}))
    assert ri.get("ok") == "S" and ri.get("prefixo") == a["prefixo"]
r6 = res(post({"acao": "mgr_agente", "prefixo": r5["ambientes"][0]["prefixo"], "acao_agente": "apagar_tudo", "params": {}, "ticket": tk}))
assert r6.get("ok") == "N", "acao fora da lista branca deveria ser negada"
print("verificado ao vivo: Painel recebe {type,base64} com ticket so p/ operador %s; origem automatica = %s (%s Maestros, %s Tables); sem ticket/adulterado = negado; destino igual a origem = bloqueado"
      % (st["operadores"], r1["prefixo"], r1["maestros"], r1["tables"]))
