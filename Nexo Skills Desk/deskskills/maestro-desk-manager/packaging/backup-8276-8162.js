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

const ALVOS = { '8276': 'Configuracoes_RC', '8162': 'Alcada_Requisicoes' };

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const outDir = path.join(SKILL_DIR, 'packaging', 'backups', stamp);
  fs.mkdirSync(outDir, { recursive: true });

  for (const [chave, nome] of Object.entries(ALVOS)) {
    const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave.padStart(6, '0') })) + '&Origem=Construtor&App=Ticket';
    const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
    const data = await resp.json();
    fs.writeFileSync(path.join(outDir, `${chave}-${nome}.json`), JSON.stringify(data.TMaestro, null, 2), 'utf8');
    console.log(`  ${nome} (${chave}): v${data.TMaestro.Versao} salvo`);
  }
  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'backups', 'LATEST-8276-8162'), stamp, 'utf8');
  console.log('Backup em', outDir);
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
