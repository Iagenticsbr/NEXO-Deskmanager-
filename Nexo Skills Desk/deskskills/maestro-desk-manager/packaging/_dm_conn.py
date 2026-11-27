"""Conexao com a Desk Manager (ambiente iagentics).

Le credenciais do .env local autorizado. Nao imprime segredos.
Uso:  from _dm_conn import login, api_post, api_put, api_delete, PREFIXO, HOST_API, HOST_ENV
"""
import os, json, urllib.parse, urllib.request, ssl

_ENV_PATH = os.path.join(os.path.dirname(__file__), "..", ".env")

def _load_env():
    env = {}
    with open(_ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env

_E = _load_env()
PREFIXO = _E["DESKMANAGER_PREFIXO"]
_OPERADOR = _E["DESKMANAGER_OPERADOR_KEY"]
_AMBIENTE = _E["DESKMANAGER_AMBIENTE_KEY"]

HOST_API = "https://api.desk.ms"
HOST_ENV = "https://%s.desk.ms" % PREFIXO

_ctx = ssl.create_default_context()

def _req(url, data=None, headers=None, method="POST"):
    headers = headers or {}
    body = None
    if data is not None:
        if isinstance(data, (dict,)):
            body = urllib.parse.urlencode(data).encode("utf-8")
        else:
            body = data.encode("utf-8") if isinstance(data, str) else data
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(r, context=_ctx, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")

def login():
    """Retorna o token de autenticacao (string)."""
    url = HOST_API + "/Login/autenticar"
    headers = {
        "Authorization": _OPERADOR,
        "Content-Type": "application/json",
    }
    body = json.dumps({"PublicKey": _AMBIENTE})
    raw = _req(url, data=body, headers=headers, method="POST")
    try:
        j = json.loads(raw)
    except Exception:
        return raw.strip().strip('"')
    # a API pode retornar o token direto (string) ou dentro de um objeto
    if isinstance(j, str):
        return j
    for k in ("token", "Token", "access_token", "d"):
        if isinstance(j, dict) and k in j:
            return j[k]
    return raw.strip().strip('"')

def api_post(token, endpoint, dados, extra=None, host=None):
    host = host or HOST_API
    form = {"Dados": json.dumps(dados, ensure_ascii=False)}
    if extra:
        form.update(extra)
    headers = {
        "Authorization": token,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }
    return _req(host + endpoint, data=form, headers=headers, method="POST")

def raw_post(token, endpoint, form, host=None):
    host = host or HOST_API
    headers = {
        "Authorization": token,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }
    return _req(host + endpoint, data=form, headers=headers, method="POST")

def raw_put(token, endpoint, form, host=None):
    host = host or HOST_API
    headers = {
        "Authorization": token,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }
    return _req(host + endpoint, data=form, headers=headers, method="PUT")

if __name__ == "__main__":
    t = login()
    ok = bool(t) and "erro" not in str(t).lower()
    print("LOGIN_OK" if ok else "LOGIN_FALHOU")
    print("TOKEN_LEN", len(str(t)) if t else 0)
