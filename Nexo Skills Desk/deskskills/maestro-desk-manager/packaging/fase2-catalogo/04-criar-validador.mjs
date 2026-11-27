import fs from 'node:fs';
import { auth, HOST } from './dm.mjs';

const PY = fs.readFileSync('validador.py', 'utf8').replace(/\r\n/g, '\n');
const t = await auth();
const H = { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };

const lst = await fetch(HOST + '/Maestro/lista', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo Validacao RC', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false' });
let chave = ((await lst.json()).root || []).find(m => m.Nome === 'Nexo Validacao RC')?.Chave;

if (!chave) {
  const dados = { TMaestro: { Chave: '', UrlIcone: '', Fluxo: '', Modal: 'S', ChaveBackup: '', Nome: 'Nexo Validacao RC', Descricao: 'Valida se uma RC esta pronta para o comprador (1 chamada de IA por RC). Rubrica configuravel em Configuracoes RC. Chamado pelo formulario de abertura de RC.', PermPerf: [''] }, TMaestroConstante: [] };
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=Maestro&App=Panel' });
  const txt = await r.text();
  console.log('criar ->', r.status, txt.slice(0, 120));
  chave = (txt.match(/\}(\d+)\s*$/) || [])[1];
  if (!chave) throw new Error('sem chave: ' + txt);
}
chave = String(chave).padStart(6, '0');
console.log('Maestro Nexo Validacao RC:', chave);

const fluxo = {
  config: [
    { name: 'BEGIN_init', response_model: [] },
    { name: 'PARSE_Validador', jsonata: PY, response_model: {} },
  ],
  tree: 'BEGIN_init;BEGIN_init.PARSE_Validador;',
  constants: [],
  cron: ['CRON_comprai_auth'],
};
const fjson = JSON.stringify(fluxo);
const fb64 = Buffer.from(encodeURIComponent(fjson), 'utf8').toString('base64');
const body = 'Dados=' + encodeURIComponent(JSON.stringify({ TMaestro: { Chave: chave, Fluxo: fb64, Panel: 'FluxoMConstrutor' } })) + '&Menu=FluxoMConstrutor&App=Ticket';
console.log('fluxo body bytes', Buffer.byteLength(body, 'utf8'));
for (let i = 1; i <= 3; i++) {
  const r = await fetch(HOST + '/Maestro', { method: 'PUT', headers: H, body });
  const txt = await r.text();
  console.log(JSON.stringify({ attempt: i, status: r.status, body: txt.slice(0, 140) }));
  if (r.status === 200 && !/erro/i.test(txt)) break;
  if (i < 3) await new Promise(s => setTimeout(s, 3000));
}

const rd = await fetch(HOST + '/Maestro', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave })) + '&Origem=Construtor&App=Ticket' });
const mm = await rd.json();
const ff = JSON.parse(mm.TMaestro.Fluxo);
console.log('\nv' + mm.TMaestro.Versao, '| blocos', ff.config.map(b => b.name).join(', '), '| cron', ff.cron);
console.log('webhook:', mm.TMaestro.Token);
fs.writeFileSync('validador-info.json', JSON.stringify({ chave, token: mm.TMaestro.Token, tokenGet: mm.TMaestro.TokenGet }, null, 1));
