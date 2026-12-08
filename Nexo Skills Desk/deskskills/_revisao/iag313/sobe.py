# -*- coding: utf-8 -*-
"""Sobe IAG-313 (relatorio da regressao + scripts) e IAG-318 (correcoes do PDF) no padrao de nomes. Log em _sobe.txt.
Nao copia credenciais (.env*), nem json de estado/backup/dossie."""
import os, shutil, subprocess, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(os.path.dirname(AQUI), "rfq-pdf")
T313 = "IAG-313 - Regressao Fase 1 - 2026-12-08"
T318 = "IAG-318 - Report da cotacao em PDF - 2026-12-08"
REPO = os.path.expanduser(r"~\dm_tmp15")
LOCAL = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main"
SK = "Nexo Skills Desk/deskskills"
log = open(os.path.join(AQUI, "_sobe.txt"), "w", encoding="utf-8")
def run(a, cwd=REPO):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=420)
    print(" ".join(a[:4])[:90], "->", r.returncode, (r.stdout + r.stderr).strip()[:900], file=log, flush=True)
    return r
def cp(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True)
    shutil.copy(a, b)
def aplica(base, repo):
    d = os.path.join(base, "Docs", T313)
    cp(os.path.join(AQUI, "regressao_manual.md"), os.path.join(d, T313 + " - relatorio.md"))
    cp(os.path.join(AQUI, "report-RFQ-R2-70A7F6F1EAF740E3-01.pdf"), os.path.join(d, T313 + " - PDF da cotacao antes da correcao.pdf"))
    cp(os.path.join(AQUI, "_pdf_r2_p1.png"), os.path.join(d, T313 + " - print PDF antes da correcao.png"))
    cp(os.path.join(AQUI, "comentarios_linear.md"), os.path.join(d, T313 + " - comentarios linear.md"))
    d = os.path.join(base, "Docs", T318)
    cp(os.path.join(PDF, "midia_fix", "video.mp4"), os.path.join(d, T318 + " - video correcoes.mp4"))
    for f in glob.glob(os.path.join(PDF, "midia_fix", "print *.png")):
        cp(f, os.path.join(d, T318 + " - " + os.path.basename(f)))
    cp(os.path.join(PDF, "teste_fix", "report_live-rodada2.pdf"), os.path.join(d, T318 + " - report exemplo 2 rodadas.pdf"))
    rv = os.path.join(base, SK, "_revisao", "iag313")
    for f in ["e2e_hmg", "residuo", "livre", "travas", "ver", "dossie", "acha_rfq", "cfg_hmg", "sobe"]:
        cp(os.path.join(AQUI, f + ".py"), os.path.join(rv, f + ".py"))
    cp(os.path.join(AQUI, "status.md"), os.path.join(rv, "status.md"))
    open(os.path.join(rv, ".gitignore"), "w").write("live*/\n_*.txt\n_*.json\n_*.log\n_*.png\n*.pdf\nrodada_*.txt\nresiduo_backup_*.json\n__pycache__/\n")
    rv = os.path.join(base, SK, "_revisao", "rfq_pdf_fix")
    for f in ["pull3", "patch_fix", "teste_fix", "diag", "deploy3", "video_fix"]:
        cp(os.path.join(PDF, f + ".py"), os.path.join(rv, f + ".py"))
    open(os.path.join(rv, ".gitignore"), "w").write("live*/\nbackups/\nnovo*/\nmidia*/\nteste*/\n_*.txt\n__pycache__/\n")
    mp = os.path.join(base, SK, "maestro-desk-manager", "memory.md")
    raw = open(mp, "rb").read()
    if "IAG-313 regressão Fase 1 no hmg (manual)".encode("utf-8") not in raw:
        nl = b"\r\n" if b"\r\n" in raw[:3000] else b"\n"
        L = raw.split(nl)
        i = [k for k, l in enumerate(L[:10]) if l.strip() == b"---"][0]
        ent = open(os.path.join(AQUI, "entrada_memory.md"), encoding="utf-8").read().strip("\n").encode("utf-8").replace(b"\n", nl).split(nl)
        open(mp, "wb").write(nl.join(L[:i + 1] + ent + [b""] + L[i + 1:]))
    if repo:
        cp(os.path.join(PDF, "changelog_fix.md"), os.path.join(base, "Changelog", T318 + ".md"))
shutil.rmtree(REPO, ignore_errors=True)
# clone parcial (o repo tem muitos videos): so baixa o que vai ser mexido
run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", "--branch", "Marcos", "--single-branch",
     "https://github.com/Iagenticsbr/NEXO-Deskmanager-.git", REPO], cwd=os.path.expanduser("~"))
run(["git", "sparse-checkout", "init", "--no-cone"])
run(["git", "sparse-checkout", "set", "/.gitattributes", "/Changelog/", "/" + SK + "/maestro-desk-manager/memory.md"])
assert run(["git", "checkout", "-q", "Marcos"]).returncode == 0
assert os.path.exists(os.path.join(REPO, SK, "maestro-desk-manager", "memory.md")), "checkout parcial falhou"
aplica(REPO, True)
aplica(LOCAL, False)
run(["git", "add", "--sparse", "Changelog", "Docs/" + T313, "Docs/" + T318, SK + "/_revisao/iag313", SK + "/_revisao/rfq_pdf_fix", SK + "/maestro-desk-manager/memory.md"])
st = run(["git", "status", "--short"])
if ".env" in st.stdout or run(["git", "diff", "--cached", "-G", "token" + "=iagentics|OPERADOR" + "_KEY=|AMBIENTE" + "_KEY=", "--name-only"]).stdout.strip():
    print("ABORTADO: credencial no diff", file=log, flush=True)
else:
    run(["git", "commit", "-q", "-m", "IAG-313: relatorio da regressao Fase 1 no hmg; IAG-318: correcoes do PDF da cotacao (vencedora pela OC, parecer de outra rodada, tabela de rodadas)"])
    run(["git", "push", "-q", "origin", "Marcos"])
    run(["git", "log", "--oneline", "-1", "origin/Marcos"])
shutil.rmtree(REPO, ignore_errors=True)
print("FIM", file=log, flush=True)
