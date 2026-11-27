#!/usr/bin/env node
/* Limpa os dados de teste gerados na verificacao de anexos + IA (Partes A-D do plano):
 * RC, RFQ espelho, convite, proposta (+arquivos), template de teste, eventos de FUP. */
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
  const state = JSON.parse(fs.readFileSync(path.join(SKILL_DIR, 'packaging', 'test-anexo-state.json'), 'utf8'));

  // 1) proposta (arquivos junto, via delete de linha)
  const r7 = await fetch(host + '/TablesMaestro7/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: state.rfqCode, Ativo: '1' }) });
  const props = ((await r7.json()).root || []).filter((x) => String(x.Campo26) === state.rfqCode);
  for (const p of props) {
    await fetch(host + '/TablesMaestro7', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(p.Chave) }) });
    console.log('Proposta removida, Chave =', p.Chave);
  }

  // 2) convite
  await fetch(host + '/TablesMaestro6', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(state.chaveConvite) }) });
  console.log('Convite removido, Chave =', state.chaveConvite);

  // 3) RFQ espelho
  const r3 = await fetch(host + '/TablesMaestro3/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: state.rfqCode, Ativo: '1' }) });
  const rfqs = ((await r3.json()).root || []).filter((x) => String(x.Campo27) === state.rfqCode);
  for (const rfq of rfqs) {
    await fetch(host + '/TablesMaestro3', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(rfq.Chave) }) });
    console.log('RFQ espelho removida, Chave =', rfq.Chave);
  }

  // 4) RC
  await fetch(host + '/TablesMaestro1', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(state.chaveRc) }) });
  console.log('RC removida, Chave =', state.chaveRc);

  // 5) eventos de FUP desta RFQ
  const r10 = await fetch(host + '/TablesMaestro10/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: state.rfqCode, Ativo: '1' }) });
  const fups = ((await r10.json()).root || []).filter((x) => String(x.Campo26) === state.rfqCode);
  for (const f of fups) {
    await fetch(host + '/TablesMaestro10', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(f.Chave) }) });
  }
  console.log('Eventos de FUP removidos:', fups.length);

  // 6) template de teste "teste"
  const r9 = await fetch(host + '/TablesMaestro9/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: 'teste', Ativo: '1' }) });
  const tpls = ((await r9.json()).root || []).filter((x) => x.Campo26 === 'teste');
  for (const t of tpls) {
    await fetch(host + '/TablesMaestro9', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(t.Chave) }) });
    console.log('Template de teste removido, Chave =', t.Chave);
  }

  // 7) apagar os arquivos locais de estado/token
  for (const f of ['test-anexo-state.json', 'test-anexo-token.txt']) {
    const p = path.join(SKILL_DIR, 'packaging', f);
    if (fs.existsSync(p)) fs.unlinkSync(p);
  }
  console.log('\nLimpeza concluida.');
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
