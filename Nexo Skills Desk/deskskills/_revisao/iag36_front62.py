import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

APPLY = "--apply" in sys.argv
ADM_URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8784.HO82uGCsE3WPlmIRloYjzDpfDZuiH7Ehq0cNZ6LtAQxTrkv5aVePJqxd4kBOACvF"

CSS = (".chain{display:flex;",
 ".nxstepper{margin:4px 0 0;padding-left:4px}"
 ".nxstp{position:relative;padding:0 0 14px 24px;border-left:2px solid var(--line)}"
 ".nxstp:last-child{border-left-color:transparent;padding-bottom:2px}"
 ".nxstp .dot{position:absolute;left:-8px;top:1px;width:14px;height:14px;border-radius:50%;background:#C9D0DC;border:3px solid #fff;box-shadow:0 0 0 1px var(--line)}"
 ".nxstp.ok .dot{background:var(--ok)}.nxstp.err .dot{background:var(--open)}.nxstp.pend .dot{background:var(--warn)}.nxstp.deleg .dot{background:var(--vibrante)}"
 ".nxstp.atual{background:rgba(2,55,255,.05);border-radius:0 8px 8px 0;border-left:2px solid var(--vibrante);padding-left:26px;margin-left:-2px}"
 ".nxstp .et{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--faint)}"
 ".nxstp .ap{font-size:13.5px;font-weight:600;color:var(--escuro)}"
 ".nxstp .mt{font-size:12px;color:var(--muted)}"
 ".nxstp .nota{font-size:11.5px;color:var(--vibrante);font-weight:600}"
 ".nxstp .parado{font-size:11.5px;color:var(--warn);font-weight:600}"
 ".chain{display:flex;")

# JS block (added before the closing of the last <script> that defines decidir/fecharModal)
JSBLOCK = ("function abrirModal(titulo, htmlCorpo){",
"""var NX_ADM_URL="%s";
function nxCadCls(s){s=String(s||'').toLowerCase();if(s.indexOf('aprovad')>-1)return 'ok';if(s.indexOf('reprov')>-1)return 'err';if(s.indexOf('deleg')>-1)return 'deleg';if(s.indexOf('aguard')>-1)return 'neu';return 'pend';}
function nxCadLbl(s){s=String(s||'').toLowerCase();if(s==='aprovado')return 'Aprovado';if(s==='reprovado')return 'Reprovado';if(s==='delegado')return 'Delegado';if(s==='aguardando')return 'Aguardando';if(s==='cancelado')return 'Cancelado';return 'Pendente';}
function nxStepper(cad,atual){
if(!cad||!cad.length)return '<p class="muted">Sem cadeia de aprovação registrada.</p>';
return '<div class="nxstepper">'+cad.map(function(e,i){
var cls=nxCadCls(e.status);var at=(e.atual||i===atual)?' atual':'';
var bc=(cls==='ok')?'ok':((cls==='err')?'reprovado':((cls==='pend'||cls==='deleg')?'urg':'neutro'));
return '<div class="nxstp '+cls+at+'"><span class="dot"></span>'+
'<div class="et">'+esc(e.etapa)+' <span class="badge '+bc+'" style="padding:1px 7px">'+esc(nxCadLbl(e.status))+'</span></div>'+
'<div class="ap">'+esc(e.aprovador||'(não definido)')+'</div>'+
(e.quando?'<div class="mt">'+esc(e.quando)+'</div>':'')+
(e.motivo?'<div class="mt">Motivo: '+esc(e.motivo)+'</div>':'')+
(e.nota?'<div class="nota">'+esc(e.nota)+'</div>':'')+
(e.parado_ha?'<div class="parado">Parada há '+esc(e.parado_ha)+'</div>':'')+
'</div>';
}).join('')+'</div>';
}
function nxCarregarCadeia8162(pacote){
var box=document.getElementById('nxcad_modal');if(!box)return;
var ctx=(window.NX_CTX&&window.NX_CTX.ctx)||'';
if(!ctx){box.innerHTML='<p class="muted">Abra pelo menu do Nexo para ver a cadeia.</p>';return;}
box.innerHTML='<p class="muted">Carregando cadeia…</p>';
fetch(NX_ADM_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'CadeiaAprovacaoRC',rc_pacote:pacote,ctx:ctx})}).then(function(r){return r.json()}).then(function(d){
if(!d||d.ok!=='S'){box.innerHTML='<p class="muted">'+esc((d&&d.erro)||'Não foi possível carregar a cadeia.')+'</p>';return;}
var cad=[];try{cad=JSON.parse(d.cadeia_json||'[]')}catch(e){}
box.innerHTML=nxStepper(cad,Number(d.etapa_atual));
}).catch(function(){box.innerHTML='<p class="muted">Erro ao carregar a cadeia.</p>';});
}
function abrirModal(titulo, htmlCorpo){""")

def patch(html):
    assert "nxCarregarCadeia8162" not in html, "ja aplicado"
    assert CSS[0] in html
    html = html.replace(CSS[0], CSS[1], 1)
    # add cadeia section at the end of montarCorpo return html (before 'return { html:html')
    anchor = "return { html:html, interativo:(valida && !!a) };"
    assert anchor in html, "ancora montarCorpo nao encontrada"
    repl = ("html+=sec('Cadeia de aprovação (escalonamento)','<div id=\"nxcad_modal\"><p class=\"muted\">Carregando cadeia…</p></div>');\n"
            "  " + anchor)
    html = html.replace(anchor, repl, 1)
    # JS block
    assert JSBLOCK[0] in html
    html = html.replace(JSBLOCK[0], (JSBLOCK[1] % ADM_URL), 1)
    # trigger load when modal rendered: in render(), after abrirModal(...)
    anchor_r = "abrirModal('Registro '+esc(chave), htmlModal);"
    assert anchor_r in html, "ancora render nao encontrada"
    html = html.replace(anchor_r, anchor_r + "\n  try{nxCarregarCadeia8162(String((data&&data.pacote)||chave));}catch(e){}", 1)
    return html

dd.patch_block("8162", "PARSE_Page_Html", patch, "IAG-36-8162", apply=APPLY)
if not APPLY:
    print("DRY RUN ok (use --apply)")
