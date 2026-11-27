# CMDB V5 (Cloud POG) no Desk Manager · Backlog de tarefas e sprints para agentes

> Base funcional: protótipo `vot-cmdb` (React, dados mock).
> Base técnica: skill `maestro-desk-manager` (`SKILL.md`, `references/api-oficial.md`, `knowledge/`).
> Base de prazo: plano em waves v3 (go-live da primeira entrega em 15/01/2027).
> Versão 1.0 · 20/10/2026 · IAgentics

---

## 0. Como o agente deve usar este documento

1. **Antes de qualquer tarefa**, leia `maestro-desk-manager/SKILL.md` inteiro e as seções de troubleshooting de `knowledge/fluxo-completo-rfq-testado.md`. Para a API oficial, busque só a seção da entidade (`grep "^## ICs"` etc.), nunca o arquivo inteiro.
2. **Credenciais.** Use o `.env` da pasta da skill (`DESKMANAGER_PREFIXO`, `DESKMANAGER_OPERADOR_KEY`, `DESKMANAGER_AMBIENTE_KEY`). Nunca escreva chave, token ou URL de webhook com token em arquivo, log, commit ou resposta.
3. **Uma tarefa por execução.** Pegue a próxima tarefa com status `A fazer` cujas dependências estejam `Feita`. Ao terminar, marque `Feita` neste arquivo e registre o que foi criado (chaves de Maestro, Table, Cron, Embed) em `schema-map.json`.
4. **Ambiente.** Tudo é construído primeiro no ambiente de homologação. Produção só na Sprint 7, com aprovação humana.
5. **Dados.** Em homologação, use somente dados anonimizados ou o mock do protótipo (`src/data/*.ts`). Nada de dado real de colaborador fora de produção.
6. **Pare e pergunte** quando a tarefa exigir decisão de negócio não escrita aqui, credencial de terceiro (ClickSign, FIM, FOPAG, C4M, ADOTI, 4mapIT, MDM, Power BI) ou alteração em Maestro, Table ou Cron que não foi criado por este projeto.

### Definição de pronto (vale para toda tarefa)

- Backup do Fluxo feito antes de cada escrita (pasta `backups/<data>-<chave>/`).
- Depois de salvar, confirme por leitura que a contagem de `+` e o hash do `config` batem com o que foi enviado.
- Execução via webhook com `realtime=9` testada; cada bloco novo conferido em `/config.log`.
- O bloco de resposta (`PARSE_Resp_*`) é o último da cadeia no `tree`.
- Python no padrão `#python,resultado!` com `def logica(memoria)` e retorno `{"ok": "S"|"N", "erro": ""}`.
- Ações que alteram dados gravam auditoria na T11.
- Fluxo exportado para o repositório (`fluxos/<chave>-<nome>.json`) e `schema-map.json` atualizado.
- Critérios de aceite da tarefa demonstrados com evidência: payload de teste e resposta.

---

## 1. Do protótipo para o Desk Manager

### 1.1 Mapa de módulos

| Módulo do protótipo (`src/components`) | O que faz | Onde vira no Desk Manager | Sprint | Escopo |
|---|---|---|---|---|
| `LoginScreen`, `UserProfileModal` | Login, MFA e perfil | Não se constrói: identidade do Space (`operador_cod`/`usuario_cod`) + T02 de perfis | S0–S1 | 1ª entrega |
| `Navbar`, `App` (abas) | Casca e navegação por perfil | M00 Master (casca + roteador + iframe por módulo) e Embeds E01/E02 | S1 | 1ª entrega |
| `CmdbInventoryTable`, `CiDetailModal`, `NewCiModal` | Inventário, detalhe e cadastro de IC | CMDB nativo (ICs) + M02 Core + M03 Inventário | S1, S4 | 1ª entrega |
| `ColaboradorOperationalCost` | Ativos e custo por colaborador e CC | M04 Colaboradores e custo + T03/T04 | S4 | 1ª entrega |
| `OffboardingReconciliation` | Cruza FOPAG × ativos, dispara devolução | M06 Agente de desligamento + T08 + Cron C05 | S6 (v1), S8 (API) | 1ª entrega / Onda 2 |
| Termos (campo `terms` do IC) | Termo de responsabilidade e devolução ClickSign | M05 Termos + T07 (com anexo) | S3 | 1ª entrega |
| Chamado de ajuste e recolhimento | Abertura e acompanhamento | M07 Chamados (API `ChamadosSuporte`) + Cron C06 | S5 | 1ª entrega |
| Conectores (seção Arquitetura do doc) | FIM, FOPAG, ADOTI, C4M, 4mapIT, MDM, planilhas | M08a–M08g + Crons C02 + T12/T13 | S2, S4 | 1ª entrega |
| `SystemArchitecture` (rotinas) e admin | Configurações, jobs, log e falhas | M15 Administração + T01/T12/T13 | S5 | 1ª entrega |
| Extração para BI | Data Lake e Power BI | M18 Extrator + Cron C09; Power BI embutido | S7, S9 | 1ª entrega / Onda 3 |
| `LeasingWarrantyManager` | Leasing, garantias, SLA, fim de ciclo | M09 Leasing e garantias + T06 | S10 | V2 |
| `AlertsCenter` | Central de alertas | M10 Alertas + T09 + Cron C07 | S10 | V2 |
| `ExecutiveDashboard`, `ExecutiveCockpit` | Painel executivo FinOps por CC | M11 Cockpit | S11 | V2 |
| `AiInsightsPanel` (+ `/api/ai/*` do `server.ts`) | Insights e copiloto | M12 IA (`integrations.desk.ms/v1/deskmanager.ai.prompt`) + T10 + Cron C08 | S11 | V2 |
| `RelationshipMap`, `LocationTopologyMap`, `BrazilTerritoryMap` | Grafo de dependências e mapa por unidade | M13 Relacionamentos e mapa + Locais + T05 | S12 | V2 |
| `CommandCenter` | NOC 24x7, telemetria e links | M13 (visão de unidades) só com fonte real de telemetria (RMM ou Inventário Automático) | S12 | V2, depende de fonte |
| `EsgKpiModule` | Lotes de descarte, MTR, CADRI e CDF | M14 ESG + T14/T15 (com anexo) | S13 | V2 |
| `PentestSecurityCenter` | Varredura simulada e eventos de segurança | M15 aba Segurança (eventos reais da T16); pentest real é externo, com relatório anexado | S13 | V2 |
| `ItilGovernanceModule`, `ItilPracticesMatrix`, `ItilFiveObjectivesMatrix`, `ItilGuidingPrinciplesMatrix`, `ItilValueStreamFlow`, `ValueStreamMap`, `CoreProcessLifecycle`, `ValuePropositionPillars` | Conteúdo institucional ITIL 4 | M16 Conteúdo (HTML estático, dividido em vários Maestros pelo limite de tamanho) | S13 | V2, opcional |
| `CommercialProposalHaas` | Calculadora comercial HaaS | Não entra no produto do cliente; é material de venda | — | Fora |
| `ChangeLogV3` | Histórico de versões | Página simples no M16 | S13 | Opcional |

