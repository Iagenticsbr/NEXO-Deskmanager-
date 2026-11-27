# Checklist de entrega · NexoSpend via NF

Plano mestre de produto em tarefas detalhadas. Cada tarefa entrega algo que o cliente vê ou uma regra que ele sente. Foco em **o que** e **como deve funcionar**; a forma técnica de implementar fica com quem executa.

Legenda de responsável sugerido: **G** = Gustavo (interface e jornada) · **J** = João (regras de dados, classificação, oportunidades) · **M** = Marcos (entradas de nota, automações, integrações NEXO). Estimativas em dias úteis.

---

## Visão das fases

| Fase | Entrega para o cliente | Tarefas | Marco de aceite |
|---|---|---|---|
| **0 · Definir** | Decisões fechadas, categorias, notas de exemplo e protótipo navegável | NF-001 a NF-005 | Ronaldo aprova protótipo e decisões |
| **1 · Recebe e classifica** | Envia notas, vê o banco de notas, o gasto por categoria e revisa classificações | NF-010 a NF-036 | Etapas 01 e 02 do vídeo funcionando com notas reais |
| **2 · Insights** | Recomendações priorizadas, manchete, detalhe com evidências e decisões | NF-040 a NF-049 | Etapa 03 do vídeo funcionando com notas reais |
| **3 · Automação e ação** | Notas entram sozinhas, recomendação vira RFQ/contrato, avisos e resumo | NF-050 a NF-066 | Cliente opera sem upload manual |
| **4 · Piloto** | Cliente real, 12 meses de notas, parâmetros calibrados | NF-070 a NF-074 | Primeira recomendação aceita pelo cliente piloto |

---

## Fase 0 · Definir

### NF-001 · Fechar as decisões de produto pendentes
- Bloco: Definições · Responsável: Ronaldo + J · Estimativa: 1
- Depende de: —
- História: Como time, queremos as decisões abertas fechadas para não construir duas vezes.
- Regras: decidir e registrar (1) país do KPI: fornecedor ou entidade compradora; (2) entrega futura conta no faturamento ou na entrega; (3) moeda de exibição padrão; (4) limite de "compra pequena"; (5) valor mínimo de oportunidade; (6) faixas de economia estimada por tipo (com o comercial); (7) limite de certeza para revisão.
- Pronto quando:
  - [ ] As 7 decisões estão escritas com responsável e data.
  - [ ] Cada decisão tem o valor padrão que vai em Configurações.

### NF-002 · Definir a árvore de categorias v1
- Bloco: Definições · Responsável: J + G · Estimativa: 2
- Depende de: —
- História: Como analista, quero categorias que façam sentido para compras para entender meu gasto.
- Regras: partir da taxonomia de fornecedores do NEXO; dois níveis; cobrir no mínimo as 10 categorias de `regras-de-negocio.md` 2.1; cada subcategoria com descrição de uma linha, exemplos de itens e códigos fiscais típicos (NCM/serviço).
- Pronto quando:
  - [ ] Árvore com categorias e subcategorias, descrição e exemplos.
  - [ ] Todas as 5 categorias da demo existem com o mesmo nome.
  - [ ] Teste de papel: 50 itens reais de notas classificados à mão sem sobrar item "sem categoria".

### NF-003 · Montar o conjunto de notas de exemplo
- Bloco: Definições · Responsável: J · Estimativa: 3
- Depende de: —
- História: Como time, queremos notas de exemplo com a resposta certa para testar cada regra.
- Regras: notas anonimizadas; cada uma com o resultado esperado (entra ou não no gasto, motivo, categoria por item, país, moeda).
- Pronto quando:
  - [ ] Pelo menos 40 notas cobrindo: compra comum, nota com 100+ itens, serviço (NFS-e), PDF sem XML, invoice em US$, importação, cancelada, cancelamento chegando depois, devolução, remessa, entrega futura (faturamento + entrega), duplicada (XML + PDF), outro CNPJ, fornecedor pessoa física, CNPJ com letras.
  - [ ] Cenário completo de 12 meses (~400 notas) que gera pelo menos 1 recomendação de cada tipo.
  - [ ] Gabarito de categoria para 200 itens.

