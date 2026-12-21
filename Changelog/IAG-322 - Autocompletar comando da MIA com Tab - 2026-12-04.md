# Changelog
Entrega: IAG-322, MIA, tecla Tab autocompleta o comando no chat.
Ambiente: homologação `iagenticshmg`, Maestro 8533 (NEXO, bloco `PARSE_External_MiniApp`). A produção (8238) não foi alterada.
## [Unreleased] - 2026-12-04
Publicado no hmg.
### Added
- Com o menu de comandos aberto (ao digitar `/`), o Tab completa o campo com o comando marcado, sem enviar. Sem mexer nas setas, usa o primeiro da lista (ex.: `/sp` + Tab vira `/spend `).
- Com ↑ ↓, o Tab completa o comando marcado.
- No detalhe do comando (variações), o Tab completa com a primeira variação que continua o que foi digitado (ex.: `/spend ar` + Tab vira `/spend area TI 30d`; `/rc R` + Tab vira `/rc RC-`).
- Funciona no chat da tela inicial e no chat flutuante.
- Prints e vídeo: `Docs/IAG-322 - Autocompletar comando da MIA com Tab - 2026-12-04/`.
### Changed
- A dica no rodapé do menu fala do Tab.
- Ajuda do `/spend` no menu de comandos atualizada com os filtros da IAG-321: menu de filtros, `/spend tudo`, `/spend ti`, `/spend area`, `/spend categoria` e as listas.
### Fixed
- Nenhuma correção nesta entrega.
### Removed
- Nada removido.
## Observações
- Enter continua enviando e Esc continua fechando o menu.
- Com o menu fechado, com texto sem `/`, ou com Shift+Tab, o Tab segue o comportamento normal do navegador.
- Testado na prévia local (casca real do hmg com a mudança só no navegador de teste, nos dois chats, 0 falhas) e na tela real do hmg depois de publicar.
- Backup antes de publicar: `mia-tab/backups/8533-antes-20261204T105814.json`.
- Pendente: levar para a produção (8238).
