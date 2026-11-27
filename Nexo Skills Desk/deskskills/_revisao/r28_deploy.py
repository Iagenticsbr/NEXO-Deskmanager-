# -*- coding: utf-8 -*-
"""R28 Pesquisa de satisfacao: deploy por ambiente (dry-run por padrao; --apply grava).
Partes (ordem): cc (acao PesquisaSatisfacao no 'Nexo - Central de Compradores') -> agente (acao 'satisfacao', v1.2)
               -> casca (popup no PARSE_External_MiniApp do NEXO) -> manager (aba Satisfacao; so no ambiente do Manager).
Cada parte: le o Maestro vivo, muda SO o esperado, confere (compile/node --check/cp1252/sem '{{'), backup, PUT, rele e compara.
Uso: python r28_deploy.py iagentics|hmg [--apply] [--so cc,agente,casca,manager]"""
import os, sys, re, json, time, base64, hmac, hashlib, difflib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import requests, subprocess


class dd:
    """bloco/node_check iguais aos do dm_deploy (que nao pode ser importado: le o .env do iagentics, hoje invalido)"""
    @staticmethod
    def bloco(fluxo, nome):
        return next(b for b in fluxo["config"] if b["name"] == nome)

    @staticmethod
    def node_check(html, tag):
        scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
        for i, js in enumerate(scripts):
            fn = os.path.join(AQUI, "_chk_%s_%d.js" % (tag, i))
            open(fn, "w", encoding="utf-8").write(re.sub(r"\{\{[^}]*\}\}", "null", js))
            r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
            os.remove(fn)
            if r.returncode != 0:
                raise AssertionError("node --check falhou no script %d de %s: %s" % (i, tag, r.stderr[:600]))
        return len(scripts)

INV = os.path.join(AQUI, "r20_inv")
NOME_CC, NOME_NEXO, NOME_AG, NOME_MGR = "Nexo - Central de Compradores", "NEXO", "Nexo - Agente de Gestao", "Nexo Manager"
BASE_CASE = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
ANC_CSS = "</style>\n</head>"
ANC_INIT = "popInit();home();renderNav();\n</script>"
TAG_JS = "/* ---- R28 pesquisa de satisfacao (popup ao entrar no Nexo) ---- */"


def ler(n):
    return open(os.path.join(AQUI, n), encoding="utf-8").read()


def checar_texto(t, nome, chaves_ok=0):
    assert t.count("{{") == chaves_ok, "%s: '{{' inesperado (%d)" % (nome, t.count("{{"))
    try:
        t.encode("cp1252")
    except UnicodeEncodeError as e:
        raise AssertionError("%s com caractere fora do cp1252: %r" % (nome, t[e.start:e.end]))


def js_esc(s):
    """nao-ASCII -> \\uXXXX (a plataforma reescreve acentos e '&' isolado no HTML servido)"""
    s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), s)
    assert not re.search(r"(?<!&)&(?!&)", s), "'&' isolado no JS da pesquisa"
    return s


# ------------------------------------------------------------------ montagem (usada pelo deploy e pelos testes)
def guard_de(fluxo):
    g = dd.bloco(fluxo, "PARSE_SalvarAusencia")["jsonata"]
    i = g.index(" def _nx_guard(memoria, nivel):"); j = g.index("\n r = _nx_guard(memoria, 'gestor')")
    return g[i:j]


def montar_cc_bloco(fluxo):
    src = ler("r28_pesquisa_backend.py")
    code = src.replace("__NX_GUARD__", guard_de(fluxo).rstrip("\n"))
    assert "__NX_GUARD__" not in code
    compile(code.split("\n", 1)[1], "PesquisaSatisfacao", "exec")
    checar_texto(code, "bloco PesquisaSatisfacao")
    return code


def montar_casca(antes):
    css = ler("r28_pesquisa_casca.css"); js = js_esc(ler("r28_pesquisa_casca.js"))
    assert TAG_JS not in antes, "casca ja tem a pesquisa"
    assert antes.count(ANC_CSS) == 1 and antes.count(ANC_INIT) == 1, "ancoras da casca nao unicas"
    assert "IC.x=" in antes.replace(" ", "") or "IC.x =" in antes, "icone 'x' ausente na casca"
    h = antes.replace(ANC_CSS, css + ANC_CSS, 1)
    h = h.replace(ANC_INIT, "popInit();home();renderNav();\n" + js + "pqInit();\n</script>", 1)
    checar_texto(h, "casca", 2)
    dd.node_check(h.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "r28casca")
    return h


