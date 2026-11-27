"""8162 (Alcada): lista em cards no estilo da tela de RFQ, cabecalho enxuto, sem duplicar o relatorio na pagina."""
import sys
from dm_deploy import patch_block

CSS = """
.page{max-width:1180px;padding:18px 24px 60px}
.page-head.slim{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.page-head.slim h1{font-size:1.15rem;font-weight:700;margin:0;letter-spacing:-.01em}
.page-head.slim .count{font-size:12.5px;color:var(--faint);font-weight:500}
.page-head.slim .sp{flex:1}
.page-head.slim button{padding:7px 14px;font-size:12.5px}
.filtros2{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}
.filtros2 input,.filtros2 select{padding:9px 13px;border:1px solid var(--line);border-radius:var(--r-sm);font-size:13.5px;background:var(--white);font-family:var(--font);color:var(--escuro)}
.filtros2 input{flex:1;min-width:220px}
.filtros2 input:focus,.filtros2 select:focus{outline:none;border-color:var(--vibrante);box-shadow:0 0 0 3px rgba(2,55,255,.1)}
.filtros2 .limpar{background:transparent;color:var(--muted);border:1px solid var(--line);padding:9px 14px;font-size:13px}
.rc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:14px;align-items:start}
.rc-card{border:1px solid var(--line);border-radius:var(--r-sm);padding:16px;background:var(--white);transition:.15s;display:flex;flex-direction:column;gap:10px}
.rc-card:hover{box-shadow:0 10px 30px rgba(6,14,40,.09);border-color:var(--claro);transform:translateY(-1px)}
.rc-top{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.rc-top .code{font-weight:700;font-size:12.5px;color:var(--faint);letter-spacing:.02em;overflow:hidden;text-overflow:ellipsis;max-width:60%;white-space:nowrap}
.rc-item{font-size:14.5px;font-weight:600;color:var(--escuro);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;line-height:1.4;min-height:2.8em}
.rc-meta{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}
.rc-meta .val{font-weight:700;color:var(--escuro);font-variant-numeric:tabular-nums}
.rc-who{font-size:12px;color:var(--faint);line-height:1.5;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rc-foot{display:flex;gap:8px;align-items:center;justify-content:flex-end;border-top:1px solid var(--line-soft);padding-top:10px;margin-top:2px}
.rc-foot .sub{font-size:12px;color:var(--faint);margin-right:auto}
.rc-items{display:none;flex-direction:column;gap:6px}
.rc-items.aberto{display:flex}
.rc-items .item-pacote-row{padding:7px 9px;font-size:12px}
@media(max-width:640px){.page{padding:14px 12px 50px}.rc-grid{grid-template-columns:1fr}}
"""

HEAD_OLD_A = '<div class="page-head">'
HEAD_OLD_B = '<div id="resultados"></div>'
HEAD_NEW = """<div class="page-head slim">
<h1>Requisições e alçada</h1><span class="count" id="count_reqs"></span><span class="sp"></span><span class="count" id="ultima_atualizacao"></span><button class="sec" id="btn_atualizar" onclick="atualizarDados()">Atualizar</button>
</div>
<div class="filtros2">
<input type="text" id="f_busca" placeholder="Buscar por pacote, item, solicitante ou centro de custo…" aria-label="Buscar" oninput="filtrar()">
<select id="f_urgencia" aria-label="Urgência" onchange="filtrar()"><option value="">Todas as urgências</option></select>
<select id="f_centro" aria-label="Centro de custo" onchange="filtrar()"><option value="">Todos os centros</option></select>
<select id="f_status" aria-label="Status" onchange="filtrar()"><option value="">Todos os status</option></select>
<button class="limpar" type="button" onclick="limparFiltros()">Limpar</button>
</div>
<div class="rc-grid" id="lista_cards" aria-live="polite"></div>
"""

