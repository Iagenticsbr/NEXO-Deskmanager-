# -*- coding: utf-8 -*-
"""Monta e publica os Maestros do DeskMail.
Uso: python tools/deploy.py                 -> monta e confere (dry-run)
     python tools/deploy.py --apply          -> cria (se faltar) e publica todos
     python tools/deploy.py api,rastreio --apply
So mexe nos Maestros/Embed/Cron do proprio app (chaves em estado.json)."""
import os, sys, json, re, ast, base64, zlib, secrets, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, SEGREDOS, carregar, salvar

APPLY = "--apply" in sys.argv
ALVOS = [a for a in sys.argv[1:] if not a.startswith("--")]
ALVOS = ALVOS[0].split(",") if ALVOS else None  # None = interface, api, rastreio (+ space se o ambiente ja tiver)
MD = os.path.join(RAIZ, "maestros")
PROIBIDO = ("{{", "exec(", "eval(", "open(", "compile(", "statistics")
LIMITE_PUT = 148000
NOMES = {
    "interface": ("DeskMail - Interface do App", "Serve a pagina do DeskMail (embed do Painel) e entrega o ticket de acesso do operador."),
    "api": ("DeskMail - API do App", "Config SMTP/IMAP, templates, campanhas, envio em massa, monitor e varredura IMAP (respostas e bounces)."),
    "rastreio": ("DeskMail - Rastreio", "Endpoint publico de rastreio: abertura (pixel), clique (redirect) e descadastro."),
    "space": ("DeskMail - Aba do Space", "Abre o DeskMail na aba do Space (devolve a pagina em HTML puro, como a aba do Nexo)."),
}


class SemDoc(ast.NodeTransformer):
    def _limpa(self, node):
        self.generic_visit(node)
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:] or [ast.Pass()]
        return node
    visit_FunctionDef = visit_ClassDef = visit_Module = _limpa


def compactar_linha(l):
    import tokenize, io
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(l + "\n").readline) if t.type not in (tokenize.NEWLINE, tokenize.NL, tokenize.ENDMARKER, tokenize.INDENT, tokenize.DEDENT)]
    except Exception:
        return l
    out, ant = "", None
    for t in toks:
        s = t.string
        if ant is not None and (ant[-1:].isalnum() or ant[-1:] == "_") and (s[:1].isalnum() or s[:1] in "_\"'"):
            out += " "
        elif ant is not None and ant[-1:] in "\"'" and (s[:1].isalnum() or s[:1] == "_"):
            out += " "
        out += s
        ant = s
    return out


