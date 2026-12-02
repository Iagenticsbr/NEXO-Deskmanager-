# IAG-316 · Painel de report do gestor (Visão geral e dashboards)

Status: rascunho para revisão. Substitui a proposta de Spend Analysis no estilo Envu, que veio de um mal-entendido sobre a task.

## 1. Objetivo

A tela **Sala de comando → Visão geral e dashboards** deve ter tudo que o gestor de compras precisa para:

- saber em 1 minuto como está a área;
- levar para uma reunião (semanal, mensal, com a diretoria) sem montar planilha à mão.

## 2. Como a tela está hoje (hmg, backup de 30/11)

- Menu `torre` no Maestro NEXO (8533) → Maestro **8543 "Nexo - Spend - Torre de Controle Geral"**.
- Ações: `Resumo`, `Dashboards`, `Historicos`. Só perfil master.
- Abas: Visão geral, Uso, Saving, Negociações e SLA, Estratégico, Histórico de RFQs, Histórico de RCs, Histórico de Spend.
- Blocos existentes: funil de compras, insights, casos críticos, uso por centro de custo/categoria/solicitante, saving por cotação/categoria, negociações em andamento/finalizadas, spend por categoria, top 5 fornecedores, evolução mensal, livro de OCs.
- KPIs já calculados: RCs total, RCs aguardando aprovação, taxa de aprovação de RC, cotações em andamento/finalizadas/fora do SLA, SLA médio, ciclo médio RC→OC, total de OCs, valor total de OC, saving total e %, concentração top 3.

O que falta (motivo de a tela parecer "jogada"):

| Falta | Por que importa |
|---|---|
| Meta ao lado de cada número | Sem meta, o gestor não sabe se está bom ou ruim |
| Comparação com o período anterior (▲▼ %) | É a primeira pergunta de toda reunião |
| Filtro de período (mês, trimestre, ano, personalizado) | Hoje é janela fixa (`periodo_dias`) |
| Filtro por área, comprador, categoria | O gestor cobra pessoas e áreas |
| Visão por comprador (equipe) | Não existe; só por solicitante |
| "Pendências que precisam de decisão" | Casos críticos existem, mas sem dono nem ação |
| Data/hora da última atualização visível | Para confiar no número na reunião |
| Exportar / imprimir para reunião (PDF) | É o "report" que a task pede |
| Primeira tela com 8 a 12 indicadores | Hoje a informação está espalhada em 8 abas |

## 3. O que o mercado coloca num painel desses

Resumo da pesquisa:

- Um painel executivo mostra de **8 a 12 indicadores** em uma tela. Cada indicador traz **meta, dono, data de atualização e tendência**. Se precisa rolar a tela, já virou relatório ([ClearPoint](https://www.clearpointstrategy.com/blog/executive-dashboard-examples)).
- O painel do gestor de compras deve focar em **resultado, cobertura e execução**, não só em atividade (ex.: "75 cotações feitas" não diz se gerou valor) ([Learn How To Source](https://blog.learnhowtosource.com/10-procurement-kpis-driving-cpo/)).
- KPIs que se repetem nas fontes: saving realizado, spend sob gestão, compliance (compra fora do processo), ciclo de compra, desempenho de fornecedor, risco de fornecedor ([Ivalua](https://www.ivalua.com/blog/procurement-dashboard/), [Varisource](https://www.varisource.com/blog/procurement-dashboard-kpis-types-why-dashboards-fail)).
- Painel e relatório em PDF resolvem problemas diferentes. Para reunião, o ideal é ter os dois: tela para acompanhar e um "snapshot" exportável do período ([CX Reports](https://cx-reports.com/blog/report-templates-vs-dashboards), [FanRuan](https://www.fanruan.com/en/blog/what-is-report-dashboard)).

Conteúdo das fontes resumido com outras palavras.

## 4. Estrutura proposta

### 4.1 Topo (fixo em todas as abas)

- Filtros: período, comparar com (período anterior / mesmo período do ano passado), área, comprador, categoria.
- "Atualizado em dd/mm hh:mm".
- Botão **Gerar report da reunião** (PDF/impressão do período filtrado).

### 4.2 Aba "Visão geral": a tela do gestor (cabe sem rolar)

Linha 1, os 8 indicadores principais. Cada um com valor, meta, ▲▼ vs período anterior e mini tendência:

| # | Indicador | Fórmula | Dado existe? |
|---|---|---|---|
| 1 | Valor comprado (OC) | soma OC emitidas no período | sim (T11) |
| 2 | Saving realizado | estimado − valor OC; e % | sim (já calculado) |
| 3 | Spend sob gestão | OC que passou por cotação ÷ total OC | a confirmar |
| 4 | Compras fora do processo | OC sem RC ou sem cotação ÷ total | a confirmar |
| 5 | Ciclo RC → OC (dias) | média | sim (já calculado) |
| 6 | Cotações no SLA | % dentro do SLA | sim (já calculado) |
| 7 | Backlog | RCs + cotações em aberto, e quantas atrasadas | sim |
| 8 | Taxa de aprovação de RC | aprovadas ÷ decididas | sim (já calculado) |

Linha 2:

- **Precisa de decisão:** RCs travadas, cotações fora do SLA, OCs grandes aguardando. Cada item com dono, dias parado e link para agir.
- **Evolução mensal:** valor comprado e saving, últimos 12 meses.

Linha 3:

- **Equipe:** por comprador, mostra carga em aberto, concluídas no período, ciclo médio, % no SLA e saving.
- **Onde vai o dinheiro:** top categorias e top 5 fornecedores, com % de concentração.

### 4.3 Abas de detalhe (mantêm o que já existe, reorganizado)

| Aba nova | Junta o que hoje está em |
|---|---|
| Operação | Uso, Negociações e SLA, funil |
| Resultado | Saving, Histórico de Spend |
| Fornecedores | Top fornecedores, concentração, Estratégico |
| Equipe | nova: por comprador e por área |
| Históricos | Histórico de RFQs, Histórico de RCs, Livro de OCs |

### 4.4 Report da reunião (PDF)

Uma página, gerada do período filtrado:

1. Resumo em 3 linhas: o que melhorou, o que piorou e o que precisa de decisão.
2. Os 8 indicadores com meta e variação.
3. Lista "precisa de decisão".
4. Equipe (tabela curta).
5. Top categorias e fornecedores.

## 5. Pontos a confirmar com o time

1. Quais **metas** usar em cada indicador e onde guardá-las (nova Table de configuração?).
2. "Área" do gestor: centro de custo, departamento ou equipe de compradores?
3. Existe o campo **comprador responsável** na RC/cotação/OC?
4. PDF: impressão do navegador (mais simples) ou arquivo gerado no Maestro?
5. Na hmg, o 8543 lê a Table 21. Na hmg ela é `Nexo_Alcada_Auditoria`, e os Perfis estão na 42. Confirmar se a numeração bate com prod. Isso pode ser parte do motivo de a tela aparecer vazia na hmg.
6. Melhorar a tela 8543 atual (recomendado: reaproveita os cálculos) ou criar uma nova?

## 6. Próximos passos

1. Revisão desta estrutura com o cliente interno.
2. Protótipo em HTML local com dados reais.
3. Aprovação escrita.
4. Implementação no 8543 (em hmg, com backup antes).
5. Changelog da entrega.
