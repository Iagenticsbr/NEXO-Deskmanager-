"""IAG-33: testa o backend de rascunho (Table 20) ao vivo com context_token forjado.
Salva, lista, retoma, exclui -- e confirma que so o proprio usuario ve."""
import sys, json, io, time, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, ssl
from dm_deploy import pull

d, f, t = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
URL = C["CST_MAESTRO_URL"]
SS = C["CST_SESSION_SECRET"]
TTL = int(C.get("CST_SESSION_TTL", "1800") or "1800")
ctx = ssl.create_default_context()


def b64u(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def ctok(uid):
    pl = {"u": str(uid), "c": "", "exp": int(time.time()) + TTL, "n": "t" + str(time.time())}
    part = b64u(json.dumps(pl, separators=(",", ":")).encode())
    return part + "." + b64u(hmac.new(SS.encode(), part.encode("ascii"), hashlib.sha256).digest())


def call(p):
    r = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(urllib.request.urlopen(r, context=ctx, timeout=120).read().decode("utf-8", "replace"))
    except Exception as e:
        return {"_erro": str(e)}


o = io.open("iag33_be_out.txt", "w", encoding="utf-8")
res = {}
UID = "999001"  # uid de teste
tok = ctok(UID)
payload = {"itens": [{"item": "[TESTE REG] Cadeira ergonomica", "quantidade": "1", "unidade": "UN"}], "urgencia": "media", "centro_custo": "ADM-200"}
sv = call({"case": "salvar_rascunho", "context_token": tok, "payload": payload, "label": "[TESTE REG] rascunho"})
o.write("salvar -> %s\n" % json.dumps(sv, ensure_ascii=False)[:300])
res["salvou"] = sv.get("ok") is True
chave = sv.get("chave_rascunho")
time.sleep(2)
ls = call({"case": "listar_rascunhos", "context_token": tok})
o.write("\nlistar -> %s\n" % json.dumps(ls, ensure_ascii=False)[:500])
rasc = ls.get("rascunhos", []) if ls.get("ok") else []
res["listou"] = any(str(r.get("chave")) == str(chave) for r in rasc)
rt = call({"case": "retomar_rascunho", "context_token": tok, "chave_rascunho": chave})
o.write("\nretomar -> %s\n" % json.dumps(rt, ensure_ascii=False)[:400])
res["retomou"] = rt.get("ok") is True and (rt.get("payload", {}) or {}).get("centro_custo") == "ADM-200"
# outro usuario nao ve/retoma
rt_outro = call({"case": "retomar_rascunho", "context_token": ctok("999002"), "chave_rascunho": chave})
res["isolamento"] = rt_outro.get("ok") is not True
o.write("\nretomar outro uid -> %s\n" % json.dumps(rt_outro, ensure_ascii=False)[:200])
dl = call({"case": "excluir_rascunho", "context_token": tok, "chave_rascunho": chave})
o.write("\nexcluir -> %s\n" % json.dumps(dl, ensure_ascii=False)[:200])
res["excluiu"] = dl.get("ok") is True
time.sleep(2)
ls2 = call({"case": "listar_rascunhos", "context_token": tok})
rasc2 = ls2.get("rascunhos", []) if ls2.get("ok") else []
res["sumiu_apos_excluir"] = not any(str(r.get("chave")) == str(chave) for r in rasc2)
o.write("\n== RESULTADO ==\n")
todos = all(res.values())
for k, v in res.items():
    o.write("  %s: %s\n" % (k, v))
o.write("TODOS: %s\n" % todos)
o.close()
print("DONE todos=%s" % todos)
