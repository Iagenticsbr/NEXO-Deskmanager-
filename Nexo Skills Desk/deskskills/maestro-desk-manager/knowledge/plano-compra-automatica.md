# Plano de Viabilidade — Compra Automática (Auto-RFQ) dentro do Nexo

> Rascunho de planejamento, sem execução. Objetivo: validar se o fluxo pedido é
> possível na arquitetura atual do comprAI **sem alterar nenhum Maestro/Table/Embed
> existente**. Detalhes de integração real com Ariba/SMTP/IA ficam fora de escopo
> por decisão explícita do usuário — aqui só se confirma que cada etapa tem um
> caminho técnico viável dentro da plataforma Desk Manager.

## O fluxo pedido, etapa por etapa

1. Cliente pede para comprar caneta (abertura de RC)
2. IA valida se os dados estão bons
3. Envia e-mail de convite para fornecedores
4. Fornecedores respondem com a proposta (form)
5. Regras (3 cotações, menor preço, menor prazo) aceitam a proposta automaticamente
6. Manda e-mail de confirmação
7. Gera OC dentro do Ariba (ERP)
8. Gera histórico para gerar Insights

## Veredito geral

**Sim, é viável.** Todas as etapas 1–4 e 6–8 já existem, testadas em produção, nos
Maestros atuais (ver `knowledge/fluxo-completo-rfq-testado.md`). A única peça que
**não existe hoje** é a etapa 5 no modo 100% automático (hoje `AprovarCotacao` é
sempre disparado por um humano no painel). Essa lacuna é pequena e resolvível com
um Maestro novo, sem tocar em nada existente — ver seção "O que falta construir".

## Mapeamento: pedido → o que já existe (reuso, sem modificar)

| Etapa do pedido | Maestro/Table que já cobre | Status |
|---|---|---|
| 1. Cliente pede compra | `Formulario_Compras_Abertura_RC` (8286) → grava em `RC_Compras` (Table 000001) via `NEXO_Master` (8238, `PARSE_App`/`PARSE_MiniApp`) | ✅ já existe e roda em produção |
| 2. IA valida dados / classifica alçada | `Configurações RC` (8276), `CASE_Classificar` → `deskmanager.ai.prompt` | ✅ já existe (classifica por categoria/valor/alçada configurável) |
| 2b. Aprovação da RC (alçada) | `Alçada de Requisições Agent` (8162) — aprova/reprova RC, notifica por e-mail (com fallback para notificação interna se SMTP não configurado) | ✅ já existe, é o maduro/mais iterado (v131) |
| 3. Gerar RFQ + convite a fornecedores | `RFQ Agent` (8195, `acao:GerarRFQ`) + `RFQ - Sourcing de Fornecedores IA` (8451, `acao:Sugerir Fornecedores` / `Convidar Fornecedor`) — já sugere fornecedores validados contra cadastro real, cria Cliente/Solicitante, envia e-mail com link SSO | ✅ já existe e testado ponta a ponta (ver teste real 2026-08-06 no `fluxo-completo-rfq-testado.md`) |
| 4. Fornecedor responde com proposta | `RFQ - Portal do Fornecedor` (8474, `acao:enviar_proposta`) — form público por token, grava em `RFQ_Propostas` (Table 000007), aceita anexo | ✅ já existe e testado |
| 5. Regras (3 cotações / menor preço / menor prazo) | `RFQ - Operações de Cotação` (8495) — `MapaComparativo` já calcula score de preço e prazo e já verifica `min_cotacoes`, `prazo_max_entrega`, `prazos_pagamento_aceitos` contra `Config_RFQ` (Table 000008); `AprovarCotacao` já bloqueia se `min_cotacoes` não foi atingido | ⚠️ parcial — cálculo e regras existem, mas hoje o **disparo** de `AprovarCotacao` é sempre manual (clique no painel), não automático |
| 6. E-mail de confirmação ao fornecedor vencedor/perdedores | Bloco SMTP nativo, já usado em 8162 (aprovação/reprovação de RC) e em 8495 (`EnviarNegociacao`) | ✅ padrão já existe, só precisa ser chamado no momento certo |
| 7. Gerar OC (Ariba) | `EmpacotarOC` (8495) grava em `OC_Compras` (Table 000011); `EnviarERP` (8495) já tem os campos `erp_endpoint`/`erp_auth` em `Config_RFQ` prontos para receber a URL/token de qualquer ERP (hoje vazios, retorna "Aguardando integração ERP" sem quebrar o fluxo) | ✅ estrutura já existe; a integração *real* com a API do Ariba é o único ponto que precisa de credencial/endpoint (fora de escopo agora, por pedido explícito) |
| 8. Histórico para Insights | `RFQ_FUP` (Table 000010) já registra linha do tempo de convite/lembrete/resposta/aprovação/negociação por RFQ; `Dossie` (8195) já expõe o histórico completo por RFQ | ✅ já existe. Insights agregados (ex: fornecedor mais rápido, economia média) ainda não têm um Maestro dedicado — ver "O que falta construir" |

