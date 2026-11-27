# =====================================================================
# NexoSpend NF - API do App (todas as leituras e decisoes da tela)
# Toda acao exige o ticket emitido pela Interface; permissoes conforme a
# matriz de jornadas-e-fluxos.md (gestor, analista, comprador, fiscal, admin).
# =====================================================================
from concurrent.futures import ThreadPoolExecutor

STATUS_TXT = {"no_gasto": "No gasto", "fora": "Fora do gasto", "revisao": "Aguardando revisao", "problema": "Com problema", "cancelada": "Cancelada",
              "conferencia": "Aguardando conferencia", "nao_e_nota": "Nao e nota"}
REC_STATUS = ("nova", "analise", "aceita", "execucao", "concluida", "adiada", "descartada")
ABERTAS = ("nova", "analise", "aceita", "execucao", "adiada")
TIPO_TXT = {"contrato": "Contrato de fornecimento", "formalizar": "Formalizar servico", "tail": "Consolidar compras pequenas",
            "consolidar": "Consolidar fornecedores", "preco": "Diferenca de preco", "volume": "Renegociar por volume"}


def doc_tela(doc):
    d = so_doc(doc)
    if d.startswith("EXT-"):
        return ""
    return mascara_doc(d, "CPF" if len(d) == 11 and d.isdigit() else "")


def todas_notas():
    if "notas" not in _CACHE:
        _CACHE["notas"] = [n for n in ler("notas") if n.get("status") != "nao_e_nota"]
    return _CACHE["notas"]


def dados_nota(n):
    if n.get("_dados") is None:
        n["_dados"] = uz(n.get("dados_json"), {}) or {}
    return n["_dados"]


def moeda_exib():
    return cfg("preferencias").get("moeda") or "BRL"


def conv_exib():
    if "conv" not in _CACHE:
        _CACHE["conv"] = conversor(moeda_exib(), [n.get("data_emissao") for n in todas_notas() if n.get("data_emissao")])
    return _CACHE["conv"]


def periodo_req():
    pref = cfg("preferencias")
    p = B.get("periodo") or {}
    fim = dt(p.get("fim")) or hoje()
    if p.get("ini"):
        ini = dt(p.get("ini"))
        rot = "%s a %s" % (data_br(ini.isoformat()), data_br(fim.isoformat()))
    else:
        meses = int(num(p.get("meses"), num(pref.get("periodo_meses"), 12)))
        ini = fim - datetime.timedelta(days=int(round(meses * 30.44)))
        rot = "ultimos %d meses" % meses
    return ini, fim, rot


def filtros_req():
    f = B.get("filtros") or {}
    return dict((k, str(v)) for k, v in f.items() if v not in (None, "", []))


def visivel_cat(u, cat):
    return not so_comprador(u) or cat in u["categorias"]


def linhas_filtradas(u, ini=None, fim=None, f=None):
    if "linhas" not in _CACHE:
        _CACHE["linhas"] = linhas_gasto(todas_notas(), moeda_exib())
    f = f or {}
    out = []
    for l in _CACHE["linhas"]:
        if ini and not (l["d"] and ini < l["d"] <= fim):
            continue
        if not visivel_cat(u, l["cat"]):
            continue
        if f.get("categoria") and l["cat"] != f["categoria"]:
            continue
        if f.get("subcategoria") and l["sub"] != f["subcategoria"]:
            continue
        if f.get("fornecedor") and l["forn"] != f["fornecedor"]:
            continue
        if f.get("pais") and l["pais"] != f["pais"]:
            continue
        if f.get("entidade") and not (l["comprador"] and l["comprador"][:8] == so_doc(f["entidade"])[:8]):
            continue
        out.append(l)
    return out


def recs_todas():
    if "recs" not in _CACHE:
        _CACHE["recs"] = ler("recomendacoes")
    return _CACHE["recs"]


def rec_disp(r, campo_brl, campo_disp):
    fj = uz(r.get("fatores_json"), {}) or {}
    if fj.get("moeda") == moeda_exib() and campo_disp in fj:
        return num(fj[campo_disp])
    return num(r.get(campo_brl)) / ptax_atual(moeda_exib())[0]


def rec_card(r):
    fj = uz(r.get("fatores_json"), {}) or {}
    esc = uz(r.get("escopo_json"), {}) or {}
    return {"k": r["_k"], "tipo": r.get("tipo"), "tipo_txt": TIPO_TXT.get(r.get("tipo"), r.get("tipo")), "titulo": r.get("titulo"), "acao": r.get("acao"),
            "porque": r.get("porque"), "score": int(num(r.get("score"))), "prioridade": r.get("prioridade"), "status": r.get("status"),
            "responsavel": r.get("responsavel"), "enderecavel": round(rec_disp(r, "enderecavel_brl", "end_disp"), 2),
            "eco_min": round(rec_disp(r, "economia_min_brl", "eco_min_disp"), 2), "eco_max": round(rec_disp(r, "economia_max_brl", "eco_max_disp"), 2),
            "premissa": r.get("premissa"), "categoria": esc.get("categoria"), "subcategoria": esc.get("subcategoria"), "aviso": r.get("aviso"),
            "adiada_ate": r.get("adiada_ate"), "proximo_passo": r.get("proximo_passo"), "texto_fonte": fj.get("texto_fonte"),
            "fornecedores": [f.get("nome") for f in (esc.get("fornecedores") or [])[:3]], "atualizada_em": r.get("atualizada_em"),
            "economia_realizada": round(num(r.get("economia_realizada_brl")) / ptax_atual(moeda_exib())[0], 2) if r.get("economia_realizada_brl") else None}


def recs_visiveis(u, so_ativas=True):
    out = []
    for r in recs_todas():
        if so_ativas and r.get("ativa") == "N":
            continue
        esc = uz(r.get("escopo_json"), {}) or {}
        if not visivel_cat(u, esc.get("categoria")):
            continue
        out.append(r)
    return out


def ordenar_recs(rs):
    return sorted(rs, key=lambda r: (-int(num(r.get("score"))), -num(r.get("enderecavel_brl"))))


def manchete(u):
    ids = {}
    n = 0
    for r in recs_visiveis(u):
        if r.get("status") not in ABERTAS or r.get("status") == "adiada":
            continue
        n += 1
        for lid, v in (uz(r.get("notas_json"), {}) or {}).get("linhas") or []:
            ids[lid] = v
    e = cfg("motor_estado") or {}
    return {"valor": round(sum(ids.values()), 2), "n": n, "periodo": e.get("periodo") or "ultimos %d meses" % int(num(cfg("preferencias").get("periodo_meses"), 12)),
            "moeda": moeda_exib(), "atualizado": e.get("quando"), "suficiente": e.get("suficiente", True)}


def avisos_usuario(u):
    out = []
    for a in ler("avisos"):
        d = a.get("destino") or ""
        alvo = d == u["op"] or (d.startswith("perfil:") and d[7:] in u["perfis"]) or (d.startswith("cat:") and d[4:] in u["categorias"] and "comprador" in u["perfis"])
        if alvo and u["op"] not in (uz(a.get("lido_por"), []) or []):
            out.append({"k": a["_k"], "tipo": a.get("tipo"), "texto": a.get("texto"), "link": a.get("link"), "quando": a.get("data_hora")})
    return sorted(out, key=lambda x: x["quando"], reverse=True)[:50]


# ------------------------------------------------------------ acoes de leitura
def a_sessao(u):
    ns = todas_notas()
    pode = {"enviar": any(p in u["perfis"] for p in ("analista", "fiscal", "admin")), "revisar": any(p in u["perfis"] for p in ("gestor", "analista", "comprador", "admin")),
            "decidir": any(p in u["perfis"] for p in ("gestor", "analista", "comprador")), "config": "admin" in u["perfis"], "forcar": any(p in u["perfis"] for p in ("fiscal", "admin"))}
    vis = [n for n in ns if not so_comprador(u) or n.get("categoria_principal") in u["categorias"]]
    return {"usuario": {"op": u["op"], "nome": u["nome"], "perfis": u["perfis"], "categorias": u["categorias"], "so_comprador": so_comprador(u)},
            "pode": pode, "moeda": moeda_exib(), "preferencias": cfg("preferencias"), "onboarding": cfg("onboarding"),
            "contadores": {"revisao": sum(1 for n in vis if n.get("status") == "revisao"), "problema": sum(1 for n in vis if n.get("status") in ("problema", "conferencia")),
                           "notas": len(vis)},
            "avisos": avisos_usuario(u), "urls": {"recebimento": NX["urls"]["recebimento"], "motor": NX["urls"]["motor"]},
            "categorias": [{"categoria": c["categoria"], "subcategoria": c["subcategoria"]} for c in categorias()],
            "motor": cfg("motor_estado") or {}}


