# -*- coding: utf-8 -*-
# =====================================================================
# DeskMail - biblioteca comum (copiada no inicio de cada Maestro).
# Roda DENTRO de logica(memoria): tudo aqui e local da funcao.
# Proibido: exec/eval/open/compile/statistics, imaplib/poplib/quopri e "{{".
# Permitidos: socket, ssl, smtplib, email.*, hashlib, hmac, secrets, uuid.
# =====================================================================
import json, re, time, hmac, hashlib, base64, zlib, datetime, socket, ssl
import requests

_DMB = base64.b64decode("__DM_CFG_B64__")
NX = json.loads((zlib.decompress(_DMB) if _DMB[:1] == b"x" else _DMB).decode("utf-8"))
B = memoria.get("BEGIN_init") or {}
if not isinstance(B, dict):
    B = {}
API = "https://api.desk.ms"
T0 = time.time()


class Falha(Exception):
    pass


def agora():
    return datetime.datetime.utcnow() - datetime.timedelta(hours=3)


def agora_txt():
    return agora().strftime("%Y-%m-%d %H:%M:%S")


def token():
    a = memoria.get("PARSE_Authorization") or {}
    t = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
    if not t:
        raise Falha("Token do ambiente indisponivel. Confira se o cron CRON_deskmail_auth esta ativo.")
    return t


_CACHE = {}


def H():
    if "h" not in _CACHE:
        _CACHE["h"] = {"Authorization": token(), "Content-Type": "application/json"}
    return _CACHE["h"]


def tab(nome):
    return NX["tables"][nome]


def limpa_txt(v, n=4000):
    s = "" if v is None else str(v)
    return s[:n]


def z(o):
    bruto = json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "z:" + base64.urlsafe_b64encode(zlib.compress(bruto, 9)).decode("ascii")


def uz(s, padrao=None):
    s = s or ""
    try:
        if s.startswith("z:"):
            return json.loads(zlib.decompress(base64.urlsafe_b64decode(s[2:].encode("ascii"))).decode("utf-8"))
        return json.loads(s) if s else padrao
    except Exception:
        return padrao


def _dec(nome, r):
    d = {"_k": str(r.get("Chave"))}
    for lab, cn in tab(nome)["cols"].items():
        v = r.get(cn)
        d[lab] = "" if v is None else str(v)
    return d


def ler(nome, filtro=None, q=""):
    corpo = {"Pesquisa": q, "Ativo": "1"}
    cols = tab(nome)["cols"]
    if filtro:
        corpo["Filtro"] = dict((cols[k], [str(v)]) for k, v in filtro.items())
    url = API + "/TablesMaestro%d/lista" % tab(nome)["tid"]
    for t in range(3):
        try:
            r = requests.post(url, headers=H(), json=corpo, timeout=60)
            j = r.json()
            if isinstance(j, dict) and j.get("erro"):
                raise Falha(str(j.get("erro"))[:120])
            out = [_dec(nome, x) for x in (j.get("root") or [])]
            if filtro:
                out = [x for x in out if all(str(x.get(k, "")) == str(v) for k, v in filtro.items())]
            return out
        except Falha:
            raise
        except Exception as e:
            if t == 2:
                raise Falha("Nao consegui ler %s (%s)" % (tab(nome)["titulo"], str(e)[:80]))
            time.sleep(0.7 * (t + 1))


def _valor_coluna(v):
    if isinstance(v, (dict, list)):
        return z(v)
    if v is None:
        return ""
    if isinstance(v, float):
        return ("%.6f" % v).rstrip("0").rstrip(".")
    return str(v)


def gravar(nome, d, chave=""):
    cols = tab(nome)["cols"]
    row = {"Chave": str(chave or "")}
    for k, v in d.items():
        if k in cols:
            row[cols[k]] = _valor_coluna(v)
    url = API + "/TablesMaestro%d" % tab(nome)["tid"]
    try:
        r = requests.put(url, headers=H(), json={"TTableMaestro": row}, timeout=60)
    except Exception as e:
        raise Falha("Nao consegui gravar em %s (%s)" % (tab(nome)["titulo"], str(e)[:80]))
    txt = (r.text or "").strip().strip('"')
    if r.status_code != 200 or not txt.isdigit():
        raise Falha("Gravacao recusada em %s: %s" % (tab(nome)["titulo"], txt[:120]))
    return txt


