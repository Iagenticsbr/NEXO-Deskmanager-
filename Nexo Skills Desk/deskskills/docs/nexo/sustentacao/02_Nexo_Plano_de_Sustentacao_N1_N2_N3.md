# Nexo — Plano de Sustentação (N1, N2 e N3), Qualidade de Uso e Testes

| | |
|---|---|
| **Versão** | 1.0 — 24/11/2026 |
| **Escopo** | Todos os ambientes com Nexo: `iagentics` (origem), `iagenticshmg`, `cvhhmg` e os próximos clientes |
| **Base** | Modelo de suporte em operação (`SUPORTE_NEXO.md`, 16/10/2026), Nexo Manager (migrador, agentes, tickets, Auto Fix) e lições da migração e do teste de ponta a ponta do `cvhhmg` (23 e 24/11/2026) |
| **Documento irmão** | `01_Nexo_Documentacao_e_Parecer_Tecnico.md`: o que é o Nexo, arquitetura, inventário e riscos |

> **Em uma frase:** o time de sustentação mantém o Nexo funcionando em todos os clientes, garante que ele está sendo bem usado e prova com testes que cada mudança não quebrou nada. Resolve no N1 o que é operação, no N2 o que é técnico e só escala ao N3 em último caso, quando é crítico ou exige mudança estrutural.

---

## 1. Responsabilidades do time

| Frente | O que inclui |
|---|---|
| **Atendimento** | Tickets do botão Suporte: dúvidas, acessos, configuração, bugs |
| **Operação** | Saúde dos ambientes, crons, SMTP, falhas de execução, consumo de execuções |
| **Implantação** | Migração de ambiente, carga de Master Data, liberação de usuários, conferência pós-migração |
| **Mudança** | Publicar correções com backup, hmg, regressão e volta (rollback) |
| **Qualidade de uso** | Adoção, satisfação, treinamento, base de conhecimento, relatório ao cliente |
| **Testes** | Regressão, ponta a ponta, testes pós-publicação e pós-migração, testes de aceite com o cliente |

**Fora do escopo do time:** evolução do produto (funcionalidade nova). Esses pedidos entram como "Melhoria" e vão para a lista de produto. O time os registra e prioriza junto com o dono do produto, mas não os desenvolve.

---

## 2. Princípios

1. **Resolver no nível mais baixo possível.** Escalar é exceção, não rotina.
2. **Produção não é laboratório.** Reprodução e teste de correção acontecem no hmg. Em produção, só leitura até a correção estar aprovada.
3. **Toda mudança tem volta.** Backup antes, conferência depois, rollback em 1 passo.
4. **Nada de schema junto com outra mudança.** Alterar estrutura de Table é sempre N3, isolado e com backup. Já bloqueou tables duas vezes.
5. **Segredo não circula.** Chaves, senhas SMTP e segredos de constantes nunca vão para chat, ticket, e-mail ou documento.
6. **Teste com dado marcado e limpo.** `[TESTE REG]` no dado, resíduo zero no fim.
7. **Todo atendimento deixa rastro.** O ticket registra diagnóstico, ação, quem aprovou e resultado.

---

## 3. Estrutura de níveis

```mermaid
flowchart TD
  U["Usuário do Nexo<br/>(botão Suporte)"] --> N0["N0 · Automação<br/>Agente de Diagnóstico + riscos do Manager"]
  M["Monitoramento proativo<br/>(Bugs e riscos, crons, consumo)"] --> N1
  N0 --> N1["N1 · Atendimento e operação<br/>triagem · dúvidas · acessos · configuração · qualidade de uso"]
  N1 -->|técnico| N2["N2 · Sustentação técnica<br/>correção em Maestro · Auto Fix · migração · testes"]
  N2 -->|crítico ou estrutural| N3["N3 · Escalonamento crítico<br/>responsável técnico do produto + suporte Desk Manager"]
  N3 -.->|solução e aprendizado| N2
  N2 -.->|resolvido| N1
  N1 -.->|comunica e valida| U
```

### 3.1 N0 — Automação (apoio, não é uma pessoa)

