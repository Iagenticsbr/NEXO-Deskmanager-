# -*- coding: utf-8 -*-
"""R20: teste de PONTA A PONTA do migrador com um DESTINO SIMULADO (Desk falsa em memoria).
- A pagina real (mesma transformacao do deploy) roda no Chromium; o backend real roda aqui (exec), como no Maestro.
- ORIGEM real, somente leitura (respostas em cache); qualquer escrita na origem e registrada como violacao e bloqueada.
- DESTINO = Desk falsa: cria Tables (numera colunas como a plataforma), Maestros (tokens), Crons e Embeds.
- Falhas injetadas: resposta 504 depois de criar (no backend e na pagina) -> nao pode duplicar.
Uso: python r20_teste_mock.py A|B|C
  A = destino vazio (preservar numeracao) + falhas + 2a execucao idempotente
  B = destino com Tables/Maestro existentes (remapear + reaproveitar)
  C = destino vazio, mas a plataforma numera a partir de 5 (troca para remapear no meio)"""
import os, sys, re, json, time, base64, urllib.parse, secrets
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests, _dm_conn, dm_deploy as dd
from playwright.sync_api import sync_playwright

CEN = (sys.argv[1] if len(sys.argv) > 1 else "A").upper()
AQUI = os.path.dirname(os.path.abspath(__file__))
PO = _dm_conn.PREFIXO.lower(); PD = "destinox"; TOKD = "tokdest-" + secrets.token_hex(8)
CODE = (open(os.path.join(AQUI, "r20_migrador_backend.py"), encoding="utf-8").read().replace("__SELF_CHAVE__", "0")
        .replace("__PREFIXO_ORIGEM__", _dm_conn.PREFIXO).replace("__SEGREDO__", "s" * 64).replace("__OPERADORES__", "4").replace("__MGR_TID__", "43"))
import hmac as _hm, hashlib as _hl
_m = "4|%d" % (int(time.time()) + 43200); TICKET = _m + "|" + _hm.new(("s" * 64).encode(), _m.encode(), _hl.sha256).hexdigest()
TOK_ORIGEM = _dm_conn.login()
PAGE = open(os.path.join(AQUI, "r20_migrador_page.html"), encoding="utf-8").read()
LEITURA = {"/Maestro/lista", "/Maestro", "/TablesCMaestro/lista", "/TablesCMaestro", "/EmbedMaestro/lista", "/EmbedMaestro", "/CronMaestro/lista", "/CronMaestro", "/PerfilOperador/lista", "/Maestro/listapastas"}

def js_ascii(html):  # identico ao deploy
    def conv(m):
        s = re.sub(r"[^\x00-\x7f]", lambda c: "\\u%04x" % ord(c.group(0)), m.group(0))
        return re.sub(r"(?<!&)&(?!&)", r"\\x26", s)
    return re.sub(r"<script>.*?</script>", conv, html, flags=re.S)
API = "http://migrador.local/api"
HTML = js_ascii(PAGE.replace("__SELF_URL__", API).replace("__PREFIXO_ORIGEM__", PO)).replace("__TICKET__", TICKET)

class R:
    def __init__(s, code, text): s.status_code = code; s.text = text
    def json(s): return json.loads(s.text)

