# Jornadas e fluxos · NexoSpend via NF

Como o cliente vive o produto, do primeiro dia ao uso contínuo. Cada fluxo tem gatilho, passos, resultado e o que pode dar errado.

---

## 1. Perfis de usuário

| Perfil | Quem é | O que quer do produto | O que faz |
|---|---|---|---|
| **Gestor de compras** (CPO, diretor, gerente) | Dono do orçamento de compras | Saber onde está o dinheiro e onde economizar, sem planilha | Vê o painel e a manchete, define prioridades, aprova ações |
| **Analista de compras / sourcing** | Quem trabalha as oportunidades | Lista priorizada com evidência pronta | Revisa classificação, analisa e aceita/descarta recomendações, abre RFQ |
| **Comprador de categoria** | Responsável por uma ou mais categorias | Ver só o que é dele e agir rápido | Recebe oportunidades da categoria, abre RFQ/contrato |
| **Fiscal / financeiro** | Quem já recebe e guarda as notas | Não ter trabalho extra | Conecta as entradas de nota, resolve notas com problema |
| **Administrador do cliente** | TI ou controladoria | Configurar uma vez e esquecer | Cadastra CNPJs, entradas, moeda, usuários, categorias |
| **Implantação IAgentics** | Time da IAgentics | Cliente com valor na primeira semana | Faz o onboarding, a primeira carga e a calibração |

Matriz de permissão:

| Ação | Gestor | Analista | Comprador | Fiscal | Admin |
|---|---|---|---|---|---|
| Ver painel e banco de notas | todas | todas | só suas categorias | todas | todas |
| Enviar notas / resolver nota com problema | — | sim | — | sim | sim |
| Revisar classificação | sim | sim | suas categorias | — | sim |
| Aceitar / descartar recomendação | sim | sim | suas categorias | — | — |
| Abrir RFQ ou contrato | sim | sim | suas categorias | — | — |
| Configurações, usuários, categorias | — | — | — | — | sim |

---

## 2. Jornada do cliente (visão de ponta a ponta)

| Fase | Momento | O cliente sente | O produto entrega | Indicador de sucesso |
|---|---|---|---|---|
| 1. Começo | Contratou o módulo | "Vai dar trabalho?" | Onboarding guiado em 4 passos | Configuração concluída em 1 dia |
| 2. Conectar | Liga as entradas de nota | "Minhas notas vão entrar sozinhas?" | E-mail dedicado, busca automática por CNPJ, upload em lote | 1ª nota recebida em minutos |
| 3. Primeira carga | Envia 12 meses de histórico | "Quanto tempo leva?" | Barra de progresso, contagem ao vivo no banco de notas | Histórico processado no mesmo dia |
| 4. Primeiro valor | Abre o painel | "Uau, é isso que eu gasto" | KPIs, gasto por categoria, manchete "Oportunidade mapeada" | Manchete visível na 1ª sessão |
| 5. Ajuste | Revisa o que o produto não teve certeza | "Ele está entendendo meu negócio?" | Fila de revisão curta, aprende com cada correção | Fila zerada; menos revisões a cada mês |
| 6. Decisão | Trabalha as recomendações | "Por onde começo?" | Cards ordenados por score, com evidência | 1ª recomendação aceita na 1ª semana |
| 7. Ação | Aceita e executa | "E agora?" | Abre RFQ ou contrato no NEXO já preenchido | RFQ aberta sem redigitar |
| 8. Rotina | Novas notas chegam todo dia | "Está sempre atualizado?" | Recomendações recalculadas, alertas e resumo periódico | Uso semanal pelo analista |
| 9. Resultado | Mede o que economizou | "Valeu a pena?" | Antes × depois do gasto no escopo da ação | Economia registrada por recomendação |

---

## 3. Fluxos

