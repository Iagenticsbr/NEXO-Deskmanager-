import json
from _dm_conn import login, api_post, HOST_ENV

t = login()

def dump(endpoint, label):
    raw = api_post(t, endpoint, {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"},
                   extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    print("== %s ==" % label)
    try:
        j = json.loads(raw)
        root = j.get("root", [])
        print("  count_root=%d total=%s" % (len(root), j.get("total")))
        for m in root:
            print("  ", json.dumps({k: m.get(k) for k in ("Chave","Nome","Titulo","Publicado","Maestro","NomeMenuOper","NomeMenuPortal","Tipo") if k in m}, ensure_ascii=False))
    except Exception as e:
        print("  ERRO", e, raw[:400])

dump("/Maestro/lista", "MAESTROS")
dump("/TablesCMaestro/lista", "TABLES")
dump("/EmbedMaestro/lista", "EMBEDS")
dump("/CronMaestro/lista", "CRONS")