### 1.2 Regras de negócio que vêm do protótipo

- **Categorias** (`AssetCategory`): Computadores & Totem, Telefonia Móvel / MDM, Rádios, Link de Dados, Telefonia Fixa PABX, Impressoras, Softwares, Domínios. "Garantias", "Custos" e "Termos" viram atributos e telas, não categorias de IC.
- **Status do IC** (`CiStatus`): Em Operação, Em Estoque, Em Manutenção, Pendente Devolução, Descartado / Buyout, Em Homologação.
- **Tipo de aquisição:** Leasing, Patrimônio, SaaS, Serviço Mensal, Licenciamento.
- **Status do termo:** Assinado, Pendente Assinatura, Termo Devolução Solicitado, Devolução Concluída, Não Requerido. Impressoras não exigem termo. Celulares usam o termo do 4mapIT.
- **Garantia:** Vigente, Vencendo em 30d, Vencendo em 60d, Expirada (calculado a partir da data).
- **Leasing:** Ativo, Fim de Ciclo (Renovação), Em Devolução. Alertas em 30, 60 e 90 dias.
- **Colaborador:** status FOPAG Ativo, Desligado, Férias, Afastado. Situação do termo do colaborador: Regular, Pendente Assinatura, Pendente Devolução (Risco RH).
- **Valor em risco no desligamento** = soma do valor de aquisição dos ativos ainda com o colaborador desligado.
- **Perfis** (`UserRole`), mapeados para perfis e grupos do Desk na T02:

  | Papel no protótipo | Papel no app |
  |---|---|
  | `executive` | Diretoria / C-level |
  | `admin` | Administrador POG |
  | `itil_operator` | Operação |
  | `compliance_auditor` | Auditoria |
  | `field_technician` | Técnico de campo |
  | (sem equivalente) | Gestor de CC (novo, acessa pelo Portal do Solicitante) |

---

## 2. Arquitetura alvo dentro do Desk Manager

### 2.1 Padrões obrigatórios (da skill)

- **Casca + módulos.** O M00 renderiza a casca, com menu por perfil, e carrega cada módulo num `<iframe>` apontando para a URL do Maestro do módulo com `get=true&hide_topbar=true`, como o comprAI faz (8238 → 8195). Nenhum Maestro de tela passa de **110 KB** de Fluxo; acima disso, divida.
- **Roteador por `acao`.** Cada Maestro de módulo usa `BEGIN_init → PARSE_Authorization → IF_Existe_Acao → CASE_<acao> …`. Sem `acao`, o caminho FALSE renderiza o HTML (`PARSE_Page_Html → PARSE_Render`, com `"type":"text/html"`).
- **Identidade e escopo.** Identidade sai de `BEGIN_init.operador_cod` (Portal do Operador) ou de `usuario_cod` + `cliente_cod` (Portal do Solicitante). O escopo de CC vem da T02/T04 e é aplicado **no backend** (Python), nunca só no front.
- **Token de API.** Vem do Cron de autenticação (C01) via `PARSE_Authorization`. Não crie Cron novo se o ambiente já tiver um funcionando: reutilize e registre a chave.
- **Acesso a Tables.** Sempre em Python, com URL montada `"https://api.desk.ms/TablesMaestro%d" % id`. Nunca use constante `CST_*` para URL de Table nem `{{...}}` na URL de bloco HTTP nativo.
- **Constantes.** Ficam só para IDs e parâmetros fixos (`CST_PREFIXO`, `CST_MAESTRO_URL_*`, IDs de catálogo). Depois de salvar constantes (`Menu=Maestro`), **reescreva o Fluxo** (`Menu=FluxoMConstrutor`) e confira a contagem de `+`.
- **Edição de Table.** Ao editar o schema, reenvie `TColunas` completas e `TPerms` no formato simples (`CodPerfil: "4"`). Leia `/lista` logo depois para confirmar que a Table responde.
- **Arquivos (PDF de termo, planilhas, MTR/CDF).** Vão para Table com `Anexo = "S"` (API de Arquivos de Tables). A API oficial não documenta anexo em IC: o IC guarda só a referência (chave da linha da T07).
- **Webhooks de entrada (ClickSign).** Apontam para a URL do Maestro (campo `Token`). Valide a assinatura HMAC do ClickSign no primeiro bloco Python.
- **Status de chamado.** O Desk não documenta webhooks de saída: o status do chamado volta por consulta periódica (Cron).
- **Gravação de IC.** É um IC por chamada (`PUT /ICs` Simples/Completa). Cargas em lote rodam em fatias via Cron, com cursor na T12, até 200 ICs por execução, pausa entre chamadas e retomada idempotente pela chave de origem.

