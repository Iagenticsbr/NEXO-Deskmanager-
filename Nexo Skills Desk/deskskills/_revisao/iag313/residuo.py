# -*- coding: utf-8 -*-
"""IAG-313: residuo das rodadas da regressao no hmg (credencial .env.hmg.supervisor).
Procura SO o que e claramente de teste: o sufixo da rodada (ex.: E2E6B13003F), "[TESTE REG]",
"@teste.local" e os enderecos marcos.farinha+e2e.* usados pelo teste.
Sem --limpar: so lista. Com --limpar: grava backup (residuo_backup_<hora>.json) e apaga essas linhas.
uso: python residuo.py <sufixo> [<sufixo> ...] [--limpar]"""
import os, sys, re, json, time, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager"
env = dict(l.strip().split("=", 1) for l in open(os.path.join(B, ".env.hmg.supervisor"), encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
LIMPAR = "--limpar" in sys.argv
SUFS = [a for a in sys.argv[1:] if not a.startswith("--")]
assert SUFS, "informe o sufixo da rodada"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]}, json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/json"}
# so o que e DESTA regressao: sufixo das rodadas e os enderecos marcos.farinha+e2e.* (teste antigo de outras pessoas,
# como @teste.local, RFQ-TESTE..., REG-TESTE..., nao entra; --amplo so LISTA esses tambem, nunca apaga)
MARCA = re.compile("|".join(["E2E(?:O2|O3)?" + re.escape(s) for s in SUFS] + [r"marcos\.farinha\+e2e\."]))
if "--amplo" in sys.argv:
    assert not LIMPAR, "--amplo e so para listar"
    MARCA = re.compile(MARCA.pattern + r"|\[TESTE REG\]|@teste\.local")
achados, total = {}, 0
for t in (1, 6, 7, 9, 10, 11, 21, 25, 26, 12, 20):
    rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % t, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=90).json().get("root") or []
    hit = [x for x in rows if MARCA.search(json.dumps(x, ensure_ascii=False))]
    if hit:
        achados[t] = hit
        total += len(hit)
        print("T%-3d %d linha(s):" % (t, len(hit)), [(x.get("Chave"), str(x.get("Campo26"))[:40], str(x.get("Campo27"))[:28]) for x in hit][:8])
print("total:", total)
if LIMPAR and total:
    arq = os.path.join(AQUI, "residuo_backup_%s.json" % time.strftime("%Y%m%dT%H%M%S"))
    json.dump(achados, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
    print("backup:", os.path.basename(arq))
    rem = 0
    for t, hit in achados.items():
        for x in hit:
            r = requests.delete("https://api.desk.ms/TablesMaestro%d" % t, headers=H, json={"Chave": str(x["Chave"])}, timeout=60)
            rem += r.status_code == 200
    print("apagados:", rem, "de", total)
