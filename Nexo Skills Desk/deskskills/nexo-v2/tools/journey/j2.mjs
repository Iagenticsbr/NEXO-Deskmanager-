const B='http://127.0.0.1:5178/dist-dev/';const S='shots/journey/';
export default async (p)=>{
  await p.size(1400,900);
  await p.goto(B+'alcada.html',1800);
  await p.shot(S+'06-alcada-lista.png');
  console.log('rows',await p.eval(`[...document.querySelectorAll('tbody tr')].map(r=>r.innerText.replace(/\s+/g,' ').slice(0,80)).join(' || ')`));
  console.log('btns',await p.eval(`[...document.querySelectorAll('button')].map(b=>(b.id||'')+'|'+b.textContent.trim().slice(0,20)).join(' ; ')`));
};
