#!/usr/bin/env node
/* Bateria de testes da Parte C do plano: consolidacao SMTP (8276) + fallback de
 * notificacao interna (8162). Roda contra o ambiente real via webhook, sem usar
 * dados de clientes reais para o teste de aprovacao. Nunca imprime senha. */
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
async function callAcao(webhookUrl, payload) {
  const resp = await fetch(webhookUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  const txt = await resp.text();
  try { return JSON.parse(txt); } catch (e) { return { _raw: txt }; }
}

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);
  const H = { Authorization: token, 'Content-Type': 'application/json' };

  const url8276 = await getWebhook(host, token, '8276');

  console.log('=== Teste 1: Carregar config 8276 ===');
  const r1 = await callAcao(url8276, { acao: 'CarregarConfigAlcada' });
  const cfg1 = JSON.parse(r1.cfg_json || '{}');
  console.log('  ok:', r1.ok, '| senha_definida:', r1.senha_definida, '| host:', cfg1.Campo35, '| usuario:', cfg1.Campo37, '| from:', cfg1.Campo39, '| porta:', cfg1.Campo4);

  const r4antes = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const d4antes = (await r4antes.json()).root || [];
  const linhaAntes = d4antes.find(x => String(x.Campo26 || '').trim() === 'RC_SMTP') || {};
  console.log('  Table4 RC_SMTP antes (metadados): from=', linhaAntes.Campo30, '| host=', linhaAntes.Campo27);

  console.log('\n=== Teste 2: Salvar alteracao reversivel (remetente) via CASE_SalvarConfigAlcada ===');
  const remetenteOriginal = linhaAntes.Campo30 || '';
  const remetenteTeste = remetenteOriginal; // nao mudar de verdade o valor - so reenviar o mesmo, prova que o caminho de escrita funciona
  const r2 = await callAcao(url8276, {
    acao: 'SalvarConfigAlcada', chave: cfg1.Chave || '',
    alcada_categoria_ativo: cfg1.Campo26 || 'N', alcada_categoria_regras: cfg1.Campo27 || '[]',
    alcada_equipe_ativo: cfg1.Campo28 || 'N', alcada_equipe_regras: cfg1.Campo29 || '[]',
    auto_aprovacao_ativo: cfg1.Campo30 === undefined ? 'N' : cfg1.Campo30, auto_valor_limite: cfg1.Campo42 || '0',
    auto_aprovacao_categorias: cfg1.Campo31 || '[]', aprovadores: cfg1.Campo32 || '[]',
    escalonamento_valor_ativo: cfg1.Campo33 || 'N', escalonamento_valor_minimo: cfg1.Campo43 || '0', escalonamento_valor_maximo: cfg1.Campo44 || '0',
    smtp_host: cfg1.Campo35 || '', smtp_porta: cfg1.Campo4 || '587', smtp_seguranca: 'TLS',
    smtp_usuario: cfg1.Campo37 || '', smtp_senha: '', smtp_remetente: remetenteTeste,
  });
  console.log('  resposta salvar:', JSON.stringify(r2).slice(0, 200));

  const r4depois = await fetch(host + '/TablesMaestro4/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const d4depois = (await r4depois.json()).root || [];
  const linhaDepois = d4depois.find(x => String(x.Campo26 || '').trim() === 'RC_SMTP') || {};
  console.log('  Table4 RC_SMTP depois: from=', linhaDepois.Campo30, '| host=', linhaDepois.Campo27, '| senha ainda preenchida:', !!linhaDepois.Campo28);
  console.log('  Table4 nao duplicou linha?', d4depois.filter(x => String(x.Campo26 || '').trim() === 'RC_SMTP').length === 1);

  const r5depois = await fetch(host + '/TablesMaestro5/lista', { method: 'POST', headers: H, body: JSON.stringify({ Pesquisa: '', Ativo: '1' }) });
  const d5depois = (await r5depois.json()).root || [];
  console.log('  Table5 ainda com 1 linha (alcada nao afetada)?', d5depois.length === 1);

  console.log('\n=== Teste 3: Enviar e-mail de teste com dados reais ===');
  const r3 = await callAcao(url8276, {
    acao: 'EnviarEmailTeste', smtp_host: linhaDepois.Campo27, smtp_porta: linhaDepois.Campo1 || '587',
    smtp_seguranca: 'TLS', smtp_usuario: linhaDepois.Campo29, smtp_senha: '', smtp_remetente: linhaDepois.Campo30,
  });
  console.log('  resposta:', JSON.stringify(r3).slice(0, 200));
  console.log('  OBS: smtp_senha vazio no teste direto via webhook (nao consigo ler a senha real) - erro esperado aqui; teste real de envio deve ser feito pela TELA (que reusa LOADED_SMTP_SENHA).');

  console.log('\n=== Teste 4: Envio com campos vazios -> erro preenchido, sem tentar SMTP ===');
  const r4 = await callAcao(url8276, { acao: 'EnviarEmailTeste', smtp_host: '', smtp_usuario: '', smtp_senha: '' });
  console.log('  resposta:', JSON.stringify(r4).slice(0, 200));

  console.log('\n=== Estado da Table 4 preservado (from/host inalterados) ===');
  console.log('  from bateu com o original?', linhaDepois.Campo30 === remetenteOriginal);
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
