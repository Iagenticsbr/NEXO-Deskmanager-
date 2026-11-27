# Regras de negócio · NexoSpend via NF

As regras que definem o comportamento do produto. Itens marcados **(ajustável)** ficam em Configurações e devem ser calibrados com o cliente no piloto; não são verdades de mercado.

---

## 1. Etapa 01 · Receber a nota

### 1.1 Documentos aceitos

| Documento | Exemplo | Observação |
|---|---|---|
| NF-e (mercadoria) | Caixas, filme stretch, paletes | Arquivo XML é a fonte preferida |
| NFS-e (serviço) | Consultoria, recrutamento, serviços técnicos | Padrão nacional e padrões municipais |
| PDF ou imagem da nota | DANFE, nota de serviço em PDF | Usado quando não há XML; passa por conferência humana se a leitura não for confiável |
| Invoice estrangeira | Fatura de fornecedor de outro país em US$ ou €| Guarda moeda e país do fornecedor |
| Registro vindo do ERP | Nota já lançada no ERP do cliente | Mesmo tratamento das demais |

### 1.2 O que o produto lê de cada nota

- **Identificação:** tipo, número, série, chave de acesso (NF-e), data de emissão, natureza da operação.
- **Fornecedor (emitente):** documento (CNPJ, CPF ou identificador estrangeiro), razão social, nome fantasia, cidade/UF, país.
- **Comprador (destinatário):** CNPJ e entidade do cliente que recebeu.
- **Itens:** código do fornecedor, descrição, código fiscal da mercadoria (NCM) ou do serviço, tipo de operação (CFOP), unidade, quantidade, valor unitário, valor total, descontos.
- **Totais:** produtos/serviços, frete, seguro, desconto, impostos destacados (incluindo IBS/CBS da reforma tributária quando vierem), valor total.
- **Situação:** autorizada, cancelada, denegada.
- **Pagamento:** forma de pagamento, quando informada (ajuda a identificar compras por cartão).

### 1.3 Conferências

| Conferência | Regra | Se falhar |
|---|---|---|
| Nota válida | Chave de acesso com 44 dígitos e dígito verificador correto | Recusa ("Com problema") |
| Documento do fornecedor | CNPJ/CPF com dígito válido; **aceitar CNPJ com letras** (novo formato da Receita a partir de julho/2026) | Alerta, segue |
| É do cliente | Destinatário é um CNPJ cadastrado do cliente (ou o próprio cliente numa nota de entrada que ele emitiu) | Recusa: "Nota de outro CNPJ" |
| Duplicidade | Mesma nota já existe (pela chave ou por fornecedor + número + data + valor) | Não cria outra; registra a nova origem |
| Coerência | Soma dos itens bate com o total da nota (tolerância de centavos) | Alerta, segue |
| Autorização | Nota autorizada | Sem confirmação: entra com alerta **(ajustável)** |
| Data | Emissão não está no futuro | Alerta |

### 1.4 O que é gasto e o que não é

Decidido **por item** a partir do tipo de operação (CFOP) e da situação da nota:

| Situação | Exemplos de CFOP | Entra no gasto? | Motivo exibido |
|---|---|---|---|
| Compra normal de mercadoria | 5101, 5102, 6101, 6102, 5405 | Sim | — |
| Serviço cobrado em NF-e | 5933, 6933 | Sim | — |
| Industrialização por encomenda | 5124, 5125, 6124, 6125 | Sim | — |
| Serviço em NFS-e | — | Sim | — |
| **Venda para entrega futura** (faturamento antecipado) | 5922, 6922 | **Não**; conta na entrega (5116, 5117, 6116, 6117). Contar no faturamento ou na entrega é **(ajustável)**, nunca nos dois | "Adiantamento" |
| Remessas e retornos (conserto, demonstração, comodato, amostra, brinde, industrialização) | 59xx, 69xx (exceto 5933/6933) | Não | "Remessa" |
| Devolução | 5201, 5202, 6201, 6202, 5410, 5411 | Não; abate da compra original quando ela estiver no banco | "Devolução" |
| Nota cancelada ou denegada | — | Não | "Cancelada" |
| Nota de entrada emitida pelo próprio cliente (importação, compra de pessoa física, produtor rural) | 3101, 3102, 1101, 1102 | Sim; o fornecedor é a outra parte da nota | — |

Os KPIs sempre mostram o critério: "43 notas recebidas · 42 no gasto · 1 adiantamento".

### 1.5 Cadastro

