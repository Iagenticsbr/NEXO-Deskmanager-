Assunto: [Suporte Desk Manager] Tabela de Maestro "Nexo_RFQ_Compras" (000003) sumiu do painel após edição de schema via API

Prezado suporte Desk Manager,

Estamos reportando um incidente ocorrido em um dos nossos ambientes (Nexo /
Desk Manager) envolvendo uma tabela de Maestro que ficou inacessível pelo
painel após uma edição de schema feita via API.

## Resumo

- **Tabela afetada:** `Nexo_RFQ_Compras`
- **Código/Chave da tabela:** `000003`
- **Data do incidente:** 28/09/2026
- **Status atual:** dados intactos, mas tabela sem visibilidade no painel e
  sem acesso direto via API.

## O que aconteceu

Durante uma implementação em um dos nossos Maestros, o schema da tabela
`Nexo_RFQ_Compras` (código `000003`) foi editado via API
(`PUT /TablesCMaestro`, `Menu=TablesCMaestro`) para adicionar uma nova coluna
(Campo54). Imediatamente após essa edição:

1. A tabela **desapareceu do menu "Tables"** do painel do Desk Manager.
2. O acesso **direto** via API (`POST /TablesMaestro3/lista`) passou a
   retornar o erro: `{"erro":"Este método não pode ser acessado diretamente."}`.

A alteração de schema foi **revertida** (a tabela voltou a ter exatamente as
28 colunas originais, Campo26 a Campo53, como antes da edição), porém o
sumiço no painel e o bloqueio de acesso direto **persistiram** mesmo após a
reversão.

## Verificações já realizadas por nós (a tabela está íntegra)

- A tabela **continua existindo**: aparece normalmente em
  `POST /TablesCMaestro/lista`, com o retorno
  `{"Chave":"000003","Titulo":"Nexo_RFQ_Compras","TRegs":"12"}`.
- Os **12 registros** (RFQs) presentes na tabela estão intactos, sem perda de
  dados.
- Os Maestros que utilizam essa tabela em produção (chaves 8195, 8495 e 8451)
  continuam lendo e gravando registros normalmente através do caminho de
  produção (webhook interno com access_token de Cron) — **o fluxo funcional
  não foi interrompido**, apenas a visibilidade/acesso administrativo.
- Comparamos o schema (`TTableCMaestro`, `TPerms`, `TColunas`) dessa tabela
  com o de outra tabela equivalente que aparece normalmente no painel
  (`Nexo_RC_Compras`, código `000001`) e não encontramos nenhuma flag ou
  configuração diferente que justifique o sumiço — as únicas diferenças são
  Chave/ID/Título/Anexo, que são esperadas.
- Fizemos um teste de controle criando e depois apagando uma tabela nova via
  API: a mudança refletiu **imediatamente** no painel. Isso indica que o
  problema é específico à **edição de schema** da tabela `000003`, e não um
  atraso de indexação geral.

## Impacto

- **Cosmético/operacional no painel administrativo:** a tabela não aparece
  mais no menu "Tables" e o acesso direto via API externa
  (`/TablesMaestro3/lista`) está bloqueado.
- **Produção não afetada:** o fluxo dos Maestros que dependem dessa tabela
  continua funcionando normalmente via webhook interno.

## Solicitação

Como medida de contorno, migramos os dados para uma tabela nova
(`Nexo_RFQ_Compras_v2`) e redirecionamos os Maestros para usá-la, para não
depender da tabela `000003` enquanto o problema não é resolvido. Ainda assim,
gostaríamos de solicitar ao suporte:

1. Identificar a causa do bloqueio de acesso direto e do sumiço no painel
   após edição de schema via API nesse tipo de tabela.
2. Reindexar/restaurar a visibilidade da tabela `Nexo_RFQ_Compras` (000003)
   no painel, já que ela continua existindo com os 12 registros originais
   intactos.
3. Caso a restauração não seja possível, confirmar se é seguro descontinuar
   formalmente essa tabela (ela não está mais em uso pelo fluxo em produção
   desde a migração de contorno feita por nós).

Ficamos à disposição para fornecer qualquer log, print ou detalhe adicional
que ajude na investigação.

Atenciosamente,
[seu nome]
