"""IAG-40 frontend (8784 PARSE_Page_Html): tela 'Minhas requisicoes' em CARDS (estilo RFQ),
com trilha de aprovacao e painel de edicao (so pendente). View NX_VIEW='minhas', para todos os perfis.
Uso: python iag40_deploy_front.py [--apply]"""
import sys, json, re
from dm_deploy import pull, backup, put, node_check

APPLY = "--apply" in sys.argv
CHAVE = "8784"
BLOCO = "PARSE_Page_Html"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
h = by[BLOCO]["jsonata"]
assert "tb_minhas" not in h, "ja aplicado?"

# ---- 1. CSS dos cards (estilo RFQ/rc-card) ----
CSS = ('.mq-card{background:#fff;border:1px solid var(--line,rgba(6,14,40,.1));border-radius:16px;padding:14px 16px;margin-bottom:12px}'
       '.mq-card .mq-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}'
       '.mq-card h3{font-size:15px;margin:0 0 2px}.mq-sub{font-size:12.5px;color:var(--faint,#8B96A8)}'
       '.mq-chip{display:inline-block;border-radius:99px;padding:3px 10px;font-size:11.5px;font-weight:700}'
       '.mq-chip.pend{background:#FFF4E0;color:#B9770E}.mq-chip.ok{background:#E3F6EA;color:#009B3A}.mq-chip.err{background:#FDE7E5;color:#D92D20}.mq-chip.neu{background:#EEF2FB;color:#4A5565}'
       '.mq-trail{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px}'
       '.mq-step{font-size:11.5px;border:1px solid var(--line-soft,rgba(6,14,40,.06));border-radius:8px;padding:4px 8px;color:var(--muted,#4A5565)}'
       '.mq-items{margin-top:8px;font-size:13px;color:var(--muted,#4A5565)}'
       '.mq-ed{margin-top:10px;border-top:1px solid var(--line-soft,rgba(6,14,40,.06));padding-top:10px;display:none}'
       '.mq-ed.open{display:block}.mq-ed .frm2{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}'
       '.mq-ed label{font-size:11.5px;font-weight:600;color:var(--muted,#4A5565);display:block;margin-bottom:3px}'
       '.mq-ed input,.mq-ed select,.mq-ed textarea{width:100%;padding:7px 9px;border:1px solid var(--line,rgba(6,14,40,.1));border-radius:8px;font:inherit}')

h = h.replace("</style>", CSS + "</style>", 1)

# ---- 2. botao da aba + painel ----
TAB_ANC = '<button class="tab" data-tab="fornecedores" onclick="tab(\'fornecedores\')">Fornecedores</button>'
assert h.count(TAB_ANC) == 1, "ancora aba fornecedores nao unica"
h = h.replace(TAB_ANC, TAB_ANC + '<button class="tab" data-tab="minhas" onclick="tab(\'minhas\')">Minhas requisições</button>', 1)

PANEL = ('<div id="tb_minhas" style="display:none">'
         '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">'
         '<h2 style="margin:0">Minhas requisições</h2>'
         '<button class="btn sec mini" type="button" onclick="carregarMinhas()">Atualizar</button></div>'
         '<p class="sub" id="mq_ts">Suas requisições, com a trilha de aprovação. Enquanto pendentes, você pode editá-las.</p>'
         '<div id="mq_lista"><div class="spin">Carregando…</div></div></div>')
PANEL_ANC = '<div id="lista_fornecedores" class="tw"></div>\n</div>'
if PANEL_ANC in h:
    h = h.replace(PANEL_ANC, PANEL_ANC + "\n" + PANEL, 1)
else:
    # fallback: injeta antes do fechamento do card de tabs (depois de tb_fornecedores)
    anc2 = '<div id="lista_fornecedores" class="tw"></div></div>'
    assert anc2 in h, "ancora do painel fornecedores nao encontrada"
    h = h.replace(anc2, anc2 + PANEL, 1)