- **Diagnóstico automático.** O Agente de Diagnóstico analisa todo ticket de Bug, Configuração ou Acesso em segundos. Ele aponta Maestro, bloco, erro, causa provável e um resumo para o cliente.
- **Riscos de configuração.** A aba "Bugs e riscos" do Nexo Manager lista o que pode quebrar: sem SMTP, table sem leitura, convites parados, RCs aprovadas sem RFQ, sem comprador, crons desligados.
- **Proposta de correção.** O Auto Fix propõe o patch, mas **nunca aplica sozinho**.

### 3.2 N1 — Atendimento e operação

| | |
|---|---|
| **Quem** | Analista de sustentação (N1). Sugestão inicial: 1 pessoa, com cobertura de férias pelo N2 |
| **Resolve** | Dúvida de uso; acesso (liberar solicitante no embed, cadastrar perfil comprador, gestor ou master na tela "Equipe e acessos"); configuração pelas telas do Nexo (alçada, compradores × categorias, templates, configuração de RFQ, ausência e delegação); reenvio de convite; destravar RC pela função de superaprovador; orientação ao fornecedor sobre o portal; checagens diárias; qualidade de uso |
| **Pode** | Usar as telas do Nexo e do Desk com perfil de operador; ver o Nexo Manager (abas de leitura); rodar a regressão em modo leitura; abrir e conduzir tickets |
| **Não pode** | Publicar Maestro; aprovar Auto Fix; editar Table pela API; alterar crons, constantes ou segredos; apagar dados |
| **Escala ao N2 quando** | Diagnóstico aponta erro de código ou de bloco; o problema não se resolve por configuração em até 2 h (P1/P2) ou 1 dia útil (P3); mais de um cliente com o mesmo sintoma; a solução exige mexer em Maestro, cron ou API |

### 3.3 N2 — Sustentação técnica

| | |
|---|---|
| **Quem** | Desenvolvedor de sustentação. Sugestão inicial: 1 pessoa, que conhece Python, a API do Desk e a estrutura dos Maestros (documento 01) |
| **Resolve** | Bugs em Maestro (diagnóstico, correção no hmg, regressão, publicação); revisão e aprovação de Auto Fix; falhas de cron e token; SMTP (configuração técnica e teste); embed em branco ou desligado; migração e implantação de ambiente; carga de Master Data; instalação do agente; testes de ponta a ponta; análise de consumo de execuções |
| **Pode** | Publicar Maestro **com backup, hmg e regressão verde**; aprovar Auto Fix; ajustar crons e constantes não secretas; ajustar permissão de Table pelo cadastro da Table (sem mexer em colunas); apagar **apenas** dados de teste marcados |
| **Não pode, sem o N3** | Alterar estrutura de Table (colunas, tipos); trocar segredos ou chaves de API; apagar dados reais; mexer em produção de cliente fora da janela combinada; alterar o próprio Nexo Manager, os agentes ou o migrador |
| **Escala ao N3 quando** | Incidente P1 sem solução em 4 h; perda ou corrupção de dados (ou suspeita); falha de segurança (vazamento de token ou chave, acesso indevido); problema da plataforma Desk (table bloqueada, limite, cota, API fora); mudança estrutural (schema, segredos, migrador, agentes); mesma falha voltando depois de corrigida |

### 3.4 N3 — Escalonamento crítico (último recurso)

| | |
|---|---|
| **Quem** | **Responsável técnico do produto** (hoje, o Ronaldo) e, para problemas da plataforma, o **suporte da Desk Manager**. Decisões de negócio com o dono do produto (a confirmar) |
| **Quando entra** | Só pelos gatilhos da seção 3.3 ou por P1 declarado. Não recebe ticket direto do cliente |
| **Faz** | Decide e executa mudança estrutural; aciona a Desk Manager (chamado formal); autoriza trocar segredos e apagar dados; conduz o incidente crítico e o relatório; aprova mudanças no migrador, nos agentes e no Manager |
| **Entrega** | Solução + relatório INCIDENTE-00000x (linha do tempo, causa, correção, prevenção) + passagem do aprendizado ao N2 (runbook atualizado) |

