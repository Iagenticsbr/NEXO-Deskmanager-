"""IAG-42 MIGRACAO passo 4d: grava a versao final do 8195:
1. PARSE_Listar, PARSE_Dossie, PARSE_GerarRFQ: _rows(H,3,...)/_put(H,3,...) -> 26
2. PARSE_Page_Html: substituido por um proxy que busca o HTML do Maestro UI
   (008731) via requests.get e devolve o mesmo conteudo (raw HTML), reduzindo
   o payload de ~140KB para ~20KB.

Uso:
  python _migra_finalizar_8195.py          (dry-run)
  python _migra_finalizar_8195.py --apply
"""
import json, re, sys, time, datetime, os
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

def substituir_3_por_26(texto):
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

    for b in blocos:
        if b["name"] in ("PARSE_Listar", "PARSE_Dossie", "PARSE_GerarRFQ"):
            antigo = b["jsonata"]
            novo = substituir_3_por_26(antigo)
            n = len(re.findall(r"_rows\(H,\s*3\b|_put\(H,\s*3,", antigo))
            print("Bloco %s: %d substituicoes" % (b["name"], n))
            b["jsonata"] = novo
        elif b["name"] == "PARSE_Page_Html":
            tam_antes = len(b["jsonata"])
            proxy_code = (
                "#python,resultado!\n"
                "def logica(memoria):\n"
                " import requests\n"
                " try:\n"
                "  r = requests.get(%r, timeout=20)\n"
                "  return r.text\n"
                " except Exception as e:\n"
                "  return \"<html><body>Erro ao carregar UI: %%s</body></html>\" %% str(e)[:200]\n"
                "resultado = logica(memoria)\n"
            ) % UI_TOKEN_GET
            b["jsonata"] = proxy_code
            print("Bloco PARSE_Page_Html: %d bytes -> %d bytes (proxy)" % (tam_antes, len(proxy_code)))

    fluxo["config"] = blocos
    tm["Fluxo"] = json.dumps(fluxo, ensure_ascii=False)
    body = json.dumps({"TMaestro": tm}, ensure_ascii=False)
    import urllib.parse
    form_str = "Dados=" + urllib.parse.quote(body) + "&Menu=FluxoMConstrutor&App=Ticket"
    print("Novo payload form-urlencoded:", len(form_str.encode()), "bytes")

    if not APPLY:
        print("\nDRY-RUN: nao gravou nada. Rode com --apply.")
        return

    bkdir = os.path.join("backups", "IAG-42-FINAL-8195-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)
    with open(os.path.join(bkdir, "maestro-8195-pre-final.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("Backup salvo em:", bkdir)

    form = {"Dados": body, "Menu": "FluxoMConstrutor", "App": "Ticket"}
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
            time.sleep(min(4 * i, 20))
    if ultimo:
        print("FALHOU:", str(ultimo)[:200])
        raise SystemExit(1)

if __name__ == "__main__":
    main()
