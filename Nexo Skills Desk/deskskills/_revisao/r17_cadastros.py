# -*- coding: utf-8 -*-
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
c = {x["name"]: x for x in f["config"]}["PARSE_Provisionar_Fornecedor"]["jsonata"]
print("===== Provisionar: criacao de cliente/fornecedor =====")
L = c.split("\n")
for i, ln in enumerate(L):
    if re.search(r"TCliente|Fornecedor\"|\"Fantasia|requests\.put\(.*[Cc]lient|clientes_url|achou_cli|def _chave_de|hard_fail\s*=|Observacoes|\"Juridico\"", ln):
        print("%4d %s" % (i, ln.rstrip()[:230]))
d2, f2, _ = dd.pull("8238")
pa = {x["name"]: x for x in f2["config"]}["PARSE_App"]["jsonata"]
i = pa.index("def process_supplier")
print("\n===== 8238 process_supplier =====")
print(pa[i:i + 5200])
d3, f3, _ = dd.pull("8195")
h = {x["name"]: x for x in f3["config"]}["PARSE_Page_Html"]["jsonata"]
j = h.find("m_email")
print("\n===== 8195 front: convite manual (trecho) =====")
print(h[max(0, j - 1500):j + 1300])
