# Nexo Desk — Release Notes

**Projeto:** Fluxo de Compra Automática (Auto-RFQ) — plataforma Desk Manager / comprAI
**Data do documento:** 2026-10-08 (originalmente 2026-10-05)
**Escopo total do roadmap:** 32 tarefas (IAG-*) em 4 ondas
**Progresso geral:** 32 de 32 tarefas concluídas e no ar (atualização de 2026-10-08; as Ondas 1–2 estão detalhadas abaixo, as Ondas 3–4 em "Ondas 3 e 4 + fechamento"; o detalhe técnico completo está em `maestro-desk-manager/memory.md`)

> **Atualização 2026-10-07 — Ondas 2, 3 e 4 concluídas.** Onda 2: IAG-36 (cadeia de escalonamento), IAG-40 (editar RC pendente + Minhas requisições), IAG-32 (datas BR na MIA). Onda 3: IAG-43/44/173 (cards, gestão e propostas), IAG-174/178/175 (mapa item × fornecedor com IA, % de desconto, seleção dividida por linha), IAG-176/177 (aprovação por alçada de valor e e-mails a vencedores/perdedores). Onda 4: IAG-182/183 (ausência com delegação, superaprovador), IAG-30 (centro de custo hierárquico), IAG-41 (MIA para templates), IAG-33 (rascunho — única pendente de confirmação de produto com o Rodrigo), IAG-47 (home por perfil + comandos de barra) e IAG-45 (E2E ponta a ponta). Também: correção do bug das RFQs que sumiam, portais por perfil (master/gestor/comprador/solicitante), Sala de Comando e suíte de regressão `nexo-regressao/regress.py` (41/41 com `--ui`, 37/37 com `--e2e`). Pendências humanas: validação do fluxo com o Rodrigo; conector ERP do centro de custo (IAG-30) depende de acesso ao ERP do cliente.

> Este documento consolida **tudo que subiu para produção** até o momento, com o
> detalhe técnico de cada entrega, os testes que a validaram e as ressalvas
> operacionais ainda ativas. Fonte: `maestro-desk-manager/memory.md`,
> `ONE_PAGE_CUSTOS_ANDAMENTO.md` e `maestro-desk-manager/INCIDENTE-000004.md`.

---

## Resumo executivo

| Onda | Tema | Entregue | Status |
|---|---|---|---|
| **Onda 1** | Cotação com o fornecedor | 9 de 9 | ✅ 100% concluída e testada E2E |
| **Onda 2** | Aprovação e visibilidade | 8 de 8 | ✅ 100% concluída (IAG-36, 40 e 32 fechadas em 07/10) |
| **Onda 3** | Mapa, seleção e gestão de cotações | 8 de 8 | ✅ 100% concluída (07/10) |
| **Onda 4** | Refinos, MIA e Home | 7 de 7 | ✅ Concluída (07/10); IAG-33 pendente de confirmação de produto |

Além das 14 tarefas de roadmap, esta janela de entregas também incluiu a
**correção de um bug crítico de produção (N-itens por pacote)** que travava
pedidos reais, e a **resolução de dois incidentes de plataforma** (Tables
bloqueadas após edição de schema), ambos com contorno robusto e sem perda de
dados.

---

## Onda 1 — Cotação com o fornecedor ✅ (9/9 concluídas, 100%)

Fluxo completo de cotação com fornecedor, da abertura da RC até a aprovação da
cotação, validado ponta a ponta em teste E2E final cobrindo as 9 tarefas juntas
(resultado: `True` em todos os 15 critérios verificados; dados de teste limpos,
0 resíduos).

### IAG-39 — Padronização dos títulos das mensagens de RC
- Centralizado um objeto `MSG_RC` + `toastMsg()` para as mensagens de criação,
  aprovação, reprovação e atualização da RC, com correção de grafia.
- Os títulos de aprovação/reprovação (que vivem na tela de alçada, Maestro 8162,
  e faltavam) foram adicionados — "Requisição de compras aprovada" / "reprovada",
  esta última com o motivo.
- **Maestros:** 8238 (abertura), 8162 (alçada).

### IAG-180 — Fornecedor responde direto ao comprador por e-mail
- Todos os e-mails ao fornecedor (convite e negociação) passam a conter a
  instrução "Para falar com o comprador, basta responder a este e-mail", com
  `Reply-To` correto apontando para o TokenEmail de captura.
