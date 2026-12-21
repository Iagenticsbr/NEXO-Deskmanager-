# -*- coding: utf-8 -*-
"""IAG-322: Tab autocompleta o comando da MIA. So o PARSE_External_MiniApp do 8533 (NEXO, hmg).
- Menu de comandos aberto: Tab completa com o comando marcado (o 1o por padrao), sem enviar.
- Detalhe do comando (variacoes): Tab completa com a 1a variacao que continua o que foi digitado.
- Shift+Tab e Tab com o menu fechado seguem o comportamento normal.
- Ajuda do /spend no menu atualizada com os filtros da IAG-321.
Le live/8533/PARSE_External_MiniApp.txt e grava novo/PARSE_External_MiniApp.txt.
aplicar(texto) tambem e usado na previa local (casca.html)."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
MARCA = "IAG-322-TAB"

TROCAS = [
    # 1) tecla Tab no menu (vale para o chat da tela inicial e o flutuante, os dois usam cmdBind)
    ("""else if(e.key==='Enter'){e.preventDefault();cmdEscolher(S)}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cmdFechar(S)}});return S}
""",
     """else if(e.key==='Enter'){e.preventDefault();cmdEscolher(S)}else if(e.key==='Tab'&&!e.shiftKey&&!e.altKey&&!e.ctrlKey&&!e.metaKey){e.preventDefault();cmdTab(S)}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cmdFechar(S)}});return S}
/* IAG-322-TAB: Tab completa o comando marcado (ou a 1a variacao que continua o texto), sem enviar */
function cmdTab(S){var c=S.lista[S.idx]||S.lista[0];if(!c)return;var v=S.inp.value||'',nv='';
if(S.det){var q=v.toLowerCase();(c.vars||[]).some(function(x){var s=String(x[0]||'');s=s.indexOf('\\u2026')>-1?s.slice(0,s.indexOf('\\u2026')):s;if(s.length>v.length&&s.toLowerCase().indexOf(q)===0){nv=s;return true}return false})}
else nv=c.h||c.c;
if(!nv||nv===v)return;S.inp.value=nv;try{S.inp.setSelectionRange(nv.length,nv.length)}catch(e){}cmdAtualizar(S);S.inp.focus()}
"""),
    # 2) dicas do menu mencionam o Tab
    ("""(S.det?'<div class="dica">Enter envia. Esc fecha.</div>':'<div class="dica">\\u2191 \\u2193 para navegar, Enter escolhe, Esc fecha. Clique numa variação para usar.</div>')""",
     """(S.det?'<div class="dica">Tab completa a variação, Enter envia, Esc fecha.</div>':'<div class="dica">\\u2191 \\u2193 para navegar, Tab completa, Enter escolhe, Esc fecha. Clique numa variação para usar.</div>')"""),
    # 3) ajuda do /spend com os filtros novos (IAG-321)
    ("""{c:'/spend',d:'Resumo e gráficos de gasto, por período e pessoa',h:'/spend ',n:'comprador',para:'Ver quanto foi gasto, por categoria, fornecedor e mês, com gráficos.',uso:'/spend [usuário] [período]',vars:[['/spend','todo o período'],""",
     """{c:'/spend',d:'Gasto com gráficos, por período, pessoa, área e categoria',h:'/spend ',n:'comprador',para:'Ver quanto foi gasto, por categoria, fornecedor e mês, com gráficos. Sem nada, mostra os filtros para escolher.',uso:'/spend [solicitante | area | categoria] [período]',vars:[['/spend','mostra os filtros: período, solicitante, área e categoria'],['/spend tudo','todo o período, sem filtro'],"""),
    ("""['/spend rodrigo 30d','só as RCs de um solicitante']],ex:'Indicadores (gasto, OCs, fornecedores) e gráficos por categoria e por mês.',dica:'/mia spend faz o mesmo.'},""",
     """['/spend rodrigo 30d','só as RCs de um solicitante'],['/spend ti','procura no solicitante, na área e na categoria'],['/spend area TI 30d','só uma área (centro de custo)'],['/spend categoria hardware','só uma categoria'],['/spend usuario','lista os solicitantes com o total'],['/spend area','lista as áreas com o total'],['/spend categoria','lista as categorias com o total']],ex:'Indicadores (gasto, OCs, fornecedores) e gráficos por categoria e por mês. Os filtros aparecem como cartões para clicar.',dica:'/mia spend faz o mesmo.'},"""),
]


def aplicar(t, conta_dica=1):
    assert MARCA not in t
    for i, (a, b) in enumerate(TROCAS):
        n = t.count(a)
        esperado = conta_dica if i == 1 else 1
        assert n == esperado, ("ancora", i, n, a[:60])
        t = t.replace(a, b)
    return t


if __name__ == "__main__":
    src = open(os.path.join(AQUI, "live", "8533", "PARSE_External_MiniApp.txt"), encoding="utf-8").read()
    assert src.count("{{") == 2  # variaveis do Desk: PARSE_MiniApp.nx_b64 e form_base64
    novo = aplicar(src)
    assert novo.count("{{") == 2
    novo.encode("cp1252")
    os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
    open(os.path.join(AQUI, "novo", "PARSE_External_MiniApp.txt"), "w", encoding="utf-8").write(novo)
    print("PARSE_External_MiniApp:", len(src), "->", len(novo))
