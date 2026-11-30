# Análise do Envu Spend Dashboard: seção Spend

Arquivo analisado: `Envu_Spend_Dashboard.html` ("Spend Intelligence Dashboard | Envu x IAgentics", gerado em 21/11/2026).
Escopo: as 6 telas do grupo **Spend**: Overview, Categories, Countries, Envu taxonomy, Suppliers e Short description.
As outras telas (PO & payment terms, PO x invoice, Contract intelligence, GECOM, Data) só aparecem quando a seção Spend depende delas.

Todos os números de referência abaixo foram **recalculados a partir dos dados embutidos no próprio HTML** e batem com o que o dashboard mostra sem filtro.

---

## 1. Resumo

- **O dashboard é uma base de notas fiscais (invoices), não de requisições.** São 10.236 notas, cada uma com 21 campos, embutidas no HTML como JSON (6 MB). Nada vem de API; o navegador recalcula tudo a cada filtro.
- **Quase tudo é soma de US$ agrupada por alguma dimensão**: país, categoria, subcategoria, fornecedor, moeda, mês, taxonomia Envu ou descrição curta. As exceções são o prazo médio ponderado, a curva de Pareto, a cauda e as faixas.
- **Para o sistema ter "todos os dados", ele precisa guardar, por nota:** país, fornecedor (consolidado em grupo), moeda e valor original, data, número da nota, número do PO, prazo de pagamento, descrição curta, categoria e subcategoria (taxonomia IAgentics), a classificação na taxonomia Envu (L1, L2, L3 e o tipo de encaixe), o tipo de documento e a marca de revisão. Além disso, três tabelas de apoio: câmbio, grupos de fornecedores e o mapeamento entre as taxonomias. Lista completa na seção 3.
- **Algumas coisas estão fixas no código** e precisariam virar parâmetro num sistema: o ano 2025 em vários gráficos, o câmbio pela mediana de 2025, os limites de faixa e os 20% da cauda. Seção 9.
- **Achei uma inconsistência pequena** na tabela de mapeamento da taxonomia Envu: US$ 0,83M (1,7% do total) aparece sob o nó errado. Seção 9.

---

## 2. Como o dashboard funciona

1. Carrega a lista de notas (`rows`) e os dicionários de nomes (`dims`). Cada nota guarda **índices** (país 0, categoria 3...) que apontam para os nomes em `dims`.
2. Aplica os filtros globais e gera o conjunto filtrado **F**.
3. Agrega F numa passada só (função `agg()`), somando US$, contagem de notas, US$ com PO e prazo ponderado para cada dimensão.
4. Desenha a tela atual com essas somas.

**Todo percentual é sobre o total filtrado** ("spend in view"), não sobre o total geral. As exceções são os painéis laterais (perfil de fornecedor e de descrição), que sempre usam a base inteira e dizem isso na tela ("filters not applied").

### Filtros globais (valem para todas as telas)

| Filtro | Tipo | Regra |
|---|---|---|
| Country, Category, Subcategory, Supplier, Envu L1, Envu L2, Envu L3 | Múltipla escolha | A nota entra se o valor estiver no conjunto escolhido. Filtros diferentes combinam com **E**. |
| PO | Com / sem PO | Compara o campo `tem_po`. |
| Year | Ano | Compara o ano do mês da nota. **Notas sem data saem** quando um ano é escolhido. |
| Busca de texto | Texto livre | Procura em: nome do fornecedor + número da nota + número do PO + descrição (minúsculas). |
| Descrição | Uma descrição | Vem do botão "Filter dashboard by this description". |

**Filtros em cascata:** ao escolher categorias, a lista de subcategorias só mostra as que pertencem a elas. O mesmo vale para Envu L1 → L2 → L3. Seleções que deixam de fazer sentido são removidas sozinhas.

Clicar numa barra ou célula de quase qualquer gráfico adiciona aquele valor ao filtro.

---

## 3. Dados necessários

### 3.1 Campos por nota

