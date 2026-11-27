# Ambiente Iagentics — Inventário de Maestros (comprAI)

> Levantamento feito em 2026-08-05 via API real (`https://Iagentics.desk.ms` + `https://api.desk.ms`), lendo todos os Maestros, seus fluxos/blocos, Embeds, Tables e Crons ativos no ambiente. Atualize este arquivo sempre que o ambiente mudar significativamente — não é gerado automaticamente.

## Visão geral

O ambiente hospeda um único produto: **comprAI**, uma suíte de automação de Requisição de Compras (RC) construída inteiramente em Maestro, com classificação assistida por IA, fluxo de aprovação por alçada, geração de RFQ (cotação) e análise de gastos. Nenhum dos 6 Maestros está **Publicado** no momento (todos `Publicado: "N"`, porém `Ativo: "S"`) — ou seja, em desenvolvimento/homologação, não em produção formal.

Todos os Maestros (exceto o formulário de abertura) compartilham a mesma autenticação via **Cron `CRON_access_token_Ronaldo`** (Chave `000001`, Tipo 2 — chama um Maestro para gerar o token), seguindo o Padrão 2 de Boas Práticas da skill (autenticação via Cron).

## Maestros (6)

| Chave | Nome | Versão | Blocos | Papel no fluxo |
|-------|------|--------|--------|-----------------|
| 8286 | Formulario_Compras_Abertura_RC | 3 | 2 | Formulário HTML de abertura de chamado de compras (estático, sem lógica de backend) |
| 8276 | Configurações RC | 3 | 11 | Tela de configuração de Alçada de Aprovação + classificação IA das RCs |
| 8238 | comprAI Master | 21 | 8 | Hub central / router — decide entre MiniApp (embutido, quando há `operador_cod`) e app completo do Portal. Guarda todas as constantes (`CST_*`) do produto |
| 8197 | Spend Analysis Agent | 12 | 11 | Dashboard de Análise de Gastos (Spend Analysis) + classificação IA |
| 8195 | RFQ Agent | 57 | 11 | Geração e listagem de RFQ (cotação) + Mapa Comparativo |
| 8162 | Alçada de Requisições Agent | 131 | 20 | Fluxo de aprovação/reprovação de RC com notificação por e-mail (o mais maduro/iterado — v131) |

### Padrão de fluxo comum (Configurações RC, Spend Analysis Agent, Alçada de Requisições Agent, RFQ Agent)

```
BEGIN_init
 └─ PARSE_Authorization (pega token do CRON_access_token_Ronaldo)
     └─ IF_Existe_Tipo_de_Acao ($exists(acao))
         ├─ TRUE  → busca registros em Tables → CASE por tipo de ação (Classificar / Aprovar / Reprovar / Gerar RFQ...)
         └─ FALSE → lista registros → renderiza página HTML (PARSE_Page_Html) com a UI do módulo
```

- **CASE_Classificar** → chama `POST https://integrations.desk.ms/v1/deskmanager.ai.prompt` (IA classifica/analisa a RC). Presente em Configurações RC, Spend Analysis Agent e Alçada de Requisições Agent.
- **Alçada de Requisições Agent** estende o padrão com `CASE_Aprovar` e `CASE_Reprovar`: atualiza o registro na Table (`PUT TablesMaestro1`), busca config de SMTP na Table `Email_Configurações` e dispara aviso por e-mail (bloco `HTTP` método `SMTP`).
- **RFQ Agent** segue variação própria: `HTTP_Busca_RFQ` → `CASE_Registra_RFQ` ("Gerar RFQ") → `HTTP_Salva_RFQ` (PUT em `RFQ_Compras`); no caminho FALSE lista RC + RFQ e renderiza "Central de Compras — Cotação RFQ e Mapa Comparativo".
- **comprAI Master** é o único com lógica de bifurcação por `IF_MiniApp` e blocos Python (`PARSE_MiniApp` → `build_miniapp_form`, `PARSE_App` → `portal_rc_app`) ao invés do padrão CASE acima.

## Embeds (2) — ambos apontam para "comprAI Master" (8238)

