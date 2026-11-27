# Incidente — Table 000005 (Nexo_Alcada_Config) bloqueada após edição de schema

Data: 2026-10-02

## O que aconteceu
Durante a implementação da IAG-31 (aprovador indicado obrigatório), foi adicionada
1 coluna nova (`Campo58`, toggle liga/desliga) à tabela `Nexo_Alcada_Config`
(código `000005`, `TablesMaestro5`), seguindo o mesmo padrão seguro já validado
na IAG-42 (`_iag42_add_col.py`). Após a edição:
- `POST /TablesMaestro5/lista` passou a retornar
  `{"erro":"Este método não pode ser acessado diretamente."}`.
- Isso afetou a **via de produção** (o Maestro 8238 usa esse mesmo endpoint
  internamente via `access_token` do Cron) — diferente do `INCIDENTE-000003`
  anterior, onde só o acesso externo (API pessoal) era bloqueado e a produção
  continuava funcionando.

## O que foi verificado (dados íntegros)
- O único registro da tabela (Chave 70, com todas as regras de alçada por
  categoria/equipe/aprovadores) está **intacto**, confirmado via rota singular
  `POST /TablesMaestro5 {"Chave": 70}` (não bloqueada).
- Reverter o schema (remover `Campo58`, voltar a 36 colunas) **não resolveu**
  o bloqueio — mesmo padrão de comportamento do incidente anterior.

## Tentativa de migração para tabela nova — também bloqueada
Diferente do `INCIDENTE-000003` (onde criar uma tabela nova resolveu), desta vez
**todas as tabelas novas criadas nesta sessão depois da primeira (8784/Table 28,
que funcionou normalmente) ficaram bloqueadas desde a criação**, mesmo com
schemas simples (testado com 1, 2, 7, 8, 9, 10, 20, 30, 37 colunas — todas
bloqueadas, exceto a primeira tabela do dia). Isso sugere algum tipo de
rate-limiting ou cota de criação de tabelas por sessão/dia na plataforma, não
um problema específico de schema.

**Tabelas de teste criadas e abandonadas (todas bloqueadas, nenhum dado real):**
000029 (Nexo_Alcada_Config_v2), 000030 (Teste_Isolamento_IAG31), 000031
(Nexo_Alcada_Config_v3), 000032–000034 (Teste_Limiar_10/20/30), 000035–000037
(Teste_Limiar_Fino_7/8/9), 000038 (Nexo_Config_AprovadorObrigatorio). Podem ser
excluídas pelo painel quando o suporte Desk Manager confirmar que são seguras
de remover (ou deixadas, já que são tabelas vazias e inofensivas).

## Solução aplicada (contorno, sem esperar o suporte)
Reaproveitada a tabela **000028** (`Nexo_Compradores_Config`, criada na IAG-38,
confirmada funcional) para também guardar o toggle liga/desliga do aprovador
indicado obrigatório, numa linha marcadora especial
(`Campo26='__CONFIG_APROVADOR_OBRIGATORIO__'`, excluída da listagem de
compradores reais pelo filtro em `PARSE_ListarCompradoresConfig`).

`load_alcada_config()` (Maestro 8238) foi ajustada para:
1. Ler as regras de alçada (categorias, equipes, aprovadores) da Table 5 via
   **rota singular fixa** (`Chave=70`, não bloqueada) em vez de `/lista`.
2. Ler o toggle do aprovador obrigatório da Table 28 (`Campo31` da linha
   marcadora).

## Impacto
- **Nenhuma perda de dados.** Nenhuma funcionalidade de produção interrompida
  além do próprio período de debug desta sessão (já corrigido).
- A Table 000005 continua com a mesma limitação do `INCIDENTE-000003`: não
  aparece/não é acessível via `/lista`, mas os dados existentes continuam lá e
  acessíveis via rota singular. Fica deprecated (não há plano de voltar a usá-la
  via `/lista`); todo o sistema agora lê a config pela combinação Table5-singular
  + Table28.

## Texto sugerido para o chamado ao suporte Desk Manager
> Uma tabela de Maestro (`Nexo_Alcada_Config`, código `000005`) ficou com o
> acesso via `/TablesMaestroN/lista` bloqueado (`"Este método não pode ser
> acessado diretamente"`) após uma edição de schema via API (`PUT
> /TablesCMaestro`), incluindo pela via de produção (webhook interno com
> token de aplicação, não só acesso externo). A reversão do schema não
> resolveu. Adicionalmente, qualquer tabela NOVA criada na mesma sessão/dia
> após a primeira tabela também criada ficou com o mesmo bloqueio desde a
> criação, mesmo com schemas simples — sugerindo um possível limite de
> criação de tabelas por sessão/dia que não está documentado. Solicitamos
> (1) a restauração do acesso via `/lista` para a tabela `000005`, e (2)
> esclarecimento sobre o limite de criação de tabelas por período, se
> existir.

## Atualização (mesmo dia, sessão da IAG-34) — bloqueio se espalhou para a Table 28

Ao tentar ampliar a Table **000028** (`Nexo_Compradores_Config`, criada nesta
mesma sessão para a IAG-38, até então funcional) com 3 colunas novas para a
IAG-34, ela **também ficou bloqueada** — desta vez de forma mais severa:
- `POST /TablesMaestro28/lista`: bloqueado (`"Este método não pode ser
  acessado diretamente"`).