### NF-004 · Prototipar as telas navegáveis
- Bloco: Interface · Responsável: G · Estimativa: 3
- Depende de: NF-002
- História: Como Ronaldo, quero navegar pelo produto antes de construir para validar a jornada.
- Regras: telas T1 a T7 de `interface.md`; linguagem visual do vídeo; dados do cenário de 12 meses; desktop e celular.
- Pronto quando:
  - [ ] Dá para percorrer a jornada F1 → F9 clicando.
  - [ ] Card de recomendação, KPIs e detalhe da nota idênticos em conteúdo ao vídeo.
  - [ ] Estados vazio, carregando e erro desenhados para T1, T2, T3 e T5.

### NF-005 · Validar o protótipo com o Ronaldo e um usuário de compras
- Bloco: Interface · Responsável: G · Estimativa: 1
- Depende de: NF-004
- História: Como time, queremos ouvir quem usa antes de construir.
- Pronto quando:
  - [ ] Sessão feita com pelo menos 1 pessoa de compras realizando 3 tarefas (achar o maior gasto, aceitar uma recomendação, corrigir uma categoria).
  - [ ] Ajustes registrados e aplicados ao protótipo.

---

## Fase 1 · Recebe e classifica

### NF-010 · Enviar notas por arquivo
- Bloco: Receber · Responsável: M · Estimativa: 2
- Depende de: NF-003
- História: Como analista ou fiscal, quero arrastar notas para o produto para começar a análise sem configurar nada.
- Regras: aceita XML, PDF, imagem e arquivo compactado, misturados; progresso por arquivo; resumo final.
- Pronto quando:
  - [ ] Envio de 200 arquivos de uma vez conclui com resumo "N novas · N já existiam · N com problema".
  - [ ] Arquivo que não é nota aparece como "não é nota fiscal", sem travar o lote.

### NF-011 · Ler NF-e (mercadoria)
- Bloco: Receber · Responsável: J · Estimativa: 3
- Depende de: NF-010
- História: Como cliente, quero que fornecedor, itens e valores da nota apareçam sem digitar nada.
- Regras: tudo de `regras-de-negocio.md` 1.2.
- Pronto quando:
  - [ ] Todas as NF-e do conjunto de exemplo têm fornecedor, itens e totais iguais ao gabarito.
  - [ ] Nota com 300 itens é lida completa.

### NF-012 · Ler NFS-e (serviço)
- Bloco: Receber · Responsável: J · Estimativa: 3
- Depende de: NF-010
- História: Como cliente, quero que notas de consultoria, recrutamento e serviços entrem como as de mercadoria.
- Regras: padrão nacional primeiro; municípios fora do padrão entram por PDF (NF-013).
- Pronto quando:
  - [ ] NFS-e do conjunto de exemplo com prestador, serviço, código do serviço e valor iguais ao gabarito.
  - [ ] NFS-e cancelada/substituída marcada corretamente.

### NF-013 · Ler PDF, imagem e invoice estrangeira
- Bloco: Receber · Responsável: M · Estimativa: 3
- Depende de: NF-011
- História: Como cliente, quero mandar o PDF quando não tenho o XML.
- Regras: leitura incerta vai para conferência humana antes de entrar no gasto; invoice guarda moeda e país.
- Pronto quando:
  - [ ] PDFs do conjunto de exemplo lidos com total correto em pelo menos 90% dos casos; os demais vão para conferência.
  - [ ] Tela de conferência permite corrigir os campos lidos e confirmar.
  - [ ] Invoice em US$ mostra moeda original e país do fornecedor.

