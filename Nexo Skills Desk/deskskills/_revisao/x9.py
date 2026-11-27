p = 'mia_backend.py'
s = open(p, encoding='utf-8').read()
a = 'for a in linhas(21, "AprovadorIndicado"):\n    if a.get("Campo27") == "AprovadorIndicadoPendente":'
assert s.count(a) == 1
s = s.replace(a, 'for a in sorted(linhas(21), key=lambda z: str(z.get("Campo29", ""))):\n    if a.get("Campo27") == "AprovadorIndicadoPendente":')
a = '.get("para", ap.get(str(a.get("Campo26")), ""))'
assert s.count(a) == 1
s = s.replace(a, '.get("delegado_para", ap.get(str(a.get("Campo26")), ""))')
open(p, 'w', encoding='utf-8').write(s)
print('ok')