### 2.2 Modelo do IC no CMDB nativo

Entidades da API: `ICs`, `Modelo de ICs`, `Status ICs`, `Área ICs`, `Locais`, `Centro de Custo`, `Inventário Automático`.

| Campo do protótipo | Campo nativo do IC | Atributo (`Atributo[]`: id = nome, text = valor) |
|---|---|---|
| tag | `Patrimonio` | — |
| name / model / manufacturer | `Nome`, `Descricao`, `Fornecedor` | `Modelo`, `Fabricante` |
| serialNumber | `SerialNum` | — |
| category | `TipodeAtivo` (Modelo de IC por categoria) | — |
| status | `StatusdoIC` | — |
| acquisitionValue / monthlyCost | `Custo` (aquisição) | `Custo Mensal`, `Tipo Aquisicao` |
| costCenter / unit / regional | `AlocadoArea`, `Localizacao` | `Centro de Custo`, `Unidade`, `Regional`, `Diretoria` |
| assignedTo | `AlocadoSolicitante` | `Matricula Alocado` |
| warranty | `DataGarantia` | `Garantia Provedor`, `Garantia SLA` |
| leasing | `DataVencimento` | `Contrato Leasing` (chave T06) |
| terms | — | `Status Termo`, `Termo Ref` (chave T07) |
| relationships | Mapa de Relacionamento de ICs (leitura) | escrita a confirmar (P-04) |
| lastAudited | — | `Ultima Conferencia`, `Status Conferencia` |
| (rastreabilidade) | — | `Fonte`, `ID Origem`, `Ultima Sincronizacao` |

### 2.3 Tables do projeto

Todas com prefixo `POG_`. O nome real das colunas (`Campo26+`) é registrado em `schema-map.json` logo após a criação.

| ID | Table | Colunas principais | Anexo |
|---|---|---|---|
| T01 | POG_Config | chave, valor, módulo, descrição | N |
| T02 | POG_Perfis | perfil_cod, grupo_cod, papel_app, escopo (todos ou CCs), ativo | N |
| T03 | POG_Colaboradores | matrícula, nome, email, cargo, CC, unidade, regional, diretoria, gestor_matrícula, status_fopag, data_desligamento, fonte, data_sync | N |
| T04 | POG_Gestor_CC | matrícula_gestor, usuario_cod ou operador_cod, CC | N |
| T05 | POG_Unidades | código, nome, tipo, cidade, UF, regional, coord_x, coord_y, provedor_link, banda, tipo_link, redundância | N |
| T06 | POG_Leasing | contrato, locadora, início, fim, prazo_meses, mensalidade, buyout, status | N |
| T07 | POG_Termos | IC, matrícula, tipo, envelope_clicksign, status, enviado_em, assinado_em, lembretes, expira_em | **S** |
| T08 | POG_Casos_Desligamento | matrícula, data_deslig, origem_evento, ICs, chamado_recolhimento, termo, prazo, status, escalado, valor_risco | N |
| T09 | POG_Alertas | tipo, severidade, título, descrição, ref_tipo, ref_id, criado_em, status, responsável, chamado | N |
| T10 | POG_Insights_IA | tipo, urgência, título, impacto, descrição, recomendação, categoria, gerado_em, status | N |
| T11 | POG_Auditoria | quando, operador, papel, ação, entidade, entidade_id, antes, depois, origem | N |
| T12 | POG_Sync_Execucoes | fonte, início, fim, lidos, gravados, rejeitados, cursor, status, erro | N |
| T13 | POG_Sync_Rejeitados | fonte, id_origem, motivo, resumo, reprocessado | N |
| T14 | POG_ESG_Lotes | lote, unidade, material, itens, kg, valor_recuperado, co2_kg, status_cadeia, última_auditoria | N |
| T15 | POG_ESG_Documentos | lote, tipo (MTR/CADRI/CDF), número, emissor, data, validade, status | **S** |
| T16 | POG_Seguranca_Eventos | quando, tipo, severidade, operador, detalhe, status | N |
| T17 | POG_Conferencias | CC, gestor, data, IC, resultado, observação, chamado | N |
| T18 | POG_Importacoes | tipo_planilha, linhas, ok, erros, operador, data, relatório | **S** |

