# Changelog
Entrega: IAG-321, MIA, menu de filtros do `/spend` (período, solicitante, área e categoria).
Ambiente: homologação `iagenticshmg`, Maestro 8545 (Nexo - Central de Compradores, ação `MiaComando`). A produção (8784) não foi alterada.
## [Unreleased] - 2026-12-04
Publicado no hmg.
### Added
- `/spend` sozinho (e `/mia spend`) mostra os filtros em cartões clicáveis: **Geral**, **Por período**, **Por solicitante**, **Por área** e **Por categoria**.
- **Por período** abre atalhos: últimos 30 dias, últimos 90 dias, este mês, mês passado, trimestre atual e este ano.
- **Por solicitante**, **Por área** e **Por categoria** listam as opções do escopo de quem pergunta, com o total e o número de RCs (até 12, das maiores para as menores). Clicar numa opção mostra o spend só dela.
- Filtro por área (centro de custo da RC, o mesmo critério do "uso por área" do Painel do Gestor) e por categoria:
  - `/spend area TI`, `/spend area TI 30d`, `/spend ano area facilities`, `/spend centro de custo facilities`;
  - `/spend categoria hardware`, `/spend categoria ti mes`;
  - `/spend usuario rodrigo` filtra só pelo solicitante.
- `/spend area`, `/spend usuario` e `/spend categoria` aceitam período (ex.: `/spend area 30d` lista as áreas dos últimos 30 dias).
- A resposta mostra o filtro no cabeçalho ("período: ... · área: ..." / "categoria: ...").
- `/ajuda` e `/mia` explicam os filtros novos.
- Prints e vídeo: `Docs/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-04/`.
### Changed
- `/spend` e `/mia spend` sem nada mostram o menu de filtros. O spend geral fica no cartão **Geral** ou em `/spend tudo`.
- `/spend` _texto_ sem palavra-chave procura primeiro no nome do solicitante, depois na área (centro de custo), depois na categoria. Ex.: `/spend ti` traz as áreas de TI.
- Nome do solicitante, área e categoria casam pelo começo das palavras, sem acento (`ti` casa com "TI-E2E", mas não com "Facilities").
- Quando nada é encontrado, a resposta lista os solicitantes, as áreas e as categorias disponíveis no escopo.
### Fixed
- `/spend ti` (e outros textos curtos) casava com o e-mail de todo mundo, porque "ti" está em `@iagenticsbr.com`. Agora o e-mail só entra na busca quando o texto tem `@` (ex.: `/spend @rodrigo`).
### Removed
- Nada removido.
## Observações
- Os outros comandos continuam iguais: `/spend 30d`, `/spend rodrigo`, `/spend rodrigo 30d`, `/spend setembro rodrigo`, `/spend @ana`, `/mia spend 90 dias` dão o mesmo resultado de antes.
- O menu usa o bloco de cartões que o chat do NEXO já desenha (tipo `insights`); o front do NEXO (8533) não foi alterado.
- A permissão não mudou: as listas e o spend só mostram RCs que a pessoa já via.
- Testado com dados de teste (comandos antigos iguais e casos novos) e na tela real do hmg (vídeo e 9 prints).
- Pendente: levar para a produção (8784).
