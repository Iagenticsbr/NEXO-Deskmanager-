# -*- coding: utf-8 -*-
"""IAG-321 (2a parte): MIA /spend com menu de filtros. So o PARSE_MiaComando do 8545 (hmg).
/spend sozinho mostra os filtros em cartoes clicaveis (tipo "insights", que o chat do NEXO ja desenha).
/spend periodo | /spend usuario | /spend area | /spend categoria  -> lista as opcoes do escopo com total
/spend area TI 30d | /spend categoria hardware | /spend usuario "Ana Souza" mes  -> spend filtrado
/spend ti (sem palavra-chave) procura no nome do solicitante, depois na area (centro de custo), depois na categoria.
E-mail so entra quando o texto tem @ (corrige /spend ti casando com @iagenticsbr.com).
Le live2/8545/PARSE_MiaComando.txt e grava novo2/PARSE_MiaComando.txt."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live2", "8545", "PARSE_MiaComando.txt"), encoding="utf-8").read()
assert "IAG-SPEND-USUARIO" in src and "IAG-SPEND-FILTROS" not in src


def troca(a, b):
    global src
    assert src.count(a) == 1, ("ancora", src.count(a), a[:70])
    src = src.replace(a, b)


# 1) le o tipo de filtro (area / usuario / categoria / periodo / menu), o valor e o periodo
troca('''   filtro_usu = ""
   if sub and sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    resto_per, filtro_usu = _sep_per_usu(resto_per)
   if not sub:
''', '''   filtro_usu = ""
   # IAG-SPEND-FILTROS: /spend sozinho mostra os filtros; /spend area|usuario|categoria X; valor entre aspas e literal
   filtro_dim = ""
   filtro_val = ""
   modo_sp = ""
   DIMS_K = ("usuario", "area", "categoria")
   if sub and sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    def _modo(txt):
     tn = _sa(txt)
     for _k, _ps in (("area", ("centro de custo ", "centro de custo", "centros de custo", "areas", "area ", "area", "cc ", "cc", "setor ", "setor")),
                     ("usuario", ("usuarios", "usuario ", "usuario", "solicitantes", "solicitante ", "solicitante", "user ", "user")),
                     ("categoria", ("categorias", "categoria ", "categoria", "cat ")),
                     ("periodo", ("periodos", "periodo", "filtros", "filtro"))):
      for _p in _ps:
       if tn == _p.strip():
        return _k, ""
       if _p.endswith(" ") and tn.startswith(_p):
        return _k, txt.strip()[len(_p.strip()):].strip()
     return "", txt.strip()
    modo_sp, _rp = _modo(resto_per)
    if not modo_sp and _rp and not _rp.startswith('"'):
     _pp, _rr = _sep_per_usu(_rp)
     if _pp and _rr:
      _m2, _r2 = _modo(_rr)
      if _m2 in DIMS_K:
       modo_sp, _rp = _m2, (_r2 + " " + _pp).strip()
    if modo_sp == "periodo" and _rp:
     modo_sp = ""
    _lit = ""
    _mq = _re.match(r'^"([^"]+)"\\s*(.*)$', _rp) or _re.match(r'^(.*?)\\s*"([^"]+)"$', _rp)
    if _mq and modo_sp in DIMS_K:
     if _rp.startswith('"'):
      _lit, _rp = _mq.group(1), _mq.group(2)
     else:
      _lit, _rp = _mq.group(2), _mq.group(1)
    if _lit:
     resto_per, filtro_val = _rp, _lit
     if resto_per and _periodo(resto_per) is None:
      resto_per, _v2 = _sep_per_usu(resto_per)
      filtro_val = (filtro_val + " " + _v2).strip()
    else:
     resto_per, filtro_val = _sep_per_usu(_rp)
    filtro_dim = modo_sp if modo_sp in DIMS_K else ""
    if not modo_sp and not _rp:
     modo_sp = "menu"
   def _card(titulo, texto, c, tom=""):
    return {"titulo": titulo, "texto": texto, "perg": c, "tom": tom}
   def _q(v):
    return '"%s"' % str(v).replace('"', "'")
   def _cc(p):
    return str(p["_rows"][0].get("Campo31", "")).strip() if p["_rows"] else ""
   DIMS = {"usuario": ("solicitante", "solicitantes", lambda p: str(p["solicitante"] or "").strip()),
           "area": ("área", "áreas (centro de custo)", _cc),
           "categoria": ("categoria", "categorias", lambda p: str(p["categoria"] or "").strip())}
   if not sub:
''')

# 2) menu e listas de opcoes, antes do calculo do spend
troca('''   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    per = _periodo(resto_per)
''', '''   elif modo_sp == "menu":
    res = {"tipo": "insights", "resposta": "**Spend** · escolha como quer filtrar. Também dá para digitar direto: **/spend 30d**, **/spend rodrigo**, **/spend ti**, **/spend area TI mes**.",
     "itens": [_card("Geral", "Todo o spend do seu escopo, sem filtro.", "/spend tudo"),
               _card("Por período", "Últimos 30 ou 90 dias, mês, mês passado, trimestre ou ano.", "/spend periodo"),
               _card("Por solicitante", "Spend das RCs de uma pessoa.", "/spend usuario"),
               _card("Por área", "Spend por centro de custo da RC.", "/spend area"),
               _card("Por categoria", "Spend por categoria de compra.", "/spend categoria")]}
   elif modo_sp == "periodo":
    res = {"tipo": "insights", "resposta": "**Spend por período** · escolha um, ou digite outro (ex.: **/spend setembro**, **/spend 01/09/2026 a 30/09/2026**).",
     "itens": [_card("Últimos 30 dias", "", "/spend 30d"), _card("Últimos 90 dias", "", "/spend 90d"), _card("Este mês", "", "/spend mes"),
               _card("Mês passado", "", "/spend mes passado"), _card("Trimestre atual", "", "/spend trimestre"), _card("Este ano", "", "/spend ano")]}
   elif filtro_dim and not filtro_val:
    per_l = _periodo(resto_per) if resto_per else (None, None, "todo o período")
    if per_l is None:
     res = {"tipo": "info", "resposta": "Não entendi o período **%s**. Exemplos: **30d**, **mes**, **ano**, **setembro**." % resto_per}
    else:
     i_l = per_l[0].strftime("%Y-%m-%d") if per_l[0] else ""
     f_l = per_l[1].strftime("%Y-%m-%d") if per_l[1] else ""
     agg = {}
     for p in _pacotes(_escopo_rcs()):
      d10 = str(p["data"] or "")[:10]
      if p["etapa"].startswith("Reprovada") or (i_l and not (d10 and i_l <= d10 <= f_l)):
       continue
      k = DIMS[filtro_dim][2](p)
      if not k:
       continue
      e = agg.setdefault(k, [0.0, 0])
      e[0] += p["valor"]
      e[1] += 1
     ords = sorted(agg.items(), key=lambda z: -z[1][0])
     rot = {"usuario": "solicitante", "area": "área (centro de custo)", "categoria": "categoria"}[filtro_dim]
     suf = (" " + resto_per) if resto_per else ""
     if not ords:
      res = {"tipo": "info", "resposta": "Não há RCs com %s no seu escopo no período **%s**." % (rot, per_l[2])}
     else:
      res = {"tipo": "insights", "resposta": "**Spend por %s** · período: **%s** · %d opção(ões). Toque em uma para ver o spend%s." % (rot, per_l[2], len(ords), " (mostrando as 12 maiores)" if len(ords) > 12 else ""),
       "itens": [_card(k, "%s em %d RC(s)" % (_brl(v[0]), v[1]), "/spend %s %s%s" % (filtro_dim, _q(k), suf)) for k, v in ords[:12]]}
   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    per = _periodo(resto_per)
''')

# 3) troca o filtro so de usuario (IAG-321) pelo filtro generico: solicitante, area, categoria
i0 = src.index('''    usu_nomes = []
    if filtro_usu:
''')
FIM_USU = '''     todos = achou
     usu_nomes = sorted(set(p["solicitante"] or "(sem nome)" for p in achou))
'''
i1 = src.index(FIM_USU, i0) + len(FIM_USU)
assert src.count(FIM_USU) == 1 and i1 - i0 < 2000
src = src[:i0] + '''    usu_nomes = []
    filtro_rot = ""
    dim_ok = ""
    vals_ok = []
    def _casa(txt, termo):
     c = _sa(txt)
     t = _sa(termo)
     if not c or not t:
      return False
     if c == t:
      return True
     pal = _re.sub(r"[^a-z0-9]+", " ", c).split()
     ws = _re.sub(r"[^a-z0-9]+", " ", t).split()
     return bool(ws) and all(any(x.startswith(w) for x in pal) for w in ws)
    if filtro_val:
     fv = _sa(filtro_val)
     achou = []
     if "@" in fv and filtro_dim in ("", "usuario"):
      em = fv.lstrip("@")
      achou = [p for p in todos if em and p["_rows"] and em in _sa(p["_rows"][0].get("Campo51", ""))]
      dim_ok = "usuario" if achou else ""
     else:
      for dk in ([filtro_dim] if filtro_dim else list(DIMS_K)):
       achou = [p for p in todos if _casa(DIMS[dk][2](p), filtro_val)]
       if achou:
        dim_ok = dk
        break
     if not achou:
      dks = [filtro_dim] if filtro_dim else list(DIMS_K)
      o_que = {"usuario": "o solicitante", "area": "a área", "categoria": "a categoria", "": "solicitante, área ou categoria"}[filtro_dim]
      partes = []
      for dk in dks:
       vs = sorted(set(DIMS[dk][2](p) for p in todos if DIMS[dk][2](p)))
       if vs:
        partes.append("%s disponíveis: %s" % (DIMS[dk][1][0].upper() + DIMS[dk][1][1:], ", ".join("**%s**" % n for n in vs[:6])))
      res = {"tipo": "info", "resposta": "Não encontrei %s **%s** no seu escopo." % (o_que, filtro_val) + ((" " + ". ".join(partes) + ".") if partes else "") + " Digite **/spend** para ver os filtros. Exemplos: **/spend rodrigo**, **/spend area TI 30d**, **/spend categoria hardware**."}
     todos = achou
     if dim_ok:
      vals_ok = sorted(set(DIMS[dim_ok][2](p) or "(sem nome)" for p in achou))
      filtro_rot = " · %s: **%s**" % (DIMS[dim_ok][0], ", ".join(vals_ok[:4]) + (" e mais %d" % (len(vals_ok) - 4) if len(vals_ok) > 4 else ""))
      if dim_ok == "usuario":
       usu_nomes = vals_ok
''' + src[i1:]

# 4) cabecalho e campos da resposta
troca('''    rot_usu = (" · solicitante: **%s**" % ", ".join(usu_nomes[:4]) + (" e mais %d" % (len(usu_nomes) - 4) if len(usu_nomes) > 4 else "")) if usu_nomes else ""
''', '''    rot_usu = filtro_rot
''')
troca('''     if usu_nomes:
      res["solicitante"] = ", ".join(usu_nomes)
''', '''     if dim_ok:
      res[{"usuario": "solicitante", "area": "area", "categoria": "categoria"}[dim_ok]] = ", ".join(vals_ok)
''')

# 5) ajudas
troca('''   "- **/spend** _usuário_ _período_ — o mesmo spend só das RCs de um solicitante (ex.: /spend rodrigo, /spend rodrigo 30d, /spend setembro rodrigo).\\n"
''', '''   "- **/spend** — mostra os filtros de spend: período, solicitante, área (centro de custo) e categoria.\\n"
   "- **/spend** _texto_ _período_ — spend filtrado; procura no solicitante, na área e na categoria (ex.: /spend rodrigo, /spend ti 30d, /spend setembro rodrigo).\\n"
   "- **/spend area** | **usuario** | **categoria** _valor_ — filtra só naquele campo (ex.: /spend area TI mes, /spend categoria hardware).\\n"
''')
troca('''- **/spend** _usuário_ — spend de um solicitante (ex.: **/spend rodrigo 30d**).\\n''',
      '''- **/spend** — mostra os filtros de spend (período, solicitante, área, categoria).\\n- **/spend** _texto_ — spend de um solicitante, área ou categoria (ex.: **/spend rodrigo 30d**, **/spend ti**).\\n''')

assert "{{" not in src and "filtro_usu)" not in src.replace("_sep_per_usu", "")
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo2"), exist_ok=True)
open(os.path.join(AQUI, "novo2", "PARSE_MiaComando.txt"), "w", encoding="utf-8").write(src)
print("PARSE_MiaComando novo2:", len(src))
