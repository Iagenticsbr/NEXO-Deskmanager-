# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
t0 = time.time()
for i in range(10):
    r = requests.post(URL, headers=H, json={"system": "Responda em uma palavra.", "user": "Qual a capital da Franca?"}, timeout=60)
    print("%5.1fs controle #%d: %s | HTTP %s | headers: %s" % (time.time() - t0, i, r.text[:60].replace("\n", " "), r.status_code, {k: v for k, v in r.headers.items() if k.lower() in ("x-ratelimit-remaining", "retry-after", "x-request-id", "content-length")}))
    time.sleep(6)
