# Cloud POG / CMDB V5 no Desk Manager · Inventário-alvo para relatório de release

> **Para que serve.** Lista tudo o que precisa existir dentro do Desk Manager quando o sistema estiver completo. Cada item tem um ID e a wave em que entra. Compare com o ambiente atual, marque o status de cada item e use a seção 13 para montar o relatório de release.
>
> **Bases:**
> - plano em waves v3 (go-live da primeira entrega em 15/01/2027; projeto completo em 12/02/2027);
> - backlog `CMDB-DeskManager_Backlog-Agentes.md` (mesmos IDs: M = Maestro, T = Table, C = Cron, E = Embed);
> - protótipo `vot-cmdb`;
> - skill `maestro-desk-manager`.
>
> Versão 1.0 · 26/10/2026 · IAgentics

---

## 0. Como preencher

**Status de cada item:**

| Marca | Significado |
|---|---|
| ✅ | Existe e passa no teste da coluna "Como verificar" |
| 🟡 | Existe, mas incompleto ou falha em parte do teste (descreva em Observação) |
| ❌ | Não existe |
| ➖ | Não se aplica: fora do escopo contratado ou substituído por outra solução (justifique) |

**Waves:**

| Código | Etapa | Data |
|---|---|---|
| W0 | Fundação e PDR | 09/11/2026 |
| W1 | Fundação e primeiro fluxo | 19/11 |
| W2 | Termos e inventário completo | 04/12 |
| W3 | Fluxos e agente de desligamento | 18/12 |
| W4 | Homologação e virada | 15/01/2027 |
| O2 | Onda 2 · FOPAG via API | 27/01 |
| O3 | Onda 3 · Power BI nativo | 12/02 |
| V2 | Roteiro futuro, fora da proposta atual | — |

**Regra de leitura:** um item de wave X só bloqueia o release de X. Itens V2 entram no relatório como "pendente de roteiro", nunca como falha.

---

## 1. Visão por release

| Release | Marco | O que precisa estar de pé (resumo) | Seções |
|---|---|---|---|
| W0 | M1 · PDR aprovado | Esteira de implantação, Cron de autenticação, Tables de base, modelo de IC criado, provas de casca/identidade, gravação de IC em volume, ClickSign sandbox | 2, 3, 4 |
| W1 | Gestor vê o CC | Casca M00 com Embeds, CMDB Core, Inventário v1, sincronização com FIM e computadores, perfis e escopo por CC | 4–8 |
| W2 | Termos 04/12 | Termos ClickSign por evento com PDF no IC, telefonia, MDM, planilhas, custo por CC, conferência | 4–9 |
| W3 | M2 · tudo em homologação | Chamados de ajuste e recolhimento, administração, migração do legado, agente de desligamento, kanban de recolhimento | 4–10 |
| W4 | M3 · go-live | Extração para o Data Lake, segurança revisada, UAT, produção publicada, legado desligado | 10–12 |
| O2 | M4 | FOPAG via API, conciliação FOPAG × FIM × CMDB, painel de SLA, notificações | 7, 8, 9 |
| O3 | M5 | Extração incremental, Power BI embutido com RLS por CC | 7, 8 |
| V2 | — | Leasing e garantias, alertas, cockpit FinOps, IA, relacionamentos e mapa, ESG, segurança, conteúdo ITIL | 4–9 |

---

## 2. Configuração nativa do Desk Manager