# ------------------------------------------------------------------ Desk falsa (destino)
class Fake:
    def __init__(s):
        s.tables, s.maestros, s.crons, s.embeds = {}, {}, {}, {}
        s.next_t = 1; s.next_m = 9001; s.next_c = 101; s.next_e = 201
        s.faults = set(); s.writes = 0; s.creates = []; s.pastas = {}; s.dir = {}
    def tok(s, ch):
        r = secrets.token_hex(12)
        return {"Token": "https://fakelambda.on.aws/?token=%s.%s.%s" % (PD, ch, r), "TokenGet": "https://fakelambda.on.aws/?token=%s.%s.%s&get=true" % (PD, ch, r),
                "TokenEmail": "%s.%s.E%s@desk.ms" % (PD, ch, r[:8]), "TokenEmailFUrl": "%s.%s.F%s.furl@desk.ms" % (PD, ch, r[:8])}
    def add_maestro(s, nome, ch=None):
        ch = ch or s.next_m; s.next_m = max(s.next_m, ch + 1)
        tm = {"Chave": ch, "Nome": nome, "Descricao": ""}; tm.update(s.tok(ch))
        s.maestros[ch] = {"tm": tm, "fluxo": ""}; return ch
    def add_table(s, titulo, cols, perms):
        ch = s.next_t; s.next_t += 1
        lo = iter(range(1, 26)); hi = iter(range(26, 400)); out = []
        for c in cols:
            c = dict(c); c["name"] = "Campo%d" % (next(lo) if c.get("type") == "number" else next(hi)); out.append(c)
        s.tables[ch] = {"T": {"Titulo": titulo}, "cols": out, "perms": perms, "ativo": True}; return ch

    def lista(s, objs, campo, d):
        q = str(d.get("Pesquisa") or "").lower()
        it = [(k, v) for k, v in objs.items() if q in str(v[campo]).lower()]
        o = (d.get("Ordem") or [{}])[0] if d.get("Ordem") else {}
        if o.get("Coluna") == "Chave": it.sort(key=lambda x: x[0], reverse=o.get("Direcao") == "false")
        elif o.get("Coluna"): it.sort(key=lambda x: str(x[1][campo]), reverse=o.get("Direcao") == "false")
        return {"root": [{"Chave": ("%06d" % k) if campo == "Titulo" and objs is s.tables else k, campo: v[campo]} for k, v in it[:15]], "total": len(it)}

    def handle(s, metodo, path, form):
        D = json.loads(form["Dados"]) if "Dados" in form else {}
        if metodo == "PUT": s.writes += 1
        if path == "/Maestro/listapastas":  # R37: pastas de Maestros no destino
            return {"root": [{"Chave": k, "Nome": n, "PastaPai": 0} for k, n in s.pastas.items()], "total": len(s.pastas)}
        if path == "/Maestro/pasta" and metodo == "PUT":
            k = len(s.pastas) + 1; s.pastas[k] = D["Nome"]; return {"sucesso": "Pronto!"}
        if path == "/Maestro/mover" and metodo == "PUT":
            for ch in D["Chaves"]: s.dir[int(ch)] = int(D["Destino"])
            return {"sucesso": "Pronto!", "Total": len(D["Chaves"])}
        if path == "/PerfilOperador/lista":
            return {"root": [{"id": "4", "text": "Administradores"}, {"id": "5", "text": "Gerente"}]}
        if path.endswith("/lista"):
            base = path[:-6]
            if base == "/Maestro": return s.lista(dict((k, v["tm"]) for k, v in s.maestros.items()), "Nome", D)
            if base == "/TablesCMaestro": return s.lista(dict((k, {"Titulo": v["T"]["Titulo"]}) for k, v in s.tables.items() if v["ativo"]), "Titulo", D)
            if base == "/CronMaestro": return s.lista(s.crons, "Nome", D)
            if base == "/EmbedMaestro": return s.lista(s.embeds, "Titulo", D)
        if path == "/Maestro" and metodo == "POST":
            m = s.maestros[int(D["Chave"])]; tm = dict(m["tm"]); tm["Fluxo"] = m["fluxo"]; return {"TMaestro": tm}
        if path == "/Maestro" and metodo == "PUT":
            tm = D["TMaestro"]
            if tm.get("Panel") == "FluxoMConstrutor":
                s.maestros[int(tm["Chave"])]["fluxo"] = urllib.parse.unquote(base64.b64decode(tm["Fluxo"]).decode()); return "OK"
            ch = s.add_maestro(tm["Nome"]); s.creates.append(("maestro", tm["Nome"]))
            if ("maestro", tm["Nome"]) in s.faults: s.faults.discard(("maestro", tm["Nome"])); raise TimeoutError("504 apos criar")
            return "Salvo com sucesso %d" % ch
        if path == "/TablesCMaestro" and metodo == "POST":
            t = s.tables[int(form["Chave"])]; T = dict(t["T"]); T["Chave"] = "%06d" % int(form["Chave"])
            return {"TTableCMaestro": T, "TColunas": [dict(c) for c in t["cols"]], "TPerms": t["perms"]}
        if path == "/TablesCMaestro" and metodo == "PUT":
            if "Ativo" in form: s.tables[int(form["Chave"])]["ativo"] = form["Ativo"] != "N"; return "OK"
            T = D["TTableCMaestro"]
            if not T.get("Chave"):
                for c in D["TColunas"]: assert c["name"] == "", "coluna nova com nome"
                ch = s.add_table(T["Titulo"], D["TColunas"], D["TPerms"]); s.tables[ch]["T"] = dict(T); s.creates.append(("table", T["Titulo"]))
                if ("table", T["Titulo"]) in s.faults: s.faults.discard(("table", T["Titulo"])); raise TimeoutError("504 apos criar")
                return "%d" % ch
            t = s.tables[int(T["Chave"])]; t["cols"] = [dict(c) for c in D["TColunas"]]; t["perms"] = D["TPerms"]; return "OK"
        for base, store, campo, tipo in (("/CronMaestro", s.crons, "Nome", "cron"), ("/EmbedMaestro", s.embeds, "Titulo", "embed")):
            if path == base and metodo == "POST":
                x = store[int(form["Chave"])]
                return {"TCronMaestro": x["obj"], "TCron": x["tc"]} if tipo == "cron" else {"TEmbedMaestro": x["obj"]}
            if path == base and metodo == "PUT":
                obj = D["TCronMaestro"] if tipo == "cron" else D["TEmbedMaestro"]
                ch = int(obj.get("Chave") or 0)
                if not ch:
                    ch = s.next_c if tipo == "cron" else s.next_e
                    if tipo == "cron": s.next_c += 1
                    else: s.next_e += 1
                    s.creates.append((tipo, obj[campo]))
                store[ch] = {campo: obj[campo], "obj": dict(obj, Chave=ch), "tc": D.get("TCron")}
                return "Salvo %d" % ch
        raise AssertionError("rota falsa nao implementada: %s %s" % (metodo, path))

