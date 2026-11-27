"""IAG-29 - teste E2E v2: corrige a decodificacao da resposta do submit e
investiga por que a pagina publicada (get=true) nao trouxe o form completo.
"""
import json, time, base64
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
token_webhook = d["TMaestro"]["Token"]

print("== 1. Pagina publicada (get=true) -- salvar bruto para inspecao ==")
pub_url = token_webhook + ("&get=true" if "?" in token_webhook else "?get=true")
pub = requests.get(pub_url, timeout=30)
with open("_iag29_pub_bruto.txt", "w", encoding="utf-8") as f:
    f.write("STATUS=%d\n\n%s" % (pub.status_code, pub.text))
print("Status:", pub.status_code, "| tamanho:", len(pub.text), "-- salvo em _iag29_pub_bruto.txt")

print("\n== 2. Chamar via POST com acao=Ping (ver se roteia; e sem acao) ==")
r_sem_acao = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={}, timeout=30)
with open("_iag29_sem_acao.txt", "w", encoding="utf-8") as f:
    f.write("STATUS=%d\n\n%s" % (r_sem_acao.status_code, r_sem_acao.text[:3000]))
print("Resposta sem acao salva em _iag29_sem_acao.txt, tamanho:", len(r_sem_acao.text))

print("\n== 3. Submit novamente, decodificando a resposta corretamente ==")
stamp = int(time.time())
idem = "IAG29TESTE" + str(stamp)
payload = {
    "acao": "submit",
    "idempotency_key": idem,
    "autocategoria": "",
    "itens": [{"item": "Teclado USB Teste IAG29", "quantidade": 2, "valor_estimado": 60, "unidade": "UN"}],
    "urgencia": "baixa",
    "data_necessidade": time.strftime("%Y-%m-%d", time.localtime(time.time() + 7*86400)),
    "centro_custo": "TI-TESTE",
    "moeda": "BRL",
}
resp = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
try:
    resp_json = resp.json()
except Exception:
    resp_json = {"raw": resp.text[:1000]}
with open("_iag29_submit_resposta.json", "w", encoding="utf-8") as f:
    json.dump(resp_json, f, ensure_ascii=False, indent=2)
print("Resposta salva em _iag29_submit_resposta.json")
if isinstance(resp_json, dict) and resp_json.get("base64"):
    try:
        html_dec = base64.b64decode(resp_json["base64"]).decode("utf-8", errors="replace")
        with open("_iag29_submit_resposta_decodificada.html", "w", encoding="utf-8") as f:
            f.write(html_dec)
        print("HTML decodificado salvo em _iag29_submit_resposta_decodificada.html")
    except Exception as e:
        print("Falha ao decodificar base64:", e)