### 2.4 Maestros, Crons e Embeds

| ID | Nome | Papel |
|---|---|---|
| M00 | POG_Master | Casca, menu por perfil, roteamento para módulos, tema |
| M02 | POG_CMDB_Core | API interna: listar ICs por escopo, detalhe, salvar atributos, histórico, relacionamentos |
| M03 | POG_Inventario | Tela de inventário, detalhe do IC, novo IC, exportação |
| M04 | POG_Colaboradores_Custo | Colaboradores, custo por CC, conferência e total orçamentário |
| M05 | POG_Termos | Termos ClickSign: envio, webhook, reenvio, cancelamento, tela |
| M06 | POG_Agente_Desligamento | Regras, execução, cobrança, escalonamento, kanban de recolhimento |
| M07 | POG_Chamados | Abertura de ajuste e recolhimento, consulta de status |
| M08a–g | POG_Sync_<Fonte> | FIM, FOPAG, ADOTI/Laptop-Desktop, C4M, 4mapIT, MDM, Importador de planilhas |
| M09 | POG_Leasing_Garantias | Contratos, fim de ciclo, garantias (V2) |
| M10 | POG_Alertas | Central de alertas (V2) |
| M11 | POG_Cockpit | Painel executivo FinOps (V2) |
| M12 | POG_IA | Insights e copiloto (V2) |
| M13 | POG_Mapa_Relacoes | Relacionamentos, unidades, mapa (V2) |
| M14 | POG_ESG | Cadeia de custódia (V2) |
| M15 | POG_Admin | Configurações, perfis, rotinas, log e falhas, auditoria, segurança |
| M16 | POG_Conteudo_ITIL | Conteúdo institucional (opcional) |
| M18 | POG_Extrator_DL | Extração do CMDB para o Data Lake |

| Cron | Frequência | Chama |
|---|---|---|
| C01 | conforme validade do token | Autenticação (reaproveitar o do ambiente) |
| C02 | diário 02:00; FIM a cada 4 h | M08 por fonte |
| C05 | a cada 1 h | M06, rodada do agente |
| C06 | a cada 15 min | M07, consulta de status de chamados |
| C07 | diário 06:00 | M10, geração de alertas (V2) |
| C08 | semanal | M12, insights (V2) |
| C09 | diário 03:00 | M18, extração |

| Embed | Onde aparece | Maestro |
|---|---|---|
| E01 | "Cloud POG", menu do Portal do Operador (admin, operação, auditoria, diretoria) | M00 |
| E02 | "Meus ativos do CC", menu do Portal do Solicitante (gestor de CC) | M00 |

---

## 3. Sprints e tarefas

Cada sprint tem 1 semana (5 dias úteis). As sprints S0 a S7 formam a primeira entrega (waves 0 a 4 do plano v3), S8 e S9 são as Ondas 2 e 3, e S10 a S13 são o roteiro V2, fora da proposta atual. Esforço em horas de execução com agente + revisão humana.

Status: `A fazer` · `Em andamento` · `Feita` · `Bloqueada`.

### Sprint 0 · Fundação e provas · 03/11 a 09/11 (Wave 0)

**Objetivo:** provar que o desenho funciona no ambiente antes de construir.

#### S0-01 · Repositório e esteira de implantação
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** —
- **Fazer:** criar repositório com `fluxos/`, `html/`, `python/`, `backups/`, `schema-map.json`. Adaptar `packaging/export.js`, `import.js` e `fix-8238-*/build-*.mjs` da skill para:
  - montar o Fluxo a partir de `html/` e `python/`;
  - minificar o HTML (indentação e quebras dentro de `<style>`/`<script>`);
  - fazer backup, enviar e verificar hash e contagem de `+`.
- **Aceite:** um comando publica um Maestro de teste e gera backup. O verificador falha se a contagem de `+` mudar ou se o payload passar de 110 KB.

#### S0-02 · Autenticação e Tables de base
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-01
- **Fazer:** localizar ou criar o Cron C01. Criar T01 Config, T02 Perfis, T11 Auditoria e T12 Sync_Execucoes com `TPerms` simples (4, 5, 6). Registrar os `Campo26+` em `schema-map.json`.
- **Aceite:** `/lista` de cada Table responde. Escrita e leitura de uma linha de teste a partir de um bloco Python funcionam.

#### S0-03 · Modelo de IC no CMDB de homologação
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S0-02
- **Fazer:** criar via API (ou documentar para o admin, se não houver endpoint):
  - Modelos de IC por categoria (seção 1.2);
  - Status ICs (6 status);
  - atributos da seção 2.2.
- **Aceite:** um IC de teste criado com todos os atributos, lido de volta com os mesmos valores (`POST /ICs` Dados).

#### S0-04 · Prova: gravação de IC em volume
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-03
- **Fazer:** script Python em Maestro que grava 200 ICs do mock (`mockCmdbData.ts`) com cursor na T12 e mede tempo, erros e limite.
- **Aceite:** relatório com tempo por IC, taxa de erro e limite observado (pendência P-02 respondida). Os 200 ICs são apagados no fim.