### F1 · Onboarding e primeira carga
**Gatilho:** módulo habilitado para o cliente.
1. Admin entra e vê o assistente "Configure o NexoSpend em 4 passos".
2. **Empresas:** cadastra os CNPJs compradores (matriz e filiais) e, se for grupo, as entidades e países.
3. **Entradas de nota:** escolhe uma ou mais: e-mail dedicado (o produto mostra o endereço para copiar), busca automática das notas emitidas contra o CNPJ (exige autorizar o certificado da empresa), integração com ERP, upload manual.
4. **Preferências:** moeda de exibição, período padrão de análise (12 meses), limite de "compra pequena".
5. **Usuários:** convida pessoas e define perfis/categorias.
6. Produto sugere: "Envie os últimos 12 meses de notas para a primeira análise". Upload em lote (arquivo compactado aceito).
7. Tela de progresso: recebidas, processadas, no gasto, fora do gasto, com problema, aguardando revisão. Atualiza ao vivo.
8. Ao terminar, aviso "Sua primeira análise está pronta" com link para o painel.

**Resultado:** painel e recomendações disponíveis.
**Pode dar errado:** arquivos que não são nota (ignorados e listados), notas de outro CNPJ (recusadas com motivo), certificado não autorizado (passo fica pendente, demais seguem).

### F2 · Enviar notas manualmente
**Gatilho:** usuário clica "Enviar notas" (no banco de notas ou arrastando arquivos para a tela).
1. Seleciona arquivos (XML, PDF, imagem, compactado). Pode misturar.
2. Produto confirma "N arquivos recebidos" e mostra cada um entrando com status.
3. Se um PDF e um XML são da mesma nota, vira uma nota só (o PDF fica anexado).
4. Resumo final: "12 notas novas · 3 já existiam · 1 com problema".

### F3 · Entrada automática
**Gatilho:** nova nota emitida contra o CNPJ, e-mail recebido na caixa dedicada ou envio do ERP.
1. Nota entra sem ação do usuário e aparece no banco de notas com a origem (E-mail, Busca automática, ERP, Upload).
2. Na busca automática, o produto registra a **ciência da operação** para conseguir a nota completa; isso é configurável e explicado no onboarding.
3. Mesma nota por dois caminhos = uma nota só, com as duas origens registradas.

### F4 · O caminho de uma nota (visível ao usuário)
`Recebida → Processando → No gasto | Fora do gasto (motivo) | Aguardando revisão | Com problema`

1. **Leitura:** fornecedor, itens, quantidades, valores, impostos, data, número, série.
2. **Conferência:** é uma nota válida, para um CNPJ do cliente, sem duplicidade, autorizada, com totais coerentes.
3. **Entra ou não no gasto:** compra e serviço entram; adiantamento, remessa, devolução e cancelada ficam fora, com o motivo.
4. **Cadastro:** fornecedor novo é criado e enriquecido com dados públicos (razão social, atividade, cidade); itens ficam ligados à nota e ao fornecedor.
5. **Classificação:** categoria, subcategoria, país e moeda de cada item. Sem certeza → "Aguardando revisão".
6. **Atualização:** painel, cadências e recomendações são recalculados.

### F5 · Nota com problema
**Gatilho:** a nota não pôde ser lida ou conferida.
1. Aparece na aba "Notas com problema" com motivo em linguagem simples ("Arquivo ilegível", "Nota de outro CNPJ", "Total não confere com os itens").
2. Ações: reenviar arquivo, corrigir dado extraído (só em nota de PDF), marcar como "não é nota", forçar entrada com justificativa (perfil Fiscal/Admin).
3. Tudo registrado no histórico da nota.

### F6 · Nota cancelada depois
**Gatilho:** chega o cancelamento de uma nota que já estava no gasto.
1. Nota passa para "Cancelada", sai do gasto, KPIs e recomendações são recalculados.
2. Se ela sustentava uma recomendação aceita, o responsável é avisado: "O gasto endereçável de <recomendação> caiu de X para Y".

### F7 · Revisar classificação
**Gatilho:** itens com baixa certeza ou usuário discorda de uma classificação.
1. Fila "Revisão" mostra item, fornecedor, valor, sugestão do produto, 2 alternativas e por que sugeriu.
2. Ações: **Aceitar**, **Trocar** (busca de categoria), **Aplicar a todos os itens iguais deste fornecedor** (vira regra).
3. Itens de maior valor aparecem primeiro. Atalho para aceitar em lote quando a sugestão é a mesma.
4. Correção reflete na hora no painel e nas recomendações.
5. Também é possível corrigir a partir de qualquer lugar onde o item aparece (detalhe da nota, drill do painel).