| # | Campo no HTML | Significado | Tipo | Exemplo | Origem | Usado em |
|---|---|---|---|---|---|---|
| 0 | `C` | País | texto (24 valores) | France | lido da nota | todas |
| 1 | `CA` | Categoria (taxonomia IAgentics, nível 1) | texto (12) | Technical Services & R&D | classificação | todas |
| 2 | `SU` | Subcategoria (taxonomia IAgentics, nível 2) | texto (145) | Coworking & Office Rent | classificação | Overview, Categories, Envu taxonomy, Short description |
| 3 | `SP` | Fornecedor **consolidado** (grupo) | texto (1.450) | PwC network | lido + consolidação | todas |
| 4 | `CU` | Moeda da nota | texto (35) | EUR | lido da nota | Overview |
| 5 | `USD` | Valor em US$ | número | 13022,21 | **derivado**: `valor_original × câmbio` | todas |
| 6 | `YM` | Mês da nota (AAAA-MM) | texto | 2025-04 | **derivado** da data | Overview, Categories, Suppliers |
| 7 | `PO` | A nota cita um PO? | 0/1 | 1 | **derivado**: 1 se tem número de PO | todas |
| 8 | `DAYS` | Prazo de pagamento em dias | inteiro ou vazio | 9 | lido ou `vencimento − emissão` | todas (prazo médio) |
| 9 | `BK` | Faixa do prazo | texto (11) | 8-15 days | **derivado** do prazo | PO & payment terms, Supplier 360 |
| 10 | `DT` | Tipo de documento | texto (70) | Invoice, Tax invoice | lido da nota | Data |
| 11 | `RV` | Marcado para revisão | 0/1 | 0 | revisão | Countries |
| 12 | `INV` | Número da nota | texto | 25112000000088555074 | lido da nota | busca, painéis |
| 13 | `PON` | Número do PO | texto ou vazio | CN02-000001 | lido da nota | busca, painéis |
| 14 | `AMT` | Valor original, **bruto com imposto** | número | 93500,00 | lido da nota | (base do US$) |
| 15 | `DESC` | Descrição curta do que foi comprado | texto (576) | Coworking office rental | lido da nota | Short description |
| 16 | `DATE` | Data da nota | data | 2025-04-30 | lido da nota | painéis |
| 17 | `EL1` | Taxonomia Envu, nível 1 | texto (11) | Facilities & Operations | mapeamento | Overview, Envu taxonomy |
| 18 | `EL2` | Taxonomia Envu, nível 2 | texto (50) | Property | mapeamento | Envu taxonomy |
| 19 | `EL3` | Taxonomia Envu, nível 3 | texto (40), "(no L3)" se não houver | Shared Space | mapeamento | Envu taxonomy |
| 20 | `EM` | Encaixe na taxonomia Envu | Exact / Approximate / Not covered | Exact | mapeamento | Envu taxonomy |

Conferi nos dados:
- `USD = valor_original × câmbio` em **todas** as 10.236 notas (diferença máxima de US$ 0,01, arredondamento).
- `PO = 1` exatamente quando o número do PO está preenchido. 2.770 notas não têm PO.
- `YM` é sempre os 7 primeiros caracteres da data. 87 notas não têm mês, e 10 não têm data.
- 2.722 notas não têm prazo numérico.
- Uma subcategoria pertence a uma única categoria (nenhuma aparece em duas).

### 3.2 Tabelas de apoio

| Tabela | Conteúdo | Para quê |
|---|---|---|
| Câmbio (`fx`) | 35 moedas, US$ por unidade, ex.: EUR 1,1544 | Converter o valor original. **Uma taxa por moeda: a mediana de 2025**, não a do dia da nota. |
| Grupos de fornecedores (`kind`) | 201 grupos, ex.: "PwC network → Network / multi-entity group" | Marca "Group" no ranking e consolidação de entidades e grafias de um mesmo grupo. |
| Mapeamento de taxonomia | subcategoria IAgentics → Envu L1/L2/L3 + encaixe | Telas Overview e Envu taxonomy. Hoje está gravado **na nota**, não numa tabela separada. |
| Faixas de prazo | 11 faixas (seção 4) | Gráfico de prazos e Supplier 360. |
| Totais do lote | 11.302 documentos lidos, 1.066 que não eram nota | Só para o texto da tela Method. Os 1.066 ficam fora de todos os números. |

### 3.3 Regras de preparação dos dados (tela "Method" do HTML)

