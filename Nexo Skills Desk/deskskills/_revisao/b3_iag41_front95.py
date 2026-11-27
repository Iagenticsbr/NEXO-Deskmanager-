"""IAG-41 FRONT (8195): editor de template com pre-visualizacao lado a lado (texto <-> HTML),
MIA (gerar a partir de frase, melhorar clareza/tom, inserir variaveis) e validacao no salvar
(link da proposta + variaveis obrigatorias + bloco de resposta direta IAG-180). Patch no PARSE_Page_Html.
"""
import sys
from dm_deploy import patch_block

APPLY = "--apply" in sys.argv

# 1) troca a dica de placeholders por: botoes de variavel + MIA + preview lado a lado
ANC_HINT = '<p class="sub" style="margin-top:6px">Placeholders: {fornecedor} {item} {qtd} {rfq} {prazo} {link}. O botão do portal é incluído automaticamente.</p>'
NOVO_HINT = ('<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">'
  '<span class="sub" style="width:100%">Inserir variável:</span>'
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{fornecedor}')\">fornecedor</button>"
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{rfq}')\">RFQ</button>"
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{prazo}')\">Responder até</button>"
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{item}')\">item</button>"
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{qtd}')\">qtd</button>"
  "<button type=\"button\" class=\"btn ghost mini\" onclick=\"tplVar('{link}')\">link mágico</button>"
  '</div>'
  '<div class="mia-tpl" style="margin-top:10px;border:1px solid var(--claro,#A9DBFF);border-radius:10px;padding:10px 12px;background:#F7FBFF">'
  '<div style="font-weight:600;font-size:12.5px;margin-bottom:6px">MIA — assistente de template</div>'
  '<input id="t_mia_desc" type="text" placeholder="Descreva o e-mail em uma frase (ex.: convite cordial para cotar 100 notebooks)" style="margin-bottom:6px">'
  '<div style="display:flex;gap:6px;flex-wrap:wrap">'
  '<button type="button" class="btn mini" onclick="tplMia(\'gerar\',this)">Gerar com a MIA</button>'
  '<button type="button" class="btn sec mini" onclick="tplMia(\'melhorar\',this)">Melhorar clareza/tom</button>'
  '</div><div id="t_mia_avisos" style="margin-top:6px"></div></div>'
  '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px" class="tpl-split">'
  '<div><label>Texto (HTML)</label></div><div><label>Pré-visualização</label></div></div>'
  '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px" class="tpl-split2">'
  '<div><div id="t_prev" style="border:1px solid var(--line,#e5e9f2);border-radius:8px;padding:12px;min-height:160px;background:#fff;font-size:13px;overflow:auto"></div></div></div>'
  '<p class="sub" style="margin-top:4px">Variáveis obrigatórias: {fornecedor}, {rfq} e {link}. O bloco de resposta direta é garantido no salvamento.</p>')


# 2) salvarTpl ganha validacao antes de salvar
ANC_SAVE = "async function salvarTpl(){var nome=el('t_nome').value.trim();if(!nome){toast('Informe o nome do template.',true);return}var r=await api(OPS,{acao:'SalvarTemplate',chave:el('t_chave').value,nome:nome,categoria:el('t_cat').value.trim()||'Geral',assunto:el('t_assunto').value.trim(),corpo:el('t_corpo').value,ativo:'S'});"
NOVO_SAVE = ("async function salvarTpl(){var nome=el('t_nome').value.trim();if(!nome){toast('Informe o nome do template.',true);return}"
  "var vcorpo=el('t_corpo').value,vass=el('t_assunto').value.trim();"
  "var vv=await api(OPS,{acao:'ValidarTemplateEmail',corpo:vcorpo,assunto:vass});"
  "if(vv.ok==='S'&&vv.valido!=='S'){var falt=[];try{falt=JSON.parse(vv.faltando_json||'[]')}catch(e){}"
  "if(!confirm('O template esta incompleto: falta '+falt.join(', ')+'. Deseja completar automaticamente com a MIA antes de salvar? (Cancelar = salvar assim mesmo)')){}"
  "else{var g=await api(OPS,{acao:'GerarTemplateEmail',modo:'melhorar',corpo:vcorpo,assunto:vass});if(g.ok==='S'){el('t_corpo').value=g.corpo;if(g.assunto)el('t_assunto').value=g.assunto;tplPreview();toast('Template completado pela MIA. Revise e salve novamente.');return}}}"
  "var r=await api(OPS,{acao:'SalvarTemplate',chave:el('t_chave').value,nome:nome,categoria:el('t_cat').value.trim()||'Geral',assunto:el('t_assunto').value.trim(),corpo:el('t_corpo').value,ativo:'S'});")


