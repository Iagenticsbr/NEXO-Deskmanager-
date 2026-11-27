"""IAG-32 deploy: injeta _normalizar_data_br (aninhada) no PARSE_App do 8238 e
liga na validacao do submit_rc e no mia_chat (+ regra no prompt da MIA).
Uso: python iag32_deploy.py            (dry-run: valida compile + mostra difs)
     python iag32_deploy.py --apply    (deploy real com backup + verificacao)
"""
import sys, os, json, re
from dm_deploy import pull, backup, put

APPLY = "--apply" in sys.argv
CHAVE = "8238"
BLOCO = "PARSE_App"

# ---- 1. extrai o corpo da funcao do modulo testado (fonte unica da verdade) ----
src = open("iag32_datebr.py", encoding="utf-8").read()
ini = src.index("def normalizar_data_br(")
fim = src.index("\n\n# ----")
corpo = src[ini:fim].rstrip("\n")
# renomeia para _normalizar_data_br (nome interno) e re-indenta +4 espacos (nested em portal_rc_app)
corpo = corpo.replace("def normalizar_data_br(", "def _normalizar_data_br(", 1)
FUNC = "\n".join(("    " + ln if ln.strip() else "") for ln in corpo.split("\n"))

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
code = by[BLOCO]["jsonata"]
assert "#python" in code.split("\n", 1)[0], "esperava #python na 1a linha"
assert "_normalizar_data_br" not in code, "funcao ja existe (ja aplicado?)"

# ---- 2. insere a funcao logo apos a definicao de parse_decimal (ancora unica) ----
anc = "    UNIDADES_VALIDAS = ["
assert code.count(anc) == 1, "ancora UNIDADES_VALIDAS nao unica"
code = code.replace(anc, FUNC + "\n" + anc, 1)

# ---- 3. submit_rc: usa a normalizacao BR na data de necessidade ----
anc_sub = '''            try:
                pd = datetime.strptime(need, "%Y-%m-%d").date()
                if pd < date.today(): raise ValueError("A data de necessidade não pode estar no passado")
            except ValueError as exc:
                if "passado" in str(exc): raise
                raise ValueError("Data de necessidade inválida")'''
novo_sub = '''            _nd = _normalizar_data_br(need)
            if _nd.get("ok") == "ambigua":
                raise ValueError("Data de necessidade ambígua. Confirme: " + _nd.get("confirmar", "") + " (ou " + _nd.get("alt", "") + "). Use dd/mm/aaaa.")
            if _nd.get("ok") is not True:
                raise ValueError(_nd.get("erro") or "Data de necessidade inválida")
            need = _nd["data"]'''
assert code.count(anc_sub) == 1, "ancora submit date nao unica"
code = code.replace(anc_sub, novo_sub, 1)

# ---- 4. mia_chat: regra no prompt (dd/mm/aaaa e 'hoje') ----
anc_prompt = 'data_necessidade(AAAA-MM-DD, nao passado), centro_custo, justificativa, autocategoria. "'
novo_prompt = ('data_necessidade, centro_custo, justificativa, autocategoria. "\n'
    '            "DATAS: o usuario fala em pt-BR no formato dd/mm/aaaa (NUNCA mm/dd); hoje e " + hoje + ". '
    'Entenda \\"hoje\\", \\"amanha\\", \\"sexta que vem\\", \\"daqui a 3 dias\\", \\"25 de outubro\\". '
    'Devolva data_necessidade sempre em AAAA-MM-DD e nunca no passado; se o dia e o mes forem ambiguos (ex.: 05/06), '
    'faca 1 pergunta confirmando a data por extenso antes de preencher. "')
assert code.count(anc_prompt) == 1, "ancora prompt data_necessidade nao unica"
code = code.replace(anc_prompt, novo_prompt, 1)

# ---- 5. mia_chat: pos-processa a data preenchida (normaliza + confirma ambigua) ----
anc_fill = '            campos["unidade"] = norm_unidade(campos.get("unidade"))\n            return {"ok": True, "tipo": "preenchido", "resumo": str(parsed.get("resumo", "")), "campos": campos}'
novo_fill = ('            campos["unidade"] = norm_unidade(campos.get("unidade"))\n'
    '            _dn = _normalizar_data_br(str(campos.get("data_necessidade", "")))\n'
    '            if _dn.get("ok") == "ambigua":\n'
    '                return {"ok": True, "tipo": "pergunta", "mensagem": "So confirmando a data de necessidade: voce quis dizer " + _dn.get("confirmar", "") + "? (se nao, me diga a data no formato dd/mm/aaaa)"}\n'
    '            if _dn.get("ok") is True:\n'
    '                campos["data_necessidade"] = _dn["data"]\n'
    '            elif str(campos.get("data_necessidade", "")).strip():\n'
    '                return {"ok": True, "tipo": "pergunta", "mensagem": _dn.get("erro") or "Nao entendi a data de necessidade. Use dd/mm/aaaa (ex.: 25/10/2026)."}\n'
    '            return {"ok": True, "tipo": "preenchido", "resumo": str(parsed.get("resumo", "")), "campos": campos}')
assert code.count(anc_fill) == 1, "ancora preenchido nao unica"
code = code.replace(anc_fill, novo_fill, 1)

# ---- 6. valida compile ----
pysrc = code.split("\n", 1)[1]  # remove a 1a linha '#python,resultado!'
compile(pysrc, "PARSE_App", "exec")
print("compile() OK | PARSE_App %d -> %d bytes (+%d)" % (len(by[BLOCO]["jsonata"]), len(code), len(code) - len(by[BLOCO]["jsonata"])))

by[BLOCO]["jsonata"] = code
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs
print("blocos alterados:", difs)

if not APPLY:
    print("DRY-RUN (use --apply para gravar)")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-32-8238")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
assert {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"] == code, "verificacao pos-PUT falhou"
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
