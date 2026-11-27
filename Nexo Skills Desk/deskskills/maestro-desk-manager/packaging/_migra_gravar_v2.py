"""IAG-42 MIGRACAO passo 3: grava os 12 registros extraidos da Table 000003
(via scan por Chave) na tabela nova Nexo_RFQ_Compras_v2 (tid=26), preservando
TODOS os campos (Campo26-53). A Chave da linha sera nova (atribuida pela API);
guardamos o mapeamento Chave-antiga -> Chave-nova para referencia/auditoria.

Uso:
  python _migra_gravar_v2.py             (dry-run)
  python _migra_gravar_v2.py --apply
"""
import json, sys, time
import requests
from _dm_conn import login, HOST_API

APPLY = "--apply" in sys.argv
TID_NOVO = 26

with open("_migra_chaves_encontradas.json", "r", encoding="utf-8") as f:
    encontrados = json.load(f)

registros = []
for chave_antiga, raw in encontrados:
    d = json.loads(raw)
    row = d["TTableMaestro"]
    registros.append(row)

print("Total registros a migrar:", len(registros))
for r in registros:
    print("  Chave antiga=%s | RC=%s | RFQ=%s | Status=%s" % (r.get("Chave"), r.get("Campo26"), r.get("Campo27"), r.get("Campo33")))

if not APPLY:
    print("\nDRY-RUN: nao gravou nada. Rode com --apply para gravar na tabela nova.")
    raise SystemExit(0)

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

mapeamento = []
for r in registros:
    chave_antiga = r.get("Chave")
    novo_row = {k: v for k, v in r.items() if k != "Chave"}
    novo_row["Chave"] = ""  # forca criacao de linha nova

    ultimo = None
    for tentativa in range(1, 6):
        try:
            resp = requests.put(HOST_API + "/TablesMaestro%d" % TID_NOVO, headers=H,
                                 json={"TTableMaestro": novo_row}, timeout=30)
            chave_nova = resp.text.strip().strip('"')
            print("Chave antiga=%s -> Chave nova=%s (status %d)" % (chave_antiga, chave_nova, resp.status_code))
            mapeamento.append({"chave_antiga": chave_antiga, "chave_nova": chave_nova,
                                "rc": r.get("Campo26"), "rfq": r.get("Campo27")})
            ultimo = None
            break
        except Exception as e:
            ultimo = e
            print("  tentativa %d falhou: %s" % (tentativa, str(e)[:150]))
            time.sleep(2 * tentativa)
    if ultimo:
        print("  FALHOU definitivamente para Chave antiga=%s: %s" % (chave_antiga, str(ultimo)[:200]))

with open("_migra_mapeamento_chaves.json", "w", encoding="utf-8") as f:
    json.dump(mapeamento, f, ensure_ascii=False, indent=2)
print("\nMapeamento salvo em _migra_mapeamento_chaves.json")
print("Total migrado com sucesso:", len(mapeamento))
