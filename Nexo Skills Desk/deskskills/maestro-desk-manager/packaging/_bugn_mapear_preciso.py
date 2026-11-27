"""BUG CRITICO N-itens: mapeamento PRECISO. So aponta blocos que de fato leem
ou gravam Campo28/29 (Item/Qtd) da tabela 1 (RC) ou 26 (RFQ) tratando como
singular, ou que citam 'item'/'qtd' fora do contexto de proposta.
"""
import json, re
from _dm_conn import login, api_post, HOST_ENV

t = login()
MAESTROS = ["8162", "8195", "8451", "8474", "8495"]

for chave in MAESTROS:
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    fluxo = json.loads(json.loads(raw)["TMaestro"]["Fluxo"])
    achados = []
    for b in fluxo["config"]:
        src = b.get("jsonata") or ""
        if not src:
            continue
        # get("Campo28") ou .Campo28 em contexto de RC(tabela1)/RFQ(tabela26)
        m1 = re.findall(r'get\("Campo28"[^)]*\)', src)
        m2 = re.findall(r'\bd\["item"\]|"item":\s*d\.get\("Campo28"|rc\.get\("Campo28"|q\.get\("Campo28"', src)
        m3 = re.findall(r'for n in range\(28,\s*33\)|for n in range\(35,\s*51\)', src)  # copia campo a campo RC->RFQ
        m4 = "chaveRC" in src and "chaveRFQ" in src and 'get("Campo28"' in src
        if m1 or m2 or m3:
            achados.append((b["name"], len(m1), len(m2), len(m3)))
    if achados:
        print("=== Maestro", chave, "===")
        for nome, c1, c2, c3 in achados:
            print("  %s -> get_Campo28=%d singular_item=%d copia_28_33_ou_35_51=%d" % (nome, c1, c2, c3))
