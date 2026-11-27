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
(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);
  const H = { Authorization: token, 'Content-Type': 'application/json' };
  const chaves = ['008162', '008276', '008238', '008451', '008495'];
  for (const chave of chaves) {
    const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave })) + '&Origem=Construtor&App=Ticket';
    const r = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
    const j = await r.json();
    console.log(chave, j.TMaestro && j.TMaestro.Nome, '->', j.TMaestro && j.TMaestro.TokenGet);
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
