# Changelog

Entrega: IAG-318, report da cotação em PDF no Dossiê da RFQ do Nexo.
Ambiente: homologação `iagenticshmg`, Maestro 8531 (RFQ Agent). A produção não foi alterada.

## [Unreleased] - 2026-12-02

Publicado no hmg.

### Added
- Botão **Baixar report (PDF)** no topo do Dossiê da RFQ, ao lado de "Atualizar".
- O PDF tem de 1 a 2 páginas e traz:
  - dados da cotação (item, quantidade, categoria, centro de custo, requisitante, gestor, aprovador de compras, datas, valor estimado);
  - resultado e saving (convidados e respostas, propostas, menor e maior preço, vencedora, valor final, saving na negociação e saving contra o estimado);
  - tabela de propostas, com a vencedora em destaque;
  - rodadas de negociação;
  - parecer técnico do requisitante;
  - trilha de aprovações e eventos (aprovação da RC, convites, respostas, negociação, aprovação da cotação e OC).
- RFQ com vários itens (pacote): o PDF junta todos os itens, com a tabela "Itens da cotação" e os totais do pacote.
- Vídeo do botão funcionando: `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-02/IAG-318 - Report da cotacao em PDF - 2026-12-02 - video.mp4`.
- Exemplos com dados do hmg: `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-02/`.
- Scripts de publicação, teste e prévia: `Nexo Skills Desk/deskskills/_revisao/iag318_rfq_pdf/`.

### Changed
- Nada existente no Dossiê mudou. Só foram acrescentados o botão e o gerador do PDF.

### Fixed
- Nenhuma correção nesta entrega.

### Removed
- Nada removido.

## Observações
- Testado com 4 cotações reais do hmg, sem gravar nada: completa (2 páginas), simples (1), pacote com 3 itens (1) e cotação com 8 rodadas (1).
- O PDF é gerado no navegador. Se a biblioteca de PDF não carregar (sem internet), a tela avisa.
- Pendente do escopo: marca do cliente (hoje sai com as cores do Nexo, porque não existe configuração de logo), envio por e-mail e publicação na produção (Maestro 8195).
