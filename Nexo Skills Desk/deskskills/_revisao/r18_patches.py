# -*- coding: utf-8 -*-
"""R18 - descricao obrigatoria do fornecedor + buscas. Patches de 8784 (blocos + tela), 8195 (tela), 8238 (PARSE_App + formulario)."""
import re
import c1_home_backend as c1

# ============================================================== 8784
DESC_HELP = ''' def desc_de(obs):
  m = re.search(r"(?is)descri[c\u00e7][a\u00e3]o(?:\\s+do\\s+que\\s+(?:faz|fornece))?\\s*:\\s*(.+?)(?:\\n\\s*\\n|\\n\\s*(?:categoria|justificativa|observa[c\\u00e7][o\\u00f5]es)\\s*:|\\Z)", str(obs or ""))
  return " ".join(m.group(1).split()) if m else ""
 def desc_ok(d):
  d = " ".join(str(d or "").split())
  return len(d) >= 15 and len(d.split()) >= 3
'''.replace("\\u00e7", "\u00e7").replace("\\u00e3", "\u00e3").replace("\\u00f5", "\u00f5")


def patch_listar(code):
    a = " def ler_cfg():"
    assert code.count(a) == 1
    code = code.replace(a, DESC_HELP + a, 1)
    b = '"cnpj": c.get("Cnpj", ""), "categoria": cat_de(c.get("Observacoes"))})'
    assert code.count(b) == 1
    code = code.replace(b, '"cnpj": c.get("Cnpj", ""), "categoria": cat_de(c.get("Observacoes")), "descricao": desc_de(c.get("Observacoes"))})', 1)
    return code


def patch_importar(code):
    a = " def ler_cfg():"
    assert code.count(a) == 1
    code = code.replace(a, DESC_HELP + a, 1)
    # fornecedores(): guarda obs e descricao
    b = '"cnpj": c.get("Cnpj", ""), "categoria": cat_de(c.get("Observacoes"))})'
    assert code.count(b) == 1
    code = code.replace(b, '"cnpj": c.get("Cnpj", ""), "categoria": cat_de(c.get("Observacoes")), "descricao": desc_de(c.get("Observacoes")), "obs": c.get("Observacoes", "")})', 1)
    b = 'out = {"ok": "N", "erro": "", "criados": 0, "existentes": 0, "invalidos_json": "[]"}'
    assert code.count(b) == 1
    code = code.replace(b, 'out = {"ok": "N", "erro": "", "criados": 0, "existentes": 0, "atualizados": 0, "invalidos_json": "[]"}', 1)
    b = ('  por_cnpj = set(dig(x["cnpj"]) for x in ex if dig(x["cnpj"]))\n'
         '  por_mail = set(str(x["email"]).strip().lower() for x in ex if x["email"])\n'
         '  por_nome = set(str(x["nome"]).strip().lower() for x in ex)\n')
    assert code.count(b) == 1
    code = code.replace(b, ('  por_cnpj = dict((dig(x["cnpj"]), x) for x in ex if dig(x["cnpj"]))\n'
                            '  por_mail = dict((str(x["email"]).strip().lower(), x) for x in ex if x["email"])\n'
                            '  por_nome = dict((str(x["nome"]).strip().lower(), x) for x in ex)\n'), 1)
    b = ('   if (cnpj and cnpj in por_cnpj) or (email and email.lower() in por_mail) or nome.lower() in por_nome:\n'
         '    out["existentes"] += 1\n'
         '    continue\n')
    assert code.count(b) == 1
    novo = ('   desc = " ".join(str(ln.get("descricao", "")).split())[:600]\n'
            '   if not desc_ok(desc):\n'
            '    inval.append({"linha": ln.get("n", i + 1), "motivo": "Descricao obrigatoria: informe o que o fornecedor faz e fornece (minimo 15 caracteres e 3 palavras)"})\n'
            '    continue\n'
            '   ex_f = (por_cnpj.get(cnpj) if cnpj else None) or (por_mail.get(email.lower()) if email else None) or por_nome.get(nome.lower())\n'
            '   if ex_f is not None:\n'
            '    if not ex_f.get("descricao") and ex_f.get("chave"):\n'
            '     base_obs = str(ex_f.get("obs") or "").strip()\n'
            '     novo_obs = (base_obs + "\\n" if base_obs else "") + "Descricao: " + desc\n'
            '     if cat and not re.search(r"(?im)^\\s*categoria\\s*:", novo_obs):\n'
            '      novo_obs = "Categoria: " + cat + "\\n" + novo_obs\n'
            '     rr2 = requests.put(CLI, headers=H, json={"TCliente": {"Chave": ex_f["chave"], "Observacoes": novo_obs}}, timeout=30)\n'
            '     if rr2.status_code == 200 and "erro" not in rr2.text[:40].lower():\n'
            '      out["atualizados"] += 1\n'
            '      ex_f["descricao"] = desc\n'
            '      ex_f["obs"] = novo_obs\n'
            '     else:\n'
            '      inval.append({"linha": ln.get("n", i + 1), "motivo": "Falha ao atualizar a descricao: " + rr2.text[:60]})\n'
            '    else:\n'
            '     out["existentes"] += 1\n'
            '    continue\n')
    code = code.replace(b, novo, 1)
    b = '   if cat:\n    tc["Observacoes"] = "Categoria: " + cat\n'
    assert code.count(b) == 1
    code = code.replace(b, '   tc["Observacoes"] = ("Categoria: " + cat + "\\n" if cat else "") + "Descricao: " + desc\n', 1)
    b = ('    if cnpj:\n     por_cnpj.add(cnpj)\n'
         '    if email:\n     por_mail.add(email.lower())\n'
         '    por_nome.add(nome.lower())\n')
    assert code.count(b) == 1
    code = code.replace(b, ('    novo_e = {"chave": "", "nome": nome, "email": email, "cnpj": mask, "categoria": cat, "descricao": desc, "obs": tc["Observacoes"]}\n'
                            '    if cnpj:\n     por_cnpj[cnpj] = novo_e\n'
                            '    if email:\n     por_mail[email.lower()] = novo_e\n'
                            '    por_nome[nome.lower()] = novo_e\n'), 1)
    return code


