"""IAG-46 task 4 (v2): teste EXPLICITO e REALISTA do limite de payload com
100 itens. Cria de fato 100 linhas de RFQ (tabela 26) pertencentes ao mesmo
pacote (contornando o limite de 30 itens/solicitacao do 8238, que e so do
FORMULARIO de abertura de RC -- aqui testamos o LIMITE DA TABLES API em si,
que e o que a spec pede), convida um fornecedor, e envia uma proposta
cotando TODOS os 100 itens de uma vez.
"""
import json, time, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

WEBHOOKS = {}
def get_webhook(t, chave):
    if chave in WEBHOOKS: return WEBHOOKS[chave]
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    tok = json.loads(raw)["TMaestro"]["Token"]
    WEBHOOKS[chave] = tok
    return tok

def call(tok, payload, timeout=90):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)
    try: return r.json()
    except Exception: return {"raw": r.text[:500], "status": r.status_code}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
tok8474 = get_webhook(t, "8474")

stamp = int(time.time())
bc = "TESTE100REAL%d" % stamp
pac = "RFQ-" + bc
N = 100

out = ["== 1. Criando %d linhas de RFQ (tabela 26) direto, mesmo pacote %s ==" % (N, pac)]
chaves_rfq_criadas = []
for i in range(1, N + 1):
    suf = str(i).zfill(2)
    rc_i = "RC-%s-%s" % (bc, suf)
    rfq_i = "RFQ-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_i, "Campo27": rfq_i, "Campo28": "Item de teste %d" % i, "Campo29": "1",
        "Campo33": "Aprovado", "Campo34": "Teste 100 Itens Real", "Campo51": "Teste", "Campo52": "ronaldo.bueno@iagentics.com.br"}
    r = requests.put(HOST_API + "/TablesMaestro26", headers=H, json={"TTableMaestro": row}, timeout=30)
    chaves_rfq_criadas.append(r.text.strip().strip('"'))
out.append("Criadas %d linhas de RFQ." % len(chaves_rfq_criadas))

out.append("\n== 2. Convidando fornecedor direto na tabela 6 (Campo26 = pacote, sem sufixo) ==")
row_conv = {"Chave": "", "Campo26": pac, "Campo27": "RC-%s-01" % bc, "Campo28": "mercado",
    "Campo29": "", "Campo30": "", "Campo31": "Fornecedor Teste 100 Real", "Campo32": "ronaldo.bueno@iagentics.com.br",
    "Campo33": "", "Campo34": "Convidado", "Campo35": "teste100tokenacesso%d" % stamp, "Campo36": "", "Campo37": ""}
r_conv = requests.put(HOST_API + "/TablesMaestro6", headers=H, json={"TTableMaestro": row_conv}, timeout=30)
chave_convite = r_conv.text.strip().strip('"')
token_acesso = "teste100tokenacesso%d" % stamp
out.append("Convite criado, chave=%s token=%s" % (chave_convite, token_acesso))

out.append("\n== 3. Montando itens_json com as 100 chaves REAIS do pacote ==")
itens_simulados = []
for i, chave_rfq_criada in enumerate(chaves_rfq_criadas, start=1):
    suf = str(i).zfill(2)
    itens_simulados.append({
        "chaveRFQItem": "RFQ-%s-%s" % (bc, suf),
        "preco_unitario": "%.2f" % (10.5 + i),
        "moeda": "BRL",
        "prazo_entrega": str(5 + (i % 20)),
        "ncm": "8471.30.19",
        "observacoes_item": "Item de teste numero %d para validar limite de payload da Tables API" % i,
    })
itens_json_str = json.dumps(itens_simulados, ensure_ascii=False)
out.append("Tamanho do itens_json: %d bytes" % len(itens_json_str.encode("utf-8")))
payload_completo = {"acao": "enviar_proposta", "t": token_acesso, "condicao": "30 dias",
    "obs": "Teste de payload com 100 itens reais", "itens_json": itens_json_str}
out.append("Tamanho do payload HTTP completo: %d bytes" % len(json.dumps(payload_completo).encode("utf-8")))

out.append("\n== 4. Enviando a proposta com 100 itens reais via 8474 ==")
r3 = call(tok8474, payload_completo)
out.append("Resposta: %s" % json.dumps(r3, ensure_ascii=False)[:500])
sucesso_envio = r3.get("ok") == "S"
out.append("\nEnvio com 100 itens reais teve sucesso? %s" % sucesso_envio)

chave_proposta = r3.get("chave_proposta")
n_itens_gravados = 0
tam_campo45 = 0
status_gravado = ""
if chave_proposta:
    out.append("\n== 5. Confirmando gravacao (tabela 7, Campo45) ==")
    r_prop = requests.post(HOST_API + "/TablesMaestro7/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
    props = (r_prop.json() or {}).get("root", [])
    prop_grav = next((x for x in props if str(x.get("Chave")) == str(chave_proposta)), None)
    if prop_grav:
        campo45 = prop_grav.get("Campo45", "")
        tam_campo45 = len(str(campo45).encode("utf-8"))
        out.append("Campo45 gravado, tamanho: %d bytes (limite no codigo: 4000 bytes, truncado com [:4000])" % tam_campo45)
        try:
            campo45_obj = json.loads(campo45)
            n_itens_gravados = len(campo45_obj.get("itens", {}))
            status_gravado = prop_grav.get("Campo33", "")
            out.append("Itens realmente gravados dentro de Campo45: %d de %d enviados" % (n_itens_gravados, N))
            out.append("Status gravado (Campo33): %s" % status_gravado)
        except Exception as e:
            out.append("Campo45 nao decodifica como JSON completo (provavel truncamento no meio) -- erro: %s" % str(e)[:150])
            out.append("Primeiros 200 chars do Campo45: %s" % str(campo45)[:200])
            out.append("Ultimos 200 chars do Campo45: %s" % str(campo45)[-200:])

texto = "\n".join(out)
with open("_iag46_teste_100real_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {"bc": bc, "pac": pac, "chaves_rfq": chaves_rfq_criadas, "chave_convite": chave_convite,
             "chave_proposta": chave_proposta, "sucesso_envio": sucesso_envio,
             "n_itens_gravados": n_itens_gravados, "tam_campo45": tam_campo45}
with open("_iag46_teste_100real_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
