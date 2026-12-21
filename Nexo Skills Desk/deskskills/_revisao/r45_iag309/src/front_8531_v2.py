# -*- coding: utf-8 -*-
"""IAG-309: v2 do bloco de parecer no dossie do RFQ Agent (8195 / hmg 8531), sobre a v1 da IAG-307.
- pedido com prazo em dias uteis (padrao da configuracao, 0 = vence hoje)
- pendente: vencimento, selo "prazo vencido" e quantidade de lembretes
- linha do tempo do parecer (pedidos, lembretes e devolucoes de todos os ciclos)
- cartao do parecer no topo da aba Selecao (renderOC envolvido; a selecao continua liberada)
upgrade(h) troca o <script> da v1 pelo da v2."""
import front_8531 as V1

MARCA2 = "/* IAG-309-PARECER-DOSSIE-V2 */"

JS = r"""<script>""" + V1.MARCA + MARCA2 + r"""
(function(){
var st=document.createElement('style');st.textContent='.ptd{border:1px solid rgba(6,14,40,.10);border-radius:14px;padding:12px 14px;margin:10px 0;background:#fff}.ptd-h{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-weight:600;margin-bottom:6px}.ptd-c{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600}.ptd-c.ok{background:#E4F3EA;color:#009B3A}.ptd-c.warn{background:#FAF0D6;color:#B9770E}.ptd-c.err{background:#FDEBEC;color:#D92D20}.ptd-c.pend{background:#EEF3FF;color:#0237FF}.ptd-c.neu{background:#EEF2FB;color:#4A5565}.ptd-s{font-size:12.5px;color:#4A5565;margin:4px 0}.ptd-s.late{color:#D92D20;font-weight:600}.ptd-f{border-top:1px solid rgba(6,14,40,.06);padding:6px 0;font-size:13px}.ptd-a{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}.ptd-a a{font-size:12px;background:#EEF2FB;border-radius:999px;padding:3px 10px;color:#060E28;text-decoration:none}.ptd textarea{width:100%;min-height:54px;margin:6px 0}.ptd-pz{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:2px 0 8px;font-size:12.5px;color:#4A5565}.ptd-pz input{width:76px;padding:6px 8px;border:1px solid rgba(6,14,40,.14);border-radius:8px;font:inherit}.ptd-tl{list-style:none;margin:6px 0 0;padding:0 0 0 14px;border-left:2px solid rgba(6,14,40,.10)}.ptd-tl li{position:relative;padding:4px 0 8px 4px;font-size:12.5px;color:#4A5565}.ptd-tl li:before{content:"";position:absolute;left:-20px;top:8px;width:10px;height:10px;border-radius:50%;background:#C9D0DC;border:2px solid #fff}.ptd-tl li.pedido:before{background:#0237FF}.ptd-tl li.lembrete:before{background:#B9770E}.ptd-tl li.devolvido:before{background:#009B3A}.ptd-tl b{color:#060E28}.ptd details>summary{cursor:pointer}.ptd-sel{border:1px solid rgba(2,55,255,.18);background:#F7F9FF;border-radius:14px;padding:12px 14px;margin:0 0 14px}.ptd-sel.late{border-color:rgba(217,45,32,.3);background:#FFF7F6}.ptd-sel .ptd-h{margin-bottom:4px}';document.head.appendChild(st);
var PTD={rfq:'',d:null};
function W(){return (typeof W_CENTRAL!=='undefined')?W_CENTRAL:''}
function amb(){try{return String(W().split('token=')[1]||'').split('.')[0]}catch(e){return ''}}
function cx(){return (window.NX_CTX&&window.NX_CTX.ctx)||''}
function a(s){return esc(s).replace(/"/g,'&quot;')}
function url(u){u=String(u||'');return /^https:\/\//i.test(u)?u:'#'}
function rtxt(r){return r==='aprovado'?'Aprovado':(r==='aprovado_ressalvas'?'Aprovado com ressalvas':(r==='reprovado'?'Reprovado':''))}
function tom(r){return r==='aprovado'?'ok':(r==='reprovado'?'err':'warn')}
function dia(s){var m=String(s||'').match(/(\d{4})-(\d{2})-(\d{2})/);return m?(m[3]+'/'+m[2]+'/'+m[1]):''}
function quando(s){return (typeof fdate==='function')?fdate(s):esc(s||'')}
function caixa(){var b=el('d_parecer');if(b)return b;var s=el('d_stepper');if(!s||!s.parentNode)return null;b=document.createElement('div');b.id='d_parecer';b.className='ptd';s.parentNode.insertBefore(b,s.nextSibling);return b}
function prazoTxt(d){if(!d||!d.vence_em)return '';if(d.atrasado)return '<div class="ptd-s late">Prazo vencido em '+dia(d.vence_em)+' ('+esc(d.dias_atraso||0)+' dia'+((d.dias_atraso||0)>1?'s':'')+' \u00fate'+((d.dias_atraso||0)>1?'is':'l')+' de atraso)'+(d.lembretes?' \u00b7 '+d.lembretes+' lembrete'+(d.lembretes>1?'s':'')+' enviado'+(d.lembretes>1?'s':''):'')+'.</div>';
return '<div class="ptd-s">Prazo: devolver at\u00e9 <b>'+dia(d.vence_em)+'</b>'+(String(d.prazo_dias)!==''&&d.prazo_dias!=null?' ('+esc(d.prazo_dias)+' dia'+(Number(d.prazo_dias)===1?'':'s')+' \u00fate'+(Number(d.prazo_dias)===1?'l':'is')+')':'')+(d.lembretes?' \u00b7 '+d.lembretes+' lembrete'+(d.lembretes>1?'s':''):'')+'.</div>'}
function form(rotulo,nprops,pad){var req=(DOS&&DOS.rfq&&(DOS.rfq.requisitante||DOS.rfq.solicitante))||'o requisitante';
if(!nprops)return '<div class="ptd-s">Quando houver propostas, voc\u00ea pode pedir a '+esc(req)+' uma avalia\u00e7\u00e3o t\u00e9cnica antes de escolher o vencedor.</div>';
return '<div class="ptd-s">Pe\u00e7a a '+esc(req)+' uma avalia\u00e7\u00e3o t\u00e9cnica das propostas. O parecer s\u00f3 orienta: n\u00e3o bloqueia a sele\u00e7\u00e3o.</div><textarea id="ptd_msg" maxlength="1000" placeholder="Mensagem opcional para o requisitante (o que avaliar, pontos de aten\u00e7\u00e3o etc.)"></textarea>'+
'<div class="ptd-pz"><label for="ptd_prazo" style="margin:0">Prazo para devolver</label><input type="number" id="ptd_prazo" min="0" max="30" value="'+a(pad==null?3:pad)+'"><span>dias \u00fateis (0 = hoje). Depois do prazo, a rotina das 08:00 lembra o requisitante uma vez por dia \u00fatil.</span></div>'+
'<button type="button" class="btn mini" id="ptd_btn" onclick="ptdSolicitar()">'+rotulo+'</button>'}
function linha(d){var L=d.linha_do_tempo||[];if(!L.length)return '';
return '<details style="margin-top:8px"><summary class="ptd-s">Hist\u00f3rico do parecer ('+L.length+')</summary><ul class="ptd-tl">'+L.map(function(x){var t='';
if(x.tipo==='pedido')t='<b>Pedido'+(x.ciclo>1?' '+esc(x.ciclo):'')+'</b> por '+esc(x.por||'Compras')+' \u00b7 prazo at\u00e9 '+dia(x.vence_em)+(x.mensagem?' \u00b7 \u201c'+esc(x.mensagem)+'\u201d':'');
else if(x.tipo==='lembrete')t='<b>Lembrete</b> ao requisitante'+(x.dias_atraso?' ('+esc(x.dias_atraso)+' dia'+(x.dias_atraso>1?'s':'')+' de atraso)':' (vence hoje)')+' \u00b7 '+(x.via==='email'?'e-mail enviado':(x.via==='simulado'?'sem SMTP: registrado no Nexo':esc(x.via||'')));
else t='<b>Devolvido</b>: '+esc(x.resultado_txt||rtxt(x.resultado))+' por '+esc(x.por||'')+(x.no_prazo===false?' \u00b7 fora do prazo':' \u00b7 no prazo');
return '<li class="'+esc(x.tipo)+'">'+quando(x.quando)+' \u00b7 '+t+'</li>'}).join('')+'</ul></details>'}
function corpoDevolvido(d){var h='';if(d.geral)h+='<div class="ptd-f"><b>Coment\u00e1rio geral:</b> '+esc(d.geral)+'</div>';
var f=d.forn||{};Object.keys(f).forEach(function(k){h+='<div class="ptd-f"><b>'+esc(f[k].fornecedor||k)+':</b> '+esc(f[k].comentario||'')+'</div>'});
var an=d.anexos||[];if(an.length){var nm={};(DOS.propostas||[]).forEach(function(p){nm[p.chave]=p.fornecedor});h+='<div class="ptd-a">'+an.map(function(x){return '<a href="'+a(url(x.url))+'" target="_blank" rel="noopener">\ud83d\udcce '+esc(x.alvo==='GERAL'?'Geral':(nm[x.alvo]||x.alvo))+': '+esc(x.nome)+'</a>'}).join('')+'</div>'}
return h}
function selCard(){var box=el('tb_oc');if(!box)return;var old=el('ptd_sel');if(old&&old.parentNode)old.parentNode.removeChild(old);
if(!DOS||!DOS.rfq||PTD.rfq!==DOS.rfq.rfq||!PTD.d||!PTD.d.existe)return;var d=PTD.d,h='';
if(d.status==='pendente'){h='<div class="ptd-sel'+(d.atrasado?' late':'')+'" id="ptd_sel"><div class="ptd-h"><span>Parecer t\u00e9cnico do requisitante</span><span class="ptd-c '+(d.atrasado?'err':'pend')+'">'+(d.atrasado?'Prazo vencido':'Aguardando parecer')+'</span></div>'+
'<div class="ptd-s">'+esc(d.requisitante_nome||d.requisitante_email||'O requisitante')+' ainda n\u00e3o devolveu o parecer'+(d.vence_em?(d.atrasado?' (prazo venceu em '+dia(d.vence_em)+')':'; prazo at\u00e9 '+dia(d.vence_em)):'')+'. Voc\u00ea pode escolher o vencedor mesmo assim.</div></div>'}
else{h='<div class="ptd-sel" id="ptd_sel"><div class="ptd-h"><span>Parecer t\u00e9cnico do requisitante</span><span class="ptd-c '+tom(d.resultado)+'">'+esc(d.resultado_txt||rtxt(d.resultado))+'</span></div>'+
'<div class="ptd-s">Devolvido por '+esc(d.requisitante_nome||d.requisitante_email||'')+' em '+quando(d.devolvido_em)+'. Considere o parecer antes de escolher o vencedor.</div>'+corpoDevolvido(d)+'</div>'}
box.insertAdjacentHTML('afterbegin',h)}
async function carregar(){var b=caixa();if(!b||!DOS||!DOS.rfq||!W())return;var rfq=DOS.rfq.rfq;
b.innerHTML='<div class="ptd-h">Parecer t\u00e9cnico do requisitante</div><div class="ptd-s">Carregando\u2026</div>';
var r=await api(W(),{acao:'ParecerTecnico',op:'consultar',chaveRFQ:rfq,ctx:cx()});if(!DOS||!DOS.rfq||DOS.rfq.rfq!==rfq)return;
if(r.ok!=='S'){PTD={rfq:rfq,d:null};selCard();b.innerHTML='<div class="ptd-h">Parecer t\u00e9cnico do requisitante</div><div class="ptd-s">'+esc(r.erro||'Indispon\u00edvel.')+'</div>';return}
var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}PTD={rfq:rfq,d:d};selCard();var np=(DOS.propostas||[]).length;var pad=d.prazo_padrao;
var h='<div class="ptd-h"><span>Parecer t\u00e9cnico do requisitante</span>';
if(!d.existe){b.innerHTML=h+'</div>'+form('Solicitar parecer t\u00e9cnico',np,pad);return}
if(d.status==='pendente'){b.innerHTML=h+'<span class="ptd-c '+(d.atrasado?'err':'pend')+'">'+(d.atrasado?'Prazo vencido':'Aguardando parecer')+'</span></div><div class="ptd-s">Pedido a '+esc(d.requisitante_nome||d.requisitante_email||'')+' em '+quando(d.solicitado_em)+' por '+esc(d.solicitado_por||'')+(d.ciclo>1?' (pedido '+esc(d.ciclo)+')':'')+'.</div>'+prazoTxt(d)+(d.mensagem?'<div class="ptd-s">Mensagem: '+esc(d.mensagem)+'</div>':'')+linha(d);return}
h+='<span class="ptd-c '+tom(d.resultado)+'">'+esc(d.resultado_txt||rtxt(d.resultado))+'</span></div><div class="ptd-s">Devolvido por '+esc(d.requisitante_nome||d.requisitante_email||'')+' em '+quando(d.devolvido_em)+'.</div>'+corpoDevolvido(d);
if((d.historico||[]).length)h+='<div class="ptd-s">'+d.historico.length+' parecer(es) anterior(es) nesta cota\u00e7\u00e3o.</div>';
b.innerHTML=h+linha(d)+'<details style="margin-top:6px"><summary class="ptd-s">Pedir novo parecer</summary>'+form('Solicitar novo parecer',np,pad)+'</details>'}
window.ptdSolicitar=async function(){if(!DOS||!DOS.rfq)return;var pz=((el('ptd_prazo')||{}).value||'').trim();
if(pz!==''&&(!/^\d+$/.test(pz)||Number(pz)>30)){toast('Prazo: informe de 0 a 30 dias \u00fateis.',true);return}
var bt=el('ptd_btn');if(bt){bt.disabled=true;bt.textContent='Enviando\u2026'}
var m=((el('ptd_msg')||{}).value||'').trim();var r=await api(W(),{acao:'ParecerTecnico',op:'solicitar',chaveRFQ:DOS.rfq.rfq,mensagem:m,prazo_dias:pz,ambiente:amb(),ctx:cx()});
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}toast(d.ja_pendente==='S'?'J\u00e1 existe um parecer pendente para esta cota\u00e7\u00e3o.':('Parecer solicitado a '+(d.requisitante_email||'o requisitante')+' com prazo at\u00e9 '+dia(d.vence_em)+(d.notificacao==='email'?' (e-mail enviado).':' (sem SMTP: o pedido aparece no Nexo do requisitante).')))}
else{if(bt){bt.disabled=false;bt.textContent='Solicitar parecer t\u00e9cnico'}toast(r.erro||'Falha ao solicitar o parecer.',true)}carregar()};
window.ptdCarregar=carregar;
if(typeof abrirDossie==='function'){var _ad=abrirDossie;abrirDossie=async function(){var r=await _ad.apply(this,arguments);try{carregar()}catch(e){}return r}}
if(typeof renderOC==='function'){var _ro=renderOC;renderOC=function(){var r=_ro.apply(this,arguments);try{selCard()}catch(e){}return r}}
})();
</script>"""


def patch(h):
    """Instalacao nova (sem a v1)."""
    return upgrade(V1.patch(h))


def upgrade(h):
    assert MARCA2 not in h, "IAG-309 v2 ja aplicado no dossie"
    assert h.count(V1.JS) == 1, "script da v1 nao encontrado"
    assert "function renderOC(" in h and 'id="tb_oc"' in h, "aba Selecao (renderOC/tb_oc) mudou"
    return h.replace(V1.JS, JS)
