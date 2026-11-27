"""Helper de deploy seguro para Maestros (backup + travas + PUT com retry + verificacao)."""
import sys, json, base64, urllib.parse, time, os, re, subprocess, datetime, urllib.error, http.client
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, raw_put, HOST_ENV

BK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")

def pull(chave, token=None):
    token = token or login()
    d = json.loads(api_post(token, "/Maestro", {"Chave": str(chave)}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    return d, json.loads(d["TMaestro"]["Fluxo"]), token

def backup(chave, d, tag):
    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    p = os.path.join(BK, "%s-%s-%s" % (tag, chave, ts))
    os.makedirs(p, exist_ok=True)
    json.dump(d, open(os.path.join(p, "maestro-%s-pre.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
    return p

def bloco(fluxo, nome):
    return next(b for b in fluxo["config"] if b["name"] == nome)

def node_check(html, tag):
    """node --check em todos os <script> sem src do HTML."""
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
    for i, js in enumerate(scripts):
        fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_chk_%s_%d.js" % (tag, i))
        js = re.sub(r"\{\{[^}]*\}\}", "null", js)
        open(fn, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
        os.remove(fn) if r.returncode == 0 else None
        if r.returncode != 0:
            raise AssertionError("node --check falhou no script %d: %s" % (i, r.stderr[:600]))
    return len(scripts)

def put(chave, fluxo, token=None):
    token = token or login()
    fjson = json.dumps(fluxo, ensure_ascii=False)
    fb64 = base64.b64encode(urllib.parse.quote(fjson, safe="").encode()).decode()
    assert json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode())) == fluxo, "round-trip falhou"
    dados = json.dumps({"TMaestro": {"Chave": str(chave), "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
    body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
    for tent in range(1, 40):
        try:
            raw_put(token, "/Maestro", body, host=HOST_ENV)
            time.sleep(2)
            return len(fb64)
        except urllib.error.HTTPError as e:
            print("  tentativa %d -> HTTP %d" % (tent, e.code)); time.sleep(1 + tent * 0.5)
        except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
            print("  tentativa %d -> conexao" % tent); time.sleep(1 + tent * 0.5)
    raise RuntimeError("PUT falhou")

def patch_block(chave, nome_bloco, fn, tag, apply=False):
    """fn(html)->html. Grava so se apply. So o bloco nome_bloco muda."""
    d, fluxo, token = pull(chave)
    orig = json.loads(d["TMaestro"]["Fluxo"])
    b = bloco(fluxo, nome_bloco)
    antes = b["jsonata"]
    depois = fn(antes)
    assert depois != antes, "patch nao alterou nada"
    assert "{{" not in depois.replace("{{HTTP_Lista_Registros.RESPONSE_BODY}}", "") or depois.count("{{") <= antes.count("{{"), "introduziu '{{'"
    b["jsonata"] = depois
    node_check(depois, "%s_%s" % (chave, tag))
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert difs == [nome_bloco], difs
    print("[%s] %s: %d -> %d bytes, node --check OK, so o bloco %s mudou" % (chave, tag, len(antes), len(depois), nome_bloco))
    if not apply:
        return None
    bk = backup(chave, d, tag)
    n = put(chave, fluxo, token)
    d2, f2, _ = pull(chave, token)
    assert bloco(f2, nome_bloco)["jsonata"] == depois, "verificacao pos-PUT falhou"
    print("[%s] DEPLOY OK (b64=%d) backup=%s" % (chave, n, bk))
    return bk
