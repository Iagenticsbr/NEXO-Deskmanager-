"""IAG-32: normalizacao de datas BR. Funcao PURA (stdlib only) que sera ANINHADA
dentro de portal_rc_app(memoria) no PARSE_App do 8238. Testada isoladamente aqui
com exatamente o mesmo corpo (so muda a indentacao ao injetar).

Contrato de retorno (dict):
  {"ok": True,  "data": "AAAA-MM-DD"}                      -> interpretada sem ambiguidade
  {"ok": "ambigua", "opcoes": ["AAAA-MM-DD","AAAA-MM-DD"],
   "confirmar": "5 de junho de 2026" , "alt": "6 de maio de 2026"}  -> MIA confirma por extenso
  {"ok": False, "erro": "..."}                             -> invalida/passado -> orienta
Entrada vazia -> {"ok": False, "erro": "vazio"} (chamador decide se e obrigatorio).

Regras:
- Padrao de interpretacao: dd/mm/aaaa (nunca mm/dd).
- Aceita separadores / - .  e espacos.
- Ano com 2 digitos -> 2000+aa.
- Ano omitido -> proximo ano em que a data nao esteja no passado (hoje inclusive).
- "25 de outubro" / "25 outubro" / "outubro" por extenso (pt-BR).
- relativas: hoje, amanha, depois de amanha, daqui a N dias, N dias, semana que vem,
  proxima semana, <diadasemana> que vem / proximo(a) <diadasemana>.
- Ambigua: dd/mm em que BOTH dd<=12 e mm<=12 e dd!=mm e nenhum ano informado -> confirma.
- Passado -> erro orientando.
"""
from datetime import datetime, date, timedelta


