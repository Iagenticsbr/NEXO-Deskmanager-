# -*- coding: utf-8 -*-
"""IAG-307: patch do PARSE_Page_Html do RFQ Agent (8195 / hmg 8531).
Bloco "Parecer tecnico do requisitante" no dossie, logo abaixo do stepper: Compras solicita o parecer e le o resultado
(acao ParecerTecnico da Central de Compradores, via W_CENTRAL que a tela ja usa). So adiciona um <script> no fim;
abrirDossie e envolvido para carregar o bloco depois do dossie."""

MARCA = "/* IAG-307-PARECER-DOSSIE */"

JS = r"""<script>""" + MARCA + r"""
(function(){
var st=document.createElement('style');st.textContent='.ptd{border:1px solid rgba(6,14,40,.10);border-radius:14px;padding:12px 14px;margin:10px 0;background:#fff}.ptd-h{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-weight:600;margin-bottom:6px}.ptd-c{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600}.ptd-c.ok{background:#E4F3EA;color:#009B3A}.ptd-c.warn{background:#FAF0D6;color:#B9770E}.ptd-c.err{background:#FDEBEC;color:#D92D20}.ptd-c.pend{background:#EEF3FF;color:#0237FF}.ptd-s{font-size:12.5px;color:#4A5565;margin:4px 0}.ptd-f{border-top:1px solid rgba(6,14,40,.06);padding:6px 0;font-size:13px}.ptd-a{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}.ptd-a a{font-size:12px;background:#EEF2FB;border-radius:999px;padding:3px 10px;color:#060E28;text-decoration:none}.ptd textarea{width:100%;min-height:54px;margin:6px 0}';document.head.appendChild(st);
function W(){return (typeof W_CENTRAL!=='undefined')?W_CENTRAL:''}
function amb(){try{return String(W().split('token=')[1]||'').split('.')[0]}catch(e){return ''}}
function cx(){return (window.NX_CTX&&window.NX_CTX.ctx)||''}
function a(s){return esc(s).replace(/"/g,'&quot;')}
function url(u){u=String(u||'');return /^https:\/\//i.test(u)?u:'#'}
function rtxt(r){return r==='aprovado'?'Aprovado':(r==='aprovado_ressalvas'?'Aprovado com ressalvas':(r==='reprovado'?'Reprovado':''))}
function caixa(){var b=el('d_parecer');if(b)return b;var s=el('d_stepper');if(!s||!s.parentNode)return null;b=document.createElement('div');b.id='d_parecer';b.className='ptd';s.parentNode.insertBefore(b,s.nextSibling);return b}
function form(b,rotulo,nprops){var req=(DOS&&DOS.rfq&&(DOS.rfq.requisitante||DOS.rfq.solicitante))||'o requisitante';
if(!nprops)return '<div class="ptd-s">Quando houver propostas, voc\u00ea pode pedir a '+esc(req)+' uma avalia\u00e7\u00e3o t\u00e9cnica antes de escolher o vencedor.</div>';
return '<div class="ptd-s">Pe\u00e7a a '+esc(req)+' uma avalia\u00e7\u00e3o t\u00e9cnica das propostas. O parecer s\u00f3 orienta: n\u00e3o bloqueia a sele\u00e7\u00e3o.</div><textarea id="ptd_msg" maxlength="1000" placeholder="Mensagem opcional para o requisitante (o que avaliar, prazo etc.)"></textarea><button type="button" class="btn mini" id="ptd_btn" onclick="ptdSolicitar()">'+rotulo+'</button>'}
async function carregar(){var b=caixa();if(!b||!DOS||!DOS.rfq||!W())return;var rfq=DOS.rfq.rfq;
b.innerHTML='<div class="ptd-h">Parecer t\u00e9cnico do requisitante</div><div class="ptd-s">Carregando\u2026</div>';
var r=await api(W(),{acao:'ParecerTecnico',op:'consultar',chaveRFQ:rfq,ctx:cx()});if(!DOS||!DOS.rfq||DOS.rfq.rfq!==rfq)return;
if(r.ok!=='S'){b.innerHTML='<div class="ptd-h">Parecer t\u00e9cnico do requisitante</div><div class="ptd-s">'+esc(r.erro||'Indispon\u00edvel.')+'</div>';return}
var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}var np=(DOS.propostas||[]).length;
var h='<div class="ptd-h"><span>Parecer t\u00e9cnico do requisitante</span>';
if(!d.existe){b.innerHTML=h+'</div>'+form(b,'Solicitar parecer t\u00e9cnico',np);return}
if(d.status==='pendente'){b.innerHTML=h+'<span class="ptd-c pend">Aguardando parecer</span></div><div class="ptd-s">Pedido a '+esc(d.requisitante_nome||d.requisitante_email||'')+' em '+esc(d.solicitado_em||'')+' por '+esc(d.solicitado_por||'')+(d.ciclo>1?' (pedido '+esc(d.ciclo)+')':'')+'.</div>'+(d.mensagem?'<div class="ptd-s">Mensagem: '+esc(d.mensagem)+'</div>':'');return}
var c=d.resultado==='aprovado'?'ok':(d.resultado==='reprovado'?'err':'warn');
h+='<span class="ptd-c '+c+'">'+esc(d.resultado_txt||rtxt(d.resultado))+'</span></div><div class="ptd-s">Devolvido por '+esc(d.requisitante_nome||d.requisitante_email||'')+' em '+esc(d.devolvido_em||'')+'.</div>';
if(d.geral)h+='<div class="ptd-f"><b>Coment\u00e1rio geral:</b> '+esc(d.geral)+'</div>';
var f=d.forn||{};Object.keys(f).forEach(function(k){h+='<div class="ptd-f"><b>'+esc(f[k].fornecedor||k)+':</b> '+esc(f[k].comentario||'')+'</div>'});
var an=d.anexos||[];if(an.length){var nm={};(DOS.propostas||[]).forEach(function(p){nm[p.chave]=p.fornecedor});h+='<div class="ptd-a">'+an.map(function(x){return '<a href="'+a(url(x.url))+'" target="_blank" rel="noopener">\ud83d\udcce '+esc(x.alvo==='GERAL'?'Geral':(nm[x.alvo]||x.alvo))+': '+esc(x.nome)+'</a>'}).join('')+'</div>'}
if((d.historico||[]).length)h+='<div class="ptd-s">'+d.historico.length+' parecer(es) anterior(es) nesta cota\u00e7\u00e3o.</div>';
b.innerHTML=h+'<details style="margin-top:6px"><summary class="ptd-s" style="cursor:pointer">Pedir novo parecer</summary>'+form(b,'Solicitar novo parecer',np)+'</details>'}
window.ptdSolicitar=async function(){if(!DOS||!DOS.rfq)return;var bt=el('ptd_btn');if(bt){bt.disabled=true;bt.textContent='Enviando\u2026'}
var m=((el('ptd_msg')||{}).value||'').trim();var r=await api(W(),{acao:'ParecerTecnico',op:'solicitar',chaveRFQ:DOS.rfq.rfq,mensagem:m,ambiente:amb(),ctx:cx()});
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}toast(d.ja_pendente==='S'?'J\u00e1 existe um parecer pendente para esta cota\u00e7\u00e3o.':('Parecer solicitado a '+(d.requisitante_email||'o requisitante')+(d.notificacao==='email'?' (e-mail enviado).':' (sem SMTP: o pedido aparece no Nexo do requisitante).')))}
else{toast(r.erro||'Falha ao solicitar o parecer.',true)}carregar()};
window.ptdCarregar=carregar;
if(typeof abrirDossie==='function'){var _ad=abrirDossie;abrirDossie=async function(){var r=await _ad.apply(this,arguments);try{carregar()}catch(e){}return r}}
})();
</script>"""


def patch(h):
    assert MARCA not in h, "IAG-307 ja aplicado neste HTML"
    assert "W_CENTRAL=" in h and "async function abrirDossie(" in h and 'id="d_stepper"' in h, "pontos de ancoragem do dossie mudaram"
    n = h.count("</body>")
    assert n == 1, "</body> encontrado %d vezes" % n
    return h.replace("</body>", JS + "</body>")
