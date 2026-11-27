import json, requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
token_webhook = d["TMaestro"]["Token"]
print("TOKEN:", token_webhook)

pub = requests.get(token_webhook + "?get=true", timeout=30)
with open("_iag179_pub_bruto.txt", "w", encoding="utf-8") as f:
    f.write("STATUS=%d\n\n%s" % (pub.status_code, pub.text))
print("salvo, status=", pub.status_code, "len=", len(pub.text))
