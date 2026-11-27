# -*- coding: utf-8 -*-
"""R27: executa o backend da Calculadora LOCALMENTE (mesmo codigo do Maestro) contra o ambiente real, SO LEITURA
(TID=0: nenhuma gravacao possivel). Testa as acoes e as negativas de acesso.
Uso: python r27_calc_teste_local.py [iagentics|hmg]"""
import os, sys, json, time, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
AMB = sys.argv[1] if len(sys.argv) > 1 else "iagentics"
A = Amb(AMB); A.login()
SEG = "t" * 64
CODE = (open(os.path.join(AQUI, "r27_calc_backend.py"), encoding="utf-8").read()
        .replace("__SELF_CHAVE__", "0").replace("__PREFIXO__", A.prefixo).replace("__SEGREDO__", SEG)
        .replace("__OPERADORES__", "4").replace("__CALC_TID__", "0"))
COMP = compile(CODE, "calc", "exec")

def ticket(op="4", exp=None, seg=SEG):
    m = "%s|%d" % (op, exp or int(time.time()) + 3600)
    return m + "|" + hmac.new(seg.encode(), m.encode(), hashlib.sha256).hexdigest()

def run(p):
    g = {"memoria": {"BEGIN_init": p, "PARSE_Authorization": {"Authorization": A.tok}}}
    t = time.time(); exec(COMP, g)
    return g["resultado"], round(time.time() - t, 1)

falhas = []
def ok(cond, txt):
    print(("  OK   " if cond else "  FALHA ") + txt)
    if not cond:
        falhas.append(txt)

TK = ticket()
print("== negativas")
for nome, p in (("sem ticket", {"acao": "inicio"}), ("ticket adulterado", {"acao": "inicio", "ticket": TK[:-2] + "00"}),
                ("ticket expirado", {"acao": "inicio", "ticket": ticket(exp=int(time.time()) - 5)}),
                ("operador nao autorizado", {"acao": "inicio", "ticket": ticket(op="999")}),
                ("segredo errado", {"acao": "inicio", "ticket": ticket(seg="x" * 64)}),
                ("acao desconhecida", {"acao": "apagar", "ticket": TK}),
                ("chave invalida", {"acao": "amostra", "chave": "1;DROP", "ticket": TK}),
                ("salvar sem Table", {"acao": "salvar_config", "config": {"preco_ia": 1}, "ticket": TK}),
                ("preco negativo", {"acao": "salvar_config", "config": {"preco_ia": -1}, "ticket": TK})):
    r, s = run(p); ok(r.get("ok") == "N", "%s -> %s" % (nome, r.get("erro")))

print("== inicio")
r, s = run({"acao": "inicio", "ticket": TK})
ok(r.get("ok") == "S" and r["maestros"], "inicio %.1fs: %d Maestros, plano=%s" % (s, len(r.get("maestros") or []), r.get("plano")))
print("== tempo_real")
r, s = run({"acao": "tempo_real", "ticket": TK})
ok(r.get("ok") == "S", "tempo_real %.1fs, foto_gravada=%s (esperado False sem Table)" % (s, r.get("foto_gravada")))
ok(r.get("foto_gravada") is False, "nenhuma gravacao sem Table")
soma = 0
for m in r.get("maestros") or []:
    soma += m.get("total") or 0
    print("   %-6s %-44s total=%-6s hoje=%-3s%s ritmo/dia=%-7s fonte=%s" % (m["chave"], ascii(m["nome"])[:44], m.get("total"), m.get("hoje"), "+" if m.get("hoje_mais") else " ",
          ("%.1f" % m["ritmo_dia"]) if m.get("ritmo_dia") is not None else "-", m.get("fonte")))
pl = r.get("plano") or {}
print("   soma dos totais=%d | plataforma: contratado=%s consumo=%s" % (soma, pl.get("contratado"), pl.get("consumo")))
ok(isinstance(pl.get("contratado"), int) and isinstance(pl.get("consumo"), int), "rodape lido (contratado/consumo)")
print("== ia_resumo")
r, s = run({"acao": "ia_resumo", "ticket": TK})
ok(r.get("ok") == "S", "ia_resumo %.1fs" % s)
for m in r.get("maestros") or []:
    if m["pontos"]:
        print("   %-6s %-42s pontos=%d amostra=%s/%s ia/exec=%.2f..%.2f por_acao=%s" % (m["chave"], ascii(m["nome"])[:42], m["pontos"], m.get("lidas"), m.get("amostra"),
              m.get("ia_por_execucao_min") or 0, m.get("ia_por_execucao_max") or 0, ascii([(p["acao"], p["execucoes"], p["ia_min"]) for p in m.get("por_acao") or []])[:300]))
json.dump(r, open(os.path.join(AQUI, "r27_ia_resumo_%s.json" % AMB), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("== amostra / analisar")
if AMB == "iagentics":
    r, s = run({"acao": "amostra", "chave": "8238", "ticket": TK})
    ok(r.get("ok") == "S", "amostra 8238 %.1fs: %s" % (s, ascii([(e["quando"], e["acao"], e["ia_min"], e["ia_max"]) for e in r.get("execucoes") or []][:6])))
    r, s = run({"acao": "analisar", "chave": "8495", "ticket": TK})
    ok(r.get("ok") == "S" and r["ia"]["pontos"] >= 4, "analisar 8495: pontos=%s acoes IA=%s" % (r.get("ia", {}).get("pontos"), sorted(r.get("ia_por_acao") or {})))
print("FALHAS:", len(falhas), falhas)
