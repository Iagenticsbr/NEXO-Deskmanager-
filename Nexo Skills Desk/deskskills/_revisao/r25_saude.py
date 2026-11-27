# -*- coding: utf-8 -*-
"""R25: saude_maestro pelo agente do Nexo Manager (mesma visao da tela "Onde quebrou"). Uso: python r25_saude.py <prefixo> <chave>..."""
import os, sys, json, time, hmac, hashlib, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
e = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))[sys.argv[1]]
for ch in sys.argv[2:]:
    params = {"chave": ch}; ts = str(int(time.time()))
    sig = hmac.new(e["segredo"].encode(), ("saude_maestro|%s|%s" % (ts, json.dumps(params, sort_keys=True, separators=(",", ":")))).encode(), hashlib.sha256).hexdigest()
    r = requests.post(e["url"], json={"acao": "saude_maestro", "ts": ts, "sig": sig, "params": params}, timeout=280).json()
    r = r.get("resultado", r)
    print(sys.argv[1], ch, "falhas %s/%s" % (r.get("falhas"), r.get("amostra")), r.get("erro", ""),
          [(x["quando"], x["bloco"], x["detalhe"][:70]) for x in r.get("execucoes_recentes") or [] if x["ok"] == "N"])
