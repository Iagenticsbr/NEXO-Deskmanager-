# Incidente — Nexo_RFQ_Compras (000003) sumiu do menu do painel

Data: 2026-09-28

## O que aconteceu
Durante a implementação da IAG-42, a tabela `Nexo_RFQ_Compras` (código `000003`)
teve o schema editado via API (`PUT /TablesCMaestro`, `Menu=TablesCMaestro`) para
adicionar uma coluna de snapshot (Campo54). Após essa edição:
- A tabela **sumiu do menu Tables** do painel do Desk Manager.
- O acesso **direto** via API (`POST /TablesMaestro3/lista`) passou a retornar
  `{"erro":"Este método não pode ser acessado diretamente."}`.

A ampliação foi **revertida** (voltou às 28 colunas originais Campo26–53), mas o
sumiço no painel e o bloqueio de acesso direto **persistiram**.

## O que foi verificado (a tabela está íntegra)
- A tabela EXISTE: aparece em `POST /TablesCMaestro/lista` como
  `{"Chave":"000003","Titulo":"Nexo_RFQ_Compras","TRegs":"12"}`.
- Os 12 registros (RFQs) estão intactos.
- Os Maestros (8195, 8495, 8451) leem e gravam a tabela normalmente pelo caminho
  de produção (webhook + access_token do Cron) — o fluxo funcional NÃO parou.
- Comparação do schema (`TTableCMaestro`, `TPerms`, `TColunas`) com a tabela
  `Nexo_RC_Compras` (000001, que aparece no painel) não revelou nenhuma flag
  diferente que explique o sumiço (só Chave/ID/Titulo/Anexo diferem, o esperado).
- Teste de controle: criar e apagar uma tabela nova via API refletiu no painel
  IMEDIATAMENTE. Logo, o problema é específico da EDIÇÃO de schema da 000003.

## Impacto
- Apenas cosmético/operacional no painel: a tabela não aparece no menu e o acesso
  direto via API externa está bloqueado.
- Produção (fluxo dos Maestros) NÃO afetada.

## Texto sugerido para o chamado ao suporte Desk Manager
> A tabela de Maestro `Nexo_RFQ_Compras` (código 000003) sumiu da listagem do menu
> Tables do painel após uma edição de schema via API (`PUT /TablesCMaestro`).
> A tabela continua existindo (aparece em `/TablesCMaestro/lista` com 12 registros)
> e é lida/gravada normalmente pelos Maestros, mas não aparece no painel e o acesso
> direto via `/TablesMaestro3/lista` retorna "Este método não pode ser acessado
> diretamente". Uma reversão do schema (voltar às colunas originais) não resolveu.
> Solicitamos a reindexação/restauração da visibilidade dessa tabela no painel.

## Backups
- Schema original (28 colunas): `backups/IAG-42-TABLE3-20260928T155624/schema-000003.json`
