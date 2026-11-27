import ast, io, sys, difflib

src = open("parse_app.base.py", encoding="utf-8").read()

def rep(s, old, new, label):
    n = s.count(old)
    if n != 1:
        raise SystemExit("[%s] esperava 1 ocorrencia, achou %d" % (label, n))
    return s.replace(old, new)

# ---------------- R2: troca as 4 funcoes de IA-por-linha ----------------
R2_OLD = '''    def load_fornecedores_cadastrados():
        try:
            data = api_request("POST", "https://api.desk.ms/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Telefone": "on"}})
            rows = data.get("root", []) if isinstance(data, dict) else []
            return [c for c in rows if str(c.get("Fornecedor", "")).strip().upper() == "S"]
        except Exception:
            return []
'''

# marcador de fim: a ultima linha de classificar_requisicao (unica no arquivo)
R2_END = '''        i0 = texto.find("{"); i1 = texto.rfind("}")
        if i0 == -1 or i1 == -1: raise RuntimeError("Resposta da IA em formato inesperado")
        return json.loads(texto[i0:i1 + 1])
'''

i = src.index(R2_OLD)
j = src.index(R2_END, i) + len(R2_END)
bloco_removido = src[i:j]
assert "def montar_regras_alcada" in bloco_removido
assert "def resolver_fornecedor_texto" in bloco_removido
assert "def classificar_requisicao" in bloco_removido

