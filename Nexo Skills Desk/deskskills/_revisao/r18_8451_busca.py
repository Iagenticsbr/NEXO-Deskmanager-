# -*- coding: utf-8 -*-
"""R18 - Busca de fornecedores (8451) reescrita.
Problemas corrigidos:
  * so 15/40 fornecedores (os mais novos) chegavam a IA -> agora a base INTEIRA e pre-selecionada por categoria + palavras (nome/categoria/descricao);
  * ~1000 chamadas de detalhe por busca (130-170s, timeouts) -> 1 unica chamada de lista (~1s) com Observacoes e CNPJ;
  * a IA do Desk devolve 'null' quando nada casa -> formato {"ids":[],"nenhum":bool}, 2 formatos de prompt e FALLBACK POR REGRA;
  * descricao do fornecedor (Observacoes 'Descricao: ...') passa a ser a principal evidencia para a IA e para o alerta de compatibilidade.
Cada bloco e autocontido (corpo dentro de _main para o runtime nao perder funcoes aninhadas)."""

HEAD = r'''#python,response!
def _main(memoria):
    import requests, json, re, unicodedata
    from concurrent.futures import ThreadPoolExecutor
    auth = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
    begin = memoria.get("BEGIN_init", {}) or {}
    cfg = memoria.get("PARSE_Config_Sourcing", {}) or {}
    H = {"Authorization": auth, "Content-Type": "application/json"}
    clientes_url = cfg.get("clientes_url", "https://api.desk.ms/Clientes")
    ai_url = cfg.get("ai_url", "https://integrations.desk.ms/v1/deskmanager.ai.prompt")
    STOP = set("de da do das dos e em para com sem por ao aos ou que se um uma no na nos nas mais menos tipo item itens servico servicos produto produtos geral diversos corporativo corporativa corporativos corporativas empresa empresas empresarial profissional profissionais nacional brasil brasileira premium qualidade especializada especializado completo completa grande pequeno".split())

    def _sa(s):
        s = unicodedata.normalize("NFKD", str(s or ""))
        return "".join(c for c in s if not unicodedata.combining(c)).lower()

    def _stem(t):
        if len(t) > 6:
            return t[:6]
        if t.endswith("s") and len(t) > 4:
            return t[:-1]
        return t

    def _toks(s):
        return set(_stem(t) for t in re.findall(r"[a-z0-9]{3,}", _sa(s)) if t not in STOP)

    def _obs(o):
        o = str(o or "")
        cat = ""
        desc = ""
        m = re.search(r"(?im)^\s*categoria\s*:\s*(.+)$", o)
        if m:
            cat = m.group(1).strip()
        m = re.search(r"(?is)descri[cç][aã]o(?:\s+do\s+que\s+(?:faz|fornece))?\s*:\s*(.+?)(?:\n\s*\n|\n\s*(?:categoria|justificativa|observa[cç][oõ]es)\s*:|\Z)", o)
        if m:
            desc = " ".join(m.group(1).split())
        return cat, desc

    def _lista(apenas_fornecedores):
        r = requests.post(clientes_url + "/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}}, timeout=60)
        out = []
        for c in (r.json() or {}).get("root") or []:
            eh_f = str(c.get("Fornecedor", "")).upper() in ("S", "ON", "1")
            if apenas_fornecedores and not eh_f:
                continue
            cat, desc = _obs(c.get("Observacoes"))
            nome = c.get("Fantasia") or c.get("RazaoSocial") or ""
            out.append({"chave": c.get("Chave"), "nome": nome, "razao": c.get("RazaoSocial") or "", "email": c.get("Email") or "", "cnpj": c.get("Cnpj") or "",
                "categoria": cat, "descricao": desc, "homologado": "S" if eh_f else "N", "t_nome": _toks(nome), "t_cat": _toks(cat), "t_desc": _toks(desc)})
        return out

    def _ia(system, user):
        try:
            r = requests.post(ai_url, headers=H, json={"system": system, "user": user}, timeout=50)
            j = r.json()
            tx = j.get("response", "") if isinstance(j, dict) else ""
            i0, i1 = tx.find("{"), tx.rfind("}")
            if i0 > -1 and i1 > i0:
                return json.loads(tx[i0:i1 + 1])
        except Exception:
            pass
        return None

    def _ia_cats(consulta, cats):
        if not cats:
            return None
        u = "CONSULTA: %s\nCATEGORIAS:\n%s" % (consulta, "\n".join("- " + c for c in cats))
        s = ('Escolha ate 3 categorias da lista que possam fornecer o que a CONSULTA pede. Responda SOMENTE JSON valido em uma linha: {"categorias":["nome exato"],"nenhum":false}. '
             'Se nenhuma servir, use "categorias":[] e "nenhum":true. SEMPRE responda com o JSON.')
        j = _ia(s, u)
        if not isinstance(j, dict) or not isinstance(j.get("categorias"), list):
            return None
        res = []
        mapa = dict((_sa(c).strip(), c) for c in cats)
        for x in j["categorias"]:
            k = _sa(x).strip()
            c = mapa.get(k)
            if c is None:
                for kk, cc in mapa.items():
                    if k and (k in kk or kk in k):
                        c = cc
                        break
            if c is not None and c not in res:
                res.append(c)
        return res

    def _ia_mercado(consulta):
        s = ('Responda SOMENTE JSON valido em uma linha: {"mercado":[{"nome":"","motivo":"ate 10 palavras"}]}. '
             'Cite 1 empresa conhecida no Brasil que fornece o que a CONSULTA pede (nunca invente e-mail).')
        j = _ia(s, "CONSULTA: " + consulta)
        try:
            m = (j or {}).get("mercado") or []
            if m and str(m[0].get("nome", "")).strip():
                return {"nome": str(m[0]["nome"]).strip()[:80], "motivo": str(m[0].get("motivo", "")).strip()[:140]}
        except Exception:
            pass
        return None

    def _ia_palavras(consulta):
        s = ('Liste ate 8 palavras-chave (sinonimos, termos relacionados e ramo de atividade de quem fornece) para encontrar fornecedores do que a CONSULTA pede, '
             'em portugues, sem acentos, em minusculas. Responda SOMENTE JSON valido em uma linha: {"palavras":["..."]}')
        j = _ia(s, "CONSULTA: " + consulta)
        try:
            return [str(x) for x in (j or {}).get("palavras") or []][:8]
        except Exception:
            return []

    def _ia_rank(consulta, pool, limite):
        linhas = "\n".join("%s | %s | %s | %s" % (f["chave"], f["nome"][:40], f["categoria"] or "-", (f["descricao"] or "-")[:120]) for f in pool)
        u = "CONSULTA: %s\nFORNECEDORES (id | nome | categoria | o que fornece):\n%s" % (consulta, linhas)
        s1 = ('Liste os ids de ate %d fornecedores da lista que realmente fornecem o que a CONSULTA pede. '
              'Responda SOMENTE JSON valido em uma linha: {"ids":[numeros],"nenhum":false}. Se nenhum servir, use "ids":[] e "nenhum":true. SEMPRE responda com o JSON.' % limite)
        j = _ia(s1, u)
        if isinstance(j, dict) and isinstance(j.get("ids"), list):
            return j
        if len(pool) > 6:
            return _ia_rank(consulta, pool[:6], limite)
        return None

    def _buscar(consulta, rfqcat, base, limite):
        """devolve (escolhidos, fonte, pool, mercado, cats_sel, total)"""
        q = _toks(consulta)
        rn = _sa(rfqcat).strip()
        cats = sorted(set(f["categoria"] for f in base if f["categoria"]))
        with ThreadPoolExecutor(max_workers=3) as ex:
            fc = ex.submit(_ia_cats, consulta, cats)
            fm = ex.submit(_ia_mercado, consulta)
            fk = ex.submit(_ia_palavras, consulta)
            cats_ia = fc.result()
            mercado = fm.result()
            kws = fk.result()
        qs = set()
        for w in kws:
            qs |= _toks(w)
        qs -= q
        for f in base:
            alvo = f["t_desc"] | f["t_cat"] | f["t_nome"]
            s = 3.0 * len(q & f["t_desc"]) + 2.0 * len(q & f["t_cat"]) + 1.0 * len(q & f["t_nome"])
            s += 1.5 * len(qs & f["t_desc"]) + 0.8 * len(qs & f["t_cat"]) + 0.5 * len(qs & f["t_nome"])
            f["s_txt"] = s
            cn = _sa(f["categoria"])
            if rn and cn and (rn == cn or rn in cn or cn in rn):
                s += 4.0
            f["score"] = s
        cats_sel = []
        if rn:
            cats_sel += [c for c in cats if _sa(c) == rn or rn in _sa(c) or _sa(c) in rn]
        for c in (cats_ia or []):
            if c not in cats_sel:
                cats_sel.append(c)
        if not cats_sel:
            soma = {}
            for f in base:
                if f["s_txt"] > 0 and f["categoria"]:
                    soma[f["categoria"]] = soma.get(f["categoria"], 0) + f["s_txt"]
            cats_sel = [c for c, v in sorted(soma.items(), key=lambda z: -z[1])[:2]]
        cats_sel = cats_sel[:3]
        for f in base:
            if f["categoria"] in cats_sel:
                f["score"] += 1.0
        ordem = lambda f: (-f["score"], 0 if f["descricao"] else 1, str(f["nome"]))
        com_texto = sorted([f for f in base if f["s_txt"] > 0], key=ordem)
        if com_texto:
            melhor = max(f["s_txt"] for f in com_texto)
            com_texto = [f for f in com_texto if f["s_txt"] >= 0.35 * melhor]
        so_categoria = sorted([f for f in base if f["s_txt"] <= 0 and f["categoria"] in cats_sel], key=ordem)
        escolhidos = (com_texto if com_texto else so_categoria)[:limite]
        fonte = "ia" if (kws or cats_ia) else "regra"
        return escolhidos, fonte, bool(com_texto), mercado, cats_sel, len(base)

    def _motivo(f, q, fonte):
        termos = sorted(set(w for w in re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", " ".join([f["descricao"], f["categoria"], f["nome"]])) if _stem(_sa(w)) in q))[:4]
        if f["descricao"]:
            m = "Fornece: " + f["descricao"][:140]
        elif f["categoria"]:
            m = "Categoria " + f["categoria"] + " (cadastro sem descricao do que fornece)"
        else:
            m = "Cadastro sem descricao nem categoria"
        if termos:
            m += " | palavras em comum: " + ", ".join(termos)
        return m

    def _item(f, q, fonte):
        return {"tipo": "homologado", "chave_cliente": f["chave"], "nome": f["nome"], "email": f["email"], "motivo": _motivo(f, q, fonte), "categoria": f["categoria"],
                "homologado": "S", "descricao": f["descricao"], "sem_descricao": (not f["descricao"]), "fonte": fonte}
'''

