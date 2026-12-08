# Changelog
Entrega: IAG-318, report da cotação em PDF, correções achadas na regressão da IAG-313.
Ambiente: homologação `iagenticshmg`, Maestro 8531 (RFQ Agent, bloco `PARSE_Page_Html`, só o script do PDF). A produção (8195) não foi alterada.
## [Unreleased] - 2026-12-08
Publicado no hmg.
### Added
- Prints e vídeo: `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-08/`.
### Changed
- Tabela "Rodadas de negociação": cabeçalhos curtos (Conv., Resp., Prop.) e larguras fixas; rodada antiga sem OC aparece "Guardada no histórico" em vez de "Em andamento".
- O título do parecer mostra a rodada quando ele vem de uma rodada anterior (ex.: "Parecer técnico do requisitante (Rodada 1)").
### Fixed
- Vencedora "ainda não escolhida" com vencedor e OC já gerados: quando a proposta não tem status "vencedora" (a seleção atual grava nos eventos de seleção), o PDF usa o fornecedor da OC da linha; o total vem do valor da OC e o saving volta a aparecer. Na tabela de propostas aparece "Vencedora (OC)".
- "Não foi solicitado parecer técnico" quando o parecer foi pedido em outra rodada: o PDF procura o parecer na rodada atual e, se não houver, nas anteriores (mais recente primeiro).
- Cabeçalhos da tabela de rodadas quebrando no meio da palavra ("Rodad a", "Convidado s").
- Faltava espaço entre o resultado do parecer e o "por ..." ("Aprovadopor").
### Removed
- Nada removido.
## Observações
- Testado com dados reais do hmg, só leitura: a cotação da regressão (RFQ-R2-70A7F6F1EAF740E3-01, 2 rodadas, parecer na rodada 1, OC gerada) e um pacote antigo com 3 itens e vencedora marcada na proposta (RFQ-D67D8B41BC1AB6F9-01), que saiu igual ao de antes.
- A página do 8531 tinha recebido outra entrega depois da logo; o script do PDF estava igual ao publicado e a correção foi aplicada em cima da versão atual.
- Backup antes de publicar: `rfq-pdf/backups/8531-antes-20261208T165511.json`.
- Pendente: envio do PDF por e-mail; levar para a produção (8195).
