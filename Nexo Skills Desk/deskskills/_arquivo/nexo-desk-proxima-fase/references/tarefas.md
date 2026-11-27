# Cartões das 32 tarefas

Em ordem de execução. Cada cartão é o conteúdo da issue no Linear (projeto Nexo Desk), revisado em 25/09/2026. O escopo de cada tarefa é exatamente o "Como fazer" e o "Pronto quando".

## Onda 1 · Cotação com o fornecedor

### 1. IAG-39 · Títulos das mensagens de confirmação da RC

- **Área:** Front · **Criticidade:** Baixa · **Dificuldade:** 1 (trivial) · **Esforço com IA:** 1 h
- **Entrega (Linear):** 28/09 · **Cenário conservador:** 28/09
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-39

**Objetivo:** deixar claro para o usuário o que acabou de acontecer com a requisição.

**Decisão (18/09):** o título da confirmação de criação passa a ser "Requisição de compras criada com sucesso".

**Como fazer:**
1. Trocar o título da confirmação de criação.
2. Padronizar os demais alertas da RC: "Requisição de compras aprovada", "Requisição de compras reprovada" (com o motivo) e "Requisição de compras atualizada".
3. Corrigir a grafia ("Resquisição" → "Requisição").
4. Centralizar os textos num arquivo/tabela de mensagens, para não ficarem espalhados.

**Pronto quando:**
- [ ] Criar, aprovar, reprovar e editar uma RC exibem os títulos acima, sem erro de grafia.

---

### 2. IAG-180 · Instruir o fornecedor a responder direto ao comprador

- **Área:** E-mail · **Criticidade:** Média · **Dificuldade:** 1 (trivial) · **Esforço com IA:** 1 h
- **Entrega (Linear):** 28/09 · **Cenário conservador:** 28/09
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-180

**Objetivo:** o fornecedor sabe como falar com o comprador durante a negociação.

**Decisão (18/09):** os templates de e-mail trazem instrução explícita para o fornecedor responder direto ao e-mail. A cópia oculta para o gerenciador de atendimento continua capturando as respostas.

**Como fazer:**
1. Incluir nos templates de convite e de negociação um bloco fixo: "Para falar com o comprador, basta responder a este e-mail."
2. Conferir que o Reply-To aponta para o endereço que o gerenciador captura (com o comprador em cópia, se for o caso).
3. Garantir que o bloco apareça também nos templates gerados pela MIA (IAG-41).
4. Testar a resposta de ponta a ponta: o fornecedor responde e a mensagem aparece no histórico da negociação.

**Pronto quando:**
- [ ] Todo e-mail enviado ao fornecedor contém a instrução.
- [ ] A resposta dele chega ao histórico da RFQ.

---

### 3. IAG-29 · Remover 'Número de cotações' da abertura da RC

- **Área:** RC · **Criticidade:** Média · **Dificuldade:** 2 (simples) · **Esforço com IA:** 2,5 h
- **Entrega (Linear):** 28/09 · **Cenário conservador:** 29/09
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-29

**Objetivo:** tirar do solicitante uma decisão que não é dele. O número de cotações é regra da política de compras, não campo da RC.

**Decisão (18/09):** o número de cotações deixa de ser campo manual obrigatório na RC e vira regra da política, por faixa de valor. A justificativa continua na tela, mas não é obrigatória.

**Como fazer:**
1. Remover o campo "Número de cotações" do formulário de abertura da RC (front e validação no back).
2. Tornar o campo "Justificativa" opcional.
3. Verificar se alguma etapa posterior (RFQ, alçada) lê o campo removido e ajustar para não quebrar.
4. Registrar como follow-up a regra "mínimo de cotações por faixa de valor" na configuração de políticas.

**Pronto quando:**
- [ ] A RC é criada sem o campo de número de cotações e sem justificativa preenchida.
- [ ] Nenhuma tela seguinte quebra por falta do campo.

---

### 4. IAG-179 · Botões de atualizar nas telas sem recarga

- **Área:** Front · **Criticidade:** Média · **Dificuldade:** 2 (simples) · **Esforço com IA:** 2 h
- **Entrega (Linear):** 29/09 · **Cenário conservador:** 29/09
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-179

**Objetivo:** parar de depender de F5 para ver dados novos. No teste de 18/09, elementos HTML não carregaram e exigiram recarregar a página.

**Como fazer:**
1. Telas afetadas: listagem de RCs, aprovação, kanban de RFQ, propostas e negociação por e-mail.
2. Adicionar o botão "Atualizar", que recarrega só os dados da tela (sem refresh completo) e mostra o horário da última atualização.
3. Investigar a causa dos erros de carregamento vistos no teste (componente que falha em silêncio) e corrigir, ou abrir issue separada.
4. Avaliar atualização automática periódica nas telas de propostas e negociação.

**Pronto quando:**
- [ ] Todas as telas levantadas têm botão de atualizar, e os dados novos aparecem sem F5.

---

