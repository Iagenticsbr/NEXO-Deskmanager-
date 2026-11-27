import { auth, HOST } from './dm.mjs';
const t = await auth();
const r = await fetch(HOST + '/TablesCMaestro', { method: 'POST', headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body: 'Chave=000005&OrigemID=&App=Panel' });
const j = await r.json();
console.log('Titulo:', j.TTableCMaestro?.Titulo, '| AISearch:', j.TTableCMaestro?.AISearch);
console.log('TColunas (', (j.TColunas||[]).length, '):');
(j.TColunas||[]).forEach(c => console.log('  ', c.name, '|', c.label, '|', c.type, '| req', c.required, '| grid', c.grid));
console.log('\nTPerms shape:', JSON.stringify((j.TPerms||[])[0]));
import('node:fs').then(fs => fs.writeFileSync('_t5_full.json', JSON.stringify(j, null, 1)));
