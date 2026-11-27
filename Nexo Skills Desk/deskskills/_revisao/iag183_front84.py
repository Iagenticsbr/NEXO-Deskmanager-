import sys, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

MARK = "tb_destravar"

# markup inserted before tb_ausencia block
MARKUP = ('<div id="tb_ausencia" style="display:none">',
"""<div id="tb_destravar" style="display:none">
<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap"><h2 style="margin:0">Destravar RCs</h2><button class="btn sec mini" type="button" onclick="carregarTravadas()">Atualizar</button></div>
<p class="sub">RCs paradas além do prazo (SLA) ou com aprovador inativo/ausente. Aprove, reprove ou reatribua — a justificativa é obrigatória e fica registrada na trilha.</p>
<div id="dz_cfg" style="display:none" class="frm2"><div><label for="dz_dias">Prazo (dias) para considerar travada</label><input id="dz_dias" type="number" min="1" value="3"><button class="btn ghost mini" type="button" style="margin-top:6px" onclick="salvarDzDias()">Salvar prazo</button></div></div>
<div id="dz_lista"><div class="spin">Carregando…</div></div>
</div>
<div id="tb_ausencia" style="display:none">""")

JS = ("async function carregarAusencia(){",
"""var DZ=[];
async function carregarTravadas(){
var box=el('dz_lista');box.innerHTML='<div class="spin">Carregando…</div>';
var r=await api({acao:'ListarRCsTravadas'});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'Não foi possível carregar.')+'</div>';return}
try{DZ=JSON.parse(r.travadas_json||'[]')}catch(e){DZ=[]}
var cfg=el('dz_cfg');if(cfg){cfg.style.display=(NXC&&NXC.perfis&&NXC.perfis.indexOf('master')>-1)?'grid':'none';if(el('dz_dias'))el('dz_dias').value=r.x_dias||3}
if(!DZ.length){box.innerHTML='<div class="empty">Nenhuma RC travada. Tudo dentro do prazo.</div>';return}
box.innerHTML=DZ.map(function(p,i){
return '<div class="linha-c" style="flex-direction:column;align-items:stretch"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><div class="info"><div class="nome">'+esc(p.rc)+' — '+esc(p.solicitante)+'</div>'+
'<div class="mail">Centro de custo '+esc(p.centro_custo||'—')+' · Total R$ '+esc(p.valor)+' · Aprovador: '+esc(p.aprovador||'(sem aprovador)')+'</div>'+
'<div class="chips-wrap">'+(p.motivos||[]).map(function(m){return '<span class="chip warn">'+esc(m)+'</span>'}).join('')+'</div></div></div>'+
'<div style="margin-top:8px"><button class="btn ghost mini" type="button" onclick="nxCarregarCadeia(\\''+esc(p.pacote)+'\\',\\'nxcad_dz_'+i+'\\')">Ver cadeia</button></div>'+
'<div class="nxcad" id="nxcad_dz_'+i+'"></div>'+
'<div style="margin-top:8px"><label>Justificativa (obrigatória)</label><input type="text" id="dz_just_'+i+'" placeholder="Por que está destravando esta RC?"></div>'+
'<div style="margin-top:6px"><label>Reatribuir para (opcional)</label><input type="text" id="dz_reatr_'+i+'" placeholder="Nome do novo aprovador"></div>'+
'<div class="acao-bar"><button class="btn ok mini" type="button" onclick="destravar('+i+',\\'aprovar\\')">Aprovar</button> <button class="btn danger mini" type="button" onclick="destravar('+i+',\\'reprovar\\')">Reprovar</button> <button class="btn mini" type="button" onclick="destravar('+i+',\\'reatribuir\\')">Reatribuir</button></div></div>';
}).join('');
}
async function destravar(i,decisao){
var p=DZ[i];var just=(el('dz_just_'+i).value||'').trim();
if(!just){toast('A justificativa é obrigatória.',true);return}
var reatr=(el('dz_reatr_'+i).value||'').trim();
if(decisao==='reatribuir'&&!reatr){toast('Informe para quem reatribuir.',true);return}
var r=await api({acao:'DestravarRC',rc_pacote:p.pacote,decisao:decisao,justificativa:just,reatribuir_para:reatr});
if(r.ok==='S'){toast('RC '+(decisao==='aprovar'?'aprovada':(decisao==='reprovar'?'reprovada':'reatribuída'))+' pelo superaprovador. Aprovador original '+(r.notificacao==='email'?'notificado por e-mail.':'avisado na trilha.'));carregarTravadas()}else{toast(r.erro||'Falha.',true)}
}
async function salvarDzDias(){
var v=parseInt(el('dz_dias').value||'3',10);if(!v||v<1){toast('Prazo inválido.',true);return}
var r=await api({acao:'SalvarConfigNexo',chave:'destravar_dias',valor:v});
if(r.ok==='S'){toast('Prazo salvo.');carregarTravadas()}else{toast(r.erro||'Falha.',true)}
}
async function carregarAusencia(){""")

