import fs from 'node:fs';
import { auth, getMaestro, HOST } from './dm.mjs';

const NEW_PY = fs.readFileSync('parse_app.new.py', 'utf8');
const BASE_PY = fs.readFileSync('parse_app.base.py', 'utf8');

const t = await auth();
const mm = await getMaestro(t, '008238');
const V0 = mm.TMaestro.Versao;
const fluxo = JSON.parse(mm.TMaestro.Fluxo);
console.log('LIVE NEXO v' + V0, '| blocos', fluxo.config.length, '| constants', fluxo.constants.length);

// backup
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const dir = '../backups/' + stamp + '-PRE-FASE1';
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(dir + '/8238-NEXO_Master.json', JSON.stringify(mm, null, 1));
console.log('backup ->', dir);

const sig0 = JSON.stringify(fluxo.config.map(b => b.name));
const tree0 = fluxo.tree;
const cst0 = JSON.stringify(fluxo.constants.map(c => c.key));
const plus0 = (JSON.stringify(fluxo).match(/\+/g) || []).length;

const app = fluxo.config.find(b => b.name === 'PARSE_App');
if (!app) throw new Error('PARSE_App nao encontrado');

// a base do build precisa bater byte-a-byte com o que esta no ar
const norm = s => s.replace(/\r\n/g, '\n');
if (norm(app.jsonata) !== norm(BASE_PY)) {
  fs.writeFileSync(dir + '/LIVE-parse_app-divergente.py', app.jsonata);
  throw new Error('PARSE_App ao vivo NAO bate com parse_app.base.py — alguem editou. Abortado (ver ' + dir + ').');
}

app.jsonata = NEW_PY;

// sanidade estrutural
const checks = {
  'blocos iguais': JSON.stringify(fluxo.config.map(b => b.name)) === sig0,
  'tree igual': fluxo.tree === tree0,
  'constants iguais': JSON.stringify(fluxo.constants.map(c => c.key)) === cst0,
  'marker ok': NEW_PY.startsWith('#python,response!'),
  'termina ok': NEW_PY.trimEnd().endsWith('response = portal_rc_app(memoria)'),
  'sem classificar_requisicao': !NEW_PY.includes('classificar_requisicao'),
  'tem validar_requisicao': NEW_PY.includes('def validar_requisicao'),
  'tem calcular_alcada': NEW_PY.includes('def calcular_alcada'),
};
console.log(checks);
if (Object.values(checks).some(v => !v)) throw new Error('sanidade falhou');

if (process.argv[2] !== '--apply') {
  console.log('\nDRY-RUN. Rode com --apply para gravar. (base confere, sanidade ok)');
  process.exit(0);
}

const fjson = JSON.stringify(fluxo);
const plus1 = (fjson.match(/\+/g) || []).length;
console.log('contagem de "+": antes', plus0, '| depois', plus1);
const fb64 = Buffer.from(encodeURIComponent(fjson), 'utf8').toString('base64');
const dados = JSON.stringify({ TMaestro: { Chave: '008238', Fluxo: fb64, Panel: 'FluxoMConstrutor' } });
const body = 'Dados=' + encodeURIComponent(dados) + '&Menu=FluxoMConstrutor&App=Ticket';
console.log('body bytes', Buffer.byteLength(body, 'utf8'));

for (let i = 1; i <= 4; i++) {
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
  const txt = await r.text();
  console.log(JSON.stringify({ attempt: i, status: r.status, body: txt.slice(0, 200) }));
  if (r.status === 200 && !/erro/i.test(txt)) { console.log('OK'); break; }
  if (i < 4) await new Promise(s => setTimeout(s, 3000));
}
