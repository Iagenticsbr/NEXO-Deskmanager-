#!/usr/bin/env node
/* Le um bloco especifico de um Maestro e imprime um trecho (offset configuravel), sem
 * trazer o Fluxo inteiro. Uso: node peek-block.js <chave> <nomeBloco> [offsetChars] [tamanho] */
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

const [,, chaveArg, blocoArg, offsetArg, tamArg] = process.argv;
const offset = parseInt(offsetArg || '0', 10);
const tamanho = parseInt(tamArg || '1500', 10);

(async () => {
  const env = readEnv();
  const host = `https://${env.DESKMANAGER_PREFIXO}.desk.ms`;
  const token = await auth(env);
  const chave = chaveArg.padStart(6, '0');
  const body = 'Dados=' + encodeURIComponent(JSON.stringify({ Chave: chave })) + '&Origem=Construtor&App=Ticket';
  const resp = await fetch(host + '/Maestro', { method: 'POST', headers: { Authorization: token, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }, body });
  const data = await resp.json();
  const fluxo = JSON.parse(data.TMaestro.Fluxo);
  const b = fluxo.config.find(x => x.name === blocoArg);
  if (!b) { console.log('bloco nao encontrado. blocos disponiveis:', fluxo.config.map(x=>x.name).join(', ')); return; }
  const raw = b.jsonata || (b.request && JSON.stringify(b.request, null, 1)) || JSON.stringify(b);
  console.log(`--- ${blocoArg} (${raw.length} chars, offset ${offset}) ---`);
  console.log(raw.slice(offset, offset + tamanho));
})().catch((e) => { console.error('ERRO:', e.message); process.exit(1); });
