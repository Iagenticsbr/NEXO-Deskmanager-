# -*- coding: utf-8 -*-
"""IAG-309: patch v3 do PARSE_Page_Html da Central de Compradores (8784 / hmg 8545), sobre a v2 da IAG-307.
- tela do requisitante: prazo do parecer no resumo, chip "Atrasado", vencimento no aviso de Minhas requisicoes e na lista
- visao "Aprovacao do gestor" (master): campo "Prazo do parecer tecnico (dias uteis)" gravado em CFG:parecer_prazo_dias"""
import front_8545 as V2

MARCA3 = "/* IAG-309 v3 */"


def _rep(h, antes, depois, n=1):
    c = h.count(antes)
    assert c == n, "trecho encontrado %d vezes (esperado %d): %r" % (c, n, antes[:90])
    return h.replace(antes, depois)


CSS_EXTRA = ("/* IAG-309 v3 */\n.pt-ri.late{background:var(--errsf)}.pt-ri.late b{color:var(--err)}\n"
             ".pt-vence{font-weight:600}.pt-vence.late{color:var(--err)}\n#fx_pt_prazo{max-width:110px}\n")
CSS = V2.CSS.replace("</style>", CSS_EXTRA + "</style>")

JS_EXTRA = r"""
/* IAG-309 v3: prazo do parecer */
function ptDia(s){var m=String(s||'').match(/(\d{4})-(\d{2})-(\d{2})/);return m?(m[3]+'/'+m[2]+'/'+m[1]):''}
function ptVence(x){if(!x||!x.vence_em)return '';if(x.status!=='pendente')return '';return ' \u00b7 <span class="pt-vence'+(x.atrasado?' late':'')+'">'+(x.atrasado?'prazo vencido em ':'devolver at\u00e9 ')+ptDia(x.vence_em)+'</span>'}
function ptPrazoRi(p){if(!p||!p.vence_em)return '';var late=p.status==='pendente'&&p.atrasado;var t=p.status==='pendente'?(late?'Venceu em '+ptDia(p.vence_em):'At\u00e9 '+ptDia(p.vence_em)):ptDia(p.vence_em);
return '<div class="pt-ri'+(late?' late':'')+'"><span>Prazo'+(p.lembretes?' \u00b7 '+p.lembretes+' lembrete'+(p.lembretes>1?'s':''):'')+'</span><b>'+t+'</b></div>'}
function ptPrazoCfg(c){var i=el('fx_pt_prazo');if(!i)return;var v=Number(((c||{}).parecer_prazo_dias||{}).valor||3);i.value=v>0?v:3}
async function ptSalvarPrazo(){var i=el('fx_pt_prazo');var v=parseInt(i&&i.value||'',10);if(!v||v<1||v>30){toast('Informe de 1 a 30 dias \u00fateis.',true);return}
var r=await api({acao:'SalvarConfigNexo',chave:'parecer_prazo_dias',valor:v});if(r.ok==='S'){toast('Prazo do parecer t\u00e9cnico salvo: '+v+' dia'+(v>1?'s':'')+' \u00fate'+(v>1?'is':'l')+'.')}else{toast(r.erro||'Falha ao salvar.',true)}}
"""

JS = V2.JS
JS = _rep(JS, "function ptChip(st,r){if(st==='pendente')return '<span class=\"pt-chip pend\">Aguardando seu parecer</span>';",
          "function ptChip(st,r,late){if(st==='pendente')return late?'<span class=\"pt-chip err\">Prazo vencido</span>':'<span class=\"pt-chip pend\">Aguardando seu parecer</span>';")
JS = _rep(JS, "ptChip(x.status,x.resultado)", "ptChip(x.status,x.resultado,x.atrasado)")
JS = _rep(JS, "ptChip(p.status,p.resultado)", "ptChip(p.status,p.resultado,p.atrasado)", 1)
JS = _rep(JS, "' \\u00b7 pedido por '+esc(x.solicitado_por||'Compras')+' em '+ptData(x.solicitado_em)+'</span><button class=\"btn mini\" type=\"button\" data-pt-ir=",
          "' \\u00b7 pedido por '+esc(x.solicitado_por||'Compras')+' em '+ptData(x.solicitado_em)+ptVence(x)+'</span><button class=\"btn mini\" type=\"button\" data-pt-ir=")
JS = _rep(JS, "+(x.devolvido_em?' \\u00b7 devolvido em '+ptData(x.devolvido_em):'')+'</div></div>'",
          "+(x.devolvido_em?' \\u00b7 devolvido em '+ptData(x.devolvido_em):'')+ptVence(x)+'</div></div>'")
JS = _rep(JS, "<div class=\"pt-ri\"><span>Pedido em</span><b>'+ptData(p.solicitado_em)+'</b></div></div>';",
          "<div class=\"pt-ri\"><span>Pedido em</span><b>'+ptData(p.solicitado_em)+'</b></div>'+ptPrazoRi(p)+'</div>';")
JS = JS.replace("</script>", JS_EXTRA + "</script>")
assert JS.count(JS_EXTRA) == 1

FLUXO_ANCORA = '<h2 style="margin-top:22px;font-size:14px">Gestores que aparecem'
FLUXO_HTML = ('<h2 style="margin-top:22px;font-size:14px">Prazo do parecer técnico</h2>'
              '<p class="sub">Dias úteis que o requisitante tem para devolver o parecer técnico pedido por Compras. Compras pode trocar o prazo em cada pedido. '
              'Depois do vencimento, a rotina das 08:00 lembra o requisitante uma vez por dia útil até ele devolver.</p>'
              '<div class="acao-bar" style="margin-top:0"><input id="fx_pt_prazo" type="number" min="1" max="30" value="3" aria-label="Prazo do parecer técnico em dias úteis">'
              '<span class="mq-sub">dias úteis</span><button class="btn mini" type="button" onclick="ptSalvarPrazo()">Salvar prazo</button></div>\n')
FLUXO_JS_A = "t.checked=on;t.disabled=false;estadoFluxo(on);"
FLUXO_JS_B = "t.checked=on;t.disabled=false;estadoFluxo(on);if(typeof ptPrazoCfg==='function')ptPrazoCfg(c);"


def upgrade(h):
    """Troca a v2 (IAG-307) pela v3 (IAG-309) e acrescenta o campo de prazo na visao de fluxo."""
    assert V2.MARCA2 in h, "IAG-307 v2 nao encontrado"
    assert MARCA3 not in h, "IAG-309 v3 ja aplicado"
    h = _rep(h, V2.CSS, CSS)
    h = _rep(h, V2.JS, JS)
    h = _rep(h, FLUXO_ANCORA, FLUXO_HTML + FLUXO_ANCORA)
    h = _rep(h, FLUXO_JS_A, FLUXO_JS_B)
    return h
