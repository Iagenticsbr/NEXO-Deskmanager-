"""IAG-35 - Parte 2: renderTabela() com agrupamento + expansao. Continua do
estado salvo pela parte 1.

Uso: python _iag35_p2_render_css.py
"""
import json, pickle

with open("_iag35_fluxo_parcial.pkl", "rb") as f:
    fluxo = pickle.load(f)

log = []
def L(m):
    log.append(m)
    print(m)

blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
html = ph["jsonata"]
len_antes = len(html)

ANCORA_RENDER = (
    "function renderTabela(){\n"
    "var lista=dadosFiltrados();\n"
    "var tbl=document.getElementById('tbl_chamados');\n"
    "var linhas='';\n"
    "for(var i=0;i<lista.length;i++){\n"
    "var c=lista[i];\n"
    "linhas+='<tr id=\"linha_'+esc(c.Chave)+'\"><td class=\"col-chave\" data-l=\"Chave\"><span class=\"chave\">'+esc(c.Campo26)+'</span></td><td data-l=\"Item\" title=\"'+esc(c.Campo27)+'\">'+esc(c.Campo27)+'</td><td class=\"center\" data-l=\"Qtd\">'+esc(c.Campo28)+'</td><td data-l=\"Urgência\">'+badgeUrg(c.Campo29)+'</td><td class=\"num\" data-l=\"Valor estimado\">'+moeda(c.Campo30)+'</td><td data-l=\"Centro de custo\" title=\"'+esc(c.Campo31)+'\">'+esc(c.Campo31)+'</td><td data-l=\"Solicitante\" title=\"'+esc(c.Campo32)+'\">'+esc(c.Campo32)+'</td><td data-l=\"Status\">'+badgeStatus(c.Campo33)+'</td><td class=\"col-classificacao\" data-l=\"Classificação\">'+badgeClassificacao(c)+'</td><td class=\"c-acao\">'+celulaAcoes(c)+'</td></tr>';\n"
    "}\n"
    "if(!lista.length) linhas='<tr><td class=\"c-vazio\" colspan=\"10\"><div class=\"sem-resultado\">Nenhuma requisição encontrada para os filtros aplicados.</div></td></tr>';\n"
    "tbl.innerHTML='<thead>'+CABECALHO+'</thead><tbody>'+linhas+'</tbody>';\n"
    "var cnt=document.getElementById('count_reqs');\n"
    "if(cnt) cnt.textContent=(lista.length===DADOS.length)?DADOS.length+(DADOS.length===1?' registro':' registros'):lista.length+' de '+DADOS.length+' registros';\n"
    "}\n"
)
assert html.count(ANCORA_RENDER) == 1, "ancora de renderTabela nao encontrada (ou nao e unica)"
NOVO_RENDER = (
    "function renderTabela(){\n"
    "var grupos=pacotesFiltradosOrdenados();\n"
    "var tbl=document.getElementById('tbl_chamados');\n"
    "var linhas='';\n"
    "for(var i=0;i<grupos.length;i++){\n"
    "var g=grupos[i];\n"
    "var c=g.itens[0];\n"
    "var nomeItem=g.itens.length>1?(esc(c.Campo27)+' <span class=\"badge-mais\">+'+(g.itens.length-1)+' item'+(g.itens.length>2?'s':'')+'</span>'):esc(c.Campo27);\n"
    "var qtdTotal=g.itens.reduce(function(s,x){return s+(Number(x.Campo28)||0)},0);\n"
    "var expandBtn=g.itens.length>1?('<button class=\"linha sec\" onclick=\"toggleExpand(\\''+esc(g.pacote)+'\\')\">Expandir</button>'):'';\n"
    "linhas+='<tr id=\"linha_'+esc(g.pacote)+'\"><td class=\"col-chave\" data-l=\"Pacote\"><span class=\"chave\">'+esc(g.pacote)+'</span></td><td data-l=\"Item\" title=\"'+esc(c.Campo27)+'\">'+nomeItem+'</td><td class=\"center\" data-l=\"Qtd\">'+esc(qtdTotal)+'</td><td data-l=\"Urgência\">'+badgeUrg(g.urgencia_max)+'</td><td class=\"num\" data-l=\"Valor estimado\">'+moeda(g.valor_total)+'</td><td data-l=\"Centro de custo\" title=\"'+esc(g.centro_custo)+'\">'+esc(g.centro_custo)+'</td><td data-l=\"Solicitante\" title=\"'+esc(g.solicitante)+'\">'+esc(g.solicitante)+'</td><td data-l=\"Data\">'+fdataSimples(g.data_mais_recente)+'</td><td data-l=\"Status\">'+badgeStatus(g.status)+'</td><td class=\"c-acao\">'+expandBtn+' '+celulaAcoesPacote(g)+'</td></tr>';\n"
    "if(g.itens.length>1){\n"
    "linhas+='<tr id=\"expand_'+esc(g.pacote)+'\" class=\"linha-expand\" style=\"display:none\"><td colspan=\"10\"><div class=\"itens-pacote\">'+g.itens.map(function(it){return '<div class=\"item-pacote-row\"><span class=\"chave-mini\">'+esc(it.Campo26)+'</span><span>'+esc(it.Campo27)+'</span><span>Qtd '+esc(it.Campo28)+'</span><span>'+moeda(it.Campo30)+'</span>'+badgeClassificacao(it)+' '+celulaAcoes(it)+'</div>';}).join('')+'</div></td></tr>';\n"
    "}\n"
    "}\n"
    "if(!grupos.length) linhas='<tr><td class=\"c-vazio\" colspan=\"10\"><div class=\"sem-resultado\">Nenhuma requisição encontrada para os filtros aplicados.</div></td></tr>';\n"
    "tbl.innerHTML='<thead>'+CABECALHO+'</thead><tbody>'+linhas+'</tbody>';\n"
    "var cnt=document.getElementById('count_reqs');\n"
    "if(cnt) cnt.textContent=grupos.length+(grupos.length===1?' requisição':' requisições');\n"
    "}\n"
    "function toggleExpand(pacote){\n"
    "var row=document.getElementById('expand_'+pacote);\n"
    "if(!row)return;\n"
    "var show=row.style.display==='none';\n"
    "row.style.display=show?'table-row':'none';\n"
    "var btn=document.querySelector('#linha_'+pacote+' button.sec');\n"
    "if(btn)btn.textContent=show?'Recolher':'Expandir';\n"
    "}\n"
    "function fdataSimples(s){\n"
    "if(!s)return '—';\n"
    "var m=String(s).match(/(\\d{4})-(\\d{2})-(\\d{2})/);\n"
    "return m?(m[3]+'/'+m[2]+'/'+m[1]):esc(s);\n"
    "}\n"
    "function celulaAcoesPacote(g){\n"
    "if(g.itens.length===1) return celulaAcoes(g.itens[0]);\n"
    "var temAnalise=g.itens.some(function(x){return !!x.Campo54});\n"
    "return temAnalise?('<button class=\"linha sec\" onclick=\"verAnalisePacote(\\''+esc(g.pacote)+'\\')\">Ver análises</button>'):'<span class=\"sub\">—</span>';\n"
    "}\n"
    "function verAnalisePacote(pacote){\n"
    "var g=pacotesFiltradosOrdenados().find(function(x){return x.pacote===pacote});\n"
    "if(!g)return;\n"
    "var primeiro=g.itens.find(function(x){return x.Campo54})||g.itens[0];\n"
    "verAnalise(primeiro.Chave);\n"
    "}\n"
)
assert html.count(NOVO_RENDER) == 0
html2 = html.replace(ANCORA_RENDER, NOVO_RENDER, 1)
assert html2 != html
html = html2
L("PASSO 3 OK: renderTabela() reescrita com agrupamento + expansao")

ph["jsonata"] = html
L("Tamanho PARSE_Page_Html: antes=%d depois=%d" % (len_antes, len(html)))

open("_iag35_p2_render_parcial.txt", "w", encoding="utf-8").write("\n".join(log))
with open("_iag35_fluxo_parcial2.pkl", "wb") as f:
    pickle.dump(fluxo, f)
print("Estado salvo para o proximo script (CSS)")