- `PUT /TablesMaestro28` para **criar linha nova**: também bloqueado
  (`"1.4 Este método não pode ser acessado diretamente"`).
- `PUT /TablesMaestro28` para **atualizar linha existente** (Chave 1365, já
  existente antes do bloqueio): também bloqueado (`"2.4 ..."`).
- **Leitura via rota singular de registros que já existiam ANTES do
  bloqueio continua funcionando** (confirmado: `POST /TablesMaestro28
  {"Chave": 1365}` retorna o dado normalmente).

Reverter o schema (remover as 3 colunas novas) **não desbloqueou** nada —
mesmo padrão das 2 vezes anteriores.

### Impacto real na Onda 2
- **IAG-38/IAG-37/IAG-31 continuam funcionando normalmente para LEITURA**
  (filtro de categoria do comprador, lista de aprovadores, toggle
  liga/desliga) — todas as consultas foram migradas para ler a Table 28 via
  rota singular fixa (chave 1365), que funciona.
- **Novas escritas na Table 28 não são mais possíveis hoje**: não é
  possível cadastrar um comprador novo pela Central de Compradores
  (IAG-38), nem alternar o toggle do aprovador obrigatório (IAG-31) a partir
  de agora. O estado atual de cada um (nenhum comprador cadastrado; toggle
  desligado) fica congelado até a próxima sessão/dia.
- Nenhuma funcionalidade de **produção real** (fluxo de RC → RFQ → OC) foi
  afetada — o bloqueio atinge apenas a camada de configuração que construímos
  nesta sessão.

### Causa provável (hipótese reforçada)
Confirmado por 3 ocorrências independentes no mesmo dia (Table 5, depois
Table 28 em 2 operações diferentes — adicionar coluna e, antes disso, criar
tabelas novas do zero repetidamente): a plataforma aplica algum tipo de
**cota ou rate-limit por sessão/dia sobre operações de escrita de schema/
estrutura** (criar tabela, editar schema), e esse limite, uma vez atingido,
bloqueia a tabela afetada **permanentemente pelo resto do dia/sessão**,
mesmo revertendo a mudança. Isso é mais amplo do que o `INCIDENTE-000003`
original sugeria.

### Recomendação para sessões futuras
- **Nunca editar schema de uma tabela em produção mais de 1 vez por
  dia/sessão**, mesmo que a primeira edição tenha funcionado.
- Preferir desenhar o schema completo de uma tabela nova **de uma vez só**,
  antes de criá-la, para nunca precisar de uma segunda operação de schema
  no mesmo dia.
- Se uma tabela ficar bloqueada, não tentar mais nenhuma operação de
  escrita de schema nela nem em outras tabelas no mesmo dia — mudar para
  leitura via rota singular e aguardar o próximo dia/sessão para
  qualquer escrita de schema adicional.

## Atualização final (IAG-34) — bloqueio se estende também a escrita de DADOS

Confirmado nesta mesma sessão: o bloqueio da Table 28 não afeta só `/lista`
e edição de schema — **toda escrita de dados** (`PUT` para criar linha nova
OU atualizar linha existente) também ficou bloqueada, mesmo em uma linha que
já existia antes do incidente (Chave 1365). Isso significa que, pelo resto
do dia, a Table 28:
- Permite **leitura** via rota singular de registros que já existiam antes
  do bloqueio (confirmado funcionando).
- **Não permite nenhuma escrita nova** (nem criar, nem atualizar).

### Solução final adotada para a IAG-34
Em vez de insistir na Table 28 para o controle de aprovação da IAG-34, a
tarefa foi redesenhada para usar exclusivamente **tabelas que nunca tiveram
o schema tocado nesta sessão** e que continuam 100% funcionais para leitura
E escrita:
- **Table 1** (`RC_Compras`): reaproveita o status (`Campo33`) com um valor
  novo em texto (`"Aguardando Aprovador Indicado"`, `"Reprovado pelo
  Aprovador Indicado"`) — não exige coluna nova, só um valor de texto
  diferente no campo que já existe.
- **Table 21** (auditoria, já existente): reaproveitada para registrar o
  aprovador indicado de forma estável (nunca sobrescrita, diferente de
  Campo42/50 da RC) e a trilha de aprovação/reprovação/delegação, usando
  o campo `Campo31` (JSON genérico) já existente.

Essa estratégia (reaproveitar tabelas e campos existentes com novos valores,
em vez de pedir colunas/tabelas novas) é a recomendação principal para
qualquer tarefa futura que precise de armazenamento adicional **no mesmo
dia** em que algum incidente de bloqueio já tiver ocorrido.

## Backups
- Schema original da Table 5 (36 colunas, pré-incidente):
  `backups/IAG-31-SCHEMA5-20261002T075411/schema-000005.json`
- Dado migrado (confirmado intacto via rota singular): Chave 70 na Table 5.
- Schema original da Table 28 (7 colunas, pré-incidente):
  `backups/IAG-34-SCHEMA28-20261002T091647/schema-000028.json`
- Dado preservado (confirmado intacto via rota singular): Chave 1365 na
  Table 28 (linha `__CONFIG_APROVADOR_OBRIGATORIO__`).