def a_painel(u):
    ini, fim, rot = periodo_req()
    f = filtros_req()
    moeda = moeda_exib()
    L = linhas_filtradas(u, ini, fim, f)
    conv = conv_exib()
    ns = [n for n in todas_notas() if n.get("data_emissao") and ini < (dt(n["data_emissao"]) or ini) <= fim]
    if so_comprador(u):
        ns = [n for n in ns if n.get("categoria_principal") in u["categorias"]]
    if f.get("fornecedor"):
        ns = [n for n in ns if n.get("fornecedor_doc") == f["fornecedor"]]
    if f.get("pais"):
        ns = [n for n in ns if n.get("pais_fornecedor") == f["pais"]]
    if f.get("entidade"):
        ns = [n for n in ns if (n.get("comprador_doc") or "")[:8] == so_doc(f["entidade"])[:8]]
    if f.get("categoria"):
        ks = set(l["nk"] for l in L)
        ns = [n for n in ns if n["_k"] in ks or (n.get("categoria_principal") == f["categoria"])]
    fora = {}
    for n in ns:
        if n.get("status") == "fora":
            m = re.sub(r"\s*\(.*", "", n.get("motivo") or "Fora do gasto")
            fora[m] = fora.get(m, 0) + 1
        elif n.get("status") == "cancelada":
            fora["Cancelada"] = fora.get("Cancelada", 0) + 1
    no_gasto = [n for n in ns if n.get("status") in ("no_gasto", "revisao")]
    cats = {}
    for l in L:
        cats[l["cat"]] = cats.get(l["cat"], 0) + l["vd"]
    mensal = {}
    for l in L:
        mensal[l["data"][:7]] = mensal.get(l["data"][:7], 0) + l["vd"]
    meses = []
    d = datetime.date(ini.year, ini.month, 1)
    while d <= fim:
        k = d.strftime("%Y-%m")
        meses.append({"mes": k, "valor": round(mensal.get(k, 0), 2), "tem_dados": k in mensal})
        d = datetime.date(d.year + (d.month // 12), d.month % 12 + 1, 1)
    paises = sorted(set(l["pais"] for l in L))
    top = [rec_card(r) for r in ordenar_recs([r for r in recs_visiveis(u) if r.get("status") in ("nova", "analise", "aceita", "execucao")])][:3]
    span = 0
    todas_d = [dt(n["data_emissao"]) for n in todas_notas() if n.get("data_emissao") and n.get("status") in CONTA_GASTO]
    if todas_d:
        span = (max(todas_d) - min(todas_d)).days
    entidades = sorted(set((n.get("comprador_doc") or "") for n in todas_notas() if n.get("comprador_doc")))
    emp = dict((so_doc(e.get("cnpj")), e.get("nome") or e.get("entidade")) for e in cfg("empresas"))
    return {"moeda": moeda, "periodo": {"ini": ini.isoformat(), "fim": fim.isoformat(), "rotulo": rot}, "filtros": f,
            "kpis": {"gasto": round(sum(l["vd"] for l in L), 2), "recebidas": len(ns), "no_gasto": len(no_gasto), "fora": fora,
                     "revisao": sum(1 for n in ns if n.get("status") == "revisao"), "problema": sum(1 for n in ns if n.get("status") in ("problema", "conferencia")),
                     "paises": len(paises), "lista_paises": paises, "fornecedores": len(set(l["forn"] for l in L))},
            "manchete": manchete(u), "categorias": [{"categoria": k, "valor": round(v, 2)} for k, v in sorted(cats.items(), key=lambda kv: -kv[1])],
            "mensal": meses, "top": top, "vazio": not todas_notas(), "poucos_dados": bool(todas_notas()) and span < int(num(cfg("preferencias").get("meses_minimos"), 3)) * 30,
            "opcoes": {"paises": sorted(set(n.get("pais_fornecedor") or "Brasil" for n in todas_notas())),
                       "entidades": [{"doc": e, "nome": emp.get(e) or emp.get(next((k for k in emp if k[:8] == e[:8]), ""), "") or mascara_doc(e)} for e in entidades]}}


def a_drill(u):
    ini, fim, rot = periodo_req()
    f = filtros_req()
    L = linhas_filtradas(u, ini, fim, f)
    nivel = "subcategoria" if f.get("categoria") and not f.get("subcategoria") else ("fornecedor" if f.get("subcategoria") and not f.get("fornecedor") else "notas")
    if not f.get("categoria"):
        nivel = "categoria"
    if nivel == "notas":
        return a_notas(u, linhas=L)
    chave = {"categoria": "cat", "subcategoria": "sub", "fornecedor": "forn"}[nivel]
    agg, nomes = {}, {}
    for l in L:
        agg[l[chave]] = agg.get(l[chave], 0) + l["vd"]
        nomes[l[chave]] = l["fnome"] if chave == "forn" else l[chave]
    return {"nivel": nivel, "moeda": moeda_exib(), "periodo": rot, "filtros": f,
            "itens": [{"chave": k, "nome": nomes[k], "valor": round(v, 2), "doc": doc_tela(k) if chave == "forn" else ""} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]}


def linha_nota(n, valor_escopo=None):
    d = dados_nota(n)
    its = d.get("itens") or []
    conv = conv_exib()
    taxa = conv(n.get("data_emissao")) if n.get("data_emissao") else 1.0
    return {"k": n["_k"], "chave_unica": n.get("chave_unica"), "tipo": n.get("tipo"), "numero": n.get("numero"), "serie": n.get("serie"),
            "fornecedor": n.get("fornecedor_nome") or "(sem fornecedor)", "doc": doc_tela(n.get("fornecedor_doc")), "fornecedor_doc": n.get("fornecedor_doc"),
            "itens": len(its), "item1": (its[0].get("descricao") if its else "")[:80], "data": n.get("data_emissao"),
            "valor": round(num(n.get("valor_brl")) / taxa, 2), "valor_original": num(n.get("valor_total")), "moeda_original": n.get("moeda") or "BRL",
            "valor_escopo": round(valor_escopo, 2) if valor_escopo is not None else None, "categoria": n.get("categoria_principal"),
            "origens": uz(n.get("origens"), []) or [], "status": n.get("status"), "status_txt": STATUS_TXT.get(n.get("status"), n.get("status")),
            "motivo": n.get("motivo"), "recebida_em": n.get("recebida_em"), "alertas": uz(n.get("alertas"), []) or []}


def a_notas(u, linhas=None):
    aba = str(B.get("aba") or "todas")
    q = sem_acento(str(B.get("busca") or "")).lower().strip()
    ns = todas_notas()
    if so_comprador(u):
        ns = [n for n in ns if n.get("categoria_principal") in u["categorias"]]
    escopo = None
    if linhas is not None:
        escopo = {}
        for l in linhas:
            escopo[l["nk"]] = escopo.get(l["nk"], 0) + l["vd"]
        ns = [n for n in ns if n["_k"] in escopo]
    ids = B.get("ids")
    if B.get("periodo_notas") and linhas is None:
        ini, fim, rot = periodo_req()
        f0 = filtros_req()
        escopo = {}
        for l in linhas_filtradas(u, ini, fim, f0):
            escopo[l["nk"]] = escopo.get(l["nk"], 0) + l["vd"]
        def no_periodo(n):
            d = dt(n.get("data_emissao"))
            if not d or not ini < d <= fim:
                return False
            if f0.get("fornecedor") and n.get("fornecedor_doc") != f0["fornecedor"]:
                return False
            if f0.get("pais") and n.get("pais_fornecedor") != f0["pais"]:
                return False
            if f0.get("entidade") and (n.get("comprador_doc") or "")[:8] != so_doc(f0["entidade"])[:8]:
                return False
            if f0.get("categoria") and n["_k"] not in escopo and n.get("categoria_principal") != f0["categoria"]:
                return False
            return True
        ns = [n for n in ns if no_periodo(n)]
        B["filtros"] = {}
    if isinstance(ids, list) and ids:
        s = set(str(x) for x in ids)
        ns = [n for n in ns if n["_k"] in s]
    cont = {"todas": len(ns), "fora": sum(1 for n in ns if n.get("status") == "fora"), "problema": sum(1 for n in ns if n.get("status") in ("problema", "conferencia")),
            "canceladas": sum(1 for n in ns if n.get("status") == "cancelada"), "revisao": sum(1 for n in ns if n.get("status") == "revisao")}
    if aba == "fora":
        ns = [n for n in ns if n.get("status") == "fora"]
    elif aba == "problema":
        ns = [n for n in ns if n.get("status") in ("problema", "conferencia")]
    elif aba == "canceladas":
        ns = [n for n in ns if n.get("status") == "cancelada"]
    elif aba == "revisao":
        ns = [n for n in ns if n.get("status") == "revisao"]
    f = filtros_req()
    if f.get("status"):
        ns = [n for n in ns if n.get("status") == f["status"]]
    if f.get("motivo"):
        ns = [n for n in ns if (n.get("motivo") or "").startswith(f["motivo"]) or (f["motivo"] == "Cancelada" and n.get("status") == "cancelada")]
    if q:
        def casa(n):
            if q in sem_acento(n.get("fornecedor_nome") or "").lower() or q in (n.get("numero") or "") or q in so_doc(n.get("fornecedor_doc")).lower():
                return True
            return any(q in sem_acento(i.get("descricao") or "").lower() for i in dados_nota(n).get("itens") or [])
        ns = [n for n in ns if casa(n)]
    ordem = str(B.get("ordem") or "recebida")
    if ordem == "valor":
        ns.sort(key=lambda n: -num(n.get("valor_brl")))
    elif ordem == "data":
        ns.sort(key=lambda n: n.get("data_emissao") or "", reverse=True)
    elif ordem == "fornecedor":
        ns.sort(key=lambda n: sem_acento(n.get("fornecedor_nome") or "").lower())
    else:
        ns.sort(key=lambda n: (n.get("recebida_em") or "", int(n["_k"])), reverse=True)
    pag = max(0, int(num(B.get("pagina"), 0)))
    tam = 50
    return {"nivel": "notas", "aba": aba, "contadores": cont, "total": len(ns), "pagina": pag, "paginas": max(1, int(math.ceil(len(ns) / float(tam)))),
            "moeda": moeda_exib(), "notas": [linha_nota(n, escopo.get(n["_k"]) if escopo else None) for n in ns[pag * tam:(pag + 1) * tam]]}


def achar_nota(k):
    for n in todas_notas():
        if n["_k"] == str(k) or n.get("chave_unica") == str(k):
            return n
    raise Falha("Nota nao encontrada.")


def a_nota(u):
    n = achar_nota(B.get("k"))
    if so_comprador(u) and n.get("categoria_principal") not in u["categorias"]:
        raise Falha("Seu perfil nao permite ver esta nota.")
    d = dados_nota(n)
    conv = conv_exib()
    taxa_exib = conv(n.get("data_emissao")) if n.get("data_emissao") else 1.0
    itens = []
    for i, it in enumerate(d.get("itens") or []):
        itens.append({"idx": i, "descricao": it.get("descricao"), "codigo": it.get("codigo"), "ncm": it.get("ncm"), "cfop": it.get("cfop"), "servico": it.get("servico"),
                      "unidade": it.get("unidade"), "qtd": it.get("qtd"), "vun": it.get("vun"), "valor": it.get("valor"), "gasto": it.get("gasto"), "motivo": it.get("motivo_fora"),
                      "categoria": it.get("categoria"), "subcategoria": it.get("subcategoria"), "fonte": it.get("fonte"), "por": it.get("por"),
                      "certeza": nivel_certeza(it.get("certeza")), "revisar": it.get("revisar"), "alternativas": it.get("alternativas") or [], "motivo_sugestao": it.get("motivo"),
                      "agentes": it.get("agentes") or {}, "vprod": it.get("vprod"), "ajuste": it.get("ajuste")})
    arqs = [{"k": a["_k"], "nome": a.get("nome"), "tipo": a.get("tipo"), "origem": a.get("origem"), "quando": a.get("recebido_em"),
             "disponivel": (a.get("conteudo") or "").startswith("z:")} for a in ler("arquivos", {"nota_chave": n.get("chave_unica")})]
    forn = d.get("forn") or {}
    emp = dict((so_doc(e.get("cnpj")), e) for e in cfg("empresas"))
    comp = n.get("comprador_doc") or ""
    ent = emp.get(comp) or next((e for k, e in emp.items() if k[:8] == comp[:8]), {}) if comp else {}
    return {"nota": linha_nota(n), "itens": itens, "totais": d.get("totais") or {}, "pagamento": d.get("pagamento") or [], "refs": d.get("refs") or [],
            "fornecedor": {"nome": n.get("fornecedor_nome"), "doc": doc_tela(n.get("fornecedor_doc")), "pais": n.get("pais_fornecedor"), "cidade": forn.get("cidade"), "uf": forn.get("uf")},
            "comprador": {"doc": mascara_doc(comp), "nome": ent.get("nome") or (d.get("dest") or {}).get("nome") or "", "pais": ent.get("pais") or "Brasil"},
            "cambio": {"moeda": n.get("moeda"), "taxa": num(n.get("taxa_brl"), 1), "data_taxa": n.get("data_taxa"), "valor_brl": num(n.get("valor_brl")),
                       "moeda_exib": moeda_exib(), "taxa_exib": taxa_exib},
            "natureza": n.get("natureza"), "situacao": n.get("situacao"), "historico": uz(n.get("historico_json"), []) or [], "arquivos": arqs,
            "leitura": d.get("leitura"), "motivos_conferencia": d.get("motivos_conferencia") or [], "abate_de": d.get("abate_de"), "leitura_pdf": d.get("leitura_pdf"),
            "emit": d.get("emit") or {}, "dest": {"doc": mascara_doc((d.get("dest") or {}).get("doc")), "nome": (d.get("dest") or {}).get("nome")},
            "pode_editar": any(p in u["perfis"] for p in ("gestor", "analista", "admin")) or ("comprador" in u["perfis"])}


def nivel_certeza(c):
    c = int(num(c))
    return "alta" if c >= 90 else ("media" if c >= 70 else "baixa")


def a_arquivo(u):
    a = [x for x in ler("arquivos") if x["_k"] == str(B.get("k"))]
    if not a or not (a[0].get("conteudo") or "").startswith("z:"):
        raise Falha("Arquivo indisponivel.")
    n = achar_nota(a[0].get("nota_chave"))
    if so_comprador(u) and n.get("categoria_principal") not in u["categorias"]:
        raise Falha("Seu perfil nao permite baixar este arquivo.")
    bruto = zlib.decompress(base64.urlsafe_b64decode(a[0]["conteudo"][2:].encode("ascii")))
    return {"nome": a[0].get("nome"), "tipo": a[0].get("tipo"), "base64": base64.b64encode(bruto).decode("ascii")}


# ------------------------------------------------------------ classificacao (revisao / correcao)
def recalc_nota_status(n, d):
    revisar = any(i.get("revisar") and i.get("gasto") for i in d.get("itens") or [])
    st = n.get("status")
    if st in ("no_gasto", "revisao"):
        st = "revisao" if revisar else "no_gasto"
    por_cat = {}
    for it in d.get("itens") or []:
        if it.get("categoria"):
            por_cat[it["categoria"]] = por_cat.get(it["categoria"], 0) + abs(num(it.get("valor_brl")))
    return st, (max(por_cat, key=por_cat.get) if por_cat else "")


def salvar_itens(n, d, hist_txt, u):
    st, cp = recalc_nota_status(n, d)
    h = uz(n.get("historico_json"), []) or []
    h.append({"q": agora_txt(), "o": hist_txt, "a": u["nome"]})
    gravar("notas", {"dados_json": z(d), "status": st, "motivo": "Aguardando revisao de categoria" if st == "revisao" else (n.get("motivo") if st not in ("no_gasto",) else ""),
                     "categoria_principal": cp, "historico_json": z(h)}, n["_k"])
    n["status"], n["categoria_principal"] = st, cp


def validar_cat(cat, sub):
    if not any(c["categoria"] == cat and c["subcategoria"] == sub for c in categorias()):
        raise Falha("Categoria/subcategoria invalida.")


def pode_revisar(u, cat_antiga, cat_nova):
    exige(u, "gestor", "analista", "comprador", "admin")
    if so_comprador(u) and (cat_antiga not in u["categorias"] or cat_nova not in u["categorias"]):
        raise Falha("Comprador so revisa itens das suas categorias.")


def contar_aprendizado(n_corr):
    a = cfg("aprendizado") or {}
    a["correcoes"] = int(num(a.get("correcoes"))) + n_corr
    cfg_set("aprendizado", a)


def a_item_classificar(u):
    cat, sub = str(B.get("categoria") or ""), str(B.get("subcategoria") or "")
    validar_cat(cat, sub)
    n = achar_nota(B.get("nota"))
    d = dados_nota(n)
    i = int(num(B.get("idx"), -1))
    its = d.get("itens") or []
    if not 0 <= i < len(its):
        raise Falha("Item nao encontrado.")
    it = its[i]
    pode_revisar(u, it.get("categoria"), cat)
    antes = "%s > %s" % (it.get("categoria"), it.get("subcategoria"))
    it.update({"categoria": cat, "subcategoria": sub, "certeza": 100, "fonte": "pessoa", "por": u["nome"], "revisar": False, "motivo": "revisada por " + u["nome"], "alternativas": []})
    salvar_itens(n, d, "Item %d: %s -> %s > %s" % (i + 1, antes, cat, sub), u)
    auditar("nota", n.get("chave_unica"), "item_classificado", u["op"], "item %d: %s -> %s > %s" % (i + 1, antes, cat, sub))
    afetados = 0
    if B.get("aplicar_todos") == "S":
        norm = it.get("norm") or norm_item(it.get("descricao"))
        fdoc = n.get("fornecedor_doc")
        regras = ler("regras", {"fornecedor_doc": fdoc})
        ex = [r for r in regras if r.get("item_norm") == norm and r.get("origem") != "historico"]
        gravar("regras", {"fornecedor_doc": fdoc, "item_norm": norm[:300], "categoria": cat, "subcategoria": sub, "criada_por": u["nome"], "criada_em": agora_txt(),
                          "ativa": "S", "origem": "correcao", "aplicacoes": "0"}, ex[0]["_k"] if ex else "")
        for r in regras:
            if r.get("item_norm") == norm and r.get("origem") == "historico":
                apagar("regras", r["_k"])
        for m in todas_notas():
            if m.get("fornecedor_doc") != fdoc or m["_k"] == n["_k"]:
                continue
            dm = dados_nota(m)
            mudou = False
            for j in dm.get("itens") or []:
                jn = j.get("norm") or norm_item(j.get("descricao"))
                if jn == norm and j.get("fonte") != "pessoa":
                    j.update({"categoria": cat, "subcategoria": sub, "certeza": 100, "fonte": "regra", "revisar": False, "motivo": "regra criada por " + u["nome"], "alternativas": []})
                    mudou = True
                    afetados += 1
            if mudou:
                salvar_itens(m, dm, "Reclassificada pela regra de %s: %s > %s" % (u["nome"], cat, sub), u)
        auditar("regra", fdoc + "|" + norm, "regra_criada", u["op"], "%s > %s (%d itens reclassificados)" % (cat, sub, afetados))
    contar_aprendizado(1)
    return {"mensagem": "Classificacao salva" + (" e regra criada (%d itens reclassificados)" % afetados if B.get("aplicar_todos") == "S" else ""), "afetados": afetados,
            "status": n.get("status")}


def a_revisao(u):
    out = []
    conv = conv_exib()
    for n in todas_notas():
        if n.get("status") != "revisao":
            continue
        d = dados_nota(n)
        taxa = conv(n.get("data_emissao"))
        for i, it in enumerate(d.get("itens") or []):
            if not (it.get("revisar") and it.get("gasto")):
                continue
            if so_comprador(u) and it.get("categoria") not in u["categorias"]:
                continue
            out.append({"nota": n["_k"], "numero": n.get("numero"), "idx": i, "item": it.get("descricao"), "fornecedor": n.get("fornecedor_nome"),
                        "valor": round(num(it.get("valor_brl")) / taxa, 2), "categoria": it.get("categoria"), "subcategoria": it.get("subcategoria"),
                        "certeza": nivel_certeza(it.get("certeza")), "alternativas": it.get("alternativas") or [], "motivo": it.get("motivo")})
    out.sort(key=lambda x: -x["valor"])
    return {"itens": out[:500], "total": len(out), "moeda": moeda_exib(), "aprendeu": int(num((cfg("aprendizado") or {}).get("correcoes")))}


def a_revisao_lote(u):
    lote = B.get("itens") or []
    por_nota = {}
    for x in lote[:300]:
        validar_cat(str(x.get("categoria")), str(x.get("subcategoria")))
        por_nota.setdefault(str(x.get("nota")), []).append(x)
    ok = 0
    for k, xs in por_nota.items():
        n = achar_nota(k)
        d = dados_nota(n)
        for x in xs:
            i = int(num(x.get("idx"), -1))
            its = d.get("itens") or []
            if 0 <= i < len(its):
                pode_revisar(u, its[i].get("categoria"), x.get("categoria"))
                its[i].update({"categoria": x["categoria"], "subcategoria": x["subcategoria"], "certeza": 100, "fonte": "pessoa", "por": u["nome"], "revisar": False,
                               "motivo": "revisada por " + u["nome"], "alternativas": []})
                ok += 1
        salvar_itens(n, d, "%d item(ns) revisado(s) em lote" % len(xs), u)
    auditar("nota", "lote", "revisao_lote", u["op"], "%d itens" % ok)
    contar_aprendizado(ok)
    return {"mensagem": "%d item(ns) revisado(s)" % ok, "revisados": ok}


# ------------------------------------------------------------ fornecedores
def fornecedores_map():
    if "forn" not in _CACHE:
        m = {}
        for f in ler("fornecedores"):
            m.setdefault(f["documento"], f)
        _CACHE["forn"] = m
    return _CACHE["forn"]


def a_fornecedores(u):
    ini, fim, rot = periodo_req()
    L = linhas_filtradas(u, ini, fim, filtros_req())
    fm = fornecedores_map()
    ag = {}
    for l in L:
        a = ag.setdefault(l["forn"], {"valor": 0.0, "notas": set(), "cats": {}, "datas": [], "nome": l["fnome"], "pais": l["pais"]})
        a["valor"] += l["vd"]
        a["notas"].add(l["nk"])
        a["cats"][l["cat"]] = a["cats"].get(l["cat"], 0) + l["vd"]
        a["datas"].append(l["d"])
    recs = {}
    for r in recs_visiveis(u):
        if r.get("status") in ABERTAS:
            for f in (uz(r.get("escopo_json"), {}) or {}).get("fornecedores") or []:
                recs[f["doc"]] = recs.get(f["doc"], 0) + 1
    q = sem_acento(str(B.get("busca") or "")).lower()
    out = []
    for doc, a in ag.items():
        f = fm.get(doc) or {}
        nome = f.get("razao_social") or a["nome"]
        if q and q not in sem_acento(nome).lower() and q not in doc.lower():
            continue
        cad = cadencia(a["datas"], num(cfg("limiares").get("cadencia_variacao_pct"), 60))
        out.append({"doc_raw": doc, "doc": doc_tela(doc), "nome": nome, "pais": f.get("pais") or a["pais"], "categoria": max(a["cats"], key=a["cats"].get),
                    "valor": round(a["valor"], 2), "notas": len(a["notas"]), "cadencia": cad["rotulo"], "proxima": cad["proxima"], "contrato": f.get("tem_contrato") == "S",
                    "estrategico": f.get("estrategico") == "S", "recs": recs.get(doc, 0)})
    out.sort(key=lambda x: -x["valor"])
    return {"fornecedores": out, "moeda": moeda_exib(), "periodo": rot}


def a_fornecedor(u):
    doc = str(B.get("doc") or "")
    f = fornecedores_map().get(doc)
    if not f:
        raise Falha("Fornecedor nao encontrado.")
    ini, fim, rot = periodo_req()
    L = [l for l in linhas_filtradas(u, ini, fim) if l["forn"] == doc]
    lim = num(cfg("limiares").get("cadencia_variacao_pct"), 60)
    cats, mensal, subs = {}, {}, {}
    for l in L:
        cats[l["cat"]] = cats.get(l["cat"], 0) + l["vd"]
        mensal[l["data"][:7]] = mensal.get(l["data"][:7], 0) + l["vd"]
        subs.setdefault((l["cat"], l["sub"]), []).append(l["d"])
    cad = cadencia([l["d"] for l in L], lim)
    ns = sorted(set(l["nk"] for l in L))
    notas = [linha_nota(n) for n in todas_notas() if n["_k"] in ns]
    notas.sort(key=lambda x: x["data"] or "", reverse=True)
    recs = [rec_card(r) for r in recs_visiveis(u, so_ativas=False) if any(x.get("doc") == doc for x in (uz(r.get("escopo_json"), {}) or {}).get("fornecedores") or [])]
    cpf = f.get("tipo_doc") == "CPF"
    return {"fornecedor": {"doc_raw": doc, "doc": doc_tela(doc), "tipo_doc": f.get("tipo_doc"), "razao_social": f.get("razao_social"),
                           "nome_fantasia": "" if cpf else f.get("nome_fantasia"), "cidade": "" if cpf else f.get("cidade"), "uf": f.get("uf"), "pais": f.get("pais"),
                           "atividade": f.get("atividade"), "porte": f.get("porte"), "situacao": f.get("situacao_cadastral"), "tem_contrato": f.get("tem_contrato") == "S",
                           "vigencia": f.get("contrato_vigencia"), "estrategico": f.get("estrategico") == "S", "observacao": f.get("observacao")},
            "moeda": moeda_exib(), "periodo": rot, "gasto": round(sum(l["vd"] for l in L), 2), "mensal": sorted(mensal.items()),
            "categorias": [{"categoria": k, "valor": round(v, 2)} for k, v in sorted(cats.items(), key=lambda kv: -kv[1])],
            "cadencia": cad, "cadencias": [{"categoria": k[0], "subcategoria": k[1], "cadencia": cadencia(v, lim)} for k, v in subs.items()],
            "notas": notas[:200], "recomendacoes": recs}


def a_fornecedor_salvar(u):
    exige(u, "gestor", "analista", "comprador", "admin")
    doc = str(B.get("doc") or "")
    f = fornecedores_map().get(doc)
    if not f:
        raise Falha("Fornecedor nao encontrado.")
    d = {}
    if "tem_contrato" in B:
        d["tem_contrato"] = "S" if B.get("tem_contrato") in (True, "S", "true", 1) else "N"
    if "vigencia" in B:
        vi = [data_iso(x) for x in str(B.get("vigencia") or "").replace(" a ", "|").split("|")]
        d["contrato_vigencia"] = " a ".join(x for x in vi if x)
    if "estrategico" in B:
        d["estrategico"] = "S" if B.get("estrategico") in (True, "S", "true", 1) else "N"
    if "observacao" in B:
        d["observacao"] = limpa_txt(B.get("observacao"), 500)
    gravar("fornecedores", d, f["_k"])
    auditar("fornecedor", doc, "fornecedor_editado", u["op"], json.dumps(d, ensure_ascii=False))
    return {"mensagem": "Fornecedor atualizado. As recomendacoes serao recalculadas."}


# ------------------------------------------------------------ recomendacoes
def a_recomendacoes(u):
    f = filtros_req()
    rs = recs_visiveis(u)
    if f.get("status"):
        rs = [r for r in rs if r.get("status") == f["status"]]
    else:
        rs = [r for r in rs if r.get("status") not in ("descartada", "concluida")] if not f.get("todas") else rs
    if f.get("prioridade"):
        rs = [r for r in rs if r.get("prioridade") == f["prioridade"]]
    if f.get("tipo"):
        rs = [r for r in rs if r.get("tipo") == f["tipo"]]
    if f.get("categoria"):
        rs = [r for r in rs if (uz(r.get("escopo_json"), {}) or {}).get("categoria") == f["categoria"]]
    if f.get("responsavel"):
        rs = [r for r in rs if (r.get("responsavel") or "") == ("" if f["responsavel"] == "ninguem" else f["responsavel"])]
    hist = [rec_card(r) for r in ordenar_recs([r for r in recs_visiveis(u, so_ativas=False) if r.get("status") in ("concluida", "descartada") or r.get("ativa") == "N"])][:100]
    realizada = sum((c["economia_realizada"] or 0) for c in hist if c["status"] == "concluida")
    return {"recomendacoes": [rec_card(r) for r in ordenar_recs(rs)], "manchete": manchete(u), "moeda": moeda_exib(), "historico": hist,
            "economia_realizada": round(realizada, 2), "responsaveis": [{"op": x.get("operador_cod"), "nome": x.get("nome")} for x in usuarios() if x.get("ativo") != "N"]}


def achar_rec(k):
    for r in recs_todas():
        if r["_k"] == str(k):
            return r
    raise Falha("Recomendacao nao encontrada.")


def a_recomendacao(u):
    r = achar_rec(B.get("k"))
    esc = uz(r.get("escopo_json"), {}) or {}
    if not visivel_cat(u, esc.get("categoria")):
        raise Falha("Seu perfil nao permite ver esta recomendacao.")
    fj = uz(r.get("fatores_json"), {}) or {}
    nj = uz(r.get("notas_json"), {}) or {}
    card = rec_card(r)
    return {"rec": card, "fatores": fj.get("fatores") or [], "escopo": esc, "notas": [{"k": n[0], "chave_unica": n[1], "numero": n[2], "data": n[3], "valor": round(n[4], 2),
                                                                                       "fornecedor": n[5] if len(n) > 5 else ""} for n in nj.get("notas") or []],
            "evidencias": fj.get("evidencias") or [], "riscos": fj.get("riscos") or [], "passos": fj.get("passos") or [], "confianca": fj.get("confianca"),
            "historico": uz(r.get("historico_json"), []) or [], "moeda": moeda_exib(), "periodo": fj.get("periodo"), "resultado": r.get("resultado"),
            "motivo_descarte": r.get("motivo_descarte"), "integracao": {"rfq": False, "contrato": False,
                                                                         "aviso": "A abertura automatica de RFQ e contrato no NEXO sera ligada na fase de integracao. Por enquanto, registre a decisao e baixe o escopo em planilha."}}


MOTIVOS_DESCARTE = ("ja tem contrato", "fornecedor estrategico", "sem alternativa", "valor irrelevante", "outro")


def a_rec_acao(u):
    r = achar_rec(B.get("k"))
    esc = uz(r.get("escopo_json"), {}) or {}
    exige(u, "gestor", "analista", "comprador")
    if so_comprador(u) and esc.get("categoria") not in u["categorias"]:
        raise Falha("Comprador so decide recomendacoes das suas categorias.")
    acao = str(B.get("acao_rec") or "")
    h = uz(r.get("historico_json"), []) or []
    fj = uz(r.get("fatores_json"), {}) or {}
    d = {"atualizada_em": agora_txt()}
    msg = ""
    if acao == "analisar":
        d["status"] = "analise"
        msg = "Em analise"
    elif acao == "aceitar":
        passo = str(B.get("proximo_passo") or "")
        if passo not in ("rfq", "contrato", "fora"):
            raise Falha("Escolha o proximo passo: abrir RFQ, abrir contrato ou tratar fora do NEXO.")
        d.update({"status": "aceita", "proximo_passo": passo})
        base = {}
        for it in esc.get("itens") or []:
            if num(it.get("qtd")) > 0:
                base[it["norm"]] = num(it.get("valor")) / num(it.get("qtd")) * (num(r.get("enderecavel_brl")) / (num(fj.get("end_disp")) or num(r.get("enderecavel_brl")) or 1))
        esc["baseline"] = base
        d["escopo_json"] = esc
        msg = {"rfq": "Aceita: abrir RFQ", "contrato": "Aceita: abrir contrato", "fora": "Aceita: tratar fora do NEXO"}[passo]
    elif acao == "executar":
        d["status"] = "execucao"
        msg = "Em execucao"
    elif acao == "concluir":
        res = limpa_txt(B.get("resultado"), 500)
        if not res:
            raise Falha("Informe o resultado (preco ou condicao negociada, contrato fechado).")
        d.update({"status": "concluida", "resultado": res})
        fj["concluida_em"] = agora_txt()
        if B.get("economia_informada") not in (None, ""):
            fj["economia_informada"] = num(B.get("economia_informada"))
        d["fatores_json"] = fj
        if r.get("proximo_passo") == "contrato":
            for f in esc.get("fornecedores") or []:
                fr = fornecedores_map().get(f["doc"])
                if fr:
                    gravar("fornecedores", {"tem_contrato": "S"}, fr["_k"])
        msg = "Concluida"
    elif acao == "atribuir":
        op = str(B.get("responsavel") or "")
        if op and not any(x.get("operador_cod") == op for x in usuarios()):
            raise Falha("Responsavel nao cadastrado no NexoSpend NF.")
        d["responsavel"] = op
        if op:
            avisar(op, "atribuida", "Recomendacao atribuida a voce: %s" % r.get("titulo"), "rec:" + r["_k"])
        msg = "Atribuida a " + (next((x.get("nome") for x in usuarios() if x.get("operador_cod") == op), op) or "ninguem")
    elif acao == "adiar":
        ate = data_iso(B.get("ate"))
        if not ate or ate <= hoje().isoformat():
            raise Falha("Informe uma data futura para o adiamento.")
        d.update({"status": "adiada", "adiada_ate": ate})
        msg = "Adiada ate " + data_br(ate)
    elif acao == "descartar":
        mot = str(B.get("motivo") or "").strip().lower()
        mot = next((m for m in MOTIVOS_DESCARTE if sem_acento(m) == sem_acento(mot)), "")
        if mot not in MOTIVOS_DESCARTE:
            raise Falha("Escolha o motivo do descarte.")
        obs = limpa_txt(B.get("obs"), 300)
        if mot == "outro" and not obs:
            raise Falha("Descreva o motivo.")
        d.update({"status": "descartada", "motivo_descarte": mot + (": " + obs if obs else ""), "enderecavel_descarte_brl": r.get("enderecavel_brl"), "ativa": "N", "aviso": ""})
        fs = [fornecedores_map().get(f["doc"]) for f in esc.get("fornecedores") or []]
        if mot == "ja tem contrato":
            for fr in fs:
                if fr and r.get("tipo") in ("contrato", "formalizar", "volume"):
                    gravar("fornecedores", {"tem_contrato": "S"}, fr["_k"])
        if mot == "fornecedor estrategico":
            for fr in fs:
                if fr and len(fs) == 1:
                    gravar("fornecedores", {"estrategico": "S"}, fr["_k"])
        msg = "Descartada (%s)" % mot
    elif acao == "reabrir":
        d.update({"status": "nova", "ativa": "S"})
        msg = "Reaberta"
    elif acao == "premissa":
        mn, mx = num(B.get("min")), num(B.get("max"))
        if r.get("tipo") == "preco" or mn < 0 or mx < mn or mx > 100:
            raise Falha("Premissa invalida.")
        e_disp, e_brl = num(fj.get("end_disp")) or num(r.get("enderecavel_brl")), num(r.get("enderecavel_brl"))
        extra = 0.0
        if r.get("tipo") == "tail":
            extra = num(fj.get("eco_min_disp")) - e_disp * num((cfg("tipos").get("tail") or {}).get("min")) / 100.0
        fj.update({"eco_min_disp": round(e_disp * mn / 100 + extra, 2), "eco_max_disp": round(e_disp * mx / 100 + extra, 2), "premissa_override": [mn, mx]})
        f_brl = (e_brl / e_disp) if e_disp else 1.0
        d.update({"fatores_json": fj, "economia_min_brl": round(fj["eco_min_disp"] * f_brl, 2), "economia_max_brl": round(fj["eco_max_disp"] * f_brl, 2),
                  "premissa": "%s-%s%% (editada por %s)" % (br(mn, 0), br(mx, 0), u["nome"])})
        msg = "Premissa atualizada"
    else:
        raise Falha("Acao invalida.")
    h.append({"q": agora_txt(), "o": msg, "a": u["nome"]})
    d["historico_json"] = h
    gravar("recomendacoes", d, r["_k"])
    auditar("recomendacao", r["_k"], acao, u["op"], msg)
    return {"mensagem": msg}


# ------------------------------------------------------------ configuracoes / usuarios / avisos
SECOES = ("empresas", "preferencias", "pesos", "tipos", "limiares", "entradas", "avisos", "onboarding")


def a_config(u):
    exige(u, "admin")
    regras = [{"k": r["_k"], "fornecedor": doc_tela(r.get("fornecedor_doc")), "fornecedor_nome": (fornecedores_map().get(r.get("fornecedor_doc")) or {}).get("razao_social"),
               "item": r.get("item_norm"), "categoria": r.get("categoria"), "subcategoria": r.get("subcategoria"), "por": r.get("criada_por"), "quando": r.get("criada_em"),
               "ativa": r.get("ativa") != "N"} for r in ler("regras") if r.get("origem") != "historico"]
    cats = [{"k": c["_k"], "categoria": c["categoria"], "subcategoria": c["subcategoria"], "descricao": c.get("descricao"), "natureza": c.get("natureza"),
             "ativa": c.get("ativa") != "N"} for c in ler("categorias")]
    erp = cfg("erp_chave")
    return {"secoes": dict((s, cfg(s)) for s in SECOES), "regras": regras, "categorias": cats, "email_entrada": NX.get("email_recebimento", ""),
            "erp": {"tem_chave": bool(erp), "chave_parcial": (str(erp)[:6] + "...") if erp else "", "url": NX["urls"]["recebimento"]}, "motor": cfg("motor_estado") or {}}


def a_config_salvar(u):
    exige(u, "admin")
    s = str(B.get("secao") or "")
    v = B.get("valor")
    if s not in SECOES:
        raise Falha("Secao invalida.")
    if s == "empresas":
        if not isinstance(v, list):
            raise Falha("Lista de empresas invalida.")
        out = []
        for e in v[:100]:
            c = so_doc(e.get("cnpj"))
            if not cnpj_ok(c):
                raise Falha("CNPJ invalido: %s" % e.get("cnpj"))
            out.append({"cnpj": c, "nome": limpa_txt(e.get("nome"), 120), "entidade": limpa_txt(e.get("entidade"), 120), "pais": limpa_txt(e.get("pais") or "Brasil", 60)})
        v = out
    elif s == "preferencias":
        p = cfg("preferencias")
        for k in ("moeda", "entrega_futura", "pais_kpi", "sem_autorizacao"):
            if k in v:
                p[k] = str(v[k])[:20]
        for k in ("periodo_meses", "limite_compra_pequena", "valor_minimo_oportunidade", "certeza_revisao", "custo_por_pedido", "meses_minimos"):
            if k in v:
                p[k] = num(v[k])
        if p["moeda"] not in SIMBOLO:
            raise Falha("Moeda nao suportada.")
        if p["moeda"] != "BRL":
            ptax_atual(p["moeda"])
        if not 1 <= p["periodo_meses"] <= 36 or not 50 <= p["certeza_revisao"] <= 99:
            raise Falha("Valores fora da faixa permitida.")
        v = p
    elif s in ("pesos", "limiares"):
        base = cfg(s)
        for k in base:
            if k in v:
                base[k] = num(v[k])
        if s == "pesos" and sum(base.values()) <= 0:
            raise Falha("Os pesos precisam somar mais que zero.")
        v = base
    elif s in ("tipos", "entradas", "avisos", "onboarding"):
        base = cfg(s)
        if isinstance(v, dict):
            for k, x in v.items():
                if k in base and isinstance(base[k], dict) and isinstance(x, dict):
                    base[k].update(x)
                elif k in base:
                    base[k] = x
        v = base
    cfg_set(s, v, u["op"])
    auditar("config", s, "config_salva", u["op"], json.dumps(v, ensure_ascii=False)[:1000])
    return {"mensagem": "Configuracao salva.", "valor": v, "recalcular": s in ("preferencias", "pesos", "tipos", "limiares")}


def a_erp_chave(u):
    exige(u, "admin")
    import secrets
    k = secrets.token_hex(20)
    cfg_set("erp_chave", k, u["op"])
    auditar("config", "erp_chave", "chave_gerada", u["op"], "")
    return {"mensagem": "Chave gerada. Copie agora: ela nao sera exibida de novo.", "chave": k}


def a_categoria_salvar(u):
    exige(u, "admin")
    op = str(B.get("op") or "")
    cats = ler("categorias")
    if op == "criar":
        c, s = limpa_txt(B.get("categoria"), 80).strip(), limpa_txt(B.get("subcategoria"), 80).strip()
        if not c or not s or any(x["categoria"] == c and x["subcategoria"] == s for x in cats):
            raise Falha("Informe categoria e subcategoria novas.")
        gravar("categorias", {"categoria": c, "subcategoria": s, "descricao": limpa_txt(B.get("descricao"), 200), "natureza": str(B.get("natureza") or "mercadoria"),
                              "ativa": "S", "palavras": limpa_txt(B.get("palavras"), 300), "ncm_prefixos": "", "servico_codigos": "", "cnae_prefixos": "", "exemplos": ""})
        msg = "Subcategoria criada"
    else:
        alvo = [x for x in cats if x["_k"] == str(B.get("k"))]
        if not alvo:
            raise Falha("Subcategoria nao encontrada.")
        a = alvo[0]
        if op in ("ocultar", "mostrar"):
            gravar("categorias", {"ativa": "N" if op == "ocultar" else "S"}, a["_k"])
            msg = "Subcategoria %s" % ("oculta" if op == "ocultar" else "visivel")
        elif op == "renomear":
            novo = limpa_txt(B.get("novo"), 80).strip()
            campo = "categoria" if B.get("nivel") == "categoria" else "subcategoria"
            if not novo:
                raise Falha("Informe o novo nome.")
            antigo = a[campo]
            alvos = [x for x in cats if x[campo] == antigo and (campo == "subcategoria" and x["_k"] == a["_k"] or campo == "categoria")]
            for x in alvos:
                gravar("categorias", {campo: novo}, x["_k"])
            n_it = 0
            for n in todas_notas():
                d = dados_nota(n)
                mud = False
                for it in d.get("itens") or []:
                    if it.get(campo) == antigo and (campo == "categoria" or it.get("categoria") == a["categoria"]):
                        it[campo] = novo
                        mud = True
                        n_it += 1
                if mud:
                    salvar_itens(n, d, "Categoria renomeada: %s -> %s" % (antigo, novo), u)
            for r in ler("regras"):
                if r.get(campo) == antigo and (campo == "categoria" or r.get("categoria") == a["categoria"]):
                    gravar("regras", {campo: novo}, r["_k"])
            msg = "Renomeada (%d itens atualizados)" % n_it
        else:
            raise Falha("Operacao invalida.")
    auditar("config", "categorias", op, u["op"], json.dumps(B.get("k") or B.get("subcategoria"), ensure_ascii=False))
    return {"mensagem": msg, "recalcular": True}


def a_regra_alternar(u):
    exige(u, "admin")
    rs = [r for r in ler("regras") if r["_k"] == str(B.get("k"))]
    if not rs:
        raise Falha("Regra nao encontrada.")
    gravar("regras", {"ativa": "S" if B.get("ativa") in (True, "S") else "N"}, rs[0]["_k"])
    auditar("regra", rs[0]["_k"], "regra_alterada", u["op"], str(B.get("ativa")))
    return {"mensagem": "Regra atualizada"}


def a_usuarios(u):
    exige(u, "admin")
    ops = []
    try:
        r = requests.post(API + "/Operadores/lista", headers=H(), json={"Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on"}, "Pesquisa": "", "Ativo": "S",
                                                                        "Ordem": [{"Coluna": "Nome", "Direcao": "true"}]}, timeout=40)
        ops = [{"op": str(x.get("Chave")), "nome": ("%s %s" % (x.get("Nome") or "", x.get("Sobrenome") or "")).strip(), "email": x.get("Email") or ""} for x in (r.json() or {}).get("root") or []]
    except Exception:
        pass
    return {"usuarios": [{"k": x["_k"], "op": x.get("operador_cod"), "nome": x.get("nome"), "email": x.get("email"), "perfis": uz(x.get("perfis"), []) or [],
                          "categorias": uz(x.get("categorias"), []) or [], "ativo": x.get("ativo") != "N"} for x in usuarios()],
            "operadores": ops, "perfis": list(PERFIS_APP), "categorias": sorted(set(c["categoria"] for c in categorias()))}


def a_usuario_salvar(u):
    exige(u, "admin")
    op = re.sub(r"\D", "", str(B.get("op") or ""))
    if not op:
        raise Falha("Escolha o operador.")
    perfis = [p for p in (B.get("perfis") or []) if p in PERFIS_APP]
    cats = [str(c)[:80] for c in (B.get("categorias") or [])]
    ex = [x for x in usuarios() if x.get("operador_cod") == op]
    d = {"operador_cod": op, "nome": limpa_txt(B.get("nome"), 120), "email": limpa_txt(B.get("email"), 120), "perfis": perfis, "categorias": cats,
         "ativo": "N" if B.get("ativo") in (False, "N") else "S"}
    if not ex:
        d["criado_em"] = agora_txt()
    gravar("usuarios", d, ex[0]["_k"] if ex else "")
    auditar("usuario", op, "usuario_salvo", u["op"], json.dumps({"perfis": perfis, "categorias": cats, "ativo": d["ativo"]}, ensure_ascii=False))
    return {"mensagem": "Usuario salvo." + (" Atencao: comprador sem categoria nao vera dados." if "comprador" in perfis and not cats else "")}


def a_aviso_lido(u):
    ids = B.get("ks") or []
    for a in ler("avisos"):
        if a["_k"] in [str(x) for x in ids] or B.get("todos") == "S":
            l = uz(a.get("lido_por"), []) or []
            if u["op"] not in l:
                l.append(u["op"])
                gravar("avisos", {"lido_por": l}, a["_k"])
    return {"mensagem": "ok"}


def a_onboarding(u):
    exige(u, "admin")
    o = cfg("onboarding")
    for k in ("passo", "concluido", "pulados"):
        if k in B:
            o[k] = B[k]
    cfg_set("onboarding", o, u["op"])
    return {"onboarding": o}


def csv_txt(cab, linhas):
    def c(v):
        if isinstance(v, float):
            v = br(v, 2)
        s = str("" if v is None else v).replace('"', "'")
        return '"%s"' % s if (";" in s or "\n" in s) else s
    return "\n".join([";".join(cab)] + [";".join(c(x) for x in l) for l in linhas])


def a_exportar(u):
    vis = str(B.get("visao") or "itens")
    ini, fim, rot = periodo_req()
    moeda = moeda_exib()
    if vis == "itens":
        L = linhas_filtradas(u, ini, fim, filtros_req())
        ns = dict((n["_k"], n) for n in todas_notas())
        txt = csv_txt(["data", "nota", "fornecedor", "documento", "pais", "categoria", "subcategoria", "item", "quantidade", "unidade", "valor_" + moeda, "valor_BRL"],
                      [[data_br(l["data"]), l["num"], l["fnome"], doc_tela(l["forn"]), l["pais"], l["cat"], l["sub"], l["desc"], l["qtd"], l["un"], l["vd"], l["v"]] for l in L])
    elif vis == "notas":
        r = a_notas(u)
        B["pagina"] = 0
        todas = []
        for p in range(r["paginas"]):
            B["pagina"] = p
            todas += a_notas(u)["notas"]
        txt = csv_txt(["data", "tipo", "numero", "fornecedor", "documento", "valor_" + moeda, "moeda_original", "valor_original", "categoria", "status", "motivo", "origens"],
                      [[data_br(n["data"]), n["tipo"], n["numero"], n["fornecedor"], n["doc"], n["valor"], n["moeda_original"], n["valor_original"], n["categoria"], n["status_txt"],
                        n["motivo"], ", ".join(n["origens"])] for n in todas])
    elif vis == "fornecedores":
        fs = a_fornecedores(u)["fornecedores"]
        txt = csv_txt(["fornecedor", "documento", "pais", "categoria", "gasto_" + moeda, "notas", "cadencia", "proxima_prevista", "contrato", "recomendacoes_abertas"],
                      [[f["nome"], f["doc"], f["pais"], f["categoria"], f["valor"], f["notas"], f["cadencia"], data_br(f["proxima"]), "sim" if f["contrato"] else "nao", f["recs"]] for f in fs])
    elif vis == "escopo":
        r = a_recomendacao(u)
        txt = csv_txt(["item", "quantidade_historica", "unidade", "valor_" + moeda, "fornecedores"],
                      [[i.get("desc"), i.get("qtd"), i.get("un"), i.get("valor"), ", ".join(i.get("forns") or [])] for i in r["escopo"].get("itens") or []])
    else:
        rs = a_recomendacoes(u)["recomendacoes"]
        txt = csv_txt(["prioridade", "score", "tipo", "titulo", "acao", "enderecavel_" + moeda, "economia_min", "economia_max", "premissa", "status"],
                      [[r["prioridade"], r["score"], r["tipo_txt"], r["titulo"], r["acao"], r["enderecavel"], r["eco_min"], r["eco_max"], r["premissa"], r["status"]] for r in rs])
    auditar("entrada", vis, "exportacao", u["op"], rot)
    return {"nome": "nexospend_%s_%s.csv" % (vis, hoje().isoformat()), "csv": txt}


def a_demo_limpar(u):
    exige(u, "admin")
    demo = [n for n in ler("notas") if "Demonstracao" in (uz(n.get("origens"), []) or [])]
    ks = set(n["_k"] for n in demo)
    chs = set(n.get("chave_unica") for n in demo)
    docs = set(n.get("fornecedor_doc") for n in demo)
    resto = set(n.get("fornecedor_doc") for n in ler("notas") if n["_k"] not in ks)
    tarefas = [("notas", n["_k"]) for n in demo]
    tarefas += [("arquivos", a["_k"]) for a in ler("arquivos") if a.get("nota_chave") in chs]
    for r in ler("recomendacoes"):
        ns = [x[0] for x in (uz(r.get("notas_json"), {}) or {}).get("notas") or []]
        if ns and all(x in ks for x in ns):
            tarefas.append(("recomendacoes", r["_k"]))
    so_demo = docs - resto
    tarefas += [("fornecedores", f["_k"]) for f in ler("fornecedores") if f.get("documento") in so_demo]
    tarefas += [("regras", r["_k"]) for r in ler("regras") if r.get("fornecedor_doc") in so_demo]
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(lambda t: apagar(t[0], t[1]), tarefas))
    auditar("nota", "demo", "demo_apagada", u["op"], "%d notas, %d registros" % (len(demo), len(tarefas)))
    return {"mensagem": "Dados de demonstracao apagados: %d notas (%d registros no total)." % (len(demo), len(tarefas)), "recalcular": True}