- **Fornecedor:** um por documento por cliente. Fornecedor novo é completado com dados públicos (razão social, atividade principal, porte, situação cadastral, cidade). Fornecedor estrangeiro: identificado pelo identificador da nota ou nome + país.
- **Item:** cada linha da nota vira um item ligado à nota e ao fornecedor. A descrição é padronizada (sem acento, sem códigos longos, medidas uniformes) para reconhecer o mesmo item em notas diferentes ("Filme stretch 500mm" = "FILME STRETCH 500 MM").
- **Pessoa física:** CPF guardado, mas sempre mascarado na interface e em exportações.

---

## 2. Etapa 02 · Classificar cada gasto

### 2.1 Categorias

- Dois níveis: **categoria → subcategoria**, partindo da taxonomia de categorias de fornecedores do NEXO.
- Mínimo para cobrir a demo e os casos mais comuns: Consultoria · Produção e embalagem · Eventos e viagens · Recrutamento · Serviços técnicos · Material de escritório · TI e software · Logística e frete · Facilities e manutenção · Marketing.
- O cliente pode renomear, ocultar ou criar subcategorias **(ajustável)**.

### 2.2 Como o produto decide a categoria de um item (em ordem)

| Ordem | Fonte | Certeza | Quando usa |
|---|---|---|---|
| 1 | **Regra do cliente** (criada por ele ou por uma correção "aplicar a todos iguais") | Total | Sempre que existir |
| 2 | **Histórico**: o mesmo item do mesmo fornecedor já foi classificado (por pessoa ou com alta certeza) | Alta | Mantém tudo consistente |
| 3 | **Sinais fiscais**: código da mercadoria (NCM) ou do serviço; reforçado pela atividade principal do fornecedor | Média a alta | Quando o código é específico |
| 4 | **Agente de IA** lê descrição, fornecedor e contexto e sugere com alternativas | A que ele indicar, nunca "total" | Quando 1–3 não resolvem |
| 5 | **Pessoa** na fila de Revisão | Total | Certeza abaixo do limite **(ajustável, padrão 80%)** ou sinais em conflito |

Regras:
- Correção feita por pessoa nunca é desfeita automaticamente.
- "Aplicar a todos iguais deste fornecedor" cria regra e reclassifica o passado.
- Item mostra sempre de onde veio a classificação: "automática", "por regra", "revisada por <pessoa>".

### 2.3 País

- **País do fornecedor:** Brasil para nota nacional; país da outra parte numa nota de importação; país do emitente na invoice estrangeira.
- **País/entidade compradora:** qual empresa do grupo recebeu a nota (para clientes multinacionais).
- **Decisão pendente:** o KPI "em N países" conta o país do fornecedor ou da entidade compradora? Recomendação: fornecedor no KPI, entidade como filtro.

### 2.4 Moeda

- Nota brasileira é sempre em R$. Invoice estrangeira mantém a moeda original.
- Tudo é convertido para a **moeda de exibição** do cliente **(ajustável)** pela PTAX de venda do Banco Central do dia útil anterior à emissão. A nota mostra valor original, taxa e data da taxa.
- Total nunca aparece sem moeda e período.

### 2.5 Cadência de compra

Calculada por fornecedor × subcategoria (e por fornecedor no total):

1. Considera as datas das notas que entram no gasto (várias no mesmo dia contam como uma compra).
2. Menos de 3 compras → **Esporádica** (dados insuficientes).
3. Intervalos muito irregulares (variação acima de 60% **(ajustável)**) → **Esporádica**.
4. Senão, pelo intervalo típico (mediana): até 10 dias **Semanal** · até 20 **Quinzenal** · até 45 **Mensal** · até 75 **Bimestral** · até 120 **Trimestral** · até 240 **Semestral** · acima **Anual**.
5. Mostra a próxima compra prevista ("próxima prevista em 12/11/2026").
6. **Recorrente** = pelo menos 4 compras em 12 meses com cadência regular.

---

## 3. Etapa 03 · Gerar insights de economia

### 3.1 Base

Período padrão: últimos 12 meses **(ajustável)**. Só entra o que está no gasto. Os números (gasto, endereçável, score, economia) são sempre calculados; o agente de IA escreve o texto da recomendação a partir desses números e não inventa valores.

### 3.2 Tipos de recomendação

