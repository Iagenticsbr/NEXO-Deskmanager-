# -*- coding: utf-8 -*-
"""IAG-318 (correcoes achadas na regressao IAG-313): so o script do PDF no 8531 PARSE_Page_Html (hmg).
1) Vencedora: quando nenhuma proposta tem status "vencedora" (selecao nova grava nos eventos, nao na proposta),
   usa a OC da linha: a proposta do fornecedor da OC e a vencedora e o total vem do valor da OC.
2) Parecer: se a rodada atual nao tem parecer, procura nas rodadas anteriores (mais recente primeiro) e avisa de qual rodada e.
3) Tabela de rodadas: cabecalhos curtos e larguras fixas (nao quebra no meio da palavra); rodada antiga sem OC
   aparece "Guardada no historico" em vez de "Em andamento".
Le live3/8531/PARSE_Page_Html.txt e grava novo3/PARSE_Page_Html.txt."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live3", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read()
assert "IAG-318-LOGO" in src and "IAG-318-FIX1" not in src


def troca(a, b):
    global src
    assert src.count(a) == 1, ("ancora", src.count(a), a[:80])
    src = src.replace(a, b)


# 0) helpers: vencedora pela OC
troca("""function calc(X){var qx=X.rfq||{},qt=n(qx.qtd)||1,e=n(qx.valor),w=(X.propostas||[]).filter(function(p){return String(p.status||'').toLowerCase()==='vencedora';})[0];
 if(!w)return {est:e,venc:null};var pu=n(w.preco)||0,fu=n(w.valor_negociado);if(fu===null||String(w.valor_negociado).trim()==='')fu=pu;return {est:e,venc:w,tot:fu*qt,neg:(pu-fu)*qt};}""",
      """/* IAG-318-FIX1: vencedora = status "vencedora" ou, se nao houver, a proposta do fornecedor da OC */
function nf(s){return t(s).toLowerCase().replace(/[^a-z0-9]+/g,'');}
function achaVenc(X){var P=X.propostas||[],w=P.filter(function(p){return String(p.status||'').toLowerCase()==='vencedora';})[0];
 if(w)return w;var o=X.oc;if(!o||!o.fornecedor)return null;w=P.filter(function(p){return nf(p.fornecedor)===nf(o.fornecedor);})[0];if(w)w._oc=1;return w||null;}
