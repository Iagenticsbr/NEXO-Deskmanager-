#!/usr/bin/env node
/*
 * export.js - Empacota o sistema comprAI (8 Maestros + 11 Tables + 3 Embeds + 1 Cron)
 * do ambiente de origem num pacote portatil (comprai-pkg-<data>.json), substituindo
 * tudo que e especifico do ambiente atual por placeholders {{PKG_*}}.
 *
 * Le as credenciais do ambiente de origem de .env (DESKMANAGER_PREFIXO,
 * DESKMANAGER_OPERADOR_KEY, DESKMANAGER_AMBIENTE_KEY) no diretorio pai desta pasta
 * (a raiz da skill maestro-desk-manager).
 *
 * Uso:  node export.js
 * Saida: ./out/comprai-pkg-<YYYYMMDD-HHMMSS>.json
 */
const fs = require('fs');
const path = require('path');

const SKILL_DIR = path.join(__dirname, '..');
const OUT_DIR = path.join(__dirname, 'out');

const CRON_NAME = 'CRON_comprai_auth';
const CRON_OLD_NAME = 'CRON_access_token_Ronaldo';

const MAESTROS = {
  '8238': 'NEXO_Master',
  '8195': 'RFQ_Agent',
  '8451': 'RFQ_Sourcing',
  '8495': 'RFQ_Operacoes',
  '8474': 'RFQ_PortalFornecedor',
  '8162': 'Alcada_Requisicoes',
  '8197': 'Spend_Analysis',
  '8276': 'Configuracoes_RC',
};
const LOGICAL_BY_CHAVE = MAESTROS;
const CHAVE_BY_LOGICAL = Object.fromEntries(Object.entries(MAESTROS).map(([k, v]) => [v, k]));

const TABLES = {
  1: 'RC_Compras', 2: 'FornecedoresERP', 3: 'RFQ_Compras', 4: 'Email_Configuracoes',
  5: 'Config_Alcada_RC', 6: 'RFQ_Fornecedores', 7: 'RFQ_Propostas', 8: 'Config_RFQ',
  9: 'RFQ_Templates', 10: 'RFQ_FUP', 11: 'OC_Compras', 12: 'RFQ_NegociacaoAuto',
};

const EMBEDS = ['000004', '000005', '000006']; // Nexo (Space/Operador), Solicitacao de Compras, Minhas Cotacoes

function readEnv() {
  const envPath = path.join(SKILL_DIR, '.env');
  const raw = fs.readFileSync(envPath, 'utf8');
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
  const raw = await resp.text();
  return JSON.parse(raw);
}

async function getMaestro(host, token, chaveNum) {
  const chave = chaveNum.padStart(6, '0');
  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave })) + '&Origem=Construtor&App=Ticket';
  const resp = await fetch(host + '/Maestro', {
    method: 'POST',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body,
  });
  const data = await resp.json();
  return data.TMaestro;
}

async function getTableSchema(host, token, tableChave) {
  const chave = String(tableChave).padStart(6, '0');
  const resp = await fetch(host + '/TablesCMaestro', {
    method: 'POST',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body: `Chave=${chave}&OrigemID=&App=Panel`,
  });
  return resp.json();
}

async function getEmbed(host, token, embedChave) {
  const resp = await fetch(host + '/EmbedMaestro', {
    method: 'POST',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body: `Chave=${embedChave}&OrigemID=&App=Panel`,
  });
  const data = await resp.json();
  return data.TEmbedMaestro;
}

async function getCron(host, token, cronChave) {
  const resp = await fetch(host + '/CronMaestro', {
    method: 'POST',
    headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body: `Chave=${cronChave}&OrigemID=&App=Panel`,
  });
  return resp.json();
}

/**
 * Substitui, no texto bruto do Fluxo (uma unica string JSON), tudo que e
 * especifico deste ambiente por placeholders portateis.
 */
