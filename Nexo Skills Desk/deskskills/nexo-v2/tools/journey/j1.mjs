const B='http://127.0.0.1:5178/dist-dev/';const S='shots/journey/';
export default async (p)=>{
  await p.size(1280,900);
  // reset banco
  await p.goto(B+'form-rc.html',1500); await p.eval('NXM.reset();1');
  await p.goto(B+'form-rc.html',1500);
  const click=(sel,txt)=>p.eval(`(()=>{const l=[...document.querySelectorAll(${JSON.stringify(sel)})].filter(e=>!${JSON.stringify(txt||'')}||e.textContent.trim().indexOf(${JSON.stringify(txt||'')})===0);if(!l[0])return 'NOEL '+${JSON.stringify(sel+txt)};l[0].click();return 'ok'})()`);
  console.log('cat',await click('.opt','Ativo')); await p.sleep(400);
  console.log('next',await click('#btnNext')); await p.sleep(400);
  console.log('item',await p.eval(`(()=>{const i=document.querySelector('.f-item');if(!i)return 'NOITEM';i.focus();i.value='notebook';i.dispatchEvent(new Event('input',{bubbles:true}));return 'ok'})()`)); await p.sleep(900);
  await p.shot(S+'01-form-itens-autocomplete.png');
  console.log('sugg',await p.eval(`(()=>{const s=document.querySelector('.ac-i');if(!s)return 'NOSUGG';s.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));s.click();return [...document.querySelectorAll('.f-item,.f-cod,.f-qtd,.f-un,.f-val')].map(e=>e.value).join('|')})()`));
  await p.eval(`(()=>{const q=document.querySelector('.f-qtd');q.value='10';q.dispatchEvent(new Event('input',{bubbles:true}))})()`);
  await p.sleep(300); await p.shot(S+'02-form-item-preenchido.png');
  console.log('next2',await click('#btnNext')); await p.sleep(400);
  console.log('det',await p.eval(`(()=>{const set=(id,v)=>{const e=document.getElementById(id);if(!e)return 'NO '+id;e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return 'ok'};const d=new Date(Date.now()+21*864e5).toISOString().slice(0,10);return [set('urgencia','alta'),set('data_necessidade',d),set('centro_custo','TI - Infraestrutura'),set('moeda','BRL'),set('justificativa','Renovação do parque de notebooks do time de vendas; máquinas atuais têm mais de cinco anos e travam em reuniões.')].join(',')})()`));
  await p.shot(S+'03-form-detalhes.png');
  console.log('next3',await click('#btnNext')); await p.sleep(500);
  await p.shot(S+'04-form-revisar.png');
  console.log('submit',await click('#submit')); await p.sleep(1500);
  await p.shot(S+'05-form-sucesso.png');
  console.log('popup',await p.eval(`document.getElementById('rcPopupBody')?document.getElementById('rcPopupBody').innerText.slice(0,260):'sem popup'`));
  console.log('db',await p.eval('JSON.stringify(NXM.state())'));
};