SUGERIR = HEAD + r'''
    item = str(begin.get("item", "") or "").strip()
    categoria = str(begin.get("categoria", "") or "").strip()
    if not item:
        return {"sugestoes_json": "[]", "aviso_geral": "Informe o item da RFQ para sugerir fornecedores."}
    try:
        base = _lista(True)
    except Exception:
        base = []
    if not base:
        return {"sugestoes_json": "[]", "aviso_geral": "Nao ha fornecedores cadastrados. Cadastre fornecedores (com a descricao do que fornecem) na Base de fornecedores."}
    escolhidos, fonte, tem_texto, mercado, cats_sel, total = _buscar(item + (" " + categoria if categoria else ""), categoria, base, 3)
    q = _toks(item + " " + categoria)
    res = [_item(f, q, fonte) for f in escolhidos]
    if mercado:
        res.append({"tipo": "mercado", "chave_cliente": None, "nome": mercado["nome"], "email": None, "motivo": mercado["motivo"] or "Fornecedor de mercado (fora do cadastro)", "fonte": "ia"})
    avisos = []
    if not escolhidos:
        avisos.append("Nenhum dos %d fornecedores cadastrados combina com \"%s\"%s. Cadastre fornecedores desse ramo (com a descricao do que fornecem) ou use a sugestao de mercado." % (total, item[:60], (" na categoria " + categoria) if categoria else ""))
    elif not tem_texto:
        avisos.append("Nenhum cadastro menciona \"%s\"; mostrando fornecedores da categoria %s. Confirme com o fornecedor antes de convidar." % (item[:60], ", ".join(cats_sel) or "sugerida"))
    if escolhidos and fonte == "regra":
        avisos.append("A IA nao respondeu agora: as sugestoes vieram da correspondencia de palavras com o cadastro (nome, categoria e descricao).")
    if any(x.get("sem_descricao") for x in res if x["tipo"] == "homologado"):
        avisos.append("Alguns cadastros nao tem descricao do que o fornecedor fornece; confirme com ele antes de convidar.")
    return {"sugestoes_json": json.dumps(res, ensure_ascii=False), "aviso_geral": " ".join(avisos)}

response = _main(memoria)
'''