def a_nota_acao(u):
    n = achar_nota(B.get("k"))
    acao = str(B.get("acao_nota") or "")
    exige(u, "analista", "fiscal", "admin")
    if acao == "nao_e_nota":
        h = uz(n.get("historico_json"), []) or []
        h.append({"q": agora_txt(), "o": "Marcada como nao e nota", "a": u["nome"]})
        gravar("notas", {"status": "nao_e_nota", "motivo": "Marcada como nao e nota por " + u["nome"], "valor_gasto_brl": "0", "historico_json": z(h)}, n["_k"])
        auditar("nota", n.get("chave_unica"), "nao_e_nota", u["op"], "")
        return {"mensagem": "Nota retirada do banco."}
    raise Falha("Acao invalida.")


# ------------------------------------------------------------ MIA (assistente da tela inicial, so leitura)
def ia_texto(system, user, timeout=45):
    try:
        r = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H(), json={"system": system, "user": user}, timeout=timeout)
        return str((r.json() or {}).get("response") or "").strip()
    except Exception:
        return ""


def contexto_mia(u):
    ini, fim, rot = periodo_req()
    moeda = moeda_exib()
    L = linhas_filtradas(u, ini, fim, {})
    ns = [n for n in todas_notas() if n.get("data_emissao") and ini < (dt(n["data_emissao"]) or ini) <= fim]
    if so_comprador(u):
        ns = [n for n in ns if n.get("categoria_principal") in u["categorias"]]
    cats, subs, forns, nomes, mensal = {}, {}, {}, {}, {}
    for l in L:
        cats[l["cat"]] = cats.get(l["cat"], 0) + l["vd"]
        subs[(l["cat"], l["sub"])] = subs.get((l["cat"], l["sub"]), 0) + l["vd"]
        forns[l["forn"]] = forns.get(l["forn"], 0) + l["vd"]
        nomes[l["forn"]] = l["fnome"]
        mensal[l["data"][:7]] = mensal.get(l["data"][:7], 0) + l["vd"]
    nf = {}
    for l in L:
        nf.setdefault(l["forn"], set()).add(l["nk"])
    recs = [rec_card(r) for r in ordenar_recs([r for r in recs_visiveis(u) if r.get("status") in ("nova", "analise", "aceita", "execucao")])]
    sete = (hoje() - datetime.timedelta(days=7)).isoformat()
    vis = [n for n in todas_notas() if not so_comprador(u) or n.get("categoria_principal") in u["categorias"]]
    origens = {}
    for n in vis:
        for o in uz(n.get("origens"), []) or []:
            origens[o] = origens.get(o, 0) + 1
    return {"moeda": moeda, "periodo": rot, "gasto": round(sum(l["vd"] for l in L), 2), "notas_periodo": len(ns), "notas_total": len(vis),
            "no_gasto": sum(1 for n in ns if n.get("status") in ("no_gasto", "revisao")), "fora": sum(1 for n in ns if n.get("status") in ("fora", "cancelada")),
            "revisao": sum(1 for n in vis if n.get("status") == "revisao"), "problema": sum(1 for n in vis if n.get("status") in ("problema", "conferencia")),
            "recentes": sum(1 for n in vis if (n.get("recebida_em") or "")[:10] >= sete), "origens": origens,
            "fornecedores": len(forns), "paises": sorted(set(l["pais"] for l in L)),
            "categorias": [{"nome": k, "valor": round(v, 2)} for k, v in sorted(cats.items(), key=lambda kv: -kv[1])],
            "subcategorias": [{"nome": "%s â€º %s" % k, "valor": round(v, 2)} for k, v in sorted(subs.items(), key=lambda kv: -kv[1])[:10]],
            "top_fornecedores": [{"nome": nomes.get(k) or doc_tela(k), "doc": k, "valor": round(v, 2), "notas": len(nf.get(k, ()))}
                                 for k, v in sorted(forns.items(), key=lambda kv: -kv[1])[:10]],
            "mensal": [{"mes": k, "valor": round(v, 2)} for k, v in sorted(mensal.items())],
            "recomendacoes": [{"k": r["k"], "titulo": r["titulo"], "acao": r["acao"], "score": r["score"], "prioridade": r["prioridade"], "enderecavel": r["enderecavel"],
                               "eco_min": r["eco_min"], "eco_max": r["eco_max"], "tipo": r["tipo_txt"]} for r in recs[:8]],
            "manchete": manchete(u), "_recs": recs[:3]}


