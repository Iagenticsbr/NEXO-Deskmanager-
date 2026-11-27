# =====================================================================
# NexoSpend NF - Motor de Recomendacoes (Etapa 03)
# acoes: recalcular (tela, com ticket), cron (agendado, com chave interna)
# Numeros sempre calculados aqui; o agente de IA so reescreve o texto.
# =====================================================================
from concurrent.futures import ThreadPoolExecutor

TIPOS_TXT = {"contrato": "Contrato de fornecimento", "formalizar": "Formalizar servico", "tail": "Consolidar compras pequenas",
             "consolidar": "Consolidar fornecedores", "preco": "Diferenca de preco", "volume": "Renegociar por volume"}
ACAO_TXT = {"contrato": "Volume anual com preco travado e clausula de indice", "formalizar": "MSA e SOW com teto de horas e entregas definidas",
            "tail": "Catalogo e cartao corporativo para compras abaixo de %s", "consolidar": "Concentrar em 1 a 2 fornecedores via RFQ",
            "preco": "Negociar preco-alvo no menor patamar pago", "volume": "Renegociar condicoes pelo novo volume"}
FACILIDADE = {"contrato": 1.0, "tail": 1.0, "formalizar": 0.85, "preco": 0.7, "consolidar": 0.6, "volume": 0.5}
ABERTAS = ("nova", "analise", "aceita", "execucao", "adiada")


def curto(nome, n=34):
    s = re.sub(r"(?i)\b(ltda|s\.?a\.?|eireli|me|epp|s/a|inc\.?|llc|ltd\.?|corp\.?|gmbh)\b\.?", "", str(nome or "")).strip(" .,-")
    s = " ".join(w if not w.isupper() or len(w) <= 3 else w.title() for w in s.split())
    return (s[:n - 1] + ".") if len(s) > n else s


def jaccard(a, b):
    a, b = set(a.split()), set(b.split())
    return len(a & b) / float(len(a | b)) if a and b else 0.0


def variacao_preco(ls):
    """Maior variacao de preco unitario entre itens iguais (3+ compras) do escopo."""
    grupos = {}
    for l in ls:
        if l["serv"] or l["un"] in ("SV", "") or len(l["norm"]) < 4 or l["v"] <= 0:
            continue
        grupos.setdefault((l["norm"], l["un"]), []).append(l)
    melhor = 0.0
    for g in grupos.values():
        if len(g) >= 3:
            p = [x["vd"] / x["qtd"] for x in g if x["qtd"]]
            if p and min(p) > 0:
                melhor = max(melhor, (max(p) - min(p)) / min(p))
    return melhor


def nome_mais_comum(ls, campo="fnome"):
    c = {}
    for l in ls:
        c[l[campo]] = c.get(l[campo], 0) + l["vd"]
    return max(c, key=c.get) if c else ""