| Tipo | Quando aparece (padrões **ajustáveis**) | Ação sugerida | Gasto endereçável |
|---|---|---|---|
| **Contrato de fornecimento** | Fornecedor recorrente numa subcategoria, entre os 20% maiores gastos, sem contrato registrado | "Volume anual com preço travado e cláusula de índice" | Gasto do fornecedor na subcategoria no período |
| **Formalizar serviço** | Serviço (consultoria, TI, recrutamento, técnico) com 3+ notas do mesmo prestador no período, sem contrato | "MSA e SOW com teto de horas e entregas definidas" | Gasto com o prestador na subcategoria |
| **Consolidar compras pequenas** (tail spend) | 10+ notas abaixo do limite de compra pequena (ex.: US$ 500) na mesma categoria, de 3+ fornecedores | "Catálogo e cartão corporativo para compras abaixo de {limite}" | Soma dessas notas |
| **Consolidar fornecedores** | Subcategoria com 3+ fornecedores ativos, nenhum com 60% ou mais do gasto, itens comparáveis | "Concentrar em 1–2 fornecedores via RFQ" | Gasto da subcategoria |
| **Diferença de preço** | Mesmo item comprado 3+ vezes com variação de preço unitário acima de 15% | "Negociar preço-alvo no menor patamar pago" | Gasto do item; economia = o que foi pago acima do preço-alvo |
| **Renegociar por volume** | Gasto com o fornecedor cresceu 30%+ em relação ao período anterior | "Renegociar condições pelo novo volume" | Gasto do fornecedor no período |

Regras:
- Fornecedor com contrato registrado não recebe "Contrato de fornecimento" nem "Formalizar serviço".
- Recomendação é atualizada (não duplicada) quando chegam novas notas; o status dado pelo usuário é mantido.
- Descartada não volta, exceto se o endereçável crescer 50%+ **(ajustável)**, com aviso do motivo.
- Abaixo do valor mínimo de oportunidade **(ajustável)** não aparece.
- Cada recomendação guarda as notas que a sustentam.

### 3.3 Manchete "Oportunidade mapeada"

Soma do gasto endereçável das recomendações abertas **sem contar o mesmo item duas vezes** (um item pode estar em "Contrato" e em "Diferença de preço"), + número de oportunidades + moeda + período.

### 3.4 Score de oportunidade (0–100)

Combina cinco fatores, cada um de 0 a 1, com pesos **(ajustáveis)**:

| Fator | Peso | O que mede | Como aparece para o usuário |
|---|---|---|---|
| Valor | 35% | Tamanho do endereçável comparado à maior oportunidade do cliente | "Um dos maiores gastos do período" |
| Recorrência | 20% | Quantas vezes e com que regularidade se compra | "Compra todo mês" |
| Fragmentação | 15% | Quantos fornecedores dividem o gasto (mais espalhado, maior) | "Gasto dividido entre 7 fornecedores" |
| Diferença de preço | 15% | Variação do preço do mesmo item | "Preço variou 22% no período" |
| Facilidade | 15% | Quão simples é executar (contrato recorrente e catálogo são fáceis; renegociação é mais difícil); reduz pela metade se o fornecedor estiver marcado como estratégico/fonte única | "Ação simples de executar" |

**Prioridade:** ALTA ≥ 75 · MÉDIA 50–74 · BAIXA < 50. Lista ordenada por score; empate decide pelo maior endereçável.

Sanidade com a demo: contrato com o maior fornecedor, compras mensais regulares, fornecedor único → em torno de 85–90 (como os 87/100 do vídeo).

### 3.5 Economia estimada

- Mostrada como faixa (mínimo–máximo) com a **premissa ao lado** ("premissa: 3–8% em contrato anual"). Faixas por tipo são definidas com o time comercial e calibradas com resultados reais **(ajustável)**.
- Exceção: "Diferença de preço" tem economia calculada a partir das próprias notas.
- Em "Consolidar compras pequenas" a economia inclui custo de processo: número de notas × custo por pedido **(ajustável)**.

### 3.6 Texto da recomendação

- **Título** até 60 caracteres, começando pelo instrumento ou verbo ("Contrato de fornecimento com…", "Consolidar…", "Formalizar…").
- **Ação** até 90 caracteres, com o instrumento concreto (contrato anual, catálogo, cartão corporativo, MSA/SOW, RFQ).
- **Por quê** até 300 caracteres, citando só números que o produto calculou.
- Se o texto do agente trouxer um número que não existe nos dados, o produto usa o texto-modelo da tabela 3.2.

### 3.7 Da recomendação à ação

- **Aceita → Abrir RFQ:** cria RC/RFQ no módulo Compras com itens, quantidades históricas e fornecedores do escopo já preenchidos.
- **Aceita → Abrir contrato:** cria rascunho no módulo Contratos com fornecedor, escopo e volume anual de referência.
- **Em execução** enquanto a RFQ/contrato está aberto; **Concluída** quando fecha.
- Depois de concluída, o produto compara o gasto do escopo antes e depois e mostra a **economia realizada**.
