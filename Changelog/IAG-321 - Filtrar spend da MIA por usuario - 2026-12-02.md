# Changelog

Entrega: IAG-321, MIA, comando `/spend` com filtro por usuário (solicitante).
Ambiente: homologação `iagenticshmg`, Maestro 8545 (Nexo - Central de Compradores, ação `MiaComando`). A produção (8784) não foi alterada.

## [Unreleased] - 2026-12-02

Publicado no hmg.

### Added
- `/spend` e `/mia spend` aceitam o nome ou o e-mail de um solicitante, junto com o período, em qualquer ordem:
  - `/spend rodrigo`: todas as RCs de quem tem "rodrigo" no nome;
  - `/spend rodrigo bueno`: só esse solicitante;
  - `/spend rodrigo 30d` ou `/spend 30d rodrigo`: usuário + período;
  - `/spend setembro rodrigo`, `/mia spend 90 dias ana`: os períodos de antes continuam valendo;
  - `/spend ralves@empresa.com`: pelo e-mail.
- A resposta mostra o filtro no cabeçalho ("período: ... · solicitante: ..."). Totais, gráficos, OCs e fornecedores passam a considerar só as RCs desse solicitante.
- Se a pessoa não for encontrada, a MIA avisa e lista os solicitantes disponíveis no escopo de quem perguntou.
- `/ajuda` e `/mia` explicam o novo filtro.
- Prints e vídeo: `Docs/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-02/`.

### Changed
- Nada muda para quem usa `/spend` sem usuário: os comandos antigos dão o mesmo resultado.

### Fixed
- Nenhuma correção nesta entrega.

### Removed
- Nada removido.

## Observações
- A permissão não mudou: quem é só solicitante continua vendo apenas as próprias RCs. Pedir o spend de outra pessoa responde que ela não está no seu escopo.
- Testado com dados de teste (comandos antigos iguais, 10 casos novos) e na tela real do hmg.
- Pendente: levar para a produção (8784).
