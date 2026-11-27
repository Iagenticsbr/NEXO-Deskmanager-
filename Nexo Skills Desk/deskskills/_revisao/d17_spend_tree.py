import sys, json
from dm_deploy import pull, backup, put
apply = "--apply" in sys.argv
d, fluxo, token = pull("8197")
seg = ".PARSE_Tipo_da_acao"
antes = fluxo["tree"].split(";")
depois = [p for p in antes if seg not in p]
print("removidos (inoperantes - Tipo_da_acao falha com HTTP 500 em qualquer acao):", len(antes) - len(depois))
fluxo["tree"] = ";".join(depois)
if apply:
    bk = backup("8197", d, "REV-SPEND3")
    n = put("8197", fluxo, token)
    print("DEPLOY OK b64=%d" % n)
