# -*- coding: utf-8 -*-
"""Monta e publica os Maestros do NexoSpend NF.
Uso: python tools/deploy.py            -> monta e confere (dry-run)
     python tools/deploy.py --apply [interface,recebimento,motor,api,ocr]
So mexe nos Maestros/Embed/Cron do proprio app (chaves em estado.json)."""
import os, sys, json, re, ast, base64, zlib, secrets, hmac, hashlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, SEGREDOS, carregar, salvar

APPLY = "--apply" in sys.argv
ALVOS = [a for a in sys.argv[1:] if not a.startswith("--")]
ALVOS = ALVOS[0].split(",") if ALVOS else ["ocr", "recebimento", "leitura", "motor", "api", "decisoes", "certificado", "interface", "space"]
MD = os.path.join(RAIZ, "maestros")
NOMES = {"ocr": ("NexoSpend NF - Leitura de PDF (OCR)", "Le o texto de PDFs e imagens de notas para o Recebimento (so aceita pedidos assinados).")}
PROIBIDO = ("{{", "exec(", "eval(", "open(", "compile(", "statistics")
ACOES_LEITURA = ("sessao", "painel", "drill", "notas", "nota", "arquivo", "revisao", "fornecedores", "fornecedor", "recomendacoes", "recomendacao", "exportar", "mia")
ACOES_DECISAO = ("item_classificar", "revisao_lote", "fornecedor_salvar", "rec_acao", "config", "config_salvar", "erp_chave", "categoria_salvar", "regra_alternar",
                 "usuarios", "usuario_salvar", "aviso_lido", "onboarding", "demo_limpar", "nota_acao", "insights")
NOMES["leitura"] = ("NexoSpend NF - Leitura de PDF em camadas", "Le a nota a partir do texto do OCR: regras do documento, 2 leitores de IA, arbitro e checagens cruzadas (so aceita pedido assinado do Recebimento).")
NOMES["space"] = ("NexoSpend NF - Aba do Space", "Abre o Nexo Spend NF na aba do Space (devolve a pagina em HTML puro, como a aba do Nexo).")
NOMES["decisoes"] = ("NexoSpend NF - Decisoes e Configuracoes", "Revisao de categorias, decisoes sobre recomendacoes, fornecedores, configuracoes, usuarios e perfis.")


class SemDoc(ast.NodeTransformer):
    def _limpa(self, node):
        self.generic_visit(node)
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:] or [ast.Pass()]
        return node
    visit_FunctionDef = visit_ClassDef = visit_Module = _limpa


def compactar_linha(l):
    """Remove espacos opcionais de uma linha logica (mantem so entre dois nomes/numeros)."""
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


def podar(src, acoes=None):
    """Mantem so as funcoes alcancaveis a partir de principal() (e das acoes escolhidas, se houver ACOES)."""
    arv = ast.parse(src)
    if acoes is not None:
        for no in arv.body:
            if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") == "ACOES":
                pares = [(k, v) for k, v in zip(no.value.keys, no.value.values) if k.value in acoes]
                faltam = set(acoes) - set(k.value for k, v in pares)
                assert not faltam, "acoes inexistentes: %s" % faltam
                no.value.keys, no.value.values = [k for k, v in pares], [v for k, v in pares]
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


def acentuar(src):
    """Acentua so literais de texto para a tela (strings com espaco), palavra inteira. Chaves/valores de codigo nao tem espaco."""
    import tokenize, io
    out = []
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        s = t.string
        if t.type == tokenize.STRING and " " in s and not s.lstrip("rbuRBUfF").startswith(('"""', "'''")) and not s[:2].lower().startswith("r"):
            s = re.sub(r"\b[A-Za-z]+\b", lambda m: ACENTOS.get(m.group(0), m.group(0)), s)
        out.append((t.type, s))
    return tokenize.untokenize(out)