def candidatos(L, Lant, forn, pref, lim, tipos, moeda):
    out = []
    lim_peq = num(pref.get("limite_compra_pequena"), 2500)
    cv_max = num(lim.get("cadencia_variacao_pct"), 60)

    def contratado(doc):
        f = forn.get(doc) or {}
        if f.get("tem_contrato") != "S":
            return False
        vig = str(f.get("contrato_vigencia") or "")
        m = re.findall(r"\d{4}-\d{2}-\d{2}", vig)
        return not (len(m) == 2 and m[1] < hoje().isoformat())

    pares = {}
    for l in L:
        pares.setdefault((l["forn"], l["cat"], l["sub"]), []).append(l)
    # 1 e 2: contrato de fornecimento / formalizar servico
    gastos = sorted(((sum(x["vd"] for x in ls), k) for k, ls in pares.items()), reverse=True)
    corte = max(1, int(math.ceil(len(gastos) * num(lim.get("contrato_top_pct"), 20) / 100.0)))
    top = set(k for _, k in gastos[:corte])
    for k, ls in pares.items():
        fdoc, cat, sub = k
        if contratado(fdoc) or sub == "Sem categoria":
            continue
        serv = sum(x["vd"] for x in ls if x["serv"]) > sum(x["vd"] for x in ls) / 2.0
        cad = cadencia([x["d"] for x in ls], cv_max)
        notas = set(x["nk"] for x in ls)
        if serv and tipos["formalizar"]["ativo"] and len(notas) >= int(num(lim.get("formalizar_notas"), 3)):
            out.append({"tipo": "formalizar", "escopo_id": "formalizar|%s|%s" % (fdoc, sub), "linhas": ls, "forns": [fdoc], "cat": cat, "sub": sub, "cad": cad})
        elif not serv and tipos["contrato"]["ativo"] and cad["recorrente"] and k in top:
            out.append({"tipo": "contrato", "escopo_id": "contrato|%s|%s" % (fdoc, sub), "linhas": ls, "forns": [fdoc], "cat": cat, "sub": sub, "cad": cad})
    # 3: compras pequenas (tail spend) por categoria
    if tipos["tail"]["ativo"]:
        por_nota = {}
        for l in L:
            por_nota.setdefault(l["nk"], []).append(l)
        cats = {}
        for nk, ls in por_nota.items():
            tot = sum(x["vd"] for x in ls)
            if 0 < tot < lim_peq:
                c = {}
                for x in ls:
                    c[x["cat"]] = c.get(x["cat"], 0) + x["vd"]
                cats.setdefault(max(c, key=c.get), []).extend(ls)
        for cat, ls in cats.items():
            if cat == "Sem categoria":
                continue
            ns = set(x["nk"] for x in ls)
            fs = set(x["forn"] for x in ls)
            if len(ns) >= int(num(lim.get("tail_notas"), 10)) and len(fs) >= int(num(lim.get("tail_fornecedores"), 3)):
                out.append({"tipo": "tail", "escopo_id": "tail||%s" % cat, "linhas": ls, "forns": sorted(fs), "cat": cat, "sub": "", "cad": cadencia([x["d"] for x in ls], cv_max)})
    # 4: consolidar fornecedores por subcategoria
    subs = {}
    for l in L:
        subs.setdefault((l["cat"], l["sub"]), []).append(l)
    if tipos["consolidar"]["ativo"]:
        for (cat, sub), ls in subs.items():
            if sub == "Sem categoria":
                continue
            pf = {}
            for x in ls:
                pf[x["forn"]] = pf.get(x["forn"], 0) + x["vd"]
            tot = sum(pf.values())
            if len(pf) < int(num(lim.get("consolidar_fornecedores"), 3)) or tot <= 0 or max(pf.values()) / tot >= num(lim.get("consolidar_lider_pct"), 60) / 100.0:
                continue
            comp = all(x["serv"] for x in ls)
            if not comp:
                fs = list(pf)
                for i in range(len(fs)):
                    for j in range(i + 1, len(fs)):
                        a = [x for x in ls if x["forn"] == fs[i]]
                        b = [x for x in ls if x["forn"] == fs[j]]
                        if any((x["ncm"] and x["ncm"] == y["ncm"]) or jaccard(x["norm"], y["norm"]) >= 0.5 for x in a[:40] for y in b[:40]):
                            comp = True
                            break
                    if comp:
                        break
            if comp:
                out.append({"tipo": "consolidar", "escopo_id": "consolidar||%s" % sub, "linhas": ls, "forns": sorted(pf), "cat": cat, "sub": sub, "cad": cadencia([x["d"] for x in ls], cv_max)})
    # 5: diferenca de preco do mesmo item
    if tipos["preco"]["ativo"]:
        itens = {}
        for l in L:
            if l["serv"] or l["un"] in ("SV", "") or len(l["norm"]) < 4 or l["v"] <= 0:
                continue
            itens.setdefault((l["norm"], l["un"]), []).append(l)
        for (norm, un), ls in itens.items():
            if len(ls) < int(num(lim.get("preco_compras"), 3)):
                continue
            p = [x["vd"] / x["qtd"] for x in ls]
            alvo = min(p)
            if alvo <= 0 or (max(p) - alvo) / alvo <= num(lim.get("preco_variacao_pct"), 15) / 100.0:
                continue
            eco = sum(max(0.0, x["vd"] / x["qtd"] - alvo) * x["qtd"] for x in ls)
            c = {}
            for x in ls:
                c[(x["cat"], x["sub"])] = c.get((x["cat"], x["sub"]), 0) + x["vd"]
            cat, sub = max(c, key=c.get)
            out.append({"tipo": "preco", "escopo_id": "preco|%s|%s" % (un, norm[:120]), "linhas": ls, "forns": sorted(set(x["forn"] for x in ls)), "cat": cat, "sub": sub,
                        "item": max(ls, key=lambda x: x["vd"])["desc"], "alvo": alvo, "pmax": max(p), "eco_calc": eco, "cad": cadencia([x["d"] for x in ls], cv_max)})
    # 6: renegociar por volume (crescimento contra o periodo anterior)
    if tipos["volume"]["ativo"]:
        atual, ant = {}, {}
        for l in L:
            atual.setdefault(l["forn"], []).append(l)
        for l in Lant:
            ant[l["forn"]] = ant.get(l["forn"], 0) + l["vd"]
        for fdoc, ls in atual.items():
            a = sum(x["vd"] for x in ls)
            p = ant.get(fdoc, 0)
            if p > 0 and (a - p) / p >= num(lim.get("volume_crescimento_pct"), 30) / 100.0:
                c = {}
                for x in ls:
                    c[(x["cat"], x["sub"])] = c.get((x["cat"], x["sub"]), 0) + x["vd"]
                cat, sub = max(c, key=c.get)
                out.append({"tipo": "volume", "escopo_id": "volume|%s|" % fdoc, "linhas": ls, "forns": [fdoc], "cat": cat, "sub": sub, "anterior": p,
                            "cresc": (a - p) / p, "cad": cadencia([x["d"] for x in ls], cv_max)})
    return out