def montar_agente(prefixo, segredo):
    import s2_build  # S2: agente v1.3 = codigo comum do Auto Fix + URL do suporte + chave do NEXO
    st2 = s2_build.estado()
    code = s2_build.agente(prefixo, segredo, st2.get("sup_url", ""), (st2.get("nexo") or {}).get(prefixo, "0"))
    compile(code.split("\n", 1)[1], "agente", "exec")
    assert not re.search(r"__(AGENTE|PREFIXO)", code)
    checar_texto(code, "agente")
    return code


def js_ascii(html):
    def conv(m):
        s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
        return re.sub(r"(?<!&)&(?!&)", r"\\x26", s)
    out = re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
    assert "&" not in re.sub(r"<script>.*?</script>", "", out, flags=re.S), "HTML fora do script contem '&'"
    return out


def bloco_embed(tpl, segredo, operadores):
    """identico ao r20_deploy_migrador.bloco_embed"""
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
    return src


def montar_manager(st, url, prefixo_vivo):
    back = ler("r20_migrador_backend.py"); page = ler("r20_migrador_page.html")
    b2 = (back.replace("__SELF_CHAVE__", st["chave"]).replace("__PREFIXO_ORIGEM__", prefixo_vivo).replace("__SEGREDO__", st["segredo"])
          .replace("__OPERADORES__", st["operadores"]).replace("__MGR_TID__", str(st["mgr_tid"])))
    tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", prefixo_vivo).replace("__SUP_URL__", json.load(open(os.path.join(INV, "suporte_deploy.json"), encoding="utf-8")).get("sup_url", "")))
    p2 = tpl.replace("__TICKET__", "")
    compile(b2, "backend", "exec")
    for nome, t in (("manager backend", b2), ("manager pagina", p2)):
        checar_texto(t, nome)
        assert not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|TICKET|MGR_TID)", t), nome + " com placeholder"
    dd.node_check(p2, "r28mgr")
    return b2, tpl, p2


# ------------------------------------------------------------------ deploy
def so_mudou(orig, novo, esperados_alt, esperados_novos=()):
    ob = {b["name"]: b for b in orig["config"]}
    alt = sorted(b["name"] for b in novo["config"] if b["name"] in ob and b != ob[b["name"]])
    nov = sorted(b["name"] for b in novo["config"] if b["name"] not in ob)
    assert alt == sorted(esperados_alt) and nov == sorted(esperados_novos), "mudancas inesperadas: alterados=%s novos=%s" % (alt, nov)
    assert len(novo["config"]) == len(orig["config"]) + len(esperados_novos)
    oc = {c["key"]: c for c in orig.get("constants") or []}
    assert [c for c in novo.get("constants") or [] if oc.get(c["key"]) != c] == [] and len(novo.get("constants") or []) == len(oc), "constantes mudaram"
    assert novo.get("cron") == orig.get("cron"), "cron mudou"


def publicar(A, chave, d, fluxo, tag, conferir):
    print("   backup:", A.backup(chave, d, tag))
    A.put_fluxo(chave, fluxo)
    d2, f2 = A.pull(chave)
    conferir(f2)
    return d2, f2


