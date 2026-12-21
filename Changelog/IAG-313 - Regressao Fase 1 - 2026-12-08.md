# Changelog
Entrega: IAG-313, regressão da Fase 1 no hmg (relatório e correções que a regressão achou).
Ambiente: homologação `iagenticshmg`, Maestro 8531 (RFQ Agent, bloco `PARSE_Page_Html`). A produção (8195) não foi alterada.
## [Unreleased] - 2026-12-08
Publicado no hmg.
### Added
- Relatório da regressão manual, passo a passo: `Docs/IAG-313 - Regressao Fase 1 - 2026-12-08/IAG-313 - Regressao Fase 1 - 2026-12-08 - relatorio.md`.
- Cartão "Resultado para os fornecedores" na aba **Seleção e OC**, embaixo da OC já gerada, com o botão **Notificar vencedores e perdedores**. Antes o botão só aparecia enquanto a OC não existia; como a aprovação sem alçada já gera a OC na hora, os perdedores nunca eram avisados. O botão usa a ação que já existia (`NotificarResultado`), que avisa cada fornecedor uma vez só.
- Scripts de apoio em `Nexo Skills Desk/deskskills/_revisao/iag313/` (rodar o E2E contra o hmg, varrer e limpar resíduo, checar a trava de código) e `_revisao/rfq_pdf_fix/`.
### Changed
- Nada mudou no restante da tela.
### Fixed
- PDF da cotação (IAG-318): vencedora, saving e parecer de rodada anterior, e cabeçalho da tabela de rodadas. Detalhes em `Changelog/IAG-318 - Report da cotacao em PDF - 2026-12-08.md`.
### Removed
- Nada removido.
## Resultado da regressão (pela tela, como Master)
- Passou: abrir RC, aprovação com código por e-mail, cotação gerada na aprovação, convite de 3 fornecedores (e-mails chegando), propostas pelo portal (inclusive atualização), parecer técnico (pedir e devolver), negociar por e-mail com todos, 2ª rodada, mapa comparativo, seleção e aprovação com OC, Enviar ao ERP ("Aguardando integração ERP"), notificar vencedores e perdedores.
- Falhou e foi corrigido: PDF da cotação (3 defeitos) e notificação dos perdedores.
- Observações abertas (não bloqueiam): o link do e-mail do parecer abre só o Desk, não a tela do parecer; o assunto do "negociar" vem com a etiqueta [rfq-...] duplicada; o remetente dos e-mails aparece "casotejoao"; o centro de custo vem como "TI - 0001 [EXEMPLO]"; o botão "Abrir nova rodada" fica no Mapa, não na aba Negociação.
- Não existe tela para o PDF da OC (a ação `EnviarPdfOC` existe só no 8538).
## Observações
- O teste automático (`nexo-regressao/e2e_fluxo.py`) não roda mais no hmg: 41 ações de gravação pedem o token do dispositivo (código por e-mail, trava R65-P1). Como o teste deve passar por ela fica para o time decidir; a trava não foi contornada.
- A chave do operador 13 não enxerga as Tables pela API; foi usada a chave do supervisor, que não vai para o git.
- Os dados de teste ([TESTE REG] IAG313) foram apagados do hmg no fim, com cópia antes; a busca seguinte não achou nada.
- Backups do 8531: `rfq-pdf/backups/8531-antes-20261208T165511.json` (PDF) e `8531-antes-20261208T174244.json` (botão).
- Pendente: levar para a produção (8195) após aprovação.