R2_NEW = '''    def _money(value):
        raw = str(value or "").strip().replace("R$", "").replace(" ", "")
        if not raw: return Decimal("0")
        if "," in raw and "." in raw: raw = raw.replace(".", "").replace(",", ".")
        elif "," in raw: raw = raw.replace(",", ".")
        try: return Decimal(raw)
        except InvalidOperation: return Decimal("0")
    def _fmt_brl(v):
        try: return "R$ " + format(Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")
        except Exception: return "R$ " + str(v)
    def calcular_alcada(valor_total, categoria, cfg):
        def on(v): return str(v or "").strip().upper() in ("S", "ON", "1", "SIM")
        def js(v, d):
            try: return json.loads(v) if v else d
            except Exception: return d
        vt = valor_total if isinstance(valor_total, Decimal) else _money(valor_total)
        cat = (categoria or "").strip().lower()
        cadeia_cfg = [e for e in js(cfg.get("Campo32"), []) if isinstance(e, dict)]
        byname = {str(e.get("nome", "")).strip().lower(): e for e in cadeia_cfg if e.get("nome")}
        def escalar(inicio_nome):
            passos = []
            vistos = set()
            atual = None
            if inicio_nome:
                atual = byname.get(str(inicio_nome).split("\\u2014")[0].split("-")[0].strip().lower())
            if atual is None:
                for e in cadeia_cfg:
                    if str(e.get("vinculo", "")).strip().lower() == cat:
                        atual = e; break
            if atual is None and cadeia_cfg:
                atual = cadeia_cfg[0]
            while isinstance(atual, dict) and atual.get("nome"):
                nm = str(atual.get("nome")).strip()
                if nm.lower() in vistos: break
                vistos.add(nm.lower())
                cargo = str(atual.get("cargo", "")).strip()
                alc = _money(atual.get("alcada"))
                passos.append(nm + (" \\u2014 " + cargo if cargo else "") + ((" (al\\u00e7ada " + _fmt_brl(alc) + ")") if alc > 0 else ""))
                if alc > 0 and vt <= alc:
                    return passos, True
                prox = str(atual.get("escalar", "")).strip()
                if not prox: break
                nxt = byname.get(prox.lower())
                if nxt is None:
                    passos.append(prox)
                    return passos, False
                atual = nxt
            return passos, False
        if on(cfg.get("Campo30")):
            cats = [str(x).strip().lower() for x in js(cfg.get("Campo31"), [])]
            lim = _money(cfg.get("Campo1"))
            if cat in cats and lim > 0 and vt <= lim:
                return {"dentro_alcada": True, "nivel_aprovacao_necessario": "Auto-aprova\\u00e7\\u00e3o (rob\\u00f4)", "cadeia_escalonamento": [], "recomendacao": "aprovar", "regra_aplicada": "Auto-aprova\\u00e7\\u00e3o: total " + _fmt_brl(vt) + " menor ou igual a " + _fmt_brl(lim) + " e categoria eleg\\u00edvel.", "justificativa": "Dentro do limite de auto-aprova\\u00e7\\u00e3o configurado."}
        if on(cfg.get("Campo26")):
            for r in js(cfg.get("Campo27"), []):
                if not isinstance(r, dict) or str(r.get("categoria", "")).strip().lower() != cat: continue
                lim = _money(r.get("limite"))
                aprov = str(r.get("aprovador", "")).strip()
                if lim > 0 and vt <= lim:
                    return {"dentro_alcada": True, "nivel_aprovacao_necessario": aprov or "Aprovador da categoria", "cadeia_escalonamento": [aprov] if aprov else [], "recomendacao": "aprovar", "regra_aplicada": "Categoria '" + str(categoria) + "': total " + _fmt_brl(vt) + " menor ou igual ao limite " + _fmt_brl(lim) + ".", "justificativa": "Dentro do limite de al\\u00e7ada da categoria."}
                passos, cobre = escalar(aprov)
                return {"dentro_alcada": bool(cobre), "nivel_aprovacao_necessario": (passos[-1] if passos else "Aprova\\u00e7\\u00e3o da diretoria"), "cadeia_escalonamento": passos, "recomendacao": "aprovar" if cobre else "aprovar_com_ressalvas", "regra_aplicada": "Categoria '" + str(categoria) + "': total " + _fmt_brl(vt) + " acima do limite " + _fmt_brl(lim) + " \\u2014 escalonar.", "justificativa": "Valor acima do limite da categoria; requer n\\u00edvel superior."}
        if on(cfg.get("Campo33")):
            t1 = _money(cfg.get("Campo2")); t2 = _money(cfg.get("Campo3"))
            if t2 > 0 and vt > t2:
                passos, _c = escalar(None)
                return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\\u00e7\\u00e3o de diretoria/comit\\u00ea", "cadeia_escalonamento": passos, "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Total " + _fmt_brl(vt) + " acima de " + _fmt_brl(t2) + ".", "justificativa": "Faixa de valor exige aprova\\u00e7\\u00e3o de diretoria/comit\\u00ea."}
            if t1 > 0 and vt > t1:
                passos, _c = escalar(None)
                return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\\u00e7\\u00e3o de um superior al\\u00e9m do aprovador padr\\u00e3o", "cadeia_escalonamento": passos, "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Total " + _fmt_brl(vt) + " acima de " + _fmt_brl(t1) + ".", "justificativa": "Faixa de valor exige aprova\\u00e7\\u00e3o de um superior."}
        if cadeia_cfg:
            passos, cobre = escalar(None)
            if passos:
                return {"dentro_alcada": bool(cobre), "nivel_aprovacao_necessario": passos[-1], "cadeia_escalonamento": passos, "recomendacao": "aprovar" if cobre else "aprovar_com_ressalvas", "regra_aplicada": "Sem regra espec\\u00edfica para a categoria \\u2014 aplicada a cadeia de respons\\u00e1veis por valor.", "justificativa": "Encaminhado pela cadeia de respons\\u00e1veis conforme o valor."}
        return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\\u00e7\\u00e3o manual (sem regra configurada)", "cadeia_escalonamento": [], "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Nenhuma regra de al\\u00e7ada ativa.", "justificativa": "Configure as regras em Configura\\u00e7\\u00f5es RC para automatizar a al\\u00e7ada."}
    def resolver_fornecedores(forn_sug, forn_cnpj):
        nome = str(forn_sug or "").strip()
        dig = re.sub(r"\\D", "", forn_cnpj or "")
        if not nome and not dig: return []
        try:
            data = api_request("POST", "https://api.desk.ms/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on"}})
            rows = [c for c in (data.get("root", []) if isinstance(data, dict) else []) if str(c.get("Fornecedor", "")).strip().upper() == "S"]
        except Exception:
            rows = []
        match = None
        if dig:
            for c in rows:
                if re.sub(r"\\D", "", str(c.get("Cnpj", ""))) == dig: match = c; break
        if match is None and nome:
            nlow = nome.lower()
            for c in rows:
                fant = str(c.get("Fantasia", "") or "").strip().lower(); raz = str(c.get("RazaoSocial", "") or "").strip().lower()
                if fant and (nlow == fant or nlow == raz or nlow in fant or fant in nlow): match = c; break
        if match:
            return [str(match.get("Fantasia") or match.get("RazaoSocial") or "Fornecedor") + " | CNPJ " + (str(match.get("Cnpj")) or "nao informado") + " | " + (str(match.get("Email")) or "sem e-mail")]
        return ["nao ha fornecedor cadastrado"]
    def validar_requisicao(novos, cab):
        hoje = datetime.now().strftime("%Y-%m-%d")
        itens_txt = []
        for n, p in enumerate(novos, start=1):
            itens_txt.append("Item " + str(n) + ": " + p["item"] + " | Qtd: " + format(p["qtd"], "f") + " " + p["un"] + " | Valor estimado: R$ " + format(p["val"], "f"))
        system = ("Voce e o Agente Validador de Requisicoes de Compras (IAgentics + Desk Manager). "
            "NAO calcule alcada, NAO sugira fornecedor: isso ja e feito por regras deterministicas. "
            "Suas tarefas: (a) avaliar se a solicitacao esta BEM DEFINIDA o suficiente para um comprador trabalhar; "
            "(b) indicar a categoria de gasto (categoria_negocio) que melhor representa a solicitacao INTEIRA, escolhendo EXATAMENTE uma desta lista: "
            "\\"TI e Tecnologia\\", \\"Facilities e Infraestrutura\\", \\"Administrativo e Escritorio\\", \\"Marketing e Eventos\\", \\"RH e Treinamento\\", \\"Operacoes e Logistica\\" "
            "(baseie-se no objeto da compra, nunca no solicitante ou centro de custo). "
            "Um item e INVALIDO quando: a descricao e generica (ex.: coisas, materiais, itens diversos, equipamentos, produtos), "
            "a quantidade e implausivel para a unidade, ou a JUSTIFICATIVA DE NEGOCIO e vazia, generica ou apenas repete o nome do item. "
            "A justificativa vale para a solicitacao inteira: se for insuficiente, marque requisicao_valida=false e explique em resumo_para_comprador. "
            "Avalie a urgencia com ceticismo, cruzando com a data de necessidade (hoje e " + hoje + "). "
            "Seja objetivo, use apenas os dados informados e nunca invente. "
            "SOLICITACAO: categoria=" + str(cab.get("categoria", "")) + "; urgencia_informada=" + str(cab.get("urgencia", "")) + "; data_necessidade=" + str(cab.get("data_necessidade", "")) + "; centro_custo=" + str(cab.get("centro_custo", "")) + "; justificativa=\\"" + str(cab.get("justificativa", "")) + "\\"; observacoes=\\"" + str(cab.get("observacoes", "")) + "\\"; escopo_tecnico=\\"" + str(cab.get("escopo_tecnico", "")) + "\\". "
            "ITENS: " + " || ".join(itens_txt) + ".")
        user = ("Responda EXCLUSIVAMENTE com um JSON valido, sem texto antes ou depois, com exatamente estas chaves: "
            "requisicao_valida (true/false), categoria_negocio (uma das 6 opcoes listadas), "
            "itens (array de {indice:int, item:string, valida:true/false, motivo:string, perguntas:array de string}), "
            "urgencia_avaliada (baixa/media/alta/critica), resumo_para_comprador (string), riscos (array de string). "
            "Inclua um objeto em itens para cada item, na ordem, com indice comecando em 1. Item valido: motivo pode ser string vazia e perguntas array vazio.")
        bia = api_request("POST", "https://integrations.desk.ms/v1/deskmanager.ai.prompt", {"system": system, "user": user}, timeout=45)
        texto = bia.get("response", "") if isinstance(bia, dict) else str(bia)
        i0 = texto.find("{"); i1 = texto.rfind("}")
        if i0 == -1 or i1 == -1: raise RuntimeError("Resposta da IA em formato inesperado")
        return json.loads(texto[i0:i1 + 1])
'''