def pontuar(c, maior, forn, pesos):
    ls = c["linhas"]
    e = c["end"]
    notas = set(x["nk"] for x in ls)
    cad = c["cad"]
    fv = math.sqrt(e / maior) if maior > 0 else 0.0
    fr = min(1.0, cad["compras"] / 12.0) * (1.0 - min(1.0, cad["cv"])) if cad["compras"] >= 3 else 0.0
    if c["tipo"] in ("contrato", "formalizar", "volume"):
        ff = min(1.0, len(notas) / 12.0)
        frase_f = "%d notas separadas no periodo, um unico fornecedor" % len(notas)
    else:
        pf = {}
        for x in ls:
            pf[x["forn"]] = pf.get(x["forn"], 0) + x["vd"]
        tot = sum(pf.values()) or 1.0
        ff = 1.0 - sum((v / tot) ** 2 for v in pf.values())
        frase_f = "Gasto dividido entre %d fornecedores" % len(pf)
    var = (c["pmax"] - c["alvo"]) / c["alvo"] if c["tipo"] == "preco" and c.get("alvo") else variacao_preco(ls)
    fp = min(1.0, var / 0.30)
    estrategico = any((forn.get(d) or {}).get("estrategico") == "S" for d in c["forns"])
    fa = FACILIDADE[c["tipo"]] * (0.5 if estrategico else 1.0)
    w = dict((k, num(pesos.get(k), 0)) for k in ("valor", "recorrencia", "fragmentacao", "preco", "facilidade"))
    soma = sum(w.values()) or 100.0
    score = int(round(100.0 * (w["valor"] * fv + w["recorrencia"] * fr + w["fragmentacao"] * ff + w["preco"] * fp + w["facilidade"] * fa) / soma))
    fatores = [
        {"f": "Valor", "v": round(fv, 2), "frase": "Um dos maiores gastos do periodo" if fv >= 0.8 else ("Gasto relevante no periodo" if fv >= 0.45 else "Gasto menor que as maiores oportunidades")},
        {"f": "Recorrência", "v": round(fr, 2), "frase": frase_cadencia(cad).capitalize()},
        {"f": "Fragmentação", "v": round(ff, 2), "frase": frase_f},
        {"f": "Diferença de preço", "v": round(fp, 2), "frase": ("Preco variou %d%% no periodo" % int(round(var * 100))) if var >= 0.05 else "Preco estavel no periodo"},
        {"f": "Facilidade", "v": round(fa, 2), "frase": ("Fornecedor estrategico: execucao mais delicada" if estrategico else
                                                         ("Acao simples de executar" if fa >= 0.85 else ("Exige negociacao" if fa >= 0.6 else "Execucao mais trabalhosa")))}]
    return max(0, min(100, score)), fatores, var


def prioridade(s):
    return "ALTA" if s >= 75 else ("MEDIA" if s >= 50 else "BAIXA")


def texto_modelo(c, moeda, pref, periodo):
    f = curto(c["fnome"])
    v = dinheiro(c["end"], moeda)
    n = c["n_notas"]
    t = c["tipo"]
    if t == "contrato":
        tit, por = "Contrato de fornecimento com a %s" % f, "%d compras de %s em %s (%s), somando %s. Sem contrato registrado." % (
            c["cad"]["compras"], c["sub"].lower(), periodo, frase_cadencia(c["cad"]), v)
    elif t == "formalizar":
        tit, por = "Formalizar %s com %s" % (c["sub"].lower(), f), "%d notas de %s no periodo, somando %s, sem contrato que defina escopo e teto." % (n, f, v)
    elif t == "tail":
        tit, por = "Consolidar compras pequenas de %s" % c["cat"].lower(), "%d notas abaixo de %s de %d fornecedores, somando %s em %s." % (
            n, dinheiro(num(pref.get("limite_compra_pequena")), moeda), len(c["forns"]), v, periodo)
    elif t == "consolidar":
        tit, por = "Consolidar fornecedores de %s" % c["sub"].lower(), "%s divididos entre %d fornecedores, o maior com %d%% do gasto." % (
            v, len(c["forns"]), int(round(c["lider"] * 100)))
    elif t == "preco":
        tit, por = "Negociar preco de %s" % curto(c["item"], 40).lower(), "Mesmo item comprado %d vezes; preco unitario entre %s e %s. Pago acima do menor preco: %s." % (
            len(c["linhas"]), dinheiro(c["alvo"], moeda, 2), dinheiro(c["pmax"], moeda, 2), dinheiro(c["eco_calc"], moeda))
    else:
        tit, por = "Renegociar condicoes com %s" % f, "Gasto cresceu %d%% contra o periodo anterior: de %s para %s." % (
            int(round(c["cresc"] * 100)), dinheiro(c["anterior"], moeda), v)
    acao = ACAO_TXT[t] % dinheiro(num(pref.get("limite_compra_pequena")), moeda) if t == "tail" else ACAO_TXT[t]
    return tit[:60], acao[:90], por[:300]


