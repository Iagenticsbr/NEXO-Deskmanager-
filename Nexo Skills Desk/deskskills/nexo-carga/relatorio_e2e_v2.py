# -*- coding: utf-8 -*-
"""Relatorio da carga E2E v2 (resultados_e2e_v2/*.json): niveis por usuarios, volume de linhas, gargalos."""
import os, json, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
RESDIR = os.path.join(HERE, "resultados_e2e_v2")
TIER_ORDEM = ["leve", "medio", "alto", "extremo"]
AMB = {"prod": "producao (iagentics)", "hmg": "homologacao (iagenticshmg)"}


def carregar():
    tiers, linhas = {}, {}
    for a in sorted(glob.glob(os.path.join(RESDIR, "*.json"))):
        d = json.load(open(a, encoding="utf-8"))
        if d.get("tipo") == "tier":
            tiers[d["tier"]] = d
        elif d.get("tipo") == "linhas":
            # mescla execucoes de volume (ponto mais recente vence por N de linhas)
            cur = linhas.setdefault(d["env"], {"env": d["env"], "host": d["host"], "pontos_por_n": {}})
            for o in d["pontos"]:
                cur["pontos_por_n"][o["linhas_por_rc"]] = o
    for d in linhas.values():
        d["pontos"] = [d["pontos_por_n"][n] for n in sorted(d["pontos_por_n"])]
    return tiers, linhas


def _ondas(tiers):
    for t in TIER_ORDEM:
        if t in tiers:
            for o in tiers[t]["ondas"]:
                yield t, tiers[t], o


def _curto(nome, n=60):
    return nome if len(nome) <= n else nome[:n - 1] + "…"


def _resumo_executivo(ap, tiers, linhas):
    ap("## Resumo executivo")
    ap("")
    for t, d, o in _ondas(tiers):
        ap("- **%s, %d usuarios (%s):** %d/%d fluxos completos ate a OC, tempo medio por fluxo %s s (p95 %s s), "
           "%.2f%% de erro HTTP em %d chamadas." % (
               t, o["usuarios"], d["env"], o["fluxos_nucleo_ok"], o["fluxos"], o["duracao_fluxo_s"]["media"],
               o["duracao_fluxo_s"]["p95"], o["http"]["taxa_erro_pct"], o["http"]["chamadas"]))
    for env, d in linhas.items():
        pts = d["pontos"]
        okmax = max([o["linhas_por_rc"] for o in pts if o["fluxos_nucleo_ok"]] or [0])
        falhou = [o["linhas_por_rc"] for o in pts if not o["fluxos_nucleo_ok"]]
        ap("- **Linhas por RC (%s, 1 usuario):** fluxo inteiro OK ate **%d linhas**%s. O tempo cresce quase linear "
           "com o numero de linhas (%s)." % (
               env, okmax, (" ; falhou com %s linhas" % "/".join(str(x) for x in falhou)) if falhou else "",
               ", ".join("%d linhas = %.0f s" % (o["linhas_por_rc"], o["duracao_fluxo_s"]["max"]) for o in pts)))
    ap("")
    ap("Principais gargalos e riscos (detalhe nas secoes 2, 3 e 5):")
    ap("")
    ap("1. **Volume de linhas e o limite real, nao a quantidade de usuarios.** `GerarRFQ` (8195) leva ~1,4 s por "
       "linha (100 linhas = ~140 s, 150 linhas = ~211 s numa unica chamada). Com 200 linhas a chamada passou do "
       "timeout de 170 s do cliente (a tela do comprador ficaria esperando mais de 3 min). `AprovarRCIndicada` "
       "(8784) atualiza a RC "
       "linha a linha (PUT por linha, timeout 30 s cada): com 150 linhas levou 70 s e **deixou parte das linhas em "
       "'Aguardando Aprovador Indicado'** (aprovacao parcial, sem erro na resposta). Correcao sugerida: processar "
       "em lote/assincrono e validar que todas as linhas mudaram antes de responder ok.")
    ap("2. **Concorrencia de usuarios aguenta bem.** Na homologacao, de 30 a 300 usuarios simultaneos o tempo "
       "mediano por fluxo subiu so ~10% e nao houve erro HTTP (a vazao subiu linear ate ~113 req/s). A unica "
       "falha foi 1 `504 GATEWAY_TIMEOUT` isolado no nivel alto (1 de 3.061 chamadas). Ressalva: a homologacao "
       "nao e a mesma infraestrutura da producao, e alto/extremo rodaram sem SMTP real; o resultado indica que o "
       "desenho do fluxo escala, mas a producao precisa ser confirmada com uma rampa curta em horario de baixo uso.")
    ap("3. **Etapas mais lentas por fluxo** (independem de carga): aprovacao por alcada de valor (~22-30 s; sao "
       "~11 chamadas sequenciais), convite real com e-mail (~25-38 s para 3 fornecedores; cada convite faz "
       "provisionamento + 2 SMTP e o 8451 le a Table 25 inteira sem filtro), `MapaMatriz` (~7-10 s por chamada).")
    ap("4. **Picos de latencia** (p95 15-23 s) aparecem em `SolicitarAjustePreco`, `enviar_proposta`, "
       "`MapaMatriz` e `listar_aprovadores` em algumas ondas: sao filas momentaneas, nao viram erro.")
    ap("")