> **Meta:** o N3 deve receber poucos casos por mês. Se estiver recebendo mais, o runbook do N2 precisa ser ampliado (revisar no ritual mensal).

---

## 4. Prioridade, SLA e tempos de escalonamento

Prioridade = impacto × urgência. Prazos em horas úteis (horário de atendimento a definir; sugestão: dias úteis, 8h às 18h).

| Prioridade | Exemplo | 1ª resposta | Solução | Escala N1 → N2 | Escala N2 → N3 |
|---|---|---|---|---|---|
| **P1 — Crítico** | Ninguém abre RC ou aprova; dados errados ou perdidos; vazamento de segredo | 1 h | 8 h | Imediato, ao confirmar | Após 4 h sem solução, ou na hora se for dado ou segurança |
| **P2 — Alto** | Um módulo parado (convite, mapa, OC, portal); e-mails não saem | 4 h | 2 dias úteis | Após 2 h sem contorno | Após 1 dia útil sem solução |
| **P3 — Médio** | Erro com contorno; tela com problema; um usuário afetado | 1 dia útil | 5 dias úteis | Após 1 dia útil | Só se for estrutural |
| **P4 — Baixo** | Dúvida, ajuste visual, melhoria | 2 dias úteis | Lista de produto | — | — |

- **Fora do horário:** P1 em ambiente de **produção** de cliente aciona o plantão (N2 de sobreaviso por escala semanal; N3 por telefone). Os demais esperam o próximo dia útil. *(Formato do plantão a definir com o cliente e o contrato.)*
- **Prazo parado:** o SLA não corre com o ticket em "Aguardando cliente".
- **Incidente de segurança:** qualquer suspeita de vazamento de chave, token ou senha é P1. Primeiro passo: trocar a credencial (N3).

---

## 5. Fluxo do ticket

| Etapa (pipeline do Manager) | Quem | O que acontece |
|---|---|---|
| Novo | Usuário / N0 | Ticket aberto pelo botão Suporte, com ambiente, usuário, tela e horário |
| Diagnóstico | N0 | Agente aponta causa provável (alta / média / baixa confiança) |
| Triagem | N1 | Confirma prioridade, responde ao usuário, resolve se for de N1 ou atribui ao N2 |
| Em correção | N2 | Reproduz no hmg, corrige (manual ou Auto Fix), roda a regressão |
| Aguardando aprovação | N2 (N3 se estrutural) | Revisão do antes e depois; "Aprovar e aplicar" exige digitar APLICAR |
| Validação | N1 + usuário | Confirma com quem abriu; o N1 roda a checagem pós-publicação |
| Resolvido | N1 | E-mail ao usuário; causa registrada; runbook atualizado se for caso novo |

Tickets com o **mesmo Maestro e bloco** são agrupados como um problema e corrigidos uma vez só.

---

## 6. Runbooks: problemas conhecidos e quem resolve

Casos que já aconteceram no projeto. Cada linha deve virar uma página de runbook detalhada na base de conhecimento do time.

