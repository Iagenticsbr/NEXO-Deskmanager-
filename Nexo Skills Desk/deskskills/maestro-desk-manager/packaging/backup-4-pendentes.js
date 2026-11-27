#!/usr/bin/env node
/*
 * backup-4-pendentes.js - Backup fresco do Fluxo (leitura via token de API, sem risco
 * de 413) dos 4 Maestros grandes ainda pendentes de migração de Cron, antes de editar
 * via cookies de sessão do navegador. Não escreve nada no ambiente.
 *
 * Uso: node backup-4-pendentes.js
 */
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

const ALVOS = { '8238': 'NEXO_Master', '8195': 'RFQ_Agent', '8495': 'RFQ_Operacoes', '8162': 'Alcada_Requisicoes' };

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);

  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const outDir = path.join(SKILL_DIR, 'packaging', 'backups', stamp);
  fs.mkdirSync(outDir, { recursive: true });

  const meta = { timestamp: stamp, motivo: 'backup antes de migrar Cron dos 4 Maestros grandes via cookies de sessao', maestros: {} };

  for (const [chave, nome] of Object.entries(ALVOS)) {
    const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave.padStart(6, '0') })) + '&Origem=Construtor&App=Ticket';
    const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
    const data = await resp.json();
    const fluxoJson = data.TMaestro.Fluxo; // leitura: JSON direto (nao base64)
    fs.writeFileSync(path.join(outDir, `${chave}-${nome}.json`), JSON.stringify(data.TMaestro, null, 2), 'utf8');
    const fluxoObj = JSON.parse(fluxoJson);
    const temCronAntigo = JSON.stringify(fluxoObj).includes('CRON_access_token_Ronaldo');
    meta.maestros[chave] = { nome, versao: data.TMaestro.Versao, bytesFluxo: fluxoJson.length, temCronAntigo };
    console.log(`  ${nome} (${chave}): v${data.TMaestro.Versao}, Fluxo ${fluxoJson.length} bytes, cron antigo presente: ${temCronAntigo}`);
  }

  fs.writeFileSync(path.join(outDir, 'meta.json'), JSON.stringify(meta, null, 2), 'utf8');
  // Nao sobrescreve LATEST/LATEST-meta.json (aponta pro backup completo dos 8 Maestros
  // desta mesma sessao) - usa um ponteiro proprio pra nao perder essa referencia.
  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'backups', 'LATEST-4PENDENTES'), stamp, 'utf8');
  console.log('\nBackup salvo em', outDir);
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
