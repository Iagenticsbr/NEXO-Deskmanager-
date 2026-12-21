# -*- coding: utf-8 -*-
"""MIA /spend com filtro por usuario (solicitante): /spend rodrigo, /spend rodrigo 30d, /mia spend setembro rodrigo.
Muda so o PARSE_MiaComando do 8545 (hmg). Gera novo/PARSE_MiaComando.txt."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live", "8545", "PARSE_MiaComando.txt"), encoding="utf-8").read()
assert "IAG-SPEND-USUARIO" not in src


def troca(a, b):
    global src
    assert src.count(a) == 1, ("ancora", src.count(a), a[:70])
    src = src.replace(a, b)


# 1) separa periodo e usuario no texto do comando
ANC = '''   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending") and _periodo(resto_per) is None:
    res = {"tipo": "info", "resposta": "Não entendi o período **%s**. Exemplos: **/mia spend 30d**, **90 dias**, **3 meses**, **mes**, **mes passado**, **ano**, **setembro**, **2026-09** ou **01/09/2026 a 30/09/2026**." % resto_per}
   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    per = _periodo(resto_per)
'''
INI = '''   if not sub:
'''
i_anc = src.index(ANC)
i_ini = src.rindex(INI, 0, i_anc)
bloco_ajuda = src[i_ini:i_anc]
assert bloco_ajuda.count("\n") == 2, "esperava so o if not sub + a linha da ajuda"
src = src[:i_ini] + "@@SPEND_INICIO@@" + src[i_anc + len(ANC):]
troca("@@SPEND_INICIO@@", '''   # IAG-SPEND-USUARIO: o texto pode ter periodo e usuario em qualquer ordem (/spend rodrigo 30d)
   def _sep_per_usu(txt):
    tk = str(txt or "").split()
    if _periodo(" ".join(tk)) is not None:
     return " ".join(tk), ""
    for j in range(1, len(tk)):
     if _periodo(" ".join(tk[j:])) is not None:
      return " ".join(tk[j:]), " ".join(tk[:j])
    for i in range(len(tk) - 1, 0, -1):
     if _periodo(" ".join(tk[:i])) is not None:
      return " ".join(tk[:i]), " ".join(tk[i:])
    return "", " ".join(tk)
   def _sa(s):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(s or "").lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())
   filtro_usu = ""
   if sub and sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    resto_per, filtro_usu = _sep_per_usu(resto_per)
''' + bloco_ajuda + '''   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    per = _periodo(resto_per)
''')

# 2) aplica o filtro de usuario nas RCs do escopo (o resto do calculo segue igual)
troca('''    todos = _pacotes(_escopo_rcs())
    pk = [p for p in todos if _na(p["data"])]
''', '''    todos = _pacotes(_escopo_rcs())
    usu_nomes = []
    if filtro_usu:
     fu = _sa(filtro_usu).lstrip("@")
     def _bate(p):
      nome = _sa(p["solicitante"])
      mail = _sa(p["_rows"][0].get("Campo51", "")) if p["_rows"] else ""
      return all(w in nome for w in fu.split()) or (fu and fu in mail)
     achou = [p for p in todos if _bate(p)]
     if not achou:
      nomes_esc = sorted(set(p["solicitante"] for p in todos if p["solicitante"]))
      sug = ", ".join("**%s**" % n for n in nomes_esc[:8])
      res = {"tipo": "info", "resposta": "Não encontrei o solicitante **%s** no seu escopo." % filtro_usu + (" Solicitantes disponíveis: %s." % sug if sug else "") + " Exemplos: **/spend rodrigo**, **/spend rodrigo 30d**, **/spend setembro rodrigo**."}
     todos = achou
     usu_nomes = sorted(set(p["solicitante"] or "(sem nome)" for p in achou))
    pk = [p for p in todos if _na(p["data"])]
''')

# 3) cabecalho da resposta mostra o filtro; sem RC no periodo para aquele usuario
troca('''    linhas = ["**Spend no seu escopo** (RCs não reprovadas) · período: **%s**" % per[2], "- Total solicitado: **%s** em **%d** requisição(ões)" % (_brl(tot_sol), len(val))]
''', '''    rot_usu = (" · solicitante: **%s**" % ", ".join(usu_nomes[:4]) + (" e mais %d" % (len(usu_nomes) - 4) if len(usu_nomes) > 4 else "")) if usu_nomes else ""
    linhas = ["**Spend no seu escopo** (RCs não reprovadas) · período: **%s**%s" % (per[2], rot_usu), "- Total solicitado: **%s** em **%d** requisição(ões)" % (_brl(tot_sol), len(val))]
''')
troca('''    if not val:
     linhas = ["Não há requisições com valor no seu escopo no período **%s**." % per[2]]
    res = {"tipo": "spend", "periodo": per[2], "resposta": "\\n".join(linhas), "kpis": kpis, "graficos": graficos}
''', '''    if not val:
     linhas = ["Não há requisições com valor no seu escopo no período **%s**%s." % (per[2], rot_usu)]
    if res is None:
     res = {"tipo": "spend", "periodo": per[2], "resposta": "\\n".join(linhas), "kpis": kpis, "graficos": graficos}
     if usu_nomes:
      res["solicitante"] = ", ".join(usu_nomes)
''')

# 4) ajuda
troca('''   "- **/mia spend** _período_ — resumo e gráficos de spend do sistema (ex.: 30d, 3 meses, mes, ano, setembro, 01/09/2026 a 30/09/2026).\\n"
''', '''   "- **/mia spend** _período_ — resumo e gráficos de spend do sistema (ex.: 30d, 3 meses, mes, ano, setembro, 01/09/2026 a 30/09/2026).\\n"
   "- **/spend** _usuário_ _período_ — o mesmo spend só das RCs de um solicitante (ex.: /spend rodrigo, /spend rodrigo 30d, /spend setembro rodrigo).\\n"
''')
troca('''- **/mia spend** _período_ — resumo e gráficos de spend (ex.: **30d**, **3 meses**, **mes**, **ano**, **setembro**).\\n''',
      '''- **/mia spend** _período_ — resumo e gráficos de spend (ex.: **30d**, **3 meses**, **mes**, **ano**, **setembro**).\\n- **/spend** _usuário_ — spend de um solicitante (ex.: **/spend rodrigo 30d**).\\n''')

assert "{{" not in src
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
open(os.path.join(AQUI, "novo", "PARSE_MiaComando.txt"), "w", encoding="utf-8").write(src)
print("PARSE_MiaComando novo:", len(src))
