#!/usr/bin/env node
/* Limpa os dados de demo comercial (RC-DEMO-*, RFQ espelho, convites, propostas, OC, FUP). */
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
  const state = JSON.parse(fs.readFileSync(path.join(SKILL_DIR, 'packaging', 'demo-state.json'), 'utf8'));
  const rcCode = state.rcCode;
  const rfqCode = rcCode.replace('RC-DEMO-', 'RFQ-DEMO-');

  // 1) Propostas (Table 7)
  const r7 = await fetch(host + '/TablesMaestro7/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const props = ((await r7.json()).root || []).filter((x) => String(x.Campo26) === rfqCode);
  for (const p of props) {
    await fetch(host + '/TablesMaestro7', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(p.Chave) }) });
    console.log('Proposta removida, Chave =', p.Chave);
  }

  // 2) Convites/fornecedores da RFQ (Table 6)
  const r6 = await fetch(host + '/TablesMaestro6/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const convites = ((await r6.json()).root || []).filter((x) => String(x.Campo26) === rfqCode);
  for (const c of convites) {
    await fetch(host + '/TablesMaestro6', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(c.Chave) }) });
    console.log('Convite removido, Chave =', c.Chave);
  }

  // 3) OC (Table 11)
  const r11 = await fetch(host + '/TablesMaestro11/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const ocs = ((await r11.json()).root || []).filter((x) => String(x.Campo27 || x.Campo26) === rfqCode || String(x.Campo26) === rfqCode);
  for (const oc of ocs) {
    await fetch(host + '/TablesMaestro11', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(oc.Chave) }) });
    console.log('OC removida, Chave =', oc.Chave);
  }

  // 4) RFQ espelho (Table 3)
  const r3 = await fetch(host + '/TablesMaestro3/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const rfqs = ((await r3.json()).root || []).filter((x) => String(x.Campo27) === rfqCode);
  for (const rfq of rfqs) {
    await fetch(host + '/TablesMaestro3', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(rfq.Chave) }) });
    console.log('RFQ espelho removida, Chave =', rfq.Chave);
  }

  // 5) FUP (Table 10)
  const r10 = await fetch(host + '/TablesMaestro10/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const fups = ((await r10.json()).root || []).filter((x) => String(x.Campo26) === rfqCode);
  for (const f of fups) {
    await fetch(host + '/TablesMaestro10', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(f.Chave) }) });
  }
  console.log('Eventos de FUP removidos:', fups.length);

  // 6) RC (Table 1)
  await fetch(host + '/TablesMaestro1', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(state.chaveRc) }) });
  console.log('RC removida, Chave =', state.chaveRc);

  // 7) apagar estado local
  fs.unlinkSync(path.join(SKILL_DIR, 'packaging', 'demo-state.json'));
  console.log('\nLimpeza concluida.');
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