def numeros_validos(c, moeda, pref):
    vals = [c["end"], c["n_notas"], c["cad"]["compras"], len(c["forns"]), len(c["linhas"]), c["eco_min"], c["eco_max"], num(pref.get("limite_compra_pequena")),
            c.get("alvo") or 0, c.get("pmax") or 0, c.get("eco_calc") or 0, c.get("anterior") or 0, int(round((c.get("cresc") or 0) * 100)),
            int(round((c.get("lider") or 0) * 100)), int(round(c.get("var", 0) * 100)), c["score"], int(num(pref.get("periodo_meses"), 12))]
    ok = set()
    for v in vals:
        for casas in (0, 2):
            ok.add(re.sub(r"\D", "", br(v, casas)).lstrip("0") or "0")
        ok.add(str(int(round(v))))
        if v >= 1000:
            ok.add(re.sub(r"\D", "", br(v / 1000.0, 1)).lstrip("0"))
            ok.add(str(int(round(v / 1000.0))))
    return ok


def texto_ok(txt, ok):
    for tok in re.findall(r"\d[\d.,]*", txt or ""):
        d = re.sub(r"\D", "", tok).lstrip("0") or "0"
        if d not in ok:
            return False
    return True


def textos_ia(lista, moeda, pref, periodo):
    """O agente reescreve titulo/acao/porque; qualquer numero que nao exista nos dados derruba para o texto-modelo."""
    if not lista:
        return
    pedido = [{"id": i, "tipo": TIPOS_TXT[c["tipo"]], "fornecedor": curto(c["fnome"]), "categoria": c["cat"], "subcategoria": c["sub"],
               "item": c.get("item", ""), "gasto_enderecavel": dinheiro(c["end"], moeda), "notas": c["n_notas"], "compras": c["cad"]["compras"],
               "cadencia": frase_cadencia(c["cad"]), "fornecedores": len(c["forns"]), "periodo": periodo, "texto_modelo": {"titulo": c["titulo"], "acao": c["acao"], "porque": c["porque"]}}
              for i, c in enumerate(lista)]
    for k in range(0, len(pedido), 12):
        lote = pedido[k:k + 12]
        try:
            r = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H(), timeout=60, json={
                "system": "Voce escreve recomendacoes de sourcing em portugues do Brasil, linguagem de compras, objetivas. Use SOMENTE os numeros fornecidos. "
                          "Titulo ate 60 caracteres comecando pelo instrumento ou verbo (Contrato de fornecimento com..., Consolidar..., Formalizar..., Negociar..., Renegociar...). "
                          "Acao ate 90 caracteres com o instrumento concreto. Porque ate 300 caracteres. Responda somente JSON: {\"itens\":[{\"id\":0,\"titulo\":\"\",\"acao\":\"\",\"porque\":\"\"}]}",
                "user": json.dumps(lote, ensure_ascii=False)})
            txt = str((r.json() or {}).get("response") or "")
            j = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
        except Exception:
            continue
        for x in j.get("itens") or []:
            try:
                c = lista[int(x.get("id"))]
            except Exception:
                continue
            ok = numeros_validos(c, moeda, pref)
            t, a, p = str(x.get("titulo") or ""), str(x.get("acao") or ""), str(x.get("porque") or "")
            if 10 <= len(t) <= 60 and 10 <= len(a) <= 90 and 20 <= len(p) <= 300 and all(texto_ok(s, ok) for s in (t, a, p)):
                c["titulo"], c["acao"], c["porque"], c["texto_fonte"] = limpa_txt(t, 60), limpa_txt(a, 90), limpa_txt(p, 300), "agente"


