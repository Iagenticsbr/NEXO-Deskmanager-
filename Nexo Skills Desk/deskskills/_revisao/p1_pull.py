import sys, json, os
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
os.makedirs("live", exist_ok=True)
for chave in ["8238", "8162", "8195", "8197", "8276", "8451", "8474", "8495", "8704", "8784", "8731", "8557", "8286", "8653", "8657", "8684"]:
    try:
        raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
        d = json.loads(raw)
        tm = d.get("TMaestro") or {}
        fl = tm.get("Fluxo")
        if not fl:
            print(chave, "SEM FLUXO", str(d)[:200]); continue
        fluxo = json.loads(fl)
        json.dump(fluxo, open("live/%s.json" % chave, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        cfg = fluxo.get("config", [])
        print(chave, tm.get("Nome"), "blocos=%d" % len(cfg), "bytes=%d" % len(fl), "pub=%s" % tm.get("Publicado"))
        for b in cfg:
            if b.get("name") in ("PARSE_Page_Html", "PARSE_Portal", "PARSE_External_MiniApp", "PARSE_MiniApp") or "Html" in str(b.get("name")):
                open("live/%s__%s.txt" % (chave, b["name"]), "w", encoding="utf-8").write(b.get("jsonata", ""))
                print("   ", b["name"], len(b.get("jsonata", "")))
    except Exception as e:
        print(chave, "ERRO", e)
