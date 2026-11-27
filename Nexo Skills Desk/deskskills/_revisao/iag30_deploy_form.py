"""IAG-30 (8238 form template): troca o campo centro de custo por um seletor em cascata
(empresa -> unidade -> centro) com busca por codigo/nome, ocultando inativos; sem hierarquia
carregada, mantem o campo de texto atual (compatibilidade). Recompacta o LZSS e grava em
CST_FORM_TEMPLATE_LZSS. Uso: python iag30_deploy_form.py [--apply]
"""
import sys, os, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put
import _lzss

APPLY = "--apply" in sys.argv
CHAVE = "8238"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
const = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
html = _lzss.decode_template(const["value"])
assert _lzss.decode_template(_lzss.compress(html)) == html, "round-trip LZSS falhou (sanity)"
assert "cc_cascade" not in html, "ja aplicado?"

# ---- 1. troca o field do centro de custo: adiciona a cascata + mantem o input como fallback ----
OLD_FIELD = '<div class="field"><label for="centro_custo">Centro de custo</label><input id="centro_custo" name="centro_custo" maxlength="100" value="__USER_COSTCENTER_ATTR__"></div>'
assert html.count(OLD_FIELD) == 1, "campo centro_custo nao encontrado (1x)"
NEW_FIELD = ('<div class="field"><label for="centro_custo">Centro de custo</label>'
    '<div id="cc_cascade" style="display:none;gap:8px;flex-wrap:wrap">'
    '<select id="cc_empresa" aria-label="Empresa" onchange="ccEmpresa()" style="flex:1 1 140px"></select>'
    '<select id="cc_unidade" aria-label="Unidade" onchange="ccUnidade()" style="flex:1 1 140px"></select>'
    '<input id="cc_busca" type="text" placeholder="Buscar por código ou nome" oninput="ccFiltro()" style="flex:1 1 160px">'
    '<select id="cc_centro" aria-label="Centro de custo" onchange="ccCentro()" style="flex:1 1 180px"></select></div>'
    '<input id="centro_custo" name="centro_custo" maxlength="100" value="__USER_COSTCENTER_ATTR__"></div>')
html = html.replace(OLD_FIELD, NEW_FIELD, 1)

# ---- 2. JS: carrega os centros e monta a cascata; sem hierarquia -> mantem o texto ----
JS = ('let CC_ALL=[];async function carregarCentrosCusto(){try{const d=await post({case:"listar_centros_custo",context_token:CONTEXT_TOKEN});'
    'if(!d||!d.ok||!d.tem_hierarquia||!(d.centros&&d.centros.length))return;CC_ALL=d.centros;'
    'const casc=$("#cc_cascade"),txt=$("#centro_custo");if(!casc||!txt)return;'
    'casc.style.display="flex";txt.type="hidden";'
    'const emp=$("#cc_empresa");const empresas=Array.from(new Set(CC_ALL.map(c=>c.empresa||"(sem empresa)"))).sort();'
    'emp.innerHTML=\'<option value="">Empresa…</option>\'+empresas.map(e=>\'<option>\'+ccEsc(e)+\'</option>\').join("");'
    'if(empresas.length===1){emp.value=empresas[0];ccEmpresa()}}catch(e){}}'
    'function ccEsc(s){const d=document.createElement("div");d.textContent=s==null?"":s;return d.innerHTML}'
    'function ccUnidadesDe(e){return Array.from(new Set(CC_ALL.filter(c=>(c.empresa||"(sem empresa)")===e).map(c=>c.unidade||"(sem unidade)"))).sort()}'
    'function ccEmpresa(){const e=$("#cc_empresa").value;const un=$("#cc_unidade");const us=e?ccUnidadesDe(e):[];'
    'un.innerHTML=\'<option value="">Unidade…</option>\'+us.map(u=>\'<option>\'+ccEsc(u)+\'</option>\').join("");'
    'if(us.length===1){un.value=us[0]}ccUnidade()}'
    'function ccListaFiltrada(){const e=$("#cc_empresa").value,u=$("#cc_unidade").value,q=($("#cc_busca").value||"").toLowerCase();'
    'return CC_ALL.filter(c=>(!e||(c.empresa||"(sem empresa)")===e)&&(!u||(c.unidade||"(sem unidade)")===u)&&(!q||((c.codigo||"")+" "+(c.descricao||"")).toLowerCase().indexOf(q)>-1))}'
    'function ccUnidade(){ccFiltro()}'
    'function ccFiltro(){const sel=$("#cc_centro");const l=ccListaFiltrada();'
    'sel.innerHTML=\'<option value="">Centro de custo…</option>\'+l.map(c=>\'<option value="\'+ccEsc(c.codigo)+\'">\'+ccEsc(c.codigo)+" — "+ccEsc(c.descricao)+\'</option>\').join("");'
    'if(l.length===1){sel.value=l[0].codigo;ccCentro()}}'
    'function ccCentro(){const v=$("#cc_centro").value;if(v)$("#centro_custo").value=v}'
    'carregarCentrosCusto();')
ANC = "applyMasks();let APROVADORES=[]"
assert html.count(ANC) == 1, "ancora applyMasks nao unica"
html = html.replace(ANC, "applyMasks();" + JS + "let APROVADORES=[]", 1)

# ---- 3. recompacta e valida round-trip ----
novo_b64 = _lzss.compress(html)
assert _lzss.decode_template(novo_b64) == html, "round-trip pos-patch falhou"
const["value"] = novo_b64
# salva copia local do template novo
open(os.path.join(os.path.dirname(__file__), "live", "8238_form_template_new.html"), "w", encoding="utf-8").write(html)
cst_dif = [c["key"] for c in fluxo["constants"] if c != next(o for o in orig["constants"] if o["key"] == c["key"])]
print("template %d chars | b64 %d -> %d | consts alteradas: %s" % (len(html), len(next(o for o in orig["constants"] if o["key"] == "CST_FORM_TEMPLATE_LZSS")["value"]), len(novo_b64), cst_dif))
assert cst_dif == ["CST_FORM_TEMPLATE_LZSS"], cst_dif

if not APPLY:
    print("DRY-RUN")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-30-8238-FORM")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
c2 = next(c for c in f2["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
assert "cc_cascade" in _lzss.decode_template(c2["value"]), "template novo nao gravou"
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