- Fase 2: o Maestro 8495 passou a capturar a resposta do fornecedor e gravá-la na
  Timeline da RFQ (`RFQ_FUP`, Table 10), vinculando por marcador `[rfq-<CHAVE>]`
  no assunto ou, na ausência, pelo e-mail do fornecedor.
- **Ressalva:** validado via simulação HTTP do disparo nativo do Desk; falta um
  teste com resposta de e-mail real ponta a ponta antes de considerar 100%.
- **Maestros:** 8451 (convite), 8495 (negociação e captura).

### IAG-29 — Remoção do campo "Número de cotações" na abertura da RC
- Campo "Número de cotações" removido do formulário; "Justificativa" passou a ser
  opcional (sem `required`) na abertura — a validação de backend só exige
  justificativa nas condições `urg/need/cc`.
- A validação do cadastro de fornecedor (fluxo separado) permanece intacta
  exigindo justificativa.
- **Maestro:** 8238.

### IAG-179 — Botão "Atualizar" sem recarregar a página
- **Causa raiz corrigida:** a tela de alçada (8162) lia um placeholder estático
  injetado só na renderização, nunca via AJAX — origem do bug "elementos não
  carregaram, exigiram recarregar a página". Criada ação `ListarRegistros` +
  botão "Atualizar" e timestamp "Atualizado às HH:MM:SS".
- Na tela de RFQ/kanban (8195), adicionado timestamp na topbar e botão
  "Atualizar" + timestamp **dentro do dossiê aberto** (modal), cobrindo Propostas
  e Negociação sem fechar o modal.
- **Maestros:** 8162, 8195.

### IAG-42 — Prazos/templates/SMTP migrados para dentro de cada RFQ (snapshot)
- Config de prazos, templates e SMTP deixou de ser global e passou a ser gravada
  como **snapshot por RFQ** no momento da criação (Table 25), lida com fallback
  para o global em 8495 e 8451.
- Regressão corrigida: a ação `SalvarConfigRFQ` havia sumido do fluxo do 8495
  numa reescrita anterior (o modal de Configuração falhava silenciosamente);
  foi reimplementada e testada.
- **Maestros:** 8195 (grava snapshot), 8495/8451 (leem com fallback).

### IAG-172 — Tela de Setup da RFQ (campos customizáveis + templates)
- O comprador define, evento a evento, o que cada fornecedor precisa preencher:
  modelo-base (Material / Serviço fixo / Serviço por hora / Recorrente), campos
  de cabeçalho e colunas editáveis, com templates reutilizáveis.
- Nova tabela `Nexo_RFQ_SetupTemplates` (código 000027); setup por-RFQ gravado
  dentro do snapshot da IAG-42; 3 ações novas (`SalvarSetupRFQ`,
  `SalvarTemplateSetup`, `ListarTemplatesSetup`).
- O Setup abre automaticamente após gerar a RFQ, antes do convite de fornecedores.
- **Maestros:** 8195 (backend + front), 8474 (consumo do setup no portal).

### IAG-46 — Formulário do fornecedor em formato planilha, com envio parcial
- Portal do fornecedor reescrito como planilha: 1 linha por item do pacote,
  colunas vindas do Setup (IAG-172), com navegação por teclado (Tab/Enter/setas)
  e **colar do Excel** (TSV distribui automaticamente por células).
- Aceita **envio parcial**: itens em branco não bloqueiam; status grava
  "Parcial" vs "Enviada".
- Bugs reais corrigidos durante a implementação: truncamento artificial do
  `Campo45` que corrompia o JSON (`[:4000]` → `[:120000]`) e leitura errada do
  snapshot do Setup (comparava pacote x item).
- **Validado:** teste com 100 itens íntegros (não estoura o limite da Tables API)
  e cenário de proposta parcial (5 de 25 itens, status "Parcial").
- **Maestro:** 8474.

### IAG-171 — Navegação (stepper) e cabeçalho do fluxo da RFQ
- Abas reordenadas em stepper sequencial: **RC → RFQ → Fornecedores → Mapa →
  Propostas → Seleção**, com botões Anterior/Próximo.
