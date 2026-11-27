"""IAG-42 MIGRACAO passo 4b: mesma logica do _migra_atualizar_8195.py, mas para
o Maestro 8495 (blocos PARSE_AprovarCotacao, PARSE_EmpacotarOC, PARSE_FUP,
PARSE_Mapa) -- troca _rows(H,3,...)/_put(H,3,...) por 26.
"""
import json, re, sys, time, datetime, os
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
BLOCOS_ALVO = ["PARSE_AprovarCotacao", "PARSE_EmpacotarOC", "PARSE_FUP", "PARSE_Mapa"]

def substituir(texto):
    nova = re.sub(r"_rows\(H,\s*3\b", "_rows(H, 26", texto)
    nova = re.sub(r"_rows\(H,\s*3,", "_rows(H, 26,", nova)
    nova = re.sub(r"_put\(H,\s*3,", "_put(H, 26,", nova)
    return nova

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tm = d["TMaestro"]
    fluxo = json.loads(tm["Fluxo"])
    blocos = fluxo["config"]

    print("Tamanho Fluxo atual (8495):", len(tm["Fluxo"]))
    body_teste = json.dumps({"TMaestro": tm}, ensure_ascii=False)
    import urllib.parse
    form_teste = "Dados=" + urllib.parse.quote(body_teste) + "&Menu=FluxoMConstrutor&App=Ticket"
    print("Payload form-urlencoded estimado:", len(form_teste.encode()), "bytes")

    alterados = []
    for b in blocos:
        if b["name"] not in BLOCOS_ALVO:
            continue
        antigo = b["jsonata"]
        novo = substituir(antigo)
        if novo != antigo:
            n_subs = len(re.findall(r"_rows\(H,\s*3\b|_put\(H,\s*3,", antigo))
            print("Bloco %s: %d substituicoes" % (b["name"], n_subs))
            b["jsonata"] = novo
            alterados.append(b["name"])
        else:
            print("Bloco %s: NENHUMA alteracao (inesperado)" % b["name"])

    if not alterados:
        print("Nada para alterar.")
        return

    if not APPLY:
        print("\nDRY-RUN: blocos que seriam alterados:", alterados)
        return

    bkdir = os.path.join("backups", "IAG-42-APONTAR26-8495-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)
    with open(os.path.join(bkdir, "maestro-8495.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("Backup salvo em:", bkdir)

    fluxo["config"] = blocos
    tm["Fluxo"] = json.dumps(fluxo, ensure_ascii=False)
    form = {"Dados": json.dumps({"TMaestro": tm}, ensure_ascii=False), "Menu": "FluxoMConstrutor", "App": "Ticket"}

    ultimo = None
    for i in range(1, 10):
        try:
            out = raw_put(t, "/Maestro", form, host=HOST_ENV)
            print("PUT resp (tentativa %d):" % i, out[:150])
            ultimo = None
            break
        except Exception as e:
            ultimo = e
            print("tentativa %d falhou: %s" % (i, str(e)[:150]))
            time.sleep(min(4 * i, 25))
    if ultimo:
        print("FALHOU apos tentativas:", str(ultimo)[:200])
        raise SystemExit(1)

if __name__ == "__main__":
    main()