src = src[:i] + R2_NEW + src[j:]

# ---------------- R3: reescreve o gate no process_submit ----------------
R3_OLD_START = "            # Gate de IA: valida + classifica + resolve fornecedor ANTES de qualquer gravacao nova."
R3_OLD_END = '                rows.append({"row": row, "rc": p["rc"], "key": key, "item": p["item"], "qtd": p["qtd"], "un": p["un"], "val": p["val"]})\n'
a = src.index(R3_OLD_START)
b = src.index(R3_OLD_END, a) + len(R3_OLD_END)
old_gate = src[a:b]
assert "classificar_requisicao" in old_gate
assert "reprovados" in old_gate

R3_NEW = '''            # Gate: 1 chamada de IA valida a RC inteira (nao mais 1 por linha); alcada por formula deterministica.
            novos = [p for p in planned if not p["ja_existe"]]
            relatorio_json = ""
            relatorio_ts = ""
            cat_negocio = ""
            if novos:
                cfg_alcada = load_alcada_config()
                try:
                    val = validar_requisicao(novos, {"categoria": catlabel, "urgencia": urg, "data_necessidade": need, "centro_custo": cc, "justificativa": just, "observacoes": obs, "escopo_tecnico": escopo})
                except Exception as ie:
                    return {"ok": False, "error": "N\\u00e3o foi poss\\u00edvel validar a solicita\\u00e7\\u00e3o agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}
                itens_av = val.get("itens") if isinstance(val.get("itens"), list) else []
                by_idx = {}
                for it in itens_av:
                    if isinstance(it, dict):
                        try: by_idx[int(it.get("indice"))] = it
                        except Exception: pass
                reprovados = []
                for n, p in enumerate(novos, start=1):
                    it = by_idx.get(n, {})
                    ok_it = str(it.get("valida", True)).strip().lower() not in ("false", "nao", "n\\u00e3o", "0")
                    if not ok_it:
                        pend = it.get("perguntas") or []
                        if not isinstance(pend, list): pend = [str(pend)]
                        pend = [str(x).strip()[:300] for x in pend if str(x).strip()][:6]
                        reprovados.append({"item": p["item"], "motivo": (str(it.get("motivo") or "Item mal definido para avalia\\u00e7\\u00e3o.").strip())[:600], "perguntas": pend})
                geral_ok = str(val.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "n\\u00e3o", "0")
                if reprovados or not geral_ok:
                    if not reprovados:
                        reprovados = [{"item": "", "motivo": (str(val.get("resumo_para_comprador") or "A solicita\\u00e7\\u00e3o precisa de mais detalhes para ser aberta.").strip())[:600], "perguntas": []}]
                    resumo = "A solicita\\u00e7\\u00e3o n\\u00e3o foi aberta. " + " | ".join(((r["item"] + ": ") if r["item"] else "") + r["motivo"] for r in reprovados)
                    return {"ok": False, "invalido": True, "error": resumo[:900], "motivos": reprovados, "correlation_id": corr}
                valor_total = Decimal("0")
                for p in novos: valor_total += p["val"]
                CATS_NEGOCIO = ("TI e Tecnologia", "Facilities e Infraestrutura", "Administrativo e Escritorio", "Marketing e Eventos", "RH e Treinamento", "Operacoes e Logistica")
                cat_negocio = str(val.get("categoria_negocio") or "").strip()
                if cat_negocio.lower() not in [c.lower() for c in CATS_NEGOCIO]:
                    cat_negocio = ""
                cat_final = cat_negocio or catlabel
                alc = calcular_alcada(valor_total, cat_final, cfg_alcada)
                fornecedores_sug = resolver_fornecedores(forn, forncnpj)
                relatorio_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                relatorio = {
                    "gerado_em": relatorio_ts, "origem_analise": "criacao_rc_v2",
                    "requisicao_valida": True, "motivo_invalidez": "",
                    "categoria": cat_final, "categoria_autocategoria": catlabel, "subcategoria": "",
                    "urgencia_informada": urg, "urgencia_avaliada": str(val.get("urgencia_avaliada") or urg),
                    "resumo_para_comprador": str(val.get("resumo_para_comprador") or ""),
                    "riscos": val.get("riscos") if isinstance(val.get("riscos"), list) else [],
                    "perguntas_pendentes": [], "condicoes_sugeridas": [], "comprador_sugerido": "",
                    "fornecedores_sugeridos": fornecedores_sug,
                    "itens_avaliados": itens_av,
                    "valor_total_estimado": format(valor_total, "f"),
                    "dentro_alcada": alc["dentro_alcada"],
                    "nivel_aprovacao_necessario": alc["nivel_aprovacao_necessario"],
                    "cadeia_escalonamento": alc["cadeia_escalonamento"],
                    "regra_alcada_aplicada": alc["regra_aplicada"],
                    "justificativa": alc["justificativa"],
                    "recomendacao": alc["recomendacao"]
                }
                relatorio_json = json.dumps(relatorio, ensure_ascii=False)[:9000]

            cat_grava = cat_negocio
            rows = []
            for p in planned:
                row = p["row"]; key = p["key"]
                if not p["ja_existe"]:
                    if cat_grava:
                        row["Campo37"] = cat_grava
                    if relatorio_json:
                        row["Campo54"] = relatorio_json
                        row["Campo55"] = relatorio_ts
                    key = unwrap_key(table_save(row))
                    if not key: raise RuntimeError("Table n\\u00e3o retornou a chave do registro do item " + p["suf"])
                    row["Chave"] = key
                rows.append({"row": row, "rc": p["rc"], "key": key, "item": p["item"], "qtd": p["qtd"], "un": p["un"], "val": p["val"]})
'''

src = src[:a] + R3_NEW + src[b:]

# ---------------- valida ----------------
ast.parse(src)
assert src.startswith("#python,response!")
assert src.rstrip().endswith("response = portal_rc_app(memoria)")
for dead in ("montar_regras_alcada", "resolver_fornecedor_texto", "classificar_requisicao", "load_fornecedores_cadastrados", "classificacoes"):
    if dead in src:
        raise SystemExit("ainda referencia removido: " + dead)
for need in ("def calcular_alcada", "def validar_requisicao", "def resolver_fornecedores", "def _money"):
    assert need in src, need

open("parse_app.new.py", "w", encoding="utf-8", newline="\n").write(src)

base = open("parse_app.base.py", encoding="utf-8").read()
d = list(difflib.unified_diff(base.splitlines(), src.splitlines(), "base", "new", lineterm=""))
print("\n".join(d[:4]))
adds = sum(1 for l in d if l.startswith("+") and not l.startswith("+++"))
dels = sum(1 for l in d if l.startswith("-") and not l.startswith("---"))
print("... (%d linhas +, %d linhas -)" % (adds, dels))
print("base %d chars -> new %d chars (%+d)" % (len(base), len(src), len(src) - len(base)))
print("SYNTAX OK")