### NF-014 · Conferir a nota e evitar duplicidade
- Bloco: Receber · Responsável: J · Estimativa: 2
- Depende de: NF-011
- História: Como gestor, quero confiar que cada nota foi contada uma vez e é do meu CNPJ.
- Regras: conferências de `regras-de-negocio.md` 1.3; PDF da mesma nota vira anexo; CNPJ com letras aceito.
- Pronto quando:
  - [ ] XML + PDF da mesma nota = 1 nota com 2 arquivos.
  - [ ] Nota de outro CNPJ vai para "Com problema" com o motivo.
  - [ ] Chave de acesso inválida é recusada; CNPJ alfanumérico válido é aceito.

### NF-015 · Decidir o que entra no gasto
- Bloco: Receber · Responsável: J · Estimativa: 2
- Depende de: NF-011
- História: Como gestor, quero que adiantamento, remessa, devolução e cancelada não inflem meu gasto.
- Regras: tabela de `regras-de-negocio.md` 1.4; motivo visível; decisão por item.
- Pronto quando:
  - [ ] Cada nota do conjunto de exemplo tem "entra/não entra" e motivo iguais ao gabarito.
  - [ ] Entrega futura conta uma vez só, conforme a decisão do NF-001.
  - [ ] Devolução abate a compra original quando ela existe.

### NF-016 · Tratar cancelamento que chega depois
- Bloco: Receber · Responsável: J · Estimativa: 1
- Depende de: NF-015
- História: Como gestor, quero que uma nota cancelada saia do gasto mesmo se já tinha entrado.
- Pronto quando:
  - [ ] Ao receber o cancelamento, a nota vira "Cancelada", sai dos KPIs e o histórico mostra quando.

### NF-017 · Cadastrar fornecedores automaticamente
- Bloco: Receber · Responsável: M · Estimativa: 2
- Depende de: NF-014
- História: Como analista, quero o fornecedor cadastrado com dados completos sem preencher nada.
- Regras: um fornecedor por documento; completa com dados públicos (razão social, atividade, porte, situação, cidade); estrangeiro por identificador ou nome + país; CPF mascarado.
- Pronto quando:
  - [ ] Fornecedor novo aparece com razão social e atividade preenchidas.
  - [ ] Mesmo fornecedor em 30 notas = 1 cadastro.
  - [ ] CPF nunca aparece completo em tela ou exportação.

### NF-018 · Converter moedas
- Bloco: Receber · Responsável: J · Estimativa: 1
- Depende de: NF-001, NF-013
- História: Como gestor de grupo internacional, quero ver todo o gasto numa moeda só.
- Regras: `regras-de-negocio.md` 2.4.
- Pronto quando:
  - [ ] Invoice em US$ mostra valor original, taxa e data; total do painel na moeda de exibição.
  - [ ] Trocar a moeda de exibição recalcula todos os valores.

### NF-020 · Banco de notas
- Bloco: Banco de notas · Responsável: G · Estimativa: 3
- Depende de: NF-011, NF-015
- História: Como analista, quero ver todas as notas, buscar e filtrar para confiar no que entrou.
- Regras: tela T3 de `interface.md` (abas, colunas, busca, contador, destaque de nova nota).
- Pronto quando:
  - [ ] Busca por fornecedor, número ou item retorna em até 2 segundos com 10 mil notas.
  - [ ] Abas Todas / Fora do gasto / Com problema / Canceladas com contadores corretos.
  - [ ] No celular a tabela vira lista de cartões.

### NF-021 · Detalhe da nota
- Bloco: Banco de notas · Responsável: G · Estimativa: 2
- Depende de: NF-020
- História: Como analista, quero abrir uma nota e ver tudo dela, como no cartão do vídeo.
- Regras: conteúdo de T3 › Detalhe da nota; categoria editável por item; arquivos para baixar; histórico.
- Pronto quando:
  - [ ] Nota mostra número, série, emitente, itens com valor e categoria, total, status, origens e histórico.
  - [ ] Trocar a categoria de um item ali reflete no painel.

