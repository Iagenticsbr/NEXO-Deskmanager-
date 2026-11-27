# -*- coding: utf-8 -*-
"""R38: backend real local -> conectar destino com chaves do ambiente (env DST_OP/DST_AMB, nao gravadas).
Esperado: prefixo errado = recusa clara na conexao; prefixo certo = conecta (so leitura no destino)."""
import os, sys, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import _dm_conn, hmac as _hm, hashlib as _hl
AQUI = os.path.dirname(os.path.abspath(__file__))
SEG = "s" * 64
CODE = (open(os.path.join(AQUI, "r20_migrador_backend.py"), encoding="utf-8").read().replace("__SELF_CHAVE__", "8923")
        .replace("__PREFIXO_ORIGEM__", _dm_conn.PREFIXO).replace("__SEGREDO__", SEG).replace("__OPERADORES__", "4").replace("__MGR_TID__", "43"))
_m = "4|%d" % (int(time.time()) + 3600); TICKET = _m + "|" + _hm.new(SEG.encode(), _m.encode(), _hl.sha256).hexdigest()
TOK = _dm_conn.login()
def run(p):
    g = {"memoria": {"BEGIN_init": dict(p, ticket=TICKET), "PARSE_Authorization": {"Authorization": TOK}}}
    exec(compile(CODE, "backend", "exec"), g); return g["resultado"]
for pre in sys.argv[1:]:
    r = run({"acao": "conectar", "lado": "destino", "prefixo": pre, "chave_operador": os.environ["DST_OP"], "chave_ambiente": os.environ["DST_AMB"]})
    print(pre, "->", {k: v for k, v in r.items() if k not in ("token",)} if isinstance(r, dict) else r)
