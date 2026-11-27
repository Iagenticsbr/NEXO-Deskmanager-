import { auth, HOST } from './dm.mjs';
const t = await auth();
const H = { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };
const JH = { Authorization: t, 'Content-Type': 'application/json' };

// cria Nexo_Assets se nao existe
const lst = await fetch(HOST + '/TablesCMaestro/lista', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo_Assets', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false' });
let row = ((await lst.json()).root || []).find(x => x.Titulo === 'Nexo_Assets');
if (!row) {
  const TColunas = [['chave_asset', 'identificador do asset'], ['conteudo', 'conteudo do asset (pode ser grande)'], ['atualizado_em', 'timestamp']]
    .map(([label, d]) => ({ name: '', type: 'text', label, description: d, grid: 'S', import: 'S', export: 'S', required: 'N', Ex: '0' }));
  const TPerms = ['4', '5', '6'].map(p => ({ CodPerfil: p, criar: 'S', editar: 'S', excluir: p === '4' ? 'S' : 'N', exportar: 'S', tipoview: '0', operador: '', Ex: '0' }));
  const dados = { TTableCMaestro: { Chave: '', Titulo: 'Nexo_Assets', App: 'Panel', Anexo: 'N', AISearch: '0', AIRetorno: '0', DispBIs: '0', Kanban: '', CamposExtras: '' }, TPerms, TColunas };
  const r = await fetch(HOST + '/TablesCMaestro', { method: 'PUT', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=TablesCMaestro&App=Panel' });
  console.log('criar Nexo_Assets ->', r.status, (await r.text()).slice(0, 80));
  const l2 = await fetch(HOST + '/TablesCMaestro/lista', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo_Assets', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false' });
  row = ((await l2.json()).root || []).find(x => x.Titulo === 'Nexo_Assets');
}
const tid = parseInt(row.Chave, 10);
console.log('Nexo_Assets =', row.Chave, '= TablesMaestro' + tid);

// teste: escrever string de 20000 chars, ler de volta
const big = Array.from({ length: 20000 }, (_, i) => 'ABCDEFGHIJ0123456789+/='[i % 22]).join('');
const rs = await fetch(HOST + '/TablesMaestro' + tid, { method: 'PUT', headers: JH, body: JSON.stringify({ TTableMaestro: { Chave: '', Campo26: '__teste_size__', Campo27: big, Campo28: 'now' } }) });
const key = (await rs.text()).trim();
console.log('escreveu linha', key, '| enviei', big.length, 'chars');
const rd = await fetch(HOST + '/TablesMaestro' + tid + '/lista', { method: 'POST', headers: JH, body: JSON.stringify({ Pesquisa: '__teste_size__', Ativo: '1', Ordem: [] }) });
const got = ((await rd.json()).root || []).find(x => x.Campo26 === '__teste_size__');
console.log('li de volta:', (got && got.Campo27 || '').length, 'chars | identico:', got && got.Campo27 === big);
// limpa a linha de teste
const del = await fetch(HOST + '/TablesMaestro' + tid, { method: 'DELETE', headers: H, body: 'Chave=' + (got ? got.Chave : key) + '&Json=%7B%7D&App=Panel' });
console.log('limpou linha teste ->', (await del.text()).slice(0, 30));
import('node:fs').then(fs => fs.writeFileSync('assets-info.json', JSON.stringify({ chave: row.Chave, tid }, null, 1)));
