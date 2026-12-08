# Comentário para a IAG-313

Regressão Fase 1 feita no hmg em 08/12/2026, pela tela (o teste automático parou na confirmação por código nova; como ele deve passar nela fica para o time decidir).

Passou: abrir RC, aprovação com código por e-mail, cotação gerada na aprovação, convite de 3 fornecedores (e-mails chegando), propostas pelo portal (inclusive atualizar), parecer técnico (pedir e devolver), negociar por e-mail com todos, 2ª rodada, mapa comparativo, seleção e aprovação com geração da OC, Enviar ao ERP ("Aguardando integração ERP", o hmg não tem ERP configurado).

Falhou:
- PDF da cotação: vencedora "ainda não escolhida" com OC gerada, parecer de rodada anterior não aparecia, cabeçalho da tabela quebrando. Corrigido e publicado no hmg na IAG-318.
- Notificar vencedores e perdedores: o botão só aparece antes da OC existir, e a aprovação já gera a OC na hora. Os perdedores nunca são avisados. Fica para depois.

Observações: o link do e-mail do parecer abre só o Desk (não a tela do parecer); o assunto do "negociar" vem com a etiqueta [rfq-...] duplicada; o remetente dos e-mails aparece "casotejoao"; o botão "Abrir nova rodada" fica no Mapa e não na aba Negociação.

Não testado: PDF da OC.

Relatório, PDF e prints: `Docs/IAG-313 - Regressao Fase 1 - 2026-12-08/`. Os dados de teste ([TESTE REG] IAG313) continuam no hmg até a correção da notificação.

# Comentário para a IAG-318

Correções no PDF da cotação achadas na regressão da IAG-313, publicadas no hmg (08/12/2026):
- Vencedora e saving: quando a proposta não está marcada como vencedora, o PDF usa o fornecedor e o valor da OC.
- Parecer técnico: procura também nas rodadas anteriores e mostra de qual rodada é.
- Tabela de rodadas: sem quebra de palavra no cabeçalho; rodada antiga aparece "Guardada no histórico".

Changelog, prints e vídeo: `Changelog/IAG-318 - Report da cotacao em PDF - 2026-12-08.md` e `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-08/`.