#### S0-05 · Prova: casca, identidade e iframe
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S0-02
- **Fazer:**
  - criar o M00 mínimo, com Embed E01 (operador) e E02 (solicitante);
  - ler `operador_cod`, `perfil_cod`, `grupo_cod`, `usuario_cod` e `cliente_cod`;
  - mapear para o papel via T02;
  - carregar um Maestro filho "hello" em iframe.
- **Aceite:** o mesmo Embed mostra menus diferentes para dois perfis de teste. Usuário sem mapeamento vê "sem acesso". O iframe não expõe token na tela.

#### S0-06 · Prova: ClickSign no Maestro
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-02
- **Fazer:** com a conta sandbox ClickSign, criar um envelope a partir de um Maestro e receber o webhook de assinatura na URL de outro Maestro, validando o HMAC.
- **Aceite:** o webhook chega, o HMAC é validado e um evento falso é rejeitado.
- **Bloqueio:** precisa da conta sandbox da VC.

#### S0-07 · Pacote PDR
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-04, S0-05, S0-06
- **Fazer:** consolidar resultados, limites medidos e decisões em `docs/PDR.md`. Revisar as pendências P-01 a P-06 (seção 5).
- **Aceite:** documento revisado por humano. PDR aprovado (marco M1, 09/11).

### Sprint 1 · Casca, CMDB Core e Inventário v1 · 10/11 a 14/11 (Wave 1a)

#### S1-01 · M00 Master completo
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S0-05
- **Fazer:** casca no visual do protótipo (`Navbar` + `index.css`, tema do Space):
  - menu por papel conforme o mapa de módulos;
  - busca global (tag, serial, chamado) que roteia para o M03;
  - tela "sem acesso".
- **Aceite:** os cinco papéis veem só os seus módulos. O Fluxo fica abaixo de 60 KB.

#### S1-02 · M02 CMDB Core (API interna)
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S0-03
- **Fazer:** CASEs:
  - `listar_ics` (filtros: categoria, status, CC, unidade, texto; paginação; escopo do papel);
  - `detalhe_ic`;
  - `salvar_atributos`;
  - `historico_ic`;
  - `relacoes_ic` (leitura do mapa de relacionamento).
  
  Cache de leitura de 5 min na T01 só para agregados.
- **Aceite:** gestor de CC não recebe IC de outro CC, mesmo forjando o payload. Toda alteração grava na T11.

#### S1-03 · M03 Inventário v1
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S1-02
- **Fazer:** portar `CmdbInventoryTable` e `CiDetailModal`:
  - lista com filtros e busca;
  - detalhe em gaveta com abas Dados, Vínculo, Custo e contrato, Termos, Chamados, Histórico.
- **Aceite:** com 500 ICs de teste, a lista abre em menos de 3 s e os filtros respondem em menos de 1 s.

#### S1-04 · Perfis e escopo
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-02
- **Fazer:** criar T04 Gestor_CC e preencher a T02 com os perfis reais do ambiente (`/Operadores` e Grupos). A tela de administração de perfis fica para a S5.
- **Aceite:** a matriz papel × módulo × ação está documentada em `docs/RBAC.md` e testada com um usuário por papel.

### Sprint 2 · Sincronização e primeiras fontes · 17/11 a 21/11 (Wave 1b; 20/11 é feriado)

#### S2-01 · Framework de sincronização
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S0-04
- **Fazer:** módulo Python reutilizável, copiado para cada M08:
  - lê a origem paginada;
  - normaliza;
  - deduplica pela chave de origem;
  - grava IC (criar ou atualizar) com `Fonte`, `ID Origem` e `Ultima Sincronizacao`;
  - registra na T12 e rejeita para a T13;
  - retoma pelo cursor.
  
  Regra de precedência entre fontes na T01.
- **Aceite:** rodar duas vezes seguidas não cria duplicata. Um registro inválido vai para a T13 com motivo.

#### S2-02 · M08a FIM (colaboradores, CC, gestor)
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S2-01
- **Fazer:** carregar a T03 (colaboradores) e a T04 (gestor ↔ CC) a partir do FIM. Cron C02 a cada 4 h.
- **Aceite:** gestor de teste passa a ver só os CCs que o FIM indica.
- **Bloqueio:** contrato da API do FIM (P-05).

#### S2-03 · M08c ADOTI e API Laptop/Desktop
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S2-01
- **Fazer:** conectores das duas fontes de computadores, com precedência ADOTI × API e vínculo IC ↔ colaborador pela matrícula. Avaliar se o "Inventário Automático" nativo cobre parte dos dados.
- **Aceite:** amostra de 100 ICs reconciliada com a origem, sem divergência de serial.

#### S2-04 · M04 Colaboradores v1
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S2-02, S1-02
- **Fazer:** telas "Meus centros de custo" e "Ativos do CC" do gestor (E02), com custo mensal por colaborador (porta do `ColaboradorOperationalCost`).
- **Aceite:** o gestor entra pelo Space e vê os equipamentos do seu CC vindos das fontes reais (critério da Wave 1).

### Sprint 3 · Termos ClickSign · 23/11 a 27/11 (Wave 2a)

**Data contratual:** módulo de termos pronto em 04/12.

#### S3-01 · T07 Termos e modelos
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S0-06
- **Fazer:** criar a T07 com anexo e cadastrar no ClickSign os modelos de responsabilidade (por categoria) e de devolução. Mapear evento → modelo → signatários na T01.
- **Aceite:** modelos aprovados pelo jurídico da VC (dependência externa, até 20/11).

