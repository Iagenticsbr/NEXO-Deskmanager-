"""IAG-35 - Tela de aprovacao de alcada: 1 linha por RC (Maestro 8162),
Parte 1: agrupamento por pacote + coluna Data.

Uso: python _iag35_p1_agrupar.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, re, subprocess
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"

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
bkdir = os.path.join("backups", "IAG-35-P1-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
html = ph["jsonata"]
len_antes = len(html)

ANCORA_CAB = '<tr><th>Chave</th><th>Item</th><th class="center">Qtd</th><th>Urgência</th><th class="num">Valor estimado</th><th>Centro de custo</th><th>Solicitante</th><th>Status</th><th></th></tr>'
assert html.count(ANCORA_CAB) == 1, "cabecalho estatico esperado 1x, achou %d" % html.count(ANCORA_CAB)
NOVO_CAB = '<tr><th>Chave</th><th>Item</th><th class="center">Qtd</th><th>Urgência</th><th class="num">Valor estimado</th><th>Centro de custo</th><th>Solicitante</th><th>Data</th><th>Status</th><th></th></tr>'
html = html.replace(ANCORA_CAB, NOVO_CAB, 1)
L("PASSO 1 OK: cabecalho estatico ajustado")

ANCORA_CABJS = "var CABECALHO='<tr><th>Chave</th><th>Item</th><th class=\"center\">Qtd</th><th>Urgência</th><th class=\"num\">Valor estimado</th><th>Centro de custo</th><th>Solicitante</th><th>Status</th><th>Classificação</th><th></th></tr>';"
assert html.count(ANCORA_CABJS) == 1
NOVO_CABJS = "var CABECALHO='<tr><th>Pacote</th><th>Item</th><th class=\"center\">Qtd</th><th>Urgência</th><th class=\"num\">Valor estimado</th><th>Centro de custo</th><th>Solicitante</th><th>Data</th><th>Status</th><th></th></tr>';"
assert html.count(NOVO_CABJS) == 0
html2 = html.replace(ANCORA_CABJS, NOVO_CABJS, 1)
assert html2 != html
html = html2
L("PASSO 1b OK: CABECALHO JS ajustado")

ANCORA_FILTRO_FIM = (
    "function dadosFiltrados(){\n"
    "var busca=((document.getElementById('f_busca')||{}).value||'').trim().toLowerCase();\n"
    "var fUrg=(document.getElementById('f_urgencia')||{}).value||'';\n"
    "var fCentro=(document.getElementById('f_centro')||{}).value||'';\n"
    "var fStatus=(document.getElementById('f_status')||{}).value||'';\n"
    "return DADOS.filter(function(c){\n"
    "var status=(c.Campo33||'').toLowerCase();\n"
    "if(status.indexOf('aprovado')>-1 || status.indexOf('reprovado')>-1) return false;\n"
    "if(fUrg && (c.Campo29||'')!==fUrg) return false;\n"
    "if(fCentro && (c.Campo31||'')!==fCentro) return false;\n"
    "if(fStatus && (c.Campo33||'')!==fStatus) return false;\n"
    "if(busca){ var alvo=[c.Campo26,c.Campo27,c.Campo31,c.Campo32].join(' ').toLowerCase(); if(alvo.indexOf(busca)===-1) return false; }\n"
    "return true;\n"
    "});\n"
    "}\n"
)
assert html.count(ANCORA_FILTRO_FIM) == 1, "ancora de dadosFiltrados nao encontrada"
NOVO_FILTRO = (
    ANCORA_FILTRO_FIM +
    "var ORD_URG={'critica':4,'alta':3,'media':2,'baixa':1};\n"
    "function agruparPorPacote(lista){\n"
    "var grupos={};\n"
    "lista.forEach(function(c){\n"
    "var pac=(c.Campo52||'').toString().trim()||c.Campo26;\n"
    "if(!grupos[pac]) grupos[pac]={pacote:pac, itens:[], valor_total:0, data_mais_recente:'', urgencia_max:'baixa', solicitante:c.Campo32, centro_custo:c.Campo31, status:c.Campo33, chave_primeira:c.Chave};\n"
    "var g=grupos[pac];\n"
    "g.itens.push(c);\n"
    "g.valor_total+=Number(String(c.Campo30||0).replace(',','.'))||0;\n"
    "if((c.Campo34||'')>g.data_mais_recente) g.data_mais_recente=c.Campo34||'';\n"
    "var uAtual=(c.Campo29||'baixa').toLowerCase();\n"
    "if((ORD_URG[uAtual]||0)>(ORD_URG[g.urgencia_max]||0)) g.urgencia_max=uAtual;\n"
    "});\n"
    "return Object.keys(grupos).map(function(k){ return grupos[k]; });\n"
    "}\n"
    "function pacotesFiltradosOrdenados(){\n"
    "var grupos=agruparPorPacote(dadosFiltrados());\n"
    "grupos.sort(function(a,b){ return (b.data_mais_recente||'').localeCompare(a.data_mais_recente||''); });\n"
    "return grupos;\n"
    "}\n"
)
assert html.count(NOVO_FILTRO) == 0
html2 = html.replace(ANCORA_FILTRO_FIM, NOVO_FILTRO, 1)
assert html2 != html
html = html2
L("PASSO 2 OK: agruparPorPacote()/pacotesFiltradosOrdenados() adicionadas")

ph["jsonata"] = html
L("Tamanho PARSE_Page_Html (ate aqui): antes=%d depois=%d" % (len_antes, len(html)))

if not APPLY:
    L("\nDRY-RUN (parte 1) concluido.")
    open("_iag35_p1_agrupar.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

import pickle
with open("_iag35_fluxo_parcial.pkl", "wb") as f:
    pickle.dump(fluxo, f)
with open("_iag35_fluxo_orig.pkl", "wb") as f:
    pickle.dump(orig, f)
with open("_iag35_sig_blocos.pkl", "wb") as f:
    pickle.dump(sig_blocos_antes, f)
L("Estado salvo para o proximo script (renderTabela/CSS/acoes) -- grava real so acontece la")
open("_iag35_p1_agrupar.txt", "w", encoding="utf-8").write("\n".join(log))
