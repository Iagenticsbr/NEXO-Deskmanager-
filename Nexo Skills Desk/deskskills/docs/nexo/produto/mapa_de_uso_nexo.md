# Mapa de Uso — Nexo (comprAI)

> Central de Compras Inteligente construída inteiramente em Maestros da plataforma Desk Manager, no ambiente `iagentics`.
> Este documento reconstrói **todas as telas**, **o que cada tipo de usuário pode e deve fazer** em cada uma, a **navegação** entre elas e a **jornada completa** de uma compra — do pedido à Ordem de Compra.
>
> Fonte: `maestro-desk-manager/SKILL.md`, `knowledge/ambiente-iagentics.md`, `knowledge/fluxo-completo-rfq-testado.md`, `knowledge/plano-compra-automatica.md` e os HTMLs reais das telas em `packaging/_html_extract/`. Nada aqui é teórico — o pipeline foi testado de ponta a ponta em 2026-08-06.

---

## 1. O que é o Nexo

O **Nexo** (marca do produto **comprAI**) é uma suíte de automação de **Requisição de Compras (RC)** com:

- Abertura de RC com assistente de IA (MIA);
- Classificação e aprovação por **alçada** configurável;
- Geração de **RFQ** (cotação) e convite a fornecedores por IA;
- **Portal do Fornecedor** para envio de propostas;
- **Mapa Comparativo** (IA) e aprovação de cotação;
- Geração de **Ordem de Compra (OC)** e envio a ERP;
- **Spend Analysis** (análise de gastos) e histórico para insights.

Tudo roda como Maestros (fluxos de automação) que renderizam telas HTML embarcadas nos portais.

### Arquitetura de Maestros

| Chave | Maestro | Papel |
|-------|---------|-------|
| 8238 | **NEXO_Master** (comprAI Master) | Casca/hub central. Sidebar com todos os módulos + formulário de Abertura de RC (MiniApp). Guarda as constantes do produto. |
| 8286 | Formulario_Compras_Abertura_RC | Template do formulário de abertura (estático). |
| 8276 | Configurações RC | Tela "Classificação e Alçadas" + classificação por IA. |
| 8162 | Alçada de Requisições Agent | Fluxo de aprovação/reprovação de RC com notificação por e-mail (o mais maduro, v131). |
| 8195 | RFQ Agent | Central de Cotações RFQ — lista, dossiê, gera RFQ a partir de RC aprovada. |
| 8451 | RFQ - Sourcing de Fornecedores IA | Sugere fornecedores por IA, cria Cliente/Solicitante, convida por e-mail. |
| 8495 | RFQ - Operações de Cotação | Follow-up, Mapa Comparativo, Aprovação, OC, ERP, Templates, Config RFQ. |
| 8474 | RFQ - Portal do Fornecedor | Página pública onde o fornecedor registra a proposta. |
| 8197 | Spend Analysis Agent | Dashboard de Análise de Gastos + classificação por IA. |

### Tables (banco de dados)

| Table | Nome | Papel |
|-------|------|-------|
| TablesMaestro1 | RC_Compras | Requisição de compra (linha principal). |
| TablesMaestro2 | FornecedoresERP | Cadastro de fornecedores do ERP (integração externa). |
| TablesMaestro3 | RFQ_Compras | Espelho da RC quando vira RFQ. |
| TablesMaestro4 | Email_Configurações | Credenciais SMTP. |
| TablesMaestro5 | Config_Alcada_RC | Regras de alçada/aprovação. |
| TablesMaestro6 | RFQ_Fornecedores | Fornecedores convidados por RFQ (status, token). |
| TablesMaestro7 | RFQ_Propostas | Propostas recebidas. |
| TablesMaestro8 | Config_RFQ | Configuração do módulo RFQ (pesos, prazos, ERP, regras). |
| TablesMaestro9 | RFQ_Templates | Templates de e-mail. |
| TablesMaestro10 | RFQ_FUP | Linha do tempo/histórico por RFQ. |
| TablesMaestro11 | OC_Compras | Ordens de Compra geradas. |

---

## 2. Tipos de usuário (perfis) e o que cada um pode fazer

O Nexo tem **três públicos distintos**. A tela que cada um vê depende de por onde entra.