#### S3-02 · M05 envio por evento
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S3-01
- **Fazer:** CASEs `enviar_termo` (eventos: alocação, troca de responsável, devolução), `reenviar`, `cancelar` e `expirar`. Impressoras ficam sem termo; celulares usam a referência do 4mapIT.
- **Aceite:** a troca de responsável em um IC de teste gera um envelope na sandbox com os dados certos.

#### S3-03 · M05 webhook de assinatura
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S3-02
- **Fazer:**
  - receber o evento do ClickSign e validar o HMAC;
  - baixar o PDF assinado e anexar na linha da T07;
  - atualizar `Status Termo` e `Termo Ref` no IC;
  - registrar na T11.
- **Aceite:** a assinatura na sandbox aparece no detalhe do IC em menos de 2 min, com o PDF abrindo.

#### S3-04 · Tela de Termos
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S3-03
- **Fazer:** lista com filtros de status, reenviar, cancelar, ver PDF e lembretes; aba Termos no detalhe do IC.
- **Aceite:** o admin opera o ciclo inteiro sem sair do app. Termos pendentes há mais de N dias (T01) aparecem destacados.

### Sprint 4 · Inventário completo e visão do gestor · 30/11 a 04/12 (Wave 2b)

#### S4-01 · M08d C4M e M08e 4mapIT
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S2-01
- **Fazer:** linhas e aparelhos (precedência 4mapIT × C4M, última utilização), mais os termos de telefonia vigentes vindos do 4mapIT.
- **Aceite:** linha sem uso há mais de 60 dias fica marcada no IC (atributo) para o alerta da V2.

#### S4-02 · M08f MDM
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S2-01
- **Fazer:** tablets e smartphones do MDM indicado pela VC.
- **Bloqueio:** qual MDM (P-06).

#### S4-03 · M08g Importador de planilhas
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S2-01
- **Fazer:**
  - upload no app (Impressoras, Rádios, Contagem por Localidade) com template versionado;
  - validação linha a linha (CC existe na T03, serial único, números);
  - gravação dos ICs e relatório de erros na T18.
- **Aceite:** uma planilha com 3 linhas inválidas grava as válidas e devolve as 3 com motivo.

#### S4-04 · Custo, total orçamentário e conferência
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S2-04
- **Fazer:**
  - total por CC (valor/mês) com exportação Excel (CSV com BOM ou XLSX gerado em Python);
  - fluxo de conferência (marcar conferido/divergente, T17, `Status Conferencia` no IC);
  - "Novo IC" (porta do `NewCiModal`) para o admin.
- **Aceite:** o total do CC bate com a soma dos ICs. A conferência registra na T17 e na T11.

### Sprint 5 · Chamados, administração e migração · 07/12 a 11/12 (Wave 3a)

#### S5-01 · M07 Chamados
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S1-02
- **Fazer:**
  - CASE `abrir_ajuste` (catálogo "Ajuste de ativo POG", IC e CC preenchidos) e `abrir_recolhimento` via `ChamadosSuporte`;
  - Cron C06 consulta o status e reflete no IC;
  - aba Chamados no detalhe do IC.
- **Aceite:** chamado aberto no app aparece no Service Desk vinculado ao IC, e o status volta em até 15 min.
- **Bloqueio:** decisão sobre o ServiceNow (P-03).

#### S5-02 · M15 Administração
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S2-01
- **Fazer:** abas:
  - Configurações (T01);
  - Perfis (T02/T04);
  - Rotinas (agenda, ativar, reprocessar);
  - Log e falhas (T12/T13 com reprocessamento);
  - Auditoria (T11 com filtros).
  
  Falha repetida de uma rotina (3×) abre chamado automático.
- **Aceite:** uma falha simulada gera alerta e chamado. O reprocessamento não duplica ICs.

#### S5-03 · Migração do banco legado
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S2-01
- **Fazer:** carga histórica (data de desligamento, termos vigentes, custos) a partir de cópia anonimizada do banco atual, com relatório de reconciliação.
- **Aceite:** reconciliação com divergência abaixo do limite acordado com a VC.

### Sprint 6 · Agente de desligamento · 14/12 a 18/12 (Wave 3b)

**Marco:** primeira entrega completa em homologação em 18/12 (M2).

#### S6-01 · T08 e regras do agente
- **Status:** A fazer · **Esforço:** 4 h · **Depende:** S2-02
- **Fazer:** criar a T08. Parâmetros na T01: prazo de devolução, cadência de cobrança, escalonamento (gestor → RH), canais e fontes de evento (FIM, chamado, planilha).
- **Aceite:** regras documentadas e validadas com o RH da VC.

#### S6-02 · M06 rodada do agente
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S6-01, S3-02, S5-01
- **Fazer:** a cada hora (C05):
  1. detectar desligamentos novos;
  2. identificar os ICs do colaborador;
  3. calcular o valor em risco;
  4. abrir o chamado de recolhimento;
  5. disparar o termo de devolução;
  6. definir o prazo;
  7. cobrar e escalar quando vencer.
  
  Usar `deskmanager.ai.prompt` só para redigir a mensagem de cobrança (opcional, com texto padrão de reserva).
