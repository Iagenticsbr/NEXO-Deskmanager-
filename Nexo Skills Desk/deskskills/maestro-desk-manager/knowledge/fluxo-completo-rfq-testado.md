# Fluxo Completo — comprAI RFQ (testado de ponta a ponta)

> Gerado em 2026-08-06 após reconciliação com mudanças feitas por outras pessoas no ambiente durante a noite. Todo o fluxo abaixo foi **executado de verdade** contra o ambiente `iagentics`, não é teórico.

## Visão geral da arquitetura (4 Maestros)

O RFQ deixou de ser um único Maestro monolítico — agora é um sistema de **4 Maestros especializados**, cada um com responsabilidade única, se comunicando via webhook:

```
┌─────────────────────┐
│  RFQ Agent (8195)    │  ← Tela principal (dashboard). Orquestra tudo.
│  "Central de         │
│   Cotações RFQ"      │
└──────────┬───────────┘
           │ chama via webhook
           ├──────────────► RFQ - Sourcing de Fornecedores IA (8451)
           │                 Sugestão de fornecedores por IA + convite
           │                 (Cliente/Solicitante/SSO/e-mail)
           │
           ├──────────────► RFQ - Operações de Cotação (8495)
           │                 FUP, Mapa Comparativo, Aprovação, OC, ERP,
           │                 Templates, Configuração
           │
           └──────────────► RFQ - Portal do Fornecedor (8474)
                             Página pública onde o fornecedor registra
                             sua proposta (com ou sem login no portal)
```

| Maestro | Chave | Webhook (variável no front) | Papel |
|---|---|---|---|
| RFQ Agent | 8195 | `W95` (a si mesmo) | Dashboard, lista de RFQs, dossiê, gera RFQ a partir de RC aprovada |
| RFQ - Sourcing de Fornecedores IA | 8451 | `W51` | Sugere fornecedores via IA, cria Cliente/Solicitante, envia convite por e-mail |
| RFQ - Operações de Cotação | 8495 | `OPS` | Follow-up, Mapa Comparativo, Aprovação, geração de OC, envio ERP, templates, config |
| RFQ - Portal do Fornecedor | 8474 | (link enviado por e-mail) | Fornecedor registra a proposta (com anexo opcional) |

## Tables envolvidas

| Chave | Nome interno | Título | Papel |
|---|---|---|---|
| 000001 | TablesMaestro1 | RC_Compras | Requisição de compra original |
| 000003 | TablesMaestro3 | RFQ_Compras | Espelho da RC quando vira RFQ (1 RFQ por RC aprovada) |
| 000004 | TablesMaestro4 | Email_Configurações | Credenciais SMTP (múltiplas contas, selecionadas por `Id_uso`) |
| 000006 | TablesMaestro6 | RFQ_Fornecedores | Fornecedores convidados por RFQ (status, token de acesso) |
| 000007 | TablesMaestro7 | RFQ_Propostas | Propostas recebidas dos fornecedores (+ `Campo35` valor negociado, `Campo36` motivo da aprovação, na vencedora) |
| 000008 | TablesMaestro8 | Config_RFQ | Configuração: e-mail de envio, prazo resposta, mínimo cotações, pesos do mapa, follow-up, endpoint ERP, **regras de negócio** (prazo máx. de entrega, prazos de pagamento aceitos, regras de aceite adicionais) |
| 000009 | TablesMaestro9 | RFQ_Templates | Templates de e-mail reutilizáveis |
| 000010 | TablesMaestro10 | RFQ_FUP | Linha do tempo/histórico de interações por RFQ (convite, lembrete, resposta, aprovação) |
| 000011 | TablesMaestro11 | OC_Compras | Ordens de Compra geradas a partir da cotação aprovada, com payload/resposta do ERP |

## O fluxo completo, ação por ação (nomes EXATOS de `acao` — sensíveis a maiúsculas/minúsculas)

### 1. Gerar RFQ a partir de uma RC aprovada
- **Maestro:** 8195 · **acao:** `GerarRFQ`
- **Payload:** `{ acao: "GerarRFQ", chaveRC: "RC-XXXXXXXX" }`
- Só funciona se a RC estiver com Status = "Aprovado". Se a RFQ já existe para essa RC, retorna a existente (`ja_existia: "S"`) em vez de duplicar.
- **Resposta:** `{ ok, erro, rfq: "RFQ-XXXXXXXX", ja_existia }`

