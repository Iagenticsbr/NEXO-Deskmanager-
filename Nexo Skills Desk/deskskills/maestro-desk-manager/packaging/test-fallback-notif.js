#!/usr/bin/env node
/* Teste 5/6 da Parte C (v2 - le a resposta direta do webhook, mais confiavel que
 * /config.log). Simula Table 4 sem a linha RC_SMTP, aprova uma RC de teste
 * descartavel, confirma que o fallback de notificacao interna disparou (terminal
 * da arvore deve ser PARSE_Notificar_Interno_Aprovado, nao HTTP_Aviso_de_Aprovado),
 * depois reverte a linha Id_uso e limpa os dados de teste. Nunca imprime senha. */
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

  const r4 = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const rows4 = (await r4.json()).root || [];
  const linhaSmtp = rows4.find((x) => String(x.Campo26 || '').trim() === 'RC_SMTP');
  if (!linhaSmtp) throw new Error('linha RC_SMTP nao encontrada - abortando teste por seguranca');
  console.log('Linha RC_SMTP encontrada, Chave=', linhaSmtp.Chave, '- zerando host/usuario/senha/remetente temporariamente (Id_uso continua RC_SMTP)...');
  const putVazio = await fetch(host + '/TablesMaestro4', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: { ...linhaSmtp, Campo27: '', Campo28: '', Campo29: '', Campo30: '' } }) });
  console.log('  zerar status:', putVazio.status);

  let chaveRc = null;
  try {
    const stamp = Date.now();
    const rcRow = {
      Chave: '', Campo26: 'RC-TESTE-FALLBACK-' + stamp, Campo27: '[TESTE FALLBACK SMTP] item descartavel',
      Campo28: '1', Campo29: 'Baixa', Campo30: '10', Campo31: 'CC-TESTE', Campo33: 'Aberto',
      Campo32: 'Teste Fallback Automatizado', Campo51: 'deskmanager@meajuda.ai',
    };
    const putRc = await fetch(host + '/TablesMaestro1', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: rcRow }) });
    chaveRc = (await putRc.text()).trim().replace(/^"|"$/g, '');
    console.log('\nRC de teste criada, Chave=', chaveRc);

    const url8162 = await getWebhook(host, token, '8162');
    console.log('\nChamando webhook 8162 acao=Aprovar diretamente...');
    const respAprovar = await fetch(url8162, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ acao: 'Aprovar', chave: rcRow.Campo26, aprovador: 'Teste Automatizado' }),
    });
    const textoResposta = await respAprovar.text();
    console.log('Resposta do webhook (terminal da arvore):', textoResposta.slice(0, 500));

    const pareceNotificacaoInterna = /"ok":\s*"[SN]"/.test(textoResposta) && !textoResposta.toLowerCase().includes('smtp');
    console.log('\nParece ter caido no bloco de notificacao interna (não no SMTP)?', pareceNotificacaoInterna);

    const r3 = await fetch(host + '/TablesMaestro3/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: rcRow.Campo26, Ativo: '1' }) });
    const rfqRows = ((await r3.json()).root || []).filter((x) => String(x.Campo26) === rcRow.Campo26);
    for (const rfq of rfqRows) {
      await fetch(host + '/TablesMaestro3', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: String(rfq.Chave) }) });
      console.log('RFQ espelho removida, Chave=', rfq.Chave);
    }
  } finally {
    if (chaveRc) {
      await fetch(host + '/TablesMaestro1', { method: 'DELETE', headers: H, body: JSON.stringify({ Chave: chaveRc }) });
      console.log('RC de teste removida, Chave=', chaveRc);
    }
    const putRevert = await fetch(host + '/TablesMaestro4', { method: 'PUT', headers: H, body: JSON.stringify({ TTableMaestro: linhaSmtp }) });
    console.log('\nCredenciais originais restauradas (Chave', linhaSmtp.Chave, '), status:', putRevert.status);
    await new Promise((r) => setTimeout(r, 500));
    const r4check = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
    const txtCheck = await r4check.text();
    let rows4check = [];
    try { rows4check = (JSON.parse(txtCheck) || {}).root || []; } catch (e) { console.log('  (verificacao final: resposta nao-JSON, ver texto bruto abaixo)'); console.log('  ', txtCheck.slice(0, 200)); }
    const linhaFinal = rows4check.find((x) => String(x.Campo26 || '').trim() === 'RC_SMTP');
    console.log('Confirmacao: linha RC_SMTP com host/usuario/from preenchidos de novo?', !!(linhaFinal && linhaFinal.Campo27 && linhaFinal.Campo29 && linhaFinal.Campo30));
  }
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