# ---- 3. JS: loader + render cards + edicao ----
JS = r'''
var MQ=[];
async function carregarMinhas(){
var box=el('mq_lista');box.innerHTML='<div class="spin">Carregando…</div>';
var r=await api({acao:'ListarMinhasRequisicoes'});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'Não foi possível carregar.')+'</div>';return}
try{MQ=JSON.parse(r.requisicoes_json||'[]')}catch(e){MQ=[]}
var t=el('mq_ts');if(t)t.textContent='Atualizado às '+new Date().toLocaleTimeString('pt-BR')+' · '+MQ.length+' requisição(ões).';
renderMinhas();}
function chipStatus(s){var l=String(s||'').toLowerCase();var c='neu';if(l.indexOf('aprovad')>-1&&l.indexOf('repr')<0)c='ok';else if(l.indexOf('repr')>-1)c='err';else if(l.indexOf('aberto')>-1||l.indexOf('aguardando')>-1)c='pend';return '<span class="mq-chip '+c+'">'+esc(s||'—')+'</span>'}
function stepChip(e){var c=e.status==='aprovado'?'ok':(e.status==='reprovado'?'err':'neu');return '<span class="mq-step">'+esc(e.etapa)+(e.quem?': '+esc(e.quem):'')+' <b class="mq-chip '+c+'" style="padding:1px 6px">'+esc(e.status)+'</b>'+(e.quando?' · '+esc(e.quando):'')+(e.motivo?' · '+esc(e.motivo):'')+'</span>'}
function renderMinhas(){var box=el('mq_lista');
if(!MQ.length){box.innerHTML='<div class="empty">Você ainda não tem requisições.</div>';return}
box.innerHTML=MQ.map(function(g,i){
var it0=(g.itens&&g.itens[0])||{};
var itensTxt=(g.itens||[]).map(function(x){return esc(x.item)+' ('+esc(x.qtd)+' '+esc(x.unidade||'')+' · R$ '+esc(x.valor)+')'}).join(' · ');
var trail=(g.trilha||[]).map(stepChip).join('');
var botao=g.pode_editar?'<button class="btn ghost mini" type="button" onclick="abrirEdicaoMinha('+i+')">Editar</button>':'<span class="mq-sub">Congelada após aprovação</span>';
return '<div class="mq-card" id="mq_card_'+i+'"><div class="mq-top"><div><h3>'+esc(g.rc)+'</h3><div class="mq-sub">Aberta em '+esc(g.data)+' · Centro de custo '+esc(g.centro_custo||'—')+' · Total R$ '+esc(g.valor_total)+'</div></div><div style="display:flex;gap:8px;align-items:center">'+chipStatus(g.status)+botao+'</div></div>'+
'<div class="mq-items">'+itensTxt+'</div>'+
(trail?'<div class="mq-trail">'+trail+'</div>':'')+
'<div class="mq-ed" id="mq_ed_'+i+'"><div class="frm2">'+
'<div><label>Item</label><input id="mqe_item_'+i+'" type="text" value="'+esc(it0.item||'')+'"></div>'+
'<div><label>Quantidade</label><input id="mqe_qtd_'+i+'" type="text" value="'+esc(it0.qtd||'')+'"></div>'+
'<div><label>Valor estimado (R$)</label><input id="mqe_valor_'+i+'" type="text" value="'+esc(it0.valor||'')+'"></div>'+
'<div><label>Urgência</label><select id="mqe_urg_'+i+'"><option value="baixa">Baixa</option><option value="media">Média</option><option value="alta">Alta</option><option value="critica">Crítica</option></select></div>'+
'<div><label>Data de necessidade (dd/mm/aaaa)</label><input id="mqe_need_'+i+'" type="text" value="'+esc(it0.need||'')+'" placeholder="dd/mm/aaaa"></div>'+
'<div><label>Centro de custo</label><input id="mqe_cc_'+i+'" type="text" value="'+esc(it0.centro_custo||'')+'"></div>'+
'</div><div style="margin-top:8px"><label>Justificativa</label><textarea id="mqe_just_'+i+'" rows="2">'+esc(it0.justificativa||'')+'</textarea></div>'+
'<div class="acao-bar" style="margin-top:10px"><button class="btn mini" type="button" onclick="salvarEdicaoMinha('+i+')">Salvar alterações</button> <button class="btn ghost mini" type="button" onclick="abrirEdicaoMinha('+i+')">Cancelar</button></div></div></div>';
}).join('');
MQ.forEach(function(g,i){var s=el('mqe_urg_'+i);if(s)s.value=((g.itens&&g.itens[0])||{}).urgencia||'media'});
}
function abrirEdicaoMinha(i){var e=el('mq_ed_'+i);if(e)e.classList.toggle('open')}
async function salvarEdicaoMinha(i){var g=MQ[i];var it0=(g.itens&&g.itens[0])||{};
var alt={item:(el('mqe_item_'+i).value||'').trim(),qtd:(el('mqe_qtd_'+i).value||'').trim(),valor:(el('mqe_valor_'+i).value||'').trim(),urgencia:el('mqe_urg_'+i).value,need:(el('mqe_need_'+i).value||'').trim(),centro_custo:(el('mqe_cc_'+i).value||'').trim(),justificativa:(el('mqe_just_'+i).value||'').trim()};
var r=await api({acao:'EditarRC',chave:it0.chave,alteracoes:alt});
if(r.ok==='S'){toast('Requisição atualizada.'+(r.aprovador_avisado==='S'?' O aprovador foi avisado.':''));carregarMinhas()}
else if(r.duplicata_detectada){if(confirm('Já existe uma requisição parecida nos últimos dias. Salvar mesmo assim?')){var r2=await api({acao:'EditarRC',chave:it0.chave,alteracoes:alt,forcar_duplicata:'S'});if(r2.ok==='S'){toast('Requisição atualizada.');carregarMinhas()}else{toast(r2.erro||'Falha ao salvar.',true)}}}
else{toast(r.erro||'Falha ao salvar.',true)}}
'''
INIT_ANC = "boot();aplicarView();"
assert h.count(INIT_ANC) == 1, "ancora init nao unica"
h = h.replace(INIT_ANC, JS + "\n" + INIT_ANC, 1)

