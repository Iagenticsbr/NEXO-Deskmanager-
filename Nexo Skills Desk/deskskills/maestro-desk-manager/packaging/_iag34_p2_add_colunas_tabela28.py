"""IAG-34 - decisao de design REVISADA (menor risco): em vez de editar o
schema da Table 1 (RC_Compras, tabela mais critica do sistema -- risco alto
de bloqueio como ja aconteceu 2x nesta sessao com outras tabelas), amplia a
Table 28 (Nexo_Compradores_Config, ja funcional e sob controle) com 3
colunas novas para guardar o controle da etapa do aprovador indicado, 1
LINHA POR RC/PACOTE (chave logica = codigo do pacote da RC).

Risco desta operacao: MUITO menor que editar a Table 1 -- a Table 28 e uma
tabela de controle interna do Nexo (criada por nos, nao usada por nenhum
outro Maestro alem do 008784/8195/8238 que estamos construindo), com so 7
colunas hoje (bem abaixo de qualquer limiar que causou bloqueio nos testes
anteriores -- 7 colunas e exatamente o tamanho que funcionou na criacao
original da tabela). Mesmo que de errado, a tabela 28 ja seria recriada do
zero reaproveitando o padrao ja usado (seria um retrabalho local, nao um
incidente de producao envolvendo RC_Compras).

Novas colunas (Campo33-35, apos as 7 existentes Campo26-32):
  Campo33 = TipoLinha ("comprador" para as linhas da IAG-38, "aprovacao_rc"
            para as linhas novas da IAG-34 -- discrimina os 2 usos da mesma
            tabela)
  Campo34 = PacoteRC (codigo do pacote da RC, chave logica desta linha)
  Campo35 = DadosAprovacaoRC (JSON: {aprovador_indicado, status, motivo,
            delegado_para, delegado_por, data_decisao, solicitante_email,
            data_criacao})

Uso: python _iag34_p2_add_colunas_tabela28.py [--apply]
"""
import json, urllib.parse, datetime, os, sys
from _dm_conn import login, _req, HOST_API

APPLY = "--apply" in sys.argv
t = login()

def get_schema(chave):
    body = "Chave=%s&OrigemID=&App=Panel" % str(chave).zfill(6)
    return json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
        method="POST"))

j = get_schema(28)
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Titulo=%s colunas=%d" % (tt.get("Titulo"), len(cols)))

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-SCHEMA28-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
json.dump(j, open(os.path.join(bkdir, "schema-000028.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("BACKUP", os.path.join(bkdir, "schema-000028.json"))

nomes = [c.get("name") for c in cols]
novas = []
for campo, label, desc in (
    ("Campo33", "TipoLinha", "'comprador' (IAG-38) ou 'aprovacao_rc' (IAG-34) -- discrimina o uso da linha"),
    ("Campo34", "PacoteRC", "Codigo do pacote da RC (chave logica da linha de aprovacao, IAG-34)"),
    ("Campo35", "DadosAprovacaoRC", "JSON com os dados da etapa de aprovador indicado (IAG-34)"),
):
    if campo not in nomes:
        novas.append({"name": "", "type": "text", "label": label, "description": desc,
            "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"})

if not novas:
    print("Campo33-35 JA existem -- nada a fazer.")
    raise SystemExit(0)

novas_cols = cols + novas
print("Vai adicionar %d coluna(s) nova(s)" % len(novas))

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": novas_cols}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: schema montado com %d colunas (%d+%d). Rode com --apply." % (len(novas_cols), len(cols), len(novas)))
    raise SystemExit(0)

out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp:", out[:200])

import time
time.sleep(3)
j2 = get_schema(28)
nomes2 = [c.get("name") for c in j2.get("TColunas", [])]
print("VERIFICACAO SCHEMA: colunas=%d" % len(nomes2))

import requests
H = {"Authorization": t, "Content-Type": "application/json"}
r3 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
print("VERIFICACAO ACESSO (/lista ainda funciona?):", r3.status_code, r3.text[:150])
