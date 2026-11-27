# -*- coding: utf-8 -*-
"""R15 (leitura): o que cada tela/Maestro responde para o Rodrigo (master/gestor/comprador/superaprovador na Table 21) vs Ronaldo (constante)."""
import sys, re, json, base64, time, hmac, hashlib, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET = C["CST_NX_SECRET"]
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
sslc = ssl.create_default_context()


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def call(url, acao, email, nome, extra=None):
    p = {"acao": acao, "ctx": sign(email, nome), "op": "6"}
    p.update(extra or {})
    r = urllib.request.urlopen(urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST"), context=sslc, timeout=120)
    return json.loads(r.read().decode())


USERS = [("Ronaldo (constante+tabela)", "ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno"), ("Rodrigo (so tabela)", "rodrigo.costa@iagentics.com.br", "Rodrigo da Costa")]
for rot, em, nm in USERS:
    print("\n=====", rot)
    for tela, acao, extra in (("torre", "Dashboards", {"dias": 90}), ("torre", "Historicos", {"dias": 90}), ("torre", "Resumo", {}), ("adm", "ListarPerfis", {}), ("adm", "HomePerfil", {}), ("rfq", "Listar", {})):
        try:
            r = call(FR[tela], acao, em, nm, extra)
        except Exception as e:
            print("  %-6s %-14s ERRO %s" % (tela, acao, str(e)[:60])); continue
        info = {k: (len(v) if isinstance(v, (str, list, dict)) else v) for k, v in r.items() if k in ("ok", "erro", "dados_json", "perfis_json", "home_json", "rfqs", "filtro_aplicado", "rc", "usuario")}
        extra_ = ""
        if acao == "Listar" and r.get("ok") == "S":
            dj = json.loads(r.get("dados_json") or "{}")
            extra_ = " | rfqs=%d filtro_aplicado=%s" % (len(dj.get("rfqs", [])), dj.get("filtro_aplicado"))
        print("  %-6s %-14s ok=%s erro=%s%s" % (tela, acao, r.get("ok"), (r.get("erro") or "")[:70], extra_))
