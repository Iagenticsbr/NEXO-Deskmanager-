# -*- coding: utf-8 -*-
"""R35 (SO LEITURA): baixa os JS publicos do Painel (cloudfront) e procura rotas/termos de pasta de Maestro."""
import os, re, requests
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r35_front")
os.makedirs(OUT, exist_ok=True)
html = open(os.path.join(OUT, "iagentics.desk.ms_"), encoding="utf-8").read()
urls = sorted(set(re.findall(r'https://dqnkcwgy21udk\.cloudfront\.net/view/\d+/js/[^"\']+\.js', html)))
ver = re.search(r'/view/(\d+)/', html).group(1)
# o Painel carrega modulos sob demanda: tenta nomes provaveis do construtor de Maestros
for n in ("Panel", "Maestro", "MaestroWebEditor", "VibeMaestro", "Painel", "App", "Panel/Maestro", "Maestro/Maestro"):
    urls.append("https://dqnkcwgy21udk.cloudfront.net/view/%s/js/%s.min.js" % (ver, n))
textos = {}
for u in urls:
    try:
        r = requests.get(u, timeout=60)
    except Exception as e:
        print("ERRO", u, e); continue
    print(r.status_code, len(r.text), u)
    if r.status_code == 200:
        textos[u] = r.text
        open(os.path.join(OUT, u.rsplit("/", 1)[1]), "w", encoding="utf-8").write(r.text)
# mais referencias a .js dentro dos JS
extra = set()
for t in textos.values():
    for m in re.finditer(r'["\']([\w/.-]+\.min\.js)["\']', t):
        extra.add(m.group(1))
print("JS referenciados dentro dos JS:", sorted(extra)[:80])
pad = re.compile(r'.{0,200}(CodDir|NovaPasta|MoverPasta|Diretorio|MaestroDir|DirMaestro|"Pasta"|\.Pasta\b).{0,200}')
for u, t in textos.items():
    for m in pad.finditer(t):
        print("--", u.rsplit("/", 1)[1], "|", m.group(0).replace("\n", " ")[:420])
