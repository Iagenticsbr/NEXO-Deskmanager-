#!/usr/bin/env node
/*
 * import.js - Recria o sistema comprAI (Tables -> Cron -> Maestros -> Embeds) num
 * ambiente Desk Manager de destino, a partir de um pacote gerado por export.js.
 *
 * IMPORTANTE (leia antes de usar): o modo --apply desta ferramenta ainda NÃO foi
 * exercitado contra um ambiente de destino real (nenhum ambiente de teste estava
 * disponível quando isto foi escrito - ver packaging/README.md). A lógica e a ordem
 * das chamadas seguem fielmente as APIs documentadas em ../SKILL.md e ../references,
 * e o modo --dry-run foi validado. Rode --dry-run primeiro, sempre.
 *
 * Uso:
 *   node import.js --dry-run [--package=out/comprai-pkg-XXX.json]
 *       Só lê o pacote e imprime o plano de criação. Não escreve nada. Não precisa
 *       de credenciais de nenhum ambiente.
 *
 *   TARGET_PREFIXO=xxx TARGET_OPERADOR_KEY=xxx TARGET_AMBIENTE_KEY=xxx \
 *       node import.js --apply [--package=out/comprai-pkg-XXX.json]
 *       Executa de verdade contra o ambiente de destino (credenciais via variável de
 *       ambiente na hora da chamada - nunca gravadas em arquivo).
 */
const fs = require('fs');
const path = require('path');

const OUT_DIR = path.join(__dirname, 'out');

function latestPackage() {
  const files = fs.readdirSync(OUT_DIR).filter((f) => f.startsWith('comprai-pkg-') && f.endsWith('.json'));
  if (!files.length) throw new Error('Nenhum pacote encontrado em ./out — rode export.js primeiro.');
  files.sort();
  return path.join(OUT_DIR, files[files.length - 1]);
}

function parseArgs() {
  const args = process.argv.slice(2);
  const apply = args.includes('--apply');
  const dryRun = args.includes('--dry-run') || !apply;
  const pkgArg = args.find((a) => a.startsWith('--package='));
  const pkgPath = pkgArg ? pkgArg.split('=').slice(1).join('=') : latestPackage();
  return { apply, dryRun, pkgPath };
}

async function auth(prefixo, operadorKey, ambienteKey) {
  const resp = await fetch('https://api.desk.ms/Login/autenticar', {
    method: 'POST',
    headers: { Authorization: operadorKey, 'Content-Type': 'application/json' },
    body: JSON.stringify({ PublicKey: ambienteKey }),
  });
  const raw = await resp.text();
  return JSON.parse(raw);
}

