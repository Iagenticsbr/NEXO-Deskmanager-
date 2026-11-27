import json, re, urllib.request, ssl
from nx_ctx import call, sign
M = "ronaldo.bueno@iagentics.com.br"
c = sign(M, "Ronaldo Bueno")
print("salvar  :", call({"acao": "SalvarComprador", "chave_operador": "6", "nome": "Rodrigo da Costa", "email": "rodrigo.costa@iagentics.com.br",
                          "categorias": [{"categoria": "TI-HARDWARE", "padrao": True}], "times": [], "ctx": c}))
r = call({"acao": "ListarCompradoresConfig"})
print("listar  :", r.get("ok"), [(x["chave"], x["nome"], x["categorias"]) for x in json.loads(r["compradores_json"])])
src = open("live/served_8195.html", encoding="utf-8").read()
W95 = re.search(r'W95="([^"]+)"', src).group(1)
def listar(op, papel=""):
    rq = urllib.request.Request(W95, data=json.dumps({"acao": "Listar", "chaveOperador": op, "papel": papel}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    d = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=120).read().decode())
    j = json.loads(d["dados_json"])
    return "filtro=%s rfqs=%d (%s) fila_gestor_rfqs=%d rcs_sem=%d" % (j["filtro_aplicado"], len(j["rfqs"]), sorted(set(x["categoria"] for x in j["rfqs"])), len(j["fila_gestor_rfqs"]), len(j["rcs_sem_rfq"]))
print("comprador 6 :", listar("6"))
print("gestor      :", listar("6", "gestor"))
print("remover :", call({"acao": "RemoverComprador", "chave": "6", "ctx": c}))
print("pos-remover 6:", listar("6"))
