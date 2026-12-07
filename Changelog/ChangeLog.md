# -*- coding: utf-8 -*-
"""Reorganiza o memory.md: do registro mais antigo para o mais novo, com titulos padronizados.
- Faz backup em _revisao/backups/memory.md.bak-<ts> antes de gravar.
- Ordem: a de registro (o arquivo era "mais recente no topo", entao a ordem real e a inversa da posicao no arquivo).
  As entradas R31/R32/R33 (que estavam soltas no fim, com "##") vao para a posicao da data delas (depois do S2 de 16/10).
- O retrato de estado de 25/09 ("Estado reconstruido") vira uma secao de contexto antes do registro.
- Titulos: "### AAAA-MM-DD — ID: titulo". Datas que parecem digitadas errado ganham uma nota, sem mudar a data.
- Conteudo: nenhuma linha de texto e apagada nem reescrita (so espacos no fim de linha e linhas em branco repetidas).
Uso: python r48_memory_ordem.py [--gravar]"""
import os, re, sys, shutil, datetime, collections
D = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.abspath(os.path.join(D, "..", "maestro-desk-manager", "memory.md"))
GRAVAR = "--gravar" in sys.argv
src = open(MEM, encoding="utf-8").read().replace("\r\n", "\n")
L = src.split("\n")

i_log2 = next(i for i, l in enumerate(L) if l.startswith("# memory.md"))
i_est = next(i for i, l in enumerate(L) if l.startswith("## Estado reconstru"))
i_acoes = next(i for i, l in enumerate(L) if l.startswith("## Log de a"))
i_r31 = next(i for i, l in enumerate(L) if l.startswith("## R31 "))
i_prim = next(i for i, l in enumerate(L) if l.startswith("### "))
assert i_prim < i_log2 < i_est < i_acoes < i_r31


def blocos(linhas, marca):
    out, cur = [], None
    for l in linhas:
        if l.startswith(marca) and not l.startswith(marca + "#"):
            if cur is not None:
                out.append(cur)
            cur = [l]
        elif cur is not None:
            cur.append(l)
        else:
            assert not l.strip() or l.strip() == "---", "texto fora de entrada: %r" % l
    if cur is not None:
        out.append(cur)
    return out


def limpa(b):
    b = [l.rstrip() for l in b]
    while b and (not b[-1].strip() or b[-1].strip() == "---"):
        b.pop()
    o = []
    for l in b:
        if not l.strip() and o and not o[-1].strip():
            continue
        o.append(l)
    return o


P1 = [limpa(b) for b in blocos(L[i_prim:i_log2], "### ")]          # 03/12 ... 29/09 (mais novo primeiro)
EST = limpa(L[i_est + 1:i_acoes])                                    # retrato de estado de 25/09
P3 = [limpa(b) for b in blocos(L[i_acoes + 1:i_r31], "### ")]       # 28/09 ... 25/09
R3x = [limpa(b) for b in blocos(L[i_r31:], "## ")]                    # R31, R32, R33
assert [b[0][:6] for b in R3x] == ["## R31", "## R32", "## R33"], [b[0][:8] for b in R3x]
assert not any(l.startswith("## ") for b in P1 + P3 for l in b[1:]), "subtitulo ## dentro de entrada"


def titulo_r3x(t):
    m = re.match(r"^## (R\d+) \((\d{2})/(\d{2})/(\d{4})\) - (.*)$", t)
    return "### %s-%s-%s — %s: %s" % (m.group(4), m.group(3), m.group(2), m.group(1), m.group(5))


def titulo(t):
    if " — " not in t and " - " in t:
        t = t.replace(" - ", " — ", 1)
    return t


NOTA = {"2025-01-20": "> Nota (03/12/2026): a data do título parece digitada errado. Pela posição no arquivo, este registro foi feito entre 25/11/2026 e 02/12/2026. A data foi mantida como estava.",
        "2026-01-20": "> Nota (03/12/2026): a data do título parece digitada errado. Pela posição no arquivo, este registro foi feito entre 25/11/2026 e 02/12/2026. A data foi mantida como estava.",
        "2026-12-20": "> Nota (03/12/2026): a data do título é posterior a hoje (03/12/2026) e parece digitada errado. Pela posição no arquivo, este registro foi feito entre 25/11/2026 e 02/12/2026. A data foi mantida como estava."}


