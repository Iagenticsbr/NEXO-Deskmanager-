# Packaging — comprAI como app portátil

Ferramenta para empacotar o sistema comprAI (8 Maestros + 11 Tables + 3 Embeds + 1 Cron)
de um ambiente Desk Manager e recriá-lo em outro ambiente (ex.: ao levar o produto para
um cliente novo). Não existe recurso nativo de "exportar app" na Desk Manager — isto é
uma ferramenta própria, construída em cima das APIs documentadas em `../SKILL.md` e
`../references/api-oficial.md`.

## Arquivos

- `manifest.json` — mapa (gerado programaticamente lendo o Python/JS real de cada bloco)
  de onde cada Maestro referencia um número de Table ou a URL de webhook de outro Maestro.
  Serve de documentação/conferência; `export.js` não depende dele para funcionar (a
  sanitização roda direto em cima do texto do Fluxo).
- `export.js` — lê o ambiente de origem (credenciais em `../.env`) e gera
  `out/comprai-pkg-<timestamp>.json`: os 8 Maestros com todo valor específico do
  ambiente trocado por um placeholder `{{PKG_*}}`, o schema das 11 Tables, os 3 Embeds
  e a definição do Cron de autenticação (sem as chaves reais — só a *forma* do Cron).
- `import.js` — lê um pacote e recria tudo num ambiente de destino. Tem dois modos:
  - `--dry-run` (padrão): só lê o pacote, imprime o plano e valida que todo placeholder
    tem como ser resolvido. Não escreve nada, não pede credencial de destino.
  - `--apply`: executa de verdade. Precisa de `TARGET_PREFIXO`, `TARGET_OPERADOR_KEY`,
    `TARGET_AMBIENTE_KEY` como variável de ambiente (nunca em arquivo).
- `backups/` — snapshot do `Fluxo` dos 8 Maestros tirado antes de qualquer edição ao
  vivo nesta sessão (ver `LATEST` para o carimbo de data mais recente).

## Uso

```bash
# 1. Gerar o pacote a partir do ambiente atual (usa ../.env)
node export.js

# 2. Validar o pacote (sempre faça isso antes de aplicar em qualquer lugar)
node import.js --dry-run

# 3. Aplicar de verdade num ambiente novo
TARGET_PREFIXO=clientenovo \
TARGET_OPERADOR_KEY=xxxxx \
TARGET_AMBIENTE_KEY=xxxxx \
node import.js --apply
```

## ⚠️ Estado conhecido nesta rodada (2026-08-12) — leia antes de usar

1. **`import.js --apply` ainda não foi testado contra um ambiente de destino real.**
   Não havia um segundo ambiente Desk Manager disponível quando isto foi construído.
   A lógica de resolução de placeholders foi validada offline (sem rede) contra um
   ambiente-alvo fictício e fechou 100% sem nenhum placeholder faltando — mas o
   caminho real de escrita na API (`createTable`/`createCron`/`deployFluxo`/etc.)
   só foi exercitado individualmente durante o desenvolvimento desta ferramenta,
   nunca de ponta a ponta num ambiente novo. **Rode `--dry-run` e revise o plano
   antes de confiar num `--apply` em produção de um cliente.**

2. **Teto de payload do token de API (~130-150KB) vai bloquear o deploy de alguns
   Maestros grandes.** Nesta mesma sessão, tentar reescrever o Fluxo completo de
   `NEXO_Master`, `RFQ_Agent`, `RFQ_Operacoes` e `Alcada_Requisicoes` via
   `Menu=FluxoMConstrutor` com o token de API deu `413 Request Entity Too Large`
   (os outros 4 — `RFQ_Sourcing`, `RFQ_PortalFornecedor`, `Spend_Analysis`,
   `Configuracoes_RC` — couberam sem problema). `import.js` detecta esse status e
   avisa no log, mas **não tem fallback automático**. Caminho manual quando isso
   acontecer (documentado em `../SKILL.md`, seção "Limite de tamanho"):
   - Abrir o Painel no navegador do ambiente de destino, autenticado.
   - Capturar os cookies de sessão (`deskmanager`, `AWSELB`, `AWSELBCORS`,
     `pcdeskmanager`, `prefixo`).
   - Repetir o mesmo `PUT /Maestro?Menu=FluxoMConstrutor` usando esses cookies em vez
     do header `Authorization` — não tem limite de ~150KB por esse caminho.
   - O JSON do Fluxo já resolvido (placeholders substituídos) fica disponível no log
     de erro do `import.js` — ou rode `import.js --apply` de novo depois de resolver
     manualmente esse Maestro, que ele pula os que já deram certo (idempotente por
     Maestro, não por execução completa — cada Maestro é criado do zero a cada rodada,
     então **não rode `--apply` duas vezes sem limpar o que já foi criado** — ver
     item 5 abaixo).

