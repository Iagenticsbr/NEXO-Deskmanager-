"""IAG-176 FRONT (8195): apos concluir a selecao, sugerir o aprovador da faixa e permitir solicitar a
aprovacao direto da aba Selecao (chama o 8784 via webhook ADM). Patch cirurgico no PARSE_Page_Html.
"""
import sys
from dm_deploy import patch_block

APPLY = "--apply" in sys.argv
ADM_URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8784.HO82uGCsE3WPlmIRloYjzDpfDZuiH7Ehq0cNZ6LtAQxTrkv5aVePJqxd4kBOACvF"


def fn(html):
    # 1) adiciona a constante ADM junto a OPS
    anc = 'OPS="https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8495.EHY65WzBa5iMJRYuTgpdE4sAZcUsj3ihntQlI0bNSDpFck9qhyx6ujVLy4G8QbU7"'
    assert anc in html, "constante OPS nao encontrada"
    assert "ADMW=" not in html
    html = html.replace(anc, anc + ',ADMW="' + ADM_URL + '"', 1)

    # 2) apos concluir com sucesso, chama SugerirAprovadorSelecao e mostra o painel de aprovacao
    anc2 = "toast(concluir?('Sele\\u00e7\\u00e3o conclu\\u00edda \\u2014 total '+fmoney(r.total_geral)+' (em aprova\\u00e7\\u00e3o).'):('Sele\\u00e7\\u00e3o salva \\u2014 total '+fmoney(r.total_geral)+'.'));carregarSelecao();}"
    assert anc2 in html, "fim de salvarSelecao nao encontrado"
    novo = ("toast(concluir?('Sele\\u00e7\\u00e3o conclu\\u00edda \\u2014 total '+fmoney(r.total_geral)+' (em aprova\\u00e7\\u00e3o).'):('Sele\\u00e7\\u00e3o salva \\u2014 total '+fmoney(r.total_geral)+'.'));"
      "await carregarSelecao();if(concluir){nxSugerirAprovacao()}}"
      "async function nxSugerirAprovacao(){var box=el('nx_aprov_box');if(!box)return;"
      "box.style.display='block';box.innerHTML='<div class=\"spin\">Verificando al\\u00e7ada\\u2026</div>';"
      "var r=await api(ADMW,{acao:'SugerirAprovadorSelecao',chaveRFQ:DOS.rfq.rfq});"
      "box=el('nx_aprov_box');if(!box)return;"
      "if(r.ok!=='S'){box.innerHTML='<div class=\"empty\">N\\u00e3o foi poss\\u00edvel sugerir aprovador: '+esc(r.erro||'')+'</div>';return}"
      "var s={};try{s=JSON.parse(r.sugestao_json||'{}')}catch(e){}"
      "box.style.display='block';"
      "if(s.estado==='aprovada'){box.innerHTML='<div class=\"box-ok\">Sele\\u00e7\\u00e3o aprovada \\u2014 pode gerar a OC e notificar os vencedores.</div>';return}"
      "if(s.estado==='pendente'){box.innerHTML='<div class=\"callout\">Aprova\\u00e7\\u00e3o j\\u00e1 solicitada \\u2014 aguardando o aprovador.</div>';return}"
      "if(!s.exige_aprovacao){box.innerHTML='<div class=\"box-ok\">Total R$ '+esc(s.total)+' n\\u00e3o exige aprova\\u00e7\\u00e3o por al\\u00e7ada. Pode seguir para a OC.</div>';return}"
      "var opts=(s.aprovadores_elegiveis||[]).map(function(a){return '<option value=\"'+esc(a.email)+'\" data-n=\"'+esc(a.nome)+'\" '+(String(a.email).toLowerCase()===String(s.aprovador_sugerido_email||'').toLowerCase()?'selected':'')+'>'+esc(a.nome)+'</option>'}).join('');"
      "box.innerHTML='<div class=\"card\" style=\"margin-top:10px\"><h3 style=\"font-size:14px;margin:0 0 4px\">Aprova\\u00e7\\u00e3o por al\\u00e7ada de valor</h3>'+"
      "'<p class=\"sub\">Total da sele\\u00e7\\u00e3o: <b>R$ '+esc(s.total)+'</b>. Esta faixa exige aprova\\u00e7\\u00e3o. Indique quem aprova:</p>'+"
      "'<select id=\"nx_aprov_sel\" style=\"max-width:360px\">'+opts+'</select>'+"
      "'<div class=\"acao-bar\" style=\"margin-top:10px\"><button class=\"btn\" type=\"button\" onclick=\"nxSolicitarAprovacao(this)\">Solicitar aprova\\u00e7\\u00e3o</button></div></div>';}"
      "async function nxSolicitarAprovacao(btn){var sel=el('nx_aprov_sel');if(!sel||!sel.value){toast('Selecione um aprovador.',true);return}"
      "var o=sel.options[sel.selectedIndex];btn.disabled=true;"
      "var r=await api(ADMW,{acao:'SolicitarAprovacaoSelecao',chaveRFQ:DOS.rfq.rfq,aprovador:o.getAttribute('data-n'),aprovador_email:sel.value});btn.disabled=false;"
      "if(r.ok==='S'){toast('Aprova\\u00e7\\u00e3o solicitada a '+esc(o.getAttribute('data-n'))+'.');nxSugerirAprovacao()}else{toast(r.erro||'Falha.',true)}}")
    html = html.replace(anc2, novo, 1)

    # 3) container do painel de aprovacao na aba Selecao
    anc3 = "+ocCompat;recalcSel();}"
    assert anc3 in html, "montagem da aba Selecao nao encontrada"
    html = html.replace(anc3, "+ocCompat+'<div id=\\\"nx_aprov_box\\\" style=\\\"display:none;margin-top:12px\\\"></div>';recalcSel();}", 1)
    return html


patch_block("8195", "PARSE_Page_Html", fn, "iag176-front95", apply=APPLY)
print("DONE" if APPLY else "DRY-RUN ok (use --apply)")
