p = r"C:\Users\Bueno\Documents\deskskills\_revisao\r20_deploy_migrador.py"
s = open(p, encoding="utf-8").read()
subs = [
    ('NOME = "Migrador de Ambiente"\nNOMES_ANTIGOS = ("Nexo - Migrador de Ambiente",)', 'NOME = "Nexo Manager"\nNOMES_ANTIGOS = ("Migrador de Ambiente", "Nexo - Migrador de Ambiente")'),
    ('DESC = "Painel: clona este ambiente', 'DESC = "Painel: Nexo Manager (ambientes, testes com fluxograma e migracao). Migrar clona este ambiente'),
    ('.replace("__SEGREDO__", segredo).replace("__OPERADORES__", st["operadores"]))', '.replace("__SEGREDO__", segredo).replace("__OPERADORES__", st["operadores"]).replace("__MGR_TID__", str(st.get("mgr_tid") or 0)))'),
    ('assert not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|TICKET)", t)', 'assert not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|TICKET|MGR_TID)", t)'),
    ('{"Pesquisa": "Migrador de Ambiente", "Ativo": "1"', '{"Pesquisa": "", "Ativo": "1"'),
    ('"NomeMenuOper": "Migrador de Ambiente", "NomeMenuOperEnUs": "Environment Migrator"', '"NomeMenuOper": "Nexo Manager", "NomeMenuOperEnUs": "Nexo Manager"'),
    ('e.get("NomeMenuOper") == "Migrador de Ambiente"', 'e.get("NomeMenuOper") == "Nexo Manager"'),
    ('assert "<title>Migrador de Ambiente" in g', 'assert "<title>Nexo Manager" in g'),
]
for a, z in subs:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, z)
s = s.replace('st.setdefault("operadores", "4")', 'st.setdefault("operadores", "4")\nassert st.get("mgr_tid"), "rode antes r24_registro.py --apply (cria a Table do cadastro)"')
open(p, "w", encoding="utf-8").write(s)
print("ok")