### 2.1 CMDB (Gestão de Ativos)

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| N-01 | Modelo de IC "Computadores & Totem" | W0 | `Modelo de ICs` lista o modelo | | |
| N-02 | Modelo de IC "Telefonia Móvel / MDM" (linha e aparelho) | W0 | idem | | |
| N-03 | Modelo de IC "Rádios" | W0 | idem | | |
| N-04 | Modelo de IC "Impressoras" | W0 | idem | | |
| N-05 | Modelo de IC "Link de Dados" | V2 | idem | | |
| N-06 | Modelo de IC "Telefonia Fixa PABX" | V2 | idem | | |
| N-07 | Modelo de IC "Softwares / Licenças" | V2 | idem | | |
| N-08 | Modelo de IC "Domínios" | V2 | idem | | |
| N-09 | Status de IC: Em Operação, Em Estoque, Em Manutenção, Pendente Devolução, Descartado / Buyout, Em Homologação | W0 | `Status ICs` com os 6 | | |
| N-10 | Atributos comuns: Centro de Custo, Unidade, Regional, Diretoria, Matrícula Alocado, Custo Mensal, Tipo Aquisição | W0 | IC de teste lido com todos preenchidos | | |
| N-11 | Atributos de rastreabilidade: Fonte, ID Origem, Ultima Sincronizacao | W0 | idem | | |
| N-12 | Atributos de conformidade: Status Termo, Termo Ref, Status Conferencia, Ultima Conferencia | W0 | idem | | |
| N-13 | Atributos de garantia: Garantia Provedor, Garantia SLA (data em `DataGarantia`) | W0 | idem | | |
| N-14 | Atributo Contrato Leasing (data fim em `DataVencimento`) | V2 | idem | | |
| N-15 | Atributos de telefonia: Ultima Utilizacao, Plano, IMEI | W2 | idem | | |
| N-16 | Bloqueio de número de série duplicado ativo | W0 | gravar serial repetido é recusado | | |
| N-17 | Restrição de visibilidade de IC por grupo | W1 | operador fora do grupo não vê o IC no painel nativo | | |
| N-18 | Relacionamentos entre ICs (mapa) | V2 | `Dados do Mapa de Relacionamento` retorna dependências | | |

### 2.2 Estrutura organizacional

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| N-20 | Centros de custo cadastrados (origem FIM) | W1 | `Centro de Custo` lista os CCs ativos do FIM | | |
| N-21 | Locais / unidades cadastrados | W1 | `Locais` lista as unidades da VC | | |
| N-22 | Áreas de IC (`Área ICs`) para alocação | W1 | áreas por diretoria/unidade | | |
| N-23 | Solicitantes = colaboradores (gestores de CC no mínimo) | W1 | gestor de teste loga no Portal do Solicitante | | |

### 2.3 Service Desk

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| N-30 | Catálogo/Auto-Categoria "Ajuste de ativo POG" (IC, CC, tipo de ajuste) | W3 | chamado aberto via API com os campos | | |
| N-31 | Catálogo "Recolhimento de ativo POG" (colaborador, ICs, prazo) | W3 | idem | | |
| N-32 | Catálogo "Falha de rotina POG" (aberto pelo admin quando uma rotina falha) | W3 | falha simulada gera chamado | | |
| N-33 | Grupo solucionador "Ativos POG" | W3 | chamados caem no grupo | | |
| N-34 | Grupo "Logística / Coleta" para recolhimento | W3 | idem | | |
| N-35 | SLA dos três catálogos | W3 | SLA aparece no chamado | | |
| N-36 | Aprovação do ajuste pelo fluxo nativo (se exigido pela VC) | W3 | "Chamados que devo aprovar" no portal | | |
| N-37 | Ponte nativa com ServiceNow (só se a VC exigir, P-03) | W3 | chamado espelhado no ServiceNow | | |

### 2.4 Perfis e acesso nativos

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| N-40 | Perfis/grupos de operador para Administrador POG, Operação, Auditoria, Diretoria, Técnico | W1 | `/Operadores` e Grupos | | |
| N-41 | Gestores de CC como solicitantes com acesso ao Portal | W1 | gestor vê o Embed E02 | | |
| N-42 | Chaves de API separadas por integração (menor privilégio) | W4 | uma chave por fonte, documentada | | |

---