- **Spend** = valor **bruto, com imposto**, convertido para US$ pela mediana de 2025 de cada moeda (bancos centrais, BIS, BCE, Tesouro americano).
- **Fornecedor** = grupo consolidado. Entidades e grafias diferentes do mesmo grupo viram um só (EY, PwC e WTW aparecem uma vez).
- **PO** = a nota mostra uma referência de PO. **O PO não é validado no ERP.**
- **Prazo de pagamento** = dias escritos na nota, ou `vencimento − emissão`. Parcelamentos, datas inconsistentes e datas de lançamento interno contam como "não informado".
- **Descrição curta** = a linha que descreve o bem ou serviço em cada nota. Agrupa por **texto idêntico**.
- **Review flag** = documento marcado para revisão do GECOM (ambíguo, parcial, ilegível). **Continua nos totais.**
- Campos ausentes ficam em branco, **nunca são estimados**.
- É uma amostra lida pelo projeto, não o contas a pagar completo da Envu.

---

## 4. Métricas base

Valem para todas as telas. "Grupo" é qualquer agrupamento: um país, uma categoria, um fornecedor etc.

| Métrica | Fórmula | Observação |
|---|---|---|
| **Spend in view** | `Σ USD` das notas filtradas | O total sobre o qual todo % é calculado. |
| **Share** | `USD do grupo ÷ spend in view` | |
| **Invoices** | contagem de notas | |
| **Spend without PO** | `1 − (Σ USD das notas com PO ÷ Σ USD)` | **Ponderado por valor**, não por quantidade de notas. |
| **Notas sem PO** | contagem de notas com `PO = 0` | Usado no texto de resumo. |
| **Weighted avg term** | `Σ (USD × dias) ÷ Σ USD`, **só das notas com prazo numérico** | Notas sem prazo saem do numerador e do denominador. Hoje elas são 19,4% do valor. |
| **Suppliers for 80% of spend** | ordena fornecedores por US$ (maior primeiro) e conta quantos até o acumulado chegar a 80% | O fornecedor que cruza os 80% entra na conta. |
| **Top 10 share** | US$ dos 10 maiores fornecedores ÷ total | |
| **Tail suppliers** | ordena do **menor** para o maior e vai somando enquanto o acumulado ficar **≤ 20%** do total; conta quantos entraram | "Os menores que juntos somam os 20% de baixo". |
| **Main category** de um fornecedor ou descrição | a categoria em que ele tem mais US$ | |
| **Median** (descrições) | elemento do meio da lista ordenada de valores | Com número par de notas, pega o de cima, sem fazer média dos dois do meio. |

### Faixas de prazo (`bucket`)

`Immediate (0-7 days)`, `8-15 days`, `16-30 days`, `31-45 days`, `46-60 days`, `61-90 days`, `Over 90 days` (91 a 365 na amostra), `Per contract / on invoice (days not stated)`, `Specific due date (issue date missing)`, `Other / unclear`, `Not in document`.
Só as 7 primeiras têm dias numéricos.

### Formatos

- US$: `≥ 1M` mostra "US$ 1.2M", `≥ 1K` mostra "US$ 13K", abaixo disso o valor inteiro.
- Percentual com 1 casa nos KPIs e com 0 casas nos títulos.

---

## 5. KPIs do topo (Overview, Categories, Countries, Suppliers e Short description)

| KPI | Fórmula (seção 4) | Valor sem filtro |
|---|---|---|
| Spend in view | Σ USD | **US$ 49,7M** |
| Spend without PO | 1 − USD com PO ÷ USD | **23,1%** |
| Suppliers for 80% of spend | contagem até 80% | **259** |
| Weighted avg term | Σ USD×dias ÷ Σ USD (com prazo) | **37 dias** |
| Invoices | contagem | **10.236** |
| Suppliers | fornecedores distintos | **1.450** |
| Countries | países distintos | **24** |
| Tail suppliers | contagem dos 20% de baixo | **1.191** |

**Texto de resumo:** "<maior categoria> is the largest category (x%). <maior fornecedor> is the largest supplier (x%). <maior país> leads by country (x%). The top 10 suppliers hold x% and N invoices carry no PO reference."
Sem filtro: Technical Services & R&D 40,4%; Saraswati Agro Chemicals 8,0%; France 23,0%; top 10 com 31,3%.

**Títulos dos gráficos:** são frases geradas pelos números ("Spend peaks in 2025-10 at US$ 5.2M..."), não títulos fixos.

