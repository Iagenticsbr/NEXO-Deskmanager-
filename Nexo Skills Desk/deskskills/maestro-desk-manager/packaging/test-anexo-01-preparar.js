#!/usr/bin/env node
/* Teste da Parte B (analise de anexo por IA): prepara RC -> aprovacao -> RFQ ->
 * convite de fornecedor, e devolve o token de acesso pra proposta ser enviada
 * pelo navegador (que ja tem a imagem de teste gerada por canvas). */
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
async function getWebhook(host, token, chave) {
  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave.padStart(6, '0') })) + '&Origem=Construtor&App=Ticket';
  const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
  const data = await resp.json();
  return data.TMaestro.Token;
}

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);
  const H = { Authorization: token, 'Content-Type': 'application/json' };

  const stamp = Date.now();
  const rcCode = 'RC-TESTE-ANEXO-' + stamp;
  const rcRow = {
    Chave: '', Campo26: rcCode, Campo27: '[TESTE ANEXO IA] Notebook Dell Latitude 14"',
    Campo28: '2', Campo29: 'Media', Campo30: '7410', Campo31: 'TI-ANEXO', Campo33: 'Aberto',
    Campo32: 'Teste Anexo IA', Campo51: 'deskmanager@meajuda.ai',
  };
  const putRc = await fetch(host + '/TablesMaestro1', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: rcRow }) });
  const chaveRc = (await putRc.text()).trim().replace(/^"|"$/g, '');
  console.log('RC criada, Chave =', chaveRc, '| Codigo =', rcCode);

  const url8162 = await getWebhook(host, token, '8162');
  const respAprovar = await fetch(url8162, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ acao: 'Aprovar', chave: rcCode, aprovador: 'Teste Anexo IA' }) });
  console.log('Aprovacao:', (await respAprovar.text()).slice(0, 150));

  const rfqCode = rcCode.replace('RC-', 'RFQ-');
  const url8451 = await getWebhook(host, token, '8451');
  const respConvite = await fetch(url8451, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ acao: 'Convidar Fornecedor', tipo: 'mercado', chave_cliente: '', nome: 'Desk Manager Ltda', email: 'deskmanager@meajuda.ai', motivo: 'teste anexo IA', chaveRFQ: rfqCode, chaveRC: rcCode, item: rcRow.Campo27, qtd: rcRow.Campo28 }),
  });
  console.log('Convite:', (await respConvite.text()).slice(0, 200));

  const r6 = await fetch(host + '/TablesMaestro6/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rfqCode, Ativo: '1' }) });
  const conv = ((await r6.json()).root || []).find((x) => String(x.Campo26) === rfqCode);
  if (!conv) throw new Error('convite nao encontrado');
  console.log('Convite encontrado, Chave =', conv.Chave);

  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'test-anexo-state.json'), JSON.stringify({ rcCode, rfqCode, chaveRc, chaveConvite: conv.Chave, stamp }, null, 2));
  fs.writeFileSync(path.join(SKILL_DIR, 'packaging', 'test-anexo-token.txt'), conv.Campo35, 'utf8');
  console.log('\nToken salvo em packaging/test-anexo-token.txt (nao impresso aqui)');
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