| Chave | Título | Onde aparece |
|-------|--------|---------------|
| 000005 | Solicitação de Compras - Portal | Sidebar do Portal do Solicitante |
| 000004 | comprAI | Aba do Portal do Operador |

## Tables (4)

| Chave | Nome interno (URL) | Título | Registros | Papel |
|-------|---------------------|--------|-----------|-------|
| 000001 | TablesMaestro1 | **RC_Compras** | 3 | Tabela principal — cada linha é uma Requisição de Compra. Campos: Chaverc, Item, Qtd, Urgencia, Valor estimado, Centro de custo, Status, Solicitante, Data Solicitação, Data Necessidade, Código Item, Categoria, Unidade, Valor Unit. (calculado), Moeda, Conta Contábil, Aprovador, Fornecedor Sugerido, CNPJ Fornecedor, Cond. Pagamento, Prazo Entrega, Nº Cotações, Justificativa, Observações, Aprovadorrc, Email |
| 000002 | TablesMaestro2 | **FornecedoresERP** | 0 | Cadastro de fornecedores vindo do ERP — integrado a um Lakehouse externo (`integrations.desk.ms/v1/lakehouse`, formato Parquet). Só 1 coluna mapeada hoje (`Chaverc`) — parece alimentada majoritariamente via pipeline externo, não pelos Maestros |
| 000003 | TablesMaestro3 | **RFQ_Compras** | 2 | Cotações (RFQ) vinculadas a uma RC (`ChaveRC`, `ChaveRFQ`) — espelha praticamente as mesmas colunas de RC_Compras + Email |
| 000004 | TablesMaestro4 | **Email_Configurações** | 1 | Config de envio SMTP usada pelo Alçada de Requisições Agent para notificar aprovação/reprovação: Servidor SMTP, Senha, Usuário, Email remetente, Porta |

## Crons (1)

| Chave | Nome | Tipo | Papel |
|-------|------|------|-------|
| 000001 | CRON_access_token_Ronaldo | 2 (chama Maestro) | Gera o `access_token` usado como `Authorization` em todos os blocos HTTP dos demais Maestros |

## Constantes-chave do comprAI Master (8238)

`CST_API_BASE`, `CST_TABLE_RC_URL`, `CST_MAESTRO_URL` (webhook do próprio Master), `CST_PREFIXO_AMBIENTE=iagentics`, `CST_SOLICITACAO_PORTAL`, `CST_IMPACTO_PADRAO`, `CST_URGENCIA_BAIXA/MEDIA/ALTA/CRITICA` (IDs de urgência do chamado), `CST_STATUS_PENDENTE/ABERTO/SEM_CHAMADO/ERRO_CHAMADO`, `CST_ENVIA_EMAIL=S`, `CST_SESSION_TTL=900`, `CST_AUTOCAT_CAD_FORNECEDOR=7983` (Auto-Categoria usada para abrir chamado de cadastro de fornecedor), `CST_AUTOCAT_MAP_B64` (mapa base64 de ~14 Auto-Categorias de Compras por tipo de Material/Serviço), `CST_CLIENTE_FORNECEDOR_DEFAULTS_B64` (defaults para registrar um Cliente/Fornecedor), `CST_FORM_TEMPLATE_LZSS` (template do formulário, comprimido).

> Segredos (`CST_SESSION_SECRET`, URLs de webhook com token embutido) existem mas não foram duplicados aqui — estão ao vivo no Maestro e no `.env` local. Consulte a API diretamente quando precisar deles.

## O que ainda não foi levantado (próximos passos possíveis)

- Módulo **CMDB/ICs** — fora de escopo por decisão explícita nesta rodada (2026-08-05).
- Conteúdo completo do CRON (payload exato da chamada de autenticação).
- Auto-Categorias reais por trás dos IDs referenciados (7983 etc.) — não confirmadas via API de Auto-Categorias.

## Alterações feitas em 2026-08-12: rebranding parcial "Nexo" + Cron de autenticação novo + pacote portátil

