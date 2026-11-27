# -*- coding: utf-8 -*-
"""Carga E2E v2 (ESCRITA, fluxo de negocio completo) - niveis por USUARIOS SIMULTANEOS + volume de linhas.

Niveis (fluxos completos simultaneos; 1 fluxo = 1 usuario levando 1 RC de N linhas ate a OC):
  leve=2  medio=10  alto=30  extremo=rampa 30/60/100/200/300 (parada automatica)

Recomendado/acordado: leve e medio em PRODUCAO (iagentics); alto e extremo em HOMOLOGACAO (iagenticshmg).

Mede: sucesso por etapa, DURACAO POR ETAPA (gargalo), latencia por endpoint (webhook/acao e Tables), erros
HTTP/timeout. A config global (flag aprovacao_gestor + faixas de alcada) e gravada 1x por nivel e restaurada
no fim; IAG-31 (liga/desliga) e checado 1x por nivel. Dados "[TESTE REG]" limpos por fluxo + varredura final.

Uso:
  python carga_e2e_v2.py smoke   --env prod|hmg [--linhas 2] [--email real|sim]
  python carga_e2e_v2.py linhas  --env prod --ns 2,10,50,100,200,500
  python carga_e2e_v2.py run     --env prod --tiers leve,medio
  python carga_e2e_v2.py run     --env hmg  --tiers alto,extremo --email sim
  python carga_e2e_v2.py report  --out ..\\RELATORIO_TESTE_CARGA_E2E_V2.md
"""
import sys, os, json, time, threading, datetime, glob, random
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carga                     # noqa: E402  (login por ambiente: carga.Amb)
import fluxo_carga as FC         # noqa: E402

RESDIR = os.path.join(HERE, "resultados_e2e_v2")
TIER_ORDEM = ["leve", "medio", "alto", "extremo"]
TIER_CONC = {"leve": [2], "medio": [10], "alto": [30], "extremo": [30, 60, 100, 200, 300]}
AMB_NOME = {"prod": "iagentics", "hmg": "hmg"}
WAVE_DEADLINE_S = 3600          # teto por onda (aborta fluxos e limpa)
STOP_FALHA_PCT = 10.0           # extremo: para a rampa se >10% dos fluxos falharem o nucleo
STOP_LENTIDAO_X = 5.0           # ... ou se a mediana/fluxo passar de 5x a da 1a onda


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
    return vs[max(0, min(len(vs) - 1, int(round((p / 100.0) * (len(vs) - 1)))))]


def _stats(vals):
    if not vals:
        return {"n": 0, "min": 0, "media": 0, "p50": 0, "p95": 0, "max": 0}
    return {"n": len(vals), "min": round(min(vals), 1), "media": round(sum(vals) / len(vals), 1),
            "p50": round(_pct(vals, 50), 1), "p95": round(_pct(vals, 95), 1), "max": round(max(vals), 1)}


# -------------------------------------------------------------- conexao
class Conn:
    def __init__(self, env):
        self.env = env
        self.amb = carga.Amb(AMB_NOME[env])        # faz login (testa .env candidatos)
        self.ctx = FC.build_ctx(self.amb.tok, self._maestro, env)

    def _maestro(self, ch):
        raw = self.amb.api_post("/Maestro", {"Chave": str(ch)}, extra={"Origem": "Construtor", "App": "Ticket"},
                                host=self.amb.host, timeout=90)
        return json.loads(raw)["TMaestro"]

    @property
    def host(self):
        return self.amb.host