| Sintoma | Causa conhecida | Nível | O que fazer |
|---|---|---|---|
| "Não foi possível liberar o seu acesso à Abertura de RC" | Operador sem solicitante com o mesmo e-mail, e a criação automática falhou | N1 → N2 | Conferir se o e-mail existe como solicitante ativo; se não, o N2 verifica cliente, departamento e local padrão |
| Usuário não vê "Solicitação de Compras" no portal | Não está na permissão por usuário do embed | N1 | Incluir o usuário no embed. **Atenção:** pela API, gravar no formato de escrita (lista de códigos), senão o embed se desliga sem dar erro |
| Menu do Nexo some ou embed em branco | Embed desligado do Maestro ou resposta fora do formato `{type, base64}` | N2 | Conferir o vínculo do embed com o Maestro; restaurar do backup |
| "Este método não pode ser acessado diretamente" | Perfil do operador da API sem permissão na Table | N2 | Incluir o perfil na permissão da Table **sem alterar colunas**; conferir colunas antes e depois |
| Nada grava ou lê, em todos os módulos | Token do `CRON_comprai_auth` vazio ou expirado; chaves trocadas | N2 (N3 se forem as chaves) | Conferir o cron e as chaves do ambiente |
| Convite "enviado" mas o fornecedor não recebe | SMTP não configurado ou recusado; fornecedor recusado (e-mail inválido, duplicado, sem descrição) | N1 → N2 | Ver o erro devolvido pelo convite; configurar o SMTP; completar a descrição do fornecedor |
| "descricao_obrigatoria" no convite | Fornecedor novo sem descrição (mínimo de 15 caracteres e 3 palavras) | N1 | Orientar o comprador a descrever o fornecedor |
| Tela de acessos não salva perfil ("precisa existir ao menos um responsável... master") | Ambiente sem master registrado | N1 | Registrar o master pela tela "Acessos" |
| Regras de alçada aparecem desligadas | Configuração ilegível pela permissão da Table de alçada | N2 → N3 | Diagnóstico de permissão; correção em Maestro com aprovação do N3 |
| OC gerada, mas não aparece | Referência de Table errada no Maestro (defeito do migrador) | N2 | Comparar referências com a origem; corrigir com backup |
| MIA responde "IA indisponível" | Serviço de IA da plataforma sem resposta | N1 → N3 (Desk) | Confirmar o plano B nas telas; se persistir por mais de 1 h, chamado na Desk |
| Erro "limite contratado" | Cota da plataforma (tables com anexo, execuções) | N3 (Desk) | Contornar (sem anexo) ou ampliar contrato |
| Destino recusa login na migração | Chaves de outro ambiente (ex.: produção em vez de hmg) | N2 | Conferir prefixo e chaves; o migrador mostra a dica |
| Lentidão ou timeout na busca de fornecedores | Base grande ou IA lenta | N2 | Ver tempos no Manager; acionar o N3 se houver regressão de desempenho |

---

## 7. Gestão de mudanças (publicação)

```mermaid
flowchart LR
  A["Correção pronta"] --> B["Backup do Maestro"]
  B --> C["Publica no hmg"]
  C --> D["Regressão --ui<br/>+ E2E se tocar a jornada"]
  D -->|verde| E["Aprovação<br/>N2 · N3 se estrutural"]
  D -->|vermelho| X["Volta e corrige"]
  E --> F["Publica na origem e<br/>nos clientes (piloto → todos)"]
  F --> G["Checagem pós-publicação<br/>+ Verificar execuções"]
  G -->|falhou| R["Rollback (backup)"]
```

| Tipo de mudança | Aprova | Janela |
|---|---|---|
| Configuração pelas telas do Nexo | N1 | Qualquer horário |
| Correção de bloco de Maestro (incluindo Auto Fix) | N2 | Horário comercial; produção com aviso ao cliente |
| Constante não secreta, cron, permissão de Table | N2 | Horário comercial |
| Estrutura de Table, segredos, chaves, migrador, agentes, Manager | N3 | Janela combinada, com backup completo do ambiente (`backup_ambiente.py`) |
| Exclusão de dados reais | N3 + cliente por escrito | Janela combinada |

**Publicação em vários clientes:** primeiro um piloto (hmg do cliente), depois os demais, nunca todos de uma vez.

---

## 8. Implantação de novo ambiente (checklist)

Montado com as lições da migração do `cvhhmg`. Responsável: **N2**; aceite: **N1** com o cliente.

**Antes**
- [ ] Confirmar o prefixo correto e que as chaves são **desse** ambiente (não da produção).
- [ ] Backup completo do destino (`backup_ambiente.py`).
- [ ] Verificar a cota de tables e de execuções contratadas no destino.
- [ ] Simulação do migrador sem resíduos.

**Migração**
- [ ] Tables criadas (sem anexo, se houver limite de cota).
- [ ] Maestros, embeds e crons criados; cron de autenticação com as chaves do destino.