ATUALIZAR_BODY = r'''
 out = {"ok": "N", "erro": "", "descricao": ""}
 try:
  ch = str(b.get("chave") or "").strip()
  desc = " ".join(str(b.get("descricao") or "").split())[:600]
  if not ch.isdigit():
   out["erro"] = "Fornecedor invalido."
   return out
  if len(desc) < 15 or len(desc.split()) < 3:
   out["erro"] = "Descricao obrigatoria: informe o que o fornecedor faz e fornece (minimo 15 caracteres e 3 palavras)."
   return out
  CLI = "https://api.desk.ms/Clientes"
  det = requests.post(CLI, headers=H, json={"Chave": ch}, timeout=40).json().get("TCliente") or {}
  if not det or str(det.get("Fornecedor", "")).upper() not in ("S", "ON", "1"):
   out["erro"] = "Fornecedor nao encontrado."
   return out
  obs = str(det.get("Observacoes") or "")
  obs2 = _re.sub(r"(?is)(^|\n)\s*descri[c\u00e7][a\u00e3]o(?:\s+do\s+que\s+(?:faz|fornece))?\s*:.*?(?=\n\s*\n|\n\s*(?:categoria|justificativa|observa[c\u00e7][o\u00f5]es)\s*:|\Z)", "", obs).strip()
  novo = (obs2 + "\n" if obs2 else "") + "Descricao: " + desc
  rr = requests.put(CLI, headers=H, json={"TCliente": {"Chave": ch, "Observacoes": novo}}, timeout=40)
  if rr.status_code != 200 or "erro" in rr.text[:40].lower():
   out["erro"] = "Falha ao gravar: " + rr.text[:80]
   return out
  chk = requests.post(CLI, headers=H, json={"Chave": ch}, timeout=40).json().get("TCliente") or {}
  if ("Descricao: " + desc) not in str(chk.get("Observacoes") or ""):
   out["erro"] = "A gravacao nao foi confirmada."
   return out
  out["descricao"] = desc
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
'''
ATUALIZAR = c1._blk("master", ATUALIZAR_BODY.replace("\\u00e7", "\u00e7").replace("\\u00e3", "\u00e3").replace("\\u00f5", "\u00f5"))

