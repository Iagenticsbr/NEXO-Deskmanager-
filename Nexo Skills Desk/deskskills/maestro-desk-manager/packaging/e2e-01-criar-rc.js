#!/usr/bin/env node
/* Teste E2E (Plano B) - Passo 1: cria a RC de teste direto na Table RC_Compras
 * (sem passar pelo formulario, pra nao gerar chamado real), rotulada [TESTE E2E]
 * pra ser facil de identificar/limpar depois. O resto do fluxo (aprovacao em diante)
 * roda pela tela real no navegador. */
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

  const stamp = Date.now();
  const rcCode = 'RC-TESTE-E2E-' + stamp;
  const rcRow = {
    Chave: '',
    Campo26: rcCode,
    Campo27: '[TESTE E2E] Notebook Dell Latitude 14" para renovacao de parque de TI',
    Campo28: '2',
    Campo29: 'Media',
    Campo30: '8500',
    Campo31: 'TI-E2E',
    Campo32: 'Teste E2E Real',
    Campo33: 'Aberto',
    Campo51: 'deskmanager@meajuda.ai',
  };
  const putRc = await fetch(host + '/TablesMaestro1', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: rcRow }) });
  const chaveRc = (await putRc.text()).trim().replace(/^"|"$/g, '');
  console.log('RC de teste criada:');
  console.log('  Codigo (Chaverc):', rcCode);
  console.log('  Chave (linha):', chaveRc);
  console.log('  Item:', rcRow.Campo27);
  console.log('  Valor:', rcRow.Campo30, '| Centro de custo:', rcRow.Campo31);
  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'e2e-state.json'), JSON.stringify({ rcCode, chaveRc, stamp }, null, 2));
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
