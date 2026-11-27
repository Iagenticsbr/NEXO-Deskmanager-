# Nexo — Modelo de Suporte e Sustentação

**Versão:** 1.0 · 16/10/2026 · **Escopo:** todos os ambientes com Nexo (iagentics, iagenticshmg e clientes futuros)

---

## 1. Em uma frase

Quem usa o Nexo abre um ticket com um clique ao lado da logo. Um agente automático entra no ambiente, encontra onde quebrou e registra o motivo no ticket. O time de suporte acompanha tudo no Nexo Manager e pode corrigir com o **Auto Fix**, uma IA que propõe a correção. A correção só vai para produção depois de testada e aprovada por uma pessoa.

---

## 2. Problema que resolvemos

| Hoje | Com o modelo de suporte |
|---|---|
| O bug chega por WhatsApp ou e-mail, sem contexto | O ticket chega com ambiente, usuário, tela e horário já preenchidos |
| Alguém precisa abrir logs à mão para achar a causa | O agente aponta Maestro, bloco, erro e causa provável em minutos |
| O cliente não sabe em que pé está o chamado | O cliente recebe e-mail a cada atualização |
| A correção é manual e cada caso é tratado de um jeito | Auto Fix: proposta → teste no hmg → aprovação → produção, com volta automática se falhar |
| Não há números de suporte | Dashboard com SLA, tempo de solução, backlog por cliente e % resolvido pelo agente |

---

## 3. Como funciona (jornada do ticket)

```
 Usuário do Nexo                Nexo Manager (iagentics)             Ambiente do cliente
 ───────────────                ────────────────────────             ───────────────────
 [Suporte] ao lado da logo
   └─ tipo, tela, descrição ──► Confere a assinatura (HMAC)
                                Cria o chamado nativo do Desk ──────► e-mail "ticket aberto"
                                Chama o Agente de Diagnóstico ──────► lê logs, grafo e riscos
                                ◄────────────────────────────────── Maestro, bloco, erro, causa
                                Registra o diagnóstico no ticket
                                Operador faz a triagem, atribui ─────► e-mail a cada interação
                                [Auto Fix] IA propõe o patch
                                  ├─ checagens automáticas
                                  ├─ aplica e testa no hmg
                                  └─ operador aprova ──────────────► backup → publica → monitora
                                                                     (volta sozinho se falhar)
                                Validação com o cliente → Resolvido ► e-mail "resolvido"
```

---

## 4. Componentes

### 4.1 Botão "Suporte" (casca do Nexo)
- Fica ao lado da logo, em todas as telas e todos os ambientes.
- Formulário curto: **tipo** (Bug, Dúvida, Configuração, Acesso, Melhoria), **urgência**, **tela** e **descrição**.
- O ticket já leva sozinho: ambiente, usuário, e-mail, tela aberta e data/hora.
- "Meus tickets": o usuário vê o status e o histórico dos próprios chamados.

### 4.2 Chamados nativos do Desk
- Os tickets são **chamados do próprio Desk Manager** no ambiente central (iagentics).
- Já vêm prontos e sem SMTP próprio: e-mail ao solicitante e aos responsáveis, operadores, grupos, status, SLA e histórico.
- O solicitante é cadastrado automaticamente na primeira abertura.

### 4.3 Aba "Tickets" no Nexo Manager
- **Dashboard:** abertos por cliente, por prioridade e por tipo; SLA estourado; tempo médio de solução; reabertos.
- **Pipeline (kanban):** Novo → Diagnóstico → Triagem → Em correção → Aguardando aprovação → Validação → Resolvido.
- **Detalhe do ticket:** histórico, diagnóstico do agente, comentar (público ou interno), mudar status, atribuir operador ou grupo.
- **Operadores e grupos:** quem atende o suporte do Nexo, com carga de tickets por pessoa.

