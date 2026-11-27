import sys, json
from dm_deploy import pull, backup, put, node_check

HTML = [('aria-label="Periodo"', 'aria-label="Período"'), ('aria-label="Secoes"', 'aria-label="Seções"'), ('>Visao geral<', '>Visão geral<'),
        ('>Negociacoes e SLA<', '>Negociações e SLA<'), ('>Estrategico<', '>Estratégico<'), ('<h2>Negociacoes', '<h2>Negociações'),
        ('dados do periodo', 'dados do período'), ('no periodo', 'no período'), ('Via acao Resumo', 'Via ação Resumo'), ('>Ultima atividade<', '>Última atividade<'),
        ('Saving por cotacao', 'Saving por cotação'), ("['Aguardando aprovacao'", "['Aguardando aprovação'"), ("['Cotacoes em andamento'", "['Cotações em andamento'"),
        ("['Cotacoes finalizadas'", "['Cotações finalizadas'"), ("['Concentracao top 3'", "['Concentração top 3'"), ("['Taxa aprovacao RC'", "['Taxa de aprovação de RC'"),
        ('Sem cotacoes fechadas', 'Sem cotações fechadas'), ('Nao foi possivel', 'Não foi possível'), ('Nenhum caso critico', 'Nenhum caso crítico'),
        ('Ciclo medio', 'Ciclo médio'), ("'Fora do SLA'", "'Fora do SLA'"), ('Funil e conversao', 'Funil e conversão'), ('Aprovadas (alcada)', 'Aprovadas (alçada)'),
        ('RC &rarr; Alcada', 'RC &rarr; Alçada'), ('Casos criticos', 'Casos críticos'), ('Cotacoes</', 'Cotações</'), ('Ordens de compra', 'Ordens de compra')]
PY = [('cotacao(oes) finalizada(s)', 'cotação(ões) finalizada(s)'), ('nas cotacoes fechadas', 'nas cotações fechadas'), ('aguardando aprovacao no momento', 'aguardando aprovação no momento'),
      ('quando uma cotacao e fechada', 'quando uma cotação é fechada'), ('da criacao da RFQ ate a OC', 'da criação da RFQ até a OC'), ('Aprovadas (alcada)', 'Aprovadas (alçada)'),
      ('Voce nao tem permissao para esta acao.', 'Voce nao tem permissao para esta acao.')]


def aplicar(s, pares):
    n = 0
    for a, b in pares:
        if a != b and a in s:
            s = s.replace(a, b)
            n += 1
    return s, n


apply = "--apply" in sys.argv
d, fluxo, token = pull("8704")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
h, n1 = aplicar(by["PARSE_Page_Html"]["jsonata"], HTML)
node_check(h, "8704acc")
by["PARSE_Page_Html"]["jsonata"] = h
p, n2 = aplicar(by["PARSE_Dashboards"]["jsonata"], PY)
compile(p.split("\n", 1)[1], "dash", "exec")
by["PARSE_Dashboards"]["jsonata"] = p
print("trocas html=%d py=%d" % (n1, n2))
if apply:
    bk = backup("8704", d, "REV-ACENTOS")
    n = put("8704", fluxo, token)
    d2, f2, _ = pull("8704", token)
    assert "Visão geral" in {b["name"]: b for b in f2["config"]}["PARSE_Page_Html"]["jsonata"]
    print("DEPLOY OK", n)
