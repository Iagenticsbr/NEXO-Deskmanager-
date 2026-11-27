export default async (p)=>{
  await p.size(1280,900);
  await p.goto('http://127.0.0.1:5178/dist-dev/form-rc.html',1800);
  console.log(await p.eval(`JSON.stringify({btns:[...document.querySelectorAll('button')].map(b=>(b.id||b.className)+'|'+b.textContent.trim().slice(0,24)).slice(0,40), inputs:[...document.querySelectorAll('input,select,textarea')].map(i=>i.id||i.name||i.className).slice(0,60)})`));
};
