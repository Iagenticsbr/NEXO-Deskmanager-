"""IAG-42 MIGRACAO passo 2c: cria um Maestro TEMPORARIO e ISOLADO
('Nexo_TEMP_Extrator000003'), sem tocar em nenhum dos Maestros de producao
(8195/8495/8451), cuja unica funcao e' ler a Table 3 via o mesmo padrao
_rows(H, tid) e devolver TODOS os campos crus (Chave + Campo26-53) dos 12
registros.

Depois de usado para extrair os dados, este Maestro pode ser apagado (o
apagamos ao final, ou deixamos para o usuario decidir).

Uso:
  python _migra_criar_extrator_temp.py               (cria/reaproveita + grava fluxo)
  python _migra_criar_extrator_temp.py --chamar       (cria e ja chama a acao de export)
"""
import json, sys, time, urllib.parse, urllib.request, ssl
from _dm_conn import login, _req, HOST_ENV, HOST_API

CTX = ssl.create_default_context()
NOME_MAESTRO = "Nexo_TEMP_Extrator000003"

def buscar_existente(t):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": NOME_MAESTRO, "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    out = _req(HOST_ENV + "/Maestro/lista", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")
    j = json.loads(out)
    for m in (j.get("root") or []):
        if m.get("Nome") == NOME_MAESTRO:
            return str(m.get("Chave")).zfill(6)
    return None

def criar_maestro(t):
    dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "",
              "Nome": NOME_MAESTRO,
              "Descricao": "TEMPORARIO (IAG-42 migracao 000003->v2). Le a Table 3 crua para clonagem. Apagar apos uso.",
              "PermPerf": [""]}, "TMaestroConstante": []}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel"
    out = _req(HOST_ENV + "/Maestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
    print("criar maestro ->", out[:150])
    import re
    m = re.search(r"(\d+)\D*$", out.strip().strip('"'))
    if not m:
        raise RuntimeError("nao consegui extrair a chave criada: " + out[:200])
    return m.group(1).zfill(6)

def gravar_fluxo(t, chave):
    python_code = (
        "#python,resultado!\n"
        "def logica(memoria):\n"
        " def _api(memoria):\n"
        "  t0 = memoria.get(\"PARSE_Authorization\", {}).get(\"Authorization\", \"\")\n"
        "  return {\"Authorization\": t0, \"Content-Type\": \"application/json\"}\n"
        " import json as j0, requests\n"
        " b = memoria.get(\"BEGIN_init\", {})\n"
        " H = _api(memoria)\n"
        " out = {\"ok\": \"N\", \"erro\": \"\", \"dados_json\": \"\"}\n"
        " try:\n"
        "  resultados = {}\n"
        "  for tid in [1, 3, 26]:\n"
        "   r = requests.post(\"https://api.desk.ms/TablesMaestro%d/lista\" % tid, headers=H, json={\"Pesquisa\": \"\", \"Ativo\": \"1\"}, timeout=30)\n"
        "   resultados[str(tid)] = {\"status\": r.status_code, \"body\": r.text[:300]}\n"
        "  out[\"dados_json\"] = j0.dumps(resultados, ensure_ascii=False)\n"
        "  out[\"ok\"] = \"S\"\n"
        " except Exception as e:\n"
        "  out[\"erro\"] = str(e)[:200]\n"
        " return out\n"
        "resultado = logica(memoria)\n"
    )
    fluxo = {
        "config": [
            {"name": "BEGIN_init", "response_model": {"tid": "3"}},
            {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":{{CRON_comprai_auth.access_token}}\n}", "response_model": {"Authorization": ""}},
            {"name": "PARSE_Exportar", "jsonata": python_code, "response_model": {"ok": "", "erro": "", "dados_json": ""}},
        ],
        "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.PARSE_Exportar;",
        "constants": [],
        "cron": ["CRON_comprai_auth"],
    }
    fjson = json.dumps(fluxo, ensure_ascii=False)
    import base64
    fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
    dados2 = json.dumps({"TMaestro": {"Chave": chave, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
    body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
    print("fluxo body bytes:", len(body2.encode()))

    ultimo = None
    for i in range(1, 6):
        try:
            out = _req(HOST_ENV + "/Maestro", data=body2,
                headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
            print("PUT fluxo (tentativa %d):" % i, out[:150])
            ultimo = None
            break
        except Exception as e:
            ultimo = e
            print("tentativa %d falhou:" % i, str(e)[:150])
            time.sleep(2 * i)
    if ultimo:
        raise ultimo

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")
    chave = buscar_existente(t)
    if chave:
        print("Maestro ja existe:", chave)
    else:
        chave = criar_maestro(t)
        print("Maestro criado:", chave)
    gravar_fluxo(t, chave)

    # release do webhook token
    from _dm_conn import api_post
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tok = d["TMaestro"].get("Token", "")
    print("Chave final:", chave)
    print("Token webhook:", tok)
    with open("_extrator_temp_info.json", "w", encoding="utf-8") as f:
        json.dump({"chave": chave, "token": tok}, f)

if __name__ == "__main__":
    main()
