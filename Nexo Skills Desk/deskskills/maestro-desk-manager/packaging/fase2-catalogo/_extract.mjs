import fs from 'node:fs';
import info from './maestro-info.json' with { type: 'json' };
const r = await fetch(info.tokenGet + '&operador_cod=4');
const j = await r.json();
const html = Buffer.from(j.base64, 'base64').toString('utf8');
fs.writeFileSync('_import_page.html', html);
const m = html.match(/<script>([\s\S]*?)<\/script>/);
fs.writeFileSync('_import_page.js', m[1]);
console.log('js extraido', m[1].length, 'chars');