### 5. IAG-42 · Prazos, templates e SMTP dentro de cada RFQ

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 6 h
- **Entrega (Linear):** 30/09 · **Cenário conservador:** 01/10
- **Depende de:** nada · **Destrava:** IAG-172, IAG-177, IAG-41
- **Linear:** https://linear.app/iagentics/issue/IAG-42

**Objetivo:** cada concorrência tem regras próprias; configuração global não serve para todas.

**Decisão (18/09):** parâmetros e prazos de concorrência, templates e SMTP ficam dentro de cada evento de RFQ.

**Como fazer:**
1. Levantar tudo que hoje está na tela global de configuração de RFQ: prazos, template de convite e de negociação, remetente e SMTP, lembretes.
2. Mover esses campos para a etapa de Setup da RFQ, com valores padrão pré-preenchidos a partir de um perfil da empresa.
3. Gravar a configuração no registro da RFQ (snapshot), para que alterar o padrão não mude RFQs já abertas.
4. Manter na tela global apenas os valores padrão e a lista de SMTPs cadastrados.

**Pronto quando:**
- [ ] Duas RFQs abertas no mesmo dia podem ter prazo e template diferentes.
- [ ] Mudar o padrão global não altera RFQs em andamento.

---

### 6. IAG-172 · Tela de Setup da RFQ (formulário customizável)

- **Área:** RFQ · **Criticidade:** Crítica · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 10 h
- **Entrega (Linear):** 01/10 · **Cenário conservador:** 05/10
- **Depende de:** IAG-42 · **Destrava:** IAG-46, IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-172

**Objetivo:** o comprador decide, evento a evento, o que cada fornecedor precisa preencher.

**Decisão (18/09):** tela de setup entre a RC e o convite de fornecedores. Campos editáveis, organizados em cabeçalho e linhas (tabela). Condições de pagamento viram lista suspensa configurada pelo comprador.

**Como fazer:**
1. Criar a etapa "RFQ / Setup" com três blocos: campos do cabeçalho, colunas por linha e configurações do evento (prazos e template, ver IAG-42).
2. Oferecer modelos-base:
   - Material: preço unitário, moeda, prazo de entrega, NCM, ICMS, PIS, COFINS, CBS e IBS.
   - Serviço (valor fixo): valor global e escopo.
   - Serviço (por hora): valor-hora por nível (Júnior, Pleno, Sênior) e horas estimadas.
   - Compra recorrente: acrescentar o lead time.
3. Permitir adicionar, remover, reordenar e marcar campos como obrigatórios.
4. Permitir variar os campos por fornecedor quando necessário.
5. Condições de pagamento em lista suspensa, com opções definidas pelo comprador.
6. Salvar o formulário como template reutilizável.

**Pronto quando:**
- [ ] O comprador monta um formulário de serviço por hora e o fornecedor recebe exatamente esses campos.
- [ ] Um template salvo pode ser reaplicado em outra RFQ.

---

### 7. IAG-46 · Formulário do fornecedor: cabeçalho + tabela e envio parcial

- **Área:** Fornecedor · **Criticidade:** Crítica · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 10 h
- **Entrega (Linear):** 05/10 · **Cenário conservador:** 08/10
- **Depende de:** IAG-172 · **Destrava:** IAG-174, IAG-173
- **Linear:** https://linear.app/iagentics/issue/IAG-46

**Objetivo:** formulário rápido de preencher, em formato de planilha, que aceita cotar só parte dos itens.

**Decisão (18/09):**
- Condições de pagamento, observações, anexos e "Responder até" ficam no cabeçalho.
- Itens por linha, em tabela parecida com Excel: preço unitário, prazo de entrega, moeda e NCM. "Necessário até" fica no nível do item.
- Remover o indicador de urgência (evita que o fornecedor infle o preço).
- Permitir envio parcial (ex.: cotar 15 ou 20 de 100 itens).
- Condição de pagamento em lista suspensa, com as opções do comprador na RFQ.

**Como fazer:**
1. Remover o campo e o selo de urgência da página do fornecedor.
2. Cabeçalho: condição de pagamento (lista), observações, anexos e "Responder até" (somente leitura).
3. Tabela editável por item, com as colunas definidas no Setup (IAG-172). Padrão: preço unitário, moeda, prazo de entrega e NCM; "Necessário até" somente leitura por linha. Navegação por teclado (Tab/Enter) e colar do Excel.
4. Permitir deixar linhas em branco e enviar, marcando a proposta como parcial.
5. Manter o acesso pelo token mágico e a atualização de proposta existente (preço e anexo), que já funcionam.

**Pronto quando:**
- [ ] O fornecedor cola 20 linhas do Excel, deixa 80 em branco e envia uma proposta parcial.
- [ ] A página não mostra nenhuma informação de urgência.
- [ ] Salvar 100 itens não estoura o limite de payload da Tables API (testar explicitamente).

---

### 8. IAG-171 · Navegação e cabeçalho do fluxo da RFQ

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 2 (simples) · **Esforço com IA:** 3 h
- **Entrega (Linear):** 05/10 · **Cenário conservador:** 08/10
- **Depende de:** nada · **Destrava:** IAG-181, IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-171

