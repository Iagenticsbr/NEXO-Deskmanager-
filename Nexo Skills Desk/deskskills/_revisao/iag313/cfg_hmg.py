# -*- coding: utf-8 -*-
"""IAG-313, so leitura: o que o hmg tem configurado de ERP e e-mail, pela mesma acao que a tela
Configuracoes RFQ usa (8531 Listar). Mostra so o host do ERP e se ha autorizacao (sim/nao). Nunca imprime segredo."""
import os, re, json, glob, base64, hmac, hashlib, time, urllib.parse, requests
DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
PAGE = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\rfq-pdf\live2\8531\PARSE_Page_Html.txt"
bk = sorted(glob.glob(os.path.join(DESK, "backups_desk", "iagenticshmg-*")))[-1]
CST = {c["key"]: c["value"] for c in json.loads(json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]["Fluxo"])["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
EMAIL, NOME = "marcos.farinha@iagenticsbr.com", "Marcos Farinha"
part = base64.urlsafe_b64encode(json.dumps({"e": EMAIL, "n": NOME, "x": int(time.time()) + 900}, separators=(",", ":")).encode()).decode().rstrip("=")
sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
html = open(PAGE, encoding="utf-8").read()
w95 = re.search(r"W95\s*=\s*['\"]([^'\"]+)['\"]", html).group(1)
assert "iagenticshmg" in w95 or "lambda-url" in w95
r = requests.post(w95.replace("&get=true", ""), json={"acao": "Listar", "ctx": part + "." + sig}, timeout=120).json()
print("ok:", r.get("ok"), "| chaves:", sorted(r.keys())[:20])
D = {}
for k in ("dados_json", "rfqs_json", "lista_json"):
    if r.get(k):
        try:
            D = json.loads(r[k]); break
        except Exception:
            pass
if not D:
    D = r
c = D.get("config") or {}
erp = str(c.get("erp_endpoint") or "").strip()
print("config campos:", sorted(c.keys()))
print("email_envio (Id_uso):", repr(c.get("email_envio")))
print("contas_email:", D.get("contas_email"))
print("ERP endpoint:", ("host=" + urllib.parse.urlparse(erp).netloc) if erp else "VAZIO (OC fica 'Aguardando integracao ERP')")
print("ERP authorization:", "preenchida" if str(c.get("erp_auth") or "").strip() else "vazia")
for k in ("acompanhar_oc_endpoint", "masterdata_endpoint"):
    v = str(c.get(k) or "").strip()
    if k in c:
        print(k + ":", ("host=" + urllib.parse.urlparse(v).netloc) if v else "VAZIO")
print("min_cotacoes:", c.get("min_cotacoes"), "| prazo_resposta:", c.get("prazo_resposta"))
