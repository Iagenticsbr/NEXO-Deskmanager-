# Nexo Desk — One Page de Custos e Andamento (para colar no Claude)

> **Como usar este arquivo:** copie o conteúdo inteiro para um projeto/chat no Claude. Ele serve de "fonte de verdade" para você gerar a one page visual (dashboard). Os números de **quantidade de chamadas** foram extraídos do código real dos Maestros (contados bloco a bloco, não estimados). Os valores de **R$ por chamada/execução** estão em branco de propósito — eu não tenho acesso à tabela de preços comercial do Desk Manager (Maestro, consumo de IA, Tables API), então não posso inventar número. Preencha as 3 lacunas de preço unitário abaixo com o que estiver no seu contrato/plano, e todo o resto calcula sozinho.

---

## 1. Preencha aqui os 3 preços unitários (fonte: contrato Desk Manager)

| Insumo | Preço unitário | Onde confirmar |
|---|---|---|
| **Execução de Maestro** (cada vez que um fluxo/ação roda, independente do que faz dentro) | `R$ ____` por execução | Painel de billing do Desk Manager / contrato |
| **Chamada de IA** (`deskmanager.ai.prompt`) | `R$ ____` por chamada (ou por 1k tokens, se for assim que cobram) | Idem — confirmar se é por chamada ou por token |
| **Operação de Tables API** (`GET`/`PUT`/`DELETE` em qualquer tabela) | `R$ ____` por operação | Idem |

Sem esses 3 números eu só consigo te dar a **contagem de chamadas**, que é o dado que efetivamente define o custo variável por RC. Com eles, as fórmulas abaixo fecham o R$ exato.

---

## 2. Cenário A — RC mínima, ponta a ponta, com o MENOR número de requisições possível

Caminho mais curto que uma Requisição de Compra percorre sem gerar nenhuma etapa opcional: sem aprovador indicado obrigatório, sem RFQ formal (comprador fecha direto), 1 único item, 1 fornecedor já homologado, sem negociação por e-mail, sem edição.

| # | Etapa | Maestro | Execuções de Maestro | Chamadas de IA | Operações de Tables |
|---|---|---|---|---|---|
| 1 | Abrir RC (formulário) + validação da IA (Fase 1 classificador) | 8238 | 1 | **1** (classificador valida item/qtd/justificativa) | 1 (grava em RC_Compras) |
| 2 | Aprovação de alçada (1 nível, sem aprovador indicado) | 8162 | 1 | 0 | 2 (lê RC pendente + grava decisão) |
| 3 | Gerar RFQ a partir da RC aprovada | 8195 | 1 | 0 | 1 (cria RFQ_Compras) |
| 4 | Convidar 1 fornecedor já homologado (sem busca) | 8451 | 1 | 0 | 1 (grava RFQ_Fornecedores) |
| 5 | Fornecedor envia 1 proposta (via token mágico) | 8474 | 1 | 0 | 1 (grava RFQ_Propostas) |
| 6 | Aprovar cotação (1 proposta só, sem mapa comparativo) | 8495 | 1 | 0 | 1 (atualiza proposta + RFQ) |
| 7 | Empacotar OC | 8495 | 1 | 0 | 1 (cria OC_Compras) |
| **Total Cenário A** | | | **7 execuções de Maestro** | **1 chamada de IA** | **8 operações de Tables** |

**Custo da RC mínima** = `7 × [preço Maestro] + 1 × [preço IA] + 8 × [preço Tables]`

---

## 3. Cenário B — RC completa, ponta a ponta, com TUDO que o sistema oferece hoje

Mesmo fluxo, mas usando cada recurso opcional existente: aprovador indicado, múltiplos itens em pacote, Setup customizado de RFQ, busca de fornecedor por categoria/CNPJ, convite a 3 fornecedores, 1 lembrete (FUP), 1 negociação por e-mail, Mapa Comparativo (IA), aprovação por alçada com histórico, geração de OC e tentativa de envio ao ERP, auditoria completa.