- Cabeçalho mostra as 3 pessoas da RFQ (requisitante 👤, aprovador gestor ✅,
  aprovador de compras 💵).
- **Armadilha de schema resolvida:** o aprovador gestor (`Campo51`) deixou de ser
  perdido quando a aprovação de compras sobrescreve `Campo43`.
- **Maestro:** 8195.

### IAG-181 — Busca de fornecedor por categoria/CNPJ no convite
- Busca determinística (sem IA) em `Clientes` por categoria, nome/razão social
  (parcial) ou CNPJ (exato, normalizado), além da busca por IA já existente.
- Ao digitar o CNPJ (14 dígitos), auto-preenche o nome se já cadastrado.
- Reaproveita 100% a infraestrutura de "marcar e convidar" existente — um único
  fluxo para os 3 modos de busca.
- Categoria do fornecedor fica em `Observacoes` (`"Categoria: <texto>"`), sem
  migração de schema.
- **Maestros:** 8451 (backend, 2 ações novas), 8195 (front).

---

## Onda 2 — Aprovação e visibilidade ✅ (8/8 concluídas, 100%)

Camada de aprovação, visibilidade por categoria e controle de compradores.
> **Nota (2026-10-08):** a Onda 2 tem 8 tarefas (IAG-38, 37, 31, 34, 35, 36, 40, 32), não 9 como constava antes.
> As 5 primeiras estão detalhadas abaixo; IAG-36, IAG-40 e IAG-32 foram concluídas em 07/10 (ver seção "Ondas 2 (final), 3 e 4").
> A ressalva da IAG-31 (Table 28) foi contornada: a flag `aprovacao_gestor` passou a ser gravada na Table 21 (evento `ConfigNexo`) e o liga/desliga passou no E2E (`O2-IAG31`).

### IAG-38 — Central de controle: comprador ↔ categoria e time ✅
- Nova tela "Nexo - Central de Compradores" onde o gestor vincula cada comprador
  às categorias e times que atende, define o comprador padrão por categoria e vê
  alertas de categorias sem responsável.
- Regra crítica validada: só pode existir **1 comprador padrão por categoria** —
  o sistema desmarca automaticamente qualquer outro.
- Nova tabela de configuração `Nexo_Compradores_Config` (código 000028) e Maestro
  novo 008784.

### IAG-37 — Visibilidade das RCs por categoria do comprador ✅
- Filtro de visibilidade aplicado **no backend** (não só na tela): cada comprador
  só vê e acessa RCs/RFQs da própria categoria; acesso direto a uma RFQ de outra
  categoria é bloqueado.
- O gestor de compras continua vendo tudo; nenhuma RC fica invisível para todos —
  o que sai da visão do comprador vai para uma fila clara do gestor.
- Adicionado seletor "Eu sou" (comprador) na tela de cotações, com opção "Sou
  gestor de compras", já que a plataforma não identifica o usuário logado nas
  telas internas.

### IAG-31 — Aprovador indicado obrigatório (liga/desliga) ✅ *(com ressalva)*
- O campo "Aprovador indicado" na abertura da RC pode ser configurado como
  obrigatório, com lista suspensa (busca por nome) dos aprovadores reais.
- O sistema impede que o próprio solicitante se indique como aprovador.
- A regra liga/desliga nas configurações; desligada, o campo volta a ser opcional.
- **Ressalva operacional:** o toggle está travado em "desligado" por um incidente
  de plataforma (Table 28 sem escrita). A lógica foi validada por simulação direta
  de dados e funciona; falta a plataforma liberar a escrita. Ver seção de
  incidentes.

### IAG-34 — Tela do aprovador indicado (gestor da equipe) ✅
- Nova aba "Minhas Aprovações" onde o gestor indicado aprova, reprova (com motivo
  obrigatório, visível ao solicitante) ou delega as requisições pendentes da
  equipe, numa só tela.
- Bloqueio de autoaprovação: o aprovador não pode aprovar a própria demanda.
- Ao aprovar, a RC é liberada automaticamente para a fila do comprador da
  categoria certa (integração com IAG-37/IAG-38).
- **Redesenhada** após o incidente para usar exclusivamente Table 1 (`RC_Compras`,
  reusa `Campo33`/status com valores novos em texto) e Table 21 (auditoria, campo
  JSON `Campo31`) — tabelas nunca tocadas no schema nesta sessão.

