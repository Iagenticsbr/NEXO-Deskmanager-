import fs from 'node:fs';

// browser-safe lzss (no Buffer) — algoritmicamente idêntico a lzss.mjs
const LZSS_BROWSER = `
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
`.trim();

const T = fs.readFileSync('_t.txt', 'utf8').replace(/if \(html === html0\)[\s\S]*$/, '').trimEnd();
const P = fs.readFileSync('_p.txt', 'utf8').trimEnd();

const script = `(async () => {
  const rep=(src,from,to,label)=>{const n=src.split(from).length-1;if(n!==1)throw new Error('['+label+'] esperava 1, achou '+n);return src.replace(from,to);};
${LZSS_BROWSER}
  const H={'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','X-Requested-With':'XMLHttpRequest'};
  const g=await fetch('/Maestro',{method:'POST',credentials:'same-origin',headers:H,body:'Dados='+encodeURIComponent(JSON.stringify({Chave:'008238'}))+'&Origem=Construtor&App=Ticket'});
  const gj=await g.json();
  const V0=gj.TMaestro.Versao;
  const fluxo=JSON.parse(gj.TMaestro.Fluxo);
  const sig0=JSON.stringify(fluxo.config.map(b=>b.name)), tree0=fluxo.tree, cst0=JSON.stringify(fluxo.constants.map(c=>c.key));

  const cst=fluxo.constants.find(c=>c.key==='CST_FORM_TEMPLATE_LZSS');
  let html=decode(cst.value); const html0=html;
${T}
  if(html===html0) throw new Error('template inalterado');
  for(const ph of ['__USER_NAME_HTML__','__USER_EMAIL_HTML__','__MAESTRO_URL_JSON__','__CONTEXT_TOKEN_JSON__','__CATEGORIES_JSON__']) if(!html.includes(ph)) throw new Error('placeholder perdido: '+ph);
  const nb=encode(html); if(decode(nb)!==html) throw new Error('round-trip lzss falhou');
  cst.value=nb;

  const app=fluxo.config.find(b=>b.name==='PARSE_App'); let py=app.jsonata; const py0=py;
${P}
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
})()`;

fs.writeFileSync('deploy-8238-browser.js', script);
console.log('gerado deploy-8238-browser.js —', script.length, 'chars');
