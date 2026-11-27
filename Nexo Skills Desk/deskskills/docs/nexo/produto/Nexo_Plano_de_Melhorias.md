# Nexo — Plano de Melhorias e Sugestões

> Análise de produto feita do ponto de vista do comprador e da jornada de compra, com base no que está documentado sobre o Nexo e no que foi visto na migração e no teste de ponta a ponta do ambiente de homologação da CVH (cvhhmg).
> Nada foi desenvolvido nem alterado no Nexo para esta análise.
> A comparação com o mercado usa o conhecimento geral sobre plataformas de compras e não foi pesquisada para este documento; confirme antes de citar em material externo.

---

## 1. Resumo

1. **Primeiro, terminar o que já existe.** O Nexo cobre a jornada inteira, do pedido à Ordem de Compra. Três pontos ainda impedem o uso de verdade: as regras de alçada não estão sendo aplicadas, a OC não chega ao ERP e o envio de e-mail não foi validado com caixa real.
2. **Depois, o que mais ajuda o comprador no dia a dia:** acompanhamento de entrega depois da OC, aprovação fora do Nexo (e-mail ou Teams), acordos de preço para itens recorrentes e checagem de orçamento por centro de custo.
3. **Por último, os diferenciais:** compra automática, nota de desempenho do fornecedor e conferência entre OC, recebimento e nota fiscal.

---

## 2. Onde o Nexo está hoje

A jornada completa já existe e foi validada no teste de ponta a ponta do cvhhmg (19 de 19 etapas aprovadas):

| # | Etapa | Quem |
|---|---|---|
| 1 | Abrir a requisição (RC), com ajuda da MIA e do catálogo | Solicitante |
| 2 | Classificar e aprovar por alçada | Aprovador |
| 3 | Gerar a cotação (RFQ) e configurar o que será cotado | Comprador |
| 4 | Sugerir e convidar fornecedores | Comprador |
| 5 | Receber propostas pelo Portal do Fornecedor | Fornecedor |
| 6 | Follow-up e negociação | Comprador |
| 7 | Mapa comparativo e seleção, inclusive dividida entre fornecedores | Comprador |
| 8 | Aprovação da seleção por alçada de valor | Aprovador |
| 9 | Aviso de resultado aos fornecedores | Sistema |
| 10 | Geração da OC por fornecedor vencedor | Comprador |
| 11 | Histórico, análise de gastos e Torre de Controle | Gestor |

---

## 3. Antes de criar funcionalidade nova: destravar

| Pendência | Por que trava | Tamanho* |
|---|---|---|
| **Regras de alçada não estão valendo.** As telas de configuração (8276), de alçada (8162) e a Central de Compradores (8784) leem a configuração vazia. | Aprovações podem estar seguindo a regra errada. É risco de controle, não só de produto. | P |
| **Integração com o ERP.** O Nexo gera a OC, mas ela fica "Aguardando integração ERP". | Sem isso, o comprador digita a OC duas vezes. | M/G (depende de acesso ao ERP) |
| **E-mail.** O envio continua por SMTP configurado no Nexo. O cvhhmg ainda não tem SMTP, e o envio nunca foi testado com caixa real. | Convite, follow-up, negociação e resultado dependem de e-mail. | P |
| **Follow-up automático.** A função existe, mas a rotina que a dispara não foi agendada. | O comprador continua cobrando fornecedor à mão. | P |
| **Migrador (Nexo Manager).** Na migração para o cvhhmg, foram encontrados 3 defeitos: permissões copiadas pelo número do perfil, referências de tabela não traduzidas e falta de master na tela de acessos. | Cada cliente novo herda os mesmos erros. | P |

\*Tamanho estimado: **P** = dias · **M** = 1 a 2 semanas · **G** = mais de 2 semanas.

**Pista a conferir:** o bloqueio das Tables 5 e 28 no ambiente iagentics (INCIDENTE-000004) devolve a mesma mensagem do erro corrigido no cvhhmg: "Este método não pode ser acessado diretamente". No cvhhmg, a causa era falta de permissão de perfil na tabela, e não um bloqueio da plataforma. Se for a mesma coisa, a correção da alçada fica bem menor. Ainda não foi verificado no iagentics.

**Risco a acompanhar no e-mail:** a Microsoft anunciou o fim do envio por SMTP com usuário e senha no Microsoft 365, previsto para 2026 (confirmar a data). Se o cliente usa Microsoft 365, a configuração atual pode parar de funcionar. Vale testar o SMTP de cada cliente na implantação e manter o tema no radar.

---

## 4. Jornada por perfil: o que funciona e onde dói

| Quem | O que já funciona bem | Onde dói hoje | Sugestão |
|---|---|---|---|
| **Solicitante** | Formulário com a MIA, catálogo, rascunhos, "Minhas requisições", bloqueio de RC duplicada | Não é avisado quando a RC é cancelada ou devolvida (os campos existem, mas não são usados). Depois da OC, não sabe quando o item chega. | Avisos de status, previsão de entrega e botão "confirmar recebimento" |
| **Aprovador** | Fila de aprovação, delegação em ausência, trilha de aprovação | Só aprova dentro do Nexo. O aviso de atraso existe, mas está desligado. A integração com Slack e Teams está quebrada. | Aprovação com 1 clique pelo e-mail ou pelo Teams, com lembrete automático |
| **Comprador** | Cotação, sugestão de fornecedor por IA, convite, mapa comparativo, seleção dividida, negociação, alçada por valor, OC | Cota de novo itens recorrentes. A sugestão de fornecedor "de mercado" vem só do conhecimento da IA, sem busca na web. Cobrança de fornecedor manual. O acompanhamento depois da OC fica fora do Nexo. | Acordos de preço com compra direta, follow-up de entrega e compra automática para itens simples |
| **Fornecedor** | Portal por link, proposta parcial, aviso de resultado | Cadastro mínimo, sem documentos nem validade de certidões. Não sabe como foi avaliado. | Cadastro com documentos e vencimentos, e nota de desempenho visível para ele |
| **Gestor / financeiro** | Análise de gastos, Torre de Controle, saving | Não confere orçamento antes da aprovação. Não liga OC, recebimento e nota fiscal. | Checagem de orçamento por centro de custo e ligação com o módulo de notas fiscais (NexoSpend NF), que já existe |