# ---- 4. tab(): incluir 'minhas' na lista de paineis e disparar carregarMinhas ----
TAB_LIST = "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores']"
assert h.count(TAB_LIST) == 1, "lista de tabs nao unica"
h = h.replace(TAB_LIST, "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas']", 1)
TAB_HOOK = "if(t==='aprovacoes')onEntrarAbaAprovacoes();"
assert h.count(TAB_HOOK) == 1
h = h.replace(TAB_HOOK, TAB_HOOK + "if(t==='minhas')carregarMinhas();", 1)

# ---- 5. aplicarView(): registra a view 'minhas' (todos os perfis) ----
VIEWS_ANC = "var VIEWS={admin:['acessos','compradores','times','categorias'],fluxo:['fluxo'],fornecedores:['fornecedores'],aprovacoes:['aprovacoes']};"
assert h.count(VIEWS_ANC) == 1, "ancora VIEWS nao unica"
h = h.replace(VIEWS_ANC, "var VIEWS={admin:['acessos','compradores','times','categorias'],fluxo:['fluxo'],fornecedores:['fornecedores'],aprovacoes:['aprovacoes'],minhas:['minhas']};", 1)
TIT_ANC = "var TIT={admin:'Equipe e acessos',fluxo:'Fluxo de aprovação',fornecedores:'Base de fornecedores',aprovacoes:'Minhas aprovações'};"
assert h.count(TIT_ANC) == 1
h = h.replace(TIT_ANC, "var TIT={admin:'Equipe e acessos',fluxo:'Fluxo de aprovação',fornecedores:'Base de fornecedores',aprovacoes:'Minhas aprovações',minhas:'Minhas requisições'};", 1)

# ---- 6. boot() so para admin: quando NXV='minhas', nao chamar boot (acao master); so aplicarView ----
assert h.rstrip().endswith(INIT_ANC + "\n</script>\n</body>\n</html>") or INIT_ANC in h
h = h.replace(INIT_ANC, "if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}", 1)

# ---- valida JS ----
node_check(h, "8784_minhas")
by[BLOCO]["jsonata"] = h
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs
print("node --check OK | %s %d -> %d bytes | blocos alterados: %s" % (BLOCO, len(orig["config"][[b["name"] for b in orig["config"]].index(BLOCO)]["jsonata"]), len(h), difs))

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-40-8784-FRONT")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
assert {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"] == h, "verificacao pos-PUT falhou"
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
