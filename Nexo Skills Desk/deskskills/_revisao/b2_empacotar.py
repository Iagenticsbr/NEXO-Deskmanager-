"""Enhanced PARSE_EmpacotarOC for 8495 (IAG-175 compat): generate OC per fornecedor vencedor from a concluded
selection when one exists; otherwise keep the existing single-vencedora behaviour untouched.
We INSERT a selection branch right after validating 'cotacao aprovada', before the existing vencs/loop.
"""
import re

# Read the current block
CUR = open("b2_live/8495__PARSE_EmpacotarOC.txt", encoding="utf-8").read()

# The selection branch to insert. It reads the last SelecaoConcluida event for the package and, if present,
# generates one OC per (fornecedor) consolidating that fornecedor's lines/quantities. Uses the same OC schema.
# Inserted after the loop that checks every line is 'cotacao aprovada'.
ANCHOR = (' for _q in rfqs:\n'
          '   if str(_q.get("Campo33", "")).lower() != "cotacao aprovada":\n'
          '    out["erro"] = "A cotacao precisa estar aprovada antes de empacotar a OC"\n'
          '    return out\n')

BRANCH = ANCHOR + r'''  # IAG-175: se houver selecao concluida por linha, gera OC por fornecedor vencedor (quantidades por linha).
  try:
   import json as _js
   _chave_sel = "SELECAO:" + _pacote_rfq
   _evs = [x for x in _rows(H, 21, _chave_sel) if str(x.get("Campo26")) == _chave_sel and str(x.get("Campo27")) == "SelecaoConcluida"]
   _evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   _sel = _js.loads(_evs[-1].get("Campo31") or "{}") if _evs else None
  except Exception:
   _sel = None
  if _sel and _sel.get("linhas"):
   agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
   _q_por_cod = {str(q.get("Campo27", "")): q for q in rfqs}
   _props_all = [x for x in _rows(H, 7, _pacote_rfq_bugn) if str(x.get("Campo26")) == rfq or str(x.get("Campo26", "")).startswith(_pacote_rfq + "-")]
   # agrupa por fornecedor -> lista de (linha, qtd, preco_final)
   _por_forn = {}
   for _ln in _sel["linhas"]:
    _cod = str(_ln.get("codigo", ""))
    for _d in (_ln.get("divisoes") or []):
     _fn = str(_d.get("fornecedor", ""))
     _por_forn.setdefault(_fn, []).append({"cod": _cod, "qtd": _d.get("qtd"), "preco": _d.get("preco_negociado") or _d.get("preco_unit")})
   _ocs = []
   _idx = 0
   for _fn, _itens in _por_forn.items():
    _idx += 1
    _oc_code = (rfq.replace("RFQ-", "OC-", 1) if rfq.startswith("RFQ-") else "OC-" + rfq) + "-F%02d" % _idx
    _ja = [x for x in _rows(H, 11, _oc_code) if str(x.get("Campo26")) == _oc_code]
    if _ja:
     _ocs.append(_oc_code)
     continue
    # e-mail do fornecedor (pelo nome)
    _email_f = ""
    for _c in _rows(H, 6, _pacote_rfq):
     if str(_c.get("Campo26", "")).startswith(_pacote_rfq) and str(_c.get("Campo31", "")).strip() == _fn.strip():
      _email_f = _c.get("Campo32", ""); break
    _total = 0.0
    _itens_payload = []
    for _it in _itens:
     _q = _q_por_cod.get(_it["cod"], {})
     _sub = (float(_it["preco"]) if _it["preco"] else 0.0) * (float(_it["qtd"]) if _it["qtd"] else 0.0)
     _total += _sub
     _itens_payload.append({"rfq": _it["cod"], "item": _q.get("Campo28", ""), "quantidade": _it["qtd"], "preco_unit": _it["preco"], "subtotal": round(_sub, 2)})
    _payload = {"oc": _oc_code, "pacote": _pacote_rfq, "fornecedor": {"nome": _fn, "email": _email_f},
     "itens": _itens_payload, "valor_total": ("%.2f" % _total), "aprovador": aprovador,
     "gerada_em": agora, "origem": "comprAI/DeskManager", "selecao_por_linha": True}
    _rp = _put(H, 11, {"Chave": "", "Campo26": _oc_code, "Campo27": rfq, "Campo28": _pacote_rfq,
     "Campo29": "; ".join(str(i.get("item", "")) for i in _itens_payload), "Campo30": "", "Campo31": _fn,
     "Campo32": _email_f, "Campo41": ("%.2f" % _total), "Campo33": "", "Campo34": "", "Campo35": "OC Gerada",
     "Campo36": aprovador, "Campo37": agora, "Campo38": "", "Campo39": json.dumps(_payload, ensure_ascii=False), "Campo40": ""})
    _ocs.append(_oc_code)
   out.update({"ok": "S", "oc": _ocs[0] if _ocs else "", "chaveOC": "", "status": "OC Gerada", "ocs_pacote": ",".join(_ocs), "por_selecao": "S"})
   return out
'''

assert CUR.count(ANCHOR) == 1, "anchor count %d" % CUR.count(ANCHOR)
NEW = CUR.replace(ANCHOR, BRANCH, 1)
assert NEW != CUR

if __name__ == "__main__":
    compile(NEW.split("\n", 1)[1], "<EmpacotarOC>", "exec")
    print("EmpacotarOC enhanced compile OK: %d -> %d bytes" % (len(CUR), len(NEW)))
    open("b2_empacotar_new.txt", "w", encoding="utf-8").write(NEW)
