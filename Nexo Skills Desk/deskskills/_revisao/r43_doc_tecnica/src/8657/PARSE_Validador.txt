#python,response!
def nexo_validador(memoria):
    import requests
    import json
    from datetime import datetime

    begin = memoria.get("BEGIN_init", {}) or {}
    cron = memoria.get("CRON_comprai_auth", {}) or {}
    if isinstance(cron, str):
        try: cron = json.loads(cron)
        except Exception: cron = {}
    token = cron.get("access_token", "") if isinstance(cron, dict) else ""
    API = "https://api.desk.ms"
    CFG_TID = 18  # TablesMaestro18 = Nexo_Config_Validacao

    def clean(v, n=4000):
        return str(v if v is not None else "").replace("\x00", "").strip()[:n]

    def api(method, path, body=None, timeout=45):
        url = path if str(path).startswith("http") else API + path
        r = requests.request(method, url, headers={"Authorization": token, "Content-Type": "application/json"}, json=body, timeout=timeout)
        try: d = r.json()
        except Exception: d = r.text
        if r.status_code < 200 or r.status_code >= 300:
            raise RuntimeError("API HTTP %d: %s" % (r.status_code, str(d)[:300]))
        if isinstance(d, dict) and d.get("erro"): raise RuntimeError(str(d.get("erro")))
        return d

    PRESETS = {
        "equilibrado": (
            "Um item e VALIDO quando cumpre os 3 criterios: "
            "1. OBJETO IDENTIFICAVEL: nomeia um bem ou servico concreto e cotavel (nome + escopo_tecnico + observacoes juntos). "
            "VALIDO: \"Notebook para uso administrativo\", \"Cadeira de escritorio ergonomica\", \"Manutencao preventiva de ar-condicionado split\", \"Licenca Microsoft 365 Business Standard\", \"Papel sulfite A4 75g\". "
            "INVALIDO: nome que e so uma categoria (\"material de escritorio\", \"equipamento de TI\", \"servicos diversos\"), coletivo vago (\"itens variados\", \"coisas\", \"insumos\", \"diversos\"), ou curto demais para cotar (\"cabo\", \"peca\", \"software\", \"material\"). "
            "Nao exija marca, modelo nem especificacao tecnica completa. "
            "2. QUANTIDADE x UNIDADE COERENTES: a unidade combina com o objeto (servico -> Servico/Mensalidade/Hora/Diaria; software -> Licenca/Mensalidade; bem contavel -> UN/Caixa; granel -> Kg) e a quantidade e plausivel para essa unidade e esse objeto. "
            "INVALIDO: unidade incompativel (\"1 Kg de licenca\"), quantidade fisicamente impossivel (\"0,5 UN\" de item indivisivel), ou quantidade muito fora do razoavel SEM a justificativa explicar. "
            "Nao julgue se a quantidade e \"cara\"; quantidade alta COM justificativa que explica e VALIDA. "
            "3. JUSTIFICATIVA DE NEGOCIO REAL (campo unico, vale para a RC inteira): diz o problema que resolve, a demanda que atende ou a consequencia de nao comprar. "
            "VALIDO: \"Substituicao de 5 notebooks fora de garantia da equipe de vendas, com travamentos que interrompem o atendimento\", \"Licenca para os 12 novos colaboradores de TI que entram em marco\", \"Reposicao do estoque trimestral de material de escritorio\". "
            "INVALIDO: vazia; apenas repete o item; generica sem conteudo (\"e necessario\", \"para uso da area\", \"demanda interna\", \"urgente\"); circular. "
            "1 a 2 frases objetivas bastam. Se a justificativa e insuficiente, marque requisicao_valida=false e diga em resumo_para_comprador que o problema e a justificativa (nao culpe item a item)."
        ),
        "leniente": (
            "Seja permissivo. Um item so e INVALIDO em casos claros: "
            "1. OBJETO: reprove APENAS coletivos totalmente vazios de conteudo (\"coisas\", \"itens diversos\", \"varios\", \"material em geral\") ou nome vazio. Qualquer nome que aponte para um tipo de produto ou servico (mesmo generico, como \"notebook\", \"cadeira\", \"servico de limpeza\") e VALIDO. "
            "2. QUANTIDADE x UNIDADE: reprove apenas incompatibilidade absurda (\"1 Kg de licenca\"). "
            "3. JUSTIFICATIVA (RC inteira): INVALIDA apenas se vazia ou se for so a repeticao literal do nome do item. Qualquer frase com algum conteudo de negocio passa. "
            "Tudo o mais passa; use riscos para alertar o comprador."
        ),
        "rigoroso": (
            "Seja exigente. Um item so e VALIDO quando: "
            "1. OBJETO BEM ESPECIFICADO: o nome (+ escopo_tecnico) permite cotar SEM ambiguidade relevante - ha tipo E pelo menos uma caracteristica que orienta a cotacao (finalidade, porte, capacidade ou spec). \"Notebook\" sozinho e INVALIDO; \"Notebook para uso administrativo, ~8GB RAM\" e VALIDO. Servicos exigem escopo minimo (o que sera feito, onde, frequencia). "
            "2. QUANTIDADE DEFENSAVEL: unidade correta E quantidade coerente com o numero de pessoas/area/periodo implicado na justificativa. Quantidade sem lastro na justificativa e INVALIDA. "
            "3. JUSTIFICATIVA COMPLETA (RC inteira): conecta a compra a uma necessidade operacional concreta E deixa clara a consequencia de nao comprar ou o prazo/gatilho. Justificativa que so afirma a necessidade sem contexto e INVALIDA. "
            "Ainda assim respeite todos os guardrails (nao reprove por preco, fornecedor, categoria, urgencia, ortografia)."
        ),
    }

    def carregar_config():
        try:
            d = api("POST", "/TablesMaestro%d/lista" % CFG_TID, {"Pesquisa": "", "Ativo": "1", "Ordem": []})
            rows = d.get("root", []) if isinstance(d, dict) else []
            if rows:
                r0 = rows[0]
                return clean(r0.get("Campo26"), 20).lower() or "equilibrado", clean(r0.get("Campo27"), 6000)
        except Exception:
            pass
        return "equilibrado", ""

    def montar_prompt(modo, custom, cab, itens_fmt):
        if modo == "custom":
            criterio = custom.strip() or PRESETS["equilibrado"]
        else:
            criterio = PRESETS.get(modo, PRESETS["equilibrado"])
        hoje = datetime.now().strftime("%Y-%m-%d")
        cab_txt = ("categoria_informada=" + clean(cab.get("categoria"), 120) + "; urgencia_informada=" + clean(cab.get("urgencia"), 20)
            + "; data_necessidade=" + clean(cab.get("data_necessidade"), 20) + "; hoje=" + hoje
            + "; centro_custo=" + clean(cab.get("centro_custo"), 120)
            + "; justificativa=\"" + clean(cab.get("justificativa"), 3000) + "\""
            + "; observacoes=\"" + clean(cab.get("observacoes"), 2000) + "\""
            + "; escopo_tecnico=\"" + clean(cab.get("escopo_tecnico"), 2000) + "\"")
        system = (
            "Voce e o Validador de Requisicoes de Compra do Nexo. Voce decide APENAS se uma RC esta pronta para um COMPRADOR trabalhar (cotar e conduzir uma RFQ). "
            "Voce NAO aprova a compra, NAO calcula alcada, NAO escolhe fornecedor, NAO julga se o preco esta bom. "
            "Uma RC reprovada por voce nao e criada; uma RC aprovada segue para a alcada acompanhada do seu relatorio. "
            "REGRA DE OURO: pergunte sempre \"um comprador consegue abrir uma cotacao com isso, sem ter que voltar e perguntar o basico?\". Se sim, o item e VALIDO. Na duvida entre valido e invalido, escolha VALIDO e registre a ressalva em riscos. Nunca exija perfeicao. "
            "GUARDRAILS (nunca viole, mesmo que o criterio abaixo pareca sugerir o contrario): "
            "nunca invente dado ausente nem suponha intencao (julgue so o que esta escrito: nome do item + escopo_tecnico + observacoes + justificativa); "
            "nunca reprove por falta de fornecedor, CNPJ, numero de cotacoes, conta contabil, aprovador, moeda, prazo de entrega ou condicao de pagamento; "
            "nunca reprove por valor (alto ou baixo); nunca reprove por categoria (apenas sugira categoria_negocio); "
            "nunca reprove por ortografia, acentuacao ou formatacao (so por clareza insuficiente para cotar); "
            "nunca reprove por causa da urgencia (avalie urgencia_avaliada cruzando urgencia_informada, data_necessidade e hoje, e registre; ela nunca bloqueia); "
            "itens equivalentes na mesma RC recebem o mesmo veredito; "
            "motivo sempre acionavel (diga exatamente o que falta e o que o solicitante deve escrever; nunca responda apenas \"requisicao incompleta\"); "
            "perguntas: no maximo 3 por item, objetivas, tais que responde-las torna o item valido; "
            "riscos: use para o que PASSA mas o comprador deve saber. "
            "CRITERIO DE AVALIACAO DE ITEM (definido pelo administrador; modo=" + modo + "): " + criterio + " "
            "CATEGORIA: alem de validar, indique categoria_negocio (a categoria de gasto que melhor representa a RC inteira, pelo objeto da compra), escolhendo exatamente uma: "
            "\"TI e Tecnologia\", \"Facilities e Infraestrutura\", \"Administrativo e Escritorio\", \"Marketing e Eventos\", \"RH e Treinamento\", \"Operacoes e Logistica\". "
            "SOLICITACAO: " + cab_txt + ". ITENS: " + " || ".join(itens_fmt) + "."
        )
        user = (
            "Responda EXCLUSIVAMENTE com um JSON valido, sem texto antes ou depois, com exatamente estas chaves: "
            "requisicao_valida (true/false), categoria_negocio (uma das 6 opcoes), "
            "itens (array de {indice:int, item:string, valida:true/false, motivo:string, perguntas:array de string}), "
            "urgencia_avaliada (baixa/media/alta/critica), resumo_para_comprador (string), riscos (array de string). "
            "Inclua um objeto em itens para cada item, na ordem, com indice comecando em 1. Item valido: motivo pode ser string vazia e perguntas array vazio."
        )
        return system, user

    def a_validar():
        itens = begin.get("itens")
        cab = begin.get("cabecalho") or {}
        if not isinstance(itens, list) or not itens:
            return {"ok": False, "erro": "Envie 'itens' (array) e 'cabecalho'."}
        if not isinstance(cab, dict):
            cab = {}
        if len(itens) > 40:
            return {"ok": False, "erro": "No maximo 40 itens por validacao."}
        itens_fmt = []
        for i, it in enumerate(itens, start=1):
            if not isinstance(it, dict):
                return {"ok": False, "erro": "Item %d em formato invalido." % i}
            itens_fmt.append("Item %d: %s | Qtd: %s %s | Valor estimado: R$ %s" % (
                i, clean(it.get("item"), 250), clean(it.get("quantidade"), 40),
                clean(it.get("unidade"), 40), clean(it.get("valor_estimado"), 40)))
        modo, custom = carregar_config()
        system, usr = montar_prompt(modo, custom, cab, itens_fmt)
        try:
            bia = api("POST", "https://integrations.desk.ms/v1/deskmanager.ai.prompt", {"system": system, "user": usr}, timeout=90)
        except Exception as e:
            return {"ok": False, "erro": "IA indisponivel: " + str(e)[:200]}
        texto = bia.get("response", "") if isinstance(bia, dict) else str(bia)
        i0 = texto.find("{"); i1 = texto.rfind("}")
        if i0 == -1 or i1 == -1:
            return {"ok": False, "erro": "Resposta da IA em formato inesperado."}
        try:
            v = json.loads(texto[i0:i1 + 1])
        except Exception as e:
            return {"ok": False, "erro": "JSON da IA invalido: " + str(e)[:150]}
        itens_av = v.get("itens") if isinstance(v.get("itens"), list) else []
        return {
            "ok": True, "modo": modo,
            "requisicao_valida": v.get("requisicao_valida", True),
            "categoria_negocio": clean(v.get("categoria_negocio"), 80),
            "itens": itens_av,
            "urgencia_avaliada": clean(v.get("urgencia_avaliada"), 20),
            "resumo_para_comprador": clean(v.get("resumo_para_comprador"), 4000),
            "riscos": v.get("riscos") if isinstance(v.get("riscos"), list) else [],
        }

    acao = clean(begin.get("acao"), 40)
    try:
        if acao == "validar":
            return a_validar()
        if acao == "config":
            m, c = carregar_config()
            return {"ok": True, "modo": m, "criterio_custom": c, "presets": list(PRESETS.keys())}
        return {"ok": False, "erro": "Use acao=validar ou acao=config."}
    except Exception as e:
        return {"ok": False, "erro": str(e)[:300]}

response = nexo_validador(memoria)