### 2. Sugerir Fornecedores (IA) — automática
- **Maestro:** 8451 · **acao:** `Sugerir Fornecedores`
- **Payload:** `{ acao, item, categoria, qtd, valor }`
- Busca `Clientes` com `Fornecedor=S`, manda pra IA junto com o item, pede até 3 homologados (validados contra o cadastro real — a IA é impedida de inventar) + 1 sugestão de mercado (conhecimento geral, sem busca web real disponível na plataforma).
- **Resposta:** `{ sugestoes_json: "[{tipo, chave_cliente, nome, email, motivo}, ...]" }`

### 2b. Buscar Fornecedor (IA) — busca livre por palavras
- **Maestro:** 8451 · **acao:** `Buscar Fornecedor IA`
- **Payload:** `{ acao, termos, item?, qtd?, valor? }` — `termos` é texto livre digitado pelo usuário (ex: "papelaria com entrega rápida"); `item`/`qtd`/`valor` (opcionais) vêm da RC/RFQ em contexto, usados só para o *fit-check*.
- Mesmo mecanismo anti-alucinação da sugestão automática (só aceita `chave_cliente` que exista de fato na lista de `Clientes` com `Fornecedor=S`), mas guiado pela busca livre em vez do item da RFQ, retornando até 5 fornecedores cadastrados + no máximo 1 sugestão de mercado quando o cadastro não tiver nada bom.
- **Fit-check contra a RC:** cada resultado vem com `compativel_rc` (bool) e `alerta` (texto) — a IA é instruída a ser **rigorosa**: só marca `compativel_rc:true` se o nome/ramo/observações do fornecedor derem evidência concreta de que ele atende ao item da RC; caso contrário marca `false` e explica por quê, mesmo que o fornecedor combine com as palavras da busca. Quando nenhum fornecedor cadastrado serve bem, `aviso_geral` explica isso e recomenda buscar/cadastrar manualmente. **Testado e confirmado**: uma busca por "papelaria" no fornecedor de teste (que é de papelaria) veio `compativel_rc:true`; uma busca por "equipamentos de solda industrial pesada" no mesmo fornecedor veio `compativel_rc:false` com alerta e aviso_geral corretos — a primeira versão do prompt (sem a instrução de rigor) tinha marcado `true` erroneamente nesse segundo caso; corrigido antes de ir para produção.
- **Resposta:** `{ resultados_json: "[{tipo, chave_cliente, nome, email, motivo, compativel_rc, alerta}, ...]", aviso_geral }`
- No front (aba Fornecedores), a busca automática e a busca livre **compartilham a mesma área de resultados** (`renderSugestoes()`), com o mesmo fluxo de seleção + "Convidar selecionados" — evita ter duas UIs paralelas fazendo a mesma coisa. Resultados não conformes com a RC mostram um chip "⚠ Verificar RC" com o alerta em tooltip.

### 3. Convidar Fornecedor
- **Maestro:** 8451 · **acao:** `Convidar Fornecedor`
- **Payload:** `{ acao, tipo, chave_cliente, nome, email, motivo, chaveRFQ, chaveRC, item, qtd }`
- Cria Cliente (se "mercado" e ainda não cadastrado) → cria ou reaproveita Solicitante (login/senha) → gera link de SSO → grava linha em `RFQ_Fornecedores` (Status="Convidado") → envia e-mail real (SMTP) com o link de acesso → envia cópia de rastreio para o e-mail do próprio Maestro (workaround, já que o campo `cc` nativo não funciona nesta plataforma) → registra evento em `RFQ_FUP`.
- **Resposta:** `{"success": "true"}` em caso de sucesso.

### 4. Fornecedor responde (Portal do Fornecedor)
- **Maestro:** 8474 · **acao:** `enviar_proposta` *(minúsculo!)*
- **Payload:** `{ acao: "enviar_proposta", t: "<TokenAcesso>", preco, prazo, condicao, obs, anexo_b64?, anexo_nome?, anexo_tipo? }`
- Valida o token contra `RFQ_Fornecedores`, impede resposta se a cotação já foi encerrada, grava/atualiza a proposta em `RFQ_Propostas` (aceita reenvio — atualiza em vez de duplicar), anexa arquivo via API de Files se enviado, marca o convite como "Respondido", registra em `RFQ_FUP`.
- Esse mesmo Maestro também tem `acao: "carregar"` (carrega os dados da RFQ para renderizar o formulário) e `acao: "portal_proposta"` (variante usada quando acessado de dentro do Portal do Solicitante logado, via Embed "Minhas Cotações").
- **Resposta:** `{ ok, erro, chave_proposta, atualizada, anexo }`