def parte_cc(A, mapa, apply):
    ch = mapa[NOME_CC]; d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    code = montar_cc_bloco(f)
    nomes = [b["name"] for b in f["config"]]
    paths = f["tree"].rstrip(";").split(";")
    if "PARSE_PesquisaSatisfacao" in nomes:
        b = dd.bloco(f, "PARSE_PesquisaSatisfacao")
        if b["jsonata"] == code:
            print("[cc %s] ja publicado e identico" % ch); return
        b["jsonata"] = code; so_mudou(orig, f, ["PARSE_PesquisaSatisfacao"])
        print("[cc %s] atualiza PARSE_PesquisaSatisfacao (%d bytes)" % (ch, len(code)))
    else:
        assert BASE_CASE in paths and (BASE_CASE + ".CASE_SalvarAusencia") in paths, "arvore do CC diferente do esperado"
        f["config"].append({"name": "CASE_PesquisaSatisfacao", "statement": '{{BEGIN_init.acao}}="PesquisaSatisfacao"'})
        f["config"].append({"name": "PARSE_PesquisaSatisfacao", "response_model": {"ok": "", "erro": "", "pesquisa_json": ""}, "jsonata": code})
        paths += [BASE_CASE + ".CASE_PesquisaSatisfacao", BASE_CASE + ".CASE_PesquisaSatisfacao.PARSE_PesquisaSatisfacao"]
        assert len(set(paths)) == len(paths)
        f["tree"] = ";".join(paths) + (";" if orig["tree"].endswith(";") else "")
        so_mudou(orig, f, [], ["CASE_PesquisaSatisfacao", "PARSE_PesquisaSatisfacao"])
        print("[cc %s] novos: CASE_PesquisaSatisfacao + PARSE_PesquisaSatisfacao (%d bytes); nenhum outro bloco muda" % (ch, len(code)))
    if not apply:
        return
    def conf(f2):
        assert dd.bloco(f2, "PARSE_PesquisaSatisfacao")["jsonata"] == code and f2["tree"] == f["tree"], "conferencia CC falhou"
        so_mudou(orig, f2, [] if "PARSE_PesquisaSatisfacao" not in [b["name"] for b in orig["config"]] else ["PARSE_PesquisaSatisfacao"],
                 [] if "PARSE_PesquisaSatisfacao" in [b["name"] for b in orig["config"]] else ["CASE_PesquisaSatisfacao", "PARSE_PesquisaSatisfacao"])
    d2, _ = publicar(A, ch, d, f, "R28-PESQ-CC", conf)
    # teste ao vivo SO LEITURA: sem sessao = negado (nada gravado)
    r = requests.post(d2["TMaestro"]["Token"], json={"acao": "PesquisaSatisfacao", "op": "estado"}, timeout=60).json()
    r = r.get("resultado", r) if isinstance(r, dict) else r
    assert r.get("ok") == "N" and "Sessao" in str(r.get("erro")), r
    print("[cc %s] publicado e conferido; chamada sem sessao = negada" % ch)


def parte_casca(A, mapa, apply):
    ch = mapa[NOME_NEXO]; d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    c = {x["key"]: x["value"] for x in f["constants"]}
    fr = json.loads(base64.b64decode(c["CST_NX_FRAMES_B64"]).decode())
    assert ("." + mapa[NOME_CC] + ".") in fr.get("mia", ""), "o frame 'mia' do NEXO nao aponta para o Central de Compradores %s" % mapa[NOME_CC]
    b = dd.bloco(f, "PARSE_External_MiniApp"); antes = b["jsonata"]
    if TAG_JS in antes:
        print("[casca %s] ja tem a pesquisa (nada a fazer)" % ch); return
    b["jsonata"] = montar_casca(antes)
    so_mudou(orig, f, ["PARSE_External_MiniApp"])
    print("[casca %s] PARSE_External_MiniApp %d -> %d bytes; node --check OK; frame mia -> %s" % (ch, len(antes), len(b["jsonata"]), mapa[NOME_CC]))
    if not apply:
        return
    def conf(f2):
        assert dd.bloco(f2, "PARSE_External_MiniApp")["jsonata"] == b["jsonata"], "conferencia casca falhou"
        so_mudou(orig, f2, ["PARSE_External_MiniApp"])
    publicar(A, ch, d, f, "R28-PESQ-CASCA", conf)
    print("[casca %s] publicado e conferido" % ch)


def assinar(segredo, acao, params):
    ts = str(int(time.time()))
    base = "%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return {"acao": acao, "ts": ts, "sig": hmac.new(segredo.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest(), "params": params}


def parte_agente(A, mapa, apply):
    ag = json.load(open(os.path.join(INV, "agentes.json"), encoding="utf-8"))[A.prefixo]
    ch = mapa[NOME_AG]; assert ch == str(ag["chave"]), "chave do agente difere do estado local"
    d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    code = montar_agente(A.prefixo, ag["segredo"])
    b = dd.bloco(f, "PARSE_Agente")
    if b["jsonata"] == code:
        print("[agente %s] ja publicado e identico" % ch); return
    antes = b["jsonata"]; b["jsonata"] = code
    so_mudou(orig, f, ["PARSE_Agente"])
    print("[agente %s] PARSE_Agente %d -> %d bytes (v1.2: acao satisfacao)" % (ch, len(antes), len(code)))
    if not apply:
        return
    def conf(f2):
        assert dd.bloco(f2, "PARSE_Agente")["jsonata"] == code, "conferencia agente falhou"
        so_mudou(orig, f2, ["PARSE_Agente"])
    publicar(A, ch, d, f, "R28-PESQ-AGENTE", conf)
    def chamar(acao, params, seg=None):
        j = requests.post(ag["url"], json=assinar(seg or ag["segredo"], acao, params), timeout=240).json()
        return j.get("resultado", j) if isinstance(j, dict) else j
    r = chamar("info", {}); assert r.get("ok") == "S" and r.get("versao_agente") == "1.2", r
    r = chamar("satisfacao", {"dias": 90}); assert r.get("ok") == "S", r
    assert chamar("satisfacao", {"dias": 90}, "errado" * 8).get("ok") == "N"
    print("[agente %s] publicado; info v1.2 OK; satisfacao OK (%s respostas); assinatura errada = negada" % (ch, r.get("respostas_total")))


