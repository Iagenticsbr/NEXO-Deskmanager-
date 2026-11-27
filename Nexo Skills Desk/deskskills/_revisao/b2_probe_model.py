import sys, json, re, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

tok = login()
def rows(tid, q=""):
    out = api_post(tok, "/TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"}, extra={"Origem":"Construtor","App":"Ticket"}, host="https://api.desk.ms")
    return json.loads(out).get("root") or []

r26 = rows(26)
# group RFQ lines by package prefix
pac = collections.defaultdict(list)
for x in r26:
    cod = str(x.get("Campo27",""))
    m = re.match(r"^(RFQ-.+)-(\d{2})$", cod)
    prefix = m.group(1) if m else cod
    pac[prefix].append(cod)
multi = {k:v for k,v in pac.items() if len(v) > 1}
print("Total RFQ lines (Table26):", len(r26))
print("Distinct packages:", len(pac))
print("Multi-line packages:", len(multi))
for k,v in list(multi.items())[:5]:
    print("  ", k, "->", sorted(v))
# sample one line
if r26:
    s = r26[0]
    print("SAMPLE RFQ line fields:", {k:v for k,v in s.items() if k.startswith("Campo") and v})
# proposals
r7 = rows(7)
print("\nTotal propostas (Table7):", len(r7))
if r7:
    p = r7[0]
    print("SAMPLE proposta fields:", {k:v for k,v in p.items() if (k.startswith("Campo") or k=="Chave") and v})
# how proposals link: Campo26 (RFQ code), Campo27 (chave convite), Campo28 (fornecedor nome)
link = collections.Counter(str(p.get("Campo26","")) for p in r7)
print("\nPropostas por Campo26 (top 8):", link.most_common(8))
# does any proposal Campo26 equal a package prefix (not a -NN line)?
line_codes = set(str(x.get("Campo27","")) for x in r26)
prefix_only = [c for c in link if c and c not in line_codes]
print("Proposta Campo26 que NAO sao linha-NN (talvez pacote):", prefix_only[:10])
# check Campo45 (campos_extras / item json) presence
has45 = [str(p.get("Chave")) for p in r7 if str(p.get("Campo45","")).strip()]
print("\nPropostas com Campo45 preenchido (item JSON?):", len(has45))
for p in r7:
    if str(p.get("Campo45","")).strip():
        print("  Campo45 sample:", str(p.get("Campo45"))[:300]); break
