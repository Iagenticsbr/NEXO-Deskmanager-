# Relatório de Desenvolvimento — NEXO

Posição em **26/10/2026**. Ambientes: **iagentics** (produção) e **iagenticshmg** (homologação), ambos no Desk Manager.
Fontes: release notes, relatórios de teste, `memory.md`/`MEMORY.md` de cada projeto e o backup de 15/10 (`backups_desk/…/manifest.json`). Cada item indica o status:
✅ Concluído · 🟡 Parcial / com ressalva · ⏳ Pendente · ⛔ Bloqueado

---

## 1. Resumo executivo

| Frente | Status | Destaque |
|---|---|---|
| NEXO Compras — roadmap IAG (4 ondas) | ✅ 32/32 no ar | IAG-33 aguarda confirmação de produto; IAG-180 sem teste de e-mail real |
| NEXO Compras — evoluções R1–R33 / S1–S2 | ✅ | Sala de Comando, MIA agente, casca v4, auditoria de acessos, Nexo Manager, Suporte/Auto Fix, busca de fornecedores refeita |
| Configuração de Alçada (Table 5) | ⛔ risco alto | 3 Maestros leem a config vazia; correção proposta, não aplicada |
| Testes de carga e regressão | ✅ | Até 300 usuários simultâneos, 0% de erro HTTP no hmg; limite real = ~100 linhas por RC |
| Nexo Manager (migração entre ambientes) | 🟡 | No ar; migração real em destino real nunca testada |
| Nexo Spend NF (notas fiscais) | 🟡 | No ar em produção; leitura de PDF em camadas (19/10) não publicada; SEFAZ sem certificado real |
| DeskMail (e-mail em massa) | ✅ prod + HMG | Testado ao vivo 14/14 nos dois ambientes; falta SMTP real; aba no Space só no HMG |
| Modelagem de banco (MongoDB) | ✅ documento | `BD Azure.md` — 26 collections, relacionamentos, índices, mapeamento Table → collection |

---

## 2. Linha do tempo

| Data | Marco |
|---|---|
| 06/08 | Pipeline RC → OC testado ponta a ponta (base do produto) |
| 18/09 | Reunião com o Rodrigo define as 32 tarefas IAG da próxima fase |
| 28/09–02/10 | **Onda 1** (cotação com fornecedor) 9/9; INCIDENTE-000003 (Table 3 → migrada para a 26) |
| 30/09 | Corrigido o bug crítico "N itens por pacote" nos 5 Maestros |
| 02/10 | INCIDENTE-000004 (Tables 5 e 28 bloqueadas); Onda 2 em 4/9 |
| 07/10 | **Ondas 2, 3 e 4 fechadas**; regressão 41/41 (UI) e 37/37 (E2E) |
| 08/10 | Roadmap **32/32 no ar**; R5–R12: Sala de Comando, comandos `/`, MIA agente, casca v4, form RC v2 |
| 09/10 | R13–R15 auditoria de acessos e perfis; R16–R18 busca de fornecedores refeita |
| 12–14/10 | Mapa de configurações (achado crítico da Alçada); plano de compra automática; R19 planilhas de carga; R20 Migrador |
| 15/10 | Migrador vira **Nexo Manager**; Agente de Gestão por ambiente; backup dos 2 ambientes; **Nexo Spend NF no ar** |
| 16/10 | **Suporte/Tickets + Auto Fix** nos 2 ambientes; Pesquisa de Satisfação; Nexo Spend NF ganha aba no Space e certificado A1 |
| 17–18/10 | Testes de carga (leitura, E2E v1 e v2) |
| 19–20/10 | R30 investigação da IA (rede e invenção de CNPJ); R31–R33 dossiê da RFQ e aba Fornecedores reestruturados; Nexo Spend NF leitura em camadas (local) |
| 24/10 | **DeskMail no ar** em produção |
| 26/10 | DeskMail replicado no **HMG** com **aba no Space**; modelagem MongoDB documentada |
| 11/11 | Prazo da validação ponta a ponta com o Rodrigo |

---

## 3. NEXO Compras — por módulo

Objetos de produção (backup 15/10): 18 Maestros, 38 Tables, 1.244 registros.