# ---------------------------------------------------------------- tela do 8784 (aba Base de fornecedores)
PAGINA_FORN_JS = r'''function descOk(d){d=String(d||'').replace(/\s+/g,' ').trim();return d.length>=15&&d.split(' ').length>=3}
function renderFornecedores(){var q=((el('fo_busca')||{}).value||'').toLowerCase();var so=!!(el('fo_semdesc')&&el('fo_semdesc').checked);
var semTot=FORN.filter(function(f){return !f.descricao}).length;
var l=FORN.filter(function(f){return (!so||!f.descricao)&&(!q||(f.nome+' '+f.cnpj+' '+f.categoria+' '+f.email+' '+(f.descricao||'')).toLowerCase().indexOf(q)>-1)});
var cab=semTot?'<div class="box-err" style="margin:8px 0"><b>'+semTot+' de '+FORN.length+'</b> fornecedor(es) estão <b>sem descrição</b> do que fazem e fornecem. A busca e a IA dependem dessa descrição: use <b>Descrever</b> na linha ou reenvie a planilha com a coluna <b>descricao</b> (ela completa só os que faltam).</div>':'';
var mostra=l.slice(0,200);
el('lista_fornecedores').innerHTML=cab+(l.length?'<table class="fo-tb"><thead><tr><th>Fornecedor</th><th>CNPJ</th><th>E-mail</th><th>Categoria</th><th>O que fornece</th><th></th></tr></thead><tbody>'+mostra.map(function(f){return '<tr><td><b>'+esc(f.nome)+'</b></td><td>'+esc(f.cnpj||'—')+'</td><td>'+esc(f.email||'—')+'</td><td>'+(f.categoria?'<span class="chip blue">'+esc(f.categoria)+'</span>':'—')+'</td><td>'+(f.descricao?esc(f.descricao):'<span class="chip" style="background:#FEF6E7;color:#B9770E">Sem descrição</span>')+'</td><td><button class="btn ghost mini" type="button" onclick="editarDescricao(\''+esc(f.chave)+'\')">'+(f.descricao?'Editar':'Descrever')+'</button></td></tr>'}).join('')+'</tbody></table><p class="sub" style="margin-top:8px">'+l.length+' fornecedor(es)'+(l.length>mostra.length?' — mostrando os '+mostra.length+' primeiros; refine a busca':'')+'</p>':'<div class="empty">Nenhum fornecedor encontrado.</div>')}
async function editarDescricao(ch){var f=FORN.filter(function(x){return String(x.chave)===String(ch)})[0];if(!f)return;var d=window.prompt('O que '+f.nome+' faz e fornece? (mínimo de 15 caracteres e 3 palavras)',f.descricao||'');if(d===null)return;if(!descOk(d)){toast('Descrição obrigatória: informe o que o fornecedor faz e fornece (mínimo de 15 caracteres e 3 palavras).',true);return}var r=await api({acao:'AtualizarDescricaoFornecedor',chave:ch,descricao:d});if(r.ok!=='S'){toast(r.erro||'Falha ao salvar a descrição.',true);return}toast('Descrição salva.');carregarFornecedores()}
'''

