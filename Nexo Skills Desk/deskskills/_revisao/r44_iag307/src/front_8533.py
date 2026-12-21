# -*- coding: utf-8 -*-
"""IAG-307: patch do PARSE_External_MiniApp da casca NEXO (8238 / hmg 8533).
Item "Parecer tecnico" em Requisicoes, para todos (n:'*'), usando o frame 'minhas' (Central de Compradores) na visao
'parecer'. Nao muda build_nx nem CST_NX_FRAMES_B64."""

ANTES = "{id:'minhas',t:'Minhas requisições',ic:'layers',d:'Acompanhe e edite as suas requisições enquanto pendentes.',n:'*',f:'minhas',v:'minhas'},"
ITEM = "{id:'parecer',t:'Parecer t\\u00e9cnico',ic:'check',d:'Avalie as propostas que Compras enviou para o seu parecer t\\u00e9cnico.',n:'*',f:'minhas',v:'parecer'},"


def patch(h):
    assert "{id:'parecer'," not in h, "IAG-307 ja aplicado na casca"
    n = h.count(ANTES)
    assert n == 1, "item 'minhas' do MENU encontrado %d vezes" % n
    return h.replace(ANTES, ANTES + ITEM)