**Objetivo:** deixar claro em que etapa o comprador está e quem já aprovou a demanda.

**Decisão (18/09):** linhas do fluxo mais escuras, botões de próximo e anterior, e requisitante e aprovador visíveis na RFQ.

**Como fazer:**
1. Renomear as etapas para RC → RFQ → Fornecedores → Mapa → Propostas → Seleção.
2. Reforçar o stepper: linhas e setas mais escuras, etapa atual destacada, etapas concluídas marcadas.
3. Adicionar "Anterior" e "Próximo" no rodapé de cada etapa.
4. Trocar "Resumo" por "RC", trazendo todos os dados da requisição (itens, centro de custo, datas, anexos, justificativa).
5. No cabeçalho da RFQ, exibir requisitante, aprovador gestor (quem aprovou a RC) e aprovador de compras.
6. Remover o bloco de insights de IA do final do fluxo (ele vai para o Mapa, IAG-174).

**Pronto quando:**
- [ ] O comprador percorre todas as etapas só com Próximo e Anterior.
- [ ] O cabeçalho mostra as três pessoas envolvidas.

---

### 9. IAG-181 · Buscar fornecedor por categoria e CNPJ no convite

- **Área:** Fornecedor · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 06/10 · **Cenário conservador:** 13/10
- **Depende de:** IAG-171 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-181

**Objetivo:** o comprador encontra o fornecedor certo mesmo sem saber o nome exato ou o CNPJ.

**Decisão (18/09):** botão de pesquisa de fornecedores por categoria de material; CNPJ cruzado automaticamente com o nome fantasia (testado com o CNPJ da IAgentics).

**Como fazer:**
1. Na etapa Fornecedores da RFQ, busca por categoria (pré-filtrada pela categoria da RC), nome fantasia, razão social ou CNPJ.
2. Ao digitar um CNPJ, preencher razão social e nome fantasia; se já houver cadastro, mostrar o fornecedor existente.
3. Mostrar nos resultados a categoria, a última participação e se é homologado.
4. Permitir selecionar vários de uma vez para o convite.

**Pronto quando:**
- [ ] Buscar pela categoria "Informática" lista os fornecedores dessa categoria.
- [ ] Informar um CNPJ preenche o nome sem digitação.

---

## Onda 2 · Aprovação e visibilidade

### 10. IAG-38 · Central de controle: comprador ↔ categoria e time

- **Área:** Config · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 6 h
- **Entrega (Linear):** 07/10 · **Cenário conservador:** 14/10
- **Depende de:** nada · **Destrava:** IAG-37, IAG-34
- **Linear:** https://linear.app/iagentics/issue/IAG-38

**Objetivo:** o gestor de compras define quem cuida de quê. Roteirização e visibilidade leem essa configuração.

**Decisão (18/09):** o sistema direciona as RCs aos compradores responsáveis com base em categorias configuráveis numa central de controle.

**Como fazer:**
1. Menu de configuração (acesso só do gestor de compras) com três visões: times, compradores e categorias.
2. Vincular comprador ↔ categoria (N:N) e comprador ↔ time.
3. Definir o comprador padrão por categoria, quando houver mais de um.
4. Mostrar como alerta as categorias sem comprador.
5. Usar o vínculo na roteirização da RC aprovada e no filtro de visibilidade (IAG-37).

**Pronto quando:**
- [ ] O gestor vê de uma vez quais times e categorias cada comprador atende.
- [ ] Alterar um vínculo muda a fila do comprador sem deploy.

---

### 11. IAG-37 · Visibilidade das RCs por categoria do comprador

- **Área:** Compras · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 4 h
- **Entrega (Linear):** 08/10 · **Cenário conservador:** 15/10
- **Depende de:** IAG-38 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-37

**Objetivo:** cada comprador vê só o que é da categoria dele; os gestores de compras veem tudo.

**Como fazer:**
1. Aplicar o filtro no back-end, não só no front: a consulta de RCs e RFQs filtra pelas categorias vinculadas ao comprador logado.
2. Perfil "Gestor de compras" ignora o filtro.
3. Ler o vínculo comprador → categoria da central de controle (IAG-38).
4. RC sem categoria, ou de categoria sem comprador, vai para uma fila visível ao gestor.

**Pronto quando:**
- [ ] O comprador A não vê nem acessa por URL uma RC da categoria do comprador B.
- [ ] O gestor de compras vê todas.
- [ ] Nenhuma RC aprovada fica invisível para todos.

---

### 12. IAG-31 · Aprovador indicado obrigatório (liga/desliga)

- **Área:** RC · **Criticidade:** Alta · **Dificuldade:** 2 (simples) · **Esforço com IA:** 4 h
- **Entrega (Linear):** 09/10 · **Cenário conservador:** 16/10
- **Depende de:** nada · **Destrava:** IAG-34, IAG-36, IAG-40
- **Linear:** https://linear.app/iagentics/issue/IAG-31

**Objetivo:** compliance. Uma segunda pessoa (supervisor ou gerente) aprova a RC antes de chegar a Compras.