function ehV(p){return String(p.status||'').toLowerCase()==='vencedora'||!!p._oc;}
function calc(X){var qx=X.rfq||{},qt=n(qx.qtd)||1,e=n(qx.valor),w=achaVenc(X);
 if(!w)return {est:e,venc:null};var pu=n(w.preco)||0,fu=n(w.valor_negociado);if(fu===null||String(w.valor_negociado).trim()==='')fu=pu;
 var tot=fu*qt;if(w._oc&&X.oc&&n(X.oc.valor))tot=n(X.oc.valor);return {est:e,venc:w,tot:tot,neg:(pu-fu)*qt};}""")

# 1) parecer: procura nas rodadas anteriores
troca("""function parecer(rfq){
 var w=(typeof W_CENTRAL!=='undefined')?W_CENTRAL:'';if(!w)return Promise.resolve(null);""",
      """function parecerTodas(D){
 var cods=[D.rfq.rfq];(D.rodadas||[]).slice().sort(function(a,b){return Number(b.rodada)-Number(a.rodada);}).forEach(function(r){if(r.rfq&&cods.indexOf(r.rfq)<0)cods.push(r.rfq);});
 var i=0;function prox(){if(i>=cods.length)return Promise.resolve(null);var c=cods[i++];return parecer(c).then(function(P){if(P&&P.existe){if(c!==D.rfq.rfq){var r=(D.rodadas||[]).filter(function(x){return x.rfq===c;})[0];P._rodada=r?r.rodada:'';}return P;}return prox();});}
 return prox();
}
function parecer(rfq){
 var w=(typeof W_CENTRAL!=='undefined')?W_CENTRAL:'';if(!w)return Promise.resolve(null);""")
troca("""Promise.all([libs(),parecer(D.rfq.rfq),itens(D)])""", """Promise.all([libs(),parecerTodas(D),itens(D)])""")
troca(""" tit('Parecer t\\u00e9cnico do requisitante');""",
      """ tit('Parecer t\\u00e9cnico do requisitante'+(P&&P._rodada?' (Rodada '+P._rodada+')':''));""")

# 2) resultado (linha unica) e tabela de propostas usam a mesma regra
troca(""" var venc=props.filter(function(p){return String(p.status||'').toLowerCase()==='vencedora';})[0];""",
      """ var venc=achaVenc(D);""")
troca("""  var pu=n(venc.preco)||0,fu=n(venc.valor_negociado);if(fu===null||String(venc.valor_negociado).trim()==='')fu=pu;
  var tot=fu*qtd,neg=(pu-fu)*qtd;""",
      """  var pu=n(venc.preco)||0,fu=n(venc.valor_negociado);if(fu===null||String(venc.valor_negociado).trim()==='')fu=pu;
  var tot=fu*qtd,neg=(pu-fu)*qtd;if(venc._oc&&oc&&n(oc.valor))tot=n(oc.valor);""")
troca("""var stp=PR.map(function(x){return String(x.p.status||'').toLowerCase();}),off=multi?1:0;""",
      """LIST.forEach(function(X){achaVenc(X);});var stp=PR.map(function(x){return ehV(x.p)?'vencedora':String(x.p.status||'').toLowerCase();}),off=multi?1:0;""")
troca("""v(p.condicao),v(p.status)];if(multi)r.unshift(String(x.i));return r;}),""",
      """v(p.condicao),(p._oc?'Vencedora (OC)':v(p.status))];if(multi)r.unshift(String(x.i));return r;}),""")

# 3) tabela de rodadas
troca("""  tab(['Rodada','Cota\\u00e7\\u00e3o','In\\u00edcio','Convidados','Responderam','Propostas','Melhor pre\\u00e7o','Situa\\u00e7\\u00e3o'],rods.map(function(r){
   return ['Rodada '+r.rodada+(String(r.rodada)===String(D.rodada_vigente)?' (vigente)':''),v(r.rfq),dt(r.data_inicio),String(r.fornecedores||0),String(r.respondidos||0),String(r.propostas||0),(r.melhor_preco?brl(r.melhor_preco):'-'),(r.oc?'OC '+t(r.oc):(r.aprovada?'Aprovada':'Em andamento'))];}),
   {columnStyles:{3:{halign:'right'},4:{halign:'right'},5:{halign:'right'},6:{halign:'right'}}});""",
      """  tab(['Rodada','Cota\\u00e7\\u00e3o','In\\u00edcio','Conv.','Resp.','Prop.','Melhor pre\\u00e7o','Situa\\u00e7\\u00e3o'],rods.map(function(r){
   var vig=String(r.rodada)===String(D.rodada_vigente);
   return ['Rodada '+r.rodada+(vig?' (vigente)':''),v(r.rfq),dt(r.data_inicio),String(r.fornecedores||0),String(r.respondidos||0),String(r.propostas||0),(r.melhor_preco?brl(r.melhor_preco):'-'),(r.oc?'OC '+t(r.oc):(r.aprovada?'Aprovada':(vig?'Em andamento':'Guardada no hist\\u00f3rico')))];}),
   {styles:{font:'helvetica',fontSize:7.5,cellPadding:1.3,textColor:ESC,lineColor:[221,227,239],lineWidth:0.2,overflow:'linebreak'},
    columnStyles:{0:{cellWidth:22},1:{cellWidth:44},2:{cellWidth:22},3:{cellWidth:11,halign:'right'},4:{cellWidth:11,halign:'right'},5:{cellWidth:11,halign:'right'},6:{cellWidth:22,halign:'right'}}});""")

# 4) espaco entre o resultado do parecer e o "por ..." (t() corta o espaco inicial)
troca("""M+doc.getTextWidth(t(rt||'Devolvido'))+1,y);y+=5;""", """M+doc.getTextWidth(t(rt||'Devolvido'))+1.8,y);y+=5;/* IAG-318-FIX1b */""")

i = src.find("/* IAG-318: report da cotacao em PDF */")
bloco = src[i:src.find("</script>", i)]
assert "print" not in bloco.lower()
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo3"), exist_ok=True)
open(os.path.join(AQUI, "novo3", "PARSE_Page_Html.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Page_Html novo3:", len(src))