**Depois (o que o migrador ainda não faz sozinho)**
- [ ] Incluir o **perfil do operador da API** na permissão de todas as Tables `Nexo_*`.
- [ ] Comparar as referências de Table de cada Maestro com a origem (os 15 devem bater).
- [ ] Registrar o **master** na tela de acessos.
- [ ] Configurar e testar o **SMTP** com caixa real.
- [ ] Instalar o **Agente de Gestão** e cadastrar o ambiente no Nexo Manager (libera o botão Suporte).
- [ ] Conferir os nomes de colunas divergentes reportados pelo migrador.
- [ ] Ajustar a permissão dos embeds (quem vê o Nexo no portal e no Painel).

**Validação**
- [ ] Teste de ponta a ponta no destino: 19/19, resíduo zero (Tables, usuários e clientes de teste).
- [ ] Prints das telas por perfil para o cliente.
- [ ] Carga de Master Data validada (fornecedores, centros de custo, catálogo).
- [ ] Liberação dos usuários (planilha do cliente → permissão do embed → conferência).
- [ ] Ata de aceite com o cliente.

---

## 9. Monitoramento proativo

| Frequência | Quem | O que olhar | Onde |
|---|---|---|---|
| Diário (início do dia) | N1 | Falhas de execução nas últimas 24 h; riscos novos; tickets com SLA em risco | Nexo Manager: Bugs e riscos, Tickets |
| Diário | N1 | Crons de autenticação, FUP e SLA rodaram | Bugs e riscos / Desk |
| Semanal | N2 | Consumo de execuções × contratado por ambiente; Maestros que mais executam | Calculadora Maestro e IA |
| Semanal | N2 | Regressão completa no hmg (mesmo sem mudança), para pegar mudança da plataforma | `regress.py --ui` |
| Mensal | N2 | E2E no hmg de cada cliente; limpeza de resíduos | `e2e_fluxo.py` |
| Após aviso de atualização da Desk Manager | N2 | Regressão + E2E | — |

**Lacuna conhecida:** hoje não há acompanhamento automático em segundo plano depois de uma correção (a checagem é feita pelo botão "Verificar execuções"). O N1 deve rodá-la no dia seguinte a cada publicação.

---

## 10. Qualidade de uso

O time responde não só por "está funcionando", mas por **"está sendo bem usado"**.

| Frente | O que fazer | Fonte | Responsável |
|---|---|---|---|
| **Adoção** | Quantos usuários liberados usam de fato; módulos usados × não usados; quem parou de usar | Manager: Uso e relatório CS (mapa de calor) | N1 |
| **Satisfação** | Acompanhar a pesquisa trimestral (notas, NPS, por módulo e perfil, comentários); responder comentários negativos em até 5 dias úteis | Manager: Satisfação | N1 |
| **Jornada travada** | RCs aprovadas sem RFQ há mais de 3 dias, RCs abertas há mais de 5 dias, convites sem resposta há mais de 7 dias → avisar o responsável | Manager: Bugs e riscos | N1 |
| **Dados de base** | Fornecedores sem descrição, catálogo sem categoria, centros de custo faltando, categorias sem comprador | Manager: riscos + telas de cadastro | N1 (N2 para carga) |
| **Treinamento** | Material curto por perfil (solicitante, aprovador, comprador, master); sessão na implantação e quando entra pessoa nova | Base de conhecimento | N1 |
| **Base de conhecimento** | Toda dúvida repetida vira artigo; todo caso técnico novo vira runbook | Repositório do time | N1 e N2 |
| **Voz do cliente** | Melhorias pedidas e comentários da pesquisa → lista de produto, com origem e frequência | Tickets tipo Melhoria | N1 |
| **Relatório mensal** | Uso, satisfação, tickets, SLA, riscos abertos e próximos passos, por cliente | Manager (CSV/PDF) | N1, revisado pelo N2 |

**Indicadores de uso (por cliente, mensal):**

- % de usuários liberados ativos;
- RCs por mês;
- tempo médio da RC até a OC;
- tempo parado em aprovação;
- % de RCs com o mínimo de cotações;
- taxa de resposta de fornecedores;
- NPS.

---

## 11. Testes