ACENTOS = dict(x.split("=") for x in (
    "nao=não Nao=Não periodo=período Periodo=Período revisao=revisão Revisao=Revisão conferencia=conferência Conferencia=Conferência Devolucao=Devolução "
    "devolucao=devolução Diferenca=Diferença preco=preço Preco=Preço precos=preços condicoes=condições servico=serviço Servico=Serviço servicos=serviços "
    "Acao=Ação acao=ação invalida=inválida invalido=inválido invalidos=inválidos Configuracoes=Configurações configuracao=configuração Configuracao=Configuração "
    "voce=você Voce=Você recomendacao=recomendação Recomendacao=Recomendação recomendacoes=recomendações Recomendacoes=Recomendações enderecavel=endereçável "
    "analise=análise execucao=execução Execucao=Execução sessao=sessão numero=número criterios=critérios ultimos=últimos mes=mês tambem=também codigo=código "
    "unico=único negociacao=negociação Exportacao=Exportação Transferencia=Transferência Autorizacao=Autorização autorizacao=autorização emissao=emissão "
    "Classificacao=Classificação classificacao=classificação Gravacao=Gravação comunicacao=comunicação descricao=descrição ate=até so=só ja=já Ja=Já "
    "estrategico=estratégico Estrategico=Estratégico pagina=página acesso=acesso Lida=Lida possivel=possível disponivel=disponível Indisponivel=Indisponível "
    "indisponivel=indisponível media=média Media=Média minimo=mínimo maximo=máximo atencao=atenção Atencao=Atenção leitura=leitura apos=após integracao=integração "
    "relevante=relevante Saiu=Saiu deixou=deixou periodos=períodos cotacao=cotação Cotacao=Cotação calculada=calculada historico=histórico Historico=Histórico "
    "padrao=padrão Padrao=Padrão materia=matéria escritorio=escritório Escritorio=Escritório logistica=logística tecnico=técnico tecnicos=técnicos "
    "Tecnicos=Técnicos Producao=Produção producao=produção gestao=gestão manutencao=manutenção Manutencao=Manutenção selecao=seleção Selecao=Seleção "
    "maquinas=máquinas calibracao=calibração Calibracao=Calibração instalacoes=instalações Instalacoes=Instalações impressao=impressão mobiliario=mobiliário "
    "Mobiliario=Mobiliário licencas=licenças conservacao=conservação Seguranca=Segurança seguranca=segurança Agencia=Agência agencia=agência Grafica=Gráfica "
    "grafica=gráfica Midia=Mídia midia=mídia Juridico=Jurídico Alimentacao=Alimentação Mao=Mão Industrializacao=Industrialização industrializacao=industrialização "
    "esporadicas=esporádicas Esporadica=Esporádica compraveis=comparáveis trabalhosa=trabalhosa Acao=Ação simples=simples dividido=dividido unica=única "
    "operacao=operação Operacao=Operação comercializacao=comercialização razao=razão Razao=Razão aguardando=aguardando entrao=entrão substituicao=substituição"
).split())
ACENTOS.update({"clausula": "cláusula", "indice": "índice", "Catalogo": "Catálogo", "catalogo": "catálogo", "cartao": "cartão", "Negociacao": "Negociação",
                "Renegociacao": "Renegociação", "renegociacao": "renegociação", "Consolidacao": "Consolidação", "conteudo": "conteúdo", "Ultimos": "Últimos",
                "dividido": "dividido", "Entrada": "Entrada", "forcada": "forçada", "Forcada": "Forçada", "Lida": "Lida", "medio": "médio", "distribuicao": "distribuição",
                "Concentracao": "Concentração", "concentracao": "concentração", "Dependencia": "Dependência", "dependencia": "dependência", "homologacao": "homologação",
                "Mes": "Mês", "Servicos": "Serviços", "proximos": "próximos", "Proximos": "Próximos", "proximas": "próximas", "Divisao": "Divisão", "Arbitro": "Árbitro",
                "arbitro": "árbitro", "Calculo": "Cálculo", "calculo": "cálculo", "calculos": "cálculos", "calculado": "calculado", "duvida": "dúvida", "numeros": "números",
                "Numero": "Número", "valido": "válido", "digito": "dígito", "Digito": "Dígito", "digitos": "dígitos", "area": "área", "usuaria": "usuária",
                "especificacao": "especificação", "diferenca": "diferença", "acessorias": "acessórias", "previsao": "previsão", "atraves": "através",
                "Recorrencia": "Recorrência", "recorrencia": "recorrência", "Analise": "Análise", "rascunho": "rascunho", "Ponto": "Ponto", "itens": "itens",
                "decisao": "decisão", "validacao": "validação", "legivel": "legível", "possivel": "possível", "provavel": "provável", "unitario": "unitário", "sozinhos": "sozinhos", "cadastrado": "cadastrado"})


