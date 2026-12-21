# -*- coding: utf-8 -*-
"""Sobe a entrega IAG-322 (Tab no menu de comandos) no padrao de nomes. Log em _sobe.txt."""
import os, shutil, subprocess, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
T = "IAG-322 - Autocompletar comando da MIA com Tab - 2026-12-04"
REPO = os.path.expanduser(r"~\dm_tmp12")
LOCAL = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main"
SK = "Nexo Skills Desk/deskskills"
log = open(os.path.join(AQUI, "_sobe.txt"), "w", encoding="utf-8")
def run(a, cwd=REPO):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    print(" ".join(a[:4])[:90], "->", r.returncode, (r.stdout + r.stderr).strip()[:600], file=log, flush=True)
    return r
open(os.path.join(AQUI, ".gitignore"), "w").write("live/\nbackups/\nnovo/\nmidia/\nprevia/\nprevia_pub/\ncasca.html\n_*.txt\n_*.log\n__pycache__/\n")
def aplica(base, repo):
    d = os.path.join(base, "Docs", T)
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(AQUI, "midia", "video.mp4"), os.path.join(d, T + " - video.mp4"))
    for f in glob.glob(os.path.join(AQUI, "midia", "print *.png")):
        shutil.copy(f, os.path.join(d, T + " - " + os.path.basename(f)))
    rv = os.path.join(base, SK, "_revisao", "mia_tab")
    os.makedirs(rv, exist_ok=True)
    for f in ["pull", "patch", "teste_previa", "ver_antes", "deploy", "casca", "video", "sobe"]:
        shutil.copy(os.path.join(AQUI, f + ".py"), os.path.join(rv, f + ".py"))
    shutil.copy(os.path.join(AQUI, ".gitignore"), os.path.join(rv, ".gitignore"))
    mp = os.path.join(base, SK, "maestro-desk-manager", "memory.md")
    raw = open(mp, "rb").read()
    if b"IAG-322: Tab autocompleta comando" not in raw:
        nl = b"\r\n" if b"\r\n" in raw[:3000] else b"\n"
        L = raw.split(nl)
        i = [k for k, l in enumerate(L[:10]) if l.strip() == b"---"][0]
        ent = open(os.path.join(AQUI, "entrada_memory.md"), encoding="utf-8").read().strip("\n").encode("utf-8").replace(b"\n", nl).split(nl)
        open(mp, "wb").write(nl.join(L[:i + 1] + ent + [b""] + L[i + 1:]))
    if repo:
        os.makedirs(os.path.join(base, "Changelog"), exist_ok=True)
        shutil.copy(os.path.join(AQUI, "changelog.md"), os.path.join(base, "Changelog", T + ".md"))
shutil.rmtree(REPO, ignore_errors=True)
run(["git", "clone", "-q", "--depth", "1", "--branch", "Marcos", "--single-branch", "https://github.com/Iagenticsbr/NEXO-Deskmanager-.git", REPO], cwd=os.path.expanduser("~"))
aplica(REPO, True)
aplica(LOCAL, False)
run(["git", "add", "Changelog", "Docs/" + T, SK + "/_revisao/mia_tab", SK + "/maestro-desk-manager/memory.md"])
run(["git", "status", "--short"])
if run(["git", "diff", "--cached", "-G", "token" + "=iagentics", "--name-only"]).stdout.strip():
    print("ABORTADO: token no diff", file=log, flush=True)
else:
    run(["git", "commit", "-q", "-m", "IAG-322: Tab autocompleta o comando da MIA (hmg 8533) + ajuda do /spend, changelog, video e prints"])
    run(["git", "push", "-q", "origin", "Marcos"])
    run(["git", "log", "--oneline", "-1", "origin/Marcos"])
print("FIM", file=log, flush=True)
