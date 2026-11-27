#!/usr/bin/env node
/* Confere quantas contas SMTP existem na Table 4 (Email_Configuracoes) e seus Id_uso,
 * SEM nunca imprimir senha/usuario/host reais - so metadados (chave, id_uso, se campos
 * essenciais estao preenchidos ou vazios). */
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

  const r4 = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: { ...H }, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const d4 = await r4.json();
  const rows4 = (d4 || {}).root || [];
  console.log(`Table 4 (Email_Configuracoes): ${rows4.length} linha(s)`);
  for (const row of rows4) {
    console.log(`  Chave=${row.Chave} Id_uso(Campo26)="${row.Campo26}" host_preenchido=${!!row.Campo27} senha_preenchida=${!!row.Campo28} usuario_preenchido=${!!row.Campo29} from_preenchido=${!!row.Campo30} porta=${row.Campo1 || '(vazio)'}`);
  }

  const r5 = await fetch(host + '/TablesMaestro5/lista', { method: 'POST', headers: { ...H }, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const d5 = await r5.json();
  const rows5 = (d5 || {}).root || [];
  console.log(`\nTable 5 (Config_Alcada_RC): ${rows5.length} linha(s)`);
  for (const row of rows5) {
    console.log(`  Chave=${row.Chave} email_notificacao_ativo(Campo34)="${row.Campo34}" smtp_host_preenchido(Campo35)=${!!row.Campo35} smtp_usuario_preenchido(Campo37)=${!!row.Campo37} smtp_senha_preenchida(Campo38)=${!!row.Campo38} smtp_remetente_preenchido(Campo39)=${!!row.Campo39} porta(Campo4)="${row.Campo4}" notificar_cancelada(Campo40)="${row.Campo40}" notificar_devolvida(Campo41)="${row.Campo41}"`);
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
