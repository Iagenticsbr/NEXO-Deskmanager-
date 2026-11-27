# Nexo — Documentação do Projeto e Parecer Técnico

| | |
|---|---|
| **Versão** | 1.0 — 24/11/2026 |
| **Para quem** | Time que vai atuar no Nexo (produto, desenvolvimento, sustentação, implantação) |
| **Ambientes de referência** | `iagentics` (origem do produto), `iagenticshmg` (homologação interna) e `cvhhmg` (homologação do cliente Veiling Holambra) |
| **Fontes** | Documentos do projeto em `deskskills/` (mapa de uso, mapa de configurações, release notes, relatório de tarefas, modelo de suporte, histórico técnico `maestro-desk-manager/memory.md`) e verificação ao vivo no `cvhhmg` em 23 e 24/11/2026 |

> Documento de entrada. Quem ler do começo ao fim deve entender o que o Nexo faz, para quem, como funciona por dentro, onde se conecta, onde está o código, como mudar algo com segurança e quais são os riscos atuais.

---

## Sumário

1. [O Nexo em uma página](#1-o-nexo-em-uma-página)
2. [Glossário](#2-glossário)
3. [Quem usa e o que cada um faz](#3-quem-usa-e-o-que-cada-um-faz)
4. [A jornada de compra, do pedido à OC](#4-a-jornada-de-compra-do-pedido-à-oc)
5. [Funcionalidades por módulo](#5-funcionalidades-por-módulo)
6. [Arquitetura técnica](#6-arquitetura-técnica)
7. [Inventário: Maestros, Tables, Embeds e Crons](#7-inventário-maestros-tables-embeds-e-crons)
8. [Integrações e conexões](#8-integrações-e-conexões)
9. [Segurança e controle de acesso](#9-segurança-e-controle-de-acesso)
10. [Ambientes e como uma mudança chega ao cliente](#10-ambientes-e-como-uma-mudança-chega-ao-cliente)
11. [Ferramentas de gestão: Nexo Manager e agentes](#11-ferramentas-de-gestão-nexo-manager-e-agentes)
12. [Onde está o código e como trabalhar](#12-onde-está-o-código-e-como-trabalhar)
13. [Limites e particularidades da plataforma](#13-limites-e-particularidades-da-plataforma)
14. [Estado atual e pendências](#14-estado-atual-e-pendências)
15. [Parecer técnico](#15-parecer-técnico)
16. [Primeiros passos para quem está chegando](#16-primeiros-passos-para-quem-está-chegando)

---

## 1. O Nexo em uma página

**O que é.** O Nexo (nome técnico antigo: comprAI) é uma central de compras corporativas com inteligência artificial, construída inteiramente dentro da plataforma **Desk Manager**. Ele não é um sistema separado: roda como um conjunto de automações (Maestros), tabelas e telas embutidas no próprio Desk do cliente.

**Para que serve.** Tirar a compra do e-mail e da planilha. O Nexo conduz uma compra do começo ao fim:

1. A pessoa pede o que precisa (com ajuda de uma assistente de IA, a **MIA**).
2. O pedido passa pela aprovação certa (alçada).
3. O comprador cota com fornecedores, que respondem num portal próprio.
4. O sistema compara as propostas, apoia a negociação e a escolha.
5. A escolha é aprovada por valor e vira Ordem de Compra (OC).
6. Tudo fica registrado para auditoria e análise de gastos.

**Problema que resolve.**

| Sem o Nexo | Com o Nexo |
|---|---|
| Pedido de compra por e-mail, WhatsApp ou planilha | Formulário guiado com IA, catálogo e bloqueio de pedido duplicado |
| Aprovação sem regra clara e sem registro | Alçada por valor e categoria, com trilha de quem aprovou e quando |
| Cotação por e-mail, comparação manual | Portal do fornecedor, mapa comparativo automático, seleção dividida entre fornecedores |
| Ninguém sabe em que pé está a compra | "Minhas requisições", Home por perfil, Torre de Controle |
| Gasto conhecido só no fim do mês | Análise de gastos e saving por categoria, fornecedor e centro de custo |

**Por que dentro do Desk Manager.** O cliente já usa o Desk para atendimento e já tem usuários, clientes, departamentos, centros de custo e login (inclusive com Microsoft). O Nexo aproveita tudo isso: não há servidor próprio, banco próprio nem login próprio para manter.

---

## 2. Glossário

| Termo | Significado |
|---|---|
| **RC** | Requisição de Compra. O pedido feito por quem precisa de algo. |
| **RFQ** | Request for Quotation. A cotação aberta a partir de uma RC aprovada. |
| **OC** | Ordem de Compra. Gerada por fornecedor vencedor depois da aprovação. |
| **Alçada** | Regra que diz quem precisa aprovar, conforme valor, categoria ou equipe. |
| **Saving** | Economia obtida entre o valor estimado ou proposto e o valor negociado. |
| **FUP** | Follow-up. Cobrança ou lembrete ao fornecedor. |
| **MIA** | Assistente de IA do Nexo. Ajuda a abrir RC, responde perguntas e executa comandos `/`. |
| **Maestro** | Automação da plataforma Desk Manager. É um fluxo de blocos (Python, JSONata, HTTP, SMTP, IF/CASE) que roda na nuvem da Desk e responde por um endereço próprio (webhook). Cada módulo do Nexo é um Maestro. |
| **Table** (TablesMaestro) | Tabela customizada da plataforma. É o "banco de dados" do Nexo. Cada Table tem número (ex.: `TablesMaestro10`) e colunas `Campo26`, `Campo27`... |
| **Embed** | Forma de mostrar uma tela (servida por um Maestro) dentro do Desk: no menu do operador (Painel), numa aba do Space ou no Portal do Solicitante. |
| **Cron** | Rotina agendada da plataforma. Gera o token de acesso à API ou dispara tarefas diárias. |
| **Painel / Space** | Áreas do operador no Desk Manager. |
| **Portal do Solicitante** | Área de quem abre chamados (usuários finais). É por onde o solicitante entra no Nexo. |
| **Operador / Solicitante** | Dois tipos de conta do Desk. Operador atende; solicitante pede. O Nexo usa os dois. |
| **Prefixo** | Identificador do ambiente Desk: `iagentics`, `cvhhmg`... (endereço `prefixo.desk.ms`). |
| **Token do webhook** | Parte do endereço de cada Maestro (`?token=prefixo.chave.segredo`). Quem tem o endereço consegue chamar o Maestro. |
| **ctx / HMAC** | Assinatura digital que o Nexo gera para provar quem é o usuário em cada chamada entre telas e Maestros. |
| **master** | Perfil máximo do Nexo (vê e configura tudo). |
| **hmg** | Homologação (ambiente de testes). |

---

## 3. Quem usa e o que cada um faz

O Nexo tem **dois sistemas de perfil** que convivem:

1. **Do Desk Manager**: decide quem vê o menu, a aba ou o portal onde o Nexo aparece (operador, solicitante, perfis de operador, permissão por usuário no embed).
2. **Do próprio Nexo**: decide o que a pessoa faz lá dentro. Fica gravado como evento `PERFIL:<email>` na tabela de eventos (tela "Equipe e acessos" → "Acessos"). Quem não tem perfil cadastrado é **solicitante**.

| Perfil Nexo | Onde entra | O que faz |
|---|---|---|
| **Solicitante** (padrão) | Portal do Solicitante → menu "Solicitação de Compras" | Abre RC (formulário + MIA), acompanha "Minhas requisições", edita enquanto pendente, salva rascunhos, cadastra fornecedor novo |
| **Gestor / aprovador** | Aba "Nexo" do operador | Aprova ou reprova RC (motivo obrigatório na reprovação), aprova seleção por alçada de valor, delega na ausência |
| **Comprador** | Aba "Nexo" do operador | Fila por categoria, Central de Cotações: RFQ, convite, portal, follow-up, negociação, mapa, seleção, OC |
| **Superaprovador** | Aba "Nexo" | Destrava RCs paradas |
| **Master** | Aba "Nexo" + menus do Painel | Tudo acima + Sala de Comando, Torre, Spend, base de fornecedores, centros de custo, fluxo de aprovação, configurações (alçada, RFQ, SMTP, Master Data), perfis |
| **Fornecedor** (externo) | Link com token recebido por e-mail, ou "Minhas Cotações" no Portal do Solicitante | Vê a cotação e envia proposta (planilha, envio parcial, colar do Excel). Não vê nada interno |

**Exemplo real (cvhhmg, 24/11/2026):** os 38 solicitantes da CVH foram liberados como solicitantes. Isso foi feito no Desk (permissão por usuário no embed "Solicitação de Compras - Portal"), e não dentro do Nexo, porque solicitante é o perfil padrão.

---

## 4. A jornada de compra, do pedido à OC

```mermaid
flowchart TD
  A["1 · Solicitante abre a RC<br/>(formulário + MIA + catálogo)"] --> B{"Aprovador indicado<br/>ligado?"}
  B -- sim --> C["2a · Gestor indicado aprova"]
  B -- não --> D["2b · Classificação e alçada"]
  C --> D
  D -->|reprovada| X["RC volta ao solicitante<br/>com o motivo"]
  D -->|aprovada| E["3 · RFQ gerada<br/>+ setup do que será cotado"]
  E --> F["4 · Sugestão e convite<br/>de fornecedores (IA)"]
  F --> G["5 · Fornecedores respondem<br/>no Portal (token)"]
  G --> H["6 · Follow-up e negociação"]
  H --> I["7 · Mapa comparativo<br/>+ seleção (inclusive dividida)"]
  I --> J["8 · Aprovação da seleção<br/>por alçada de valor"]
  J --> K["9 · Resultado aos fornecedores<br/>(vencedor / não selecionado)"]
  K --> L["10 · OC por fornecedor vencedor"]
  L --> M["11 · Envio ao ERP<br/>(contrato pronto, não ligado)"]
  L --> N["12 · Histórico, Spend, Torre"]
```

| # | Etapa | Quem | Maestro (iagentics) · ação | Grava em |
|---|---|---|---|---|
| 1 | Abrir RC | Solicitante | 8238 (formulário) + 8657 (validação por IA) | `Nexo_RC_Compras`, eventos |
| 2 | Aprovação do gestor indicado (opcional) | Gestor | 8784 `AprovarRCIndicada` / `ReprovarRCIndicada` | RC + eventos |
| 3 | Classificação e alçada | Aprovador | 8162 / 8276 | RC + auditoria |
| 4 | Gerar RFQ e setup | Comprador (ou automático) | 8195 `GerarRFQ`, `SalvarSetupRFQ` | `Nexo_RFQ_Compras_v2`, snapshot de configuração |
| 5 | Sugerir e convidar fornecedores | Comprador | 8451 `Sugerir`, `Convidar Fornecedor` | `Nexo_RFQ_Fornecedores` + cria Cliente/Solicitante do fornecedor no Desk + e-mail |
| 6 | Proposta | Fornecedor | 8474 `enviar_proposta` | `Nexo_RFQ_Propostas`, timeline |
| 7 | Follow-up e negociação | Comprador / rotina | 8495 `FUP`, `EnviarNegociacao`; 8557 negociação por IA | timeline |
| 8 | Mapa e seleção | Comprador | 8495 `MapaMatriz`, `SalvarSelecao`, `SolicitarAjustePreco` | eventos `SELECAO:` |
| 9 | Aprovação da seleção | Aprovador de alçada | 8784 `SugerirAprovadorSelecao`, `SolicitarAprovacaoSelecao`, `DecidirAprovacaoSelecao` | eventos `APROVSEL:` |
| 10 | Resultado aos fornecedores | Comprador | 8495 `NotificarResultado` (1 e-mail por fornecedor; perdedor sem preço; idempotente) | timeline |
| 11 | OC | Comprador | 8495 `EmpacotarOC` (bloqueada sem aprovação) | `Nexo_OC_Compras` |
| 12 | ERP | Comprador | 8495 `EnviarERP` | hoje: "Aguardando integração ERP" |
| 13 | Histórico e análise | Gestor / master | 8195 `Dossie`, 8197, 8704 | leitura |

**Regras que protegem a jornada** (todas cobertas pelo teste de ponta a ponta):

- O solicitante não aprova a própria RC.
- Reprovar exige motivo.
- RC aprovada não pode mais ser editada.
- A seleção dividida precisa fechar a quantidade.
- A OC só sai depois da aprovação por valor.
- Ninguém indica nem aprova a si mesmo.
- O fornecedor perdedor não recebe preço.

---

## 5. Funcionalidades por módulo

| Módulo | O que oferece |
|---|---|
| **Casca do Nexo** (8238) | Home por perfil, menu lateral por perfil, chat da MIA em todas as telas, comandos `/rc /rfq /nova /spend /mia /lembrete /aprovar /ajuda`, botão Suporte, pesquisa de satisfação trimestral, renovação de sessão |
| **Abertura de RC** (8238 + 8286 + 8657 + 8653) | Formulário v2 por tipo (cadastro de fornecedor, material, serviço, licença, frete etc.), itens em linhas, urgência, centro de custo, resumo ao vivo com pendências, preenchimento pela MIA, busca no catálogo, validação por IA (modos leniente / equilibrado / rigoroso), detecção de RC duplicada, rascunhos, criação automática do solicitante quando falta |
| **Alçada** (8162 + 8276) | Classificação por IA, aprovar/reprovar, e-mail de aprovado/reprovado, SLA de aprovação (existe; hoje desligado) |
| **Central de Compradores** (8784) | Perfis e acessos, compradores × categorias × times, aprovações, ausência e delegação, Minhas requisições, edição de RC, cadeia de aprovação, aprovação da seleção, MIA agente (somente leitura), comandos, pesquisa de satisfação |
| **Central de Cotações** (8195) | Lista/kanban de RFQs, dossiê (resumo, fornecedores, propostas e mapa, OC/ERP, histórico, insights), setup por RFQ, templates de e-mail |
| **Sourcing de fornecedores** (8451) | Busca na base inteira de fornecedores (pontuação por descrição, categoria, nome e sinônimos da IA), por CNPJ, sugestão por IA, convite com link e token, cadastro automático do fornecedor no Desk, descrição obrigatória para fornecedor novo |
| **Portal do Fornecedor** (8474) | Proposta em planilha, envio parcial, colar do Excel, anexos |
| **Operações de cotação** (8495) | Follow-up, negociação, mapa comparativo, seleção dividida, ajuste de preço, desconto, resultado, OC, envio ao ERP |
| **Negociação automática** (8557) | Negociação com fornecedores apoiada por IA |
| **Spend** (8197) e **Torre / Sala de Comando** (8704) | Análise de gastos, históricos de RFQ, RC e Spend, livro de OCs, CSV (só master) |
| **Conector Master Data** (8684) | Sincronização de cadastros (fornecedores, financeiro) com fonte externa |

---

## 6. Arquitetura técnica

### 6.1 Visão geral

```mermaid
flowchart LR
  subgraph Desk["Ambiente Desk Manager do cliente (prefixo.desk.ms)"]
    P["Portal do Solicitante<br/>embed 'Solicitação de Compras'"]
    O["Painel / Space do operador<br/>aba 'Nexo' + menus"]
    subgraph Maestros["Maestros do Nexo (pasta 'Nexo Compras', 15)"]
      N["NEXO / casca (8238)"]
      M["Módulos: 8162 · 8195 · 8197 · 8276 · 8451<br/>8474 · 8495 · 8557 · 8653 · 8657 · 8684 · 8704 · 8784 · 8286"]
    end
    T[("28 Tables Nexo_*")]
    C["Crons: auth · FUP · SLA"]
    U["Cadastros do Desk:<br/>Usuários · Clientes · Operadores · Chamados"]
  end
  F["Fornecedor (internet)<br/>link com token"]
  API["api.desk.ms (API REST)"]
  IA["IA do Desk<br/>deskmanager.ai.prompt"]
  SMTP["Servidor SMTP do cliente"]
  ERP["ERP (contrato pronto, não ligado)"]
  P --> N
  O --> N
  N -- iframes --> M
  F --> M
  M <--> API
  API <--> T
  API <--> U
  C -- token --> M
  M --> IA
  M --> SMTP
  M -.-> ERP
```

### 6.2 Como uma tela do Nexo funciona

1. O Desk abre o embed. Ele chama o webhook do Maestro NEXO e envia quem é a pessoa: `operador_cod` (operador) ou `usuario_cod` + `cliente_cod` (portal).
2. O Maestro NEXO decide o caminho (`IF_MiniApp`):
   - operador recebe a **casca**: menu, Home e MIA;
   - solicitante do portal recebe o **formulário de RC**.
3. O Maestro monta o HTML no servidor e o devolve à tela. No Painel, o formato tem de ser `{type, base64}`; HTML cru aparece em branco.
4. A casca abre cada módulo num `<iframe>` apontando para o webhook do Maestro daquele módulo. A lista de endereços fica na constante `CST_NX_FRAMES_B64`.
5. Cada chamada da tela para um Maestro leva o **ctx assinado (HMAC)** com o e-mail da pessoa. O Maestro confere a assinatura e o perfil antes de agir.
6. O Maestro lê e grava nas Tables pela API (`api.desk.ms/TablesMaestroN`), usando o token gerado pelo cron `CRON_comprai_auth` com as chaves de API do ambiente.

### 6.3 Por dentro de um Maestro

- **Fluxo de blocos.** `BEGIN_init` recebe o pedido. Depois vêm blocos `PARSE_*` (Python ou JSONata), `IF_`/`CASE_` para decisões, `HTTP_*` para chamadas externas e SMTP.
- **Ação.** A maior parte dos módulos atende várias ações pelo mesmo endereço, escolhidas pelo campo `acao` (ou `case` no NEXO).
- **Constantes `CST_*`.** Guardam configurações do produto: URLs, segredos, mapas em base64 ou comprimidos (LZSS), masters, prazos de sessão.
- **Memória.** O resultado de cada bloco fica disponível para os seguintes, por exemplo o `access_token` do cron.

### 6.4 Dados

- **Tables `Nexo_*`.** São 28 no inventário do migrador. Cada linha tem `Chave` e colunas `Campo26`, `Campo27`... A correspondência entre coluna e significado está no código de cada Maestro.
- **Tabela de eventos** (`Nexo_Alcada_Auditoria`, nº 21 na origem). É o "diário" do Nexo: perfis (`PERFIL:`), configurações (`CFG:`), seleções (`SELECAO:`), aprovações (`APROVSEL:`), ajustes, ausências, satisfação. **Vale o registro mais recente.**
- **Cadastros do Desk.** O Nexo também usa os do próprio Desk: solicitantes (Usuários), empresas e fornecedores (Clientes), operadores e chamados.

### 6.5 IA

- Toda IA usa o serviço da própria plataforma (`deskmanager.ai.prompt`); o código e os dados do cliente não saem da Desk.
- **Usos:**
  - MIA (chat, preenchimento de RC, agente de leitura);
  - validação da RC;
  - classificação de alçada;
  - sinônimos na busca de fornecedores;
  - sugestão de fornecedores;
  - mapa e insights;
  - negociação;
  - análise de gastos.
- A MIA **nunca grava**: ela só lê e pré-preenche, e o usuário confirma.
- Quando a IA não responde, as telas caem num plano B claro.

---

## 7. Inventário: Maestros, Tables, Embeds e Crons

### 7.1 Maestros do Nexo (pasta "Nexo Compras")

| Função | iagentics | cvhhmg |
|---|---|---|
| NEXO: casca, formulário de RC, MIA, constantes do produto | 8238 | 98272 |
| Formulário (template) | 8286 | 98274 |
| Configurações (alçada, RFQ, SMTP, Master Data) | 8276 | 98273 |
| Alçada de Requisições Agent | 8162 | 98269 |
| RFQ Agent (Central de Cotações) | 8195 | 98270 |
| Spend Analysis Agent | 8197 | 98271 |
| RFQ – Sourcing de Fornecedores (IA) | 8451 | 98275 |
| RFQ – Portal do Fornecedor | 8474 | 98276 |
| RFQ – Operações de Cotação | 8495 | 98277 |
| RFQ – Negociação Automática (IA) | 8557 | 98278 |
| RC – Catálogo de Materiais e Serviços | 8653 | 98279 |
| RC – Validação de Requisições (IA) | 8657 | 98280 |
| MasterData – Conector ERP | 8684 | 98281 |
| Spend – Torre de Controle Geral | 8704 | 98282 |
| Central de Compradores | 8784 | 98283 |

**Fora do Nexo (não são migrados):** 8923 Nexo Manager, 8936 Agente de Gestão, 9038 Nexo Manager – Suporte, 9052 Agente de Correção, 8969 Calculadora Maestro e IA. O NexoSpend NF (8950 a 8973) é outro produto, separado.

### 7.2 Tables

Na origem (`iagentics`), cada Maestro se refere às tables pelo número. Na migração, o número muda e as referências são traduzidas.

| Table (título) | Nº iagentics | Nº cvhhmg | Uso |
|---|---|---|---|
| Nexo_RC_Compras | 1 | 10 | Requisições (linha por item) |
| Nexo_MasterData_FornecedoresERP | 2 | 11 | Fornecedores vindos do ERP (vazia; reservada para integração) |
| Nexo_RFQ_Compras | 3 | 12 | RFQ (versão antiga) |
| Nexo_Config_EmailSMTP | 4 | 13 | Credenciais SMTP |
| Nexo_Alcada_Config | 5 | 14 | Regras de alçada |
| Nexo_RFQ_Fornecedores | 6 | 15 | Convites por RFQ (status, token) |
| Nexo_RFQ_Propostas | 7 | 16 | Propostas |
| Nexo_RFQ_Config | 8 | 17 | Configuração de RFQ (pesos, prazos, ERP, regras) |
| Nexo_RFQ_Templates | 9 | 18 | Templates de e-mail |
| Nexo_RFQ_Timeline | 10 | 19 | Linha do tempo por RFQ |
| Nexo_OC_Compras | 11 | 20 | Ordens de compra |
| Nexo_RFQ_NegociacaoAuto | 12 | 21 | Negociação automática |
| Nexo_Catalogo | 17 | 22 | Catálogo de materiais e serviços |
| Nexo_Config_Validacao | 18 | 23 | Configuração da validação por IA |
| Nexo_Assets | 19 | 24 | Arquivos de apoio |
| Nexo_RC_Rascunhos | 20 | 25 | Rascunhos de RC |
| Nexo_Alcada_Auditoria | 21 | 26 | **Eventos** (perfis, configs, seleções, aprovações) |
| Nexo_MasterData_LogSync | 22 | 27 | Log de sincronização |
| Nexo_MasterData_Financeiro | 23 | 28 | Centros de custo e dados financeiros |
| Nexo_RFQ_ConfigSnapshot | 25 | 29 | Configuração congelada por RFQ |
| Nexo_RFQ_Compras_v2 | 26 | 30 | RFQs (versão atual) |
| Nexo_RFQ_SetupTemplates | 27 | 31 | Modelos de setup de cotação |
| Nexo_Compradores_Config (+ v2) | 28, 40 | 32, 36 | Compradores e categorias |
| Nexo_Alcada_Config_v2 / v3 | 29, 31 | 33, 34 | Versões de configuração de alçada |
| Nexo_Config_AprovadorObrigatorio | 38 | 35 | Aprovador obrigatório |
| Nexo_Perfis | 42 | 37 | Perfis |

A tradução de números está registrada em `deskskills/_revisao/migracao_cvhhmg_log.json`.

### 7.3 Embeds

| Embed | Onde aparece | iagentics | cvhhmg |
|---|---|---|---|
| Nexo | Aba do Space (operador) | 000004 | 000006 |
| Solicitação de Compras – Portal | Portal do Solicitante | 000005 | 000005 (restrito aos 38 solicitantes da CVH) |
| Minhas Cotações – Portal | Portal do Solicitante (fornecedores) | 000006 | 000004 |
| Catálogo de Materiais | Menu do operador | 000012 | 000003 |
| Torre de Controle | Menu do operador | 000013 | 000002 |
| Nexo Manager | Menu do operador (só iagentics) | 000014 | — |

### 7.4 Crons

| Cron | Para quê |
|---|---|
| `CRON_comprai_auth` | Gera o token de acesso à API com as chaves do ambiente. **Sem ele, nenhum Maestro lê ou grava.** |
| `CRON_FUP_RFQ` | Follow-up diário de cotações (8h) |
| `CRON_SLA_Alcada` | Escalonamento de aprovações paradas (9h) |

No `cvhhmg` os três existem. As chaves do cron de autenticação são as do próprio `cvhhmg`.

---

## 8. Integrações e conexões

| Com o quê | Como | Situação |
|---|---|---|
| **API do Desk Manager** (`api.desk.ms`) | Token do `CRON_comprai_auth`; Tables, Usuários, Clientes, Operadores, Chamados | Em uso |
| **Login e usuários** | O Nexo usa o login do Desk: senha, Microsoft ou Google, conforme o cliente. Não tem login próprio | Em uso |
| **E-mail** | SMTP configurado na Table de SMTP (servidor, porta, usuário, senha). Envia convite, follow-up, negociação, resultado e avisos de aprovação | Em uso no iagentics. **Sem SMTP no iagenticshmg e no cvhhmg**. Respostas por e-mail não são lidas |
| **IA** | `deskmanager.ai.prompt`, serviço da plataforma | Em uso |
| **Fornecedores** | Portal público por link com token (8474). O convite cria o fornecedor como Cliente/Solicitante do Desk | Em uso |
| **ERP** | Contrato de envio de OC pronto (`EnviarERP`, endpoint e autorização na configuração de RFQ). Conector de Master Data (8684) | **Não ligado.** Depende de acesso ao ERP do cliente |
| **Master Data** | Importação de catálogo, fornecedores e centros de custo por planilha; conector 8684 | Planilhas da CVH preparadas (MD12 Fornecedor Indireto e Transportadora, centros de custo); carga pendente |
| **Slack / Teams** | Webhook nas configurações de alçada | Existe, mas está **quebrado** e sem tela |
| **NexoSpend NF** | Produto separado de notas fiscais no mesmo ecossistema | Não integrado ao Nexo |

---

## 9. Segurança e controle de acesso

- **Quem vê o Nexo:** controlado no Desk (embed por perfil de operador ou por usuário no portal).
- **O que cada pessoa faz:** controlado no Nexo, por perfil gravado em evento e conferido no servidor a cada ação.
- **Assinatura (HMAC):** a casca assina a identidade com o segredo `CST_NX_SECRET`. Na Central de Compradores, 32 de 34 ações exigem assinatura válida; testes negativos (sem assinatura, forjada, expirada, sem perfil) deram 0 divergência.
- **Portal do Solicitante:** o formulário só abre com contexto de sessão do portal ("Este formulário deve ser acessado pelo Portal do Solicitante").
- **Portal do Fornecedor:** acesso por token individual de convite.
- **Ponto fraco conhecido:** 6 Maestros (8495, 8162, 8276, 8195, 8451, 8197) confiam apenas no segredo do endereço do webhook. Quem tiver o endereço consegue chamar, por exemplo para alterar alçada e SMTP pela tela 8276. Está nas pendências (seção 14).
- **Segredos:**
  - chaves de API do ambiente no cron;
  - segredos `CST_*SECRET` nas constantes;
  - senha SMTP na Table de SMTP.

  O migrador gera segredos novos no destino. Backups de ambiente contêm segredos e **não podem ser compartilhados**.
- **Nexo Manager:** acesso por ticket assinado de 12 h, só para operadores autorizados (hoje, o código de operador 4 do iagentics).

---

## 10. Ambientes e como uma mudança chega ao cliente

| Ambiente | Papel |
|---|---|
| `iagentics` | **Origem do produto.** Onde o Nexo é desenvolvido e de onde o migrador copia. Também hospeda o Nexo Manager, o suporte e os agentes |
| `iagenticshmg` | Homologação interna (testes de correções, inclusive do Auto Fix) |
| `cvhhmg` | Homologação do cliente Veiling Holambra. Migrado em 23/11/2026; teste de ponta a ponta 19/19 em 24/11/2026 |
| `cvh` | Produção do cliente. **O Nexo ainda não foi instalado** |

**Caminho de uma mudança (regra do projeto):**

```mermaid
flowchart LR
  A["Mudança no código<br/>(scripts em deskskills)"] --> B["Teste local<br/>(backend real ou mock)"]
  B --> C["Backup do Maestro"]
  C --> D["Publica no hmg"]
  D --> E["Regressão<br/>regress.py --ui / --e2e"]
  E --> F["Publica na origem e nos clientes"]
  F --> G["Conferência pós-publicação<br/>+ resíduo zero"]
```

**Migrador (Nexo Manager → "Migrar ambiente").** Clona o Nexo da origem para outro ambiente.

- **O que ele leva:**
  - as 28 Tables, só a estrutura (sem dados);
  - os 15 Maestros, com o mesmo fluxo e as constantes;
  - os 5 Embeds;
  - os 3 Crons.
- **O que ele ajusta no destino:** webhooks, host, prefixo, tables, chaves do cron e segredos novos.
- **Garantias:**
  - a origem só é lida;
  - no destino ele só cria, nunca apaga;
  - não duplica objetos se for rodado de novo;
  - bloqueia quando origem e destino são o mesmo ambiente.

**Defeitos encontrados na primeira migração real (cvhhmg), corrigidos à mão no destino e ainda não no migrador:**

1. Permissões das Tables copiadas pelo **número** do perfil. No destino, o perfil 4 era outro, e o Nexo não conseguia gravar.
2. Três referências de table não traduzidas: OC gravando na table de fornecedores ERP e uma configuração gravando na table errada.
3. Nenhum master registrado na tela de acessos. Sem isso, o Nexo não aceita cadastrar perfis.

Além disso:
- a criação de tables com anexo esbarrou em cota contratada (contornado criando sem anexo);
- os nomes das colunas "Status" e "Solicitante" ficaram invertidos na Table de RC (sem impacto no Nexo, só em quem lê a table direto).

---

## 11. Ferramentas de gestão: Nexo Manager e agentes

O **Nexo Manager** (Maestro 8923, embed 000014, só no `iagentics`) é o painel de quem mantém o Nexo em todos os clientes.

| Aba | O que faz |
|---|---|
| Ambientes | Cadastro dos ambientes com Nexo (Table `Nexo_Manager_Ambientes`) |
| Testes e fluxograma | Mapa dos Maestros e das chamadas entre eles; "Onde quebrou": Maestro, bloco, erro e quando |
| Uso e relatório CS | Uso real por módulo e dia (mapa de calor), comparativo entre clientes, resumo para CS, CSV e PDF |
| Bugs e riscos | Falhas das execuções e riscos de configuração de todos os ambientes: sem SMTP, table bloqueada, convites parados, RCs aprovadas sem RFQ, sem comprador, crons desligados... |
| Satisfação | Resultado da pesquisa trimestral: notas, NPS, por módulo e perfil, comentários |
| Tickets | Suporte: dashboard, pipeline, detalhe, diagnóstico, Auto Fix, equipe e SLA |
| Migrar ambiente | O migrador (seção 10) |

**Agentes instalados em cada ambiente:**

- **Agente de Gestão.** Iagentics 8936, hmg 8571. Só lê e responde a pedidos assinados do Manager: inventário, grafo, saúde, uso, riscos, satisfação, diagnóstico. Nenhuma chave do cliente fica guardada no Manager.
- **Agente de Correção.** Iagentics 9052, hmg 8585. É o único ponto de escrita do Auto Fix e só altera blocos de Maestro.
- **Suporte.** O botão "Suporte" da casca abre um chamado nativo no `iagentics` (Maestro 9038, categorias "Nexo - Suporte - ..."), com diagnóstico automático.

**O `cvhhmg` ainda não tem agente instalado nem está cadastrado no Manager.** Por isso o botão Suporte fica oculto lá, e o Manager não enxerga uso nem falhas desse ambiente.

**Calculadora Maestro e IA** (8969, só iagentics): mede execuções e uso de IA por Maestro e simula custo por jornada.

---

## 12. Onde está o código e como trabalhar

| Pasta (em `Documents/deskskills/`) | Conteúdo |
|---|---|
| `maestro-desk-manager/` | Base de conhecimento (`memory.md` = histórico técnico de todas as rodadas; `references/api-oficial.md` = API do Desk), conexão (`.env` por ambiente), empacotamento |
| `_revisao/` | Scripts de cada rodada (`rNN_*`, `sN_*`): backends dos Maestros, deploys, testes, diagnósticos. `backups/` guarda o fluxo de cada Maestro antes de cada publicação |
| `nexo-regressao/` | `regress.py` (49 verificações: telas, permissões, configurações, MIA, fornecedores, histórico) e `e2e_fluxo.py` (jornada completa, 19 etapas, com limpeza) |
| `nexo-carga/` | Testes de carga |
| `backups_desk/` | Backups completos por ambiente (`backup_ambiente.py`). **Contêm segredos** |
| Documentos `.md` na raiz | Mapa de uso, mapa de configurações, release notes, relatórios, modelo de suporte, plano de compra automática |

**Conexão com um ambiente:** `maestro-desk-manager/.env.<ambiente>` com prefixo e as 2 chaves de API (operador e ambiente). O helper `_revisao/r23_env.py` (`Amb("cvhhmg")`) faz login, lê e publica Maestros e faz backup.

**Regras de trabalho do projeto:**

1. Backup antes de qualquer publicação.
2. Teste no hmg antes da origem e dos clientes.
3. Regressão depois de cada entrega; sem regressão verde, a tarefa não está pronta.
4. Dados de teste sempre marcados `[TESTE REG]` e apagados no fim, com resíduo zero conferido.
5. Nunca alterar estrutura de Table (schema) junto com outras mudanças: isso já bloqueou tables duas vezes (INCIDENTE-000003 e 000004).
6. Nenhum segredo em chat, documento ou backup compartilhado.

---

## 13. Limites e particularidades da plataforma

Estes pontos já custaram horas de investigação. Quem for mexer no Nexo precisa conhecê-los.

| Particularidade | Efeito / como lidar |
|---|---|
| `/Maestro/lista` devolve no máximo 15 itens e não pagina | Unir várias ordenações ou listar por pasta |
| `/Logs/lista` traz só as 15 execuções mais recentes | Histórico de execuções só por fotografias periódicas |
| Erro "1.4 Este método não pode ser acessado diretamente" | Na prática, **falta de permissão do perfil do operador da API na Table**. Visto no cvhhmg e, provavelmente, a causa do INCIDENTE-000004 no iagentics (a confirmar) |
| Table com anexo → "limite contratado" | Criar tables com `Anexo=N` |
| Table com muitas colunas de uma vez pode bloquear | Criar com poucas colunas e editar depois |
| A plataforma recusa código com `exec(`, `eval(`, `importlib`, `subprocess`, `pickle`, `statistics`... mesmo dentro de texto | O deploy checa antes |
| Ao servir HTML, a plataforma troca acentos e `&` | Dentro de `<script>` usar `\uXXXX` e `\x26` |
| Embed do Painel precisa responder `{type, base64}` | HTML cru aparece em branco |
| O fluxo precisa declarar o cron (`fluxo["cron"]`) | Senão o token do cron chega vazio |
| Fluxo publicado tem limite de tamanho (~150 KB de Python) | Modularizar |
| Gravar e ler `CodMaestro` e `PermUsu` do embed usam formatos diferentes | Gravar com o formato errado desliga o embed sem dar erro. Aconteceu no cvhhmg em 23/11 |
| Consumo de execuções | No iagentics, o consumo medido foi ~126% do contratado (outubro). Cada abertura de tela e cada renovação de sessão contam |

---

## 14. Estado atual e pendências

**Pronto e testado:**

- Jornada completa (19/19 etapas no cvhhmg em 24/11/2026).
- 32 tarefas do roadmap original.
- Nexo Manager com migrador, uso, riscos, satisfação e tickets.
- Suporte com diagnóstico automático e Auto Fix com aprovação humana.

| # | Pendência | Impacto | Depende de |
|---|---|---|---|
| 1 | Regras de alçada não estão valendo no iagentics: as telas 8276, 8162 e 8784 leem a config vazia | Alto (controle) | Correção (provável permissão de table) |
| 2 | Corrigir no migrador os 3 defeitos da migração do cvhhmg | Alto (cada cliente novo) | Desenvolvimento |
| 3 | SMTP no cvhhmg e no iagenticshmg; teste com caixa real | Alto | Dados SMTP do cliente |
| 4 | Instalar o Agente de Gestão no cvhhmg e cadastrá-lo no Manager (libera o botão Suporte) | Médio | Desenvolvimento |
| 5 | Integração ERP (OC e Master Data) | Alto | Acesso ao ERP |
| 6 | Carga de Master Data da CVH (fornecedores, centros de custo, catálogo) | Alto | Validação das planilhas |
| 7 | Assinatura HMAC nos 6 Maestros que hoje confiam só no endereço | Médio (segurança) | Decisão |
| 8 | Agendar o follow-up automático; religar o SLA de aprovação | Médio | Configuração |
| 9 | Permissões extras dadas por engano no cvhhmg (perfis 4 e 5) e nomes de colunas trocados | Baixo | Decisão |
| 10 | Limpeza na origem: tables `Teste_*`, clientes de teste antigos | Baixo | OK |
| 11 | Compra automática (plano pronto, 5 decisões de produto) | Estratégico | Produto |

---

## 15. Parecer técnico

### 15.1 Conclusão

O Nexo é **funcionalmente maduro**: a jornada completa de compra existe, tem regras de controle sérias e passou em teste de ponta a ponta num ambiente de cliente. O modelo "dentro do Desk" é uma vantagem real: custo de infraestrutura zero, login e cadastros reaproveitados, implantação por clonagem.

**Ainda não está pronto para produção no cliente sem três ações:**

1. Fechar as pendências de controle e operação (alçada, SMTP, ERP ou processo manual da OC, agente instalado).
2. Corrigir o migrador.
3. Reduzir a dependência de uma única pessoa (código fora de controle de versão e conhecimento concentrado).

### 15.2 Pontos fortes

| Ponto | Por quê importa |
|---|---|
| Jornada completa e coerente | Cobre do pedido à OC com trilha de auditoria |
| Controles de compra corretos | Anti auto-aprovação, motivo obrigatório, OC bloqueada sem aprovação, perdedor sem preço |
| IA aplicada com limites | A MIA só lê e pré-preenche; as decisões ficam com pessoas; há plano B quando a IA falha |
| Qualidade verificável | Regressão automatizada (49 verificações) e E2E de 19 etapas com limpeza e resíduo zero |
| Operação pensada desde cedo | Manager com uso, riscos, satisfação, tickets, diagnóstico e Auto Fix com trava humana |
| Implantação por clonagem | Migrador com simulação, idempotência e proteção da origem |

### 15.3 Riscos

| Risco | Gravidade | Recomendação |
|---|---|---|
| **Código sem controle de versão.** A pasta `deskskills` não é um repositório git; o histórico está em backups e em `memory.md` | Alta | Criar repositório privado já, com `.gitignore` para `.env`, backups e segredos |
| **Concentração de conhecimento** em uma pessoa e no histórico técnico | Alta | Este documento + sessões de passagem + runbooks do plano de sustentação |
| **Dependência da plataforma Desk Manager** (limites de listagem, cota de tables, palavras proibidas, consumo de execuções, mudanças sem aviso) | Alta | Canal formal com a Desk; monitorar consumo; testes de regressão após atualizações da plataforma |
| **Consumo de execuções acima do contratado** (~126% no iagentics em outubro) | Média/alta | Medir por cliente com a Calculadora antes de precificar; revisar renovação de sessão e telas que chamam muito |
| **Alçada não aplicada** no ambiente de origem | Alta | Corrigir antes de qualquer produção |
| **Segurança por endereço secreto** em 6 Maestros | Média | Estender a assinatura HMAC |
| **E-mail por SMTP com senha** (Microsoft pode desativar no Microsoft 365) | Média | Testar o SMTP de cada cliente na implantação; acompanhar |
| **Migrador com defeitos conhecidos** | Alta para escala | Corrigir e repetir migração de teste com E2E |
| **Dados de configuração em eventos** (o mais recente vence) | Média | Ferramenta de leitura do estado atual no Manager; não editar a table à mão |
| **Tables legadas e versões** (v2, v3, Teste_*) | Baixa | Limpeza planejada, com backup |

### 15.4 Recomendações, em ordem

1. Criar o repositório git e mover os scripts e documentos para lá (sem segredos).
2. Corrigir a alçada e o migrador; repetir a migração de teste e o E2E.
3. Instalar o agente no cvhhmg, configurar o SMTP e cadastrar o ambiente no Manager.
4. Definir com o cliente: ERP (integração ou processo manual da OC) e a carga de Master Data.
5. Colocar em operação o plano de sustentação (documento separado).
6. Só então: produção da CVH, com piloto e os 38 solicitantes.

---

## 16. Primeiros passos para quem está chegando

| Dia | O que fazer |
|---|---|
| 1 | Ler este documento e o `mapa_de_uso_nexo.md`. Usar o Nexo no `cvhhmg` como solicitante e como comprador |
| 2 | Ler o `SUPORTE_NEXO.md` e o plano de sustentação. Abrir o Nexo Manager e percorrer as abas |
| 3 | Rodar a regressão e o E2E no hmg, com acompanhamento. Ler um Maestro por dentro (sugestão: 8784) |
| 4 | Ler `mapa_configuracoes_nexo.md` e as particularidades da seção 13 |
| 5 | Fazer uma mudança pequena seguindo o caminho da seção 10, com backup, hmg e regressão |

**Acessos necessários (pedir ao responsável técnico):**

- operador nos ambientes `iagentics`, `iagenticshmg` e `cvhhmg`;
- autorização no Nexo Manager;
- chaves de API do hmg (nunca por chat);
- acesso ao repositório, quando existir.
