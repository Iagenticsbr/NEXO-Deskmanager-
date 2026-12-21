# deskskills — índice da pasta

Pasta central do projeto **Nexo** (central de compras no Desk Manager) e dos demais projetos em Desk Manager.

> **Regra:** toda alteração, melhoria, teste ou documento é registrado em `maestro-desk-manager/memory.md` no mesmo dia, com o mais recente no topo. Comece a leitura por lá.

## Onde está cada coisa

| Pasta / arquivo | O que tem | Pode mover? |
|---|---|---|
| `maestro-desk-manager/` | **A skill.** `SKILL.md` (como trabalhar no Desk Manager), `memory.md` (histórico de tudo), `references/api-oficial.md` (API do Desk), `knowledge/`, `INCIDENTE-*.md`, conexões `.env.<ambiente>` (**secretas**) | Não |
| `docs/nexo/produto/` | O que é o Nexo: documentação e parecer técnico (01), módulos (03), mapa de uso, mapa de configurações, plano de melhorias, plano de compra automática, UX | Sim |
| `docs/nexo/tecnica/` | Documentação técnica por módulo (10 PDFs: sumário, 8 módulos, dicionário de tabelas). Para regerar: `_revisao/r43_doc_tecnica/build.py` | Sim |
| `docs/nexo/implantacoes/cvhhmg/` | Implantação na homologação da Veiling Holambra: planilha e conferência dos 38 solicitantes, prints, log do teste 19/19, rascunho do e-mail ao TI, pendências | Sim |
| `docs/nexo/sustentacao/` | Modelo de suporte e plano de sustentação N1/N2/N3 | Sim |
| `docs/nexo/relatorios/` | Release notes, relatórios de tarefas, desenvolvimento, testes de carga, custos | Sim |
| `docs/ambientes/` | Mapa de telas do ambiente iagentics, modelagem BD Azure | Sim |
| `docs/outros-projetos/cmdb/` | CMDB (Cloud POG) no Desk Manager | Sim |
| `_revisao/` | Scripts de cada rodada (`rNN_*`, `sN_*`): backends, deploys, testes, diagnósticos. `backups/` = cópia de cada Maestro antes de publicar. `migracao_cvhhmg_log.json` = mapa da migração cvhhmg | **Não** (scripts usam caminho fixo) |
| `nexo-regressao/` | `regress.py` (regressão) e `e2e_fluxo.py` (jornada completa, 19 etapas) | **Não** |
| `nexo-carga/` | Testes de carga | Não |
| `backups_desk/` + `backup_ambiente.py` | Backup completo de ambientes (**contém segredos — não compartilhar**) | Não |
| `nexo-v2/` | Projeto do front v2 do Nexo (memória própria) | — |
| `deskmail/` | Projeto DeskMail (memória própria em `MEMORY.md`) | — |
| `deskskills notas fiscais/` | Projeto NexoSpend NF (memória própria em `MEMORY.md`) | — |
| `_arquivo/` | Material antigo guardado (rascunhos, skill do roadmap de setembro, cópia antiga da skill) | — |

## Ambientes

| Prefixo | Papel |
|---|---|
| `iagentics` | Origem do Nexo; Nexo Manager, agentes e suporte |
| `iagenticshmg` | Homologação interna |
| `cvhhmg` | Homologação da Veiling Holambra (Nexo migrado em 23/11/2026) |
| `cvh` | Produção da Veiling Holambra (sem Nexo) |

## Rodadas recentes

| Rodada | Pasta | Assunto |
|---|---|---|
| R39 | `_revisao/execute_migration.py` | Migração iagentics → cvhhmg |
| R40/R41 | `_revisao/r41_cvhhmg/` | Solicitantes CVH, teste de ponta a ponta e correções no cvhhmg |
| R42 | `_revisao/r42_hmg_vinicius/` | Operador Vinicius no iagenticshmg |
| R43 | `_revisao/r43_doc_tecnica/` | Documentação técnica por módulo |
| R44 | `_revisao/r44_iag307/` | IAG-307 Parecer técnico do requisitante (publicado só no iagenticshmg) |
| R45 | `_revisao/r45_iag309/` | IAG-309 Parecer na Seleção e no Dossiê, com prazo e lembrete das 08:00 (publicado só no iagenticshmg) |
| R46 | `_revisao/r46_iag308/` | IAG-308 Envio da RFQ para revisão técnica: status no Kanban e na lista, regra de preços nas Regras de cotação (publicado só no iagenticshmg) |