| Teste | O que cobre | Quando | Quem | Critério |
|---|---|---|---|---|
| **Regressão de telas e regras** (`regress.py --ui`) | 49 verificações: telas, permissões (ACL), configurações, MIA, comandos, fornecedores, histórico, casca | Após toda publicação; semanal no hmg | N2 (N1 pode rodar) | 100% verde, ou falha explicada e registrada |
| **Ponta a ponta** (`regress.py --e2e`) | Jornada completa RC → OC + regras de controle (19 etapas) | Após mudança que toca a jornada; mensal; após migração | N2 | 19/19 e resíduo zero |
| **Smoke pós-publicação** | Abrir a casca por perfil, abrir RC (sem enviar), abrir a Central de Cotações, "Verificar execuções" | Logo após publicar em cliente | N1 | Sem erro na tela; sem falha nova |
| **Pós-migração** | Checklist da seção 8 + ponta a ponta | Toda implantação | N2 | Checklist completo |
| **Aceite com o cliente** | Roteiro por perfil com usuários reais, em homologação | Antes da produção e em grandes mudanças | N1 conduz, cliente executa | Ata assinada |
| **Teste do Auto Fix** | Correção proposta passa nas checagens, é aplicada no hmg e não volta a falhar | Todo Auto Fix | N2 | Execução ok + "Verificar execuções" limpo |
| **Carga** (`nexo-carga/`) | Volume de RCs e RFQs | Antes de clientes grandes | N2 | Tempos aceitáveis definidos |

**Regras dos testes:**
- Dado de teste sempre com `[TESTE REG]` ou `@teste.local`; nunca com usuário real.
- Nenhum e-mail para fornecedor real; resultado de cotação em modo simulado.
- Resíduo zero no fim, conferido **também** em Usuários e Clientes do Desk (o convite cria fornecedores, e a limpeza automática nem sempre os remove).
- Configurações alteradas pelo teste (aprovação do gestor, faixas de alçada) voltam ao estado original.
- Resultado guardado: log do teste anexado ao ticket ou à publicação.

---

## 12. Comunicação

| Quando | Quem recebe | Por quem |
|---|---|---|
| Ticket aberto, atualizado, resolvido | Solicitante (e-mail automático do chamado) | Sistema / N1 |
| P1 aberto | Cliente (responsável do contrato) + N3 | N1 em até 1 h |
| P1 em andamento | Cliente, a cada 2 h | N2 / N3 |
| P1 resolvido | Cliente + relatório INCIDENTE em até 3 dias úteis | N3 |
| Publicação em produção | Responsável do cliente, com 1 dia útil de antecedência (exceto correção urgente) | N2 |
| Relatório mensal | Cliente | N1 |

O detalhe técnico (código, diff, segredos) **nunca** vai para o cliente.

---

## 13. Indicadores do time

| Indicador | Meta inicial |
|---|---|
| SLA de 1ª resposta cumprido | ≥ 95% |
| SLA de solução cumprido | ≥ 90% |
| Resolvidos no N1 | ≥ 60% dos tickets |
| Escalados ao N3 | ≤ 5% dos tickets |
| Tickets com diagnóstico automático | ≥ 70% dos bugs |
| Reabertos | ≤ 5% |
| Publicações com rollback | acompanhar (meta: tendência de queda) |
| Regressão verde após publicação | 100% |
| Implantações com checklist completo | 100% |
| Adoção e NPS por cliente | acompanhar a tendência (seção 10) |

---

## 14. Rituais

| Frequência | Ritual | Quem | Saída |
|---|---|---|---|
| Diário (15 min) | Fila, SLAs em risco, falhas e riscos do dia | N1 + N2 | Tickets reatribuídos |
| Semanal (30 min) | Problemas recorrentes, consumo de execuções, regressão semanal, melhorias pedidas | N1 + N2 (+ N3 opcional) | Correções e runbooks priorizados |
| Mensal | Relatório por cliente; revisão dos casos de N3 (dá para trazer para o N2?) | N1 + N2 + N3 | Relatório ao cliente; runbooks novos |
| Por incidente P1 | Revisão pós-incidente, sem culpados | N2 + N3 | INCIDENTE-00000x + prevenção |

