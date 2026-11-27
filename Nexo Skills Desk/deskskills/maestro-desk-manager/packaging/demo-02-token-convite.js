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

  const state = JSON.parse(fs.readFileSync(path.join(SKILL_DIR, 'packaging', 'demo-state.json'), 'utf8'));

  const r6 = await fetch(host + '/TablesMaestro6/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: state.rcCode, Ativo: '1' }) });
  const rows = ((await r6.json()).root || []);
  console.log(JSON.stringify(rows, null, 2));
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