**Decisão (18/09):** sai a aprovação por categoria na abertura da RC. Fica um campo obrigatório de aprovador indicado, com a lista de usuários com papel de aprovador. A etapa liga/desliga nas configurações.

**Como fazer:**
1. Remover da abertura da RC a regra de aprovação por categoria.
2. "Sugestão de aprovador" vira "Aprovador indicado": lista suspensa de aprovadores (da tela de configurações) com busca por nome.
3. Campo obrigatório quando a etapa estiver ligada.
4. Chave de configuração que liga/desliga a etapa por empresa.
5. Impedir que o solicitante se indique como aprovador.

**Pronto quando:**
- [ ] Não é possível criar a RC sem aprovador indicado (etapa ligada).
- [ ] A lista mostra apenas usuários com papel de aprovador.
- [ ] Com a etapa desligada, o campo some e a RC segue direto.

---

### 13. IAG-34 · Tela do aprovador indicado (gestor da equipe)

- **Área:** Aprovação · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 6 h
- **Entrega (Linear):** 13/10 · **Cenário conservador:** 20/10
- **Depende de:** IAG-31, IAG-38 · **Destrava:** IAG-36, IAG-182, IAG-47
- **Linear:** https://linear.app/iagentics/issue/IAG-34

**Objetivo:** o gestor indicado tem um lugar único para ver e aprovar as RCs da equipe antes que cheguem a Compras.

**Decisão (18/09):** a RC só segue para Compras (e para a triagem da IA) depois da aprovação do aprovador indicado. O time de compras não aprova as próprias demandas (risco de fraude). O gestor pode delegar.

**Como fazer:**
1. Listar as RCs pendentes em que o usuário logado é o aprovador indicado, e as RCs da equipe dele em somente leitura.
2. Em cada linha: número, solicitante, data da requisição, valor, centro de custo e tempo parado.
3. Aprovar e reprovar, com motivo obrigatório na reprovação.
4. Delegar para outra pessoa da equipe.
5. Bloquear a aprovação quando o aprovador for do time de compras e a RC for dele mesmo.
6. Ao aprovar, liberar a RC para a roteirização por categoria (IAG-37/IAG-38).

**Pronto quando:**
- [ ] O gestor vê e resolve tudo que depende dele numa tela só.
- [ ] Uma RC reprovada volta ao solicitante com o motivo.
- [ ] Uma RC aprovada aparece na fila do comprador da categoria.

---

### 14. IAG-35 · Tela de aprovação de alçada: 1 linha por RC

- **Área:** Front · **Criticidade:** Alta · **Dificuldade:** 2 (simples) · **Esforço com IA:** 4 h
- **Entrega (Linear):** 13/10 · **Cenário conservador:** 21/10
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-35

**Objetivo:** corrigir o que apareceu no teste: RCs com vários itens repetidas linha a linha, e problemas de rolagem e alinhamento.

**Decisão (18/09):** itens da mesma RC em uma única linha agrupada, com opção de expandir.

**Como fazer:**
1. Agrupar a listagem por RC: uma linha por requisição, com quantidade de itens e valor total, e expansão para ver os itens.
2. Adicionar a coluna "Data da requisição".
3. Ordenar pela mais recente por padrão.
4. Corrigir barras de rolagem duplicadas e alinhamentos.
5. Ajustar a responsividade (notebook 1366px e tela cheia).

**Pronto quando:**
- [ ] Uma RC com 3 itens aparece como 1 linha.
- [ ] A tabela mostra a data e abre ordenada pela mais recente.
- [ ] Sem rolagem horizontal nem desalinhamento em 1366px.

---

### 15. IAG-36 · Tela de escalonamento: status e aprovador por etapa

- **Área:** Aprovação · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 14/10 · **Cenário conservador:** 22/10
- **Depende de:** IAG-31, IAG-34 · **Destrava:** IAG-176, IAG-183
- **Linear:** https://linear.app/iagentics/issue/IAG-36

**Objetivo:** mostrar em que ponto da cadeia a RC está e quem aprovou cada etapa.

**Como fazer:**
1. Montar a cadeia a partir do aprovador indicado na RC (IAG-31) e dos níveis seguintes de alçada.
2. Em cada etapa: nome do aprovador, status (pendente, aprovado, reprovado, delegado) e data e hora.
3. Destacar a etapa atual e há quanto tempo está parada.
4. Com delegação ou superaprovador, mostrar quem de fato aprovou.

**Pronto quando:**
- [ ] Depois que o gestor indicado aprova, o nome dele e a data aparecem na etapa 1, e a etapa 2 fica pendente.
- [ ] O status exibido bate com o registro de aprovação no banco.

---

### 16. IAG-40 · Editar a RC enquanto pendente + 'Minhas requisições'

- **Área:** RC · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 15/10 · **Cenário conservador:** 23/10
- **Depende de:** IAG-31 · **Destrava:** IAG-47
- **Linear:** https://linear.app/iagentics/issue/IAG-40

