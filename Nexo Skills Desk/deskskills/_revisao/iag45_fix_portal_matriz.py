"""IAG-45 fix: faz MapaMatriz e SalvarSelecao (8495) enxergarem propostas do PORTAL
multi-item (IAG-46), que gravam 1 linha por PACOTE com os itens em Campo45
(dict por codigo de linha), alem do modelo legado (1 linha de proposta por linha
de RFQ, Campo26 = codigo da linha).

Patch cirurgico: injeta um indexador _pcf(props, codes) que expande as propostas
por-pacote em entradas sinteticas por (linha, fornecedor), e troca a construcao
do indice nos dois blocos. Backup antes de cada PUT; so o bloco alterado muda.

Uso:
  python iag45_fix_portal_matriz.py            # dry-run (mostra difs + node_check)
  python iag45_fix_portal_matriz.py --apply    # deploy real
"""
import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from dm_deploy import patch_block

APPLY = "--apply" in sys.argv

# helper injetado (identico nos dois blocos). Indentacao de 1 espaco (padrao dos blocos).
HELPER = (
 " def _pcf(props, codes):\n"
 "  import json as _jx\n"
 "  codes = set(str(c) for c in codes)\n"
 "  idx = {}\n"
 "  for p in props:\n"
 "   c26 = str(p.get('Campo26', ''))\n"
 "   forn = str(p.get('Campo28', '')).strip()\n"
 "   if c26 in codes:\n"
 "    idx[(c26, forn)] = p\n"
 "   itens45 = {}\n"
 "   try:\n"
 "    raw45 = _jx.loads(p.get('Campo45') or '{}')\n"
 "    if isinstance(raw45, dict) and isinstance(raw45.get('itens'), dict):\n"
 "     itens45 = raw45['itens']\n"
 "   except Exception:\n"
 "    itens45 = {}\n"
 "   for ln, dd in itens45.items():\n"
 "    ln = str(ln)\n"
 "    if ln not in codes or not isinstance(dd, dict):\n"
 "     continue\n"
 "    if (ln, forn) in idx:\n"
 "     continue\n"
 "    pv = str(dd.get('preco_unitario') or dd.get('valor_global') or dd.get('valor_hora_senior') or '').replace(',', '.')\n"
 "    prz = str(dd.get('prazo_entrega') or dd.get('lead_time') or '').strip()\n"
 "    synth = dict(p)\n"
 "    synth['Campo26'] = ln\n"
 "    if pv:\n"
 "     try:\n"
 "      synth['Campo34'] = '%.2f' % float(pv)\n"
 "      synth['Campo1'] = str(int(round(float(pv) * 100)))\n"
 "     except Exception:\n"
 "      pass\n"
 "    if prz:\n"
 "     synth['Campo29'] = prz\n"
 "    idx[(ln, forn)] = synth\n"
 "  return idx\n"
)

# --------- SalvarSelecao ---------
SEL_ANCHOR = (
 "  props = _props_pacote(H, pacote)\n"
 "  prop_por_cod_forn = {(str(p.get(\"Campo26\", \"\")), str(p.get(\"Campo28\", \"\")).strip()): p for p in props}\n"
)
SEL_NEW = (
 "  props = _props_pacote(H, pacote)\n"
 "  prop_por_cod_forn = _pcf(props, list(qtd_por_cod.keys()))\n"
)

# --------- MapaMatriz ---------
MAPA_ANCHOR = (
 "  prop_idx = {}\n"
 "  for p in props:\n"
 "   key = (str(p.get(\"Campo26\", \"\")), str(p.get(\"Campo28\", \"\")).strip())\n"
 "   prop_idx[key] = p\n"
)
MAPA_NEW = (
 "  prop_idx = _pcf(props, [str(q.get(\"Campo27\", \"\")) for q in linhas_rfq])\n"
)


def _inject_helper(src):
    # injeta o helper logo apos a 1a linha 'def logica(memoria):'
    marker = "def logica(memoria):\n"
    i = src.index(marker) + len(marker)
    return src[:i] + HELPER + src[i:]


def fix_salvarselecao(src):
    assert SEL_ANCHOR in src, "ancora SalvarSelecao nao encontrada"
    s = src.replace(SEL_ANCHOR, SEL_NEW)
    s = _inject_helper(s)
    return s


def fix_mapamatriz(src):
    assert MAPA_ANCHOR in src, "ancora MapaMatriz nao encontrada"
    s = src.replace(MAPA_ANCHOR, MAPA_NEW)
    s = _inject_helper(s)
    return s


if __name__ == "__main__":
    print("== SalvarSelecao ==")
    patch_block(8495, "PARSE_SalvarSelecao", fix_salvarselecao, "IAG45-SEL", apply=APPLY)
    print("== MapaMatriz ==")
    patch_block(8495, "PARSE_MapaMatriz", fix_mapamatriz, "IAG45-MAPA", apply=APPLY)
    print("DONE apply=%s" % APPLY)