- **Embed 000004** ("aba comprAI" no Space/Portal do Operador, aponta pro Maestro 8238) renomeado pra **"Nexo"** (`Titulo` e `NomeAbaOper`). O Maestro 8238 já estava com `Nome:"NEXO"` de uma sessão anterior. Logo do app ainda pendente — sem endpoint de upload de ícone de Maestro na API (só o Painel resolve, ver `memory.md` da sessão 2026-08-12).
- **Cron novo `CRON_comprai_auth` (Chave `000003`)**, réplica exata de `CRON_access_token_Ronaldo` (Chave `000001`). Objetivo: parar de expor o nome de uma pessoa específica num Cron compartilhado por todos os Maestros do comprAI, essencial pra portabilidade. **Migrado e testado ao vivo em 4 dos 8 Maestros** (8451, 8474, 8197, 8276); os outros 4 (8238, 8195, 8495, 8162) bloquearam no teto de payload do token de API (413) — continuam no Cron antigo até alguém rodar a migração pelo caminho de cookies de sessão. **Não desativar `CRON_access_token_Ronaldo` até isso ser concluído.**
- **Novo diretório `packaging/`** dentro desta skill: ferramenta própria de export/import (`export.js`/`import.js`, Node.js) pra empacotar os 8 Maestros + 11 Tables + 3 Embeds do comprAI e recriar em outro ambiente Desk Manager. Ver `packaging/README.md` pra uso e limitações conhecidas (teto de payload, TPerms não capturado, `--apply` ainda não testado contra um ambiente de destino real).

## Alterações feitas em 2026-08-05: Alçada de RC vinculada à classificação por IA

**Pedido:** vincular as regras de configuração do front "Configurações RC" (que eram só um protótipo salvando em `localStorage`) aos registros de RC, com cada regra individualmente habilitável/desabilitável, aplicando somente a `RC_Compras`. Escopo travado com o usuário: só o Maestro **Configurações RC** (8276) foi alterado — `Spend Analysis Agent` e `Alçada de Requisições Agent` continuam com o prompt de IA hardcoded (Comprador/Gestor/Diretor/VP), sem mudança.

**Nova Table:** `Config_Alcada_RC` (Chave `000005`, endpoint de dados `TablesMaestro5`) — linha única com todas as regras + toggles. Mapeamento de colunas:

| Campo | Conteúdo |
|---|---|
| Campo26 | alcada_categoria_ativo (S/N) |
| Campo27 | alcada_categoria_regras (JSON: [{categoria,limite,aprovador}]) |
| Campo28 | alcada_equipe_ativo (S/N) |
| Campo29 | alcada_equipe_regras (JSON: [{equipe,aprovador}]) |
| Campo30 | auto_aprovacao_ativo (S/N) |
| Campo1 | auto_valor_limite (number) |
| Campo31 | auto_aprovacao_categorias (JSON array de strings) |
| Campo32 | aprovadores (JSON: [{nome,cargo,vinculo,alcada,escalar}]) — sempre ativo, sem toggle |
| Campo33 | escalonamento_valor_ativo (S/N) |
| Campo2 / Campo3 | escalonamento_valor_minimo / maximo (number) |
| Campo34 | email_notificacao_ativo (S/N) |
| Campo35–39 | smtp_host, smtp_porta(Campo4), smtp_seguranca, smtp_usuario, smtp_senha, smtp_remetente |
| Campo40 / Campo41 | notificar_rc_cancelada / notificar_rc_devolvida (S/N) |

**Constante nova no Maestro 8276:** `CST_MAESTRO_URL` = webhook do próprio Maestro (mesmo padrão do `CST_MAESTRO_URL` do comprAI Master), usada pelo front para se auto-chamar.

**Blocos novos no Fluxo do Maestro 8276** (sob `TRUE_Existe_Tipo_de_Acao.HTTP_Registros_RC`, como siblings de `CASE_Classificar`):
- `CASE_CarregarConfigAlcada` → `HTTP_Carregar_Config_Tela` (lista `TablesMaestro5`) — usado pelo front no load da tela.
- `CASE_SalvarConfigAlcada` → `HTTP_Salvar_Config_Alcada` (PUT `TablesMaestro5`, upsert pela `Chave` da linha) — usado pelo front no save.
- Dentro de `CASE_Classificar`, inserido `HTTP_Carregar_Config_Alcada` (lista `TablesMaestro5`) → `PARSE_Montar_Prompt_Alcada` (Python: monta o texto de alçada dinamicamente, só incluindo os blocos de regra com toggle "S"; se tudo estiver desligado, força `dentro_alcada=false` e recomendação manual) → `HTTP_Prompt_IA` agora usa `system: "{{PARSE_Montar_Prompt_Alcada.system}} ANALISE SOMENTE O REGISTRO..."` em vez do texto de alçada fixo.

