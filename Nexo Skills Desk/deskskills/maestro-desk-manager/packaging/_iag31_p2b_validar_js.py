"""Valida sintaxe JS do HTML gerado pelo dry-run da IAG-31 parte 2, extraindo
e checando com node --check (mesmo padrao das outras sessoes)."""
import re, subprocess, glob, os, json
from _lzss import decode_template

bk_dirs = sorted(glob.glob("backups/IAG-31-P2-8238-*"), key=os.path.getmtime)
bkdir = bk_dirs[-1]
d = json.load(open(os.path.join(bkdir, "maestro-8238-pre.json"), encoding="utf-8"))
fluxo = json.loads(d["TMaestro"]["Fluxo"])
consts = {c["key"]: c.get("value", "") for c in fluxo.get("constants", [])}
html_vivo = decode_template(consts.get("CST_FORM_TEMPLATE_LZSS", ""))

ANCORA_CAMPO = '<div class="non-supplier field"><label for="aprovador">Aprovador indicado</label><input id="aprovador" name="aprovador" maxlength="160"></div>'
NOVO_CAMPO = (
    '<div class="non-supplier field"><label for="aprovador" id="lbl_aprovador">Aprovador indicado</label>'
    '<input id="aprovador" name="aprovador" maxlength="160" list="lista_aprovadores" autocomplete="off" placeholder="Digite para buscar...">'
    '<datalist id="lista_aprovadores"></datalist>'
    '<small id="hint_aprovador" style="display:none">Selecione um nome da lista de aprovadores.</small></div>'
)
html2 = html_vivo.replace(ANCORA_CAMPO, NOVO_CAMPO, 1)

ANCORA_APPLYMASKS = 'function applyMasks(){wireMasks(document);const today=new Date();today.setMinutes(today.getMinutes()-today.getTimezoneOffset());$("#data_necessidade").min=today.toISOString().slice(0,10)}applyMasks();'
NOVO_APPLYMASKS = (
    ANCORA_APPLYMASKS +
    'let APROVADORES=[],APROVADOR_OBRIGATORIO=false;'
    'async function carregarAprovadores(){try{const d=await post({case:"listar_aprovadores"});if(!d.ok)return;'
    'APROVADORES=d.aprovadores||[];APROVADOR_OBRIGATORIO=!!d.obrigatorio;'
    'const dl=$("#lista_aprovadores");dl.innerHTML=APROVADORES.map(n=>`<option value="${esc(n)}"></option>`).join("");'
    'const inp=$("#aprovador");inp.required=APROVADOR_OBRIGATORIO;$("#lbl_aprovador").classList.toggle("req",APROVADOR_OBRIGATORIO);'
    'if($("#hint_aprovador"))$("#hint_aprovador").style.display=APROVADOR_OBRIGATORIO?"block":"none";'
    '}catch(e){}}'
    'carregarAprovadores();'
)
html3 = html2.replace(ANCORA_APPLYMASKS, NOVO_APPLYMASKS, 1)

ANCORA_SUBMIT = 'if(!supplier&&itensSemCadastroPendente()>0){message("err","Selecione um item do catálogo para cada linha, ou marque \\"Compra sem cadastro\\" se o item não estiver cadastrado.");return}'
NOVO_SUBMIT = (
    ANCORA_SUBMIT +
    'if(!supplier&&APROVADOR_OBRIGATORIO){const apv=($("#aprovador").value||"").trim();'
    'if(!apv){message("err","Informe o aprovador indicado.");return}'
    'if(!APROVADORES.some(n=>n.toLowerCase()===apv.toLowerCase())){message("err","Selecione um aprovador valido da lista.");return}'
    'const nomeSolic=($("input[value=\\"__USER_NAME_ATTR__\\"]").value||"").trim().toLowerCase();'
    'if(apv.toLowerCase()===nomeSolic){message("err","Voce nao pode se indicar como aprovador.");return}'
    '}'
)
html4 = html3.replace(ANCORA_SUBMIT, NOVO_SUBMIT, 1)

m = re.search(r"<script>(.*)</script>", html4, re.S)
js_code = m.group(1)
with open("_iag31_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_code)
print("JS extraido:", len(js_code), "chars")
r = subprocess.run(["node", "--check", "_iag31_js_extraido.js"], capture_output=True, text=True)
print("node --check exit code:", r.returncode)
print("stderr:", r.stderr[:500])
