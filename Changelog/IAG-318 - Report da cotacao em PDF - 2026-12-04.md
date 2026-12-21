# Changelog
Entrega: IAG-318, report da cotação em PDF, logo da IAgentics no cabeçalho.
Ambiente: homologação `iagenticshmg`, Maestro 8531 (RFQ Agent, bloco `PARSE_Page_Html`). A produção (8195) não foi alterada.
## [Unreleased] - 2026-12-04
Publicado no hmg.
### Added
- Logo da IAgentics (degradê azul → roxo) no canto esquerdo do cabeçalho do PDF. A logo vai embutida no script do PDF (600 px, ~22 KB), sem depender de arquivo externo.
- Prints e vídeo: `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-04/`.
### Changed
- Cabeçalho: "Report da cotação" e o código da RFQ passaram para a direita; a linha com RC, status, rodada e data desceu para não encostar na logo.
- Rodapé: "IAgentics | Nexo - RFQ-...".
### Fixed
- Nenhuma correção nesta entrega.
### Removed
- Logo do cliente fora do escopo: o sistema não guarda a logo do cliente.
## Observações
- O resto do report (dados, resultado e saving, propostas, rodadas, parecer, trilha) não mudou.
- A página do 8531 já tinha sido alterada por outra entrega depois da IAG-318; a mudança foi aplicada em cima da versão atual, sem desfazer nada.
- Na primeira publicação saiu a logo azul clara (arquivo trocado); republicado em seguida com a logo em degradê.
- Testado com cotações reais do hmg (2 páginas e pacote com 3 itens), só leitura, pela página publicada.
- Backups: `rfq-pdf/backups/8531-antes-20261204T144037.json` (antes da logo) e `8531-antes-20261204T144409.json` (antes da correção).
- Pendente: envio do PDF por e-mail; levar para a produção (8195).