### 4.4 Agente de Diagnóstico (só leitura)
Instalado em cada ambiente e acionado pelo Manager com pedido assinado. Ele:
1. Liga a tela do ticket aos Maestros envolvidos (grafo de chamadas).
2. Analisa as execuções próximas do horário relatado: bloco que falhou, código, mensagem e ação.
3. Cruza com os riscos de configuração (SMTP, Table bloqueada, perfis, crons).
4. Devolve a **causa provável** em linguagem simples e o detalhe técnico, que vira observação interna.

**Não executa nada em produção.** Reproduzir o bug repetindo a ação do usuário pode criar RC real ou mandar e-mail a fornecedor, por isso a reprodução é feita no hmg.

### 4.5 Auto Fix (correção com IA, com trava humana)
| Etapa | O que acontece |
|---|---|
| 1. Proposta | A IA recebe só o código do bloco que falhou, o log e o diagnóstico (sem tokens e sem segredos) e devolve o patch |
| 2. Checagens | Compila (Python), `node --check` (JS), sem `{{`, texto em cp1252, tamanho do fluxo |
| 3. Revisão | O operador vê o antes e depois (diff) dentro do ticket |
| 4. Aprovação | Botão "Aprovar e aplicar", visível só para operadores autorizados |
| 5. Publicação | Backup do Maestro → publica → confere o conteúdo publicado |
| 6. Volta | Botão "Desfazer" restaura o backup; tudo fica registrado no ticket |

**Limites do Auto Fix:** só altera blocos de Maestro. Nunca mexe em Tables, schema, registros ou credenciais. Mudanças de schema já bloquearam Tables em dois incidentes (INCIDENTE-000003 e 000004).

**Qual IA:** a IA do próprio Desk Manager (`deskmanager.ai.prompt`). O código do cliente não sai da plataforma.

---

## 5. Níveis de atendimento

| Nível | Quem | Resolve |
|---|---|---|
| **N0** | Agente automático | Diagnóstico e sugestão de correção, em minutos |
| **N1** | Operador de suporte | Triagem, dúvidas, configuração e acessos (SMTP, perfis, alçada, compradores) |
| **N2** | Desenvolvimento Nexo | Correção de Maestros e aprovação do Auto Fix |
| **N3** | Suporte Desk Manager | Problemas da plataforma (Tables bloqueadas, limites, infraestrutura) |

---

## 6. Prioridade e SLA

Prioridade = impacto × urgência (campos nativos do chamado). Prazos em horas úteis:

| Prioridade | Exemplo | 1ª resposta | Solução |
|---|---|---|---|
| **P1 — Crítico** | Ninguém consegue abrir RC ou aprovar | 1 h | 8 h |
| **P2 — Alto** | Um módulo parado (convites, mapa, OC) | 4 h | 2 dias úteis |
| **P3 — Médio** | Erro com contorno; tela com problema | 1 dia útil | 5 dias úteis |
| **P4 — Baixo** | Dúvida, ajuste visual, melhoria | 2 dias úteis | Backlog |

- **Melhoria** não tem SLA de solução: vai para o backlog do produto.
- O prazo para quando o ticket está "Aguardando cliente".

---

## 7. Comunicação (e-mails)

| Quando | Quem recebe |
|---|---|
| Ticket aberto (com número) | Solicitante + responsáveis do grupo de suporte |
| Diagnóstico concluído (resumo simples) | Solicitante |
| Atribuição ou transferência | Operador responsável |
| Cada interação pública | Solicitante + responsável |
| Correção aplicada / aguardando validação | Solicitante |
| Resolvido | Solicitante |

Observações internas (detalhe técnico, código, diff) **nunca** vão para o cliente.

---

## 8. Gestão de problemas e liberação