def detalhar(c, L, forn, pref, moeda):
    """Evidencias (fatos das notas), riscos e proximos passos de cada recomendacao. So numeros calculados aqui."""
    ls = c["linhas"]
    end = c["end"] or 1.0
    tot = sum(x["vd"] for x in L) or 1.0
    limite = int(num(pref.get("certeza_revisao"), 80))
    notas = {}
    for x in ls:
        n = notas.setdefault(x["nk"], {"num": x["num"], "data": x["data"], "v": 0.0, "f": x["fnome"], "pdf": x.get("pdf")})
        n["v"] += x["vd"]
    datas = sorted(n["data"] for n in notas.values())
    meses = sorted(set(d[:7] for d in datas))
    maior = max(notas.values(), key=lambda n: n["v"])
    ev = ["%d notas entre %s e %s, em %d meses diferentes" % (len(notas), data_br(datas[0]), data_br(datas[-1]), len(meses)),
          "%s = %s%% de todo o gasto do periodo (%s)" % (dinheiro(c["end"], moeda), br(100.0 * c["end"] / tot, 1), dinheiro(tot, moeda)),
          "Maior nota: %s (numero %s de %s, %s)" % (dinheiro(maior["v"], moeda), maior["num"] or "s/n", data_br(maior["data"]), curto(maior["f"]))]
    t = c["tipo"]
    pf = {}
    for x in ls:
        pf[x["forn"]] = pf.get(x["forn"], 0) + x["vd"]
    nomes = dict((x["forn"], x["fnome"]) for x in ls)
    if t == "contrato":
        ev.append("Media de %s por mes com compra (%s)" % (dinheiro(c["end"] / max(1, len(meses)), moeda), frase_cadencia(c["cad"])))
        if c.get("var", 0) >= 0.05:
            ev.append("Preco unitario do mesmo item variou %d%% entre as compras" % int(round(c["var"] * 100)))
    elif t == "formalizar":
        ev.append("Media de %s por nota de servico, sem contrato registrado" % dinheiro(c["end"] / max(1, len(notas)), moeda))
    elif t == "tail":
        custo = num(pref.get("custo_por_pedido"), 150)
        ev.append("Valor medio por nota: %s; custo de processo estimado: %s (%d notas x %s)" % (
            dinheiro(c["end"] / max(1, len(notas)), moeda), dinheiro(custo * len(notas), moeda), len(notas), dinheiro(custo, moeda)))
    elif t == "consolidar":
        ev.append("Divisao do gasto: " + ", ".join("%s %s%%" % (curto(nomes.get(d, d), 24), br(100.0 * v / end, 0)) for d, v in sorted(pf.items(), key=lambda kv: -kv[1])[:4]))
    elif t == "preco":
        un = [(x["vd"] / x["qtd"], x) for x in ls if x["qtd"]]
        lo, hi = min(un, key=lambda p: p[0]), max(un, key=lambda p: p[0])
        ev.append("Menor preco: %s (nota %s, %s, %s); maior: %s (nota %s, %s)" % (
            dinheiro(lo[0], moeda, 2), lo[1]["num"], data_br(lo[1]["data"]), curto(lo[1]["fnome"], 24), dinheiro(hi[0], moeda, 2), hi[1]["num"], data_br(hi[1]["data"])))
    elif t == "volume":
        ev.append("Gasto com o fornecedor foi de %s para %s (+%d%%)" % (dinheiro(c["anterior"], moeda), dinheiro(c["end"], moeda), int(round(c["cresc"] * 100))))
    n_pdf = sum(1 for n in notas.values() if n.get("pdf"))
    if n_pdf:
        ev.append("%d das %d notas vieram de PDF, conferidas em camadas (regras + 2 leitores IA)" % (n_pdf, len(notas)))
    v_ok = sum(x["vd"] for x in ls if x.get("fonte") in ("regra", "pessoa") or (x.get("cert", 0) >= limite and not x.get("rev")))
    conf = int(round(100.0 * v_ok / end))
    riscos = []
    if conf < 90:
        riscos.append("%d%% do valor ainda tem categoria a confirmar na Revisao: confirme antes de negociar" % (100 - conf))
    if len(meses) < 6:
        riscos.append("Historico curto (%d meses com compra): confirme se a demanda se repete" % len(meses))
    if any((forn.get(d) or {}).get("estrategico") == "S" for d in c["forns"]):
        riscos.append("Fornecedor estrategico: alinhe a negociacao com a area usuaria")
    if t in ("contrato", "formalizar"):
        sub_tot = sum(x["vd"] for x in L if x["sub"] == c["sub"]) or 1.0
        if c["end"] / sub_tot >= 0.8:
            riscos.append("Fornecedor concentra %s%% de %s: tenha uma cotacao alternativa antes de negociar" % (br(100.0 * c["end"] / sub_tot, 0), c["sub"].lower()))
    if t == "preco":
        riscos.append("Confirme se as compras sao do mesmo item (mesma especificacao e unidade) antes de usar o menor preco como alvo")
    if t == "volume":
        riscos.append("O crescimento pode ser pontual; confira se o novo volume se mantem nos proximos meses")
    if t == "consolidar":
        riscos.append("Concentrar demais aumenta a dependencia: mantenha 2 fornecedores qualificados")
    passos = {"contrato": ["Levantar o consumo anual pelas notas: %s em %d compras" % (dinheiro(c["end"], moeda), c["cad"]["compras"]),
                           "Pedir proposta de contrato anual com preco travado e indice de reajuste", "Cotar ao menos 1 alternativa como referencia",
                           "Definir prazo de entrega, SLA e multa no contrato"],
              "formalizar": ["Mapear escopo e entregas das %d notas do periodo" % len(notas), "Negociar MSA com tabela de preco/hora e teto mensal",
                             "Abrir SOW por projeto com entregas e aceite"],
              "tail": ["Baixar o escopo e listar os itens mais comprados", "Montar catalogo com 1 ou 2 fornecedores",
                       "Liberar cartao corporativo para compras abaixo de %s" % dinheiro(num(pref.get("limite_compra_pequena"), 2500), moeda)],
              "consolidar": ["Padronizar a especificacao dos itens/servicos", "Abrir RFQ com os %d fornecedores atuais e pelo menos 1 novo" % len(c["forns"]),
                             "Concentrar em 1 a 2 fornecedores com volume garantido"],
              "preco": ["Mostrar ao fornecedor o menor preco ja pago (%s)" % dinheiro(c.get("alvo") or 0, moeda, 2), "Negociar preco-alvo para as proximas compras",
                        "Acompanhar as proximas notas: a economia e medida automaticamente"],
              "volume": ["Apresentar o novo volume (%s, +%d%%)" % (dinheiro(c["end"], moeda), int(round((c.get("cresc") or 0) * 100))),
                         "Pedir desconto por faixa de volume ou bonificacao", "Formalizar em aditivo ou contrato"]}[t]
    return {"evidencias": [limpa_txt(x, 220) for x in ev], "riscos": [limpa_txt(x, 220) for x in riscos], "passos": passos, "confianca": conf}


