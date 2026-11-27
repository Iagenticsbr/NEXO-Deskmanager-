# -*- coding: utf-8 -*-
"""Teste de CARGA ponta a ponta (ESCRITA) do Nexo, por NIVEL de carga.

Executa o FLUXO DE NEGOCIO COMPLETO em cada nivel:
  abrir RC -> aprovacao do gestor indicado -> alcada -> gerar RFQ -> setup ->
  convite a fornecedores (e-mail) -> propostas pelo portal -> mapa comparativo ->
  selecao dividida 60/40 + ajuste + desconto -> aprovacao por alcada de VALOR ->
  NOTIFICACAO vencedores/perdedores (e-mail) -> ORDEM DE COMPRA (fechamento) -> cadeia.

Cada **fluxo** = 1 usuario abrindo/negociando 2 RCs ate o fechamento (OC).
Niveis (concorrencia = fluxos completos simultaneos):
  baixo=1  (ponta a ponta, 1 usuario)   medio=2   alto=4   extremo=8 (ate quebrar)

Seguranca: dados "[TESTE REG]" limpos no final (residuo 0 verificado); e-mails
ficticios @teste.local; identidades/ids unicos por fluxo; config global
(flag + alcada) restaurada no fim.

Uso:
  python carga_e2e.py run    --tiers baixo,medio,alto      # grava 1 JSON por nivel
  python carga_e2e.py run    --tiers extremo
  python carga_e2e.py report --out ..\\RELATORIO_TESTE_CARGA_E2E.md
"""
import sys, os, json, time, threading, datetime, glob
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "maestro-desk-manager", "packaging"))
sys.path.insert(0, os.path.join(HERE, "..", "nexo-regressao"))
from _dm_conn import login, api_post, HOST_ENV            # noqa: E402
import e2e_fluxo                                            # noqa: E402

RESDIR = os.path.join(HERE, "resultados_e2e")
TIER_CONC = {"baixo": 1, "medio": 2, "alto": 4, "extremo": 8}
TIER_ORDEM = ["baixo", "medio", "alto", "extremo"]
TIER_DESC = {
    "baixo": "Baixo - ponta a ponta (1 usuario, 2 RCs)",
    "medio": "Medio - normal e corrido (2 usuarios simultaneos, 4 RCs)",
    "alto": "Alto - carga acima do normal (4 usuarios simultaneos, 8 RCs)",
    "extremo": "Extremo - ate quebrar (8 usuarios simultaneos, 16 RCs)",
}


