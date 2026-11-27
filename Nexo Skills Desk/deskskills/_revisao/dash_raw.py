# -*- coding: utf-8 -*-
import sys, json, base64, hmac, hashlib, time, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
CTX = ssl.create_default_context()
URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8704.KYorlNXSRz9PTKmj2ZcdiL4veOXCJcIys3xWJZYVh966nCFTsGnUdpWENUMlASVQ"
TOKEN = login()
d = json.loads(api_post(TOKEN, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
f = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in f["constants"]}
SECRET = str(CST["CST_NX_SECRET"]); MASTER = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()][0]
def sign(email, nome="Teste", ttl=3600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig
req = urllib.request.Request(URL, data=json.dumps({"acao": "Dashboards", "dias": 0, "ctx": sign(MASTER)}).encode(), headers={"Content-Type": "application/json"}, method="POST")
raw = urllib.request.urlopen(req, context=CTX, timeout=170).read().decode("utf-8", "replace")
open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_raw_out.txt", "w", encoding="utf-8").write(raw[:4000])
print("len=", len(raw), "keys=", list(json.loads(raw).keys()))
