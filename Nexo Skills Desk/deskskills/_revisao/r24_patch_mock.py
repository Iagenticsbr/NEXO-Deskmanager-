p = r"C:\Users\Bueno\Documents\deskskills\_revisao\r20_teste_mock.py"
s = open(p, encoding="utf-8").read()
subs = [
    ('.replace("__OPERADORES__", "4"))', '.replace("__OPERADORES__", "4").replace("__MGR_TID__", "43"))'),
    ('    p = json.loads(req.post_data or "{}"); CALLS.append(p.get("acao"))',
     '    p = json.loads(req.post_data or "{}"); CALLS.append(p.get("acao"))\n'
     '    if str(p.get("acao") or "").startswith("mgr_"):  # abas do Manager: fora do escopo deste teste (migracao)\n'
     '        return route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": "S", "ambientes": []}))'),
    ('    pg.evaluate("window.__int=0")', '    pg.evaluate("window.__int=0"); pg.evaluate("mtab(\'mig\')")'),
]
for a, z in subs:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, z)
open(p, "w", encoding="utf-8").write(s); print("ok")
