# -*- coding: utf-8 -*-
"""Gera um relatorio UNICO consolidado de todos os testes de carga do Nexo,
separado por tipo de teste e ordenado do mais baixo ao extremo, com TODOS os dados.

Fontes:
  - nexo-carga/resultados/      (testes de LEITURA: baixo, medio, alto, extremo)
  - nexo-carga/resultados_e2e/  (teste de ESCRITA ponta a ponta: tier_*.json baixo/medio/alto/extremo)

Uso:  python relatorio_geral.py --out ..\\RELATORIO_CARGA_COMPLETO.md
"""
import sys, os, json, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
RESDIR = os.path.join(HERE, "resultados")
RESDIR_E2E = os.path.join(HERE, "resultados_e2e")


def _arg(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def _carrega_leitura():
    porc = {}
    for a in sorted(glob.glob(os.path.join(RESDIR, "*.json"))):
        d = json.load(open(a, encoding="utf-8"))
        porc[d["cenario"]] = d          # mais recente por cenario
    return porc


TIER_ORDEM = ["baixo", "medio", "alto", "extremo"]


def _carrega_e2e():
    """Le os resultados por nivel (tier_*.json) gerados por carga_e2e.py run; mais recente por nivel."""
    porc = {}
    for a in sorted(glob.glob(os.path.join(RESDIR_E2E, "tier_*.json"))):
        d = json.load(open(a, encoding="utf-8"))
        porc[d["tier"]] = d
    return porc or None


def gerar(out):
    L = []
    ap = L.append
    leitura = _carrega_leitura()
    e2e = _carrega_e2e()

    ap("# Relatorio Completo de Testes de Carga - Nexo (Desk Manager)")
    ap("")
    ap("Gerado em %s." % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    ap("")
    ap("Este documento reune **todos** os testes de carga executados, separados por tipo e ordenados do "
       "cenario mais baixo ao mais extremo. Sao dois tipos de teste:")
    ap("")
    ap("- **Parte A - Carga de LEITURA** (so leitura, sem efeito colateral): mede capacidade e latencia da "
       "plataforma sob concorrencia crescente. Niveis: Baixo -> Medio -> Alto -> Extremo.")
    ap("- **Parte B - Carga de ESCRITA ponta a ponta (E2E)**: executa o fluxo de negocio completo (abrir RC -> "
       "negociar -> aprovar -> fechar) com varios usuarios e varias RCs ao mesmo tempo, em ondas crescentes.")
    ap("")
    ap("## Metodologia e seguranca (vale para todos os testes)")
    ap("")
    ap("- **Leitura:** martela endpoints de leitura (webhooks `Listar`/`Dossie`, `/lista` da Table 26, login). "
       "Nenhuma escrita. Concorrencia simulada com threads; cada requisicao e cronometrada.")
    ap("- **Escrita (E2E):** reusa o harness oficial de regressao `e2e_fluxo.run`, com dados rotulados "
       "`[TESTE REG]` **limpos no final** (inclusive em erro) e e-mails ficticios `@teste.local` (nenhuma caixa "
       "real recebe). Residuo verificado = 0 ao fim.")
    ap("- **Ambientes:** niveis realistas e o E2E rodam na producao (iagentics); o nivel extremo de leitura roda "
       "na homologacao (hmg) para nao arriscar throttling no cliente.")
    ap("- **Ponto de ruptura/quebra por carga** = quando a plataforma passa a recusar/atrasar (leitura) ou "
       "quando uma etapa que passava no baseline passa a falhar sob concorrencia (escrita). Modo de falha seguro: "
       "nada e corrompido.")
    ap("")

    # ---------------- indice de cenarios (do mais baixo ao extremo) ----------------
    ap("## Resumo geral (do mais baixo ao extremo)")
    ap("")
    ap("| # | Tipo | Cenario | Ambiente | Carga | Resultado-chave |")
    ap("|---|---|---|---|---|---|")
    n = 0
    for c in ("baixo", "medio", "alto", "extremo"):
        if c not in leitura:
            continue
        n += 1
        d = leitura[c]
        if c == "extremo":
            pr = d.get("ponto_ruptura"); pd = d.get("ponto_degradacao")
            kv = (("ruptura por erro em ~%dw" % pr["workers"]) if pr else
                  ("degrada (p95>8s) em ~%dw, sem recusa" % pd["workers"]) if pd else "aguentou a rampa")
            carga = "ramp %s workers" % "/".join(str(x) for x in d["config"]["degraus_workers"])
        else:
            r = d["resumo"]
            kv = "p95 %.0fms, erro %.1f%%, %.1f req/s" % (r["latencia_ms"]["p95"], r["taxa_erro_pct"], r["throughput_rps"])
            carga = "%s worker(s)" % d["config"].get("workers", 1)
        ap("| %d | Leitura | %s | %s | %s | %s |" % (n, c, d["prefixo"], carga, kv))
    if e2e:
        for t in [x for x in TIER_ORDEM if x in e2e]:
            d = e2e[t]
            n += 1
            ap("| %d | Escrita E2E | %s | %s | %d usuarios / %d RCs | %d/%d fluxos 100%% OK, media %ss/fluxo |" % (
                n, t, d["host"].split("//")[-1].rstrip("/"), d["usuarios"], d["rcs"],
                d["fluxos_ok"], d["fluxos"], d["duracao_fluxo_s"]["media"]))
    ap("")

    # =====================================================================
    # PARTE A - LEITURA
    # =====================================================================
    ap("---")
    ap("")
    ap("# Parte A - Carga de LEITURA")
    ap("")
    ordem = [("baixo", "Baixo - ponta a ponta (smoke, 1 usuario sequencial)"),
             ("medio", "Medio - uso normal e corrido (concorrencia moderada)"),
             ("alto", "Alto - carga acima do normal (concorrencia alta sustentada)"),
             ("extremo", "Extremo - ramp de concorrencia ate quebrar por carga")]
    for c, titulo in ordem:
        if c not in leitura:
            continue
        d = leitura[c]
        ap("## %s" % titulo)
        ap("")
        ap("- Ambiente: **%s** (`%s`) | executado em %s" % (d["ambiente"], d["prefixo"], d.get("timestamp", "")))
        ap("- Config: `%s`" % json.dumps(d["config"], ensure_ascii=False))
        ap("- Operacoes de leitura: %s" % ", ".join(d.get("operacoes_disponiveis", [])))
        ap("")
        if c == "baixo":
            ap("Passagem ponta a ponta (uma de cada operacao):")
            ap("")
            ap("| Operacao | Resultado | Latencia (ms) |")
            ap("|---|---|---|")
            for s in d["smoke"]:
                ap("| %s | %s | %s |" % (s["operacao"], "OK" if s["ok"] else ("FALHA: " + str(s["erro"])), s["latencia_ms"]))
            ap("")
        if c in ("baixo", "medio", "alto"):
            r = d["resumo"]; Lm = r["latencia_ms"]
            ap("Resumo (latencias em ms das requisicoes bem-sucedidas):")
            ap("")
            ap("| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 | max |")
            ap("|---|---|---|---|---|---|---|---|---|---|---|")
            ap("| %d | %d | %.1f%% | %.1f | %s | %s | %s | %s | %s | %s | %s |" % (
                r["requisicoes"], r["sucesso"], r["taxa_erro_pct"], r["throughput_rps"],
                Lm["min"], Lm["media"], Lm["p50"], Lm["p90"], Lm["p95"], Lm["p99"], Lm["max"]))
            ap("")
            if r.get("erros"):
                ap("Erros: `%s`" % json.dumps(r["erros"], ensure_ascii=False))
                ap("")
            ap("Por operacao:")
            ap("")
            ap("| Operacao | Req | Sucesso | media (ms) | p95 (ms) |")
            ap("|---|---|---|---|---|")
            for nm, v in sorted(d["por_operacao"].items()):
                ap("| %s | %d | %d | %s | %s |" % (nm, v["requisicoes"], v["sucesso"], v["media_ms"], v["p95_ms"]))
            ap("")
        if c == "extremo":
            ap("Ramp de concorrencia (cada degrau = N threads batendo `%s` por %d s):" % (
                d["config"]["operacao"], d["config"]["duracao_por_degrau_s"]))
            ap("")
            ap("| Workers | Req | Erro | req/s | p50 (ms) | p95 (ms) | p99 (ms) | max (ms) | Erros |")
            ap("|---|---|---|---|---|---|---|---|---|")
            for g in d["degraus"]:
                Lg = g["latencia_ms"]
                ap("| %d | %d | %.1f%% | %.1f | %s | %s | %s | %s | %s |" % (
                    g["workers"], g["requisicoes"], g["taxa_erro_pct"], g["throughput_rps"],
                    Lg["p50"], Lg["p95"], Lg["p99"], Lg["max"],
                    json.dumps(g["erros"], ensure_ascii=False) if g["erros"] else "-"))
            ap("")
            pd = d.get("ponto_degradacao"); pr = d.get("ponto_ruptura")
            if pd:
                ap("- **Degradacao de latencia:** a partir de ~%d threads o p95 passou de %s ms." % (
                    pd["workers"], pd["p95_ms"]))
            if pr:
                ap("- **Ruptura por erro:** ~%d threads (erro %.1f%%, p95 %s ms); erros `%s`." % (
                    pr["workers"], pr["taxa_erro_pct"], pr["p95_ms"], json.dumps(pr["erros"], ensure_ascii=False)))
            else:
                ap("- **Ruptura por erro:** nao atingida — a plataforma nunca recusou/derrubou conexao em toda a "
                   "rampa; degradou so por latencia (enfileira e atrasa). Modo de falha seguro.")
            ap("")

    # =====================================================================
    # PARTE B - ESCRITA E2E (por nivel: baixo -> medio -> alto -> extremo)
    # =====================================================================
    import re
    tiers = [t for t in TIER_ORDEM if t in e2e] if e2e else []
    quebra = None
    if tiers:
        step_stats = {}
        for t in tiers:
            for fl in e2e[t]["detalhe_fluxos"]:
                for nome, o in fl["etapas"]:
                    st = step_stats.setdefault(nome, [0, 0])
                    st[1] += 1
                    st[0] += 1 if o else 0
        ap("---")
        ap("")
        ap("# Parte B - Carga de ESCRITA ponta a ponta (E2E)")
        ap("")
        ap("- Ambiente: `%s` | execucoes: %s" % (
            e2e[tiers[0]]["host"], ", ".join("%s em %s" % (t, e2e[t]["timestamp"].replace("T", " ")) for t in tiers)))
        ap("- Dados `[TESTE REG]` limpos ao fim de cada execucao; config global (flag + alcada) restaurada.")
        ap("")
        ap("Fluxo completo testado (cada **fluxo** = 1 usuario abrindo/negociando 2 RCs ate a OC):")
        ap("")
        ap("1. Abrir RC (flag de aprovacao do gestor + aprovador indicado) · 2. Aprovacao do gestor indicado "
           "(anti auto-aprovacao) · 3. Alcada -> gerar RFQ · 4. Setup da RFQ · 5. Convite a fornecedores (e-mail) · "
           "6. Propostas pelo portal · 7. Mapa comparativo · 8. Selecao dividida 60/40 + ajuste + desconto · "
           "9. Aprovacao por alcada de valor · 10. Notificacao vencedores/perdedores (e-mail) · 11. OC por vencedor · "
           "12. Cadeia + Onda 2.")
        ap("")
        ap("## B.1 Resultado por nivel (do mais baixo ao extremo)")
        ap("")
        ap("| Nivel | Fluxos simultaneos | Usuarios | RCs | Fluxos 100% OK | Taxa | Duracao media/fluxo (s) | p95 (s) | max (s) | Parede (s) |")
        ap("|---|---|---|---|---|---|---|---|---|---|")
        for t in tiers:
            d = e2e[t]; D = d["duracao_fluxo_s"]
            ap("| %s | %d | %d | %d | %d/%d | %.1f%% | %s | %s | %s | %s |" % (
                t, d["concorrencia"], d["usuarios"], d["rcs"], d["fluxos_ok"], d["fluxos"],
                d["taxa_sucesso_pct"], D["media"], D["p95"], D["max"], d["duracao_parede_s"]))
        ap("")
        ap("### Detalhe de cada fluxo")
        ap("")
        ap("| Nivel | Fluxo | sfx | Duracao (s) | Etapas OK | Falhas |")
        ap("|---|---|---|---|---|---|")
        for t in tiers:
            for fl in e2e[t]["detalhe_fluxos"]:
                nok = len([e for e in fl["etapas"] if e[1]])
                ap("| %s | %s | %s | %s | %d/%d | %s |" % (
                    t, fl["uid"], fl["sfx"], fl["duracao_s"], nok, len(fl["etapas"]),
                    "; ".join(fl["falhas"]) if fl["falhas"] else "-"))
        ap("")
        ap("## B.2 Sucesso por etapa (todos os fluxos de todos os niveis)")
        ap("")
        ap("| Etapa | OK / Total | Taxa |")
        ap("|---|---|---|")

        def _key(kv):
            m = re.match(r"\s*(?:O2-IAG)?(\d+)", kv[0])
            return (int(m.group(1)) if m else 999, kv[0])
        for nome, pt in sorted(step_stats.items(), key=_key):
            p, tot = pt
            ap("| %s | %d/%d | %.0f%% |" % (nome, p, tot, 100.0 * p / tot if tot else 0))
        ap("")
        ap("## B.3 Ponto de quebra por carga (escrita)")
        ap("")
        quebra = next((t for t in tiers if e2e[t]["fluxos_falhos"] > 0), None)
        if quebra:
            falhas = sorted({f for t in tiers for fl in e2e[t]["detalhe_fluxos"] for f in fl["falhas"]})
            ap("Primeiro nivel com fluxo incompleto: **%s** (%d/%d fluxos OK). Niveis seguintes: %s." % (
                quebra, e2e[quebra]["fluxos_ok"], e2e[quebra]["fluxos"],
                ", ".join("%s %d/%d" % (t, e2e[t]["fluxos_ok"], e2e[t]["fluxos"])
                          for t in tiers[tiers.index(quebra) + 1:]) or "-"))
            ap("Etapas que falharam: %s." % ", ".join("`%s`" % f for f in falhas))
            if falhas and all(("IAG31" in f or "Flag " in f) for f in falhas):
                ap("")
                ap("> **Natureza:** as falhas ocorrem **so** na etapa que liga/desliga a **config GLOBAL "
                   "compartilhada** (flag `aprovacao_gestor`) — corrida de estado global entre usuarios simultaneos. "
                   "O nucleo transacional (abrir -> aprovar -> RFQ -> propostas -> selecao -> alcada -> e-mail -> OC) "
                   "completou em 100% dos fluxos, em todos os niveis.")
        else:
            ap("Nenhum nivel quebrou: todos os fluxos completaram o ciclo inteiro em todos os niveis.")
        ap("")

    # =====================================================================
    ap("---")
    ap("")
    ap("# Conclusoes gerais")
    ap("")
    ap("- **Leitura:** a plataforma Desk.ms, para este tenant, nunca quebrou por erro sob carga de leitura "
       "(0% de recusa ate 300 leitores concorrentes no extremo); ela **degrada por latencia** (enfileira e "
       "atrasa). O baseline ja e alto (webhook `Listar` ~4-5 s; `/lista` da Table ~1 s), e o p95 passa de 20 s "
       "com poucos leitores concorrentes. Vazao de leitura e baixa (~2 req/s no alto).")
    if tiers:
        ap("- **Escrita (E2E):** o fluxo de negocio completo, incluindo e-mail e fechamento (OC), rodou de ponta a "
           "ponta com ate %d usuarios / %d RCs simultaneos. Duracao media por fluxo: %s." % (
               e2e[tiers[-1]]["usuarios"], e2e[tiers[-1]]["rcs"],
               ", ".join("%s=%ss" % (t, e2e[t]["duracao_fluxo_s"]["media"]) for t in tiers)))
        if quebra:
            ap("- **Sensibilidade a concorrencia:** a unica falha sob carga e a alteracao simultanea da **config "
               "GLOBAL** (flag `aprovacao_gestor`); as operacoes por-RC/RFQ nao quebraram em nenhum nivel.")
    ap("- **Recomendacoes:** (1) cachear/paginar leituras pesadas e preferir `/lista` direto da Table; "
       "(2) tratar escrita de config global com trava/versao (ou nao permitir edicao simultanea de toggles "
       "globais).")
    ap("- **Carga E2E v2 (2/10 usuarios em producao, 30 a 300 em homologacao, e volume de linhas por RC):** ver "
       "`RELATORIO_TESTE_CARGA_E2E_V2.md`. Resumo: 300 usuarios simultaneos completaram o fluxo (300/300) sem erro "
       "HTTP; o limite real e o numero de linhas por RC (fluxo inteiro OK ate 100 linhas; com 150 a aprovacao do "
       "gestor fica parcial e com 200 o GerarRFQ passa de 170 s).")
    ap("")
    ap("## Arquivos e como reproduzir")
    ap("")
    ap("- Harness de leitura: `nexo-carga/carga.py` | dados em `nexo-carga/resultados/`")
    ap("- Harness de escrita E2E: `nexo-carga/carga_e2e.py` | dados em `nexo-carga/resultados_e2e/`")
    ap("- Relatorios individuais: `RELATORIO_TESTE_CARGA.md` (leitura) e `RELATORIO_TESTE_CARGA_E2E.md` (escrita)")
    ap("")
    ap("```")
    ap("cd nexo-carga")
    ap("python carga.py run --env iagentics --tiers baixo,medio,alto")
    ap("python carga.py run --env hmg --tiers extremo")
    ap("python carga_e2e.py run --tiers baixo,medio,alto,extremo")
    ap("python relatorio_geral.py --out ..\\RELATORIO_CARGA_COMPLETO.md")
    ap("```")
    ap("")

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print("relatorio consolidado gravado em", out)
    print("  leitura: %s | e2e ondas: %s" % (
        ",".join(sorted(leitura)) or "nenhum",
        (",".join(t for t in TIER_ORDEM if t in e2e) if e2e else "nenhum")))


if __name__ == "__main__":
    gerar(_arg("--out", os.path.join(HERE, "..", "RELATORIO_CARGA_COMPLETO.md")))
