# Modelagem MongoDB — NEXO (Compras, NexoSpend NF, DeskMail)

Proposta de modelagem documental a partir das Tables Desk Manager hoje em uso:

- **NEXO Compras** — 38 tables do backup `backups_desk/iagentics-20261015T185244` (RC, Alçada, RFQ, OC, Master Data, Perfis, Manager).
- **NexoSpend NF** — 11 tables (`deskskills notas fiscais/tables/definicoes.json`).
- **DeskMail** — 5 tables (`deskmail/tables/definicoes.json`).

As tables `Teste_*` (030, 032–037, 039, 041) são lixo de teste e **não migram**.

---

## 1. Princípios da modelagem

| Tema | Hoje (Desk Tables) | No MongoDB |
|---|---|---|
| Tipos | Tudo `text` (`Campo26..CampoNN`), números como string, `S/N` | Tipos reais: `Decimal128` p/ dinheiro, `int`/`double`, `Date`, `bool` |
| JSON | Strings JSON, às vezes comprimidas (`z:` + zlib/base64) | Subdocumentos e arrays nativos, sem compressão |
| Chaves | Chaves de negócio em texto (`RC-…-01`, `PAC-…`, `RFQ-…`, `OC-…`) | `_id: ObjectId` + chave de negócio com índice único por tenant |
| Multiambiente | Uma base por ambiente (`iagentics`, `iagenticshmg`) | Campo `tenant_id` (prefixo do ambiente) em **todo** documento; todos os índices começam por ele |
| Relacionamento | Copiar chave em texto (`ChaveRFQ`, `ChaveRC`) | Referência por `ObjectId` + **snapshot** dos campos exibidos (nome, e-mail) |
| Versões de tabela | `_v2`, `_v3` lado a lado | Um único documento com `schema_version` |
| Arquivos grandes | Anexos da Table / campo comprimido | GridFS (`nota_arquivos`, `assets`, `anexos`) |
| Segredos | Senhas SMTP, segredo HMAC, header ERP em texto | Criptografia de campo (CSFLE/Queryable Encryption) ou cofre externo; nunca em claro |

Regra de decisão **embutir × referenciar** usada abaixo:

- **Embutir** quando o filho só existe com o pai, é lido junto e é limitado (itens da RC, convidados da RFQ, itens da nota).
- **Referenciar** quando o filho cresce sem limite, tem ciclo de vida próprio ou é consultado sozinho (propostas, timeline, envios, auditoria).

---

## 2. Visão geral das collections

| Domínio | Collection | Origem (Desk) |
|---|---|---|
| Plataforma | `tenants` | 043 Nexo_Manager_Ambientes |
| Plataforma | `usuarios` | 042 Nexo_Perfis + 028/040 Compradores_Config (linhas `comprador`) + NF Usuarios e Perfis |
| Plataforma | `configuracoes` | 004, 005, 029, 031, 008, 018, 038, 040 (linha `config`), NF Configuracoes, DeskMail Configuracoes |
| Plataforma | `assets` (GridFS) | 019 Nexo_Assets |
| Plataforma | `auditoria` | 021 Nexo_Alcada_Auditoria + NF Auditoria |
| Master Data | `fornecedores` | 002 MasterData_FornecedoresERP + NF Fornecedores |
| Master Data | `catalogo_itens` | 017 Nexo_Catalogo |
| Master Data | `categorias` | NF Categorias + categorias do Catálogo/RC |
| Master Data | `dados_financeiros` | 023 MasterData_Financeiro |
| Master Data | `sync_logs` | 022 MasterData_LogSync |
| Requisição | `requisicoes` | 001 Nexo_RC_Compras + 040 (linhas `aprovacao_rc`) |
| Requisição | `rc_rascunhos` | 020 Nexo_RC_Rascunhos |
| Cotação | `rfqs` | 026 RFQ_Compras_v2 (+003) + 006 RFQ_Fornecedores + 025 ConfigSnapshot + 012 NegociacaoAuto |
| Cotação | `propostas` | 007 Nexo_RFQ_Propostas |
| Cotação | `rfq_eventos` | 010 Nexo_RFQ_Timeline |
| Cotação | `templates` | 009 RFQ_Templates + 027 RFQ_SetupTemplates + DeskMail Templates |
| Pedido | `ordens_compra` | 011 Nexo_OC_Compras |
| NexoSpend | `notas_fiscais` | NF Notas |
| NexoSpend | `nota_arquivos` (GridFS) | NF Arquivos das Notas |
| NexoSpend | `regras_classificacao` | NF Regras de Classificacao |
| NexoSpend | `recomendacoes` | NF Recomendacoes |
| NexoSpend | `cambio_ptax` | NF Cambio PTAX |
| NexoSpend | `avisos` | NF Avisos |
| DeskMail | `campanhas` | DeskMail Campanhas |
| DeskMail | `envios` | DeskMail Envios |
| DeskMail | `supressao` | DeskMail Lista de Supressao |

---

## 3. Diagrama de relacionamentos

