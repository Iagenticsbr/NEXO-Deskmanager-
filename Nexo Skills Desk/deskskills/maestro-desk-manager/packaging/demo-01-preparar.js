#!/usr/bin/env node
/* Prepara o cenario de demo comercial: cria uma RC realista (item com nome limpo,
 * codigo com prefixo DEMO- so pra rastreio/limpeza posterior). */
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
  const rcCode = 'RC-DEMO-' + stamp;
  const rcRow = {
    Chave: '', Campo26: rcCode, Campo27: 'Notebooks Dell Latitude 14" para renovacao de parque de TI',
    Campo28: '15', Campo29: 'Media', Campo30: '67500', Campo31: 'TI-Infraestrutura', Campo33: 'Aberto',
    Campo32: 'Marina Alves', Campo51: 'deskmanager@meajuda.ai',
  };
  const putRc = await fetch(host + '/TablesMaestro1', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: rcRow }) });
  const chaveRc = (await putRc.text()).trim().replace(/^"|"$/g, '');
  console.log('RC de demo criada:');
  console.log('  Codigo:', rcCode, '| Chave:', chaveRc);
  console.log('  Item:', rcRow.Campo27);
  console.log('  Valor:', rcRow.Campo30, '| Qtd:', rcRow.Campo28);

  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'demo-state.json'), JSON.stringify({ rcCode, chaveRc, stamp }, null, 2));
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
