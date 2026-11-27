import json, requests
from _dm_conn import login, HOST_ENV, api_post, HOST_API

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok8495 = json.loads(raw)["TMaestro"]["Token"]

print("=== Teste A: fallback por e-mail (sem marcador [rfq-...] no assunto) ===")
payload_a = {
    "from": "ronaldo.bueno@iagentics.com.br",
    "subject": "Re: Mensagem sobre a cotacao (sem marcador)",
    "body": "Resposta sem marcador de RFQ no assunto - deve casar pelo e-mail.",
}
r_a = requests.post(tok8495, headers={"Content-Type": "application/json"}, json=payload_a, timeout=40)
print(r_a.text)

print("\n=== Teste B: comportamento antigo preservado (chamada 'Ping', sem from) ===")
r_b = requests.post(tok8495, headers={"Content-Type": "application/json"}, json={"acao": "Ping"}, timeout=40)
print(r_b.text)

print("\n=== Teste C: chamada totalmente vazia (sem acao, sem from) - caso real do dia-a-dia ===")
r_c = requests.post(tok8495, headers={"Content-Type": "application/json"}, json={}, timeout=40)
print(r_c.text)