**Objetivo:** o solicitante corrige a própria RC sem cancelar e abrir de novo.

**Decisão (18/09):** a RC é editável enquanto pendente de aprovação; depois do aval, fica congelada.

**Como fazer:**
1. Tela "Minhas requisições", com as RCs do usuário e a trilha de aprovação de cada uma.
2. Botão "Editar", visível só com status pendente de aprovação.
3. Validar no back-end: edição rejeitada se a RC já foi aprovada, mesmo via API.
4. Registrar a edição no histórico (quem, quando, o que mudou) e avisar o aprovador indicado.
5. Manter a checagem de duplicidade de 30 dias na edição.

**Pronto quando:**
- [ ] O solicitante edita a RC pendente e o aprovador vê a versão nova.
- [ ] Depois da aprovação, o botão some e a API recusa a alteração.

---

### 17. IAG-32 · MIA interpretando datas no formato brasileiro

- **Área:** MIA · **Criticidade:** Alta · **Dificuldade:** 2 (simples) · **Esforço com IA:** 3 h
- **Entrega (Linear):** 15/10 · **Cenário conservador:** 26/10
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-32

**Objetivo:** a data de necessidade da RC nunca é gravada invertida (mês/dia) quando o usuário conversa com a MIA.

**Como fazer:**
1. Fixar dd/mm/aaaa como padrão de interpretação e exibição.
2. Aceitar variações: "25/10", "25/10/26", "25-10-2026", "25 de outubro", "amanhã", "sexta que vem".
3. Data ambígua (ex.: 05/06): a MIA confirma por extenso ("5 de junho, certo?").
4. Data inválida ou no passado: a MIA aponta o problema e mostra como preencher.
5. Criar testes com as variações acima.

**Pronto quando:**
- [ ] "05/10/2026" é gravado como 5 de outubro, nunca 10 de maio.
- [ ] Data ambígua gera confirmação; data inválida gera orientação.

---

## Onda 3 · Mapa, seleção e gestão de cotações

### 18. IAG-174 · Mapa comparativo item × fornecedor com insights de IA

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 10 h
- **Entrega (Linear):** 19/10 · **Cenário conservador:** 28/10
- **Depende de:** IAG-46 · **Destrava:** IAG-175, IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-174

**Objetivo:** comparar item a item todas as propostas numa única visão.

**Decisão (18/09):** o Mapa é a visão lado a lado (item × fornecedor) com insights de IA. Os insights do fim do fluxo passam para cá.

**Como fazer:**
1. Matriz: linhas = itens da RFQ; colunas = fornecedores; célula = preço unitário, total, prazo de entrega e condição de pagamento.
2. Destacar melhor preço e melhor prazo por linha; marcar células sem cotação (proposta parcial).
3. Total por fornecedor, considerando só os itens cotados.
4. Painel de insights da MIA: melhor combinação por linha, outliers de preço, comparação com a última compra e riscos (fornecedor único, prazo acima do necessário).
5. Expandir para tela inteira e exportar.

**Pronto quando:**
- [ ] Uma RFQ com 3 fornecedores e 5 itens aparece numa matriz única, com os melhores valores destacados.
- [ ] A MIA gera ao menos uma recomendação de combinação por linha.

---

### 19. IAG-175 · Seleção de vencedores por linha, com divisão

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 10 h
- **Entrega (Linear):** 21/10 · **Cenário conservador:** 03/11
- **Depende de:** IAG-174 · **Destrava:** IAG-178, IAG-176, IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-175

**Objetivo:** escolher o vencedor item a item, e até dividir um item entre fornecedores.

**Decisão (18/09):** seleção por linha; uma linha pode ser dividida (ex.: 100 notebooks entre dois fornecedores, por gestão de risco). O sistema mantém o preço da proposta; se o comprador negociar menos, solicita a alteração sem devolver o fluxo para nova aprovação do fornecedor.

**Como fazer:**
1. Para cada linha, escolher um ou mais fornecedores e a quantidade de cada um, validando soma = quantidade requisitada.
2. Aceitar propostas parciais (o fornecedor só aparece nas linhas que cotou).
3. Mostrar total por fornecedor e total geral.
4. Solicitação de ajuste de preço: registra preço negociado e motivo, notifica o fornecedor e não reabre a proposta.
5. Ao concluir, abrir a etapa de aprovação (IAG-176).

**Pronto quando:**
- [ ] A linha de 100 notebooks é dividida 60/40 e o total fecha.
- [ ] Um ajuste de preço fica registrado sem voltar o status da proposta.

---

### 20. IAG-178 · Cálculo de negociação por percentual

- **Área:** RFQ · **Criticidade:** Média · **Dificuldade:** 2 (simples) · **Esforço com IA:** 3 h
- **Entrega (Linear):** 21/10 · **Cenário conservador:** 04/11
- **Depende de:** IAG-175 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-178

**Objetivo:** o comprador simula e registra o desconto negociado em percentual, sem conta por fora.

