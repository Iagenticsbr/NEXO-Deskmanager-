---
name: nexo-desk-proxima-fase
description: Implantar na Desk Manager as 32 tarefas da próxima fase do NEXO (projeto Nexo Desk no Linear, issues IAG-29 a IAG-47 e IAG-171 a IAG-183), na ordem certa, respeitando dependências, regras de compliance e o critério de pronto de cada uma. Use ao iniciar, continuar, testar ou revisar qualquer tarefa IAG do Nexo Desk, ao abrir o spec de uma onda, ou quando perguntarem qual é a próxima tarefa, o que falta ou se a fase está no prazo. Funciona junto com a skill da Desk Manager, que traz as convenções da plataforma.
metadata:
  projeto: Nexo Desk (Linear, team Iagentics)
  dono: Ronaldo Bueno
  atualizado: 2026-09-25
  entrega-da-fase: 2026-11-11
---

# NEXO Desk · Próxima fase

Esta skill diz **o que construir, em que ordem e quando está pronto**. **Como** construir dentro da Desk Manager (Maestro, Tables, Embeds HTML, crons, API, autenticação) vem da **skill da Desk**, que deve estar carregada junto. Se as duas parecerem conflitar, a skill da Desk decide a forma de implementar e esta decide o escopo e a ordem.

O NEXO já roda na Desk com o ciclo RC → alçada → RFQ → OC (33 de 40 itens do checklist validados). Esta fase aplica as 32 decisões da reunião de 18/09 com o Rodrigo. Meta: desenvolvimento pronto em **09/11/2026**, homologação com o Rodrigo e entrega em **11/11/2026**.

## Antes da primeira tarefa

1. Confirme que a skill da Desk está ativa. Se não estiver, pare e peça para carregá-la; não invente convenções da plataforma.
2. Pergunte ao Ronaldo quais tarefas já estão concluídas (ou leia o status no Linear, se houver acesso). Nunca presuma que o ponto de partida é a tarefa 1.
3. Procure no workspace os datasets de teste `nexo_rcs_carga_teste_500_v2.csv` e `nexo_masterdata_500_materiais_servicos.csv`. Se existirem, use-os nos testes; se não, peça.

## Regras que valem para todas as tarefas

1. **Uma tarefa por vez, na ordem da tabela abaixo.** Não comece uma tarefa cuja dependência não está concluída. Se o Ronaldo pedir para pular, avise qual dependência fica aberta e siga.
2. **Escopo = o cartão.** Implemente o "Como fazer" e prove o "Pronto quando" do cartão em `references/tarefas.md`. Ideia boa fora do cartão vira sugestão de follow-up no relatório, não código.
3. **Estrutura das Tables não muda sozinha.** Criar tabela, criar ou alterar coluna é operação manual do Ronaldo. Quando a tarefa precisar disso, liste as mudanças (tabela, coluna, tipo, valor padrão) e espere a confirmação antes de escrever código que dependa delas.
4. **Permissão se aplica no back-end.** Filtros de visibilidade e bloqueios de aprovação ficam nos fluxos do Maestro, nunca só no Embed. Teste acessando por URL/API direto.
5. **Ninguém aprova a própria demanda.** Vale para solicitante, comprador (inclusive na seleção), delegado e superaprovador. Toda tarefa de aprovação testa esse caso.
6. **Não quebre o que já funciona.** Acesso do fornecedor por token mágico, atualização de proposta (preço e anexo), cópia oculta que captura respostas, detecção de RC duplicada em 30 dias e o tom direto da resposta da análise de alçada (ajustado com o Rodrigo) precisam continuar iguais. Reteste o que a tarefa tocar.
7. **Configuração do evento é snapshot.** O que a RFQ usa (prazos, template, SMTP, formulário) é gravado nela; mudar o padrão global não altera RFQ aberta.
8. **E-mail é idempotente.** Todo disparo automático registra o envio no histórico e não reenvia se já foi.
9. **Limites da Tables API.** Payload em torno de 150 KB e erros 500/413 intermitentes: use retry com espera e divida o salvamento de listas grandes (100 itens de proposta, mapa comparativo).
10. **Português do Brasil na interface.** Datas em dd/mm/aaaa, moeda R$ 1.000,00, termos "Requisição de compras", "RC", "RFQ", "OC".

## Como executar cada tarefa

