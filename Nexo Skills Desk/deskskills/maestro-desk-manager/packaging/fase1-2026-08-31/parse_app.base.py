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
    def _money(value):
        raw = str(value or "").strip().replace("R$", "").replace(" ", "")
        if not raw: return Decimal("0")
        if "," in raw and "." in raw: raw = raw.replace(".", "").replace(",", ".")
        elif "," in raw: raw = raw.replace(",", ".")
        try: return Decimal(raw)
        except InvalidOperation: return Decimal("0")
    def _fmt_brl(v):
        try: return "R$ " + format(Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")
        except Exception: return "R$ " + str(v)
    def calcular_alcada(valor_total, categoria, cfg):
        def on(v): return str(v or "").strip().upper() in ("S", "ON", "1", "SIM")
        def js(v, d):
            try: return json.loads(v) if v else d
            except Exception: return d
        vt = valor_total if isinstance(valor_total, Decimal) else _money(valor_total)
        cat = (categoria or "").strip().lower()
        cadeia_cfg = [e for e in js(cfg.get("Campo32"), []) if isinstance(e, dict)]
        byname = {str(e.get("nome", "")).strip().lower(): e for e in cadeia_cfg if e.get("nome")}
        def escalar(inicio_nome):
            passos = []
            vistos = set()
            atual = None
            if inicio_nome:
                atual = byname.get(str(inicio_nome).split("\u2014")[0].split("-")[0].strip().lower())
            if atual is None:
                for e in cadeia_cfg:
                    if str(e.get("vinculo", "")).strip().lower() == cat:
                        atual = e; break
            if atual is None and cadeia_cfg:
                atual = cadeia_cfg[0]
            while isinstance(atual, dict) and atual.get("nome"):
                nm = str(atual.get("nome")).strip()
                if nm.lower() in vistos: break
                vistos.add(nm.lower())
                cargo = str(atual.get("cargo", "")).strip()
                alc = _money(atual.get("alcada"))
                passos.append(nm + (" \u2014 " + cargo if cargo else "") + ((" (al\u00e7ada " + _fmt_brl(alc) + ")") if alc > 0 else ""))
                if alc > 0 and vt <= alc:
                    return passos, True
                prox = str(atual.get("escalar", "")).strip()
                if not prox: break
                nxt = byname.get(prox.lower())
                if nxt is None:
                    passos.append(prox)
                    return passos, False
                atual = nxt
            return passos, False
        if on(cfg.get("Campo30")):
            cats = [str(x).strip().lower() for x in js(cfg.get("Campo31"), [])]
            lim = _money(cfg.get("Campo1"))
            if cat in cats and lim > 0 and vt <= lim:
                return {"dentro_alcada": True, "nivel_aprovacao_necessario": "Auto-aprova\u00e7\u00e3o (rob\u00f4)", "cadeia_escalonamento": [], "recomendacao": "aprovar", "regra_aplicada": "Auto-aprova\u00e7\u00e3o: total " + _fmt_brl(vt) + " menor ou igual a " + _fmt_brl(lim) + " e categoria eleg\u00edvel.", "justificativa": "Dentro do limite de auto-aprova\u00e7\u00e3o configurado."}
        if on(cfg.get("Campo26")):
            for r in js(cfg.get("Campo27"), []):
                if not isinstance(r, dict) or str(r.get("categoria", "")).strip().lower() != cat: continue
                lim = _money(r.get("limite"))
                aprov = str(r.get("aprovador", "")).strip()
                if lim > 0 and vt <= lim:
                    return {"dentro_alcada": True, "nivel_aprovacao_necessario": aprov or "Aprovador da categoria", "cadeia_escalonamento": [aprov] if aprov else [], "recomendacao": "aprovar", "regra_aplicada": "Categoria '" + str(categoria) + "': total " + _fmt_brl(vt) + " menor ou igual ao limite " + _fmt_brl(lim) + ".", "justificativa": "Dentro do limite de al\u00e7ada da categoria."}
                passos, cobre = escalar(aprov)
                return {"dentro_alcada": bool(cobre), "nivel_aprovacao_necessario": (passos[-1] if passos else "Aprova\u00e7\u00e3o da diretoria"), "cadeia_escalonamento": passos, "recomendacao": "aprovar" if cobre else "aprovar_com_ressalvas", "regra_aplicada": "Categoria '" + str(categoria) + "': total " + _fmt_brl(vt) + " acima do limite " + _fmt_brl(lim) + " \u2014 escalonar.", "justificativa": "Valor acima do limite da categoria; requer n\u00edvel superior."}
        if on(cfg.get("Campo33")):
            t1 = _money(cfg.get("Campo2")); t2 = _money(cfg.get("Campo3"))
            if t2 > 0 and vt > t2:
                passos, _c = escalar(None)
                return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\u00e7\u00e3o de diretoria/comit\u00ea", "cadeia_escalonamento": passos, "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Total " + _fmt_brl(vt) + " acima de " + _fmt_brl(t2) + ".", "justificativa": "Faixa de valor exige aprova\u00e7\u00e3o de diretoria/comit\u00ea."}
            if t1 > 0 and vt > t1:
                passos, _c = escalar(None)
                return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\u00e7\u00e3o de um superior al\u00e9m do aprovador padr\u00e3o", "cadeia_escalonamento": passos, "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Total " + _fmt_brl(vt) + " acima de " + _fmt_brl(t1) + ".", "justificativa": "Faixa de valor exige aprova\u00e7\u00e3o de um superior."}
        if cadeia_cfg:
            passos, cobre = escalar(None)
            if passos:
                return {"dentro_alcada": bool(cobre), "nivel_aprovacao_necessario": passos[-1], "cadeia_escalonamento": passos, "recomendacao": "aprovar" if cobre else "aprovar_com_ressalvas", "regra_aplicada": "Sem regra espec\u00edfica para a categoria \u2014 aplicada a cadeia de respons\u00e1veis por valor.", "justificativa": "Encaminhado pela cadeia de respons\u00e1veis conforme o valor."}
        return {"dentro_alcada": False, "nivel_aprovacao_necessario": "Aprova\u00e7\u00e3o manual (sem regra configurada)", "cadeia_escalonamento": [], "recomendacao": "aprovar_com_ressalvas", "regra_aplicada": "Nenhuma regra de al\u00e7ada ativa.", "justificativa": "Configure as regras em Configura\u00e7\u00f5es RC para automatizar a al\u00e7ada."}
    def resolver_fornecedores(forn_sug, forn_cnpj):
        nome = str(forn_sug or "").strip()
        dig = re.sub(r"\D", "", forn_cnpj or "")
        if not nome and not dig: return []
        try:
            data = api_request("POST", "https://api.desk.ms/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on"}})
            rows = [c for c in (data.get("root", []) if isinstance(data, dict) else []) if str(c.get("Fornecedor", "")).strip().upper() == "S"]
        except Exception:
            rows = []
        match = None
        if dig:
            for c in rows:
                if re.sub(r"\D", "", str(c.get("Cnpj", ""))) == dig: match = c; break
        if match is None and nome:
            nlow = nome.lower()
            for c in rows:
                fant = str(c.get("Fantasia", "") or "").strip().lower(); raz = str(c.get("RazaoSocial", "") or "").strip().lower()
                if fant and (nlow == fant or nlow == raz or nlow in fant or fant in nlow): match = c; break
        if match:
            return [str(match.get("Fantasia") or match.get("RazaoSocial") or "Fornecedor") + " | CNPJ " + (str(match.get("Cnpj")) or "nao informado") + " | " + (str(match.get("Email")) or "sem e-mail")]
        return ["nao ha fornecedor cadastrado"]
    def validar_requisicao(novos, cab):
        hoje = datetime.now().strftime("%Y-%m-%d")
        itens_txt = []
        for n, p in enumerate(novos, start=1):
            itens_txt.append("Item " + str(n) + ": " + p["item"] + " | Qtd: " + format(p["qtd"], "f") + " " + p["un"] + " | Valor estimado: R$ " + format(p["val"], "f"))
        system = ("Voce e o Agente Validador de Requisicoes de Compras (IAgentics + Desk Manager). "
            "NAO calcule alcada, NAO sugira fornecedor: isso ja e feito por regras deterministicas. "
            "Suas tarefas: (a) avaliar se a solicitacao esta BEM DEFINIDA o suficiente para um comprador trabalhar; "
            "(b) indicar a categoria de gasto (categoria_negocio) que melhor representa a solicitacao INTEIRA, escolhendo EXATAMENTE uma desta lista: "
            "\"TI e Tecnologia\", \"Facilities e Infraestrutura\", \"Administrativo e Escritorio\", \"Marketing e Eventos\", \"RH e Treinamento\", \"Operacoes e Logistica\" "
            "(baseie-se no objeto da compra, nunca no solicitante ou centro de custo). "
            "Um item e INVALIDO quando: a descricao e generica (ex.: coisas, materiais, itens diversos, equipamentos, produtos), "
            "a quantidade e implausivel para a unidade, ou a JUSTIFICATIVA DE NEGOCIO e vazia, generica ou apenas repete o nome do item. "
            "A justificativa vale para a solicitacao inteira: se for insuficiente, marque requisicao_valida=false e explique em resumo_para_comprador. "
            "Avalie a urgencia com ceticismo, cruzando com a data de necessidade (hoje e " + hoje + "). "
            "Seja objetivo, use apenas os dados informados e nunca invente. "
            "SOLICITACAO: categoria=" + str(cab.get("categoria", "")) + "; urgencia_informada=" + str(cab.get("urgencia", "")) + "; data_necessidade=" + str(cab.get("data_necessidade", "")) + "; centro_custo=" + str(cab.get("centro_custo", "")) + "; justificativa=\"" + str(cab.get("justificativa", "")) + "\"; observacoes=\"" + str(cab.get("observacoes", "")) + "\"; escopo_tecnico=\"" + str(cab.get("escopo_tecnico", "")) + "\". "
            "ITENS: " + " || ".join(itens_txt) + ".")
        user = ("Responda EXCLUSIVAMENTE com um JSON valido, sem texto antes ou depois, com exatamente estas chaves: "
            "requisicao_valida (true/false), categoria_negocio (uma das 6 opcoes listadas), "
            "itens (array de {indice:int, item:string, valida:true/false, motivo:string, perguntas:array de string}), "
            "urgencia_avaliada (baixa/media/alta/critica), resumo_para_comprador (string), riscos (array de string). "
            "Inclua um objeto em itens para cada item, na ordem, com indice comecando em 1. Item valido: motivo pode ser string vazia e perguntas array vazio.")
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

            # Gate: 1 chamada de IA valida a RC inteira (nao mais 1 por linha); alcada por formula deterministica.
            novos = [p for p in planned if not p["ja_existe"]]
            relatorio_json = ""
            relatorio_ts = ""
            cat_negocio = ""
            if novos:
                cfg_alcada = load_alcada_config()
                try:
                    val = validar_requisicao(novos, {"categoria": catlabel, "urgencia": urg, "data_necessidade": need, "centro_custo": cc, "justificativa": just, "observacoes": obs, "escopo_tecnico": escopo})
                except Exception as ie:
                    return {"ok": False, "error": "N\u00e3o foi poss\u00edvel validar a solicita\u00e7\u00e3o agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}
                itens_av = val.get("itens") if isinstance(val.get("itens"), list) else []
                by_idx = {}
                for it in itens_av:
                    if isinstance(it, dict):
                        try: by_idx[int(it.get("indice"))] = it
                        except Exception: pass
                reprovados = []
                for n, p in enumerate(novos, start=1):
                    it = by_idx.get(n, {})
                    ok_it = str(it.get("valida", True)).strip().lower() not in ("false", "nao", "n\u00e3o", "0")
                    if not ok_it:
                        pend = it.get("perguntas") or []
                        if not isinstance(pend, list): pend = [str(pend)]
                        pend = [str(x).strip()[:300] for x in pend if str(x).strip()][:6]
                        reprovados.append({"item": p["item"], "motivo": (str(it.get("motivo") or "Item mal definido para avalia\u00e7\u00e3o.").strip())[:600], "perguntas": pend})
                geral_ok = str(val.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "n\u00e3o", "0")
                if reprovados or not geral_ok:
                    if not reprovados:
                        reprovados = [{"item": "", "motivo": (str(val.get("resumo_para_comprador") or "A solicita\u00e7\u00e3o precisa de mais detalhes para ser aberta.").strip())[:600], "perguntas": []}]
                    resumo = "A solicita\u00e7\u00e3o n\u00e3o foi aberta. " + " | ".join(((r["item"] + ": ") if r["item"] else "") + r["motivo"] for r in reprovados)
                    return {"ok": False, "invalido": True, "error": resumo[:900], "motivos": reprovados, "correlation_id": corr}
                valor_total = Decimal("0")
                for p in novos: valor_total += p["val"]
                CATS_NEGOCIO = ("ti e tecnologia", "facilities e infraestrutura", "administrativo e escritorio", "marketing e eventos", "rh e treinamento", "operacoes e logistica")
                cn = str(val.get("categoria_negocio") or "").strip()
                cat_negocio = cn if cn.lower() in CATS_NEGOCIO else ""
                cat_final = cat_negocio or catlabel
                alc = calcular_alcada(valor_total, cat_final, cfg_alcada)
                fornecedores_sug = resolver_fornecedores(forn, forncnpj)
                relatorio_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                relatorio = {
                    "gerado_em": relatorio_ts, "origem_analise": "criacao_rc_v2",
                    "requisicao_valida": True, "motivo_invalidez": "",
                    "categoria": cat_final, "categoria_autocategoria": catlabel, "subcategoria": "",
                    "urgencia_informada": urg, "urgencia_avaliada": str(val.get("urgencia_avaliada") or urg),
                    "resumo_para_comprador": str(val.get("resumo_para_comprador") or ""),
                    "riscos": val.get("riscos") if isinstance(val.get("riscos"), list) else [],
                    "perguntas_pendentes": [], "condicoes_sugeridas": [], "comprador_sugerido": "",
                    "fornecedores_sugeridos": fornecedores_sug,
                    "itens_avaliados": itens_av,
                    "valor_total_estimado": format(valor_total, "f"),
                    "dentro_alcada": alc["dentro_alcada"],
                    "nivel_aprovacao_necessario": alc["nivel_aprovacao_necessario"],
                    "cadeia_escalonamento": alc["cadeia_escalonamento"],
                    "regra_alcada_aplicada": alc["regra_aplicada"],
                    "justificativa": alc["justificativa"],
                    "recomendacao": alc["recomendacao"]
                }
                relatorio_json = json.dumps(relatorio, ensure_ascii=False)[:9000]

            rows = []
            for p in planned:
                row = p["row"]; key = p["key"]
                if not p["ja_existe"]:
                    if cat_negocio:
                        row["Campo37"] = cat_negocio
                    if relatorio_json:
                        row["Campo54"] = relatorio_json
                        row["Campo55"] = relatorio_ts
                    key = unwrap_key(table_save(row))
                    if not key: raise RuntimeError("Table n\u00e3o retornou a chave do registro do item " + p["suf"])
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
