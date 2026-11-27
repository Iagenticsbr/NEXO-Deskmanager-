p = 'regress.py'
s = open(p, encoding='utf-8').read()
s = s.replace('"torre": "master"}\n    PERF', '"torre": "master", "mia": "solicitante"}\n    PERF', 1)
s = s.replace('"master": {"home", "rc", "apr", "alc", "rfq", "spend", "torre", "adm", "cfg"},',
              '"master": {"home", "rc", "apr", "alc", "rfq", "spend", "torre", "adm", "fluxo", "forn", "cfg_alc", "cfg_smtp", "cfg_rfq", "cfg_md"},', 1)
a = '            # menu retratil\n'
assert s.count(a) == 1
s = s.replace(a, '''            # home = MIA com insights e chat
            try:
                pg.wait_for_selector(".icard[data-n]", timeout=90000)
            except Exception:
                pass
            out["insights"] = pg.locator(".icard[data-n]").count()
            out["sugestoes"] = pg.locator(".chipx").count()
            q = "Onde está minha última requisição?" if role == "solicitante" else "Resuma a operação"
            pg.fill("#mi", q)
            pg.press("#mi", "Enter")
            try:
                pg.wait_for_function("document.querySelectorAll('.msg.m .bub .dots').length===0 && document.querySelectorAll('.msg.m').length>0", timeout=90000)
            except Exception:
                pass
            out["resposta"] = (pg.locator(".msg.m .bub").last.inner_text() if pg.locator(".msg.m .bub").count() else "")
''' + a, 1)
a = '            assert not o["erros"], "erros JS: %s" % o["erros"][:2]\n'
s = s.replace(a, a + '''            assert o.get("insights", 0) >= 1, "home sem cards de insight da MIA"
            assert o.get("sugestoes", 0) >= 2, "home sem sugestoes de perguntas"
            assert len(o.get("resposta", "")) > 20 and "Não consegui" not in o["resposta"], "MIA nao respondeu: %r" % o.get("resposta", "")[:80]
''', 1)
# backend MIA
a = '# ---------------------------------------------------------------- 3. Telas servem HTML'
assert s.count(a) == 1
s = s.replace(a, '''@check("MIA-01 MiaHome: escopo por perfil, rastreio de RC, intencao de compra, sem ctx negado")
def _():
    adm = FRAMES["mia"] if "mia" in FRAMES else FRAMES["adm"]

    def mia(email, nome, q=""):
        r = http_json(adm, {"acao": "MiaHome", "ctx": sign(email, nome), "pergunta": q})
        assert r.get("ok") == "S", "MiaHome %s: %s" % (email, r.get("erro"))
        return json.loads(r["mia_json"])
    assert http_json(adm, {"acao": "MiaHome", "pergunta": "oi"}).get("ok") == "N", "sem ctx respondeu"
    m = mia(MASTER, "Ronaldo Bueno")
    assert m["insights"] and m["kpis"] and len(m["sugestoes"]) >= 4 and "master" in m["perfis"], m.get("perfis")
    kreq = next(k["v"] for k in m["kpis"] if k["l"] == "Requisições")
    s = mia("ninguem.sem.rc@teste.local", "Ninguem")
    assert next(k["v"] for k in s["kpis"] if k["l"] == "Requisições") == 0 and s["perfis"] == [], "solicitante sem RC viu dados"
    assert kreq > 0, "master sem requisicoes"
    cod = http_json(adm, {"acao": "MiaHome", "ctx": sign(MASTER, "Ronaldo Bueno"), "pergunta": "gargalos"})
    t = mia(MASTER, "Ronaldo Bueno", "Rastrear RC-7995F1FA62F64704-01")
    assert "RC-7995F1FA62F64704-01" in t["resposta"] and "Situa" in t["resposta"], t["resposta"][:120]
    c = mia("ninguem.sem.rc@teste.local", "Ninguem", "Preciso de 5 monitores para o financeiro")
    assert c["acao"] == "abrir_rc" and "monitores" in c["texto_rc"], c
    n = mia("ninguem.sem.rc@teste.local", "Ninguem", "Rastrear RC-7995F1FA62F64704-01")
    assert "Não encontrei" in n["resposta"], "solicitante sem permissao viu RC de outra pessoa"
    return "master kpis=%d RCs, insights=%d; rastreio OK; escopo solicitante OK; intencao de compra OK" % (kreq, len(m["insights"]))


''' + a, 1)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