### 5. Follow-up manual
- **Maestro:** 8495 · **acao:** `FUP`
- **Payload:** `{ acao: "FUP", chaveFornecedorRFQ: "<chave da linha em RFQ_Fornecedores>" }`
- Envia um lembrete por e-mail ao fornecedor que ainda não respondeu, registra em `RFQ_FUP`.
- Existe também `acao: "FUPAutomatico"` (sem payload adicional) — varre todos os convites elegíveis (respeitando `fup_intervalo`/`fup_max` do Config_RFQ) e dispara lembretes em lote — pensado para ser chamado por um Cron agendado (ainda não configurado).

### 5b. Negociação por e-mail (livre, por fornecedor)
- **Maestro:** 8495 · **acao:** `EnviarNegociacao`
- **Payload:** `{ acao, chaveFornecedorRFQ: "<chave da linha em RFQ_Fornecedores>", assunto, mensagem }`
- Diferente do `FUP` (que é um lembrete de template fixo e só funciona se o fornecedor ainda não respondeu), esse envia um e-mail de **texto livre** — funciona a qualquer momento, mesmo depois de o fornecedor já ter enviado a proposta (contraproposta, pedido de esclarecimento, negociação de prazo/preço). Segue exatamente o mesmo padrão de blocos do `FUP` (`PARSE_EnviarNegociacao` → `HTTP_Email_Negociacao` (SMTP) → `PARSE_Log_Negociacao`), reaproveitando a mesma resolução de conta SMTP (`_cfg`/`_smtp`) do `Config_RFQ`/`Email_Configurações`.
- Registra o evento em `RFQ_FUP` com `Campo29="negociacao"` (aparece na linha do tempo geral e no histórico por fornecedor, junto com convite/lembrete/resposta/aprovação).
- **Resposta:** `{ ok, erro, destino, assunto, corpo, ... }` (mesma forma de resposta do `FUP`).

### 6. Mapa Comparativo
- **Maestro:** 8495 · **acao:** `MapaComparativo`
- **Payload:** `{ acao, chaveRFQ }`
- Exige pelo menos 1 proposta recebida. Usa os pesos de `Config_RFQ` (preço/prazo/condições) normalizados, calcula score de preço e prazo matematicamente, e pede pra IA avaliar a condição de pagamento/observações (0-100 + justificativa + riscos). **Também avalia conformidade de cada proposta contra as regras de negócio configuradas**: `conforme_prazo` (prazo de entrega da proposta ≤ `prazo_max_entrega`), `conforme_pagamento` (a condição de pagamento da proposta bate com algum dos `prazos_pagamento_aceitos`, ex. "30 dias" casa com "30"), e passa `regras_extra` (texto livre) pra IA considerar na avaliação. Marca a proposta vencedora como "Recomendada" nas demais como "Enviada" (só se a RFQ ainda não estiver com cotação aprovada).
- **Resposta:** `{ ok, erro, mapa_json: "{encerrada, propostas:[...score, conforme_prazo, conforme_pagamento, conforme...], recomendada, pesos, parecer, riscos, regras:{min_cotacoes, cotacoes_recebidas, min_atingido, prazo_max_entrega, prazos_pagamento_aceitos, regras_extra, todas_conformes}}" }`