## 3. Fundação Maestro (esteira e infraestrutura)

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| F-01 | Cron C01 de autenticação ativo (ou reaproveitado do ambiente) | W0 | `{{CRON_*.access_token}}` resolve em um bloco de teste | | |
| F-02 | Repositório com `fluxos/`, `html/`, `python/`, `backups/`, `schema-map.json` | W0 | repositório acessível ao time | | |
| F-03 | Script de publicação com backup, hash e contagem de `+` | W0 | publicação de teste gera backup e verificação OK | | |
| F-04 | Minificação e trava de tamanho (110 KB por Fluxo) | W0 | o script recusa Fluxo acima do limite | | |
| F-05 | `schema-map.json` com chave de cada Maestro, Table, Cron, Embed e o `Campo26+` de cada coluna | W1 | confere com o ambiente | | |
| F-06 | Constantes globais por Maestro: `CST_PREFIXO`, `CST_MAESTRO_URL_*`, IDs de catálogo | W1 | nenhuma URL de Table em constante | | |
| F-07 | Padrão Python `#python,resultado!` + `logica(memoria)` em 100% dos blocos Python | W4 | varredura nos Fluxos exportados | | |
| F-08 | Bloco de resposta como último do `tree` em todos os CASEs | W4 | varredura + teste por ação | | |
| F-09 | Ambientes separados: homologação e produção, com chaves e Embeds próprios | W4 | `schema-map.json` por ambiente | | |
| F-10 | Maestros de produção `Publicado: S` | W4 | `/Maestro/lista` | | |

---

## 4. Tables

Todas com `TPerms` no formato simples, respondendo em `/lista`. A coluna "Colunas mínimas" serve como checklist do schema.

| ID | Table | Colunas mínimas | Anexo | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|---|---|
| T01 | POG_Config | chave, valor, módulo, descrição | N | W0 | parâmetros do agente, termos, rotinas e precedência presentes | | |
| T02 | POG_Perfis | perfil_cod, grupo_cod, papel_app, escopo, ativo | N | W0 | os 6 papéis mapeados | | |
| T03 | POG_Colaboradores | matrícula, nome, email, cargo, CC, unidade, regional, diretoria, gestor_matrícula, status_fopag, data_desligamento, fonte, data_sync | N | W1 | contagem = FIM ativo ± tolerância | | |
| T04 | POG_Gestor_CC | matrícula_gestor, usuario_cod/operador_cod, CC | N | W1 | todo CC ativo tem gestor | | |
| T05 | POG_Unidades | código, nome, tipo, cidade, UF, regional, coord_x, coord_y, provedor_link, banda, tipo_link, redundância | N | V2 | unidades = Locais | | |
| T06 | POG_Leasing | contrato, locadora, início, fim, prazo_meses, mensalidade, buyout, status | N | V2 | contratos vinculados a ICs | | |
| T07 | POG_Termos | IC, matrícula, tipo, envelope_clicksign, status, enviado_em, assinado_em, lembretes, expira_em | **S** | W2 | termo assinado tem PDF anexo | | |
| T08 | POG_Casos_Desligamento | matrícula, data_deslig, origem_evento, ICs, chamado_recolhimento, termo, prazo, status, escalado, valor_risco | N | W3 | casos seed reproduzidos | | |
| T09 | POG_Alertas | tipo, severidade, título, descrição, ref_tipo, ref_id, criado_em, status, responsável, chamado | N | V2 | alertas gerados pelo C07 | | |
| T10 | POG_Insights_IA | tipo, urgência, título, impacto, descrição, recomendação, categoria, gerado_em, status | N | V2 | insights gerados pelo C08 | | |
| T11 | POG_Auditoria | quando, operador, papel, ação, entidade, entidade_id, antes, depois, origem | N | W0 | toda escrita do app gera linha | | |
| T12 | POG_Sync_Execucoes | fonte, início, fim, lidos, gravados, rejeitados, cursor, status, erro | N | W0 | uma linha por execução de rotina | | |
| T13 | POG_Sync_Rejeitados | fonte, id_origem, motivo, resumo, reprocessado | N | W1 | rejeitado aparece com motivo | | |
| T14 | POG_ESG_Lotes | lote, unidade, material, itens, kg, valor_recuperado, co2_kg, status_cadeia, última_auditoria | N | V2 | — | | |
| T15 | POG_ESG_Documentos | lote, tipo (MTR/CADRI/CDF), número, emissor, data, validade, status | **S** | V2 | documento com arquivo | | |
| T16 | POG_Seguranca_Eventos | quando, tipo, severidade, operador, detalhe, status | N | V2 | export e troca de perfil registrados | | |
| T17 | POG_Conferencias | CC, gestor, data, IC, resultado, observação, chamado | N | W2 | conferência gera linhas | | |
| T18 | POG_Importacoes | tipo_planilha, linhas, ok, erros, operador, data, relatório | **S** | W2 | importação guarda arquivo e relatório | | |