### F8 · Explorar o gasto
**Gatilho:** usuário abre o painel.
1. Escolhe período e filtros (categoria, fornecedor, país, entidade, origem).
2. Vê KPIs e gasto por categoria; clica numa barra → subcategorias → fornecedores → notas → nota.
3. Ficha do fornecedor: gasto no período, evolução mensal, categorias, cadência, notas, recomendações ligadas, se tem contrato.
4. Exporta a visão atual (planilha) com os filtros aplicados.

### F9 · Trabalhar uma recomendação
**Gatilho:** usuário abre "Recomendações de sourcing" ou recebe alerta.
1. Lista ordenada por score com a manchete no topo. Filtros: prioridade, tipo, categoria, status, responsável.
2. Abre um card → detalhe: o que fazer, por que, gasto endereçável, economia estimada com premissa, gráfico de compras no tempo, fornecedores e itens envolvidos, lista de notas.
3. Decide:
   - **Aceitar** → escolhe o próximo passo: **Abrir RFQ** (itens e fornecedores do escopo já preenchidos no módulo Compras) ou **Abrir contrato** (módulo Contratos) ou **Vou tratar fora do NEXO** (registra).
   - **Atribuir** a um comprador.
   - **Adiar** até uma data.
   - **Descartar** com motivo (já tem contrato, fornecedor estratégico, sem alternativa, valor irrelevante, outro). O motivo melhora as próximas recomendações (ex.: "já tem contrato" marca o fornecedor como contratado).
4. Status visível no card: Nova, Em análise, Aceita, Em execução, Concluída, Adiada, Descartada.

### F10 · Recomendações sempre atualizadas
**Gatilho:** novas notas, correções ou mudança de período.
1. Recomendação existente tem os números atualizados; não duplica.
2. Recomendação descartada não volta, exceto se o gasto endereçável crescer muito (aviso "voltou porque cresceu X%").
3. Recomendação que deixa de fazer sentido (gasto caiu abaixo do mínimo) sai da lista ativa e fica no histórico.

### F11 · Avisos e resumo
| Aviso | Para quem | Quando |
|---|---|---|
| Nova recomendação de prioridade ALTA | Gestor, analista, comprador da categoria | Na hora |
| Fila de revisão acima de N itens | Analista | Diário |
| Notas com problema | Fiscal | Diário |
| Nota cancelada afetou recomendação aceita | Responsável | Na hora |
| Resumo do período (gasto, variação, novas oportunidades, economia em andamento) | Gestor | Semanal ou mensal (escolha do usuário) |

Canais: dentro do NEXO e e-mail; WhatsApp/Teams como evolução.

### F12 · Medir o resultado
**Gatilho:** recomendação em execução/concluída.
1. Usuário informa o resultado (preço/condição negociada ou contrato fechado).
2. Produto compara o gasto do escopo antes e depois e mostra **economia realizada** por recomendação e no total.

---

## 4. Casos de borda que o produto precisa tratar

| Caso | Comportamento esperado |
|---|---|
| Mesma nota por e-mail, upload e busca automática | Uma nota, três origens registradas |
| PDF chega antes do XML | Nota criada pelo PDF; quando o XML chega, os dados do XML prevalecem e o PDF fica anexado |
| Nota cancelada após entrar no gasto | Sai do gasto, recalcula, avisa se afetou recomendação aceita |
| Venda para entrega futura (faturamento + entrega) | Conta uma vez só; a outra aparece como "fora do gasto · adiantamento" |
| Devolução de uma compra | Abate da compra original quando ela está no banco |
| Nota de outro CNPJ (não é do cliente) | Recusada com motivo |
| Fornecedor estrangeiro / invoice em outra moeda | Fornecedor com país; valor na moeda original e convertido |
| Fornecedor pessoa física | CPF mascarado em toda a interface |
| CNPJ com letras (novo formato) | Aceito normalmente |
| Nota com 300 itens | Abre paginada, sem travar |
| Fornecedor que já tem contrato | Não gera "Contrato de fornecimento"; pode gerar "Dispersão de preço" |
| Usuário corrige categoria e depois reprocessa a nota | Correção mantida |
| Período sem dados suficientes | Painel mostra o que tem e explica: "Recomendações aparecem a partir de N notas" |
| Comprador sem categoria atribuída | Vê aviso pedindo ao admin para atribuir |