def fmt_v(v, moeda):
    return dinheiro(v, moeda, 0)


def numeros_ok(txt, ctx, minimo=3):
    """Todo numero com `minimo`+ digitos no texto precisa existir no contexto (evita numero inventado)."""
    perm = set()

    def add(v):
        try:
            x = float(v)
        except Exception:
            return
        for c in (0, 1, 2):
            perm.add(re.sub(r"\D", "", br(x, c)))
        perm.add(str(int(round(x))))
        if abs(x) >= 1000:
            perm.add(re.sub(r"\D", "", br(x / 1000.0, 1)))
            perm.add(str(int(round(x / 1000.0))))
        if abs(x) >= 1e6:
            perm.add(re.sub(r"\D", "", br(x / 1e6, 1)))
            perm.add(re.sub(r"\D", "", br(x / 1e6, 2)))

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                walk(v)
        elif isinstance(o, (int, float)):
            add(o)
        elif isinstance(o, str):
            for m in re.findall(r"\d[\d.,]*", o):
                perm.add(re.sub(r"\D", "", m))
    walk(ctx)
    for m in re.findall(r"\d[\d.,]*\d|\d", txt):
        d = re.sub(r"\D", "", m)
        if len(d) < minimo or d in perm or (len(d) == 4 and d[:2] == "20"):
            continue
        return False
    return True