F = Fake()
if CEN == "B":
    for t in ("ERP_Clientes", "Legado_X", "Legado_Y"):
        F.add_table(t, [{"type": "text", "label": "a"}], [])
    F.add_maestro("NEXO", 9000)
if CEN == "C":
    F.next_t = 5

# ------------------------------------------------------------------ interceptacao de rede do backend
_req, _post = requests.request, requests.post
VIOL, CACHE, ORIG_TOK = [], {}, {}
def fake_request(metodo, url, data=None, headers=None, timeout=None, **kw):
    u = urllib.parse.urlparse(url); host = u.hostname
    corpo = data.decode() if isinstance(data, bytes) else (data or "")
    if host == "%s.desk.ms" % PO:
        if metodo != "POST" or u.path not in LEITURA:
            VIOL.append("%s %s" % (metodo, u.path)); raise RuntimeError("ESCRITA NA ORIGEM BLOQUEADA PELO TESTE")
        k = (u.path, corpo)
        if k not in CACHE:
            r = _req(metodo, url, data=data, headers=headers, timeout=timeout, **kw)
            if r.status_code != 200: return R(r.status_code, r.text)
            CACHE[k] = (r.status_code, r.text)
        return R(*CACHE[k])
    if host == "%s.desk.ms" % PD:
        if (headers or {}).get("Authorization") != TOKD: return R(401, "nao autorizado")
        form = dict((k, v[0]) for k, v in urllib.parse.parse_qs(corpo, keep_blank_values=True).items())
        try:
            out = F.handle(metodo, u.path, form)
        except TimeoutError:
            return R(504, "Gateway Timeout")
        return R(200, out if isinstance(out, str) else json.dumps(out, ensure_ascii=False))
    VIOL.append("host inesperado %s" % host); raise RuntimeError("host inesperado")
def fake_post(url, **kw):
    if (kw.get("headers") or {}).get("Authorization") == "FAKE_OP":
        return R(200, json.dumps(TOKD))
    if "api.desk.ms/Login/autenticar" not in url:
        VIOL.append("post inesperado " + url); raise RuntimeError("post inesperado")
    return _post(url, **kw)
requests.request = fake_request; requests.post = fake_post

def run(payload):
    g = {"memoria": {"BEGIN_init": payload, "PARSE_Authorization": {"Authorization": TOK_ORIGEM}}}
    exec(compile(CODE, "backend", "exec"), g)
    return g["resultado"]

PAGE_FAULT = {("criar_maestro", "8238"), ("criar_cron", "*")} if CEN == "A" else set()
if CEN == "A":
    F.faults |= {("table", "Nexo_RFQ_Propostas"), ("maestro", "RFQ Agent")}
