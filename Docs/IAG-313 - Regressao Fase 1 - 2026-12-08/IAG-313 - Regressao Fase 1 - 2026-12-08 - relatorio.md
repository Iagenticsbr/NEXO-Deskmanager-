# IAG-313 - regressão manual no hmg (iniciada 2026-12-07)

Pela tela do Nexo hmg, como Marcos (Master), digitando o código do e-mail quando pedido.
Marca em todo dado de teste: **[TESTE REG] IAG313** (para limpar no fim).
Fornecedores de teste: marcos.farinha+forn.a@iagenticsbr.com, +forn.b, +forn.c.
Configurações globais (aprovação do gestor, faixas de alçada): NÃO mexer.
Depois de cada passo: print + conferência pela API (só leitura).

| # | Passo | Resultado | Obs |
|---|---|---|---|
| 1 | Abrir RC pela tela "Nova requisição" | OK | RC-70A7F6F1EAF740E3-01 (PAC-70A7F6F1EAF740E3), T1 status Aberto, R$ 10.000 un x 2 = 20.000; e-mail de criação chegou. Obs: CC gravado "TI - 0001 [EXEMPLO]" |
| 2 | Aprovar a RC (fila de RCs) | OK | Status Aprovado, evento Aprovacao na T21; código do e-mail pedido e aceito (trava R65 OK); e-mail de aprovação chegou |
| 3 | Gerar a cotação (RFQ) - pede código | OK (automático) | A aprovação já gerou RFQ-70A7F6F1EAF740E3-01 (T26) + snapshot da config (T25) |
| 4 | Setup + convidar 3 fornecedores | OK | 3 convites na T6 (status Convidado, com token) + trilha convite/envio_rfq na T10; 3 e-mails chegaram (18:20-18:21 UTC). Obs: remetente aparece como "casotejoao" (conta RC_SMTP do hmg); nome do Forn A ficou "Forn A:" (digitação) |
| 5 | Propostas pelo portal (link do e-mail): A e B respondem, C não | OK | T7: A 9.500/un, 10 dias, 30 dias (atualizada pelo portal; mesma linha, histórico do preço anterior guardado em Campo44) e B 9.800/un, 7 dias, 30 dias; T6 A/B "Respondido", C "Convidado"; trilha "Proposta registrada/atualizada pelo portal" na T10. Validade 31/12/2026 aceita |
| 6 | Pedir parecer técnico ao requisitante | parte 1 OK | Pedido gravado (T21 ParecerSolicitado, vence 14/12/2026) e e-mail chegou. Obs: o botão do e-mail leva só para https://iagenticshmg.desk.ms (tela de prefixo/início do Desk), não direto ao parecer; o requisitante precisa achar "Parecer técnico" no menu do Nexo. Melhorar (link direto). Parte 2 OK: devolvido "Aprovado" com comentário (T21 ParecerDevolvido 18:59); não pediu código de novo (dispositivo já confirmado no passo 2) |
| 7 | "Negociar por e-mail com todos" | OK | 3 e-mails (A, B e C) e 3 registros "negociacao" na T10 (19:03 UTC). Por desenho o botão manda para TODOS os convidados ("com todos (3)"), inclusive quem não respondeu (C). Obs: assunto chega com a etiqueta duplicada "[rfq-RFQ-...] [rfq-RFQ-...] Re: Cotação..." |
| 8 | Abrir 2ª rodada | OK (parte 1) | Rodada 2 criada: RFQ-R2-70A7F6F1EAF740E3-01 (T26 + snapshot T25, 19:06 UTC). Por desenho começa vazia, sem convites nem e-mail ("Convide os fornecedores para iniciar"); rodada 1 fica guardada. Não pediu código (dispositivo já confirmado). Parte 2 OK: "+ Fornecedores da Rodada 1" + remover C; A e B convidados na R2 (T6, tokens novos, envio "rodada 2"); trilha "Rodada 1 guardada / Rodada 2 aberta" na T10; A respondeu R$ 9.200, 10 dias, 30 dias (T7); B "Convidado" |
| 9 | Mapa de cotação + seleção + aprovar cotação | mapa OK (rodada 1) | Mapa: A R$ 9.500 (total 19.000, "melhor preço"), B R$ 9.800 (total 19.600, "melhor prazo"), C vazio; insights da MIA coerentes (diferença R$ 600 a favor do A). Obs: aba Negociação só mostra as rodadas; o botão "Abrir nova rodada" fica no Mapa. Rodada 2 OK: vencedor Forn A (R$ 9.200 x 2 = 18.400); T21 SelecaoConcluida + SelecaoAprovada ("Sem regra de alcada descumprida", sem faixas no hmg); T26 R2 "Cotacao Aprovada"; trilha selecao + oc_gerada na T10. A aprovação já gerou a OC (passo 11 parte 1): OC-R2-70A7F6F1EAF740E3-01-F01, T11, status "OC Gerada". Não pediu código |
| 10 | Baixar report da cotação (PDF, IAG-318) | FALHA (3 defeitos) | iag313/report-RFQ-R2-70A7F6F1EAF740E3-01.pdf: logo, dados, rodadas (2) e trilha OK. Defeitos: (1) "Vencedora: ainda não escolhida" e proposta "Enviada", mas o A venceu e tem OC (o PDF procura status "vencedora" na proposta; a seleção da R2 fica nos eventos SELECAO/APROVSEL) -> sem saving; (2) "Parecer: não foi solicitado", mas foi pedido e aprovado na Rodada 1 (o PDF busca o parecer só pelo código da R2); (3) cabeçalhos da tabela de rodadas quebrando letra ("Rodad a", "Convidado s"). Menor: Rodada 1 aparece "Em andamento" (está guardada no histórico) |
| 11 | Gerar OC + Enviar ao ERP ("Aguardando integração ERP") + PDF da OC | OK | OC gerada na aprovação; "Enviar ao ERP" -> "Aguardando integracao ERP" / "Endpoint ERP nao configurado em Configuracoes RFQ" (esperado: hmg sem ERP). PDF da OC: não há botão na tela (a ação EnviarPdfOC existe só no 8538 e nenhuma tela chama) |
| 12 | Notificar vencedor e perdedores | FALHA | Botão "Notificar vencedores e perdedores" não aparece: a caixa só é desenhada quando `sel.concluida && !DOS.oc` (8531 PARSE_Page_Html), e no fluxo atual a aprovação sem alçada já gera a OC na hora -> com OC o botão nunca aparece. Sem eventos RESULTADO:RFQ-R2-... na T10/T21 e nenhum e-mail de resultado. Fornecedor perdedor (B) não é avisado. CORRIGIDO 2026-12-08 (8531 `IAG-313-NOTIF`: botão no cartão da OC): clique pela tela -> T10 ResultadoNotificado "ENVIADO" para Forn A e Forn B; e-mail chegou |
| 13 | Limpeza dos dados [TESTE REG] IAG313 | | |

## Resumo (rodada manual 1, 2026-12-08)
- OK: 1 RC, 2 aprovação (código do e-mail), 3 RFQ automática, 4 convites + e-mails, 5 propostas pelo portal (inclusive atualização), 6 parecer (pedir e devolver), 7 negociar com todos, 8 2ª rodada, 9 mapa + seleção + aprovação, 11 OC + Enviar ao ERP.
- FALHAS:
  - 10: PDF da cotação (IAG-318) mostra "ainda não escolhida" com vencedor e OC; não acha o parecer de rodada anterior; cabeçalho da tabela de rodadas quebrando.
  - 12: botão de notificar vencedores/perdedores some depois que a OC é gerada; perdedores não são avisados.
- Observações (não bloqueiam): link do e-mail do parecer abre só o Desk; assunto do "negociar" com etiqueta [rfq-...] duplicada; remetente dos e-mails "casotejoao"; centro de custo "TI - 0001 [EXEMPLO]"; botão "Abrir nova rodada" fica no Mapa, não na aba Negociação; Rodada 1 aparece "Em andamento" no PDF.
- Não testado: PDF da OC (EnviarPdfOC).
- Dados de teste ainda no hmg (marca [TESTE REG] IAG313), mantidos para conferir as correções.
