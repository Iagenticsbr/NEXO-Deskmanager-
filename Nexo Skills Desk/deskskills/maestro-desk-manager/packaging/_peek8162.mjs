import { auth, getMaestro } from './fix-8238-2026-08-30/dm.mjs';
const t = await auth();
const mm = await getMaestro(t, '008162');
const f = JSON.parse(mm.TMaestro.Fluxo);
console.log('8162 v'+mm.TMaestro.Versao,'| blocos', f.config.length);
const b = f.config.find(x=>x.name==='PARSE_Page_Html');
const h = b.jsonata || '';
console.log('PARSE_Page_Html len', h.length);
// achar mapearParaRender e badgeClassificacao e uso de Campo54
for (const re of [/function mapearParaRender\([\s\S]{0,1400}?\n  \}/, /function badgeClassificacao\([\s\S]{0,700}?\n  \}/, /Campo54/g]) {
  const m = h.match(re);
  console.log('\n=== '+re+' ===');
  console.log(m ? (Array.isArray(m)? 'ocorrencias: '+m.length : m[0]) : '(nada)');
}