---

## 6. Telas

### 6.1 Overview

| Gráfico | O que mostra | Cálculo | Campos |
|---|---|---|---|
| **Spend by invoice month** (barras) | US$ por mês, **só de jan/2024 em diante** | Σ USD por `YM`. Clicar filtra pelo ano. Título: mês de pico e % de 2025. | YM, USD |
| **PO coverage** (rosca) | % do valor com PO | `Σ USD com PO ÷ Σ USD` + "N notas com PO, M sem" | PO, USD |
| **Category** | todas as categorias | Σ USD por categoria, com % | CA, USD |
| **Country** | top 14 países | Σ USD por país. Título: líder e % dos 3 maiores. | C, USD |
| **Subcategory** | top 14 subcategorias | Σ USD por subcategoria | SU, USD |
| **Envu taxonomy, level 1** | todos os L1 | Σ USD por Envu L1. "Not in Envu taxonomy" em cinza. | EL1, USD |
| **Top suppliers** | top 14 fornecedores | Σ USD por fornecedor. Os 10 primeiros em destaque. Clicar abre o perfil. | SP, USD |
| **Currency** | top 14 moedas | Σ USD por moeda **original** | CU, USD |

Dica de cada barra (passar o mouse): US$, % do total, número de notas, prazo médio ponderado e % sem PO daquele grupo.

Sem filtro: pico em 2025-10 com US$ 5,24M; 91,2% do valor em 2025; EUR é 29,4% do faturamento. Os meses antes de 2024 somam só 0,3% do valor e não aparecem no gráfico.

### 6.2 Categories

| Gráfico | O que mostra | Cálculo | Campos |
|---|---|---|---|
| **Category and subcategory map** (treemap) | área proporcional ao US$ | Treemap "squarified" de 2 níveis: categoria e, dentro dela, as **9 maiores subcategorias + "Other (N)"** com o resto | CA, SU, USD |
| **Category movement** (dumbbell) | 1º × 2º semestre de **2025** nas 10 maiores categorias | Σ USD jan–jun × jul–dez de 2025. Variação = `(H2 − H1) ÷ H1`; mostra "new" se H1 = 0. Título: a de maior variação absoluta. | CA, YM, USD |
| **Category scorecard** (tabela) | uma linha por categoria | ver abaixo | CA, SP, PO, DAYS, USD |
| **Subcategories** | top 40 subcategorias | Σ USD por subcategoria | SU, USD |

**Colunas do scorecard:**

| Coluna | Fórmula |
|---|---|
| US$, Share, Invoices | métricas base |
| Suppliers | fornecedores com algum valor na categoria |
| **Top 1** | US$ do maior fornecedor **dentro da categoria** ÷ US$ da categoria |
| **Tail** | US$ dos fornecedores da cauda dentro da categoria ÷ US$ da categoria. A cauda é a do filtro atual, calculada com **todas as categorias juntas** (seção 4), e não a cauda de cada categoria. |
| No PO | 1 − USD com PO ÷ USD; **fica em vermelho se > 50%** |
| Avg term | prazo médio ponderado; **fica em vermelho se > 60 dias** |

Título: "No-PO spend is highest in <categoria>", considerando só categorias com mais de 2% do total.

Sem filtro: Technical Services & R&D e Consulting & Professional Services somam 63,6%. A maior variação entre semestres é Technical Services & R&D, de US$ 7,86M para US$ 10,85M.

**Cores:** as 5 maiores categorias da base **inteira** têm cor fixa, e as outras ficam cinza. A cor segue a categoria em todas as telas, mesmo com filtro.

### 6.3 Countries

| Gráfico | O que mostra | Cálculo | Campos |
|---|---|---|---|
| **Country by category** (mapa de calor) | país × categoria em US$ M | Σ USD por (país, categoria). Intensidade da cor = `0,06 + (valor ÷ máximo)^0,55 × 0,94`. Clicar filtra pelos dois. | C, CA, USD |
| **Country scorecard** (tabela) | uma linha por país | US$, share, notas, No PO (vermelho > 50%), prazo médio (vermelho > 60 d) e **Review flags** = Σ das marcas de revisão | C, USD, PO, DAYS, RV |

