#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const SKILL_DIR = path.join(__dirname, '..');

function readEnv() {
  const raw = fs.readFileSync(path.join(SKILL_DIR, '.env'), 'utf8');
  return raw.split('\n').reduce((a, l) => {
    const [k, ...v] = l.split('=');
    if (k && k.trim()) a[k.trim()] = v.join('=').trim();
    return a;
  }, {});
}
async function auth(env) {
  const resp = await fetch('https://api.desk.ms/Login/autenticar', {
    method: 'POST',
    headers: { Authorization: env.DESKMANAGER_OPERADOR_KEY, 'Content-Type': 'application/json' },
    body: JSON.stringify({ PublicKey: env.DESKMANAGER_AMBIENTE_KEY }),
  });
  return JSON.parse(await resp.text());
}
async function debugBlock(webhookUrl, blockName) {
  await fetch(webhookUrl + '&realtime=9', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  await new Promise((r) => setTimeout(r, 1500));
  const logUrl = webhookUrl.replace(/\/\?token=/, '/config.log?realtime=9&token=');
  const resp = await fetch(logUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ fluxo: blockName }) });
  return resp.text();
}

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);

  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: '008238' })) + '&Origem=Construtor&App=Ticket';
  const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
  const data = await resp.json();
  const fluxo = JSON.parse(data.TMaestro.Fluxo);
  console.log('Versao atual:', data.TMaestro.Versao);
  console.log('cron array:', fluxo.cron);
  console.log('contem CRON_access_token_Ronaldo no texto?', JSON.stringify(fluxo).includes('CRON_access_token_Ronaldo'));
  console.log('contem CRON_comprai_auth no texto?', JSON.stringify(fluxo).includes('CRON_comprai_auth'));

  const blocosComCron = fluxo.config.filter(b => JSON.stringify(b).includes('CRON_comprai_auth')).map(b => b.name);
  console.log('blocos que referenciam CRON_comprai_auth:', blocosComCron);

  const webhook = data.TMaestro.Token;
  for (const nomeBloco of blocosComCron.slice(0, 3)) {
    const log = await debugBlock(webhook, nomeBloco);
    console.log(`\n--- log ao vivo do bloco ${nomeBloco} ---`);
    console.log(log.slice(0, 500));
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
