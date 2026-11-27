# -*- coding: utf-8 -*-
"""R18 UI: aba Base de fornecedores (8784) patchada - bloqueio de importacao sem descricao, aviso de legado, edicao da descricao."""
import sys, json, tempfile, os, re
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r18_patches as P

d, f, tok = dd.pull("8784")
H = {x["name"]: x for x in f["config"]}["PARSE_Page_Html"]["jsonata"]
PAGE = P.patch_pagina_8784(H)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
FORN = [{"chave": "1", "nome": "Alfa Informatica", "razao": "Alfa", "email": "a@x.com", "cnpj": "", "categoria": "TI e Tecnologia", "descricao": "Revende notebooks e perifericos de informatica"},
        {"chave": "2", "nome": "Beta Legado", "razao": "Beta", "email": "b@x.com", "cnpj": "", "categoria": "LOG", "descricao": ""},
        {"chave": "3", "nome": "Gama Legado", "razao": "Gama", "email": "c@x.com", "cnpj": "", "categoria": "", "descricao": ""}]
chamadas = []


def handler(route, request):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    if request.url.startswith("https://nexo.test/"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=PAGE)
    if request.method == "POST" and request.url.startswith(HOST):
        b = json.loads(request.post_data or "{}")
        chamadas.append(b)
        a = b.get("acao")
        r = {"ok": "S"}
        if a == "ListarFornecedores":
            r = {"ok": "S", "fornecedores_json": json.dumps(FORN)}
        elif a == "ImportarFornecedores":
            r = {"ok": "S", "criados": len(b.get("linhas", [])), "existentes": 0, "atualizados": 0, "invalidos_json": "[]"}
        elif a == "AtualizarDescricaoFornecedor":
            for x in FORN:
                if x["chave"] == b.get("chave"):
                    x["descricao"] = b.get("descricao")
            r = {"ok": "S", "descricao": b.get("descricao")}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
    return route.continue_()


def csv(conteudo, nome):
    p = os.path.join(tempfile.gettempdir(), nome)
    open(p, "w", encoding="utf-8").write(conteudo)
    return p


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 800})
    logs = []
    pg.on("console", lambda m: logs.append(m.text[:160]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)[:160]))
    pg.add_init_script("window.NX_CTX={ctx:'x'};window.NX_VIEW='fornecedores'")
    pg.route("**/*", handler)
    pg.goto("https://nexo.test/forn")
    pg.wait_for_selector("#lista_fornecedores .fo-tb", timeout=20000)
    aviso = pg.inner_text("#lista_fornecedores .box-err")
    print("aviso de legado:", aviso[:90].replace("\n", " "))
    assert "2 de 3" in aviso
    print("badges 'Sem descricao':", pg.locator("#lista_fornecedores .chip", has_text="Sem descrição").count())
    pg.check("#fo_semdesc"); pg.wait_for_timeout(200)
    print("filtro so sem descricao ->", pg.locator("#lista_fornecedores tbody tr").count(), "linha(s)")
    assert pg.locator("#lista_fornecedores tbody tr").count() == 2
    pg.uncheck("#fo_semdesc")
    # a) planilha SEM a coluna descricao
    pg.set_input_files("#fo_arquivo", csv("nome;cnpj;email;categoria\nX Ltda;;x@x.com;TI\n", "a.csv")); pg.wait_for_timeout(400)
    t = pg.inner_text("#fo_preview"); print("\n(a) sem coluna  ->", t[:100].replace("\n", " "))
    assert "não tem a coluna" in t and pg.locator("#fo_preview button", has_text="Confirmar").count() == 0
    # b) coluna presente, uma linha vazia e uma curta
    pg.set_input_files("#fo_arquivo", csv("nome;cnpj;email;categoria;descricao\nX Ltda;;x@x.com;TI;Revende notebooks e periféricos de informática\nY Ltda;;y@x.com;TI;\nZ Ltda;;z@x.com;TI;TI geral\n", "b.csv")); pg.wait_for_timeout(400)
    t = pg.inner_text("#fo_preview"); print("(b) linhas ruins ->", t[:150].replace("\n", " "))
    assert "bloqueada" in t and "Linha 3" in t and "Linha 4" in t and pg.locator("#fo_preview button", has_text="Confirmar").count() == 0
    # c) tudo certo
    pg.set_input_files("#fo_arquivo", csv("nome;cnpj;email;categoria;descricao\nX Ltda;;x@x.com;TI;Revende notebooks e periféricos de informática\nY Ltda;;y@x.com;TI;Presta serviços de nuvem e hospedagem de sistemas\n", "c.csv")); pg.wait_for_timeout(400)
    print("(c) ok          ->", pg.inner_text("#fo_preview")[:90].replace("\n", " "))
    pg.click("#fo_preview button >> text=Confirmar importação"); pg.wait_for_timeout(600)
    imp = [c for c in chamadas if c.get("acao") == "ImportarFornecedores"]
    print("    payload enviado: ", [(x["nome"], x["descricao"][:25]) for x in imp[-1]["linhas"]])
    assert imp and all(x.get("descricao") for x in imp[-1]["linhas"])
    # d) editar a descricao de um legado (prompt)
    pg.once("dialog", lambda dlg: dlg.accept("Armazena e distribui caixas e embalagens para o varejo"))
    pg.locator("#lista_fornecedores tbody tr", has_text="Beta Legado").locator("button").click(); pg.wait_for_timeout(700)
    print("\n(d) apos editar ->", pg.locator("#lista_fornecedores tbody tr", has_text="Beta Legado").inner_text().replace("\n", " ")[:120])
    assert "Armazena" in pg.locator("#lista_fornecedores tbody tr", has_text="Beta Legado").inner_text()
    pg.once("dialog", lambda dlg: dlg.accept("curta"))
    pg.locator("#lista_fornecedores tbody tr", has_text="Gama Legado").locator("button").click(); pg.wait_for_timeout(500)
    assert not [c for c in chamadas if c.get("acao") == "AtualizarDescricaoFornecedor" and c.get("descricao") == "curta"], "enviou descricao curta"
    print("    descricao curta nao foi enviada (bloqueada no front)")
    pg.screenshot(path="shots/r18_base_fornecedores.png")
    print("CONSOLE:", logs or "sem erros")
    assert not logs, logs
    b.close()
print("UI 8784 FORNECEDORES OK")