def montar_python(modulo, nx_b64, extra=None, acoes=None):
    arq = "api" if modulo in ("api", "decisoes") else ("interface" if modulo == "space" else ("recebimento" if modulo == "leitura" else modulo))
    src = open(os.path.join(MD, "comum.py"), encoding="utf-8").read() + "\n\n" + open(os.path.join(MD, arq + ".py"), encoding="utf-8").read()
    if modulo == "leitura":  # mesmo arquivo do Recebimento, outra entrada; a poda deixa so o que a leitura usa
        src = src.replace("def principal():", "def principal_recebimento():").replace("def principal_leitura():", "def principal():")
    src = src.replace("__NX_CFG_B64__", nx_b64)
    for k, v in (extra or {}).items():
        src = src.replace(k, v)
    corpo = minificar(podar(src if modulo == "certificado" else acentuar(src), acoes))
    corpo += ("\ntry:\n return principal()\nexcept Falha as e:\n return {'ok': 'N', 'erro': str(e)}\n"
              "except Exception as e:\n return {'ok': 'N', 'erro': 'Erro interno: ' + type(e).__name__ + ': ' + str(e)[:200]}")
    code = "#python,resultado!\ndef logica(memoria):\n" + "\n".join(" " + l for l in corpo.split("\n")) + "\nresultado = logica(memoria)\n"
    checar(code, modulo)
    return code


LIMITE_PUT = 148000


def tamanho_put(code):
    """Tamanho do corpo do PUT do fluxo (a plataforma devolve 413 acima de ~150 KB)."""
    fl = fluxo_padrao(code, "PARSE_X")
    enc = base64.b64encode(urllib.parse.quote(json.dumps(fl, ensure_ascii=False), safe="").encode()).decode()
    return len("Dados=" + urllib.parse.quote(json.dumps({"TMaestro": {"Chave": "9999", "Fluxo": enc, "Panel": "FluxoMConstrutor"}}), safe="") + "&Menu=FluxoMConstrutor&App=Ticket")


def checar(code, nome):
    compile(code.split("\n", 1)[1], nome, "exec")
    sem_os = code.replace("os.open(", "os_open_(")
    for p in PROIBIDO:
        assert p not in sem_os, "%s contem '%s'" % (nome, p)
    code.encode("cp1252")


def js_ascii(html):
    """Escapa nao-ASCII (\\uXXXX dentro de <script>, &#N; fora) para a pagina nao depender do encoding."""
    def conv(m):
        return re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
    out = re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
    return re.sub(r"[^\x00-\x7f]", lambda c: "&#%d;" % ord(c.group(0)), out)


