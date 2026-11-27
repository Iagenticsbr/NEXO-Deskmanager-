# -*- coding: utf-8 -*-
"""SO LEITURA: como os Maestros do cvhhmg usam Campo32/Campo33 da Table 10 (RC). Compara com a origem iagentics."""
import sys, json, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
def amostras(A, chave, tabela):
    d, f = A.pull(chave)
    s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")
    out = []
    for m in re.finditer(r'.{0,70}(Campo3[23]).{0,70}', s):
        t = m.group(0)
        if re.search(r'(?i)status|aguard|aprovad|solicit|Aberto', t):
            out.append(t.replace("\n", " ")[:150])
    return out
C = Amb("cvhhmg"); C.login()
I = Amb("iagentics"); I.login()
for o, dst in (("8238", "98272"), ("8784", "98283"), ("8162", "98269")):
    a = amostras(I, o, 1); b = amostras(C, dst, 10)
    print("=====", o, "->", dst, "| amostras origem", len(a), "destino", len(b), "| identicas:", a == b)
    for x in b[:6]: print("   D:", x)
    if a != b:
        for x in a[:6]: print("   O:", x)
t = C.um("/TablesCMaestro", "000010")
print("Table10 colunas:", [(c.get("name"), c.get("label")) for c in (t.get("TColunas") or [])][:10])
