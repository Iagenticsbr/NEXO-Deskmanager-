import sys, json, base64, time, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\nexo-regressao")
from playwright.sync_api import sync_playwright
from dm_deploy import pull
d, f, t = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
url = C["CST_MAESTRO_URL"]
import urllib.request, ssl, hmac, hashlib
ctx = ssl.create_default_context()
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())


def sign(email):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": "R", "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(C["CST_NX_SECRET"].encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def setflag(v):
    r = urllib.request.Request(FR["adm"].replace("&get=true", ""), data=json.dumps({"acao": "SalvarConfigNexo", "chave": "aprovacao_gestor", "ativo": v, "ctx": sign("ronaldo.bueno@iagentics.com.br")}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return urllib.request.urlopen(r, context=ctx, timeout=90).read()


tpl = open("live/8238_form_template_new.html", encoding="utf-8").read()
for k, v in {"__USER_NAME_HTML__": "Teste", "__USER_EMAIL_HTML__": "t@x.com", "__USER_NAME_ATTR__": "Teste", "__USER_EMAIL_ATTR__": "t@x.com", "__CLIENT_NAME_ATTR__": "Cli", "__USER_COSTCENTER_ATTR__": "CC", "__MAESTRO_URL_JSON__": json.dumps(url), "__CONTEXT_TOKEN_JSON__": '""', "__CATEGORIES_JSON__": "[]"}.items():
    tpl = tpl.replace(k, v)
o = io.open("probe_form_out.txt", "w", encoding="utf-8")
try:
    for flag in ("S", "N"):
        setflag(flag)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1200, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            pg.set_content(tpl)
            pg.wait_for_timeout(7000)
            st = pg.evaluate("(function(){var s=document.getElementById('aprovador'),b=document.getElementById('fld_aprovador');return {hidden:b.hidden,disabled:s.disabled,required:s.required,opts:[].map.call(s.options,function(x){return x.text}),tag:s.tagName,label:document.getElementById('lbl_aprovador').textContent}})()")
            o.write("flag=%s -> %s | erros=%s\n" % (flag, json.dumps(st, ensure_ascii=False), errs))
            b.close()
finally:
    setflag("N")
o.close()