**Front-end (`PARSE_Page_Html`) reescrito:** carrega a config real via `fetch(CST_MAESTRO_URL, {acao:'CarregarConfigAlcada'})` no load (em vez de dados de exemplo fixos) e salva via `fetch(..., {acao:'SalvarConfigAlcada', ...})` (em vez de `localStorage`). Campo de senha SMTP nunca é ecoado de volta ao front; se salvo em branco, o backend mantém o valor anterior (evita apagar a senha sem querer).

**Bug pré-existente encontrado e corrigido (não introduzido por esta mudança):** o bloco `PARSE_Tipo_da_acao` (que já existia, entre `TRUE_Existe_Tipo_de_Acao` e `HTTP_Registros_RC`) tinha `response_model: {"acao": "{{Tipo_da_acao}}"}` — uma referência quebrada (o bloco se chama `PARSE_Tipo_da_acao`, não `Tipo_da_acao`) que quebrava com erro 500 assim que qualquer `acao` era enviada ao webhook. Nada consumia a saída desse bloco (confirmado por busca no fluxo inteiro). Ele foi **removido do `tree` e do `config`**, ligando `TRUE_Existe_Tipo_de_Acao` direto em `HTTP_Registros_RC`. Isso significa que **o `CASE_Classificar` original provavelmente nunca funcionou via webhook antes desta correção** — vale avisar se algo dependia desse comportamento estar quebrado (não deveria).

**Validado em produção:** load/save round-trip confirmado (toggle "Aprovação por Equipe" alternado S→N→S com persistência real). Classificação real disparada no registro 67 (Chave da RC) — a IA retornou `nivel_aprovacao_necessario: "Ana Ribeiro - Gerente de TI"`, o aprovador exato configurado para a categoria "Tecnologia da Informação" na Table nova, confirmando que a regra configurada está realmente influenciando a classificação (não é mais o hardcode genérico Comprador/Gestor/Diretor/VP).

**Caveat cosmético menor:** o campo `smtp_remetente` parece ser truncado pela plataforma ao salvar (perdeu o `<email>` do formato `Nome <email>` — provavelmente sanitização de `<`/`>` em campos texto do Table). Não afeta a integração de alçada; só relevante se o SMTP desse Maestro for de fato usado para enviar e-mail no futuro.

## Alterações feitas em 2026-08-05: Correção do "Gerar RFQ" (RFQ Agent, Chave 8195)

**Diagnóstico:** toda RFQ gravada em `RFQ_Compras` (TablesMaestro3) via botão "Gerar RFQ" saía com os campos embaralhados. Duas causas distintas, ambas corrigidas:

1. **Bug no backend (`HTTP_Salva_RFQ`):** o bloco aplicava um deslocamento de `-1` em cada campo (`RFQ.CampoN = payload.Campo(N-1)`) e ainda gravava `Campo27` (ChaveRFQ) sempre em branco — mas o front-end (`payloadRC()`) já envia o payload com os nomes de campo corretos e finais da tabela RFQ (1:1, sem precisar de deslocamento). Corrigido para mapeamento direto `RFQ.CampoN = payload.CampoN` para N=26..52, incluindo o ChaveRFQ que antes nunca era salvo.
2. **Bug no front-end (`payloadRC()`), descoberto só depois da correção acima:** `RC_Compras` e `RFQ_Compras` têm "Status" e "Solicitante" em ordem trocada entre si (RC: Campo32=Solicitante, Campo33=Status · RFQ: Campo33=Status, Campo34=Solicitante). O front já tentava compensar isso, mas invertido — mandava Solicitante em `Campo33` e Status em `Campo34`, quando deveria ser o contrário. Corrigido a atribuição desses dois campos em `payloadRC()`.

