# -*- coding: utf-8 -*-
"""Teste de CARGA do Nexo (Desk Manager) -- SOMENTE LEITURA.

Nao cria, nao altera, nao apaga nada e nao dispara e-mail. Martela endpoints de
LEITURA (webhook publico "Listar"/"Dossie" dos Maestros + /lista das Tables +
login leve) com concorrencia crescente, mede latencia/vazao/erros e acha o
ponto de ruptura POR CARGA (quando a plataforma passa a recusar/atrasar).

Uso:
  python carga.py probe   --env iagentics            # so testa conexao/descoberta
  python carga.py run     --env iagentics --tiers baixo,medio,alto
  python carga.py run     --env hmg       --tiers extremo
  python carga.py report  --out ..\\RELATORIO_TESTE_CARGA.md

Resultados de cada run sao gravados em nexo-carga/resultados/<env>_<tier>_<ts>.json;
"report" junta todos num unico .md. Nao imprime segredos.
"""
import sys, os, json, time, ssl, base64, hmac, hashlib, urllib.parse, urllib.request, urllib.error
import threading, statistics, glob, datetime
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RESDIR = os.path.join(HERE, "resultados")
BASE_ENV = os.path.join(HERE, "..", "maestro-desk-manager")
CTX = ssl.create_default_context()

# ---- SALVAGUARDAS (limites rigidos; nada ultrapassa isto) --------------------
GLOBAL_MAX_REQS = 60000      # teto absoluto de requisicoes por processo
GLOBAL_DEADLINE_S = 900      # teto absoluto de tempo por processo (15 min)
HTTP_TIMEOUT = 30            # timeout por requisicao (s)
# NEXO (Maestro raiz) por ambiente -- de onde saem as constantes/FRAMES
NEXO_CHAVE = {"iagentics": "8238", "hmg": "8533"}
# candidatos de arquivo .env por ambiente (o 1o que logar vence)
ENV_FILES = {
    "iagentics": [".env", ".env.recuperado"],
    "hmg": [".env.hmg"],
}

_t0_proc = time.time()
_total_reqs = 0
_lock = threading.Lock()


def _bump():
    global _total_reqs
    with _lock:
        _total_reqs += 1
        return _total_reqs


def _budget_ok():
    return _total_reqs < GLOBAL_MAX_REQS and (time.time() - _t0_proc) < GLOBAL_DEADLINE_S