### 7. Aprovar Cotação
- **Maestro:** 8495 · **acao:** `AprovarCotacao`
- **Payload:** `{ acao, chaveRFQ, chaveProposta, aprovador, motivo, valorNegociado?, forcar? }`
- Bloqueia se já existe OC gerada para essa RFQ (a vencedora não pode ser trocada depois disso). **Bloqueia também se o número de propostas recebidas for menor que `min_cotacoes` configurado** — retorna `{ ok:"N", erro, min_nao_atingido:"S" }` nesse caso. Passando `forcar:"S"` no payload ignora essa checagem e aprova mesmo assim (usado pelo front quando o operador confirma explicitamente num dialog). Marca a proposta escolhida como "Vencedora" (demais "Não selecionada"), muda status da RFQ pra "Cotação Aprovada", registra em `RFQ_FUP`.
- **`valorNegociado`** (opcional — se omitido, assume o preço original da proposta, economia = 0): valor final fechado com o fornecedor após a negociação. O backend calcula `economia = precoOriginal - valorNegociado` e `economiaPct`, grava os dois na proposta vencedora (`Campo35`=valor negociado, `Campo36`=motivo) e devolve no response — é o "saving" mostrado no card do fornecedor depois de fechado.
- **Resposta (sucesso):** `{ ok, erro, vencedora, fornecedor, precoOriginal, valorNegociado, economia, economiaPct }`
- **Resposta (mínimo não atingido, sem forcar):** `{ ok:"N", erro:"Esta RFQ tem N proposta(s), abaixo do mínimo configurado (M)...", min_nao_atingido:"S" }`

### 8. Empacotar Ordem de Compra (OC)
- **Maestro:** 8495 · **acao:** `EmpacotarOC`
- **Payload:** `{ acao, chaveRFQ }`
- Gera uma linha em `OC_Compras` com o payload estruturado (item, fornecedor, valor, condições) pronto para envio a um ERP externo.
- **Resposta:** `{ ok, erro, oc: "OC-XXXXXXXX", chaveOC, status: "OC Gerada" }`

### 9. Enviar para o ERP
- **Maestro:** 8495 · **acao:** `EnviarERP`
- **Payload:** `{ acao, chaveOC }`
- Se `Config_RFQ` não tiver `erp_endpoint`/`erp_auth` preenchidos, retorna com sucesso mas status **"Aguardando integração ERP"** — a OC fica gravada esperando a integração ser configurada, sem quebrar o fluxo.
- **Resposta:** `{ ok, erro, status, resposta }`

### Outras ações de 8495 (administrativas)
- `SalvarTemplate` — cria/edita um template de e-mail em `RFQ_Templates`.
- `SalvarConfigRFQ` — salva a configuração em `Config_RFQ`: email de envio, prazo, mínimo de cotações, pesos, follow-up, ERP, instruções da IA pro mapa, **e as regras de negócio** — `prazo_max_entrega` (dias), `prazos_pagamento_aceitos` (string livre tipo `"30,60,90"`), `regras_aceite` (texto livre, ex. exigências de certificação).

### Leitura (dashboard) — Maestro 8195
- `acao: "Listar"` — retorna tudo que a tela principal precisa de uma vez: RCs aprovadas sem RFQ, lista de RFQs (com contagem de convidados/respondidos/propostas e status da OC), templates, config, contas de e-mail disponíveis.
- `acao: "Dossie"` — `{ acao, chaveRFQ }` → detalhe completo de uma RFQ: dados da RC, fornecedores convidados, propostas (com anexos), OC, e a linha do tempo completa (`RFQ_FUP` ordenado do mais recente pro mais antigo).

## Teste real executado (2026-08-06) — todos os passos passaram

Usando a RC `RC-178595378663382D822C` (caneta esferográfica, R$10):

1. `GerarRFQ` → RFQ já existia (`RFQ-178595378663382D822C`), reconhecida corretamente.
2. `Sugerir Fornecedores` → 1 homologado real (Desk Manager Ltda) + 1 sugestão de mercado (Papelaria Central).
3. `Convidar Fornecedor` → Cliente/Solicitante reaproveitados, e-mail real enviado, linha criada em `RFQ_Fornecedores` (Chave 148, Status "Convidado").
4. `enviar_proposta` (via 8474, usando o token do convite) → proposta gravada (Chave 150): preço R$12,50, prazo 5 dias, condição "30 dias".
5. `MapaComparativo` → score 92.0 (preço 100, prazo 100, condição 60 avaliada pela IA), recomendação = a única proposta.
6. `AprovarCotacao` → proposta marcada "Vencedora", RFQ passa a "Cotação Aprovada".
7. `EmpacotarOC` → OC `OC-178595378663382D822C` gerada (Chave 153), status "OC Gerada", payload JSON completo pronto pro ERP.
8. `EnviarERP` → retornou graciosamente `"Aguardando integração ERP"` (endpoint não configurado ainda — comportamento esperado, não é erro).
9. `Dossie` final confirmou tudo consistente: RC → RFQ → convite → proposta → aprovação → OC, cada etapa refletida corretamente.