BUSCAR_IA = HEAD + r'''
    termos = str(begin.get("termos", "") or "").strip()
    item_rc = str(begin.get("item", "") or "").strip()
    if not termos:
        return {"resultados_json": "[]", "aviso_geral": "Digite palavras para buscar."}
    try:
        base = _lista(True)
    except Exception:
        base = []
    if not base:
        return {"resultados_json": "[]", "aviso_geral": "Nao ha fornecedores cadastrados. Cadastre fornecedores (com a descricao do que fornecem) na Base de fornecedores."}
    escolhidos, fonte, tem_texto, mercado, cats_sel, total = _buscar(termos, "", base, 5)
    q = _toks(termos)
    qrc = _toks(item_rc)
    res = []
    for f in escolhidos:
        it = _item(f, q, fonte)
        if item_rc:
            evid = qrc & (f["t_desc"] | f["t_cat"] | f["t_nome"])
            it["compativel_rc"] = bool(evid)
            if not evid:
                it["alerta"] = ("Cadastro sem descricao do que fornece; nao ha evidencia de que atende ao item da RC. Valide com o fornecedor antes de convidar."
                                if not f["descricao"] else "A descricao cadastrada nao menciona o item da RC. Valide com o fornecedor antes de convidar.")
            else:
                it["alerta"] = None
        else:
            it["compativel_rc"] = True
            it["alerta"] = None
        res.append(it)
    aviso = []
    if not escolhidos:
        aviso.append("Nenhum dos %d fornecedores cadastrados combina com \"%s\". Recomendamos cadastrar fornecedores desse ramo (com descricao) ou convidar o de mercado sugerido." % (total, termos[:60]))
        if mercado:
            res.append({"tipo": "mercado", "chave_cliente": None, "nome": mercado["nome"], "email": None, "motivo": mercado["motivo"] or "Fornecedor de mercado (fora do cadastro)",
                        "compativel_rc": True, "alerta": None, "fonte": "ia"})
    elif not tem_texto:
        aviso.append("Nenhum cadastro menciona \"%s\"; mostrando fornecedores da categoria %s. Confirme com o fornecedor antes de convidar." % (termos[:60], ", ".join(cats_sel) or "sugerida"))
    if escolhidos and fonte == "regra":
        aviso.append("A IA nao respondeu agora: resultados por correspondencia de palavras com o cadastro (nome, categoria e descricao).")
    if any(x.get("sem_descricao") for x in res if x["tipo"] == "homologado"):
        aviso.append("Alguns cadastros nao tem descricao do que o fornecedor fornece.")
    return {"resultados_json": json.dumps(res, ensure_ascii=False), "aviso_geral": " ".join(aviso) if aviso else None}

response = _main(memoria)
'''