## O que falta construir (Maestro novo, sem tocar no existente)

Nome proposto: **`Auto-Compra RFQ (Orquestrador)`** — um Maestro **novo**, dentro do
Nexo (acessível como mais um item no Embed/roteador do `NEXO_Master`, do mesmo jeito
que RFQ Agent/Sourcing/Operações/Portal do Fornecedor já são "módulos satélite"
chamados via webhook). Ele **não substitui nem edita** nenhum dos 8 Maestros atuais —
só os **chama**, exatamente como o `RFQ Agent` (8195) já chama o `Sourcing` (8451) e o
`Operações` (8495) hoje.

### Responsabilidade única do Maestro novo

Fechar o "último degrau" que falta: decidir automaticamente, sem clique humano,
quando uma RFQ está pronta para aprovação, e disparar a cadeia
`AprovarCotacao → e-mails de confirmação → EmpacotarOC → EnviarERP` sozinho.

### Como ele se encaixa (arquitetura, sem alterar nada)

```
RC aprovada (8162, já existe)
        │
        ▼
GerarRFQ (8195, já existe) ──► Sugerir/Convidar Fornecedores (8451, já existe)
        │
        ▼
Fornecedores respondem (8474, já existe) ──► grava em RFQ_Propostas
        │
        ▼
   [NOVO] Auto-Compra RFQ (Orquestrador)
        │  1. lê RFQ_Fornecedores + RFQ_Propostas (mesma leitura que o Dossie já faz)
        │  2. chama MapaComparativo (8495, já existe) — reaproveita o cálculo pronto
        │  3. SE regras batem (min_cotacoes atingido + existe vencedor conforme):
        │         chama AprovarCotacao (8495, já existe) com forcar="S" se preciso
        │         dispara e-mail de confirmação (reaproveita padrão SMTP já usado em 8162/8495)
        │         chama EmpacotarOC (8495, já existe)
        │         chama EnviarERP (8495, já existe) → grava tentativa/status em OC_Compras
        │  4. registra decisão em RFQ_FUP (mesma Table de histórico já usada por tudo)
        │  SENÃO: não faz nada — RFQ continua disponível para aprovação manual como hoje
        ▼
   Histórico (RFQ_FUP, já existe) → base para Insights
```

### Como ele decide "automaticamente" (sem novo mecanismo de gatilho)

Duas opções, ambas cabem na arquitetura existente, nenhuma exige mudar Maestro atual:

- **Opção A — Cron novo (Tipo 2, chama Maestro):** um Cron dedicado (ex.
  `CRON_auto_aprovacao_rfq`) chama o Orquestrador periodicamente (ex. a cada 30 min),
  que varre RFQs com propostas pendentes de decisão. Mesmo padrão de Cron já usado
  para autenticação (`CRON_access_token_Ronaldo`/`CRON_comprai_auth`) e já citado
  como pendente para `FUPAutomatico` em `RFQ - Operações de Cotação`.
- **Opção B — Gatilho reativo:** o Portal do Fornecedor (8474, `enviar_proposta`)
  já é o ponto onde cada nova proposta chega. Sem alterar o 8474, o Orquestrador novo
  pode ser chamado a cada vez que o **front-end do RFQ Agent** (8195) recarrega o
  Dossiê (que já acontece com frequência na tela) — ele checa se a contagem de
  propostas bateu o mínimo e, se sim, decide. Mais simples de testar manualmente
  no início; a Opção A é melhor para "zero intervenção humana" de verdade.

