import { auth, getMaestro } from './fix-8238-2026-08-30/dm.mjs';
const t = await auth();
const mm = await getMaestro(t, '008162');
const f = JSON.parse(mm.TMaestro.Fluxo);
const h = f.config.find(x=>x.name==='PARSE_Page_Html').jsonata || '';
// contexto em torno de cada Campo54
let idx = -1, n = 0;
while ((idx = h.indexOf('Campo54', idx+1)) !== -1 && n < 8) {
  n++;
  console.log('--- #' + n + ' ---');
  console.log(h.slice(Math.max(0, idx-260), idx+120).replace(/\s+/g,' '));
  console.log();
}
// chaves da IA que o front lê
const keys = [...h.matchAll(/\bia\.([a-z_]+)|\.ia\?\.([a-z_]+)|analise\.([a-z_]+)|rel\.([a-z_]+)|\bc\.([a-z_]+)/g)].map(m=>m.slice(1).find(Boolean));
console.log('possiveis campos lidos:', [...new Set(keys)].join(', '));