### 3.1 Requisição (RC) — ✅
- **Maestros:** 8238 (casca, formulário, MIA), 8286 (template do formulário), 8657 (validação por IA) e 8653 (catálogo).
- **Tables:** 1 (RC_Compras), 20 (Rascunhos) e 18 (Config_Validacao).
- **Entregue:** abertura com chips, MIA preenchendo a RC, "Minhas requisições", edição de RC pendente (IAG-40), rascunho (IAG-33), formulário v2 (R10) e criação automática do solicitante no hmg (R23).
- **Ressalva:** a IAG-33 está implementada, mas aguarda confirmação do Rodrigo.

### 3.2 Alçada — ⛔ risco alto
- **Maestros:** 8162 (robô de alçada/SLA) e 8276 (tela de configuração).
- **Table:** 5 (Alcada_Config, Chave 70).
- **Entregue:** títulos das mensagens (IAG-39), botão Atualizar (IAG-179) e alçada agrupada por RC (IAG-35).
- **Problema:** desde o INCIDENTE-000004, a listagem da Table 5 volta vazia. Por isso 8276, 8162 e 8784 enxergam tudo desligado: a tela não salva, o robô não auto-aprova e SLA, Slack e Teams não disparam. Além disso, as colunas estão trocadas: o robô lê C1/C2/C3 e a tela grava C42/C43/C44. Só o 8238 funciona, porque lê pela Chave 70.
- **Correção:** já descrita em `mapa_configuracoes_nexo.md`, **não aplicada** (aguarda OK do Ronaldo).

### 3.3 Cotação (RFQ) — ✅
- **Maestros:** 8195 (Central de Cotações), 8495 (operações: mapa, seleção, OC, FUP) e 8557 (negociação automática por IA).
- **Tables:** 26, 25, 27, 6, 7, 9, 10 e 8.
- **Entregue:**
  - snapshot da configuração por RFQ (IAG-42) e setup customizável (IAG-172);
  - stepper RC→OC (IAG-171) e cards e gestão das cotações (IAG-43/44/173);
  - mapa item × fornecedor com IA (IAG-174) e % de desconto (IAG-178);
  - seleção por linha com divisão 60/40 (IAG-175), alçada de valor (IAG-176) e e-mail para vencedor e perdedor (IAG-177);
  - templates criados pela MIA (IAG-41).
- **R31–R33 (19–20/10):** o resumo de RC/RFQ subiu para o cabeçalho do dossiê. A aba Fornecedores foi refeita: caixa de convites fixa, busca em Cadastro | IA | Novo, "Adicionar todos" e convite em lote.

### 3.4 Portal do Fornecedor — ✅ (com ressalva)
- **Maestro:** 8474.
- **Entregue:** portal em planilha (uma linha por item), envio parcial e colar do Excel (IAG-46).
- **Ressalva:** a resposta por e-mail, que cai na Timeline (IAG-180), foi validada só por simulação.
- **Corrigido em 15/10 (R25):** o convite disparava SMTP 553 quando o fornecedor era recusado.

### 3.5 Ordem de Compra — ✅ fluxo · ⏳ ERP
- **Maestro:** 8495 (`EmpacotarOC`/`EnviarERP`).
- **Table:** 11.
- **Entregue:** uma OC por fornecedor vencedor.
- **Pendente:** sem endpoint de ERP configurado, a OC fica em "Aguardando integração ERP". A integração real depende do cliente.

### 3.6 Catálogo e Master Data — 🟡
- **Maestros:** 8653 e 8684 (conector ERP).
- **Tables:** 17 (505 itens), 2, 22 e 23.
- **Entregue:** importação CSV/XLSX e autocomplete na RC.
- **Pendente:** a R19 achou dados sujos (categorias em código, conta contábil vazia, 1.009 fornecedores sem descrição). As planilhas corrigidas (505 itens, 1.018 fornecedores, 28 centros de custo) foram geradas, mas **não subidas**.

### 3.7 Central de Compradores — ✅
- **Maestro:** 8784, o maior (77 blocos).
- **Tables:** 21 (auditoria e eventos), 28 e 42.
- **Entregue:**
  - comprador ↔ categoria/time (IAG-38) e visibilidade por categoria (IAG-37);
  - aprovador indicado obrigatório (IAG-31) e Minhas Aprovações (IAG-34);
  - escalonamento (IAG-36), ausência com delegação (IAG-182) e superaprovador para destravar RCs (IAG-183);
  - centro de custo hierárquico (IAG-30).
