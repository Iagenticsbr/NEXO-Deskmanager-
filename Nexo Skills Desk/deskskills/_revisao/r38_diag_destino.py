# -*- coding: utf-8 -*-
"""R38 (SO LEITURA): diagnostico do destino da 1a migracao. As chaves vem por variavel de ambiente (DST_OP, DST_AMB),
nao sao gravadas em disco e nao sao impressas. Uso: python r38_diag_destino.py [prefixo1 prefixo2 ...]"""
import os, sys, json, re, requests

OP, AMB = os.environ["DST_OP"], os.environ["DST_AMB"]
r = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": OP, "Content-Type": "application/json"},
                  json={"PublicKey": AMB}, timeout=40)
print("LOGIN HTTP", r.status_code)
try:
    j = r.json()
except Exception:
    j = r.text
if isinstance(j, dict):
    print("  resposta (chaves):", {k: (("<%d chars>" % len(str(v))) if "token" in k.lower() else v) for k, v in j.items()})
    tok = j.get("access_token") or j.get("token") or ""
else:
    print("  resposta tipo", type(j).__name__, "tamanho", len(str(j)), "| parece token:", isinstance(j, str) and " " not in j and len(j) > 20)
    tok = j if isinstance(j, str) else ""
if not tok or " " in tok:
    print("  LOGIN FALHOU:", str(j)[:200]); sys.exit(0)


def chama(host, caminho, dados, **extra):
    f = {"Dados": json.dumps(dados)}; f.update(extra)
    rr = requests.post("https://%s%s" % (host, caminho), data=f, timeout=60,
                       headers={"Authorization": tok, "X-Requested-With": "XMLHttpRequest"})
    return rr.status_code, rr.text[:300]


# a API publica (api.desk.ms) diz de qual ambiente e o token
c, t = chama("api.desk.ms", "/TablesMaestro1/lista", {"Pesquisa": "", "Ativo": "1"})
print("api.desk.ms TablesMaestro1:", c, t[:160])
for pre in sys.argv[1:]:
    h = "%s.desk.ms" % pre.lower()
    c, t = chama(h, "/Maestro/lista", {"Pesquisa": "", "Ativo": "", "Ordem": []}, App="Panel", Mobile="false")
    print("\n%s /Maestro/lista: HTTP %s %s" % (h, c, t[:200]))
    try:
        js = json.loads(t)
        for x in (js.get("root") or [])[:3]:
            c2, t2 = chama(h, "/Maestro", {"Chave": str(x["Chave"])}, Origem="Construtor", App="Ticket")
            m = re.search(r"token=([a-z0-9\-]+)\.", t2)
            print("   Maestro", x["Chave"], "pertence ao ambiente:", m.group(1) if m else "?")
    except Exception as e:
        pass
    c, t = chama(h, "/TablesCMaestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
    print("%s /TablesCMaestro/lista: HTTP %s %s" % (h, c, t[:200]))
    c, t = chama(h, "/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel")
    print("%s /PerfilOperador/lista: HTTP %s %s" % (h, c, t[:200]))
