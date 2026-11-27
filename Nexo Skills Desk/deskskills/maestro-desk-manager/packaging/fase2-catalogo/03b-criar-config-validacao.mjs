import fs from 'node:fs';
import { auth, HOST } from './dm.mjs';

const t = await auth();
const H = { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };
const JH = { Authorization: t, 'Content-Type': 'application/json' };

// ja existe?
const lst = await fetch(HOST + '/TablesCMaestro/lista', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo_Config_Validacao', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false' });
let row = ((await lst.json()).root || []).find(x => x.Titulo === 'Nexo_Config_Validacao');

if (!row) {
  const cols = [
    ['modo', 'equilibrado | leniente | rigoroso | custom (vazio = equilibrado)'],
    ['criterio_custom', 'Texto do criterio de item usado quando modo = custom'],
    ['atualizado_em', 'Timestamp da ultima alteracao'],
    ['atualizado_por', 'Operador que alterou'],
  ];
  const TColunas = cols.map(([label, desc]) => ({ name: '', type: 'text', label, description: desc, grid: 'S', import: 'S', export: 'S', required: 'N', Ex: '0' }));
  const TPerms = ['4', '5', '6'].map(p => ({ CodPerfil: p, criar: 'S', editar: 'S', excluir: (p === '4' ? 'S' : 'N'), exportar: 'S', tipoview: '0', operador: '', Ex: '0' }));
  const dados = { TTableCMaestro: { Chave: '', Titulo: 'Nexo_Config_Validacao', App: 'Panel', Anexo: 'N', AISearch: '0', AIRetorno: '0', DispBIs: '0', Kanban: '', CamposExtras: '' }, TPerms, TColunas };
  const r = await fetch(HOST + '/TablesCMaestro', { method: 'PUT', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=TablesCMaestro&App=Panel' });
  console.log('criar table ->', r.status, (await r.text()).slice(0, 120));
  const l2 = await fetch(HOST + '/TablesCMaestro/lista', { method: 'POST', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo_Config_Validacao', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false' });
  row = ((await l2.json()).root || []).find(x => x.Titulo === 'Nexo_Config_Validacao');
}

const tid = parseInt(row.Chave, 10);
console.log('Table:', row.Chave, '= TablesMaestro' + tid);

// seed a linha unica se vazia
const dl = await fetch(HOST + '/TablesMaestro' + tid + '/lista', { method: 'POST', headers: JH, body: JSON.stringify({ Pesquisa: '', Ativo: '1', Ordem: [] }) });
const rows = (await dl.json()).root || [];
if (!rows.length) {
  const seed = { Chave: '', Campo26: 'equilibrado', Campo27: '', Campo28: new Date().toISOString().slice(0, 19).replace('T', ' '), Campo29: 'sistema' };
  const rs = await fetch(HOST + '/TablesMaestro' + tid, { method: 'PUT', headers: JH, body: JSON.stringify({ TTableMaestro: seed }) });
  console.log('seed linha ->', (await rs.text()).slice(0, 40));
} else {
  console.log('linha ja existe: Chave', rows[0].Chave, '| modo:', rows[0].Campo26);
}

fs.writeFileSync('config-validacao-info.json', JSON.stringify({ chave: row.Chave, tid }, null, 1));
console.log('\nOK -> TablesMaestro' + tid + ' (modo=Campo26, criterio_custom=Campo27, atualizado_em=Campo28, atualizado_por=Campo29)');