def recalcular(ator):
    lock = cfg("motor_lock") or {}
    if lock.get("t") and time.time() - float(lock.get("t")) < 90 and B.get("forcar") != "S":
        return {"resultado": "em_andamento", "mensagem": "Recalculo ja em andamento."}
    cfg_set("motor_lock", {"t": time.time(), "por": str(ator)})
    try:
        return _recalcular(ator)
    finally:
        cfg_set("motor_lock", {"t": 0})


def _recalcular(ator):
    pref = cfg("preferencias")
    lim = cfg("limiares")
    tipos = cfg("tipos")
    pesos = cfg("pesos")
    moeda = pref.get("moeda") or "BRL"
    meses = int(num(pref.get("periodo_meses"), 12))
    fim = hoje()
    ini = fim - datetime.timedelta(days=int(round(meses * 30.44)))
    ini_ant = ini - datetime.timedelta(days=int(round(meses * 30.44)))
    periodo = "ultimos %d meses" % meses
    notas = ler("notas")
    Ltodas = linhas_gasto(notas, moeda)
    L = [l for l in Ltodas if l["d"] and ini < l["d"] <= fim]
    Lant = [l for l in Ltodas if l["d"] and ini_ant < l["d"] <= ini]
    forn = {}
    for f in ler("fornecedores"):
        forn.setdefault(f["documento"], f)
    datas = [l["d"] for l in Ltodas]
    span = (max(datas) - min(datas)).days if datas else 0
    estado = {"quando": agora_txt(), "periodo": periodo, "moeda": moeda, "linhas": len(L), "suficiente": span >= int(num(pref.get("meses_minimos"), 3)) * 30}
    cands = candidatos(L, Lant, forn, pref, lim, tipos, moeda) if estado["suficiente"] else []
    minimo = num(pref.get("valor_minimo_oportunidade"), 5000)
    for c in cands:
        c["end"] = sum(x["vd"] for x in c["linhas"])
        c["end_brl"] = sum(x["v"] for x in c["linhas"])
        c["n_notas"] = len(set(x["nk"] for x in c["linhas"]))
        c["fnome"] = nome_mais_comum(c["linhas"])
        if c["tipo"] == "consolidar":
            pf = {}
            for x in c["linhas"]:
                pf[x["forn"]] = pf.get(x["forn"], 0) + x["vd"]
            c["lider"] = max(pf.values()) / (sum(pf.values()) or 1)
    cands = [c for c in cands if c["end"] >= minimo]
    maior = max([c["end"] for c in cands] or [0])
    for c in cands:
        c["score"], c["fatores"], c["var"] = pontuar(c, maior, forn, pesos)
        tp = tipos.get(c["tipo"]) or {}
        if c["tipo"] == "preco":
            c["eco_min"] = c["eco_max"] = c["eco_calc"]
            c["premissa"] = "calculada pelas notas: pago acima do menor preco"
        else:
            c["eco_min"] = c["end"] * num(tp.get("min")) / 100.0
            c["eco_max"] = c["end"] * num(tp.get("max")) / 100.0
            c["premissa"] = "%s-%s%% em %s" % (br(num(tp.get("min")), 0), br(num(tp.get("max")), 0), tp.get("premissa") or TIPOS_TXT[c["tipo"]].lower())
            if c["tipo"] == "tail":
                proc = c["n_notas"] * num(pref.get("custo_por_pedido"), 150)
                c["eco_min"] += proc
                c["eco_max"] += proc
                c["premissa"] += " + custo de processo (%d notas x %s)" % (c["n_notas"], dinheiro(num(pref.get("custo_por_pedido")), moeda))
        c["titulo"], c["acao"], c["porque"] = texto_modelo(c, moeda, pref, periodo)
        c["texto_fonte"] = "modelo"
    existentes = {}
    for r in ler("recomendacoes"):
        existentes.setdefault(r["escopo_id"], r)
    for c in cands:
        ex = existentes.get(c["escopo_id"])
        ov = (uz(ex.get("fatores_json"), {}) or {}).get("premissa_override") if ex else None
        if ov and c["tipo"] != "preco":
            extra = c["n_notas"] * num(pref.get("custo_por_pedido"), 150) if c["tipo"] == "tail" else 0.0
            c["eco_min"], c["eco_max"] = c["end"] * num(ov[0]) / 100.0 + extra, c["end"] * num(ov[1]) / 100.0 + extra
            c["premissa"] = ex.get("premissa") or c["premissa"]
            c["override"] = ov
    novos_txt = []
    for c in cands:
        ex = existentes.get(c["escopo_id"])
        if not ex or abs(num(ex.get("enderecavel_brl")) - c["end_brl"]) > 0.1 * max(1.0, c["end_brl"]) or not (uz(ex.get("fatores_json"), {}) or {}).get("texto_fonte") == "agente":
            novos_txt.append(c)
        else:
            fj = uz(ex.get("fatores_json"), {}) or {}
            c["titulo"], c["acao"], c["porque"], c["texto_fonte"] = ex["titulo"], ex["acao"], ex["porque"], fj.get("texto_fonte", "modelo")
    textos_ia(novos_txt, moeda, pref, periodo)
    vistos = set()
    resumo = {"novas": 0, "atualizadas": 0, "voltaram": 0, "inativas": 0, "total": len(cands)}
    escrever = []
    for c in cands:
        vistos.add(c["escopo_id"])
        ex = existentes.get(c["escopo_id"])
        status = ex.get("status") if ex else "nova"
        hist = uz(ex.get("historico_json"), []) if ex else []
        aviso = ex.get("aviso", "") if ex else ""
        ativa = "S"
        if status == "descartada":
            base = num(ex.get("enderecavel_descarte_brl")) or num(ex.get("enderecavel_brl"))
            if base > 0 and c["end_brl"] >= base * (1 + num(lim.get("descartada_volta_pct"), 50) / 100.0):
                status = "nova"
                aviso = "Voltou porque o gasto enderecavel cresceu %d%% desde o descarte" % int(round((c["end_brl"] / base - 1) * 100))
                hist.append({"q": agora_txt(), "o": aviso, "a": "sistema"})
                resumo["voltaram"] += 1
            else:
                ativa = "N"
        if status == "adiada" and ex.get("adiada_ate") and ex["adiada_ate"] <= hoje().isoformat():
            status = "nova"
            hist.append({"q": agora_txt(), "o": "Adiamento venceu; voltou para a lista", "a": "sistema"})
        if ex and status in ("aceita", "execucao") and c["end_brl"] < num(ex.get("enderecavel_brl")) - 1:
            txt = "O gasto enderecavel de %s caiu de %s para %s" % (ex.get("titulo"), dinheiro(num((uz(ex.get("fatores_json"), {}) or {}).get("end_disp") or ex.get("enderecavel_brl")), moeda), dinheiro(c["end"], moeda))
            avisar(ex.get("responsavel") or "perfil:gestor", "rec_caiu", txt, "rec:" + ex["_k"])
            hist.append({"q": agora_txt(), "o": txt, "a": "sistema"})
        notas = {}
        for x in c["linhas"]:
            n = notas.setdefault(x["nk"], [x["nk"], x["cu"], x["num"], x["data"], 0.0, x["fnome"]])
            n[4] += x["vd"]
        pf = {}
        for x in c["linhas"]:
            pf[x["forn"]] = pf.get(x["forn"], 0) + x["vd"]
        it = {}
        for x in c["linhas"]:
            k = x["norm"]
            a = it.setdefault(k, {"desc": x["desc"], "qtd": 0.0, "valor": 0.0, "un": x["un"], "forns": []})
            a["qtd"] += x["qtd"]
            a["valor"] += x["vd"]
            if x["forn"] not in a["forns"]:
                a["forns"].append(x["forn"])
        mensal = {}
        for x in c["linhas"]:
            mensal[x["data"][:7]] = mensal.get(x["data"][:7], 0) + x["vd"]
        escopo = {"categoria": c["cat"], "subcategoria": c["sub"], "item": c.get("item", ""), "cadencia": c["cad"],
                  "fornecedores": [{"doc": d, "nome": (forn.get(d) or {}).get("razao_social") or next((x["fnome"] for x in c["linhas"] if x["forn"] == d), d),
                                    "valor": round(v, 2), "part": round(v / (c["end"] or 1), 4)} for d, v in sorted(pf.items(), key=lambda kv: -kv[1])],
                  "itens": sorted([dict(v, norm=k, valor=round(v["valor"], 2), qtd=round(v["qtd"], 3)) for k, v in it.items()], key=lambda x: -x["valor"])[:60],
                  "mensal": sorted(mensal.items()), "baseline": (uz(ex.get("escopo_json"), {}) or {}).get("baseline") if ex else None}
        fat = {"fatores": c["fatores"], "texto_fonte": c["texto_fonte"], "moeda": moeda, "end_disp": round(c["end"], 2), "eco_min_disp": round(c["eco_min"], 2),
               "eco_max_disp": round(c["eco_max"], 2), "periodo": periodo, "var": round(c["var"], 4)}
        try:
            fat.update(detalhar(c, L, forn, pref, moeda))
        except Exception as e:
            fat["evidencias"] = []
            fat["erro_detalhe"] = str(e)[:120]
        if c.get("override"):
            fat["premissa_override"] = c["override"]
        if ex:
            fe = uz(ex.get("fatores_json"), {}) or {}
            for k in ("concluida_em", "economia_informada"):
                if k in fe:
                    fat[k] = fe[k]
        d = {"escopo_id": c["escopo_id"], "tipo": c["tipo"], "titulo": c["titulo"], "acao": c["acao"], "porque": c["porque"], "score": str(c["score"]),
             "prioridade": prioridade(c["score"]), "enderecavel_brl": round(c["end_brl"], 2),
             "economia_min_brl": round(c["eco_min"] * (c["end_brl"] / c["end"] if c["end"] else 1), 2),
             "economia_max_brl": round(c["eco_max"] * (c["end_brl"] / c["end"] if c["end"] else 1), 2), "premissa": c["premissa"], "status": status,
             "notas_json": z({"notas": sorted(notas.values(), key=lambda n: n[3]), "linhas": [[x["id"], round(x["vd"], 2)] for x in c["linhas"]]}),
             "fatores_json": fat, "escopo_json": escopo, "historico_json": hist, "atualizada_em": agora_txt(), "aviso": aviso, "ativa": ativa}
        if not ex:
            d["criada_em"] = agora_txt()
            d["historico_json"] = [{"q": agora_txt(), "o": "Oportunidade identificada", "a": "sistema"}]
            resumo["novas"] += 1
        else:
            resumo["atualizadas"] += 1
        alta_nova = d["prioridade"] == "ALTA" and d["ativa"] == "S" and status in ("nova",) and (not ex or ex.get("prioridade") != "ALTA")
        escrever.append((d, ex["_k"] if ex else "", alta_nova, c))
    for esc, ex in existentes.items():
        if esc not in vistos and ex.get("ativa") != "N" and ex.get("status") in ("nova", "analise", "adiada"):
            h = uz(ex.get("historico_json"), []) or []
            h.append({"q": agora_txt(), "o": "Saiu da lista ativa: deixou de atender aos criterios no periodo", "a": "sistema"})
            escrever.append(({"ativa": "N", "historico_json": h, "atualizada_em": agora_txt()}, ex["_k"], False, None))
            resumo["inativas"] += 1

    def grava(t):
        d, k, alta, c = t
        k2 = gravar("recomendacoes", d, k)
        if alta and cfg("avisos").get("rec_alta"):
            msg = "Nova oportunidade ALTA: %s - %s enderecavel" % (d["titulo"], dinheiro(c["end"], moeda))
            for dest in ("perfil:gestor", "perfil:analista", "cat:" + c["cat"]):
                avisar(dest, "rec_alta", msg, "rec:" + k2)
        return k2
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(grava, escrever))
    medir_resultados(Ltodas, moeda)
    estado.update(resumo)
    cfg_set("motor_estado", estado, ator)
    auditar("recomendacao", "motor", "recalculo", ator, json.dumps(resumo))
    return {"resultado": "ok", "mensagem": "%d oportunidades (%d novas)" % (resumo["total"], resumo["novas"]), "estado": estado}


