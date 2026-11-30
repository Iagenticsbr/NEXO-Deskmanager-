# Proposta: novo Spend Analysis do Nexo (Desk Manager)

> **Rascunho para aprovação.** Issue IAG-316. Aprovação por escrito: Ronaldo Bueno e Rodrigo Costa.
> Itens marcados **[a confirmar]** dependem de ler os dados do ambiente, que está bloqueado no momento (seção 9).

---

## 0. Origem do pedido

- **Reunião com stakeholder, 24/11/2026** (`Docs/Reunião Com StakeHolder.pdf`):
  - Decisão: novos dashboards de Spend com "visões analíticas por overview, categorias, fornecedores e itens, e controle de permissões por perfil".
  - Próxima etapa (Ronaldo): dashboards interativos com spend mês a mês, categorias e top fornecedores; filtro de acesso por perfil, limitando a visão do comprador e ampliando a do gestor.
  - Próxima etapa (Ronaldo): "elaborar sugestões de novas telas para a gestão visual de compras e enviar os projetos para avaliação e aprovação". **Este documento é essa sugestão.**
  - Detalhe (00:30:31 a 00:35:30): gráficos que filtram tudo ao serem clicados, analista vê só os próprios dados, gestor vê a área, análise por localidades, curva C de fornecedores por categoria, detalhamento por materiais e serviços cadastrados.
- **Modelo de referência:** o Spend Intelligence Dashboard da Envu (análise em `Analise Envu/`).
- **Pedido adicional** (comentário na issue): levantar o que o mercado oferece de board para gestão de times de compras.

**Atenção:** o título e o escopo escritos na IAG-316 falam do report da **cotação** (rodadas, mapa comparativo, saving, parecer do requisitante). A mesma reunião pediu os dois. Este documento cobre o **Spend**, como foi orientado. A aprovação deve confirmar que o IAG-316 cobre o Spend e que o report da cotação segue em outra issue.

---

## 1. Perguntas que o Spend Analysis deve responder

Dividido por perfil. É a primeira coisa a validar com o Rodrigo.

| Perfil | Perguntas |
|---|---|
| **Comprador (analista)** | Quanto comprei no mês e no ano? Em quais categorias e com quais fornecedores? Quanto economizei (saving)? Quais compras saíram sem cotação? O que está parado na minha fila? |
| **Gestor de compras** | Quanto a área gastou, mês a mês? Quais categorias e fornecedores concentram o gasto? Quais fornecedores são A, B e C em cada categoria? Onde há muitos fornecedores pequenos (cauda)? Quanto saiu sem cotação, e de quem? Como está cada comprador: volume, saving, tempo de ciclo, fila? Onde (localidade) se gasta mais? |
| **Master / diretoria** | Tudo do gestor, para todas as áreas, mais a comparação entre áreas. |

---

## 2. O que existe hoje

Fonte: `docs/nexo/tecnica/Nexo_Tecnico_07_Spend_e_Torre_de_Controle.pdf` (gerado em 25/11/2026 a partir do código publicado). **[a confirmar ao vivo]**

| Item | Hoje |
|---|---|
| Sala de Comando (Maestro 8704) | Resumo, dashboards e históricos. **Só o master vê.** Somente leitura. |
| Dados mostrados | Gasto por categoria, fornecedor, centro de custo e mês; Solicitado × OC; livro de OCs; saving; exportação CSV |
| Base do spend | **Valor das OCs** (Table 11), mais RC (1), RFQ (26), convites (6), propostas (7) e perfis (21) |
| `/spend` na MIA (8784) | Resumo e 5 gráficos, com filtro de período |
| Spend Analysis Agent (8197) | Lista pedidos e classifica por IA |
| Nexo Spend NF (separado) | App de **notas fiscais**: notas, fornecedores, categorias, regras de classificação, câmbio PTAX, usuários e perfis |

**Lacunas em relação ao pedido:**
- não há visão por perfil, porque só o master vê;
- não há filtro cruzado por clique;
- não há curva ABC, localidades nem análise por item (material ou serviço) **[a confirmar]**;
- não há board do time de compras.

---

## 3. Telas propostas

Inspiradas no dashboard da Envu, adaptadas a compras. Todas seguem as mesmas regras:
- **Filtros no topo:** período, categoria, fornecedor, comprador, centro de custo, localidade e com/sem cotação.
- **Clique filtra tudo:** clicar numa barra, fatia ou célula adiciona aquele valor ao filtro e redesenha todas as telas.
- **Percentuais sobre o total filtrado.**
- **Exportação CSV** do que está na tela.

### 3.1 Overview
- **KPIs:** spend no período; nº de OCs; nº de fornecedores; % com cotação; saving; fornecedores para 80% do spend.
- **Spend mês a mês** (barras), com comparação com o mesmo mês do ano anterior **[a confirmar volume de histórico]**.
- **Categorias**, **top fornecedores** e **centros de custo** (barras ordenadas).
- **Solicitado × OC por mês**, que já existe hoje, só ganha o clique.
- **Frase de resumo** gerada pelos números, como na Envu ("X é a maior categoria, com Y%").

