"""Valida sintaxe do JS resultante do dry-run da IAG-181 (parte 3) rodando
node --check no bloco <script>...</script> extraido do HTML, igual ao padrao
usado nas sessoes anteriores (IAG-171/IAG-46/IAG-172).
"""
import json, re, subprocess

with open("_iag181_p3_frontend_busca.txt", encoding="utf-8") as f:
    pass  # so para confirmar que o dry-run rodou

# recarrega o fluxo atual + aplica as mesmas transformacoes em memoria p/ gerar o JS final
import importlib.util
spec = importlib.util.spec_from_file_location("p3", "_iag181_p3_frontend_busca.py")
# Nao executamos o modulo (ele faria PUT se --apply); em vez disso, re-simulamos
# lendo o backup mais recente e reaplicando as 3 substituicoes manualmente aqui.

import glob, os
bk_dirs = sorted(glob.glob("backups/IAG-181-P3-8195-*"), key=os.path.getmtime)
bkdir = bk_dirs[-1]
raw = json.load(open(os.path.join(bkdir, "maestro-8195-pre.json"), encoding="utf-8"))
fluxo = json.loads(raw["TMaestro"]["Fluxo"])
blocos = {b["name"]: b for b in fluxo["config"]}
jz = blocos["PARSE_Page_Html"]["jsonata"]

ANCORA_HTML = 'function renderForn(){var h=\'<div class="busca-forn"><label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor com IA</label>'
HTML_BUSCA_CADASTRO = (
    'function renderForn(){'
    'var h=\'<div class="busca-forn">'
    '<label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor cadastrado</label>'
    '<div class="frm3" style="margin-top:4px">'
    '<div><label for="bc_categoria" style="margin:0 0 4px">Categoria</label>'
    '<input id="bc_categoria" type="text" placeholder="Ex. Informática" value="\'+esc(DOS.rfq.categoria||\'\')+\'"></div>'
    '<div><label for="bc_nome" style="margin:0 0 4px">Nome fantasia ou razão social</label>'
    '<input id="bc_nome" type="text" placeholder="Ex. Acme Materiais"></div>'
    '<div><label for="bc_cnpj" style="margin:0 0 4px">CNPJ</label>'
    '<input id="bc_cnpj" type="text" placeholder="00.000.000/0000-00" onblur="consultarCnpjCadastro()" oninput="el(\\\'bc_cnpj_preview\\\').innerHTML=\\\'\\\'"></div>'
    '</div>'
    '<div id="bc_cnpj_preview" class="sub" style="margin-top:2px"></div>'
    '<div class="acao-bar" style="margin-top:4px">'
    '<button class="btn mini" onclick="buscarFornecedorCadastro(this)">Buscar</button>'
    '</div>'
    '</div>'
    '<div class="busca-forn" style="margin-top:14px">'
    '<label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor com IA</label>'
)
jz = jz.replace(ANCORA_HTML, HTML_BUSCA_CADASTRO, 1)

ANCORA_SUG = 'class="sub" style="margin:2px 0 0">\'+esc(s.motivo||\'\')+\'</div></div></div>\';}).join(\'\')+aviso'
NOVO_SUG = (
    'class="sub" style="margin:2px 0 0">\'+esc(s.motivo||\'\')+\'</div>'
    '\'+(s.categoria?\'<div class="sub" style="margin:2px 0 0">Categoria: \'+esc(s.categoria)+\'</div>\':\'\')+'
    '(s.homologado?\'<span class="badge-n" style="margin-left:4px">\'+(s.homologado===\'S\'?\'Homologado\':\'Não homologado\')+\'</span>\':\'\')+'
    '(s.ultimaParticipacao?\'<div class="sub" style="margin:2px 0 0">Última participação: \'+fdate(s.ultimaParticipacao)+\'</div>\':\'\')+\''
    '</div></div>\';}).join(\'\')+aviso'
)
jz = jz.replace(ANCORA_SUG, NOVO_SUG, 1)

ANCORA_FUNCS = "Resultados da busca',d.aviso_geral);}async function convidarSugeridos(btn){"
NOVAS_FUNCS = (
    "Resultados da busca',d.aviso_geral);}"
    "async function buscarFornecedorCadastro(btn){"
    "var categoria=(el('bc_categoria')?el('bc_categoria').value:'').trim();"
    "var nome=(el('bc_nome')?el('bc_nome').value:'').trim();"
    "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();"
    "if(!categoria&&!nome&&!cnpj){toast('Informe ao menos 1 filtro: categoria, nome ou CNPJ.',true);return}"
    "btn.disabled=true;var textoOriginal=btn.textContent;btn.textContent='Buscando\u2026';"
    "var d=await api(W51,{acao:'Buscar Fornecedor Cadastro',categoria:categoria,nome:nome,cnpj:cnpj});"
    "btn.disabled=false;btn.textContent=textoOriginal;"
    "if(d.erro){toast(d.erro,true);return}"
    "var lst=[];try{lst=JSON.parse(d.resultados_json||'[]')}catch(e){}"
    "var mapeado=lst.map(function(x){return {tipo:'homologado',chave_cliente:x.chave,nome:x.nome||x.razaoSocial,"
    "email:x.email,motivo:x.razaoSocial&&x.razaoSocial!==x.nome?('Raz\u00e3o social: '+x.razaoSocial):'',"
    "categoria:x.categoria,homologado:x.homologado,ultimaParticipacao:x.ultimaParticipacao};});"
    "renderSugestoes(mapeado,'Fornecedores cadastrados',mapeado.length?null:'Nenhum fornecedor encontrado com esses filtros.');"
    "}"
    "async function consultarCnpjCadastro(){"
    "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();"
    "var prev=el('bc_cnpj_preview');if(!prev)return;"
    "var digitos=cnpj.replace(/\\D/g,'');"
    "if(digitos.length!==14){prev.innerHTML='';return}"
    "prev.innerHTML='Consultando\u2026';"
    "var d=await api(W51,{acao:'Consultar CNPJ Cadastro',cnpj:cnpj});"
    "if(d.encontrado==='S'){"
    "prev.innerHTML='<span class=\"chip ok mini\">J\u00e1 cadastrado</span> '+esc(d.nome||'')+(d.razaoSocial&&d.razaoSocial!==d.nome?' \u2014 '+esc(d.razaoSocial):'')+(d.email?' \u00b7 '+esc(d.email):'');"
    "if(el('bc_nome')&&!el('bc_nome').value)el('bc_nome').value=d.nome||d.razaoSocial||'';"
    "}else{prev.innerHTML='<span class=\"sub\">CNPJ n\u00e3o encontrado no cadastro \u2014 pode convidar manualmente informando os dados.</span>'}"
    "}"
    "async function convidarSugeridos(btn){"
)
jz = jz.replace(ANCORA_FUNCS, NOVAS_FUNCS, 1)

# extrai o <script>...</script> do HTML final (jz e o HTML completo, com <script> embutido)
m = re.search(r"<script>(.*)</script>", jz, re.S)
assert m, "nao encontrei o bloco <script> no HTML"
js_code = m.group(1)
with open("_iag181_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_code)
print("JS extraido:", len(js_code), "chars")

r = subprocess.run(["node", "--check", "_iag181_js_extraido.js"], capture_output=True, text=True)
print("node --check exit code:", r.returncode)
print("stdout:", r.stdout)
print("stderr:", r.stderr)
