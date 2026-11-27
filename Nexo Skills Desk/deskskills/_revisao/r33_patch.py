# -*- coding: utf-8 -*-
"""R33 - RFQ Agent (8195 iagentics / 8531 hmg), bloco PARSE_Page_Html: aba Fornecedores reestruturada.
- Caixa de convites no topo (fixa ao rolar): o usuario adiciona fornecedores de varias buscas e convida todos de uma vez.
- Busca segmentada: Cadastro | Busca com IA | Novo fornecedor (manual entra na caixa em vez de convidar direto).
- Resultados com "+ Adicionar" / "Na caixa" / "Ja convidado"; "Adicionar todos".
- "Ja convidados" em secao propria, com lembrete (inalterado).
Mesmas chamadas de API de antes (Buscar Fornecedor Cadastro/IA, Sugerir Fornecedores, Consultar CNPJ, Convidar Fornecedor).
Requer R32. fn(html) -> html e puro."""
import os
import r32_patch

AQUI = os.path.dirname(os.path.abspath(__file__))
JS = open(os.path.join(AQUI, "r33_forn.js"), encoding="utf-8").read().replace("\r\n", "\n").strip()
CSS = (
    ".fv{display:flex;flex-direction:column;gap:14px}.fv .btn.mini{margin:0}.fv label{margin:10px 0 4px}"
    ".fv h3{margin:0;font-size:14px;display:flex;align-items:center;gap:6px}.fv h4{margin:0;font-size:13px;display:flex;align-items:center;gap:6px}"
    ".fv-box{position:sticky;top:0;z-index:6;background:var(--white);border:1.5px solid var(--vibrante);border-radius:14px;padding:12px 14px;box-shadow:0 8px 22px rgba(6,14,40,.10)}"
    ".fv-box.vazia{border-style:dashed;border-color:var(--claro);box-shadow:none}"
    ".fv-bhead,.fv-head,.fv-rhead{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}"
    ".fv-cnt{background:var(--vibrante);color:#fff;border-radius:99px;min-width:22px;text-align:center;padding:1px 8px;font-size:12px;font-weight:700}"
    ".fv-box.vazia .fv-cnt{background:var(--cinza);color:var(--mut)}"
    ".fv-vazio{font-size:12.5px;color:var(--mut);margin-top:6px;line-height:1.5}"
    ".fv-itens{display:flex;flex-direction:column;gap:6px;margin-top:10px;max-height:220px;overflow:auto}"
    ".fv-it{display:flex;align-items:center;gap:10px;background:var(--cinza);border-radius:10px;padding:8px 6px 8px 12px}"
    ".fv-it.com-erro{background:var(--errsf)}.fv-it .info{flex:1;min-width:0}.fv-it .nome{font-weight:600;font-size:13px}"
    ".fv-it .mail{font-size:12px;color:var(--mut);word-break:break-all}.fv-it input{padding:6px 9px;font-size:12.5px;margin-top:4px;background:var(--white)}"
    ".fv-rm{background:none;border:0;font-size:20px;line-height:1;color:var(--faint);cursor:pointer;padding:4px 9px;border-radius:8px}"
    ".fv-rm:hover,.fv-rm:focus-visible{color:var(--err);background:var(--white)}"
    ".fv-bfoot{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:10px;padding-top:10px;border-top:1px solid var(--line-soft)}"
    ".fv-bfoot select{width:auto;max-width:220px;padding:7px 10px}.fv-bfoot label{margin:0}.fv-bfoot .esp{flex:1}"
    ".fv-sec{border:1px solid var(--line);border-radius:14px;padding:14px}.fv-head{margin-bottom:10px}"
    ".fv-hint{font-size:12px;color:var(--faint)}"
    ".fv-seg{display:inline-flex;flex-wrap:wrap;margin-bottom:4px;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--white)}"
    ".fv-seg button{background:var(--white);border:0;border-right:1px solid var(--line);padding:8px 16px;font-size:12.5px;font-weight:600;color:var(--mut);cursor:pointer;font-family:var(--font);width:auto}"
    ".fv-seg button:last-child{border-right:0}.fv-seg button:hover{background:var(--cinza);color:var(--escuro)}"
    ".fv-seg button.on{background:var(--vibrante);color:#fff}.fv-seg button:focus-visible{outline:2px solid var(--vibrante);outline-offset:-2px}"
    ".fv-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0 14px}"
    ".fv-acts{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:12px}"
    ".fv-sub{font-size:12px;color:var(--mut);margin-top:2px}.fv-err{font-size:12px;color:var(--err);margin-top:3px}"
    ".fv-res:not(:empty){margin-top:14px;border-top:1px solid var(--line-soft);padding-top:12px}"
    ".fv-rhead{margin-bottom:4px}"
    ".fv-card{display:flex;gap:12px;align-items:center;padding:10px 10px;border-radius:10px;border-top:1px solid var(--line-soft)}"
    ".fv-card.on{background:#F2F5FF;border-top-color:transparent}.fv-card.off{opacity:.65}"
    ".fv-card .info{flex:1;min-width:0}.fv-card .mail{font-size:12px;color:var(--mut);word-break:break-all}"
    ".fv-card .btn{white-space:nowrap}"
    ".fv-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
    "@media(max-width:720px){.fv-box{padding:10px 12px}.fv-itens{max-height:150px}.fv-card{flex-wrap:wrap}.fv-card .btn,.fv-card .chip{margin-left:auto}}"
)
INI = "function renderForn(){"
FIM = "async function fup("
MARCA = "<!-- R33-FORN-CAIXA -->"


def fn(html):
    assert MARCA not in html, "R33 ja aplicado"
    if r32_patch.MARCA not in html:
        html = r32_patch.fn(html)
    assert html.count(INI) == 1 and html.count(FIM) == 1, "ancoras renderForn/fup"
    i = html.index(INI); j = html.index(FIM)
    assert 0 < j - i < 15000, j - i
    html = html[:i] + JS + "\n" + html[j:]
    html = r32_patch.r31_patch._troca(html, "</style>\n</head>", CSS + "</style>\n</head>", "css")
    html = html.replace(r32_patch.MARCA, r32_patch.MARCA + MARCA, 1)
    # regras da plataforma
    assert "{{" not in html, "chaves duplas"
    JS.encode("cp1252")
    CSS.encode("cp1252")
    for a in ('id="m_desc"', "bc_desc", "descricao:desc", "aviso_geral"):  # ancoras do regress (FORN-03)
        assert a in html, a
    return html


if __name__ == "__main__":
    from dm_deploy import node_check
    p = os.path.join(AQUI, "r31_live", "iagentics_8195__PARSE_Page_Html.txt")
    a = open(p, encoding="utf-8").read(); b = fn(a)
    open(p.replace(".txt", "_R33.html"), "w", encoding="utf-8").write(b)
    print("iagentics_8195: %d -> %d bytes, node --check OK: %d" % (len(a), len(b), node_check(b, "r33")))