def entrada(b, t=None):
    t = t or titulo(b[0])
    corpo = b[1:]
    while corpo and not corpo[0].strip():
        corpo = corpo[1:]
    m = re.match(r"^### (\d{4}-\d{2}-\d{2})", t)
    nota = NOTA.get(m.group(1)) if m else None
    return "\n".join([t, ""] + ([nota, ""] if nota else []) + corpo)


asc1 = list(reversed(P1))
i_s2 = next(i for i, b in enumerate(asc1) if "S2:" in b[0])
seq = [entrada(b) for b in reversed(P3)]
for k, b in enumerate(asc1):
    seq.append(entrada(b))
    if k == i_s2:
        seq += [entrada(r, titulo_r3x(r[0])) for r in R3x]

EST_TXT = "\n".join(re.sub(r"^### ", "#### ", l) for l in EST)
CAB = """# MEMÓRIA DO PROJETO (maestro-desk-manager / Nexo)

> **REGRA (Ronaldo, 25/11/2026; ordem atualizada em 03/12/2026):** TODA alteracao, melhoria, correcao, teste ou documento do Nexo, do Nexo Manager ou de qualquer ambiente Desk Manager passa por esta skill e e registrada AQUI no mesmo dia: o que mudou, onde (ambiente/chave), backup, testes e pendencias. Scripts ficam em `deskskills/_revisao/rNN_*`, documentos em `deskskills/docs/`. Indice da pasta: `deskskills/README.md`.
>
> **ORDEM (desde 03/12/2026):** do registro mais antigo (no topo) para o mais novo (no fim). **Novas entradas vao no FIM do arquivo.** Titulo de cada entrada: `### AAAA-MM-DD — ID: titulo`.

---

## Contexto inicial (estado reconstruído em 2026-09-25, ao retomar)

> Retrato do projeto quando este arquivo foi criado. Arquivo de memória contínua: registro aqui o estado do projeto e cada ação realizada.

""" + EST_TXT + """

---

## Registro de mudanças (do mais antigo para o mais novo)

"""
novo = CAB + "\n\n---\n\n".join(seq) + "\n"

# conferencia: todas as linhas de conteudo continuam (fora titulos, separadores e linhas em branco)
def corpo(txt, ignorar):
    c = collections.Counter()
    for l in txt.split("\n"):
        s = l.strip()
        if not s or s == "---" or re.match(r"^#{1,4} ", s) or s.startswith("> Nota (03/12/2026)") or any(s.startswith(x) for x in ignorar):
            continue
        c[s] += 1
    return c


ign = ("> **REGRA", "> **ORDEM", ">\u00a0", "> Arquivo de memória contínua", "> for realizando", "> Retrato do projeto", ">")
a, b = corpo(src, ign), corpo(novo, ign)
assert a == b, "conteudo diferente: faltam %s / sobram %s" % (list((a - b).items())[:5], list((b - a).items())[:5])
n_ent = len(P1) + len(P3) + len(R3x)
assert novo.count("\n### ") - EST_TXT.count("\n### ") == n_ent, (novo.count("\n### "), n_ent)
print("entradas:", n_ent, "| linhas antes:", len(L), "depois:", novo.count("\n") + 1)
print("primeira:", seq[0].split("\n")[0])
print("ultima:", seq[-1].split("\n")[0])
if GRAVAR:
    bk = os.path.join(D, "backups", "memory.md.bak-" + datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    shutil.copy(MEM, bk)
    open(MEM, "w", encoding="utf-8").write(novo)
    print("gravado; backup:", bk)
else:
    open(os.path.join(D, "r48_memory_previa.md"), "w", encoding="utf-8").write(novo)
    print("previa: r48_memory_previa.md (use --gravar para aplicar)")