```mermaid
erDiagram
    TENANTS ||--o{ USUARIOS : possui
    TENANTS ||--o{ CONFIGURACOES : possui

    CATEGORIAS ||--o{ CATALOGO_ITENS : classifica
    FORNECEDORES ||--o{ CATALOGO_ITENS : "fornecedor_padrao"
    DADOS_FINANCEIROS ||--o{ REQUISICOES : "centro_custo / conta"

    USUARIOS ||--o{ REQUISICOES : solicita
    USUARIOS ||--o{ RC_RASCUNHOS : salva
    CATALOGO_ITENS ||--o{ REQUISICOES : "itens[].catalogo_id"

    REQUISICOES ||--o{ RFQS : "origina (por item)"
    USUARIOS ||--o{ RFQS : "comprador responsavel"
    RFQS ||--o{ PROPOSTAS : recebe
    FORNECEDORES ||--o{ PROPOSTAS : envia
    RFQS ||--o{ RFQ_EVENTOS : timeline
    FORNECEDORES ||--o{ RFQS : "convidados[]"
    TEMPLATES ||--o{ RFQS : "convite usa"

    PROPOSTAS ||--o| ORDENS_COMPRA : "vencedora gera"
    RFQS ||--o{ ORDENS_COMPRA : gera
    REQUISICOES ||--o{ ORDENS_COMPRA : rastreia
    FORNECEDORES ||--o{ ORDENS_COMPRA : recebe

    FORNECEDORES ||--o{ NOTAS_FISCAIS : emite
    NOTAS_FISCAIS ||--o{ NOTA_ARQUIVOS : "XML/PDF"
    CATEGORIAS ||--o{ NOTAS_FISCAIS : "itens[].categoria"
    CAMBIO_PTAX ||--o{ NOTAS_FISCAIS : converte
    REGRAS_CLASSIFICACAO }o--|| FORNECEDORES : "por fornecedor"
    RECOMENDACOES }o--o{ NOTAS_FISCAIS : "sustentada por"
    RECOMENDACOES }o--o{ FORNECEDORES : escopo
    RECOMENDACOES }o--o| RFQS : "proximo_passo = rfq"
    USUARIOS ||--o{ RECOMENDACOES : responsavel
    USUARIOS ||--o{ AVISOS : destino

    TEMPLATES ||--o{ CAMPANHAS : origem
    CAMPANHAS ||--o{ ENVIOS : dispara
    SUPRESSAO ||--o{ ENVIOS : bloqueia

    USUARIOS ||--o{ AUDITORIA : ator
```

Fluxo principal de compras:

```
usuarios ─(solicita)→ requisicoes{itens[]} ─(alçada aprova)→ rfqs{convidados[]} ─→ propostas ─(seleciona)→ ordens_compra ─→ ERP
                               │                              │
                               └──────── auditoria ───────────┴── rfq_eventos
```

---

## 4. Plataforma

### 4.1 `tenants`

Origem: 043 Nexo_Manager_Ambientes.

```js
{
  _id: "iagentics",                 // prefixo do ambiente (x de x.desk.ms)
  nome: "IAgentics",
  agente: {
    url: "https://…/webhook",
    segredo_hmac: <criptografado>     // NUNCA em claro; não retornar em APIs
  },
  observacao: "",
  ativo: true,
  criado_em: ISODate(), atualizado_em: ISODate()
}
```

### 4.2 `usuarios`

Unifica três fontes: perfis do NEXO (042), compradores (028/040 `TipoLinha = comprador`) e usuários do NexoSpend.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  chave_operador: "123",            // operador no Desk Manager (042.chave_operador / 028.ChaveOperador / NF.operador_cod)
  nome: "…",
  email: "…",
  ativo: true,
  perfis: {
    compras: ["master", "comprador", "gestor"],                    // 042.perfis_json
    spend:   ["gestor", "analista", "comprador", "fiscal", "admin"] // NF.perfis
  },
  comprador: {                      // só quando é comprador (028/040)
    categorias: [{ categoria: "TI e Tecnologia", padrao: true }],
    times: ["Grupo X"]
  },
  gestor: { usuario_id: ObjectId, nome: "…", cargo: "…" },  // substitui "Mapa Solicitante->Gestor (JSON)" da alçada
  preferencias_avisos: { … },       // NF.avisos_json
  criado_em: ISODate(), atualizado_em: ISODate(), atualizado_por: "…"
}
```

Índices: `{tenant_id:1, email:1}` único; `{tenant_id:1, chave_operador:1}` único; `{tenant_id:1, "comprador.categorias.categoria":1}`.

### 4.3 `configuracoes`

Um documento por (tenant, módulo, chave). Substitui todas as tables "singleton" de configuração e acaba com o `_v2/_v3`.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  modulo: "alcada" | "rfq" | "validacao" | "smtp" | "spend" | "deskmail",
  chave: "default",                 // NF/DeskMail usam várias chaves (smtp, imap, envio, estado…)
  schema_version: 3,
  valor: { … },                     // formato por módulo, abaixo
  atualizado_em: ISODate(), atualizado_por: "…"
}
```

Índice: `{tenant_id:1, modulo:1, chave:1}` único.

**`modulo: "alcada"`** — origem 005/029/031/038 (as três versões têm os mesmos campos):

```js
valor: {
  por_categoria:   { ativo: true, regras: [{ categoria, limite: Decimal128, aprovador }] },
  por_equipe:      { ativo: false, regras: [{ equipe, aprovador }] },
  auto_aprovacao:  { ativo: true, valor_limite: Decimal128, categorias: ["…"] },
  responsaveis:    [{ nome, cargo, vinculo, alcada: Decimal128, escalar: bool }],
  escalonamento:   { ativo: true, valor_min: Decimal128, valor_max: Decimal128 },
  notificacoes: {
    email:  { ativo: true, rc_cancelada: true, rc_devolvida: true, smtp_ref: "smtp/default" },
    slack:  { webhook_url: <criptografado>, eventos: ["aprovacao","reprovacao","sla"] },
    teams:  { webhook_url: <criptografado>, eventos: ["aprovacao","reprovacao","sla"] }
  },
  duplicidade_rc:  { ativo: true, janela_dias: 30 },
  sla_aprovacao:   { ativo: true, dias_limite: 3, email_notificacao: "…" },
  delegacao:       { ativo: true, regras: [{ aprovador_origem, aprovador_delegado, data_inicio: Date, data_fim: Date, motivo }] },
  gestor_requisitante: { ativo: true },          // mapa solicitante→gestor vai para usuarios.gestor
  aprovador_indicado_obrigatorio: { ativo: true } // 029.Campo58 / 031.Campo62 / 038
}
```

> Os campos de SMTP duplicados dentro da alçada (005.Campo35–39) passam a apontar para a config `smtp`.

**`modulo: "smtp"`** — origem 004 Nexo_Config_EmailSMTP:

```js
valor: { id_uso: "…", host: "…", porta: 587, seguranca: "TLS|SSL|Nenhum",
         usuario: "…", remetente: "…", senha: <criptografado> }
```

**`modulo: "rfq"`** — origem 008 Nexo_RFQ_Config:

```js
valor: {
  smtp_ref: "smtp/<id_uso>",
  prazo_resposta_dias: 5, minimo_cotacoes: 3,
  pesos: { preco: 50, prazo: 20, condicoes: 10, historico_fornecedor: 10, qualidade: 10 },
  follow_up: { intervalo_dias: 2, max_tentativas: 3 },
  prazos_pagamento_aceitos: [30, 60, 90],
  prazo_max_entrega_dias: 30,
  regras_aceite_adicionais: "texto livre",
  instrucoes_mapa_ia: "…",
  roteirizacao_compradores: [{ categoria, comprador_id: ObjectId, email }], // ou derivar de usuarios.comprador
  campos_extras_portal: [{ label, tipo: "texto|numero|data", obrigatorio: bool }],
  erp: {
    oc:         { endpoint: "…", authorization: <criptografado>,
                  status_endpoint: "https://erp/api/oc/{oc}/status",
                  mapa_status: { "PENDING": "Aprovacao Pendente no ERP" } },
    masterdata: { endpoint: "…", authorization: <criptografado>, mapeamento: { campo_origem: "campo_nexo" } }
  }
}
```

**`modulo: "validacao"`** — origem 018: `valor: { modo: "equilibrado|leniente|rigoroso|custom", criterio_custom: "…" }`.

**`modulo: "spend"` / `"deskmail"`** — origem NF Configuracoes / DeskMail Configuracoes: `chave` = nome da configuração, `valor` = conteúdo do antigo `valor_json` (senhas criptografadas).

### 4.4 `auditoria`

Unifica 021 Nexo_Alcada_Auditoria e NF Auditoria. Append-only.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  modulo: "compras" | "spend" | "deskmail",
  entidade: "requisicao" | "nota" | "recomendacao" | "config" | "regra" | "usuario" | "entrada",
  referencia: { id: ObjectId, codigo: "PAC-…" },     // 021.rc_ou_pacote / NF.referencia
  acao: "Criacao" | "Aprovacao" | "Reprovacao" | "Delegacao" | "Escalonamento_SLA" | "AprovadorIndicadoPendente" | …,
  ator: { usuario_id: ObjectId | null, nome: "…", tipo: "usuario" | "sistema" },
  data_hora: ISODate(),
  justificativa: "…",
  detalhes: { antes: {…}, depois: {…} }               // 021.detalhes_json / NF.detalhe
}
```

Índices: `{tenant_id:1, "referencia.id":1, data_hora:-1}`, `{tenant_id:1, modulo:1, data_hora:-1}`.

### 4.5 `assets` (GridFS)

Origem 019 Nexo_Assets. `filename` = `chave_asset`, `metadata: { tenant_id, atualizado_em }`.

---

## 5. Master Data

### 5.1 `fornecedores`

Unifica fornecedores do ERP (002) com o cadastro enriquecido do NexoSpend. Fornecedores "de mercado" sugeridos pela IA na RFQ também entram aqui, com `status: "prospect"`.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  documento: "12345678000199",       // só dígitos/letras — chave de negócio
  tipo_doc: "CNPJ" | "CPF" | "EXT",
  razao_social: "…", nome_fantasia: "…",
  contato: { email: "…", telefone: "…" },
  endereco: { cidade: "…", uf: "SP", pais: "BR" },
  dados_bancarios: { banco, agencia, conta },          // considerar criptografia
  condicao_pagamento_padrao_dias: 30,
  status: "homologado" | "prospect" | "inativo",       // 002.ativo + RFQ Tipo (Homologado|Mercado)
  dados_publicos: {                                    // NF Fornecedores
    atividade: "…", cnae: "6201500", porte: "…", situacao_cadastral: "ATIVA",
    enriquecido_em: ISODate()
  },
  contrato: { tem_contrato: true, vigencia_inicio: Date, vigencia_fim: Date },
  estrategico: false,
  desk: { chave_cliente: "…", chave_solicitante_portal: "…" }, // 006.ChaveCliente / ChaveSolicitante
  sync: { origem: "rest_generico", atualizado_em: ISODate() },
  observacao: "…"
}
```

Índices: `{tenant_id:1, documento:1}` único (parcial: só quando `documento` existe); `{tenant_id:1, razao_social:"text", nome_fantasia:"text"}`.

### 5.2 `categorias`

Taxonomia única de gasto (usada por Catálogo, RC, RFQ, roteirização de compradores e classificação de NF).

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  categoria: "TI e Tecnologia",
  subcategoria: "Licencas de Software",
  descricao: "…", exemplos: "…",
  natureza: "servico" | "mercadoria",
  regras_match: {
    ncm_prefixos: ["8471"], servico_codigos: ["1.05"], cnae_prefixos: ["62"], palavras: ["licenca","saas"]
  },
  ativa: true
}
```

Índice: `{tenant_id:1, categoria:1, subcategoria:1}` único.

> Hoje o Catálogo usa 6 categorias macro e o NexoSpend tem ~40 linhas categoria/subcategoria. Decisão pendente: adotar a taxonomia do NexoSpend como padrão e mapear as 6 macro como `categoria`.

### 5.3 `catalogo_itens`

Origem 017 Nexo_Catalogo (505 registros).

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  codigo: "TI-100",                   // único
  descricao: "Notebook …",
  categoria: "TI e Tecnologia", subcategoria: "…",   // denormalizado de categorias
  categoria_id: ObjectId,
  unidade: "UN" | "Servico" | "Licenca" | "Mensalidade" | "Diaria" | "Hora" | "Kg" | "Caixa" | "Outro",
  preco_referencia: Decimal128("1250.90"), moeda: "BRL",
  fornecedor_padrao_id: ObjectId,      // antes: nome ou CNPJ em texto
  ncm: "…", conta_contabil: "…",
  palavras_chave: ["notebook", "laptop"],
  ativo: true
}
```

Índices: `{tenant_id:1, codigo:1}` único; índice de texto (ou Atlas Search) em `codigo, descricao, palavras_chave` — substitui o campo calculado `busca` (Campo38).