### NF-022 · Notas com problema
- Bloco: Banco de notas · Responsável: G + M · Estimativa: 2
- Depende de: NF-014
- História: Como fiscal, quero ver o que não entrou e resolver em poucos cliques.
- Regras: fluxo F5 de `jornadas-e-fluxos.md`.
- Pronto quando:
  - [ ] Cada problema tem motivo em linguagem simples e as ações reenviar, corrigir, "não é nota" e forçar entrada (com justificativa e só para Fiscal/Admin).
  - [ ] Ação fica no histórico com quem fez.

### NF-030 · Classificar itens automaticamente
- Bloco: Classificação · Responsável: J · Estimativa: 3
- Depende de: NF-002, NF-017
- História: Como analista, quero cada item com categoria e subcategoria sem trabalho manual.
- Regras: ordem de decisão de `regras-de-negocio.md` 2.2; origem da classificação visível.
- Pronto quando:
  - [ ] No gabarito de 200 itens: pelo menos 85% classificados sem pessoa e, desses, pelo menos 90% corretos na subcategoria.
  - [ ] Itens com certeza abaixo do limite vão para Revisão.

### NF-031 · Aprender com correções
- Bloco: Classificação · Responsável: J · Estimativa: 2
- Depende de: NF-030
- História: Como analista, quero corrigir uma vez e nunca mais.
- Regras: correção humana nunca desfeita; "aplicar a todos iguais deste fornecedor" cria regra e reclassifica o passado.
- Pronto quando:
  - [ ] Depois de corrigir um item e aplicar a todos, as notas antigas e novas desse item vêm com a nova categoria.
  - [ ] Reprocessar a nota mantém a correção.

### NF-032 · Tela de Revisão
- Bloco: Classificação · Responsável: G · Estimativa: 2
- Depende de: NF-030
- História: Como analista, quero zerar a fila de revisão em minutos.
- Regras: tela T5; ordem por valor; aceitar em lote.
- Pronto quando:
  - [ ] 50 itens revisados em menos de 5 minutos no teste com usuário.
  - [ ] Contador do menu atualiza na hora.

### NF-033 · Definir país de cada gasto
- Bloco: Classificação · Responsável: J · Estimativa: 1
- Depende de: NF-001, NF-017
- História: Como gestor, quero saber de quais países vem meu gasto.
- Regras: `regras-de-negocio.md` 2.3.
- Pronto quando:
  - [ ] Notas nacionais, de importação e invoices do conjunto de exemplo com país igual ao gabarito.

### NF-034 · Calcular cadência de compra
- Bloco: Classificação · Responsável: J · Estimativa: 2
- Depende de: NF-030
- História: Como comprador, quero saber com que frequência compro de cada fornecedor e quando será a próxima.
- Regras: `regras-de-negocio.md` 2.5.
- Pronto quando:
  - [ ] Fornecedor com compras a cada ~30 dias aparece "Mensal" com próxima prevista.
  - [ ] Fornecedor com 2 compras aparece "Esporádica".

### NF-035 · Visão geral (painel de gasto)
- Bloco: Visão de gasto · Responsável: G · Estimativa: 3
- Depende de: NF-018, NF-030, NF-033
- História: Como gestor, quero em 5 segundos saber quanto gastei, com quem e em quê.
- Regras: tela T1 (sem a manchete e o top 3, que vêm na Fase 2); critério no subtítulo do gasto total; moeda e período sempre visíveis.
- Pronto quando:
  - [ ] Com o cenário de 12 meses, KPIs e barras batem com o cálculo de conferência.
  - [ ] Clique na barra → subcategoria → fornecedor → notas → nota.
  - [ ] Estados vazio, primeira carga e poucos dados funcionando.

