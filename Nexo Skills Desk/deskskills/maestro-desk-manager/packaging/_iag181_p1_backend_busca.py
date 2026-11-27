"""IAG-181 - Parte 1 (backend, Maestro 8451): nova acao 'Buscar Fornecedor
Cadastro' -- busca ESTRUTURADA (sem IA) de fornecedores por categoria, nome
fantasia, razao social ou CNPJ, com cruzamento automatico de CNPJ -> nome.

Decisao de design (documentada tambem no memory.md): a entidade nativa
Clientes do Desk NAO tem campo de categoria (confirmado lendo /references/
api-oficial.md: campos reais sao Fantasia, RazaoSocial, Cnpj, Email,
Observacoes, Fornecedor). Para nao exigir migracao de schema, a categoria do
fornecedor fica guardada no campo "Observacoes" do Cliente, no formato
"Categoria: <texto>" (uma linha dedicada, demais observacoes preservadas
abaixo) -- mesmo campo que a busca por IA (8451) ja le para o fit-check,
reaproveitado aqui com busca literal (sem IA).

Nova acao (aditiva, zero blocos existentes alterados):
  acao: "Buscar Fornecedor Cadastro"
  payload: { categoria?, nome?, cnpj? }  (todos opcionais, aplicados como
    filtro AND quando informados; se todos vazios, retorna erro pedindo ao
    menos 1 filtro)
  resposta: { resultados_json: "[{chave,nome,razaoSocial,cnpj,email,
    categoria,homologado,ultimaParticipacao}]" }

CNPJ: normalizado para so-digitos nos dois lados (busca e cadastro) antes de
comparar, assim funciona digitando com ou sem mascara.

Nova acao auxiliar (mesmo escopo, mesma tarefa):
  acao: "Consultar CNPJ Cadastro"
  payload: { cnpj }
  resposta: { encontrado: S/N, chave, nome, razaoSocial, email } -- usada
  pelo front para auto-preencher nome/razao social ao digitar um CNPJ ja
  cadastrado (2o "Pronto quando" da spec).

Uso:
  python _iag181_p1_backend_busca.py            -> dry-run (nao grava)
  python _iag181_p1_backend_busca.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8451"

log = []
def L(m):
    log.append(m)
    print(m)

token = login()
raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-181-P1-8451-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8451-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

# ---------------------------------------------------------------------------
# Bloco 1: CASE_Buscar_Fornecedor_Cadastro + PARSE_Buscar_Fornecedor_Cadastro
# ---------------------------------------------------------------------------
NOME_CASE = "CASE_Buscar_Fornecedor_Cadastro"
NOME_PARSE = "PARSE_Buscar_Fornecedor_Cadastro"
JSONATA_PARSE = '''#python,response!
import requests, re

auth = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
begin = memoria.get("BEGIN_init", {})
cfg = memoria.get("PARSE_Config_Sourcing", {})
headers_json = {"Authorization": auth, "Content-Type": "application/json"}

categoria_filtro = str(begin.get("categoria", "") or "").strip().lower()
nome_filtro = str(begin.get("nome", "") or "").strip().lower()
cnpj_filtro = re.sub(r"\\D", "", str(begin.get("cnpj", "") or ""))

clientes_url = cfg.get("clientes_url", "https://api.desk.ms/Clientes")

def _categoria_de(obs):
    m = re.search(r"Categoria:\\s*([^\\n\\r]+)", str(obs or ""), re.IGNORECASE)
    return m.group(1).strip() if m else ""

if not (categoria_filtro or nome_filtro or cnpj_filtro):
    response = {"resultados_json": "[]", "erro": "Informe ao menos 1 filtro: categoria, nome ou CNPJ."}
else:
    resultados = []
    try:
        resp = requests.post(
            clientes_url + "/lista", headers=headers_json,
            json={"Pesquisa": "", "Ativo": "S", "Colunas": {
                "Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on"}},
            timeout=30)
        lista = (resp.json() or {}).get("root") or []
    except Exception:
        lista = []

    # ultima participacao (RFQ_Fornecedores, Table 6): maior data de convite por chave_cliente
    ultima_por_chave = {}
    try:
        r6 = requests.post("https://api.desk.ms/TablesMaestro6/lista", headers=headers_json,
                            json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
        for lin in (r6.json() or {}).get("root") or []:
            ck = str(lin.get("Campo29") or "").strip()
            dt = str(lin.get("Campo36") or "").strip()
            if ck and dt and (ck not in ultima_por_chave or dt > ultima_por_chave[ck]):
                ultima_por_chave[ck] = dt
    except Exception:
        pass

    for c in lista:
        chave = str(c.get("Chave") or "")
        fantasia = c.get("Fantasia") or ""
        razao = c.get("RazaoSocial") or ""
        email = c.get("Email") or ""
        homologado = str(c.get("Fornecedor", "")).upper() == "S"

        # detalhe (CNPJ e Observacoes/categoria só vêm no endpoint de detalhe)
        cnpj = ""
        categoria = ""
        try:
            det = requests.post(clientes_url, headers=headers_json, json={"Chave": chave}, timeout=20)
            tc = (det.json() or {}).get("TCliente") or {}
            cnpj = tc.get("Cnpj") or ""
            categoria = _categoria_de(tc.get("Observacoes"))
        except Exception:
            pass
        cnpj_digitos = re.sub(r"\\D", "", cnpj)

        if categoria_filtro and categoria_filtro not in categoria.lower():
            continue
        if nome_filtro and nome_filtro not in fantasia.lower() and nome_filtro not in razao.lower():
            continue
        if cnpj_filtro and cnpj_filtro != cnpj_digitos:
            continue
        if not (categoria_filtro or nome_filtro) and not cnpj_filtro:
            continue

        resultados.append({
            "chave": chave, "nome": fantasia, "razaoSocial": razao, "cnpj": cnpj,
            "email": email, "categoria": categoria, "homologado": "S" if homologado else "N",
            "ultimaParticipacao": ultima_por_chave.get(chave, "")
        })
        if len(resultados) >= 30:
            break

    response = {"resultados_json": __import__("json").dumps(resultados, ensure_ascii=False), "erro": ""}
'''

blocos = {b["name"]: b for b in fluxo["config"]}
if NOME_PARSE not in blocos:
    fluxo["config"].append({"name": NOME_CASE, "statement": '{{BEGIN_init.acao}}="Buscar Fornecedor Cadastro"'})
    fluxo["config"].append({"name": NOME_PARSE, "jsonata": JSONATA_PARSE,
        "response_model": {"resultados_json": "", "erro": ""}})
    L("Blocos '%s'/'%s' adicionados ao config" % (NOME_CASE, NOME_PARSE))
else:
    L("Bloco '%s' ja existe -- pulando criacao (rode a limpeza antes se quiser recriar)" % NOME_PARSE)

blocos = {b["name"]: b for b in fluxo["config"]}
tree_itens = fluxo["tree"].split(";")
caminho_true = next((x for x in tree_itens if x.endswith(".TRUE_Existe_Tipo_de_Acao.PARSE_Config_Sourcing")), None)
assert caminho_true, "nao encontrei o caminho de PARSE_Config_Sourcing (filho de TRUE_) na tree"
novo_caminho_case = caminho_true + "." + NOME_CASE
novo_caminho_parse = novo_caminho_case + "." + NOME_PARSE
mudou_tree = False
if novo_caminho_case not in tree_itens:
    fluxo["tree"] += ";" + novo_caminho_case
    mudou_tree = True
if novo_caminho_parse not in fluxo["tree"].split(";"):
    fluxo["tree"] += ";" + novo_caminho_parse
    mudou_tree = True
if mudou_tree:
    L("Tree atualizada com CASE/PARSE de Buscar Fornecedor Cadastro")
else:
    L("Tree ja continha os caminhos novos (nada a adicionar)")

# ---------------------------------------------------------------------------
# Bloco 2: CASE_Consultar_CNPJ_Cadastro + PARSE_Consultar_CNPJ_Cadastro
# (auto-preenchimento ao digitar um CNPJ ja cadastrado)
# ---------------------------------------------------------------------------
NOME_CASE2 = "CASE_Consultar_CNPJ_Cadastro"
NOME_PARSE2 = "PARSE_Consultar_CNPJ_Cadastro"
JSONATA_PARSE2 = '''#python,response!
import requests, re

auth = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
begin = memoria.get("BEGIN_init", {})
cfg = memoria.get("PARSE_Config_Sourcing", {})
headers_json = {"Authorization": auth, "Content-Type": "application/json"}

cnpj_filtro = re.sub(r"\\D", "", str(begin.get("cnpj", "") or ""))
clientes_url = cfg.get("clientes_url", "https://api.desk.ms/Clientes")

out = {"encontrado": "N", "chave": "", "nome": "", "razaoSocial": "", "email": ""}
if len(cnpj_filtro) == 14:
    try:
        resp = requests.post(clientes_url + "/lista", headers=headers_json,
                              json={"Pesquisa": "", "Ativo": "S"}, timeout=30)
        lista = (resp.json() or {}).get("root") or []
        for c in lista:
            chave = str(c.get("Chave") or "")
            try:
                det = requests.post(clientes_url, headers=headers_json, json={"Chave": chave}, timeout=20)
                tc = (det.json() or {}).get("TCliente") or {}
                cnpj_digitos = re.sub(r"\\D", "", str(tc.get("Cnpj") or ""))
                if cnpj_digitos == cnpj_filtro:
                    out = {"encontrado": "S", "chave": chave, "nome": tc.get("Fantasia") or "",
                           "razaoSocial": tc.get("RazaoSocial") or "", "email": tc.get("Email") or ""}
                    break
            except Exception:
                continue
    except Exception:
        pass
response = out
'''
if NOME_PARSE2 not in blocos:
    fluxo["config"].append({"name": NOME_CASE2, "statement": '{{BEGIN_init.acao}}="Consultar CNPJ Cadastro"'})
    fluxo["config"].append({"name": NOME_PARSE2, "jsonata": JSONATA_PARSE2,
        "response_model": {"encontrado": "", "chave": "", "nome": "", "razaoSocial": "", "email": ""}})
    L("Blocos '%s'/'%s' adicionados ao config" % (NOME_CASE2, NOME_PARSE2))
else:
    L("Bloco '%s' ja existe -- pulando criacao" % NOME_PARSE2)

tree_itens = fluxo["tree"].split(";")
novo_caminho_case2 = caminho_true + "." + NOME_CASE2
novo_caminho_parse2 = novo_caminho_case2 + "." + NOME_PARSE2
mudou_tree2 = False
if novo_caminho_case2 not in tree_itens:
    fluxo["tree"] += ";" + novo_caminho_case2
    mudou_tree2 = True
if novo_caminho_parse2 not in fluxo["tree"].split(";"):
    fluxo["tree"] += ";" + novo_caminho_parse2
    mudou_tree2 = True
if mudou_tree2:
    L("Tree atualizada com CASE/PARSE de Consultar CNPJ Cadastro")
else:
    L("Tree ja continha os caminhos novos (nada a adicionar)")

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os %d blocos originais continuam presentes (total agora: %d)" % (len(sig_blocos_antes), len(nomes_depois)))

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = []
for b in fluxo["config"]:
    ob = by_name_orig.get(b["name"])
    if ob is None or ob != b:
        difs.append(b["name"])
esperado = {NOME_CASE, NOME_PARSE, NOME_CASE2, NOME_PARSE2}
extras = set(difs) - esperado
assert not extras, "blocos alterados inesperados (fora do escopo): %s" % extras
L("TRAVA_OK: blocos alterados/adicionados -> %s (dentro do escopo esperado)" % sorted(difs))

for nome_bloco in (NOME_PARSE, NOME_PARSE2):
    codigo = next(b for b in fluxo["config"] if b["name"] == nome_bloco)["jsonata"]
    ast.parse(codigo.split("#python,response!\n", 1)[1])
    L("TRAVA_OK: sintaxe Python de '%s' valida (ast.parse)" % nome_bloco)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag181_p1_backend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)

if not sucesso:
    L("FALHOU apos 25 tentativas. Nada foi corrompido, fluxo antigo continua no ar.")
    open("_iag181_p1_backend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = NOME_PARSE in b2
ok2 = NOME_PARSE2 in b2
L("VERIFICACAO: busca_cadastro_ok=%s consultar_cnpj_ok=%s | blocos totais depois=%d" % (ok1, ok2, len(f2["config"])))
open("_iag181_p1_backend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
