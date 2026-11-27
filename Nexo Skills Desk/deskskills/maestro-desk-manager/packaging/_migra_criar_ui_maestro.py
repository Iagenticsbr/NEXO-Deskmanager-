"""IAG-42 MIGRACAO passo 4c: cria um Maestro NOVO ('RFQ Agent - UI') que hospeda
SOMENTE o bloco PARSE_Page_Html (HTML/CSS/JS do dashboard, ~61KB), extraido tal
e qual do 8195, sem nenhuma alteracao de conteudo. Isso reduz drasticamente o
payload de gravacao do 8195 (de ~140KB para ~20KB), permitindo aplicar a
correcao 3->26 sem exceder o teto de payload do servidor.

O 8195 passa a ter um bloco PARSE_Page_Html_Proxy que busca o HTML deste
Maestro novo via requests.get(TokenGet) e devolve exatamente o mesmo conteudo
-- nenhuma mudanca de URL/token visivel para o usuario final (o iframe no 8238
continua apontando para o token do 8195, sem alteracao).

Uso:
  python _migra_criar_ui_maestro.py                (cria/atualiza o Maestro UI)
"""
import json, sys, time, urllib.parse, base64
from _dm_conn import login, _req, api_post, HOST_ENV

NOME_MAESTRO = "Nexo_RFQ_Agent_UI"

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
              "Descricao": "UI do RFQ Agent (8195), separada para reduzir payload de gravacao do 8195. Servida via proxy pelo 8195.",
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

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    # le o HTML atual do PARSE_Page_Html direto da API (fonte de verdade)
    raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d195 = json.loads(raw)
    fluxo195 = json.loads(d195["TMaestro"]["Fluxo"])
    bloco_html = next(b for b in fluxo195["config"] if b["name"] == "PARSE_Page_Html")
    html_content = bloco_html["jsonata"]
    print("HTML extraido do 8195, tamanho:", len(html_content))

    chave = buscar_existente(t)
    if chave:
        print("Maestro UI ja existe:", chave)
    else:
        chave = criar_maestro(t)
        print("Maestro UI criado:", chave)

    fluxo_ui = {
        "config": [
            {"name": "BEGIN_init", "response_model": []},
            {"name": "PARSE_Page_Html", "jsonata": html_content, "response_model": []},
        ],
        "tree": "BEGIN_init;BEGIN_init.PARSE_Page_Html;",
        "constants": [],
        "cron": [],
    }
    fjson = json.dumps(fluxo_ui, ensure_ascii=False)
    fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
    dados2 = json.dumps({"TMaestro": {"Chave": chave, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
    body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
    print("fluxo UI body bytes:", len(body2.encode()))

    ultimo = None
    for i in range(1, 10):
        try:
            out = _req(HOST_ENV + "/Maestro", data=body2,
                headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
            print("PUT fluxo UI (tentativa %d):" % i, out[:150])
            ultimo = None
            break
        except Exception as e:
            ultimo = e
            print("tentativa %d falhou:" % i, str(e)[:150])
            time.sleep(min(4 * i, 20))
    if ultimo:
        raise ultimo

    raw2 = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d2 = json.loads(raw2)
    tok_get = d2["TMaestro"].get("TokenGet", "")
    print("\nMaestro UI chave:", chave)
    print("TokenGet:", tok_get)
    with open("_ui_maestro_info.json", "w", encoding="utf-8") as f:
        json.dump({"chave": chave, "token_get": tok_get}, f)

if __name__ == "__main__":
    main()
