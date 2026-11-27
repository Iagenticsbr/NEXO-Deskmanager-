"""Aprovacao do gestor (flag liga/desliga do master) + 'Sugerir aprovador' (lista suspensa) no 8238.
Flag: Table 21, evento acao='ConfigNexo', chave 'CFG:aprovacao_gestor', JSON {"ativo":"S|N"} (Table 28 esta travada p/ escrita).
Aprovadores: usuarios com perfil 'gestor' ativos (alias||nome) em Table 21 PerfilAcesso."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _lzss import compress, decode_template
from dm_deploy import pull, backup, put

OLD_LOAD = '''        try:
            data2 = api_request("POST", "https://api.desk.ms/TablesMaestro28", {"Chave": 1365})
            cfg_toggle = data2.get("TTableMaestro", {}) if isinstance(data2, dict) else {}
            row = dict(row)
            row["Campo58"] = cfg_toggle.get("Campo31", "N")
        except Exception:
            pass
        return row
'''
NEW_LOAD = '''        try:
            r21 = api_request("POST", "https://api.desk.ms/TablesMaestro21/lista", {"Pesquisa": "CFG:aprovacao_gestor", "Ativo": "1"})
            ev21 = [x for x in ((r21 or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:aprovacao_gestor"]
            ev21.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
            row = dict(row)
            row["Campo58"] = str(json.loads(ev21[-1].get("Campo31") or "{}").get("ativo", "N")).upper() if ev21 else "N"
        except Exception:
            pass
        return row
    def aprovadores_nexo(cfg):
        nomes = []
        try:
            r = api_request("POST", "https://api.desk.ms/TablesMaestro21/lista", {"Pesquisa": "PERFIL:", "Ativo": "1"})
            linhas = [x for x in ((r or {}).get("root") or []) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")).startswith("PERFIL:")]
            linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
            por = {}
            for x in linhas:
                try:
                    por[str(x.get("Campo26", ""))] = json.loads(x.get("Campo31") or "{}")
                except Exception:
                    por[str(x.get("Campo26", ""))] = {}
            for k, dd in por.items():
                if str(dd.get("ativo", "S")).upper() != "N" and "gestor" in (dd.get("perfis") or []):
                    n = str(dd.get("alias") or dd.get("nome") or k[7:]).strip()
                    if n and n not in nomes:
                        nomes.append(n)
        except Exception:
            pass
        return nomes
'''
OLD_LIST = '''            lista = json.loads(cfg.get("Campo32") or "[]")
            nomes = [str(a.get("nome", "")).strip() for a in lista if isinstance(a, dict) and a.get("nome")]
            obrigatorio = str(cfg.get("Campo58") or "").strip().upper() in ("S", "ON", "1", "SIM")
            return {"ok": True, "aprovadores": nomes, "obrigatorio": obrigatorio}'''
NEW_LIST = '''            nomes = aprovadores_nexo(cfg)
            ativo = str(cfg.get("Campo58") or "").strip().upper() in ("S", "ON", "1", "SIM")
            return {"ok": True, "aprovadores": nomes, "obrigatorio": bool(ativo and nomes), "ativo": ativo}'''
OLD_VAL1 = '''            aprov_informado = clean(payload.get("aprovador"), 160)
            if aprovador_obrigatorio:'''
NEW_VAL1 = '''            aprov_informado = clean(payload.get("aprovador"), 160)
            _nomes_ap = aprovadores_nexo(cfg_alcada_check) if aprovador_obrigatorio else []
            if aprovador_obrigatorio and not _nomes_ap:
                aprovador_obrigatorio = False
            if aprovador_obrigatorio:'''
OLD_VAL2 = '''                try:
                    lista_aprovadores = json.loads(cfg_alcada_check.get("Campo32") or "[]")
                except Exception:
                    lista_aprovadores = []
                nomes_validos = {str(a.get("nome", "")).strip().lower() for a in lista_aprovadores if isinstance(a, dict) and a.get("nome")}
'''
NEW_VAL2 = '''                nomes_validos = {str(n).strip().lower() for n in _nomes_ap}
'''

OLD_FIELD = '<div class="non-supplier field"><label for="aprovador" id="lbl_aprovador">Aprovador indicado</label><input id="aprovador" name="aprovador" maxlength="160" list="lista_aprovadores" autocomplete="off" placeholder="Digite para buscar..."><datalist id="lista_aprovadores"></datalist><small id="hint_aprovador" style="display:none">Selecione um nome da lista de aprovadores.</small></div>'
NEW_FIELD = '<div class="non-supplier field" id="fld_aprovador" hidden><label for="aprovador" id="lbl_aprovador">Sugerir aprovador</label><select id="aprovador" name="aprovador" disabled><option value="">Selecione o aprovador\u2026</option></select><small id="hint_aprovador">O gestor escolhido aprova esta requisi\u00e7\u00e3o antes da compra.</small></div>'
OLD_JS_A = 'let APROVADORES=[],APROVADOR_OBRIGATORIO=false;async function carregarAprovadores(){'
OLD_JS_B = 'carregarAprovadores();'
NEW_JS = ('let APROVADORES=[],APROVADOR_OBRIGATORIO=false;async function carregarAprovadores(){try{const d=await post({case:"listar_aprovadores"});if(!d.ok)return;'
          'APROVADORES=d.aprovadores||[];APROVADOR_OBRIGATORIO=!!d.obrigatorio;const sel=$("#aprovador"),box=$("#fld_aprovador");if(!sel||!box)return;'
          'sel.innerHTML=\'<option value="">Selecione o aprovador\u2026</option>\'+APROVADORES.map(n=>`<option value="${esc(n)}">${esc(n)}</option>`).join("");'
          'box.hidden=!APROVADOR_OBRIGATORIO;sel.required=APROVADOR_OBRIGATORIO;sel.disabled=!APROVADOR_OBRIGATORIO;$("#lbl_aprovador").classList.toggle("req",APROVADOR_OBRIGATORIO)}catch(e){}}carregarAprovadores();')


def patch_template(html):
    assert html.count(OLD_FIELD) == 1, "campo aprovador"
    html = html.replace(OLD_FIELD, NEW_FIELD)
    a = html.index(OLD_JS_A)
    b = html.index(OLD_JS_B, a) + len(OLD_JS_B)
    html = html[:a] + NEW_JS + html[b:]
    assert html.count("#fld_aprovador[hidden]") == 0
    html = html.replace("</style>", "#fld_aprovador[hidden]{display:none!important}</style>", 1)
    return html


def main(apply):
    d, fluxo, token = pull("8238")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    pa = by["PARSE_App"]["jsonata"]
    for old, new in ((OLD_LOAD, NEW_LOAD), (OLD_LIST, NEW_LIST), (OLD_VAL1, NEW_VAL1), (OLD_VAL2, NEW_VAL2)):
        assert pa.count(old) == 1, old[:60]
        pa = pa.replace(old, new)
    compile(pa.split("\n", 1)[1] if pa.startswith("#python") else pa, "PARSE_App", "exec")
    by["PARSE_App"]["jsonata"] = pa
    const = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
    html = decode_template(const["value"])
    html2 = patch_template(html)
    from dm_deploy import node_check
    node_check(html2, "form8238")
    nb = compress(html2)
    assert decode_template(nb) == html2
    const["value"] = nb
    open("live/8238_form_template_new.html", "w", encoding="utf-8").write(html2)
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    print("blocos alterados:", difs, "| template", len(html), "->", len(html2))
    if not apply:
        return
    bk = backup("8238", d, "REV-APROV")
    n = put("8238", fluxo, token)
    d2, f2, _ = pull("8238", token)
    assert "aprovadores_nexo" in next(b for b in f2["config"] if b["name"] == "PARSE_App")["jsonata"]
    assert decode_template(next(c for c in f2["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")["value"]) == html2
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
