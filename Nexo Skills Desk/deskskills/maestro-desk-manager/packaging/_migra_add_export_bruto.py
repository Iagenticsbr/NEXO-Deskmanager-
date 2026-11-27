"""IAG-42 MIGRACAO passo 2b: adiciona uma ACAO TEMPORARIA 'ExportarBruto000003'
ao Maestro 8195, que devolve TODOS os campos crus (Campo26-53 + Chave) dos
registros da Table 3 -- usando a mesma funcao _rows(H,3) que ja funciona em
produgao. Nao altera nenhum bloco/acao existente.

Estrategia: em vez de criar um bloco novo (mais arriscado por causa das
armadilhas de payload/tamanho), ADAPTAMOS temporariamente o PARSE_Listar
(que ja e' chamado com acao=Listar) para, quando vier
{"acao":"Listar","modo":"export_bruto_000003"}, devolver os registros crus
em vez do resumo -- sem tocar no comportamento default (sem 'modo', segue
exatamente igual).

Uso:
  python _migra_add_export_bruto.py            (dry-run, mostra o diff)
  python _migra_add_export_bruto.py --apply    (grava via Menu=FluxoMConstrutor)
"""
import json, sys, datetime, os
from _dm_conn import login, api_post, raw_put, HOST_ENV, HOST_API

APPLY = "--apply" in sys.argv

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tm = d["TMaestro"]
    fluxo = json.loads(tm["Fluxo"])
    blocos = fluxo["config"]

    idx = next(i for i, b in enumerate(blocos) if b["name"] == "PARSE_Listar")
    original_jsonata = blocos[idx]["jsonata"]

    marcador = "def logica(memoria):"
    insercao = (
        "def logica(memoria):\n"
        " b0 = memoria.get(\"BEGIN_init\", {})\n"
        " if str(b0.get(\"modo\", \"\")) == \"export_bruto_000003\":\n"
        "  def _api0(memoria):\n"
        "   t0 = memoria.get(\"PARSE_Authorization\", {}).get(\"Authorization\", \"\")\n"
        "   return {\"Authorization\": t0, \"Content-Type\": \"application/json\"}\n"
        "  def _rows0(H, tid, q=\"\"):\n"
        "   import requests\n"
        "   r = requests.post(\"https://api.desk.ms/TablesMaestro%d/lista\" % tid, headers=H, json={\"Pesquisa\": q, \"Ativo\": \"1\"}, timeout=30)\n"
        "   try:\n"
        "    return (r.json() or {}).get(\"root\") or []\n"
        "   except Exception:\n"
        "    return []\n"
        "  import json as _json0\n"
        "  H0 = _api0(memoria)\n"
        "  rows0 = _rows0(H0, 3)\n"
        "  return {\"ok\": \"S\", \"erro\": \"\", \"dados_json\": _json0.dumps({\"export_bruto\": rows0}, ensure_ascii=False)}\n"
    )

    if marcador not in original_jsonata:
        print("ERRO: marcador nao encontrado, abortando sem gravar.")
        return
    novo_jsonata = original_jsonata.replace(marcador, insercao, 1)

    print("Tamanho original bloco PARSE_Listar:", len(original_jsonata))
    print("Tamanho novo:", len(novo_jsonata))
    print("\n--- Trecho inserido (preview) ---")
    print(insercao[:400], "...")

    if not APPLY:
        print("\nDRY-RUN: nao gravou nada. Rode com --apply para aplicar.")
        return

    # backup antes de gravar
    bkdir = os.path.join("backups", "IAG-42-EXPORTBRUTO-8195-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)
    with open(os.path.join(bkdir, "maestro-8195.json"), "w", encoding="utf-8") as f:
        json.dump(tm, f, ensure_ascii=False, indent=2)
    print("Backup salvo em:", bkdir)

    blocos[idx]["jsonata"] = novo_jsonata
    fluxo["config"] = blocos
    tm["Fluxo"] = json.dumps(fluxo, ensure_ascii=False)

    form = {"Dados": json.dumps({"TMaestro": tm}, ensure_ascii=False), "Menu": "FluxoMConstrutor", "App": "Ticket"}
    import time
    ultimo_erro = None
    for tentativa in range(1, 6):
        try:
            out = raw_put(t, "/Maestro", form, host=HOST_ENV)
            print("PUT resp (tentativa %d, 200 chars):" % tentativa, out[:200])
            ultimo_erro = None
            break
        except Exception as e:
            ultimo_erro = e
            print("Tentativa %d falhou: %s" % (tentativa, str(e)[:150]))
            time.sleep(2 * tentativa)
    if ultimo_erro:
        print("FALHOU apos 5 tentativas:", str(ultimo_erro)[:200])
        raise SystemExit(1)

if __name__ == "__main__":
    main()
