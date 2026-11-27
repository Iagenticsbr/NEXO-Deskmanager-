import { auth, HOST } from './dm.mjs';

const COLS = [
  { label: 'codigo',           type: 'text', desc: 'Codigo do material (chave de negocio, unico)', grid: 'S', required: 'S' },
  { label: 'descricao',        type: 'text', desc: 'Descricao / nome do material ou servico',       grid: 'S', required: 'S' },
  { label: 'categoria',        type: 'text', desc: 'Categoria de gasto (TI e Tecnologia, Facilities e Infraestrutura, Administrativo e Escritorio, Marketing e Eventos, RH e Treinamento, Operacoes e Logistica)', grid: 'S', required: 'S' },
  { label: 'subcategoria',     type: 'text', desc: 'Subcategoria (opcional)',                        grid: 'S', required: 'N' },
  { label: 'unidade',          type: 'text', desc: 'Unidade de medida (UN, Servico, Licenca, Mensalidade, Diaria, Hora, Kg, Caixa, Outro)', grid: 'S', required: 'S' },
  { label: 'preco_referencia', type: 'text', desc: 'Preco unitario de referencia (numero, ex.: 1250.90)', grid: 'S', required: 'N' },
  { label: 'moeda',            type: 'text', desc: 'Moeda (BRL padrao)',                             grid: 'N', required: 'N' },
  { label: 'fornecedor_padrao',type: 'text', desc: 'Fornecedor homologado padrao (nome ou CNPJ, opcional)', grid: 'N', required: 'N' },
  { label: 'ncm',              type: 'text', desc: 'NCM (opcional)',                                 grid: 'N', required: 'N' },
  { label: 'conta_contabil',   type: 'text', desc: 'Conta contabil (opcional)',                      grid: 'N', required: 'N' },
  { label: 'ativo',            type: 'text', desc: 'S = disponivel para requisicao, N = inativo',    grid: 'S', required: 'N' },
  { label: 'palavras_chave',   type: 'text', desc: 'Sinonimos e termos alternativos de busca, separados por virgula (opcional)', grid: 'N', required: 'N' },
  { label: 'busca',            type: 'text', desc: 'Campo gerado na importacao (codigo + descricao + categoria + palavras-chave) - nao editar', grid: 'N', required: 'N' },
];

const TColunas = COLS.map(c => ({
  name: '', type: c.type, label: c.label, description: c.desc,
  grid: c.grid, import: 'S', export: 'S', required: c.required, Ex: '0',
}));

const TPerms = ['4', '5', '6'].map(p => ({
  CodPerfil: p, criar: 'S', editar: 'S', excluir: (p === '4' ? 'S' : 'N'),
  exportar: 'S', tipoview: '0', operador: '', Ex: '0',
}));

const dados = {
  TTableCMaestro: {
    Chave: '', Titulo: 'Nexo_Catalogo', App: 'Panel', Anexo: 'N',
    AISearch: '0', AIRetorno: '0', DispBIs: '0', Kanban: '', CamposExtras: '',
  },
  TPerms,
  TColunas,
};

const t = await auth();
const body = 'Dados=' + encodeURIComponent(JSON.stringify(dados)) + '&Menu=TablesCMaestro&App=Panel';
const r = await fetch(HOST + '/TablesCMaestro', {
  method: 'PUT',
  headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
  body,
});
const txt = await r.text();
console.log('HTTP', r.status);
console.log(txt.slice(0, 400));

// releitura: confere colunas e pega o numero da Table
const lst = await fetch(HOST + '/TablesCMaestro/lista', {
  method: 'POST', headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
  body: 'Dados=' + encodeURIComponent(JSON.stringify({ Pesquisa: 'Nexo_Catalogo', Ativo: '1', Ordem: [] })) + '&App=Panel&Mobile=false',
});
const lj = await lst.json();
const row = (lj.root || []).find(x => x.Titulo === 'Nexo_Catalogo');
console.log('\nTable criada:', row ? row.Chave + ' / ' + row.Titulo : '(nao encontrada)');
if (row) {
  const cfg = await fetch(HOST + '/TablesCMaestro', {
    method: 'POST', headers: { Authorization: t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body: 'Chave=' + row.Chave + '&OrigemID=&App=Panel',
  });
  const cj = await cfg.json();
  console.log('colunas:');
  (cj.TColunas || []).forEach(c => console.log('  ' + c.name + ' -> ' + c.label));
  console.log('\n>>> numero da Table (TablesMaestro' + parseInt(row.Chave, 10) + ')');
}
