"""Teste do formulario novo (r10_form_v2.html) isolado, com stubs do backend 8238. Uso: python r10_form_test.py [W H]"""
import sys, json, base64
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1366, 800)
SRC = sys.argv[3] if len(sys.argv) > 3 else "r10_form_v2.html"
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
CATS = json.loads(base64.b64decode(C["CST_AUTOCAT_MAP_B64"]).decode())
assert len(CATS) == 15
tpl = open(SRC, encoding="utf-8").read()
for k, v in {"__USER_NAME_HTML__": "Ronaldo Bueno", "__USER_EMAIL_HTML__": "ronaldo@x.com", "__USER_NAME_ATTR__": "Ronaldo Bueno", "__USER_EMAIL_ATTR__": "ronaldo@x.com", "__CLIENT_NAME_ATTR__": "Cli",
             "__USER_COSTCENTER_ATTR__": "", "__MAESTRO_URL_JSON__": json.dumps("https://stub.test/m"), "__CONTEXT_TOKEN_JSON__": '"tok"', "__CATEGORIES_JSON__": json.dumps(CATS, ensure_ascii=False)}.items():
    tpl = tpl.replace(k, v)
assert "__" not in tpl.replace("__proto__", "")
submits = []


def stub(route, request):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    if request.url.startswith("https://form.test/"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=tpl)
    if request.url.startswith("https://stub.test/"):
        b = json.loads(request.post_data or "{}")
        c = b.get("case")
        if c == "listar_aprovadores":
            r = {"ok": True, "aprovadores": ["Ana Gestora", "Bruno Gestor"], "obrigatorio": "--aprov" in sys.argv}
        elif c == "buscar_catalogo":
            t = (b.get("termo") or "").lower()
            r = {"ok": True, "resultados": [{"descricao": "Cadeira de escritório ergonômica", "codigo": "MAT-001", "categoria": "Mobiliário", "unidade": "UN", "preco_referencia": "450,00"}] if "cadeira" in t else []}
        elif c == "submit_rc":
            submits.append(b)
            r = {"ok": True, "itens": [{"rc_code": "RC-TESTE-01"}], "analise": {"resumo_para_comprador": "ok", "categoria": "Teste"}}
        elif c in ("listar_rascunhos",):
            r = {"ok": True, "rascunhos": []}
        elif c == "listar_centros_custo":
            r = {"ok": True, "tem_hierarquia": False, "centros": []}
        else:
            r = {"ok": True}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
    return route.continue_()


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    msgs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route("**/*", stub)
    pg.goto("https://form.test/f")
    pg.wait_for_timeout(1500)
    n_chips = pg.eval_on_selector_all(".tipo", "e=>e.length")
    n_opts = pg.eval_on_selector_all("#tipoSel option", "e=>e.length")
    print("chips:", n_chips, "| opcoes extras:", n_opts - 1, "| total tipos:", n_chips + n_opts - 1)
    assert n_chips + n_opts - 1 == 15
    pg.screenshot(path="shots/r10_form_vazio_%dx%d.png" % (W, H))
    # 1) tipo + item do catalogo
    pg.click(".tipo[data-id='7987']")
    assert pg.eval_on_selector(".tipo[data-id='7987']", "e=>e.getAttribute('aria-checked')") == "true"
    pg.fill(".f-item", "cadeira"); pg.wait_for_timeout(900)
    assert pg.is_visible(".sugg-item"), "autocomplete do catalogo nao abriu"
    pg.click(".sugg-item")
    val = pg.input_value(".f-val"); un = pg.input_value(".f-un")
    print("apos catalogo: valor=%s un=%s cat=%s" % (val, un, pg.input_value(".f-cat")))
    pg.fill(".f-qtd", "10"); pg.wait_for_timeout(100)
    tot = pg.inner_text("#pvTot")
    print("total no resumo (10 x valor):", tot)
    assert "450" in tot
    # item fora do catalogo mostra o aviso
    pg.click("#btnAddItem"); pg.fill("#itensWrap .item-row:nth-child(2) .f-item", "Parafuso especial")
    assert pg.is_visible("#itensWrap .item-row:nth-child(2) .semcad-lbl"), "aviso 'fora do catalogo' nao apareceu"
    # 2) urgencia sugere data e aparece no resumo
    pg.click("#urgPills .pill[data-v='alta']"); pg.wait_for_timeout(200)
    dt = pg.input_value("#data_necessidade"); print("data sugerida pela urgencia alta:", dt, "| hint visivel:", pg.is_visible("#dataHint"))
    assert dt and pg.is_visible("#dataHint")
    print("resumo urgencia:", pg.inner_text("#pvUrg"), "| data:", pg.inner_text("#pvData"))
    # 3) pendencias clicaveis
    falt = pg.eval_on_selector_all("#pvFalta button", "e=>e.map(x=>x.textContent)")
    print("pendencias:", falt)
    assert any("centro de custo" in x.lower() for x in falt) and any("valor" in x.lower() for x in falt)
    pg.click("#pvFalta button >> nth=0"); pg.wait_for_timeout(200)
    print("foco apos clicar na 1a pendencia:", pg.evaluate("document.activeElement.className||document.activeElement.id"))
    pg.screenshot(path="shots/r10_form_preenchendo_%dx%d.png" % (W, H))
    # 4) MIA preenche via postMessage (como a casca faz)
    pg.evaluate("window.postMessage({nx:'prefill',campos:{autocategoria:'7991',itens:[{item:'Licenca Figma',quantidade:3,unidade:'Licenca',valor_estimado:1200}],urgencia:'critica',data_necessidade:'2026-10-25',centro_custo:'TI-100',justificativa:'Equipe de design'}},'*')")
    pg.wait_for_timeout(800)
    st = pg.evaluate("({tipo:document.getElementById('pvTipo').textContent,itens:document.querySelectorAll('#itensWrap .item-row').length,item:document.querySelector('.f-item').value,qtd:document.querySelector('.f-qtd').value,un:document.querySelector('.f-un').value,urg:document.getElementById('urgencia').value,data:document.getElementById('data_necessidade').value,cc:document.getElementById('centro_custo').value,just:document.getElementById('justificativa').value,banner:document.getElementById('message').textContent})")
    print("apos prefill:", st)
    assert st["urg"] == "critica" and st["data"] == "2026-10-25" and st["cc"] == "TI-100" and st["item"] == "Licenca Figma" and st["qtd"] == "3" and st["itens"] == 1
    # merge: ajusta so a quantidade e a urgencia
    pg.evaluate("window.postMessage({nx:'prefill',merge:true,campos:{quantidade:25,urgencia:'alta'}},'*')"); pg.wait_for_timeout(500)
    st2 = pg.evaluate("({qtd:document.querySelector('.f-qtd').value,urg:document.getElementById('urgencia').value,item:document.querySelector('.f-item').value})")
    print("apos merge:", st2)
    assert st2["qtd"] == "25" and st2["urg"] == "alta" and st2["item"] == "Licenca Figma"
    pg.screenshot(path="shots/r10_form_prefill_%dx%d.png" % (W, H))
    # 5) envio: item sem catalogo bloqueia; marcando fora do catalogo envia
    pg.click("#submit"); pg.wait_for_timeout(600)
    print("submit sem catalogo ->", pg.inner_text("#message")[:90].replace("\n", " "))
    assert not submits
    pg.check(".semcad-lbl input"); pg.fill(".f-val", "1200,00") if not pg.input_value(".f-val") else None
    pg.click("#submit"); pg.wait_for_timeout(1000)
    print("submits recebidos:", len(submits), "| campos:", sorted(k for k in (submits[0]["payload"] if submits else {}).keys())[:30])
    assert len(submits) == 1
    pl = submits[0]["payload"]
    for k in ("autocategoria", "urgencia", "data_necessidade", "centro_custo", "moeda", "itens", "idempotency_key"):
        assert k in pl, "payload sem " + k
    assert pl["urgencia"] == "alta" and pl["itens"][0]["item"] == "Licenca Figma" and pl["itens"][0]["sem_cadastro"] is True
    pg.screenshot(path="shots/r10_form_enviado_%dx%d.png" % (W, H))
    # 6) fornecedor: modo cadastro
    pg.click("#rcPopupOk"); pg.click(".tipo[data-id='7983']"); pg.wait_for_timeout(200)
    assert pg.is_visible("#cardForn") and not pg.is_visible("#cardItens")
    pg.screenshot(path="shots/r10_form_fornecedor_%dx%d.png" % (W, H))
    print("CONSOLE:", "\n".join(logs) or "sem erros")
    assert not logs, logs
    b.close()
print("FORM OK")