Sem filtro: a maior célula é France × Technical Services & R&D, com US$ 4,35M (8,8%). São 828 notas marcadas para revisão.

### 6.4 Envu taxonomy

Compara a classificação da IAgentics com a taxonomia de indiretos da Envu (3 níveis).

| Gráfico | O que mostra | Cálculo | Campos |
|---|---|---|---|
| KPIs próprios | spend; % Exact; % Approximate; % Not covered; número de grupos L1 | Σ USD por tipo de encaixe ÷ total. A contagem de L1 exclui "Not in Envu taxonomy". | EM, EL1, USD |
| Texto de resumo | "x% maps to a node of the Envu taxonomy" | `1 − Not covered`. Cita o maior L2 sem equivalente. | EM, EL2 |
| **Envu level 1** | todos os L1 | Σ USD por L1 | EL1 |
| **How well our classification fits** | Exact / Approximate / Not covered | Σ USD por tipo de encaixe | EM |
| **Envu level 2 / level 3** | top 16 de cada | Σ USD por L2 e por L3 | EL2, EL3 |
| **IAgentics category × Envu L1** (matriz) | US$ M em cada cruzamento | Σ USD por (categoria, L1) | CA, EL1 |
| **Mapping table** | uma linha por subcategoria | subcategoria → L1/L2/L3/encaixe, notas e US$. Tem busca e exporta CSV. | SU, EL1–3, EM |

**Encaixe:** *Exact* = mesmo nó. *Approximate* = o nó mais próximo. *Not covered* = a taxonomia de indiretos da Envu não tem equivalente (diretos, logística, regulatório).

Sem filtro: Exact 43,8%, Approximate 22,5%, Not covered 33,7%.

### 6.5 Suppliers

Tem três sub-abas.

**a) Concentration and ranking**

| Gráfico | O que mostra | Cálculo | Campos |
|---|---|---|---|
| **Pareto curve** | % acumulado do valor por posição no ranking | Ordena por US$ e acumula. Marca os pontos de 50%, 80% e 90%. | SP, USD |
| **Suppliers by spend band** | quantos fornecedores em cada faixa de valor total | Faixas: `< 5K`, `5K–25K`, `25K–100K`, `100K–500K`, `> 500K`. Barra = quantidade; texto = % do valor. | SP, USD |
| Nota da cauda | "N tail suppliers (x% da base) hold the bottom y%" | seção 4 | |
| **Supplier landscape** (dispersão) | cada ponto é um fornecedor | X = notas (escala log), Y = US$ (escala log, piso de US$ 100), tamanho = `3 + √(US$ ÷ máximo) × 13`, cor = categoria principal | SP, CA, USD |
| **Supplier ranking** | top 100 | colunas abaixo | |

Colunas do ranking: posição, fornecedor, "Group" (se estiver em `kind`), categoria principal, nº de países, notas, US$, share, **tendência de 2025** (minigráfico com US$ por mês de jan a dez de 2025), No PO (vermelho > 50%) e prazo médio (vermelho > 60 d).

Título da dispersão: "x% of suppliers have 5 invoices or fewer".

Sem filtro:

| Faixa | Fornecedores | % do valor |
|---|---|---|
| < US$ 5K | 620 | 2,2% |
| 5K–25K | 465 | 11,3% |
| 25K–100K | 299 | 28,5% |
| 100K–500K | 51 | 20,4% |
| > 500K | 15 | 37,7% |

74% dos fornecedores têm 5 notas ou menos.

**b) Supplier 360** (top 50, **ignora os filtros**)
Junta, por fornecedor, dados de **outras seções**: POs distintos, POs com anexo lido, POs com alerta de PO × nota, contratos com data e o próximo evento de contrato (vencimento ou renovação). Para isso precisa das bases de **anexos de PO** (`pd`, 2.147 POs) e de **contratos** (`cx`, 381), que estão fora do escopo deste documento.

**c) Supplier groups**
- Sugere fornecedores duplicados por semelhança de nome, depois de tirar sufixos jurídicos e palavras comuns, com peso maior para palavras raras. Similaridade ≥ 0,9 conta como "High".
- Permite juntar ou ignorar pares. **Essas decisões ficam só no navegador** (`localStorage`, chaves `envu_merges` e `envu_ignored`) e recalculam a base no aparelho de quem clicou.
- Lista os 201 grupos que já existiam.

