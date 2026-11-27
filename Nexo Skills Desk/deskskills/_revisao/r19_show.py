# -*- coding: utf-8 -*-
"""R19 (leitura local): imprime os trechos de upload/modelo de cada Maestro puxado em r19_live."""
import os, re, json, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")
ALVO = {
    "8784": ["PARSE_Page_Html", "PARSE_ImportarFornecedores", "PARSE_ImportarCentrosCusto"],
    "8276": ["PARSE_Page_Html", "PARSE_MasterData"],
    "8653": ["PARSE_Router"],
    "8195": ["PARSE_Page_Html"],
    "8474": ["PARSE_Page_Html", "PARSE_Portal"],
    "8731": ["PARSE_Page_Html"],
}
PAT = re.compile(r"type=['\"]?file|readAsText|readAsArrayBuffer|Baixar modelo|modelo[-_ ]?[a-z]*\.(csv|xlsx)|download=|Importar[A-Z][A-Za-z]*|xlsx\.", re.I)
only = sys.argv[1] if len(sys.argv) > 1 else None
for k, blocos in ALVO.items():
    if only and k != only:
        continue
    d = json.load(open(os.path.join(D, k + ".json"), encoding="utf-8"))
    f = json.loads(d["TMaestro"]["Fluxo"])
    bs = {b["name"]: b for b in f["config"]}
    for n in blocos:
        if n not in bs:
            print("##", k, n, "NAO EXISTE"); continue
        t = bs[n].get("jsonata") or ""
        print("\n########", k, n, len(t))
        last = -10**9
        for m in PAT.finditer(t):
            if m.start() - last < 700:
                continue
            last = m.start()
            print("---@%d [%s]" % (m.start(), m.group(0)))
            print(t[max(0, m.start() - 500): m.start() + 900])
