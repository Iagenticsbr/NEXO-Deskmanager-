# -*- coding: utf-8 -*-
"""Envia o conjunto de exemplos pelo webhook AO VIVO (como a pagina faz) e grava o resultado em exemplos_resultado.json.
Uso: python tools/carga_demo.py [--paralelo 4]"""
import os, sys, json, base64, time, requests
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
from dm import RAIZ
L = Local()
URL = L.urls["recebimento"]
TK = L.ticket("4", "4", int(time.time()) + 7200)
EX = os.path.join(RAIZ, "exemplos")
gab = json.load(open(os.path.join(EX, "gabarito.json"), encoding="utf-8"))


def post(corpo):
    for t in range(3):
        try:
            r = requests.post(URL, json=corpo, timeout=180)
            j = r.json()
            return j.get("resultado", j) if isinstance(j, dict) and "resultado" in j and isinstance(j["resultado"], dict) else j
        except Exception as e:
            err = str(e)[:120]
            time.sleep(2)
    return {"ok": "N", "erro": "falha http: " + err}


def enviar(g):
    arq = g["arquivo"]
    t = time.time()
    if arq.endswith(".json"):
        out = []
        for reg in json.load(open(os.path.join(EX, arq), encoding="utf-8")):
            out.append(post({"acao": "enviar", "formato": "registro", "nome": arq, "registro": reg, "ticket": TK, "demo": "S"}))
        r = {"ok": "S", "resultado": ",".join(x.get("resultado") or x.get("erro", "") for x in out), "nota": [x.get("nota") for x in out]}
    else:
        b = open(os.path.join(EX, arq), "rb").read()
        r = post({"acao": "enviar", "formato": "xml", "nome": arq, "conteudo": base64.b64encode(b).decode(), "ticket": TK, "demo": "S"})
    r["_arquivo"], r["_esperado"], r["_s"] = arq, g["esperado"], round(time.time() - t, 1)
    print("%-28s %5.1fs %-12s %-14s %s" % (arq, r["_s"], r.get("resultado") or r.get("erro"), (r.get("nota") or {}).get("status") if isinstance(r.get("nota"), dict) else "",
                                            g["esperado"]), flush=True)
    return r


# ordem: notas normais primeiro; evento de cancelamento, devolucao e duplicada no fim
fim = [g for g in gab["notas"] if g["arquivo"].startswith(("evento", "duplicada"))]
ini = [g for g in gab["notas"] if g not in fim]
par = int(sys.argv[sys.argv.index("--paralelo") + 1]) if "--paralelo" in sys.argv else 4
t0 = time.time()
with ThreadPoolExecutor(max_workers=par) as ex:
    res = list(ex.map(enviar, ini))
res += [enviar(g) for g in fim]
json.dump(res, open(os.path.join(RAIZ, "exemplos_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total %d em %.0fs; erros: %d" % (len(res), time.time() - t0, sum(1 for r in res if r.get("ok") != "S")))