### NF-036 · Fornecedores (lista e ficha)
- Bloco: Visão de gasto · Responsável: G · Estimativa: 2
- Depende de: NF-034, NF-035
- História: Como comprador, quero a ficha de um fornecedor com tudo que compro dele.
- Regras: tela T4; campos "tem contrato" e "estratégico/fonte única" editáveis.
- Pronto quando:
  - [ ] Ficha mostra gasto, evolução mensal, categorias, cadência, notas e recomendações ligadas.
  - [ ] Marcar "tem contrato" fica salvo e aparece na lista.

**Marco da Fase 1:** etapas 01 e 02 do vídeo reproduzidas com as notas reais do cenário de 12 meses, e exportação da visão atual em planilha.

---

## Fase 2 · Insights

### NF-040 · Detectar "Contrato de fornecimento" e "Formalizar serviço"
- Bloco: Recomendações · Responsável: J · Estimativa: 2
- Depende de: NF-034, NF-036
- História: Como analista, quero saber quais fornecedores recorrentes precisam de contrato.
- Regras: `regras-de-negocio.md` 3.2; fornecedor com contrato não entra.
- Pronto quando:
  - [ ] No cenário de exemplo aparecem as recomendações esperadas no gabarito, com o endereçável certo.
  - [ ] Marcar "tem contrato" no fornecedor remove a recomendação.

### NF-041 · Detectar "Consolidar compras pequenas" e "Consolidar fornecedores"
- Bloco: Recomendações · Responsável: J · Estimativa: 2
- Depende de: NF-034
- Pronto quando:
  - [ ] Cenário com 15 notas abaixo do limite de 4 fornecedores em material de escritório gera "Consolidar compras pequenas".
  - [ ] Subcategoria com 4 fornecedores e líder com 40% gera "Consolidar fornecedores".

### NF-042 · Detectar "Diferença de preço" e "Renegociar por volume"
- Bloco: Recomendações · Responsável: J · Estimativa: 2
- Depende de: NF-031
- Pronto quando:
  - [ ] Mesmo item comprado 5 vezes com variação de 22% gera recomendação com economia calculada igual à conferência manual.
  - [ ] Fornecedor com gasto 40% maior que o período anterior gera "Renegociar por volume".

### NF-043 · Score, prioridade e ordenação
- Bloco: Recomendações · Responsável: J · Estimativa: 2
- Depende de: NF-040, NF-041, NF-042
- História: Como analista, quero a lista na ordem do que vale mais a pena.
- Regras: `regras-de-negocio.md` 3.4; cada fator explicado em frase simples.
- Pronto quando:
  - [ ] Caso da demo (contrato, maior gasto, mensal, fornecedor único) fica entre 85 e 90.
  - [ ] Prioridade ALTA/MÉDIA/BAIXA conforme faixas; empate desempata pelo endereçável.

### NF-044 · Manchete "Oportunidade mapeada"
- Bloco: Recomendações · Responsável: J + G · Estimativa: 1
- Depende de: NF-043
- Regras: `regras-de-negocio.md` 3.3; sem contar item duas vezes; moeda e período.
- Pronto quando:
  - [ ] Item presente em duas recomendações conta uma vez no total.
  - [ ] Manchete aparece na Visão geral e em Recomendações.

### NF-045 · Texto da recomendação
- Bloco: Recomendações · Responsável: M · Estimativa: 2
- Depende de: NF-043
- História: Como gestor, quero cada recomendação escrita de forma clara, como no vídeo.
- Regras: `regras-de-negocio.md` 3.6; nenhum número inventado.
- Pronto quando:
  - [ ] 20 recomendações do cenário revisadas pelo Ronaldo: título, ação e por quê aprovados.
  - [ ] Texto com número inexistente nos dados é trocado pelo texto-modelo.