def blocos_mia(q, ctx):
    """Escolhe tabelas/graficos pela pergunta (regras simples, sempre com os numeros calculados)."""
    t = sem_acento(q).lower()
    mo = ctx["moeda"]
    bl, acoes = [], []
    if re.search(r"fornecedor|quem .*compr|com quem", t):
        bl.append({"tipo": "tabela", "titulo": "Maiores fornecedores Â· " + ctx["periodo"], "cab": ["Fornecedor", "Notas", "Gasto"], "num": [1, 2],
                   "linhas": [[f["nome"], str(f["notas"]), fmt_v(f["valor"], mo)] for f in ctx["top_fornecedores"][:8]]})
        acoes.append({"rotulo": "Abrir fornecedores", "tela": "forns"})
    if re.search(r"categori|em que|onde .*gast|subcategori", t):
        bl.append({"tipo": "barras", "titulo": "Gasto por categoria Â· " + ctx["periodo"], "itens": [{"rot": c["nome"], "val": c["valor"], "txt": fmt_v(c["valor"], mo)} for c in ctx["categorias"][:8]]})
        acoes.append({"rotulo": "Ver visÃ£o geral", "tela": "visao"})
    if re.search(r"mes|mensal|evolu|tendenc|ao longo", t):
        bl.append({"tipo": "colunas", "titulo": "Gasto por mÃªs", "itens": [{"rot": m["mes"], "val": m["valor"], "txt": fmt_v(m["valor"], mo)} for m in ctx["mensal"][-12:]]})
    if re.search(r"recomend|oportunid|economi|sourcing|prioridad|contrato|consolid|negoci", t):
        bl.append({"tipo": "recs", "itens": ctx["_recs"]})
        acoes.append({"rotulo": "Abrir recomendaÃ§Ãµes", "tela": "recs"})
    if re.search(r"revis|classific", t) and ctx["revisao"]:
        acoes.append({"rotulo": "Revisar %d nota(s)" % ctx["revisao"], "tela": "revisao"})
    if re.search(r"problema|erro|rejeit|nao entr", t) and ctx["problema"]:
        acoes.append({"rotulo": "Ver %d com problema" % ctx["problema"], "tela": "notas", "extra": {"aba": "problema"}})
    if re.search(r"certificad|sefaz|automatic|nfs-?e nacional|busca", t):
        acoes.append({"rotulo": "Configurar certificado e SEFAZ", "tela": "config", "extra": {"aba": "certificado"}})
    if re.search(r"envi|subir|upload|import|xml", t):
        acoes.append({"rotulo": "Enviar notas", "tela": "_enviar"})
    if re.search(r"gasto|quanto|total|resumo|panorama|visao", t) and not bl:
        bl.append({"tipo": "kpis", "itens": [{"rot": "Gasto Â· " + ctx["periodo"], "val": fmt_v(ctx["gasto"], mo)}, {"rot": "Notas no perÃ­odo", "val": br(ctx["notas_periodo"], 0)},
                                             {"rot": "Fornecedores", "val": br(ctx["fornecedores"], 0)}, {"rot": "Oportunidade mapeada", "val": fmt_v(ctx["manchete"]["valor"], mo)}]})
    return bl, acoes


