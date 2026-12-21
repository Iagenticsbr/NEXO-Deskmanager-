# -*- coding: utf-8 -*-
"""IAG-313: limpeza dos dados da regressão manual no hmg (credencial .env.hmg.supervisor).
Só pega o que é claramente desta regressão: o código "70A7F6F1EAF740E3", o rótulo "[TESTE REG] IAG313"
e os e-mails marcos.farinha+forn.* . Tables do Nexo + Clientes/Usuarios dos fornecedores de teste.
Sem --limpar: só lista. Com --limpar: grava backup (limpeza_backup_<hora>.json) e apaga."""
import os, re, sys, json, time, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg.supervisor"
env = dict(l.strip().split("=", 1) for l in open(B, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
LIMPAR = "--limpar" in sys.argv
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                    json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/json"}
MARCA = re.compile(r"70A7F6F1EAF740E3|\[TESTE REG\] IAG313|marcos\.farinha\+forn\.")
achados, total = {}, 0
for t in (1, 2, 6, 7, 9, 10, 11, 12, 20, 21, 22, 23, 25, 26):
    try:
        rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % t, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=120).json().get("root") or []
    except Exception as e:
        print("T%d erro leitura: %s" % (t, str(e)[:60]))
        continue
    hit = [x for x in rows if MARCA.search(json.dumps(x, ensure_ascii=False))]
    if hit:
        achados["T%d" % t] = hit
        total += len(hit)
        print("T%-3d %d linha(s):" % (t, len(hit)), [(x.get("Chave"), str(x.get("Campo26"))[:38]) for x in hit][:5])
ext = {}
for path, col in (("Clientes", {"Chave": "on", "NomeFantasia": "on", "RazaoSocial": "on", "Email": "on"}),
                  ("Usuarios", {"Chave": "on", "Nome": "on", "Email": "on", "Cliente": "on"})):
    vistos = {}
    for q in ("IAG313", "marcos.farinha+forn"):
        try:
            r = requests.post("https://api.desk.ms/%s/lista" % path, headers=H, json={"Pesquisa": q, "Ativo": "", "Colunas": col, "Ordem": []}, timeout=90).json()
        except Exception:
            r = {}
        for x in (r.get("root") or []):
            if MARCA.search(json.dumps(x, ensure_ascii=False)):
                vistos[str(x.get("Chave"))] = x
    if vistos:
        ext[path] = list(vistos.values())
        print("%s %d:" % (path, len(vistos)), [(x.get("Chave"), x.get("NomeFantasia") or x.get("Nome"), x.get("Email")) for x in vistos.values()])
print("total tables:", total, "| clientes/usuarios:", sum(len(v) for v in ext.values()))
if LIMPAR:
    arq = os.path.join(AQUI, "limpeza_backup_%s.json" % time.strftime("%Y%m%dT%H%M%S"))
    json.dump({"tables": achados, "externos": ext}, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
    print("backup:", os.path.basename(arq))
    ok = err = 0
    for t, hit in achados.items():
        for x in hit:
            r = requests.delete("https://api.desk.ms/TablesMaestro%s" % t[1:], headers=H, json={"Chave": str(x["Chave"])}, timeout=60)
            ok += r.status_code == 200
            err += r.status_code != 200
    for path in ("Usuarios", "Clientes"):
        for x in ext.get(path, []):
            r = requests.delete("https://api.desk.ms/%s" % path, headers=H, json={"Chave": str(x["Chave"])}, timeout=60)
            ok += r.status_code == 200
            err += r.status_code != 200
            if r.status_code != 200:
                print("  %s %s nao apagado: %s %s" % (path, x.get("Chave"), r.status_code, r.text[:100]))
    print("apagados:", ok, "| falhas:", err)