**Como fazer:**
1. Campo "% de desconto" na linha da proposta ou na negociação, que calcula o novo preço unitário e o total (e o inverso: preço alvo mostra o %).
2. Aplicar o % a uma linha, a várias ou à proposta inteira.
3. Mostrar o preço original ao lado do negociado.
4. Seguir a regra de preço negociado da IAG-175: o preço oficial da proposta não muda sem solicitação.

**Pronto quando:**
- [ ] 5% numa linha de R$ 1.000,00 mostra R$ 950,00 e a economia total.
- [ ] O preço original continua visível.

---

### 21. IAG-176 · Aprovação da seleção por alçada de valor

- **Área:** Aprovação · **Criticidade:** Alta · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 8 h
- **Entrega (Linear):** 23/10 · **Cenário conservador:** 06/11
- **Depende de:** IAG-175, IAG-36 · **Destrava:** IAG-177, IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-176

**Objetivo:** a decisão de compra passa pelo nível certo de aprovação conforme o valor.

**Decisão (18/09):** depois da escolha dos vencedores, o sistema indica o aprovador da alçada por limite financeiro (exemplo citado: equipe até 1 milhão, diretor até 100 milhões, VP global acima). A RFQ só avança depois de aprovada.

**Como fazer:**
1. Configurar as faixas de alçada por valor (empresa → faixa → aprovador ou papel).
2. Ao concluir a seleção, calcular o total e sugerir o aprovador da faixa, permitindo que o comprador indique quem aprova dentro da faixa.
3. Bloquear o avanço (geração de OC e notificação dos vencedores) até a aprovação.
4. Registrar a aprovação na cadeia de escalonamento (IAG-36).
5. Impedir que o comprador aprove a própria seleção.

**Pronto quando:**
- [ ] Uma seleção acima da faixa do comprador só avança depois da aprovação do nível correto.
- [ ] Aprovador e data aparecem na trilha da RFQ.

---

### 22. IAG-177 · Notificar vencedores e perdedores automaticamente

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 23/10 · **Cenário conservador:** 09/11
- **Depende de:** IAG-176, IAG-42 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-177

**Objetivo:** fechar o ciclo com todos os participantes, sem trabalho manual do comprador.

**Decisão (18/09):** e-mails automáticos ao vencedor (aguardar a OC) e aos que perderam.

**Como fazer:**
1. Disparar só depois da aprovação da seleção (IAG-176).
2. Templates padrão:
   - Vencedor: itens e quantidades ganhos e orientação para aguardar a OC.
   - Vencedor parcial: somente as linhas ganhas.
   - Não selecionado: agradecimento, sem expor preços dos concorrentes.
3. Usar o SMTP e o template configurados no evento (IAG-42).
4. Registrar o envio no histórico da RFQ e evitar envio duplicado (idempotência).

**Pronto quando:**
- [ ] Ao aprovar a seleção, cada fornecedor convidado recebe exatamente um e-mail com o resultado dele.
- [ ] Nenhum e-mail de perdedor revela o preço vencedor.

---

### 23. IAG-173 · Tela de Propostas: KPIs, status e proposta original

- **Área:** RFQ · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 6 h
- **Entrega (Linear):** 26/10 · **Cenário conservador:** 10/11
- **Depende de:** IAG-46 · **Destrava:** IAG-45
- **Linear:** https://linear.app/iagentics/issue/IAG-173

**Objetivo:** o comprador sabe na hora quem respondeu, quem falta e o que cada fornecedor mandou.

**Decisão (18/09):** cards informativos (convidados e respondidos, dias em aberto), status detalhado por fornecedor, botão para ver a proposta original e modo tela inteira. A negociação por e-mail continua como está.

**Como fazer:**
1. Cards no topo: convidados, responderam, preenchimento parcial; dias em aberto desde o convite; itens pedidos × itens cotados.
2. Tabela de status por fornecedor: convite enviado, link aberto, rascunho, enviada (100%) ou parcial (x de y itens), com destaque para quem não preencheu 100%.
3. "Ver proposta": mostra exatamente o que o fornecedor preencheu, incluindo anexos e versões.
4. Botão de tela inteira.
5. Manter a aba de negociação e histórico de e-mails.

**Pronto quando:**
- [ ] Os cards batem com a tabela de status.
- [ ] O comprador abre a proposta original de qualquer fornecedor com um clique.

**Atenção:** o Rodrigo vai desenhar esta tela. Não fechar o layout antes do desenho; se não chegar até 16/10, seguir com esta especificação.

---

### 24. IAG-43 · Cards do kanban: data, dias em aberto e criticidade

- **Área:** RFQ · **Criticidade:** Média · **Dificuldade:** 2 (simples) · **Esforço com IA:** 2,5 h
- **Entrega (Linear):** 27/10 · **Cenário conservador:** 11/11
- **Depende de:** nada · **Destrava:** IAG-44
- **Linear:** https://linear.app/iagentics/issue/IAG-43

**Objetivo:** identificar de relance o que está atrasado ou é crítico, sem abrir cada RFQ.

