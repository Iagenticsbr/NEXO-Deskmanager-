# Mapa de telas e funcionalidades: ambiente iagentics (Desk Manager)

Levantamento feito em 2026-11-19, conectado ao ambiente `iagentics` pela API (só leitura).
Nenhum Maestro, Table, Embed ou Cron foi alterado.

Fontes: `POST /Maestro` (fluxo completo de cada Maestro ativo), `/EmbedMaestro`, `/TablesCMaestro`,
`/CronMaestro` e `/ARMaestro`. As telas foram reconstruídas a partir do HTML dentro dos blocos
`PARSE` (inclusive HTML guardado em base64/zlib dentro de blocos Python). As funcionalidades são as
ações que cada Maestro aceita (`CASE` com `{{BEGIN_init.acao}}` ou o roteador `acao` dentro do Python).

Este documento não contém chaves, tokens, URLs de webhook nem valores de constantes.

## Sumário

- [1. Visão geral do ambiente](#1-visão-geral-do-ambiente)
- [2. Mapa por categoria](#2-mapa-por-categoria)
  - [2.1 Nexo: hub e navegação](#21-nexo-hub-e-navegação)
  - [2.2 Nexo: abertura de RC](#22-nexo-abertura-de-rc)
  - [2.3 Nexo: minhas requisições](#23-nexo-minhas-requisições)
  - [2.4 Nexo: tela de RC, aprovação e alçada](#24-nexo-tela-de-rc-aprovação-e-alçada)
  - [2.5 Nexo: cotação (RFQ) e negociação](#25-nexo-cotação-rfq-e-negociação)
  - [2.6 Nexo: Portal do Fornecedor](#26-nexo-portal-do-fornecedor)
  - [2.7 Nexo: Ordem de Compra e ERP](#27-nexo-ordem-de-compra-e-erp)
  - [2.8 Nexo: Spend e dashboards](#28-nexo-spend-e-dashboards)
  - [2.9 Nexo: equipe, acessos e cadastros](#29-nexo-equipe-acessos-e-cadastros)
  - [2.10 Nexo: configurações de compras](#210-nexo-configurações-de-compras)
  - [2.11 Nexo: MIA e suporte](#211-nexo-mia-e-suporte)
  - [2.12 Nexo Manager: operação multiambiente](#212-nexo-manager-operação-multiambiente)
  - [2.13 Calculadora Maestro e IA](#213-calculadora-maestro-e-ia)
  - [2.14 NexoSpend NF](#214-nexospend-nf)
  - [2.15 Gestão de Ativos (GA / ITAM)](#215-gestão-de-ativos-ga--itam)
  - [2.16 VOT: Nexo Gestão de Ativos (Wave 1)](#216-vot-nexo-gestão-de-ativos-wave-1)
  - [2.17 DeskMail](#217-deskmail)
  - [2.18 Infraestrutura: autenticação, crons e testes](#218-infraestrutura-autenticação-crons-e-testes)
- [3. Embeds (onde cada tela aparece)](#3-embeds-onde-cada-tela-aparece)
- [4. Crons](#4-crons)
- [5. Tables por categoria](#5-tables-por-categoria)
- [6. Catálogo de Maestros ativos](#6-catálogo-de-maestros-ativos)
- [7. Pontos de atenção](#7-pontos-de-atenção)

## 1. Visão geral do ambiente

| Item | Quantidade | Observação |
| --- | --- | --- |
| Maestros ativos | 51 | Mapeados um a um na seção 6 |
| Maestros inativos | 197 | Todos são cópias "- Backup: AAAA-MM-DD" |
| Embeds | 13 | 7 no Portal do Operador, 3 no Portal do Solicitante, 3 como aba |
| Tables | 71 | 9 delas são tabelas de teste |
| Crons | 10 | 5 de autenticação, 5 de rotina |
| Ações Rápidas | 0 | Nenhuma cadastrada |

Produtos e módulos encontrados:

| Categoria | Maestros | Telas (embed) | Tables |
| --- | --- | --- | --- |
| Nexo (Central de Compras, marca comprAI) | 15 | 5 | 28 |
| Nexo Manager e agentes de gestão | 4 | 1 | 2 |
| Calculadora Maestro e IA | 1 | 1 | 1 |
| NexoSpend NF | 8 | 2 | 11 |
| Gestão de Ativos (GA / ITAM) | 10 | 1 | 2 |
| VOT: Nexo Gestão de Ativos | 10 | 2 | 13 |
| DeskMail | 3 | 1 | 5 |

## 2. Mapa por categoria

### 2.1 Nexo: hub e navegação

O Maestro **8238 NEXO** é a casca do produto. Renderiza a tela "Nexo · Central de Compras
Inteligente" com a barra lateral abaixo. Cada item abre uma tela servida por outro Maestro.

| Grupo | Item do menu (chave) | Tela | Maestro que atende |
| --- | --- | --- | --- |
| Início | Início · MIA (`home`) | Home com a assistente MIA | 8784 (`MiaHome`, `HomePerfil`) |
| Requisições | Abrir RC (`rc`) | Formulário de abertura de RC | 8238, 8653, 8657 |
| Requisições | Minhas requisições (`minhas`) | Lista das RCs do solicitante | 8784 |
| Requisições | Minhas aprovações (`apr`) | Fila do aprovador | 8784 |
| Requisições | Minha ausência (`ausencia`) | Delegação durante ausência | 8784 |
| Requisições | Destravar RCs (`destravar`) | RCs paradas no fluxo | 8784 |
| Compras | Requisições (RCs) (`alc`) | Classificação e aprovação por alçada | 8162 |
| Compras | Cotações e negociação (`rfq`) | Central de Cotações RFQ | 8195, 8451, 8495 |
| Análise | Spend (`spend`) | Spend Analysis | 8197 |
| Análise | Visão geral e dashboards (`torre`) | Torre de Controle / Sala de Comando | 8704 |
| Administração | Equipe e acessos (`adm`) | Compradores, times, categorias, acessos | 8784 |
| Administração | Aprovação do gestor (`fluxo`) | Fluxo de aprovação do gestor da área | 8784 |
| Administração | Base de fornecedores (`forn`) | Cadastro e importação de fornecedores | 8784 |
| Administração | Centros de custo (`centros`) | Cadastro e importação de centros de custo | 8784 |
| Administração | Alçada de compra (`cfg_alcada`) | Faixas de alçada por valor | 8784 |
| Configurações | Alçadas e regras (`cfg_alc`) | Regras de aprovação de RC | 8276 |
| Configurações | E-mail (SMTP) (`cfg_smtp`) | Servidor SMTP e e-mail de teste | 8276 |
| Configurações | Regras de cotação (`cfg_rfq`) | Configuração de cotação de fornecedores | 8276 |
| Configurações | Master data (`cfg_md`) | Cadastro de materiais e serviços | 8276, 8684 |

Outros elementos da casca: botão **Suporte** (abrir chamado, ver meus chamados), onboarding com
"Próximo / Voltar / Não mostrar novamente" e retomada de rascunho de RC.

Pontos de entrada: Embed 000004 (aba "Nexo" no Portal do Operador) e Embed 000005
("Solicitação de Compras" no Portal do Solicitante).

### 2.2 Nexo: abertura de RC

| Maestro | Papel |
| --- | --- |
| 8238 NEXO | Formulário de abertura (MiniApp) dentro do hub, com MIA e rascunhos |
| 8286 Formulario_Compras_Abertura_RC | Modelo estático "Abertura de Chamado · Compras" |
| 8653 Nexo - RC - Catalogo de Materiais e Servicos | Busca de itens no catálogo para preencher a RC |
| 8657 Nexo - RC - Validacao de Requisicoes (IA) | Verifica com IA se a RC está pronta para o comprador |

Tela "Abertura de Chamado · Compras" (8286):

- Passo 1: selecionar o tipo de solicitação.
- Botões: Trocar, Abrir chamado, Limpar, Copiar JSON, Baixar JSON.

Funcionalidades:

| Maestro | Ações |
| --- | --- |
| 8653 Catálogo | `buscar`, `listar_categorias`, `contar`, `importar_lote` (tela "Catalogo de Materiais", botão Importar) |
| 8657 Validação IA | `validar` (uma chamada de IA por RC), `config` (rubrica de validação) |
| 8784 Central de Compradores | `EditarRC`, `CadeiaAprovacaoRC`, `SugerirAprovadorSelecao` |

Tables: 1 `Nexo_RC_Compras`, 20 `Nexo_RC_Rascunhos`, 17 `Nexo_Catalogo`, 18 `Nexo_Config_Validacao`.

### 2.3 Nexo: minhas requisições

Atendido por **8784 Nexo - Central de Compradores** (aba "Minhas requisições").

| Funcionalidade | Ação |
| --- | --- |
| Listar as RCs do solicitante | `ListarMinhasRequisicoes` |
| Editar uma RC devolvida | `EditarRC` |
| Ver cadeia de aprovação | `CadeiaAprovacaoRC` |
| Responder pesquisa de satisfação | `PesquisaSatisfacao` |

### 2.4 Nexo: tela de RC, aprovação e alçada

Tela "Central de Compras · Classificação e Aprovação por Alçada" (**8162 Alçada de Requisições
Agent**), seções "Requisições e alçada" e "Registro".

- Botões: Atualizar, Limpar, Ver análise, Ver itens, Ver análises, Aprovar, Reprovar.
- E-mails gerados: "Requisição Aprovada" e "Requisição Reprovada".

| Maestro | Ação | O que faz |
| --- | --- | --- |
| 8162 | `Classificar` | Classifica a RC com IA |
| 8162 | `Aprovar` / `Reprovar` | Decide a RC e notifica o solicitante (e-mail ou notificação interna) |
| 8162 | `SLAEscalonar` | Escala RCs paradas além do SLA (pelo nome, acionado pelo `CRON_SLA_Alcada`) |
| 8162 | `ListarRegistros` | Lista RCs e histórico |
| 8784 | `ListarPendenciasAprovadorIndicado` | Fila "RCs pendentes (aprovador indicado)" |
| 8784 | `AprovarRCIndicada` / `ReprovarRCIndicada` | Decisão do aprovador indicado |
| 8784 | `DelegarAprovacaoIndicada` | Delegar a aprovação a outra pessoa |
| 8784 | `SalvarAusencia` / `ListarAusencia` / `CancelarAusencia` | Minha ausência |
| 8784 | `ListarRCsTravadas` / `DestravarRC` | Destravar RCs |

Telas em 8784: "Minhas Aprovações", "Seleções para aprovar", "RCs pendentes (aprovador indicado)",
"RCs da equipe (somente leitura)", "Destravar RCs" e "Minha ausência".

Tables: 5, 29 e 31 (`Nexo_Alcada_Config`, v2 e v3), 21 `Nexo_Alcada_Auditoria`,
38 `Nexo_Config_AprovadorObrigatorio`.

### 2.5 Nexo: cotação (RFQ) e negociação

Tela "Central de Cotações RFQ" (**8195 RFQ Agent**), a maior tela do Nexo (cerca de 160 KB de HTML).

Seções da tela:

- Requisições aprovadas sem RFQ.
- Cotações (RFQs), em lista ou Kanban. Situações: Rascunho, Convite enviado, Parcial,
  Enviada 100%, Vencedora.
- Detalhe da RFQ em abas: Fornecedores, Propostas, Mapa, Seleção.
- Mapa comparativo item × fornecedor.
- Seleção de vencedores por linha e aprovação por alçada de valor.
- Templates de e-mail (com "Gerar com a MIA" e "Melhorar clareza/tom").
- Setup do formulário de RFQ: cabeçalho, colunas por item, campos adicionais, anexos.
- Configurações de RFQ: regras de negócio, integração ERP.

| Maestro | Ações |
| --- | --- |
| 8195 RFQ Agent (tela) | `Listar`, `Dossie`, `GerarRFQ`, `SalvarSetupRFQ`, `SalvarTemplateSetup`, `ListarTemplatesSetup` |
| 8451 RFQ - Sourcing de Fornecedores (IA) | `Sugerir Fornecedores`, `Convidar Fornecedor`, `Buscar Fornecedor IA`, `Buscar Fornecedor Cadastro`, `Consultar CNPJ Cadastro` |
| 8495 RFQ - Operacoes de Cotacao | `FUP`, `FUPAutomatico`, `MapaComparativo`, `MapaMatriz`, `GetSelecao`, `SalvarSelecao`, `AprovarCotacao`, `SolicitarAjustePreco`, `NotificarResultado`, `SalvarTemplate`, `GerarTemplateEmail`, `ValidarTemplateEmail`, `SalvarConfigRFQ` |
| 8495 (negociação) | `EnviarNegociacao`, `SalvarRegrasNegociacao`, `PararAutoNegociacao`, `AvancarRodadaNegociacao`, `InsightsNegociacao` |
| 8784 (aprovação da seleção) | `SolicitarAprovacaoSelecao`, `DecidirAprovacaoSelecao`, `ListarSelecoesParaAprovar` |
| 8557 RFQ - Negociacao Automatica (IA) | Sem blocos (só `BEGIN_init`); a negociação roda em 8495 |

Botões principais: Gerar RFQ, Sugestão automática para esta RFQ, Buscar no cadastro, Enviar lembrete,
Negociar por e-mail, Confirmar aprovação e fechar negociação, Salvar seleção, Solicitar aprovação,
Solicitar ajuste ao fornecedor, Notificar vencedores e perdedores, Exportar CSV.

Rotina: `CRON_FUP_RFQ` (todo dia às 08:00). Pelo nome, dispara o follow-up automático
(`FUPAutomatico`); o Cron chama uma URL intermediária, então o vínculo não foi confirmado.

Tables: 3 e 26 (`Nexo_RFQ_Compras` e v2), 6 `Nexo_RFQ_Fornecedores`, 7 `Nexo_RFQ_Propostas`,
8 `Nexo_RFQ_Config`, 9 `Nexo_RFQ_Templates`, 10 `Nexo_RFQ_Timeline`, 12 `Nexo_RFQ_NegociacaoAuto`,
25 `Nexo_RFQ_ConfigSnapshot`, 27 `Nexo_RFQ_SetupTemplates`.

### 2.6 Nexo: Portal do Fornecedor

**8474 RFQ - Portal do Fornecedor**, página pública aberta pelo link do convite, e Embed 000006
("Minhas Cotações", Portal do Solicitante).

| Ação | O que faz |
| --- | --- |
| `carregar` | Abre a cotação a partir do token do convite |
| `enviar_proposta` | Registra preço, prazo, condição de pagamento e observações |
| `portal_proposta` | Lista "Minhas Cotações" do fornecedor logado no portal |

Telas: "Cotação", "Enviar proposta", "Minhas Cotações" e o erro "Não foi possível abrir o convite".

### 2.7 Nexo: Ordem de Compra e ERP

Ações em **8495 RFQ - Operacoes de Cotacao**:

| Ação | O que faz |
| --- | --- |
| `EmpacotarOC` | Gera a OC a partir da seleção aprovada |
| `EnviarERP` | Envia a OC ao endpoint ERP configurado |
| `AcompanharOC` | Situação das OCs |
| `EnviarPdfOC` | Envia o PDF da OC ao fornecedor |
| `ConfirmarAceite` | Registra o aceite do fornecedor (token de aceite) |
| `HistoricoContrato` | Histórico de contratação com o fornecedor |

Conector de dados mestre: **8684 Nexo - MasterData - Conector ERP**, com as ações `sincronizar`,
`listar_logs`, `reprocessar`, `enviar_documento` e `push_masterdata`.

Tables: 11 `Nexo_OC_Compras`, 2 `Nexo_MasterData_FornecedoresERP`, 23 `Nexo_MasterData_Financeiro`,
22 `Nexo_MasterData_LogSync`.

### 2.8 Nexo: Spend e dashboards

| Tela | Maestro | Conteúdo |
| --- | --- | --- |
| Spend Analysis · Análise de Gastos | 8197 | Pedidos de compra, botão "Gerar Spend Analysis" (`Classificar`, `ListarPedidos`) |
| Sala de Comando · Nexo (Torre de Controle) | 8704 | Abas e indicadores listados abaixo |

Abas da Torre de Controle (8704, ações `Dashboards`, `Resumo` e `Historicos`):

| Aba | Conteúdo |
| --- | --- |
| Visão geral | Funil de compras, insights, casos críticos |
| Uso | Por centro de custo, por categoria, por solicitante |
| Saving | Por cotação, por categoria |
| Negociações e SLA | Em andamento e finalizadas |
| Estratégico | Spend por categoria, top 5 fornecedores, funil e conversão |
| Histórico de RFQs / RCs / Spend | Evolução mensal, por categoria, fornecedor, centro de custo, livro de OCs |

Filtros de período: 30d, 90d, 12m, Tudo. Exportar CSV.

Embed 000013 "Torre de Controle" (Portal do Operador).

### 2.9 Nexo: equipe, acessos e cadastros

Tela "Central de Compradores" (**8784**), o Maestro com mais ações do ambiente (79 blocos).

| Aba | Ações |
| --- | --- |
| Compradores | `ListarCompradoresConfig`, `ListarOperadoresDisponiveis`, `SalvarComprador`, `RemoverComprador` |
| Times e Categorias | Vínculo comprador × categoria × time, para roteamento de RCs e RFQs |
| Acessos | `ListarPerfis`, `SalvarPerfil` (liberar e revogar acesso ao Nexo) |
| Fluxo de aprovação | `LerConfigNexo`, `SalvarConfigNexo` (aprovação do gestor da área, prazo) |
| Fornecedores | `ListarFornecedores`, `ImportarFornecedores`, `AtualizarDescricaoFornecedor` |
| Centros de custo | `ListarCentrosCusto`, `ImportarCentrosCusto` |
| Alçada de compra | `ListarAlcadaCompra`, `SalvarAlcadaCompra` (faixas por valor) |

Tables: 28 e 40 (`Nexo_Compradores_Config` e v2), 42 `Nexo_Perfis`.

### 2.10 Nexo: configurações de compras

Tela "Configurações de Compras · Alçada de RC & Cotação RFQ" (**8276 Configurações RC**).

| Seção | Ações |
| --- | --- |
| Regras de aprovação de RC (por categoria, por equipe) | `CarregarConfigAlcada`, `SalvarConfigAlcada` |
| Regra de auto-aprovação | `SalvarConfigAlcada` |
| Quem aprova o quê e quando escalar (responsáveis, escalonamento por valor) | `SalvarConfigAlcada` |
| Configuração de SMTP | `EnviarEmailTeste` |
| Configuração de cotação de fornecedores | `CarregarConfigRFQ`, `SalvarConfigRFQ` |
| Cadastro de materiais e serviços (master data) | `MasterData` (envio de planilha, sincronizar agora via ERP) |
| Classificação por IA | `Classificar` |

Tables: 4 `Nexo_Config_EmailSMTP`, 5/29/31 (alçada), 8 `Nexo_RFQ_Config`, 17 `Nexo_Catalogo`.

### 2.11 Nexo: MIA e suporte

| Funcionalidade | Onde |
| --- | --- |
| Home da MIA ("Olá, eu sou a MIA") | 8784 `MiaHome`, `HomePerfil` |
| Comandos em linguagem natural | 8784 `MiaComando`, `MiaAgente` |
| Suporte do Nexo (abrir chamado, meus chamados) | Casca 8238 + 9038 Nexo Manager - Suporte |
| Pesquisa de satisfação | 8784 `PesquisaSatisfacao` |
| Ativos de front-end compartilhados | Table 19 `Nexo_Assets` |

### 2.12 Nexo Manager: operação multiambiente

Tela "Nexo Manager" (**8923**), Embed 000014 (Portal do Operador). Ferramenta interna para
operar o Nexo em vários ambientes de clientes.

| Aba | Conteúdo |
| --- | --- |
| Ambientes | Ambientes com Nexo, cadastrar ou atualizar ambiente, atualizar status de todos |
| Tickets | Tickets de suporte do Nexo em pipeline ou lista, equipe de suporte e SLA, atribuir, nota interna, responder ao cliente |
| Testes e fluxograma | Teste por ambiente, verificar todos os ambientes |
| Uso e relatório CS | Uso por cliente e módulo, usuários ativos, execuções por Maestro, comparativo entre ambientes |
| Bugs e riscos | Bugs e riscos de todos os ambientes |
| Satisfação | Satisfação geral, por perfil, comentários e respostas |
| Migrar ambiente | Conectar destino, inventário da origem, migrar Maestros, Tables, Crons e Embeds, constantes a revisar |
| Auto Fix | Diagnóstico do agente, aplicar e desfazer em homologação, aprovar e aplicar em produção |

| Maestro | Ações |
| --- | --- |
| 8923 Nexo Manager | `conectar`, `inventario`, `analisar`, `simular`, `criar_table`, `criar_maestro`, `criar_cron`, `criar_embed`, `publicar`, `verificar`, `autoteste`, `mgr_ambientes`, `mgr_salvar_ambiente`, `mgr_agente`, `tk_fix_propor`, `tk_fix_hmg`, `tk_fix_prod`, `tk_fix_desfazer`, `tk_fix_verificar` |
| 9038 Nexo Manager - Suporte | Roteador `acao` para tickets de suporte |
| 8936 Nexo - Agente de Gestao | `master`, `info`, `grafo`, `saude_maestro`, `uso`, `riscos`, `satisfacao`, `diagnostico`, `codigo_bloco`, `como_resolver` |
| 9052 Nexo - Agente de Correcao | `info`, `fix_aplicar`, `fix_desfazer` |

Tables: 43 `Nexo_Manager_Ambientes`, 56 `Nexo_Manager_Suporte`.

### 2.13 Calculadora Maestro e IA

Tela "Calculadora Maestro e IA" (**8969**), Embed 000015 (Portal do Operador).

| Aba | Conteúdo |
| --- | --- |
| Tempo real | Consumo em tempo real, uso de IA por Maestro |
| Simulação | Jornada padrão do Nexo, adicionar etapa, recarregar do uso real |
| Preços e plano | Salvar preços, "Como os números são calculados" |

Ações: `inicio`, `tempo_real`, `analisar`, `amostra`, `ia_resumo`, `salvar_config`.
Table 55 `Calculadora_Maestro_IA`.

### 2.14 NexoSpend NF

Análise de gastos a partir de notas fiscais (NF-e, NFS-e, notas de importação), com
recomendações de sourcing.

Pontos de entrada: Embed 000016 "NexoSpend NF" (Portal do Operador) e Embed 000017 (aba
"Nexo Spend NF").

Menu da tela (HTML servido por 8950 e 9021):

| Item | Conteúdo |
| --- | --- |
| MIA | Saudação e perguntas sobre os gastos |
| Relatório de insights | Resumo executivo, números do período, oportunidades com evidências, riscos e próximos passos |
| Visão geral | Gasto por categoria, evolução mensal, compras recorrentes previstas |
| Recomendações | Contrato de fornecimento, formalizar serviço, compras pequenas, consolidar fornecedores, diferença de preço, renegociar por volume |
| Fornecedores | Ficha do fornecedor, contrato, notas e recomendações ligadas |
| Banco de notas | Notas, itens, origens e arquivos, leitura do PDF em camadas |
| Revisão | Classificação de itens, revisão em lote, regras criadas por correções |
| Configurações | Categorias, regras, usuários, ERP, certificado e SEFAZ |

| Maestro | Ações |
| --- | --- |
| 8950 Interface do App | Serve a tela |
| 9021 Aba do Space | Serve a tela como aba |
| 8953 API do App | `sessao`, `painel`, `drill`, `notas`, `nota`, `arquivo`, `mia`, `revisao`, `fornecedores`, `fornecedor`, `recomendacoes`, `recomendacao`, `exportar` |
| 8951 Recebimento de Notas | `enviar`, `conferir`, `interno_xml`, `erp_notas` |
| 8972 Leitura de PDF (OCR) | Extração do conteúdo de PDFs |
| 8952 Motor de Recomendacoes | `recalcular`, `cron`, `interno` |
| 8973 Decisoes e Configuracoes | `item_classificar`, `revisao_lote`, `fornecedor_salvar`, `rec_acao` (analisar, aceitar, executar, concluir, atribuir, adiar, descartar, reabrir), `config`, `config_salvar`, `erp_chave`, `categoria_salvar`, `regra_alternar`, `usuarios`, `usuario_salvar`, `aviso_lido`, `onboarding`, `demo_limpar`, `nota_acao` |
| 9007 Certificado e SEFAZ | `cert_status`, `cert_salvar`, `cert_opcoes`, `cert_remover`, `buscar_agora`, `cron` |

Rotinas: `CRON_nexospend_sefaz` (a cada hora, minuto 15), `CRON_nexospend_motor` (todo dia às
06:00), `CRON_nexospend_auth`.

Tables 44 a 54: Configuracoes, Notas, Fornecedores, Categorias, Regras de Classificacao,
Recomendacoes, Usuarios e Perfis, Auditoria, Cambio PTAX, Avisos, Arquivos das Notas.

### 2.15 Gestão de Ativos (GA / ITAM)

Telas independentes, cada uma em um Maestro "GA UI", com back-end em "GA Gateway".

| Tela | Maestro | Conteúdo |
| --- | --- | --- |
| Ativos | 9106 GA UI Ativos | Lista, novo ativo, editar |
| Custódia | 9108 GA UI Custódia | Com quem e onde está cada ativo, atribuir ou devolver |
| Ciclo de vida | 9110 GA UI Ciclo de vida | Status, mudanças e baixa, criar GMUD |
| Manutenção | 9112 GA UI Manutenção | Ordens de serviço em lista, quadro e preventivas, abrir e concluir OS |
| Contratos e garantias | 9114 GA UI Contratos | Contratos e seguros, garantias de ativos |
| Licenças | 9116 GA UI Licenças | Cotas e conformidade |
| Avisos e documentos | 9118 GA UI Avisos | Abas Alertas e Documentos |
| GA Diagnóstico | 9058 GA Diagnóstico Python | Versão do Python, perfil e chaves recebidas no `BEGIN_init` |

Back-end: 9070 GA Gateway e 9072 GA Gateway ITAM (gateway Python empacotado, gravação desligada
por configuração `write_enabled: 0`).

Só a tela "GA Diagnóstico" tem Embed (000018). As telas "GA UI" não têm Embed cadastrado.

Tables: 57 `GA_Estado`, 58 `GA_ITAM_Atribuicoes`. Cron: `CRON_GA_CRON_auth`.

### 2.16 VOT: Nexo Gestão de Ativos (Wave 1)

App de gestão de ativos para o cliente VOT. Descrição dos Maestros: "publicado por nexo-a, não
editar manualmente".

Pontos de entrada: Embed 000021 "Meus ativos do CC" (Portal do Solicitante, visão do gestor) e
Embed 000020 (aba "Gestão de Ativos" no Portal do Operador). A casca é **9175 VOT - App Nexo
Gestao de Ativos**.

Menu da casca:

| Grupo | Itens |
| --- | --- |
| Visão | Painel, Meus centros de custo, Visão 360 e cubo, Alertas, Mapa de localização |
| Ativos | Contratos, Ativos físicos, Licenças |
| Estrutura | Centros de custo, Equipes, Colaboradores, Locais |
| Administração | Integrações, Usuários e acessos, Auditoria |

| Pacote de telas | API | Ações da API |
| --- | --- | --- |
| 9171 Telas Visao 360 | 9168 API Visao 360 | `painel`, `meus_ccs`, `cc_resumo`, `arvore`, `cubo`, `alertas`, `alertas_contagem`, `mapa`, `busca` |
| 9172 Telas Estrutura e Pessoas | 9166 API Estrutura | CRUD de centros de custo, equipes, colaboradores (entrada, saída, transferência), locais e usuários; `movimentos_listar`, `usuarios_desk`, `permissoes_matriz`, `auditoria_listar`, `config_listar`, `config_salvar` |
| 9173 Telas Ativos e Contratos | 9167 API Ativos e Contratos | Contratos (salvar, renovar, encerrar, cancelar, vincular), licenças (uso), ativos (alocar, devolver, transferir, baixar, importar) |
| 9174 Telas Integracoes | 9169 API Integracoes | Conectores (salvar, testar, sincronizar, duplicar), histórico de execuções, assinatura eletrônica de contratos |
| — | 9170 Fonte Demo | Fontes de dados de demonstração (FIM, Laptop-Desktop, ADOTI, Assinatura) |

Tables 64 a 76: Config, Usuarios e Acessos, Centros de Custo, Equipes, Colaboradores, Locais,
Ativos, Contratos, Movimentacoes, Integracoes, Sync Execucoes, Demo Assinaturas, Auditoria.

### 2.17 DeskMail

Envio de campanhas de e-mail com rastreio. Embed 000019 "DeskMail" (Portal do Operador).

Telas: Painel / Visão geral, Campanhas (nova, editar, detalhe), Templates, Lista de supressão,
Servidor de envio (SMTP), Recebimento (IMAP, opcional).

| Maestro | Ações |
| --- | --- |
| 9145 Interface do App | Serve a tela e o ticket de acesso do operador |
| 9146 API do App | `sessao`, `cfg_ler`, `cfg_salvar`, `smtp_testar`, `imap_testar`, `template_listar`, `template_salvar`, `template_apagar`, `campanha_listar`, `campanha_ler`, `campanha_salvar`, `campanha_apagar`, `campanha_iniciar`, `campanha_pausar`, `campanha_retomar`, `campanha_cancelar`, `campanha_enviar_agora`, `monitor`, `supressao_listar`, `supressao_add`, `supressao_remover`, `cron` |
| 9147 Rastreio | Endpoint público: pixel de abertura, redirecionamento de clique, descadastro |

Rotinas: `CRON_deskmail_envio` (a cada minuto), `CRON_deskmail_auth`.

Tables 59 a 63: Configuracoes, Templates, Campanhas, Envios, Lista de Supressao.

### 2.18 Infraestrutura: autenticação, crons e testes

- Cada produto tem um Cron que renova o token da API Desk Manager a cada minuto:
  `CRON_comprai_auth` (Nexo), `CRON_nexospend_auth`, `CRON_GA_CRON_auth`, `CRON_deskmail_auth`,
  `CRON_access_token_Ronaldo`.
- Tables de teste (sem uso por Maestros ativos): 30, 32 a 37, 39, 41.
- 197 Maestros inativos são backups automáticos com sufixo "- Backup: data hora".

## 3. Embeds (onde cada tela aparece)

| Embed | Título | Maestro | Portal do Operador (menu) | Portal do Solicitante (menu) | Aba |
| --- | --- | --- | --- | --- | --- |
| 000004 | Nexo | 8238 NEXO | — | — | Nexo |
| 000005 | Solicitação de Compras - Portal | 8238 NEXO | — | Solicitação de Compras | — |
| 000006 | Minhas Cotacoes - Portal | 8474 RFQ - Portal do Fornecedor | — | Minhas Cotações | — |
| 000012 | Nexo - Catalogo de Materiais | 8653 Catálogo | Catalogo de Materiais | — | — |
| 000013 | Nexo - Torre de Controle Geral | 8704 Torre de Controle | Torre de Controle | — | — |
| 000014 | Nexo Manager | 8923 Nexo Manager | Nexo Manager | — | — |
| 000015 | Calculadora Maestro e IA | 8969 Calculadora | Calculadora Maestro e IA | — | — |
| 000016 | NexoSpend NF | 8950 Interface do App | NexoSpend NF | — | — |
| 000017 | Nexo Spend NF | 9021 Aba do Space | — | — | Nexo Spend NF |
| 000018 | GA · Diagnóstico | 9058 GA Diagnóstico | GA Diagnóstico | — | — |
| 000019 | DeskMail | 9145 Interface do App | DeskMail | — | — |
| 000020 | VOT - Nexo Gestão de Ativos | 9175 App VOT | — | — | Gestão de Ativos |
| 000021 | VOT - Nexo Gestão de Ativos (Portal do gestor) | 9175 App VOT | — | Meus ativos do CC | — |

## 4. Crons

| Chave | Nome | Tipo | Agenda (fuso America/Sao_Paulo) | Função |
| --- | --- | --- | --- | --- |
| 000001 | CRON_access_token_Ronaldo | Autenticação | A cada minuto | Token da API |
| 000002 | CRON_FUP_RFQ | HTTP | Todo dia, 08:00 | Follow-up automático de cotações |
| 000003 | CRON_comprai_auth | Autenticação | A cada minuto | Token usado pelos Maestros do Nexo |
| 000004 | CRON_SLA_Alcada | HTTP | Todo dia, 09:00 | Escalonamento de RCs fora do SLA |
| 000005 | CRON_nexospend_auth | Autenticação | A cada minuto | Token do NexoSpend NF |
| 000006 | CRON_nexospend_motor | HTTP | Todo dia, 06:00 | Recalcula recomendações |
| 000007 | CRON_nexospend_sefaz | HTTP | A cada hora (minuto 15) | Busca notas na SEFAZ |
| 000008 | CRON_GA_CRON_auth | Autenticação | A cada minuto | Token da Gestão de Ativos |
| 000009 | CRON_deskmail_auth | Autenticação | A cada minuto | Token do DeskMail |
| 000010 | CRON_deskmail_envio | HTTP | A cada minuto | Fila de envio de campanhas |

Todos estão ativos.

## 5. Tables por categoria

| Categoria | Tables |
| --- | --- |
| Nexo: RC | 1 Nexo_RC_Compras, 17 Nexo_Catalogo, 18 Nexo_Config_Validacao, 20 Nexo_RC_Rascunhos |
| Nexo: alçada | 5 Nexo_Alcada_Config, 29 Nexo_Alcada_Config_v2, 31 Nexo_Alcada_Config_v3, 21 Nexo_Alcada_Auditoria, 38 Nexo_Config_AprovadorObrigatorio |
| Nexo: RFQ | 3 Nexo_RFQ_Compras, 26 Nexo_RFQ_Compras_v2, 6 Nexo_RFQ_Fornecedores, 7 Nexo_RFQ_Propostas, 8 Nexo_RFQ_Config, 9 Nexo_RFQ_Templates, 10 Nexo_RFQ_Timeline, 12 Nexo_RFQ_NegociacaoAuto, 25 Nexo_RFQ_ConfigSnapshot, 27 Nexo_RFQ_SetupTemplates |
| Nexo: OC e ERP | 11 Nexo_OC_Compras, 2 Nexo_MasterData_FornecedoresERP, 22 Nexo_MasterData_LogSync, 23 Nexo_MasterData_Financeiro |
| Nexo: equipe e config | 4 Nexo_Config_EmailSMTP, 19 Nexo_Assets, 28 Nexo_Compradores_Config, 40 Nexo_Compradores_Config_v2, 42 Nexo_Perfis |
| Nexo Manager | 43 Nexo_Manager_Ambientes, 56 Nexo_Manager_Suporte |
| Calculadora | 55 Calculadora_Maestro_IA |
| NexoSpend NF | 44 Configuracoes, 45 Notas, 46 Fornecedores, 47 Categorias, 48 Regras de Classificacao, 49 Recomendacoes, 50 Usuarios e Perfis, 51 Auditoria, 52 Cambio PTAX, 53 Avisos, 54 Arquivos das Notas |
| Gestão de Ativos (GA) | 57 GA_Estado, 58 GA_ITAM_Atribuicoes |
| DeskMail | 59 Configuracoes, 60 Templates, 61 Campanhas, 62 Envios, 63 Lista de Supressao |
| VOT | 64 Config, 65 Usuarios e Acessos, 66 Centros de Custo, 67 Equipes, 68 Colaboradores, 69 Locais, 70 Ativos, 71 Contratos, 72 Movimentacoes, 73 Integracoes, 74 Sync Execucoes, 75 Demo Assinaturas, 76 Auditoria |
| Testes | 30 Teste_Isolamento_IAG31, 32 a 34 Teste_Limiar_10/20/30, 35 a 37 Teste_Limiar_Fino_7/8/9, 39 e 41 Teste_Recuperacao_IAG34 |

## 6. Catálogo de Maestros ativos

| Chave | Maestro | Categoria | Tipo | Blocos |
| --- | --- | --- | --- | --- |
| 8162 | Alçada de Requisições Agent | Nexo: aprovação e alçada | Tela + API | 42 |
| 8195 | RFQ Agent | Nexo: cotação | Tela + API | 19 |
| 8197 | Spend Analysis Agent | Nexo: Spend | Tela + API | 13 |
| 8238 | NEXO | Nexo: hub e abertura de RC | Tela (casca) | 8 |
| 8276 | Configurações RC | Nexo: configurações | Tela + API | 28 |
| 8286 | Formulario_Compras_Abertura_RC | Nexo: abertura de RC | Tela | 2 |
| 8451 | RFQ - Sourcing de Fornecedores (IA) | Nexo: cotação | API | 21 |
| 8474 | RFQ - Portal do Fornecedor | Nexo: Portal do Fornecedor | Tela + API | 16 |
| 8495 | RFQ - Operacoes de Cotacao | Nexo: cotação, OC e ERP | API | 69 |
| 8557 | RFQ - Negociacao Automatica (IA) | Nexo: cotação | Vazio | 1 |
| 8653 | Nexo - RC - Catalogo de Materiais e Servicos | Nexo: abertura de RC | Tela + API | 2 |
| 8657 | Nexo - RC - Validacao de Requisicoes (IA) | Nexo: abertura de RC | API | 2 |
| 8684 | Nexo - MasterData - Conector ERP | Nexo: OC e ERP | API | 2 |
| 8704 | Nexo - Spend - Torre de Controle Geral | Nexo: dashboards | Tela + API | 13 |
| 8784 | Nexo - Central de Compradores | Nexo: equipe, aprovações, MIA | Tela + API | 79 |
| 8923 | Nexo Manager | Nexo Manager | Tela + API | 11 |
| 8936 | Nexo - Agente de Gestao | Nexo Manager | API | 3 |
| 8950 | NexoSpend NF - Interface do App | NexoSpend NF | Tela | 3 |
| 8951 | NexoSpend NF - Recebimento de Notas | NexoSpend NF | API | 3 |
| 8952 | NexoSpend NF - Motor de Recomendacoes | NexoSpend NF | API | 3 |
| 8953 | NexoSpend NF - API do App | NexoSpend NF | API | 3 |
| 8969 | Calculadora Maestro e IA | Calculadora | Tela + API | 11 |
| 8972 | NexoSpend NF - Leitura de PDF (OCR) | NexoSpend NF | API | 8 |
| 8973 | NexoSpend NF - Decisoes e Configuracoes | NexoSpend NF | API | 3 |
| 9007 | NexoSpend NF - Certificado e SEFAZ | NexoSpend NF | API | 3 |
| 9021 | NexoSpend NF - Aba do Space | NexoSpend NF | Tela | 4 |
| 9038 | Nexo Manager - Suporte | Nexo Manager | API | 3 |
| 9052 | Nexo - Agente de Correcao | Nexo Manager | API | 3 |
| 9058 | GA Diagnóstico Python | Gestão de Ativos | Tela | 3 |
| 9070 | GA Gateway | Gestão de Ativos | API | 4 |
| 9072 | GA Gateway ITAM | Gestão de Ativos | API | 4 |
| 9106 | GA UI Ativos | Gestão de Ativos | Tela | 2 |
| 9108 | GA UI Custódia | Gestão de Ativos | Tela | 2 |
| 9110 | GA UI Ciclo de vida | Gestão de Ativos | Tela | 2 |
| 9112 | GA UI Manutenção | Gestão de Ativos | Tela | 2 |
| 9114 | GA UI Contratos | Gestão de Ativos | Tela | 2 |
| 9116 | GA UI Licenças | Gestão de Ativos | Tela | 2 |
| 9118 | GA UI Avisos | Gestão de Ativos | Tela | 2 |
| 9145 | DeskMail - Interface do App | DeskMail | Tela | 3 |
| 9146 | DeskMail - API do App | DeskMail | API | 3 |
| 9147 | DeskMail - Rastreio | DeskMail | Endpoint público | 4 |
| 9166 | VOT - API Estrutura | VOT | API | 3 |
| 9167 | VOT - API Ativos e Contratos | VOT | API | 3 |
| 9168 | VOT - API Visao 360 | VOT | API | 3 |
| 9169 | VOT - API Integracoes | VOT | API | 3 |
| 9170 | VOT - Fonte Demo (FIM, Laptop-Desktop, ADOTI, Assinatura) | VOT | API | 3 |
| 9171 | VOT - Telas Visao 360 | VOT | Tela | 2 |
| 9172 | VOT - Telas Estrutura e Pessoas | VOT | Tela | 2 |
| 9173 | VOT - Telas Ativos e Contratos | VOT | Tela | 2 |
| 9174 | VOT - Telas Integracoes | VOT | Tela | 2 |
| 9175 | VOT - App Nexo Gestao de Ativos | VOT | Tela (casca) | 2 |

## 7. Pontos de atenção

Achados do levantamento que podem valer uma decisão. Nenhum foi corrigido.

1. **Tables duplicadas por versão.** Alçada tem três (5, 29, 31), RFQ_Compras tem duas (3, 26) e
   Compradores_Config tem duas (28, 40). Vale confirmar quais versões os Maestros ainda leem e
   desativar as outras.
2. **Tables com permissão corrompida.** No backup de 2026-10-15, as Tables 3, 5, 28, 29 e 42
   responderam "Este método não pode ser acessado diretamente." Esse é o sintoma de `TPerms`
   regravado no formato de leitura. Vale verificar se ainda ocorre.
3. **197 backups inativos.** Ocupam a lista de Maestros (o Painel pagina em 15). Vale arquivar fora
   do ambiente, já que existe backup local em `backups_desk/`.
4. **8557 RFQ - Negociacao Automatica (IA)** está vazio (só `BEGIN_init`); a lógica de negociação
   vive em 8495.
5. **Telas "GA UI" (9106 a 9118) sem Embed.** Não aparecem em nenhum menu dos portais.
6. **9 Tables de teste** (30, 32 a 37, 39, 41) continuam ativas.
7. **Maestro 8437** aparece na enumeração, mas a leitura do fluxo falhou (resposta vazia).
   Provavelmente foi excluído ou está corrompido.
8. **Cron com nome pessoal** (`CRON_access_token_Ronaldo`). Vale renomear para um nome de função.