- **Aceite:** reproduz os casos do protótipo (no prazo, parcial, atrasado e escalado, concluído). Rodar de novo não duplica caso, chamado nem termo.

#### S6-03 · Telas de desligamento e recolhimento
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S6-02
- **Fazer:**
  - painel de casos (porta do `OffboardingReconciliation`, com o valor em risco);
  - botão "Executar agente agora";
  - kanban da Operação (agendar coleta → receber → devolver ao estoque), que reclassifica os ICs para "Em Estoque" e encerra o caso.
- **Aceite:** demonstração ponta a ponta em homologação (marco M2).

### Sprint 7 · Homologação e virada · 04/01 a 15/01/2027 (Wave 4, 2 semanas)

**Marco:** go-live em 15/01 (M3).

#### S7-01 · M18 Extrator para o Data Lake
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S1-02
- **Fazer:** extração diária (C09) do CMDB no layout acordado com a VC e teste de paridade com o Power BI atual.
- **Aceite:** totais do dashboard atual iguais com a nova origem.

#### S7-02 · Revisão de segurança
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** todas da 1ª entrega
- **Fazer:**
  - nenhum token ou segredo em resposta de bloco;
  - escopo de CC aplicado no backend em todo CASE;
  - HMAC do ClickSign validado;
  - sem link público (`TokenGet` com `<!DOCTYPE htm>`) exposto;
  - entradas validadas; dados pessoais fora dos logs.
  
  Apoiar o teste de intrusão externo.
- **Aceite:** checklist assinado; nenhum achado crítico ou alto em aberto.

#### S7-03 · UAT
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S7-02
- **Fazer:** roteiro por papel, correção de achados, guia do usuário curto por papel.
- **Aceite:** aceite formal da VC.

#### S7-04 · Carga, paralelo e go-live
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S7-03
- **Fazer:**
  - publicar Maestros (`Publicado: S`) e Embeds em produção;
  - carga inicial em fatias;
  - execução em paralelo com o legado;
  - reconciliação e go-live;
  - runbook de operação e rollback.
- **Aceite:** primeira entrega em produção em 15/01, com o agente ativo. Legado desligado após o aceite.

### Sprint 8 · Onda 2 · FOPAG via API · 18/01 a 27/01

#### S8-01 · M08b FOPAG
- **Status:** A fazer · **Esforço:** 8 h · **Depende:** S2-01, S6-02
- **Fazer:** desligamentos via API a cada 4 h, alimentando o agente.
- **Bloqueio:** API do FOPAG (P-07).

#### S8-02 · Conciliação FOPAG × FIM × CMDB
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S8-01
- **Fazer:** relatório de divergências (desligado no FOPAG e ativo no FIM, colaborador com IC e sem cadastro).

#### S8-03 · Painel de desligamentos com SLA e notificações
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S8-01
- **Fazer:** SLA de devolução, escalonamento visível e notificações ao gestor e ao colaborador (API `Notificacoes`: `CodUsuario` como array, datas `dd-mm-yyyy`, `EnviarEmail: "on"`).

### Sprint 9 · Onda 3 · Power BI nativo · 28/01 a 12/02

#### S9-01 · Extração incremental
- **Status:** A fazer · **Esforço:** 6 h · **Depende:** S7-01
- **Fazer:** M18 passa a extrair de forma incremental, por data da última sincronização.

#### S9-02 · Power BI embutido
- **Status:** A fazer · **Esforço:** 10 h · **Depende:** S9-01
- **Fazer:** no M11 (ou no M04, se o Cockpit não existir), gerar o token de embed (service principal, em Python) e renderizar o relatório no iframe, com RLS por CC igual ao escopo do app.
- **Bloqueio:** capacidade Power BI Embedded (P-08).
- **Aceite:** RLS validada por papel; paridade com o dashboard legado.

### Sprints 10 a 13 · Roteiro V2 (fora da proposta atual; executar só com aprovação)

#### S10 · Leasing, garantias e alertas
- **S10-01:** criar T06 e M09 a partir do `LeasingWarrantyManager`: contratos, fim de ciclo em 30/60/90 dias, buyout, garantias por SLA. (10 h)
- **S10-02:** criar T09, M10 (porta do `AlertsCenter`) e C07. Regras de alerta:
  - garantia vencendo;
  - leasing em fim de ciclo;
  - IC com colaborador desligado;
  - novo colaborador sem termo;
  - linha móvel inativa há mais de 60 dias;
  - licença Anatel de rádio vencendo.
  
  Botão "abrir chamado" em cada alerta. (10 h)

#### S11 · Cockpit executivo e IA
- **S11-01:** M11 Cockpit (porta do `ExecutiveDashboard` e do `ExecutiveCockpit`): orçamento anual, OPEX mensal, distribuição por categoria, filtro global de CC. Agregados com cache diário. (10 h)
- **S11-02:** M12 IA:
  - Cron C08 envia agregados anonimizados (nunca dados pessoais) para `deskmanager.ai.prompt`;
  - grava insights na T10 (tipos do `AiInsight`);
  - copiloto de perguntas sobre o CMDB com escopo do papel;
  - textos de reserva quando a IA não responder (como o `server.ts` do protótipo). (12 h)

