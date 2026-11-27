import sys, re
from dm_deploy import patch_block
import b2_front_8195 as FE

APPLY = "--apply" in sys.argv

# exact anchors extracted earlier (b2_fn_*.txt)
OLD_MAPA = ("function renderMapaTab(){var box=el('tb_mapa');if(!box)return;box.innerHTML=mapaCta()+'<div id=\"mapa_tab_inner\"></div>"
"<h2 style=\"font-size:14px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)\">Insights de negociação (IA)</h2>"
"<div id=\"tb_insights_embed\"></div>';var origem=el('tb_prop');var mapaBoxOrig=document.getElementById('mapa_box');"
"if(mapaBoxOrig){el('mapa_tab_inner').appendChild(mapaBoxOrig)}var insightsOrig=el('tb_insights');"
"if(insightsOrig){el('tb_insights_embed').innerHTML=insightsOrig.innerHTML}}")

OLD_OC = ("function renderOC(){var q=DOS.rfq,oc=DOS.oc,h='';if(oc){h='<dl class=\"kv\"><div><dt>OC</dt><dd>'+esc(oc.oc)+'</dd></div>"
"<div><dt>Status</dt><dd>'+chipStatus(oc.status)+'</dd></div><div><dt>Fornecedor</dt><dd>'+esc(oc.fornecedor)+'</dd></div>"
"<div><dt>Valor</dt><dd>'+fmoney(oc.valor)+'</dd></div><div><dt>Gerada em</dt><dd>'+fdate(oc.gerada_em)+'</dd></div>"
"<div><dt>Enviada ao ERP</dt><dd>'+fdate(oc.enviada_em)+'</dd></div></dl>';"
"if(oc.resposta_erp)h+='<div class=\"callout\"><b>Retorno ERP:</b> '+esc(oc.resposta_erp)+'</div>';"
"if((oc.status||'')!=='Enviada ao ERP')h+='<div class=\"acao-bar\"><button class=\"btn\" onclick=\"enviarERP(\\''+esc(oc.oc)+'\\',this)\">Enviar ao ERP</button></div>';"
"h+='<details style=\"margin-top:12px\"><summary class=\"sub\" style=\"cursor:pointer\">Payload da OC (JSON enviado ao ERP)</summary>"
"<pre style=\"background:var(--cinza);border-radius:8px;padding:12px;font-size:12px;overflow:auto;margin-top:8px;white-space:pre-wrap;word-break:break-word\">'+esc(formatPayload(oc.payload))+'</pre></details>';}"
" else if((q.status||'').toLowerCase()==='cotacao aprovada'){h='<div class=\"empty\">Cotação aprovada. Empacote a OC para consolidar RC + RFQ + proposta vencedora.</div>"
"<div class=\"acao-bar\" style=\"justify-content:center\"><input id=\"oc_aprovador\" type=\"text\" placeholder=\"Nome do responsável\" maxlength=\"60\">"
"<button class=\"btn\" onclick=\"empacotar(this)\">Empacotar OC</button></div>';} else {h='<div class=\"empty\">A OC é liberada após a aprovação de uma cotação vencedora na aba Propostas.</div>';}el('tb_oc').innerHTML=h;}")


def fn(html):
    assert html.count(OLD_MAPA) == 1, "anchor renderMapaTab %d" % html.count(OLD_MAPA)
    assert html.count(OLD_OC) == 1, "anchor renderOC %d" % html.count(OLD_OC)
    assert html.count("</style>") == 1, "style anchor"
    out = html.replace(OLD_MAPA, FE.NEW_MAPA)
    out = out.replace(OLD_OC, FE.NEW_OC)
    out = out.replace("</style>", FE.CSS + "</style>", 1)
    return out

patch_block("8195", "PARSE_Page_Html", fn, "B2-FE-mapa-sel", apply=APPLY)