---

## 5. Maestros e ações (CASEs)

Cada Maestro de tela: abrir pelo Embed renderiza a tela; cada `acao` abaixo responde `{"ok":"S"}` em teste via webhook.

| ID | Maestro | Ações obrigatórias | Wave | Status | Observação |
|---|---|---|---|---|---|
| M00 | POG_Master (casca) | render por papel, `menu`, `busca_global`, tela "sem acesso", iframe dos módulos | W1 | | |
| M02 | POG_CMDB_Core | `listar_ics` (filtros + escopo), `detalhe_ic`, `salvar_atributos`, `historico_ic`, `relacoes_ic` | W1 | | |
| M03 | POG_Inventario | render, `novo_ic`, `exportar` | W1 / W2 (`novo_ic`) | | |
| M04 | POG_Colaboradores_Custo | render, `meus_ccs`, `ativos_cc`, `custo_colaborador`, `total_cc`, `exportar_excel`, `conferir`, `registrar_divergencia` | W1 / W2 | | |
| M05 | POG_Termos | render, `enviar_termo`, `reenviar`, `cancelar`, `expirar`, `webhook_clicksign` (HMAC), `baixar_pdf` | W2 | | |
| M06 | POG_Agente_Desligamento | render, `executar_agora`, `rodada_agente`, `cobrar`, `escalar`, `avancar_recolhimento`, `encerrar_caso` | W3 | | |
| M07 | POG_Chamados | `abrir_ajuste`, `abrir_recolhimento`, `abrir_falha_rotina`, `consultar_status`, `listar_chamados_ic` | W3 | | |
| M08a | POG_Sync_FIM | `sincronizar` (colaboradores, CC, gestor), `reprocessar` | W1 | | |
| M08b | POG_Sync_FOPAG | `sincronizar` (desligamentos), `reprocessar`, `conciliar` | O2 (W3: entrada por planilha/chamado) | | |
| M08c | POG_Sync_Computadores (ADOTI + API Laptop/Desktop) | `sincronizar`, `reprocessar` | W1 | | |
| M08d | POG_Sync_C4M | `sincronizar`, `reprocessar` | W2 | | |
| M08e | POG_Sync_4mapIT | `sincronizar` (aparelhos e termos vigentes), `reprocessar` | W2 | | |
| M08f | POG_Sync_MDM | `sincronizar`, `reprocessar` | W2 | | |
| M08g | POG_Importador_Planilhas | render upload, `validar`, `importar`, `baixar_template` (Impressoras, Rádios, Localidade) | W2 | | |
| M09 | POG_Leasing_Garantias | render, `listar_contratos`, `fim_de_ciclo`, `decidir_buyout`, `renovar_garantia` | V2 | | |
| M10 | POG_Alertas | render, `gerar_alertas`, `tratar`, `abrir_chamado` | V2 | | |
| M11 | POG_Cockpit | render, `agregados` (orçamento, OPEX, categorias, CC), `powerbi_token` | O3 (token) / V2 (cockpit) | | |
| M12 | POG_IA | render, `gerar_insights`, `perguntar` (copiloto com escopo), textos de reserva | V2 | | |
| M13 | POG_Mapa_Relacoes | render, `grafo_ic`, `impacto`, `unidades`, `mapa` | V2 | | |
| M14 | POG_ESG | render, `lotes`, `documentos`, `baixar_ics` | V2 | | |
| M15 | POG_Admin | render, `config`, `perfis`, `rotinas` (agenda, ativar, reprocessar), `log_falhas`, `auditoria`, `seguranca` (V2) | W3 | | |
| M16 | POG_Conteudo_ITIL (3–4 Maestros) | render estático | V2 (opcional) | | |
| M18 | POG_Extrator_DL | `extrair` (completo), `extrair_incremental` | W4 / O3 | | |