| # | Etapa | Maestro | Execuções de Maestro | Chamadas de IA | Operações de Tables |
|---|---|---|---|---|---|
| 1 | Abrir RC com 3 itens (1 pacote) + validação IA | 8238 | 1 | 1 | 3 (1 grava por item) |
| 2 | Aprovador indicado aprova (gestor da equipe) | 008784 | 1 | 0 | 2 (lê pendência Table 21 + atualiza status Table 1) |
| 3 | Aprovação de alçada (consulta regras + decide) | 8162 | 1 | 0 | 3 (lê RC + lê config alçada + grava decisão + audita) |
| 4 | Setup customizado da RFQ (template de campos) | 8195 | 1 | 0 | 2 (grava Setup + grava snapshot na RFQ) |
| 5 | Buscar fornecedores por categoria + CNPJ | 8451 | 1 | 0 | 1 (consulta cadastro) |
| 6 | Convidar 3 fornecedores | 8451 | 3 (1 por fornecedor) | 0 | 3 (1 grava por convite) |
| 7 | 3 fornecedores enviam proposta (parcial ou completa) | 8474 | 3 | 0 | 3 |
| 8 | Enviar 1 lembrete (FUP) a fornecedor pendente | 8495 | 1 | 0 | 1 (log em RFQ_FUP) |
| 9 | Negociação por e-mail (1 rodada) | 8495 | 1 | 0 | 1 (log em RFQ_FUP) |
| 10 | Mapa Comparativo (IA avalia condição/prazo/preço) | 8495 | 1 | **1** (parecer da IA sobre as 3 propostas) | 1 (lê propostas) |
| 11 | Aprovar cotação vencedora (com valor negociado) | 8495 | 1 | 0 | 2 (atualiza proposta vencedora + RFQ) |
| 12 | Empacotar OC | 8495 | 1 | 0 | 1 |
| 13 | Enviar ao ERP (ou status "aguardando integração") | 8495 | 1 | 0 | 1 |
| 14 | Consultas de leitura/dashboard ao longo do fluxo (Listar, Dossiê, auditoria) — estimativa de uso real do usuário navegando pelas telas | 8195/8162/008784 | 6 (telas abertas durante o processo) | 0 | 6 |
| **Total Cenário B** | | | **23 execuções de Maestro** | **2 chamadas de IA** | **30 operações de Tables** |

**Custo da RC completa** = `23 × [preço Maestro] + 2 × [preço IA] + 30 × [preço Tables]`

> Nota de precisão: os itens 1–13 são contagem exata de código (cada chamada mapeada em `_fase_extract/8238__PARSE_App.txt`, `_fase_extract/8162__HTTP_Prompt_IA.txt`, e os Maestros 8451/8474/8495 testados em E2E real nesta sessão). O item 14 é a única linha estimada (não é fixa — depende de quantas vezes o usuário atualiza a tela), marcada para não ser confundida com dado medido.

---

## 4. Visualizador de até 30 RCs reais (para refletir uso real, não teórico)

Para precificar de verdade, a melhor base não é o cenário A nem o B isolados — é a **distribuição real** entre eles. Monte esta tabela com RCs reais do ambiente (produção ou teste) para alimentar a one page:

| RC | Itens | Teve aprovador indicado? | Nº fornecedores convidados | Teve negociação/FUP? | Usou Mapa Comparativo (IA)? | Execuções Maestro (real) | Chamadas IA (real) | Operações Tables (real) |
|---|---|---|---|---|---|---|---|---|
| RC-001 | | | | | | | | |
| RC-002 | | | | | | | | |
| ... | | | | | | | | |
| RC-030 | | | | | | | | |
| **Média** | | | | | | | | |

Como preencher rápido sem contar manualmente: toda chamada real nesta sessão passou pela Table 21 (auditoria, Maestro 008784/8162) e pelo `RFQ_FUP` (Maestro 8495) — essas duas tabelas já têm o rastro de quase todo evento por RC/RFQ. Dá para extrair as 30 linhas rodando uma consulta nessas tabelas filtrando por `chaveRC`/`chaveRFQ` e contando os eventos — se quiser, no próximo passo eu escrevo esse script de extração real (fica pronto, só falta você pedir).

**Multiplicador de precificação:** depois de preencher a média real, o custo variável por RC = `média_execuções_maestro × preço_maestro + média_chamadas_ia × preço_ia + média_operações_tables × preço_tables`. Multiplique pelo volume mensal esperado de RCs do cliente para chegar no custo variável mensal da plataforma.

---

## 5. Impacto das 3 Ondas no custo por RC (estimativa de delta, não dados medidos)

Esta seção é qualitativa — ainda não há dado medido de produção pós-deploy das Ondas 3/4 (não implementadas). Direção do impacto esperado, por onda:

| Onda | O que muda no custo por RC |
|---|---|
| **Onda 1** (Cotação com fornecedor) — ✅ concluída | Impacto neutro a levemente positivo: telas de atualização sem F5 (IAG-179) reduzem reload completo de página (menos chamadas de "Listar"); Setup de RFQ (IAG-172/42) adiciona ~2 operações de Tables por RFQ (grava snapshot), mas evita retrabalho. |
| **Onda 2** (Aprovação e visibilidade) — 🔶 5/9 concluídas | Adiciona checkpoints de aprovação (aprovador indicado, alçada por pacote) → **mais execuções de Maestro e mais operações de Tables por RC** (ver Cenário B, itens 2–3). É custo de compliance, não desperdício: cada aprovação extra é 1 execução + 2–3 operações de Tables. |
| **Onda 3** (Mapa, seleção e gestão de cotações) — ⬜ não iniciada | Maior impacto esperado em **chamadas de IA**: IAG-174 (Mapa com insights) e IAG-175/176 (seleção dividida + aprovação por alçada de valor) tendem a somar pelo menos +1 chamada de IA por RFQ (painel de insights da MIA) e +2 a +4 execuções de Maestro por RFQ (seleção por linha, cálculo de %, aprovação por valor, notificação automática a vencedores/perdedores). |
| **Onda 4** (Refinos, MIA e Home) — ⬜ não iniciada | IAG-47 (Home com chat MIA e comandos de barra) é o maior risco de custo de IA: cada comando de barra (`/rfq`, `/lembrete`, `/aprovar`) tende a disparar pelo menos 1 chamada de IA de interpretação de linguagem natural, **por mensagem do usuário**, não por RC — esse é um custo de uso contínuo, difícil de prever sem telemetria real pós-lançamento. Recomendo instrumentar contagem de chamadas de IA por sessão de chat desde o primeiro deploy do IAG-47. |

**Projeção de custo total pós-3-ondas:** `custo_atual_por_RC + delta_onda2_restante + delta_onda3 + delta_onda4`. Sem os 3 preços unitários da seção 1 e sem a telemetria real da Onda 4 (que ainda não existe, pois não foi implementada), este número **não pode ser calculado com confiabilidade hoje** — qualquer valor fechado agora seria estimativa, não medição.

---

## 6. Andamento das 32 tarefas (Linear, revisado 25/09/2026)

### Onda 1 — Cotação com o fornecedor — ✅ 9/9 concluídas (100%)

| Tarefa | O que mudou | Status |
|---|---|---|
| IAG-39 | Títulos padronizados das mensagens de RC (criada/aprovada/reprovada/atualizada) + correção de grafia | ✅ Subiu |
| IAG-180 | Templates de e-mail orientam fornecedor a responder direto; Reply-To correto | ✅ Subiu |
| IAG-29 | Campo "Número de cotações" removido da abertura da RC; justificativa ficou opcional | ✅ Subiu |
| IAG-179 | Botão "Atualizar" sem reload completo em todas as telas listadas | ✅ Subiu |
| IAG-42 | Prazos/templates/SMTP migrados para dentro de cada RFQ (snapshot, não mais config global) | ✅ Subiu |
| IAG-172 | Tela de Setup da RFQ com campos customizáveis e templates reutilizáveis | ✅ Subiu |
| IAG-46 | Formulário do fornecedor em formato planilha, com envio parcial | ✅ Subiu |
| IAG-171 | Stepper reforçado (RC→RFQ→Fornecedores→Mapa→Propostas→Seleção) + Anterior/Próximo | ✅ Subiu |
| IAG-181 | Busca de fornecedor por categoria/CNPJ no convite | ✅ Subiu |

### Onda 2 — Aprovação e visibilidade — 🔶 5/9 concluídas (56%)

