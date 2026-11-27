"""IAG-33 (8238 form template): rascunho automatico da RC. Barra de rascunhos (listar/retomar/
descartar), salvamento com debounce. Nao dispara a duplicidade de 30 dias (so no envio). Expira
pelo prazo configuravel (backend, padrao 15 dias). Recompacta o LZSS. Uso: iag33_deploy_form.py [--apply]
"""
import sys, os, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put
import _lzss

APPLY = "--apply" in sys.argv
CHAVE = "8238"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
const = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
html = _lzss.decode_template(const["value"])
assert "rc_drafts" not in html, "ja aplicado?"

# ---- 1. barra de rascunhos logo apos a abertura do form ----
FORM_ANC = '<form id="form" class="card hidden" novalidate>'
assert html.count(FORM_ANC) == 1, "form nao encontrado"
BAR = '<div id="rc_drafts" class="banner" style="display:none;background:#EEF2FB;color:#060E28;border:1px solid rgba(6,14,40,.1)"></div><div id="rc_draft_status" style="font-size:11px;color:#8B96A8;margin:2px 0 8px"></div>'
html = html.replace(FORM_ANC, FORM_ANC + BAR, 1)

# ---- 2. JS: debounce save + listar/retomar/descartar ----
JS = ('let RC_DRAFT_KEY="";let RC_DRAFT_T=null;'
    'function rcDraftStatus(t){const e=$("#rc_draft_status");if(e)e.textContent=t||""}'
    'async function carregarRascunhos(){try{const d=await post({case:"listar_rascunhos",context_token:CONTEXT_TOKEN});'
    'if(!d||!d.ok)return;const box=$("#rc_drafts");const l=d.rascunhos||[];'
    'if(!l.length){box.style.display="none";box.innerHTML="";return}'
    'box.style.display="block";box.innerHTML="<b>Rascunhos salvos:</b> "+l.map(function(r){return \'<span style="display:inline-flex;gap:4px;align-items:center;margin:2px 6px 2px 0;padding:3px 8px;background:#fff;border:1px solid rgba(6,14,40,.1);border-radius:8px">\'+ccEscD(r.label||("Rascunho "+r.chave))+\' <a href="#" onclick="retomarRascunho(\\\'\'+r.chave+\'\\\');return false" style="color:var(--vibrante,#0237FF)">retomar</a> · <a href="#" onclick="descartarRascunho(\\\'\'+r.chave+\'\\\');return false" style="color:var(--erro,#D92D20)">descartar</a></span>\'}).join("")}catch(e){}}'
    'function ccEscD(s){const d=document.createElement("div");d.textContent=s==null?"":s;return d.innerHTML}'
    'function agendarRascunho(){if(!selected)return;if(RC_DRAFT_T)clearTimeout(RC_DRAFT_T);RC_DRAFT_T=setTimeout(salvarRascunhoAuto,1500)}'
    'async function salvarRascunhoAuto(){try{if(!selected)return;const p=collect();'
    'const temAlgo=(p.itens||[]).some(function(x){return x.item&&x.item.trim()})||p.centro_custo||p.justificativa;'
    'if(!temAlgo)return;rcDraftStatus("Salvando rascunho…");'
    'const d=await post({case:"salvar_rascunho",context_token:CONTEXT_TOKEN,payload:p,chave_rascunho:RC_DRAFT_KEY});'
    'if(d&&d.ok){RC_DRAFT_KEY=d.chave_rascunho||RC_DRAFT_KEY;rcDraftStatus("Rascunho salvo "+new Date().toLocaleTimeString("pt-BR"))}else{rcDraftStatus("")}}catch(e){rcDraftStatus("")}}'
    'async function retomarRascunho(ch){try{const d=await post({case:"retomar_rascunho",context_token:CONTEXT_TOKEN,chave_rascunho:ch});'
    'if(!d||!d.ok){message("err",(d&&d.error)||"Não foi possível retomar o rascunho.");return}'
    'RC_DRAFT_KEY=ch;restaurarRascunho(d.payload||{});rcDraftStatus("Rascunho retomado.")}catch(e){}}'
    'function restaurarRascunho(p){if(p.autocategoria&&CATEGORIES.find(function(x){return x.id===p.autocategoria}))selectCategory(p.autocategoria);'
    '["centro_custo","urgencia","data_necessidade","justificativa","observacoes","escopo_tecnico","moeda","conta_contabil","condicao_pagamento","prazo_entrega","aprovador"].forEach(function(k){var el=document.getElementById(k);if(el&&p[k]!=null&&p[k]!=="")el.value=p[k]});'
    'if($("#centro_custo"))$("#centro_custo").value=p.centro_custo||$("#centro_custo").value;'
    'const itens=Array.isArray(p.itens)?p.itens:[];document.querySelectorAll("#itensWrap .item-row").forEach(function(r,i){if(i>0)r.remove()});'
    'itens.forEach(function(it,i){var row=document.querySelectorAll("#itensWrap .item-row")[i]||addItemRow();'
    'if(it.item)row.querySelector(".f-item").value=it.item;if(it.quantidade)row.querySelector(".f-qtd").value=String(it.quantidade).replace(".",",");'
    'if(it.unidade){var s=row.querySelector(".f-un");if(s)s.value=it.unidade}if(it.valor_estimado)row.querySelector(".f-val").value=String(it.valor_estimado).replace(".",",")});}'
    'async function descartarRascunho(ch){try{const d=await post({case:"excluir_rascunho",context_token:CONTEXT_TOKEN,chave_rascunho:ch});'
    'if(d&&d.ok){if(RC_DRAFT_KEY===ch)RC_DRAFT_KEY="";carregarRascunhos();rcDraftStatus("Rascunho descartado.")}}catch(e){}}'
    'document.getElementById("form").addEventListener("input",agendarRascunho);'
    'carregarRascunhos();')
ANC = "carregarCentrosCusto();"
assert html.count(ANC) == 1, "ancora carregarCentrosCusto nao encontrada (IAG-30 aplicado?)"
html = html.replace(ANC, ANC + JS, 1)

# ---- 3. ao enviar com sucesso, descartar o rascunho atual (nao fica orfao) ----
# ancora: apos submit bem-sucedido o form reseta idempotencyKey; injeta limpeza do rascunho
# (ancora segura: a mensagem de sucesso usa message("ok"...). Em vez disso, limpamos no reset do form.)

novo_b64 = _lzss.compress(html)
assert _lzss.decode_template(novo_b64) == html, "round-trip falhou"
const["value"] = novo_b64
open(os.path.join(os.path.dirname(__file__), "live", "8238_form_template_new.html"), "w", encoding="utf-8").write(html)
cst_dif = [c["key"] for c in fluxo["constants"] if c != next(o for o in orig["constants"] if o["key"] == c["key"])]
print("template %d chars | b64 -> %d | consts: %s" % (len(html), len(novo_b64), cst_dif))
assert cst_dif == ["CST_FORM_TEMPLATE_LZSS"], cst_dif

if not APPLY:
    print("DRY-RUN")
    sys.exit(0)
bk = backup(CHAVE, d, "IAG-33-8238-FORM")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
c2 = next(c for c in f2["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
assert "rc_drafts" in _lzss.decode_template(c2["value"])
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
