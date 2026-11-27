p = r"C:\Users\Bueno\Documents\deskskills\_revisao\r20_migrador_backend.py"
s = open(p, encoding="utf-8").read()
subs = [
    (' SELF_NOMES = {"Migrador de Ambiente", "Nexo - Migrador de Ambiente"}\n SELF_NOME = "Migrador de Ambiente"',
     ' SELF_NOMES = {"Nexo Manager", "Migrador de Ambiente", "Nexo - Migrador de Ambiente"}\n SELF_NOME = "Nexo Manager"\n'
     ' NAO_MIGRAR_MAESTROS = {"Nexo - Agente de Gestao"}  # o agente e instalado pelo Manager, com segredo proprio\n'
     ' NAO_MIGRAR_TABLE = "Nexo_Manager_"  # cadastro do Manager fica so na origem'),
    ('if str(m.get("Chave")) != SELF_CHAVE and m.get("Nome") not in SELF_NOMES]',
     'if str(m.get("Chave")) != SELF_CHAVE and m.get("Nome") not in SELF_NOMES and m.get("Nome") not in NAO_MIGRAR_MAESTROS]'),
    ('tabs = [{"chave": str(t.get("Chave")), "numero": int(str(t.get("Chave"))), "titulo": t.get("Titulo")} for t in tbs]',
     'tabs = [{"chave": str(t.get("Chave")), "numero": int(str(t.get("Chave"))), "titulo": t.get("Titulo")} for t in tbs if not str(t.get("Titulo") or "").startswith(NAO_MIGRAR_TABLE)]'),
]
for a, z in subs:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, z)
open(p, "w", encoding="utf-8").write(s)
print("ok")