PAGINA_FORN_CSV_JS = r'''function lerCSV(inp){var f=inp.files&&inp.files[0];if(!f)return;var rd=new FileReader();rd.onload=function(){var rows=parseCSV(String(rd.result||''));inp.value='';if(!rows.length){toast('Arquivo vazio.',true);return}
var nz=function(x){return String(x||'').trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')};
var h=rows[0].map(nz);var tem=h.indexOf('nome')>-1||h.indexOf('fornecedor')>-1;var ix={nome:0,cnpj:1,email:2,categoria:3,descricao:4};
if(tem){['nome','cnpj','email','categoria'].forEach(function(k){var j=h.indexOf(k);if(k==='nome'&&j<0)j=h.indexOf('fornecedor');if(j>-1)ix[k]=j});var jd=-1;h.forEach(function(x,i){if(jd<0&&x.indexOf('descricao')===0||(jd<0&&(x==='o que fornece'||x==='o que faz e fornece')))jd=i});ix.descricao=jd;rows=rows.slice(1)}
if(tem&&ix.descricao<0){FO_LINHAS=[];el('fo_preview').innerHTML='<div class="box-err"><b>A planilha não tem a coluna "descricao".</b> Ela é obrigatória: descreva, para cada fornecedor, o que ele faz e fornece (a IA usa isso para sugerir fornecedores). Use <b>Baixar modelo</b> para ver o formato (nome; cnpj; email; categoria; descricao).</div>';return}
FO_LINHAS=rows.map(function(r,i){return {n:i+(tem?2:1),nome:(r[ix.nome]||'').trim(),cnpj:(r[ix.cnpj]||'').trim(),email:(r[ix.email]||'').trim(),categoria:(r[ix.categoria]||'').trim(),descricao:(ix.descricao>-1?(r[ix.descricao]||''):'').replace(/\s+/g,' ').trim()}}).filter(function(x){return x.nome||x.cnpj||x.email||x.descricao});
if(!FO_LINHAS.length){el('fo_preview').innerHTML='<div class="box-err">Nenhuma linha válida encontrada. Use as colunas nome; cnpj; email; categoria; descricao.</div>';return}
var ruins=FO_LINHAS.filter(function(x){return !descOk(x.descricao)});
if(ruins.length){el('fo_preview').innerHTML='<div class="box-err"><b>Importação bloqueada:</b> '+ruins.length+' de '+FO_LINHAS.length+' linha(s) sem descrição válida do que o fornecedor faz e fornece (mínimo de 15 caracteres e 3 palavras). Corrija a planilha e envie de novo.<ul style="margin:8px 0 0 18px">'+ruins.slice(0,10).map(function(x){return '<li>Linha '+esc(x.n)+(x.nome?' ('+esc(x.nome)+')':'')+'</li>'}).join('')+(ruins.length>10?'<li>… e mais '+(ruins.length-10)+'</li>':'')+'</ul><button class="btn ghost mini" type="button" style="margin-top:8px" onclick="FO_LINHAS=[];el(\'fo_preview\').innerHTML=\'\'">Fechar</button></div>';FO_LINHAS=[];return}
el('fo_preview').innerHTML='<div class="box-ok">'+FO_LINHAS.length+' linha(s) lidas de <b>'+esc(f.name)+'</b>, todas com descrição. <button class="btn mini" type="button" onclick="importarFornecedores()" style="margin-left:8px">Confirmar importação</button> <button class="btn ghost mini" type="button" onclick="FO_LINHAS=[];el(\'fo_preview\').innerHTML=\'\'">Cancelar</button></div>'};rd.readAsText(f,'utf-8')}
async function importarFornecedores(){var lote=FO_LINHAS.slice(),tot={c:0,e:0,a:0,inv:[]};var box=el('fo_preview');
for(var i=0;i<lote.length;i+=40){box.innerHTML='<div class="box-ok">Importando '+Math.min(i+40,lote.length)+' de '+lote.length+'…</div>';var r=await api({acao:'ImportarFornecedores',linhas:lote.slice(i,i+40)});
if(r.ok!=='S'){box.innerHTML='<div class="box-err">Falha: '+esc(r.erro||'')+'</div>';return}tot.c+=Number(r.criados||0);tot.e+=Number(r.existentes||0);tot.a+=Number(r.atualizados||0);try{tot.inv=tot.inv.concat(JSON.parse(r.invalidos_json||'[]'))}catch(e){}}
FO_LINHAS=[];box.innerHTML='<div class="box-ok"><b>'+tot.c+'</b> criado(s), <b>'+tot.a+'</b> com descrição completada, <b>'+tot.e+'</b> já existia(m), <b>'+tot.inv.length+'</b> com problema.'+(tot.inv.length?'<ul style="margin:8px 0 0 18px">'+tot.inv.slice(0,10).map(function(x){return '<li>Linha '+esc(x.linha)+': '+esc(x.motivo)+'</li>'}).join('')+'</ul>':'')+'</div>';carregarFornecedores()}
function modeloCSV(){var blob=new Blob(['\uFEFFnome;cnpj;email;categoria;descricao\nExemplo Ltda;12.345.678/0001-90;contato@exemplo.com.br;TI e Tecnologia;Revende notebooks, desktops e periféricos de informática para empresas\n'],{type:'text/csv;charset=utf-8'});var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='modelo-fornecedores.csv';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500)}
'''