function sanitizeFluxoText(text, ownChaveNum, prefixo) {
  let out = text;
  let subs = 0;
  let nexoFrameMap = null; // só é preenchido quando o padrão `_T={...}` é encontrado (hoje, só no 8238)

  // 0) caso especial confirmado no 8238 (NEXO_Master): o JS do shell do Space guarda
  //    a tabela de navegação entre apps como um objeto `_T={'frame_N':[chave,hashA,hashB,extra],...}`
  //    e o domínio do webhook separado em `_h='dominio1'+'dominio2';` (concatenação de string
  //    literal, por isso o regex do passo 1 sozinho não pega). Os hashes são por-Maestro/por-ambiente
  //    e não sobrevivem à clonagem, mas o MAPEAMENTO frame_N -> qual Maestro precisa ser preservado
  //    (não só descartado) para o import.js conseguir reconstruir `_T` no ambiente novo.
  out = out.replace(/_T=\{([^;]*?)\};/, (full, inner) => {
    subs++;
    nexoFrameMap = {};
    const reEntry = /'(frame_\d+)':\['(\d+)'/g;
    let em;
    while ((em = reEntry.exec(inner))) {
      const [, frameKey, chave] = em;
      nexoFrameMap[frameKey] = LOGICAL_BY_CHAVE[chave] || `DESCONHECIDO_${chave}`;
    }
    return '_T={{PKG_NEXO_FRAME_TABLE}};';
  });
  out = out.replace(/_h='[^']*'\s*\+\s*'[^']*';/, () => { subs++; return "_h='{{PKG_WEBHOOK_DOMAIN}}';"; });

  // 1) referencias de webhook (self ou cruzadas) - troca a URL inteira
  //    Obs: algumas ocorrências (achado ao vivo no 8238) vêm com "/" escapado como "\/"
  //    dentro do JSON do Fluxo (aninhamento de encoding) - o regex tolera as duas formas.
  out = out.replace(
    /https:\\?\/\\?\/[a-z0-9]+\.lambda-url\.[a-z0-9-]+\.on\.aws\\?\/\?token=([a-zA-Z0-9_.\-]+)/g,
    (full, tokenStr) => {
      const parts = tokenStr.split('.');
      const targetChave = parts[1];
      const logical = LOGICAL_BY_CHAVE[targetChave];
      subs++;
      if (!logical) return `{{PKG_WEBHOOK_URL:DESCONHECIDO_${targetChave}}}`;
      return targetChave === ownChaveNum ? '{{PKG_WEBHOOK_URL:SELF}}' : `{{PKG_WEBHOOK_URL:${logical}}}`;
    }
  );

  // 2) chamadas helper _rows(H, N) / _put(H, N  -> troca só o número pelo placeholder de Table
  out = out.replace(/(_(?:rows|put)\(H,\s*)(\d+)/g, (full, prefix, num) => {
    const logical = TABLES[Number(num)];
    subs++;
    return logical ? `${prefix}{{PKG_TABLE_ID:${logical}}}` : full;
  });

  // 3) literais "TablesMaestroN" (fora do padrão helper acima)
  out = out.replace(/TablesMaestro(\d+)/g, (full, num) => {
    const logical = TABLES[Number(num)];
    subs++;
    return logical ? `TablesMaestro{{PKG_TABLE_ID:${logical}}}` : full;
  });

  // 4) nome do cron (normaliza para o nome generico mesmo que o ambiente de origem
  //    ainda não tenha sido migrado ao vivo para esse nome)
  if (out.includes(CRON_OLD_NAME)) {
    out = out.split(CRON_OLD_NAME).join(CRON_NAME);
    subs++;
  }

  // 5) prefixo do ambiente sobrando em texto solto (rodapés, TokenEmail, etc.)
  const prefixRe = new RegExp(prefixo, 'gi');
  out = out.replace(prefixRe, () => { subs++; return '{{PKG_PREFIX}}'; });

  return { text: out, subs, nexoFrameMap };
}

function verifyNoLeftovers(text) {
  const problems = [];
  if (/lambda-url\.[a-z0-9-]+\.on\.aws/i.test(text)) problems.push('sobrou URL lambda-url literal');
  if (/TablesMaestro\d/.test(text)) problems.push('sobrou TablesMaestroN literal');
  if (new RegExp(CRON_OLD_NAME).test(text)) problems.push('sobrou referencia ao cron antigo');
  return problems;
}

async function main() {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);

  const pkg = {
    formato: 'comprai-pkg/1.0',
    gerado_em: new Date().toISOString(),
    ambiente_origem: env.DESKMANAGER_PREFIXO,
    aviso: 'Pacote portatil gerado por export.js. Placeholders {{PKG_*}} devem ser resolvidos por import.js contra o ambiente de destino. Nao contem segredos do ambiente de origem (Operador/Ambiente key nao sao incluidas).',
    cron: null,
    tables: {},
    maestros: {},
    embeds: {},
  };

  console.log('Ambiente de origem:', env.DESKMANAGER_PREFIXO);

  // --- Cron (estrutura só; a Request com as chaves reais NÃO entra no pacote) ---
  // Tenta achar o cron pelo nome novo primeiro (000003 nesta sessão); cai pro antigo se não achar.
  console.log('\nLendo Cron...');
  for (const cronChave of ['000003', '000001']) {
    const cronData = await getCron(host, token, cronChave);
    if (cronData && cronData.TCronMaestro && cronData.TCronMaestro.Nome) {
      pkg.cron = {
        nome_generico: CRON_NAME,
        tipo: cronData.TCronMaestro.Tipo,
        response_model: cronData.TCronMaestro.ResponseModel,
        request_template: {
          method: 'POST',
          header: [
            { key: 'Authorization', value: '{{PKG_OPERADOR_KEY}}' },
            { key: 'Content-Type', value: 'application/json' },
            { key: 'JsonPath', value: 'true' },
          ],
          body: { PublicKey: '{{PKG_AMBIENTE_KEY}}' },
          url: 'https://api.desk.ms/Login/autenticar',
        },
        timer: cronData.TCron.Timer,
        timezone: cronData.TCron.TimeZone,
      };
      console.log('  Cron de referencia lido de', cronChave, '- request sanitizado (sem chaves reais no pacote)');
      break;
    }
  }

  // --- Tables ---
  console.log('\nLendo schema das Tables...');
  for (const [num, logical] of Object.entries(TABLES)) {
    const schema = await getTableSchema(host, token, num);
    pkg.tables[logical] = {
      numero_origem: Number(num),
      titulo: schema.TTableCMaestro ? schema.TTableCMaestro.Titulo : null,
      colunas: schema.TColunas || [],
    };
    console.log(`  Table ${num} (${logical}): ${(schema.TColunas || []).length} colunas`);
  }

  // --- Maestros ---
  console.log('\nLendo e sanitizando os 8 Maestros...');
  for (const [chaveNum, logical] of Object.entries(MAESTROS)) {
    const tmaestro = await getMaestro(host, token, chaveNum);
    const fluxoText = tmaestro.Fluxo; // já vem como JSON string na leitura (não é base64 na leitura)
    const { text: sanitized, subs, nexoFrameMap } = sanitizeFluxoText(fluxoText, chaveNum, env.DESKMANAGER_PREFIXO);
    const problems = verifyNoLeftovers(sanitized);

    pkg.maestros[logical] = {
      chave_origem: chaveNum,
      nome: tmaestro.Nome,
      descricao: tmaestro.Descricao || '',
      fluxo_sanitizado: JSON.parse(sanitized),
    };
    if (nexoFrameMap) pkg.maestros[logical].nexo_frame_map = nexoFrameMap;
    console.log(`  ${logical} (${chaveNum}): ${subs} substituicoes` + (problems.length ? `  !! PROBLEMAS: ${problems.join('; ')}` : '  OK'));
    if (problems.length) {
      pkg.maestros[logical]._AVISO_LEFTOVERS = problems;
    }
  }

  // --- Embeds ---
  console.log('\nLendo Embeds...');
  for (const embedChave of EMBEDS) {
    const embed = await getEmbed(host, token, embedChave);
    // CodMaestro vem em formato de exibição "[{\"8238\":\"NEXO\"}]" - extrai a chave e resolve pro nome logico
    let targetChave = null;
    try {
      const parsed = JSON.parse(embed.CodMaestro);
      targetChave = Object.keys(parsed[0])[0];
    } catch (e) { /* ignore */ }
    const logicalTarget = LOGICAL_BY_CHAVE[targetChave] || null;
    pkg.embeds[embedChave] = {
      titulo: embed.Titulo,
      maestro_alvo_logico: logicalTarget,
      nome_menu_portal: embed.NomeMenuPortal,
      nome_menu_portal_en: embed.NomeMenuPortalEnUs,
      nome_menu_portal_es: embed.NomeMenuPortalEs,
      ordem_menu_portal: embed.OrdemMenuPortal,
      nome_menu_oper: embed.NomeMenuOper,
      ordem_menu_oper: embed.OrdemMenuOper,
      nome_aba_oper: embed.NomeAbaOper,
      ordem_aba_oper: embed.OrdemAbaOper,
      app: embed.App,
      modal: embed.Modal,
    };
    console.log(`  Embed ${embedChave} "${embed.Titulo}" -> ${logicalTarget || '??'}`);
  }

  // --- grava ---
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const outPath = path.join(OUT_DIR, `comprai-pkg-${stamp}.json`);
  fs.writeFileSync(outPath, JSON.stringify(pkg, null, 2), 'utf8');
  console.log('\nPacote gerado em:', outPath);

  // --- verificação final: nenhum literal do ambiente de origem deve sobrar no conteúdo PORTÁTIL do
  //     pacote (tables/maestros/embeds/cron). O cabeçalho de metadado (ambiente_origem/gerado_em/aviso)
  //     tem permissão de citar o ambiente de origem — é informativo, não faz parte do que será clonado.
  const portableText = JSON.stringify({ tables: pkg.tables, maestros: pkg.maestros, embeds: pkg.embeds, cron: pkg.cron });
  const finalProblems = verifyNoLeftovers(portableText);
  if (new RegExp(env.DESKMANAGER_PREFIXO, 'i').test(portableText)) {
    finalProblems.push(`sobrou o literal do prefixo "${env.DESKMANAGER_PREFIXO}" no conteúdo portátil`);
  }
  if (finalProblems.length) {
    console.log('\n!! VERIFICAÇÃO FINAL ENCONTROU PROBLEMAS:', finalProblems);
    process.exitCode = 1;
  } else {
    console.log('\nVerificação final: nenhum literal do ambiente de origem sobrou fora dos campos de metadado. Pacote limpo.');
  }
}

main().catch((e) => {
  console.error('ERRO FATAL:', e.message, e.stack);
  process.exit(1);
});