1. **Localizar.** Ache a próxima tarefa na tabela de ordem e confirme que as dependências estão concluídas.
2. **Ler o cartão** em `references/tarefas.md` (objetivo, decisão da reunião, como fazer, pronto quando).
3. **Mapear o impacto na Desk** com a skill da Desk: fluxos do Maestro, Tables, Embeds e crons que a tarefa toca. Liste-os.
4. **Plano curto** (até 10 linhas): o que muda em cada peça, mudanças de estrutura necessárias (regra 3) e como cada item do "Pronto quando" será testado. Mostre ao Ronaldo antes de implementar se houver mudança de estrutura ou se a tarefa for de dificuldade 4 ou 5.
5. **Implementar** só o escopo do cartão.
6. **Testar** cada item do "Pronto quando", um por um, e os casos da regra 5 e 6 quando se aplicarem.
7. **Fechar** com o relatório abaixo. Se houver acesso ao Linear, mova a issue para concluída e cole o relatório como comentário.

### Relatório de fechamento

```
IAG-xx · <título>
Status: concluída | parcial | bloqueada
Pronto quando:
- [x] <critério 1> — como foi testado
- [ ] <critério 2> — o que falta e por quê
Peças alteradas na Desk: <fluxos, tables, embeds>
Mudanças de estrutura feitas pelo Ronaldo: <lista ou "nenhuma">
Riscos ou follow-ups: <lista curta>
Próxima tarefa: IAG-yy (dependências ok? sim/não)
```

## Specs do Kiro por onda

Abra **um spec por onda**, não por issue. As instruções prontas para abrir cada spec, com as tarefas, a ordem interna e o que fica fora, estão em `references/specs-por-onda.md`. Ao gerar o `requirements.md`, transforme cada item de "Pronto quando" em um critério de aceite no formato EARS (QUANDO … O SISTEMA DEVE …) e mantenha o código da issue ao lado de cada requisito.

## Ordem de execução e datas

Datas = data de entrega gravada em cada issue do Linear (cenário base, 6 h/dia). Criticidade: Crítica > Alta > Média > Baixa. Dificuldade: 1 (trivial) a 5 (muito complexa). Esforço já considera o uso do Kiro. Feriados descontados: 12/10, 02/11 e 20/11.

