import fs from 'node:fs';
import { auth, HOST } from './dm.mjs';

const ROUTER = fs.readFileSync('router.py', 'utf8').replace(/\r\n/g, '\n');
const t = await auth();
const H = { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };

// ---- se ja existe, reaproveita ----
const lst = await fetch(HOST + '/Maestro/lista', {
  method: 'POST', headers: H,
  body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo Catalogo', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false',
});
let chave = ((await lst.json()).root || []).find(m => m.Nome === 'Nexo Catalogo')?.Chave;

if (!chave) {
  const dados = { TMaestro: { Chave: '', UrlIcone: '', Fluxo: '', Modal: 'S', ChaveBackup: '', Nome: 'Nexo Catalogo', Descricao: 'Catalogo de materiais/produtos (master data) - busca e importacao em lote. Alimenta o formulario de abertura de RC.', PermPerf: [''] }, TMaestroConstante: [] };
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=Maestro&App=Panel' });
  const txt = await r.text();
  console.log('criar maestro ->', r.status, txt.slice(0, 120));
  const m = txt.match(/\}(\d+)\s*$/);
  if (!m) throw new Error('nao consegui extrair a chave: ' + txt);
  chave = m[1];
}
chave = String(chave).padStart(6, '0');
console.log('Maestro Nexo Catalogo:', chave);

// ---- Fluxo ----
const fluxo = {
  config: [
    { name: 'BEGIN_init', response_model: [] },
    { name: 'PARSE_Router', jsonata: ROUTER, response_model: {} },
  ],
  tree: 'BEGIN_init;BEGIN_init.PARSE_Router;',
  constants: [],
  cron: ['CRON_comprai_auth'],
};
const fjson = JSON.stringify(fluxo);
const fb64 = Buffer.from(encodeURIComponent(fjson), 'utf8').toString('base64');
const dados2 = JSON.stringify({ TMaestro: { Chave: chave, Fluxo: fb64, Panel: 'FluxoMConstrutor' } });
const body2 = 'Dados=' + encodeURIComponent(dados2) + '&Menu=FluxoMConstrutor&App=Ticket';
console.log('fluxo body bytes', Buffer.byteLength(body2, 'utf8'));

for (let i = 1; i <= 3; i++) {
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: H, body: body2 });
  const txt = await r.text();
  console.log(JSON.stringify({ attempt: i, status: r.status, body: txt.slice(0, 160) }));
  if (r.status === 200 && !/erro/i.test(txt)) break;
  if (i < 3) await new Promise(s => setTimeout(s, 3000));
}

// ---- releitura: webhook + blocos ----
const rd = await fetch(HOST + '/Maestro', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave })) + '&Origem=Construtor&App=Ticket' });
const mm = await rd.json();
const ff = JSON.parse(mm.TMaestro.Fluxo);
console.log('\nv' + mm.TMaestro.Versao, '| blocos', ff.config.map(b => b.name).join(', '), '| cron', ff.cron);
console.log('Token (POST webhook):', mm.TMaestro.Token);
console.log('TokenGet (GET):', mm.TMaestro.TokenGet);
fs.writeFileSync('maestro-info.json', JSON.stringify({ chave, token: mm.TMaestro.Token, tokenGet: mm.TMaestro.TokenGet, versao: mm.TMaestro.Versao }, null, 1));
