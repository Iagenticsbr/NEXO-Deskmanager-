import ast
src = open("parse_app.base.py", encoding="utf-8").read()   # live v57

OLD = '''    def validar_requisicao(novos, cab):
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

NEW = '''    VALIDADOR_URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8657.4o5Wf83lRzhPQ7W1rbeZUXKo2jpcg3vryVsIOsY0bL2iCmJYxaJMlVxnzfF7Ok6R"
    def validar_requisicao(novos, cab):
        itens = [{"item": p["item"], "quantidade": format(p["qtd"], "f"), "unidade": p["un"], "valor_estimado": format(p["val"], "f")} for p in novos]
        try:
            resp = requests.post(VALIDADOR_URL, headers={"Content-Type": "application/json"}, json={"acao": "validar", "itens": itens, "cabecalho": cab}, timeout=110)
            data = resp.json()
        except Exception as e:
            raise RuntimeError("servico de validacao indisponivel: " + str(e)[:180])
        if not isinstance(data, dict) or not data.get("ok"):
            raise RuntimeError((isinstance(data, dict) and data.get("erro")) or "servico de validacao retornou erro")
        return data
'''

n = src.count(OLD)
if n != 1:
    raise SystemExit("esperava 1 ocorrencia do bloco antigo, achou %d" % n)
src = src.replace(OLD, NEW)

ast.parse(src)
assert src.startswith("#python,response!")
assert src.rstrip().endswith("response = portal_rc_app(memoria)")
# validar_requisicao nao chama mais a IA direto (mia_chat ainda chama, ate a Fase 4)
_vr = src[src.index("def validar_requisicao"):src.index("def process_submit")]
assert "deskmanager.ai.prompt" not in _vr, "validar_requisicao ainda chama IA direto"
assert "VALIDADOR_URL" in src and "def validar_requisicao" in src
assert src.count("deskmanager.ai.prompt") == 1  # so o mia_chat
open("parse_app.new.py", "w", encoding="utf-8", newline="\n").write(src)

base = open("parse_app.base.py", encoding="utf-8").read()
print("base %d -> new %d (%+d)" % (len(base), len(src), len(src) - len(base)))
print("SYNTAX OK | 8238 nao chama mais deskmanager.ai.prompt")