### 5.4 `dados_financeiros`

Origem 023.

```js
{ _id, tenant_id, tipo: "centro_custo" | "unidade_negocio" | "conta_contabil",
  codigo: "CC-100", descricao: "…", ativo: true,
  sync: { origem: "…", atualizado_em: ISODate() } }
```

Índice: `{tenant_id:1, tipo:1, codigo:1}` único.

### 5.5 `sync_logs`

Origem 022.

```js
{
  _id, tenant_id,
  tipo: "materiais" | "fornecedores" | "masterdata_financeiro",
  fonte: "csv_manual" | "rest_generico" | …,
  formato: "json" | "csv",
  regra_conflito: "erp_prevalece" | "nexo_prevalece" | "mais_recente",
  resultado: { processados: 120, falhos: 2, erro_geral: null },
  falhas: [{ registro: {…}, motivo: "…" }],
  payload_original_id: ObjectId,       // GridFS se > alguns MB
  executado_em: ISODate(), executado_por: "cron"
}
```

Índice: `{tenant_id:1, tipo:1, executado_em:-1}`. Opcional: TTL em `executado_em` (ex.: 365 dias).

---

## 6. Requisição de Compra (RC)

### 6.1 `requisicoes`

Hoje cada **linha** de 001 é um item (`Chaverc = RC-<hash>-01`) e o `Nº do Pacote` (`PAC-…`) agrupa os itens de uma mesma solicitação. Em Mongo, **um documento por pacote** com os itens embutidos. A etapa "aprovador indicado" (040, `TipoLinha = aprovacao_rc`) também vai embutida.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  codigo_pacote: "PAC-7995F1FA62F64704",   // 001.Campo52
  solicitante: { usuario_id: ObjectId, nome: "…", email: "…" },  // Campo32 / Campo51
  data_solicitacao: ISODate(),              // Campo34
  data_necessidade: ISODate(),              // Campo35
  urgencia: "Baixa" | "Media" | "Alta",     // Campo29
  centro_custo: { id: ObjectId, codigo: "TI-100" },  // Campo31 → dados_financeiros
  justificativa: "…", observacoes: "…",     // Campo48 / Campo49
  especificacao_tecnica: "…",               // Campo53
  status: "Aguardando Aprovador Indicado" | "Aguardando Aprovacao" | "Aprovada" | "Reprovada"
        | "Devolvida" | "Cancelada" | "Em Cotacao" | "Concluida",
  valor_total: Decimal128,                  // soma dos itens (calculado)

  aprovacao: {
    aprovador_indicado: { usuario_id, nome },          // Campo50 Aprovadorrc
    dados_aprovador_indicado: { … },                   // 040.DadosAprovacaoRC
    aprovador_alcada: { usuario_id, nome },            // Campo42 Aprovador
    etapa_atual: "indicado" | "alcada" | "concluida",
    sla_vence_em: ISODate()
  },

  classificacao_ia: {                       // Campo54 / Campo55
    resultado: { … },                       // JSON completo do relatório
    executada_em: ISODate()
  },

  itens: [{
    codigo_rc: "RC-7995F1FA62F64704-01",    // Campo26 — chave por item usada pela RFQ/OC
    catalogo_id: ObjectId | null,           // null quando compra sem cadastro
    codigo_item: "TI-100",                  // Campo36
    descricao: "…",                         // Campo27
    categoria: "TI e Tecnologia",           // Campo37
    unidade: "UN",                          // Campo38
    quantidade: 10,                         // Campo28
    valor_estimado: Decimal128,             // Campo30
    valor_unitario: Decimal128,             // Campo39 (calculado)
    moeda: "BRL",                           // Campo40
    conta_contabil: "…",                    // Campo41
    fornecedor_sugerido: { fornecedor_id, nome, documento },  // Campo43 / Campo44
    cond_pagamento: "30 dias",              // Campo45
    prazo_entrega_dias: 15,                 // Campo46
    num_cotacoes: 3,                        // Campo47
    compra_sem_cadastro: false,             // Campo56
    status: "…",                            // Campo33 (status por item)
    rfq_id: ObjectId | null                 // preenchido quando vira RFQ
  }],

  anexos: [{ gridfs_id: ObjectId, nome: "…" }],   // Table 001 tem Anexo = S
  criado_em: ISODate(), atualizado_em: ISODate()
}
```

Índices:

- `{tenant_id:1, codigo_pacote:1}` único
- `{tenant_id:1, "itens.codigo_rc":1}` único (multikey) — rastreio "Rastrear RC-…"
- `{tenant_id:1, status:1, data_solicitacao:-1}` — filas de aprovação
- `{tenant_id:1, "solicitante.usuario_id":1, data_solicitacao:-1}` — "minhas RCs"
- `{tenant_id:1, "aprovacao.aprovador_indicado.usuario_id":1, status:1}` — "aguardando você"

Histórico de aprovação/reprovação/delegação/SLA fica em `auditoria` (`entidade: "requisicao"`, `referencia.id = _id`).

### 6.2 `rc_rascunhos`

Origem 020.

```js
{ _id, tenant_id, usuario_id: ObjectId, label: "…",
  payload: { cabecalho: {…}, itens: [ … ] },   // antes payload_json em string
  criado_em: ISODate(), atualizado_em: ISODate() }