- **Ressalva:** a Table 28 está bloqueada para escrita. A configuração passou a ser gravada como eventos na Table 21.

### 3.8 Torre de Controle e Spend — ✅ (com ressalva)
- **Maestros:** 8197 e 8704.
- **Entregue (R7):** Sala de Comando só de leitura, exclusiva do master, com históricos de RFQ, RC e Spend e exportação CSV.
- **Risco:** o embed 000013 pode abrir em branco no Painel. A causa é a mesma já corrigida no Migrador.

### 3.9 MIA — ✅
- **Onde está:** 8238 (chat em todas as telas) e 8784 (agente).
- **Entregue:** comandos `/rc /rfq /nova /spend /mia /lembrete /aprovar /ajuda`, pré-preenchimento de RC sem gravar nada, datas BR (IAG-32) e fallback quando a IA não responde.
- **Limitação:** a IA do Desk devolve vazio em vários prompts. Por isso o ranking de fornecedores por IA foi abandonado.
- **R30 (19/10):** investigação de se a IA acessa a internet e se inventa CNPJ. Conclusão: os CNPJs passam a ser validados (DV + BrasilAPI).

### 3.10 Perfis e acessos — ✅
- **Onde está:** Table 42 + eventos `PERFIL:*` na Table 21.
- **Entregue:** perfis master, comprador, gestor e superaprovador; guard HMAC em 32 das 34 ações do 8784; master por perfil corrigido (R13–R15).

### 3.11 Nexo Manager — 🟡
- **Maestro:** 8923.
- **Table:** 43.
- **Entregue:** clonagem da estrutura de um ambiente para outro (Tables sem registros, Maestros, Crons, Embeds). A origem é só lida e o destino nunca é apagado. Abas: Ambientes, Testes com fluxograma ("Onde quebrou"), Uso/CS, Bugs e riscos, Migrar, Tickets e Satisfação.
- **Pendente:** migração real em destino real nunca testada (só mocks e teste ao vivo só de leitura).

### 3.12 Agente de Gestão — ✅
- **Maestros:** 8936 (iagentics) e 8571 (hmg), versão 1.3.
- **Como funciona:** só leitura e só atende pedidos assinados (HMAC). Ações: info, grafo, saúde, diagnóstico, uso, riscos e satisfação.

### 3.13 Suporte e Auto Fix — ✅ fases 1–3 · ⏳ fase 4
- **Objetos:** Maestro 9038, Table 56 e Agente de Correção (9052 no iagentics, 8585 no hmg).
- **Como funciona:** botão Suporte na casca; os tickets são chamados nativos do Desk; um agente de diagnóstico investiga; o Auto Fix funciona assim: a IA propõe, a correção vai para o hmg, o operador aprova com "APLICAR", ela é publicada e pode ser desfeita.
- **Teste E2E no hmg:** bug real → ticket → diagnóstico em 15 s → aplicar → desfazer exato.
- **Pendente:** relatório mensal e monitoramento depois da correção.

### 3.14 Pesquisa de Satisfação — ✅
- **Entregue (R28, 16/10):** ação na Central de Compradores, popup na casca e aba Satisfação no Manager.

---

## 4. Backlog IAG (32 tarefas)

| Onda | Tarefas | Status |
|---|---|---|
| 1 — Cotação com fornecedor | IAG-39, 180, 29, 179, 42, 172, 46, 171, 181 | ✅ 9/9 (IAG-180: falta e-mail real) |
| 2 — Aprovação e compradores | IAG-38, 37, 31, 34, 35, 36, 40, 32 | ✅ 8/8 |
| 3 — Mapa, seleção e OC | IAG-43, 44, 173, 174, 178, 175, 176, 177 | ✅ 8/8 |
| 4 — Ausência, superaprovador, ERP | IAG-182, 183, 30, 41, 33, 47, 45 | ✅ 7/7 (IAG-30: conector ERP pendente; IAG-33: aguarda confirmação) |

**Total: 32/32 no ar.**

O `ONE_PAGE_CUSTOS_ANDAMENTO.md` (25/09) ainda mostra 14/32 e está desatualizado.

