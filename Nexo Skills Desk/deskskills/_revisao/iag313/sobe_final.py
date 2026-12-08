# -*- coding: utf-8 -*-
"""Fecha IAG-313 no git: changelog, video/print do botao, relatorio final, prints/videos da IAG-318 regravados
(acento certo), scripts e memory. Clone parcial. Log em _sobe_final.txt. Nao copia credenciais."""
import os, shutil, subprocess, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(os.path.dirname(AQUI), "rfq-pdf")
T313 = "IAG-313 - Regressao Fase 1 - 2026-12-08"
T318a = "IAG-318 - Report da cotacao em PDF - 2026-12-04"
T318b = "IAG-318 - Report da cotacao em PDF - 2026-12-08"
REPO = os.path.expanduser(r"~\dm_tmp16")
LOCAL = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main"
SK = "Nexo Skills Desk/deskskills"
log = open(os.path.join(AQUI, "_sobe_final.txt"), "w", encoding="utf-8")
def run(a, cwd=REPO):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=420)
    print(" ".join(a[:4])[:90], "->", r.returncode, (r.stdout + r.stderr).strip()[:500], file=log, flush=True)
    return r
def cp(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True)
    shutil.copy(a, b)
def aplica(base, repo):
    d = os.path.join(base, "Docs", T313)
    cp(os.path.join(AQUI, "regressao_manual.md"), os.path.join(d, T313 + " - relatorio.md"))
    cp(os.path.join(PDF, "midia_notif", "video.mp4"), os.path.join(d, T313 + " - video botao notificar.mp4"))
    cp(os.path.join(PDF, "midia_notif", "print botao notificar no cartao da OC.png"), os.path.join(d, T313 + " - print botao notificar no cartao da OC.png"))
    d = os.path.join(base, "Docs", T318a)
    cp(os.path.join(PDF, "midia_logo", "video.mp4"), os.path.join(d, T318a + " - video logo.mp4"))
    for f in glob.glob(os.path.join(PDF, "midia_logo", "print *.png")):
        cp(f, os.path.join(d, T318a + " - " + os.path.basename(f)))
    cp(os.path.join(PDF, "midia_logo", "report-exemplo.pdf"), os.path.join(d, T318a + " - report exemplo.pdf"))
    d = os.path.join(base, "Docs", T318b)
    cp(os.path.join(PDF, "midia_fix", "video.mp4"), os.path.join(d, T318b + " - video correcoes.mp4"))
    for f in glob.glob(os.path.join(PDF, "midia_fix", "print *.png")):
        cp(f, os.path.join(d, T318b + " - " + os.path.basename(f)))
    rv = os.path.join(base, SK, "_revisao", "iag313")
    for f in ["limpa313", "sobe_final"]:
        cp(os.path.join(AQUI, f + ".py"), os.path.join(rv, f + ".py"))
    cp(os.path.join(AQUI, "status.md"), os.path.join(rv, "status.md"))
    rv = os.path.join(base, SK, "_revisao", "rfq_pdf_fix")
    for f in ["patch_notif", "deploy4", "teste_notif", "video_notif", "regrava_pagina", "video_logo2", "video_fix2", "pull4"]:
        cp(os.path.join(PDF, f + ".py"), os.path.join(rv, f + ".py"))
    mp = os.path.join(base, SK, "maestro-desk-manager", "memory.md")
    raw = open(mp, "rb").read()
    if "IAG-313: botão \"Notificar vencedores e perdedores\" com OC gerada".encode("utf-8") not in raw:
        nl = b"\r\n" if b"\r\n" in raw[:3000] else b"\n"
        L = raw.split(nl)
        i = [k for k, l in enumerate(L[:10]) if l.strip() == b"---"][0]
        ent = open(os.path.join(AQUI, "entrada_memory2.md"), encoding="utf-8").read().strip("\n").encode("utf-8").replace(b"\n", nl).split(nl)
        open(mp, "wb").write(nl.join(L[:i + 1] + ent + [b""] + L[i + 1:]))
    if repo:
        cp(os.path.join(AQUI, "changelog.md"), os.path.join(base, "Changelog", T313 + ".md"))
shutil.rmtree(REPO, ignore_errors=True)
run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", "--branch", "Marcos", "--single-branch",
     "https://github.com/Iagenticsbr/NEXO-Deskmanager-.git", REPO], cwd=os.path.expanduser("~"))
run(["git", "sparse-checkout", "init", "--no-cone"])
run(["git", "sparse-checkout", "set", "/.gitattributes", "/Changelog/", "/Docs/" + T318a + "/", "/Docs/" + T318b + "/", "/Docs/" + T313 + "/",
     "/" + SK + "/maestro-desk-manager/memory.md", "/" + SK + "/_revisao/iag313/", "/" + SK + "/_revisao/rfq_pdf_fix/"])
assert run(["git", "checkout", "-q", "Marcos"]).returncode == 0
assert os.path.exists(os.path.join(REPO, SK, "maestro-desk-manager", "memory.md")), "checkout parcial falhou"
aplica(REPO, True)
aplica(LOCAL, False)
run(["git", "add", "--sparse", "Changelog", "Docs/" + T313, "Docs/" + T318a, "Docs/" + T318b, SK + "/_revisao/iag313", SK + "/_revisao/rfq_pdf_fix", SK + "/maestro-desk-manager/memory.md"])
st = run(["git", "status", "--short"])
bad = run(["git", "diff", "--cached", "-G", "token" + "=iagentics|OPERADOR" + "_KEY=|AMBIENTE" + "_KEY=", "--name-only"]).stdout.strip()
if ".env" in st.stdout or bad:
    print("ABORTADO: credencial no diff", bad, file=log, flush=True)
else:
    run(["git", "commit", "-q", "-m", "IAG-313: fecha a regressao Fase 1 (botao de notificar com OC gerada, changelog, relatorio); IAG-318: prints e videos regravados com acento certo"])
    run(["git", "push", "-q", "origin", "Marcos"])
    run(["git", "log", "--oneline", "-1", "origin/Marcos"])
shutil.rmtree(REPO, ignore_errors=True)
print("FIM", file=log, flush=True)