- **Problema:** tickets com o mesmo Maestro e bloco são agrupados e corrigidos uma vez só.
- **Incidente P1:** gera relatório no padrão INCIDENTE-00000x (linha do tempo, causa, correção, prevenção).
- **Liberação:** correção → hmg → regressão (`regress.py`) → produção → demais Nexos.
- **Backup sempre:** todo Maestro alterado tem cópia antes da mudança; voltar leva 1 clique.

---

## 9. Segurança

- Pedidos entre ambientes são assinados (HMAC-SHA256, janela de 5 minutos); nenhuma chave de API de cliente fica guardada no Manager.
- O agente de diagnóstico só lê. A escrita (Auto Fix) passa por uma ação separada, com lista branca e aprovação humana.
- Ações sensíveis (aprovar fix, desfazer, gerir operadores) são restritas aos operadores autorizados do Manager.
- O código enviado à IA vai sem tokens, segredos ou dados pessoais.
- Trilha de auditoria: quem fez o quê e quando fica no próprio ticket.

---

## 10. Indicadores

| Indicador | Meta inicial |
|---|---|
| SLA de 1ª resposta cumprido | ≥ 95% |
| SLA de solução cumprido | ≥ 90% |
| Tickets com diagnóstico automático | ≥ 70% dos bugs |
| Auto Fix aceitos (aprovados ÷ propostos) | acompanhar (sem meta na v1) |
| Reabertos | ≤ 5% |
| Tempo médio de solução por prioridade | acompanhar a tendência |
| Backlog por cliente | acompanhar semanalmente |

---

## 11. Rituais

| Frequência | Ritual | Saída |
|---|---|---|
| Diário (15 min) | Revisão da fila e dos SLAs em risco | Tickets reatribuídos |
| Semanal | Revisão de problemas recorrentes + Bugs e riscos do Manager | Correções priorizadas |
| Mensal | Relatório de sustentação por cliente (Uso e relatório CS) | Apresentação ao cliente |

---

## 12. Fases

| Fase | Entrega |
|---|---|
| **1** | Botão Suporte, chamados nativos, aba Tickets (dashboard, kanban, detalhe, operadores), e-mails |
| **2** | Agente de Diagnóstico registrando o motivo no ticket |
| **3** | Auto Fix (proposta, checagens, aprovação, publicação, desfazer) |
| **4** | Indicadores de SLA, relatório mensal e agrupamento de problemas |

---

## 13. O que já está no ar (16/10/2026)

| Item | Onde |
|---|---|
| Botão **Suporte** ao lado da logo (abrir chamado, Meus chamados, responder/reabrir) | Nexo do iagentics (8238) e do hmg (8533) |
| Aba **Tickets** no Nexo Manager: KPIs, gráficos, pipeline, lista, detalhe, atribuir, comentar, diagnóstico, Auto Fix, Equipe e SLA, CSV | Nexo Manager (8923) |
| Backend dos tickets (chamados nativos + Table `Nexo_Manager_Suporte`) | Maestro 9038 "Nexo Manager - Suporte" + Table 56 |
| Auto-categorias "Nexo - Suporte - Bug / Dúvida / Configuração / Acesso / Melhoria" (grupo Suporte - Sistemas) | iagentics |
| Agente de Diagnóstico (Agente de Gestão v1.3, só leitura) | iagentics 8936, hmg 8571 |
| Agente de Correção (único ponto de escrita do Auto Fix) | iagentics 9052, hmg 8585 |

**Teste de ponta a ponta (hmg):** um Maestro com bug falhou de verdade. O ticket aberto pelo caminho do botão foi diagnosticado sozinho em 15 s, com o Maestro e o bloco certos. A IA propôs a correção, que passou nas checagens e foi aprovada com "APLICAR". Depois disso a execução parou de quebrar, a verificação não encontrou falhas e o Desfazer restaurou o código exato.

**Ainda não feito:** acompanhamento automático em segundo plano depois da correção (hoje a verificação é feita pelo botão "Verificar execuções", para não gastar execuções com cron); relatório mensal e agrupamento de problemas (fase 4).
