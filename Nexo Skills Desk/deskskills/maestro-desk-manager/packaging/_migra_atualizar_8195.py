"""IAG-42 MIGRACAO passo 4a: atualiza o Maestro 8195, trocando toda chamada
_rows(H, 3, ...) e _put(H, 3, ...) (Table 000003 antiga) por _rows(H, 26, ...)
e _put(H, 26, ...) (Table Nexo_RFQ_Compras_v2 nova), nos blocos PARSE_Listar,
PARSE_Dossie, PARSE_GerarRFQ. Nao toca em nenhuma outra chamada (ex: _rows(H,1,...)
continua igual, aponta pra Table RC_Compras normalmente).

Uso:
  python _migra_atualizar_8195.py            (dry-run, mostra diff)
  python _migra_atualizar_8195.py --apply
"""
import json, re, sys, time, datetime, os
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
BLOCOS_ALVO = ["PARSE_Listar", "PARSE_Dossie", "PARSE_GerarRFQ"]

def substituir(texto):
    # troca so chamadas com o literal 3 (tabela RFQ), preservando 1,6,7,8,9,10,11 etc.
    nova = re.sub(r"_rows\(H,\s*3\b", "_rows(H, 26", texto)
    nova = re.sub(r"_rows\(H,\s*3,", "_rows(H, 26,", nova)
    nova = re.sub(r"_put\(H,\s*3,", "_put(H, 26,", nova)
    return nova

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tm = d["TMaestro"]
    fluxo = json.loads(tm["Fluxo"])
    blocos = fluxo["config"]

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
            print("Bloco %s: NENHUMA alteracao (inesperado, verificar)" % b["name"])

    if not alterados:
        print("Nada para alterar. Abortando.")
        return

    if not APPLY:
        print("\nDRY-RUN: blocos que seriam alterados:", alterados)
        print("Nao gravou nada. Rode com --apply para aplicar.")
        return

    bkdir = os.path.join("backups", "IAG-42-APONTAR26-8195-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)
    with open(os.path.join(bkdir, "maestro-8195.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("Backup salvo em:", bkdir)

    fluxo["config"] = blocos
    tm["Fluxo"] = json.dumps(fluxo, ensure_ascii=False)
    form = {"Dados": json.dumps({"TMaestro": tm}, ensure_ascii=False), "Menu": "FluxoMConstrutor", "App": "Ticket"}

    ultimo = None
    for i in range(1, 16):
        try:
            out = raw_put(t, "/Maestro", form, host=HOST_ENV)
            print("PUT resp (tentativa %d):" % i, out[:150])
            ultimo = None
            break
        except Exception as e:
            ultimo = e
            print("tentativa %d falhou: %s" % (i, str(e)[:150]))
            time.sleep(min(5 * i, 30))
    if ultimo:
        print("FALHOU apos tentativas:", str(ultimo)[:200])
        raise SystemExit(1)

if __name__ == "__main__":
    main()