| Perfil | Onde entra | O que faz |
|--------|-----------|-----------|
| **Solicitante / Cliente interno** | Portal do Solicitante → Embed "Solicitação de Compras - Portal" (8238) | Abre RC (pede uma compra), acompanha suas próprias solicitações, pode cadastrar fornecedor. Pode acompanhar cotações em "Minhas Cotações". |
| **Operador / Comprador / Gestor / Diretor** | Portal do Operador → aba "Nexo" (Embed 000004 → 8238) | Vê a casca completa com todos os módulos: classifica RCs, aprova/reprova por alçada, gera e gerencia RFQs, convida fornecedores, aprova cotações, gera OC, envia ao ERP, analisa gastos, configura o produto. |
| **Fornecedor (externo)** | Link público por e-mail (token) → Portal do Fornecedor (8474). Ou logado no Portal do Solicitante ("Minhas Cotações"). | Vê a cotação, envia/atualiza proposta (preço, prazo, condição, anexo). Não vê nada do painel interno. |

> **Como a tela chega ao operador (confirmado):** o Space carrega o Maestro 8238 (NEXO_Master), que exibe sua própria casca (sidebar com todos os módulos) e usa `<iframe>` apontando para cada Maestro-módulo via token. Qualquer deploy num módulo aparece imediatamente ao recarregar a aba — sem passo de publicação.

---

## 3. A casca do Nexo (sidebar / navegação) — Maestro 8238

Quando o **operador** abre o Nexo, vê uma casca com topbar (logo Desk Manager + "Nexo" + selo do ambiente) e uma **sidebar** de navegação. Cada item carrega um módulo dentro de um iframe isolado (sandbox sem `allow-same-origin`, para o token da URL resolver o Maestro certo).

### Itens da sidebar (ordem real da tela)

| # | Grupo | Item | Abre (frame → Maestro) |
|---|-------|------|------------------------|
| 00 | Requisição de Compra | **Abertura de RC** | frame_8 → formulário MiniApp (8238) |
| 01 | Classificação | **Classificação e Alçadas** *(padrão ao abrir)* | frame_0 → 8162 |
| 02 | Cotação RFQ | **Central de Cotações RFQ** | frame_1 → 8195 |
| 03 | Análise | **Spend Analysis** | frame_5 → 8197 |
| 04 | Configurações | **Configuração de RC** | frame_7 → 8276 |

> A tela inicial padrão é **"Classificação e Alçadas"** (nav_classificacao já vem `active`).
> Rodapé da sidebar: link para deskmanager.com.br + slogan "Orquestramos serviços. Inteligência em movimento."
> Responsivo: em telas pequenas a sidebar vira menu hambúrguer.

---

## 4. Telas, uma a uma

### Tela 00 — Abertura de RC (formulário MiniApp)

**Quem usa:** Solicitante (no Portal do Solicitante) e Operador (dentro da casca).
**Título:** "Abertura de Chamado · Compras".
**O que faz:** cria a Requisição de Compra que inicia todo o fluxo.

Fluxo da tela:

1. **Passo 1 — Selecionar o tipo de solicitação.** Três grupos de categorias:
   - **Cadastro** (novo fornecedor),
   - **Material** (compra de bens),
   - **Serviço** (contratação de serviços).
   As categorias mais frequentes vêm marcadas com ★.
2. **Assistente MIA (🐱):** botão "Abrir RC com MIA — descreva o que precisa em português". Abre um chat onde o usuário descreve a compra em linguagem natural e a IA ajuda a preencher/escolher a categoria.
3. **Formulário dinâmico** (muda conforme a categoria):
   - **Campos comuns:** Solicitante (readonly), E-mail (readonly), Cliente (readonly), Centro de custo.
   - **Se for Cadastro de fornecedor** (`supplier-only`): Razão social, CNPJ (com validação/consulta automática que avisa se o fornecedor já existe), e demais dados do fornecedor.
   - **Se for Material/Serviço** (`non-supplier`): Urgência (Baixa/Média/Alta/Crítica), Data de necessidade, Prazo de entrega, Local (Matriz/Filial/CD/Obra/Outro), Moeda (BRL/USD/EUR), Conta contábil, Aprovador indicado, Fornecedor sugerido + CNPJ do fornecedor (com badge de "já cadastrado").
   - **Itens** (repetível): Item/serviço, Código, Qtd, Unidade — pode adicionar várias linhas.
   - **Campos específicos por categoria:** ex. Data de expiração da licença, Demanda essencial, Tipo de serviço.
   - **Descrição e justificativa:** Justificativa de negócio (obrigatória), Observações.
   - **Anexos:** múltiplos arquivos (chips removíveis).
4. **Enviar** → grava em `RC_Compras` (TablesMaestro1). Há chave de idempotência para evitar duplicação.

**O solicitante deve:** escolher o tipo certo, descrever bem o item e a justificativa, indicar urgência/data. **Não precisa** saber de alçada nem de fornecedores — isso vem depois.

