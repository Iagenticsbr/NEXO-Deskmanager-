# -*- coding: utf-8 -*-
"""R18 UI: formulario de RC (modo Cadastro de Fornecedor) exige a descricao + tela de RFQ (8195): convite manual exige descricao e busca por 'o que fornece'."""
import sys, json, base64, re
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r18_patches as P

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
CATS = json.loads(base64.b64decode(C["CST_AUTOCAT_MAP_B64"]).decode())
FORM = P.patch_form(open("r10_form_v2.html", encoding="utf-8").read()) if "descricao_fornecedor" not in open("r10_form_v2.html", encoding="utf-8").read() else open("r10_form_v2.html", encoding="utf-8").read()
tpl = FORM
for k, v in {"__USER_NAME_HTML__": "Ronaldo", "__USER_EMAIL_HTML__": "r@x.com", "__USER_NAME_ATTR__": "Ronaldo", "__USER_EMAIL_ATTR__": "r@x.com", "__CLIENT_NAME_ATTR__": "Cli", "__USER_COSTCENTER_ATTR__": "",
             "__MAESTRO_URL_JSON__": json.dumps("https://stub.test/m"), "__CONTEXT_TOKEN_JSON__": '"tok"', "__CATEGORIES_JSON__": json.dumps(CATS, ensure_ascii=False)}.items():
    tpl = tpl.replace(k, v)
submits = []


def stub(route, request):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    if request.url.startswith("https://form.test/"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=tpl)
    if request.url.startswith("https://stub.test/"):
        b = json.loads(request.post_data or "{}")
        if b.get("case") == "submit_rc":
            submits.append(b)
            r = {"ok": True, "tipo": "fornecedor", "fornecedor_cadastrado": True, "cliente_key": "999", "duplicado": False}
        elif b.get("case") == "listar_aprovadores":
            r = {"ok": True, "aprovadores": [], "obrigatorio": False}
        elif b.get("case") == "listar_rascunhos":
            r = {"ok": True, "rascunhos": []}
        elif b.get("case") == "listar_centros_custo":
            r = {"ok": True, "tem_hierarquia": False, "centros": []}
        else:
            r = {"ok": True, "resultados": []}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
    return route.continue_()


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 800})
    logs = []
    pg.on("console", lambda m: logs.append(m.text[:160]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)[:160]))
    pg.route("**/*", stub)
    pg.goto("https://form.test/f"); pg.wait_for_timeout(1200)
    pg.click(".tipo[data-id='7983']"); pg.wait_for_timeout(300)
    assert pg.is_visible("#descricao_fornecedor"), "campo de descricao nao apareceu no modo fornecedor"
    falt = pg.eval_on_selector_all("#pvFalta button", "e=>e.map(x=>x.textContent)")
    print("pendencias no modo fornecedor:", falt)
    assert any("o que o fornecedor faz" in x for x in falt)
    pg.fill("#razao_social", "Alfa Informatica Ltda"); pg.fill("#cnpj_cadastro", "11222333000181"); pg.fill("#contato", "Maria")
    pg.fill("#justificativa", "Preciso cotar notebooks")
    pg.fill("#descricao_fornecedor", "TI geral")
    pg.click("#submit"); pg.wait_for_timeout(600)
    print("submit com descricao curta ->", pg.inner_text("#message")[:100].replace("\n", " "), "| enviados:", len(submits))
    assert not submits
    pg.fill("#descricao_fornecedor", "Revende notebooks, desktops e periféricos de informática para empresas")
    pg.click("#submit"); pg.wait_for_timeout(900)
    print("submit com descricao valida -> enviados:", len(submits), "| payload.descricao_fornecedor =", (submits[0]["payload"].get("descricao_fornecedor") or "")[:50] if submits else None)
    assert len(submits) == 1 and submits[0]["payload"]["descricao_fornecedor"].startswith("Revende notebooks")
    pg.screenshot(path="shots/r18_form_fornecedor.png")
    print("CONSOLE:", logs or "sem erros")
    assert not logs, logs
    b.close()
print("FORM FORNECEDOR OK")