def _cfg_backup(ctx):
    mctx = FC._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
    lc = FC._post(ctx["ADM"], {"acao": "LerConfigNexo", "ctx": mctx})
    flag = (json.loads(lc.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N")
    la = FC._post(ctx["ADM"], {"acao": "ListarAlcadaCompra", "ctx": mctx})
    return flag, json.loads(la.get("faixas_json") or "[]")


def _cfg_preparar(ctx):
    mctx = FC._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
    r = FC._post(ctx["ADM"], {"acao": "SalvarAlcadaCompra", "faixas": FC.FAIXAS_CARGA, "ctx": mctx})
    assert r.get("ok") == "S", "falha ao gravar faixas de alcada de carga: %s" % r.get("erro")
    return FC.checar_flag_iag31(ctx)          # deixa a flag LIGADA


def _cfg_restaurar(ctx, flag, faixas):
    mctx = FC._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
    for _ in range(3):
        try:
            FC._post(ctx["ADM"], {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": mctx})
            FC._post(ctx["ADM"], {"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": flag, "ctx": mctx})
            fl2, fx2 = _cfg_backup(ctx)
            if fl2 == flag and len(fx2) == len(faixas):
                return True
        except Exception:
            time.sleep(5)
    return False


# -------------------------------------------------------------- onda
def _um_fluxo(ctx, tag, idx, n_linhas, email, mia, atraso):
    time.sleep(atraso)
    uid = "U%04d" % idx
    sfx = "%s%04d" % (tag, idx)
    log = []
    t0 = time.time()
    try:
        r = FC.run(ctx, log.append, sfx, uid, n_linhas=n_linhas, email=email, mia=mia)
    except Exception as e:
        r = {"ok": False, "nucleo_ok": False, "etapas": [["EXCECAO harness", False, str(e)[:160], 0]], "sub": {}, "calls": []}
    r.update({"idx": idx, "uid": uid, "sfx": sfx, "duracao_s": round(time.time() - t0, 1), "inicio_rel_s": round(atraso, 1),
              "falhas": [e[0] + (" (" + e[2][:90] + ")" if e[2] else "") for e in r["etapas"] if not e[1]]})
    return r


def rodar_onda(conn, w, n_linhas, email, mia, rotulo):
    ctx = conn.ctx
    ctx["ABORT"].clear()
    tag = "%05X" % (random.getrandbits(20))
    ramp = min(60.0, 0.5 * w)            # usuarios chegam espalhados em ate 60 s (nao todos no mesmo ms)
    print("   [%s] %d usuarios simultaneos | %d linhas/RC | email=%s | chegada em %.0fs | tag=%s" % (
        rotulo, w, n_linhas, email, ramp, tag), flush=True)
    timer = threading.Timer(WAVE_DEADLINE_S, ctx["ABORT"].set)
    timer.daemon = True
    timer.start()
    flows = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=w) as ex:
        futs = [ex.submit(_um_fluxo, ctx, tag, i + 1, n_linhas, email, mia, (ramp * i / max(1, w - 1)) if w > 1 else 0)
                for i in range(w)]
        for f in as_completed(futs):
            r = f.result()
            flows.append(r)
            if w <= 12 or len(flows) % max(1, w // 10) == 0 or not r["nucleo_ok"]:
                print("      %s %s %5.1fs | etapas %d/%d%s | concluidos %d/%d" % (
                    r["uid"], "OK " if r["ok"] else ("NUC" if r["nucleo_ok"] else "FAL"), r["duracao_s"],
                    sum(1 for e in r["etapas"] if e[1]), len(r["etapas"]),
                    ("" if r["ok"] else " -> " + "; ".join(r["falhas"])[:140]), len(flows), w), flush=True)
    timer.cancel()
    wall = time.time() - t0
    abortou = ctx["ABORT"].is_set()
    sobra = FC.varrer_tag(ctx["TOKEN"], tag)
    return agregar(flows, w, n_linhas, email, wall, abortou, sobra, tag)


def agregar(flows, w, n_linhas, email, wall, abortou, sobra, tag):
    etapa_stats, sub_stats, call_stats = {}, {}, {}
    for fl in flows:
        for nome, ok, _d, dur in fl["etapas"]:
            st = etapa_stats.setdefault(nome, {"ok": 0, "total": 0, "dur": []})
            st["total"] += 1; st["ok"] += 1 if ok else 0; st["dur"].append(dur)
        for nome, s in fl.get("sub", {}).items():
            sub_stats.setdefault(nome, []).append(s)
        for label, ms, ok, err in fl.get("calls", []):
            c = call_stats.setdefault(label, {"n": 0, "ok": 0, "ms": [], "erros": {}})
            c["n"] += 1
            if ok:
                c["ok"] += 1; c["ms"].append(ms)
            else:
                c["erros"][err] = c["erros"].get(err, 0) + 1
    durs = [fl["duracao_s"] for fl in flows]
    n_calls = sum(len(fl.get("calls", [])) for fl in flows)
    n_err = sum(1 for fl in flows for c in fl.get("calls", []) if not c[2])
    for fl in flows:      # nao guardar chamadas cruas no JSON (volume); ficam agregadas
        fl["n_calls"] = len(fl.get("calls", [])); fl["n_erros_http"] = sum(1 for c in fl.get("calls", []) if not c[2])
        fl.pop("calls", None)
    return {
        "usuarios": w, "linhas_por_rc": n_linhas, "email": email, "tag": tag, "abortou_deadline": abortou,
        "fluxos": len(flows), "fluxos_ok": sum(1 for f in flows if f["ok"]),
        "fluxos_nucleo_ok": sum(1 for f in flows if f["nucleo_ok"]),
        "duracao_parede_s": round(wall, 1), "duracao_fluxo_s": _stats(durs),
        "vazao_fluxos_por_min": round(60.0 * len(flows) / wall, 2) if wall else 0,
        "http": {"chamadas": n_calls, "erros": n_err, "taxa_erro_pct": round(100.0 * n_err / n_calls, 2) if n_calls else 0,
                 "req_por_s": round(n_calls / wall, 2) if wall else 0},
        "etapas": {k: {"ok": v["ok"], "total": v["total"], "dur_s": _stats(v["dur"])} for k, v in etapa_stats.items()},
        "sub": {k: _stats(v) for k, v in sub_stats.items()},
        "endpoints": {k: {"n": v["n"], "ok": v["ok"], "ms": _stats(v["ms"]), "erros": v["erros"]} for k, v in call_stats.items()},
        "residuo_varredura_tag": sobra,
        "detalhe_fluxos": sorted(flows, key=lambda f: f["idx"]),
    }


def _gravar(nome, dados):
    os.makedirs(RESDIR, exist_ok=True)
    out = os.path.join(RESDIR, "%s_%s.json" % (nome, datetime.datetime.now().strftime("%Y%m%dT%H%M%S")))
    json.dump(dados, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def _resumo_onda(o):
    print("   => %d/%d fluxos 100%% | nucleo %d/%d | fluxo media %ss p95 %ss | parede %ss | HTTP %d req, %.2f%% erro, %.1f req/s%s" % (
        o["fluxos_ok"], o["fluxos"], o["fluxos_nucleo_ok"], o["fluxos"], o["duracao_fluxo_s"]["media"],
        o["duracao_fluxo_s"]["p95"], o["duracao_parede_s"], o["http"]["chamadas"], o["http"]["taxa_erro_pct"],
        o["http"]["req_por_s"], " | ABORTADA (deadline)" if o["abortou_deadline"] else ""), flush=True)
    top = sorted(o["etapas"].items(), key=lambda kv: -kv[1]["dur_s"]["media"])[:3]
    print("      etapas mais lentas: " + "; ".join("%s=%ss" % (k[:40], v["dur_s"]["media"]) for k, v in top), flush=True)


def _sessao(conn, corpo):
    """Backup/prepara config global, executa corpo(), restaura e verifica residuo."""
    ctx = conn.ctx
    flag, faixas = _cfg_backup(ctx)
    print("backup config global: aprovacao_gestor=%s | faixas_alcada=%d" % (flag, len(faixas)), flush=True)
    try:
        iag31 = _cfg_preparar(ctx)
        print("IAG-31 (liga/desliga flag, 1x): %s %s" % ("OK" if iag31[0] else "FALHA", iag31[1]), flush=True)
        return corpo(iag31)
    finally:
        ok = _cfg_restaurar(ctx, flag, faixas)
        print("config global restaurada: %s (flag=%s, faixas=%d)" % ("OK" if ok else "FALHOU - VERIFICAR", flag, len(faixas)), flush=True)
        time.sleep(3)
        res, det = FC.scan_residuo(ctx["TOKEN"])
        print("residuo [TESTE REG]: %d %s" % (res, det or ""), flush=True)


# -------------------------------------------------------------- comandos
def cmd_smoke(env):
    conn = Conn(env)
    n = int(_arg("--linhas", "2")); email = _arg("--email", "real")
    print("== SMOKE %s (%s) ==" % (env, conn.host))

    def corpo(iag31):
        o = rodar_onda(conn, 1, n, email, True, "smoke")
        _resumo_onda(o)
        for fl in o["detalhe_fluxos"]:
            for nome, ok, det, dur in fl["etapas"]:
                print("      %s %6.1fs %s %s" % ("OK " if ok else "FAL", dur, nome[:70], ("" if ok else det[:120])))
            print("      sub: %s" % fl.get("sub"))
        return o
    _sessao(conn, corpo)


def cmd_linhas(env):
    conn = Conn(env)
    ns = [int(x) for x in _arg("--ns", "2,10,50,100,200,500").split(",")]
    email = _arg("--email", "real")
    print("== VOLUME DE LINHAS por RC | %s (%s) | 1 usuario | Ns=%s ==" % (env, conn.host, ns), flush=True)

    def corpo(iag31):
        res = []
        for n in ns:
            o = rodar_onda(conn, 1, n, email, False, "linhas=%d" % n)
            _resumo_onda(o)
            res.append(o)
            if not o["fluxos_nucleo_ok"] or o["duracao_fluxo_s"]["max"] > 2400:
                print("   parada: nucleo falhou ou fluxo > 40 min com %d linhas" % n, flush=True)
                break
        out = _gravar("linhas_%s" % env, {"tipo": "linhas", "env": env, "host": conn.host,
                                          "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                                          "iag31": list(iag31), "pontos": res})
        print("gravado", os.path.basename(out))
    _sessao(conn, corpo)


def cmd_run(env, tiers):
    email_def = _arg("--email", None)
    n = int(_arg("--linhas", "2"))
    for tier in tiers:
        conn = Conn(env)                          # token novo por nivel
        email = email_def or ("sim" if tier in ("alto", "extremo") else "real")
        print("\n== NIVEL %s | %s (%s) | ondas=%s | email=%s ==" % (tier.upper(), env, conn.host, TIER_CONC[tier], email), flush=True)

        def corpo(iag31, tier=tier, conn=conn, email=email):
            ondas, parada = [], None
            for w in TIER_CONC[tier]:
                o = rodar_onda(conn, w, n, email, False, "%s %du" % (tier, w))
                _resumo_onda(o)
                ondas.append(o)
                if len(TIER_CONC[tier]) > 1:
                    falha_pct = 100.0 * (o["fluxos"] - o["fluxos_nucleo_ok"]) / max(1, o["fluxos"])
                    base = ondas[0]["duracao_fluxo_s"]["p50"] or 1
                    lent = o["duracao_fluxo_s"]["p50"] / base
                    if falha_pct > STOP_FALHA_PCT or lent > STOP_LENTIDAO_X or o["abortou_deadline"]:
                        parada = {"usuarios": w, "falha_nucleo_pct": round(falha_pct, 1), "lentidao_x": round(lent, 2),
                                  "abortou": o["abortou_deadline"]}
                        print("   PARADA AUTOMATICA em %d usuarios: %s" % (w, parada), flush=True)
                        break
                    time.sleep(30)               # respiro entre degraus
            out = _gravar("tier_%s_%s" % (tier, env), {
                "tipo": "tier", "tier": tier, "env": env, "host": conn.host,
                "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "iag31": list(iag31), "parada_automatica": parada, "ondas": ondas})
            print("gravado", os.path.basename(out), flush=True)
        _sessao(conn, corpo)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    env = _arg("--env", "prod")
    FC.POST_TIMEOUT = int(_arg("--timeout", "170"))
    if cmd == "smoke":
        cmd_smoke(env)
    elif cmd == "linhas":
        cmd_linhas(env)
    elif cmd == "run":
        cmd_run(env, [t for t in _arg("--tiers", "leve").split(",") if t in TIER_CONC])
    elif cmd == "report":
        import relatorio_e2e_v2
        relatorio_e2e_v2.gerar(_arg("--out", os.path.join(HERE, "..", "RELATORIO_TESTE_CARGA_E2E_V2.md")))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