---

### Tela 01 — Classificação e Aprovação por Alçada (Maestro 8162)

**Quem usa:** Operador / Comprador / Gestor / Diretor.
**Título:** "Classificação e Aprovação por Alçada".
**O que faz:** classifica as RCs abertas (IA) e permite aprovar/reprovar por alçada.

Elementos:

- **Requisições abertas** — lista das RCs pendentes.
- **Classificar selecionados (N)** / **Classificar todos abertos** — dispara a classificação por IA em lote. A IA analisa categoria/valor e indica o nível de aprovação necessário (ex.: "Ana Ribeiro - Gerente de TI"), conforme as regras configuradas na Tela 04.
- Filtros com botão "Limpar".
- Por linha: **Classificar / Reclassificar** e **Ver análise** (abre modal "Relatório de Classificação").
- **Barra de decisão** por RC: campo "Nome do aprovador", campo "Motivo/observação" (obrigatório ao reprovar), botões **Aprovar** e **Reprovar**.
- Ao aprovar/reprovar, o registro é atualizado e um **e-mail é disparado** (SMTP) ao interessado. Se SMTP não estiver configurado, há fallback para notificação interna.

**O aprovador deve:** revisar a análise da IA, preencher seu nome e (ao reprovar) o motivo, e decidir. Aprovar aqui é o gatilho para a RC virar RFQ.

---

### Tela 02 — Central de Cotações RFQ (Maestro 8195, orquestra 8451/8495/8474)

**Quem usa:** Operador / Comprador.
**Título:** "Central de Compras · Cotações RFQ".
**O que faz:** é a **torre de controle** de cotações — do convite de fornecedores à OC.

Barra superior: **Templates de e-mail**, **Configurações** (abre config RFQ), **Atualizar**.

Corpo:

- **Requisições aprovadas sem RFQ** — RCs aprovadas na alçada que ainda não entraram em cotação (para regularizar pendências; normalmente a RFQ é criada automaticamente na aprovação).
- **Cotações (RFQs)** — cards de cada RFQ com busca e filtro por status. Clicar num card abre o **Dossiê**.

**Dossiê da RFQ** (modal com abas):

| Aba | O que mostra / o que o operador faz |
|-----|-------------------------------------|
| **Resumo** | Dados da RC/RFQ: item, quantidade, valor estimado, urgência. |
| **Fornecedores** | Sugere fornecedores por IA (automático) e **busca livre por IA** ("papelaria com entrega rápida"), com fit-check contra a RC (chip "⚠ Verificar RC"). Selecionar e **Convidar** fornecedores. Por fornecedor: estágio (⏳ Aguardando / ✓ Vencedora / Não selecionada) e **Enviar lembrete** (follow-up). |
| **Propostas & Mapa** | Faixa com item/qtd/valor/urgência + barra de regras ativas (mínimo de cotações, prazo máx., pagamento aceito). Cada proposta em card com chips de conformidade (prazo/pagamento) e anexos. **Gerar mapa comparativo (IA)** calcula score (preço/prazo/condições) e marca a **Recomendada**. Por card: **Negociar por e-mail** (texto livre), **Ver histórico**, **Aprovar esta proposta** (nome do aprovador, valor negociado com cálculo de saving ao vivo, motivo obrigatório). |
| **OC / ERP** | Após aprovar, gera a **Ordem de Compra** e permite **Enviar ao ERP**. |
| **Histórico** | Linha do tempo completa da RFQ (convite, lembrete, resposta, aprovação, negociação). |
| **Insights (IA)** | Insights da RFQ. |

**Overlays adicionais:**
- **Templates de e-mail** — criar/editar templates com placeholders `{fornecedor} {item} {qtd} {rfq} {prazo} {link}`.
- **Configurações de RFQ** — conta de e-mail (Id_uso), prazo de resposta, pesos (preço/prazo/condições), mínimo de cotações, follow-up (intervalo + máx. lembretes), instruções da IA, **Regras de negócio** (prazo máx. de entrega, prazos de pagamento aceitos, regras de aceite livres), **Integração ERP** (endpoint + Authorization).

**O comprador deve:** convidar ≥ mínimo de fornecedores, acompanhar respostas, gerar o mapa, negociar se necessário, aprovar a vencedora, gerar OC e enviar ao ERP.

---

### Tela 03 — Spend Analysis (Maestro 8197)

**Quem usa:** Operador / Gestor.
**Título:** "Spend Analysis — Análise de Gastos".
**O que faz:** analisa os gastos de compras.

