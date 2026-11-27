import re

def patch_back_estrito(code):
    a = '    if vinculo:\n     cats_json = json.loads(vinculo.get("Campo29") or "[]")\n'
    assert code.count(a) == 1, "vinculo"
    code = code.replace(a, '    if True:\n     cats_json = json.loads((vinculo or {}).get("Campo29") or "[]")\n')
    if "if cat_rfq and cat_rfq not in categorias_comprador:" in code:
        code = code.replace("if cat_rfq and cat_rfq not in categorias_comprador:", "if cat_rfq not in categorias_comprador:")
    rx = "except Exception:\n    categorias_comprador = None"
    if rx in code:
        code = code.replace(rx, "except Exception:\n    categorias_comprador = set()")
    return code

def patch_front_dossie(html):
    a = "async function abrirDossie(rfq){"
    assert html.count(a) == 1
    html = html.replace(a, "function nxQ(){var o='',g=false;try{o=localStorage.getItem('nx_chave_operador')||'';g=localStorage.getItem('nx_sou_gestor')==='1'}catch(e){}return {chaveOperador:o,papel:g?'gestor':''}}" + a)
    a = "api(W95,{acao:'Dossie',chaveRFQ:rfq})"
    assert html.count(a) >= 1
    html = html.replace(a, "api(W95,Object.assign({acao:'Dossie',chaveRFQ:rfq},nxQ()))")
    a = "api(W95,{acao:'Dossie',chaveRFQ:DOS.rfq.rfq})"
    assert html.count(a) == 1
    html = html.replace(a, "api(W95,Object.assign({acao:'Dossie',chaveRFQ:DOS.rfq.rfq},nxQ()))")
    a = "el('vazio_rfqs').style.display=lista.length?'none':'block';"
    assert html.count(a) == 1
    html = html.replace(a, a + "el('vazio_rfqs').textContent=(D.filtro_aplicado?'Nenhuma cotação nas suas categorias. Se isso não é esperado, peça à Torre de Controle para vincular suas categorias.':'Nenhuma RFQ encontrada.');")
    return html
