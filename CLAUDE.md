# NEXO-Deskmanager

Repositório com tudo o que a IAgentics desenvolveu dentro do Desk Manager: Nexo (central de compras), Nexo Manager, MIA, DeskMail e NexoSpend NF.

## Para qualquer trabalho na Desk

Use o agente `desk-master` (`.claude/agents/desk-master.md`). Ele carrega a skill e o histórico antes de agir.

Se for trabalhar sem o agente, leia antes, nesta ordem:

1. `Nexo Skills Desk/deskskills/README.md` - índice e ambientes
2. `Nexo Skills Desk/deskskills/maestro-desk-manager/SKILL.md` - como trabalhar na Desk
3. `Nexo Skills Desk/deskskills/maestro-desk-manager/memory.md` - histórico (mais recente no topo)

## Mapa do repositório

| Pasta | Conteúdo |
|---|---|
| `Nexo Skills Desk/deskskills/` | Skill, memória, scripts por rodada (`_revisao/`), regressão, docs do produto |
| `Changelog/` | Um changelog por issue e data (modelo: `ChangeLog_Template.md`) |
| `Docs/` | Evidências por issue (prints, vídeos, relatórios) |
| `Dailys/` | Modelo de daily |

## Regras

- Desenvolve e testa no `iagenticshmg`. Outros ambientes só com OK do Ronaldo. `cvh` é produção de cliente: não tocar.
- Backup do Maestro antes de publicar; regressão antes de publicar.
- Toda alteração é registrada no `memory.md` no mesmo dia.
- Nunca versionar chaves, tokens ou `.env*`.
- Branch por issue (`iag-NNN-assunto`) com PR para a `main`.