---

## 15. Acessos e segurança do time

| Acesso | N1 | N2 | N3 |
|---|---|---|---|
| Operador nos ambientes (telas do Nexo e do Desk) | ✓ | ✓ | ✓ |
| Nexo Manager: leitura (Uso, Bugs e riscos, Satisfação, Tickets) | ✓ | ✓ | ✓ |
| Nexo Manager: aprovar Auto Fix, desfazer, migrar | — | ✓ | ✓ |
| Chaves de API do hmg (scripts, regressão, E2E) | — | ✓ | ✓ |
| Chaves de API de produção de cliente | — | — | ✓ |
| Segredos (`CST_*SECRET`, senhas SMTP, agentes) | — | — | ✓ |
| Repositório de código | leitura | escrita | administração |

- **Hoje** o Nexo Manager libera acesso só ao operador de código 4 do iagentics. É preciso incluir os operadores do time (opção `--operadores` do deploy).
- Chaves e senhas ficam num cofre de senhas do time, nunca em chat ou ticket.
- **Saída de pessoa do time:** revogar acessos e trocar as chaves que ela conhecia (N3).

---

## 16. Matriz de responsabilidades (RACI)

R = executa · A = responde pelo resultado · C = consultado · I = informado

| Atividade | N1 | N2 | N3 | Cliente |
|---|---|---|---|---|
| Triagem e resposta de tickets | R/A | C | — | I |
| Acessos e perfis | R/A | C | — | C |
| Configuração pelas telas | R/A | C | — | C |
| Correção em Maestro | I | R/A | C | I |
| Aprovar Auto Fix | I | R/A | C | — |
| Mudança estrutural (schema, segredos, migrador) | I | R | A | I |
| Incidente P1 | R (comunicação) | R (técnico) | A | I |
| Implantação de ambiente | C | R/A | C | C |
| Teste de aceite | R | C | I | A |
| Monitoramento diário | R/A | C | — | — |
| Regressão e E2E | C | R/A | I | — |
| Qualidade de uso e relatório mensal | R/A | C | I | I |
| Melhorias (lista de produto) | R (registra) | C | C | C |

---

## 17. O que falta para o plano começar a funcionar

| # | Item | Responsável | Prazo sugerido |
|---|---|---|---|
| 1 | Definir as pessoas de N1 e N2, horário de atendimento e plantão | Responsável técnico do produto | Semana 1 |
| 2 | Criar o repositório de código (sem segredos) e o cofre de senhas do time | N3 | Semana 1 |
| 3 | Liberar o Nexo Manager para os operadores do time | N3 | Semana 1 |
| 4 | Instalar o Agente de Gestão no `cvhhmg` e cadastrá-lo no Manager | N2 | Semana 1 |
| 5 | Configurar o SMTP no `cvhhmg` e no `iagenticshmg` | N2 + cliente | Semana 1–2 |
| 6 | Transformar a seção 6 em runbooks detalhados; criar a base de conhecimento | N1 + N2 | Semana 2 |
| 7 | Corrigir no migrador os 3 defeitos da migração do `cvhhmg` | N2 (aprovação N3) | Semana 2–3 |
| 8 | Corrigir a alçada no `iagentics` | N2 (aprovação N3) | Semana 2 |
| 9 | Material de treinamento por perfil | N1 | Semana 3 |
| 10 | Primeiro relatório mensal do cliente CVH | N1 | Fim do mês 1 |
| 11 | Revisão deste plano com 30 dias de operação | Todos | Mês 2 |

---

## 18. Fases de entrada em operação

| Fase | Duração sugerida | Como funciona |
|---|---|---|
| **1. Sombra** | 2 semanas | N1 e N2 acompanham o responsável técnico em todos os tickets e publicações |
| **2. Assistida** | 2 semanas | N1 e N2 executam; o responsável técnico revisa tudo antes de fechar ou publicar |
| **3. Autônoma** | A partir do mês 2 | O plano vale como está; o N3 só entra pelos gatilhos da seção 3.3 |