def resposta_regras(q, ctx):
    t = sem_acento(q).lower()
    mo = ctx["moeda"]
    if not ctx["notas_total"]:
        if re.search(r"certificad|sefaz|automatic|busca", t):
            return ("Para ligar a busca automÃ¡tica: 1) abra ConfiguraÃ§Ãµes â€º Certificado e SEFAZ; 2) envie o arquivo .pfx ou .p12 do e-CNPJ A1 e a senha; "
                    "3) escolha a UF da empresa e deixe ligadas as buscas de NF-e e NFS-e; 4) se quiser os itens das NF-e, ligue a ciÃªncia da operaÃ§Ã£o; "
                    "5) clique em Buscar agora. Depois disso eu consulto a SEFAZ e o Ambiente Nacional de hora em hora.")
        if re.search(r"envi|subir|upload|import|xml|zip", t):
            return ("Clique em Enviar notas (no topo) e arraste os XML das NF-e/NFS-e, PDFs ou um ZIP com tudo. Cada arquivo mostra o resultado: nova, jÃ¡ existia, "
                    "com problema ou nÃ£o Ã© nota. Assim que entrarem, eu classifico os gastos e monto o painel e as recomendaÃ§Ãµes.")
        return ("Ainda nÃ£o tenho notas para analisar. Envie os XML das notas recebidas (ou um ZIP) em Enviar notas, ou cadastre o certificado A1 em "
                "ConfiguraÃ§Ãµes â€º Certificado e SEFAZ para eu buscar sozinha as notas emitidas contra o seu CNPJ.")
    partes = []
    if re.search(r"fornecedor|com quem", t) and ctx["top_fornecedores"]:
        f = ctx["top_fornecedores"][0]
        partes.append("O maior fornecedor no perÃ­odo Ã© %s, com %s em %d nota(s)." % (f["nome"], fmt_v(f["valor"], mo), f["notas"]))
    if re.search(r"categori|em que|onde .*gast", t) and ctx["categorias"]:
        c = ctx["categorias"][0]
        partes.append("A categoria com mais gasto Ã© %s: %s de %s no total." % (c["nome"], fmt_v(c["valor"], mo), fmt_v(ctx["gasto"], mo)))
    if re.search(r"recomend|oportunid|economi|sourcing|prioridad", t):
        if ctx["recomendacoes"]:
            r = ctx["recomendacoes"][0]
            partes.append("Mapeei %d oportunidade(s), somando %s de gasto endereÃ§Ã¡vel. A primeira da fila Ã© \"%s\" (score %d/100): %s." % (
                ctx["manchete"]["n"], fmt_v(ctx["manchete"]["valor"], mo), r["titulo"], r["score"], r["acao"]))
        else:
            partes.append("Ainda nÃ£o hÃ¡ oportunidade acima do valor mÃ­nimo. Com mais meses de notas eu passo a detectar recorrÃªncia e consolidaÃ§Ã£o.")
    if re.search(r"revis", t):
        partes.append("HÃ¡ %d nota(s) aguardando revisÃ£o de categoria." % ctx["revisao"] if ctx["revisao"] else "A fila de revisÃ£o estÃ¡ zerada.")
    if re.search(r"problema", t):
        partes.append("HÃ¡ %d nota(s) com problema." % ctx["problema"] if ctx["problema"] else "Nenhuma nota com problema.")
    if not partes:
        partes.append("Nos %s, o gasto foi de %s em %d nota(s) de %d fornecedor(es)%s." % (
            ctx["periodo"], fmt_v(ctx["gasto"], mo), ctx["no_gasto"], ctx["fornecedores"],
            (" Â· maior categoria: %s" % ctx["categorias"][0]["nome"]) if ctx["categorias"] else ""))
        if ctx["manchete"]["n"]:
            partes.append("HÃ¡ %s de gasto endereÃ§Ã¡vel em %d oportunidade(s) de sourcing." % (fmt_v(ctx["manchete"]["valor"], mo), ctx["manchete"]["n"]))
    return " ".join(partes)


def a_mia(u):
    ctx = contexto_mia(u)
    q = limpa_txt(B.get("pergunta"), 600).strip()
    mo = ctx["moeda"]
    if not q:
        cards = []
        if ctx["recomendacoes"]:
            r = ctx["recomendacoes"][0]
            cards.append({"cls": "", "titulo": r["titulo"], "texto": "Score %d/100 Â· %s endereÃ§Ã¡vel" % (r["score"], fmt_v(r["enderecavel"], mo)), "rec": r["k"]})
        if ctx["revisao"]:
            cards.append({"cls": "warn", "titulo": "%d nota(s) aguardando revisÃ£o" % ctx["revisao"], "texto": "Confirme as categorias sugeridas", "tela": "revisao"})
        if ctx["problema"]:
            cards.append({"cls": "err", "titulo": "%d nota(s) com problema" % ctx["problema"], "texto": "Notas que nÃ£o entraram no gasto", "tela": "notas", "extra": {"aba": "problema"}})
        if "admin" in u["perfis"] or "fiscal" in u["perfis"]:
            meta = cfg("certificado") or {}
            if not meta.get("cnpj"):
                cards.append({"cls": "warn", "titulo": "Busca automÃ¡tica desligada", "texto": "Envie o certificado A1 para trazer as notas da SEFAZ", "tela": "config", "extra": {"aba": "certificado"}})
            else:
                ue = (cfg("sefaz_estado") or {}).get("ultima_execucao") or {}
                dias = (dt(meta.get("valido_ate")) - hoje()).days if meta.get("valido_ate") else 0
                txt_c = "certificado vence em %d dia(s)" % dias
                if ue.get("q"):
                    txt_c = "Ãºltima busca %s Â· %s" % (data_br(ue.get("q")), txt_c)
                cards.append({"cls": "warn" if dias < 30 else "ok", "titulo": "Busca SEFAZ ligada Â· " + mascara_doc(meta["cnpj"]),
                              "texto": txt_c, "tela": "config", "extra": {"aba": "certificado"}})
        if ctx["recentes"]:
            cards.append({"cls": "ok", "titulo": "%d nota(s) nos Ãºltimos 7 dias" % ctx["recentes"], "texto": "Ver banco de notas", "tela": "notas"})
        sug = ["Quanto gastei nos Ãºltimos 12 meses?", "Quem sÃ£o meus maiores fornecedores?", "Em que categorias mais gasto?", "Quais oportunidades de economia vocÃª vÃª?",
               "Como foi o gasto mÃªs a mÃªs?"]
        if not ctx["notas_total"]:
            sug = ["Como envio minhas notas?", "Como ligo a busca automÃ¡tica da SEFAZ?"]
        return {"home": {"kpis": [{"rot": "Gasto Â· " + ctx["periodo"], "val": fmt_v(ctx["gasto"], mo)}, {"rot": "Notas no gasto", "val": br(ctx["no_gasto"], 0)},
                                  {"rot": "Fornecedores ativos", "val": br(ctx["fornecedores"], 0)}, {"rot": "Oportunidade mapeada", "val": fmt_v(ctx["manchete"]["valor"], mo)}],
                         "cards": cards[:4], "sugestoes": sug, "vazio": not ctx["notas_total"], "periodo": ctx["periodo"]}}
    bl, acoes = blocos_mia(q, ctx)
    hist = [x for x in (B.get("historico") or [])[-6:] if isinstance(x, dict)]
    publico = dict((k, v) for k, v in ctx.items() if not k.startswith("_"))
    txt = ""
    fonte = "regras"
    if ctx["notas_total"]:
        sist = ("Voce e a MIA, analista de compras do NexoSpend NF (gasto lido das notas fiscais da empresa). Responda em portugues do Brasil, em ate 110 palavras, "
                "tom direto e profissional, sem markdown pesado (pode usar listas com '- '). Use SOMENTE os numeros do JSON de contexto, sempre com moeda (%s) e periodo. "
                "Nunca invente fornecedores, valores ou percentuais. Se a pergunta nao puder ser respondida com o contexto, diga o que falta. "
                "Voce so le dados: nao promete abrir RFQ, contrato ou enviar e-mail; a decisao e da pessoa." % SIMBOLO.get(mo, mo))
        user = "CONTEXTO:\n" + json.dumps(publico, ensure_ascii=False)[:9000] + "\n\nCONVERSA ANTERIOR:\n" + "\n".join(
            "%s: %s" % ("Usuario" if x.get("r") == "u" else "MIA", limpa_txt(x.get("t"), 300)) for x in hist) + "\n\nPERGUNTA: " + q
        txt = ia_texto(sist, user)
        if txt and numeros_ok(txt, publico) and len(txt) < 1500:
            fonte = "ia"
        else:
            txt = ""
    if not txt:
        txt = resposta_regras(q, ctx)
    return {"resposta": limpa_txt(txt, 1500), "blocos": bl, "acoes": acoes, "fonte": fonte}


