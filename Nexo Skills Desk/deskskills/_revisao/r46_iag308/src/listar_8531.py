# -*- coding: utf-8 -*-
"""IAG-308: PARSE_Listar do RFQ Agent (8195 / hmg 8531): status derivado "em revisao tecnica" enquanto o parecer tecnico
do ciclo atual estiver pendente (eventos PARECER:<rfq> da Table 21). Nao muda RFQ em aprovacao, fechada ou cancelada.
Cada item ganha parecer_pendente (S/N) e parecer_vence_em. Leitura da T21 entra no prefetch paralelo."""

MARCA = "IAG-308"

A_PF = '(9, ""), (8, ""), (4, "")]'
B_PF = '(9, ""), (8, ""), (4, ""), (21, "PARECER:")]'

A_MAPA = "  lista = []\n  fila_gestor_rfqs = []\n"
B_MAPA = r'''  # IAG-308: parecer tecnico pendente por RFQ (ciclo atual sem devolucao) -> status "em revisao tecnica"
  _par308 = {}
  try:
   _ev308 = [x for x in _rows(H, 21, "PARECER:") if str(x.get("Campo26", "")).startswith("PARECER:") and str(x.get("Campo27", "")).startswith("Parecer")]
   _ev308.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   for _x308 in _ev308:
    _c308 = str(_x308.get("Campo26", ""))[8:]
    try:
     _d308 = json.loads(_x308.get("Campo31") or "{}")
    except Exception:
     _d308 = {}
    if not isinstance(_d308, dict):
     _d308 = {}
    _s308 = _par308.setdefault(_c308, {"ciclo": 0, "dev": [], "vence_em": ""})
    if _x308.get("Campo27") == "ParecerSolicitado":
     _s308["ciclo"] = int(_d308.get("ciclo") or 1)
     _s308["vence_em"] = str(_d308.get("vence_em") or "")[:10]
    elif _x308.get("Campo27") == "ParecerDevolvido":
     _s308["dev"].append(int(_d308.get("ciclo") or 0))
  except Exception:
   _par308 = {}
''' + A_MAPA

A_ST = '   stat_det = _status_detalhado(q.get("Campo33", ""), len(cv), n_resp, n_prop_env, tem_oc, oc_status_v, tem_setup, tem_venc)\n'
B_ST = A_ST + r'''   _p308 = _par308.get(code)
   _pend308 = bool(_p308 and _p308["ciclo"] and _p308["ciclo"] not in _p308["dev"])
   if _pend308 and stat_det not in ("em aprovacao", "fechada", "cancelada"):
    stat_det = "em revisao tecnica"
'''

A_ITEM = '    "rodada": _rd_parse(code)[1], "grupo": _pacote(_rd_parse(code)[0])}\n'
B_ITEM = A_ITEM + '   item_lista["parecer_pendente"] = "S" if _pend308 else "N"\n   item_lista["parecer_vence_em"] = (_p308 or {}).get("vence_em", "") if _pend308 else ""\n'


def patch(src):
    assert "_par308" not in src, "IAG-308 ja aplicado no Listar"
    for a in (A_PF, A_MAPA, A_ST, A_ITEM):
        assert src.count(a) == 1, "trecho do Listar mudou (%d): %r" % (src.count(a), a[:70])
    return src.replace(A_PF, B_PF).replace(A_MAPA, B_MAPA).replace(A_ST, B_ST).replace(A_ITEM, B_ITEM)
