# -*- coding: utf-8 -*-
"""Texto escrito a mao por modulo (markdown simples). As tabelas de acoes/tables/campos sao geradas pelo build.py
a partir de analise.json e inventario.json (codigo publicado no iagentics)."""

MODULOS = [
{
"arquivo": "01_Casca_e_Abertura_de_RC",
"titulo": "Módulo 01 — Casca do Nexo e Abertura de RC",
"maestros": ["8238", "8286", "8657", "8653"],
"donas": [1, 20, 17, 18],
"resumo": """
**Para que serve:** é a porta de entrada do Nexo. O Maestro **8238 NEXO** entrega duas coisas:
1) a **casca** do operador (menu, Home por perfil, MIA, botão Suporte, pesquisa de satisfação) e
2) o **formulário de RC** do Portal do Solicitante, com todo o backend de gravação da requisição.

| Maestro | Papel |
|---|---|
| 8238 NEXO | Casca + formulário + backend da RC (`PARSE_App`) + constantes do produto |
| 8286 Formulario_Compras_Abertura_RC | Template HTML antigo do formulário (estático, só `PARSE_Html`) |
| 8657 Validação de Requisições (IA) | Valida a RC antes de gravar (modos leniente/equilibrado/rigoroso/custom) |
| 8653 Catálogo de Materiais e Serviços | Busca e importação do catálogo (Table 17) |
""",
"fluxo": """
**Como a requisição chega até a tabela (8238):**

- `BEGIN_init` → `PARSE_Config` (lê constantes) → `IF_MiniApp` (`$exists(operador_cod)`):
  - **TRUE (operador):** `PARSE_MiniApp` + `PARSE_External_MiniApp` montam a **casca** (menu por perfil, frames dos módulos via `CST_NX_FRAMES_B64`, ctx HMAC `nx1.` assinado com `CST_NX_SECRET`, validade 12 h).
  - **FALSE (portal ou ação):** `PARSE_App` — se vier `case`, executa a ação; se vier `usuario_cod`, renderiza o formulário; senão devolve "Este conteúdo deve ser acessado pelo Portal do Solicitante".
- O formulário fala com o próprio 8238 enviando `case` + `context_token` (HMAC de sessão com `CST_SESSION_SECRET`, validade `CST_SESSION_TTL`, renovado por `renovar_sessao`).

**Gravação de uma RC (`case=submit_rc`, função `process_submit`):**
1. Confere o `context_token` e a chave de idempotência (`idempotency_key`): reenviar não duplica.
2. Tipo "Cadastro de Fornecedor" → `process_supplier` (cria Cliente no Desk; não grava RC).
3. **Duplicidade:** se `Table 5.Campo45 = S`, procura RC parecida do mesmo solicitante na janela `Campo46` (dias); bloqueia salvo `forcar_duplicata = "S"`.
4. **Validação por IA** (chama o 8657); RC inválida volta com os motivos.
5. **Alçada determinística** (`calcular_alcada`, lê **Table 5 Chave 70 pela rota singular**) e aprovador indicado (flag `CFG:aprovacao_gestor` na Table 21).
6. Grava 1 linha por item na **Table 1** (status `Pendente abertura de chamado`), código `RC-…-NN`, pacote em `Campo52`.
7. Sobe anexos para a Table 1 (**exige Table com Anexo = S**).
8. Abre **1 chamado no Desk por pacote** (`ticket_create`, autocategoria por categoria via `CST_AUTOCAT_MAP_B64`).
9. Atualiza o status para `Aberto` ou `Aguardando Aprovador Indicado` (+ evento `AprovadorIndicadoPendente`) e grava o evento `Criacao` na Table 21.
""",
"regras": """
- Sem `usuario_cod` (portal) o formulário não abre.
- Operador sem solicitante com o mesmo e-mail: o 8238 **cria o solicitante** sozinho (cliente mais comum do domínio; senão o cliente 1).
- Status possíveis da RC gerados aqui (Table 1, `Campo33`): `Pendente abertura de chamado`, `Aberto`, `Aguardando Aprovador Indicado`, `Erro ao abrir chamado`.
- Rascunhos: Table 20, isolados por solicitante (`Campo26 = uid`), com expiração.
- A MIA (`mia_chat`) só sugere/preenche; quem envia é o usuário.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Campos/visual do formulário | Constante `CST_FORM_TEMPLATE_LZSS` do 8238 (HTML comprimido LZSS; ver `_lzss.py`) |
| Regra de gravação, duplicidade, chamado | 8238 `PARSE_App` → `process_submit` |
| Menu, Home, frames, MIA da casca | 8238 `PARSE_External_MiniApp` e constante `CST_NX_FRAMES_B64` |
| Masters fixos | Constante `CST_NX_MASTERS` (o normal é dar perfil master pela tela Acessos) |
| Mapa categoria → autocategoria do chamado | Constante `CST_AUTOCAT_MAP_B64` |
| Critério da validação por IA | Table 18 (tela de configurações) ou 8657 `PARSE_Validador` |
| Busca/importação do catálogo | 8653 `PARSE_Router` |
""",
"riscos": """
- **cvhhmg:** a Table de RC foi criada **sem anexo** (cota) → anexos enviados na RC devem falhar lá (a RC grava, o anexo não). Confirmar e decidir com a Desk.
- A casca no cvhhmg tem `SUP.url` vazio → botão Suporte oculto até instalar o Agente de Gestão.
- O 8238 gasta ~1 execução a cada 20 min por usuário com a tela aberta (`renovar_sessao`).
""",
},
{
"arquivo": "02_Alcada_e_Configuracoes",
"titulo": "Módulo 02 — Alçada (aprovação da RC) e Tela de Configurações",
"maestros": ["8162", "8276"],
"donas": [5, 4, 8, 29, 31, 38],
"resumo": """
**Para que serve:** decidir **quem aprova** cada RC (alçada por categoria, equipe, valor, auto-aprovação, escalonamento, SLA) e permitir ao master configurar alçada, RFQ, SMTP e Master Data.

| Maestro | Papel |
|---|---|
| 8162 Alçada de Requisições Agent | Tela de classificação/aprovação; ações `Classificar` (IA), `Aprovar`, `Reprovar`, `ListarRegistros`, `SLAEscalonar` (cron) |
| 8276 Configurações RC | Tela de configurações: carregar/salvar alçada (Table 5), RFQ (Table 8), SMTP de teste (Table 4), Master Data (chama 8684) |
""",
"fluxo": """
- **Classificar (8162):** lê as RCs (Table 1) + regras (Table 5) + fornecedores → monta o prompt (`PARSE_Montar_Prompt_Alcada`) → IA do Desk (`HTTP_Prompt_IA`) → grava a análise em `Table 1.Campo54/55`.
- **Aprovar / Reprovar (8162):** atualiza `Table 1.Campo33` (`Aprovado` / `Reprovado`), grava evento `Aprovacao`/`Reprovacao` na Table 21, avisa por e-mail (`HTTP_Aviso_de_Aprovado/Reprovado`, SMTP da Table 4) e, se o e-mail falhar, notificação interna. Na aprovação também prepara a RFQ (Tables 25/26).
- **SLAEscalonar (8162, `CRON_SLA_Alcada` 9h):** RC parada ≥ `Table 5.Campo48` dias → evento `Escalonamento_SLA` + e-mail (`HTTP_Aviso_SLA`). Hoje **desligado** (`Campo47 = N`).
- **8276:** `CarregarConfigAlcada`/`SalvarConfigAlcada` (Table 5), `CarregarConfigRFQ`/`SalvarConfigRFQ` (Table 8), `EnviarEmailTeste` (Table 4), `MasterData` (repassa ao 8684), `Classificar` (prévia de alçada com IA).
""",
"regras": """
- A configuração de alçada é **um registro só**: Table 5, **Chave 70** (no iagentics). Quem lê pela rota singular (`POST /TablesMaestro5 {"Chave":70}`) — o 8238 — funciona.
- Reprovar exige motivo.
- Valores em `Campo1–4` da Table 5 são numéricos (colunas < 26); os demais são texto/JSON.
- Tables 29, 31 e 38 (versões v2/v3 da alçada e "aprovador obrigatório") **não são lidas por nenhum Maestro** — legado.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Regra de cálculo da alçada na abertura | 8238 `PARSE_App` → `calcular_alcada` / `_calcular_alcada_bruto` |
| Prompt da classificação por IA | 8162 `PARSE_Montar_Prompt_Alcada` |
| E-mails de aprovado/reprovado | 8162 `HTTP_Aviso_de_Aprovado` / `HTTP_Aviso_de_reprovado` |
| Escalonamento por SLA | 8162 `PARSE_SLA_Escalonar` + `CRON_SLA_Alcada` |
| Tela de configurações | 8276 `PARSE_Page_Html` |
""",
"riscos": """
- **Crítico (iagentics):** 8276, 8162 e 8784 leem a Table 5 por `/lista`, que devolve "Este método não pode ser acessado diretamente" → as regras aparecem desligadas e o Salvar não grava. Provável causa: perfil do operador da API sem permissão na Table (mesmo caso corrigido no cvhhmg). Ver INCIDENTE-000004.
- 8276 não tem assinatura HMAC: quem tem o endereço do webhook altera alçada e SMTP.
- Slack/Teams (`Table 5.Campo52–55`): existe no código do 8162, mas está quebrado e sem tela.
""",
},
{
"arquivo": "03_Central_de_Compradores",
"titulo": "Módulo 03 — Central de Compradores (perfis, aprovações, MIA)",
"maestros": ["8784"],
"donas": [21, 42, 28, 40],
"resumo": """
**Para que serve:** é o "cérebro" de acessos e aprovações do Nexo. Concentra **36 ações**: perfis e compradores, aprovação do gestor indicado, aprovação da seleção por alçada de valor, ausência/delegação, edição de RC, Home por perfil, MIA (chat, comandos `/`, agente), centros de custo, base de fornecedores e pesquisa de satisfação.

Todas as ações passam pelo **guard HMAC** (`_nx_guard`): confere o ctx `nx1.` (assinado com `CST_NX_SECRET` do 8238), descobre os perfis do e-mail e nega se não tiver o nível exigido. A coluna "Perfil exigido" abaixo vem desse guard.
""",
"fluxo": """
**Tabela de eventos (Table 21 `Nexo_Alcada_Auditoria`) — o "banco de configuração" do Nexo:**

| Campo | Conteúdo |
|---|---|
| Campo26 | Chave lógica: pacote da RC (`PAC-…`) ou prefixo + chave (`PERFIL:<email>`, `CFG:<chave>`, `COMP:<email>`, `AUSENCIA:<email>`, `SELECAO:<pacote RFQ>`, `APROVSEL:<pacote>`, `AJUSTEPRECO:<pacote>`, `FUP:<pacote>`, `SATISF:<email>`, `RESULTADO:<pacote>`) |
| Campo27 | Tipo do evento (`PerfilAcesso`, `ConfigNexo`, `CompradorConfig`, `Ausencia`, `Delegacao`, `Criacao`, `Aprovacao`, `AprovadoPeloAprovadorIndicado`, `RCEditada`…) |
| Campo28 | Ator (quem fez) |
| Campo29 | Data/hora |
| Campo30 | Justificativa / ciclo |
| Campo31 | JSON com os detalhes |

**Regra de ouro:** para cada chave lógica, **vale o registro mais recente** (`Campo29`, depois `Chave`). Nada é editado: tudo é acrescentado.

**Perfis:** evento `PERFIL:<email>` / `PerfilAcesso` com `{"perfis":[master|comprador|gestor|superaprovador], "ativo", "alias", "chave_operador"}`. Quem não tem perfil é **solicitante**. `CST_NX_MASTERS` (8238) também dá master.
""",
"regras": """
- `SalvarPerfil` recusa deixar o ambiente sem nenhum master ativo ("Precisa existir ao menos um responsável com acesso à Torre de Controle").
- Aprovador indicado: só o gestor indicado (ou seu delegado na ausência) aprova; o solicitante não aprova a própria RC; reprovar exige motivo.
- Seleção da cotação: `SugerirAprovadorSelecao` escolhe o aprovador pela faixa de valor (`CFG:alcada_compra`); `SolicitarAprovacaoSelecao` não aceita indicar a si mesmo; `DecidirAprovacaoSelecao` não aceita aprovar a própria indicação.
- `EditarRC`: só o dono, só enquanto pendente; depois de `Aprovado` a API recusa.
- `DestravarRC`/`ListarRCsTravadas`: só superaprovador.
- MIA: `MiaAgente` escolhe ferramentas **só de leitura**; `MiaComando` interpreta `/rc /rfq /nova /spend /mia /lembrete /aprovar /ajuda`.
- `PARSE_Config28`: tenta ler a Table 28 (compradores legado, bloqueada) — o dado vigente de compradores está em `COMP:` na Table 21.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Quem pode fazer o quê | `_nx_guard(memoria, '<nível>')` no início de cada `PARSE_<Ação>` |
| Home por perfil | `PARSE_HomePerfil` |
| Comandos `/` da MIA | `PARSE_MiaComando` |
| Agente da MIA (ferramentas) | `PARSE_MiaAgente` |
| Faixas de alçada da seleção | `PARSE_SalvarAlcadaCompra` / `PARSE_SugerirAprovadorSelecao` |
| Tela (abas Acessos, Compradores, Aprovações…) | `PARSE_Page_Html` |
""",
"riscos": """
- Tables 42 (`Nexo_Perfis`), 28 e 40 existem, mas os perfis e compradores vigentes estão na **Table 21**. Não confundir.
- A Table 21 cresce para sempre (só acrescenta). Leituras usam `Pesquisa` por prefixo; acompanhar desempenho.
""",
},
{
"arquivo": "04_Central_de_Cotacoes_RFQ",
"titulo": "Módulo 04 — Central de Cotações (RFQ)",
"maestros": ["8195"],
"donas": [26, 25, 27, 3],
"resumo": """
**Para que serve:** tela do comprador para as cotações: lista/kanban de RFQs, RCs aprovadas sem RFQ, dossiê (resumo, fornecedores, propostas e mapa, OC, histórico, insights), setup do que será cotado e modelos de setup. A tela orquestra os Maestros 8451 (fornecedores), 8495 (operações) e 8784 (aprovações), cujos endereços ficam embutidos no HTML (`OPS=…` etc.).
""",
"fluxo": """
- **GerarRFQ:** a partir de uma RC aprovada cria **1 linha por item** na **Table 26** (`Nexo_RFQ_Compras_v2`): `Campo26 = ChaveRC`, `Campo27 = RFQ-<pacote>-NN`, status em `Campo33`, comprador em `Campo53`. Congela a configuração vigente (Table 8) na **Table 25** (snapshot por RFQ). Idempotente (`ja_existia`).
- **SalvarSetupRFQ:** grava o setup (cabeçalho, colunas que o fornecedor preenche, variar por fornecedor) no JSON da Table 25.
- **Listar / Dossie:** juntam Tables 26, 6, 7, 10, 11, 21, 25 e 1. A visibilidade usa a identidade do ctx (`PARSE_ConfigNX`): master vê tudo; comprador vê as categorias vinculadas a ele (`COMP:`); sem vínculo configurado, vê tudo (fail-open).
- **Templates de setup:** Table 27.
""",
"regras": """
- A chave de tudo na cotação é o **pacote da RFQ** (`RFQ-<id>`), e cada item é `RFQ-<id>-NN`.
- A configuração usada por uma RFQ é a do **snapshot** (Table 25), não a atual — mudar a Table 8 não altera RFQs em andamento.
- Table 3 (`Nexo_RFQ_Compras`) é a versão antiga; o código atual usa a Table 26.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Tela da Central de Cotações | 8195 `PARSE_Page_Html` (135 KB; perto do limite de tamanho) |
| Geração da RFQ | 8195 `PARSE_GerarRFQ` |
| Quem vê quais RFQs | 8195 `PARSE_Listar` + `PARSE_ConfigNX` |
| Endereços dos outros Maestros usados pela tela | Constantes dentro do `PARSE_Page_Html` (`OPS=`, etc.) — o migrador remapeia |
""",
"riscos": """
- `PARSE_Page_Html` com 135 KB: novas funções devem ir para outro Maestro ou bloco, para não estourar o limite do fluxo.
- 8195 não usa o guard HMAC completo nas ações de escrita (só identidade para visibilidade).
""",
},
{
"arquivo": "05_Fornecedores_Sourcing_e_Portal",
"titulo": "Módulo 05 — Fornecedores: busca, convite e Portal do Fornecedor",
"maestros": ["8451", "8474"],
"donas": [6, 7, 10],
"resumo": """
**Para que serve:** encontrar e convidar fornecedores para uma RFQ e receber as propostas pelo Portal.

| Maestro | Papel |
|---|---|
| 8451 Sourcing de Fornecedores (IA) | Busca na base (Clientes do Desk), por CNPJ, sugestão por IA, **convite** |
| 8474 Portal do Fornecedor | Página pública por token: carregar a cotação e enviar proposta |
""",
"fluxo": """
- **Busca (8451):** lê **todos** os Clientes do Desk com `Fornecedor = S` de uma vez e pontua por descrição, categoria e nome, com sinônimos da IA (~1–3 s).
- **Convidar Fornecedor (8451 `PARSE_Provisionar_Fornecedor`):**
  1. Se o fornecedor não existe: cria **Cliente** + **Solicitante** no Desk (exige descrição ≥ 15 caracteres e 3 palavras).
  2. Grava o convite na **Table 6** (`Campo26 = pacote RFQ`, e-mail em `Campo32`, status `Campo34`, **token em `Campo35`**).
  3. `IF_Convite_OK` → envia o e-mail (`HTTP_Enviar_Convite_RFQ`, SMTP) + cópia de rastreio; evento na Table 10. Se o provisionamento recusar, devolve `ok = N` + `erro` e **não** envia e-mail.
- **Portal (8474):** o fornecedor abre o link com o token → `carregar` (itens da RFQ, setup da Table 25) → `enviar_proposta` grava a **Table 7** (1 proposta por fornecedor **por pacote**; itens no JSON `Campo45`; `Campo33 = Enviada` ou `Parcial`), atualiza o convite (Table 6) e a timeline (Table 10). `portal_proposta` é a versão usada pelo Portal do Solicitante ("Minhas Cotações").
""",
"regras": """
- **1 convite/token por pacote** (não por item): o mesmo token serve para todos os itens da cotação.
- Proposta parcial = item sem preço; o mapa trata como "não cotado".
- O convite reaproveita o Cliente existente pelo e-mail.
- O 8451 cria Clientes/Usuários **fora** das Tables do Nexo: limpezas de teste devem apagá-los também.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Algoritmo de busca/pontuação | 8451 `PARSE_Buscar_Fornecedor_Cadastro` / `PARSE_Sugerir_Fornecedores` |
| Regras do convite / cadastro automático | 8451 `PARSE_Provisionar_Fornecedor` (+ `CST_CLIENTE_FORNECEDOR_DEFAULTS_B64` do 8238) |
| E-mail do convite | 8451 `HTTP_Enviar_Convite_RFQ` + templates (Table 9) |
| Tela do Portal | 8474 `PARSE_Page_Html` / `PARSE_Portal` |
| Gravação da proposta | 8474 `PARSE_Enviar` |
""",
"riscos": """
- Sem SMTP no ambiente (iagenticshmg e cvhhmg hoje) o convite não chega ao fornecedor.
- "Fornecedor de mercado" vem do conhecimento da IA, sem busca na internet.
- Respostas por e-mail (fora do portal) não são lidas.
""",
},
{
"arquivo": "06_Operacoes_de_Cotacao_Negociacao_e_OC",
"titulo": "Módulo 06 — Operações de Cotação: follow-up, negociação, mapa, seleção e OC",
"maestros": ["8495", "8557"],
"donas": [11, 12, 9, 8],
"resumo": """
**Para que serve:** tudo o que acontece depois que as propostas chegam: cobrança (FUP), negociação (manual e automática), mapa comparativo, seleção (inclusive dividida), ajuste de preço, notificação de resultado, geração e acompanhamento da **OC** e envio ao ERP. São **24 ações** no 8495.

**Atenção:** o Maestro **8557 "Negociação Automática (IA)" está vazio** (só `BEGIN_init`). A negociação automática de verdade está no 8495 (`SalvarRegrasNegociacao`, `AvancarRodadaNegociacao`, `PararAutoNegociacao`, Table 12).
""",
"fluxo": """
- **FUP / FUPAutomatico:** e-mail ao fornecedor que não respondeu (intervalo e máximo em `Table 8.Campo6/7`), registra na Table 10. O automático depende do `CRON_FUP_RFQ` (8h).
- **MapaMatriz / MapaComparativo:** cruzam propostas (Table 7) × itens (Table 26) × setup (Table 25); score por pesos (`Table 8.Campo3–5,8,10`), conformidade (prazo máx. `Campo9`, prazos de pagamento `Campo30`, regras `Campo31`), melhor preço por linha. O comparativo usa IA.
- **SalvarSelecao:** grava `SELECAO:<pacote>` na Table 21 com as divisões por fornecedor; recusa se a soma ≠ quantidade; com `concluir=S` passa a "em aprovação" e calcula o total.
- **SolicitarAjustePreco:** registra o preço negociado (`AJUSTEPRECO:`) sem mudar o status da proposta.
- **Aprovação da seleção:** feita no 8784 (`APROVSEL:`). Antes dela, `EmpacotarOC` e `NotificarResultado` **recusam** (`aprovacao_pendente = S`).
- **NotificarResultado:** 1 e-mail por fornecedor (vencedor / não selecionado — **perdedor sem preço**); idempotente (`RESULTADO:` + Table 10); aceita `simular = S`.
- **EmpacotarOC:** 1 OC por fornecedor vencedor na **Table 11** (`Campo26 = OC-<pacote>-Fnn`, status `Campo35 = OC Gerada`, payload ERP em `Campo39`).
- **EnviarERP / AcompanharOC:** POST para `Table 8.Campo27` com `Campo28` (Authorization); status por `Campo37/38`. Sem endpoint → "Aguardando integração ERP".
- **EnviarPdfOC / ConfirmarAceite:** PDF da OC por e-mail ao fornecedor e aceite por token (`Table 11.Campo42/43`).
""",
"regras": """
- OC só sai com a seleção aprovada por alçada de valor.
- Notificação de resultado nunca envia preço ao perdedor e nunca envia duas vezes.
- Status da proposta (Table 7.`Campo33`): `Enviada`, `Parcial`; o ajuste de preço não altera.
- Status da RFQ (Table 26.`Campo33`) para gerar OC: precisa estar em "Cotação Aprovada".
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Cálculo do mapa/score | 8495 `PARSE_MapaMatriz` / `PARSE_Mapa` |
| Seleção dividida e validação | 8495 `PARSE_SalvarSelecao` |
| E-mails de FUP/negociação/OC | 8495 `HTTP_Email_FUP`, `HTTP_Email_Negociacao`, `HTTP_Email_PdfOC` + Table 9 |
| Geração da OC | 8495 `PARSE_EmpacotarOC` |
| Integração ERP | 8495 `PARSE_EnviarERP` / `PARSE_AcompanharOC` + Table 8 `Campo27/28/37/38` |
| Negociação automática | 8495 `PARSE_SalvarRegrasNegociacao` / `PARSE_AvancarRodadaNegociacao` (Table 12) |
""",
"riscos": """
- 8495 confia só no segredo do endereço (sem guard HMAC).
- Na migração para o cvhhmg, 2 gravações de OC caíam na table errada (referência `_put(H, 11)` não traduzida) — corrigido no destino, **não no migrador**.
- `PARSE_EmailEntrada` existe, mas o Nexo não lê caixa de entrada.
""",
},
{
"arquivo": "07_Spend_e_Torre_de_Controle",
"titulo": "Módulo 07 — Spend Analysis e Torre de Controle / Sala de Comando",
"maestros": ["8197", "8704"],
"donas": [],
"resumo": """
**Para que serve:** visão gerencial (somente leitura): gastos por categoria, fornecedor, centro de custo e mês; históricos de RFQ, RC e Spend; livro de OCs; saving; exportação CSV.

| Maestro | Papel |
|---|---|
| 8197 Spend Analysis Agent | `ListarPedidos` (Tables 11 e 26) e `Classificar` (análise por IA) |
| 8704 Torre de Controle Geral (Sala de Comando) | `Resumo`, `Dashboards`, `Historicos` — **só master** (identidade por `PARSE_ConfigNX` + perfis na Table 21) |
""",
"fluxo": """
- Não grava nada. Lê Tables 1 (RC), 26 (RFQ), 6 (convites), 7 (propostas), 11 (OC) e 21 (perfis/eventos).
- "Solicitado × OC" compara o valor estimado da RC com o valor das OCs.
""",
"regras": """
- Master por perfil (Table 21) **ou** por `CST_NX_MASTERS`.
- Período do `/spend` (MIA) e dos painéis: 30d, mês, trimestre, ano, intervalo de datas.
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Painéis da Sala de Comando | 8704 `PARSE_Dashboards` / `PARSE_Historicos` / `PARSE_Page_Html` |
| Análise de gastos | 8197 `PARSE_Page_Html` e `HTTP_Prompt_IA` |
""",
"riscos": """
- Leituras de tabela inteira (sem paginação): com volume alto, ficar de olho no tempo de resposta.
""",
},
{
"arquivo": "08_MasterData_Integracoes_Crons_e_Embeds",
"titulo": "Módulo 08 — Master Data, Integrações, Crons e Embeds",
"maestros": ["8684"],
"donas": [2, 22, 23, 19],
"resumo": """
**Para que serve:** cadastros de base (catálogo, fornecedores do ERP, financeiro/centros de custo), sincronização com o ERP e tudo o que liga o Nexo ao resto: API do Desk, IA, e-mail, crons e embeds.

| Maestro | Papel |
|---|---|
| 8684 MasterData – Conector ERP | `sincronizar` (grava Tables 17, 2 ou 23 conforme o tipo + log na 22), `listar_logs`, `reprocessar`, `enviar_documento`, `push_masterdata` |
""",
"fluxo": """
**Integrações**

| Com o quê | Como | Onde configura | Situação |
|---|---|---|---|
| API do Desk (`api.desk.ms`) | Token do `CRON_comprai_auth` (chaves do operador e do ambiente) | Cron | Em uso |
| IA | `deskmanager.ai.prompt` (blocos `HTTP_Prompt_IA` e chamadas em Python) | — | Em uso |
| E-mail | SMTP da **Table 4** (`Campo26 Id_uso`, servidor, usuário, senha, porta em `Campo1`) | Tela de configurações | iagentics ok; hmg e cvhhmg sem SMTP |
| ERP – OC | POST em `Table 8.Campo27` com header `Campo28` | Config. RFQ | Não ligado |
| ERP – Master Data | `Table 8.Campo34–36` | Config. RFQ | Não ligado |
| Chamados do Desk | 8238 abre 1 chamado por pacote de RC | `CST_SOLICITACAO_PORTAL`, `CST_AUTOCAT_*` | Em uso |
| Cadastros do Desk | Usuários, Clientes, Operadores, Departamentos, Locais | — | Em uso |

**Crons**

| Cron | Função |
|---|---|
| `CRON_comprai_auth` | Gera o token da API. **Todo Maestro do Nexo depende dele** (o fluxo precisa declarar `fluxo["cron"]`) |
| `CRON_FUP_RFQ` | 8h — follow-up automático (8495) |
| `CRON_SLA_Alcada` | 9h — escalonamento de aprovação (8162) |

**Embeds (iagentics)**

| Embed | Onde | Maestro |
|---|---|---|
| 000004 Nexo | Aba do Space (operador) | 8238 |
| 000005 Solicitação de Compras – Portal | Portal do Solicitante | 8238 |
| 000006 Minhas Cotações – Portal | Portal do Solicitante | 8474 |
| 000012 Catálogo de Materiais | Menu do operador | 8653 |
| 000013 Torre de Controle | Menu do operador | 8704 |
""",
"regras": """
- Embed do Painel precisa responder `{type, base64}` (HTML cru aparece em branco).
- Gravar `CodMaestro` do embed no formato lido (`[{"id":"nome"}]`) **desliga** o embed; gravar como código simples. `PermUsu` grava como lista de códigos.
- Importação de catálogo/fornecedores/centros de custo por CSV: telas do 8653 (catálogo) e do 8784 (fornecedores e centros de custo).
""",
"onde": """
| Quero mudar… | Onde mexer |
|---|---|
| Sincronização com ERP | 8684 `PARSE_Router` (tipos em `TIPOS` e mapa campo → `CampoNN` por Table) |
| SMTP | Table 4 (tela de configurações) |
| Agenda dos crons | Cadastro de Crons do Desk |
""",
"riscos": """
- Table 2 (fornecedores ERP) vazia: a base de fornecedores efetiva são os **Clientes do Desk**.
- Microsoft deve encerrar SMTP com usuário e senha no Microsoft 365 (data a confirmar).
""",
},
]