### NF-046 · Economia estimada com premissa
- Bloco: Recomendações · Responsável: J · Estimativa: 1
- Depende de: NF-001, NF-043
- Pronto quando:
  - [ ] Cada recomendação mostra faixa e premissa; "Diferença de preço" mostra valor calculado.
  - [ ] Mudar a premissa em Configurações atualiza as faixas.

### NF-047 · Tela Recomendações de sourcing
- Bloco: Recomendações · Responsável: G · Estimativa: 3
- Depende de: NF-043, NF-044, NF-045
- Regras: tela T2 (card, filtros, grade, "ordenadas por score").
- Pronto quando:
  - [ ] Card com selo, título, ação, barra do score, endereçável, status e responsável igual ao protótipo.
  - [ ] Filtros por prioridade, tipo, categoria, status e responsável funcionando.
  - [ ] Comprador vê só as recomendações das suas categorias.

### NF-048 · Detalhe da recomendação e decisões
- Bloco: Recomendações · Responsável: G · Estimativa: 3
- Depende de: NF-047
- História: Como analista, quero ver a evidência e decidir na mesma tela.
- Regras: conteúdo de T2 › Detalhe; fluxo F9; descarte com motivo obrigatório; histórico.
- Pronto quando:
  - [ ] Detalhe mostra fatores do score, endereçável, economia, gráfico no tempo, fornecedores, itens e notas.
  - [ ] Aceitar, atribuir, adiar e descartar mudam o status e ficam no histórico.
  - [ ] Descartar com "já tem contrato" marca o fornecedor como contratado.

### NF-049 · Manter recomendações atualizadas
- Bloco: Recomendações · Responsável: J · Estimativa: 2
- Depende de: NF-048
- Regras: fluxo F10; status do usuário preservado; descartada só volta se crescer 50%+.
- Pronto quando:
  - [ ] Entrar 20 notas novas atualiza números sem duplicar recomendação.
  - [ ] Descartada que cresce 60% volta com o aviso do motivo.
  - [ ] Nota cancelada que sustentava recomendação reduz o endereçável.

**Marco da Fase 2:** etapa 03 do vídeo reproduzida com o cenário de 12 meses: manchete, cards ordenados por score e decisão registrada.

---

## Fase 3 · Automação e ação

### NF-050 · Receber notas por e-mail
- Bloco: Receber · Responsável: M · Estimativa: 3
- Depende de: NF-014
- História: Como fiscal, quero encaminhar ou pedir ao fornecedor que mande a nota para um e-mail e ela entrar sozinha.
- Pronto quando:
  - [ ] E-mail com XML e PDF anexos gera 1 nota com origem "E-mail".
  - [ ] E-mail sem nota é ignorado e listado num registro de entradas.

### NF-051 · Buscar automaticamente as notas emitidas contra o CNPJ
- Bloco: Receber · Responsável: M · Estimativa: 5 (dividir em: autorização do certificado no onboarding · busca periódica · registro da ciência da operação)
- Depende de: NF-014, NF-060
- História: Como fiscal, quero que toda NF-e emitida contra minha empresa entre sem eu fazer nada.
- Regras: busca por CNPJ comprador; ciência da operação registrada para obter a nota completa (explicado e configurável); respeitar os limites de consulta da SEFAZ.
- Pronto quando:
  - [ ] Nota emitida contra o CNPJ de teste aparece no banco com origem "Busca automática".
  - [ ] Tela de Configurações mostra status, última busca e erros em linguagem simples.

### NF-052 · Buscar NFS-e no ambiente nacional
- Bloco: Receber · Responsável: M · Estimativa: 3
- Depende de: NF-012
- Pronto quando:
  - [ ] NFS-e recebida no ambiente nacional entra com origem "Busca automática".
  - [ ] Município não aderente aparece listado com orientação para usar e-mail/upload.

### NF-053 · Receber notas do ERP
- Bloco: Receber · Responsável: M · Estimativa: 2
- Depende de: NF-014
- Pronto quando:
  - [ ] Notas enviadas pelo ERP entram com origem "ERP" e sem duplicar as que vieram por outro caminho.

