import fs from 'node:fs';
import { auth, getMaestro, HOST } from './dm.mjs';
import info from './assets-info.json' with { type: 'json' };
const t = await auth();
const JH = { Authorization: t, 'Content-Type': 'application/json' };

const mm = await getMaestro(t, '008238');
const f = JSON.parse(mm.TMaestro.Fluxo);
const b64 = f.constants.find(c => c.key === 'CST_FORM_TEMPLATE_LZSS').value;
console.log('template b64 do 8238 v' + mm.TMaestro.Versao + ':', b64.length, 'chars');
fs.writeFileSync('../fase1-2026-08-31/_template_b64.txt', b64);

const tid = info.tid;
// existe?
const rd = await fetch(HOST + '/TablesMaestro' + tid + '/lista', { method: 'POST', headers: JH, body: JSON.stringify({ Pesquisa: 'form_template_lzss', Ativo: '1', Ordem: [] }) });
const cur = ((await rd.json()).root || []).find(x => x.Campo26 === 'form_template_lzss');
const rec = { Chave: cur ? String(cur.Chave) : '', Campo26: 'form_template_lzss', Campo27: b64, Campo28: new Date().toISOString().slice(0, 19).replace('T', ' ') };
const rs = await fetch(HOST + '/TablesMaestro' + tid, { method: 'PUT', headers: JH, body: JSON.stringify({ TTableMaestro: rec }) });
console.log('gravou em Nexo_Assets ->', (await rs.text()).slice(0, 40));

const rd2 = await fetch(HOST + '/TablesMaestro' + tid + '/lista', { method: 'POST', headers: JH, body: JSON.stringify({ Pesquisa: 'form_template_lzss', Ativo: '1', Ordem: [] }) });
const got = ((await rd2.json()).root || []).find(x => x.Campo26 === 'form_template_lzss');
console.log('releitura:', (got.Campo27 || '').length, 'chars | identico ao do 8238:', got.Campo27 === b64);