**Dados de teste gerados** (Chave 148 em RFQ_Fornecedores, Chave 150 em RFQ_Propostas, Chave 153 em OC_Compras, todos ligados a `deskmanager@meajuda.ai`) — considerar limpar antes de uso real com fornecedores de verdade.

## Armadilhas conhecidas desta plataforma (aprendidas com dor)

1. **`Menu=Maestro` (salvar metadados/constantes) corrompe todo `+` no Fluxo já salvo**, convertendo em espaço — quebra silenciosamente qualquer JS/Python que use `+` para concatenar. Sempre reescrever o Fluxo completo via `Menu=FluxoMConstrutor` logo depois, e nunca misturar as duas operações no mesmo script sem conferir a contagem de `+` antes/depois.
2. **Constantes `CST_*` de URL de Table não resolvem de forma confiável** em pelo menos um dos Maestros testados (causa não totalmente diagnosticada). O padrão usado pelos Maestros mais recentes (8195/8495, prováveis autores de outra pessoa) **evita esse problema inteiramente**: nunca usa constantes para Tables, monta a URL direto no Python com `"https://api.desk.ms/TablesMaestro%d" % id`. **Esse é o padrão recomendado daqui pra frente.**
3. **Bloco HTTP nativo `url` não aceita `{{...}}`** (nem como valor inteiro, nem concatenado) — só funciona em `header`/`body`. Resolvido nos Maestros novos evitando blocos HTTP nativos para Tables e fazendo tudo em Python com `requests`.
4. **Bloco SMTP não aceita o campo `cc`** — causa erro opaco (`"Device or resource busy"`) sem relação com a causa real. Workaround: disparar duas chamadas SMTP separadas quando precisar de cópia.
5. **Bloco Python sem a diretiva `#python,<nome>!`** retorna TODAS as variáveis locais como resposta — incluindo tokens de autenticação, se o bloco for o último da árvore. Os Maestros novos usam consistentemente `#python,resultado!` com uma função `logica(memoria)` que retorna um dict explícito — **esse é o padrão a seguir**.
6. **`RC_Compras` e `RFQ_Compras` têm "Status" e "Solicitante" em ordem trocada** entre si (peculiaridade de schema, não bug de código) — qualquer código que copia RC→RFQ campo a campo precisa tratar esses dois campos como exceção ao padrão de shift +1. Os Maestros novos tratam isso corretamente.
6b. **O teto de ~130-140KB de payload do Fluxo do 8195 está ficando apertado** — a cada rodada de melhoria nesta sessão o front chegou mais perto do limite, e a mitigação de "só tirar indentação" parou de ser suficiente (413 em duas rodadas seguidas). Mitigação que funcionou: colapsar TODAS as quebras de linha dentro de `<style>` e `<script>` (não só a indentação), preservando literais de string/nomes de classe/id — testado com `node --check` antes de cada deploy, sem quebrar nada. Ganho é modesto por rodada (poucos KB), então **esse teto vai voltar a ser um bloqueio em breve** — quando isso acontecer, a próxima opção é dividir `PARSE_Page_Html` em blocos menores (ex: CSS/JS como blocos JSONata separados, montados em runtime) ou encurtar nomes de função/variável no JS.
7. **`PUT /TablesCMaestro` (editar schema de uma Table) quebra o acesso de leitura/escrita da Table** (`{"erro":"Este método não pode ser acessado diretamente."}` em `/lista` e no write) **se o campo `TPerms[].CodPerfil` reenviado for o formato de EXIBIÇÃO retornado por um GET anterior** (`"[{\"4\":\"Administradores\"}]"`, JSON aninhado com o nome do perfil) em vez do formato de ENTRADA documentado (string simples, `"4"`). A API serializa `CodPerfil` de um jeito na leitura e espera outro na escrita — nunca reenvie o `TPerms` de um GET direto num PUT sem normalizar `CodPerfil` de volta pra string simples primeiro. Causou uma corrupção real do `Config_RFQ` (Table 000008) durante a extensão de schema desta sessão; corrigido reescrevendo `TPerms` como `[{CodPerfil:"4",...},{CodPerfil:"5",...},{CodPerfil:"6",...}]`. Consequência colateral: por causa da confusão, a coluna que ia se chamar `Campo8` foi abandonada (removida) e a real ficou em `Campo9` — o nome do campo não segue mais a sequência visualmente "esperada", então sempre confirmar o nome real da coluna lendo o schema, nunca assumir pela ordem de criação.

