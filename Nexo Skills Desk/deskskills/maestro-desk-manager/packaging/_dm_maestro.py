import json, sys, os, datetime
from _dm_conn import login, api_post, HOST_ENV

def ler_maestro(token, chave):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    return json.loads(raw)

def main():
    chave = sys.argv[1]
    token = login()
    d = ler_maestro(token, chave)
    tm = d.get("TMaestro", {})
    fluxo = tm.get("Fluxo")
    try:
        fluxo_obj = json.loads(fluxo) if isinstance(fluxo, str) else fluxo
    except Exception:
        fluxo_obj = None

    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    bkdir = os.path.join("backups", "fase-proxima-%s" % ts)
    os.makedirs(bkdir, exist_ok=True)
    with open(os.path.join(bkdir, "maestro-%s.json" % chave), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("MAESTRO", chave, "Nome=", tm.get("Nome"), "Versao=", tm.get("Versao"), "Ativo=", tm.get("Ativo"))
    if fluxo_obj:
        cfg = fluxo_obj.get("config", [])
        print("BLOCOS", len(cfg))
        for b in cfg:
            print("  -", b.get("name"))
        print("TREE_LEN", len(fluxo_obj.get("tree","")))
        print("CONSTS", [c.get("key") for c in fluxo_obj.get("constants", [])])
        # contagem de '+' para o pitfall documentado
        print("PLUS_COUNT", fluxo.count("+") if isinstance(fluxo, str) else "n/a")
    print("BACKUP", os.path.join(bkdir, "maestro-%s.json" % chave))

if __name__ == "__main__":
    main()
