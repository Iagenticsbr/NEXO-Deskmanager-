import info from './validador-info.json' with { type: 'json' };
const wh = info.token;
const call = (p) => fetch(wh, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(p) }).then(r => r.text());

console.log('--- config ---');
console.log(await call({ acao: 'config' }));

console.log('\n--- RC BOA ---');
console.log(await call({ acao: 'validar',
  cabecalho: { categoria: 'Compras - Material - Ativo', urgencia: 'media', data_necessidade: '2026-10-20', centro_custo: 'TI-001',
    justificativa: 'Substituicao de 4 notebooks fora de garantia da equipe de vendas, com travamentos que interrompem o atendimento ao cliente.' },
  itens: [{ item: 'Notebook para uso administrativo, 16GB RAM', quantidade: '4', unidade: 'UN', valor_estimado: '28000' }] }));

console.log('\n--- RC RUIM (generico + justificativa fraca) ---');
console.log(await call({ acao: 'validar',
  cabecalho: { categoria: 'Compras - Material - Uso e Consumo', urgencia: 'alta', data_necessidade: '2026-09-15', centro_custo: 'ADM',
    justificativa: 'preciso comprar' },
  itens: [{ item: 'materiais diversos', quantidade: '10', unidade: 'UN', valor_estimado: '500' }] }));
