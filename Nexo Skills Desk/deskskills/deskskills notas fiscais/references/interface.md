# Interface · NexoSpend via NF

Cada tela com objetivo, conteúdo, ações, estados e textos. A linguagem visual segue o vídeo de demonstração: fundo claro, muito respiro, tipografia grande nos números, roxo como cor de destaque, rótulos pequenos em caixa alta e espaçados ("GASTO TOTAL", "SCORE DE OPORTUNIDADE").

Navegação do módulo (dentro do NEXO):

```
NexoSpend via NF
├─ Visão geral          (painel de gasto + manchete + top 3 recomendações)
├─ Recomendações        (lista completa de oportunidades)
├─ Banco de notas       (todas as notas + notas com problema)
├─ Fornecedores         (lista e ficha)
├─ Revisão              (itens aguardando classificação)  · contador
└─ Configurações        (só admin)
```

---

## T1 · Visão geral

**Objetivo:** em 5 segundos o gestor sabe quanto gastou, com quem, em quê e quanto pode economizar.

Conteúdo, de cima para baixo:
1. **Filtro de período** (padrão: últimos 12 meses) + filtros rápidos (entidade, país, categoria).
2. **Manchete** "OPORTUNIDADE MAPEADA · **US$ 216 mil** de gasto endereçável em **6 oportunidades** de consolidação · últimos 12 meses" → clique leva a Recomendações.
3. **KPIs (3 cartões):**
   - GASTO TOTAL · valor · subtítulo com critério: "42 notas no gasto · 1 adiantamento fora" (clique mostra o que ficou fora e por quê).
   - NOTAS · quantidade · "em 4 países".
   - FORNECEDORES · quantidade · "ativos no período".
4. **Gasto por categoria:** barras horizontais ordenadas, valor abreviado à direita (US$ 74,0 mil). Clique → subcategorias → fornecedores → notas.
5. **Top 3 recomendações** (mesmo card de T2) + "Ver todas".
6. **Evolução mensal** do gasto (linha ou colunas), com marcação de meses sem dados.

Estados:
- **Vazio:** "Nenhuma nota ainda. Envie notas ou conecte uma entrada para ver seu gasto." + botões "Enviar notas" e "Conectar entrada".
- **Processando primeira carga:** KPIs com contagem ao vivo ("Processando 1.240 de 3.800 notas").
- **Poucos dados:** painel normal + aviso "Recomendações aparecem a partir de 3 meses de notas".

## T2 · Recomendações de sourcing

**Objetivo:** o analista sabe por onde começar e consegue agir sem sair da tela.

- Cabeçalho: manchete + "ORDENADAS POR SCORE".
- Filtros: prioridade, tipo, categoria, status, responsável.
- **Card de recomendação** (componente central do produto):
  - Selo de prioridade: **ALTA** (roxo), **MÉDIA**, **BAIXA**.
  - Título (até 60 caracteres): "Contrato de fornecimento com a Contract Packaging".
  - Ação sugerida (até 90 caracteres): "Volume anual com preço travado e cláusula de índice".
  - SCORE DE OPORTUNIDADE · barra + "87/100".
  - Gasto endereçável **US$ 62.567**.
  - Rodapé: status, responsável, tipo.
- Layout: grade de 3 colunas no desktop, 1 no celular.

**Detalhe da recomendação** (painel lateral ou página):
1. Título, ação, prioridade, score com os componentes explicados em linguagem simples ("compra todo mês", "um único fornecedor", "maior gasto do período").
2. Gasto endereçável, economia estimada com a premissa ao lado ("premissa: 3–8% em contrato anual · editável").
3. Gráfico de compras no tempo do escopo (mostra a recorrência).
4. Fornecedores e itens envolvidos, com participação de cada um.
5. Lista de notas que sustentam o número (abre a nota).
6. Ações: **Aceitar** (menu: Abrir RFQ · Abrir contrato · Tratar fora do NEXO), **Atribuir**, **Adiar**, **Descartar** (motivo obrigatório).
7. Histórico: quem fez o quê e quando.

Estados: nenhuma recomendação ("Nenhuma oportunidade acima do mínimo no período. Ajuste o período ou o valor mínimo em Configurações.").

## T3 · Banco de notas

**Objetivo:** ver e confiar em tudo que entrou.

- Cabeçalho: "Banco de notas" + contador "N notas" + botão **Enviar notas** (também aceita arrastar arquivos para a tela).
- Abas: **Todas** · **Fora do gasto** · **Com problema** (contador) · **Canceladas**.
- Tabela: FORNECEDOR · ITENS · VALOR · DATA · CATEGORIA principal · ORIGEM · STATUS. Ordenação e busca por fornecedor, número da nota ou item.
- Novas notas entram no topo com destaque breve (como no vídeo).

