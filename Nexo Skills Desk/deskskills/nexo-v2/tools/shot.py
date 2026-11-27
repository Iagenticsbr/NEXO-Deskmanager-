#!/usr/bin/env python3
"""Screenshot headless (Chrome/Edge) de uma página do Nexo v2, já com mocks (build --dev).

  python tools/shot.py rfq                          -> shots/rfq-1280.png
  python tools/shot.py rfq --w 390 --h 800          -> mobile
  python tools/shot.py rfq --theme dark
  python tools/shot.py rfq --q "state=dossie" --hash tab-prop --wait 3000 --name rfq-dossie
  python tools/shot.py rfq --full                   -> página inteira (altura calculada)

Imprime erros/avisos de console da página (linhas CONSOLE do Chrome). Requer o servidor:
  python -m http.server 5178 --bind 127.0.0.1   (na raiz do projeto)
"""
import argparse, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                           r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p)), None)
ap = argparse.ArgumentParser()
ap.add_argument("page"); ap.add_argument("--w", type=int, default=1280); ap.add_argument("--h", type=int, default=900)
ap.add_argument("--theme", default=""); ap.add_argument("--q", default=""); ap.add_argument("--hash", default="")
ap.add_argument("--wait", type=int, default=2500); ap.add_argument("--name", default=""); ap.add_argument("--no-build", action="store_true")
ap.add_argument("--dir", default="dist-dev")
a = ap.parse_args()
if not a.no_build:
    r = subprocess.run([sys.executable, os.path.join(ROOT, "build.py"), "--dev", a.page], capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    print(r.stdout.strip())
    if r.returncode: print(r.stderr[-800:])
qs = "&".join(x for x in [("theme=" + a.theme) if a.theme else "", a.q] if x)
url = "http://127.0.0.1:5178/%s/%s.html%s%s" % (a.dir, a.page, ("?" + qs) if qs else "", ("#" + a.hash) if a.hash else "")
os.makedirs(os.path.join(ROOT, "shots"), exist_ok=True)
out = os.path.join(ROOT, "shots", (a.name or "%s-%d%s" % (a.page, a.w, ("-" + a.theme) if a.theme else "")) + ".png")
prof = tempfile.mkdtemp(prefix="nxshot")
cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--user-data-dir=" + prof,
       "--window-size=%d,%d" % (a.w, a.h), "--virtual-time-budget=%d" % a.wait, "--enable-logging=stderr", "--v=0",
       "--screenshot=" + out, url]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
logs = [l for l in r.stderr.splitlines() if "CONSOLE" in l]
for l in logs[:25]:
    print(re.sub(r"^.*?CONSOLE", "CONSOLE", l)[:300])
print("URL", url); print("SHOT", out if os.path.exists(out) else "(falhou)")
