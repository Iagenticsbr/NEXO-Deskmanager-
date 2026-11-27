# -*- coding: utf-8 -*-
"""S2: codigo do bloco chega em base64 (a plataforma troca chaves duplas nas respostas) e as edicoes brutas nao vao ao navegador."""
import os, re
AQUI = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(AQUI, "s2_suporte_backend.py"); s = open(p, encoding="utf-8").read()
def t(a, n, cont=1):
    global s
    assert s.count(a) == cont, "ancora %r: %d" % (a[:60], s.count(a))
    s = s.replace(a, n)
t('code = cb["codigo"]; tipo = cb.get("tipo", "python")', 'code = codigo_de(cb); tipo = cb.get("tipo", "python")')
t('aplicar_edits(hb["codigo"], edits)', 'aplicar_edits(codigo_de(hb), edits)')
t('return {"ok": "S", "fix": fx}', 'return {"ok": "S", "fix": fx_pub(fx)}', 5)
t('return {"ok": "S", "verificacao": res, "fix": t.get("fix")}', 'return {"ok": "S", "verificacao": res, "fix": fx_pub(t.get("fix"))}')
t('"diag": t.get("diag"), "fix": t.get("fix"), "chave": t.get("chave")})', '"diag": t.get("diag"), "fix": fx_pub(t.get("fix")), "chave": t.get("chave")})')
t(' def codigo_de(cb):', ' def fx_pub(fx):\n  if not isinstance(fx, dict):\n   return fx\n  o = dict((k, v) for k, v in fx.items() if k != "edits")\n  o["n_edits"] = len(fx.get("edits") or [])\n  return o\n\n def codigo_de(cb):')
open(p, "w", encoding="utf-8").write(s); print("ok")
