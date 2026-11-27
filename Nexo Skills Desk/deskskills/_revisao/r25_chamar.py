# -*- coding: utf-8 -*-
"""R25: chama uso + riscos no agente (pedido assinado)."""
import os, sys, json, time, hmac, hashlib, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))
def chamar(pref, acao, params=None):
    e = st[pref]; params = params or {}; ts = str(int(time.time()))
    sig = hmac.new(e["segredo"].encode(), ("%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))).encode(), hashlib.sha256).hexdigest()
    t0 = time.time(); j = requests.post(e["url"], json={"acao": acao, "ts": ts, "sig": sig, "params": params}, timeout=280).json()
    return j.get("resultado", j), time.time() - t0
for pref in sys.argv[1:]:
    u, s = chamar(pref, "uso", {"dias": 60})
    print("==", pref, "uso %.0fs ok=%s %s" % (s, u.get("ok"), u.get("erro", "")))
    print("  kpis:", u.get("kpis"), "| fontes indisponiveis:", u.get("fontes_indisponiveis"))
    print("  modulos:", {m: sum(v.values()) for m, v in (u.get("modulos") or {}).items()})
    print("  usuarios:", (u.get("usuarios_ativos") or [])[:6])
    print("  exec top:", [(x["nome"][:22], x["execucoes"], x["no_periodo"]) for x in (u.get("execucoes_por_maestro") or [])[:6]])
    r, s = chamar(pref, "riscos")
    print("  riscos %.0fs:" % s, [(x["nivel"], x["titulo"], x["detalhe"][:60]) for x in r.get("riscos") or []], r.get("erro", ""), "| perfis:", r.get("perfis"))
