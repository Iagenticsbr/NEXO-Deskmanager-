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
  const r = await fetch(host + '/Usuarios/lista', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/json' }, body: JSON.stringify({ Pesquisa: 'Ronaldo', Ativo: '1' }) });
  console.log(await r.text());
  const r2 = await fetch(host + '/Usuarios/lista', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/json' }, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const j2 = await r2.json();
  console.log('total usuarios:', j2.total, 'primeiros 5:', (j2.root||[]).slice(0,5).map(u=>({Chave:u.Chave,Nome:u.Nome,Email:u.Email})));
})();
