# IAG-316 · Painel do gestor na Sala de comando

Relatório para a reunião de revisão. Cada seção corresponde a um slide.

---

## 1. Contexto

- **Tela:** Nexo → Sala de comando → **Visão geral e dashboards** (Maestro 8543, homologação `iagenticshmg`).
- **Pedido:** a tela tem que mostrar tudo que o gestor de compras precisa para acompanhar a área e levar para uma reunião.
- **Problema:** a tela tinha 8 números soltos, sem meta, sem comparação e sem dizer o que fazer.
- **Ajuste de escopo:** a primeira explicação da task falava de um Spend no estilo do dashboard da Envu. Na reunião ficou claro que o pedido é o painel de report do gestor.

## 2. O que o mercado coloca num painel desses

- Um painel executivo cabe em uma tela, com **8 a 12 indicadores**.
- Cada indicador traz **meta, tendência e data de atualização**. Sem meta, o número não diz se está bom ou ruim.
- O foco é **resultado e execução**: saving, gasto sob gestão, compras fora do processo, ciclo e SLA.
- Para a reunião, além da tela, um **report do período** que dá para salvar.

Fontes: ClearPoint (exemplos de painel executivo), Learn How To Source (KPIs de compras), Ivalua e Varisource (dashboards de procurement).

## 3. Antes × depois

- Antes: `IAG-316 - Painel do gestor - 2026-12-02 - print antes.png`
- Depois: `IAG-316 - Painel do gestor - 2026-12-02 - print depois.png`
- Lado a lado: `IAG-316 - Painel do gestor - 2026-12-02 - print antes e depois.png`

| Antes | Depois |
|---|---|
| 8 contadores soltos | 8 indicadores com meta, situação e variação |
| Sem comparação | Comparação com o período anterior (▲▼) |
| Sem filtro além do período | Filtros por categoria e comprador |
| "Casos críticos" sem dono | "Precisa de decisão" com responsável e dias parado |
| Sem visão da equipe | Equipe por comprador |
| Nada para levar à reunião | Botão "Baixar report da reunião" |

## 4. Os 8 indicadores

| Indicador | O que mede | Meta padrão |
|---|---|---|
| Valor comprado | Soma das OCs no período | sem meta |
| Saving realizado | Estimado − negociado, em % | ≥ 5% |
| Spend sob gestão | % do valor de OC com 2 ou mais propostas | ≥ 80% |
| Compras fora do processo | % de OCs sem RC ou sem cotação | ≤ 10% |
| Ciclo RC → OC | Dias, em média | ≤ 15 dias |
| Cotações no SLA | % fechadas em até 7 dias | ≥ 90% |
| Backlog em aberto | RCs e cotações em aberto; atrasadas | 0 atrasadas |
| Aprovação de RC | Aprovadas ÷ decididas | sem meta |

Cada card mostra o valor, a situação (na meta, atenção, fora da meta), a variação contra o período anterior e um mini gráfico dos últimos 12 meses.

## 5. O resto da tela

- **Precisa de decisão:** RCs paradas há 3 dias ou mais, cotações fora do SLA e OCs com erro no ERP. Cada item com responsável e dias parado.
- **Evolução mensal:** valor em OC dos últimos 12 meses.
- **Equipe:** por comprador, cotações abertas, atrasadas e concluídas, % no SLA, ciclo e saving.
- **Onde vai o dinheiro:** gasto por categoria, top 5 fornecedores e concentração.
- **Report da reunião (PDF):** o botão baixa um PDF de 1 a 2 páginas com resumo (melhorou, piorou, fora da meta), indicadores, pendências, equipe e gastos. Exemplo com os dados do hmg: `IAG-316 - Painel do gestor - 2026-12-02 - report da reuniao (exemplo).pdf` e `IAG-316 - Painel do gestor - 2026-12-02 - print report da reuniao.png`.
- As outras 7 abas continuam iguais.

## 6. O que a tela já mostra no hmg (dados de 90 dias)

| Indicador | Valor |
|---|---|
| Valor comprado | R$ 3,09 mi em 246 OCs (+27% vs período anterior) |
| Saving | 9,1% (R$ 10,00) |
| Spend sob gestão | 0% |
| Compras fora do processo | 28,9% |
| Cotações no SLA | 20% |
| Backlog | 5 itens, 4 atrasados |

Os números ruins vêm principalmente dos **dados do hmg**, e não da tela:
- a maioria das OCs não está ligada a uma RC ou cotação, então aparecem como fora do processo e sem categoria;
- nenhuma cotação tem **comprador responsável** preenchido, então a Equipe mostra só "(sem comprador)";
- muitos registros são de teste.

A tela já deixa essas lacunas à vista, e esse também é um ganho.

## 7. Como foi feito, com segurança

- Só 2 blocos do Maestro 8543 mudaram. Os outros 11 e o fluxo ficaram iguais.
- **Backup** antes de cada publicação e **comando para voltar** a versão anterior.
- Os números antigos foram conferidos com dados de teste nos 4 períodos e deram iguais aos da versão anterior.
- Simulação antes de publicar. Ela detectou que outra pessoa tinha alterado o mesmo Maestro no meio do trabalho, e a mudança dessa pessoa foi mantida.
- **Problema encontrado e corrigido:** na primeira publicação a página abriu como texto por cerca de 10 minutos. Quando o HTML tem estilo de impressão, a plataforma devolve a página codificada. Removido o estilo, e o caso ficou documentado para o time.
- Tudo registrado: changelog, memória do projeto e scripts no GitHub (branch `Marcos`).

## 8. Decisões para a reunião

1. **Metas:** os valores padrão servem? Dá para trocar sem mexer no código.
2. **Spend sob gestão:** usar "OC com 2 ou mais propostas" como regra?
3. **Fora do processo:** OC sem RC ou sem cotação. Existe exceção, como contrato ou compra recorrente?
4. **Área do gestor:** filtrar também por centro de custo?
5. **Comprador responsável:** tornar obrigatório na cotação, para a Equipe funcionar.
6. **Produção:** depois de aprovado, levar para o Maestro 8704.

## 9. Próximos passos

1. Ajustar o que for pedido na revisão.
2. Configurar as metas acordadas.
3. Rodar a regressão do Nexo.
4. Publicar na produção, com backup.
5. Fechar o changelog com o número da versão.
