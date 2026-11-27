#!/usr/bin/env node
/*
 * verify-live.js - Confere ao vivo, contra o ambiente do .env, os pontos tratados
 * na sessão 2026-08-12: rótulo do Embed 000004, resolução de CST_TABLE_RC_URL (8238)
 * e resolução do Cron novo (CRON_comprai_auth) nos Maestros já migrados.
 *
 * Uso: node verify-live.js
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

async function debugBlock(webhookUrl, blockName) {
  await fetch(webhookUrl + '&realtime=9', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  await new Promise((r) => setTimeout(r, 1200));
  const logUrl = webhookUrl.replace(/\/\?token=/, '/config.log?realtime=9&token=');
  const resp = await fetch(logUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ fluxo: blockName }) });
  return resp.text();
}

const CRON_MIGRADOS = { '8451': 'RFQ_Sourcing', '8474': 'RFQ_PortalFornecedor', '8197': 'Spend_Analysis', '8276': 'Configuracoes_RC' };
const CRON_PENDENTES = { '8238': 'NEXO_Master', '8195': 'RFQ_Agent', '8495': 'RFQ_Operacoes', '8162': 'Alcada_Requisicoes' };

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);

  console.log('=== 1) Embed 000004 (rótulo "Nexo") ===');
  const eResp = await fetch(host + '/EmbedMaestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body: 'Chave=000004&OrigemID=&App=Panel' });
  const eData = await eResp.json();
  console.log(`  Titulo: "${eData.TEmbedMaestro.Titulo}" | NomeAbaOper: "${eData.TEmbedMaestro.NomeAbaOper}"`, eData.TEmbedMaestro.Titulo === 'Nexo' ? '-> OK' : '-> AINDA NÃO É "Nexo"');

  async function getWebhook(chave) {
    const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave.padStart(6, '0') })) + '&Origem=Construtor&App=Ticket';
    const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
    const data = await resp.json();
    return data.TMaestro.Token;
  }

  console.log('\n=== 2) CST_TABLE_RC_URL (Maestro 8238) ===');
  const url8238 = await getWebhook('8238');
  const log8238 = await debugBlock(url8238, 'PARSE_Config');
  const m = log8238.match(/"table_url":\s*"([^"]+)"/);
  console.log(`  table_url resolvido: ${m ? m[1] : '(não achou no log)'}`, m && m[1].includes('TablesMaestro1') ? '-> OK' : '-> CONFERIR');

  console.log('\n=== 3) Cron CRON_comprai_auth — Maestros já migrados ===');
  for (const [chave, nome] of Object.entries(CRON_MIGRADOS)) {
    const url = await getWebhook(chave);
    const log = await debugBlock(url, 'PARSE_Authorization');
    const ok = /"Authorization":\s*"[^"]{10,}"/.test(log) && log.includes('CRON_comprai_auth');
    console.log(`  ${nome} (${chave}):`, ok ? 'token resolvido, cron novo -> OK' : `PROBLEMA -> ${log.slice(0, 200)}`);
  }

  console.log('\n=== 4) Maestros ainda pendentes de migração de Cron (esperado: continuam no Cron antigo) ===');
  for (const [chave, nome] of Object.entries(CRON_PENDENTES)) {
    const url = await getWebhook(chave);
    const log = await debugBlock(url, 'PARSE_Authorization');
    const usaAntigo = log.includes('CRON_access_token_Ronaldo');
    const usaNovo = log.includes('CRON_comprai_auth');
    console.log(`  ${nome} (${chave}):`, usaNovo ? 'já migrado para CRON_comprai_auth' : (usaAntigo ? 'ainda no Cron antigo (esperado)' : 'não achou referência de cron no log deste bloco'));
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