def fn(html):
    assert ANC_HINT in html, "dica de placeholders nao encontrada"
    html = html.replace(ANC_HINT, NOVO_HINT, 1)
    # move o textarea t_corpo para a coluna esquerda do split: envolver nada; apenas garantir preview atualiza
    assert ANC_SAVE in html, "salvarTpl nao encontrado"
    html = html.replace(ANC_SAVE, NOVO_SAVE, 1)
    # 3) funcoes JS: preview + inserir var + MIA; e liga oninput do textarea
    anc_fn = "function limparTpl(){el('t_chave').value='';"
    assert anc_fn in html, "limparTpl nao encontrado"
    js = ("function tplPreview(){var p=el('t_prev');if(!p)return;var c=el('t_corpo').value||'';"
      "var demo=c.replace(/{fornecedor}/g,'Fornecedor Exemplo Ltda').replace(/{rfq}/g,'RFQ-2026-01').replace(/{prazo}/g,'25/12/2026').replace(/{item}/g,'Notebook').replace(/{qtd}/g,'100').replace(/{link}/g,'#');"
      "p.innerHTML=demo;}"
      "function tplVar(v){var ta=el('t_corpo');if(!ta)return;var s=ta.selectionStart||ta.value.length;ta.value=ta.value.slice(0,s)+v+ta.value.slice(s);ta.focus();tplPreview();}"
      "async function tplMia(modo,btn){var box=el('t_mia_avisos');btn.disabled=true;"
      "var desc=(el('t_mia_desc').value||'').trim();"
      "if(modo==='gerar'&&!desc){toast('Descreva o e-mail em uma frase.',true);btn.disabled=false;return}"
      "if(box)box.innerHTML='<span class=\"sub\">MIA trabalhando\\u2026</span>';"
      "var r=await api(OPS,{acao:'GerarTemplateEmail',modo:modo,descricao:desc,corpo:el('t_corpo').value,assunto:el('t_assunto').value});btn.disabled=false;"
      "if(r.ok!=='S'){if(box)box.innerHTML='<span class=\"chip err\">'+esc(r.erro||'Falha')+'</span>';return}"
      "if(r.assunto)el('t_assunto').value=r.assunto;el('t_corpo').value=r.corpo;tplPreview();"
      "var av=[];try{av=JSON.parse(r.avisos_json||'[]')}catch(e){}"
      "if(box)box.innerHTML='<span class=\"chip '+(r.fonte==='ia'?'blue':'warn')+'\">'+(r.fonte==='ia'?'Gerado pela IA':'Gerado por regra (IA indisponivel)')+'</span>'+(av.length?('<ul style=\"margin:6px 0 0 16px;font-size:12px\">'+av.map(function(x){return '<li>'+esc(x)+'</li>'}).join('')+'</ul>'):'');"
      "toast('Template '+(modo==='gerar'?'gerado':'melhorado')+' pela MIA.');}")
    html = html.replace(anc_fn, js + anc_fn, 1)
    # 4) liga preview no textarea e ao editar/abrir
    anc_ta = '<label for="t_corpo">Corpo (HTML simples)</label><textarea id="t_corpo" maxlength="4000"></textarea>'
    assert anc_ta in html, "textarea t_corpo nao encontrado"
    html = html.replace(anc_ta, '<label for="t_corpo">Corpo (HTML simples)</label><textarea id="t_corpo" maxlength="4000" oninput="tplPreview()"></textarea>', 1)
    # editarTpl e abrirTemplates chamam tplPreview
    anc_ed = "el('tpl_form_titulo').textContent='Editar: '+t.nome;}"
    assert anc_ed in html, "editarTpl fim nao encontrado"
    html = html.replace(anc_ed, "el('tpl_form_titulo').textContent='Editar: '+t.nome;tplPreview();}", 1)
    anc_ab = "function abrirTemplates(){renderTpls();abrir('ov_tpl')}"
    assert anc_ab in html, "abrirTemplates nao encontrado"
    html = html.replace(anc_ab, "function abrirTemplates(){renderTpls();abrir('ov_tpl');setTimeout(tplPreview,50)}", 1)
    return html


patch_block("8195", "PARSE_Page_Html", fn, "iag41-front95", apply=APPLY)
print("DONE" if APPLY else "DRY-RUN ok (use --apply)")
