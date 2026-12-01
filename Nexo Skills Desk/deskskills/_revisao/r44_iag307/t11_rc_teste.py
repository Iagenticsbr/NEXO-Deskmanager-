# -*- coding: utf-8 -*-
"""Passo 1 do RFQ de teste: abre uma RC [TESTE] em nome de um operador pelo formulario real do Nexo.
Pede a casca como o Space faz (operador_cod), pega o context_token e a maestro_url do formulario e envia case=submit_rc.
Uso: python t11_rc_teste.py [operador_cod] [email]   (padrao: 12 = gustavo)"""
import base64, json, re, sys, time, uuid
import requests
from _nx import Nexo

op = sys.argv[1] if len(sys.argv) > 1 else "12"
em = (sys.argv[2] if len(sys.argv) > 2 else "gustavo.mattioli@iagenticsbr.com").lower()
N = Nexo("hmg")
d, fl = N.A.pull("8533")
url = str(d["TMaestro"]["Token"]).replace("&get=true", "")
cst = {c["key"]: c["value"] for c in fl["constants"]}
cats = json.loads(base64.b64decode(cst["CST_AUTOCAT_MAP_B64"]).decode())
r = requests.post(url, json={"operador_cod": op}, timeout=170)
t = r.text.strip()
if t.startswith("{"):
    jj = json.loads(t)
    t = base64.b64decode(jj.get("base64") or jj.get("BASE64") or jj.get("form_base64") or "").decode("utf-8", "replace")
mb = re.search(r'data-b64="([A-Za-z0-9+/=]{200,})"', t)
assert mb, "formulario (data-b64) nao encontrado na casca"
form = base64.b64decode(mb.group(1)).decode("utf-8", "replace")
m = re.search(r'"([A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})"', form)
assert m, "context_token nao encontrado no formulario"
ctok = m.group(1)
part = ctok.split(".")[0]
u = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode())
email_form = re.search(r'value="([^"@]+@[^"]+)"', form)
print("formulario para usuario", u.get("u"), "| email no form:", email_form.group(1) if email_form else "?")
murl = str(json.loads(re.search(r'(?:MAESTRO_URL|maestroUrl|MAESTRO)\s*=\s*("https://[^"]+")', form).group(1))) if re.search(r'(?:MAESTRO_URL|maestroUrl|MAESTRO)\s*=\s*("https://[^"]+")', form) else url
cat = next((c for c in cats if str(c.get("label", "")).endswith("Material - Ativo")), None)
assert cat, "tipo 'Material - Ativo' nao encontrado"
print("categoria:", cat.get("id"), cat.get("label"), "| tipos disponiveis:", [c.get("label") for c in cats][:15])
la = requests.post(murl, json={"case": "listar_aprovadores", "context_token": ctok}, timeout=120).json()
print("aprovadores:", la)
aprov = ""
if la.get("obrigatorio"):
    aprov = next((a for a in la.get("aprovadores", []) if str(a).strip().lower() not in (em, "gustavo mattioli")), "")
idem = "TESTE307-" + uuid.uuid4().hex[:20].upper()
need = time.strftime("%d/%m/%Y", time.localtime(time.time() + 20 * 86400))
payload = {"autocategoria": str(cat.get("id")), "idempotency_key": idem, "urgencia": "media", "data_necessidade": need,
           "centro_custo": "TI - Teste", "justificativa": "[TESTE] RC para testar o parecer tecnico do requisitante (IAG-307).",
           "observacoes": "[TESTE] Pode ser apagada.", "aprovador": aprov, "forcar_duplicata": "S",
           "itens": [{"item": "(TESTE) Monitor 27 polegadas para parecer tecnico", "quantidade": "1", "valor_estimado": "0.01", "unidade": "UN"}]}
rs = requests.post(murl, json={"case": "submit_rc", "context_token": ctok, "payload": payload}, timeout=170)
print("submit_rc:", rs.status_code, rs.text[:600])