```

Índice: `{tenant_id:1, usuario_id:1, atualizado_em:-1}`. Opcional: TTL de 90 dias em `atualizado_em`.

---

## 7. Cotação (RFQ)

### 7.1 `rfqs`

Origem 026 Nexo_RFQ_Compras_v2 (versão vigente; 003 é a v1 com os mesmos campos). Hoje a RFQ **copia** todos os campos da RC; em Mongo guarda a referência + um snapshot mínimo do item.

Embute: convidados (006), snapshot de configuração (025) e negociação automática (012) — todos 1:N pequeno ou 1:1.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  codigo_rfq: "RFQ-…",                      // 026.Campo27
  origem: {
    requisicao_id: ObjectId,                // → requisicoes
    codigo_pacote: "PAC-…",
    codigo_rc: "RC-…-01"                    // 026.Campo26 (item de origem)
  },
  item: {                                   // snapshot do item na abertura (026.Campo28–50)
    descricao, codigo_item, categoria, unidade, quantidade,
    valor_estimado: Decimal128, moeda, centro_custo, conta_contabil,
    urgencia, data_necessidade: ISODate(), justificativa, observacoes
  },
  solicitante: { usuario_id, nome, email },
  comprador: { usuario_id: ObjectId, nome: "…", email: "…" },  // 026.Campo53
  status: "Aberta" | "Aguardando propostas" | "Em analise" | "Concluida" | "Cancelada",
  prazo_resposta: ISODate(),

  config_snapshot: { … , gravado_em: ISODate() },   // 025 — cópia de configuracoes.rfq na abertura

  convidados: [{                            // 006 Nexo_RFQ_Fornecedores
    _id: ObjectId,                          // substitui "ChaveFornecedorRFQ"
    fornecedor_id: ObjectId,
    nome: "…", email: "…",                  // snapshot
    tipo: "Homologado" | "Mercado",
    motivo_sugestao_ia: "…",
    status: "Sugerido" | "Convidado" | "Proposta Enviada" | "Concluido" | "Recusado",
    token_acesso_hash: "…",                 // guardar hash do token do portal, não o token
    data_convite: ISODate(), data_resposta: ISODate()
  }],

  negociacao_auto: {                        // 012 (1:1, opcional)
    preco_alvo: Decimal128, desconto_alvo_pct: 5,
    gatilho: "manual" | "periodico",
    parada: { condicao: "rodadas" | "prazo" | "aceite", valor: 3 },
    rodada_atual: 1,
    status: "Ativa" | "Parada" | "Concluida",
    instrucoes_tom: "…",
    criado_por: "…", criado_em: ISODate(), atualizado_em: ISODate()
  },

  template_convite_id: ObjectId,
  proposta_vencedora_id: ObjectId | null,
  criado_em: ISODate(), atualizado_em: ISODate()
}
```

Índices:

- `{tenant_id:1, codigo_rfq:1}` único
- `{tenant_id:1, "origem.requisicao_id":1}`
- `{tenant_id:1, "comprador.usuario_id":1, status:1}` — Central de Compradores
- `{tenant_id:1, "item.categoria":1, status:1}` — visibilidade por categoria
- `{"convidados.token_acesso_hash":1}` único, parcial — login do Portal do Fornecedor

### 7.2 `propostas`

Origem 007. Coleção própria: tem versões, texto OCR extenso e é consultada sozinha no Portal e no Mapa Comparativo.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  rfq_id: ObjectId,                         // 007.Campo26 ChaveRFQ
  convidado_id: ObjectId,                   // 007.Campo27 → rfqs.convidados._id
  fornecedor: { fornecedor_id: ObjectId, nome: "…" },
  origem: "portal" | "email",
  status: "Recebida" | "Selecionada" | "Rejeitada",
  preco: {
    total: Decimal128,                      // Campo34 (Campo1 legado)
    net_sem_impostos: Decimal128,           // Campo40
    moeda: "BRL",                           // Campo39
    unidade_cotada: "Caixa"                 // Campo41
  },
  prazo_entrega_dias: 10,
  condicao_pagamento: "30/60",
  observacoes: "…",
  campos_extras: { "<label>": "valor" },    // Campo45
  anexos: [{ gridfs_id: ObjectId, nome: "…", texto_extraido_ia: "…" }],  // Campo38
  avaliacao: {
    outlier: false,                         // Campo42 (calculado pelo mapa)
    nota_qualidade: 80,                     // Campo43 (0–100)
    valor_negociado: Decimal128,            // Campo35
    motivo_aprovacao: "…"                   // Campo36
  },
  versoes: [{ versao: 1, enviada_em: ISODate(), preco_total: Decimal128, prazo_entrega_dias, condicao_pagamento, observacoes }],  // Campo44 append-only
  data_envio: ISODate()
}
```

Índices: `{tenant_id:1, rfq_id:1, status:1}`; `{tenant_id:1, rfq_id:1, convidado_id:1}` único; `{tenant_id:1, "fornecedor.fornecedor_id":1, data_envio:-1}` (histórico do fornecedor p/ peso no mapa).

> Se `versoes` puder crescer muito, limitar com `$push` + `$slice: -20`.

### 7.3 `rfq_eventos`

Origem 010 Nexo_RFQ_Timeline. Append-only.

```js
{ _id, tenant_id, rfq_id: ObjectId, convidado_id: ObjectId | null,
  fornecedor_nome: "…",
  tipo: "convite" | "lembrete" | "resposta" | "negociacao" | …,
  data: ISODate(), detalhe: "…" }
```

Índice: `{tenant_id:1, rfq_id:1, data:1}`.

### 7.4 `templates`

Origens 009 (e-mail de RFQ), 027 (setup de RFQ) e DeskMail Templates.

```js
{
  _id, tenant_id,
  tipo: "email_rfq" | "setup_rfq" | "email_campanha",
  nome: "…", categoria: "…", ativo: true,
  // tipo email_*:
  assunto: "…",
  corpo_html: "…",                         // sem compressão; placeholders {fornecedor} {item} {qtd} {rfq} {prazo} {link}
  corpo_texto: "…",
  // tipo setup_rfq:
  setup: { modelo_base, cabecalho, colunas, variar_por_fornecedor },
  criado_em, atualizado_em, atualizado_por
}
```

Índice: `{tenant_id:1, tipo:1, nome:1}` único.

---

## 8. Ordem de Compra

### 8.1 `ordens_compra`

Origem 011.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  codigo_oc: "OC-…",                        // Campo26
  rfq_id: ObjectId,                         // Campo27
  proposta_id: ObjectId,                    // proposta vencedora
  requisicao: { requisicao_id: ObjectId, codigo_rc: "RC-…-01" },  // Campo28
  item: { descricao: "…", quantidade: 10 },
  fornecedor: { fornecedor_id: ObjectId, nome: "…", email: "…" },
  valor_total: Decimal128,                  // Campo41 (Campo1 legado)
  cond_pagamento: "…", prazo_entrega: "…",
  aprovador: { usuario_id, nome },
  status: "OC Gerada" | "Aguardando integracao ERP" | "Enviada ao ERP" | "Erro ERP"
        | "Aprovacao Pendente no ERP" | "Aprovacao Concluida no ERP",
  erp: {
    enviado_em: ISODate(),
    payload: { … },                         // Campo39
    resposta: { … }                         // Campo40
  },
  aceite_fornecedor: {
    token_hash: "…",                        // Campo42
    pdf_enviado_em: ISODate(),              // Campo44
    confirmado_em: ISODate()                // Campo43
  },
  data_geracao: ISODate()
}
```