**Como fazer:**
1. No card: data da requisição, dias em aberto (definir e documentar se conta da aprovação da RC ou da criação da RFQ) e selo de criticidade.
2. Cor dos dias em aberto por faixa (ex.: verde até 5, amarelo até 10, vermelho acima).
3. Ordenar a coluna por dias em aberto e por criticidade.

**Pronto quando:**
- [ ] Todo card mostra os três dados e a cor muda conforme a faixa.

---

### 25. IAG-44 · Gestão de cotações: status, KPIs, histórico, tela cheia

- **Área:** RFQ · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 8 h
- **Entrega (Linear):** 28/10 · **Cenário conservador:** 13/11
- **Depende de:** IAG-43 · **Destrava:** IAG-47
- **Linear:** https://linear.app/iagentics/issue/IAG-44

**Objetivo:** a tela de RFQs vira o painel de trabalho do comprador: o que está aberto, travado e fechado.

**Como fazer:**
1. Alternância entre lista e kanban.
2. Status de RFQ: rascunho, em setup, convites enviados, aguardando propostas, propostas preenchidas, em negociação, em seleção, em aprovação, fechada e cancelada. Filtros por status, comprador, categoria e período.
3. KPIs no topo: RFQs abertas, itens críticos e prazo médio de atendimento (dias).
4. Histórico de RFQs fechadas, com busca por item, fornecedor e período. Comprador vê as dele; gestor vê todas.
5. Botão de tela inteira.

**Pronto quando:**
- [ ] Filtrar por "Convites enviados" mostra só essas RFQs.
- [ ] Os KPIs batem com a contagem da lista.
- [ ] Uma RFQ fechada é encontrada no histórico pelo nome do item.

---

## Onda 4 · Refinos, MIA e Home

### 26. IAG-182 · Ausência temporária com delegação

- **Área:** Aprovação · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 29/10 · **Cenário conservador:** 16/11
- **Depende de:** IAG-34 · **Destrava:** IAG-47
- **Linear:** https://linear.app/iagentics/issue/IAG-182

**Objetivo:** as aprovações não travam quando o gestor está de férias ou licença.

**Como fazer:**
1. O aprovador cadastra o período de ausência (início, fim) e o delegado.
2. Durante o período, novas pendências vão para o delegado; as já abertas são transferidas com aviso.
3. O delegado não pode ser o solicitante da RC nem alguém de Compras aprovando demanda própria.
4. Encerrar automaticamente no fim do período e devolver a fila ao titular.
5. Mostrar "delegado por fulano" na cadeia de escalonamento (IAG-36).

**Pronto quando:**
- [ ] Com o gestor ausente, uma RC nova chega ao delegado no mesmo dia.
- [ ] No fim do período, as pendências voltam ao titular.

---

### 27. IAG-183 · Superaprovador para destravar RCs

- **Área:** Aprovação · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 30/10 · **Cenário conservador:** 17/11
- **Depende de:** IAG-36 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-183

**Objetivo:** saída controlada quando uma RC trava (aprovador desligado, sem delegação, fora do SLA).

**Como fazer:**
1. Papel "Superaprovador", atribuído pelo gestor ou admin.
2. Tela com as RCs pendentes há mais de X dias ou de aprovadores inativos.
3. Aprovar, reprovar ou reatribuir o aprovador, sempre com justificativa obrigatória.
4. Registrar com destaque na trilha ("aprovado por superaprovador") e notificar o aprovador original.
5. O superaprovador não aprova a própria demanda.

**Pronto quando:**
- [ ] Uma RC travada é destravada pelo superaprovador, com justificativa registrada e visível na cadeia.

---

### 28. IAG-30 · Centro de custo do ERP com seleção hierárquica

- **Área:** RC · **Criticidade:** Média · **Dificuldade:** 4 (complexa) · **Esforço com IA:** 8 h
- **Entrega (Linear):** 03/11 · **Cenário conservador:** 19/11
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-30

**Objetivo:** o centro de custo vem da fonte oficial do cliente, não de digitação livre.

**Decisão (18/09):** centros de custo puxados do ERP, com seleção hierárquica (drill down). Sem integração, carga por planilha.

**Como fazer:**
1. Estrutura hierárquica (empresa → unidade → centro de custo) e campos mínimos (código, descrição, pai, ativo).
2. **Fazer primeiro** o upload de planilha no mesmo formato, com validação de colunas.
3. Extração a partir do ERP (conector genérico existente) gravando na base do NEXO — só se o acesso ao ERP do cliente estiver liberado; senão, deixar como follow-up.
4. Trocar o campo da RC por um seletor em cascata com busca por código ou nome.
5. Ocultar centros de custo inativos.

**Pronto quando:**
- [ ] O solicitante escolhe o centro de custo navegando pela hierarquia, sem digitar.
- [ ] Um cliente sem integração carrega a lista por planilha.
- [ ] Centro de custo inativo não aparece para seleção.

---

### 29. IAG-41 · MIA para criar templates de e-mail da RFQ

- **Área:** MIA · **Criticidade:** Média · **Dificuldade:** 3 (média) · **Esforço com IA:** 5 h
- **Entrega (Linear):** 04/11 · **Cenário conservador:** 24/11
- **Depende de:** IAG-42 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-41