**Verificações transversais (marcar uma vez para todos os Maestros):**

| ID | Verificação | Wave | Status |
|---|---|---|---|
| MX-01 | Nenhum Fluxo acima de 110 KB | W4 | |
| MX-02 | Escopo de CC aplicado no backend em toda ação que lê ou grava IC | W1 | |
| MX-03 | Toda ação de escrita grava na T11 | W1 | |
| MX-04 | Nenhuma resposta contém token, chave ou URL com token | W4 | |
| MX-05 | Nenhum Maestro do projeto exposto por URL pública (`TokenGet` com `<!DOCTYPE htm>`) | W4 | |

---

## 6. Crons e Embeds

| ID | Item | Frequência / local | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|---|
| C01 | Autenticação | validade do token | W0 | token renovado sem falha por 7 dias | | |
| C02a | Sync FIM | a cada 4 h | W1 | linhas na T12 no horário | | |
| C02b | Sync Computadores | diário 02:00 | W1 | idem | | |
| C02c | Sync C4M | diário | W2 | idem | | |
| C02d | Sync 4mapIT | diário | W2 | idem | | |
| C02e | Sync MDM | diário | W2 | idem | | |
| C02f | Sync FOPAG | a cada 4 h | O2 | idem | | |
| C05 | Rodada do agente de desligamento | a cada 1 h | W3 | caso novo processado em até 1 h | | |
| C06 | Status de chamados | a cada 15 min | W3 | status refletido no IC em até 15 min | | |
| C07 | Geração de alertas | diário 06:00 | V2 | — | | |
| C08 | Insights IA | semanal | V2 | — | | |
| C09 | Extração Data Lake | diário 03:00 | W4 | arquivo do dia no Data Lake | | |
| E01 | Embed "Cloud POG" | Portal do Operador | W1 | aparece para admin, operação, auditoria, diretoria | | |
| E02 | Embed "Meus ativos do CC" | Portal do Solicitante | W1 | aparece para o gestor de CC | | |

---

## 7. Integrações externas

| ID | Integração | Direção | Mecanismo | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|---|---|
| I-01 | FIM (colaboradores, CC, gestor) | entrada | API → M08a | W1 | gestor vê só os CCs do FIM | | |
| I-02 | ADOTI | entrada | API → M08c | W1 | amostra de 100 ICs sem divergência | | |
| I-03 | API Gestão de Laptop/Desktop | entrada | API → M08c | W1 | idem | | |
| I-04 | C4M (linhas, última utilização) | entrada | API → M08d | W2 | linha sem uso há mais de 60 dias marcada | | |
| I-05 | 4mapIT (aparelhos e termos) | entrada | API → M08e | W2 | termo de telefonia referenciado no IC | | |
| I-06 | MDM (qual, P-06) | entrada | API → M08f | W2 | tablets e smartphones no CMDB | | |
| I-07 | Planilhas Impressoras, Rádios, Localidade | entrada | upload → M08g | W2 | linhas inválidas devolvidas com motivo | | |
| I-08 | ClickSign | saída e entrada | API + webhook com HMAC | W2 | assinatura vira PDF no IC em até 2 min | | |
| I-09 | Banco legado (carga histórica) | entrada única | script de migração | W3 | reconciliação dentro do limite acordado | | |
| I-10 | FOPAG | entrada | planilha/chamado (W3) → API (O2) | W3 / O2 | desligamento de teste percorre o ciclo sem intervenção | | |
| I-11 | Data Lake VC | saída | M18 + C09 | W4 | paridade do Power BI atual | | |
| I-12 | Power BI Embedded | saída | token de embed (service principal) | O3 | RLS por CC validada | | |
| I-13 | IA do Desk (`integrations.desk.ms/v1/deskmanager.ai.prompt`) | interna | M06 (mensagens), M12 | W3 (opcional) / V2 | sem dados pessoais no prompt | | |
| I-14 | Notificações Desk (`PUT /Notificacoes`) | saída | e-mail ao gestor e ao colaborador | O2 | e-mail recebido | | |
| I-15 | Telemetria (RMM / Inventário Automático) | entrada | a definir | V2 | só com fonte real | | |
| I-16 | ServiceNow (ponte nativa) | saída | integração nativa Desk | W3, se exigido | — | | |