# ------------------------------------------------------------ Relatorio de insights
# Camadas: 1) todos os numeros calculados aqui, direto das notas; 2) agente redator escreve o resumo executivo;
# 3) agente revisor compara o rascunho com os fatos e corrige; 4) checagem automatica: numero que nao existe nos fatos derruba o texto.
SIS_REDATOR = ("[papel:redator_relatorio] Voce e analista senior de compras e escreve o relatorio executivo do NexoSpend NF (gasto lido das notas fiscais) para a diretoria, "
               "em portugues do Brasil, tom direto. Use SOMENTE os numeros e nomes do JSON e copie os valores ja formatados (com moeda). Nao invente causas, fornecedores, "
               "percentuais nem economias. Responda somente JSON: {\"resumo\": \"ate 90 palavras\", \"destaques\": [\"3 a 5 frases curtas, cada uma com um numero dos fatos\"], "
               "\"prioridades\": [\"3 a 5 acoes concretas para as proximas semanas, em ordem\"]}")
SIS_REVISOR = ("[papel:revisor_relatorio] Voce revisa um relatorio executivo de compras antes de ir para a diretoria. Compare cada frase do RASCUNHO com os FATOS: "
               "qualquer numero, nome, comparacao ou conclusao que nao esteja sustentado pelos fatos e um problema. Devolva a versao corrigida (mesmo formato), "
               "sem acrescentar numeros que nao estejam nos fatos. Responda somente JSON: {\"aprovado\": true, \"problemas\": [\"\"], "
               "\"versao\": {\"resumo\": \"\", \"destaques\": [\"\"], \"prioridades\": [\"\"]}}")


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def mes_br(k):
    return "%s/%s" % (k[5:7], k[:4])


