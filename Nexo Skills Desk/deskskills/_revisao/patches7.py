def patch_8195_v4(html):
    a = '<label style="font-size:11.5px;color:var(--mut);font-weight:600;margin:0 2px 0 8px">Eu sou</label><select id="nx_eu_sou"'
    assert html.count(a) == 1
    html = html.replace(a, '<label class="nxeu" style="font-size:11.5px;color:var(--mut);font-weight:600;margin:0 2px 0 8px">Eu sou</label><select class="nxeu" id="nx_eu_sou"')
    a = '<label style="display:flex;align-items:center;gap:5px;font-size:11.5px;color:var(--mut);font-weight:600;margin:0 4px"><input type="checkbox" id="nx_sou_gestor"'
    assert html.count(a) == 1
    html = html.replace(a, '<label class="nxeu" style="display:flex;align-items:center;gap:5px;font-size:11.5px;color:var(--mut);font-weight:600;margin:0 4px"><input type="checkbox" id="nx_sou_gestor"')
    return html
