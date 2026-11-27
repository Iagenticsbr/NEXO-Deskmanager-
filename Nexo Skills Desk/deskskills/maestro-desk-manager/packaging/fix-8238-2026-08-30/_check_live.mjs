import fs from 'node:fs';
import { auth, getMaestro } from './dm.mjs';
import { decode } from './lzss.mjs';

const t = await auth();
const mm = await getMaestro(t, '008238');
const fluxo = JSON.parse(mm.TMaestro.Fluxo);
console.log('LIVE NEXO v' + mm.TMaestro.Versao, '| blocos', fluxo.config.length, '| constants', fluxo.constants.length);

const cst = fluxo.constants.find(c => c.key === 'CST_FORM_TEMPLATE_LZSS');
const html = decode(cst.value);
fs.writeFileSync('_live_template.html', html);

const app = fluxo.config.find(b => b.name === 'PARSE_App');
fs.writeFileSync('_live_parse_app.py', app.jsonata);

// --- checagens do bug ---
function show(label, re) {
  const m = html.match(re);
  console.log('\n### ' + label);
  console.log(m ? m[0] : '(NÃO ENCONTRADO)');
}
show('collect()', /function collect\(\)\{[\s\S]{0,400}?return data\}/);
console.log('\ntemplate tem collectItens() def?', /function collectItens\(/.test(html));
console.log('template tem "data.itens=collectItens"?', html.includes('data.itens=collectItens'));
console.log('template tem "data.itens"?', html.includes('data.itens'));
console.log('template tem filesState ref no collect?', /return data\}/.test(html));

// backend
const py = app.jsonata;
const idx = py.indexOf('ao menos um item');
console.log('\n### backend erro "ao menos um item" contexto:');
console.log(idx >= 0 ? py.slice(idx-400, idx+120) : '(não achou a string)');
