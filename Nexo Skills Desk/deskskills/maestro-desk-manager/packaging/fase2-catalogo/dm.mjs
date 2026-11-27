import fs from 'node:fs';
const env = Object.fromEntries(fs.readFileSync('C:/Users/Ronal/OneDrive/Desktop/DeskManager/.claude/skills/maestro-desk-manager/.env','utf8').split(/\r?\n/).filter(Boolean).map(l=>{const i=l.indexOf('=');return [l.slice(0,i),l.slice(i+1)];}));
export const PREFIXO = env.DESKMANAGER_PREFIXO;
export const HOST = `https://${PREFIXO}.desk.ms`;
export async function auth(){
  const r = await fetch('https://api.desk.ms/Login/autenticar',{method:'POST',headers:{'Authorization':env.DESKMANAGER_OPERADOR_KEY,'Content-Type':'application/json'},body:JSON.stringify({PublicKey:env.DESKMANAGER_AMBIENTE_KEY})});
  const t = await r.text();
  let tok; try{ tok = JSON.parse(t); }catch{ tok = t; }
  tok = (tok && tok.token) ? tok.token : (typeof tok==='string'? tok.replace(/^"|"$/g,'') : tok);
  if(!tok || typeof tok!=='string') throw new Error('auth failed: '+t.slice(0,200));
  return tok;
}
export async function getMaestro(tok, chave){
  const body = new URLSearchParams({Dados: JSON.stringify({Chave: chave}), Origem:'Construtor', App:'Ticket'});
  const r = await fetch(`${HOST}/Maestro`,{method:'POST',headers:{'Authorization':tok,'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'},body});
  const j = await r.json();
  return j;
}