Elementos:
- **Análise de gastos** com botão **Gerar Spend Analysis** (dispara análise por IA).
- **Pedidos de compra** — lista dos registros; clicar abre modal "Registro" com detalhe.

**O gestor deve:** gerar a análise para entender padrões de gasto e apoiar decisões (base para insights).

---

### Tela 04 — Configuração de Alçada e Aprovação de RC (Maestro 8276)

**Quem usa:** Administrador / Gestor.
**Título:** "Configuração de Alçada e Aprovação de RC".
**O que faz:** define as regras que governam a classificação e aprovação (Tela 01). Cada bloco tem um **toggle** para ligar/desligar.

Blocos configuráveis:

1. **Regras de aprovação de RC:**
   - **Aprovação por Categoria** — regras [{categoria, limite, aprovador}].
   - **Aprovação por Equipe de Compras Responsável** — regras [{equipe, aprovador}].
2. **Regra de auto-aprovação** — auto-aprova abaixo de um valor-limite, para categorias escolhidas.
3. **Quem aprova o quê, e quando escalar:**
   - **Responsáveis por aprovação** — [{nome, cargo, vínculo, alçada, escalar}] (sempre ativo).
   - **Escalonamento por valor** — mínimo/máximo.
4. **Configuração de SMTP** — notificações por e-mail (host, porta, segurança, usuário, senha, remetente). Senha nunca é ecoada de volta; se salva em branco, mantém a anterior.
5. **Notificações:** RC cancelada / RC devolvida ao solicitante (toggles).

**O admin deve:** desenhar a matriz de aprovação da empresa aqui. A IA da Tela 01 usa exatamente estas regras (não um hardcode) para indicar o aprovador.

---

### Tela — Portal do Fornecedor (Maestro 8474)

**Quem usa:** Fornecedor externo (por link com token) ou fornecedor logado no Portal do Solicitante ("Minhas Cotações").
**Título:** "Portal do Fornecedor · Cotação RFQ".
**O que faz:** o fornecedor registra sua proposta.

Elementos:
- Cabeçalho "Cotação {RFQ}" com o item pedido.
- Formulário **Enviar proposta**:
  - Preço total (R$) — obrigatório;
  - Prazo de entrega (dias) — obrigatório;
  - Condição de pagamento — obrigatório (ex.: "30 dias após entrega");
  - Observações (opcional);
  - Anexo da cotação (opcional — PDF/imagem até 3 MB);
  - Botão **Enviar proposta** (vira "Atualizar proposta" se já respondeu).
- Se o convite for inválido/encerrado: "Não foi possível abrir o convite".

**O fornecedor deve:** preencher preço, prazo e condição; pode anexar a cotação formal. Pode reenviar (atualiza, não duplica). **Não vê** nada do painel interno nem de outros fornecedores.

---

## 5. Navegação (mapa de fluxo entre telas)

```
PORTAL DO SOLICITANTE (cliente interno)
  └─ Embed "Solicitação de Compras" (8238)
       └─ Tela 00: Abertura de RC (formulário + MIA)  ──► grava RC_Compras
       └─ "Minhas Cotações" (acompanha RFQs onde é fornecedor)

PORTAL DO OPERADOR → aba "Nexo" (8238, casca com sidebar)
  ├─ 00 Abertura de RC .................. cria RC manualmente
  ├─ 01 Classificação e Alçadas (8162) .. classifica (IA) + Aprova/Reprova
  │        └─ ao APROVAR ─────────────────► gera RFQ (vai para a Tela 02)
  ├─ 02 Central de Cotações RFQ (8195)
  │        ├─ Fornecedores  → Sugerir/Buscar (IA) → Convidar ──► e-mail ao fornecedor
  │        ├─ (fornecedor responde no Portal 8474) ──► RFQ_Propostas
  │        ├─ Propostas & Mapa → Gerar mapa (IA) → Negociar → Aprovar
  │        ├─ OC / ERP → Empacotar OC → Enviar ERP
  │        ├─ Histórico (timeline) e Insights (IA)
  │        ├─ Templates de e-mail
  │        └─ Configurações de RFQ
  ├─ 03 Spend Analysis (8197) ........... análise de gastos
  └─ 04 Configuração de RC (8276) ....... regras de alçada/aprovação/SMTP

FORNECEDOR (externo)
  └─ Link por e-mail (token) → Portal do Fornecedor (8474)
       └─ Enviar/Atualizar proposta (preço, prazo, condição, anexo)
```

---

## 6. Jornada completa (do pedido à Ordem de Compra)

Passo a passo real, com o Maestro e a ação (`acao`) de cada etapa:

| # | Etapa | Quem | Onde (tela) | Maestro · ação | Resultado |
|---|-------|------|-------------|----------------|-----------|
| 1 | **Pedir a compra** | Solicitante | Tela 00 Abertura de RC | 8238 (form) | Linha em `RC_Compras` |
| 2 | **Classificar (IA)** | Comprador | Tela 01 | 8276/8162 `Classificar` → `deskmanager.ai.prompt` | RC ganha nível de aprovação sugerido |
| 3 | **Aprovar/Reprovar (alçada)** | Aprovador | Tela 01 | 8162 `Aprovar`/`Reprovar` | RC aprovada + e-mail ao interessado |
| 4 | **Gerar RFQ** | Comprador (ou automático na aprovação) | Tela 02 | 8195 `GerarRFQ` | Linha em `RFQ_Compras` (1 por RC) |
| 5 | **Sugerir / buscar fornecedores (IA)** | Comprador | Tela 02 · Fornecedores | 8451 `Sugerir Fornecedores` / `Buscar Fornecedor IA` | Lista validada contra cadastro real |
| 6 | **Convidar fornecedores** | Comprador | Tela 02 · Fornecedores | 8451 `Convidar Fornecedor` | Cria Cliente/Solicitante + link SSO + e-mail; `RFQ_Fornecedores` = "Convidado" |
| 7 | **Responder proposta** | Fornecedor | Portal do Fornecedor | 8474 `enviar_proposta` | Linha em `RFQ_Propostas`; convite = "Respondido" |
| 8 | **Follow-up / Negociação** | Comprador | Tela 02 · Fornecedores/Propostas | 8495 `FUP` / `FUPAutomatico` / `EnviarNegociacao` | Lembrete/negociação por e-mail; log em `RFQ_FUP` |
| 9 | **Mapa Comparativo (IA)** | Comprador | Tela 02 · Propostas & Mapa | 8495 `MapaComparativo` | Score por proposta + conformidade + Recomendada |
| 10 | **Aprovar cotação** | Comprador | Tela 02 · Propostas & Mapa | 8495 `AprovarCotacao` | Vencedora definida, saving calculado, RFQ = "Cotação Aprovada" |
| 11 | **Empacotar OC** | Comprador | Tela 02 · OC/ERP | 8495 `EmpacotarOC` | Linha em `OC_Compras` (payload pronto p/ ERP) |
| 12 | **Enviar ao ERP** | Comprador | Tela 02 · OC/ERP | 8495 `EnviarERP` | Envio ao ERP (ou "Aguardando integração ERP" se não configurado) |
| 13 | **Histórico / Insights** | Gestor | Tela 02 · Histórico/Insights e Tela 03 | 8195 `Dossie` / 8197 Spend Analysis | Timeline completa + análise de gastos |

**Regras que governam a jornada (configuradas na Tela 04 e nas Configurações de RFQ):**
- Aprovação da RC segue a matriz de alçada por categoria/equipe/valor, com escalonamento.
- A cotação só aprova se atingir o **mínimo de cotações** (a menos que o operador force com confirmação explícita).
- A vencedora é a de melhor **score** (pesos configuráveis de preço/prazo/condições) e que seja **conforme** às regras de negócio (prazo máx. de entrega, prazos de pagamento aceitos, regras livres).

---

## 7. Estado atual e limitações conhecidas

- Todos os 8 Maestros estão **Ativos** mas **não publicados** (homologação).
- **Aprovação automática de cotação (etapa 10 sem clique humano) ainda não existe** — hoje o disparo é sempre manual. Há um plano de viabilidade (`plano-compra-automatica.md`) para um Maestro orquestrador que fecharia esse "último degrau", sem alterar os Maestros atuais.
- **Integração real com ERP (Ariba)** depende só de preencher `erp_endpoint`/`erp_auth` em `Config_RFQ` — o contrato já existe; hoje retorna "Aguardando integração ERP".
- **"Fornecedor de mercado" não usa busca web real** — a sugestão vem do conhecimento geral da IA (a plataforma não expõe busca web ao Maestro).
- **FornecedoresERP** está vazia (reservada para integração externa via Lakehouse/Parquet).
- **`FUPAutomatico`** existe mas depende de um Cron agendado ainda não configurado.
- Anexos capturados são apenas os que o fornecedor sobe pelo Portal — respostas por e-mail direto não são lidas (o sistema só envia SMTP, não lê caixa de entrada).

---

*Documento gerado a partir da skill e do knowledge do projeto. Atualize sempre que os Maestros/telas mudarem.*