// --- criação de Table ---
async function createTable(host, token, logical, tableDef) {
  const colunas = (tableDef.colunas || []).map((c) => ({ ...c, name: '' })); // força criação (Campo26+ automático)
  const dados = {
    TTableCMaestro: {
      Chave: '',
      Titulo: tableDef.titulo || logical,
      App: 'Panel',
      Anexo: 'N',
      AISearch: '0',
      AIRetorno: '0',
      DispBIs: '0',
      Kanban: '',
      CamposExtras: '',
    },
    // ATENÇÃO: TPerms não foi capturado pelo export.js (o endpoint de leitura de schema
    // usado, POST /TablesCMaestro com só a Chave, não devolve TPerms). Usando um padrão
    // conservador (só Administrador com acesso total) - ajuste depois via Painel ou API
    // se o ambiente de destino tiver perfis diferentes. Ver packaging/README.md.
    TPerms: [{ CodPerfil: '4', criar: 'S', editar: 'S', excluir: 'S', exportar: 'S', tipoview: '0', operador: '', Ex: '0' }],
    TColunas: colunas,
  };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=TablesCMaestro&App=Panel';
  const resp = await fetch(host + '/TablesCMaestro', {
    method: 'PUT',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const raw = await resp.text();
  const novoNumero = Number(raw.replace(/"/g, '').trim());
  if (!novoNumero) throw new Error(`Falha ao criar Table ${logical}: ${raw}`);
  return novoNumero;
}

// --- criação do Cron genérico no destino ---
async function createCron(host, token, cronDef, targetOperadorKey, targetAmbienteKey) {
  const dados = {
    TCronMaestro: {
      Chave: '',
      Nome: cronDef.nome_generico,
      Tipo: String(cronDef.tipo),
      Request: JSON.stringify({
        method: cronDef.request_template.method,
        header: [
          { key: 'Authorization', value: targetOperadorKey },
          { key: 'Content-Type', value: 'application/json' },
          { key: 'JsonPath', value: 'true' },
        ],
        body: { PublicKey: targetAmbienteKey },
        url: cronDef.request_template.url,
      }),
      ResponseModel: cronDef.response_model,
    },
    TCron: { Timer: cronDef.timer, Ativar: 'S', TimeZone: cronDef.timezone },
  };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=CronMaestro&App=Panel';
  const resp = await fetch(host + '/CronMaestro', {
    method: 'PUT',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const raw = await resp.text();
  const chave = raw.replace(/"/g, '').trim();
  if (!chave) throw new Error(`Falha ao criar Cron: ${raw}`);
  return chave;
}

// --- cria um Maestro "casca" (sem Fluxo ainda) só pra conseguir o webhook novo ---
async function createMaestroShell(host, token, nome, descricao) {
  const dados = { TMaestro: { Chave: '', UrlIcone: '', Fluxo: '', Modal: 'S', ChaveBackup: '', Nome: nome, Descricao: descricao, PermPerf: [''] } };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=Maestro&App=Panel';
  const resp = await fetch(host + '/Maestro', {
    method: 'PUT',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const raw = await resp.text();
  const m = raw.match(/\}(\d+)$/);
  if (!m) throw new Error(`Falha ao criar Maestro "${nome}": ${raw}`);
  return m[1];
}

async function getMaestroToken(host, token, chave) {
  const chavePad = chave.padStart(6, '0');
  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chavePad })) + '&Origem=Construtor&App=Ticket';
  const resp = await fetch(host + '/Maestro', {
    method: 'POST',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const data = await resp.json();
  return data.TMaestro.Token; // URL completa com ?token=...
}

async function deployFluxo(host, token, chave, fluxoObj) {
  const fluxoJson = JSON.stringify(fluxoObj);
  const fluxoUrlEnc = encodeURIComponent(fluxoJson).replace(/[!'()*]/g, (c) => '%' + c.charCodeAt(0).toString(16).toUpperCase());
  const fluxoB64 = Buffer.from(fluxoUrlEnc, 'utf8').toString('base64');
  const dadosObj = { TMaestro: { Chave: chave.padStart(6, '0'), Fluxo: fluxoB64, Panel: 'FluxoMConstrutor' } };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify(dadosObj)) + '&Menu=FluxoMConstrutor&App=Ticket';
  const resp = await fetch(host + '/Maestro', {
    method: 'PUT',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  return { status: resp.status, raw: await resp.text() };
}

async function createEmbed(host, token, embedDef, targetChave) {
  const dados = {
    TEmbedMaestro: {
      Chave: '',
      Titulo: embedDef.titulo,
      CodMaestro: targetChave,
      NomeMenuPortal: embedDef.nome_menu_portal || '',
      NomeMenuPortalEnUs: embedDef.nome_menu_portal_en || '',
      NomeMenuPortalEs: embedDef.nome_menu_portal_es || '',
      OrdemMenuPortal: embedDef.ordem_menu_portal || '',
      NomeMenuOper: embedDef.nome_menu_oper || '',
      OrdemMenuOper: embedDef.ordem_menu_oper || '',
      App: embedDef.app || 'Panel',
      NomeAbaOper: embedDef.nome_aba_oper || '',
      OrdemAbaOper: embedDef.ordem_aba_oper || '',
      Modal: String(embedDef.modal || '1'),
    },
  };
  const body = 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=EmbedMaestro&App=Panel';
  const resp = await fetch(host + '/EmbedMaestro', {
    method: 'PUT',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const raw = await resp.text();
  return raw.replace(/"/g, '').trim();
}

// --- resolve os placeholders {{PKG_*}} no texto do Fluxo usando o estado já criado no destino ---
function resolvePlaceholders(fluxoText, ctx) {
  let out = fluxoText;
  const missing = [];

  out = out.replace(/\{\{PKG_TABLE_ID:([A-Za-z_]+)\}\}/g, (full, logical) => {
    const id = ctx.tableIdByLogical[logical];
    if (id == null) { missing.push(full); return full; }
    return String(id);
  });

  out = out.replace(/\{\{PKG_WEBHOOK_URL:SELF\}\}/g, () => {
    if (!ctx.ownWebhookUrl) { missing.push('{{PKG_WEBHOOK_URL:SELF}}'); return '{{PKG_WEBHOOK_URL:SELF}}'; }
    return ctx.ownWebhookUrl;
  });
  out = out.replace(/\{\{PKG_WEBHOOK_URL:([A-Za-z_]+)\}\}/g, (full, logical) => {
    const url = ctx.webhookUrlByLogical[logical];
    if (!url) { missing.push(full); return full; }
    return url;
  });

  out = out.replace(/\{\{PKG_PREFIX\}\}/g, () => ctx.targetPrefixo);

  out = out.replace(/\{\{PKG_WEBHOOK_DOMAIN\}\}/g, () => {
    if (!ctx.ownWebhookDomain) { missing.push('{{PKG_WEBHOOK_DOMAIN}}'); return '{{PKG_WEBHOOK_DOMAIN}}'; }
    return ctx.ownWebhookDomain;
  });

  // _T={{PKG_NEXO_FRAME_TABLE}}; -> reconstrói o objeto JS usando nexo_frame_map + webhooks já criados
  out = out.replace(/_T=\{\{PKG_NEXO_FRAME_TABLE\}\};/g, () => {
    if (!ctx.nexoFrameMap) return '_T={};';
    const parts = [];
    for (const [frameKey, logical] of Object.entries(ctx.nexoFrameMap)) {
      const url = ctx.webhookUrlByLogical[logical];
      if (!url) { missing.push(`frame ${frameKey} -> ${logical}`); continue; }
      const m = url.match(/token=([^&]+)/);
      const tokenFull = m ? m[1] : '';
      const tokenParts = tokenFull.split('.');
      const chave = tokenParts[1] || '';
      const hash = tokenParts.slice(2).join('.');
      const half = Math.ceil(hash.length / 2);
      parts.push(`'${frameKey}':['${chave}','${hash.slice(0, half)}','${hash.slice(half)}','get=true']`);
    }
    return `_T={${parts.join(',')}};`;
  });

  return { text: out, missing };
}

function findAllPlaceholders(text) {
  return [...new Set((text.match(/\{\{PKG_[A-Z_]+(:[A-Za-z_]+)?\}\}/g) || []))];
}

async function main() {
  const { apply, dryRun, pkgPath } = parseArgs();
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  console.log(`Pacote: ${pkgPath}`);
  console.log(`Gerado em: ${pkg.gerado_em} (ambiente de origem: ${pkg.ambiente_origem})`);
  console.log(`Modo: ${apply ? 'APPLY (vai escrever no ambiente de destino!)' : 'DRY-RUN (só leitura, nada será criado)'}\n`);

  // --- plano ---
  console.log('=== PLANO ===');
  console.log(`Tables a criar (${Object.keys(pkg.tables).length}):`, Object.keys(pkg.tables).join(', '));
  console.log(`Maestros a criar (${Object.keys(pkg.maestros).length}):`, Object.keys(pkg.maestros).join(', '));
  console.log(`Embeds a criar (${Object.keys(pkg.embeds).length}):`, Object.entries(pkg.embeds).map(([k, e]) => `${k}:"${e.titulo}"->${e.maestro_alvo_logico}`).join(', '));
  console.log(`Cron: ${pkg.cron ? pkg.cron.nome_generico : '(não capturado no pacote)'}\n`);

  // --- valida cobertura de placeholders (sempre roda, dry-run ou apply) ---
  console.log('=== VALIDAÇÃO DE PLACEHOLDERS ===');
  let totalPlaceholders = 0;
  for (const [logical, m] of Object.entries(pkg.maestros)) {
    const text = JSON.stringify(m.fluxo_sanitizado);
    const found = findAllPlaceholders(text);
    totalPlaceholders += found.length;
    console.log(`  ${logical}: ${found.length} tipos de placeholder -> ${found.join(', ') || '(nenhum)'}`);
  }
  console.log(`Total de tipos de placeholder distintos encontrados no pacote: ${totalPlaceholders}\n`);

  if (dryRun) {
    console.log('Dry-run concluído. Nada foi escrito em nenhum ambiente.');
    console.log('Para aplicar de verdade: TARGET_PREFIXO=... TARGET_OPERADOR_KEY=... TARGET_AMBIENTE_KEY=... node import.js --apply');
    return;
  }

  // --- modo apply ---
  const targetPrefixo = process.env.TARGET_PREFIXO;
  const targetOperadorKey = process.env.TARGET_OPERADOR_KEY;
  const targetAmbienteKey = process.env.TARGET_AMBIENTE_KEY;
  if (!targetPrefixo || !targetOperadorKey || !targetAmbienteKey) {
    throw new Error('Faltam TARGET_PREFIXO / TARGET_OPERADOR_KEY / TARGET_AMBIENTE_KEY nas variáveis de ambiente.');
  }
  const host = `https://${targetPrefixo}.desk.ms`;
  const token = await auth(targetPrefixo, targetOperadorKey, targetAmbienteKey);
  console.log(`\nAutenticado no ambiente de destino: ${targetPrefixo}`);

  const ctx = {
    targetPrefixo,
    tableIdByLogical: {},
    webhookUrlByLogical: {},
    ownWebhookUrl: null,
    ownWebhookDomain: null,
    nexoFrameMap: null,
  };

  // 1) Tables
  console.log('\n--- Criando Tables ---');
  for (const [logical, tableDef] of Object.entries(pkg.tables)) {
    const novoId = await createTable(host, token, logical, tableDef);
    ctx.tableIdByLogical[logical] = novoId;
    console.log(`  ${logical} -> TablesMaestro${novoId}`);
  }

  // 2) Cron
  console.log('\n--- Criando Cron ---');
  if (!pkg.cron) throw new Error('Pacote não tem definição de Cron.');
  const cronChave = await createCron(host, token, pkg.cron, targetOperadorKey, targetAmbienteKey);
  console.log(`  ${pkg.cron.nome_generico} -> Chave ${cronChave}`);

  // 3) Maestros - passada 1: criar casca pra obter webhook novo de cada um
  console.log('\n--- Criando Maestros (passada 1: casca) ---');
  const maestroChaveByLogical = {};
  for (const [logical, m] of Object.entries(pkg.maestros)) {
    const chave = await createMaestroShell(host, token, m.nome, m.descricao);
    maestroChaveByLogical[logical] = chave;
    const webhookUrl = await getMaestroToken(host, token, chave);
    ctx.webhookUrlByLogical[logical] = webhookUrl;
    const domainMatch = webhookUrl.match(/https:\/\/([a-z0-9]+\.lambda-url\.[a-z0-9-]+\.on\.aws)/);
    console.log(`  ${logical} -> Chave ${chave}`);
    if (logical === 'NEXO_Master' && domainMatch) ctx.ownWebhookDomain = domainMatch[1];
  }

  // 4) Maestros - passada 2: resolver placeholders e fazer o deploy completo do Fluxo
  console.log('\n--- Deploy do Fluxo completo (passada 2) ---');
  for (const [logical, m] of Object.entries(pkg.maestros)) {
    const chave = maestroChaveByLogical[logical];
    ctx.ownWebhookUrl = ctx.webhookUrlByLogical[logical];
    ctx.nexoFrameMap = m.nexo_frame_map || null;
    const fluxoText = JSON.stringify(m.fluxo_sanitizado);
    const { text: resolved, missing } = resolvePlaceholders(fluxoText, ctx);
    if (missing.length) {
      console.log(`  !! ${logical}: placeholders não resolvidos, pulando deploy: ${missing.join(', ')}`);
      continue;
    }
    const fluxoObj = JSON.parse(resolved);
    const result = await deployFluxo(host, token, chave, fluxoObj);
    console.log(`  ${logical} (${chave}): deploy status ${result.status}` + (result.status === 413 ? ' -- payload grande demais para o token de API, ver README.md (caminho de cookies de sessão)' : ''));
  }

  // 5) Embeds
  console.log('\n--- Criando Embeds ---');
  for (const [embedKey, embedDef] of Object.entries(pkg.embeds)) {
    const targetChave = maestroChaveByLogical[embedDef.maestro_alvo_logico];
    if (!targetChave) { console.log(`  !! Embed "${embedDef.titulo}": Maestro alvo "${embedDef.maestro_alvo_logico}" não foi criado, pulando.`); continue; }
    const novaChave = await createEmbed(host, token, embedDef, targetChave);
    console.log(`  "${embedDef.titulo}" -> Embed ${novaChave} (aponta pro Maestro ${targetChave})`);
  }

  // 6) checklist final
  console.log('\n=== CHECKLIST PÓS-IMPORT (dado, não estrutura - preencher manualmente) ===');
  console.log('  - Credenciais SMTP em Email_Configuracoes (Table)');
  console.log('  - Regras de negócio em Config_RFQ: prazo de resposta, mínimo de cotações, pesos do mapa comparativo, prazo máx. de entrega, prazos de pagamento aceitos');
  console.log('  - Endpoint/autenticação do ERP em Config_RFQ (erp_endpoint / erp_auth)');
  console.log('  - Conferir permissões (TPerms) das Tables criadas - foram criadas só com acesso de Administrador por padrão (ver aviso no createTable)');
  console.log('  - Qualquer Maestro que deu 413 no deploy precisa do caminho manual de cookies de sessão (ver README.md)');
}

main().catch((e) => {
  console.error('ERRO FATAL:', e.message, e.stack);
  process.exit(1);
});
