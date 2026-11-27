import { auth } from './fix-8238-2026-08-30/dm.mjs';
const t = await auth();
const r = await fetch('https://api.desk.ms/TablesMaestro5/lista', {method:'POST', headers:{Authorization:t,'Content-Type':'application/json'}, body: JSON.stringify({Pesquisa:'', Ativo:'1'})});
const j = await r.json();
const row = (j.root||[])[0] || {};
for (const k of Object.keys(row).sort((a,b)=>{const na=+((a.match(/\d+/)||[0])[0]), nb=+((b.match(/\d+/)||[0])[0]); return na-nb;})) {
  let v = String(row[k] ?? '');
  if (v.length > 300) v = v.slice(0,300)+'…';
  console.log(k.padEnd(9), '=', v);
}