3. **`TPerms` das Tables não foi capturado.** O endpoint de leitura de schema usado
   por `export.js` (`POST /TablesCMaestro` só com `Chave`) devolve `TTableCMaestro` +
   `TColunas`, mas não `TPerms`. `import.js` cria todas as Tables com um `TPerms`
   conservador (só perfil Administrador, `CodPerfil:"4"`, acesso total) — **ajuste as
   permissões pelo Painel do ambiente de destino** se ele tiver perfis
   Gerente/Operador que também devem acessar essas Tables.

4. **Residual da correção do Cron no ambiente `iagentics` (origem) nesta sessão:**
   4 dos 8 Maestros (`NEXO_Master`, `RFQ_Agent`, `RFQ_Operacoes`,
   `Alcada_Requisicoes`) ainda apontam, *ao vivo em `iagentics`*, para o Cron antigo
   `CRON_access_token_Ronaldo` — a tentativa de migrá-los para `CRON_comprai_auth`
   bateu no mesmo teto de payload do item 2. Isso **não afeta o pacote exportado**
   (o `export.js` sempre normaliza para `CRON_comprai_auth` no texto sanitizado,
   não importa o que o ambiente de origem tem ao vivo), mas o ambiente `iagentics`
   em si só fica 100% consistente depois de aplicar essa mesma correção nesses 4
   Maestros pelo caminho de cookies de sessão descrito no item 2. Os 4 já migrados
   (`RFQ_Sourcing`, `RFQ_PortalFornecedor`, `Spend_Analysis`, `Configuracoes_RC`)
   foram testados ao vivo (`/config.log`) e confirmam a resolução do token novo.

5. **`import.js --apply` sempre cria tudo do zero** — não verifica se um pacote já
   foi aplicado antes no ambiente de destino (sem upsert por nome). Rodar duas vezes
   no mesmo ambiente duplica Tables/Maestros/Embeds. Se precisar reaplicar depois de
   uma falha parcial, limpe manualmente o que já foi criado antes de rodar de novo,
   ou evolua o script para checar existência antes de criar (não implementado ainda).

6. **O que nunca é automatizado, por ser dado e não estrutura** (ver checklist
   impresso no fim de `import.js --apply`): credenciais SMTP (`Email_Configuracoes`),
   regras de negócio (`Config_RFQ`: prazo de resposta, mínimo de cotações, pesos do
   mapa comparativo, prazo máx. de entrega, condições de pagamento aceitas), endpoint
   e autenticação do ERP. **As credenciais SMTP reais do ambiente de origem nunca
   entram no pacote** — `export.js` só lê o *schema* das Tables (`TColunas`), nunca
   `/lista` (dados de linha), confirmado lendo o código. O cliente do ambiente de
   destino é sempre quem deve preencher sua própria conta de e-mail (tela
   "Configurações RC", seção de SMTP — Maestro `Configuracoes_RC`/8276, que edita a
   linha `Id_uso="RC_SMTP"` da Table `Email_Configuracoes`). **Enquanto essa conta não
   for preenchida**, desde a sessão de 2026-08-13, a aprovação/reprovação de RC
   (Maestro `Alcada_Requisicoes`/8162) **não falha nem fica muda** — cai
   automaticamente no notificador interno do próprio Desk Manager (`PUT /Notificacoes`,
   endereçado ao Usuario/Solicitante da RC, com envio de e-mail via `EnviarEmail:"on"`).
   Esse fallback existe hoje só em 8162; os demais módulos (convite de fornecedor,
   RFQ, negociação) ainda exigem a conta SMTP preenchida.

## Fora do escopo deste pacote (decisão registrada em `memory.md`)

- Maestro `Formulario_Compras_Abertura_RC` (8286) — legado, não usado, substituído
  pelo `PARSE_App` do `NEXO_Master`.
- Maestro `RFQ - Negociacao Automatica (IA)` (8557) — apareceu no ambiente sem
  confirmação do que é; não foi investigado nem incluído.
- Table `RFQ_NegociacaoAuto` (000012) — o schema **está** no pacote (não custa nada
  incluir), mas o motor por trás dela (regras de negociação automática por rodadas)
  está incompleto e sem front-end por decisão explícita do usuário — não foi
  "completado" nem testado como parte deste trabalho de empacotamento.