def patch_pagina_8784(h):
    # 1) renderFornecedores (substitui a funcao antiga inteira)
    i0 = h.index("function renderFornecedores(){")
    i1 = h.index("function parseCSV(txt){")
    h = h[:i0] + PAGINA_FORN_JS + h[i1:]
    # 2) lerCSV + importarFornecedores + modeloCSV (do lerCSV ate antes de 'var MQ=[];')
    j0 = h.index("function lerCSV(inp){")
    j1 = h.index("\nvar MQ=[];")
    h = h[:j0] + PAGINA_FORN_CSV_JS + h[j1:]
    # 3) texto da aba + filtro "so sem descricao"
    a = 'Suba uma planilha CSV com as colunas <b>nome; cnpj; email; categoria</b> — duplicados (CNPJ, e-mail ou nome) são ignorados.'
    assert h.count(a) == 1, "texto da aba nao encontrado"
    h = h.replace(a, 'Suba uma planilha CSV com as colunas <b>nome; cnpj; email; categoria; descricao</b>. A <b>descricao</b> (o que o fornecedor faz e fornece) é <b>obrigatória</b>: é com ela que a IA e a busca encontram o fornecedor certo. Duplicados (CNPJ, e-mail ou nome) não são recriados — mas, se o cadastro existente estiver sem descrição, ela é completada.', 1)
    b = '<button class="btn sec mini" type="button" onclick="el(\'fo_arquivo\').click()">Importar planilha (CSV)</button>'
    assert h.count(b) == 1, "botao importar nao encontrado"
    h = h.replace(b, '<label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--mut)"><input type="checkbox" id="fo_semdesc" onchange="renderFornecedores()"> só sem descrição</label>' + b, 1)
    h.encode("cp1252")
    return h