Índices: `{tenant_id:1, codigo_oc:1}` único; `{tenant_id:1, rfq_id:1}`; `{tenant_id:1, status:1}`; `{"aceite_fornecedor.token_hash":1}` único parcial.

---

## 9. NexoSpend NF

### 9.1 `notas_fiscais`

Origem NF Notas. `dados_json`, `historico_json`, `alertas`, `origens` deixam de ser strings comprimidas.

```js
{
  _id: ObjectId,
  tenant_id: "iagentics",
  chave_unica: "3526…(44)",                 // chave de acesso / id NFS-e / hash
  tipo: "NF-e" | "NFS-e" | "Invoice" | "PDF" | "ERP",
  numero: "1001", serie: "1",
  data_emissao: ISODate(),
  fornecedor: { fornecedor_id: ObjectId, documento: "…", nome: "…", pais: "BR" },
  comprador_doc: "…",                       // CNPJ da entidade compradora
  natureza_operacao: "…",
  moeda: "BRL",
  valores: {
    total: Decimal128,                      // moeda original
    taxa_brl: Decimal128, data_taxa: ISODate(),   // → cambio_ptax
    total_brl: Decimal128,
    gasto_brl: Decimal128                   // parte que entra no gasto
  },
  status: "no_gasto" | "fora" | "revisao" | "problema" | "cancelada" | "conferencia",
  motivo: "…",
  situacao_sefaz: "autorizada" | "cancelada" | "denegada" | "sem_confirmacao",
  categoria_principal: "…",
  origens: ["Upload", "E-mail", "ERP", "Busca automatica"],
  alertas: ["…"],
  itens: [{                                 // de dados_json
    descricao, descricao_norm, ncm, cfop, codigo_servico,
    quantidade, valor_unitario: Decimal128, valor_total: Decimal128,
    categoria, subcategoria, regra_id: ObjectId | null, classificado_por: "regra" | "ia" | "manual"
  }],
  impostos: { … }, pagamento: { … },
  historico: [{ data_hora: ISODate(), ator: "…", acao: "…", detalhe: "…" }],
  recebida_em: ISODate()
}
```

Índices: `{tenant_id:1, chave_unica:1}` único (deduplicação); `{tenant_id:1, data_emissao:-1}`; `{tenant_id:1, "fornecedor.fornecedor_id":1, data_emissao:-1}`; `{tenant_id:1, status:1}`; `{tenant_id:1, "itens.categoria":1, data_emissao:-1}`.

### 9.2 `nota_arquivos` (GridFS)

Origem NF Arquivos das Notas (e `arquivos_json` da nota). Remove o limite de ~60 KB por nota.

```js
// fs.files
{ filename: "nfe_1001.xml",
  metadata: { tenant_id, nota_id: ObjectId, chave_unica: "…",
              tipo: "xml" | "pdf" | "imagem" | "csv",
              origem: "Upload" | "E-mail" | "ERP", recebido_em: ISODate() } }
```

Índice: `{"metadata.tenant_id":1, "metadata.nota_id":1}`.

### 9.3 `regras_classificacao`

```js
{ _id, tenant_id,
  fornecedor_id: ObjectId | null,           // null = qualquer fornecedor
  fornecedor_doc: "…",
  item_norm: "…" ,                          // "*" = todos os itens do fornecedor
  categoria: "…", subcategoria: "…",
  origem: "correcao" | "manual",
  ativa: true, aplicacoes: 12,
  criada_por: "…", criada_em: ISODate() }
```

Índice: `{tenant_id:1, fornecedor_doc:1, item_norm:1}` único (parcial `ativa: true`).

### 9.4 `recomendacoes`

```js
{
  _id, tenant_id,
  escopo_id: "tipo|fornecedor|subcategoria|item",   // chave de deduplicação
  tipo: "contrato" | "formalizar" | "tail" | "consolidar" | "preco" | "volume",
  titulo, acao, porque, premissa, aviso,
  score: 87, prioridade: "ALTA" | "MEDIA" | "BAIXA",
  valores: {
    enderecavel_brl: Decimal128, economia_min_brl: Decimal128, economia_max_brl: Decimal128,
    enderecavel_descarte_brl: Decimal128, economia_realizada_brl: Decimal128
  },
  escopo: { fornecedor_ids: [ObjectId], itens: ["…"], categoria: "…" },
  nota_ids: [ObjectId],                     // notas que sustentam (antes notas_json)
  fatores: { … },
  status: "nova" | "analise" | "aceita" | "execucao" | "concluida" | "adiada" | "descartada",
  responsavel_id: ObjectId,                 // → usuarios
  adiada_ate: ISODate(), motivo_descarte: "…",
  resultado: "condicao negociada",
  proximo_passo: "rfq" | "contrato" | "fora",
  rfq_id: ObjectId | null,                  // quando proximo_passo = rfq
  historico: [{ data_hora, ator, acao, detalhe }],
  ativa: true, criada_em: ISODate(), atualizada_em: ISODate()
}
```

Índices: `{tenant_id:1, escopo_id:1}` único; `{tenant_id:1, status:1, score:-1}`; `{tenant_id:1, responsavel_id:1, status:1}`.

> Se `nota_ids` passar de alguns milhares, trocar por consulta via `escopo` (agregação em `notas_fiscais`).

### 9.5 `cambio_ptax`

