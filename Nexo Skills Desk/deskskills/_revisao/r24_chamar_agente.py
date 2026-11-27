# -*- coding: utf-8 -*-
"""R24: chama o agente de um ambiente (pedido assinado) - grafo + saude de alguns Maestros."""
import os, sys, json, time, hmac, hashlib, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))
pref = sys.argv[1]; e = st[pref]
def chamar(acao, params=None):
    params = params or {}; ts = str(int(time.time()))
    sig = hmac.new(e["segredo"].encode(), ("%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))).encode(), hashlib.sha256).hexdigest()
    t0 = time.time(); j = requests.post(e["url"], json={"acao": acao, "ts": ts, "sig": sig, "params": params}, timeout=280).json()
    return j.get("resultado", j), time.time() - t0
g, s = chamar("grafo")
print("grafo %.0fs ok=%s" % (s, g.get("ok")), g.get("erro", ""))
for m in g.get("maestros") or []:
    print("  ", m["chave"], m.get("nome", "")[:40], "| blocos", m.get("blocos"), "| chama", m.get("chama"), "| tables", m.get("tables"), "| exec", m.get("execucoes"), "| ult", m.get("ultima"), m.get("pendente", ""))
print("tables bloqueadas/sem lista:", [(t["numero"], t["titulo"]) for t in g.get("tables") or [] if t["lista_ok"] == "N"])
print("crons:", g.get("crons")); print("embeds:", g.get("embeds"))
for m in (g.get("maestros") or [])[:int(sys.argv[2]) if len(sys.argv) > 2 else 3]:
    r, s = chamar("saude_maestro", {"chave": m["chave"]})
    print("saude %s %.0fs: falhas %s/%s" % (m["chave"], s, r.get("falhas"), r.get("amostra")), [(x["quando"], x["bloco"], x["detalhe"][:60]) for x in r.get("execucoes_recentes") or [] if x["ok"] == "N"][:3], r.get("erro", ""))
