import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

APPLY = "--apply" in sys.argv

CSS = ("</style>",
 ".nxcad{margin-top:10px;border-top:1px solid var(--line-soft,rgba(6,14,40,.06));padding-top:10px;display:none}"
 ".nxcad.open{display:block}"
 ".stepper{position:relative;margin:4px 0 0;padding-left:4px}"
 ".stp{position:relative;padding:0 0 14px 24px;border-left:2px solid var(--line,rgba(6,14,40,.1))}"
 ".stp:last-child{border-left-color:transparent;padding-bottom:2px}"
 ".stp .dot{position:absolute;left:-8px;top:1px;width:14px;height:14px;border-radius:50%;background:#C9D0DC;border:3px solid #fff;box-shadow:0 0 0 1px var(--line,rgba(6,14,40,.1))}"
 ".stp.ok .dot{background:var(--ok,#009B3A)}.stp.err .dot{background:var(--err,#D92D20)}.stp.pend .dot{background:var(--warn,#B9770E)}.stp.deleg .dot{background:var(--vibrante,#0237FF)}"
 ".stp.atual{background:rgba(2,55,255,.04);border-radius:0 8px 8px 0;margin-left:-2px;border-left:2px solid var(--vibrante,#0237FF);padding-left:26px}"
 ".stp .et{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--faint,#8B96A8)}"
 ".stp .ap{font-size:13.5px;font-weight:600;color:var(--escuro,#060E28)}"
 ".stp .mt{font-size:12px;color:var(--muted,#4A5565);margin-top:2px}"
 ".stp .nota{font-size:11.5px;color:var(--vibrante,#0237FF);font-weight:600}"
 ".stp .parado{font-size:11.5px;color:var(--warn,#B9770E);font-weight:600}"
 "</style>")

HELPER = ("<script>", """<script>
function nxCadStatusCls(s){s=String(s||'').toLowerCase();if(s.indexOf('aprovad')>-1)return 'ok';if(s.indexOf('reprov')>-1)return 'err';if(s.indexOf('deleg')>-1)return 'deleg';if(s.indexOf('aguard')>-1)return 'neu';return 'pend';}
function nxCadLabel(s){s=String(s||'').toLowerCase();if(s==='aprovado')return 'Aprovado';if(s==='reprovado')return 'Reprovado';if(s==='delegado')return 'Delegado';if(s==='aguardando')return 'Aguardando';if(s==='cancelado')return 'Cancelado';return 'Pendente';}
function nxRenderStepper(cad,etapaAtual){
if(!cad||!cad.length)return '<div class="empty">Sem cadeia de aprovação registrada.</div>';
return '<div class="stepper">'+cad.map(function(e,i){
var cls=nxCadStatusCls(e.status);var at=(e.atual||i===etapaAtual)?' atual':'';
return '<div class="stp '+cls+at+'"><span class="dot"></span>'+
'<div class="et">'+esc(e.etapa)+' <b class="mq-chip '+(cls==='ok'?'ok':(cls==='err'?'err':(cls==='pend'||cls==='deleg'?'pend':'neu')))+'" style="padding:1px 7px">'+esc(nxCadLabel(e.status))+'</b></div>'+
'<div class="ap">'+esc(e.aprovador||'(não definido)')+'</div>'+
(e.quando?'<div class="mt">'+esc(e.quando)+'</div>':'')+
(e.motivo?'<div class="mt">Motivo: '+esc(e.motivo)+'</div>':'')+
(e.nota?'<div class="nota">'+esc(e.nota)+'</div>':'')+
(e.parado_ha?'<div class="parado">Parada há '+esc(e.parado_ha)+'</div>':'')+
'</div>';
}).join('')+'</div>';
}
async function nxCarregarCadeia(pacote,boxId){
var box=el(boxId);if(!box)return;
if(box.getAttribute('data-loaded')==='1'){box.classList.toggle('open');return;}
box.classList.add('open');box.innerHTML='<div class="spin">Carregando cadeia…</div>';
var r=await api({acao:'CadeiaAprovacaoRC',rc_pacote:pacote});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'Não foi possível carregar a cadeia.')+'</div>';return;}
var cad=[];try{cad=JSON.parse(r.cadeia_json||'[]')}catch(e){}
box.innerHTML=nxRenderStepper(cad,Number(r.etapa_atual));
box.setAttribute('data-loaded','1');
}
</script>""")

def patch(html):
    assert ".nxcad" not in html, "ja aplicado"
    # CSS
    assert CSS[0] in html
    html = html.replace(CSS[0], CSS[1], 1)
    # HELPER: inject after first <script> that contains esc( definition... just add a standalone script before </body>
    assert "</body>" in html
    html = html.replace("</body>", HELPER[1] + "\n</body>", 1)
    # hook minhas: add cadeia toggle button + container inside each mq-card (after mq-trail)
    anchor_m = "(trail?'<div class=\"mq-trail\">'+trail+'</div>':'')+"
    assert anchor_m in html, "ancora minhas nao encontrada"
    inject_m = anchor_m + ("'<div style=\"margin-top:8px\"><button class=\"btn ghost mini\" type=\"button\" onclick=\"nxCarregarCadeia(\\''+esc(g.pacote||g.rc)+'\\',\\'nxcad_m_'+i+'\\')\">Ver cadeia de aprovação</button></div>'+"
    "'<div class=\"nxcad\" id=\"nxcad_m_'+i+'\"></div>'+")
    html = html.replace(anchor_m, inject_m, 1)
    # hook aprovacoes: add cadeia container + toggle inside renderPendentesAprovacao
    anchor_a = "'<div id=\"ap_delegar_'+i+'\" style=\"display:none;padding:10px 0\"><input type=\"text\" id=\"ap_delegado_'+i+'\" placeholder=\"Nome de quem vai receber a aprovação\"><button class=\"btn ghost mini\" style=\"margin-top:6px\" onclick=\"delegarRC('+i+')\">Confirmar delegação</button></div>';"
    assert anchor_a in html, "ancora aprovacoes nao encontrada"
    inject_a = anchor_a.rstrip(";") + ("+'<div style=\"padding:4px 0 10px\"><button class=\"btn ghost mini\" type=\"button\" onclick=\"nxCarregarCadeia(\\''+esc(p.pacote||p.rc)+'\\',\\'nxcad_a_'+i+'\\')\">Ver cadeia de aprovação</button></div>'"
    "+'<div class=\"nxcad\" id=\"nxcad_a_'+i+'\"></div>';")
    html = html.replace(anchor_a, inject_a, 1)
    return html

dd.patch_block("8784", "PARSE_Page_Html", patch, "IAG-36-FRONT", apply=APPLY)
if not APPLY:
    print("DRY RUN ok (use --apply)")