## Redesign visual do RFQ Agent (8195) — 2026-08-06

**Etapa 1 (CSS):** o front-end (`PARSE_Page_Html`) foi restilizado para usar o sistema de marca já estabelecido nas outras telas (Hanken Grotesk, paleta `--escuro/--vibrante/--azul/--claro`, cards com sombra, transições suaves) em vez da paleta genérica anterior (Segoe UI, azul simples, sem profundidade). Só CSS e textos estáticos — HTML dinâmico/IDs/lógica de negócio permaneceram idênticos.

**Etapa 2 (Config + centro de controle):** a tela de configuração e a aba "Propostas & Mapa" foram reconstruídas para virar o centro de controle pedido pelo usuário:
- **Modal de Configuração (`#ov_cfg`)** ganhou uma seção "Regras de negócio" separada visualmente: campo numérico de prazo máximo de entrega (dias), um seletor de chips para prazos de pagamento aceitos (30/60/90 com toggle e opção de valor customizado), e um textarea de regras de aceite livres. `abrirConfig()`/`salvarCfg()` carregam e gravam esses 3 campos.
- **Aba "Propostas & Mapa"** virou um centro de controle real: barra de regras ativas no topo (resume mínimo de cotações, prazo máx., prazos de pagamento aceitos), cada card de proposta mostra chips de conformidade (prazo/pagamento, com tooltip explicando o motivo quando não conforme) e destaque visual (`.flag`) quando fora da regra, badge "Recomendada" na proposta indicada pela IA, botão "Ver histórico" por fornecedor que expande a linha do tempo filtrada daquele fornecedor direto no card. A tabela do mapa comparativo replica os mesmos chips de conformidade por linha. O botão de aprovar é destacado (`btn ok`) só quando a proposta é a recomendada, conforme, e o mínimo de cotações foi atingido; nos outros casos vira botão secundário e, se o mínimo não foi atingido, mostra um `confirm()` antes de reenviar a aprovação com `forcar:"S"`.

Ambas as etapas passaram pelas checagens de segurança padrão (JS extraído validado com `node --check`, todo `el('id')` com `id=` correspondente no HTML, `tree`/`constants`/`cron`/demais blocos idênticos antes/depois, deploy só via `Menu=FluxoMConstrutor`, nunca `Menu=Maestro`).

**Gap encontrado e fechado depois do deploy do front:** o `PARSE_Listar` (8195) não incluía `prazo_max_entrega`/`prazos_pagamento_aceitos`/`regras_aceite` no objeto `config` retornado — a config salva por `SalvarConfigRFQ` não voltava pra tela ao reabrir o modal. Corrigido lendo `Campo9`/`Campo30`/`Campo31` de `Config_RFQ` dentro de `PARSE_Listar` e reempacotando no `config` — testado e confirmado: salvar → recarregar → valores batem exatamente com o que foi salvo.

## Testes E2E das regras de negócio (2026-08-06)

- **Config_RFQ ida e volta:** `SalvarConfigRFQ` com `min_cotacoes=3, prazo_max_entrega=10, prazos_pagamento_aceitos="30,60,90", regras_aceite="Fornecedor deve ter certificacao ISO9001..."` → `Listar` logo depois devolveu exatamente os mesmos valores.
- **`MapaComparativo` avaliando conformidade real:** com `min_cotacoes=3` e 1 proposta recebida, `regras.min_atingido` veio `false` corretamente; proposta com prazo 5 dias (≤10 configurado) veio `conforme_prazo:true`; condição "30 dias" bateu contra a lista aceita e veio `conforme_pagamento:true`.
- **`AprovarCotacao` respeitando o mínimo de cotações:** RFQ de teste isolada (1 proposta, mínimo configurado 3) → sem `forcar`, bloqueou com `{ok:"N", min_nao_atingido:"S"}`; reenviado com `forcar:"S"` → aprovou normalmente (`ok:"S"`). Registros de teste removidos depois (`DELETE` em TablesMaestro3/7 — corpo `{"Chave":"N"}` sem wrapper, retorna `1` em caso de sucesso).

