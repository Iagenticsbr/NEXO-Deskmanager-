"""IAG-31 - solucao definitiva: reaproveitar a tabela 28 (Nexo_Compradores_
Config, ja funcional, criada na IAG-38) para guardar TAMBEM a config
liga/desliga do aprovador indicado obrigatorio, numa linha especial
reconhecida por Campo26='__CONFIG_APROVADOR_OBRIGATORIO__' (nao e um
chave_operador real, nunca aparece na lista de compradores porque o filtro
de leitura exclui esse marcador).

Motivo da mudanca de estrategia: confirmado por teste extensivo (10
tabelas criadas em sequencia hoje) que ha algum tipo de limite/
rate-limiting na CRIACAO de tabelas novas via API nesta sessao -- a
PRIMEIRA tabela criada hoje (28, IAG-38) funciona perfeitamente, TODAS as
seguintes (29-38, mesmo com schemas simples e varios tempos de espera)
ficam bloqueadas com o erro "1.4 Este metodo nao pode ser acessado
diretamente" de forma consistente e permanente (nao e so lentidao de
indexacao). Reaproveitar uma tabela ja confirmada funcional e a opcao mais
segura.

A Table 000005 original (Config_Alcada_RC) permanece bloqueada e intocada
(dados preservados, confirmados intactos via rota singular) -- fica como
pendencia para abertura de chamado ao suporte Desk Manager, documentada no
memory.md e num novo INCIDENTE-000004.md, mas NAO bloqueia a entrega da
IAG-31 porque a config liga/desliga agora vive em outro lugar.

Uso:
  python _iag31_p12_usar_tabela28.py            -> dry-run
  python _iag31_p12_usar_tabela28.py --apply    -> grava a linha de config
"""
import json, requests, datetime, sys
from _dm_conn import login, HOST_API

APPLY = "--apply" in sys.argv
MARCADOR = "__CONFIG_APROVADOR_OBRIGATORIO__"

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

r = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
linhas = (r.json() or {}).get("root", [])
existente = next((x for x in linhas if x.get("Campo26") == MARCADOR), None)
print("Linha de config ja existe?", bool(existente))

row = {
    "Chave": existente.get("Chave") if existente else "",
    "Campo26": MARCADOR, "Campo27": "CONFIG - nao e um comprador real", "Campo28": "",
    "Campo29": "[]", "Campo30": "[]", "Campo31": "N",  # Campo31='N' por padrao (etapa desligada)
    "Campo32": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}
print("Linha a gravar:", json.dumps(row, ensure_ascii=False))

if not APPLY:
    print("\nDRY-RUN: nao gravou. Rode com --apply.")
    raise SystemExit(0)

r2 = requests.put(HOST_API + "/TablesMaestro28", headers=H, json={"TTableMaestro": row}, timeout=20)
print("PUT resp:", r2.status_code, r2.text[:200])

r3 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": MARCADOR, "Ativo": "1"}, timeout=20)
achou = any(x.get("Campo26") == MARCADOR for x in (r3.json() or {}).get("root", []))
print("Confirmado gravado:", achou)