### NF-055 · Aceitar recomendação e abrir RFQ
- Bloco: Ação no NEXO · Responsável: M · Estimativa: 3
- Depende de: NF-048
- História: Como comprador, quero abrir a cotação a partir da recomendação sem redigitar nada.
- Regras: RC/RFQ no módulo Compras com itens, quantidades históricas e fornecedores do escopo; recomendação vai para "Em execução"; quando a RFQ fecha, "Concluída".
- Pronto quando:
  - [ ] RFQ criada com itens e fornecedores iguais ao escopo da recomendação.
  - [ ] Status da recomendação acompanha o status da RFQ.

### NF-056 · Aceitar recomendação e abrir contrato
- Bloco: Ação no NEXO · Responsável: M · Estimativa: 2
- Depende de: NF-048
- Pronto quando:
  - [ ] Rascunho de contrato criado com fornecedor, escopo e volume anual de referência.
  - [ ] Contrato fechado marca o fornecedor como "tem contrato".

### NF-057 · Economia realizada
- Bloco: Ação no NEXO · Responsável: J + G · Estimativa: 3
- Depende de: NF-055, NF-056
- História: Como gestor, quero saber quanto economizei com cada ação.
- Regras: fluxo F12; compara gasto do escopo antes × depois; usuário informa condição negociada.
- Pronto quando:
  - [ ] Recomendação concluída mostra economia realizada e o total aparece na Visão geral.

### NF-060 · Onboarding em 4 passos
- Bloco: Configuração · Responsável: G · Estimativa: 3
- Depende de: NF-010
- Regras: tela T7 e fluxo F1; passos podem ser pulados e retomados; tela de progresso da primeira carga.
- Pronto quando:
  - [ ] Novo cliente sai do zero até o painel em uma sessão, sem ajuda do time.
  - [ ] Progresso da primeira carga atualiza ao vivo.

### NF-061 · Configurações
- Bloco: Configuração · Responsável: G · Estimativa: 3
- Depende de: NF-001
- Regras: tela T6; tudo marcado como "(ajustável)" em `regras-de-negocio.md` editável aqui.
- Pronto quando:
  - [ ] Mudar moeda, período, limites e pesos reflete no painel e nas recomendações.
  - [ ] Só Admin acessa.

### NF-062 · Usuários, perfis e categorias do comprador
- Bloco: Configuração · Responsável: G + M · Estimativa: 2
- Depende de: NF-061
- Regras: matriz de permissão de `jornadas-e-fluxos.md` 1.
- Pronto quando:
  - [ ] Cada perfil vê e faz só o que a matriz permite (testar acesso direto por link também).
  - [ ] Comprador sem categoria vê o aviso pedindo atribuição.

### NF-063 · Gestão de categorias pelo cliente
- Bloco: Configuração · Responsável: G · Estimativa: 2
- Depende de: NF-031
- Pronto quando:
  - [ ] Renomear, ocultar e criar subcategoria funciona sem perder classificações.
  - [ ] Regras criadas por correção aparecem listadas e podem ser desativadas.

### NF-065 · Avisos
- Bloco: Avisos · Responsável: M · Estimativa: 2
- Depende de: NF-049, NF-062
- Regras: tabela de avisos do fluxo F11; no NEXO e por e-mail.
- Pronto quando:
  - [ ] Nova recomendação ALTA avisa gestor, analista e comprador da categoria.
  - [ ] Cancelamento que afeta recomendação aceita avisa o responsável.
  - [ ] Usuário consegue desligar cada aviso.

### NF-066 · Resumo periódico do gestor
- Bloco: Avisos · Responsável: M + G · Estimativa: 2
- Depende de: NF-065
- Pronto quando:
  - [ ] Resumo semanal ou mensal com gasto, variação, novas oportunidades e economia em andamento, com links para o produto.

---

## Fase 4 · Piloto e lançamento

