"""IAG-177 FRONT (8195): quando a selecao esta aprovada, botao para notificar vencedores e perdedores."""
import sys
from dm_deploy import patch_block

APPLY = "--apply" in sys.argv

ANC = "if(s.estado==='aprovada'){box.innerHTML='<div class=\"box-ok\">Sele\\u00e7\\u00e3o aprovada \\u2014 pode gerar a OC e notificar os vencedores.</div>';return}"
NOVO = ("if(s.estado==='aprovada'){box.innerHTML='<div class=\"box-ok\">Sele\\u00e7\\u00e3o aprovada \\u2014 pode gerar a OC e notificar os vencedores.</div>"
  "<div class=\"acao-bar\" style=\"margin-top:10px\"><button class=\"btn\" type=\"button\" onclick=\"nxNotificarResultado(this)\">Notificar vencedores e perdedores</button></div><div id=\"nx_notif_res\"></div>';return}")

ANC3 = "async function nxSolicitarAprovacao(btn){"
JSFN = ("async function nxNotificarResultado(btn){btn.disabled=true;var box=el('nx_notif_res');if(box)box.innerHTML='<div class=\"spin\">Enviando notifica\\u00e7\\u00f5es\\u2026</div>';"
  "var r=await api(OPS,{acao:'NotificarResultado',chaveRFQ:DOS.rfq.rfq,autor:(window.NX_CTX&&window.NX_CTX.nome)||''});btn.disabled=false;"
  "if(r.ok!=='S'){if(box)box.innerHTML='<div class=\"box-err\">'+esc(r.erro||'Falha.')+'</div>';return}"
  "var det=[];try{det=JSON.parse(r.detalhe_json||'[]')}catch(e){}"
  "var modo=r.modo==='SIMULADO'?' (modo simula\\u00e7\\u00e3o \\u2014 sem SMTP configurado)':'';"
  "if(box)box.innerHTML='<div class=\"box-ok\"><b>'+esc(r.enviados)+'</b> notifica\\u00e7\\u00e3o(\\u00f5es) enviada(s)'+modo+'. '+esc(r.ja_notificados)+' j\\u00e1 notificado(s) antes.'+(det.length?('<ul style=\"margin:8px 0 0 18px\">'+det.map(function(d){return '<li>'+esc(d.fornecedor)+' \\u2014 '+esc(d.tipo||'')+' ('+esc(d.status)+')</li>'}).join('')+'</ul>'):'')+'</div>';"
  "toast(r.enviados+' notifica\\u00e7\\u00e3o(\\u00f5es) '+(r.modo==='SIMULADO'?'simulada(s)':'enviada(s)')+'.')}")


def fn(html):
    assert ANC in html, "branch aprovada nao encontrado"
    html = html.replace(ANC, NOVO, 1)
    assert ANC3 in html, "nxSolicitarAprovacao nao encontrado"
    html = html.replace(ANC3, JSFN + ANC3, 1)
    return html


patch_block("8195", "PARSE_Page_Html", fn, "iag177-front95", apply=APPLY)
print("DONE" if APPLY else "DRY-RUN ok (use --apply)")