Dado público — pode ser **global** (sem `tenant_id`).

```js
{ _id, moeda: "USD", data_ref: ISODate("2026-10-15"), data_cotacao: ISODate("2026-10-14"), taxa_venda: Decimal128("5.4321") }
```

Índice: `{moeda:1, data_ref:1}` único.

### 9.6 `avisos`

```js
{ _id, tenant_id,
  destino: { tipo: "usuario" | "perfil", usuario_id: ObjectId, perfil: "gestor" },
  tipo: "…", texto: "…", link: "…",
  data_hora: ISODate(),
  lido_por: [ObjectId] }
```

Índices: `{tenant_id:1, "destino.usuario_id":1, data_hora:-1}`; `{tenant_id:1, "destino.perfil":1, data_hora:-1}`. Opcional: TTL de 180 dias.

---

## 10. DeskMail

### 10.1 `campanhas`

```js
{
  _id, tenant_id,
  nome: "…",
  template_id: ObjectId,                    // template_k → templates (tipo email_campanha)
  assunto: "…",
  html_congelado: "…",                      // cópia do template no momento do envio
  links: [{ id: "l1", url: "…" }],          // links rastreados
  status: "rascunho" | "agendada" | "enviando" | "pausada" | "concluida" | "cancelada",
  agendada_para: ISODate(),
  opcoes: { rastreio: true, remetente: "…", responder_para: "…" },
  totais: { destinatarios, enviados, erros, bounces, aberturas, cliques, respostas, descadastros },
  envio: { cursor: 0, trava: { dono: "…", ts: ISODate() } },
  arquivada: false,
  criada_por, criada_em, iniciada_em, concluida_em
}
```

A lista de destinatários (`destinatarios_z`) **não** fica embutida: cada destinatário vira um documento em `envios` com `status: "pendente"`, e o cursor passa a ser a própria fila.

Índice: `{tenant_id:1, status:1, agendada_para:1}`.

### 10.2 `envios`

```js
{
  _id, tenant_id,
  uid: "…",                                 // id de rastreio (pixel/links)
  campanha_id: ObjectId,
  email: "…", nome: "…",
  status: "pendente" | "enviado" | "erro" | "bounce" | "pulado",
  msg_id: "<…@…>",
  enviado_em, erro,
  abertura: { primeira_em, total },
  clique:   { primeiro_em, total },
  resposta: { em, trecho },
  bounce:   { em, motivo },
  descadastro_em,
  eventos: [{ tipo: "abertura" | "clique" | "resposta" | "bounce", em: ISODate(), detalhe }],  // limitar com $slice
  atualizado_em
}
```

Índices: `{uid:1}` único; `{tenant_id:1, campanha_id:1, status:1}`; `{tenant_id:1, campanha_id:1, email:1}` único; `{msg_id:1}` (casar respostas/bounces do IMAP).

### 10.3 `supressao`

```js
{ _id, tenant_id, email: "…", motivo: "descadastro" | "bounce" | "manual",
  campanha_id: ObjectId | null, detalhe: "…", data_hora: ISODate() }
```

Índice: `{tenant_id:1, email:1}` único.

---

## 11. Resumo dos relacionamentos

| De | Para | Cardinalidade | Como |
|---|---|---|---|
| todas | `tenants` | N:1 | `tenant_id` |
| `requisicoes` | `usuarios` | N:1 | `solicitante.usuario_id`, `aprovacao.*.usuario_id` |
| `requisicoes.itens[]` | `catalogo_itens` | N:1 | `catalogo_id` (opcional) |
| `requisicoes` | `dados_financeiros` | N:1 | `centro_custo.id` |
| `requisicoes.itens[]` | `rfqs` | 1:0..1 | `itens.rfq_id` ↔ `rfqs.origem.codigo_rc` |
| `rfqs` | `usuarios` | N:1 | `comprador.usuario_id` |
| `rfqs.convidados[]` | `fornecedores` | N:1 | `fornecedor_id` |
| `propostas` | `rfqs` / `convidados[]` | N:1 | `rfq_id`, `convidado_id` |
| `rfq_eventos` | `rfqs` | N:1 | `rfq_id` |
| `ordens_compra` | `rfqs`, `propostas`, `requisicoes`, `fornecedores` | N:1 cada | ids + snapshot |
| `catalogo_itens` | `categorias`, `fornecedores` | N:1 | `categoria_id`, `fornecedor_padrao_id` |
| `notas_fiscais` | `fornecedores` | N:1 | `fornecedor.fornecedor_id` |
| `nota_arquivos` | `notas_fiscais` | N:1 | `metadata.nota_id` |
| `notas_fiscais.itens[]` | `regras_classificacao` | N:1 | `regra_id` |
| `recomendacoes` | `notas_fiscais` / `fornecedores` | N:M | `nota_ids[]`, `escopo.fornecedor_ids[]` |
| `recomendacoes` | `rfqs` | 1:0..1 | `rfq_id` (ponte Spend → Compras) |
| `avisos` / `recomendacoes` | `usuarios` | N:1 | `destino.usuario_id`, `responsavel_id` |
| `campanhas` | `templates` | N:1 | `template_id` |
| `envios` | `campanhas` | N:1 | `campanha_id` |
| `auditoria` | qualquer entidade | N:1 polimórfico | `entidade` + `referencia.id` |

---

## 12. Mapeamento Desk Table → MongoDB

