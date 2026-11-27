# -*- coding: utf-8 -*-
"""Cria (se faltar) o Maestro 'NexoSpend NF - Certificado e SEFAZ' e publica nele uma SONDA temporaria
para descobrir o que o Python do Maestro permite (cryptography, ssl, arquivos temporarios, mTLS).
Depois o deploy.py substitui a sonda pelo codigo real. So mexe no Maestro do proprio app."""
import os, sys, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, carregar, salvar

SONDA = r'''#python,resultado!
def logica(memoria):
 out = {}
 for m in ("cryptography", "OpenSSL", "ssl", "tempfile", "os", "lxml", "signxml", "xml.etree.ElementTree", "zipfile", "io", "gzip", "base64", "urllib3", "certifi"):
  try:
   __import__(m)
   out[m] = "ok"
  except Exception as e:
   out[m] = "ERRO " + type(e).__name__ + ": " + str(e)[:80]
 try:
  from cryptography.hazmat.primitives.serialization import pkcs12
  out["pkcs12"] = "ok"
 except Exception as e:
  out["pkcs12"] = "ERRO " + str(e)[:80]
 try:
  from cryptography.hazmat.primitives.asymmetric import padding
  from cryptography.hazmat.primitives import hashes
  out["rsa_sign"] = "ok"
 except Exception as e:
  out["rsa_sign"] = "ERRO " + str(e)[:80]
 try:
  import tempfile, os
  d = tempfile.gettempdir()
  p = os.path.join(d, "nxs_sonda.txt")
  f = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
  os.write(f, b"ok")
  os.close(f)
  out["tmp"] = d + " escrita ok " + str(os.path.getsize(p))
  os.remove(p)
 except Exception as e:
  out["tmp"] = "ERRO " + type(e).__name__ + ": " + str(e)[:80]
 try:
  import ssl
  out["ssl_ctx_load_cert_chain"] = "ok" if hasattr(ssl.SSLContext, "load_cert_chain") else "nao"
  out["openssl"] = ssl.OPENSSL_VERSION
 except Exception as e:
  out["ssl2"] = str(e)[:80]
 try:
  import requests
  r = requests.get("https://www1.nfe.fazenda.gov.br/NFeDistribuicaoDFe/NFeDistribuicaoDFe.asmx", timeout=15)
  out["sefaz_an_sem_cert"] = "HTTP %s" % r.status_code
 except Exception as e:
  out["sefaz_an_sem_cert"] = "ERRO " + type(e).__name__ + ": " + str(e)[:120]
 try:
  import requests
  r = requests.get("https://adn.nfse.gov.br/contribuintes/DFe/0", timeout=15)
  out["nfse_adn_sem_cert"] = "HTTP %s" % r.status_code
 except Exception as e:
  out["nfse_adn_sem_cert"] = "ERRO " + type(e).__name__ + ": " + str(e)[:120]
 import sys
 out["python"] = sys.version[:40]
 return {"ok": "S", "sonda": out}
resultado = logica(memoria)
'''

st = carregar(ESTADO)
A = Amb(); A.login()
if "certificado" not in st["maestros"]:
    st["maestros"]["certificado"] = A.criar_maestro("NexoSpend NF - Certificado e SEFAZ",
                                                     "Guarda o certificado A1 da empresa (cifrado) e busca as NF-e/NFS-e emitidas contra o CNPJ (configurado em Configuracoes > Certificado).")
    salvar(ESTADO, st)
ch = st["maestros"]["certificado"]
d, f = A.pull(ch)
assert d["TMaestro"]["Nome"].startswith("NexoSpend NF - "), d["TMaestro"]["Nome"]
fl = {"config": [{"name": "BEGIN_init", "response_model": []}, {"name": "PARSE_Sonda", "jsonata": SONDA, "response_model": {}}],
      "tree": "BEGIN_init;BEGIN_init.PARSE_Sonda;", "constants": [], "cron": []}
A.put_fluxo(ch, fl)
url = A.pull(ch)[0]["TMaestro"]["Token"]
time.sleep(2)
r = requests.post(url, json={"x": 1}, timeout=90)
print("Maestro", ch)
print(json.dumps(r.json(), ensure_ascii=False, indent=1)[:3000])