Recomendação: começar pela Opção B para validar a lógica de decisão com dados reais,
depois promover para Opção A (Cron) quando a regra estiver estável — sem exigir
retrabalho, pois o corpo do Maestro Orquestrador é o mesmo nos dois casos.

### Regra de decisão automática (ainda a refinar com o usuário, mas tecnicamente pronta)

Reaproveita 1:1 o que `MapaComparativo` já devolve — não é preciso reinventar cálculo:

```
SE cotacoes_recebidas >= min_cotacoes (Config_RFQ)
E existe proposta com conforme_prazo = true E conforme_pagamento = true
ENTÃO
   vencedora = proposta com melhor combinação de (menor preço, menor prazo),
               já expressa hoje pelo campo "score" do MapaComparativo
               (pesos configuráveis em Config_RFQ: peso_preco / peso_prazo / peso_condicoes)
   → AprovarCotacao automaticamente
SENÃO
   não decide — fica pendente de aprovação manual (comportamento atual, inalterado)
```

Isso significa que "menor preço, menor prazo" do pedido do usuário já é literalmente
o `score` que `MapaComparativo` calcula hoje — só falta automatizar o "clique" que
hoje um humano dá em cima desse número.

### Novo artefato de dados (mínimo, aditivo, não conflita com nada)

Não é estritamente necessário criar Table nova — todo o histórico de decisão pode ir
para `RFQ_FUP` (que já tem um campo de tipo de evento, ex. `Campo29="negociacao"`
usado por `EnviarNegociacao`). Bastaria um novo valor de tipo, ex.
`Campo29="auto_aprovacao"`, sem alterar o schema. Se quisermos Insights mais ricos
no futuro (ex. tempo médio até decisão, taxa de auto-aprovação vs. manual), uma Table
nova (`RFQ_Insights` ou similar) pode ser adicionada depois — **mas isso é aditivo,
não é pré-requisito para validar o fluxo agora.**

## Integração com Ariba (fora de escopo agora, mas caminho confirmado)

O contrato já existe: `Config_RFQ.erp_endpoint` + `Config_RFQ.erp_auth` alimentam o
bloco `EnviarERP` (8495), que hoje só retorna "Aguardando integração ERP" porque
esses campos estão vazios. Trocar "Ariba" por qualquer outro ERP é, tecnicamente,
apenas preencher esses dois campos com a URL/token reais da API do Ariba (ou de um
middleware caso a API do Ariba exija OAuth/certificado) — **nenhuma mudança de
Maestro é necessária para isso**, só configuração de dados. Detalhes de autenticação
real do Ariba ficam fora deste planejamento, por pedido do usuário.

## Riscos e armadilhas já conhecidas que se aplicam a este plano

Tudo já documentado em `knowledge/fluxo-completo-rfq-testado.md` (seção "Armadilhas
conhecidas") se aplica igualmente ao Maestro novo:

- Bloco Python terminal exposto via webhook **precisa** de `#python,resultado!` —
  senão vaza o token de autenticação na resposta.
- Nunca usar constante `CST_*` para URL de Table — montar direto
  `"https://api.desk.ms/TablesMaestro%d" % id` em Python (padrão dos Maestros novos).
- Bloco SMTP não aceita `cc` — se quisermos copiar alguém na confirmação, usar duas
  chamadas separadas (mesmo workaround já usado em `Convidar Fornecedor`).
- Nunca misturar `Menu=Maestro` (metadados/constantes) com edição de Fluxo no mesmo
  script — sempre reescrever o Fluxo via `Menu=FluxoMConstrutor` depois, conferindo
  contagem de `+`.
- Testar sempre com poucas cotações de teste antes de rodar com fornecedores reais
  (todos os Maestros de RFQ atuais fizeram isso e depois limparam os registros).

## Escopo confirmado (não é execução ainda)

Este documento **não cria, não edita e não publica nenhum Maestro**. É só a
validação de viabilidade pedida. Próximo passo, se aprovado: detalhar os blocos
exatos do Maestro `Auto-Compra RFQ (Orquestrador)` (BEGIN_init, PARSE_Authorization,
lógica de decisão, chamadas aos webhooks do 8495) antes de qualquer chamada de API
real de criação.
