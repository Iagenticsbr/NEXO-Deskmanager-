"""Teste controlado do ramo novo (IAG-180 fase 2, parte B) no 8495.

Simula uma chamada do tipo "e-mail de entrada" (sem 'acao', com from/to/
subject/body) diretamente no webhook do 8495, igual ao que o Desk dispara
quando alguem responde ao TokenEmail de captura. Usa a RFQ de teste ja
existente (RFQ-TESTE-E2E-POSMIGRACAO-...) e o e-mail do fornecedor de teste
la cadastrado, com o assunto no formato "[rfq-<chave>] ...".

Depois verifica na Timeline (Table 000010) se o evento "resposta" foi gravado.
"""
import json, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

with open("_e2e_hoje_resultado.json", encoding="utf-8") as f:
    est = json.load(f)
rfq_code = est["rfq_code"]
print("RFQ de teste:", rfq_code)

# localizar o fornecedor de teste convidado nessa RFQ (Table 6) para saber o e-mail e a chave
r = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
rows = (r.json() or {}).get("root", [])
if not rows:
    print("Nenhum fornecedor encontrado para essa RFQ - abortando teste.")
    raise SystemExit(1)
forn = rows[0]
email_forn = forn.get("Campo32")
chave_forn = forn.get("Chave")
print("Fornecedor de teste:", forn.get("Campo31"), "| email:", email_forn, "| chave:", chave_forn)

raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok8495 = json.loads(raw)["TMaestro"]["Token"]

payload = {
    "from": email_forn,
    "to": "iagentics.8495.EHY65WzBa5iMJRY@desk.ms",
    "subject": "Re: [rfq-%s] Mensagem sobre a cotacao" % rfq_code,
    "body": "Teste automatizado do ramo de captura de e-mail de entrada (IAG-180 fase 2, parte B).",
}
print("\nPayload simulado:", json.dumps(payload, ensure_ascii=False))
resp = requests.post(tok8495, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
print("\nResposta do Maestro:", resp.text[:500])

# verificar na Timeline
r2 = requests.post(HOST_API + "/TablesMaestro10/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
rows2 = (r2.json() or {}).get("root", [])
respostas = [x for x in rows2 if x.get("Campo29") == "resposta"]
print("\nEventos 'resposta' na Timeline para essa RFQ:", len(respostas))
for x in respostas:
    print("  Chave=%s | %s | %s" % (x.get("Chave"), x.get("Campo30"), str(x.get("Campo31"))[:120]))
