import sys, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

OLD = 'out["frames"] = dict((k, v) for k, v in frames.items() if exige.get(k) in perfis)'
NEW = 'out["frames"] = dict((k, v) for k, v in frames.items() if (exige.get(k) in perfis) or (k == "destravar" and "master" in perfis))'

def done(fluxo):
    return NEW in next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")["jsonata"]

for c in range(1, 13):
    d, fluxo, tok = dd.pull("8238")
    mb = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")
    if NEW in mb["jsonata"]:
        print("master-destravar persisted (cycle %d)" % c); break
    assert OLD in mb["jsonata"], "ancora frames nao encontrada"
    mb["jsonata"] = mb["jsonata"].replace(OLD, NEW, 1)
    dd.put("8238", fluxo, tok)
    time.sleep(5)
else:
    print("FALHOU"); sys.exit(1)