def medir_resultados(Ltodas, moeda):
    """F12: economia realizada = (preco medio antes - preco pago depois) x quantidade depois, nos itens do escopo."""
    for r in ler("recomendacoes", {"status": "concluida"}):
        esc = uz(r.get("escopo_json"), {}) or {}
        base = esc.get("baseline") or {}
        desde = (uz(r.get("fatores_json"), {}) or {}).get("concluida_em") or ""
        if not base or not desde:
            continue
        forns = set(f["doc"] for f in esc.get("fornecedores") or [])
        eco = 0.0
        for l in Ltodas:
            if l["data"] > desde[:10] and l["norm"] in base and (not forns or l["forn"] in forns) and l["qtd"]:
                eco += (num(base[l["norm"]]) - l["v"] / l["qtd"]) * l["qtd"]
        gravar("recomendacoes", {"economia_realizada_brl": round(eco, 2)}, r["_k"])


def avisos_diarios():
    av = cfg("avisos")
    est = cfg("avisos_estado") or {}
    dia = hoje().isoformat()
    if est.get("dia") == dia:
        return
    notas = ler("notas")
    rev = sum(1 for n in notas if n.get("status") == "revisao")
    prob = sum(1 for n in notas if n.get("status") in ("problema", "conferencia"))
    if av.get("fila_revisao") and rev > int(num(av.get("fila_revisao_n"), 20)):
        avisar("perfil:analista", "fila_revisao", "%d notas aguardando revisao de categoria" % rev, "tela:revisao")
    if av.get("problemas") and prob:
        avisar("perfil:fiscal", "problemas", "%d notas com problema ou aguardando conferencia" % prob, "tela:problemas")
    if (av.get("resumo") == "semanal" and hoje().weekday() == 0) or (av.get("resumo") == "mensal" and hoje().day == 1):
        e = cfg("motor_estado") or {}
        avisar("perfil:gestor", "resumo", "Resumo do periodo: %d oportunidades abertas (%d novas desde o ultimo resumo). Abra a Visao geral para os detalhes."
               % (e.get("total", 0), e.get("novas", 0)), "tela:visao")
    cfg_set("avisos_estado", {"dia": dia})


def principal():
    acao = str(B.get("acao") or "")
    if acao == "recalcular":
        u = usuario_atual()
        return resposta_ok(**recalcular(u["op"]))
    if acao == "cron":
        if not hmac.compare_digest(assinar("cron"), str(B.get("chave") or "")):
            raise Falha("Acesso negado.")
        r = recalcular("agendamento")
        avisos_diarios()
        return resposta_ok(**r)
    if acao == "interno":
        # chamado pelo Maestro Certificado e SEFAZ depois de trazer notas novas
        if not hmac.compare_digest(assinar("recalc-interno"), str(B.get("chave") or "")):
            raise Falha("Acesso negado.")
        return resposta_ok(**recalcular("busca automatica"))
    raise Falha("Acao desconhecida.")
