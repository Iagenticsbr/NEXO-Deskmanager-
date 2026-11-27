import fs from 'node:fs';
import { auth, getMaestro, HOST } from './dm.mjs';

const t = await auth();
const mm = await getMaestro(t, '008238');
const V0 = mm.TMaestro.Versao;
const fluxo = JSON.parse(mm.TMaestro.Fluxo);

// carrega o Fluxo novo já construído por build-8238.mjs e confere que a base não mudou
const built = JSON.parse(fs.readFileSync('fluxo-8238.new.json','utf8'));
const sig = f => JSON.stringify(f.config.map(b=>b.name)) + '|' + f.tree + '|' + JSON.stringify(f.constants.map(c=>c.key));
// a "base" do build deve bater com o live atual em estrutura
const liveSig = sig(fluxo);
// reconstruir sig da base do build: precisa aplicar? build já validou contra live no momento que rodou.
console.log('live v'+V0, '| live blocos', fluxo.config.length, '| build blocos', built.config.length);
if (built.config.length !== fluxo.config.length || built.tree !== fluxo.tree ||
    JSON.stringify(built.config.map(b=>b.name)) !== JSON.stringify(fluxo.config.map(b=>b.name)) ||
    JSON.stringify(built.constants.map(c=>c.key)) !== JSON.stringify(fluxo.constants.map(c=>c.key))) {
  throw new Error('estrutura live mudou desde o build — rode build-8238.mjs de novo');
}

const fjson = JSON.stringify(built);
const fb64 = Buffer.from(encodeURIComponent(fjson),'utf8').toString('base64');
const dados = JSON.stringify({TMaestro:{Chave:'008238',Fluxo:fb64,Panel:'FluxoMConstrutor'}});
const body = 'Dados=' + encodeURIComponent(dados) + '&Menu=FluxoMConstrutor&App=Ticket';
console.log('fjson', fjson.length, '| fb64', fb64.length, '| body bytes', Buffer.byteLength(body,'utf8'));

let last;
for (let i=1;i<=4;i++){
  const r = await fetch(HOST+'/Maestro',{method:'PUT',headers:{Authorization:t,'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'},body});
  const txt = await r.text();
  last = {attempt:i, status:r.status, body:txt.slice(0,200)};
  console.log(JSON.stringify(last));
  if (r.status === 200 && !/erro/i.test(txt)) { console.log('OK'); break; }
  await new Promise(s=>setTimeout(s, 3000));
}
