"""Verificacao ao vivo: acao Historicos no 8704 real (master ok, nao-master negado) e 8195 sem historico."""
import sys, re, json, time, hmac, hashlib, base64, urllib.request
import dm_deploy as dd
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()


def sign(email):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": "X", "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


page = open("live/8704_page_0810.html", encoding="utf-8").read()
URL = re.search(r'var URL_T="([^"]+)"', page).group(1)


def call(email, dias):
    r = urllib.request.Request(URL, data=json.dumps({"acao": "Historicos", "dias": dias, "ctx": sign(email)}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(r, timeout=120).read())


r = call("sem.perfil.teste@example.com", 0)
print("nao-master:", r.get("ok"), r.get("erro"))
assert r.get("ok") == "N"
r = call(ME, 90)
j = json.loads(r["dados_json"])
print("master ao vivo: ok=%s rfqs=%d rcs=%d ocs=%d" % (r["ok"], len(j["rfqs"]), len(j["rcs"]), len(j["spend"]["ocs"])))
d8, f8, _ = dd.pull("8704")
h = {b["name"]: b for b in f8["config"]}["PARSE_Page_Html"]["jsonata"]
print("8704 publicado tem abas:", all(x in h for x in ("t_hrfq", "t_hrc", "t_hsp")))
d9, f9, _ = dd.pull("8195")
h9 = {b["name"]: b for b in f9["config"]}["PARSE_Page_Html"]["jsonata"]
print("8195 sem historico:", not any(x in h9 for x in ("sec_hist", "renderHistFechadas", "lista_hist")), "| lista de RFQs ainda presente:", "lista_rfqs" in h9)
