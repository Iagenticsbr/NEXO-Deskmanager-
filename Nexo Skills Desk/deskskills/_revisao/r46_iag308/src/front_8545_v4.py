# -*- coding: utf-8 -*-
"""IAG-308: v4 da tela do requisitante (Central de Compradores 8784 / hmg 8545), sobre a v3 da IAG-309:
quando Compras nao mostra precos (Regras de cotacao), o bloco Preco diz "Oculto por Compras" e um aviso explica."""
import front_8545_v3 as V3

MARCA4 = "/* IAG-308 v4 */"

CSS = V3.CSS.replace("</style>", MARCA4 + "\n.pt-oc{color:var(--faint);font-weight:600;font-style:normal}\n</style>")

JS = V3.JS
_R = [
    ("'+ptMoeda(x.preco,x.moeda)+'</b></div>",
     "'+(x.preco_oculto?'<i class=\"pt-oc\">Oculto por Compras</i>':ptMoeda(x.preco,x.moeda))+'</b></div>"),
    ("if(p.mensagem)h+='<div class=\"pt-info\"><b>Mensagem de Compras:</b> '+esc(p.mensagem)+'</div>';",
     "if(p.mensagem)h+='<div class=\"pt-info\"><b>Mensagem de Compras:</b> '+esc(p.mensagem)+'</div>';"
     "if(p.mostrar_precos==='N')h+='<div class=\"pt-info\">Compras optou por n\\u00e3o mostrar os pre\\u00e7os das propostas nesta revis\\u00e3o. Avalie a parte t\\u00e9cnica: especifica\\u00e7\\u00e3o, prazo e condi\\u00e7\\u00f5es.</div>';"),
]
for a, b in _R:
    assert JS.count(a) == 1, "trecho da tela v3 mudou (%d): %r" % (JS.count(a), a[:60])
    JS = JS.replace(a, b)


def upgrade(h):
    assert V3.MARCA3 in h and MARCA4 not in h, "tela v3 (IAG-309) nao encontrada ou v4 ja aplicada"
    assert h.count(V3.CSS) == 1 and h.count(V3.JS) == 1, "CSS/JS da v3 mudaram"
    return h.replace(V3.CSS, CSS).replace(V3.JS, JS)
