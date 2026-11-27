"""Testa o build_nx (codigo exato do PARSE_MiniApp) com memoria simulada e token real, para varios operadores."""
import sys, json, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
import shell_deploy
code = shell_deploy.BUILD_NX
ns = {}
exec(code, ns)
t = login()
frames_b64 = base64.b64encode(open("nx_frames.json", "rb").read()).decode()
cfg = {"api_base": "https://api.desk.ms", "nx_secret": open("nx_secret.txt").read().strip(), "nx_masters": "ronaldo.bueno@iagentics.com.br", "nx_frames_b64": frames_b64}
for op in sys.argv[1:] or ["4", "6", "5"]:
    mem = {"PARSE_Config": cfg, "CRON_comprai_auth": {"access_token": t}, "BEGIN_init": {"operador_cod": op}}
    r = ns["build_nx"](mem)
    print(op, r["nome"], r["email"], "| perfis", r["perfis"], "| alias", r["alias"], "| frames", sorted(r["frames"]), "| ctx", bool(r["ctx"]), "| ok", r["ok"], r.get("erro", ""))
