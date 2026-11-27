#!/usr/bin/env node
/* Varre os 8 Maestros do comprAI procurando blocos relacionados a SMTP/Email_Configuracoes,
 * sem trazer o Fluxo inteiro pra fora - so imprime nome do bloco + trecho relevante. */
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

const MAESTROS = { '8238': 'NEXO_Master', '8195': 'RFQ_Agent', '8451': 'RFQ_Sourcing', '8495': 'RFQ_Operacoes', '8474': 'RFQ_PortalFornecedor', '8162': 'Alcada_Requisicoes', '8197': 'Spend_Analysis', '8276': 'Configuracoes_RC' };

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);

  for (const [chave, nome] of Object.entries(MAESTROS)) {
    const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave.padStart(6, '0') })) + '&Origem=Construtor&App=Ticket';
    const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
    const data = await resp.json();
    const fluxo = JSON.parse(data.TMaestro.Fluxo);
    const hits = fluxo.config.filter(b => {
      const s = JSON.stringify(b);
      return /smtp|Email_Config|TablesMaestro4|Id_uso|Notificacoes/i.test(s);
    });
    if (hits.length) {
      console.log(`\n=== ${nome} (${chave}), v${data.TMaestro.Versao} ===`);
      for (const b of hits) {
        const s = JSON.stringify(b);
        console.log(`  bloco: ${b.name} (${s.length} chars)`);
        // imprime so as linhas que mencionam os termos de interesse, com um pouco de contexto
        const raw = b.jsonata || (b.request && JSON.stringify(b.request)) || '';
        const idx = raw.search(/smtp|Email_Config|TablesMaestro4|Id_uso|Notificacoes/i);
        if (idx >= 0) console.log('    trecho:', raw.slice(Math.max(0, idx - 150), idx + 400).replace(/\\n/g, '\n    '));
      }
    }
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
