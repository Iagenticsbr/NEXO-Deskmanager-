# -*- coding: utf-8 -*-
"""So leitura: chama a acao Dossie do 8531 (a mesma que a tela usa) para uma RFQ e mostra o que vem
(chaves, propostas, oc, rodadas, selecao). Grava _dossie_<rfq>.json. Nunca imprime segredo."""
import os, re, sys, json, glob, base64, hmac, hashlib, time, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
bk = sorted(glob.glob(os.path.join(DESK, "backups_desk", "iagenticshmg-*")))[-1]
CST = {c["key"]: c["value"] for c in json.loads(json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]["Fluxo"])["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
EMAIL, NOME = "marcos.farinha@iagenticsbr.com", "Marcos Farinha"
part = base64.urlsafe_b64encode(json.dumps({"e": EMAIL, "n": NOME, "x": int(time.time()) + 900}, separators=(",", ":")).encode()).decode().rstrip("=")
sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
html = open(os.path.join(AQUI, "live_iag313", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read()
w95 = re.search(r"W95\s*=\s*['\"]([^'\"]+)['\"]", html).group(1)
rfq = sys.argv[1]
r = requests.post(w95.replace("&get=true", ""), json={"acao": "Dossie", "chaveRFQ": rfq, "ctx": part + "." + sig}, timeout=120).json()
D = json.loads(r.get("dossie_json") or "{}")
json.dump(D, open(os.path.join(AQUI, "_dossie_%s.json" % rfq), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok:", r.get("ok"), "| chaves:", sorted(D.keys()))
print("rodada:", D.get("rodada"), "| vigente:", D.get("rodada_vigente"))
for p in D.get("propostas") or []:
    print("proposta:", {k: p.get(k) for k in ("fornecedor", "preco", "valor_negociado", "status", "motivo_aprovacao")})
print("oc:", json.dumps(D.get("oc"), ensure_ascii=False)[:400])
for k in ("selecao", "sel", "vencedores", "aprovacao_selecao"):
    if k in D:
        print(k + ":", json.dumps(D[k], ensure_ascii=False)[:500])
for rd in D.get("rodadas") or []:
    print("rodada:", json.dumps(rd, ensure_ascii=False)[:300])