def fluxo_padrao(code, nome_bloco):
    return {"config": [{"name": "BEGIN_init", "response_model": []},
                       {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_nexospend_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
                       {"name": nome_bloco, "jsonata": code, "response_model": {}}],
            "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.%s;" % nome_bloco,
            "constants": [], "cron": ["CRON_nexospend_auth"]}


def fluxo_ocr(segredo):
    chk = ("#python,resultado!\ndef logica(memoria):\n import hmac, hashlib, time\n b = memoria.get('BEGIN_init') or {}\n c = str(b.get('conteudo') or '')\n"
           " ts = str(b.get('ts') or '0')\n m = 'ocr|' + ts + '|' + hashlib.sha256(c.encode('ascii', 'ignore')).hexdigest()[:32]\n"
           " esp = hmac.new('%s'.encode(), m.encode(), hashlib.sha256).hexdigest()\n"
           " ok = ts.isdigit() and abs(time.time() - int(ts)) < 600 and hmac.compare_digest(esp, str(b.get('sig') or '')) and len(c) > 10\n"
           " return {'ok': 'S' if ok else 'N'}\nresultado = logica(memoria)\n") % segredo
    txt = ("#python,resultado!\ndef logica(memoria):\n import json\n o = memoria.get('HTTP_OCR') or {}\n t = ''\n ch = []\n"
           " if isinstance(o, str):\n  try:\n   o = json.loads(o)\n  except Exception:\n   o = {'result': o}\n"
           " if isinstance(o, dict):\n  ch = sorted(o.keys())\n  t = o.get('result') or ''\n"
           "  for k in ('RESPONSE_BODY', 'response_model'):\n   if not t and o.get(k):\n    try:\n     v = o.get(k)\n     v = json.loads(v, strict=False) if isinstance(v, str) else v\n     t = v.get('result') or ''\n    except Exception:\n     pass\n"
           " return {'ok': 'S', 'texto': str(t)[:60000]}\nresultado = logica(memoria)\n")
    neg = "#python,resultado!\ndef logica(memoria):\n return {'ok': 'N', 'erro': 'Acesso negado.'}\nresultado = logica(memoria)\n"
    for c in (chk, txt, neg):
        checar(c, "ocr")
    I = "BEGIN_init.PARSE_Check.IF_OK"
    return {"config": [{"name": "BEGIN_init", "response_model": []}, {"name": "PARSE_Check", "jsonata": chk, "response_model": {}},
                       {"name": "IF_OK", "statement": "{{PARSE_Check.ok}} = \"S\""},
                       {"name": "TRUE_OK", "return": {"msg": "", "pass": True}}, {"name": "FALSE_OK", "return": {"msg": "", "pass": True}},
                       {"name": "HTTP_OCR", "request": {"method": "ocr", "action": "convert", "lang": "por", "type": "{{BEGIN_init.tipo}}", "base64": "{{BEGIN_init.conteudo}}"},
                        "response_model": {"result": ""}},
                       {"name": "PARSE_Texto", "jsonata": txt, "response_model": {}}, {"name": "PARSE_Negado", "jsonata": neg, "response_model": {}}],
            "tree": "BEGIN_init;BEGIN_init.PARSE_Check;" + I + ";" + I + ".TRUE_OK;" + I + ".TRUE_OK.HTTP_OCR;" + I + ".TRUE_OK.HTTP_OCR.PARSE_Texto;"
                    + I + ".FALSE_OK;" + I + ".FALSE_OK.PARSE_Negado;", "constants": [], "cron": []}


def main():
    st = carregar(ESTADO)
    sg = carregar(SEGREDOS)
    sg.setdefault("segredo", secrets.token_hex(32))
    salvar(SEGREDOS, sg)
    A = Amb(); A.login()
    if APPLY:
        for k in ("ocr", "decisoes", "space", "leitura"):
            if k not in st["maestros"]:
                st["maestros"][k] = A.criar_maestro(*NOMES[k]); salvar(ESTADO, st)
    info = {}
    for k, ch in st["maestros"].items():
        d, f = A.pull(ch)
        assert d["TMaestro"]["Nome"].startswith("NexoSpend NF - "), "Maestro %s nao e do app" % ch
        info[k] = {"chave": ch, "url": d["TMaestro"]["Token"], "email": d["TMaestro"].get("TokenEmail"), "d": d}
    nx = {"tables": dict((k, {"tid": v["tid"], "titulo": v["titulo"], "cols": v["cols"]}) for k, v in st["tables"].items()), "segredo": sg["segredo"],
          "urls": dict((k, v["url"]) for k, v in info.items()), "email_recebimento": info.get("recebimento", {}).get("email") or ""}
    nx_b64 = base64.b64encode(zlib.compress(json.dumps(nx, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")  # comprimido: menos bytes no PUT
    fluxos = {}
    for alvo in ALVOS:
        if alvo == "ocr":
            if "ocr" in info or not APPLY:
                fluxos["ocr"] = fluxo_ocr(sg["segredo"])
            continue
        extra = {}
        if alvo in ("interface", "space"):
            extra["__MODO_SPACE__"] = "S" if alvo == "space" else "N"
            pag = open(os.path.join(RAIZ, "embeds", "pagina.html"), encoding="utf-8").read()
            pag = pag.replace("__URL_API__", info["api"]["url"]).replace("__URL_RECEBIMENTO__", info["recebimento"]["url"]).replace("__URL_MOTOR__", info["motor"]["url"])
            pag = pag.replace("__URL_DECISOES__", info["decisoes"]["url"]).replace("__URL_CERT__", info["certificado"]["url"])
            pag = js_ascii(pag)
            assert "__TICKET__" in pag
            extra["__PAGINA_Z__"] = base64.urlsafe_b64encode(zlib.compress(pag.encode("utf-8"), 9)).decode("ascii")
            print("pagina: %d bytes -> %d comprimida" % (len(pag), len(extra["__PAGINA_Z__"])))
        code = montar_python(alvo, nx_b64, extra, ACOES_LEITURA if alvo == "api" else (ACOES_DECISAO if alvo == "decisoes" else None))
        tam = tamanho_put(code)
        assert tam < LIMITE_PUT, "%s: PUT de %d bytes passa do limite da plataforma (%d)" % (alvo, tam, LIMITE_PUT)
        fluxos[alvo] = fluxo_padrao(code, "PARSE_" + alvo.capitalize())
        if alvo == "space":
            # igual ao Nexo Compras: o ultimo bloco e texto (HTML) devolvido como esta; so carrega a pagina em base64
            fl = fluxos[alvo]
            fl["config"][-1]["response_model"] = {"b64": ""}
            fl["config"].append({"name": "PARSE_Html", "response_model": [], "jsonata":
                "<!DOCTYPE htm>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"UTF-8\">\n<title>Nexo Spend NF</title>\n</head>\n<body>\n<script>"
                "var b=\"{{PARSE_Space.b64}}\",s=atob(b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);"
                "document.open();document.write(new TextDecoder(\"utf-8\").decode(u));document.close();</script>\n</body>\n</html>\n"})
            fl["tree"] += "BEGIN_init.PARSE_Authorization.PARSE_Space.PARSE_Html;"
        print("%-12s %6d bytes de python · PUT %6d bytes (limite %d)" % (alvo, len(code), tam, LIMITE_PUT))
    if not APPLY:
        print("dry-run ok (nada publicado)")
        return
    for alvo, fl in fluxos.items():
        i = info[alvo]
        if (i["d"]["TMaestro"].get("Fluxo") or "") and json.loads(i["d"]["TMaestro"]["Fluxo"]).get("config"):
            A.backup(i["chave"], i["d"], "NXS-" + alvo)
        n = A.put_fluxo(i["chave"], fl)
        d2, f2 = A.pull(i["chave"])
        assert [b.get("jsonata") for b in f2["config"]] == [b.get("jsonata") for b in fl["config"]] and f2.get("tree") == fl["tree"], "conferencia falhou em %s" % alvo
        print("publicado %-12s Maestro %s (%d bytes no PUT)" % (alvo, i["chave"], n))
    st.pop("urls", None)  # URLs com token nao ficam em disco; os scripts leem ao vivo
    salvar(ESTADO, st)


if __name__ == "__main__":
    main()