def minificar(src):
    arv = SemDoc().visit(ast.parse(src))
    txt = ast.unparse(arv)
    out = []
    for l in txt.split("\n"):
        if not l.strip():
            continue
        n = len(l) - len(l.lstrip(" "))
        assert n % 4 == 0, "indentacao inesperada: %r" % l[:60]
        out.append(" " * (n // 4) + compactar_linha(l.lstrip(" ")))
    res = "\n".join(out)
    ast.parse(res)
    return res


def podar(src):
    arv = ast.parse(src)
    defs = dict((no.name, no) for no in arv.body if isinstance(no, (ast.FunctionDef, ast.ClassDef)))

    def nomes(no):
        return set(n.id for n in ast.walk(no) if isinstance(n, ast.Name))
    vivos, fila = set(), ["principal"]
    for no in arv.body:
        if not isinstance(no, (ast.FunctionDef, ast.ClassDef)):
            fila += list(nomes(no))
    while fila:
        x = fila.pop()
        if x in defs and x not in vivos:
            vivos.add(x)
            fila += list(nomes(defs[x]))
    arv.body = [no for no in arv.body if not isinstance(no, (ast.FunctionDef, ast.ClassDef)) or no.name in vivos]
    return ast.unparse(arv)


def checar(code, nome):
    compile(code.split("\n", 1)[1], nome, "exec")
    sem_os = code.replace("os.open(", "os_open_(")
    for p in PROIBIDO:
        assert p not in sem_os, "%s contem '%s'" % (nome, p)
    code.encode("cp1252")


def montar_python(modulo, dm_b64, extra=None):
    arq = "interface" if modulo == "space" else modulo
    src = open(os.path.join(MD, "comum.py"), encoding="utf-8").read() + "\n\n" + open(os.path.join(MD, arq + ".py"), encoding="utf-8").read()
    src = src.replace("__DM_CFG_B64__", dm_b64)
    for k, v in (extra or {}).items():
        src = src.replace(k, v)
    corpo = minificar(podar(src))
    corpo += ("\ntry:\n return principal()\nexcept Falha as e:\n return {'ok': 'N', 'erro': str(e)}\n"
              "except Exception as e:\n return {'ok': 'N', 'erro': 'Erro interno: ' + type(e).__name__ + ': ' + str(e)[:200]}")
    code = "#python,resultado!\ndef logica(memoria):\n" + "\n".join(" " + l for l in corpo.split("\n")) + "\nresultado = logica(memoria)\n"
    checar(code, modulo)
    return code


def fluxo_padrao(code, nome_bloco):
    return {"config": [{"name": "BEGIN_init", "response_model": []},
                       {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_deskmail_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
                       {"name": nome_bloco, "jsonata": code, "response_model": {}}],
            "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.%s;" % nome_bloco,
            "constants": [], "cron": ["CRON_deskmail_auth"]}


def fluxo_rastreio(code):
    html = ("<!DOCTYPE htm>\n{{PARSE_Track.resto}}\n")
    I = "BEGIN_init.PARSE_Authorization"
    return {"config": [{"name": "BEGIN_init", "response_model": []},
                       {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_deskmail_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
                       {"name": "PARSE_Track", "jsonata": code, "response_model": {"resto": ""}},
                       {"name": "PARSE_Html", "jsonata": html, "response_model": []}],
            "tree": "BEGIN_init;%s;%s.PARSE_Track;%s.PARSE_Track.PARSE_Html;" % (I, I, I),
            "constants": [], "cron": ["CRON_deskmail_auth"]}


def fluxo_space(code):
    """Igual a aba do Nexo / Nexo Spend NF: o ultimo bloco e texto comecando por <!DOCTYPE htm> com quebras de
    linha (a plataforma devolve como text/html e o Space renderiza); ele so decodifica a pagina em base64."""
    fl = fluxo_padrao(code, "PARSE_Space")
    fl["config"][-1]["response_model"] = {"b64": ""}
    fl["config"].append({"name": "PARSE_Html", "response_model": [], "jsonata":
        "<!DOCTYPE htm>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"UTF-8\">\n<title>DeskMail</title>\n</head>\n<body>\n<script>"
        "var b=\"{{PARSE_Space.b64}}\",s=atob(b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);"
        "document.open();document.write(new TextDecoder(\"utf-8\").decode(u));document.close();</script>\n</body>\n</html>\n"})
    fl["tree"] += "BEGIN_init.PARSE_Authorization.PARSE_Space.PARSE_Html;"
    return fl


def tamanho_put(fl):
    enc = base64.b64encode(urllib.parse.quote(json.dumps(fl, ensure_ascii=False), safe="").encode()).decode()
    return len("Dados=" + urllib.parse.quote(json.dumps({"TMaestro": {"Chave": "9999", "Fluxo": enc, "Panel": "FluxoMConstrutor"}}), safe="") + "&Menu=FluxoMConstrutor&App=Ticket")


def js_ascii(html):
    def conv(m):
        return re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
    out = re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
    return re.sub(r"[^\x00-\x7f]", lambda c: "&#%d;" % ord(c.group(0)), out)


def main():
    st = carregar(ESTADO)
    sg = carregar(SEGREDOS)
    sg.setdefault("segredo", secrets.token_hex(32))
    salvar(SEGREDOS, sg)
    st.setdefault("maestros", {})
    alvos = ALVOS or (["interface", "api", "rastreio"] + (["space"] if "space" in st["maestros"] else []))
    A = Amb(); A.login()
    if APPLY:
        for k in ["interface", "api", "rastreio"] + (["space"] if "space" in alvos else []):
            if k not in st["maestros"]:
                st["maestros"][k] = A.criar_maestro(*NOMES[k]); salvar(ESTADO, st)
    info = {}
    for k, ch in st["maestros"].items():
        d, f = A.pull(ch)
        assert d["TMaestro"]["Nome"].startswith("DeskMail - "), "Maestro %s nao e do app" % ch
        info[k] = {"chave": ch, "url": d["TMaestro"]["Token"], "d": d}
    for k in ("interface", "api", "rastreio", "space"):
        if k not in info:
            info[k] = {"chave": "", "url": "https://PENDENTE-%s.exemplo" % k, "d": {"TMaestro": {}}}
    dm = {"tables": dict((k, {"tid": v["tid"], "titulo": v["titulo"], "cols": v["cols"]}) for k, v in st["tables"].items()),
          "segredo": sg["segredo"], "urls": dict((k, v["url"]) for k, v in info.items())}
    dm_b64 = base64.b64encode(zlib.compress(json.dumps(dm, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")
    rastreio_url = info.get("rastreio", {}).get("url", "")
    fluxos = {}
    for alvo in alvos:
        extra = {"__URL_RASTREIO__": rastreio_url}
        if alvo in ("interface", "space"):
            extra["__MODO_SPACE__"] = "S" if alvo == "space" else "N"
            pag = open(os.path.join(RAIZ, "embeds", "pagina.html"), encoding="utf-8").read()
            pag = pag.replace("__URL_API__", info["api"]["url"]).replace("__URL_RASTREIO__", rastreio_url)
            pag = js_ascii(pag)
            assert "__TICKET__" in pag
            extra["__PAGINA_Z__"] = base64.urlsafe_b64encode(zlib.compress(pag.encode("utf-8"), 9)).decode("ascii")
            print("pagina: %d bytes -> %d comprimida" % (len(pag), len(extra["__PAGINA_Z__"])))
        code = montar_python(alvo, dm_b64, extra)
        fl = fluxo_rastreio(code) if alvo == "rastreio" else (fluxo_space(code) if alvo == "space" else fluxo_padrao(code, "PARSE_" + alvo.capitalize()))
        tam = tamanho_put(fl)
        assert tam < LIMITE_PUT, "%s: PUT de %d bytes passa do limite (%d)" % (alvo, tam, LIMITE_PUT)
        fluxos[alvo] = fl
        print("%-10s %6d bytes de python - PUT %6d bytes (limite %d)" % (alvo, len(code), tam, LIMITE_PUT))
    if not APPLY:
        print("dry-run ok (nada publicado)")
        return
    for alvo, fl in fluxos.items():
        i = info[alvo]
        if (i["d"]["TMaestro"].get("Fluxo") or "") and json.loads(i["d"]["TMaestro"]["Fluxo"]).get("config"):
            A.backup(i["chave"], i["d"], "DM-" + alvo)
        n = A.put_fluxo(i["chave"], fl)
        d2, f2 = A.pull(i["chave"])
        assert [b.get("jsonata") for b in f2["config"]] == [b.get("jsonata") for b in fl["config"]] and f2.get("tree") == fl["tree"], "conferencia falhou em %s" % alvo
        print("publicado %-10s Maestro %s (%d bytes no PUT)" % (alvo, i["chave"], n))
    salvar(ESTADO, st)


if __name__ == "__main__":
    main()
