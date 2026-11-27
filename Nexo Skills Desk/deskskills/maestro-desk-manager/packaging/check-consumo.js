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
  const H = { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: '', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false';
  const r = await fetch(host + '/Maestro/lista', { method: 'POST', headers: H, body });
  const j = await r.json();
  console.log('rodape:', j.rodape);
  console.log('total maestros:', j.total);
})();
