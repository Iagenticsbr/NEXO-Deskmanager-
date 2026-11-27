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
(async () => {
  const env = readEnv();
  const state = JSON.parse(fs.readFileSync(path.join(SKILL_DIR, 'packaging', 'demo-state.json'), 'utf8'));
  const url = 'https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8162.A7h0Y5TLseFdfD8KPR3IzpUGyKkeDfGLMFUromEZuBp2ag2nt6Irgx9nBP4RhCTZ';
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ acao: 'Aprovar', chave: state.rcCode, aprovador: 'Beatriz Nunes' }) });
  console.log(await r.text());
})();