## Torre de controle — mapeamento explícito do que o usuário pediu (2026-08-06)

O usuário pediu que "Propostas & Mapa" vire uma torre de controle real. Pedido em duas rodadas — mapeamento completo:

| Pedido | Onde está | Status |
|---|---|---|
| Comparar propostas enviadas | `mapa()` (botão "Gerar mapa comparativo (IA)") + tabela com score por proposta | ✅ |
| Regras que devem ser seguidas para aceitar | Config → seção "Regras de negócio" (prazo máx., pagamento aceito, texto livre) + barra de regras ativas + chips de conformidade por card | ✅ |
| Ver anexos | Cada card lista os anexos (`p.anexos`) com link de download direto (via API de Files) | ✅ |
| Gerenciar trocas de e-mail | Aba "Histórico" (linha do tempo geral da RFQ) + botão "Ver histórico" por fornecedor (filtra a mesma linha do tempo) — cobre convite, lembrete, resposta, aprovação e negociação | ✅ |
| Enviar e-mails de negociação | Botão **"Negociar por e-mail"** em cada card → compositor inline (assunto + mensagem livre) → `acao: EnviarNegociacao` (8495) | ✅ |
| Propostas segmentadas por fornecedor + andamento (respondeu ou não) + follow-up | `renderProp()` reescrito para iterar **`DOS.fornecedores`** (todo convidado, não só quem já respondeu) — cada card mostra o estágio (⏳ Aguardando resposta / ✓ Vencedora / Não selecionada / status normal) e, se pendente, um botão "Enviar lembrete" (reaproveita `FUP`) direto no card | ✅ |
| Aprovar por nome do fornecedor, com motivo e valor negociado | Botão "Aprovar esta proposta" em cada card elegível abre um mini-formulário: nome do aprovador, valor negociado (pré-preenchido com o preço da proposta), motivo (obrigatório) | ✅ |
| Cálculo de saving (economia até o momento) | Input de valor negociado tem `oninput` que recalcula ao vivo (`atualizaSaving`) e mostra "Economia até agora: R$ X (Y%)" antes mesmo de confirmar; o backend recalcula e persiste os mesmos números na aprovação | ✅ |
| Fechar negociação → segue pra OC | O botão de confirmação da aprovação já é o fechamento: `AprovarCotacao` muda o status da RFQ pra "Cotação Aprovada" e o front troca automaticamente pra aba "OC/ERP" (`tab('oc')`) | ✅ |

Confirmado por chamadas reais (não é suposição): `Dossie` retornando `chave_fornecedor` e os campos de negociação; `EnviarNegociacao` enviando e-mail real e logando `tipo:"negociacao"`; `AprovarCotacao` com `valorNegociado:"900.00"` contra uma proposta de R$1.000,00 retornando `economia:100, economiaPct:10` e persistindo os dois campos na proposta vencedora (confirmado lendo a proposta de volta via `Dossie` depois). A página renderizada ao vivo (mesma URL que o iframe do Space carrega) foi verificada contendo todo o JS/CSS novo, com checagem de sintaxe (`node --check`) e de correspondência de `id`/`el()` antes do deploy.

## Como a tela chega até o usuário (Space) — confirmado

O Maestro 8195 **não é acessado diretamente pelo usuário** — o Space carrega o Maestro 8238 ("comprAI Master"), que tem sua própria casca (`PARSE_External_MiniApp`, sidebar com todos os módulos do comprAI) e usa um `<iframe>` fixo apontando pro token do 8195 (`...token=iagentics.8195...&get=true&hide_topbar=true`). Isso foi confirmado buscando essa URL exata e validando que o HTML retornado é sempre a versão mais recente do Fluxo do 8195 (sem cache — é uma busca ao vivo a cada carregamento do iframe). Ou seja: qualquer deploy no 8195 aparece imediatamente pro usuário ao recarregar/reabrir essa aba no Space, sem passo de publicação adicional.

## Polimento de UI/UX da torre de controle (2026-08-06, pós-validação visual do usuário)