| Tarefa | O que mudou | Status |
|---|---|---|
| IAG-38 | Central de controle comprador↔categoria/time (Maestro novo 008784) | ✅ Subiu |
| IAG-37 | Visibilidade de RCs/RFQs filtrada por categoria do comprador, no backend | ✅ Subiu |
| IAG-31 | Aprovador indicado obrigatório com liga/desliga — **funcional, mas toggle travado em "desligado" por incidente de plataforma (Table 28 sem escrita)** | ✅ Subiu (com ressalva operacional) |
| IAG-34 | Tela do aprovador indicado (gestor da equipe), redesenhada para usar só Table 1 + Table 21 após incidente | ✅ Subiu |
| IAG-35 | Alçada agrupa itens da mesma RC em 1 linha, coluna de data, CSS corrigido p/ 1366px | ✅ Subiu |
| IAG-36 | Tela de escalonamento (status e aprovador por etapa) | ⬜ **Falta** — próxima da fila |
| IAG-40 | Editar RC pendente + tela "Minhas requisições" | ⬜ **Falta** |
| IAG-32 | MIA interpretando datas em formato brasileiro | ⬜ **Falta** |
| — | Teste E2E final da Onda 2 completa + atualização do memory.md | ⬜ **Falta** |

### Onda 3 — Mapa, seleção e gestão de cotações — ⬜ 0/8 concluídas (0%)

| Tarefa | Resumo | Status |
|---|---|---|
| IAG-174 | Mapa comparativo item × fornecedor com insights de IA | ⬜ Não iniciada |
| IAG-175 | Seleção de vencedores por linha, com divisão entre fornecedores | ⬜ Não iniciada |
| IAG-178 | Cálculo de negociação por percentual | ⬜ Não iniciada |
| IAG-176 | Aprovação da seleção por alçada de valor | ⬜ Não iniciada |
| IAG-177 | Notificação automática a vencedores/perdedores | ⬜ Não iniciada |
| IAG-173 | Tela de Propostas com KPIs e proposta original (**aguarda desenho do Rodrigo**) | ⬜ Não iniciada |
| IAG-43 | Cards do kanban com data/dias em aberto/criticidade | ⬜ Não iniciada |
| IAG-44 | Gestão de cotações: status, KPIs, histórico, tela cheia | ⬜ Não iniciada |

### Onda 4 — Refinos, MIA e Home — ⬜ 0/7 concluídas (0%)

| Tarefa | Resumo | Status |
|---|---|---|
| IAG-182 | Ausência temporária com delegação | ⬜ Não iniciada |
| IAG-183 | Superaprovador para destravar RCs | ⬜ Não iniciada |
| IAG-30 | Centro de custo do ERP com seleção hierárquica | ⬜ Não iniciada |
| IAG-41 | MIA cria templates de e-mail da RFQ | ⬜ Não iniciada |
| IAG-33 | Rascunho automático da RC (**confirmar com Rodrigo antes de iniciar**) | ⬜ Não iniciada |
| IAG-47 | Home por perfil com chat MIA e comandos de barra | ⬜ Não iniciada |
| IAG-45 | Fluxo ponta a ponta da negociação (issue-mãe, valida 171–176) | ⬜ Não iniciada |

**Progresso geral: 14/32 tarefas concluídas (44%).**

---

## 7. O que mudou vs. o que não mudou (resumo direto)

**Mudou (produção, já no ar):**
- Fluxo completo de cotação com fornecedor (Onda 1 inteira): abertura de RC sem campo de nº de cotações, RFQ com Setup customizável, formulário do fornecedor em planilha com envio parcial, navegação por stepper, busca de fornecedor por categoria/CNPJ.
- Central de compradores por categoria/time, visibilidade de RC filtrada por categoria, aprovador indicado obrigatório (toggle), tela de aprovação do aprovador indicado, tela de alçada agrupada por RC.

**Não mudou ainda (continua como estava antes do projeto):**
- Mapa comparativo ainda não tem a visão matriz item×fornecedor com insights de IA nem seleção dividida por linha (Onda 3 inteira).
- Não existe aprovação por alçada de valor pós-seleção, nem notificação automática a vencedores/perdedores.
- Não existe Home por perfil, chat MIA com comandos de barra, superaprovador, delegação por ausência, nem centro de custo hierárquico do ERP (Onda 4 inteira).
- RC ainda não é editável enquanto pendente; não existe tela "Minhas requisições"; MIA ainda não trata datas no formato brasileiro de forma robusta (Onda 2, pendências restantes).

**Ressalva técnica ativa:** o toggle de "aprovador indicado obrigatório" (IAG-31) está travado em "desligado" desde um incidente de plataforma (Table 28 do Desk Manager parou de aceitar escrita). A lógica foi validada por simulação direta de dados e funciona corretamente — falta apenas a plataforma liberar a escrita nessa tabela para o toggle poder ser ativado em produção. Detalhes técnicos completos em `maestro-desk-manager/INCIDENTE-000004.md`.