BUSCAR_CAD = HEAD + r'''
    f_cat = _sa(begin.get("categoria", "")).strip()
    f_nome = _sa(begin.get("nome", "")).strip()
    f_cnpj = re.sub(r"\D", "", str(begin.get("cnpj", "") or ""))
    f_desc = _sa(begin.get("descricao", "")).strip()
    if not (f_cat or f_nome or f_cnpj or f_desc):
        return {"resultados_json": "[]", "erro": "Informe ao menos 1 filtro: categoria, nome, CNPJ ou o que o fornecedor fornece."}
    try:
        base = _lista(False)
    except Exception:
        return {"resultados_json": "[]", "erro": "Nao foi possivel consultar o cadastro agora. Tente novamente."}
    ultima = {}
    try:
        r6 = requests.post("https://api.desk.ms/TablesMaestro6/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
        for lin in (r6.json() or {}).get("root") or []:
            ck = str(lin.get("Campo29") or "").strip()
            dt = str(lin.get("Campo36") or "").strip()
            if ck and dt and (ck not in ultima or dt > ultima[ck]):
                ultima[ck] = dt
    except Exception:
        pass
    palavras = [w for w in re.findall(r"[a-z0-9]{3,}", f_desc) if w not in STOP]
    res = []
    for f in base:
        if f_cat and f_cat not in _sa(f["categoria"]):
            continue
        if f_nome and f_nome not in _sa(f["nome"]) and f_nome not in _sa(f["razao"]):
            continue
        if f_cnpj and f_cnpj != re.sub(r"\D", "", str(f["cnpj"])):
            continue
        if f_desc:
            alvo = _sa(f["descricao"] + " " + f["categoria"])
            if not palavras or not all(_stem(w) in alvo or w in alvo for w in palavras):
                continue
        res.append({"chave": str(f["chave"]), "nome": f["nome"], "razaoSocial": f["razao"], "cnpj": f["cnpj"], "email": f["email"], "categoria": f["categoria"],
                    "descricao": f["descricao"], "homologado": f["homologado"], "ultimaParticipacao": ultima.get(str(f["chave"]), "")})
        if len(res) >= 50:
            break
    return {"resultados_json": json.dumps(res, ensure_ascii=False), "erro": ""}

response = _main(memoria)
'''

