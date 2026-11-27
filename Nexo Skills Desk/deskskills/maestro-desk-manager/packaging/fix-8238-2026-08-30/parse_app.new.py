#python,response!
def portal_rc_app(memoria):
    import requests
    import json
    import base64
    import hashlib
    import hmac
    import html
    import re
    import time
    import uuid
    from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
    from datetime import datetime, date
    def decode_template(encoded):
        data = base64.b64decode(encoded)
        out = bytearray()
        i = 0
        while i < len(data):
            flags = data[i]
            i += 1
            for bit in range(8):
                if i >= len(data): break
                if flags & (1 << bit):
                    a, b = data[i], data[i + 1]
                    i += 2
                    distance = ((a << 4) | (b >> 4)) + 1
                    length = (b & 15) + 3
                    for _ in range(length): out.append(out[-distance])
                else:
                    out.append(data[i]); i += 1
        return out.decode("utf-8")
    begin = memoria.get("BEGIN_init", {}) or {}
    cfg = memoria.get("PARSE_Config", {}) or {}
    cron = memoria.get("CRON_comprai_auth", {}) or {}
    if isinstance(cron, str):
        try:
            cron = json.loads(cron)
        except Exception:
            cron = {}
    def cfgv(name, default=""):
        value = cfg.get(name)
        if value is None or value == "":
            return default
        return str(value)
    HTML_TEMPLATE = decode_template(cfgv("form_template_lzss"))
    api_base = cfgv("api_base", "https://api.desk.ms").rstrip("/")
    table_url = cfgv("table_url", "https://api.desk.ms/TablesMaestro1").rstrip("/")
    maestro_url = cfgv("maestro_url")
    secret = cfgv("session_secret")
    supplier_id = cfgv("supplier_autocat", "7983")
    send_email = cfgv("send_email", "S").upper()
    solicitation_code = cfgv("solicitation_code", "000001")
    default_impact = cfgv("default_impact", "000002")
    urgency_codes = {
        "baixa": cfgv("urgency_low", "000003"),
        "media": cfgv("urgency_medium", "000002"),
        "alta": cfgv("urgency_high", "000001"),
        "critica": cfgv("urgency_critical", "000001")
    }
    ttl = int(cfgv("session_ttl", "1800"))
    access_token = cron.get("access_token", "") if isinstance(cron, dict) else ""
    try:
        categories = json.loads(base64.b64decode(cfgv("autocat_map_b64")).decode("utf-8"))
    except Exception:
        categories = []
    category_by_id = {str(item.get("id")): item for item in categories if isinstance(item, dict)}
    try:
        client_defaults = json.loads(base64.b64decode(cfgv("client_defaults_b64")).decode("utf-8"))
    except Exception:
        client_defaults = {}
    def envelope_html(content):
        return {"type": "text/html", "base64": base64.b64encode(content.encode("utf-8")).decode("ascii")}
    def error_page(message):
        content = "<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Solicitação de Compras</title><body style='font:16px system-ui;background:#eef2fb;padding:32px;color:#060e28'><div style='max-width:720px;margin:auto;background:white;border-radius:14px;padding:24px;border:1px solid #dce3f0'><h2>Solicitação de Compras</h2><p>" + html.escape(str(message)) + "</p></div></body></html>"
        return envelope_html(content)
    def api_request(method, url, body=None, timeout=45):
        if not access_token: raise RuntimeError("Token de integração indisponível")
        resp = requests.request(method, url, headers={"Authorization": access_token, "Content-Type": "application/json"}, json=body, timeout=timeout)
        try: data = resp.json()
        except Exception: data = resp.text
        if resp.status_code < 200 or resp.status_code >= 300: raise RuntimeError("API HTTP " + str(resp.status_code) + ": " + str(data)[:400])
        if isinstance(data, dict) and data.get("erro"): raise RuntimeError(str(data.get("erro")))
        return data
    def get_user(user_id):
        data = api_request("POST", api_base + "/Usuarios", {"Chave": str(user_id)})
        user = (data.get("TCliente") or data.get("TUsuario") or {}) if isinstance(data, dict) else {}
        if not user: raise RuntimeError("Solicitante não encontrado")
        def ft(v): return str(v[0].get("text", "")) if isinstance(v, list) and v else ""
        nm = (str(user.get("Nome", "")).strip() + " " + str(user.get("Sobrenome", "")).strip()).strip()
        return {"id": str(user_id), "name": nm or ("Solicitante " + str(user_id)), "email": str(user.get("Email", "")).strip(), "client": ft(user.get("Cliente")), "cost_center": ft(user.get("CentroCusto"))}
    def b64url(raw):
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    def b64url_decode(value):
        return base64.urlsafe_b64decode((value + "=" * (-len(value) % 4)).encode("ascii"))
    def sign_context(user_id, client_id):
        payload = {"u": str(user_id), "c": str(client_id or ""), "exp": int(time.time()) + ttl, "n": uuid.uuid4().hex}
        part = b64url(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        sig = b64url(hmac.new(secret.encode("utf-8"), part.encode("ascii"), hashlib.sha256).digest())
        return part + "." + sig
    def verify_context(token):
        if not token or "." not in token or len(secret) < 32: raise ValueError("Contexto de segurança inválido")
        part, received = token.split(".", 1)
        expected = b64url(hmac.new(secret.encode("utf-8"), part.encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(received, expected): raise ValueError("Assinatura de contexto inválida")
        payload = json.loads(b64url_decode(part).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()): raise ValueError("A sessão expirou; recarregue o formulário")
        return payload
    def render():
        uid = begin.get("usuario_cod")
        cid = begin.get("cliente_cod")
        if not uid: return error_page("Este formulário deve ser acessado pelo Portal do Solicitante.")
        if not maestro_url or len(secret) < 32 or len(categories) != 15:
            return error_page("Configuração do formulário incompleta. Contate o administrador.")
        try:
            user = get_user(uid)
        except Exception as exc:
            return error_page("Não foi possível validar o solicitante: " + str(exc))
        ctok = sign_context(uid, cid)
        content = HTML_TEMPLATE
        repl = {
            "__USER_NAME_HTML__": html.escape(user["name"]), "__USER_EMAIL_HTML__": html.escape(user["email"]),
            "__USER_NAME_ATTR__": html.escape(user["name"], quote=True), "__USER_EMAIL_ATTR__": html.escape(user["email"], quote=True),
            "__CLIENT_NAME_ATTR__": html.escape(user["client"], quote=True), "__USER_COSTCENTER_ATTR__": html.escape(user["cost_center"], quote=True),
            "__MAESTRO_URL_JSON__": json.dumps(maestro_url, ensure_ascii=False), "__CONTEXT_TOKEN_JSON__": json.dumps(ctok),
            "__CATEGORIES_JSON__": json.dumps(categories, ensure_ascii=False, separators=(",", ":"))
        }
        for k, v in repl.items(): content = content.replace(k, v)
        return envelope_html(content)
    def clean(value, maximum=3000):
        text = str(value or "").replace("\x00", "").strip()
        return text[:maximum]
    def parse_decimal(value, field):
        raw = clean(value, 80).replace("R$", "").replace(" ", "")
        if not raw: return Decimal("0")
        if "," in raw and "." in raw: raw = raw.replace(".", "").replace(",", ".")
        elif "," in raw: raw = raw.replace(",", ".")
        try: number = Decimal(raw)
        except InvalidOperation: raise ValueError(field + " inválido")
        if number < 0: raise ValueError(field + " não pode ser negativo")
        return number
    UNIDADES_VALIDAS = ["UN", "Serviço", "Licença", "Mensalidade", "Diária", "Hora", "Kg", "Caixa", "Outro"]
    _UN_MAP = {"un": "UN", "und": "UN", "unid": "UN", "unidade": "UN", "unidades": "UN", "pc": "UN", "pca": "UN", "peca": "UN", "servico": "Serviço", "serviço": "Serviço", "servicos": "Serviço", "serviços": "Serviço", "serv": "Serviço", "licenca": "Licença", "licença": "Licença", "licencas": "Licença", "licenças": "Licença", "lic": "Licença", "mensalidade": "Mensalidade", "mensal": "Mensalidade", "mes": "Mensalidade", "mês": "Mensalidade", "diaria": "Diária", "diária": "Diária", "diarias": "Diária", "dia": "Diária", "hora": "Hora", "horas": "Hora", "hr": "Hora", "h": "Hora", "kg": "Kg", "kgs": "Kg", "quilo": "Kg", "quilos": "Kg", "kilo": "Kg", "kilograma": "Kg", "quilograma": "Kg", "caixa": "Caixa", "caixas": "Caixa", "cx": "Caixa", "outro": "Outro", "outros": "Outro", "outra": "Outro", "na": "Outro", "n/a": "Outro"}
    def norm_unidade(value):
        raw = str(value or "").strip().lower()
        if not raw: return "Outro"
        return _UN_MAP.get(raw, "Outro")
    def valid_cnpj(value):
        digits = re.sub(r"\D", "", value or "")
        if not digits: return True
        if len(digits) != 14 or digits == digits[0] * 14: return False
        def digit(base, weights):
            rest = sum(int(n) * w for n, w in zip(base, weights)) % 11
            return "0" if rest < 2 else str(11 - rest)
        return digits[12] == digit(digits[:12], [5,4,3,2,9,8,7,6,5,4,3,2]) and digits[13] == digit(digits[:13], [6,5,4,3,2,9,8,7,6,5,4,3,2])
    def table_list(rc_code):
        data = api_request("POST", table_url + "/lista", {"Pesquisa": rc_code, "Ativo": "1", "Ordem": []})
        return data.get("root", []) if isinstance(data, dict) else []
    def table_save(row):
        return api_request("PUT", table_url, {"TTableMaestro": row})
    def unwrap_key(v, fields=("Chave", "chave", "id")):
        if isinstance(v, dict):
            for f in fields:
                if f in v: return unwrap_key(v.get(f), fields)
            return ""
        if isinstance(v, (list, tuple)): return unwrap_key(v[0], fields) if v else ""
        return str(v or "")
    def upload_anexo(table_key, nome, tipo, base64data):
        body = {"codtable": str(table_key), "tables": "TablesMaestro1", "base64": base64data, "type": tipo or "application/octet-stream", "name": nome or "arquivo"}
        return api_request("PUT", "https://files.desk.ms/v1/enviar", body, timeout=60)
    def ticket_find(code):
        body = {"Pesquisa": code, "Ativo": "Todos", "Colunas": {"Chave": "on", "CodChamado": "on", "Assunto": "on", "Descricao": "on", "ChaveUsuario": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]}
        data = api_request("POST", api_base + "/ChamadosSuporte/lista", body)
        rows = data.get("root", []) if isinstance(data, dict) else []
        for row in rows:
            if code in str(row.get("Descricao", "")) or code in str(row.get("Assunto", "")):
                return row
        return None
    def ticket_create(user_id, autocat, description, urgency_name):
        body = {"TChamado": {"Chave": "", "Solicitante": str(user_id), "AutoCategoria": str(autocat), "Solicitacao": solicitation_code, "Impacto": default_impact, "Urgencia": urgency_codes.get(str(urgency_name).lower(), urgency_codes["media"]), "Descricao": description, "EnviaEmail": send_email}}
        key = api_request("PUT", api_base + "/ChamadosSuporte", body)
        lk = unwrap_key(key, ("Chave", "chave", "id", "CodChamado"))
        if not lk: raise RuntimeError("API não retornou a chave do chamado")
        details = api_request("POST", api_base + "/ChamadosSuporte", {"Chave": lk, "CamposExtras": "false", "Observadores": "false", "Traducao": "false", "ICs": "false", "AssuntoEmail": "false"})
        ticket = details.get("TChamado", {}) if isinstance(details, dict) else {}
        return {"Chave": str(ticket.get("Chave") or lk), "CodChamado": str(ticket.get("CodChamado") or lk), "CodAutoCategoria": str(ticket.get("CodAutoCategoria", autocat)), "Solicitante": str(((ticket.get("CodUsuario") or [{}])[0]).get("id", user_id))}
    def build_description_pack(pac, rows, catnm, cc, just, obs, escopo, details):
        lines = ["Solicitação de compras registrada pelo Portal do Solicitante.", "Pacote: " + pac, "Categoria: " + catnm, "Centro de custo: " + cc, "Itens (" + str(len(rows)) + "):"]
        for r in rows:
            lines.append("- " + r["item"] + " | Qtd: " + format(r["qtd"], "f") + " " + r["un"] + " | Valor estimado: R$ " + format(r["val"], "f") + " | RC: " + r["rc"])
        lines.append("Justificativa: " + just)
        if escopo: lines.append("Especificação técnica/Escopo: " + escopo)
        if obs: lines.append("Observações: " + obs)
        if details: lines.append("Detalhes específicos: " + " | ".join(details))
        return "\n".join(lines)
    def process_supplier(payload, user, correlation):
        sn = clean(payload.get("razao_social"), 250)
        cnpj = clean(payload.get("cnpj_cadastro"), 20)
        ct = clean(payload.get("contato"), 200)
        just = clean(payload.get("justificativa"), 3000)
        obs = clean(payload.get("observacoes"), 3000)
        if not sn or not cnpj or not ct or not just: raise ValueError("Razão social, CNPJ, contato e justificativa são obrigatórios")
        if not valid_cnpj(cnpj): raise ValueError("CNPJ inválido")
        digits = re.sub(r"\D", "", cnpj)
        lb = {"Pesquisa": cnpj, "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Cnpj": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]}
        listed = api_request("POST", api_base + "/Clientes/lista", lb)
        for c in (listed.get("root", []) if isinstance(listed, dict) else []):
            if re.sub(r"\D", "", str(c.get("Cnpj", ""))) != digits: continue
            key = str(c.get("Chave", ""))
            if str(c.get("Fornecedor", "")).upper() in ("S", "ON", "1"):
                return {"ok": True, "tipo": "fornecedor", "fornecedor_cadastrado": True, "cliente_key": key, "duplicado": True, "sem_table": True, "sem_chamado": True, "correlation_id": correlation}
            raise ValueError("Este CNPJ já está cadastrado como Cliente, mas não está marcado como Fornecedor; nenhum cadastro antigo foi alterado")
        notes = "Justificativa: " + just + "\n\nObservações: " + obs
        cli = dict(client_defaults)
        cli.update({"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": sn, "RazaoSocial": sn, "Cnpj": cnpj, "Contato": ct, "Observacoes": notes})
        rawk = api_request("PUT", api_base + "/Clientes", {"TCliente": cli, "MarcarTodosDefault": "off"})
        ck = unwrap_key(rawk)
        if not ck: raise RuntimeError("API não retornou a chave do Cliente/Fornecedor")
        rb = api_request("POST", api_base + "/Clientes", {"Chave": ck})
        saved = rb.get("TCliente", {}) if isinstance(rb, dict) else {}
        fails = []
        if str(saved.get("Fantasia", "")) != sn: fails.append("Fantasia")
        if str(saved.get("RazaoSocial", "")) != sn: fails.append("RazaoSocial")
        if re.sub(r"\D", "", str(saved.get("Cnpj", ""))) != digits: fails.append("Cnpj")
        if str(saved.get("Contato", "")) != ct: fails.append("Contato")
        if str(saved.get("Observacoes", "")) != notes: fails.append("Observacoes")
        if str(saved.get("Fornecedor", "")).upper() not in ("S", "ON", "1"): fails.append("Fornecedor")
        if fails:
            return {"ok": False, "partial": True, "tipo": "fornecedor", "cliente_key": ck, "error": "Cliente criado, mas o readback divergiu em: " + ", ".join(fails), "correlation_id": correlation}
        return {"ok": True, "tipo": "fornecedor", "fornecedor_cadastrado": True, "cliente_key": ck, "duplicado": False, "sem_table": True, "sem_chamado": True, "correlation_id": correlation}
    def load_alcada_config():
        try:
            data = api_request("POST", "https://api.desk.ms/TablesMaestro5/lista", {"Pesquisa": "", "Ativo": "1"})
            rows = data.get("root", []) if isinstance(data, dict) else []
            return rows[0] if rows else {}
        except Exception:
            return {}
    def load_fornecedores_cadastrados():
        try:
            data = api_request("POST", "https://api.desk.ms/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Telefone": "on"}})
            rows = data.get("root", []) if isinstance(data, dict) else []
            return [c for c in rows if str(c.get("Fornecedor", "")).strip().upper() == "S"]
        except Exception:
            return []
    def montar_regras_alcada(cfg):
        def is_on(v): return str(v).strip().upper() == "S"
        def sj(v, d):
            try: return json.loads(v) if v else d
            except Exception: return d
        partes = []
        if is_on(cfg.get("Campo30", "N")):
            cats = ", ".join(sj(cfg.get("Campo31"), [])) or "nenhuma categoria elegivel configurada"
            partes.append("REGRA DE AUTO-APROVACAO (ativa): se o valor estimado for menor ou igual a R$ " + str(cfg.get("Campo1", "")) + " E a categoria da requisicao estiver entre [" + cats + "], defina dentro_alcada=true, nivel_aprovacao_necessario=\"Auto-aprovacao (robo)\" e cadeia_escalonamento=[]. Nao aplique esta regra a categorias fora da lista, mesmo que o valor esteja dentro do limite.")
        rc_cat = sj(cfg.get("Campo27"), [])
        if is_on(cfg.get("Campo26", "N")) and rc_cat:
            ln = "; ".join("categoria \"" + r.get("categoria", "") + "\" -> limite R$ " + str(r.get("limite", "")) + ", aprovador padrao: " + r.get("aprovador", "") for r in rc_cat)
            partes.append("REGRA DE APROVACAO POR CATEGORIA (ativa): cada categoria tem seu proprio limite de alcada e aprovador padrao: " + ln + ". Se a categoria da requisicao constar nesta lista e o valor estimado for menor ou igual ao limite da categoria, defina dentro_alcada=true, nivel_aprovacao_necessario igual ao aprovador padrao da categoria e cadeia_escalonamento=[]. Se ultrapassar o limite da categoria, marque dentro_alcada=false e escale conforme a Cadeia de Responsaveis por Aprovacao abaixo, partindo do aprovador padrao da categoria.")
        rc_eq = sj(cfg.get("Campo29"), [])
        if is_on(cfg.get("Campo28", "N")) and rc_eq:
            ln = "; ".join("equipe \"" + r.get("equipe", "") + "\" -> aprovador responsavel: " + r.get("aprovador", "") for r in rc_eq)
            partes.append("REGRA DE APROVACAO POR EQUIPE DE COMPRAS (ativa): quando a requisicao estiver vinculada a uma equipe de compras conhecida, direcione tambem para o aprovador responsavel da equipe: " + ln + ".")
        aps = sj(cfg.get("Campo32"), [])
        if aps:
            ln = "; ".join(r.get("nome", "") + " (" + r.get("cargo", "") + ", vinculo: " + r.get("vinculo", "") + ") -> alcada maxima R$ " + str(r.get("alcada", "")) + ", escalar para: " + r.get("escalar", "") for r in aps)
            partes.append("CADEIA DE RESPONSAVEIS POR APROVACAO (sempre ativa): " + ln + ". Quando a requisicao nao se enquadrar nas regras de auto-aprovacao ou de categoria acima, monte a cadeia_escalonamento comecando pelo responsavel cujo vinculo corresponda a categoria/equipe da requisicao e cuja alcada maxima seja suficiente para o valor estimado; se nenhum responsavel tiver alcada suficiente, escale sucessivamente pela cadeia de \"escalar para\" ate encontrar um nivel compativel, sem nunca pular um nivel intermediario.")
        if is_on(cfg.get("Campo33", "N")):
            partes.append("REGRA DE ESCALONAMENTO POR FAIXA DE VALOR (ativa): requisicoes acima de R$ " + str(cfg.get("Campo2", "")) + " exigem aprovacao de um superior alem do aprovador padrao; acima de R$ " + str(cfg.get("Campo3", "")) + " exigem aprovacao de diretoria/comite, independente do que as regras de categoria ou equipe indicarem.")
        if partes:
            return " ".join(partes)
        return "NENHUMA REGRA DE ALCADA ESTA ATIVA NO MOMENTO. Defina dentro_alcada=false, nivel_aprovacao_necessario=\"Aprovacao manual (sem regra configurada)\", cadeia_escalonamento=[] e recomende apenas \"aprovar_com_ressalvas\" ou \"reprovar\", nunca \"aprovar\" automaticamente, ate que uma regra seja ativada em Configuracoes RC."
    def resolver_fornecedor_texto(forn_sug, forn_cnpj, fornecedores_cad):
        fcnpj = re.sub(r"\D", "", forn_cnpj or "")
        fmatch = None
        if fcnpj:
            for c in fornecedores_cad:
                dj = {}
                try:
                    dj = api_request("POST", "https://api.desk.ms/Clientes", {"Chave": c.get("Chave", "")}).get("TCliente", {})
                except Exception:
                    dj = {}
                cnpj_c = re.sub(r"\D", "", str(dj.get("Cnpj", "") or ""))
                if cnpj_c and cnpj_c == fcnpj:
                    fmatch = dict(c); fmatch["Cnpj"] = dj.get("Cnpj", ""); fmatch["Email"] = dj.get("Email", c.get("Email", "")); fmatch["RazaoSocial"] = dj.get("RazaoSocial", c.get("RazaoSocial", "")); fmatch["Telefone"] = dj.get("Telefone", c.get("Telefone", "")); break
        if fmatch is None and forn_sug:
            fsug_low = forn_sug.strip().lower()
            for c in fornecedores_cad:
                fant = str(c.get("Fantasia", "") or "").strip().lower(); raz = str(c.get("RazaoSocial", "") or "").strip().lower()
                if fant and (fsug_low == fant or fsug_low == raz or fsug_low in fant or fant in fsug_low):
                    fmatch = c; break
        if fmatch:
            return " FORNECEDOR CADASTRADO NO MODULO EMPRESA (use exclusivamente estes dados reais como fornecedor, nunca invente outro): Nome Fantasia: " + str(fmatch.get("Fantasia", "") or "-") + ", Razao Social: " + str(fmatch.get("RazaoSocial", "") or "-") + ", CNPJ: " + str(fmatch.get("Cnpj", "") or "nao informado") + ", Email: " + str(fmatch.get("Email", "") or "-") + ", Telefone: " + str(fmatch.get("Telefone", "") or "-") + "."
        return " NAO HA FORNECEDOR CADASTRADO no modulo Empresa (Clientes) correspondente a esta requisicao. No campo fornecedores_sugeridos escreva EXATAMENTE a string \"nao ha fornecedor cadastrado\" e nunca invente, sugira ou pesquise um fornecedor hipotetico; sinalize em perguntas_pendentes a necessidade de indicar/cadastrar um fornecedor antes de prosseguir."
    def classificar_requisicao(row, cfg_alcada, fornecedores_cad):
        regras = montar_regras_alcada(cfg_alcada)
        fornecedor_txt = resolver_fornecedor_texto(row.get("Campo43", ""), row.get("Campo44", ""), fornecedores_cad)
        rotulos = ["Chave", "Item", "Qtd", "Urgencia", "Valor estimado", "Centro de custo", "Solicitante", "Status", "Data da solicitacao", "Data de necessidade", "Codigo do item", "Categoria pre-classificada", "Unidade", "Valor unitario", "Moeda", "Conta contabil", "Aprovador indicado", "Fornecedor sugerido", "CNPJ do fornecedor", "Condicao de pagamento", "Prazo de entrega (dias)", "Numero de cotacoes", "Justificativa de negocio", "Observacoes"]
        pares = []
        for i_ in range(len(rotulos)):
            pares.append(rotulos[i_] + ": " + str(row.get("Campo%d" % (26 + i_), "") or "-"))
        registro_txt = " ANALISE SOMENTE O REGISTRO ABAIXO, ignorando qualquer outro. " + " | ".join(pares) + "."
        fase2 = ("SYSTEM_APROVACAO: Voce e o Agente de Aprovacao por Alcada da integracao IAgentics + Desk Manager e executa a Fase 2 do fluxo: Requisicao Classificada -> Valor dentro da alcada -> Escalonamento de aprovacao -> Aprovado. Baseie a alcada no Valor estimado (Campo30) e valide sua coerencia com o Valor unitario (Campo39) multiplicado pela Qtd (Campo28) e com a Moeda (Campo40); divergencias relevantes devem ir para riscos. Aplique RIGOROSAMENTE as regras de alcada configuradas abaixo, que refletem a configuracao real e atual feita pelo administrador em Configuracoes RC. Ignore qualquer hierarquia generica de Comprador/Gestor/Diretor/VP que nao esteja explicitamente presente nas regras abaixo. " + regras + " Considere o Aprovador indicado (Campo42) apenas como referencia, sem pular niveis da cadeia. Voce apenas recomenda a aprovacao; a decisao final e sempre humana. Recomende aprovar quando o valor for coerente com o item, a quantidade e o valor unitario, a urgencia estiver justificada, houver justificativa de negocio (Campo48) e nao houver sinais relevantes de risco. Recomende aprovar_com_ressalvas quando a compra puder prosseguir, mas exigir condicoes como minimo de tres cotacoes, revisao da especificacao, homologacao do fornecedor ou justificativa adicional do solicitante. Recomende reprovar quando houver descricao vaga, valor incompativel, quantidade incoerente ou ausencia de justificativa de negocio. Seja rigoroso e conservador. Nunca invente informacoes que nao estejam presentes na requisicao.")
        fase1 = "Voce e o Agente Classificador de Requisicoes de Compras (Fase 1) da integracao IAgentics + Desk Manager. Analise TODOS os campos do registro informado no final deste prompt. 1. VALIDAR: a requisicao e invalida se faltar qualquer um destes requisitos: item identificavel (rejeite termos genericos como coisas, materiais, equipamentos ou itens diversos), quantidade plausivel (nao vazia, maior que zero e compativel com a unidade) ou justificativa de negocio explicando por que a compra e necessaria agora (justificativa vazia, generica ou que apenas repita o nome do item torna a requisicao invalida). Em motivo_invalidez informe exatamente qual dado falta ou esta inconsistente; nunca responda apenas requisicao incompleta. 2. CLASSIFICAR em exatamente uma categoria, considerando SOMENTE o objeto da compra e nunca o solicitante ou o centro de custo: TI e Tecnologia = hardware, notebooks, servidores, software, licencas, redes, telefonia e servicos de TI. Facilities e Infraestrutura = manutencao predial, obras, climatizacao, eletrica, hidraulica, limpeza, seguranca predial, mobiliario fixo e equipamentos de copa e cozinha (inclusive cafeteiras, geladeiras e microondas). Administrativo e Escritorio = material de escritorio, papelaria, suprimentos de consumo, mobiliario de escritorio e servicos administrativos. Marketing e Eventos = publicidade, brindes, feiras, eventos, producao grafica e patrocinios. RH e Treinamento = recrutamento, treinamentos, beneficios, consultoria de pessoas e uniformes. Operacoes e Logistica = materia-prima, insumos produtivos, frete, transporte, armazenagem, EPI e ferramentas operacionais. Se houver categoria pre-classificada no registro, trate-a apenas como sugestao: valide e corrija quando incompativel com o objeto, explicando a correcao em resumo_para_comprador. Exemplos: notebook solicitado pelo Marketing e TI e Tecnologia; cafeteira industrial para a copa e Facilities e Infraestrutura; resma de papel e Administrativo e Escritorio. 3. AVALIAR A URGENCIA com ceticismo, pois solicitantes tendem a marcar tudo como alta ou critica: cruze a urgencia informada com a data de necessidade, o prazo de entrega e a data da solicitacao, rebaixe quando nao houver risco operacional imediato e explique a reclassificacao em resumo_para_comprador. 4. FORNECEDOR: nunca sugira, invente ou pesquise um fornecedor hipotetico. Utilize EXCLUSIVAMENTE os dados reais informados na secao FORNECEDOR CADASTRADO NO MODULO EMPRESA (ou NAO HA FORNECEDOR CADASTRADO) presente mais abaixo neste prompt, que reflete o cadastro real de Clientes com Fornecedor=Sim. Se houver fornecedor cadastrado, preencha fornecedores_sugeridos com esse fornecedor real (nome fantasia, CNPJ e e-mail, exatamente como informado). Se nao houver, preencha fornecedores_sugeridos com a string exata \"nao ha fornecedor cadastrado\" e sinalize em perguntas_pendentes a necessidade de indicar/cadastrar um fornecedor. Sinalize tambem em riscos quando houver menos de tres cotacoes em compras relevantes. Seja objetivo, utilize apenas os dados presentes no registro e nunca invente informacoes."
        system = fase1 + " " + fase2 + fornecedor_txt + registro_txt
        user = "Responda EXCLUSIVAMENTE com um JSON valido, sem nenhum texto antes ou depois. Use exatamente estas chaves: requisicao_valida (true ou false), motivo_invalidez, categoria, subcategoria, urgencia_avaliada, comprador_sugerido, fornecedores_sugeridos (array), perguntas_pendentes (array), resumo_para_comprador, dentro_alcada (true ou false), nivel_aprovacao_necessario, recomendacao (aprovar ou aprovar_com_ressalvas ou reprovar), justificativa, cadeia_escalonamento (array), condicoes_sugeridas (array), riscos (array). Nao inclua nenhum texto explicativo, apenas o JSON."
        bia = api_request("POST", "https://integrations.desk.ms/v1/deskmanager.ai.prompt", {"system": system, "user": user}, timeout=45)
        texto = bia.get("response", "") if isinstance(bia, dict) else str(bia)
        i0 = texto.find("{"); i1 = texto.rfind("}")
        if i0 == -1 or i1 == -1: raise RuntimeError("Resposta da IA em formato inesperado")
        return json.loads(texto[i0:i1 + 1])
    def process_submit():
        corr = uuid.uuid4().hex[:12]
        try:
            ctx = verify_context(clean(begin.get("context_token"), 4096))
            payload = begin.get("payload") or {}
            if not isinstance(payload, dict): raise ValueError("Payload inválido")
            uid = str(ctx.get("u", ""))
            if not uid.isdigit(): raise ValueError("Solicitante inválido")
            user = get_user(uid)
            autocat = clean(payload.get("autocategoria"), 20)
            cat = category_by_id.get(autocat)
            if not cat: raise ValueError("Tipo de solicitação não permitido")
            idem = clean(payload.get("idempotency_key"), 100)
            if not re.fullmatch(r"[A-Za-z0-9-]{16,100}", idem): raise ValueError("Identificador de envio inválido")
            if autocat == supplier_id: return process_supplier(payload, user, corr)
            bc = re.sub(r"[^A-Za-z0-9]", "", idem).upper()[:16]
            if not bc: raise ValueError("Identificador de envio inválido")
            pac = "PAC-" + bc
            itensp = payload.get("itens")
            if not isinstance(itensp, list) or not itensp: raise ValueError("Inclua ao menos um item ou serviço na solicitação")
            if len(itensp) > 30: raise ValueError("No máximo 30 itens por solicitação")
            urg = clean(payload.get("urgencia"), 30).lower()
            need = clean(payload.get("data_necessidade"), 20)
            cc = clean(payload.get("centro_custo"), 100) or user.get("cost_center", "")
            just = clean(payload.get("justificativa"), 3000)
            obs = clean(payload.get("observacoes"), 3000)
            escopo = clean(payload.get("escopo_tecnico"), 3000)
            forn = clean(payload.get("fornecedor_sugerido"), 250)
            forncnpj = clean(payload.get("cnpj_fornecedor"), 20)
            if urg not in ("baixa", "media", "alta", "critica") or not need or not cc or not just:
                raise ValueError("Preencha urgência, data de necessidade, centro de custo e justificativa")
            try:
                pd = datetime.strptime(need, "%Y-%m-%d").date()
                if pd < date.today(): raise ValueError("A data de necessidade não pode estar no passado")
            except ValueError as exc:
                if "passado" in str(exc): raise
                raise ValueError("Data de necessidade inválida")
            if forncnpj and not valid_cnpj(forncnpj): raise ValueError("CNPJ do fornecedor inválido")
            anexosp = payload.get("anexos")
            if not isinstance(anexosp, list): anexosp = []
            if len(anexosp) > 10: raise ValueError("No máximo 10 anexos por solicitação")
            status0 = cfgv("status_pending", "Pendente abertura de chamado")
            details = []
            for label, key in (("Local", "local"), ("Plano de investimentos", "plano_investimentos"), ("Data de expiração", "data_expiracao"), ("Demanda essencial", "demanda_essencial"), ("Tipo de publicidade", "tipo_servico")):
                val = clean(payload.get(key), 200)
                if val: details.append(label + ": " + val)
            moeda = clean(payload.get("moeda"), 10) or "BRL"
            contac = clean(payload.get("conta_contabil"), 100)
            aprov = clean(payload.get("aprovador"), 160)
            condpag = clean(payload.get("condicao_pagamento"), 120)
            prazoent = clean(payload.get("prazo_entrega"), 20)
            numcot = clean(payload.get("numero_cotacoes"), 20) or "0"
            catlabel = str(cat.get("label", ""))
            planned = []
            for idx, itp in enumerate(itensp):
                if not isinstance(itp, dict): raise ValueError("Item " + str(idx + 1) + " inválido")
                nm = clean(itp.get("item"), 250)
                qtd = parse_decimal(itp.get("quantidade"), "Quantidade do item " + str(idx + 1))
                val = parse_decimal(itp.get("valor_estimado"), "Valor estimado do item " + str(idx + 1))
                un = norm_unidade(itp.get("unidade"))
                cod = clean(itp.get("codigo_item"), 80)
                if not nm or qtd <= 0 or not un: raise ValueError("Preencha item, quantidade e unidade do item " + str(idx + 1))
                if val <= 0: raise ValueError("Informe o valor estimado do item " + str(idx + 1) + " (maior que zero)")
                suf = str(idx + 1).zfill(2)
                rc = "RC-" + bc + "-" + suf
                existing = [x for x in table_list(rc) if str(x.get("Campo26", "")) == rc]
                if existing:
                    prev = existing[0]
                    mesmo = (clean(prev.get("Campo27", ""), 250) == nm and str(prev.get("Campo28", "")).strip() == format(qtd, "f") and str(prev.get("Campo30", "")).strip() == format(val, "f"))
                    if not mesmo:
                        letra = 2; cand = rc
                        while letra < 20:
                            cand = rc + chr(96 + letra)
                            if not [x for x in table_list(cand) if str(x.get("Campo26", "")) == cand]: break
                            letra += 1
                        rc = cand; existing = []
                if existing:
                    row = existing[0]; key = str(row.get("Chave", ""))
                    row["Campo49"] = obs; row["Campo53"] = escopo
                    ja_existe = True
                else:
                    uval = (val / qtd).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if qtd else Decimal("0")
                    row = {
                        "Chave": "", "Campo26": rc, "Campo27": nm, "Campo28": format(qtd, "f"), "Campo29": urg,
                        "Campo30": format(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f"), "Campo31": cc,
                        "Campo32": user["name"], "Campo33": status0, "Campo34": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Campo35": need, "Campo36": cod, "Campo37": catlabel,
                        "Campo38": un, "Campo39": format(uval, "f"), "Campo40": moeda,
                        "Campo41": contac, "Campo42": aprov,
                        "Campo43": forn, "Campo44": forncnpj, "Campo45": condpag,
                        "Campo46": prazoent, "Campo47": numcot,
                        "Campo48": just, "Campo49": obs, "Campo50": "", "Campo51": user["email"], "Campo52": pac, "Campo53": escopo
                    }
                    key = ""
                    ja_existe = False
                planned.append({"row": row, "rc": rc, "key": key, "item": nm, "qtd": qtd, "un": un, "val": val, "ja_existe": ja_existe, "suf": suf})

            # Gate de IA: valida + classifica + resolve fornecedor ANTES de qualquer gravacao nova.
            # Itens que ja existiam (resubmissao identica) nao sao reclassificados de novo (evita IA desnecessaria).
            cfg_alcada = load_alcada_config() if any(not p["ja_existe"] for p in planned) else {}
            fornecedores_cad = load_fornecedores_cadastrados() if any(not p["ja_existe"] for p in planned) else []
            classificacoes = {}
            reprovados = []
            for p in planned:
                if p["ja_existe"]:
                    continue
                try:
                    ia = classificar_requisicao(p["row"], cfg_alcada, fornecedores_cad)
                except Exception as ie:
                    return {"ok": False, "error": "Não foi possível validar a solicitação agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}
                valido = str(ia.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "não", "0")
                if not valido:
                    motivo = str(ia.get("motivo_invalidez") or "Descrição insuficiente para avaliação.").strip()
                    pend = ia.get("perguntas_pendentes") or []
                    if not isinstance(pend, list): pend = [str(pend)]
                    pend = [str(x).strip()[:300] for x in pend if str(x).strip()][:6]
                    reprovados.append({"item": p["item"], "motivo": motivo[:600], "perguntas": pend})
                    continue
                classificacoes[p["suf"]] = ia
            if reprovados:
                resumo = "A solicitação não foi aberta. " + " | ".join(((r["item"] + ": ") if r["item"] else "") + r["motivo"] for r in reprovados)
                return {"ok": False, "invalido": True, "error": resumo[:900], "motivos": reprovados, "correlation_id": corr}

            rows = []
            for p in planned:
                row = p["row"]; key = p["key"]
                if not p["ja_existe"]:
                    ia = classificacoes[p["suf"]]
                    cat_ia = str(ia.get("categoria") or "").strip()
                    if cat_ia and cat_ia.lower() not in ("nao classificado", "não classificado"):
                        row["Campo37"] = cat_ia
                    row["Campo54"] = json.dumps(ia, ensure_ascii=False)[:9000]
                    row["Campo55"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    key = unwrap_key(table_save(row))
                    if not key: raise RuntimeError("Table não retornou a chave do registro do item " + p["suf"])
                    row["Chave"] = key
                rows.append({"row": row, "rc": p["rc"], "key": key, "item": p["item"], "qtd": p["qtd"], "un": p["un"], "val": p["val"]})
            afal = []; aok = 0
            if anexosp:
                for linha in rows:
                    for anexo in anexosp:
                        if not isinstance(anexo, dict): continue
                        nome = clean(anexo.get("nome"), 200) or "arquivo"
                        tipo = clean(anexo.get("tipo"), 100) or "application/octet-stream"
                        cont = anexo.get("base64") or ""
                        if not cont: continue
                        try:
                            upload_anexo(linha["key"], nome, tipo, cont); aok += 1
                        except Exception as ae:
                            afal.append(nome + " (RC " + linha["rc"] + "): " + str(ae)[:150])
            ticket = ticket_find(pac)
            dup = bool(ticket)
            if ticket:
                tk = {"Chave": str(ticket.get("Chave", "")), "CodChamado": str(ticket.get("CodChamado", ticket.get("Chave", ""))), "CodAutoCategoria": autocat, "Solicitante": uid}
            else:
                try:
                    desc = build_description_pack(pac, rows, catlabel, cc, just, obs, escopo, details)
                    tk = ticket_create(uid, autocat, desc, urg)
                except Exception as te:
                    for linha in rows:
                        try:
                            linha["row"]["Campo33"] = cfgv("status_ticket_error", "Erro ao abrir chamado"); table_save(linha["row"])
                        except Exception: pass
                    return {"ok": False, "partial": True, "pacote": pac, "itens": [{"rc_code": r["rc"], "table_key": r["key"]} for r in rows], "error": "O pacote " + pac + " foi registrado, mas o chamado não foi aberto: " + str(te), "correlation_id": corr}
            warn = []
            try:
                for linha in rows:
                    linha["row"]["Campo33"] = cfgv("status_open", "Aberto"); linha["row"]["Campo49"] = obs; table_save(linha["row"])
            except Exception as ue:
                warn.append("Chamado criado, mas não foi possível atualizar o status de todos os itens: " + str(ue))
            if afal: warn.append("Alguns anexos falharam: " + "; ".join(afal))
            return {
                "ok": True, "pacote": pac, "sem_chamado": False, "chamado_aberto": True,
                "chamado_key": tk["Chave"], "chamado_referencia": tk["CodChamado"],
                "autocategoria": autocat, "solicitante": uid, "duplicado": dup,
                "itens": [{"rc_code": r["rc"], "table_key": r["key"], "item": r["item"]} for r in rows],
                "anexos_ok": aok, "warning": " ".join(warn), "correlation_id": corr
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc), "correlation_id": corr}

    def consultar_cnpj():
        try:
            verify_context(clean(begin.get("context_token"), 4096))
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        cnpj = clean(begin.get("cnpj"), 20)
        digits = re.sub(r"\D", "", cnpj)
        if len(digits) != 14: return {"ok": True, "cadastrado": False, "invalido": True}
        try:
            lb = {"Pesquisa": cnpj, "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Cnpj": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]}
            listed = api_request("POST", api_base + "/Clientes/lista", lb)
            cands = listed.get("root", []) if isinstance(listed, dict) else []
            for c in cands:
                if re.sub(r"\D", "", str(c.get("Cnpj", ""))) == digits:
                    isf = str(c.get("Fornecedor", "")).upper() in ("S", "ON", "1")
                    nome = str(c.get("Fantasia") or c.get("RazaoSocial") or "")
                    return {"ok": True, "cadastrado": True, "fornecedor": isf, "nome": nome, "chave": str(c.get("Chave", ""))}
            return {"ok": True, "cadastrado": False}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def mia_chat():
        try:
            verify_context(clean(begin.get("context_token"), 4096))
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        msgs = begin.get("mensagens") or []
        if not isinstance(msgs, list): msgs = []
        msgs = msgs[-20:]
        hoje = datetime.now().strftime("%Y-%m-%d")
        catsr = [{"id": c.get("id"), "label": c.get("label")} for c in categories if isinstance(c, dict) and str(c.get("id")) != supplier_id]
        sysp = ("Voce e a MIA, assistente de compras. Preencha uma RC via conversa em pt-BR. Hoje: " + hoje + ". 1 item por conversa. "
            "Categorias (id exato): " + json.dumps(catsr, ensure_ascii=False) + ". "
            "Campos: item, quantidade(num), unidade(UN/Servico/Licenca/Mensalidade/Diaria/Hora/Kg/Caixa/Outro), valor_estimado(num), urgencia(baixa/media/alta/critica), data_necessidade(AAAA-MM-DD, nao passado), centro_custo, justificativa, autocategoria. "
            "Falta dado: 1 pergunta objetiva, nunca invente. NUNCA crie categorias, unidades de medida ou valores novos: use somente os ids de categoria e as unidades exatas listadas; unidade fora da lista => \"Outro\". Completo: pare e devolva JSON. So JSON, nada fora: {\"tipo\":\"pergunta\",\"mensagem\":\"...\"} ou {\"tipo\":\"preenchido\",\"resumo\":\"...\",\"campos\":{9 campos acima}}.")
        up = json.dumps({"conversa": msgs}, ensure_ascii=False)
        try:
            bia = api_request("POST", "https://integrations.desk.ms/v1/deskmanager.ai.prompt", {"system": sysp, "user": up}, timeout=45)
            texto = bia.get("response", "") if isinstance(bia, dict) else str(bia)
            i0 = texto.find("{"); i1 = texto.rfind("}")
            if i0 == -1 or i1 == -1: raise RuntimeError("Resposta da IA em formato inesperado")
            parsed = json.loads(texto[i0:i1 + 1])
        except Exception as exc:
            return {"ok": False, "error": "MIA não conseguiu responder agora: " + str(exc)}
        tipo = str(parsed.get("tipo", "")).strip()
        if tipo == "preenchido":
            campos = parsed.get("campos") or {}
            autocat = str(campos.get("autocategoria", ""))
            if autocat not in category_by_id or autocat == supplier_id:
                return {"ok": True, "tipo": "pergunta", "mensagem": "Não consegui identificar o tipo certo dessa solicitação. Pode descrever melhor se é material, serviço, licença de software, manutenção etc.?"}
            campos["unidade"] = norm_unidade(campos.get("unidade"))
            return {"ok": True, "tipo": "preenchido", "resumo": str(parsed.get("resumo", "")), "campos": campos}
        return {"ok": True, "tipo": "pergunta", "mensagem": str(parsed.get("mensagem", "")) or "Pode me dar mais detalhes sobre o que você precisa comprar?"}

    def renovar_sessao():
        try:
            payload_ctx = verify_context(clean(begin.get("context_token"), 4096))
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        novo = sign_context(payload_ctx.get("u"), payload_ctx.get("c"))
        return {"ok": True, "context_token": novo}

    caso = clean(begin.get("case"), 50)
    if caso == "submit_rc": return process_submit()
    if caso == "consultar_cnpj": return consultar_cnpj()
    if caso == "mia_chat": return mia_chat()
    if caso == "renovar_sessao": return renovar_sessao()
    if begin.get("usuario_cod"): return render()
    return error_page("Este conteúdo deve ser acessado pelo Portal do Solicitante.")

response = portal_rc_app(memoria)
