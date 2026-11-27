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
  const r = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const j = await r.json();
  const rows = (j.root || []).map(x => ({ Chave: x.Chave, Id_uso: x.Campo1 || x.Id_uso, campos: Object.keys(x).filter(k=>k.startsWith('Campo')).reduce((a,k)=>{ if (!/senha|password/i.test(k)) a[k]=x[k]; return a; },{}) }));
  console.log(JSON.stringify(rows, null, 2));
})();