def normalizar_data_br(texto, hoje=None):
    import re
    import unicodedata
    if hoje is None:
        hoje = date.today()

    def _sa(s):  # strip acentos + lower
        s = unicodedata.normalize("NFKD", str(s or ""))
        return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()

    def _ext(d, incluir_ano=True):  # data -> "5 de junho de 2026"
        meses = ["", "janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho",
                 "agosto", "setembro", "outubro", "novembro", "dezembro"]
        base = str(d.day) + " de " + meses[d.month]
        return base + (" de " + str(d.year) if incluir_ano else "")

    def _mk(dia, mes, ano):
        try:
            return date(ano, mes, dia)
        except ValueError:
            return None

    MESES = {"janeiro": 1, "jan": 1, "fevereiro": 2, "fev": 2, "marco": 3, "mar": 3,
             "abril": 4, "abr": 4, "maio": 5, "mai": 5, "junho": 6, "jun": 6,
             "julho": 7, "jul": 7, "agosto": 8, "ago": 8, "setembro": 9, "set": 9,
             "outubro": 10, "out": 10, "novembro": 11, "nov": 11, "dezembro": 12, "dez": 12}
    DIAS_SEM = {"domingo": 6, "segunda": 0, "terca": 1, "quarta": 2, "quinta": 3,
                "sexta": 4, "sabado": 5}

    bruto = str(texto or "").strip()
    if not bruto:
        return {"ok": False, "erro": "vazio"}
    # ja em ISO AAAA-MM-DD?
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", bruto)
    if m:
        d = _mk(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        if not d:
            return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa (ex.: 25/10/2026)."}
        if d < hoje:
            return {"ok": False, "erro": "A data (" + _ext(d) + ") esta no passado. Informe uma data futura no formato dd/mm/aaaa."}
        return {"ok": True, "data": d.strftime("%Y-%m-%d")}

    t = _sa(bruto)

    # ---- relativas ----
    if t in ("hoje",):
        return {"ok": True, "data": hoje.strftime("%Y-%m-%d")}
    if t in ("amanha", "amanha.",):
        return {"ok": True, "data": (hoje + timedelta(days=1)).strftime("%Y-%m-%d")}
    if t in ("depois de amanha", "depois amanha"):
        return {"ok": True, "data": (hoje + timedelta(days=2)).strftime("%Y-%m-%d")}
    m = re.search(r"daqui\s+a\s+(\d{1,4})\s*dias?", t) or re.search(r"em\s+(\d{1,4})\s*dias?", t) or re.fullmatch(r"(\d{1,4})\s*dias?", t)
    if m:
        n = int(m.group(1))
        if n <= 0:
            return {"ok": False, "erro": "Informe um numero de dias maior que zero."}
        return {"ok": True, "data": (hoje + timedelta(days=n)).strftime("%Y-%m-%d")}
    if t in ("semana que vem", "proxima semana", "semana vem"):
        return {"ok": True, "data": (hoje + timedelta(days=7)).strftime("%Y-%m-%d")}
    # <dia> que vem / proximo(a) <dia>
    for nome, idx in DIAS_SEM.items():
        if re.search(r"\b" + nome + r"\b", t) and ("que vem" in t or "proxim" in t):
            delta = (idx - hoje.weekday() + 7) % 7
            if delta == 0:
                delta = 7  # nunca hoje
            # "que vem" = semana seguinte: se a proxima ocorrencia ainda cai nesta
            # semana (antes do proximo domingo), empurra +7. "proximo <dia>" = a
            # ocorrencia mais proxima.
            if "que vem" in t:
                dias_ate_domingo = (6 - hoje.weekday()) % 7  # ate o fim desta semana
                if delta <= dias_ate_domingo:
                    delta += 7
            return {"ok": True, "data": (hoje + timedelta(days=delta)).strftime("%Y-%m-%d")}

    # ---- por extenso: "25 de outubro [de 2026]" / "25 outubro" / "outubro" ----
    m = re.search(r"(\d{1,2})\s*(?:de\s+)?([a-z]+)(?:\s+(?:de\s+)?(\d{2,4}))?", t)
    if m and _sa(m.group(2)) in MESES:
        dia = int(m.group(1)); mes = MESES[_sa(m.group(2))]
        if m.group(3):
            ano = int(m.group(3)); ano = ano + 2000 if ano < 100 else ano
            d = _mk(dia, mes, ano)
            if not d:
                return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa (ex.: 25/10/2026)."}
            if d < hoje:
                return {"ok": False, "erro": "A data (" + _ext(d) + ") esta no passado. Informe uma data futura."}
            return {"ok": True, "data": d.strftime("%Y-%m-%d")}
        # sem ano: escolhe proximo ano nao-passado
        d = _mk(dia, mes, hoje.year)
        if not d:
            return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa (ex.: 25/10/2026)."}
        if d < hoje:
            d = _mk(dia, mes, hoje.year + 1) or d
        return {"ok": True, "data": d.strftime("%Y-%m-%d")}

    # ---- numerica dd/mm[/aa[aa]] com / - . ou espaco ----
    m = re.fullmatch(r"(\d{1,2})\s*[/\-. ]\s*(\d{1,2})(?:\s*[/\-. ]\s*(\d{2,4}))?", t)
    if m:
        a = int(m.group(1)); b = int(m.group(2)); ano_s = m.group(3)
        if ano_s:
            ano = int(ano_s); ano = ano + 2000 if ano < 100 else ano
            d = _mk(a, b, ano)  # dd/mm/aaaa fixo
            if not d:
                return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa (ex.: 25/10/2026)."}
            if d < hoje:
                return {"ok": False, "erro": "A data (" + _ext(d) + ") esta no passado. Informe uma data futura no formato dd/mm/aaaa."}
            return {"ok": True, "data": d.strftime("%Y-%m-%d")}
        # sem ano -> interpreta dd/mm, ano = proximo nao-passado
        def _com_ano(dia, mes):
            dd = _mk(dia, mes, hoje.year)
            if dd and dd < hoje:
                dd = _mk(dia, mes, hoje.year + 1) or dd
            return dd
        d1 = _com_ano(a, b)  # leitura padrao dd/mm
        # ambiguidade: ambos <=12, diferentes, e a leitura trocada (mm/dd) tambem e valida
        if a <= 12 and b <= 12 and a != b:
            d2 = _com_ano(b, a)
            if d1 and d2:
                return {"ok": "ambigua",
                        "opcoes": [d1.strftime("%Y-%m-%d"), d2.strftime("%Y-%m-%d")],
                        "confirmar": _ext(d1), "alt": _ext(d2)}
        if not d1:
            return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa (ex.: 25/10/2026)."}
        return {"ok": True, "data": d1.strftime("%Y-%m-%d")}

    return {"ok": False, "erro": "Nao entendi a data. Use dd/mm/aaaa (ex.: 25/10/2026) ou algo como \"amanha\", \"daqui a 3 dias\" ou \"25 de outubro\"."}


# ---------------------------------------------------------------- testes
if __name__ == "__main__":
    H = date(2026, 10, 7)  # quarta-feira
    casos = [
        ("25/10", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("25/10/26", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("25-10-2026", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("25.10.2026", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("25 de outubro", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("25 outubro", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),
        ("5 de junho de 2027", lambda r: r["ok"] is True and r["data"] == "2027-06-05"),
        ("amanha", lambda r: r["ok"] is True and r["data"] == "2026-10-08"),
        ("amanhã", lambda r: r["ok"] is True and r["data"] == "2026-10-08"),
        ("depois de amanha", lambda r: r["ok"] is True and r["data"] == "2026-10-09"),
        ("daqui a 3 dias", lambda r: r["ok"] is True and r["data"] == "2026-10-10"),
        ("em 10 dias", lambda r: r["ok"] is True and r["data"] == "2026-10-17"),
        ("sexta que vem", lambda r: r["ok"] is True and r["data"] == "2026-10-16"),  # proxima sexta
        ("semana que vem", lambda r: r["ok"] is True and r["data"] == "2026-10-14"),
        ("05/06", lambda r: r["ok"] == "ambigua" and set(r["opcoes"]) == {"2027-06-05", "2027-05-06"}),
        ("05/10/2027", lambda r: r["ok"] is True and r["data"] == "2027-10-05"),  # 5 de out, nunca 10 de mai
        ("05/10/2026", lambda r: r["ok"] is False),  # 5/out/2026 ja passou (hoje=07/10/2026) -> orienta
        ("25/13", lambda r: r["ok"] is False),  # mes invalido
        ("30/02/2026", lambda r: r["ok"] is False),  # dia invalido
        ("01/01/2020", lambda r: r["ok"] is False),  # passado
        ("ontem", lambda r: r["ok"] is False),  # nao suportado -> orienta
        ("", lambda r: r["ok"] is False and r["erro"] == "vazio"),
        ("2026-10-25", lambda r: r["ok"] is True and r["data"] == "2026-10-25"),  # ISO passthrough
        ("13/05", lambda r: r["ok"] is True and r["data"] == "2027-05-13"),  # 13>12 => nao ambiguo, dd/mm
        ("10/10", lambda r: r["ok"] is True),  # a==b => nao ambiguo
    ]
    falhas = 0
    for entrada, pred in casos:
        r = normalizar_data_br(entrada, hoje=H)
        ok = False
        try:
            ok = pred(r)
        except Exception as e:
            ok = False
        print(("PASS" if ok else "FALHA"), repr(entrada), "->", r)
        if not ok:
            falhas += 1
    print("\n%d/%d testes OK" % (len(casos) - falhas, len(casos)))
    import sys
    sys.exit(1 if falhas else 0)
