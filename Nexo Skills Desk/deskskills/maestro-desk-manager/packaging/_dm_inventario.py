import json
from _dm_conn import login, api_post, HOST_ENV

t = login()

def lista(endpoint, label):
    raw = api_post(t, endpoint, {"Pesquisa": "", "Ativo": "1", "Ordem": []},
                   extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    try:
        j = json.loads(raw)
        print("== %s (total %s) ==" % (label, j.get("total")))
        for m in j.get("root", []):
            c = m.get("Chave")
            nome = m.get("Nome") or m.get("Titulo") or m.get("NomeMenuOper") or ""
            extra = ""
            if label == "EMBEDS":
                extra = " | portal=%s oper=%s maestro=%s" % (m.get("NomeMenuPortal"), m.get("NomeMenuOper"), m.get("Maestro"))
            if label == "CRONS":
                extra = " | tipo=%s prox=%s" % (m.get("Tipo"), m.get("ProximoEnvio"))
            print("  ", c, "|", nome, extra)
    except Exception as e:
        print("ERRO", label, e, raw[:300])

lista("/Maestro/lista", "MAESTROS")
lista("/TablesCMaestro/lista", "TABLES")
lista("/EmbedMaestro/lista", "EMBEDS")
lista("/CronMaestro/lista", "CRONS")