### NF-070 · Carga do cliente piloto
- Bloco: Piloto · Responsável: J · Estimativa: 3
- Depende de: Fases 1 e 2
- Pronto quando:
  - [ ] 12 meses de notas reais processados; relatório de quantas entraram, ficaram fora e com problema.

### NF-071 · Calibrar parâmetros com o cliente
- Bloco: Piloto · Responsável: J + Ronaldo · Estimativa: 2
- Depende de: NF-070
- Pronto quando:
  - [ ] Limites, pesos do score e premissas revisados com o cliente e registrados.
  - [ ] Cliente concorda com a ordem das 5 primeiras recomendações.

### NF-072 · Homologação com usuários do cliente
- Bloco: Piloto · Responsável: G · Estimativa: 2
- Depende de: NF-071
- Pronto quando:
  - [ ] Roteiro F1 → F9 executado pelo cliente; problemas classificados e os bloqueantes corrigidos.

### NF-073 · Manual, playbook e vídeo com dados reais anonimizados
- Bloco: Piloto · Responsável: G · Estimativa: 2
- Depende de: NF-072
- Pronto quando:
  - [ ] Manual do usuário por perfil, playbook comercial e vídeo de 30 s no estilo do atual com números do piloto.
  - [ ] Inconsistências da demo atual (42 × 43 notas, "$216k" sem moeda/período) corrigidas no novo material.

### NF-074 · Lista de lançamento
- Bloco: Piloto · Responsável: M · Estimativa: 1
- Depende de: NF-072
- Pronto quando:
  - [ ] Checklist de lançamento assinado: entradas ligadas, perfis conferidos, avisos testados, suporte definido.

---

## Caminho crítico

`NF-001/002/003 → NF-011 → NF-014/015 → NF-030 → NF-034 → NF-040/041/042 → NF-043 → NF-047/048 → NF-070 → NF-071`

## Carga por pessoa (estimativa)

| Pessoa | Fase 0 | Fase 1 | Fase 2 | Fase 3 | Fase 4 | Total |
|---|---|---|---|---|---|---|
| Gustavo (interface/jornada) | 6 | 14 | 7 | 15 | 4 | ~46 dias |
| João (regras/dados) | 6 | 20 | 12 | 3 | 5 | ~46 dias |
| Marcos (entradas/integrações) | — | 9 | 2 | 24 | 1 | ~36 dias |

Tarefas em dupla contam para os dois. Com 3 pessoas em paralelo, a ordem de grandeza é de 9 a 10 semanas até o piloto; Marcos tem folga nas Fases 1–2 e pode adiantar NF-050/NF-053 ou apoiar João.

## Riscos

| Risco | Efeito | Mitigação |
|---|---|---|
| Cliente piloto sem notas de 12 meses organizadas | Recomendações fracas na primeira impressão | Começar a busca automática cedo e aceitar ZIP do ERP |
| Autorização do certificado da empresa demora | Sem entrada automática de NF-e | Onboarding segue com e-mail/upload; certificado como passo pendente |
| Municípios fora do padrão nacional de NFS-e | Serviço (consultoria, recrutamento) incompleto | PDF + conferência; listar municípios afetados |
| Categorias não batem com o jeito do cliente | Desconfiança no painel | Taxonomia editável e revisão guiada na primeira semana |
| Premissas de economia sem base | Número contestado em reunião | Sempre exibir premissa; calibrar no piloto |

## Decisões pendentes (dono: Ronaldo)

1. País do KPI: fornecedor ou entidade compradora.
2. Entrega futura: contar no faturamento ou na entrega.
3. Moeda de exibição padrão (a demo usa US$).
4. Limite de compra pequena e valor mínimo de oportunidade.
5. Faixas de economia estimada por tipo.
6. Cliente piloto e data de início.
7. Registrar ciência da operação automaticamente na busca de NF-e (sim/não por padrão).