# ============================================================== 8195 (tela)
def patch_pagina_8195(h):
    def once(a):
        assert h.count(a) == 1, "ancora nao unica (%d): %r" % (h.count(a), a[:80])
    # sugerir(): categoria da RFQ + aviso
    a = "var d=await api(W51,{acao:'Sugerir Fornecedores',item:q.item,categoria:'',qtd:q.qtd,valor:q.valor});btn.disabled=false;btn.textContent='Sugestão automática';var lst=[];try{lst=JSON.parse(d.sugestoes_json||'[]')}catch(e){}if(!lst.length){toast('A IA não retornou sugestões para este item.',true);return}renderSugestoes(lst,'Sugestões da IA',null);"
    once(a)
    h = h.replace(a, "var d=await api(W51,{acao:'Sugerir Fornecedores',item:q.item,categoria:(q.categoria||''),qtd:q.qtd,valor:q.valor});btn.disabled=false;btn.textContent='Sugestão automática';var lst=[];try{lst=JSON.parse(d.sugestoes_json||'[]')}catch(e){}renderSugestoes(lst,'Sugestões da IA',d.aviso_geral||null);", 1)
    # renderSugestoes: descricao / fonte
    a = "esc(s.motivo||'')+'</div>'+(s.categoria?"
    once(a)
    h = h.replace(a, "esc(s.motivo||'')+'</div>'+(s.sem_descricao?'<div class=\"sub\" style=\"margin:2px 0 0;color:var(--warn)\">&#9888; Cadastro sem descrição do que o fornecedor fornece</div>':'')+(s.fonte==='regra'?'<div class=\"sub\" style=\"margin:2px 0 0\">Encontrado por palavras-chave do cadastro</div>':'')+(s.categoria?", 1)
    # busca estruturada: campo "o que fornece"
    a = '<div><label for="bc_cnpj" style="margin:0 0 4px">CNPJ</label>'
    once(a)
    h = h.replace(a, '<div><label for="bc_desc" style="margin:0 0 4px">O que fornece</label><input id="bc_desc" type="text" placeholder="Ex. notebooks"></div>' + a, 1)
    a = "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();if(!categoria&&!nome&&!cnpj){toast('Informe ao menos 1 filtro: categoria, nome ou CNPJ.',true);return}"
    once(a)
    h = h.replace(a, "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();var descf=(el('bc_desc')?el('bc_desc').value:'').trim();if(!categoria&&!nome&&!cnpj&&!descf){toast('Informe ao menos 1 filtro: categoria, nome, CNPJ ou o que fornece.',true);return}", 1)
    a = "{acao:'Buscar Fornecedor Cadastro',categoria:categoria,nome:nome,cnpj:cnpj}"
    once(a)
    h = h.replace(a, "{acao:'Buscar Fornecedor Cadastro',categoria:categoria,nome:nome,cnpj:cnpj,descricao:descf}", 1)
    a = "motivo:x.razaoSocial&&x.razaoSocial!==x.nome?('Razão social: '+x.razaoSocial):'',categoria:x.categoria,homologado:x.homologado,ultimaParticipacao:x.ultimaParticipacao};"
    once(a)
    h = h.replace(a, "motivo:x.descricao?('Fornece: '+x.descricao):(x.razaoSocial&&x.razaoSocial!==x.nome?('Razão social: '+x.razaoSocial):''),sem_descricao:!x.descricao,descricao:x.descricao,categoria:x.categoria,homologado:x.homologado,ultimaParticipacao:x.ultimaParticipacao};", 1)
    # convidar sugeridos: descricao
    a = "nome:s.nome,email:s.email,motivo:s.motivo||'',chaveRFQ:DOS.rfq.rfq,chaveRC:DOS.rfq.rc,item:DOS.rfq.item,qtd:DOS.rfq.qtd,template:tpl}"
    once(a)
    h = h.replace(a, "nome:s.nome,email:s.email,motivo:s.motivo||'',descricao:(s.tipo==='mercado'?('Fornecedor de mercado sugerido para '+(DOS.rfq.item||'')+': '+(s.motivo||'')):(s.descricao||'')),chaveRFQ:DOS.rfq.rfq,chaveRC:DOS.rfq.rc,item:DOS.rfq.item,qtd:DOS.rfq.qtd,template:tpl}", 1)
    # convite manual: campo obrigatorio
    a = '<label for="m_motivo">Motivo (opcional)</label>'
    once(a)
    h = h.replace(a, '<label for="m_desc">O que o fornecedor faz e fornece (obrigatório)</label><input id="m_desc" type="text" maxlength="300" placeholder="Ex.: revende notebooks e periféricos de informática">' + a, 1)
    a = "if(!nome||!email||email.indexOf('@')===-1){toast('Informe nome e e-mail válidos.',true);return}btn.disabled=true;var r=await api(W51,{acao:'Convidar Fornecedor',tipo:'mercado',chave_cliente:'',nome:nome,email:email,motivo:el('m_motivo').value.trim(),"
    once(a)
    h = h.replace(a, "if(!nome||!email||email.indexOf('@')===-1){toast('Informe nome e e-mail válidos.',true);return}var desc=(el('m_desc').value||'').replace(/\\s+/g,' ').trim();if(desc.length<15||desc.split(' ').length<3){toast('Descreva o que o fornecedor faz e fornece (mínimo de 15 caracteres e 3 palavras): a IA usa isso para encontrá-lo.',true);el('m_desc').focus();return}btn.disabled=true;var r=await api(W51,{acao:'Convidar Fornecedor',tipo:'mercado',chave_cliente:'',nome:nome,email:email,motivo:el('m_motivo').value.trim(),descricao:desc,", 1)
    h.encode("cp1252")
    return h


