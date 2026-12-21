# -*- coding: utf-8 -*-
"""Clona raso, grava changelog/memoria/scripts/exemplos da entrega de 02/12 (IAG-318 + funil IAG-316) e sobe.
Atualiza tambem a copia local da pasta. Log em _repo.txt."""
import os, shutil, subprocess, glob

AQUI = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(AQUI, "..", "painel-gestor")
REPO = os.path.expanduser(r"~\dm_tmp4")
LOCAL = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main"
SK = os.path.join("Nexo Skills Desk", "deskskills")
log = open(os.path.join(AQUI, "_repo.txt"), "w", encoding="utf-8")


def p(*a):
    print(*a, file=log, flush=True)


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    p(" ".join(args[:4]), "->", r.returncode, (r.stdout + r.stderr).strip()[:600])
    return r


def memoria(base):
    mp = os.path.join(base, SK, "maestro-desk-manager", "memory.md")
    raw = open(mp, "rb").read()
    if b"2026-12-02 - IAG-318" in raw:
        return
    nl = b"\r\n" if b"\r\n" in raw[:3000] else b"\n"
    lines = raw.split(nl)
    i = [k for k, l in enumerate(lines[:10]) if l.strip() == b"---"][0]
    ent = open(os.path.join(AQUI, "entrada_memory.md"), encoding="utf-8").read().strip("\n").encode("utf-8").replace(b"\n", nl).split(nl)
    open(mp, "wb").write(nl.join(lines[:i + 1] + ent + [b""] + lines[i + 1:]))
    p("memoria ok", base)


def changelog316(s):
    if "funil" in s and "02/12" in s:
        return s
    a = "### Changed\n"
    return s.replace(a, a + "- 02/12: funil de compras no formato de funil (barras centralizadas) e calculado a partir das RCs abertas no per\u00edodo, mostrando at\u00e9 onde cada uma chegou (RFQ e OC). Antes cada etapa contava tudo do per\u00edodo e o funil podia ficar invertido.\n", 1)


def copiar(base, repo):
    rv = os.path.join(base, SK, "_revisao", "iag318_rfq_pdf")
    os.makedirs(rv, exist_ok=True)
    for f in ["pull", "patch_front", "teste_pdf", "ver_antes", "gera_deploy", "deploy", "check_page", "probe", "olhar_8531", "sobe_repo"]:
        shutil.copy(os.path.join(AQUI, f + ".py"), os.path.join(rv, f + ".py"))
    shutil.copy(os.path.join(AQUI, ".gitignore"), os.path.join(rv, ".gitignore"))
    rv2 = os.path.join(base, SK, "_revisao", "iag316_painel_gestor")
    for f in ["patch_backend", "patch_front", "teste_backend", "funil_shot"]:
        shutil.copy(os.path.join(PG, f + ".py"), os.path.join(rv2, f + ".py"))
    dc = os.path.join(base, "Docs", "Report Cotacao")
    os.makedirs(dc, exist_ok=True)
    for f in glob.glob(os.path.join(AQUI, "teste", "report_*")) + glob.glob(os.path.join(AQUI, "teste", "dossie_completa.png")):
        shutil.copy(f, dc)
    pr = os.path.join(base, "Docs", "Painel Gestor", "prints")
    os.makedirs(pr, exist_ok=True)
    shutil.copy(os.path.join(PG, "prints", "preview", "funil_novo.png"), os.path.join(pr, "funil_novo_exemplo.png"))
    shutil.copy(os.path.join(PG, "prints", "depois", "funil_hmg.png"), os.path.join(pr, "funil_novo_hmg.png"))
    memoria(base)
    if repo:
        shutil.copy(os.path.join(AQUI, "changelog_iag318.md"), os.path.join(base, "Changelog", "2026-12-02_IAG-318_report-cotacao-pdf.md"))
        cl = os.path.join(base, "Changelog", "2026-11-30_IAG-316_painel-do-gestor.md")
        s = open(cl, encoding="utf-8").read()
        open(cl, "w", encoding="utf-8", newline="").write(changelog316(s))


if os.path.isdir(REPO):
    shutil.rmtree(REPO, ignore_errors=True)
run(["git", "clone", "-q", "--depth", "1", "--branch", "Marcos", "--single-branch", "https://github.com/Iagenticsbr/NEXO-Deskmanager-.git", REPO])
copiar(REPO, True)
copiar(LOCAL, False)
r = run(["git", "grep", "-n", "-I", "-E", "token=|lambda-url", "--", "Nexo Skills Desk/deskskills/_revisao/iag318_rfq_pdf", "Nexo Skills Desk/deskskills/_revisao/iag316_painel_gestor"], cwd=REPO)
run(["git", "add", "Changelog", "Docs", "Nexo Skills Desk/deskskills/_revisao/iag318_rfq_pdf", "Nexo Skills Desk/deskskills/_revisao/iag316_painel_gestor", "Nexo Skills Desk/deskskills/maestro-desk-manager/memory.md"], cwd=REPO)
run(["git", "status", "--short"], cwd=REPO)
st = run(["git", "diff", "--cached", "-I", "--name-only"], cwd=REPO)
segredo = run(["git", "diff", "--cached", "-G", "token" + "=iagentics", "--name-only"], cwd=REPO).stdout.strip()
if segredo:
    p("ABORTADO: token no diff:", segredo)
else:
    run(["git", "commit", "-q", "-m", "IAG-318: botao Baixar report (PDF) na RFQ + IAG-316 funil por coorte"], cwd=REPO)
    run(["git", "push", "-q", "origin", "Marcos"], cwd=REPO)
    run(["git", "log", "--oneline", "-1", "origin/Marcos"], cwd=REPO)
p("FIM")