### 3.2 Categorias
- Mapa de categorias e subcategorias (treemap, área = spend).
- **Curva ABC de fornecedores por categoria** (o "curva C" da reunião, ver seção 8). Em cada categoria, os fornecedores são ordenados por spend:

  | Classe | Regra (padrão de mercado, a validar) |
  |---|---|
  | A | fornecedores até 80% do spend acumulado da categoria |
  | B | de 80% a 95% |
  | C | os restantes (os muitos fornecedores pequenos) |

  Mostra a curva e a quantidade de fornecedores em cada classe.
- **Scorecard por categoria:** spend, share, nº de fornecedores, % do maior fornecedor, % na classe C, % sem cotação, saving.

### 3.3 Fornecedores
- Curva de Pareto, faixas de spend e ranking (top 100).
- **Perfil do fornecedor** (painel lateral): spend por mês, categorias, compradores, últimas OCs, saving.
- Indicadores de risco simples: fornecedor único numa categoria (single source) e muitos fornecedores pequenos (fragmentação).

### 3.4 Itens (materiais e serviços)
- Spend por item do catálogo de materiais e serviços (Maestro 8653) **[a confirmar se a OC guarda o item do catálogo]**.
- Por item: quantidade, preço médio, menor e maior preço, fornecedores e variação de preço no tempo.
- Itens comprados de vários fornecedores com preço muito diferente, como oportunidade de negociação.

### 3.5 Localidades
- Spend por localidade **[a confirmar qual campo: local do solicitante, filial ou centro de custo]**.
- Matriz localidade × categoria, como o mapa de calor país × categoria da Envu.

### 3.6 Board do time de compras (gestão de times)
O pedido de "comando/board para gestão de times". **Só gestor e master veem.**

| Indicador por comprador | Para quê |
|---|---|
| Spend e nº de OCs no período | volume de cada um |
| Saving (valor e %) | resultado de negociação |
| % das compras com cotação | aderência ao processo |
| Tempo de ciclo RC → OC (mediana) | velocidade |
| Fila atual (RCs e RFQs abertas, as mais antigas primeiro) | carga de trabalho e gargalos |
| Categorias atendidas | cobertura |

Mais o ranking do time e a evolução mês a mês de cada um. **Não é para expor pessoas:** o objetivo é equilibrar a carga e achar gargalos. Vale alinhar o tom com o Rodrigo.

---

## 4. Permissões por perfil

| Perfil | Vê |
|---|---|
| Comprador | Só as OCs, RFQs e RCs **em que ele é o comprador** |
| Gestor | Tudo da área dele. **[a confirmar o que define a "área": categorias vinculadas, centro de custo ou grupo]** |
| Master | Tudo |

- O filtro de perfil vale para todas as telas e para o CSV.
- O perfil vem da Table 21 e da identidade da casca (ctx HMAC), como a Sala de Comando já faz. O filtro deve ser aplicado **no backend (Maestro)**, nunca só na tela.
- Reaproveitar o comportamento atual do master (Table 21 ou `CST_NX_MASTERS`).

---

## 5. Métricas

| Métrica | Fórmula proposta |
|---|---|
| Spend | Σ valor das OCs no período (ou das notas: decisão na seção 8) |
| Share | spend do grupo ÷ spend filtrado |
| % com cotação | spend das OCs que vieram de uma RFQ ÷ spend total |
| Saving | regra que o Nexo já usa hoje **[a confirmar a fórmula exata no 8704]** |
| Solicitado × OC | valor estimado da RC versus valor da OC (já existe) |
| Fornecedores para 80% | ordena por spend e conta até 80% do acumulado |
| Classe ABC | seção 3.2 |
| Tempo de ciclo | data da OC − data da RC (mediana) **[a confirmar campos de data]** |

---

## 6. Dados necessários e disponibilidade

Legenda: **Tem**, **Ajuste** (existe, mas precisa de tratamento) e **Falta**. Tudo está **[a confirmar]** até eu ler as Tables.

| Dado | Usado em | Situação |
|---|---|---|
| OC: valor, data, fornecedor | todas | Tem (Table 11, pelo documento técnico) |
| OC → categoria | Categorias, ABC | a confirmar |
| OC → comprador | permissões, board | a confirmar |
| OC → RFQ de origem (com/sem cotação) | % com cotação | a confirmar |
| RC: valor estimado, data, solicitante, centro de custo | Solicitado × OC, ciclo | Tem (Table 1) |
| Localidade | Localidades | a confirmar o campo |
| Item do catálogo na OC | Itens | a confirmar |
| Perfil do usuário e "área" do gestor | permissões | Tem em parte (Table 21) |
| Saving por OC | Overview, board | Tem em parte (já calculado no 8704) |
| Notas fiscais | se a base for NF | Tem no Nexo Spend NF (Table de notas) |

