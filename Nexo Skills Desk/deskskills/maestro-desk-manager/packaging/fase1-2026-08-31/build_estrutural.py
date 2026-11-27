import ast, json
src = open("parse_app.base.py", encoding="utf-8").read()   # live v57

def rep(s, old, new, label):
    if s.count(old) != 1:
        raise SystemExit("[%s] esperava 1, achou %d" % (label, s.count(old)))
    return s.replace(old, new)

# ---- E1: nao decodificar o template no topo (era em toda chamada). So em render(). ----
src = rep(src,
 '    HTML_TEMPLATE = decode_template(cfgv("form_template_lzss"))\n'
 '    api_base = cfgv("api_base", "https://api.desk.ms").rstrip("/")\n',
 '    api_base = cfgv("api_base", "https://api.desk.ms").rstrip("/")\n',
 'E1 remove HTML_TEMPLATE topo')

# ---- E2: render() busca o template da Table Nexo_Assets (TablesMaestro19) ----
src = rep(src,
 '        ctok = sign_context(uid, cid)\n'
 '        content = HTML_TEMPLATE\n',
 '        ctok = sign_context(uid, cid)\n'
 '        try:\n'
 '            _tpl = api_request("POST", api_base + "/TablesMaestro19/lista", {"Pesquisa": "form_template_lzss", "Ativo": "1", "Ordem": []})\n'
 '            _rows = _tpl.get("root", []) if isinstance(_tpl, dict) else []\n'
 '            _b64 = ""\n'
 '            for _r in _rows:\n'
 '                if str(_r.get("Campo26", "")) == "form_template_lzss":\n'
 '                    _b64 = str(_r.get("Campo27", "")); break\n'
 '            if not _b64: raise RuntimeError("template do formulario nao encontrado em Nexo_Assets")\n'
 '            content = decode_template(_b64)\n'
 '        except Exception as exc:\n'
 '            return error_page("Nao foi possivel carregar o formulario: " + str(exc))\n',
 'E2 render busca template da Table')

# ---- E3: 2.5c — validar_requisicao chama o Maestro 8657 em vez de IA inline ----
OLD_VR_START = "    def validar_requisicao(novos, cab):\n"
OLD_VR_END = "        return json.loads(texto[i0:i1 + 1])\n"
a = src.index(OLD_VR_START)
b = src.index(OLD_VR_END, a) + len(OLD_VR_END)
old_vr = src[a:b]
assert "deskmanager.ai.prompt" in old_vr and "categoria_negocio" in old_vr
NEW_VR = (
 '    VALIDADOR_URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8657.4o5Wf83lRzhPQ7W1rbeZUXKo2jpcg3vryVsIOsY0bL2iCmJYxaJMlVxnzfF7Ok6R"\n'
 '    def validar_requisicao(novos, cab):\n'
 '        itens = [{"item": p["item"], "quantidade": format(p["qtd"], "f"), "unidade": p["un"], "valor_estimado": format(p["val"], "f")} for p in novos]\n'
 '        try:\n'
 '            resp = requests.post(VALIDADOR_URL, headers={"Content-Type": "application/json"}, json={"acao": "validar", "itens": itens, "cabecalho": cab}, timeout=110)\n'
 '            data = resp.json()\n'
 '        except Exception as e:\n'
 '            raise RuntimeError("servico de validacao indisponivel: " + str(e)[:180])\n'
 '        if not isinstance(data, dict) or not data.get("ok"):\n'
 '            raise RuntimeError((isinstance(data, dict) and data.get("erro")) or "servico de validacao retornou erro")\n'
 '        return data\n'
)
src = src[:a] + NEW_VR + src[b:]

# ---- E4: PARSE_Config sem a linha do template (feito no deploy.mjs, aqui so marca) ----

ast.parse(src)
assert src.startswith("#python,response!")
assert src.rstrip().endswith("response = portal_rc_app(memoria)")
assert "HTML_TEMPLATE" not in src
assert "TablesMaestro19" in src and "form_template_lzss" in src
assert "def decode_template" in src
_vr = src[src.index("def validar_requisicao"):src.index("def process_submit")]
assert "deskmanager.ai.prompt" not in _vr
assert src.count("deskmanager.ai.prompt") == 1  # so mia_chat
open("parse_app.new.py", "w", encoding="utf-8", newline="\n").write(src)

base = open("parse_app.base.py", encoding="utf-8").read()
print("base %d -> new %d (%+d chars)" % (len(base), len(src), len(src) - len(base)))
print("SYNTAX OK")