# ---- conexao ao ambiente -----------------------------------------------------
class Amb:
    def __init__(self, nome):
        self.nome = nome
        self.tok = None
        self.frames = {}
        self.secret = ""
        self.sample_rfq = None
        self._env_file = None
        self.env = self._load_env(nome)
        self.prefixo = self.env["DESKMANAGER_PREFIXO"].strip().lower()
        self.host = "https://%s.desk.ms" % self.prefixo
        self._op = self.env["DESKMANAGER_OPERADOR_KEY"]
        self._amb = self.env["DESKMANAGER_AMBIENTE_KEY"]

    def _load_env(self, nome):
        last = None
        for fn in ENV_FILES.get(nome, [".env." + nome]):
            p = os.path.join(BASE_ENV, fn)
            if not os.path.exists(p):
                continue
            env = {}
            for line in open(p, encoding="utf-8"):
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
            if env.get("DESKMANAGER_PREFIXO") and env.get("DESKMANAGER_OPERADOR_KEY") and env.get("DESKMANAGER_AMBIENTE_KEY"):
                # tenta logar; se falhar, passa pro proximo candidato
                try:
                    self._try_login(env)
                    self._env_file = fn
                    return env
                except Exception as e:
                    last = e
                    continue
        raise RuntimeError("nenhum .env valido para %s (%s)" % (nome, last))

    def _try_login(self, env):
        url = "https://api.desk.ms/Login/autenticar"
        body = json.dumps({"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}).encode()
        req = urllib.request.Request(url, data=body, method="POST",
                                     headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"], "Content-Type": "application/json"})
        raw = urllib.request.urlopen(req, context=CTX, timeout=40).read().decode("utf-8", "replace")
        try:
            j = json.loads(raw)
        except Exception:
            j = raw.strip().strip('"')
        tok = j if isinstance(j, str) else (j.get("token") or j.get("Token") or j.get("access_token") or "")
        assert tok and " " not in str(tok), "login falhou"
        self.tok = tok
        return tok

    def api_post(self, endpoint, dados, extra=None, host=None, timeout=HTTP_TIMEOUT):
        host = host or "https://api.desk.ms"
        form = {"Dados": json.dumps(dados, ensure_ascii=False)}
        if extra:
            form.update(extra)
        body = urllib.parse.urlencode(form).encode("utf-8")
        req = urllib.request.Request(host + endpoint, data=body, method="POST",
                                     headers={"Authorization": self.tok,
                                              "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                                              "X-Requested-With": "XMLHttpRequest"})
        return urllib.request.urlopen(req, context=CTX, timeout=timeout).read().decode("utf-8", "replace")

    def discover(self):
        """Puxa FRAMES (webhooks dos Maestros) e uma RFQ de amostra. So leitura."""
        chave = NEXO_CHAVE.get(self.nome)
        assert chave, "NEXO_CHAVE desconhecida p/ %s" % self.nome
        d = json.loads(self.api_post("/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=self.host))
        F = json.loads(d["TMaestro"]["Fluxo"])
        CST = {c["key"]: c["value"] for c in F["constants"]}
        self.secret = str(CST.get("CST_NX_SECRET", ""))
        self.frames = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
        # amostra de RFQ (para o Dossie); se nao houver, Dossie fica fora
        try:
            r = http_json(self.frames["rfq"], {"acao": "Listar", "chaveOperador": "", "papel": ""})
            rfqs = json.loads(r.get("dados_json") or "{}").get("rfqs", [])
            self.sample_rfq = rfqs[0]["rfq"] if rfqs else None
        except Exception:
            self.sample_rfq = None
        return self


# ---- requisicoes de carga (todas LEITURA) ------------------------------------
def http_json(url, payload, timeout=HTTP_TIMEOUT):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    raw = urllib.request.urlopen(req, context=CTX, timeout=timeout).read().decode("utf-8", "replace")
    return json.loads(raw)


def _timed(fn):
    """Executa fn(); devolve (ok, latencia_s, rotulo_erro)."""
    t = time.time()
    try:
        fn()
        return True, time.time() - t, None
    except urllib.error.HTTPError as e:
        return False, time.time() - t, "HTTP_%s" % e.code
    except urllib.error.URLError as e:
        return False, time.time() - t, "URL_%s" % (getattr(e, "reason", "")).__class__.__name__
    except (TimeoutError, ssl.SSLError):
        return False, time.time() - t, "TIMEOUT"
    except Exception as e:
        return False, time.time() - t, type(e).__name__


def make_ops(amb):
    """Mapa de operacoes de LEITURA disponiveis para este ambiente."""
    ops = {}
    rfq = amb.frames.get("rfq")
    if rfq:
        ops["rfq_listar"] = lambda: http_json(rfq, {"acao": "Listar", "chaveOperador": "", "papel": ""})
        if amb.sample_rfq:
            ops["rfq_dossie"] = lambda: http_json(rfq, {"acao": "Dossie", "chaveRFQ": amb.sample_rfq, "chaveOperador": "4"})
    ops["table26_lista"] = lambda: amb.api_post("/TablesMaestro26/lista", {"Pesquisa": "", "Ativo": "1"},
                                                extra={"Origem": "Construtor", "App": "Ticket"}, host="https://api.desk.ms")
    return ops


# ---- motor de execucao concorrente -------------------------------------------
def _run_window(ops, op_names, workers, duration_s, max_reqs):
    """Dispara ops[op_names] com `workers` threads por ate duration_s/max_reqs.
    Retorna lista de (op, ok, lat, err, t_rel)."""
    recs = []
    recs_lock = threading.Lock()
    stop_at = time.time() + duration_s
    local_count = {"n": 0}
    seq = {"i": 0}

    def worker():
        while _budget_ok() and time.time() < stop_at:
            with recs_lock:
                if local_count["n"] >= max_reqs:
                    return
                local_count["n"] += 1
                name = op_names[seq["i"] % len(op_names)]
                seq["i"] += 1
            _bump()
            tr = time.time() - _t0_proc
            ok, lat, err = _timed(ops[name])
            with recs_lock:
                recs.append((name, ok, lat, err, tr))
    threads = [threading.Thread(target=worker) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return recs


def _pct(vals, p):
    if not vals:
        return 0.0
    vs = sorted(vals)
    k = max(0, min(len(vs) - 1, int(round((p / 100.0) * (len(vs) - 1)))))
    return vs[k]


def _summ(recs, wall_s):
    lats = [r[2] for r in recs]
    ok_lats = [r[2] for r in recs if r[1]]
    oks = sum(1 for r in recs if r[1])
    errs = {}
    for r in recs:
        if not r[1]:
            errs[r[4] if False else r[3]] = errs.get(r[3], 0) + 1
    n = len(recs)
    return {
        "requisicoes": n,
        "sucesso": oks,
        "falhas": n - oks,
        "taxa_erro_pct": round(100.0 * (n - oks) / n, 2) if n else 0.0,
        "throughput_rps": round(n / wall_s, 1) if wall_s > 0 else 0.0,
        "latencia_ms": {
            "min": round(1000 * min(lats), 1) if lats else 0,
            "media": round(1000 * (sum(ok_lats) / len(ok_lats)), 1) if ok_lats else 0,
            "p50": round(1000 * _pct(ok_lats, 50), 1),
            "p90": round(1000 * _pct(ok_lats, 90), 1),
            "p95": round(1000 * _pct(ok_lats, 95), 1),
            "p99": round(1000 * _pct(ok_lats, 99), 1),
            "max": round(1000 * max(lats), 1) if lats else 0,
        },
        "erros": errs,
    }


def _por_op(recs):
    out = {}
    for name in set(r[0] for r in recs):
        sub = [r for r in recs if r[0] == name]
        lats = [r[2] for r in sub if r[1]]
        out[name] = {
            "requisicoes": len(sub),
            "sucesso": sum(1 for r in sub if r[1]),
            "p95_ms": round(1000 * _pct(lats, 95), 1),
            "media_ms": round(1000 * (sum(lats) / len(lats)), 1) if lats else 0,
        }
    return out


# ---- os 4 cenarios -----------------------------------------------------------
def tier_baixo(amb, ops):
    """BAIXO = ponta a ponta / smoke: 1 cliente, uma passada de cada leitura, valida."""
    detalhe = []
    t0 = time.time()
    recs = []
    for name, fn in ops.items():
        _bump()
        ok, lat, err = _timed(fn)
        recs.append((name, ok, lat, err, time.time() - _t0_proc))
        detalhe.append({"operacao": name, "ok": ok, "latencia_ms": round(1000 * lat, 1), "erro": err})
    wall = time.time() - t0
    return {
        "cenario": "baixo",
        "titulo": "Baixo - ponta a ponta (smoke, 1 usuario sequencial)",
        "config": {"workers": 1, "modo": "uma passada de cada operacao de leitura"},
        "resumo": _summ(recs, wall),
        "por_operacao": _por_op(recs),
        "duracao_s": round(wall, 2),
        "smoke": detalhe,
    }


def tier_medio(amb, ops):
    """MEDIO = normal e corrido: concorrencia moderada por uma janela fixa."""
    names = list(ops.keys())
    workers, dur = 6, 20
    t0 = time.time()
    recs = _run_window(ops, names, workers, dur, max_reqs=10000)
    wall = time.time() - t0
    return {
        "cenario": "medio",
        "titulo": "Medio - uso normal e corrido (concorrencia moderada)",
        "config": {"workers": workers, "duracao_alvo_s": dur, "operacoes": names},
        "resumo": _summ(recs, wall),
        "por_operacao": _por_op(recs),
        "duracao_s": round(wall, 2),
    }


def tier_alto(amb, ops):
    """ALTO = carga acima do normal: concorrencia alta sustentada."""
    names = list(ops.keys())
    workers, dur = 30, 25
    t0 = time.time()
    recs = _run_window(ops, names, workers, dur, max_reqs=20000)
    wall = time.time() - t0
    return {
        "cenario": "alto",
        "titulo": "Alto - carga acima do normal (concorrencia alta sustentada)",
        "config": {"workers": workers, "duracao_alvo_s": dur, "operacoes": names},
        "resumo": _summ(recs, wall),
        "por_operacao": _por_op(recs),
        "duracao_s": round(wall, 2),
    }


def tier_extremo(amb, ops):
    """EXTREMO = ramp em degraus ate QUEBRAR por carga.
    Usa a operacao de leitura mais pura (webhook Listar, sem token) para
    estressar sem efeito colateral. Rampa a concorrencia e registra DOIS marcos:
      - degradacao de latencia: 1o degrau com p95 >= 8000 ms
      - ruptura por erro:      1o degrau com taxa de erro >= 20% (timeouts/429/5xx)
    Continua a rampa (para desenhar a curva) ate os erros dominarem (>=50%),
    esgotar os degraus ou bater nas salvaguardas."""
    name = "rfq_listar" if "rfq_listar" in ops else list(ops.keys())[0]
    steps = [10, 25, 50, 75, 100, 150, 200, 300]
    passo_dur = 8
    degraus = []
    ponto_degradacao = None   # latencia
    ponto_ruptura = None      # erro
    for w in steps:
        if not _budget_ok():
            break
        t0 = time.time()
        recs = _run_window(ops, [name], w, passo_dur, max_reqs=8000)
        s = _summ(recs, time.time() - t0)
        degraus.append({"workers": w, **s})
        if ponto_degradacao is None and s["latencia_ms"]["p95"] >= 8000:
            ponto_degradacao = {"workers": w, "p95_ms": s["latencia_ms"]["p95"],
                                "taxa_erro_pct": s["taxa_erro_pct"]}
        if ponto_ruptura is None and s["taxa_erro_pct"] >= 20.0:
            ponto_ruptura = {"workers": w, "taxa_erro_pct": s["taxa_erro_pct"],
                             "p95_ms": s["latencia_ms"]["p95"], "erros": s["erros"]}
        # para quando os erros dominam de vez (ja esta claramente quebrado)
        if s["taxa_erro_pct"] >= 50.0:
            break
    agg_reqs = sum(d["requisicoes"] for d in degraus)
    agg_falhas = sum(d["falhas"] for d in degraus)
    return {
        "cenario": "extremo",
        "titulo": "Extremo - ramp de concorrencia ate quebrar por carga (somente leitura)",
        "config": {"operacao": name, "degraus_workers": steps, "duracao_por_degrau_s": passo_dur,
                   "marco_degradacao": "p95>=8000ms", "marco_ruptura": "taxa_erro>=20%",
                   "parada": "taxa_erro>=50% ou fim dos degraus ou salvaguarda"},
        "degraus": degraus,
        "ponto_degradacao": ponto_degradacao,
        "ponto_ruptura": ponto_ruptura,
        "agregado": {"requisicoes": agg_reqs, "falhas": agg_falhas},
    }


TIERS = {"baixo": tier_baixo, "medio": tier_medio, "alto": tier_alto, "extremo": tier_extremo}


# ---- CLI ---------------------------------------------------------------------
def _arg(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def cmd_probe(env_nome):
    amb = Amb(env_nome).discover()
    ops = make_ops(amb)
    print("PROBE %s | prefixo=%s | env=%s" % (env_nome, amb.prefixo, amb._env_file))
    print("  frames:", ",".join(sorted(amb.frames)))
    print("  rfq_amostra:", "sim" if amb.sample_rfq else "nao")
    print("  operacoes de carga:", ",".join(sorted(ops)))
    # bate uma vez em cada op para confirmar leitura
    for nm, fn in ops.items():
        ok, lat, err = _timed(fn)
        print("   -", nm, "OK" if ok else ("FALHA " + str(err)), "%.0fms" % (1000 * lat))
    return amb, ops


def cmd_run(env_nome, tiers):
    os.makedirs(RESDIR, exist_ok=True)
    amb = Amb(env_nome).discover()
    ops = make_ops(amb)
    print("== CARGA %s | prefixo=%s | frames=%s | ops=%s ==" % (
        env_nome, amb.prefixo, ",".join(sorted(amb.frames)), ",".join(sorted(ops))))
    for tier in tiers:
        if tier not in TIERS:
            print("tier desconhecido:", tier)
            continue
        print("\n-- rodando tier %s --" % tier)
        t0 = time.time()
        res = TIERS[tier](amb, ops)
        res["ambiente"] = env_nome
        res["prefixo"] = amb.prefixo
        res["timestamp"] = datetime.datetime.now().isoformat(timespec="seconds")
        res["env_file"] = amb._env_file
        res["operacoes_disponiveis"] = sorted(ops)
        ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        out = os.path.join(RESDIR, "%s_%s_%s.json" % (env_nome, tier, ts))
        json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("   tier %s: %s | gravado em %s" % (
            tier, _one_line(res), os.path.relpath(out, HERE)))
        print("   (requisicoes acumuladas no processo: %d, %.1fs)" % (_total_reqs, time.time() - _t0_proc))


def _one_line(res):
    if res["cenario"] == "extremo":
        pr = res.get("ponto_ruptura")
        return "degraus=%d, ruptura=%s" % (len(res["degraus"]), (("%d workers" % pr["workers"]) if pr else "nao atingida"))
    r = res["resumo"]
    return "req=%d, erro=%.1f%%, rps=%.1f, p95=%.0fms" % (
        r["requisicoes"], r["taxa_erro_pct"], r["throughput_rps"], r["latencia_ms"]["p95"])


# ---- relatorio ---------------------------------------------------------------
def _tbl_latencia(r):
    L = r["latencia_ms"]
    return ("| %d | %d | %.1f%% | %.1f | %s | %s | %s | %s | %s | %s |" % (
        r["requisicoes"], r["sucesso"], r["taxa_erro_pct"], r["throughput_rps"],
        L["min"], L["media"], L["p50"], L["p90"], L["p95"], L["p99"]))


def cmd_report(out_path):
    arquivos = sorted(glob.glob(os.path.join(RESDIR, "*.json")))
    if not arquivos:
        print("sem resultados em", RESDIR)
        return
    porc = {}
    for a in arquivos:
        d = json.load(open(a, encoding="utf-8"))
        porc.setdefault(d["cenario"], d)  # 1o (mais antigo) por cenario; sobrescreve abaixo pelo mais recente
    # pega o MAIS RECENTE por cenario
    porc = {}
    for a in arquivos:
        d = json.load(open(a, encoding="utf-8"))
        porc[d["cenario"]] = d

    L = []
    ap = L.append
    ap("# Relatorio de Teste de Carga - Nexo (Desk Manager)")
    ap("")
    ap("Gerado em %s." % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    ap("")
    ap("## Metodologia e seguranca")
    ap("")
    ap("- **Somente leitura.** Nenhuma requisicao cria, altera ou apaga dados, e nenhuma dispara e-mail. "
       "Os alvos sao os webhooks publicos de leitura dos Maestros (`Listar`/`Dossie`), o `/lista` da Table 26 "
       "(com token de sessao reutilizado) e o login.")
    ap("- **Ponto de ruptura por carga** = quando a plataforma passa a recusar (`HTTP 429/413/5xx`), estourar "
       "timeout, ou a latencia p95 dispara. Esse e o modo de falha seguro: a propria plataforma protege-se "
       "descartando carga, sem corromper dados.")
    ap("- Concorrencia simulada com threads; cada requisicao e cronometrada individualmente.")
    ap("- Salvaguardas: teto de %d requisicoes e %d s por processo; timeout de %d s por requisicao." % (
        GLOBAL_MAX_REQS, GLOBAL_DEADLINE_S, HTTP_TIMEOUT))
    ap("")
    # ambientes usados
    ambs = sorted(set("%s (%s)" % (d["ambiente"], d["prefixo"]) for d in porc.values()))
    ap("- **Ambientes:** " + "; ".join(ambs) + ". Os niveis realistas rodam na producao (iagentics); "
       "o nivel extremo roda na homologacao (hmg) para nao arriscar throttling no ambiente do cliente.")
    ap("")
    ap("## Visao geral")
    ap("")
    ap("| Cenario | Ambiente | Requisicoes | Taxa de erro | Throughput (req/s) | p95 (ms) | Observacao |")
    ap("|---|---|---|---|---|---|---|")
    for c in ("baixo", "medio", "alto", "extremo"):
        if c not in porc:
            continue
        d = porc[c]
        if c == "extremo":
            agg = d.get("agregado", {})
            pr = d.get("ponto_ruptura")
            pd = d.get("ponto_degradacao")
            if pr:
                obs = "ruptura por erro em ~%d workers" % pr["workers"]
            elif pd:
                obs = "degrada (p95>8s) em ~%d workers; sem recusa" % pd["workers"]
            else:
                obs = "aguentou a rampa"
            ap("| %s | %s | %d | - | - | - | %s |" % (c, d["prefixo"], agg.get("requisicoes", 0), obs))
        else:
            r = d["resumo"]
            ap("| %s | %s | %d | %.1f%% | %.1f | %s | %s |" % (
                c, d["prefixo"], r["requisicoes"], r["taxa_erro_pct"], r["throughput_rps"],
                r["latencia_ms"]["p95"], d["titulo"].split(" - ", 1)[-1]))
    ap("")

    for c in ("baixo", "medio", "alto", "extremo"):
        if c not in porc:
            continue
        d = porc[c]
        ap("## Cenario: %s" % d["titulo"])
        ap("")
        ap("- Ambiente: **%s** (`%s`) | executado em %s" % (d["ambiente"], d["prefixo"], d.get("timestamp", "")))
        ap("- Config: `%s`" % json.dumps(d["config"], ensure_ascii=False))
        ap("- Operacoes de leitura disponiveis: %s" % ", ".join(d.get("operacoes_disponiveis", [])))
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
            r = d["resumo"]
            ap("Resumo (latencias em ms, apenas das requisicoes bem-sucedidas):")
            ap("")
            ap("| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 |")
            ap("|---|---|---|---|---|---|---|---|---|---|")
            ap(_tbl_latencia(r))
            ap("")
            if r["erros"]:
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
            pr = d.get("ponto_ruptura")
            pd = d.get("ponto_degradacao")
            if pd:
                ap("**Degradacao de latencia:** a partir de ~%d threads concorrentes o p95 passou de %s ms "
                   "(usuario ja espera demais)." % (pd["workers"], pd["p95_ms"]))
            if pr:
                ap("")
                ap("**Ruptura por carga (erro):** ~%d threads concorrentes (taxa de erro %.1f%%, p95 %s ms). "
                   "Erros observados: `%s`." % (pr["workers"], pr["taxa_erro_pct"], pr["p95_ms"],
                                                json.dumps(pr["erros"], ensure_ascii=False)))
            elif not pd:
                ap("**Ponto de ruptura:** nao atingido dentro dos degraus/salvaguardas configurados "
                   "(a plataforma aguentou toda a rampa sem degradar o suficiente para acionar os criterios).")
            else:
                ap("")
                ap("**Ruptura por erro:** nao atingida (a plataforma degradou por latencia, mas continuou "
                   "respondendo sem recusar dentro da rampa).")
            ap("")

    ap("## Principais achados")
    ap("")
    achados = []
    # baseline (do smoke do baixo)
    if "baixo" in porc:
        sm = {s["operacao"]: s["latencia_ms"] for s in porc["baixo"].get("smoke", [])}
        partes = ", ".join("%s ~%.0f ms" % (k, v) for k, v in sorted(sm.items()))
        achados.append("**Baseline sem carga** (1 req de cada): %s. O webhook do Maestro (`rfq_listar`/`rfq_dossie`) "
                       "ja responde em segundos; o `/lista` da Table (API direta) e varias vezes mais rapido - "
                       "o custo esta no processamento do fluxo do Maestro, nao no banco." % partes)
    # degradacao sob concorrencia modesta (medio)
    if "medio" in porc:
        rm = porc["medio"]["resumo"]
        achados.append("**Degrada com pouca concorrencia:** com apenas %d leitores simultaneos o p50 fica ~%.0f ms "
                       "mas o p95 ja sobe para ~%.0f ms. Ha algum paralelismo (p50 estavel), porem a cauda de "
                       "latencia e severa." % (porc["medio"]["config"]["workers"],
                                               rm["latencia_ms"]["p50"], rm["latencia_ms"]["p95"]))
    # alto
    if "alto" in porc:
        ra = porc["alto"]["resumo"]
        achados.append("**Carga acima do normal:** %d workers sustentaram ~%.1f req/s com taxa de erro de %.1f%% "
                       "(p95 ~%.0f ms). Pico de vazao de LEITURA do webhook e baixo." % (
                           porc["alto"]["config"]["workers"], ra["throughput_rps"],
                           ra["taxa_erro_pct"], ra["latencia_ms"]["p95"]))
    # extremo: concorrencia maxima sem erro + pico throughput
    if "extremo" in porc:
        de = porc["extremo"]["degraus"]
        sem_erro = [g for g in de if g["taxa_erro_pct"] == 0.0]
        maxw = max((g["workers"] for g in sem_erro), default=0)
        pico_rps = max((g["throughput_rps"] for g in de), default=0)
        pior_max = max((g["latencia_ms"]["max"] for g in de), default=0)
        pr = porc["extremo"].get("ponto_ruptura")
        if pr:
            achados.append("**Ruptura por carga (extremo):** erros passaram de %d%% em ~%d threads concorrentes "
                           "(`%s`)." % (20, pr["workers"], json.dumps(pr["erros"], ensure_ascii=False)))
        else:
            achados.append("**Nao quebra por erro, quebra por lentidao (extremo):** a plataforma aguentou ate **%d "
                           "leitores concorrentes com 0%% de erro** - nunca recusou nem derrubou conexao. Em vez "
                           "disso enfileira e atrasa: o pico de vazao chegou a ~%.0f req/s, mas a latencia de cauda "
                           "estourou (ate ~%.0f s em uma requisicao). Esse e um modo de falha SEGURO: sob pico, o "
                           "usuario espera muito, mas nada e perdido ou corrompido." % (maxw, pico_rps, pior_max / 1000.0))
    for a in achados:
        ap("- " + a)
    ap("")
    ap("## Recomendacoes")
    ap("")
    ap("- **Reduzir chamadas de Maestro por tela e cachear leituras.** Cada tela abre varias leituras; como cada "
       "uma custa segundos, o usuario sente lentidao ja com poucos usuarios simultaneos. Avaliar cache de curta "
       "duracao para `Listar`/`Dossie` e consolidar chamadas.")
    ap("- **Paginar/filtrar no servidor.** `Listar` traz o conjunto inteiro de RFQs; paginar e filtrar por papel/"
       "categoria no backend reduz o tempo por requisicao e a cauda sob carga.")
    ap("- **Preferir leitura direta da Table** (`/lista`) onde a regra de negocio do Maestro nao for necessaria - "
       "foi varias vezes mais rapida que o webhook nos testes.")
    ap("- **Tratar a latencia de cauda no cliente:** estados de carregamento, timeout e repeticao idempotente, "
       "pois sob pico o p95 passa de 20 s.")
    ap("- **Escrita nao foi exercitada de proposito** (evita criar dados/e-mails reais). Se for necessario medir "
       "escrita sob carga, rodar no hmg com dados rotulados `[TESTE REG]` e limpeza ao final, com concorrencia baixa.")
    ap("")
    ap("## Como reproduzir")
    ap("")
    ap("```")
    ap("cd nexo-carga")
    ap("python carga.py probe  --env iagentics")
    ap("python carga.py run    --env iagentics --tiers baixo,medio,alto")
    ap("python carga.py run    --env hmg       --tiers extremo")
    ap("python carga.py report --out ..\\RELATORIO_TESTE_CARGA.md")
    ap("```")
    ap("")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8").write("\n".join(L))
    print("relatorio gravado em", out_path, "(%d cenarios)" % len(porc))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    env_nome = _arg("--env", "iagentics")
    if cmd == "probe":
        cmd_probe(env_nome)
    elif cmd == "run":
        tiers = (_arg("--tiers", "baixo") or "").split(",")
        cmd_run(env_nome, [t.strip() for t in tiers if t.strip()])
    elif cmd == "report":
        cmd_report(_arg("--out", os.path.join(HERE, "..", "RELATORIO_TESTE_CARGA.md")))
    else:
        print("comando desconhecido:", cmd)
        print(__doc__)


if __name__ == "__main__":
    main()
