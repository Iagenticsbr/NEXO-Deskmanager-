
def patch_8195_v3(html):
    # aba Mapa vazia -> CTA / estado vazio
    a = "function renderMapaTab(){var box=el('tb_mapa');if(!box)return;box.innerHTML='<div id=\"mapa_tab_inner\"></div>"
    assert html.count(a) == 1, "renderMapaTab nao bate"
    b = ("function mapaCta(){if(!DOS||!DOS.propostas||!DOS.propostas.length)return '<div class=\"empty\">Ainda não há propostas para comparar. Convide fornecedores e aguarde as respostas.</div>';"
         "var aprovada=(DOS.rfq.status||'').toLowerCase()==='cotacao aprovada';"
         "if(!MAPA&&!aprovada)return '<div class=\"acao-bar\" style=\"margin:0 0 10px\"><button class=\"btn sec mini\" onclick=\"mapa(this)\">Gerar mapa comparativo (IA)</button></div>';"
         "if(!MAPA&&aprovada)return '<div class=\"empty\">Cotação já aprovada. Veja o resultado na aba Propostas.</div>';return ''}"
         "function renderMapaTab(){var box=el('tb_mapa');if(!box)return;box.innerHTML=mapaCta()+'<div id=\"mapa_tab_inner\"></div>")
    html = html.replace(a, b)
    a = "(q.justificativa?'<div style=\"margin-top:14px\">"
    assert html.count(a) == 1, "justificativa nao bate"
    html = html.replace(a, "(q.justificativa&&String(q.justificativa).trim()!=='0'?'<div style=\"margin-top:14px\">")
    return html