---

## 8. Telas por perfil

### 8.1 Gestor de CC (E02)

| ID | Tela / função | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| UI-G01 | Meus centros de custo (cards por CC: ativos, custo/mês, pendências) | W1 | só os CCs do FIM | | |
| UI-G02 | Ativos do CC: lista, filtros por categoria/status, busca | W1 | abre em menos de 3 s com 500 ICs | | |
| UI-G03 | Detalhe do IC em gaveta: Dados, Vínculo, Custo e contrato, Termos, Chamados, Histórico | W1 / W2 / W3 (abas) | todas as abas carregam | | |
| UI-G04 | Custo por colaborador | W2 | soma bate com ICs | | |
| UI-G05 | Total orçamentário do CC + exportar Excel | W2 | arquivo baixa dentro do iframe | | |
| UI-G06 | Conferência (marcar conferido/divergente, confirmar) | W2 | gera linhas na T17 | | |
| UI-G07 | Abrir chamado de ajuste a partir do IC | W3 | chamado no Service Desk vinculado ao IC | | |
| UI-G08 | Termos do CC (status e PDF) | W2 | PDF abre | | |
| UI-G09 | Desligamentos e devoluções pendentes do CC | O2 | casos do CC com prazo | | |

### 8.2 Administrador POG (E01)

| ID | Tela / função | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| UI-A01 | Painel (indicadores de inventário, termos, casos, rotinas) | W3 | números batem com Tables e CMDB | | |
| UI-A02 | Inventário completo + Novo IC | W1 / W2 | IC criado aparece no CMDB nativo | | |
| UI-A03 | Gestão por categoria (Computadores, Telefonia, Impressoras e Rádios) | W2 | filtros por categoria | | |
| UI-A04 | Importação de planilhas com histórico | W2 | T18 preenchida | | |
| UI-A05 | Termos: reenviar, cancelar, expirar, ver PDF, lembretes | W2 | ciclo sem sair do app | | |
| UI-A06 | Desligamentos: painel de casos, valor em risco, "Executar agente agora" | W3 | casos seed reproduzidos | | |
| UI-A07 | Chamados POG | W3 | lista de chamados POG | | |
| UI-A08 | Configurações: parâmetros, modelos de termo, precedência entre fontes | W3 | alteração grava na T01 e na T11 | | |
| UI-A09 | Perfis e acessos (T02/T04) | W3 | mudança reflete no menu | | |
| UI-A10 | Rotinas: agenda, ativar, reprocessar | W3 | reprocessar não duplica | | |
| UI-A11 | Log e falhas (T12/T13) com reprocessamento | W3 | falha simulada aparece | | |
| UI-A12 | Auditoria (T11) com filtros | W3 | ações recentes listadas | | |

### 8.3 Operação

| ID | Tela / função | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| UI-O01 | Kanban de recolhimento (agendar coleta → receber → devolver ao estoque) | W3 | ICs voltam a "Em Estoque" e o caso encerra | | |
| UI-O02 | Chamados de recolhimento | W3 | — | | |
| UI-O03 | Inventário (leitura) | W1 | — | | |

### 8.4 Auditoria

| ID | Tela / função | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| UI-U01 | Trilha de auditoria (leitura, exportar) | W3 | — | | |
| UI-U02 | Termos e desligamentos (leitura) | W3 | — | | |
| UI-U03 | Conciliação FOPAG × FIM × CMDB | O2 | divergências listadas | | |

### 8.5 Diretoria / C-level