CALLS = []
def rota(route):
    req = route.request
    if req.method == "GET":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML)
    p = json.loads(req.post_data or "{}"); CALLS.append(p.get("acao"))
    if str(p.get("acao") or "").startswith("mgr_"):  # abas do Manager: fora do escopo deste teste (migracao)
        return route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": "S", "ambientes": []}))
    r = run(p)
    if p.get("acao") == "origem" and r.get("ok") == "S":
        ORIG_TOK["t"] = TOK_ORIGEM
    if p.get("acao") == "origem" and p.get("ticket") != TICKET:
        VIOL.append("pagina nao enviou o ticket")
    for k in list(PAGE_FAULT):
        if k[0] == p.get("acao") and k[1] in (p.get("chave"), "*"):
            PAGE_FAULT.discard(k); return route.fulfill(status=504, content_type="text/plain", body="Gateway Timeout")
    return route.fulfill(status=200, content_type="application/json", body=json.dumps(r, ensure_ascii=False))

# ------------------------------------------------------------------ execucao pela interface
console, falhas, oks = [], [], []
def ok(cond, txt):
    (oks if cond else falhas).append(txt); print(("  OK   " if cond else "  FALHA ") + txt)
def esperar_fim(pg, n0):
    pg.wait_for_function("(n)=>{var l=document.getElementById('log').textContent;return (l.split('Tables no destino').length-1)>n || l.indexOf('Migra\\u00e7\\u00e3o interrompida')>-1 && (l.split('Migra\\u00e7\\u00e3o interrompida').length-1)>window.__int}", arg=n0, timeout=900000)

