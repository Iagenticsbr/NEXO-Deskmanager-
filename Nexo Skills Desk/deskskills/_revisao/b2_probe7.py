import sys, json, re, collections, traceback
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

tok = login()
def rows(tid, q=""):
    out = api_post(tok, "/TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"}, extra={"Origem":"Construtor","App":"Ticket"}, host="https://api.desk.ms")
    try:
        return json.loads(out).get("root") or []
    except Exception:
        print("RAW:", out[:200]); return []

try:
    r7 = rows(7)
    print("Total propostas (Table7):", len(r7))
    if r7:
        p = r7[0]
        print("SAMPLE proposta nonempty fields:", {k:v for k,v in p.items() if (k.startswith("Campo") or k=="Chave") and v})
    link = collections.Counter(str(p.get("Campo26","")) for p in r7)
    print("Propostas por Campo26 (top 8):", link.most_common(8))
    r26 = rows(26)
    line_codes = set(str(x.get("Campo27","")) for x in r26)
    prefix_only = [c for c in link if c and c not in line_codes]
    print("Proposta Campo26 que NAO sao linha-NN:", prefix_only[:10])
    has45 = [str(p.get("Chave")) for p in r7 if str(p.get("Campo45","")).strip()]
    print("Propostas com Campo45:", len(has45))
    for p in r7:
        if str(p.get("Campo45","")).strip():
            print("  Campo45 sample:", str(p.get("Campo45"))[:300]); break
    # proposals for the multi-line package
    pk = "RFQ-4B92BC3119774040"
    pr = [p for p in r7 if str(p.get("Campo26","")).startswith(pk)]
    print("\nPropostas do pacote multi-linha %s:" % pk, len(pr))
    for p in pr:
        print("  Campo26=%s forn=%s preco34=%s prazo29=%s cond30=%s st33=%s" % (p.get("Campo26"), p.get("Campo28"), p.get("Campo34"), p.get("Campo29"), p.get("Campo30"), p.get("Campo33")))
    # convites for the package
    cv = [c for c in rows(6, pk) if str(c.get("Campo26","")).startswith(pk)]
    print("Convites do pacote:", [(c.get("Chave"), c.get("Campo26"), c.get("Campo31")) for c in cv])
except Exception:
    traceback.print_exc()