---

## 5. Qualidade e testes

| Teste | Data | Resultado |
|---|---|---|
| Regressão completa | 07/10 | ✅ 41/41 (UI) · 37/37 (E2E) |
| Regressão UI r18 | 09/10 | 🟡 50/52 — falhas: CFG-02 importação da base de fornecedores (rejeitou linhas inválidas) e IAG-32 (resposta da IA em formato inesperado) |
| E2E-01 (issue-mãe IAG-45) | 17/10 | 🟡 16/19 — falharam alçada de valor, notificação e OC nessa execução. No dia seguinte, a carga E2E passou nessas mesmas etapas (15/15) |
| Carga de leitura | 17/10 | ✅ até 300 leitores sem recusa; degrada só em latência (p95 > 8 s a partir de ~10 threads) |
| Carga E2E v1 (escrita real) | 18/10 | ✅ etapas 1–12 em 15/15. Única falha: flag IAG-31 sob concorrência (9/15), corrida em config global |
| Carga E2E v2 | 18/10 | ✅ 30 a 300 usuários com 100% dos fluxos, 0% de erro HTTP (31.500 chamadas, ~113 req/s, hmg). **Limite real: até 100 linhas por RC**; com 150+ a aprovação fica parcial e o GerarRFQ passa de 170 s |
| Custos por RC | 25/09 | RC mínima = 7 execuções de Maestro + 1 IA + 8 Tables; RC completa = 23 + 2 + 30 |

Endpoints mais lentos com 300 usuários: MapaMatriz (p95 9,3 s), EmpacotarOC (9,0 s) e NotificarResultado (6,8 s).

---

## 6. Incidentes

| Incidente | O que aconteceu | Resolução |
|---|---|---|
| 000003 (28/09) | Table 3 bloqueada depois de editar o schema pela API | Dados intactos; migrada para a Table 26 e Maestros re-apontados |
| 000004 (02/10) | Tables 5 e 28 bloqueadas (provável cota de operações de schema por dia) | Leitura pela rota singular (Chave 70 / 1365) e configuração em eventos na Table 21. Regra: editar o schema no máximo 1x por dia |
| N itens por pacote (30/09) | Pacotes com vários itens travavam | Corrigido nos 5 Maestros e pacote real destravado |
| Outros | `SalvarConfigRFQ` sumida; RFQs invisíveis ao comprador; propostas multi-item fora do mapa; SMTP 553 no convite | Todos corrigidos |

---

## 7. Nexo Spend NF (notas fiscais) — 🟡

App separado, com a mesma cara do NEXO e **sem tocar no Nexo Compras**. Está no ar em produção desde 15/10.

**Objetos:**
- **Maestros:** 8950 (interface), 8951 (recebimento XML/PDF/OCR), 8952 (motor de recomendações), 8953 (API), 8973 (decisões), 8972 (OCR), 9007 (certificado A1 + SEFAZ) e 9021 (aba do Space).
- **Tables:** 44 a 54.
- **Embeds:** 000016 (menu) e 000017 (Space).
- **Crons:** 000005, 000006 e 000007.

**Etapas cobertas:** recebe a nota → classifica o gasto → gera recomendações de sourcing, com a MIA como tela inicial.

**Testes:**

| Data | Resultado |
|---|---|
| 15/10 | carga demo 74/74 · E2E 30/30 · UI com 20 telas e 0 erro JS |
| 16/10 | teste real 33/33 · certificado 10/10 |
| 19/10 (offline) | 0 falhas |

**Pendências:**
- Leitura de PDF em camadas, classificação com 2 agentes, motor com evidências e relatório de insights: feitos em 19/10, mas **não publicados**.
- Busca SEFAZ/ADN com certificado A1 real e MIA sobre dados reais. A base está vazia: os 188 registros de demonstração foram apagados em 16/10.
- Entrada de notas por e-mail com caixa real, avisos por SMTP, ligação recomendação → RC/RFQ, cadastro de usuários e CNPJs reais.
- 7 decisões de produto.

---

## 8. DeskMail (e-mail em massa) — ✅

Ferramenta separada do NEXO: SMTP próprio, templates, campanhas e monitor de abertura, clique, resposta, bounce e descadastro.