| # | Issue | Tarefa | Onda | Crit. | Dif. | Esforço | Entrega | Depende de |
|---|---|---|---|---|---|---|---|---|
| 1 | IAG-39 | Títulos das mensagens de confirmação da RC | 1 | Baixa | 1 | 1 h | 28/09 | — |
| 2 | IAG-180 | Instruir o fornecedor a responder direto ao comprador | 1 | Média | 1 | 1 h | 28/09 | — |
| 3 | IAG-29 | Remover 'Número de cotações' da abertura da RC | 1 | Média | 2 | 2,5 h | 28/09 | — |
| 4 | IAG-179 | Botões de atualizar nas telas sem recarga | 1 | Média | 2 | 2 h | 29/09 | — |
| 5 | IAG-42 | Prazos, templates e SMTP dentro de cada RFQ | 1 | Alta | 3 | 6 h | 30/09 | — |
| 6 | IAG-172 | Tela de Setup da RFQ (formulário customizável) | 1 | Crítica | 4 | 10 h | 01/10 | IAG-42 |
| 7 | IAG-46 | Formulário do fornecedor: cabeçalho + tabela e envio parcial | 1 | Crítica | 4 | 10 h | 05/10 | IAG-172 |
| 8 | IAG-171 | Navegação e cabeçalho do fluxo da RFQ | 1 | Alta | 2 | 3 h | 05/10 | — |
| 9 | IAG-181 | Buscar fornecedor por categoria e CNPJ no convite | 1 | Média | 3 | 5 h | 06/10 | IAG-171 |
| 10 | IAG-38 | Central de controle: comprador ↔ categoria e time | 2 | Alta | 3 | 6 h | 07/10 | — |
| 11 | IAG-37 | Visibilidade das RCs por categoria do comprador | 2 | Alta | 3 | 4 h | 08/10 | IAG-38 |
| 12 | IAG-31 | Aprovador indicado obrigatório (liga/desliga) | 2 | Alta | 2 | 4 h | 09/10 | — |
| 13 | IAG-34 | Tela do aprovador indicado (gestor da equipe) | 2 | Alta | 3 | 6 h | 13/10 | IAG-31, IAG-38 |
| 14 | IAG-35 | Tela de aprovação de alçada: 1 linha por RC | 2 | Alta | 2 | 4 h | 13/10 | — |
| 15 | IAG-36 | Tela de escalonamento: status e aprovador por etapa | 2 | Alta | 3 | 5 h | 14/10 | IAG-31, IAG-34 |
| 16 | IAG-40 | Editar a RC enquanto pendente + 'Minhas requisições' | 2 | Alta | 3 | 5 h | 15/10 | IAG-31 |
| 17 | IAG-32 | MIA interpretando datas no formato brasileiro | 2 | Alta | 2 | 3 h | 15/10 | — |
| 18 | IAG-174 | Mapa comparativo item × fornecedor com insights de IA | 3 | Alta | 4 | 10 h | 19/10 | IAG-46 |
| 19 | IAG-175 | Seleção de vencedores por linha, com divisão | 3 | Alta | 4 | 10 h | 21/10 | IAG-174 |
| 20 | IAG-178 | Cálculo de negociação por percentual | 3 | Média | 2 | 3 h | 21/10 | IAG-175 |
| 21 | IAG-176 | Aprovação da seleção por alçada de valor | 3 | Alta | 4 | 8 h | 23/10 | IAG-175, IAG-36 |
| 22 | IAG-177 | Notificar vencedores e perdedores automaticamente | 3 | Alta | 3 | 5 h | 23/10 | IAG-176, IAG-42 |
| 23 | IAG-173 | Tela de Propostas: KPIs, status e proposta original | 3 | Média | 3 | 6 h | 26/10 | IAG-46 |
| 24 | IAG-43 | Cards do kanban: data, dias em aberto e criticidade | 3 | Média | 2 | 2,5 h | 27/10 | — |
| 25 | IAG-44 | Gestão de cotações: status, KPIs, histórico, tela cheia | 3 | Média | 3 | 8 h | 28/10 | IAG-43 |
| 26 | IAG-182 | Ausência temporária com delegação | 4 | Média | 3 | 5 h | 29/10 | IAG-34 |
| 27 | IAG-183 | Superaprovador para destravar RCs | 4 | Média | 3 | 5 h | 30/10 | IAG-36 |
| 28 | IAG-30 | Centro de custo do ERP com seleção hierárquica | 4 | Média | 4 | 8 h | 03/11 | — |
| 29 | IAG-41 | MIA para criar templates de e-mail da RFQ | 4 | Média | 3 | 5 h | 04/11 | IAG-42 |
| 30 | IAG-33 | Rascunho automático da RC | 4 | Baixa | 2 | 3 h | 04/11 | — |
| 31 | IAG-47 | Home por perfil com chat MIA e comandos de barra | 4 | Média | 5 | 12 h | 06/11 | IAG-34, IAG-40, IAG-44, IAG-182 |
| 32 | IAG-45 | Fluxo da negociação ponta a ponta (issue-mãe) | 4 | Alta | 2 | 4 h | 09/11 | IAG-171, IAG-172, IAG-173, IAG-174, IAG-175, IAG-176 |

As 4 primeiras (IAG-39, 180, 29, 179) são pequenas e cabem juntas no primeiro dia, sem spec. A Onda 1 é a prioridade da ata (Setup da RFQ e formulário do fornecedor).

## Controle de prazo

- **Fim de cada onda:** Onda 1 em 06/10, Onda 2 em 15/10, Onda 3 em 28/10, Onda 4 em 09/11.
- Quando perguntarem se a fase está no prazo, compare a última tarefa concluída com a data dela nesta tabela. Mais de 2 dias úteis de atraso: avise e mostre o cenário conservador (4 h/dia), com entrega em 02/12/2026.
- **Créditos do Kiro:** em 06/10 (fim da Onda 1, 40 h de esforço), confira o consumo. Acima de 1.000 créditos, prefira o modo Auto a fixar um modelo mais caro.

## Pontos em aberto

- **IAG-173 (tela de Propostas):** depende do desenho do Rodrigo. Cobrar até 16/10; sem desenho, seguir a especificação do cartão.
- **IAG-33 (rascunho automático):** confirmar com o Rodrigo antes de começar. Sem confirmação, pular.
- **IAG-30 (centro de custo):** entregar primeiro o upload por planilha. O conector do ERP só entra com o acesso do cliente liberado.
- **Fora desta fase:** login Microsoft, Teams, PDF real da OC, spend completo, homologação com CNPJ/sanções e contratos seguem no projeto [Nexo Azure]. As telas de spend analysis, a APIF e o cálculo de custos também ficaram fora.

## Arquivos desta skill

- `references/tarefas.md` — os 32 cartões completos, em ordem de execução, com dependências e datas.
- `references/specs-por-onda.md` — como abrir o spec de cada onda no Kiro.
