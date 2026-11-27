(async () => {
  const rep=(src,from,to,label)=>{const n=src.split(from).length-1;if(n!==1)throw new Error('['+label+'] esperava 1, achou '+n);return src.replace(from,to);};
function decode(b64){
  const bin=atob(b64); const data=new Uint8Array(bin.length);
  for(let k=0;k<bin.length;k++) data[k]=bin.charCodeAt(k);
  const out=[]; let i=0;
  while(i<data.length){
    const flags=data[i]; i++;
    for(let bit=0;bit<8;bit++){
      if(i>=data.length) break;
      if(flags&(1<<bit)){
        const a=data[i],b=data[i+1]; i+=2;
        const distance=((a<<4)|(b>>4))+1; const length=(b&15)+3;
        for(let k=0;k<length;k++) out.push(out[out.length-distance]);
      } else { out.push(data[i]); i++; }
    }
  }
  return new TextDecoder('utf-8').decode(new Uint8Array(out));
}
function encode(str){
  const data=new TextEncoder().encode(str); const n=data.length;
  const MAXD=4096,MINM=3,MAXM=18,MAX_CHAIN=1024;
  const head=new Map(); const prev=new Int32Array(n).fill(-1);
  const hash=p=>(p+2<n)?((data[p]<<16)|(data[p+1]<<8)|data[p+2]):-1;
  const insert=p=>{const h=hash(p);if(h<0)return;prev[p]=head.has(h)?head.get(h):-1;head.set(h,p);};
  const tokens=[]; let pos=0;
  while(pos<n){
    let bestLen=0,bestDist=0; const h=hash(pos);
    if(h>=0&&head.has(h)){
      let cand=head.get(h),chain=0; const maxLen=Math.min(MAXM,n-pos);
      while(cand>=0&&chain<MAX_CHAIN){
        const d=pos-cand; if(d>MAXD) break;
        if(d>=1){ let l=0; while(l<maxLen&&data[cand+l]===data[pos+l]) l++;
          if(l>bestLen){bestLen=l;bestDist=d;if(l===maxLen)break;} }
        cand=prev[cand]; chain++;
      }
    }
    if(bestLen>=MINM){ tokens.push({match:true,dist:bestDist,len:bestLen}); const end=pos+bestLen; while(pos<end){insert(pos);pos++;} }
    else { tokens.push({match:false,byte:data[pos]}); insert(pos); pos++; }
  }
  const out=[];
  for(let g=0;g<tokens.length;g+=8){
    const group=tokens.slice(g,g+8); let flags=0;
    group.forEach((t,j)=>{if(t.match)flags|=(1<<j);});
    out.push(flags);
    for(const t of group){
      if(t.match){ const dm1=t.dist-1; out.push((dm1>>4)&0xFF); out.push(((dm1&15)<<4)|((t.len-3)&15)); }
      else out.push(t.byte);
    }
  }
  let bin=''; for(let k=0;k<out.length;k++) bin+=String.fromCharCode(out[k]);
  return btoa(bin);
}
  const H={'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','X-Requested-With':'XMLHttpRequest'};
  const g=await fetch('/Maestro',{method:'POST',credentials:'same-origin',headers:H,body:'Dados='+encodeURIComponent(JSON.stringify({Chave:'008238'}))+'&Origem=Construtor&App=Ticket'});
  const gj=await g.json();
  const V0=gj.TMaestro.Versao;
  const fluxo=JSON.parse(gj.TMaestro.Fluxo);
  const sig0=JSON.stringify(fluxo.config.map(b=>b.name)), tree0=fluxo.tree, cst0=JSON.stringify(fluxo.constants.map(c=>c.key));

  const cst=fluxo.constants.find(c=>c.key==='CST_FORM_TEMPLATE_LZSS');
  let html=decode(cst.value); const html0=html;
// T1 — collect() passa a incluir itens + anexos (bug: RC "sem itens")
html = rep(html,
  'data.idempotency_key=idempotencyKey;return data}',
  'data.idempotency_key=idempotencyKey;data.itens=collectItens();data.anexos=filesState;return data}',
  'T1 collect');

// T2 — MIA nunca cria unidade nova: casa contra as opções reais (com/sem acento) ou cai em "Outro"
html = rep(html,
  'if(c.unidade){const sel=row.querySelector(".f-un");if([...sel.options].some(o=>o.value===c.unidade))sel.value=c.unidade}',
  'if(c.unidade){const sel=row.querySelector(".f-un");const w=String(c.unidade).trim().toLowerCase();const nd=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase();const op=[...sel.options].find(o=>o.value&&(o.value.toLowerCase()===w||nd(o.value)===nd(w)));sel.value=op?op.value:"Outro"}',
  'T2 applyMiaFields unidade');

// T3 — trata resposta de reprovação da IA + corrige exibição da(s) RC(s) no sucesso
html = rep(html,
  'const d=normalizeResponse(raw);if(!r.ok||!d.ok)throw new Error(d.error||d.mensagem||("HTTP "+r.status));let text;if(d.tipo==="fornecedor"||d.fornecedor_cadastrado){text=d.duplicado?`Fornecedor já cadastrado.\\nCódigo do cliente: ${d.cliente_key}`:`Fornecedor cadastrado com sucesso.\\nCódigo do cliente: ${d.cliente_key}`}else{text=`Solicitação registrada com sucesso.\\nRC: ${d.rc_code}`;if(d.chamado_aberto)text+=`\\nChamado: ${d.chamado_referencia||d.chamado_key}`;if(d.duplicado)text+="\\nA solicitação já havia sido processada; nenhum registro duplicado foi criado."}message("ok",text)}',
  'const d=normalizeResponse(raw);if((!r.ok||!d.ok)&&d.invalido){renderRejeicao(d);return}if(!r.ok||!d.ok)throw new Error(d.error||d.mensagem||("HTTP "+r.status));let text;if(d.tipo==="fornecedor"||d.fornecedor_cadastrado){text=d.duplicado?`Fornecedor já cadastrado.\\nCódigo do cliente: ${d.cliente_key}`:`Fornecedor cadastrado com sucesso.\\nCódigo do cliente: ${d.cliente_key}`}else{const rcs=(d.itens||[]).map(x=>x&&x.rc_code).filter(Boolean);text="Solicitação registrada com sucesso.\\nRC: "+(rcs.join(", ")||d.rc_code||"-");if(d.chamado_aberto)text+="\\nChamado: "+(d.chamado_referencia||d.chamado_key);if(d.duplicado)text+="\\nA solicitação já havia sido processada; nenhum registro duplicado foi criado."}message("ok",text)}',
  'T3 submit result');

// T4 — nova função renderRejeicao() (mostra os motivos na tela do solicitante)
html = rep(html,
  'function collect(){const data=Object.fromEntries(new FormData($("#form")).entries());',
  'function renderRejeicao(d){const m=$("#message");const arr=(Array.isArray(d.motivos)&&d.motivos.length)?d.motivos:[{item:"",motivo:(d.error||"Descrição insuficiente para avaliação.")}];let h=\'<strong>A IA revisou e ainda não liberou esta solicitação.</strong><br>Nada foi criado — ajuste os pontos abaixo e envie novamente.<ul style="margin:8px 0 0;padding-left:20px">\';arr.forEach(x=>{h+=\'<li>\'+(x.item?\'<b>\'+esc(x.item)+\':</b> \':\'\')+esc(x.motivo||\'\');if(Array.isArray(x.perguntas)&&x.perguntas.length)h+=\'<br><span style="opacity:.85">Informe também: \'+x.perguntas.map(esc).join(\' — \')+\'</span>\';h+=\'</li>\'});h+=\'</ul>\';m.className="banner show warn";m.innerHTML=h;m.scrollIntoView({behavior:"smooth",block:"center"})}\nfunction collect(){const data=Object.fromEntries(new FormData($("#form")).entries());',
  'T4 renderRejeicao');

// T5 — guarda client-side: bloqueia envio sem nenhum item preenchido, com mensagem clara
html = rep(html,
  'if(!e.currentTarget.reportValidity())return;const btn=$("#submit"),supplier=selected.id===supplierId;',
  'if(!e.currentTarget.reportValidity())return;const btn=$("#submit"),supplier=selected.id===supplierId;if(!supplier&&!collectItens().some(x=>x.item&&x.item.trim())){message("err","Inclua ao menos um item ou serviço na solicitação.");return}',
  'T5 guard itens');
  if(html===html0) throw new Error('template inalterado');
  for(const ph of ['__USER_NAME_HTML__','__USER_EMAIL_HTML__','__MAESTRO_URL_JSON__','__CONTEXT_TOKEN_JSON__','__CATEGORIES_JSON__']) if(!html.includes(ph)) throw new Error('placeholder perdido: '+ph);
  const nb=encode(html); if(decode(nb)!==html) throw new Error('round-trip lzss falhou');
  cst.value=nb;

  const app=fluxo.config.find(b=>b.name==='PARSE_App'); let py=app.jsonata; const py0=py;
// P1 — helper norm_unidade (lista canônica fixa; ninguém cria unidade nova)
py = rep(py,
  '    def valid_cnpj(value):',
  '    UNIDADES_VALIDAS = ["UN", "Serviço", "Licença", "Mensalidade", "Diária", "Hora", "Kg", "Caixa", "Outro"]\n' +
  '    _UN_MAP = {"un": "UN", "und": "UN", "unid": "UN", "unidade": "UN", "unidades": "UN", "pc": "UN", "pca": "UN", "peca": "UN", "servico": "Serviço", "serviço": "Serviço", "servicos": "Serviço", "serviços": "Serviço", "serv": "Serviço", "licenca": "Licença", "licença": "Licença", "licencas": "Licença", "licenças": "Licença", "lic": "Licença", "mensalidade": "Mensalidade", "mensal": "Mensalidade", "mes": "Mensalidade", "mês": "Mensalidade", "diaria": "Diária", "diária": "Diária", "diarias": "Diária", "dia": "Diária", "hora": "Hora", "horas": "Hora", "hr": "Hora", "h": "Hora", "kg": "Kg", "kgs": "Kg", "quilo": "Kg", "quilos": "Kg", "kilo": "Kg", "kilograma": "Kg", "quilograma": "Kg", "caixa": "Caixa", "caixas": "Caixa", "cx": "Caixa", "outro": "Outro", "outros": "Outro", "outra": "Outro", "na": "Outro", "n/a": "Outro"}\n' +
  '    def norm_unidade(value):\n' +
  '        raw = str(value or "").strip().lower()\n' +
  '        if not raw: return "Outro"\n' +
  '        return _UN_MAP.get(raw, "Outro")\n' +
  '    def valid_cnpj(value):',
  'P1 norm_unidade');

// P2 — process_submit usa norm_unidade
py = rep(py,
  '                un = clean(itp.get("unidade"), 50)',
  '                un = norm_unidade(itp.get("unidade"))',
  'P2 un submit');

// P3 — coleta TODOS os itens reprovados + perguntas pendentes (não para no primeiro)
py = rep(py,
  '            classificacoes = {}\n' +
  '            for p in planned:\n' +
  '                if p["ja_existe"]:\n' +
  '                    continue\n' +
  '                try:\n' +
  '                    ia = classificar_requisicao(p["row"], cfg_alcada, fornecedores_cad)\n' +
  '                except Exception as ie:\n' +
  '                    return {"ok": False, "error": "Não foi possível validar a solicitação agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}\n' +
  '                valido = str(ia.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "não", "0")\n' +
  '                if not valido:\n' +
  '                    motivo = str(ia.get("motivo_invalidez") or "Descrição insuficiente para avaliação.")\n' +
  '                    return {"ok": False, "invalido": True, "error": "Item \\"" + p["item"] + "\\": " + motivo, "correlation_id": corr}\n' +
  '                classificacoes[p["suf"]] = ia',
  '            classificacoes = {}\n' +
  '            reprovados = []\n' +
  '            for p in planned:\n' +
  '                if p["ja_existe"]:\n' +
  '                    continue\n' +
  '                try:\n' +
  '                    ia = classificar_requisicao(p["row"], cfg_alcada, fornecedores_cad)\n' +
  '                except Exception as ie:\n' +
  '                    return {"ok": False, "error": "Não foi possível validar a solicitação agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}\n' +
  '                valido = str(ia.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "não", "0")\n' +
  '                if not valido:\n' +
  '                    motivo = str(ia.get("motivo_invalidez") or "Descrição insuficiente para avaliação.").strip()\n' +
  '                    pend = ia.get("perguntas_pendentes") or []\n' +
  '                    if not isinstance(pend, list): pend = [str(pend)]\n' +
  '                    pend = [str(x).strip()[:300] for x in pend if str(x).strip()][:6]\n' +
  '                    reprovados.append({"item": p["item"], "motivo": motivo[:600], "perguntas": pend})\n' +
  '                    continue\n' +
  '                classificacoes[p["suf"]] = ia\n' +
  '            if reprovados:\n' +
  '                resumo = "A solicitação não foi aberta. " + " | ".join(((r["item"] + ": ") if r["item"] else "") + r["motivo"] for r in reprovados)\n' +
  '                return {"ok": False, "invalido": True, "error": resumo[:900], "motivos": reprovados, "correlation_id": corr}',
  'P3 reprovados');

// P4 — mia_chat usa norm_unidade
py = rep(py,
  '            unidades_validas = ("UN", "Servico", "Licenca", "Mensalidade", "Diaria", "Hora", "Kg", "Caixa", "Outro")\n' +
  '            if str(campos.get("unidade", "")) not in unidades_validas:\n' +
  '                campos["unidade"] = "Outro"',
  '            campos["unidade"] = norm_unidade(campos.get("unidade"))',
  'P4 mia unidade');

// P5 — prompt da MIA proíbe criar unidade/categoria nova
py = rep(py,
  '"Falta dado: 1 pergunta objetiva, nunca invente. Completo: pare e devolva JSON.',
  '"Falta dado: 1 pergunta objetiva, nunca invente. NUNCA crie categorias, unidades de medida ou valores novos: use somente os ids de categoria e as unidades exatas listadas; unidade fora da lista => \\"Outro\\". Completo: pare e devolva JSON.',
  'P5 mia prompt');
  if(py===py0) throw new Error('PARSE_App inalterado');
  if(!py.startsWith('#python,response!')) throw new Error('marker perdido');
  app.jsonata=py;

  if(JSON.stringify(fluxo.config.map(b=>b.name))!==sig0) throw new Error('blocos mudaram');
  if(fluxo.tree!==tree0) throw new Error('tree mudou');
  if(JSON.stringify(fluxo.constants.map(c=>c.key))!==cst0) throw new Error('constants mudaram');

  const fjson=JSON.stringify(fluxo);
  const fb64=btoa(encodeURIComponent(fjson));
  const dados=JSON.stringify({TMaestro:{Chave:'008238',Fluxo:fb64,Panel:'FluxoMConstrutor'}});
  const pr=await fetch('/Maestro',{method:'PUT',credentials:'same-origin',headers:H,body:'Dados='+encodeURIComponent(dados)+'&Menu=FluxoMConstrutor&App=Ticket'});
  const ptxt=await pr.text();
  return ({baseVersion:V0, putStatus:pr.status, resp:ptxt.slice(0,300), fluxoChars:fjson.length, tplB64:nb.length});
})()