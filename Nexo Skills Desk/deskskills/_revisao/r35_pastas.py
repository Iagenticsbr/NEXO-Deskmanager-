# -*- coding: utf-8 -*-
"""R35: organiza os Maestros do ambiente em pastas (recurso novo do Desk: Maestro/listapastas, PUT/DELETE Maestro/pasta,
PUT Maestro/mover). So mexe em metadado de pasta: nao altera fluxo, token nem constantes. Reversivel (mover para 0).
Uso: python r35_pastas.py <amb> [--apply] [--so piloto|tudo] [--desfazer]
Sem --apply so mostra o plano. Antes de mover grava o estado (CodDir/Token/Versao de cada Maestro) em backups/R35-PASTAS-*."""
import sys, os, json, datetime, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

args = sys.argv[1:]
NOME_AMB = args[0] if args and not args[0].startswith("--") else "iagentics"
APPLY = "--apply" in args
DESFAZER = "--desfazer" in args
SO = args[args.index("--so") + 1] if "--so" in args else "tudo"
A = amb(NOME_AMB)

PLANO = [  # (pasta, criterio por nome)
    ("Nexo Compras", lambda n: n in {"Alçada de Requisições Agent", "RFQ Agent", "Spend Analysis Agent", "NEXO", "Configurações RC",
                                     "Formulario_Compras_Abertura_RC"} or n.startswith("RFQ - ") or
     (n.startswith("Nexo - ") and n not in {"Nexo - Agente de Gestao", "Nexo - Agente de Correcao"})),
    ("Nexo Manager", lambda n: n in {"Nexo Manager", "Nexo - Agente de Gestao", "Nexo - Agente de Correcao", "Nexo Manager - Suporte"}),
    ("NexoSpend NF", lambda n: n.startswith("NexoSpend NF")),
    ("DeskMail", lambda n: n.startswith("DeskMail")),
    ("GA - Gestão de Ativos", lambda n: n.startswith("GA ")),
    ("VOT - Nexo Gestão de Ativos", lambda n: n.startswith("VOT")),
    ("Ferramentas", lambda n: n in {"Calculadora Maestro e IA"}),
]
PILOTO = ("Ferramentas", ["8969"])


def req(metodo, caminho, dados):
    c, t = A.raw(metodo, caminho, {"Dados": json.dumps(dados, ensure_ascii=False), "App": "Panel"})
    try:
        j = json.loads(t)
    except Exception:
        j = {"_bruto": t[:300]}
    if c != 200 or (isinstance(j, dict) and j.get("erro")):
        raise RuntimeError("%s %s -> HTTP %s %s" % (metodo, caminho, c, str(j)[:300]))
    return j


def pastas():
    return req("POST", "/Maestro/listapastas", {"Arvore": "true"}).get("root") or []


def todos_maestros():
    v = {}
    ords = ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
            [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}])
    total = None
    for termo in ["", "Nexo", "NexoSpend", "Agente", "Manager", "GA", "VOT", "DeskMail", "RFQ", "RC", "Spend", "Calculadora", "a", "e", "o", "i"]:
        for o in (ords if termo == "" else ords[1:3]):
            r = A.post("/Maestro/lista", {"Pesquisa": termo, "Ativo": "", "Ordem": o}, App="Panel", Mobile="false")
            if termo == "" and total is None:
                total = r.get("total")
            for x in r.get("root") or []:
                v[str(x.get("Chave"))] = x
    return v, total


def detalhe(k):
    tm = (A.post("/Maestro", {"Chave": str(k)}, Origem="Construtor", App="Ticket").get("TMaestro") or {})
    return {"Token": tm.get("Token"), "TokenGet": tm.get("TokenGet"), "Versao": tm.get("Versao"), "Ativo": tm.get("Ativo"),
            "fluxo_len": len(tm.get("Fluxo") or "")}


ms, total = todos_maestros()
print("Maestros:", len(ms), "de", total, "| pastas existentes:", [(p.get("Chave"), p.get("Nome"), p.get("PastaPai")) for p in pastas()])

