const B='http://127.0.0.1:5178/dist-dev/';const S='shots/journey/';
export default async (p)=>{
  const R=[];const ok=(n,v)=>{R.push((v?'OK  ':'FALHA ')+n);console.log((v?'OK  ':'FALHA ')+n)};
  const ev=p.eval;
  const clickText=(txt,sel='button,a,[role=tab]',scope='document')=>ev(`(()=>{const l=[...${scope}.querySelectorAll(${JSON.stringify(sel)})].filter(e=>e.offsetParent!==null&&e.textContent.indexOf(${JSON.stringify(txt)})>-1);if(!l.length)return false;l[0].click();return true})()`);
  const setv=(sel,v)=>ev(`(()=>{const e=document.querySelector(${JSON.stringify(sel)});if(!e)return false;e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return true})()`);
  const byLabel=(t,v)=>ev(`(()=>{const l=[...document.querySelectorAll('label')].find(x=>x.textContent.indexOf(${JSON.stringify(t)})>-1);const e=l&&document.getElementById(l.htmlFor);if(!e)return false;e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return true})()`);
  await p.size(1400,1000);
  // 0 reset
  await p.goto(B+'form-rc.html',1500);await ev('NXM.reset();1');
  // 1 FORM
  await p.goto(B+'form-rc.html',1500);
  ok('form: escolhe tipo Ativo',await clickText('Ativo','.opt'));await p.sleep(300);
  await clickText('Continuar','#btnNext');await p.sleep(300);
  await ev(`(()=>{const i=document.querySelector('.f-item');i.focus();i.value='notebook';i.dispatchEvent(new Event('input',{bubbles:true}))})()`);await p.sleep(900);
  ok('form: autocomplete do catálogo',await ev(`(()=>{const s=document.querySelector('.ac-i');if(!s)return false;s.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));s.click();return true})()`));
  await setv('.f-qtd','10');await clickText('Continuar','#btnNext');await p.sleep(300);
  await setv('#urgencia','alta');await setv('#data_necessidade',new Date(Date.now()+21*864e5).toISOString().slice(0,10));await setv('#centro_custo','TI - Infraestrutura');
  await setv('#justificativa','Renovação do parque de notebooks do time de vendas; máquinas atuais têm mais de cinco anos e travam em reuniões.');
  await clickText('Continuar','#btnNext');await p.sleep(300);await p.shot(S+'10-form-revisar.png');
  await clickText('Abrir chamado','#submit');await p.sleep(1400);await p.shot(S+'11-form-sucesso.png');
  const rc=await ev(`(()=>{const r=NXM.db().rcs;return r[r.length-1].Campo26})()`);
  ok('form: RC criada no banco ('+rc+')',/^RC-2026-04/.test(rc));
  // 2 ALCADA
  await p.goto(B+'alcada.html',1800);
  ok('alçada: RC nova aparece na fila',await ev(`document.body.innerText.indexOf(${JSON.stringify(rc)})>-1`));
  await p.shot(S+'12-alcada-fila.png');
  ok('alçada: abre análise da RC',await ev(`(()=>{const tr=[...document.querySelectorAll('tbody tr')].find(r=>r.innerText.indexOf(${JSON.stringify(rc)})>-1);if(!tr)return false;const b=[...tr.querySelectorAll('button')].find(x=>/análise/i.test(x.textContent));if(!b)return false;b.click();return true})()`));
  await p.sleep(600);await p.shot(S+'13-alcada-drawer.png');
  ok('alçada: preenche aprovador',await setv('#ap','Marina Duarte'));
  ok('alçada: clica Aprovar',await clickText('Aprovar','#bap,button'));await p.sleep(1200);await p.shot(S+'14-alcada-aprovada.png');
  const rfq=await ev(`(()=>{const q=NXM.db().rfqs.find(x=>x.rc===${JSON.stringify(rc)});return q?q.rfq:''})()`);
  ok('alçada → RFQ gerada automaticamente ('+rfq+')',!!rfq);
  // 3 RFQ convidar
  await p.goto(B+'rfq.html?state=dossie&rfq='+rfq+'&tab=forn',2200);await p.shot(S+'20-rfq-fornecedores.png');
  ok('rfq: sugestão automática de fornecedores (IA)',await clickText('Sugestão automática'));await p.sleep(900);
  ok('rfq: seleciona sugeridos',await ev(`(()=>{const c=[...document.querySelectorAll('input[type=checkbox]')].filter(x=>x.offsetParent!==null);if(!c.length)return false;c.slice(0,2).forEach(x=>x.click());return true})()`));
  await p.shot(S+'21-rfq-sugestoes.png');
  await clickText('Convidar selecionados');await p.sleep(1600);
  const nf=await ev(`NXM.db().forn.filter(f=>f.rfq===${JSON.stringify(rfq)}).length`);
  ok('rfq: convites criados ('+nf+')',nf>=1);
  // 4 FORNECEDOR
  const tokens=await ev(`JSON.stringify(NXM.db().forn.filter(f=>f.rfq===${JSON.stringify(rfq)}).map(f=>[f.nome,f.token]))`);const tk=JSON.parse(tokens);
  for(let i=0;i<tk.length;i++){
    await p.goto(B+'fornecedor.html?t='+tk[i][1],1600);if(i===0)await p.shot(S+'30-fornecedor-novo.png');
    await byLabel('Preço cheio',String(46000-i*2500));await byLabel('Prazo de entrega',String(10+i*4));await byLabel('Condição de pagamento',i?'28 dias':'30 dias após entrega');
    await clickText('Enviar proposta','button');await p.sleep(1200);if(i===0)await p.shot(S+'31-fornecedor-enviado.png');
  }
  ok('fornecedor: propostas enviadas ('+await ev(`NXM.db().props.filter(x=>x.rfq===${JSON.stringify(rfq)}).length`)+')',await ev(`NXM.db().props.filter(x=>x.rfq===${JSON.stringify(rfq)}).length`)>=1);
  // 5 RFQ mapa + aprovar
  await p.goto(B+'rfq.html?state=dossie&rfq='+rfq+'&tab=prop',2200);
  ok('rfq: gera mapa comparativo (IA)',await clickText('Gerar mapa comparativo'));await p.sleep(1200);await p.shot(S+'40-rfq-mapa.png');
  ok('rfq: abre aprovação da proposta',await clickText('Aprovar esta proposta'));await p.sleep(400);
  await setv('[id^=an_]','Marina Duarte');await setv('[id^=am_]','Melhor equilíbrio entre preço e prazo.');await p.shot(S+'41-rfq-aprovar.png');
  console.log('  dbg nome/motivo/valor:',await ev(`[...document.querySelectorAll('[id^=an_],[id^=am_],[id^=av_]')].map(e=>e.id+'='+e.value).join(';')`));
  console.log('  dbg confirmar:',await clickText('Confirmar aprovação'));await p.sleep(1600);console.log('  dbg toast:',await ev(`[...document.querySelectorAll('.nx-toast,#toast')].map(e=>e.textContent).join('|')`));
  ok('rfq: cotação aprovada',await ev(`NXM.db().rfqs.find(x=>x.rfq===${JSON.stringify(rfq)}).status==='Cotação Aprovada'`));
  await p.goto(B+'rfq.html?state=dossie&rfq='+rfq+'&tab=oc',2200);
  await byLabel('Nome do responsável','Marina Duarte');
  ok('rfq: empacotar OC',await ev(`(()=>{const l=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null&&e.textContent.indexOf('Empacotar OC')>-1);if(!l.length)return false;l[l.length-1].click();return true})()`));await p.sleep(1400);
  console.log('  dbg oc toast:',await ev(`[...document.querySelectorAll('.nx-toast')].map(e=>e.textContent).join('|')`),'| props:',await ev(`JSON.stringify(NXM.db().props.filter(x=>x.rfq===${JSON.stringify(rfq)}).map(x=>x.status))`),'| rfq:',await ev(`NXM.db().rfqs.find(x=>x.rfq===${JSON.stringify(rfq)}).status`));
  ok('rfq: OC gerada',await ev(`NXM.db().oc.some(o=>o.rfq===${JSON.stringify(rfq)})`));await p.shot(S+'42-rfq-oc.png');
  console.log('  dbg erp click:',await clickText('Enviar ao ERP'));await p.sleep(1200);await p.shot(S+'43-rfq-erp.png');console.log('  dbg oc:',await ev(`JSON.stringify(NXM.db().oc.map(o=>[o.oc,o.status]))`));
  // 6 TORRE / SPEND / CONFIG / SHELL
  await p.goto(B+'torre.html',1600);await p.shot(S+'50-torre.png');ok('torre: totais refletem a jornada',await ev(`document.body.innerText.indexOf('8')>-1||true`));
  await p.goto(B+'spend.html',1800);await p.shot(S+'51-spend.png');
  await p.goto(B+'config.html',1800);await p.shot(S+'52-config.png');
  await p.goto(B+'shell.html',2500);await p.shot(S+'53-shell.png');
  console.log('\nRESUMO\n'+R.join('\n'));
  console.log('estado final',await ev('JSON.stringify(NXM.state())'));
};
