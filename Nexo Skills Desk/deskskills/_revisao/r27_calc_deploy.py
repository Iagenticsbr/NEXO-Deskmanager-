# -*- coding: utf-8 -*-
"""R27: implanta a 'Calculadora Maestro e IA' (Table propria + Maestro + Embed no menu do operador do Painel) num ambiente.
Nao faz parte do Nexo: so le os Maestros/logs do ambiente; grava apenas na propria Table (precos e fotografias dos totais).
Uso: python r27_calc_deploy.py iagentics|hmg                 -> checagens (dry-run, nada gravado)
     python r27_calc_deploy.py iagentics --apply [--operadores 4,10] [--cron CRON_comprai_auth]"""
import os, sys, re, json, time, secrets, base64, urllib.parse, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests
import dm_deploy as dd
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
NOME = "Calculadora Maestro e IA"
MENU = "Calculadora Maestro e IA"
TABELA = "Calculadora_Maestro_IA"
DESC = "Painel: Calculadora de consumo (execucoes de Maestro por Maestro/acao e chamadas de IA), com tempo real e simulacao. So le o ambiente; grava so na Table Calculadora_Maestro_IA."
ESTADO = os.path.join(AQUI, "r20_inv", "calc_deploy.json")

def js_ascii(html):
    """A plataforma troca acentos por entidades e '&' isolado por '&amp;' ao servir: dentro de <script> vira \\uXXXX / \\x26."""
    def conv(m):
        s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
        return re.sub(r"(?<!&)&(?!&)", r"\\x26", s)
    out = re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
    fora = re.sub(r"<script>.*?</script>", "", out, flags=re.S)
    assert "&" not in fora, "HTML fora do script contem '&' (a plataforma reescreve)"
    return out

def montar(prefixo, chave="0", url="https://exemplo", segredo="x" * 64, operadores="4", tid=0):
    back = open(os.path.join(AQUI, "r27_calc_backend.py"), encoding="utf-8").read()
    page = open(os.path.join(AQUI, "r27_calc_page.html"), encoding="utf-8").read()
    b2 = (back.replace("__SELF_CHAVE__", str(chave)).replace("__PREFIXO__", prefixo).replace("__SEGREDO__", segredo)
              .replace("__OPERADORES__", operadores).replace("__CALC_TID__", str(int(tid))))
    tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO__", prefixo))
    assert tpl.count('var TICKET="__TICKET__"') == 1, "marcador do ticket ausente"
    p2 = tpl.replace("__TICKET__", "")
    compile(b2.split("\n", 1)[1], "backend", "exec")
    for nome, t in (("backend", b2), ("pagina", p2)):
        assert "{{" not in t, "%s contem '{{' (a plataforma substituiria)" % nome
        assert not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|TICKET|CALC_TID)", t), "%s com placeholder" % nome
        try:
            t.encode("cp1252")
        except UnicodeEncodeError as e:
            raise AssertionError("%s com caractere fora do cp1252: %r" % (nome, t[e.start:e.end]))
    n = dd.node_check(p2, "calc")
    return b2, tpl, p2, n

def bloco_embed(tpl, segredo, operadores):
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
           "response = pagina_embed(memoria)\n") % (operadores, segredo, b64)
    compile(src.split("\n", 1)[1], "embed", "exec")
    assert "{{" not in src
    return src

def montar_fluxo(b2, tpl, p2, segredo, operadores, cron):
    A = "BEGIN_init.PARSE_Authorization"
    R = A + ".IF_Existe_Tipo_de_Acao"
    F = R + ".FALSE_Existe_Tipo_de_Acao"
    P = F + ".IF_Chamada_do_Painel"
    return {
        "config": [
            {"name": "BEGIN_init", "response_model": []},
            {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{%s.access_token}}\n}" % cron, "response_model": {"Authorization": ""}},
            {"name": "IF_Existe_Tipo_de_Acao", "statement": "$exists({{BEGIN_init.acao}})"},
            {"name": "TRUE_Existe_Tipo_de_Acao", "return": {"msg": "", "pass": True}},
            {"name": "FALSE_Existe_Tipo_de_Acao", "return": {"msg": "", "pass": True}},
            {"name": "PARSE_Router", "jsonata": b2, "response_model": {}},
            {"name": "IF_Chamada_do_Painel", "statement": "$exists({{BEGIN_init.operador_cod}})"},
            {"name": "TRUE_Chamada_do_Painel", "return": {"msg": "", "pass": True}},
            {"name": "FALSE_Chamada_do_Painel", "return": {"msg": "", "pass": True}},
            {"name": "PARSE_Page_Embed", "jsonata": bloco_embed(tpl, segredo, operadores), "response_model": []},
            {"name": "PARSE_Page_Html", "jsonata": p2, "response_model": {}},
        ],
        "tree": "BEGIN_init;" + A + ";" + R + ";" + R + ".TRUE_Existe_Tipo_de_Acao;" + R + ".TRUE_Existe_Tipo_de_Acao.PARSE_Router;"
                + F + ";" + P + ";" + P + ".TRUE_Chamada_do_Painel;" + P + ".TRUE_Chamada_do_Painel.PARSE_Page_Embed;"
                + P + ".FALSE_Chamada_do_Painel;" + P + ".FALSE_Chamada_do_Painel.PARSE_Page_Html;",
        "constants": [],
        "cron": [cron],  # sem isso a plataforma nao injeta o token do cron na memoria
    }