alvo = {}
for k, x in ms.items():
    for pasta, crit in PLANO:
        if crit(x.get("Nome") or ""):
            alvo.setdefault(pasta, []).append(k)
            break
sem = [(k, ms[k].get("Nome")) for k in ms if not any(k in v for v in alvo.values())]
if SO == "piloto":
    alvo = {PILOTO[0]: PILOTO[1]}
for p, ks in alvo.items():
    print("PLANO %-30s %2d -> %s" % (p, len(ks), ", ".join(sorted(ks, key=int))))
print("Ficam na raiz:", sem)

if DESFAZER:
    if not APPLY:
        print("(dry-run) desfazer: moveria todos para a raiz e excluiria as pastas do plano"); sys.exit(0)
    ks = [k for k in ms if str(ms[k].get("CodDir") or 0) != "0"]
    if ks:
        req("PUT", "/Maestro/mover", {"Chaves": [int(k) for k in ks], "TipoItem": "M", "Destino": 0})
    for p in pastas():
        if p.get("Nome") in {x for x, _ in PLANO}:
            req("DELETE", "/Maestro/pasta", {"Chave": p.get("Chave")})
    print("desfeito:", len(ks), "Maestros na raiz"); sys.exit(0)

if not APPLY:
    print("(dry-run) nada gravado. Use --apply."); sys.exit(0)

# estado antes
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bk = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups", "R35-PASTAS-%s-%s" % (A.prefixo, ts))
os.makedirs(bk, exist_ok=True)
envolvidos = sorted({k for ks in alvo.values() for k in ks}, key=int)
antes = {k: dict(detalhe(k), CodDir=ms[k].get("CodDir"), Nome=ms[k].get("Nome")) for k in envolvidos}
json.dump({"antes": antes, "pastas": pastas(), "plano": alvo}, open(os.path.join(bk, "estado_antes.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("estado salvo em", bk)

existentes = {p.get("Nome"): p.get("Chave") for p in pastas() if not p.get("PastaPai")}
for pasta, ks in alvo.items():
    if pasta not in existentes:
        req("PUT", "/Maestro/pasta", {"Nome": pasta, "PastaPai": 0})
        time.sleep(1)
        existentes = {p.get("Nome"): p.get("Chave") for p in pastas() if not p.get("PastaPai")}
        assert pasta in existentes, "pasta nao apareceu: %s (vi %s)" % (pasta, list(existentes))
        print("pasta criada:", pasta, "->", existentes[pasta])
    req("PUT", "/Maestro/mover", {"Chaves": [int(k) for k in ks], "TipoItem": "M", "Destino": int(existentes[pasta])})
    print("movidos para", pasta, ":", len(ks))

# conferencia
time.sleep(2)
ms2, total2 = todos_maestros()
falhas = []
if total2 != total:
    falhas.append("total da lista mudou: %s -> %s" % (total, total2))
for pasta, ks in alvo.items():
    cod = existentes[pasta]
    dentro = {str(x.get("Chave")) for x in (req("POST", "/Maestro/listapastas", {"CodDir": int(cod)}).get("root") or []) if "Chave" in x}
    for k in ks:
        if k not in ms2:
            falhas.append("%s sumiu da /Maestro/lista sem filtro" % k)
        elif str(ms2[k].get("CodDir")) != str(cod):
            falhas.append("%s CodDir=%s (esperado %s)" % (k, ms2[k].get("CodDir"), cod))
        d = detalhe(k)
        for c in ("Token", "TokenGet", "Versao", "Ativo", "fluxo_len"):
            if d[c] != antes[k][c]:
                falhas.append("%s %s mudou: %r -> %r" % (k, c, antes[k][c], d[c]))
json.dump({"falhas": falhas, "pastas": pastas()}, open(os.path.join(bk, "conferencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CONFERENCIA:", "OK" if not falhas else falhas)