| ID | Tela / função | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| UI-D01 | Dashboard Power BI (link) | W4 | abre o dashboard atual | | |
| UI-D02 | Dashboard Power BI embutido, sem segundo login, RLS por CC | O3 | — | | |
| UI-D03 | Cockpit executivo FinOps (orçamento anual, OPEX, categorias, filtro de CC) | V2 | — | | |
| UI-D04 | Insights IA e copiloto | V2 | — | | |

### 8.6 Módulos V2 (todos os perfis, conforme T02)

| ID | Tela / função | Wave | Status | Observação |
|---|---|---|---|---|
| UI-V01 | Leasing: contratos, fim de ciclo 30/60/90 dias, buyout | V2 | | |
| UI-V02 | Garantias: SLA, vencimento, renovação | V2 | | |
| UI-V03 | Central de alertas | V2 | | |
| UI-V04 | Grafo de relacionamentos e impacto (blast radius) | V2 | | |
| UI-V05 | Mapa territorial / unidades | V2 | | |
| UI-V06 | Command Center (só com telemetria real) | V2 | | |
| UI-V07 | ESG: lotes, MTR, CADRI, CDF, CO₂ | V2 | | |
| UI-V08 | Segurança: eventos e relatório de pentest anexado | V2 | | |
| UI-V09 | Conteúdo ITIL 4 institucional | V2 (opcional) | | |

---

## 9. Regras de negócio e automações

| ID | Regra | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| R-01 | Todo IC tem Fonte, ID Origem e Ultima Sincronizacao | W1 | consulta amostral | | |
| R-02 | Precedência entre fontes: ADOTI × API Laptop/Desktop; 4mapIT × C4M | W1 / W2 | conflito resolvido pela T01 | | |
| R-03 | Sincronização idempotente: rodar duas vezes não duplica | W1 | teste repetido | | |
| R-04 | CC vem do FIM; planilhas de CC e orçamento desativadas | W2 | planilhas fora de uso | | |
| R-05 | Custo mensal, contrato e orçamento como atributos do IC | W2 | total do CC = soma dos ICs | | |
| R-06 | Termo disparado por evento: alocação, troca de responsável, devolução | W2 | envelope criado no evento | | |
| R-07 | Impressora não exige termo; celular usa o termo do 4mapIT | W2 | nenhum envelope para impressora | | |
| R-08 | Termo pendente há mais de N dias destacado e lembrado | W2 | lembrete enviado | | |
| R-09 | Conferência registra resultado e pode abrir chamado de ajuste | W2 / W3 | — | | |
| R-10 | Desligamento → identifica ICs → valor em risco → chamado de recolhimento → termo de devolução → prazo | W3 | caso completo sem intervenção | | |
| R-11 | Cobrança e escalonamento (gestor → RH) ao vencer o prazo | W3 | caso atrasado escalado | | |
| R-12 | Recolhimento concluído devolve ICs para "Em Estoque" e encerra o caso | W3 | — | | |
| R-13 | Falha de rotina 3× seguidas abre chamado "Falha de rotina POG" | W3 | — | | |
| R-14 | Agente idempotente: nova rodada não duplica caso, chamado nem termo | W3 | — | | |
| R-15 | Revogação de acessos do desligado (desligada por padrão, depende de P-08 do alinhamento) | V2 | — | | |
| R-16 | Alertas: garantia, leasing, IC com desligado, novo colaborador sem termo, linha inativa, licença Anatel | V2 | — | | |
| R-17 | Insights IA só com dados agregados e anonimizados | V2 | prompt auditado | | |

---