**Validado com teste real de ponta a ponta** (RC #58, Macbook) — os 27 campos do novo registro RFQ (Chave 72) conferem exatamente com a RC de origem, incluindo Status, Solicitante e ChaveRFQ.

**Payload próximo do limite de 150KB:** essa página HTML (65KB) é bem maior que a de Configurações RC. Ao tentar publicar o Fluxo corrigido, o primeiro deploy retornou `413 Request Entity Too Large`. Precisei minificar o HTML/CSS/JS (remover comentários e espaços, sem alterar lógica) para caber no limite de payload via token de API — o wire body final ficou em ~130KB. **Se for necessário editar esse Maestro de novo e o conteúdo crescer**, pode ser preciso repetir a minificação ou usar cookies de sessão do browser (ver seção "Limite de tamanho" do Fluxo na skill).

**Registros de teste criados durante a validação** (não apagados, aguardando decisão do usuário):
- `RFQ_Compras` Chave 71 — criado ainda com o bug do front-end ativo (Status/Solicitante trocados), útil só como "antes" de comparação.
- `RFQ_Compras` Chave 72 — criado já com os dois fixes, todos os campos corretos.
- Os registros pré-existentes Chave 69 e 66 (criados antes de qualquer correção) **continuam corrompidos** — não foram tocados.

**Bugs conhecidos e NÃO corrigidos ainda (fora do escopo desta correção):**
- `HTTP_Busca_RFQ` busca por `{{BEGIN_init.chave}}`, mas o payload do front nunca envia um campo `chave` (só `Campo26..52` + `acao`) — a busca sempre roda vazia e o resultado não é usado por nada. "Gerar RFQ"/"Regerar RFQ" sempre INSERE um registro novo, nunca atualiza um existente — historicamente vai acumulando duplicatas por RC.
- `HTTP_Lista_RFQ` roda em todo carregamento de página mas o resultado nunca é referenciado no HTML/JS — chamada desperdiçada.
- **"Mapa Comparativo" (IA) não existe no backend** — o front chama `acao: "Mapa Comparativo"` mas não há nenhum `CASE`/chamada de IA para esse valor no Fluxo. Falha silenciosamente (retorna um mapa vazio, sem erro visível).
- A lista de "fornecedores homologados" no front é estática (hardcoded no JS), não vem da Table `FornecedoresERP` (que está vazia, reservada para uma integração externa via Lakehouse/Parquet ainda não conectada).

## Iniciativa em andamento (2026-08-05): Sourcing de Fornecedores por IA para RFQ

**Pedido do usuário:** evoluir o "Gerar RFQ" para, ao criar a cotação, a IA sugerir 3 fornecedores homologados (cadastrados como `Cliente` com `Fornecedor=S`) + 1 fornecedor de mercado (via busca/conhecimento geral), enviar e-mail de convite para eles (com o Maestro em cópia via `TokenEmail` para rastrear a troca), transformar cada fornecedor num Solicitante real (login/senha) no Desk Manager, e depois construir um painel de acompanhamento/negociação com histórico completo. A "Mapa Comparativo" atual deve sair do ar (já não funcionava mesmo). Fase 1 (em construção): sugestão de fornecedores + convite. Fase 2 (ainda não iniciada): painel de histórico/negociação.

### Decisão de arquitetura: Maestro dedicado, não tudo dentro do RFQ Agent

O "RFQ Agent" (8195) já está perto do limite de payload (~130KB, exigiu minificação para caber). Em vez de continuar empacotando lógica nova ali, criei um **Maestro novo e enxuto**: `RFQ - Sourcing de Fornecedores (IA)`, **Chave 8451**. Isso também serve ao requisito de portabilidade — Maestros menores e com responsabilidade única são mais fáceis de mover/entender em outro ambiente de cliente.

### Portabilidade (requisito do usuário: "fácil mover para ambiente do cliente")

**Risco identificado:** os blocos HTTP referenciavam Tables por número sequencial fixo (`TablesMaestro1`, `TablesMaestro3`...) — esse número é específico deste ambiente e quebraria silenciosamente (ou pior, escreveria na Table errada) em outro cliente. Corrigido com o mesmo padrão que o `comprAI Master` já usava: todas as URLs de Table/API viram **constantes `CST_*`** no Maestro, nunca strings fixas no corpo dos blocos.

**Constantes adicionadas** (tanto no RFQ Agent 8195 quanto no novo Maestro 8451):
`CST_TABLE_RC_URL`, `CST_TABLE_RFQ_URL`, `CST_TABLE_RFQ_FORNECEDORES_URL`, `CST_TABLE_RFQ_PROPOSTAS_URL`, `CST_CLIENTES_URL`, `CST_USUARIOS_URL`, `CST_AI_URL`.

**Para mover este sistema a outro ambiente de cliente:** recriar as Tables com o mesmo schema (Config_Alcada_RC, RFQ_Fornecedores, RFQ_Propostas, e as 4 já existentes), depois só atualizar o *valor* dessas constantes em cada Maestro para os números de Table reais do novo ambiente — não precisa tocar no código dos blocos. Os blocos HTTP referenciam `{{CST_X}}` diretamente; blocos Python não conseguem ler `{{CST_X}}` no meio do código, então usam um bloco `PARSE_Config_*` (JSONata) intermediário que materializa as constantes em `memoria`, e o Python lê de lá (`memoria["PARSE_Config_Sourcing"]["clientes_url"]`). Isso é o mesmo padrão já usado pelo `comprAI Master` (`PARSE_Config` + Python lendo `memoria["PARSE_Config"]`).

**Ainda pendente de retrofit:** "Configurações RC" (8276) ainda tem `https://api.desk.ms/TablesMaestro1` e `TablesMaestro5` hardcoded nos blocos HTTP em vez de constantes — não fiz esse retrofit ainda, fica como próximo passo se quisermos portabilidade total.

### Novas Tables (além de `Config_Alcada_RC` já documentada acima)

| Chave | Nome interno | Título | Papel |
|-------|--------------|--------|-------|
| 000006 | TablesMaestro6 | **RFQ_Fornecedores** | Rastreia quais fornecedores foram sugeridos/convidados por RFQ: ChaveRFQ, ChaveRC, Tipo (Homologado/Mercado), ChaveCliente, ChaveSolicitante, NomeFornecedor, EmailFornecedor, MotivoSugestao (da IA), Status, TokenAcesso, DataConvite, DataResposta |
| 000007 | TablesMaestro7 | **RFQ_Propostas** | Propostas recebidas: ChaveRFQ, ChaveFornecedorRFQ, NomeFornecedor, Preco, PrazoEntrega, CondicaoPagamento, Observacoes, DataEnvio, Status |

### Maestro novo: `RFQ - Sourcing de Fornecedores (IA)` (Chave 8451)

Fluxo enxuto (7 blocos): `BEGIN_init → PARSE_Authorization → IF_Existe_Tipo_de_Acao → CASE_Sugerir_Fornecedores → PARSE_Config_Sourcing → PARSE_Sugerir_Fornecedores`.

**`PARSE_Sugerir_Fornecedores` (Python):** busca `Clientes` com `Fornecedor=S` (via `/Clientes/lista` + `/Clientes` para pegar `Observacoes` de cada um), monta prompt para `deskmanager.ai.prompt` pedindo até 3 homologados da lista real + 1 de mercado (conhecimento geral da IA, sem busca web real disponível na plataforma — ver nota abaixo), e **valida a resposta da IA antes de confiar nela**.

**⚠️ Achado importante — a IA alucina fornecedores homologados que não existem.** Em teste real, mesmo com instrução explícita para nunca inventar, a IA retornou 2 fornecedores "homologados" fictícios (nomes plausíveis, `chave_cliente` e `email` null) que não estavam na lista real enviada. Por isso o Python **descarta qualquer sugestão tipo="homologado" cujo `chave_cliente` não bata exatamente com um Cliente real retornado pela API** — nunca confia no nome/email que a IA escreveu, sempre resolve os dados reais a partir do cadastro oficial pela chave.

**⚠️ Vazamento de segurança corrigido:** o bloco Python inicialmente foi escrito sem a diretiva `#python,response!`, o que fazia o Maestro devolver **todas as variáveis locais do Python na resposta do webhook — incluindo o token de autenticação real** (`Authorization`) usado para chamar `api.desk.ms`. Como o webhook é uma URL pública, isso vazava a credencial para qualquer chamador. Corrigido: bloco agora usa `#python,response!` e monta `response = {"sugestoes_json": ...}` explicitamente, retornando só o campo pretendido. **Lição registrada na skill** — todo bloco Python terminal de uma ação exposta via webhook precisa dessa diretiva.

**Limitação conhecida — "fornecedor de mercado" não tem busca web real:** o usuário pediu para "buscar na rede" um fornecedor de mercado. A plataforma Desk Manager (`deskmanager.ai.prompt`) não expõe uma ferramenta de busca web ao Maestro — a sugestão de mercado vem do conhecimento geral do modelo de IA, não de uma pesquisa ao vivo. Testado com "Macbook Pro M4" → sugeriu "Apple Inc." (conhecimento geral, plausível mas não é resultado de busca real). Se busca real for essencial, precisaria de uma API de busca externa (ex: Bing/Google/SerpAPI) chamada via `requests` dentro do Python — nenhuma chave de API dessas foi fornecida ainda.

**Testado e funcionando:** chamada real ao webhook com item="Macbook Pro M4" retornou 1 homologado válido (Desk Manager Ltda, único fornecedor real cadastrado hoje) + 1 sugestão de mercado, ambos corretamente validados.

### Próximos passos (não implementados ainda, aguardando o usuário)

1. **Criação de Cliente (se "mercado") + Solicitante com login/senha + link de acesso (SSO)** para cada fornecedor sugerido, ao operador clicar em "Convidar" — usa `PUT /Usuarios` (API oficial, cria login com `Senha`/`ConfirmaSenha`) e `POST /Usuarios/sso` (gera URL de login direto, mais seguro que mandar senha por e-mail).
2. **Envio de e-mail de convite** via bloco `SMTP` nativo do Maestro (já usado em "Alçada de Requisições Agent" — `to`, `from`, `subject`, `body` HTML), com o `TokenEmail` do Maestro em cópia para rastrear a troca.
3. **Página de submissão de proposta para o fornecedor** — decisão de design: em vez de depender da sessão do Portal do Solicitante (não testável sem browser real), a submissão vai usar um **link com token explícito** (`?rfq=X&fornecedor=TOKEN`) no padrão já comprovado de todo o comprAI, enquanto a conta de Solicitante real cobre o acesso "oficial" ao portal em paralelo.
### Atualização final (mesma sessão): fluxo completo funcionando

Depois de uma sequência longa de depuração, o fluxo **Sugerir Fornecedores → Convidar Fornecedor** está funcionando de ponta a ponta: sugestão por IA (validada contra cadastro real) → criação/reaproveitamento de Cliente → criação/reaproveitamento de Solicitante com login+senha → geração de link SSO → gravação em `RFQ_Fornecedores` → envio de e-mail real via SMTP. Testado e confirmado com `deskmanager@meajuda.ai` (autorizado pelo usuário).

**⚠️ Limitação de portabilidade descoberta e NÃO resolvida:** as constantes `CST_TABLE_*` (URLs de Table) **não resolvem de forma confiável** no Maestro 8451 — o motor deixa `{{CST_X}}` como texto literal não substituído (`NameError: name 'CST_X' is not defined` dentro do Python), mesmo com a constante criada e confirmada via `PUT /Maestro`. Testei extensivamente: nome curto vs longo, delay de propagação, deploy separado da criação da constante — nada resolveu. Por outro lado, `CST_CLIENTES_URL`, `CST_USUARIOS_URL`, `CST_AI_URL` (endpoints oficiais fixos, não dependem do número da Table) **funcionam perfeitamente** desde o início. Não cheguei a uma causa raiz definitiva — pode ser um limite de quantidade de constantes por Maestro, uma característica não documentada do motor, ou algo específico deste Maestro. **Workaround aplicado:** URLs de Table (`TablesMaestro6`, `TablesMaestro4`) ficaram **hardcoded como literais** dentro do bloco Python `PARSE_Provisionar_Fornecedor`, com um comentário no código apontando exatamente o que editar ao mover para outro ambiente de cliente. Isso significa que a portabilidade total deste Maestro específico exige edição manual dessas 2 linhas — não é 100% "trocar uma constante e pronto" como o resto do sistema.

**⚠️ Outro achado:** o bloco SMTP nativo **não aceita o campo `cc`** — incluí-lo causa uma falha opaca (`"[Errno 16] Device or resource busy"`), sem relação nenhuma com credenciais ou sintaxe. Removido. **A ideia original de rastrear a troca via `TokenEmail` em cópia (CC) ainda não foi implementada** — precisa de uma abordagem alternativa (ex: enviar duas chamadas SMTP separadas, uma pro fornecedor e outra pro endereço de rastreio) quando essa parte for retomada.

**⚠️ Corrupção de produção durante esta sessão (já corrigida):** o bug documentado de `+`→espaço (ver seção "Troubleshooting" da skill) corrompeu a página do RFQ Agent (8195) em produção — os 420 sinais `+` do JavaScript viraram espaço, quebrando a página inteira. Causa: chamei `PUT /Maestro` com `Menu=Maestro` (pra adicionar constante) enquanto o Fluxo ao vivo já continha `+`. **Restaurado e confirmado** (420/420, sintaxe válida). Lição aplicada a partir daí: nunca misturar "adicionar constante" com "buscar+editar+reimplantar Fluxo" no mesmo script; sempre conferir contagem de `+` antes/depois de qualquer `Menu=Maestro`.

**Registros de teste em `RFQ_Fornecedores`:** Chaves 73 e 74, ambos para "Desk Manager Ltda" / `deskmanager@meajuda.ai` — dados de teste, não fornecedores reais. Considerar limpar antes de uso em produção.

### Ainda não implementado (próximos passos) — SUPERADO, ver seção abaixo

~~1. Rastreio de e-mail via cópia (mailhook) — precisa de solução alternativa ao `cc`.~~ Resolvido (2 envios SMTP separados).
~~2. Página de submissão de proposta para o fornecedor~~ Existe e foi testada — Maestro 8474.
~~3. Painel de controle / histórico de negociação (Fase 2, nem começada).~~ Construído por outra pessoa (Maestro 8495 + Table RFQ_FUP) e testado.

## ⚠️ RECONCILIAÇÃO 2026-08-06 — outras pessoas trabalharam no ambiente

Na madrugada de 2026-08-06, outra(s) pessoa(s) evoluíram significativamente este sistema em paralelo. **Ver `knowledge/fluxo-completo-rfq-testado.md` para o mapeamento completo, testado, da arquitetura atual.** Resumo:

- **RFQ Agent (8195) foi totalmente reescrito** — de HTTP blocks + JS gigante pra uma arquitetura limpa em blocos Python (`#python,resultado!` + função `logica(memoria)`), reduzindo a página de ~65KB pra ~33KB.
- **Meu Maestro de Sourcing (8451) continua em uso** — o novo RFQ Agent chama ele diretamente pra sugestão/convite de fornecedores. Não foi substituído.
- **Meu Maestro "Portal do Fornecedor" (8474)**, que criei vazio, foi preenchido por essa outra pessoa com uma implementação completa (carregar RFQ por token, enviar proposta com anexo, variante para portal logado).
- **Maestro novo: "RFQ - Operações de Cotação" (8495)** — cobre Follow-up (manual e automático), Mapa Comparativo (IA + pesos configuráveis), Aprovação de Cotação, geração de Ordem de Compra, envio para ERP externo, gestão de Templates de e-mail e configuração do módulo RFQ. Não existia no meu plano original.
- **Tables novas:** `Config_RFQ` (000008), `RFQ_Templates` (000009), `RFQ_FUP` (000010 — a timeline/histórico que eu ainda não tinha construído), `OC_Compras` (000011).
- **`RFQ_Propostas` foi estendida** com uma nova coluna `Campo34` (Preço em texto/R$), mantendo `Campo1` como legado.
- Todo o pipeline foi **testado de ponta a ponta com sucesso** em 2026-08-06 — ver o arquivo de fluxo completo para o passo a passo exato com nomes de `acao` e payloads.
