"""IAG-46 - FRONT-END do Portal do Fornecedor (8474). Reescreve totalmente o
PARSE_Page_Html para virar o formulario em planilha pedido pela spec:
- Remove o indicador de urgencia da pagina.
- Cabecalho: condicao de pagamento (lista), observacoes, anexo, "Responder
  ate" (somente leitura).
- Tabela editavel por item (todos os itens do pacote, via itens_pacote),
  colunas definidas no Setup (setup_rfq/campos_extras_config da IAG-172),
  com fallback pras 4 colunas padrao (preco unitario, moeda, prazo entrega,
  NCM) se a RFQ nao tiver Setup configurado. "Necessario até" e coluna
  somente-leitura por linha.
- Navegacao por teclado (Tab/Enter/setas) e colar do Excel (paste numa
  celula distribui os valores pelas linhas/colunas seguintes, TSV).
- Envio parcial: linhas em branco sao permitidas, vao como
  itens_nao_cotados automaticamente (backend, ja implementado).
- Mantem token magico e atualizacao de proposta existente (comportamento ja
  existente preservado).

Uso: python _iag46_p3_front.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCO = "PARSE_Page_Html"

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
bkdir = os.path.join("backups", "IAG46-P3-8474-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8474-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

NOVO_HTML = r'''<!DOCTYPE htm>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Portal do Fornecedor · Cotação RFQ | Desk Manager</title>
<style>
:root{--escuro:#060E28;--azul:#0062FF;--cinza:#EEF2FB;--muted:#4A5565;--line:rgba(6,14,40,.12);--ok:#009B3A;--err:#E5484D}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,Arial,sans-serif;background:var(--cinza);color:var(--escuro);min-height:100vh}
.topbar{background:#fff;border-bottom:1px solid var(--line);padding:14px 22px;display:flex;align-items:center;gap:10px}
.logo{width:26px;height:26px;border-radius:7px;background:var(--azul)}
.topbar b{font-size:15px}
.wrap{max-width:980px;margin:26px auto;padding:0 16px}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:22px;margin-bottom:18px}
h1{font-size:21px;margin-bottom:4px}
.sub{color:var(--muted);font-size:13.5px;margin-bottom:6px}
.badge{display:inline-block;padding:3px 10px;border-radius:99px;font-size:12px;font-weight:600;background:var(--cinza)}
.badge.ok{background:#E4F3EA;color:var(--ok)}
.badge.warn{background:#FAF0D6;color:#C98A00}
dl{display:grid;grid-template-columns:minmax(120px,38%) 1fr;gap:8px 12px;font-size:14px;margin-top:14px}
dt{color:var(--muted)}dd{font-weight:600;word-break:break-word}
label{display:block;font-size:13px;color:var(--muted);margin:14px 0 5px;font-weight:600}
input,textarea,select{width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:9px;font-size:14.5px;font-family:inherit;background:#fff}
input:focus,textarea:focus,select:focus{outline:2px solid var(--azul);border-color:transparent}
textarea{min-height:74px;resize:vertical}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}
.grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:0 14px}
@media(max-width:720px){.grid2,.grid3{grid-template-columns:1fr}}
button{background:var(--azul);color:#fff;border:0;border-radius:9px;padding:12px 26px;font-size:15px;font-weight:700;cursor:pointer;margin-top:18px}
button.full{width:100%}
button.ghost{background:#fff;color:var(--azul);border:1px solid var(--line)}
button:disabled{opacity:.55;cursor:default}
.msg{margin-top:14px;padding:12px 14px;border-radius:9px;font-size:14px;display:none}
.msg.err{display:block;background:#FDEBEC;color:var(--err)}
.msg.ok{display:block;background:#E4F3EA;color:var(--ok)}
.hint{font-size:12px;color:var(--muted);margin-top:4px}
.center{text-align:center;padding:40px 18px}
.spin{color:var(--muted);font-size:14px}
.foot{text-align:center;color:var(--muted);font-size:12px;margin:22px 0}
.tbl-wrap{overflow-x:auto;margin-top:14px;border:1px solid var(--line);border-radius:10px}
table.planilha{border-collapse:collapse;width:100%;font-size:13.5px;min-width:640px}
table.planilha th{background:var(--cinza);text-align:left;padding:9px 10px;font-size:12px;color:var(--muted);font-weight:700;border-bottom:1px solid var(--line);white-space:nowrap}
table.planilha td{border-bottom:1px solid var(--line);padding:0;vertical-align:middle}
table.planilha td.ro{padding:9px 10px;color:var(--muted);background:#FAFBFE;white-space:nowrap}
table.planilha input,table.planilha select{border:0;border-radius:0;padding:9px 10px;font-size:13.5px;width:100%;background:transparent}
table.planilha input:focus,table.planilha select:focus{outline:2px solid var(--azul);outline-offset:-2px;background:#F7F9FE}
table.planilha tr.linha-vazia td:not(.ro){opacity:.55}
.pill-count{font-size:12px;color:var(--muted);margin-top:8px}
.acao-bar{display:flex;gap:10px;align-items:center;margin-top:14px}
</style>
</head>
<body>
<div class="topbar"><div class="logo"></div><b>Central de Compras · Portal do Fornecedor</b></div>
<div class="wrap">
  <div id="loading" class="card center"><div class="spin">Carregando seu convite de cotação…</div></div>
  <div id="erro_view" class="card center" style="display:none">
    <h1>Não foi possível abrir o convite</h1>
    <p class="sub" id="erro_txt" style="margin-top:8px"></p>
  </div>
  <div id="app" style="display:none">
    <div class="card">
      <h1>Cotação <span id="v_rfq"></span></h1>
      <p class="sub">Olá, <b id="v_fornecedor"></b>. Você foi convidado a apresentar proposta para os itens abaixo.</p>
      <span class="badge" id="v_status"></span>
      <dl>
        <dt>Responder até</dt><dd id="v_prazo"></dd>
      </dl>
    </div>
    <div class="card">
      <h1 style="font-size:17px" id="form_titulo">Enviar proposta</h1>
      <p class="sub" id="form_sub">Preencha o preço e as condições de cada item. Você pode deixar linhas em branco e enviar só o que já tiver definido — dá para completar depois.</p>
      <form id="form" novalidate>
        <div class="grid3" id="cabecalho_wrap">
          <div><label for="f_condicao">Condição de pagamento</label><select id="f_condicao" required></select></div>
          <div><label for="f_anexo">Anexo (opcional — PDF, imagem ou planilha, até 3 MB)</label><input id="f_anexo" type="file" accept=".pdf,.png,.jpg,.jpeg,.xlsx,.xls,.doc,.docx"></div>
          <div><label for="f_obs">Observações (opcional)</label><input id="f_obs" type="text" maxlength="800" placeholder="Garantia, frete, validade…"></div>
        </div>
        <div class="hint" id="anexo_hint"></div>

        <label style="margin-top:20px">Itens (<span id="pill_total">0</span>)</label>
        <p class="hint">Clique numa célula e use Tab/Enter para navegar, ou cole várias linhas copiadas do Excel direto na tabela.</p>
        <div class="tbl-wrap"><table class="planilha" id="tbl_itens"><thead></thead><tbody></tbody></table></div>
        <p class="pill-count" id="pill_status">0 de 0 itens preenchidos</p>

        <button id="btn_enviar" type="submit" class="full">Enviar proposta</button>
        <div class="msg" id="m"></div>
      </form>
    </div>
  </div>
  <div class="foot">Central de Compras · IAgentics — powered by Desk Manager</div>
</div>
<script>
var MAESTRO_URL="https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8474.St5e7xQ2PvihMaMcXGsuZEWIzZwtd6ghPJjs9BSHRFUcb6zad3KyyXNl7qvRrWTA";
var T=new URLSearchParams(location.search).get('t')||'';
function el(i){return document.getElementById(i)}
function msg(txt,ok){var m=el('m');m.className='msg '+(ok?'ok':'err');m.textContent=txt;m.style.display='block'}
async function api(payload){
  var r=await fetch(MAESTRO_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  return r.json();
}
function mostrarErro(t){el('loading').style.display='none';el('app').style.display='none';el('erro_view').style.display='block';el('erro_txt').textContent=t}

var COLUNAS=[];
var ITENS=[];
var VALORES_PREVIOS={};
var PRAZOS_PAGAMENTO=["30 dias","60 dias","90 dias","À vista","Outro"];

function colunasDefault(){
  return [
    {campo:'preco_unitario',label:'Preço Unitário',tipo:'numero',obrigatorio:true},
    {campo:'moeda',label:'Moeda',tipo:'select',opcoes:['BRL','USD','EUR'],obrigatorio:true},
    {campo:'prazo_entrega',label:'Prazo de Entrega (dias)',tipo:'numero',obrigatorio:true},
    {campo:'ncm',label:'NCM',tipo:'texto',obrigatorio:false}
  ];
}

function montarCabecote(){
  var thead=document.querySelector('#tbl_itens thead');
  var tr=document.createElement('tr');
  ['Item','Qtd','Necessário até'].forEach(function(txt){var th=document.createElement('th');th.textContent=txt;tr.appendChild(th)});
  COLUNAS.forEach(function(c){var th=document.createElement('th');th.textContent=c.label+(c.obrigatorio?' *':'');tr.appendChild(th)});
  thead.innerHTML='';thead.appendChild(tr);
}

function inputCelula(item,col,idxLinha,idxCol){
  var valores=VALORES_PREVIOS[item.chaveRFQItem]||{};
  var val=valores[col.campo]!==undefined?valores[col.campo]:'';
  var id='cel_'+idxLinha+'_'+idxCol;
  if(col.tipo==='select'){
    var opts=(col.opcoes||[]).map(function(o){return '<option'+(String(val)===String(o)?' selected':'')+'>'+o+'</option>'}).join('');
    return '<select id="'+id+'" data-linha="'+idxLinha+'" data-col="'+idxCol+'" data-campo="'+col.campo+'"><option value="">—</option>'+opts+'</select>';
  }
  var tipoHtml=col.tipo==='numero'?'number':'text';
  var step=col.tipo==='numero'?' step="0.01"':'';
  return '<input type="'+tipoHtml+'"'+step+' id="'+id+'" data-linha="'+idxLinha+'" data-col="'+idxCol+'" data-campo="'+col.campo+'" value="'+String(val).replace(/"/g,'&quot;')+'">';
}

function montarLinhas(){
  var tbody=document.querySelector('#tbl_itens tbody');
  tbody.innerHTML='';
  ITENS.forEach(function(item,idxLinha){
    var tr=document.createElement('tr');
    tr.dataset.chave=item.chaveRFQItem;
    var celsRO='<td class="ro">'+esc(item.item||'')+'</td><td class="ro">'+esc(item.qtd||'')+'</td><td class="ro">'+esc(item.dataNecessidade||'—')+'</td>';
    var celsEdit=COLUNAS.map(function(c,idxCol){return '<td>'+inputCelula(item,c,idxLinha,idxCol)+'</td>'}).join('');
    tr.innerHTML=celsRO+celsEdit;
    tbody.appendChild(tr);
  });
  atualizarStatusLinhas();
}

function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}

function linhaPreenchida(idxLinha){
  for(var idxCol=0;idxCol<COLUNAS.length;idxCol++){
    var elCel=document.getElementById('cel_'+idxLinha+'_'+idxCol);
    if(elCel&&String(elCel.value||'').trim())return true;
  }
  return false;
}

function atualizarStatusLinhas(){
  var preenchidas=0;
  ITENS.forEach(function(item,idxLinha){
    var tr=document.querySelector('#tbl_itens tbody tr[data-chave="'+item.chaveRFQItem+'"]');
    var cheia=linhaPreenchida(idxLinha);
    if(cheia)preenchidas++;
    if(tr)tr.classList.toggle('linha-vazia',!cheia);
  });
  el('pill_status').textContent=preenchidas+' de '+ITENS.length+' itens preenchidos';
  el('pill_total').textContent=ITENS.length;
}

function navegarCelula(idxLinha,idxCol,dLinha,dCol){
  var novoLinha=idxLinha+dLinha,novoCol=idxCol+dCol;
  if(novoCol<0){novoCol=COLUNAS.length-1;novoLinha--}
  if(novoCol>=COLUNAS.length){novoCol=0;novoLinha++}
  if(novoLinha<0||novoLinha>=ITENS.length)return;
  var alvo=document.getElementById('cel_'+novoLinha+'_'+novoCol);
  if(alvo){alvo.focus();if(alvo.select)alvo.select()}
}

function colarNaCelula(idxLinha,idxCol,texto){
  var linhas=texto.replace(/\r/g,'').split('\n').filter(function(l){return l.length});
  linhas.forEach(function(linhaTxt,offsetLinha){
    var celulas=linhaTxt.split('\t');
    celulas.forEach(function(valorCel,offsetCol){
      var li=idxLinha+offsetLinha,ci=idxCol+offsetCol;
      if(li>=ITENS.length||ci>=COLUNAS.length)return;
      var elCel=document.getElementById('cel_'+li+'_'+ci);
      if(elCel)elCel.value=valorCel.trim();
    });
  });
  atualizarStatusLinhas();
}

document.addEventListener('keydown',function(ev){
  var t=ev.target;
  if(!t||!t.id||t.id.indexOf('cel_')!==0)return;
  var linha=Number(t.dataset.linha),coluna=Number(t.dataset.col);
  if(ev.key==='Tab'){ev.preventDefault();navegarCelula(linha,coluna,0,ev.shiftKey?-1:1)}
  else if(ev.key==='Enter'){ev.preventDefault();navegarCelula(linha,coluna,1,0)}
  else if(ev.key==='ArrowDown'&&t.tagName!=='SELECT'){ev.preventDefault();navegarCelula(linha,coluna,1,0)}
  else if(ev.key==='ArrowUp'&&t.tagName!=='SELECT'){ev.preventDefault();navegarCelula(linha,coluna,-1,0)}
});
document.addEventListener('paste',function(ev){
  var t=ev.target;
  if(!t||!t.id||t.id.indexOf('cel_')!==0)return;
  var texto=(ev.clipboardData||window.clipboardData).getData('text');
  if(texto&&texto.indexOf('\t')===-1&&texto.indexOf('\n')===-1)return;
  ev.preventDefault();
  colarNaCelula(Number(t.dataset.linha),Number(t.dataset.col),texto);
});
document.addEventListener('input',function(ev){
  var t=ev.target;
  if(t&&t.id&&t.id.indexOf('cel_')===0)atualizarStatusLinhas();
});

function coletarItensJson(){
  return ITENS.map(function(item,idxLinha){
    var dados={chaveRFQItem:item.chaveRFQItem};
    COLUNAS.forEach(function(c,idxCol){
      var elCel=document.getElementById('cel_'+idxLinha+'_'+idxCol);
      dados[c.campo]=elCel?String(elCel.value||'').trim():'';
    });
    return dados;
  });
}

async function carregar(){
  if(!T){mostrarErro('Link inválido: token de acesso ausente. Use o link recebido por e-mail.');return}
  try{
    var d=await api({acao:'carregar',t:T});
    if(d.ok!=='S'){mostrarErro(d.erro||'Convite não encontrado.');return}
    el('v_rfq').textContent=d.rfq;
    el('v_fornecedor').textContent=d.fornecedor;
    el('v_prazo').textContent=d.prazo_resposta||'—';

    var setup={};
    try{setup=JSON.parse(d.setup_rfq||'{}')}catch(e){setup={}}
    COLUNAS=(setup.colunas&&setup.colunas.length)?setup.colunas:colunasDefault();

    try{ITENS=JSON.parse(d.itens_pacote||'[]')}catch(e){ITENS=[]}
    if(!ITENS.length&&d.item){ITENS=[{chaveRFQItem:d.rfq,item:d.item,qtd:d.qtd,dataNecessidade:d.data_necessidade}]}

    var sel=el('f_condicao');
    var opcoesPagamento=(setup.cabecalho||[]).find(function(c){return c.campo==='condicao_pagamento'});
    var lista=(opcoesPagamento&&opcoesPagamento.opcoes&&opcoesPagamento.opcoes.length)?opcoesPagamento.opcoes:PRAZOS_PAGAMENTO;
    sel.innerHTML='<option value="">Selecione…</option>'+lista.map(function(o){return '<option>'+esc(o)+'</option>'}).join('');

    var propostaExistente=d.proposta_existente==='S';
    if(propostaExistente){
      try{
        var extras=JSON.parse(d.p_campos_extras||'{}');
        if(extras.itens)VALORES_PREVIOS=extras.itens;
        if(extras.cabecalho&&extras.cabecalho.condicao_pagamento)sel.value=extras.cabecalho.condicao_pagamento;
      }catch(e){VALORES_PREVIOS={}}
      if(d.p_condicao)sel.value=d.p_condicao;
      if(d.p_obs)el('f_obs').value=d.p_obs;
    }

    montarCabecote();
    montarLinhas();

    var st=el('v_status');
    if(propostaExistente){
      st.textContent='Proposta enviada em '+(d.p_data||'').substring(0,16);st.className='badge ok';
      el('form_titulo').textContent='Atualizar proposta';
      el('form_sub').textContent='Sua proposta já foi registrada. Ajuste os itens que quiser e reenvie.';
      el('btn_enviar').textContent='Atualizar proposta';
    }else{st.textContent='Aguardando sua proposta';st.className='badge warn'}
    el('loading').style.display='none';el('app').style.display='block';
  }catch(e){mostrarErro('Erro ao carregar: '+e.message)}
}
function lerAnexo(){
  return new Promise(function(res){
    var f=el('f_anexo').files[0];
    if(!f){res({b64:'',nome:'',tipo:''});return}
    if(f.size>3*1024*1024){res({erro:'Anexo acima de 3 MB.'});return}
    var rd=new FileReader();
    rd.onload=function(){res({b64:String(rd.result).split(',')[1]||'',nome:f.name,tipo:f.type||'application/octet-stream'})};
    rd.onerror=function(){res({erro:'Falha ao ler o anexo.'})};
    rd.readAsDataURL(f);
  });
}
el('form').addEventListener('submit',async function(ev){
  ev.preventDefault();
  var condicao=el('f_condicao').value.trim();
  if(!condicao){msg('Selecione a condição de pagamento.');return}
  var itensJson=coletarItensJson();
  var algumPreenchido=itensJson.some(function(it){return Object.keys(it).some(function(k){return k!=='chaveRFQItem'&&String(it[k]||'').trim()})});
  if(!algumPreenchido){msg('Preencha ao menos um item antes de enviar.');return}
  var ax=await lerAnexo();
  if(ax.erro){msg(ax.erro);return}
  var btn=el('btn_enviar');btn.disabled=true;msg('Enviando proposta…',true);
  try{
    var d=await api({acao:'enviar_proposta',t:T,condicao:condicao,obs:el('f_obs').value.trim(),itens_json:JSON.stringify(itensJson),anexo_b64:ax.b64,anexo_nome:ax.nome,anexo_tipo:ax.tipo});
    if(d.ok==='S'){
      msg((d.atualizada==='S'?'Proposta atualizada':'Proposta enviada')+' com sucesso!'+(d.anexo==='S'?' Anexo recebido.':(d.anexo==='ERRO'?' (falha no anexo — reenvie se necessário)':'')),true);
      carregar();
    }else{msg(d.erro||'Falha ao enviar. Tente novamente.')}
  }catch(e){msg('Erro: '+e.message)}
  finally{btn.disabled=false}
});
carregar();
</script>
</body>
</html>'''

blocos[BLOCO]["jsonata"] = NOVO_HTML
L("HTML/JS do Portal do Fornecedor substituido totalmente (nova versao com planilha)")

# TRAVAS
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
    open("_iag46_p3_front.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag46_p3_front.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
tem_urgencia = "urgência" in b2["jsonata"].lower() or "v_urg" in b2["jsonata"]
tem_planilha = "planilha" in b2["jsonata"]
L("VERIFICACAO: sem_urgencia=%s tem_planilha=%s" % (not tem_urgencia, tem_planilha))
open("_iag46_p3_front.txt", "w", encoding="utf-8").write("\n".join(log))
