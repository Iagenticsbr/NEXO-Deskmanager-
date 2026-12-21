# -*- coding: utf-8 -*-
"""Periodo personalizado (de/ate) para os blocos Python do 8543 (Dashboards e Historicos).
Troca o trecho que monta a janela de datas. Sem de/ate, o comportamento continua igual (dias)."""

ANTIGO = ''' agora = datetime.datetime.now()
 try:
  dias = int(b.get("dias") or 0)
 except Exception:
  dias = 0
 limite = (agora - datetime.timedelta(days=dias)) if dias > 0 else None
 def _janela(dt):
  if limite is None:
   return True
  return (dt is not None) and (dt >= limite)
'''

NOVO = ''' agora = datetime.datetime.now()
 try:
  dias = int(b.get("dias") or 0)
 except Exception:
  dias = 0
 limite = (agora - datetime.timedelta(days=dias)) if dias > 0 else None
 fim_per = None
 # IAG-316 periodo personalizado: de/ate (AAAA-MM-DD), os dois dias inclusos
 try:
  _pde = datetime.datetime.strptime(str(b.get("de") or "")[:10], "%Y-%m-%d")
  _pate = datetime.datetime.strptime(str(b.get("ate") or "")[:10], "%Y-%m-%d")
  if _pate < _pde:
   _pde, _pate = _pate, _pde
  limite = _pde
  fim_per = _pate + datetime.timedelta(days=1)
  dias = (fim_per - _pde).days
 except Exception:
  pass
 def _janela(dt):
  if limite is None:
   return True
  return (dt is not None) and (dt >= limite) and (fim_per is None or dt < fim_per)
'''


def aplica(src, nome):
    assert src.count(ANTIGO) == 1, "trecho do periodo nao encontrado em " + nome
    return src.replace(ANTIGO, NOVO)