**Detalhe da nota** (padrão do cartão do vídeo):
- "NOTA FISCAL ELETRÔNICA · NF-e nº 000.482 · Série 1", emitente, data, entidade compradora, país, moeda.
- ITENS: descrição, quantidade, valor unitário, valor total, categoria/subcategoria de cada item (editável), indicação "classificado automaticamente / revisado por <pessoa>".
- VALOR TOTAL em destaque.
- Status no gasto + motivo quando fora.
- Origens (E-mail, Busca automática, Upload, ERP) e arquivos (XML, PDF) para baixar.
- Histórico da nota (recebida, classificada, corrigida, cancelada).

**Envio de notas (modal):** área de soltar arquivos, lista com progresso por arquivo e resumo final ("12 novas · 3 já existiam · 1 com problema").

## T4 · Fornecedores

- Lista: nome, país, categoria principal, gasto no período, nº de notas, cadência, contrato (sim/não), recomendações abertas.
- **Ficha do fornecedor:** dados cadastrais (razão social, documento mascarado se pessoa física, cidade/país, atividade), gasto e evolução mensal, categorias, cadência ("compra mensal · próxima prevista em 12/11/2026"), notas, recomendações ligadas, campo "tem contrato" editável (com vigência), marca "fornecedor estratégico/fonte única".

## T5 · Revisão

**Objetivo:** zerar a fila em minutos.
- Contador no menu. Lista ordenada por valor.
- Linha: item, fornecedor, valor, sugestão + nível de certeza (alta/média/baixa, sem números técnicos), duas alternativas, motivo curto da sugestão.
- Ações por linha: **Aceitar**, **Trocar**, **Aplicar a todos iguais deste fornecedor**. Seleção múltipla para aceitar em lote.
- Fila vazia: "Tudo classificado. O NexoSpend aprendeu com N correções suas."

## T6 · Configurações (admin)

| Seção | Conteúdo |
|---|---|
| Empresas | CNPJs compradores, entidades, países |
| Entradas de nota | E-mail dedicado (copiar endereço), busca automática por CNPJ (status, última busca, autorizar certificado), ERP (status), upload |
| Preferências | Moeda de exibição, período padrão, limite de compra pequena, valor mínimo de oportunidade, como contar entrega futura |
| Categorias | Árvore categoria → subcategoria; renomear, ocultar, criar; regras criadas por correções (ativar/desativar) |
| Recomendações | Tipos ligados/desligados, premissas de economia por tipo |
| Usuários e perfis | Convidar, perfil, categorias do comprador |
| Avisos | Quais avisos e com que frequência |

## T7 · Onboarding (assistente)

Quatro passos com barra de progresso: Empresas → Entradas de nota → Preferências → Usuários. Cada passo pode ser pulado e retomado. No fim: "Envie os últimos 12 meses de notas" + tela de progresso da primeira carga (ver F1).

---

## Componentes e padrões

| Componente | Regra |
|---|---|
| Valor | Sempre moeda + número no formato BR ("US$ 62.567", "R$ 1.250,00"); abreviação só em gráfico ("US$ 74,0 mil") |
| Período | Sempre visível perto de qualquer total |
| Selo de prioridade | ALTA ≥ 75 · MÉDIA 50–74 · BAIXA < 50 |
| Status de nota | No gasto · Fora do gasto (motivo) · Aguardando revisão · Com problema · Cancelada |
| Status de recomendação | Nova · Em análise · Aceita · Em execução · Concluída · Adiada · Descartada |
| Documento de pessoa física | Mascarado: ***.456.789-** |
| Clique em número | Sempre abre as notas por trás dele |
| Carregando | Esqueleto dos cartões, nunca tela branca |
| Erro | Mensagem simples + o que fazer ("Não conseguimos ler este arquivo. Reenvie o XML da nota.") |
| Responsivo | Tudo utilizável no celular; tabelas viram lista de cartões |

## Textos-padrão

- Manchete: "**{valor}** de gasto endereçável em **{n} oportunidades** · {período}"
- Subtítulo do gasto total: "{n} notas no gasto · {m} fora ({motivos})"
- Card vazio de revisão: "Tudo classificado."
- Descartar: "Por que descartar? Isso ajuda o NexoSpend a recomendar melhor."
- Aviso de recomendação nova: "Nova oportunidade ALTA: {título} · {valor} endereçável"
