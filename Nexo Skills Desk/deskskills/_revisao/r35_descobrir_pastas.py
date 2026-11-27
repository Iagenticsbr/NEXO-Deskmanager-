# -*- coding: utf-8 -*-
"""R35 (SO LEITURA): procura no front do Painel as rotas de pasta de Maestro (CodDir/Pasta). Nao grava nada."""
import sys, os, re, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

A = amb("iagentics")
H = {"Authorization": A.tok, "X-Requested-With": "XMLHttpRequest"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r35_front")
os.makedirs(OUT, exist_ok=True)
vistos, fila = set(), [A.host + "/", A.host + "/Painel", A.host + "/Panel"]
achados = []
while fila and len(vistos) < 80:
    u = fila.pop(0)
    if u in vistos:
        continue
    vistos.add(u)
    try:
        r = requests.get(u, headers=H, timeout=40)
    except Exception as e:
        print("ERRO", u, str(e)[:80]); continue
    t = r.text
    print(r.status_code, len(t), u)
    nome = re.sub(r"[^A-Za-z0-9_.-]", "_", u.split("://", 1)[1])[:150]
    open(os.path.join(OUT, nome), "w", encoding="utf-8").write(t)
    for m in re.finditer(r'(?:src|href)=["\']([^"\']+\.js[^"\']*)["\']', t):
        s = m.group(1)
        if s.startswith("//"):
            s = "https:" + s
        elif s.startswith("/"):
            s = A.host + s
        elif not s.startswith("http"):
            s = A.host + "/" + s
        if "desk" in s and s not in vistos:
            fila.append(s)
    for m in re.finditer(r'.{0,160}(CodDir|NovaPasta|Pasta[A-Z]\w*|Diretorio\w*|MaestroDir\w*|DirMaestro\w*).{0,160}', t):
        achados.append((u, m.group(0)))
print("ACHADOS:", len(achados))
for u, s in achados[:60]:
    print("--", u.split("/")[-1][:40], "|", s.replace("\n", " ")[:330])