## 10. Segurança, LGPD e auditoria

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| S-01 | Identidade só pelo Space (sem login próprio) | W1 | sem tela de login no app | | |
| S-02 | Escopo por perfil e CC aplicado no backend | W1 | payload forjado não retorna dados de outro CC | | |
| S-03 | Trilha de auditoria de acessos e alterações (T11) | W1 | — | | |
| S-04 | Segredos fora dos Fluxos de tela e fora de arquivos versionados | W4 | varredura no repositório | | |
| S-05 | HMAC do ClickSign validado | W2 | evento falso rejeitado | | |
| S-06 | Dados pessoais mascarados em logs (T12/T13) | W4 | amostra sem CPF/email completos | | |
| S-07 | Upload de planilhas validado (tipo, tamanho, conteúdo) | W2 | arquivo malicioso recusado | | |
| S-08 | Nenhum link público ou porta exposta (política de 15/11) | W4 | revisão Infra | | |
| S-09 | Teste de intrusão externo sem achado crítico ou alto em aberto | W4 | relatório anexado | | |
| S-10 | Retenção e descarte definidos com a VC (T11, T12, T13, T07) | W4 | documento aprovado | | |
| S-11 | Registro das operações de tratamento (LGPD) apoiado | W4 | entregue ao encarregado | | |

---

## 11. Operação e documentação

| ID | Item | Wave | Como verificar | Status | Observação |
|---|---|---|---|---|---|
| D-01 | `docs/PDR.md` com decisões e limites medidos | W0 | aprovado | | |
| D-02 | `docs/RBAC.md` (papel × módulo × ação) | W1 | — | | |
| D-03 | Templates de planilha versionados | W2 | — | | |
| D-04 | Runbook de operação (rotinas, reprocesso, falhas) | W4 | — | | |
| D-05 | Plano de corte e rollback | W4 | — | | |
| D-06 | Guia do usuário por papel | W4 | — | | |
| D-07 | Backups de Fluxo por publicação | W0+ | pasta `backups/` atualizada | | |
| D-08 | Legado desativado: middleware, banco e Portal Adm (backup somente leitura guardado) | W4 | aceite da VC | | |

---

## 12. Critérios de aceite por marco

| Marco | Data | Critérios | Status |
|---|---|---|---|
| M1 · PDR | 09/11 | F-01 a F-04, T01/T02/T11/T12, N-01 a N-13, provas de casca, identidade, volume e ClickSign, D-01 | |
| W1 | 19/11 | M00, M02, M03, M04 v1, M08a, M08c, E01, E02, UI-G01 a G03, S-01 a S-03 | |
| W2 | 04/12 | M05 + T07 + I-08, M08d a g, UI-G04 a G06, UI-A03 a A05, R-04 a R-08 | |
| M2 · homologação | 18/12 | M06, M07, M15, T08, I-09, UI-A06 a A12, UI-O01, R-10 a R-14 | |
| M3 · go-live | 15/01 | M18 + C09, S-04 a S-11, D-04 a D-08, F-09, F-10, MX-01 a MX-05 | |
| M4 · Onda 2 | 27/01 | M08b + C02f, I-10 (API), I-14, UI-G09, UI-U03 | |
| M5 · Onda 3 | 12/02 | M18 incremental, I-12, UI-D02 | |

---

## 13. Modelo de relatório de release

```markdown
# Relatório de release · Cloud POG no Desk Manager · <data>

Ambiente avaliado: <homologação | produção> · Avaliado por: <nome> · Base: Inventário-alvo v1.0

## Resumo
| Release | Itens | ✅ | 🟡 | ❌ | ➖ | % pronto |
|---|---|---|---|---|---|---|
| W0 | | | | | | |
| W1 | | | | | | |
| W2 | | | | | | |
| W3 | | | | | | |
| W4 | | | | | | |
| O2 | | | | | | |
| O3 | | | | | | |
| V2 | | | | | | (não bloqueia) |

% pronto = ✅ ÷ (itens − ➖)

## Bloqueios do próximo marco
| ID | Item | Status | Causa | Dono | Previsão |
|---|---|---|---|---|---|

## Itens existentes fora do inventário-alvo
(Maestros, Tables ou Crons encontrados no ambiente que não constam aqui: avaliar se entram, se são do NEXO/comprAI ou se devem ser removidos)

## Riscos e decisões pendentes
(P-01 a P-10 do backlog: situação atual)

## Recomendação
<liberar | liberar com ressalvas | não liberar> o marco <X>, porque <motivo>.
```