def gerar(out):
    tiers, linhas = carregar()
    L = []
    ap = L.append
    ap("# Teste de Carga E2E v2 - Nexo (usuarios simultaneos, volume de linhas e gargalos)")
    ap("")
    ap("Gerado em %s." % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    ap("")
    _resumo_executivo(ap, tiers, linhas)
    ap("")
    ap("## Como foi testado")
    ap("")
    ap("Cada **usuario** executa o fluxo de negocio inteiro, com escrita real: abre 1 RC com N linhas, o gestor "
       "indicado aprova, alcada aprova, gera RFQ, setup, convida 3 fornecedores, 2 fornecedores respondem pelo portal, "
       "mapa comparativo, selecao dividida 60/40 com ajuste e desconto, aprovacao por alcada de valor, notificacao "
       "de vencedores/perdedores, OC por vencedor, cadeia de aprovacao e os testes da Onda 2 (reprova com motivo, "
       "edicao congelada). Os usuarios chegam espalhados em ate 60 s, e cada etapa e cada chamada HTTP sao cronometradas.")
    ap("")
    ap("- **Niveis:** leve = 2 usuarios, medio = 10 (producao); alto = 30, extremo = rampa 30 -> 60 -> 100 -> 200 -> 300 "
       "(homologacao), com parada automatica se mais de 10% dos fluxos falharem ou o tempo mediano passar de 5x o "
       "da primeira onda.")
    ap("- **Config global** (flag `aprovacao_gestor` e faixas de alcada) gravada 1x por nivel e restaurada no fim; o "
       "liga/desliga da flag (IAG-31) e testado 1x por nivel, fora dos fluxos, para nao gerar corrida artificial.")
    ap("- **E-mail:** leve/medio/volume de linhas usam o convite real (8451, SMTP para `@teste.local`); alto/extremo "
       "gravam o convite com o mesmo formato do 8451, sem SMTP (evita centenas de e-mails devolvidos). A notificacao "
       "de resultado roda em modo validado (`simular`) em todos.")
    ap("- **Limpeza:** cada fluxo apaga seus dados `[TESTE REG]`; varredura por execucao e checagem de residuo no fim.")
    ap("")

    # ---------------- resumo por nivel
    if tiers:
        ap("## 1. Resultado por nivel de usuarios simultaneos")
        ap("")
        ap("| Nivel | Ambiente | Usuarios | Fluxos 100% | Nucleo OK | Fluxo media (s) | p95 (s) | max (s) | Parede (s) | Fluxos/min | Req HTTP | Erro HTTP | Req/s |")
        ap("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for t, d, o in _ondas(tiers):
            D = o["duracao_fluxo_s"]; H = o["http"]
            ap("| %s | %s | %d | %d/%d | %d/%d | %s | %s | %s | %s | %s | %d | %.2f%% | %s |" % (
                t, d["env"], o["usuarios"], o["fluxos_ok"], o["fluxos"], o["fluxos_nucleo_ok"], o["fluxos"],
                D["media"], D["p95"], D["max"], o["duracao_parede_s"], o["vazao_fluxos_por_min"],
                H["chamadas"], H["taxa_erro_pct"], H["req_por_s"]))
        ap("")
        ap("Nucleo = etapas 1 a 12 (da RC ate a OC e cadeia). Fluxo 100% = nucleo + Onda 2.")
        ap("")
        for t in TIER_ORDEM:
            if t in tiers:
                d = tiers[t]
                extra = []
                if d.get("iag31"):
                    extra.append("IAG-31 (liga/desliga flag): %s" % ("OK" if d["iag31"][0] else "FALHA " + d["iag31"][1]))
                if d.get("parada_automatica"):
                    p = d["parada_automatica"]
                    extra.append("**parada automatica em %d usuarios** (falha nucleo %s%%, lentidao %sx%s)" % (
                        p["usuarios"], p["falha_nucleo_pct"], p["lentidao_x"], ", deadline" if p.get("abortou") else ""))
                if extra:
                    ap("- %s: %s." % (t, "; ".join(extra)))
        ap("")

        # ---------------- gargalo por etapa
        ap("## 2. Onde esta o gargalo: tempo medio por etapa (s), por nivel")
        ap("")
        ondas = list(_ondas(tiers))
        nomes = []
        for _, _, o in ondas:
            for k in o["etapas"]:
                if k not in nomes:
                    nomes.append(k)
        ap("| Etapa | " + " | ".join("%s %du" % (t, o["usuarios"]) for t, _, o in ondas) + " |")
        ap("|---|" + "---|" * len(ondas))
        for k in nomes:
            cel = []
            for _, _, o in ondas:
                e = o["etapas"].get(k)
                cel.append("-" if not e else ("%s%s" % (e["dur_s"]["media"], "" if e["ok"] == e["total"] else " (%d/%d ok)" % (e["ok"], e["total"]))))
            ap("| %s | %s |" % (_curto(k, 70), " | ".join(cel)))
        ap("")
        # fator de crescimento
        if len(ondas) >= 2:
            o0, oN = ondas[0][2], ondas[-1][2]
            cres = []
            for k in nomes:
                a, b = o0["etapas"].get(k), oN["etapas"].get(k)
                if a and b and a["dur_s"]["media"] > 0:
                    cres.append((b["dur_s"]["media"] / a["dur_s"]["media"], b["dur_s"]["media"], k))
            cres.sort(reverse=True)
            ap("Etapas que **mais pioram** com a carga (%d -> %d usuarios):" % (o0["usuarios"], oN["usuarios"]))
            ap("")
            for x, b, k in cres[:5]:
                ap("- %s: %.1fx (chega a %.1f s em media)" % (_curto(k, 90), x, b))
            ap("")

        # ---------------- endpoints
        ap("## 3. Endpoints mais lentos (acoes de webhook e Tables) no nivel mais alto executado")
        ap("")
        t, d, o = ondas[-1]
        ap("Nivel %s, %d usuarios (%s):" % (t, o["usuarios"], AMB.get(d["env"], d["env"])))
        ap("")
        ap("| Endpoint | Chamadas | Erros | media (ms) | p50 | p95 | max |")
        ap("|---|---|---|---|---|---|---|")
        eps = sorted(o["endpoints"].items(), key=lambda kv: -kv[1]["ms"]["p95"])
        for k, v in eps[:15]:
            M = v["ms"]
            ap("| %s | %d | %d%s | %s | %s | %s | %s |" % (k, v["n"], v["n"] - v["ok"],
                                                       (" " + json.dumps(v["erros"])) if v["erros"] else "",
                                                       M["media"], M["p50"], M["p95"], M["max"]))
        ap("")
        # comparacao p95 por endpoint entre primeira e ultima onda
        if len(ondas) >= 2:
            o0 = ondas[0][2]
            ap("Comparacao do p95 (ms) dos 8 endpoints mais lentos: %s %du vs %s %du" % (
                ondas[0][0], o0["usuarios"], t, o["usuarios"]))
            ap("")
            ap("| Endpoint | p95 %du | p95 %du | fator |" % (o0["usuarios"], o["usuarios"]))
            ap("|---|---|---|---|")
            for k, v in eps[:8]:
                a = o0["endpoints"].get(k, {}).get("ms", {}).get("p95", 0)
                ap("| %s | %s | %s | %s |" % (k, a, v["ms"]["p95"], ("%.1fx" % (v["ms"]["p95"] / a)) if a else "-"))
            ap("")

        # ---------------- falhas
        fal = {}
        for t, d, o in ondas:
            for fl in o["detalhe_fluxos"]:
                for f in fl["falhas"]:
                    key = f.split(" (")[0]
                    fal.setdefault(key, {}).setdefault("%s %du" % (t, o["usuarios"]), []).append(f)
        ap("## 4. Falhas observadas")
        ap("")
        if not fal:
            ap("Nenhuma falha de etapa em nenhum nivel.")
        else:
            ap("| Etapa | Onde (nivel: qtd) | Exemplo do detalhe |")
            ap("|---|---|---|")
            for k, por in fal.items():
                ex = next(iter(por.values()))[0]
                ap("| %s | %s | %s |" % (_curto(k, 60), ", ".join("%s: %d" % (n, len(v)) for n, v in por.items()),
                                         _curto(ex.replace("|", "/"), 120)))
        ap("")

    # ---------------- volume de linhas
    if linhas:
        ap("## 5. Quantas linhas cabem numa RC (1 usuario, fluxo completo)")
        ap("")
        for env, d in linhas.items():
            ap("Ambiente: %s (%s)." % (AMB.get(env, env), d["host"]))
            ap("")
            pts = d["pontos"]
            ap("| Linhas/RC | Fluxo OK | Nucleo OK | Duracao (s) | Req HTTP | Erros HTTP | Etapa mais lenta |")
            ap("|---|---|---|---|---|---|---|")
            for o in pts:
                fl = o["detalhe_fluxos"][0] if o["detalhe_fluxos"] else {}
                top = max(o["etapas"].items(), key=lambda kv: kv[1]["dur_s"]["media"]) if o["etapas"] else ("-", {"dur_s": {"media": 0}})
                ap("| %d | %s | %s | %s | %d | %d | %s (%s s) |" % (
                    o["linhas_por_rc"], "sim" if o["fluxos_ok"] else "nao", "sim" if o["fluxos_nucleo_ok"] else "nao",
                    o["duracao_fluxo_s"]["max"], o["http"]["chamadas"], o["http"]["erros"],
                    _curto(top[0], 50), top[1]["dur_s"]["media"]))
            ap("")
            nomes = []
            for o in pts:
                for k in o["etapas"]:
                    if k not in nomes:
                        nomes.append(k)
            ap("Tempo por etapa (s) conforme cresce o numero de linhas:")
            ap("")
            ap("| Etapa | " + " | ".join("%d linhas" % o["linhas_por_rc"] for o in pts) + " |")
            ap("|---|" + "---|" * len(pts))
            for k in nomes:
                cel = []
                for o in pts:
                    e = o["etapas"].get(k)
                    cel.append("-" if not e else ("%s%s" % (e["dur_s"]["media"], "" if e["ok"] == e["total"] else " FALHA")))
                ap("| %s | %s |" % (_curto(k, 70), " | ".join(cel)))
            subs = []
            for o in pts:
                for k in o["sub"]:
                    if k not in subs:
                        subs.append(k)
            for k in subs:
                ap("| _sub: %s_ | %s |" % (k, " | ".join(str(o["sub"].get(k, {}).get("media", "-")) for o in pts)))
            ap("")
            falhos = [(o["linhas_por_rc"], o["detalhe_fluxos"][0]["falhas"]) for o in pts if o["detalhe_fluxos"] and not o["fluxos_ok"]]
            if falhos:
                ap("Falhas com volume:")
                ap("")
                for n, f in falhos:
                    ap("- %d linhas: %s" % (n, "; ".join(_curto(x.replace("|", "/"), 140) for x in f)))
                ap("")
            okmax = max([o["linhas_por_rc"] for o in pts if o["fluxos_nucleo_ok"]] or [0])
            ap("**Maior RC que completou o fluxo inteiro ate a OC: %d linhas.**" % okmax)
            ap("")

    ap("## Como reproduzir")
    ap("")
    ap("```")
    ap("cd nexo-carga")
    ap("python carga_e2e_v2.py linhas --env prod --ns 2,10,50,100,200,500")
    ap("python carga_e2e_v2.py run --env prod --tiers leve,medio")
    ap("python carga_e2e_v2.py run --env hmg --tiers alto,extremo")
    ap("python carga_e2e_v2.py report --out ..\\RELATORIO_TESTE_CARGA_E2E_V2.md")
    ap("```")
    ap("")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print("relatorio gravado em", out, "| niveis:", ",".join(t for t in TIER_ORDEM if t in tiers) or "-",
          "| linhas:", ",".join(linhas) or "-")