| | Produção (iagentics, 24/10) | HMG (iagenticshmg, 26/10) |
|---|---|---|
| Maestros | 9145 interface · 9146 API · 9147 rastreio | 8671 · 8672 · 8673 · **8679 aba do Space** |
| Tables | 59–63 | 43–47 |
| Menu do Painel | Embed 000019 | Embed 000008 |
| Aba no Space | — | **Embed 000009** (ordem 3, depois de Nexo e Cloud POG) |
| Crons | 000009 auth · 000010 envio | 000004 auth · 000005 envio |
| Verificação ao vivo | ✅ 14/14 | ✅ 14/14 + aba do Space renderizando com dados reais, 0 erro JS |

- **Outros testes:** sandbox offline 20/20; UI com 9 telas (1366 e 390 px), 0 erro JS.
- **Mudanças nos scripts (26/10):** aceitam `--amb=hmg`, com estado e segredo HMAC separados por ambiente. O cron de autenticação agora é localizado pelo nome: no HMG, o `000003` é outro cron.
- ⏳ **Falta:** envio real com SMTP autorizado e IMAP com caixa real. A aba no Space em produção ainda não foi criada.

---

## 9. Documentação e planejamento

| Documento | Conteúdo | Status |
|---|---|---|
| `BD Azure.md` | Modelagem MongoDB: 26 collections, diagrama ER, índices, validação e mapeamento das 54 Tables | ✅ |
| `mapa_configuracoes_nexo.md` | Onde cada configuração é lida e gravada; achado crítico da Alçada | ✅ |
| `mapa_de_uso_nexo.md` | Jornada de uso do produto | ✅ |
| `plano_modulo_compra_automatica.md` | Compra automática (~10 dias úteis) | ⏳ bloqueado pela Alçada + 5 decisões |
| `SUPORTE_NEXO.md` | Suporte/Auto Fix | ✅ |
| `nexo-v2/` | Telas no brand kit | ✅ referência |
| Relatórios de carga (4) | Ver seção 5 | ✅ |

> `CMDB-DeskManager_Backlog-Agentes.md` é de outro produto (Cloud POG / CMDB, go-live previsto para 15/01/2027) e não entra neste relatório.

---

## 10. Pendências e riscos (por prioridade)

1. ⛔ **Alçada não está valendo** em 8276, 8162 e 8784. Aplicar a correção do `mapa_configuracoes_nexo.md` depois do OK do Ronaldo. Ela também desbloqueia a compra automática.
2. ⏳ **Validação ponta a ponta com o Rodrigo** (prazo 11/11) e confirmação da IAG-33.
3. ⏳ **Subir as planilhas de carga corrigidas** (catálogo, fornecedores, centros de custo).
4. ⏳ **E-mails reais:** IAG-180 (resposta do fornecedor), DeskMail (SMTP/IMAP) e avisos do Nexo Spend.
5. ⏳ **Integração ERP** (OC e centro de custo, IAG-30): depende de acesso ao ERP do cliente.
6. 🟡 **Segurança:** reforçar a assinatura HMAC em 8495, 8162, 8276, 8195, 8451 e 8197; o token do Portal do Fornecedor não expira.
7. 🟡 **Embed da Torre (000013)** pode abrir em branco no Painel.
8. ⏳ **Nexo Manager:** testar uma migração real em um destino de teste.
9. ⏳ **Nexo Spend NF:** publicar a leitura em camadas e testar a SEFAZ com o A1 real.
10. ⏳ **Abrir chamado** ao suporte do Desk sobre as Tables bloqueadas (3, 5, 28, 29, 42).
11. 🟡 **Cotas:** o consumo de Maestros está acima do contratado (15.907 / 9.000 em 24/10).
12. ⏳ **Limpeza:** Tables `Teste_*` (030–041) e clientes "[TESTE REG]" antigos.
13. 🟡 **Escala:** RC com mais de 100 linhas não completa o fluxo; quebrar em pacotes ou processar em lotes.

**Limitações da plataforma registradas:**
- A IA do Desk devolve vazio com frequência.
- PUT acima de ~150 KB dá erro 413.
- O schema de uma Table pode ser editado no máximo 1x por dia.
- O HTML servido tem acentos e `&` reescritos.
