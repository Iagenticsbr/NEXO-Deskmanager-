import fs from 'node:fs';
import { auth, HOST } from './dm.mjs';

const t = await auth();
const H = { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' };

// releitura fresca
const rd = await fetch(HOST + '/TablesCMaestro', { method: 'POST', headers: H, body: 'Chave=000005&OrigemID=&App=Panel' });
const cur = await rd.json();
const cols = cur.TColunas || [];
console.log('colunas atuais:', cols.length, '| ultimas:', cols.slice(-3).map(c => c.name + ':' + c.label).join(' | '));

if (cols.some(c => c.label && c.label.startsWith('Validacao de RC'))) {
  console.log('colunas de validacao JA EXISTEM — nada a fazer.');
  process.exit(0);
}

const existentes = cols.map(c => ({
  name: c.name, type: c.type, label: c.label, description: c.description || '',
  grid: c.grid || 'S', import: c.import || 'S', export: c.export || 'S',
  required: c.required || 'N', Ex: '0',
}));
const novas = [
  { name: '', type: 'text', label: 'Validacao de RC - Modo', description: 'equilibrado | leniente | rigoroso | custom (vazio = equilibrado)', grid: 'N', import: 'S', export: 'S', required: 'N', Ex: '0' },
  { name: '', type: 'text', label: 'Validacao de RC - Criterio personalizado', description: 'Texto do criterio usado quando o Modo = custom', grid: 'N', import: 'S', export: 'S', required: 'N', Ex: '0' },
];

const TPerms = ['4', '5', '6'].map(p => ({
  CodPerfil: p, criar: 'S', editar: 'S', excluir: (p === '4' ? 'S' : 'N'),
  exportar: 'S', tipoview: '0', operador: '', Ex: '0',
}));

const dados = {
  TTableCMaestro: {
    Chave: '000005', Titulo: cur.TTableCMaestro.Titulo, App: 'Panel',
    Anexo: cur.TTableCMaestro.Anexo || 'N', AISearch: '0', AIRetorno: '0', DispBIs: '0',
    Kanban: cur.TTableCMaestro.Kanban || '', CamposExtras: cur.TTableCMaestro.CamposExtras || '',
  },
  TPerms,
  TColunas: existentes.concat(novas),
};

const r = await fetch(HOST + '/TablesCMaestro', { method: 'PUT', headers: H, body: 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=TablesCMaestro&App=Panel' });
console.log('PUT ->', r.status, (await r.text()).slice(0, 200));

// verifica: colunas novas + a Table ainda responde por /lista
const rd2 = await fetch(HOST + '/TablesCMaestro', { method: 'POST', headers: H, body: 'Chave=000005&OrigemID=&App=Panel' });
const c2 = (await rd2.json()).TColunas || [];
console.log('\ncolunas agora:', c2.length);
c2.slice(-4).forEach(c => console.log('  ', c.name, '|', c.label));

const l = await fetch(HOST + '/TablesMaestro5/lista', { method: 'POST', headers: { Authorization: t, 'Content-Type': 'application/json' }, body: JSON.stringify({ Pesquisa: '', Ativo: '1', Ordem: [] }) });
const lj = await l.json();
console.log('\n/lista ainda responde?', Array.isArray(lj.root), '| linhas:', (lj.root || []).length, '| Chave linha:', (lj.root || [])[0]?.Chave);