t0 = time.time()
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: console.append("pageerror: " + str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.route("http://migrador.local/**", rota)
    pg.goto("http://migrador.local/", wait_until="load")
    pg.evaluate("window.__int=0"); pg.evaluate("mtab('mig')")
    pg.wait_for_function("document.getElementById('s_or').textContent.indexOf('conectado:')>-1||document.getElementById('s_or').textContent==='erro'", timeout=120000)
    ok("conectado" in pg.inner_text("#s_or"), "origem = ambiente atual, automatica, sem chaves (%s)" % pg.inner_text("#s_or"))
    pg.fill("#d_pref", PD); pg.fill("#d_op", "FAKE_OP"); pg.fill("#d_amb", "FAKE_AMB"); pg.click("#b_de")
    pg.wait_for_function("document.getElementById('inv_res').textContent.indexOf('Marque o que vai')>-1||document.getElementById('s_de').textContent==='erro'", timeout=600000)
    ok("Marque" in pg.inner_text("#inv_res"), "destino simulado conectado e inventario analisado")
    print("  numeracao:", pg.inner_text("#numinfo")[:160].replace("\n", " "))
    def simular():
        pg.evaluate("el('m_sim').textContent=''"); pg.click("#b_sim")
        pg.wait_for_function("document.getElementById('m_sim').textContent.length>0", timeout=600000); return pg.inner_text("#m_sim")
    s1 = simular()
    if CEN == "B":
        ok("existem no destino" in s1 and not pg.is_enabled("#b_mig"), "B: simulacao acusa Maestro com mesmo nome e bloqueia Migrar")
        pg.check("#op_reuso"); s1 = simular()
    print("  simulacao:", s1[:300].replace("\n", " | "))
    ok(s1.startswith("Simula\u00e7\u00e3o ok") and pg.is_enabled("#b_mig"), "simulacao sem residuos, Migrar liberado")
    if CEN in ("B",):
        m = re.search(r"(\d+) Tables", s1); ok(m and int(m.group(1)) > 0, "simulacao exercitou remapeamento de Tables (%s refs)" % (m.group(1) if m else 0))
    # 1a execucao
    pg.click("#b_mig")
    pg.wait_for_function("document.getElementById('m_run').textContent.length>0", timeout=900000)
    if CEN == "A":
        ok("interrompida" in pg.inner_text("#m_run"), "A: 504 na criacao do Maestro 8238 interrompe com aviso (sem retentativa cega)")
        pg.evaluate("el('m_run').textContent=''"); pg.click("#b_mig")
        pg.wait_for_function("document.getElementById('m_run').textContent.indexOf('conclu')>-1", timeout=900000)
    pg.wait_for_function("document.getElementById('log').textContent.indexOf('Tables no destino')>-1", timeout=900000)
    if CEN == "A":  # 2a passada recupera o cron incerto; 3a deve ser vazia
        pg.evaluate("el('m_run').textContent=''"); pg.click("#b_mig")
        pg.wait_for_function("document.getElementById('m_run').textContent.indexOf('conclu')>-1", timeout=900000)
        w0, c0 = F.writes, len(F.creates)
        pg.evaluate("el('m_run').textContent=''"); pg.click("#b_mig")
        pg.wait_for_function("document.getElementById('m_run').textContent.indexOf('conclu')>-1", timeout=900000)
        ok(F.writes == w0 and len(F.creates) == c0, "A: execucao repetida nao grava nada (idempotente)")
    time.sleep(3)
    LOG = pg.inner_text("#log"); MRUN = pg.inner_text("#m_run")
    STATE = pg.evaluate("ST")
    pg.screenshot(path=os.path.join(AQUI, "shots", "r20_mock_%s_1366.png" % CEN), full_page=True)
    br.close()
requests.request, requests.post = _req, _post
print("  tempo UI: %.0fs | ultima msg: %s" % (time.time() - t0, MRUN[:160]))
open(os.path.join(AQUI, "r20_inv", "mock_%s_log.txt" % CEN), "w", encoding="utf-8").write(LOG)

# ------------------------------------------------------------------ conferencias independentes no destino falso
print("CONFERENCIAS")
ok(not VIOL, "nenhuma escrita/host inesperado na origem (%s)" % VIOL[:3])
console = [c for c in console if "504 (Gateway Timeout)" not in c]  # 504 injetados de proposito
ok(not console, "sem erro de console (%s)" % console[:2])
from collections import Counter
dup = [k for k, n in Counter(F.creates).items() if n > 1]
ok(not dup, "nenhum objeto criado em duplicidade (%s)" % dup)
def orig(path, form):
    return json.loads(_req("POST", "https://%s.desk.ms%s" % (PO, path), data=urllib.parse.urlencode(form).encode(), headers={"Authorization": ORIG_TOK["t"], "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, timeout=90).text)
def dados(d, **e): f = {"Dados": json.dumps(d)}; f.update(e); return f
# Tables
mapa_t = {}
for ck, x in STATE["tables"].items():
    if ck.startswith("R"): continue
    mapa_t[int(ck)] = int(x["chave_destino"])
ok(len(mapa_t) == len([1 for t in STATE["tables"] if not t.startswith("R")]) and len(mapa_t) > 0, "%d Tables migradas" % len(mapa_t))
reserv = [t for t in F.tables.values() if t["T"]["Titulo"].startswith("_reservado_")]
if CEN == "A":
    ok(all(a == b for a, b in mapa_t.items()), "A: numeracao preservada (origem N -> destino N)")
    ok(reserv and all(not t["ativo"] for t in reserv), "A: %d Tables reservadas, todas desativadas" % len(reserv))
if CEN == "C":
    ok(not reserv, "C: depois que a numeracao saiu da sequencia, nenhuma Table reservada foi criada")
    ok(any(a != b for a, b in mapa_t.items()) and STATE["modo"] == "remapear", "C: trocou para remapear")
if CEN == "B":
    ok(all(b > 3 for b in mapa_t.values()), "B: Tables existentes do destino (1-3) nao foram tocadas")
SEM_AGENTE = re.compile(r"https://[^\s'\"\\<>]*?\?token=" + re.escape(PO) + r"\.8936\.[A-Za-z0-9]{8,}(?:&get=true)?", re.I)  # R36: link do agente da origem sai da casca
cols_ruins = []
for no, nd in mapa_t.items():
    src = orig("/TablesCMaestro", {"Chave": "%06d" % no, "OrigemID": "", "App": "Panel"})
    a = sorted((c["name"], c["type"], c["label"]) for c in src["TColunas"])
    b = sorted((c["name"], c["type"], c["label"]) for c in F.tables[nd]["cols"])
    if a != b: cols_ruins.append(no)
ok(not cols_ruins, "colunas (nome CampoN, tipo, rotulo) identicas a origem em todas as Tables (%s)" % cols_ruins)
# Maestros
mm = dict((k, int(v["chave_destino"])) for k, v in STATE["maestros"].items())
ok(len(mm) == len(STATE["publicados"]) and len(mm) == 15, "%d Maestros criados e %d fluxos publicados" % (len(mm), len(STATE["publicados"])))
pares = []
for ko, kd in mm.items():
    tmo = orig("/Maestro", dados({"Chave": ko}, Origem="Construtor", App="Ticket"))["TMaestro"]; tmd = F.maestros[kd]["tm"]
    for c in ("Token", "TokenGet", "TokenEmail", "TokenEmailFUrl"):
        pares.append((tmd[c], tmo[c]))
    tq = lambda u: urllib.parse.parse_qs(urllib.parse.urlparse(u).query)["token"][0]
    pares.append((tq(tmd["Token"]), tq(tmo["Token"]))); pares.append((tmd["TokenEmail"].split("@")[0], tmo["TokenEmail"].split("@")[0]))
pares.sort(key=lambda x: -len(x[0]))
def lzd(enc):
    data = base64.b64decode(enc); out = bytearray(); i = 0
    while i < len(data):
        fl = data[i]; i += 1
        for bit in range(8):
            if i >= len(data): break
            if fl & (1 << bit):
                a, c = data[i], data[i + 1]; i += 2; d = ((a << 4) | (c >> 4)) + 1
                for _ in range((c & 15) + 3): out.append(out[-d])
            else: out.append(data[i]); i += 1
    return out.decode("utf-8")
def volta(t):
    for a, z in pares: t = t.replace(a, z)
    return t.replace("%s.desk.ms" % PD, "%s.desk.ms" % PO)
ident = all(a == b for a, b in mapa_t.items())
diffs, comp, resid = [], [], []
for ko, kd in mm.items():
    flo = json.loads(orig("/Maestro", dados({"Chave": ko}, Origem="Construtor", App="Ticket"))["TMaestro"]["Fluxo"] or "{}")
    fld = json.loads(F.maestros[kd]["fluxo"] or "{}")
    td = json.dumps(fld, ensure_ascii=False)
    if PO + ".desk.ms" in td or re.search(r"\b%s\.\d{3,6}\.[A-Za-z0-9]{12,}" % PO, td): resid.append(ko)
    for x in fld.get("config") or []:
        j = x.get("jsonata") or ""
        if j.lstrip().startswith("#python"):
            o = [y for y in flo["config"] if y["name"] == x["name"]][0]["jsonata"]
            try: compile(o, "o", "exec"); co = True
            except SyntaxError: co = False
            try: compile(j, "d", "exec")
            except SyntaxError as e:
                if co: comp.append("%s/%s: %s" % (ko, x["name"], e))
    if ident:  # sem remapear Tables, o fluxo do destino com os tokens trocados de volta tem de ser IGUAL ao da origem
        if volta(json.dumps(fld.get("config"), ensure_ascii=False, sort_keys=True)) != SEM_AGENTE.sub("", json.dumps(flo.get("config"), ensure_ascii=False, sort_keys=True)) or fld.get("tree") != flo.get("tree"):
            diffs.append(ko + ":blocos")
        co_ = dict((c["key"], c["value"]) for c in flo.get("constants") or []); cd_ = dict((c["key"], c["value"]) for c in fld.get("constants") or [])
        for k, v in co_.items():
            if "SECRET" in k.upper() or str(v).strip().lower() == PO: continue
            w = cd_.get(k)
            if k.endswith("_LZSS") and v: v, w = lzd(v), lzd(w)
            elif k.endswith("_B64") and v: v, w = base64.b64decode(v).decode("utf-8", "replace"), base64.b64decode(w).decode("utf-8", "replace")
            if volta(str(w)) != str(v): diffs.append("%s:%s" % (ko, k))
ok(not resid, "nenhum fluxo no destino aponta para a origem (%s)" % resid)
ok(not comp, "todo bloco Python que compila na origem compila no destino (%s)" % comp[:3])
if ident:
    ok(not diffs, "fluxos do destino = fluxos da origem, exceto tokens/host/segredos trocados (%s)" % diffs[:5])
else:
    validos = set(mapa_t.values()); fora = {}
    for ko, kd in mm.items():
        t = F.maestros[kd]["fluxo"]
        n = set(int(x) for x in re.findall(r"TablesMaestro(\d+)(?!\d)", t)) - validos
        if n: fora[ko] = sorted(n)
    ok(not fora, "remapeado: todo TablesMaestroN do destino aponta para Table migrada (%s)" % fora)
# segredos
seg_ok = True
for ko, kd in mm.items():
    co_ = dict((c["key"], c["value"]) for c in json.loads(orig("/Maestro", dados({"Chave": ko}, Origem="Construtor", App="Ticket"))["TMaestro"]["Fluxo"] or "{}").get("constants") or [])
    cd_ = dict((c["key"], c["value"]) for c in json.loads(F.maestros[kd]["fluxo"] or "{}").get("constants") or [])
    for k in co_:
        if "SECRET" in k.upper() and co_[k] and cd_.get(k) == co_[k]: seg_ok = False
ok(seg_ok, "segredos CST_*SECRET diferentes da origem")
# crons e embeds
dest_m = set(mm.values())
for c in F.crons.values():
    req = json.loads(c["obj"]["Request"])
    if "/Login/autenticar" in req.get("url", ""):
        auth = [h["value"] for h in req.get("header") or [] if h.get("key", "").lower() == "authorization"]
        ok(auth == ["FAKE_OP"] and c["tc"]["Ativar"] == "S", "cron %s: chaves do destino e ativo" % c["Nome"])
    else:
        tk = urllib.parse.parse_qs(urllib.parse.urlparse(req.get("url", "")).query).get("token", [""])[0]
        ok(tk.startswith(PD + ".") and int(tk.split(".")[1]) in dest_m and c["tc"]["Ativar"] == "N", "cron %s: webhook do destino (%s) e desligado" % (c["Nome"], tk.split(".")[1] if tk else "?"))
    if c["obj"].get("CodMaestro"): ok(int(c["obj"]["CodMaestro"]) in dest_m, "cron %s ligado a Maestro do destino" % c["Nome"])
ok(len(F.embeds) == len(STATE["embeds"]) and all(int(e["obj"]["CodMaestro"]) in dest_m for e in F.embeds.values()), "%d Embeds ligados a Maestros do destino" % len(F.embeds))
ok("Verifica\u00e7\u00e3o ok" in MRUN or "sem res\u00edduo" in LOG, "botao Verificar: nenhum Maestro do destino aponta para a origem")
aba = [e["obj"] for e in F.embeds.values() if str(e["obj"].get("NomeAbaOper") or "").strip()]
ok(aba and all(int(a["CodMaestro"]) == mm.get("8238", -1) for a in aba), "mini app do Space (aba '%s') criado no destino ligado ao NEXO clonado (%s)" % (aba[0].get("NomeAbaOper") if aba else "-", mm.get("8238")))
ok(not any("Migrador" in str(e["obj"].get("Titulo")) for e in F.embeds.values()) and not any("Migrador" in v["tm"]["Nome"] for v in F.maestros.values()), "o proprio Migrador NAO foi clonado")
# R36: escopo = so o Nexo Compras (pasta "Nexo Compras")
NEXO15 = {"8162", "8195", "8197", "8238", "8276", "8286", "8451", "8474", "8495", "8557", "8653", "8657", "8684", "8704", "8784"}
_tabs_ok = [k for k in STATE["tables"] if not k.startswith("R")]
ok(set(mm.keys()) == NEXO15, "so os 15 Maestros do Nexo foram clonados (%d)" % len(mm))
ok(len(_tabs_ok) == 22 and all(str(F.tables[nd]["T"]["Titulo"]).startswith(("Nexo_", "_reservado_")) for nd in mapa_t.values()), "so Tables Nexo_* (%d)" % len(_tabs_ok))
ok(list(F.pastas.values()) == ["Nexo Compras"] and all(F.dir.get(v) == 1 for v in mm.values()), "destino organizado: pasta Nexo Compras com os %d Maestros (%s)" % (len(mm), F.pastas))
ok(len(F.embeds) == 5 and len(F.crons) == 3, "5 Embeds e 3 Crons do Nexo (%d/%d)" % (len(F.embeds), len(F.crons)))
_casca = json.dumps(F.maestros[mm["8238"]]["fluxo"] if isinstance(F.maestros[mm["8238"]]["fluxo"], dict) else str(F.maestros[mm["8238"]]["fluxo"]))
ok(".8936." not in _casca and "SUP={url:" in _casca.replace("\\\\", ""), "casca do NEXO no destino sem o webhook do Agente de Gestao da origem")
print("\nRESULTADO %s: %d OK, %d FALHA(S)" % (CEN, len(oks), len(falhas)))