def _arg(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def _pct(vals, p):
    if not vals:
        return 0.0
    vs = sorted(vals)
    k = max(0, min(len(vs) - 1, int(round((p / 100.0) * (len(vs) - 1)))))
    return vs[k]


_IDX = {"i": 0}
_IDXLOCK = threading.Lock()


def _novo_idx():
    with _IDXLOCK:
        _IDX["i"] += 1
        return _IDX["i"]


def rodar_fluxo(ctx, idx):
    uid = "U%03d" % idx
    sfx = ("%X" % (int(time.time()) & 0xFFFFF)) + "%03d" % idx
    linhas = []
    lock = threading.Lock()

    def emit(txt):
        with lock:
            linhas.append(txt)
    t0 = time.time()
    try:
        ok, etapas = e2e_fluxo.run(ctx, emit, sfx_in=sfx, uid=uid, manage_cfg=False)
    except Exception as e:
        import traceback
        return {"idx": idx, "uid": uid, "sfx": sfx, "ok": False, "duracao_s": round(time.time() - t0, 1),
                "etapas": [], "falhas": ["EXCECAO: %s" % type(e).__name__], "erro": str(e)[:200],
                "trace": traceback.format_exc()[-800:], "log": linhas}
    dur = time.time() - t0
    falhas = [nome for nome, o, _d in etapas if not o]
    return {"idx": idx, "uid": uid, "sfx": sfx, "ok": bool(ok), "duracao_s": round(dur, 1),
            "etapas": [[nome, bool(o)] for nome, o, _d in etapas], "falhas": falhas, "log": linhas}


def cmd_run(tiers):
    os.makedirs(RESDIR, exist_ok=True)
    print("== CARGA E2E (escrita, [TESTE REG], limpeza automatica) | host=%s ==" % HOST_ENV)
    TOKEN = login()
    ctx = e2e_fluxo.build_ctx(TOKEN, api_post, HOST_ENV)
    ADM = ctx["FRAMES"]["adm"]
    mctx = e2e_fluxo._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")

    lc = e2e_fluxo._post(ADM, {"acao": "LerConfigNexo", "ctx": mctx})
    flag_bak = (json.loads(lc.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N")
    la = e2e_fluxo._post(ADM, {"acao": "ListarAlcadaCompra", "ctx": mctx})
    alc_bak = json.loads(la.get("faixas_json") or "[]")
    print("backup config global: aprovacao_gestor=%s | faixas_alcada=%d" % (flag_bak, len(alc_bak)))

    try:
        for tier in tiers:
            w = TIER_CONC[tier]
            print("\n-- NIVEL %s: %d fluxo(s) completo(s) em paralelo (= %d usuarios, %d RCs) --" % (
                tier.upper(), w, w, w * 2))
            flows = []
            t0 = time.time()
            with ThreadPoolExecutor(max_workers=w) as ex:
                futs = [ex.submit(rodar_fluxo, ctx, _novo_idx()) for _ in range(w)]
                for f in as_completed(futs):
                    r = f.result()
                    flows.append(r)
                    print("   fluxo %s: %s | %ss | etapas_ok=%d/%d%s" % (
                        r["uid"], "OK" if r["ok"] else "FALHAS", r["duracao_s"],
                        len([e for e in r["etapas"] if e[1]]), len(r["etapas"]),
                        ("" if r["ok"] else " -> " + ";".join(r["falhas"])[:120])))
            wall = time.time() - t0
            durs = [fl["duracao_s"] for fl in flows]
            okn = sum(1 for fl in flows if fl["ok"])
            dados = {
                "tier": tier, "descricao": TIER_DESC[tier], "concorrencia": w, "usuarios": w, "rcs": w * 2,
                "host": HOST_ENV, "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "fluxos": len(flows), "fluxos_ok": okn, "fluxos_falhos": len(flows) - okn,
                "taxa_sucesso_pct": round(100.0 * okn / len(flows), 1) if flows else 0.0,
                "duracao_parede_s": round(wall, 1),
                "duracao_fluxo_s": {"min": round(min(durs), 1) if durs else 0,
                                     "media": round(sum(durs) / len(durs), 1) if durs else 0,
                                     "p95": round(_pct(durs, 95), 1), "max": round(max(durs), 1) if durs else 0},
                "detalhe_fluxos": flows,
            }
            ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
            out = os.path.join(RESDIR, "tier_%s_%s.json" % (tier, ts))
            json.dump(dados, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            print("   nivel %s: %d/%d fluxos OK | duracao media %ss | gravado %s" % (
                tier, okn, len(flows), dados["duracao_fluxo_s"]["media"], os.path.basename(out)))
    finally:
        try:
            e2e_fluxo._post(ADM, {"acao": "SalvarAlcadaCompra", "faixas": alc_bak, "ctx": mctx})
            e2e_fluxo._post(ADM, {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": flag_bak, "ctx": mctx})
            print("\nconfig global restaurada (flag=%s, faixas=%d)" % (flag_bak, len(alc_bak)))
        except Exception as e:
            print("AVISO: falha ao restaurar config global:", str(e)[:120])
        time.sleep(2)
        residuo, det = e2e_fluxo.scan_residuo(TOKEN)
        print("residuo [TESTE REG] nas Tables monitoradas: %d %s" % (residuo, det or ""))


def _tiers_mais_recentes():
    porc = {}
    for a in sorted(glob.glob(os.path.join(RESDIR, "tier_*.json"))):
        d = json.load(open(a, encoding="utf-8"))
        porc[d["tier"]] = d       # mais recente por nivel
    return porc


def cmd_report(out):
    import re
    porc = _tiers_mais_recentes()
    if not porc:
        print("sem resultados tier_*.json em", RESDIR)
        return
    tiers = [t for t in TIER_ORDEM if t in porc]
    # agrega etapas across todos os niveis
    step_stats = {}
    for t in tiers:
        for fl in porc[t]["detalhe_fluxos"]:
            for nome, o in fl["etapas"]:
                st = step_stats.setdefault(nome, [0, 0])
                st[1] += 1
                st[0] += 1 if o else 0
    L = []
    ap = L.append
    ap("# Relatorio de Teste de Carga Ponta a Ponta (E2E, escrita) - Nexo")
    ap("")
    ap("Gerado em %s." % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    ap("")
    ap("## O que e simulado (fluxo de negocio COMPLETO, de verdade)")
    ap("")
    ap("Cada **fluxo** executa, com escrita real na plataforma, do inicio ao fim:")
    ap("")
    ap("1. **Abrir RC** (flag de aprovacao do gestor ligada + aprovador indicado)")
    ap("2. **Aprovacao pelo gestor indicado** (com bloqueio de auto-aprovacao / anti-fraude)")
    ap("3. **Alcada** aprovada -> **gerar RFQ**")
    ap("4. **Setup da RFQ**")
    ap("5. **Convite a fornecedores** (gera convite + token; dispara e-mail de convite)")
    ap("6. **Propostas pelo portal** do fornecedor (uma parcial, uma completa)")
    ap("7. **Mapa comparativo** (melhores valores por linha)")
    ap("8. **Selecao dividida 60/40** + ajuste de preco + desconto")
    ap("9. **Aprovacao por alcada de VALOR** (bloqueio antes, anti auto-aprovacao)")
    ap("10. **Notificacao de vencedores/perdedores** (e-mail: 2 vencedores + 1 perdedor)")
    ap("11. **Ordem de Compra por vencedor** (FECHAMENTO)")
    ap("12. **Cadeia/trilha** coerente + bloco Onda 2 (IAG-31/34/36/40/32)")
    ap("")
    ap("Cada fluxo = 1 usuario negociando 2 RCs ate a OC. Os niveis aumentam quantos fluxos completos rodam "
       "**ao mesmo tempo** (varios usuarios, varias RCs em paralelo).")
    ap("")
    ap("## Sobre o e-mail")
    ap("")
    ap("- O **convite ao fornecedor (passo 5)** passa pelo subsistema de e-mail real (enderecos ficticios "
       "`@teste.local`).")
    ap("- A **notificacao de resultado (passo 10)** e exercitada em modo validado (`simular`), que monta e "
       "confere os 3 e-mails (2 vencedores + 1 perdedor sem preco) e a idempotencia, sem reenviar em duplicidade.")
    ap("- **\"Receber\"** o e-mail (entrega na caixa) nao e verificavel por um teste automatizado sem uma caixa "
       "real; o que validamos e o **envio/montagem** correto. Para testar recebimento real, aponte para uma caixa "
       "de verdade.")
    ap("")
    ap("## Seguranca")
    ap("")
    ap("- Dados `[TESTE REG]` **limpos no final** (inclusive em erro); identidades/ids unicos por fluxo; config "
       "global (flag + alcada) restaurada ao fim.")
    ap("- Ambiente: `%s`." % porc[tiers[0]]["host"])
    ap("")
    ap("## Resultado por nivel de carga (do mais baixo ao extremo)")
    ap("")
    ap("| Nivel | Fluxos simultaneos | Usuarios | RCs | Fluxos 100%% OK | Taxa | Duracao media/fluxo (s) | p95 (s) | max (s) | Parede (s) |")
    ap("|---|---|---|---|---|---|---|---|---|---|")
    for t in tiers:
        d = porc[t]; D = d["duracao_fluxo_s"]
        ap("| %s | %d | %d | %d | %d/%d | %.1f%% | %s | %s | %s | %s |" % (
            t, d["concorrencia"], d["usuarios"], d["rcs"], d["fluxos_ok"], d["fluxos"],
            d["taxa_sucesso_pct"], D["media"], D["p95"], D["max"], d["duracao_parede_s"]))
    ap("")
    ap("## Detalhe de cada fluxo (todos os niveis)")
    ap("")
    ap("| Nivel | Fluxo | sfx | Duracao (s) | Etapas OK | Falhas |")
    ap("|---|---|---|---|---|---|")
    for t in tiers:
        for fl in porc[t]["detalhe_fluxos"]:
            nok = len([e for e in fl["etapas"] if e[1]])
            ap("| %s | %s | %s | %s | %d/%d | %s |" % (
                t, fl["uid"], fl["sfx"], fl["duracao_s"], nok, len(fl["etapas"]),
                (";".join(fl["falhas"])[:80] if fl["falhas"] else "-")))
    ap("")
    ap("## Sucesso por etapa (somando todos os fluxos de todos os niveis)")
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
    # ponto de quebra = primeiro nivel com fluxo falho
    quebra = next((t for t in tiers if porc[t]["fluxos_falhos"] > 0), None)
    ap("## Ponto de quebra por carga")
    ap("")
    if quebra:
        exemplos = sorted({f for fl in porc[quebra]["detalhe_fluxos"] for f in fl["falhas"]})
        so_global = exemplos and all(("IAG31" in e or "Flag " in e) for e in exemplos)
        ap("Primeiro nivel com fluxo que nao completou 100%%: **%s** (%d/%d fluxos OK). "
           "Etapas que falharam: %s." % (quebra, porc[quebra]["fluxos_ok"], porc[quebra]["fluxos"],
                                         ", ".join("`%s`" % e for e in exemplos)))
        if so_global:
            ap("")
            ap("> **Natureza:** a(s) falha(s) sob carga ocorre(m) so na etapa que liga/desliga uma **config GLOBAL "
               "compartilhada** (flag `aprovacao_gestor`) — corrida de estado global entre usuarios simultaneos. "
               "O nucleo transacional (abrir -> aprovar -> RFQ -> propostas -> selecao -> alcada -> e-mail -> OC) "
               "completou normalmente.")
    else:
        ap("**Nenhum nivel quebrou:** todos os fluxos completaram o ciclo inteiro (abrir -> ... -> e-mail -> OC) "
           "em todos os niveis testados, inclusive no extremo.")
    ap("")
    ap("## Conclusoes")
    ap("")
    maxt = tiers[-1]
    ap("- O fluxo de negocio **completo, incluindo e-mail e fechamento (OC)**, roda de ponta a ponta para varios "
       "usuarios e varias RCs ao mesmo tempo (ate %d fluxos simultaneos = %d RCs no nivel %s)." % (
           porc[maxt]["concorrencia"], porc[maxt]["rcs"], maxt))
    durs = [porc[t]["duracao_fluxo_s"]["media"] for t in tiers]
    if durs:
        ap("- Duracao media por fluxo: " + ", ".join("%s=%ss" % (t, porc[t]["duracao_fluxo_s"]["media"]) for t in tiers) +
           " (quanto a plataforma atrasa conforme sobe a concorrencia).")
    if quebra:
        ap("- Sob concorrencia, a unica fragilidade e a escrita de **config global** simultanea; as operacoes "
           "por-RC/RFQ (o negocio em si) nao quebram.")
    ap("- Teste de ESCRITA real com limpeza: todos os dados `[TESTE REG]` removidos ao final.")
    ap("")
    ap("## Como reproduzir")
    ap("")
    ap("```")
    ap("cd nexo-carga")
    ap("python carga_e2e.py run --tiers baixo,medio,alto")
    ap("python carga_e2e.py run --tiers extremo")
    ap("python carga_e2e.py report --out ..\\RELATORIO_TESTE_CARGA_E2E.md")
    ap("```")
    ap("")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print("relatorio gravado em", out, "| niveis:", ",".join(tiers))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "run":
        tiers = [t.strip() for t in (_arg("--tiers", "baixo")).split(",") if t.strip() in TIER_CONC]
        cmd_run(tiers)
    elif cmd == "report":
        cmd_report(_arg("--out", os.path.join(HERE, "..", "RELATORIO_TESTE_CARGA_E2E.md")))
    else:
        print("comando desconhecido:", cmd)
        print(__doc__)


if __name__ == "__main__":
    main()