**Observação sobre a CVH:** os arquivos do projeto indicam que hoje o acompanhamento é feito em planilha e BI ("Tabelão FUP", "B.I FUP", "Planilha de Controle de Demandas (KPI)", "P.O 2025/2026"). Isso foi deduzido só pelos nomes dos arquivos. Se for confirmado, um acompanhamento de entrega dentro do Nexo, que substitua o Tabelão FUP, tende a ser a melhoria mais sentida no dia a dia.

---

## 5. Comparação com o mercado

Referências de mercado: Coupa, SAP Ariba, Jaggaer, Zip, Mercado Eletrônico e Nimbi (conhecimento geral, não pesquisado para este documento).

| Funcionalidade | Nexo hoje | Valor para o cliente |
|---|---|---|
| Pedido guiado com IA e catálogo | ✓ | Já é diferencial |
| Alçada por valor e categoria | ✓ | Precisa voltar a valer (seção 3) |
| Cotação com portal do fornecedor | ✓ | — |
| Mapa comparativo e seleção dividida | ✓ | — |
| Análise de gastos e saving | ✓ | — |
| Aprovação por e-mail, Teams ou celular | — | Alto: é o que mais atrasa a RC |
| Follow-up de entrega e recebimento | — | Alto: substitui o controle em planilha |
| Acordo de preço e compra direta sem cotar | — | Alto: menos cotação repetida |
| Checagem de orçamento por centro de custo | — | Médio/alto: depende do dado de orçamento |
| Conferência entre OC, recebimento e nota fiscal | — | Alto: o módulo de NF já existe |
| Nota de desempenho do fornecedor | — | Médio: alimenta a nota do mapa comparativo |
| Cadastro e qualificação do fornecedor com documentos | — | Médio |
| Leilão reverso | — | Baixo neste momento |
| Integração com ERP | — | Obrigatório para escalar |

---

## 6. Ordem sugerida

```mermaid
flowchart LR
  A["1. Destravar<br/>alçada · teste de e-mail SMTP<br/>rotina de follow-up · migrador<br/>ERP (iniciar)"] --> B["2. Dia a dia do comprador<br/>follow-up de entrega<br/>aprovação por e-mail/Teams<br/>avisos ao solicitante"]
  B --> C["3. Escala<br/>acordo de preço<br/>orçamento por centro de custo<br/>OC × recebimento × NF"]
  C --> D["4. Diferenciais<br/>compra automática<br/>nota do fornecedor<br/>cadastro com documentos"]
```

| Fase | Itens | Tamanho* |
|---|---|---|
| **1. Destravar** | Corrigir a leitura da alçada · testar e documentar o SMTP por cliente · agendar a rotina de follow-up · corrigir o migrador · iniciar a integração com o ERP | P a M (ERP: M/G) |
| **2. Dia a dia do comprador** | Follow-up de entrega e confirmação de recebimento · aprovação por e-mail ou Teams · avisos de status ao solicitante · religar o aviso de atraso de aprovação | M |
| **3. Escala** | Acordos de preço com compra direta · checagem de orçamento por centro de custo · conferência OC × recebimento × nota fiscal | M a G |
| **4. Diferenciais** | Compra automática (plano pronto, com 5 decisões de produto em aberto) · nota de desempenho do fornecedor · cadastro do fornecedor com documentos e vencimentos | G |

A compra automática fica por último de propósito: o plano dela depende de acordos de preço e de fornecedores marcados como homologados.

---

## 7. Como acompanhar a evolução

**Uma lista única de melhorias.** Juntar estas sugestões com a lista do Rodrigo, registrando para cada item:

| Campo | Exemplo |
|---|---|
| Origem | Rodrigo / Cliente CVH / Análise de produto |
| Quem usa | Solicitante, aprovador, comprador, fornecedor, gestor |
| Etapa da jornada | Pedido, aprovação, cotação, OC, entrega, pagamento |
| Impacto | Alto / Médio / Baixo |
| Tamanho | P / M / G |
| Situação | A fazer / Em andamento / Em teste / Pronto |

**Indicadores para medir antes e depois de cada entrega:**

- Tempo da RC até a OC
- Tempo parado em aprovação
- % de RCs com o mínimo de cotações
- Taxa de resposta dos fornecedores
- Saving
- % de OCs entregues no prazo
- Adoção: quantos solicitantes cadastrados usam o Nexo de fato

**Ritmo:** revisão semanal de 30 minutos da lista e dos indicadores. Um item só passa para "Pronto" depois do teste de ponta a ponta no ambiente de homologação.

---

## 8. Decisões em aberto

- Ordem final das fases, depois de cruzar com a lista do Rodrigo.
- As 5 decisões de produto do módulo de compra automática.
- Acesso ao ERP do cliente para a integração da OC.
- Dado de orçamento por centro de custo: de onde vem e com que frequência é atualizado.
- SMTP de cada cliente: qual caixa será usada e se o provedor ainda aceita usuário e senha.