**Objetivo:** criar templates HTML de convite e negociação sem o comprador saber HTML.

**Como fazer:**
1. Editor de template com pré-visualização ao lado (texto ↔ HTML renderizado).
2. MIA no editor: gerar template a partir de uma descrição curta, sugerir melhorias de clareza e tom, e inserir as variáveis (fornecedor, RFQ, "Responder até", link mágico).
3. Validar que o template contém o link da proposta, as variáveis obrigatórias e o bloco de resposta direta (IAG-180).
4. Salvar para reuso (junto com o Setup da RFQ).

**Pronto quando:**
- [ ] O comprador descreve o e-mail em uma frase e recebe um template HTML funcional, com as variáveis.
- [ ] O template salvo aparece como opção na próxima RFQ.

---

### 30. IAG-33 · Rascunho automático da RC

- **Área:** RC · **Criticidade:** Baixa · **Dificuldade:** 2 (simples) · **Esforço com IA:** 3 h
- **Entrega (Linear):** 04/11 · **Cenário conservador:** 24/11
- **Depende de:** nada · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-33

**Objetivo:** o solicitante não perde o que preencheu se sair da tela.

**Atenção:** anotado na reunião, mas fora dos próximos passos da ata. **Confirmar com o Rodrigo antes de começar.** Se não confirmado, pular e seguir para a IAG-47.

**Como fazer:**
1. Salvar o rascunho automaticamente a cada alteração relevante (com debounce).
2. Listar os rascunhos do usuário, com retomar e descartar.
3. O rascunho não dispara a detecção de duplicidade de 30 dias (só vale no envio).
4. Expirar rascunhos antigos após prazo configurável.

**Pronto quando:**
- [ ] O usuário fecha a aba, volta e encontra a RC como deixou.
- [ ] Cada usuário só vê os próprios rascunhos.

---

### 31. IAG-47 · Home por perfil com chat MIA e comandos de barra

- **Área:** Home · **Criticidade:** Média · **Dificuldade:** 5 (muito complexa) · **Esforço com IA:** 12 h
- **Entrega (Linear):** 06/11 · **Cenário conservador:** 27/11
- **Depende de:** IAG-34, IAG-40, IAG-44, IAG-182 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-47

**Objetivo:** cada usuário entra no NEXO e já vê o que importa, podendo agir pela MIA em vez do menu.

**Decisão (18/09):** homes por tipo de usuário (requisitante, aprovador, comprador, gestor), com chat da MIA no centro e comandos de barra (ex.: /rfq, /lembrete).

**Como fazer:**
1. Conteúdo de cada home:
   - Requisitante: minhas RCs, rascunhos e status.
   - Aprovador: pendências de aprovação e delegações.
   - Comprador: fila por categoria e KPIs de RFQ.
   - Gestor de compras: visão geral, times e categorias, itens críticos.
2. Chat da MIA no topo como ponto de entrada.
3. Comandos iniciais: /rc (nova requisição), /rfq (abrir ou buscar RFQ), /lembrete (cobrar fornecedor ou aprovador) e /aprovar.
4. Home carregada pelo perfil do usuário logado; quem tem mais de um papel alterna entre eles.

**Pronto quando:**
- [ ] Cada um dos quatro perfis abre numa home diferente.
- [ ] /rfq e /lembrete funcionam a partir do chat, sem o menu lateral.

---

### 32. IAG-45 · Fluxo da negociação ponta a ponta (issue-mãe)

- **Área:** RFQ · **Criticidade:** Alta · **Dificuldade:** 2 (simples) · **Esforço com IA:** 4 h
- **Entrega (Linear):** 09/11 · **Cenário conservador:** 30/11
- **Depende de:** IAG-171, IAG-172, IAG-173, IAG-174, IAG-175, IAG-176 · **Destrava:** nada
- **Linear:** https://linear.app/iagentics/issue/IAG-45

**Objetivo:** fechar a reestruturação da negociação (issue-mãe das IAG-171 a 176) e validar o fluxo ponta a ponta.

**Decisão (18/09):** ordem da interface: RC (antigo "Resumo") → RFQ (Setup) → Fornecedores → Mapa (com insights de IA) → Propostas (negociação e e-mails, como hoje) → Seleção (vencedores por linha e aprovação). Insights de IA saem do fim do fluxo. A RFQ só avança depois da aprovação.

**Como fazer:**
1. Conferir que todas as sub-issues (171, 172, 173, 174, 175, 176) estão concluídas.
2. Rodar o fluxo completo com uma RC real de teste: RC → aprovação → RFQ → convite → proposta parcial → mapa → seleção dividida → aprovação por valor → e-mails de resultado.
3. Registrar o roteiro de teste e os achados; corrigir o que bloquear.
4. Agendar a validação com o Rodrigo.

**Pronto quando:**
- [ ] O fluxo ponta a ponta roda sem intervenção manual fora das telas.
- [ ] O Rodrigo validou.

---
