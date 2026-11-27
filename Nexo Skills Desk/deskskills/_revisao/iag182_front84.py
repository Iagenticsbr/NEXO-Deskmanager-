import sys, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

MARK = "tb_ausencia"

MARKUP = ('<div id="tb_centros" style="display:none"',  # insert BEFORE this known block
"""<div id="tb_ausencia" style="display:none">
<h2>Minha ausência</h2>
<p class="sub">Cadastre um período de férias ou licença e quem assume suas aprovações. Durante o período, as novas requisições (e as pendentes) vão para o delegado; no fim, a fila volta para você automaticamente.</p>
<div id="au_estado" class="callout" style="display:none"></div>
<div class="frm2">
<div><label for="au_inicio">Início</label><input id="au_inicio" type="date"></div>
<div><label for="au_fim">Fim</label><input id="au_fim" type="date"></div>
</div>
<label for="au_delegado">Delegado (quem assume)</label><input id="au_delegado" type="text" placeholder="Nome de quem vai aprovar no seu lugar">
<label for="au_delegado_email">E-mail do delegado (opcional)</label><input id="au_delegado_email" type="email" placeholder="delegado@empresa.com">
<div class="acao-bar"><button class="btn mini" type="button" onclick="salvarAusencia()">Salvar ausência</button> <button class="btn ghost mini" type="button" onclick="cancelarAusencia()">Encerrar ausência</button></div>
</div>
<div id="tb_centros" style="display:none\"""")

JS = ("if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}",
"""async function carregarAusencia(){
var r=await api({acao:'ListarAusencia'});
var box=el('au_estado');
if(r.ok!=='S'){if(box){box.style.display='block';box.textContent=r.erro||'Não foi possível carregar.'}return}
var a={};try{a=JSON.parse(r.ausencia_json||'{}')}catch(e){}
if(a&&a.inicio){if(el('au_inicio'))el('au_inicio').value=a.inicio;if(el('au_fim'))el('au_fim').value=a.fim;if(el('au_delegado'))el('au_delegado').value=a.delegado||'';if(el('au_delegado_email'))el('au_delegado_email').value=a.delegado_email||''}
if(box){box.style.display='block';box.textContent=(r.ativa==='S')?('Ausência ATIVA: '+esc(a.inicio)+' a '+esc(a.fim)+' · delegado para '+esc(a.delegado)+'.'):(a&&a.inicio?('Última ausência: '+esc(a.inicio)+' a '+esc(a.fim)+(String(a.ativo||'S').toUpperCase()==='N'?' (encerrada)':' (fora do período hoje)')+'.'):'Nenhuma ausência cadastrada.')}
}
async function salvarAusencia(){
var r=await api({acao:'SalvarAusencia',inicio:(el('au_inicio').value||''),fim:(el('au_fim').value||''),delegado:(el('au_delegado').value||'').trim(),delegado_email:(el('au_delegado_email').value||'').trim()});
if(r.ok==='S'){toast('Ausência salva.'+(Number(r.transferidas||0)?(' '+r.transferidas+' pendência(s) transferida(s).'):''));carregarAusencia()}else{toast(r.erro||'Falha ao salvar.',true)}
}
async function cancelarAusencia(){
var r=await api({acao:'CancelarAusencia'});
if(r.ok==='S'){toast('Ausência encerrada. Fila de volta para você.');carregarAusencia()}else{toast(r.erro||'Falha.',true)}
}
if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}""")

def patch(html):
    assert MARK not in html, "ja aplicado"
    # markup
    assert MARKUP[0] in html, "ancora tb_centros nao encontrada"
    html = html.replace(MARKUP[0], MARKUP[1], 1)
    # tab button
    tabanchor = '<button class="tab" data-tab="centros" onclick="tab(\'centros\')">Centros de custo</button>'
    assert tabanchor in html, "tab centros nao encontrada"
    html = html.replace(tabanchor, '<button class="tab" data-tab="ausencia" onclick="tab(\'ausencia\')">Minha ausência</button>' + tabanchor, 1)
    # tab() switch list
    tablist = "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas','centros']"
    assert tablist in html
    html = html.replace(tablist, "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas','centros','ausencia']", 1)
    # tab() hooks: add if(t==='ausencia')carregarAusencia()
    hookanchor = "if(t==='fluxo')carregarFluxo();"
    assert hookanchor in html
    html = html.replace(hookanchor, hookanchor + "if(t==='ausencia')carregarAusencia();", 1)
    # VIEWS + TIT
    assert "centros:['centros']};" in html
    html = html.replace("centros:['centros']};", "centros:['centros'],ausencia:['ausencia']};", 1)
    assert "centros:'Centros de custo'};" in html
    html = html.replace("centros:'Centros de custo'};", "centros:'Centros de custo',ausencia:'Minha ausência'};", 1)
    # JS funcs
    assert JS[0] in html
    html = html.replace(JS[0], JS[1], 1)
    return html

APPLY = "--apply" in sys.argv
if not APPLY:
    dd.patch_block("8784", "PARSE_Page_Html", patch, "IAG-182-FRONT", apply=False)
    print("DRY RUN ok"); sys.exit(0)

# persistence-verified apply
for c in range(1, 13):
    d, fluxo, tok = dd.pull("8784")
    pg = next(b for b in fluxo["config"] if b["name"] == "PARSE_Page_Html")
    if MARK in pg["jsonata"]:
        print("FRONT persisted (cycle %d)" % c); break
    pg["jsonata"] = patch(pg["jsonata"])
    dd.node_check(pg["jsonata"], "iag182front")
    dd.put("8784", fluxo, tok)
    time.sleep(5)
else:
    print("FALHOU"); sys.exit(1)
