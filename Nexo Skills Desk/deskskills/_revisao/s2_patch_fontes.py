# -*- coding: utf-8 -*-
"""S2: aplica (uma vez) o suporte nos FONTES locais do Manager e ajusta os scripts de deploy antigos (r20/r24/r28)
para montarem o agente pelo s2_build (codigo comum + URL do suporte). Copia de cada arquivo em backups/*.pre_s2."""
import os, shutil
import s2_build as sb
AQUI = os.path.dirname(os.path.abspath(__file__))


def mexe(nome, f):
    p = os.path.join(AQUI, nome); s = open(p, encoding="utf-8").read(); n = f(s)
    if n == s:
        print("%s: ja aplicado" % nome); return
    bk = os.path.join(AQUI, "backups", nome + ".pre_s2")
    if not os.path.exists(bk):
        shutil.copy(p, bk)
    open(p, "w", encoding="utf-8").write(n); print("%s: %d -> %d" % (nome, len(s), len(n)))


def troca(a, n):
    def f(s):
        if n in s:
            return s
        assert s.count(a) == 1, "ancora nao unica: %r" % a[:70]
        return s.replace(a, n, 1)
    return f


mexe("r20_migrador_page.html", lambda s: s if 'id="aba_tkt"' in s else sb.pagina_manager(s, "__SUP_URL__"))
mexe("r20_migrador_backend.py", sb.backend_manager)
SUPURL = 'json.load(open(os.path.join(AQUI, "r20_inv", "suporte_deploy.json"), encoding="utf-8")).get("sup_url", "")'
mexe("r20_deploy_migrador.py", troca('tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", PREFIXO))',
                                     'tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", PREFIXO).replace("__SUP_URL__", ' + SUPURL + '))'))
mexe("r28_deploy.py", troca('tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", prefixo_vivo))',
                            'tpl = js_ascii(page.replace("__SELF_URL__", url).replace("__PREFIXO_ORIGEM__", prefixo_vivo).replace("__SUP_URL__", json.load(open(os.path.join(INV, "suporte_deploy.json"), encoding="utf-8")).get("sup_url", "")))'))
mexe("r28_deploy.py", troca('''    code = ler("r24_agente_backend.py").replace("__AGENTE_SEGREDO__", segredo).replace("__PREFIXO__", prefixo)
    compile(code.split("\\n", 1)[1], "agente", "exec")''',
                            '''    import s2_build  # S2: agente v1.3 = codigo comum do Auto Fix + URL do suporte + chave do NEXO
    st2 = s2_build.estado()
    code = s2_build.agente(prefixo, segredo, st2.get("sup_url", ""), (st2.get("nexo") or {}).get(prefixo, "0"))
    compile(code.split("\\n", 1)[1], "agente", "exec")'''))
mexe("r24_deploy_agente.py", troca('code = src.replace("__AGENTE_SEGREDO__", e["segredo"]).replace("__PREFIXO__", A.prefixo)',
                                   'import s2_build; _s2 = s2_build.estado(); code = s2_build.agente(A.prefixo, e["segredo"], _s2.get("sup_url", ""), (_s2.get("nexo") or {}).get(A.prefixo, "0"))'))
