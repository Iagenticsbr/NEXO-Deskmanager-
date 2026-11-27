import ast, difflib
src = open("parse_app.base.py", encoding="utf-8").read()   # = live v56 (Fase 1)

def rep(s, old, new, label):
    if s.count(old) != 1:
        raise SystemExit("[%s] esperava 1, achou %d" % (label, s.count(old)))
    return s.replace(old, new)

# P1 — system prompt: volta a pedir categoria_negocio (1 vez, RC inteira)
src = rep(src,
 '        system = ("Voce e o Agente Validador de Requisicoes de Compras (IAgentics + Desk Manager). "\n'
 '            "NAO classifique categoria, NAO calcule alcada, NAO sugira fornecedor: isso ja e feito por regras deterministicas. "\n'
 '            "Sua unica tarefa e avaliar se a solicitacao esta BEM DEFINIDA o suficiente para um comprador trabalhar. "\n',
 '        system = ("Voce e o Agente Validador de Requisicoes de Compras (IAgentics + Desk Manager). "\n'
 '            "NAO calcule alcada, NAO sugira fornecedor: isso ja e feito por regras deterministicas. "\n'
 '            "Suas tarefas: (a) avaliar se a solicitacao esta BEM DEFINIDA o suficiente para um comprador trabalhar; "\n'
 '            "(b) indicar a categoria de gasto (categoria_negocio) que melhor representa a solicitacao INTEIRA, escolhendo EXATAMENTE uma desta lista: "\n'
 '            "\\"TI e Tecnologia\\", \\"Facilities e Infraestrutura\\", \\"Administrativo e Escritorio\\", \\"Marketing e Eventos\\", \\"RH e Treinamento\\", \\"Operacoes e Logistica\\" "\n'
 '            "(baseie-se no objeto da compra, nunca no solicitante ou centro de custo). "\n',
 'P1 system prompt')

# P2 — user prompt: chave categoria_negocio
src = rep(src,
 '            "requisicao_valida (true/false), "\n'
 '            "itens (array de {indice:int, item:string, valida:true/false, motivo:string, perguntas:array de string}), "\n',
 '            "requisicao_valida (true/false), categoria_negocio (uma das 6 opcoes listadas), "\n'
 '            "itens (array de {indice:int, item:string, valida:true/false, motivo:string, perguntas:array de string}), "\n',
 'P2 user prompt')

# P3 — init cat_negocio
src = rep(src,
 '            relatorio_json = ""\n            relatorio_ts = ""\n            if novos:\n',
 '            relatorio_json = ""\n            relatorio_ts = ""\n            cat_negocio = ""\n            if novos:\n',
 'P3 init')

# P4 — usar categoria_negocio na alcada
src = rep(src,
 '                valor_total = Decimal("0")\n'
 '                for p in novos: valor_total += p["val"]\n'
 '                alc = calcular_alcada(valor_total, catlabel, cfg_alcada)\n',
 '                valor_total = Decimal("0")\n'
 '                for p in novos: valor_total += p["val"]\n'
 '                CATS_NEGOCIO = ("ti e tecnologia", "facilities e infraestrutura", "administrativo e escritorio", "marketing e eventos", "rh e treinamento", "operacoes e logistica")\n'
 '                cn = str(val.get("categoria_negocio") or "").strip()\n'
 '                cat_negocio = cn if cn.lower() in CATS_NEGOCIO else ""\n'
 '                cat_final = cat_negocio or catlabel\n'
 '                alc = calcular_alcada(valor_total, cat_final, cfg_alcada)\n',
 'P4 alcada cat')

# P5 — relatorio.categoria = cat_final (+ guarda a autocategoria)
src = rep(src,
 '                    "requisicao_valida": True, "motivo_invalidez": "",\n'
 '                    "categoria": catlabel, "subcategoria": "",\n',
 '                    "requisicao_valida": True, "motivo_invalidez": "",\n'
 '                    "categoria": cat_final, "categoria_autocategoria": catlabel, "subcategoria": "",\n',
 'P5 relatorio categoria')

# P6 — grava Campo37 com a categoria de negocio (restaura comportamento antigo)
src = rep(src,
 '                if not p["ja_existe"]:\n'
 '                    if relatorio_json:\n'
 '                        row["Campo54"] = relatorio_json\n',
 '                if not p["ja_existe"]:\n'
 '                    if cat_negocio:\n'
 '                        row["Campo37"] = cat_negocio\n'
 '                    if relatorio_json:\n'
 '                        row["Campo54"] = relatorio_json\n',
 'P6 grava Campo37')

ast.parse(src)
assert src.startswith("#python,response!")
assert src.rstrip().endswith("response = portal_rc_app(memoria)")
assert "categoria_negocio" in src and src.count("cat_final") == 3
open("parse_app.new.py", "w", encoding="utf-8", newline="\n").write(src)

base = open("parse_app.base.py", encoding="utf-8").read()
d = [l for l in difflib.unified_diff(base.splitlines(), src.splitlines(), lineterm="")]
print("\n".join(l for l in d if l[:1] in "+-" and l[:3] not in ("+++","---")))
print("\nbase %d -> new %d (%+d) | SYNTAX OK" % (len(base), len(src), len(src)-len(base)))