**Perfil do fornecedor** (painel lateral, base inteira): spend, notas, países, % sem PO, prazo médio, nota média, US$ por mês desde 2024, os 8 maiores países e subcategorias, as 8 maiores notas e o bloco Supplier 360.

### 6.6 Short description

Analisa a linha de descrição de cada nota. **Agrupa por texto idêntico**: o mesmo serviço escrito de dois jeitos vira duas descrições.

Filtros próprios da tela, aplicados além dos globais:
- busca por trecho;
- uma palavra-chave;
- um de 4 recortes:

| Recorte | Regra |
|---|---|
| Classified in more than one category | a descrição tem US$ em mais de uma categoria |
| Single invoice | aparece em 1 nota |
| Single supplier | 1 fornecedor |
| More than half without PO | % sem PO da descrição > 50% |

| Gráfico | O que mostra | Cálculo |
|---|---|---|
| KPIs próprios | descrições; notas cobertas; % do top 10; descrições para 80%; notas por descrição; descrições de 1 nota; em mais de uma categoria; % sem PO | mesmas regras da seção 4, aplicadas a descrições |
| **Top 25 descriptions** | barras empilhadas | US$ da descrição dividido por categoria (cor) |
| **Concentration** | Pareto + faixas | Pareto como em Suppliers. Faixas por nº de notas: 1, 2–5, 6–20, 21–100, > 100. |
| **Most frequent words by spend** | top 20 palavras | ver regra abaixo |
| **Short description register** (tabela) | 40 por página, ordenável, exporta CSV | descrição, categoria e subcategoria principais, fornecedores, países, notas, US$, share, nota média (`US$ ÷ notas`), mediana, % sem PO, prazo médio, data da última nota |

**Regra das palavras:**
1. Passa o texto para minúsculas e troca tudo que não é letra (inclusive acentuada) por espaço.
2. Fica com as palavras de **3 letras ou mais**, sem repetir dentro da mesma descrição.
3. Descarta uma lista fixa de palavras comuns: `and, the, for, from, with, per, other, various, del, los, las, para, una, que, non, off, out`.
4. O US$ da descrição conta uma vez para cada palavra, então **as palavras se sobrepõem** e não somam 100%.

Sem filtro: 576 descrições, 74 delas fazem 80% do valor, as 10 maiores fazem 45,3%, 144 aparecem numa nota só, 17,8 notas por descrição em média e 40 descrições estão em mais de uma categoria.

**Perfil da descrição** (painel lateral, base inteira): spend, notas, fornecedores, países, % sem PO, prazo médio, nota média, mediana, maior nota, US$ por mês e os 8 maiores de categoria, subcategoria, fornecedor, país e moeda.

---

## 7. Números de referência (sem filtro)

Para conferir uma reimplementação contra o original.

| Item | Valor |
|---|---|
| Notas na base | 10.236 (de 11.302 documentos lidos; 1.066 não eram nota) |
| Spend | US$ 49,7M |
| Sem PO (por valor) | 23,1% (2.770 notas sem PO) |
| Prazo médio ponderado | 37 dias (80,6% do valor tem prazo numérico) |
| Fornecedores / para 80% / cauda | 1.450 / 259 / 1.191 |
| Top 10 fornecedores | 31,3% |
| Países / moedas | 24 / 35 |
| Maior categoria | Technical Services & R&D, 40,4% |
| Maior país / top 3 países | France 23,0% / 48,5% |
| Maior fornecedor | Saraswati Agro Chemicals, 8,0% |
| Pico mensal | 2025-10, US$ 5,24M |
| Encaixe Envu | Exact 43,8% · Approximate 22,5% · Not covered 33,7% |
| Descrições / para 80% | 576 / 74 |
| Notas para revisão | 828 |

---

## 8. O que o sistema precisa ter

O dashboard trabalha com **notas fiscais (contas a pagar)**. O NEXO que desenvolvemos até agora no Azure modela **requisições de compra** (número, status, solicitante, centro de custo, itens) e **não tem entidade de nota fiscal**. A seção Spend inteira depende de uma base de notas.

Não olhei o código do Desk Manager. A coluna "Desk Manager" fica para preencher quando formos analisar a pasta `NEXO-Deskmanager--main`.