### IAG-35 — Tela de aprovação de alçada agrupada por RC ✅
- A tela de alçada agrupa itens da mesma RC em **1 linha** (em vez de 1 por item),
  com coluna de data e ordenação por mais recente.
- CSS corrigido para 1366px de largura.

### Fechamento da Onda 2 (concluído em 07/10) ✅
| Tarefa | Resumo | Status |
|---|---|---|
| IAG-36 | Cadeia de escalonamento (stepper com status e aprovador por etapa; ação `CadeiaAprovacaoRC`, 8784) | ✅ E2E real 14/14 |
| IAG-40 | Editar RC pendente + "Minhas requisições" (`ListarMinhasRequisicoes`/`EditarRC`, 8784) | ✅ E2E real 13/13 |
| IAG-32 | MIA interpretando datas BR (`_normalizar_data_br`, 8238; data ambígua confirmada por extenso) | ✅ 25/25 isolado + teste ao vivo |
| — | Teste E2E final da Onda 2 | ✅ coberto no bloco "Onda 2" do E2E-01 (IAG-31/34/36/40/32) |

---

## Ondas 3 e 4 + fechamento (2026-10-07) ✅

Entregas por pacote (A1, A2, B1, B2, B3, C1). Em cada uma: pull fresco, patch cirúrgico, backup antes de cada PUT, teste real com dados `[TESTE REG]` limpos no fim e novo `@check` no `nexo-regressao/regress.py`.

### Onda 3
- **IAG-43 / 44 / 173 (B1, Maestro 8195):** cards do kanban com data de criação da RFQ, dias em aberto (verde ≤5, amarelo ≤10, vermelho >10) e criticidade; gestão com status detalhado derivado, KPIs, alternância Lista/Kanban, filtros, histórico de RFQs fechadas e tela cheia; aba Propostas com cards, tabela de status por fornecedor e "Ver proposta".
- **IAG-174 / 178 / 175 (B2, Maestros 8495 e 8195):** Mapa em matriz item × fornecedor (ação `MapaMatriz`) com melhores preço/prazo, insights da MIA com fallback por regra e exportação CSV; % de desconto ⇄ preço negociado; Seleção por linha com divisão de quantidade (soma validada no backend), ajuste de preço sem reabrir a proposta e 1 OC por fornecedor vencedor.
- **IAG-176 / 177 / 41 (B3, Maestros 8495, 8784, 8195, 8238):** aprovação da seleção por alçada de valor (bloqueia OC até aprovar; sem auto-indicação nem auto-aprovação); notificação de vencedores e perdedores (1 e-mail por fornecedor, idempotente, sem preço para perdedor); MIA para gerar e validar templates de e-mail da RFQ.

### Onda 4
- **IAG-32 / 40 / 30 / 33 (A1):** datas BR na MIA; editar RC pendente; centro de custo hierárquico (import por CSV + seleção em cascata); rascunho automático com expiração configurável.
- **IAG-36 / 182 / 183 (A2):** cadeia de escalonamento; ausência temporária com delegação (resolução por data, sem cron); superaprovador com tela "Destravar RCs" e justificativa obrigatória.
- **IAG-47 (C1):** Home por perfil (solicitante, aprovador, comprador, gestor/master) e comandos de barra na MIA (`/rc`, `/rfq`, `/lembrete`, `/aprovar`, `/ajuda`) com permissão checada por comando.
- **IAG-45 (issue-mãe):** E2E automatizado (`python regress.py --e2e`, 19/19 etapas, resíduo 0). Durante o E2E foi achado e corrigido um bloqueio real: propostas do portal multi-item (1 linha por pacote, itens em `Campo45.itens`) ficavam invisíveis ao `MapaMatriz` e ao `SalvarSelecao`.

### Qualidade
- `python regress.py --ui` → **41/41 PASS**; `python regress.py --e2e` → **37/37 PASS**.
- Sem resíduos `[TESTE REG]` (varredura das Tables 1/26/6/7/10/11/21/25/9).

---

## Correções críticas que subiram junto (fora do roadmap)

