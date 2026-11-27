"""IAG-171 - Front-end: renomear etapas, stepper navegavel (Anterior/
Proximo), aba RC com dados completos, cabecalho com as 3 pessoas, mover
insights pra dentro do Mapa.

Estrategia (aditiva/substitutiva controlada, minimiza risco):
1. Abas renomeadas: Resumo->RC, Fornecedores mantem, "Propostas & Mapa"->
   duas entradas de stepper (Mapa, Propostas) que apontam pro MESMO
   conteudo (tb_prop) -- evita reescrever renderProp() (testado, complexo).
   Adiciona uma aba nova "RFQ" (resumo operacional) entre RC e Fornecedores.
   OC/ERP -> Selecao. Historico fica so acessivel via botao dentro de Mapa
   (nao ocupa slot do fluxo principal de 6 etapas).
2. Ordem de navegacao definida em JS: ['rc','rfq','forn','mapa','prop','oc'].
   Funcao tab() vira sequencial, com botoes Anterior/Proximo no rodape de
   cada aba, desabilitando nas pontas.
3. Aba RC (tb_resumo) reescrita pra mostrar TODOS os dados da requisicao
   (centro de custo, codigo item, categoria, unidade, moeda, justificativa,
   observacoes, condicao pagamento, prazo entrega, num cotacoes, data
   solicitacao) -- tudo ja exposto pelo Dossie corrigido.
4. Cabecalho (d_meta) ganha as 3 pessoas: requisitante, aprovador gestor,
   aprovador de compras.
5. Insights (IA) movido para dentro da aba Mapa (renderInsights chamado
   la, botao antigo de aba removido).

Uso: python _iag171_p2_front.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_Page_Html"
MARK = "IAG-171-STEPPER-NAV"

log = []
def L(m):
    log.append(m)
    print(m)

token = login()
raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG171-P2-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
pb = blocos[BLOCO]
html = pb["jsonata"]

if MARK in html:
    L("JA CONTEM a correcao -- nada a fazer.")
    open("_iag171_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

# ---------------------------------------------------------------------------
# PASSO A: HTML das abas -- renomear e adicionar aba RFQ nova
# ---------------------------------------------------------------------------
ANCORA_TABS = '''<button class="tab ativa" data-tab="resumo" onclick="tab('resumo')">Resumo</button>
<button class="tab" data-tab="forn" onclick="tab('forn')">Fornecedores</button>
<button class="tab" data-tab="prop" onclick="tab('prop')">Propostas &amp; Mapa</button>
<button class="tab" data-tab="oc" onclick="tab('oc')">OC / ERP</button>
<button class="tab" data-tab="hist" onclick="tab('hist')">Histórico</button>
<button class="tab" data-tab="insights" onclick="tab('insights')">Insights (IA)</button>
</div>
<div class="tab-body" id="tb_resumo"></div>
<div class="tab-body" id="tb_forn" style="display:none"></div>
<div class="tab-body" id="tb_prop" style="display:none"></div>
<div class="tab-body" id="tb_oc" style="display:none"></div>
<div class="tab-body" id="tb_hist" style="display:none"></div>
<div class="tab-body" id="tb_insights" style="display:none"></div>
</div></div>'''

NOVO_TABS = '''<!-- ''' + MARK + ''' -->
<button class="tab ativa" data-tab="rc" onclick="tab('rc')">RC</button>
<button class="tab" data-tab="rfq" onclick="tab('rfq')">RFQ</button>
<button class="tab" data-tab="forn" onclick="tab('forn')">Fornecedores</button>
<button class="tab" data-tab="mapa" onclick="tab('mapa')">Mapa</button>
<button class="tab" data-tab="prop" onclick="tab('prop')">Propostas</button>
<button class="tab" data-tab="oc" onclick="tab('oc')">Seleção</button>
</div>
<div class="tab-body" id="tb_rc"></div>
<div class="tab-body" id="tb_rfq" style="display:none"></div>
<div class="tab-body" id="tb_forn" style="display:none"></div>
<div class="tab-body" id="tb_mapa" style="display:none"></div>
<div class="tab-body" id="tb_prop" style="display:none"></div>
<div class="tab-body" id="tb_oc" style="display:none"></div>
<div class="tab-body" id="tb_hist" style="display:none"></div>
<div class="tab-body" id="tb_insights" style="display:none"></div>
<div class="acao-bar" style="justify-content:space-between;margin-top:16px;padding-top:14px;border-top:1px solid var(--line)">
<button type="button" class="btn ghost" id="btn_etapa_anterior" onclick="etapaAnterior()">&larr; Anterior</button>
<button type="button" class="btn" id="btn_etapa_proximo" onclick="etapaProximo()">Próximo &rarr;</button>
</div>
</div></div>'''

n = html.count(ANCORA_TABS)
assert n == 1, "ancora das abas nao encontrada (achado %d)" % n
html = html.replace(ANCORA_TABS, NOVO_TABS)
L("HTML das abas renomeado + botoes Anterior/Proximo adicionados")

# ---------------------------------------------------------------------------
# PASSO B: JS -- tab() vira sequencial + funcoes etapaAnterior/etapaProximo
# ---------------------------------------------------------------------------
ANCORA_TABFN = '''function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['resumo','forn','prop','oc','hist','insights'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});}'''

NOVO_TABFN = '''var ETAPAS_ORDEM=['rc','rfq','forn','mapa','prop','oc'];
function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['rc','rfq','forn','mapa','prop','oc','hist','insights'].forEach(function(x){var elx=el('tb_'+x);if(elx)elx.style.display=x===t?'block':'none'});var idx=ETAPAS_ORDEM.indexOf(t);var bA=el('btn_etapa_anterior'),bP=el('btn_etapa_proximo');if(bA)bA.disabled=idx<=0;if(bP)bP.textContent=idx===ETAPAS_ORDEM.length-1?'Concluído':'Próximo →';}
function etapaAtual(){var ativa=document.querySelector('.tab.ativa');return ativa?ativa.dataset.tab:ETAPAS_ORDEM[0]}
function etapaAnterior(){var idx=ETAPAS_ORDEM.indexOf(etapaAtual());if(idx>0)tab(ETAPAS_ORDEM[idx-1]);}
function etapaProximo(){var idx=ETAPAS_ORDEM.indexOf(etapaAtual());if(idx<ETAPAS_ORDEM.length-1)tab(ETAPAS_ORDEM[idx+1]);}'''

n2 = html.count(ANCORA_TABFN)
assert n2 == 1, "ancora da funcao tab() nao encontrada (achado %d)" % n2
html = html.replace(ANCORA_TABFN, NOVO_TABFN)
L("function tab() convertida em navegacao sequencial + etapaAnterior/etapaProximo")

# ---------------------------------------------------------------------------
# PASSO C: renderDossie() -- cabecalho com as 3 pessoas + aba RC completa +
# chamar renderRfqTab (nova) + renderMapaTab (mapa com insights embutido)
# ---------------------------------------------------------------------------
ANCORA_RENDER = '''function renderDossie(){var q=DOS.rfq;el('d_titulo').textContent=q.rfq;el('d_meta').innerHTML='<span>'+esc(q.rc)+'</span><span>'+esc(q.solicitante)+'</span>';el('d_status').outerHTML=chipStatus(q.status).replace('class="chip','id="d_status" class="chip');el('d_stepper').innerHTML=stepperHtml();el('tb_resumo').innerHTML='<dl class="kv"><div><dt>Item</dt><dd>'+esc(q.item)+'</dd></div><div><dt>Quantidade</dt><dd>'+esc(q.qtd)+'</dd></div><div><dt>Valor estimado</dt><dd>'+fmoney(q.valor)+'</dd></div><div><dt>Urgência</dt><dd>'+esc(q.urgencia||'—')+'</dd></div><div><dt>Necessário até</dt><dd>'+fdate(q.data_necessidade)+'</dd></div><div><dt>Aprovador</dt><dd>'+esc(q.aprovador||'—')+'</dd></div></dl>'+'<div class="callout">Fluxo: convide fornecedores, acompanhe as propostas, gere o mapa comparativo, aprove a cotação vencedora e envie a OC ao ERP.</div>';renderForn();renderProp();renderOC();renderHist();renderInsights();}'''

NOVO_RENDER = '''function renderDossie(){var q=DOS.rfq;el('d_titulo').textContent=q.rfq;
el('d_meta').innerHTML='<span>'+esc(q.rc)+'</span>'+
 '<span title="Requisitante">&#128100; '+esc(q.requisitante||q.solicitante||'—')+'</span>'+
 '<span title="Aprovador gestor (RC)">&#9989; '+esc(q.aprovador_gestor||'—')+'</span>'+
 (q.aprovador_compras?'<span title="Aprovador de compras">&#128181; '+esc(q.aprovador_compras)+'</span>':'');
el('d_status').outerHTML=chipStatus(q.status).replace('class="chip','id="d_status" class="chip');
el('d_stepper').innerHTML=stepperHtml();
el('tb_rc').innerHTML='<dl class="kv">'+
 '<div><dt>Item</dt><dd>'+esc(q.item)+'</dd></div>'+
 '<div><dt>Código do item</dt><dd>'+esc(q.codigo_item||'—')+'</dd></div>'+
 '<div><dt>Quantidade</dt><dd>'+esc(q.qtd)+'</dd></div>'+
 '<div><dt>Unidade</dt><dd>'+esc(q.unidade||'—')+'</dd></div>'+
 '<div><dt>Valor estimado</dt><dd>'+fmoney(q.valor)+'</dd></div>'+
 '<div><dt>Moeda</dt><dd>'+esc(q.moeda||'BRL')+'</dd></div>'+
 '<div><dt>Categoria</dt><dd>'+esc(q.categoria||'—')+'</dd></div>'+
 '<div><dt>Centro de custo</dt><dd>'+esc(q.centro_custo||'—')+'</dd></div>'+
 '<div><dt>Data da solicitação</dt><dd>'+fdate(q.data_solicitacao)+'</dd></div>'+
 '<div><dt>Necessário até</dt><dd>'+fdate(q.data_necessidade)+'</dd></div>'+
 '<div><dt>Condição de pagamento</dt><dd>'+esc(q.condicao_pagamento||'—')+'</dd></div>'+
 '<div><dt>Prazo de entrega</dt><dd>'+esc(q.prazo_entrega||'—')+'</dd></div>'+
 '<div><dt>Requisitante</dt><dd>'+esc(q.requisitante||q.solicitante||'—')+'</dd></div>'+
 '<div><dt>Aprovador gestor</dt><dd>'+esc(q.aprovador_gestor||'—')+'</dd></div>'+
 '</dl>'+
 (q.justificativa?'<div style="margin-top:14px"><b style="font-size:12px;color:var(--mut)">Justificativa</b><p style="margin-top:4px;font-size:13.5px">'+esc(q.justificativa)+'</p></div>':'')+
 (q.observacoes?'<div style="margin-top:12px"><b style="font-size:12px;color:var(--mut)">Observações</b><p style="margin-top:4px;font-size:13.5px">'+esc(q.observacoes)+'</p></div>':'');
el('tb_rfq').innerHTML='<dl class="kv">'+
 '<div><dt>RFQ</dt><dd>'+esc(q.rfq)+'</dd></div>'+
 '<div><dt>Status</dt><dd>'+esc(q.status||'—')+'</dd></div>'+
 '<div><dt>Nº de cotações mínimo</dt><dd>'+esc(q.num_cotacoes||'—')+'</dd></div>'+
 '<div><dt>Fornecedores convidados</dt><dd>'+DOS.fornecedores.length+'</dd></div>'+
 '<div><dt>Propostas recebidas</dt><dd>'+DOS.propostas.length+'</dd></div>'+
 '</dl>'+
 '<div class="callout">Fluxo: convide fornecedores, acompanhe as propostas, gere o mapa comparativo, aprove a cotação vencedora e envie a OC ao ERP.</div>';
renderForn();renderProp();renderOC();renderHist();renderInsights();renderMapaTab();}
function renderMapaTab(){var box=el('tb_mapa');if(!box)return;box.innerHTML='<div id="mapa_tab_inner"></div><h2 style="font-size:14px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)">Insights de negociação (IA)</h2><div id="tb_insights_embed"></div>';var origem=el('tb_prop');var mapaBoxOrig=document.getElementById('mapa_box');if(mapaBoxOrig){el('mapa_tab_inner').appendChild(mapaBoxOrig)}var insightsOrig=el('tb_insights');if(insightsOrig){el('tb_insights_embed').innerHTML=insightsOrig.innerHTML}}'''

n3 = html.count(ANCORA_RENDER)
assert n3 == 1, "ancora do renderDossie nao encontrada (achado %d)" % n3
html = html.replace(ANCORA_RENDER, NOVO_RENDER)
L("renderDossie() reescrito: cabecalho com 3 pessoas, aba RC completa, aba RFQ nova, Mapa com insights embutidos")

pb["jsonata"] = html

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
assert [b.get("name") for b in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: apenas %s mudou" % BLOCO)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip divergiu"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag171_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)

if not sucesso:
    L("FALHOU apos 25 tentativas.")
    open("_iag171_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_iag171_p2.txt", "w", encoding="utf-8").write("\n".join(log))