# ============================================================== 8238 (PARSE_App + formulario)
def patch_parse_app(code):
    a = '        obs = clean(payload.get("observacoes"), 3000)\n        if not sn or not cnpj or not ct or not just: raise ValueError("Razão social, CNPJ, contato e justificativa são obrigatórios")\n'
    assert code.count(a) == 1, "process_supplier: ancora 1"
    novo = ('        obs = clean(payload.get("observacoes"), 3000)\n'
            '        desc_f = " ".join(clean(payload.get("descricao_fornecedor"), 600).split())\n'
            '        if not sn or not cnpj or not ct or not just: raise ValueError("Razão social, CNPJ, contato e justificativa são obrigatórios")\n'
            '        if len(desc_f) < 15 or len(desc_f.split()) < 3: raise ValueError("Descreva o que o fornecedor faz e fornece (mínimo de 15 caracteres e 3 palavras): a IA usa essa descrição para encontrá-lo nas cotações")\n')
    code = code.replace(a, novo, 1)
    b = '        notes = "Justificativa: " + just + "\\n\\nObservações: " + obs\n'
    assert code.count(b) == 1, "process_supplier: ancora notes"
    code = code.replace(b, '        notes = "Descricao: " + desc_f + "\\n\\nJustificativa: " + just + "\\n\\nObservações: " + obs\n', 1)
    return code


def patch_form(h):
    def once(a):
        assert h.count(a) == 1, "form: ancora nao unica (%d): %r" % (h.count(a), a[:80])
    a = '<div class="field full"><label class="req" for="contato">Contato</label><input id="contato" name="contato" maxlength="200" placeholder="Nome do contato principal"></div>'
    once(a)
    h = h.replace(a, a + '\n<div class="field full"><label class="req" for="descricao_fornecedor">O que o fornecedor faz e fornece</label><textarea id="descricao_fornecedor" name="descricao_fornecedor" maxlength="600" placeholder="Ex.: revende notebooks, desktops e periféricos de informática para empresas"></textarea><small>Obrigatório: a IA usa esta descrição para sugerir o fornecedor nas cotações. Mínimo de 15 caracteres e 3 palavras.</small></div>', 1)
    a = '["razao_social","cnpj_cadastro","contato"].forEach(k=>$("#"+k).required=supplier);'
    once(a)
    h = h.replace(a, '["razao_social","cnpj_cadastro","contato","descricao_fornecedor","justificativa"].forEach(k=>$("#"+k).required=supplier);const lj=document.querySelector("label[for=justificativa]");if(lj)lj.textContent=supplier?"Justificativa do cadastro":"Justificativa de negócio (opcional)";if(supplier)$("#moreBox").open=true;', 1)
    a = '[["razao_social","Informar a razão social"],["cnpj_cadastro","Informar o CNPJ"],["contato","Informar o contato"]]'
    once(a)
    h = h.replace(a, '[["razao_social","Informar a razão social"],["cnpj_cadastro","Informar o CNPJ"],["contato","Informar o contato"],["descricao_fornecedor","Descrever o que o fornecedor faz e fornece"],["justificativa","Informar a justificativa do cadastro"]]', 1)
    a = 'if(sup){[["razao_social"'
    once(a)
    a2 = '<div class=\\"pv-row\\"><span>Contato</span><b>"+esc($("#contato").value||"—")+"</b></div>"}'
    once(a2)
    h = h.replace(a2, '<div class=\\"pv-row\\"><span>Contato</span><b>"+esc($("#contato").value||"—")+"</b></div><div class=\\"pv-row\\"><span>O que fornece</span><b>"+esc($("#descricao_fornecedor").value||"—")+"</b></div>"}', 1)
    a = 'if(!supplier&&!$("#urgencia").value){message("err","Escolha a urgência.")'
    once(a)
    h = h.replace(a, 'if(supplier){const dsc=($("#descricao_fornecedor").value||"").replace(/\\s+/g," ").trim();if(dsc.length<15||dsc.split(" ").length<3){message("err","Descreva o que o fornecedor faz e fornece (mínimo de 15 caracteres e 3 palavras).");$("#descricao_fornecedor").focus();return}}\n' + a, 1)
    return h