def apagar(nome, chave):
    r = requests.delete(API + "/TablesMaestro%d" % tab(nome)["tid"], headers=H(), json={"Chave": str(chave)}, timeout=60)
    return r.status_code == 200


# ------------------------------------------------------------ configuracao
def cfg_todas():
    if "cfg" not in _CACHE:
        d = {}
        for r in ler("config"):
            if r.get("chave"):
                d[r["chave"]] = {"_k": r["_k"], "v": uz(r.get("valor_json"), None)}
        _CACHE["cfg"] = d
    return _CACHE["cfg"]


def cfg(chave, padrao=None):
    reg = cfg_todas().get(chave)
    return reg["v"] if reg else padrao


def cfg_set(chave, valor, ator="sistema"):
    reg = cfg_todas().get(chave)
    k = gravar("config", {"chave": chave, "valor_json": valor, "alterado_por": str(ator), "alterado_em": agora_txt()}, reg["_k"] if reg else "")
    cfg_todas()[chave] = {"_k": k, "v": valor}
    return k


# ------------------------------------------------------------ cifra simetrica (ofusca senhas no Table)
def _keystream(n, salt):
    out = b""
    i = 0
    base = NX["segredo"].encode() + b"|" + salt
    while len(out) < n:
        out += hashlib.sha256(base + b"|" + str(i).encode()).digest()
        i += 1
    return out[:n]


def cifrar(texto):
    if texto is None or texto == "":
        return ""
    salt = hashlib.sha256((NX["segredo"] + "salt").encode()).digest()[:8]
    dados = str(texto).encode("utf-8")
    ks = _keystream(len(dados), salt)
    cif = bytes(a ^ b for a, b in zip(dados, ks))
    mac = hmac.new(NX["segredo"].encode(), cif, hashlib.sha256).digest()[:8]
    return "c:" + base64.urlsafe_b64encode(salt + mac + cif).decode("ascii")


def decifrar(blob):
    blob = blob or ""
    if not blob.startswith("c:"):
        return blob
    try:
        raw = base64.urlsafe_b64decode(blob[2:].encode("ascii"))
        salt, mac, cif = raw[:8], raw[8:16], raw[16:]
        if not hmac.compare_digest(mac, hmac.new(NX["segredo"].encode(), cif, hashlib.sha256).digest()[:8]):
            return ""
        ks = _keystream(len(cif), salt)
        return bytes(a ^ b for a, b in zip(cif, ks)).decode("utf-8")
    except Exception:
        return ""


# ------------------------------------------------------------ acesso (ticket)
def assinar(msg):
    return hmac.new(NX["segredo"].encode(), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def ticket_ok(tk):
    p = str(tk or "").split("|")
    if len(p) != 4 or not p[2].isdigit():
        raise Falha("Acesso negado: abra o DeskMail pelo menu do Painel.")
    if not hmac.compare_digest(assinar("|".join(p[:3])), p[3]):
        raise Falha("Acesso negado: ticket invalido.")
    if int(p[2]) < time.time():
        raise Falha("Sua sessao expirou. Feche e abra o DeskMail de novo.")
    return p[0], p[1]


def operador_atual():
    op, perfil = ticket_ok(B.get("ticket"))
    return {"op": op, "perfil": perfil, "admin": perfil == "4"}


def hmac_interno(etiqueta):
    return hmac.new(NX["segredo"].encode(), etiqueta.encode(), hashlib.sha256).hexdigest()


# ------------------------------------------------------------ utilidades
def email_ok(e):
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(e or "").strip()))


def sig_uid(uid):
    return hmac.new(NX["segredo"].encode(), ("uid|" + str(uid)).encode(), hashlib.sha256).hexdigest()[:12]


def uid_novo():
    import uuid
    return uuid.uuid4().hex[:16]


def resposta_ok(**k):
    k["ok"] = "S"
    k.setdefault("erro", "")
    k["ms"] = int((time.time() - T0) * 1000)
    return k


def tempo_esgotando(limite=140):
    return (time.time() - T0) > limite