def patch(html):
    assert MARK not in html, "ja aplicado"
    assert MARKUP[0] in html, "ancora tb_ausencia nao encontrada"
    html = html.replace(MARKUP[0], MARKUP[1], 1)
    # tab button before ausencia tab
    tabanchor = '<button class="tab" data-tab="ausencia" onclick="tab(\'ausencia\')">Minha ausência</button>'
    assert tabanchor in html, "tab ausencia nao encontrada"
    html = html.replace(tabanchor, '<button class="tab" data-tab="destravar" onclick="tab(\'destravar\')">Destravar RCs</button>' + tabanchor, 1)
    # tab() switch list
    tablist = "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas','centros','ausencia']"
    assert tablist in html
    html = html.replace(tablist, tablist[:-1] + ",'destravar']", 1)
    # tab() hook
    hookanchor = "if(t==='ausencia')carregarAusencia();"
    assert hookanchor in html
    html = html.replace(hookanchor, hookanchor + "if(t==='destravar')carregarTravadas();", 1)
    # VIEWS + TIT
    assert "ausencia:['ausencia']};" in html
    html = html.replace("ausencia:['ausencia']};", "ausencia:['ausencia'],destravar:['destravar']};", 1)
    assert "ausencia:'Minha ausência'};" in html
    html = html.replace("ausencia:'Minha ausência'};", "ausencia:'Minha ausência',destravar:'Destravar RCs'};", 1)
    # Acessos checkbox: add superaprovador. editarAcesso + salvarAcesso use ['gestor','comprador','master']
    assert "['gestor','comprador','master'].forEach(function(k){el('ac_'+k).checked=p.perfis.indexOf(k)>-1})" in html
    html = html.replace("['gestor','comprador','master'].forEach(function(k){el('ac_'+k).checked=p.perfis.indexOf(k)>-1})",
                        "['gestor','comprador','master','superaprovador'].forEach(function(k){var e=el('ac_'+k);if(e)e.checked=p.perfis.indexOf(k)>-1})", 1)
    assert "var pf=['gestor','comprador','master'].filter(function(k){return el('ac_'+k).checked})" in html
    html = html.replace("var pf=['gestor','comprador','master'].filter(function(k){return el('ac_'+k).checked})",
                        "var pf=['gestor','comprador','master','superaprovador'].filter(function(k){var e=el('ac_'+k);return e&&e.checked})", 1)
    # add the superaprovador checkbox markup next to the master checkbox (ac_master)
    # find a label/checkbox pattern for ac_master
    cbanchor = 'id="ac_master"'
    assert cbanchor in html, "checkbox ac_master nao encontrado"
    # insert a new checkbox block right after the master checkbox's enclosing label close.
    # We search the surrounding structure dynamically: add before the closest following '</div>' is risky.
    # Simpler: append a superaprovador checkbox right after the <input ... id="ac_master" ...> element's label text.
    import re
    m = re.search(r'(<label[^>]*class="chk"[^>]*>\s*<input[^>]*id="ac_master"[^>]*>[^<]*</label>)', html)
    if m:
        html = html.replace(m.group(1), m.group(1) + '<label class="chk"><input type="checkbox" id="ac_superaprovador"> Superaprovador (destrava RCs)</label>', 1)
    else:
        # fallback: insert near PF_NOME def
        m2 = re.search(r'(<input[^>]*id="ac_master"[^>]*>[^<]*)', html)
        assert m2, "nao achei layout do checkbox master"
        html = html.replace(m2.group(1), m2.group(1) + '</label><label class="chk"><input type="checkbox" id="ac_superaprovador"> Superaprovador', 1)
    # PF_NOME add label
    assert "var PF_NOME={master:'Torre de Controle',comprador:'Comprador',gestor:'Gestor'};" in html
    html = html.replace("var PF_NOME={master:'Torre de Controle',comprador:'Comprador',gestor:'Gestor'};",
                        "var PF_NOME={master:'Torre de Controle',comprador:'Comprador',gestor:'Gestor',superaprovador:'Superaprovador'};", 1)
    # JS funcs
    assert JS[0] in html
    html = html.replace(JS[0], JS[1], 1)
    return html

APPLY = "--apply" in sys.argv
if not APPLY:
    dd.patch_block("8784", "PARSE_Page_Html", patch, "IAG-183-FRONT", apply=False)
    print("DRY RUN ok"); sys.exit(0)

for c in range(1, 40):
    try:
        d, fluxo, tok = dd.pull("8784")
    except Exception as e:
        print("cycle %d pull falhou: %s" % (c, e)); time.sleep(6); continue
    pg = next(b for b in fluxo["config"] if b["name"] == "PARSE_Page_Html")
    if MARK in pg["jsonata"]:
        print("IAG-183 FRONT persisted (cycle %d)" % c); break
    pg["jsonata"] = patch(pg["jsonata"])
    dd.node_check(pg["jsonata"], "iag183front")
    try:
        dd.put("8784", fluxo, tok)
    except Exception as e:
        print("cycle %d put falhou (%s), repetindo..." % (c, type(e).__name__)); time.sleep(6); continue
    time.sleep(5)
else:
    print("FALHOU apos 39 ciclos"); sys.exit(1)