#### S12 · Relacionamentos, unidades e Command Center
- **S12-01:** M13: grafo de dependências (porta do `RelationshipMap`, leitura do Mapa de Relacionamento) e cálculo de impacto (blast radius). (10 h)
- **S12-02:** T05 e mapa territorial (porta do `BrazilTerritoryMap` e do `LocationTopologyMap`) com indicadores por unidade. (8 h)
- **S12-03:** Command Center: só com fonte real de telemetria (RMM integrado ao Desk ou Inventário Automático). Sem fonte, não construir. (a dimensionar)

#### S13 · ESG, segurança e conteúdo
- **S13-01:** T14, T15 (com anexo) e M14 a partir do `EsgKpiModule`: lotes, MTR, CADRI, CDF, kg e CO₂, cadeia de custódia, baixa dos ICs para "Descartado / Buyout". (12 h)
- **S13-02:** aba Segurança no M15 com T16 (exportações, mudança de perfil, acesso negado) e upload do relatório de pentest externo. Não simular varredura. (6 h)
- **S13-03:** M16 Conteúdo ITIL (opcional): portar os módulos ITIL como HTML estático. Dividir em 3 a 4 Maestros pelo limite de tamanho. (12 h)

---

## 4. Resumo de esforço e calendário

| Sprint | Período | Tema | Horas | Marco |
|---|---|---|---|---|
| S0 | 03/11 a 09/11 | Fundação e provas | 32 | M1 · PDR 09/11 |
| S1 | 10/11 a 14/11 | Casca, Core, Inventário v1 | 32 | — |
| S2 | 17/11 a 21/11 | Sincronização e primeiras fontes | 28 | Gestor vê o CC |
| S3 | 23/11 a 27/11 | Termos ClickSign | 24 | Termos prontos até 04/12 |
| S4 | 30/11 a 04/12 | Inventário completo e gestor | 28 | — |
| S5 | 07/12 a 11/12 | Chamados, admin, migração | 24 | — |
| S6 | 14/12 a 18/12 | Agente de desligamento | 22 | M2 · homologação 18/12 |
| S7 | 04/01 a 15/01 | Homologação e virada | 30 | M3 · go-live 15/01 |
| S8 | 18/01 a 27/01 | Onda 2 · FOPAG API | 20 | M4 · 27/01 |
| S9 | 28/01 a 12/02 | Onda 3 · Power BI | 16 | M5 · 12/02 |
| S10–S13 | a definir | Roteiro V2 | ~110 | — |

As horas são de execução com agente + revisão. O calendário é limitado pelas dependências externas (seção 5), não pelas horas.

---

## 5. Pendências que bloqueiam tarefas

| ID | Pendência | Bloqueia | Dono | Até |
|---|---|---|---|---|
| P-01 | Endpoint para criar Modelo de IC, Status e atributos via API (senão, feito pelo admin no painel) | S0-03 | Desk Manager | 05/11 |
| P-02 | Limite de taxa e tempo máximo de execução de um Maestro (respondido pela S0-04) | S2-01 | Desk Manager | 06/11 |
| P-03 | Chamado de ajuste só no Service Desk ou também no ServiceNow | S5-01 | VC | 27/11 |
| P-04 | Escrita de relacionamento entre ICs via API | S12-01 | Desk Manager | V2 |
| P-05 | Acesso e contrato das APIs FIM, ADOTI, Laptop/Desktop, C4M, 4mapIT | S2, S4 | VC | 06/11 |
| P-06 | Qual MDM é fonte | S4-02 | VC | 20/11 |
| P-07 | API do FOPAG: disponibilidade e base legal | S8-01 | VC | 15/01 |
| P-08 | Capacidade Power BI Embedded e workspace | S9-02 | VC | 18/12 |
| P-09 | Conta ClickSign sandbox e modelos aprovados pelo jurídico | S0-06, S3 | VC | 06/11 / 20/11 |
| P-10 | O banco centralizado é o CMDB nativo (premissa deste backlog) | todas | Desk Manager | 05/11 |

---

## 6. Armadilhas que já custaram tempo (resumo da skill)

1. **Metadados corrompem o Fluxo.** Salvar metadados ou constantes (`Menu=Maestro`) troca todo `+` do Fluxo por espaço, em silêncio. Reescreva o Fluxo e confira.
2. **Permissões de Table.** `TPerms` reenviado no formato de leitura corrompe a Table, que passa a responder "Este método não pode ser acessado diretamente". Use `CodPerfil` simples.
3. **Tamanho do Fluxo.** Passou de ~130 KB, dá erro 413. Minifique ou divida em mais Maestros.
4. **Bloco PARSE sem `response_model`** devolve `{}`.
5. **Bloco no `config` e não no `tree`** (ou o contrário) nunca executa. Espere 3–5 s entre atualizações seguidas.
6. **Python sem `#python,<nome>!`** devolve todas as variáveis locais, inclusive tokens.
7. **Bloco SMTP com `cc`** dá erro opaco. Envie dois e-mails separados.
8. **Nome de coluna de Table.** Nunca assuma pela ordem de criação; leia o schema (`POST /TablesCMaestro` com `Chave`).
9. **Edições paralelas.** Outras pessoas editam o mesmo ambiente sem bloqueio. Sempre leia o Fluxo atual imediatamente antes de escrever e compare com o último backup. Se mudou, pare e reconcilie.