| Dado | Obrigatório para | Azure (template atual) | Desk Manager |
|---|---|---|---|
| Nota: número, data, moeda, **valor bruto com imposto** | tudo | não existe | ? |
| País da nota | todas as telas | não existe | ? |
| Fornecedor + **consolidação em grupo** | Suppliers, KPIs | existe a collection `fornecedores` (CNPJ, razão social, categoria, endereço no Brasil), sem grupo e sem país | ? |
| Número do PO na nota | Spend without PO | existe a collection `ordens_compra`, mas não há nota para ligar a ela | ? |
| Prazo de pagamento em dias, ou vencimento + emissão | prazo médio, faixas | não existe | ? |
| Descrição curta da nota | Short description | não existe | ? |
| Categoria e subcategoria (taxonomia IAgentics) | todas as telas | não existe | ? |
| Mapeamento para a taxonomia Envu L1/L2/L3 + encaixe | Envu taxonomy | não existe | ? |
| Tipo de documento e marca de revisão | Countries, Data | não existe | ? |
| Tabela de câmbio (mediana anual por moeda) | US$ | não existe | ? |
| Anexos de PO e contratos | só Supplier 360 | não existe | ? |

**Decisões a tomar antes de construir:**
1. A nota entra no sistema por leitura de documento (como neste projeto) ou por integração com o ERP?
2. O câmbio fica fixo pela mediana do ano (como aqui) ou usa a taxa da data da nota?
3. O valor fica bruto com imposto (como aqui) ou líquido?
4. A consolidação de fornecedores vira cadastro no sistema? Hoje ela é feita antes, na preparação, mais os merges guardados só no navegador.
5. Quais períodos substituem o "2025" fixo (seção 9)?
6. As descrições serão normalizadas? Hoje um texto diferente vira outra descrição.

---

## 9. Pontos de atenção encontrados

1. **Mapping table da taxonomia Envu atribui US$ ao nó errado.** A tabela agrupa por subcategoria, mas usa o nó Envu da **primeira nota** de cada uma. Em 14 das 145 subcategorias as notas apontam para mais de um nó, e **US$ 0,83M (1,7% do total)** aparece sob o nó errado. Exemplos: Trade Media Advertising (5 nós, US$ 204K), Sponsorships & Industry Events (5 nós, US$ 147K). Os gráficos de barras e a matriz estão certos, porque somam nota a nota. Num sistema, o mapeamento deveria ser uma tabela, ou o agrupamento deveria incluir o nó.
2. **"2025" fixo no código**: no movimento de categoria (H1 × H2 de 2025), na tendência do ranking (meses de 2025), no título do Overview ("% do valor em 2025") e no gráfico mensal (só a partir de 2024-01). A amostra tem notas de 2022 a 2026. Tudo isso deveria virar parâmetro.
3. **Câmbio único por moeda** (mediana de 2025), qualquer que seja a data da nota.
4. **Notas sem prazo saem do prazo médio** (19,4% do valor). O número parece representar tudo, mas só cobre 80,6%.
5. **"Sem PO" só olha se a nota cita um PO.** Não confere se o PO existe no ERP.
6. **A coluna "Tail" do scorecard de categorias usa a cauda de todas as categorias juntas**, não a cauda de cada categoria. Um fornecedor pequeno no total, mas grande numa categoria pequena, conta como cauda nessa categoria. Vale decidir qual das duas leituras o negócio quer.
7. **No Envu taxonomy, o título "Envu level 1: X leads"** sai como "Not in Envu taxonomy leads with 34%" sem filtro, porque o maior L1 é justamente "não coberto".
8. **Palavras comuns só em inglês e espanhol.** Com descrições em português, palavras como "com", "dos" e "das" vão aparecer no ranking de palavras.
9. **A mediana pega o elemento de cima** quando o número de notas é par, em vez da média dos dois do meio. Diferença pequena.
10. **Merges de fornecedores ficam no navegador** (`localStorage`). Cada pessoa vê uma base diferente, e nada volta para os dados.
11. **"Over 90 days"** vai até 365 dias na amostra.
12. **Os limites de alerta são fixos**: vermelho se sem PO > 50% ou prazo > 60 dias; cauda em 20%; faixas de fornecedor e de descrição.