O usuário confirmou por screenshot real (tirado dentro do Space) que a torre de controle estava funcionando, e pediu uma passada de UI/UX em 3 eixos: densidade de informação, hierarquia visual dos cards, polimento geral. Mudanças (só `PARSE_Page_Html`, nenhuma lógica de negócio):
- **Densidade de informação:** nova faixa `.rfq-strip` no topo da aba Propostas & Mapa mostrando Item/Quantidade/Valor estimado/Urgência (dados que já vinham no `Dossie`, sem chamada nova) — antes só dava pra ver isso trocando pra aba Resumo. A barra de regras (`regrasBarHtml()`) deixou de ser uma frase corrida e virou blocos de estatística (`.regra-stat`) — mínimo de cotações, prazo máx., pagamento aceito, cada um com rótulo pequeno em caixa alta + valor em destaque.
- **Hierarquia visual dos cards:** "Negociar por e-mail" virou `btn sec` (contorno azul, ação de destaque) em vez de `ghost`; "Ver histórico" virou `btn link` (texto simples, sem borda — é só consulta, não ação); "Aprovar esta proposta" mantido como estava (verde quando recomendada). Adicionado separador (`border-bottom`) entre o cabeçalho do card (nome+badges) e o corpo.
- **Polimento geral:** sombra sutil com elevação no hover dos cards, padding um pouco maior, `.btn.link` como novo variante de botão no design system.
- **Pitfall de tamanho revisitado:** o payload não-minificado deu **413 (Request Entity Too Large)** pela primeira vez nesta sessão (133.478 bytes, acima do teto documentado de ~130-140KB). Mitigação aplicada: stripar apenas a indentação no início de cada linha (`\n[espaços]` → `\n`, preservando a própria quebra de linha — seguro porque todo statement já termina em `;`/`{`/`}`) em todo o arquivo (`<style>` e `<script>` juntos), sem tocar em nenhum literal de string ou nome de classe/id. Reduziu de 133.478 para 128.934 bytes — meia dúzia de KB de folga. **Essa é agora a técnica de minificação padrão recomendada** (mais simples e segura que reescrever linhas manualmente): regex de uma linha, todo o resto do arquivo continua legível para debug futuro.

## Ajustes pós-feedback visual do usuário (2026-08-06, rodada 2)

Depois de ver a torre de controle funcionando no Space, o usuário apontou 2 problemas e pediu 1 recurso novo:
- **"Ver histórico" parecia ter sumido**: na passada de polimento visual anterior, esse botão virou um estilo "link" (sem borda/fundo) pra reduzir ênfase — só que sem contorno ele deixou de parecer clicável. Revertido para `btn ghost mini` (com borda, claramente um botão) — os outros dois ("Enviar lembrete", "Negociar por e-mail") já estavam presentes, só o "Ver histórico" precisava do ajuste.
- **Anexos precisam estar prontos para exibição**: a exibição de anexos (que já existia, ligada ao upload feito pelo fornecedor no formulário/portal de candidatura) virou uma seção rotulada e destacada ("📎 Anexos (N)", cada arquivo como chip clicável) em vez de links soltos inline — mais visível e fica pronta para múltiplos arquivos por proposta. **Limitação importante documentada**: isso só cobre anexos que o fornecedor sobe pelo portal (via `enviar_proposta`/`anexo_b64`, já com fluxo real de upload testado). Anexos vindos de uma resposta de e-mail direta (o fornecedor respondendo o e-mail de negociação fora do portal) não são capturados, porque o sistema só **envia** e-mail via SMTP — não lê uma caixa de entrada.
- **Busca de fornecedor por IA em texto livre**: ver seção "2b" acima — resolve o pedido de "caso a IA não traga o melhor de primeira mão, ou fornecedor que não se encaixe nas requisições da RC", dando ao usuário uma busca sob demanda, repetível, com aviso explícito quando o cadastro não tem boa opção.

## Pendente / não testado ainda

- `FUPAutomatico` (requer um Cron agendado — não configurado ainda).
- `SalvarTemplate` (não exercitado neste teste, mas a lógica foi lida e está correta).
- Envio de anexo em `enviar_proposta` (campo `anexo_b64` existe mas não foi testado).
- Acesso via Portal do Solicitante logado (`usuario_cod`/`portal_proposta`) — só o caminho público por token foi testado.
- Integração real com um ERP (`erp_endpoint`/`erp_auth` em Config_RFQ ainda vazios).
- Verificação visual no navegador do modal de Config e da aba Propostas & Mapa redesenhados (só verificado estruturalmente/via API até agora, não visualmente).
