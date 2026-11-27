def patch_8784_v3(html):
    a = "body:JSON.stringify(payload)});var t=await r.text();try{return JSON.parse(t)}catch(e){return {ok:'N',erro:'Resposta inesperada',raw:t.slice(0,180)}}}"
    assert html.count(a) == 1, "api 8784"
    html = html.replace(a, "body:JSON.stringify(Object.assign({ctx:(window.NX_CTX&&window.NX_CTX.ctx)||''},payload))});var t=await r.text();try{return JSON.parse(t)}catch(e){return {ok:'N',erro:'Resposta inesperada',raw:t.slice(0,180)}}}")
    # alias no formulario de acessos
    a = '<label class="chk"><input type="checkbox" id="ac_master"> Torre de Controle (master)</label></div>'
    assert html.count(a) == 1
    html = html.replace(a, a.replace("</div>", "") + '<label for="ac_alias">Nome nas aprovações (se diferente do nome do usuário)</label><input id="ac_alias" type="text" placeholder="Ex.: Rodrigo"></div>')
    a = "el('ac_operador').value=em;"
    assert html.count(a) == 1
    html = html.replace(a, a + "el('ac_alias').value=p.alias||'';")
    a = "perfis:perfis,ativo:ativo,por:"
    assert html.count(a) == 1
    html = html.replace(a, "perfis:perfis,ativo:ativo,alias:(el('ac_alias').value||'').trim(),por:")
    a = "if(sel && !sel.value && NXC && NXC.nome) sel.value=NXC.nome;"
    assert html.count(a) == 1
    html = html.replace(a, "if(sel && !sel.value && NXC && (NXC.alias||NXC.nome)) sel.value=NXC.alias||NXC.nome;")
    a = "if(inp&&NXC&&NXC.nome){inp.value=NXC.nome;"
    assert html.count(a) == 1
    html = html.replace(a, "if(inp&&NXC&&(NXC.alias||NXC.nome)){inp.value=NXC.alias||NXC.nome;")
    return html