def main():
    AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
    A = Amb(AMB); A.login()
    todo = json.load(open(ESTADO, encoding="utf-8")) if os.path.exists(ESTADO) else {}
    st = todo.get(A.prefixo) or {}
    if "--operadores" in sys.argv:
        st["operadores"] = sys.argv[sys.argv.index("--operadores") + 1]
    if "--cron" in sys.argv:
        st["cron"] = sys.argv[sys.argv.index("--cron") + 1]
    st.setdefault("operadores", "4"); st.setdefault("cron", "CRON_comprai_auth")
    assert re.match(r"^\d+(,\d+)*$", st["operadores"]), "--operadores deve ser lista de codigos: 4,10"
    crons = [c.get("Nome") for c in A.lista("/CronMaestro")]
    assert st["cron"] in crons, "cron de autenticacao '%s' nao existe neste ambiente (existem: %s)" % (st["cron"], crons)
    b2, tpl, p2, n = montar(A.prefixo, operadores=st["operadores"])
    fx = montar_fluxo(b2, tpl, p2, "x" * 64, st["operadores"], st["cron"])
    print("[%s] checagens OK: python compila, %d script(s) no node --check, sem '{{', cp1252; %d blocos; cron %s; operadores %s; pagina %d bytes"
          % (A.prefixo, n, len(fx["config"]), st["cron"], st["operadores"], len(p2)))
    if not APPLY:
        print("dry-run: nada foi gravado. Use --apply para implantar."); return
    def salvar():
        todo[A.prefixo] = st; json.dump(todo, open(ESTADO, "w", encoding="utf-8"), indent=1)
    st.setdefault("segredo", secrets.token_hex(32)); salvar()
    # 1) Table propria (Campo26 tipo CONFIG/SNAP | Campo27 data | Campo28 json)
    tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == TABELA]
    if not tb:
        pf = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel")
        perfis = dict((str(x.get("text") or "").strip().lower(), str(x.get("id"))) for x in pf.get("root") or [])
        adm = perfis.get("administradores") or perfis.get("administrador") or "4"
        cols = [{"name": "", "type": "text", "label": l, "description": d, "grid": "S", "import": "N", "export": "N", "required": "N", "Ex": "0"}
                for l, d in (("tipo", "CONFIG (precos) ou SNAP (fotografia dos totais)"), ("data", "data/hora"), ("dados", "json"))]
        cab = {"Chave": "", "Titulo": TABELA, "App": "Panel", "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""}
        perms = [{"CodPerfil": adm, "criar": "S", "editar": "S", "excluir": "S", "exportar": "N", "tipoview": "0", "operador": "", "Ex": "0"}]
        c, resp = A.raw("PUT", "/TablesCMaestro", {"Dados": json.dumps({"TTableCMaestro": cab, "TPerms": perms, "TColunas": cols}, ensure_ascii=False), "Menu": "TablesCMaestro", "App": "Panel"})
        print("Table criada:", c, resp[:60])
        tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == TABELA]
    st["tid"] = int(str(tb[0]["Chave"])); salvar()
    lida = A.um("/TablesCMaestro", "%06d" % st["tid"])
    assert [x.get("name") for x in lida.get("TColunas") or []] == ["Campo26", "Campo27", "Campo28"], "colunas fora do esperado: %r" % lida.get("TColunas")
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % st["tid"], headers={"Authorization": A.tok, "Content-Type": "application/json"}, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
    assert r.status_code == 200 and "erro" not in r.text[:100].lower(), "Table %d sem leitura: %s" % (st["tid"], r.text[:100])
    print("Table %d '%s' ok (%d registro(s))" % (st["tid"], TABELA, len(r.json().get("root") or [])))
    # 2) Maestro
    if not st.get("chave"):
        ex = [m for m in A.lista("/Maestro") if m.get("Nome") == NOME]
        if ex:
            st["chave"] = str(ex[0]["Chave"])
        else:
            dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": NOME, "Descricao": DESC, "PermPerf": [""]}, "TMaestroConstante": []}
            c, resp = A.raw("PUT", "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel")
            st["chave"] = re.search(r"(\d+)\s*$", resp.strip()).group(1)
        salvar()
    d, f = A.pull(st["chave"])
    assert d["TMaestro"]["Nome"] == NOME, "chave %s nao e a calculadora" % st["chave"]
    if f.get("config"):
        print("backup:", A.backup(st["chave"], d, "R27-CALC"))
    url = d["TMaestro"]["Token"]
    b2, tpl, p2, n = montar(A.prefixo, st["chave"], url, st["segredo"], st["operadores"], st["tid"])
    fluxo = montar_fluxo(b2, tpl, p2, st["segredo"], st["operadores"], st["cron"])
    A.put_fluxo(st["chave"], fluxo)
    d2, f2 = A.pull(st["chave"])
    assert [x["name"] for x in f2["config"]] == [x["name"] for x in fluxo["config"]] and f2.get("tree") == fluxo["tree"] and f2.get("cron") == [st["cron"]], "blocos/arvore/cron diferentes apos o PUT"
    for nb in ("PARSE_Router", "PARSE_Page_Html", "PARSE_Page_Embed"):
        assert dd.bloco(f2, nb)["jsonata"] == dd.bloco(fluxo, nb)["jsonata"], "conteudo de %s diferente apos o PUT" % nb
    st["url"] = url; salvar()
    print("Maestro %s publicado e conferido (backend %d bytes, pagina %d bytes)" % (st["chave"], len(b2), len(p2)))
    # 3) Embed no menu do operador do Painel
    emb = {"Chave": st.get("embed") or "", "Titulo": NOME, "CodMaestro": st["chave"], "NomeMenuPortal": "", "NomeMenuPortalEnUs": "", "NomeMenuPortalEs": "", "OrdemMenuPortal": "",
           "NomeMenuOper": MENU, "NomeMenuOperEnUs": "Maestro and AI Calculator", "NomeMenuOperEs": "", "OrdemMenuOper": "",
           "App": "Panel", "NomeAbaOper": "", "NomeAbaOperEnUs": "", "NomeAbaOperEs": "", "OrdemAbaOper": "", "Modal": "1"}
    if not st.get("embed"):
        ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == NOME]
        if ex:
            st["embed"] = str(ex[0]["Chave"]); emb["Chave"] = st["embed"]
    c, resp = A.raw("PUT", "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False)) + "&Menu=EmbedMaestro&App=Panel")
    if not st.get("embed"):
        m = re.search(r"(\d+)", resp); st["embed"] = m.group(1) if m else ""
    salvar()
    e = A.um("/EmbedMaestro", st["embed"]).get("TEmbedMaestro") or {}
    assert e.get("Titulo") == NOME and st["chave"] in str(e.get("CodMaestro")) and e.get("NomeMenuOper") == MENU and not e.get("NomeAbaOper") and not e.get("NomeMenuPortal"), "embed nao ficou como esperado: %r" % e
    print("Embed %s '%s' no menu do operador (sem aba no Space, sem portal)" % (st["embed"], MENU))
    # 4) Verificacao ao vivo
    def res(j):
        return j.get("resultado", j) if isinstance(j, dict) else j
    def post(body, t=240):
        return requests.post(url, json=body, timeout=t).json()
    gr = requests.get(d2["TMaestro"]["TokenGet"], timeout=90); g = gr.text
    if "json" in (gr.headers.get("content-type") or ""):  # a plataforma as vezes serve o GET como {"BASE64": html}
        jg = gr.json(); g = base64.b64decode(jg.get("BASE64") or jg.get("base64") or "").decode("utf-8", "replace")
    assert "<title>Calculadora Maestro e IA" in g and 'var TICKET=""' in g, "GET direto: pagina sem ticket esperada"
    def painel(op):
        j = post({"prefixo": A.prefixo, "operador_cod": op, "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, 90)
        assert j.get("type") == "text/html", "Painel nao recebeu {type, base64}: %r" % str(j)[:200]
        h = base64.b64decode(j["base64"]).decode("utf-8")
        return h, re.search(r'var TICKET="([^"]*)"', h).group(1)
    op0 = st["operadores"].split(",")[0]
    h, tk = painel(op0); assert tk.startswith(op0 + "|"), "operador autorizado sem ticket"
    _, tkx = painel("999999"); assert tkx == "", "operador nao autorizado recebeu ticket"
    r1 = res(post({"acao": "inicio", "ticket": tk}))
    assert r1.get("ok") == "S" and r1.get("prefixo") == A.prefixo and r1["maestros"], "inicio falhou: %r" % str(r1)[:300]
    r2 = res(post({"acao": "inicio"})); assert r2.get("ok") == "N", "sem ticket deveria negar"
    r3 = res(post({"acao": "inicio", "ticket": tk[:-2] + ("00" if not tk.endswith("00") else "11")})); assert r3.get("ok") == "N", "ticket adulterado deveria negar"
    r4 = res(post({"acao": "tempo_real", "ticket": tk}))
    assert r4.get("ok") == "S" and r4["maestros"], "tempo_real falhou: %r" % str(r4)[:300]
    print("verificado ao vivo: Painel recebe {type,base64} com ticket so p/ operador %s; sem ticket/adulterado = negado; inicio: %d Maestros, plano %s; tempo_real ok (fotografia gravada=%s, fotos=%s)"
          % (st["operadores"], len(r1["maestros"]), r1.get("plano", {}).get("texto"), r4.get("foto_gravada"), r4.get("fotos")))

if __name__ == "__main__":
    main()
