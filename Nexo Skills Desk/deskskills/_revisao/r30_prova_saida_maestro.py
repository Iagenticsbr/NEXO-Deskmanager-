# -*- coding: utf-8 -*-
"""R30-C (SO LEITURA): prova de saida de rede do Python do Maestro a partir de dados JA gravados por Maestros em producao.
- Table 46 (Fornecedores NexoSpend): linhas com enriquecido_em = Maestro 8951 chamou a BrasilAPI.
- Table 52 (Cambio PTAX): linhas = Maestro chamou olinda.bcb.gov.br.
- Logs do 8951/9007: ultimas execucoes. Nao grava nada."""
import sys, os, json, requests
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deskskills notas fiscais", "tools"))
from dm import Amb
A = Amb("iagentics"); A.login()
f = A.rows(46)
enr = [r for r in f if (r.get("Campo40") or "").strip()]
print("Table 46 fornecedores: %d linhas, %d enriquecidas pela BrasilAPI (via Maestro)" % (len(f), len(enr)))
for r in enr[:5]:
    print("  CNPJ %s | %s | %s | situacao %s | enriquecido_em %s" % (r.get("Campo26"), r.get("Campo28"), r.get("Campo33"), r.get("Campo36"), r.get("Campo40")))
c = A.rows(52)
print("Table 52 cambio PTAX: %d linhas" % len(c))
for r in sorted(c, key=lambda x: str(x.get("Campo29")), reverse=True)[:5]:
    print("  ", {k: v for k, v in r.items() if k.startswith("Campo") and v})
for ch in ("8951", "9007"):
    st, t = A.raw("POST", "/Logs/lista", "Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % ch)
    lg = json.loads(t)
    print("Logs %s: total %s | ultimas: %s" % (ch, lg.get("total"), [(x.get("Data"), x.get("Hora")) for x in (lg.get("root") or [])[:3]]))
