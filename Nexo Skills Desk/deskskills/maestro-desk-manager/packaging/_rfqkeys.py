import json, glob, re
f = json.loads(json.load(open(sorted(glob.glob("backups/fase-proxima-*/maestro-8495.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
out = []
for nome in ["PARSE_Mapa", "PARSE_FUP", "PARSE_AprovarCotacao", "PARSE_EmpacotarOC",
             "PARSE_EnviarERP", "PARSE_EnviarNegociacao", "PARSE_FUPAuto", "PARSE_AcompanharOC",
             "PARSE_EnviarPdfOC", "PARSE_SalvarTemplate"]:
    b = next(x for x in f["config"] if x["name"] == nome)
    src = b["jsonata"]
    # todas as leituras de chaves relacionadas a rfq no BEGIN_init
    hits = re.findall(r'\.get\(\s*["\'](chaveRFQ|chave_rfq|rfq|chaveFornecedorRFQ|chaveProposta|chaveOC)["\']', src)
    # a variavel b = memoria.get('BEGIN_init')
    bvar = "b = memoria" in src or 'b = memoria' in src
    out.append("%s -> BEGIN_init keys: %s" % (nome, sorted(set(hits))))
open("_rfqkeys.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
