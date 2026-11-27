s = open('guard.py', encoding='utf-8').read()
a = ' if nivel not in perfis:\n  return negar("Voce nao tem permissao para esta acao.")\n b["por"] = str(d.get("n", "")).strip()[:80]\n'
assert s.count(a) == 1
b = (' if nivel != "qualquer" and nivel not in perfis:\n  return negar("Voce nao tem permissao para esta acao.")\n'
     ' b["por"] = str(d.get("n", "")).strip()[:80]\n b["_email"] = email\n b["_nome"] = str(d.get("n", "")).strip()\n'
     ' b["_alias"] = alias\n b["_perfis"] = sorted(perfis)\n')
s = s.replace(a, b)
open('guard.py', 'w', encoding='utf-8').write(s)
print('ok')
