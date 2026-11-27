import sys, json
from dm_deploy import pull, backup, put
import spend_patch
apply = "--apply" in sys.argv
d, fluxo, token = pull("8197")
base_old = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao.PARSE_Tipo_da_acao.HTTP_Registros_RC"
base_new = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
paths = fluxo["tree"].split(";")
paths = [p for p in paths if not p.startswith(base_old + ".CASE_ListarPedidos")]
paths += [base_new + ".CASE_ListarPedidos", base_new + ".CASE_ListarPedidos.PARSE_ListarPedidos"]
fluxo["tree"] = ";".join(paths)
print([p[-70:] for p in paths if "ListarPedidos" in p])
if apply:
    bk = backup("8197", d, "REV-SPEND2")
    n = put("8197", fluxo, token)
    print("DEPLOY OK b64=%d" % n)
