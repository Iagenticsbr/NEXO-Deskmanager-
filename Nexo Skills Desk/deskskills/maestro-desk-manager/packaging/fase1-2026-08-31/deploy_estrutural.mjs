import fs from 'node:fs';
import { auth, getMaestro, HOST } from './dm.mjs';

const NEW_PY = fs.readFileSync('parse_app.new.py', 'utf8').replace(/\r\n/g, '\n');
const BASE_PY = fs.readFileSync('parse_app.base.py', 'utf8').replace(/\r\n/g, '\n');
const TPL_B64 = fs.readFileSync('_template_b64.txt', 'utf8').trim();

const t = await auth();
const mm = await getMaestro(t, '008238');
const V0 = mm.TMaestro.Versao;
const fluxo = JSON.parse(mm.TMaestro.Fluxo);
console.log('LIVE NEXO v' + V0, '| blocos', fluxo.config.length, '| constants', fluxo.constants.length, '| Fluxo JSON', JSON.stringify(fluxo).length);

const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const dir = '../backups/' + stamp + '-PRE-ESTRUTURAL';
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(dir + '/8238-NEXO_Master.json', JSON.stringify(mm, null, 1));
console.log('backup ->', dir);

const norm = s => s.replace(/\r\n/g, '\n');
const app = fluxo.config.find(b => b.name === 'PARSE_App');
if (norm(app.jsonata) !== BASE_PY) {
  fs.writeFileSync(dir + '/LIVE-parse_app-divergente.py', app.jsonata);
  throw new Error('PARSE_App ao vivo != parse_app.base.py (v57). Abortado.');
}

// confere que o template guardado bate com a constante viva (nao vamos perder nada)
const cst = fluxo.constants.find(c => c.key === 'CST_FORM_TEMPLATE_LZSS');
if (!cst) throw new Error('CST_FORM_TEMPLATE_LZSS nao existe (ja movido?)');
if (cst.value !== TPL_B64) throw new Error('template guardado (_template_b64.txt) != constante viva. Rode _store_template.mjs de novo.');

const sig0 = JSON.stringify(fluxo.config.map(b => b.name));
const tree0 = fluxo.tree;
const plus0 = (JSON.stringify(fluxo).match(/\+/g) || []).length;

// ---- aplica ----
app.jsonata = NEW_PY;
fluxo.constants = fluxo.constants.filter(c => c.key !== 'CST_FORM_TEMPLATE_LZSS');
const pc = fluxo.config.find(b => b.name === 'PARSE_Config');
const before = pc.jsonata;
pc.jsonata = pc.jsonata
  .replace(/,\s*\n\s*"form_template_lzss":\s*\{\{CST_FORM_TEMPLATE_LZSS\}\}/, '')
  .replace(/"form_template_lzss":\s*\{\{CST_FORM_TEMPLATE_LZSS\}\}\s*,?\s*\n/, '');
if (pc.jsonata === before) throw new Error('nao consegui remover form_template_lzss do PARSE_Config');
JSON.parse(pc.jsonata.replace(/\{\{[^}]+\}\}/g, '"x"')); // PARSE_Config continua JSON valido apos substituicao

const checks = {
  'blocos iguais': JSON.stringify(fluxo.config.map(b => b.name)) === sig0,
  'tree igual': fluxo.tree === tree0,
  'CST_FORM_TEMPLATE_LZSS removida': !fluxo.constants.some(c => c.key === 'CST_FORM_TEMPLATE_LZSS'),
  'constants agora': fluxo.constants.length,
  'PARSE_Config sem template': !pc.jsonata.includes('CST_FORM_TEMPLATE_LZSS'),
  'PARSE_App marker': NEW_PY.startsWith('#python,response!'),
  'PARSE_App fim': NEW_PY.trimEnd().endsWith('response = portal_rc_app(memoria)'),
};
console.log(checks);
if (checks['blocos iguais'] !== true || checks['tree igual'] !== true || checks['CST_FORM_TEMPLATE_LZSS removida'] !== true || checks['PARSE_Config sem template'] !== true || !checks['PARSE_App marker'] || !checks['PARSE_App fim']) {
  throw new Error('sanidade falhou');
}

const fjson = JSON.stringify(fluxo);
const plus1 = (fjson.match(/\+/g) || []).length;
console.log('Fluxo JSON', JSON.stringify(JSON.parse(mm.TMaestro.Fluxo)).length, '->', fjson.length, '| "+" ', plus0, '->', plus1);

if (process.argv[2] !== '--apply') { console.log('\nDRY-RUN. --apply para gravar.'); process.exit(0); }

const fb64 = Buffer.from(encodeURIComponent(fjson), 'utf8').toString('base64');
const body = 'Dados=' + encodeURIComponent(JSON.stringify({ TMaestro: { Chave: '008238', Fluxo: fb64, Panel: 'FluxoMConstrutor' } })) + '&Menu=FluxoMConstrutor&App=Ticket';
console.log('body bytes', Buffer.byteLength(body, 'utf8'));
for (let i = 1; i <= 8; i++) {
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
  const txt = await r.text();
  console.log(JSON.stringify({ attempt: i, status: r.status, body: txt.slice(0, 120) }));
  if (r.status === 200 && !/erro/i.test(txt)) { console.log('OK'); break; }
  if (i < 8) await new Promise(s => setTimeout(s, 3500));
}