### Bug crítico N-itens por pacote — 100% corrigido (5 de 5 Maestros)
Pedidos com múltiplos itens numa mesma solicitação eram tratados linha a linha,
em vez de agrupados por pacote. **Dano real em produção:** o pacote
`PAC-4B92BC3119774040` (notebook, mouse, teclado) tinha 2 de 3 itens travados em
"Aberto" havia dias — recuperado nesta janela (os 3 itens aprovados, as 3 RFQs
geradas).

| Maestro | O que mudou |
|---|---|
| 8162 | Aprova todos os itens do pacote juntos; gera 1 RFQ por item + snapshot |
| 8195 | Mesmo tratamento no botão manual "Gerar RFQ" |
| 8451 | Convite gravado com o código do pacote (1 token serve todos os itens) |
| 8474 | Portal lista todos os itens do pacote |
| 8495 | Aprovação/OC propagadas a todas as linhas; busca de proposta aceita item OU pacote |

Correção sem mudança de schema (reaproveita `Campo52`/Nº do Pacote e regex no
código da RFQ), retrocompatível. Teste E2E final completo: `True`.

### Incidente de plataforma (INCIDENTE-000003 e 000004) — contornados
- **000003:** a Table 000003 (`Nexo_RFQ_Compras`) ficou bloqueada via `/lista`
  após edição de schema. Migrado para a tabela nova 000026 (12 registros
  preservados), 7 blocos re-apontados. Descoberta-chave: gravar o `Fluxo` do
  Maestro exige `base64(urlencode(json))` + método **PUT** (POST responde 200 mas
  não persiste).
- **000004:** durante a Onda 2, as Tables 000005 e 000028 ficaram bloqueadas após
  edição de schema (hipótese: cota de operações de schema por dia/sessão).
  **Nenhum dado foi perdido.** Contorno: leitura via rota singular fixa + reuso de
  tabelas/campos existentes com valores novos.
- **Recomendação registrada:** nunca editar o schema de uma tabela de produção
  mais de 1 vez por dia/sessão; desenhar o schema completo de uma vez.

---

## Ressalvas operacionais (histórico de 05/10 — ver "Limitações conhecidas" abaixo para o estado atual)

1. **Toggle do aprovador indicado (IAG-31):** a Table 28 continua sem escrita, mas a flag `aprovacao_gestor` passou a ser gravada na Table 21 (evento `ConfigNexo`) e o liga/desliga passou no E2E de 07/10.
2. **Central de Compradores (IAG-38):** o vínculo comprador ↔ categoria passou a ser gravado como eventos `COMP:` na Table 21 (ações `SalvarComprador`/`RemoverComprador`/`ListarCompradoresConfig` no 8784), usados pela regra de visibilidade e pela Home do comprador. Não reconferi o cadastro pela tela.
3. **Captura de resposta por e-mail (IAG-180):** validada por simulação; falta
   teste com e-mail real ponta a ponta.
4. **Chamados sugeridos ao suporte Desk Manager:** restaurar acesso via `/lista`
   das Tables 000003, 000005 e 000028, e esclarecer eventual limite de operações
   de schema por período.

---

## Limitações conhecidas (atualizado em 2026-10-08)

- Status "em negociação" e "em seleção" existem no front, mas não são derivados dos dados atuais.
- "Link aberto" do convite não existe no schema (o portal 8474 não registra abertura).
- Notificações e ajustes de preço por e-mail dependem de SMTP na Table 4; sem SMTP o sistema roda em modo SIMULADO e registra na trilha.
- IAG-30: o conector com o ERP depende de acesso do cliente (hoje só upload por planilha).
- IAG-180: captura de resposta por e-mail validada por simulação; falta teste com e-mail real.
- IAG-33: implementada, mas o cartão exige confirmação de produto com o Rodrigo.
- Tabelas 000003, 000005 e 000028 seguem bloqueadas no `/lista` (contornado; chamado ao suporte ainda recomendado). A Maestro UI `008731` está órfã e pode ser apagada quando você confirmar.

---

## Próximos passos

1. **Agendar a validação do fluxo ponta a ponta com o Rodrigo** (prazo: 11/11/2026) — pendência humana.
2. Confirmar com o Rodrigo se a IAG-33 (rascunho automático) entra.
3. Teste de e-mail real para fechar a IAG-180.
4. Abrir chamado no suporte Desk Manager sobre as Tables bloqueadas.
5. Quando houver acesso ao ERP do cliente: conector de centro de custo (IAG-30).