def parte_manager(A, mapa, apply):
    st = json.load(open(os.path.join(INV, "migrador_deploy.json"), encoding="utf-8"))
    if mapa.get(NOME_MGR) != st.get("chave"):
        print("[manager] nao existe neste ambiente (fica no iagentics)"); return
    ch = st["chave"]; d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    viv_r = dd.bloco(f, "PARSE_Router")["jsonata"]
    pref_vivo = re.search(r'PREFIXO_ATUAL = "([^"]+)"', viv_r).group(1)
    b2, tpl, p2 = montar_manager(st, d["TMaestro"]["Token"], pref_vivo)
    novos = {"PARSE_Router": b2, "PARSE_Page_Html": p2, "PARSE_Page_Embed": bloco_embed(tpl, st["segredo"], st["operadores"])}
    # diferencas esperadas: Router so a lista branca; embed so o HTML embutido
    dl = [x for x in difflib.unified_diff(viv_r.splitlines(), b2.splitlines(), n=0, lineterm="") if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    assert [x[0] + x[1:].strip() for x in dl] in ([], ['-AGENTE_ACOES = ("info", "grafo", "saude_maestro", "uso", "riscos")', '+AGENTE_ACOES = ("info", "grafo", "saude_maestro", "uso", "riscos", "satisfacao")']), dl
    ve = dd.bloco(f, "PARSE_Page_Embed")["jsonata"]
    assert re.sub(r'b64decode\("[^"]+"\)', "X", ve) == re.sub(r'b64decode\("[^"]+"\)', "X", novos["PARSE_Page_Embed"]), "embed difere alem do HTML"
    old_tpl = base64.b64decode(re.search(r'b64decode\("([^"]+)"\)', ve).group(1)).decode("utf-8")
    assert old_tpl.replace("__TICKET__", "") == dd.bloco(f, "PARSE_Page_Html")["jsonata"], "pagina viva e embed vivo divergem"
    dp = [x for x in difflib.unified_diff(old_tpl.splitlines(), tpl.splitlines(), n=0, lineterm="") if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    rem = [x for x in dp if x.startswith("-")]
    print("[manager %s] Router: %d linha(s) | pagina: +%d/-%d linhas (removidas: %s)" % (ch, len(dl) // 2, len(dp) - len(rem), len(rem), [x[:70] for x in rem]))
    if all(dd.bloco(f, k)["jsonata"] == v for k, v in novos.items()):
        print("[manager %s] ja publicado e identico" % ch); return
    for k, v in novos.items():
        dd.bloco(f, k)["jsonata"] = v
    so_mudou(orig, f, [k for k, v in novos.items() if dd.bloco(orig, k)["jsonata"] != v])
    if not apply:
        return
    def conf(f2):
        for k, v in novos.items():
            assert dd.bloco(f2, k)["jsonata"] == v, "conferencia manager falhou: " + k
        so_mudou(orig, f2, [k for k, v in novos.items() if dd.bloco(orig, k)["jsonata"] != v])
    publicar(A, ch, d, f, "R28-PESQ-MANAGER", conf)
    print("[manager %s] publicado e conferido (aba Satisfacao)" % ch)


if __name__ == "__main__":
    from r28_env import amb as conectar
    AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
    SO = sys.argv[sys.argv.index("--so") + 1].split(",") if "--so" in sys.argv else ["cc", "agente", "casca", "manager"]
    A = conectar(AMB)
    mapa = {m["Nome"]: str(m["Chave"]) for m in A.lista("/Maestro") if m.get("Nome") in (NOME_CC, NOME_NEXO, NOME_AG, NOME_MGR)}
    print("[%s] Maestros: %s" % (A.prefixo, mapa))
    for parte in ("cc", "agente", "casca", "manager"):
        if parte in SO:
            {"cc": parte_cc, "agente": parte_agente, "casca": parte_casca, "manager": parte_manager}[parte](A, mapa, APPLY)
    print("APLICADO" if APPLY else "DRY-RUN ok: nada gravado (use --apply)")