def fatos_insights(u):
    ini, fim, rot = periodo_req()
    pref = cfg("preferencias")
    mo = moeda_exib()
    D = lambda v, c=0: dinheiro(v, mo, c)
    P = lambda v: br(v, 1) + "%"
    limite = int(num(pref.get("certeza_revisao"), 80))
    lim_peq = num(pref.get("limite_compra_pequena"), 2500)
    dur = fim - ini
    L = linhas_filtradas(u, ini, fim, {})
    Lant = linhas_filtradas(u, ini - dur, ini, {})
    Ltodas = linhas_filtradas(u)
    fm = fornecedores_map()
    gasto = sum(l["vd"] for l in L)
    gasto_ant = sum(l["vd"] for l in Lant)
    por_nota, forns, nomes, cats, cats_ant, mensal = {}, {}, {}, {}, {}, {}
    for l in L:
        por_nota[l["nk"]] = por_nota.get(l["nk"], 0) + l["vd"]
        forns[l["forn"]] = forns.get(l["forn"], 0) + l["vd"]
        nomes[l["forn"]] = l["fnome"]
        cats[l["cat"]] = cats.get(l["cat"], 0) + l["vd"]
        mensal[l["data"][:7]] = mensal.get(l["data"][:7], 0) + l["vd"]
    for l in Lant:
        cats_ant[l["cat"]] = cats_ant.get(l["cat"], 0) + l["vd"]
    ins = []

    def add(sec, impacto, titulo, texto, valor=None, acao=None):
        ins.append({"sec": sec, "impacto": impacto, "titulo": limpa_txt(titulo, 120), "texto": limpa_txt(texto, 400), "valor": valor, "acao": acao or {}})
    meses_ant = len(set(l["data"][:7] for l in Lant))
    # comparacao so vale se o periodo anterior tiver notas em pelo menos metade dos meses (senao o % engana)
    var = pct(gasto - gasto_ant, gasto_ant) if gasto_ant > 0 and meses_ant >= max(3, len(mensal) // 2) else None
    kpis = {"gasto": round(gasto, 2), "gasto_txt": D(gasto), "notas": len(por_nota), "fornecedores": len(forns), "linhas": len(L), "periodo": rot,
            "gasto_ant_txt": D(gasto_ant) if gasto_ant else "", "variacao_txt": ("%s%s" % ("+" if var >= 0 else "", P(var))) if var is not None else "",
            "media_mensal_txt": D(gasto / max(1, len(mensal))) if mensal else D(0)}
    if not L:
        return {"periodo": rot, "moeda": mo, "kpis": kpis, "insights": [], "oportunidades": [], "qualidade": {}, "previstas": [], "precos": [], "acoes": [], "vazio": True}
    txt = "Gasto de %s em %d notas de %d fornecedores (media de %s por mes com compra)" % (D(gasto), len(por_nota), len(forns), kpis["media_mensal_txt"])
    if var is not None:
        txt += "; %s contra o periodo anterior (%s)" % (kpis["variacao_txt"], D(gasto_ant))
    elif gasto_ant > 0:
        txt += "; sem comparacao com o periodo anterior (notas em so %d mes(es) antes de %s)" % (meses_ant, data_br(ini.isoformat()))
    add("panorama", "medio" if var is not None and abs(var) >= 15 else "baixo", "Panorama do gasto", txt, round(gasto, 2), {"tela": "visao"})
    if mensal:
        mp = max(mensal, key=mensal.get)
        add("panorama", "baixo", "Mes de maior gasto: %s" % mes_br(mp), "%s em %s (%s do periodo)" % (D(mensal[mp]), mes_br(mp), P(pct(mensal[mp], gasto))), round(mensal[mp], 2))
    # concentracao
    ordf = sorted(forns.items(), key=lambda kv: -kv[1])
    top1, top5 = ordf[0], sum(v for _, v in ordf[:5])
    acum, n80 = 0.0, 0
    for _, v in ordf:
        acum += v
        n80 += 1
        if acum >= 0.8 * gasto:
            break
    if pct(top1[1], gasto) >= 30:
        add("concentracao", "alto", "Dependencia de um fornecedor", "%s concentra %s do gasto (%s): vale ter contrato e uma alternativa qualificada" % (
            curto_nome(nomes[top1[0]]), P(pct(top1[1], gasto)), D(top1[1])), round(top1[1], 2), {"tela": "forns"})
    add("concentracao", "medio" if len(forns) > 10 and n80 <= max(3, len(forns) // 5) else "baixo", "Concentracao da base de fornecedores",
        "%d de %d fornecedores respondem por 80%% do gasto; os 5 maiores somam %s (%s)" % (n80, len(forns), D(top5), P(pct(top5, gasto))), round(top5, 2), {"tela": "forns"})
    # categorias
    oc = sorted(cats.items(), key=lambda kv: -kv[1])
    add("categorias", "baixo", "Maior categoria: %s" % oc[0][0], "%s (%s do gasto)%s" % (D(oc[0][1]), P(pct(oc[0][1], gasto)), (
        "; depois vem %s com %s" % (oc[1][0], D(oc[1][1]))) if len(oc) > 1 else ""), round(oc[0][1], 2), {"tela": "visao"})
    if var is not None:
        deltas = [(c, cats.get(c, 0), cats_ant.get(c, 0)) for c in set(cats) | set(cats_ant) if c != "Sem categoria"]
        sobe = [d for d in deltas if d[2] > 0 and d[1] - d[2] > 0]
        cai = [d for d in deltas if d[2] > 0 and d[1] - d[2] < 0]
        if sobe:
            c, a, b = max(sobe, key=lambda d: d[1] - d[2])
            add("categorias", "alto" if (a - b) >= 0.1 * gasto else "medio", "%s cresceu %s" % (c, P(pct(a - b, b))),
                "De %s para %s (+%s) contra o periodo anterior: confira se o aumento foi planejado" % (D(b), D(a), D(a - b)), round(a - b, 2), {"tela": "visao", "filtros": {"categoria": c}})
        if cai:
            c, a, b = min(cai, key=lambda d: d[1] - d[2])
            add("categorias", "baixo", "%s caiu %s" % (c, P(pct(b - a, b))), "De %s para %s contra o periodo anterior" % (D(b), D(a)), round(a - b, 2), {"tela": "visao", "filtros": {"categoria": c}})
    # fornecedores novos
    antes = set(l["forn"] for l in Ltodas if l["d"] and l["d"] <= ini)
    meses_antes = len(set(l["data"][:7] for l in Ltodas if l["d"] and l["d"] <= ini))
    novos = [(f, v) for f, v in ordf if f not in antes]
    if novos and meses_antes >= 3:
        sv = sum(v for _, v in novos)
        add("fornecedores", "medio" if sv >= 0.05 * gasto else "baixo", "%d fornecedor(es) novo(s) no periodo" % len(novos),
            "Somam %s (%s do gasto). Maiores: %s. Confira homologacao e se houve cotacao" % (D(sv), P(pct(sv, gasto)), ", ".join(
                "%s (%s)" % (curto_nome(nomes[f]), D(v)) for f, v in novos[:3])), round(sv, 2), {"tela": "forns"})
    # compras pequenas
    peq = [v for v in por_nota.values() if 0 < v < lim_peq]
    if peq:
        custo = num(pref.get("custo_por_pedido"), 150)
        add("compras_pequenas", "alto" if pct(len(peq), len(por_nota)) >= 40 and len(peq) >= 10 else ("medio" if len(peq) >= 5 else "baixo"),
            "%s das notas sao compras pequenas" % P(pct(len(peq), len(por_nota))),
            "%d notas abaixo de %s somam so %s (%s do gasto) e custam cerca de %s em processo (%d x %s)" % (
                len(peq), D(lim_peq), D(sum(peq)), P(pct(sum(peq), gasto)), D(len(peq) * custo), len(peq), D(custo)), round(sum(peq), 2), {"tela": "recs"})
    # diferenca de preco do mesmo item
    grupos = {}
    for l in L:
        if l["serv"] or l["un"] in ("SV", "") or len(l["norm"]) < 4 or l["v"] <= 0 or not l["qtd"]:
            continue
        grupos.setdefault((l["norm"], l["un"]), []).append(l)
    precos = []
    for (nm, un), ls in grupos.items():
        if len(ls) < 3:
            continue
        p = [x["vd"] / x["qtd"] for x in ls]
        lo, hi = min(p), max(p)
        if lo > 0 and (hi - lo) / lo >= 0.10:
            exc = sum(max(0.0, x["vd"] / x["qtd"] - lo) * x["qtd"] for x in ls)
            precos.append({"item": ls[0]["desc"][:60], "un": un, "min_txt": D(lo, 2), "max_txt": D(hi, 2), "var_txt": P(pct(hi - lo, lo)), "excesso": round(exc, 2),
                           "excesso_txt": D(exc), "compras": len(ls), "fornecedores": len(set(x["forn"] for x in ls))})
    precos.sort(key=lambda x: -x["excesso"])
    for pr in precos[:3]:
        add("precos", "alto" if pr["excesso"] >= 0.01 * gasto else "medio", "Preco variou %s: %s" % (pr["var_txt"], pr["item"].lower()),
            "%d compras entre %s e %s por %s; pago acima do menor preco: %s" % (pr["compras"], pr["min_txt"], pr["max_txt"], pr["un"], pr["excesso_txt"]), pr["excesso"], {"tela": "recs"})
    # servicos sem contrato
    sv_sem = {}
    for l in L:
        if l["serv"] and (fm.get(l["forn"]) or {}).get("tem_contrato") != "S":
            sv_sem[l["forn"]] = sv_sem.get(l["forn"], 0) + l["vd"]
    if sv_sem:
        tv = sum(sv_sem.values())
        add("contratos", "alto" if tv >= 0.15 * gasto else "medio", "Servicos sem contrato registrado",
            "%s em servicos de %d fornecedor(es) sem contrato no cadastro (%s do gasto). Maior: %s com %s" % (
                D(tv), len(sv_sem), P(pct(tv, gasto)), curto_nome(nomes.get(max(sv_sem, key=sv_sem.get), "")), D(max(sv_sem.values()))), round(tv, 2), {"tela": "forns"})
    # compras recorrentes previstas
    um_ano = hoje() - datetime.timedelta(days=365)
    grp = {}
    for l in Ltodas:
        if l["d"] and l["d"] >= um_ano:
            grp.setdefault((l["forn"], l["sub"]), []).append(l)
    previstas = []
    for (f, sub), ls in grp.items():
        cad = cadencia([x["d"] for x in ls], num(cfg("limiares").get("cadencia_variacao_pct"), 60))
        if cad["recorrente"] and cad["proxima"] and hoje().isoformat() <= cad["proxima"] <= (hoje() + datetime.timedelta(days=30)).isoformat():
            media = sum(x["vd"] for x in ls) / float(len(set(x["nk"] for x in ls)))
            previstas.append({"fornecedor": curto_nome(ls[0]["fnome"]), "doc": f, "sub": sub, "data": cad["proxima"], "data_txt": data_br(cad["proxima"]),
                              "valor": round(media, 2), "valor_txt": D(media), "cadencia": cad["rotulo"]})
    previstas.sort(key=lambda x: -x["valor"])
    if previstas:
        tp = sum(x["valor"] for x in previstas)
        add("previsao", "medio", "%d compra(s) recorrente(s) prevista(s) nos proximos 30 dias" % len(previstas),
            "Cerca de %s. Antecipe a negociacao: %s" % (D(tp), "; ".join("%s (%s) por volta de %s, ~%s" % (x["fornecedor"], x["sub"].lower(), x["data_txt"], x["valor_txt"]) for x in previstas[:3])),
            round(tp, 2), {"tela": "forns"})
    # oportunidades (motor)
    recs = ordenar_recs([r for r in recs_visiveis(u) if r.get("status") in ("nova", "analise", "aceita", "execucao")])
    ops = []
    for r in recs[:6]:
        c = rec_card(r)
        fj = uz(r.get("fatores_json"), {}) or {}
        ops.append({"k": c["k"], "titulo": c["titulo"], "acao": c["acao"], "tipo": c["tipo_txt"], "prioridade": c["prioridade"], "score": c["score"],
                    "enderecavel": c["enderecavel"], "enderecavel_txt": D(c["enderecavel"]), "eco_min": c["eco_min"], "eco_max": c["eco_max"],
                    "economia_txt": D(c["eco_min"]) if c["eco_min"] == c["eco_max"] else "%s a %s" % (D(c["eco_min"]), D(c["eco_max"])),
                    "evidencias": (fj.get("evidencias") or [])[:4], "riscos": (fj.get("riscos") or [])[:2], "passos": (fj.get("passos") or [])[:3],
                    "confianca": fj.get("confianca"), "porque": c["porque"]})
    man = manchete(u)
    eco_min = sum(rec_card(r)["eco_min"] for r in recs)
    eco_max = sum(rec_card(r)["eco_max"] for r in recs)
    if recs:
        add("oportunidades", "alto", "%d oportunidade(s) de sourcing mapeada(s)" % len(recs), "Somam %s de gasto enderecavel; economia estimada de %s a %s. A primeira da fila: %s (score %d/100)" % (
            D(man["valor"]), D(eco_min), D(eco_max), ops[0]["titulo"], ops[0]["score"]), round(man["valor"], 2), {"tela": "recs"})
    kpis.update({"oportunidade_txt": D(man["valor"]), "oportunidades": len(recs), "economia_txt": ("%s a %s" % (D(eco_min), D(eco_max))) if recs else D(0)})
    # qualidade dos dados
    v_ok = sum(l["vd"] for l in L if l.get("fonte") in ("regra", "pessoa") or (l.get("cert", 0) >= limite and not l.get("rev")))
    vis = [n for n in todas_notas() if not so_comprador(u) or n.get("categoria_principal") in u["categorias"]]
    pdfs = [n for n in vis if dados_nota(n).get("leitura") == "pdf"]
    pdf_conf = sum(1 for n in pdfs if n.get("status") == "conferencia")
    pdf_pessoa = sum(1 for n in pdfs if (dados_nota(n).get("leitura_pdf") or {}).get("conferida_por"))
    q = {"confirmado_txt": P(pct(v_ok, gasto)), "confirmado": round(pct(v_ok, gasto), 1), "revisao": sum(1 for n in vis if n.get("status") == "revisao"),
         "problema": sum(1 for n in vis if n.get("status") == "problema"), "conferencia": pdf_conf, "pdfs": len(pdfs),
         "pdf_automaticos": len(pdfs) - pdf_conf - pdf_pessoa, "pdf_conferidos": pdf_pessoa,
         "texto": "%s do valor com categoria confirmada; %d nota(s) em revisao; %d PDF(s) lido(s) (%d entraram sozinhos, %d conferidos por pessoa, %d aguardando)" % (
             P(pct(v_ok, gasto)), sum(1 for n in vis if n.get("status") == "revisao"), len(pdfs), len(pdfs) - pdf_conf - pdf_pessoa, pdf_pessoa, pdf_conf)}
    if q["confirmado"] < 90 or q["revisao"] or pdf_conf:
        add("qualidade", "medio" if q["confirmado"] < 90 else "baixo", "Qualidade dos dados", q["texto"], q["confirmado"], {"tela": "revisao"})
    acoes = ["%s: %s (%s enderecavel, score %d/100)" % (o["titulo"], o["acao"], o["enderecavel_txt"], o["score"]) for o in ops[:3]]
    if previstas:
        acoes.append("Antecipar a negociacao das %d compra(s) recorrente(s) prevista(s) para os proximos 30 dias (~%s)" % (len(previstas), D(sum(x["valor"] for x in previstas))))
    if q["revisao"]:
        acoes.append("Revisar %d nota(s) aguardando categoria para dar firmeza aos numeros" % q["revisao"])
    if pdf_conf:
        acoes.append("Conferir %d PDF(s) com campo em duvida (so os campos marcados)" % pdf_conf)
    ordem = {"alto": 0, "medio": 1, "baixo": 2}
    ins.sort(key=lambda x: (ordem.get(x["impacto"], 3), -abs(num(x.get("valor")))))
    return {"periodo": rot, "moeda": mo, "kpis": kpis, "insights": ins, "oportunidades": ops, "qualidade": q, "previstas": previstas[:8], "precos": precos[:8],
            "acoes": acoes[:6], "vazio": False, "gerado_em": agora_txt()}


def curto_nome(nome, n=34):
    s = re.sub(r"(?i)\b(ltda|s\.?a\.?|eireli|me|epp|s/a|inc\.?|llc|ltd\.?|corp\.?)\b\.?", "", str(nome or "")).strip(" .,-")
    return (s[:n - 1] + ".") if len(s) > n else s


def publico_insights(f):
    return {"periodo": f["periodo"], "moeda": f["moeda"], "kpis": dict((k, v) for k, v in f["kpis"].items() if k.endswith("_txt") or k in ("notas", "fornecedores", "oportunidades", "periodo")),
            "insights": [{"titulo": i["titulo"], "texto": i["texto"], "impacto": i["impacto"]} for i in f["insights"]],
            "oportunidades": [{"titulo": o["titulo"], "acao": o["acao"], "score": o["score"], "enderecavel": o["enderecavel_txt"], "economia": o["economia_txt"],
                               "evidencias": o["evidencias"], "riscos": o["riscos"]} for o in f["oportunidades"][:5]],
            "qualidade": f["qualidade"].get("texto", ""), "acoes_sugeridas": f["acoes"]}


def texto_regras_insights(f):
    k = f["kpis"]
    res = "Nos %s, o gasto foi de %s em %d notas de %d fornecedores%s." % (f["periodo"], k["gasto_txt"], k["notas"], k["fornecedores"],
                                                                          (" (%s contra o periodo anterior)" % k["variacao_txt"]) if k.get("variacao_txt") else "")
    if k.get("oportunidades"):
        res += " Mapeamos %d oportunidade(s) de sourcing com %s de gasto enderecavel e economia estimada de %s." % (k["oportunidades"], k["oportunidade_txt"], k["economia_txt"])
    altos = [i for i in f["insights"] if i["impacto"] == "alto" and i["sec"] != "oportunidades"]
    if altos:
        res += " Ponto de atencao: " + altos[0]["titulo"].lower() + "."
    dest = ["%s: %s" % (i["titulo"], i["texto"]) for i in f["insights"] if i["sec"] != "panorama"][:5]
    return {"resumo": res, "destaques": dest, "prioridades": f["acoes"][:5]}


def ia_json(system, user, timeout=50):
    txt = ia_texto(system, user, timeout)
    i, j = txt.find("{"), txt.rfind("}")
    try:
        return json.loads(txt[i:j + 1]) if i > -1 and j > i else None
    except Exception:
        return None


def texto_ok_rel(r, pub):
    if not isinstance(r, dict):
        return False
    res, de, pr = str(r.get("resumo") or ""), r.get("destaques"), r.get("prioridades")
    if not (40 <= len(res) <= 1400) or not isinstance(de, list) or not isinstance(pr, list) or not de or not pr:
        return False
    return all(numeros_ok(str(p), pub, 2) for p in [res] + list(de) + list(pr))


def redigir_insights(f):
    pub = publico_insights(f)
    camadas = [{"nome": "Calculo pelas notas", "ok": True, "det": "%d itens de %d notas no periodo; nenhum numero vem da IA" % (f["kpis"]["linhas"], f["kpis"]["notas"])}]
    r1 = ia_json(SIS_REDATOR, json.dumps(pub, ensure_ascii=False)[:14000], 50)
    ok1 = texto_ok_rel(r1, pub)
    camadas.append({"nome": "Redator IA", "ok": bool(r1), "det": ("rascunho escrito" + ("" if ok1 else "; trouxe numero que nao existe nos fatos")) if r1 else "indisponivel"})
    final = None
    if r1:
        r2 = ia_json(SIS_REVISOR, json.dumps({"fatos": pub, "rascunho": r1}, ensure_ascii=False)[:16000], 50)
        if isinstance(r2, dict):
            prob = [limpa_txt(p, 200) for p in (r2.get("problemas") or []) if p and str(p).strip()][:5]
            ver = r2.get("versao") if isinstance(r2.get("versao"), dict) else None
            if r2.get("aprovado") is True and ok1 and not prob:
                final, det = r1, "aprovou o rascunho sem ressalvas"
            elif ver and texto_ok_rel(ver, pub):
                final, det = ver, "corrigiu %d ponto(s) do rascunho" % max(1, len(prob))
            elif ok1 and r2.get("aprovado") is not False:
                final, det = r1, "aprovou o rascunho"
            else:
                det = "reprovou o rascunho"
            camadas.append({"nome": "Revisor IA", "ok": final is not None, "det": det, "problemas": prob})
        else:
            camadas.append({"nome": "Revisor IA", "ok": False, "det": "indisponivel"})
            final = r1 if ok1 else None
    if final:
        fonte = "ia"
        camadas.append({"nome": "Checagem dos numeros", "ok": True, "det": "todo numero do texto confere com os calculos"})
    else:
        fonte, final = "regras", texto_regras_insights(f)
        camadas.append({"nome": "Checagem dos numeros", "ok": True, "det": "texto da IA reprovado: usado o texto calculado direto das notas" if r1 else "texto calculado direto das notas"})
    return {"resumo": limpa_txt(final.get("resumo"), 1400), "destaques": [limpa_txt(x, 320) for x in (final.get("destaques") or [])[:5]],
            "prioridades": [limpa_txt(x, 320) for x in (final.get("prioridades") or [])[:5]], "fonte": fonte, "camadas": camadas}


def a_insights(u):
    f = fatos_insights(u)
    if f.get("vazio"):
        f["texto"] = {"resumo": "Ainda nao ha notas no periodo para gerar o relatorio.", "destaques": [], "prioridades": [], "fonte": "regras", "camadas": []}
        return f
    chave = hashlib.sha1(json.dumps([f["periodo"], f["moeda"], f["kpis"]["gasto"], f["kpis"]["linhas"], [o["k"] for o in f["oportunidades"]],
                                     (cfg("motor_estado") or {}).get("quando"), u["categorias"] if so_comprador(u) else []], sort_keys=True).encode("utf-8")).hexdigest()[:20]
    cache = cfg("insights_cache") or {}
    if B.get("forcar") != "S" and cache.get("chave") == chave and isinstance(cache.get("texto"), dict):
        f["texto"] = dict(cache["texto"], cache=cache.get("quando"))
    else:
        f["texto"] = redigir_insights(f)
        if not so_comprador(u):
            try:
                cfg_set("insights_cache", {"chave": chave, "texto": f["texto"], "quando": agora_txt()}, u["op"])
            except Falha:
                pass
    return f


ACOES = {"sessao": a_sessao, "painel": a_painel, "drill": a_drill, "notas": a_notas, "nota": a_nota, "arquivo": a_arquivo, "item_classificar": a_item_classificar, "mia": a_mia,
         "insights": a_insights,
         "revisao": a_revisao, "revisao_lote": a_revisao_lote, "fornecedores": a_fornecedores, "fornecedor": a_fornecedor, "fornecedor_salvar": a_fornecedor_salvar,
         "recomendacoes": a_recomendacoes, "recomendacao": a_recomendacao, "rec_acao": a_rec_acao, "config": a_config, "config_salvar": a_config_salvar,
         "erp_chave": a_erp_chave, "categoria_salvar": a_categoria_salvar, "regra_alternar": a_regra_alternar, "usuarios": a_usuarios, "usuario_salvar": a_usuario_salvar,
         "aviso_lido": a_aviso_lido, "onboarding": a_onboarding, "exportar": a_exportar, "demo_limpar": a_demo_limpar, "nota_acao": a_nota_acao}


def principal():
    acao = str(B.get("acao") or "")
    f = ACOES.get(acao)
    if not f:
        raise Falha("Acao desconhecida.")
    u = usuario_atual()
    if not u["perfis"]:
        raise Falha("Voce ainda nao tem acesso ao NexoSpend NF. Peca ao administrador para liberar seu perfil.")
    if so_comprador(u) and not u["categorias"] and acao not in ("sessao",):
        raise Falha("Seu perfil de comprador ainda nao tem categorias. Peca ao administrador para atribuir.")
    return resposta_ok(**f(u))