RENDER_NOVO = """function renderTabela(){
var grupos=pacotesFiltradosOrdenados();
var box=document.getElementById('lista_cards');
var html='';
for(var i=0;i<grupos.length;i++){
var g=grupos[i];
var c=g.itens[0];
var multi=g.itens.length>1;
var qtdTotal=g.itens.reduce(function(s,x){return s+(Number(x.Campo28)||0)},0);
var temAnalise=g.itens.some(function(x){return !!x.Campo54});
var pid=esc(g.pacote);
var nome=esc(c.Campo27)+(multi?' <span class="badge-mais">+'+(g.itens.length-1)+' item'+(g.itens.length>2?'s':'')+'</span>':'');
var acoes='';
if(multi) acoes+='<button class="linha sec" data-ex="'+pid+'" onclick="toggleExpand(\\''+pid+'\\')">Ver itens</button>';
acoes+=temAnalise?('<button class="linha" onclick="'+(multi?'verAnalisePacote':'verAnalise')+'(\\''+(multi?pid:esc(c.Chave))+'\\')">Ver análise</button>'):'';
var rodape=(temAnalise?'':'<span class="sub">Sem análise ainda</span>')+acoes;
html+='<article class="rc-card" id="linha_'+pid+'"><div class="rc-top"><span class="code" title="'+pid+'">'+pid+'</span>'+badgeStatus(g.status)+'</div>'+
'<div class="rc-item" title="'+esc(c.Campo27)+'">'+nome+'</div>'+
'<div class="rc-meta"><span>Qtd '+esc(qtdTotal)+'</span><span class="val">'+moeda(g.valor_total)+'</span>'+badgeUrg(g.urgencia_max)+'</div>'+
'<div class="rc-who" title="'+esc(g.solicitante)+' · '+esc(g.centro_custo)+'">'+esc(g.solicitante||'—')+' · CC '+esc(g.centro_custo||'—')+' · '+fdataSimples(g.data_mais_recente)+'</div>'+
(multi?'<div class="rc-items" id="expand_'+pid+'">'+g.itens.map(function(it){return '<div class="item-pacote-row"><span class="chave-mini">'+esc(it.Campo26)+'</span><span>'+esc(it.Campo27)+'</span><span>Qtd '+esc(it.Campo28)+'</span><span>'+moeda(it.Campo30)+'</span></div>';}).join('')+'</div>':'')+
'<div class="rc-foot">'+rodape+'</div></article>';
}
if(!grupos.length) html='<div class="sem-resultado" style="grid-column:1/-1">Nenhuma requisição encontrada para os filtros aplicados.</div>';
box.innerHTML=html;
var cnt=document.getElementById('count_reqs');
if(cnt) cnt.textContent=grupos.length+(grupos.length===1?' requisição':' requisições');
}
function toggleExpand(pacote){
var row=document.getElementById('expand_'+pacote);
if(!row)return;
var show=!row.classList.contains('aberto');
row.classList.toggle('aberto',show);
var btn=document.querySelector('#linha_'+pacote+' button[data-ex]');
if(btn)btn.textContent=show?'Ocultar itens':'Ver itens';
}
"""


def patch(h):
    a = h.index(HEAD_OLD_A)
    b = h.index(HEAD_OLD_B)
    h = h[:a] + HEAD_NEW + h[b:]
    assert h.count("</style>") >= 1
    h = h.replace("</style>", CSS + "</style>", 1)
    a = h.index("function renderTabela(){")
    b = h.index("function fdataSimples(s){")
    h = h[:a] + RENDER_NOVO + h[b:]
    for old, new in (("'Todas');\npreencher('f_centro'", "'Todas as urgências');\npreencher('f_centro'"),):
        pass
    h = h.replace("distintos('Campo29'), 'Todas')", "distintos('Campo29'), 'Todas as urgências')")
    h = h.replace("distintos('Campo31'), 'Todos')", "distintos('Campo31'), 'Todos os centros')")
    h = h.replace("return t.indexOf('aprovado')===-1&&t.indexOf('reprovado')===-1}), 'Todos')", "return t.indexOf('aprovado')===-1&&t.indexOf('reprovado')===-1}), 'Todos os status')")
    assert "Todos os status')" in h and "Todas as urgências')" in h
    # relatorio so no modal (sem card duplicado na pagina)
    a = "var id='resultado_'+chave;\nvar bloco='<div id=\"'+id+'\" class=\"card resultado\">'+htmlFooter+'</div>';\nvar existente=document.getElementById(id);\nif(existente) existente.outerHTML=bloco;\nelse document.getElementById('resultados').insertAdjacentHTML('afterbegin', bloco);\n"
    assert h.count(a) == 1
    h = h.replace(a, "")
    a = "var htmlFooter=corpo.html + (corpo.interativo ? barraDecisao(chave, '') : '');\n"
    assert h.count(a) == 1
    h = h.replace(a, "")
    return h


if __name__ == "__main__":
    patch_block("8162", "PARSE_Page_Html", patch, "REV-ALC-CARDS", apply="--apply" in sys.argv)