---

## 7. Referência de mercado

Recursos citados pelas próprias ferramentas que se parecem com o pedido. Pesquisa feita em 30/11/2026. Os textos foram parafraseados.

| O que | Onde aparece | Fonte |
|---|---|---|
| Dashboard por categoria com spend total, saving de cotação, nota de fornecedor e spend em contrato | Coupa | [Coupa: Create and Manage Categories](https://success.coupa.com/Support/Releases/Old/Release_27/New_Features/BSM_Platform/Core_Platform/Create_and_Manage_Categories) |
| Membros veem o dashboard da categoria, mas só detalham os dados se tiverem acesso (visão por permissão) | Coupa | [Coupa: R32 Category Dashboard](https://success.coupa.com/Support/Releases/32/New_Features/BSM_Platform/Core/04_Categories) |
| Painel de spend por PO para quem não tem módulo de notas | Coupa | [Coupa: PO Spend Dashboards](https://success.coupa.com/Support/Releases/Old/23/New_Features/Power_Apps/Spend_Analysis/PO_Spend_Dashboards) |
| Painel principal com spend, saving, orçamentos e alerta quando o gasto passa de um limite | Coupa | [Coupa: Dashboards](https://success.coupa.com/Optimize/Drive_Your_Success/Measuring_Success/Dashboards) |
| Visão executiva de spend + avaliações de fragmentação de fornecedores, cauda, fornecedor único e prazo de pagamento | SAP Spend Control Tower | [SAP: Spend Analysis Dashboards](https://help.sap.com/doc/40d6c5c408ec4022a67aa79bb4aa4e75/2511/en-US/SpendAnalysisDashboards.pdf) |
| Spend por fornecedor, **comprador**, categoria e item | SAP Ariba | [SAP Learning: Ariba Spend Analysis](https://learning.sap.com/products/intelligent-spend-management/ariba/spend-analysis) |
| "Spend cube": quem comprou o quê de quem, base para dividir a responsabilidade pelo spend | Sievo | [Sievo: spend cube](https://sievo.com/blog/what-is-spend-cube-analysis) |
| KPIs mais usados: saving, compra fora da regra (maverick), spend sob gestão, tempo de ciclo do pedido | mercado | [Suplari: procurement KPIs](https://suplari.com/blog/procurement-kpis-in-spend-analysis), [Esker: maverick spend](https://esker.com/en-au/blog/source-to-pay/what-is-maverick-spend/) |
| Curva ABC: poucos itens ou fornecedores concentram a maior parte do valor; cada classe recebe um controle diferente | glossário | [Lightsource: ABC analysis](https://lightsource.ai/glossary/abc-analysis) |

**O que isso indica para o Nexo:**
1. Visão por comprador e por categoria com acesso por permissão é padrão de mercado (Coupa e Ariba). Confirma o pedido da reunião.
2. Cauda, fornecedor único e fragmentação aparecem como avaliações prontas na SAP e são baratas de calcular com o que temos.
3. Spend por PO, sem nota fiscal, é um caso previsto (Coupa). Começar pelas OCs é aceitável.
4. "Compra fora da regra" pode ser medida no Nexo como **compra sem cotação**.

---

## 8. Decisões em aberto

1. **Base do spend:** valor das OCs (o que a Sala de Comando usa hoje) ou das notas fiscais (Nexo Spend NF, como na Envu)? Proposta: **começar pelas OCs** e deixar as notas para uma fase 2.
2. **"Curva C"** = curva ABC de fornecedores por categoria (seção 3.2)? E os limites 80% e 95% servem?
3. **O que é a "área" do gestor:** categorias vinculadas, centro de custo ou grupo?
4. **Localidade:** qual campo usar?
5. **Board do time:** entra nesta versão? Com quais indicadores?
6. **Dados para o rascunho:** o `hmg` tem dados suficientes ou o protótipo precisa ler a produção (só leitura)?
7. **Onde mora:** substituir a Sala de Comando (8704) ou criar uma tela nova e manter a atual até a troca?

---

## 9. Próximos passos

1. Liberar o acesso do operador no `iagenticshmg` (hoje toda chamada volta "acesso revogado").
2. Ler as Tables e o 8704 e preencher as seções 2, 5 e 6.
3. Protótipo HTML local com dados reais (sem publicar na Desk), para a revisão.
4. Revisão com o Rodrigo e aprovação por escrito (Ronaldo e Rodrigo).
5. Changelog da entrega e commit na branch `Marcos`.
6. Construção na Desk: **outra tarefa**, depois da aprovação.

---

## 10. Aprovação

| Quem | Decisão | Data |
|---|---|---|
| Ronaldo Bueno | | |
| Rodrigo Costa | | |
