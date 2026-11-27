"""A rota singular POST /TablesMaestro3 {Chave:N} NAO esta bloqueada (retorna
"Nao foi encontrado registro" em vez do erro de bloqueio). Vamos varrer um
range de chaves candidatas para achar os 12 registros reais da Table 3.
"""
import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

encontrados = []
# Varrer um range amplo; a Table 1 (RC) tem chaves ate 875, entao a Table 3
# (que so tem RFQs geradas a partir de RCs aprovadas) deve ter chaves numa
# faixa similar ou menor (12 registros no total).
for chave in range(1, 900):
    r = requests.post(HOST_API + "/TablesMaestro3", headers=H, json={"Chave": str(chave)}, timeout=15)
    txt = r.text
    if "erro" not in txt or "Não foi encontrado" not in txt and "erro" not in txt:
        pass
    if '"erro"' not in txt:
        encontrados.append((chave, txt))
        print("ACHOU chave=%d: %s" % (chave, txt[:300]))
    elif "Não foi encontrado" not in txt and "diretamente" not in txt:
        print("chave=%d RESPOSTA INESPERADA: %s" % (chave, txt[:200]))

print("\nTotal encontrados:", len(encontrados))
with open("_migra_chaves_encontradas.json", "w", encoding="utf-8") as f:
    json.dump(encontrados, f, ensure_ascii=False, indent=2)