| # | Table | Destino | Observação |
|---|---|---|---|
| 001 | Nexo_RC_Compras | `requisicoes` (agrupado por `Campo52` Nº do Pacote → `itens[]`) | `Campo54` vira objeto |
| 002 | Nexo_MasterData_FornecedoresERP | `fornecedores` | merge por CNPJ |
| 003 | Nexo_RFQ_Compras | `rfqs` | v1 legada (registros inacessíveis pela API) |
| 004 | Nexo_Config_EmailSMTP | `configuracoes` (`smtp`) | senha criptografada |
| 005 | Nexo_Alcada_Config | `configuracoes` (`alcada`, v1) | consolidar com 029/031 |
| 006 | Nexo_RFQ_Fornecedores | `rfqs.convidados[]` | token → hash |
| 007 | Nexo_RFQ_Propostas | `propostas` | `Campo44` → `versoes[]` |
| 008 | Nexo_RFQ_Config | `configuracoes` (`rfq`) | headers ERP criptografados |
| 009 | Nexo_RFQ_Templates | `templates` (`email_rfq`) | |
| 010 | Nexo_RFQ_Timeline | `rfq_eventos` | |
| 011 | Nexo_OC_Compras | `ordens_compra` | payload/resposta ERP como objeto |
| 012 | Nexo_RFQ_NegociacaoAuto | `rfqs.negociacao_auto` | 1:1 |
| 017 | Nexo_Catalogo | `catalogo_itens` | `Campo38 busca` substituído por índice de texto |
| 018 | Nexo_Config_Validacao | `configuracoes` (`validacao`) | |
| 019 | Nexo_Assets | `assets` (GridFS) | |
| 020 | Nexo_RC_Rascunhos | `rc_rascunhos` | |
| 021 | Nexo_Alcada_Auditoria | `auditoria` (`modulo: compras`) | |
| 022 | Nexo_MasterData_LogSync | `sync_logs` | payload grande → GridFS |
| 023 | Nexo_MasterData_Financeiro | `dados_financeiros` | |
| 025 | Nexo_RFQ_ConfigSnapshot | `rfqs.config_snapshot` | 1:1 |
| 026 | Nexo_RFQ_Compras_v2 | `rfqs` | versão vigente |
| 027 | Nexo_RFQ_SetupTemplates | `templates` (`setup_rfq`) | |
| 028 | Nexo_Compradores_Config | `usuarios.comprador` | |
| 029 | Nexo_Alcada_Config_v2 | `configuracoes` (`alcada`) | |
| 031 | Nexo_Alcada_Config_v3 | `configuracoes` (`alcada`) | mesmos campos, nomes sem acento |
| 038 | Nexo_Config_AprovadorObrigatorio | `configuracoes.alcada.aprovador_indicado_obrigatorio` | |
| 040 | Nexo_Compradores_Config_v2 | dividida por `TipoLinha`: `comprador` → `usuarios`; `aprovacao_rc` → `requisicoes.aprovacao`; `config` → `configuracoes` | table "multiuso" hoje |
| 042 | Nexo_Perfis | `usuarios.perfis.compras` | |
| 043 | Nexo_Manager_Ambientes | `tenants` | segredo HMAC criptografado |
| 030, 032–037, 039, 041 | Teste_* | — | descartar |
| NF | Notas | `notas_fiscais` | descomprimir `z:` |
| NF | Fornecedores | `fornecedores` | merge por documento |
| NF | Categorias | `categorias` | |
| NF | Regras de Classificacao | `regras_classificacao` | |
| NF | Recomendacoes | `recomendacoes` | |
| NF | Configuracoes | `configuracoes` (`spend`) | |
| NF | Usuarios e Perfis | `usuarios.perfis.spend` | merge por `operador_cod` |
| NF | Auditoria | `auditoria` (`modulo: spend`) | |
| NF | Cambio PTAX | `cambio_ptax` | global |
| NF | Avisos | `avisos` | |
| NF | Arquivos das Notas | `nota_arquivos` (GridFS) | |
| DM | Configuracoes | `configuracoes` (`deskmail`) | |
| DM | Templates | `templates` (`email_campanha`) | |
| DM | Campanhas | `campanhas` | destinatários → `envios` pendentes |
| DM | Envios | `envios` | |
| DM | Lista de Supressao | `supressao` | |

---

## 13. Validação de schema (exemplo)

Aplicar `$jsonSchema` nas collections centrais com `validationLevel: "moderate"` durante a migração e `"strict"` depois.

```js
db.createCollection("requisicoes", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["tenant_id", "codigo_pacote", "solicitante", "status", "itens", "criado_em"],
      properties: {
        tenant_id:     { bsonType: "string" },
        codigo_pacote: { bsonType: "string", pattern: "^PAC-" },
        status: {
          enum: ["Aguardando Aprovador Indicado", "Aguardando Aprovacao", "Aprovada", "Reprovada",
                 "Devolvida", "Cancelada", "Em Cotacao", "Concluida"]
        },
        itens: {
          bsonType: "array", minItems: 1,
          items: {
            bsonType: "object",
            required: ["codigo_rc", "descricao", "quantidade"],
            properties: {
              codigo_rc:      { bsonType: "string", pattern: "^RC-" },
              quantidade:     { bsonType: ["int", "double", "decimal"], minimum: 0 },
              valor_estimado: { bsonType: "decimal" }
            }
          }
        }
      }
    }
  },
  validationLevel: "moderate"
});
```

---

## 14. Pontos de atenção

1. **Segredos**: 004.Senha, 005/029/031 SMTP Senha, 008 ERP Authorization, 043.agente_segredo, webhooks Slack/Teams e tokens de portal/aceite estão hoje em texto. Na migração: criptografar campo ou mover para cofre; tokens guardados apenas como hash.
2. **Status de RC**: os valores reais vêm do código (ex.: `Aguardando Aprovador Indicado`, `Aprovada`, `Reprovada`). Validar a lista completa com os maestros 8162/8784 antes de travar o `enum`.
3. **Taxonomia de categorias**: Catálogo/RC e NexoSpend usam listas diferentes; precisa de decisão de negócio antes de unificar.
4. **Fornecedores**: o merge 002 + NF + convidados "Mercado" depende de normalizar `documento` (só dígitos). Convidados sem CNPJ entram como `prospect` sem índice único (índice parcial).
5. **Transações**: aprovar uma RC (atualizar `requisicoes` + inserir `auditoria`) e gerar OC (atualizar `propostas`, `rfqs`, inserir `ordens_compra`) devem usar transações multi-documento (replica set).
6. **Tenancy**: se os ambientes precisarem de isolamento forte (HMG × produção), usar um database por tenant em vez do campo `tenant_id`; o restante do modelo não muda.