CNPJ = HEAD + r'''
    cnpj_f = re.sub(r"\D", "", str(begin.get("cnpj", "") or ""))
    out = {"encontrado": "N", "chave": "", "nome": "", "razaoSocial": "", "email": "", "descricao": ""}
    if len(cnpj_f) == 14:
        try:
            for f in _lista(False):
                if re.sub(r"\D", "", str(f["cnpj"])) == cnpj_f:
                    out = {"encontrado": "S", "chave": str(f["chave"]), "nome": f["nome"], "razaoSocial": f["razao"], "email": f["email"], "descricao": f["descricao"]}
                    break
        except Exception:
            pass
    return out

response = _main(memoria)
'''

BLOCOS = {"PARSE_Sugerir_Fornecedores": SUGERIR, "PARSE_Buscar_Fornecedor_IA": BUSCAR_IA, "PARSE_Buscar_Fornecedor_Cadastro": BUSCAR_CAD, "PARSE_Consultar_CNPJ_Cadastro": CNPJ}
MODELS = {"PARSE_Sugerir_Fornecedores": {"sugestoes_json": "", "aviso_geral": ""}, "PARSE_Buscar_Fornecedor_IA": {"resultados_json": "", "aviso_geral": ""},
          "PARSE_Buscar_Fornecedor_Cadastro": {"resultados_json": "", "erro": ""}, "PARSE_Consultar_CNPJ_Cadastro": {"encontrado": "", "chave": "", "nome": "", "razaoSocial": "", "email": "", "descricao": ""}}


# ---------------------------------------------------------------- Provisionar: descricao obrigatoria ao CRIAR fornecedor novo
def patch_provisionar(code):
    ANC = ('if not chave_cliente_final and not hard_fail:\n    try:\n        r = requests.put(clientes_url, headers=headers_json, json={\n'
           '            "TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome, "RazaoSocial": nome, "Email": email}\n        })\n')
    assert code.count(ANC) == 1, "ancora de criacao de cliente nao encontrada"
    NEW = ('descricao_forn = " ".join(str(begin.get("descricao", "") or "").split())\n'
           'if not chave_cliente_final and not hard_fail:\n'
           '    if len(descricao_forn) < 15 or len(descricao_forn.split()) < 3:\n'
           '        erro = "descricao_obrigatoria: informe o que o fornecedor faz e fornece (minimo 15 caracteres e 3 palavras) para cadastra-lo"\n'
           '        hard_fail = True\n'
           'if not chave_cliente_final and not hard_fail:\n'
           '    try:\n'
           '        _obs_novo = "Descricao: " + descricao_forn[:600]\n'
           '        if str(begin.get("categoria", "") or "").strip():\n'
           '            _obs_novo = "Categoria: " + str(begin.get("categoria")).strip()[:80] + "\\n" + _obs_novo\n'
           '        r = requests.put(clientes_url, headers=headers_json, json={\n'
           '            "TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome, "RazaoSocial": nome, "Email": email, "Observacoes": _obs_novo}\n        })\n')
    return code.replace(ANC, NEW, 1)


if __name__ == "__main__":
    for n, c in BLOCOS.items():
        compile(c.split("\n", 1)[1], n, "exec")
        c.encode("cp1252")
        print("compile OK + cp1252 OK: %-36s %5d bytes" % (n, len(c)))


