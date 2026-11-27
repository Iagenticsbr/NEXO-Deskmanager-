# Plano — Módulo de Compra Automática do Nexo

> **Somente planejamento. Nada foi criado nem alterado no Desk.**
> Objetivo: uma RC elegível ir do pedido até a OC **sem clique humano**. Isso inclui a aprovação e também a **cotação, feita só com fornecedores já homologados**.
> Base: `maestro-desk-manager/knowledge/plano-compra-automatica.md` (viabilidade de 2026-08), atualizado com o que existe hoje (IAG-31 a IAG-183) e com o levantamento de configurações de 12/10 (`mapa_configuracoes_nexo.md`).

---

## 1. O que muda em relação a hoje

| Etapa | Hoje | Com compra automática |
|-------|------|-----------------------|
| Validar a RC | IA (8657) ✅ automático | igual |
| Aprovar a RC | Auto-aprovação existe, mas está inoperante (Table 5 bloqueada, ver mapa §1) | Auto-aprovação corrigida + **trilha automática** |
| Gerar RFQ | Automático na aprovação (8162 → T26) ✅ | igual, com **setup automático** |
| Escolher e convidar fornecedores | Comprador clica (8451 sugere) | **Robô convida só homologados**, por regra |
| Aguardar e cobrar respostas | Prazo + FUP (FUP automático depende de Cron) | Cron + **encerramento antecipado** |
| Comparar e escolher | Mapa (IA) + seleção por linha manual | **Seleção automática** pela nota e pelas regras de conformidade |
| Negociar | Negociação automática existe (8557/T12), ligada à mão | Opcional, por regra |
| Aprovar a seleção | Faixas de valor (IAG-176), humano | Robô aprova **só abaixo de um teto**; acima, vai para humano |
| Avisar vencedor e perdedores | `NotificarResultado` ✅ (idempotente) | chamado pelo robô |
| OC e ERP | `EmpacotarOC` / `EnviarERP` manual | chamado pelo robô |

A peça nova é **um orquestrador** que encadeia ações que já existem. Os Maestros atuais continuam funcionando no modo manual.

---

## 2. Princípios (não negociáveis)

1. **Desligado por padrão.** Há um toggle geral e toggles por etapa. Desligado, o Nexo se comporta exatamente como hoje.
2. **Modo sombra antes do modo real.** O robô decide e registra *"teria comprado X de Y por Z"*, sem executar. Só depois de N decisões conferidas por um humano a empresa passa para o modo real.
3. **Na dúvida, devolve ao humano.** Qualquer regra que não bate, qualquer erro ou qualquer dado faltando faz a RFQ voltar para a fila manual, com o motivo escrito. O robô nunca "força" (`forcar="S"` é proibido para ele).
4. **Só fornecedor homologado.** O robô nunca cria fornecedor novo, nunca usa "fornecedor de mercado" e nunca convida quem não está homologado para aquela categoria.
5. **Segregação.** O robô é um aprovador próprio, `"Robô Nexo (regra <id>)"`, com auditoria. Uma RC aberta por um aprovador humano não muda de regra por causa disso, e a regra "ninguém aprova a própria demanda" continua valendo para os humanos.
6. **Snapshot.** As regras da compra automática em vigor são **gravadas na RFQ** no momento em que ela entra na trilha. Mudar a configuração global não altera uma RFQ que já está em andamento (regra 7 da skill).
7. **Idempotência.** Cada passo grava um evento antes de agir e confere esse evento antes de repetir. Assim, um Cron que roda duas vezes não convida, não notifica e não gera OC duas vezes (regra 8).

---

## 3. Pré-requisitos (bloqueiam o início)

| # | Pré-requisito | Por quê | Esforço |
|---|---------------|---------|---------|
| P1 | **Corrigir a leitura/gravação da T5** (mapa §5.1) | Sem isso, a auto-aprovação de RC não funciona e o robô decidiria com regras vazias | 4–6 h |
| P2 | **Definir "homologado para compra automática"** | Hoje "homologado" = Cliente com `Fornecedor=S` e `Categoria:` nas Observações. Falta uma marcação explícita de "liberado para compra sem humano" | decisão do Rodrigo + 2 h |
| P3 | **Cron ativo** chamando o orquestrador (ex.: a cada 30 min) | É o gatilho do "sem clique". O FUP automático já depende disso hoje | 1 h (criação manual do Cron pelo Ronaldo) |
| P4 | **SMTP válido** (T4 `RC_SMTP`) | Convite, lembrete, resultado | já existe |
| P5 | **ERP** (endpoint/auth na T8) | Sem ERP, o robô para em "OC gerada, aguardando integração ERP". É aceitável na fase 1 | depende do cliente |

**Proposta para P2, sem mudar estrutura de Table:** adicionar a tag `AutoCompra: S` nas Observações do Cliente, no mesmo padrão de `Categoria:` e `Descricao:` que o 8451 já lê. Opcionalmente: `AutoCompraCategorias: TI e Tecnologia; Administrativo e Escritorio`. A edição seria feita pela aba **Fornecedores** da Central de Compradores (8784), com um checkbox novo **"Liberado para compra automática"**, gravando a tag pela ação `AtualizarDescricaoFornecedor`, que já existe.

---

## 4. Elegibilidade: quando uma RC entra na trilha automática

Avaliado **uma vez**, logo após a RC ser aprovada (ou auto-aprovada). Todas as condições precisam ser verdadeiras:

| Regra | Configurável | Padrão sugerido |
|-------|--------------|-----------------|
| Módulo ligado (geral) e não em pausa | toggle | OFF |
| Categoria da RC está na lista de categorias liberadas | lista | nenhuma |
| Valor estimado ≤ teto da compra automática | R$ | 5.000 |
| Todos os itens vêm do **catálogo (Master Data)**, com código e preço de referência | toggle | ON |
| Urgência não é "Crítica" (crítica vai para humano, por ser rápida demais para esperar o prazo) | lista de urgências permitidas | Baixa, Média, Alta |
| A RC não teve edição depois da aprovação nem tem pendência de ressalva | fixo | — |
| Existem **≥ mínimo de homologados** para a categoria | nº | 2 |
| Limites de volume não estourados (por dia, por mês, por fornecedor) | R$ / nº | 20.000/dia, 100.000/mês |

Se a RC não for elegível, a RFQ segue o fluxo manual de hoje, com o evento `AUTO:<pacote> = nao_elegivel` e o motivo. O comprador vê no Dossiê *"Fora da compra automática: valor acima do teto"*.

---

## 5. Máquina de estados por RFQ

Cada estado é um evento na T21 (`Campo26 = "AUTO:<pacote>"`, `Campo27 = <estado>`, `Campo31 = JSON com o snapshot e os dados do passo`), no padrão `SELECAO:` / `APROVSEL:` que já existe.

```
elegivel
  └─► convidando ──► aguardando_propostas ──► comparando ──► [negociando] ──► selecionado
                         │  (prazo / todos responderam / mínimo atingido)          │
                         └─► sem_propostas_suficientes ─────► DEVOLVIDO_HUMANO     │
                                                                                    ▼
                                                                   aprovacao_selecao
                                                       (≤ teto auto? robô aprova : humano)
                                                                                    ▼
                                                notificado ──► oc_gerada ──► enviado_erp ──► CONCLUIDO
Qualquer falha / regra não atendida ──────────────────────────────────────► DEVOLVIDO_HUMANO (motivo)
Modo sombra: executa até "selecionado", grava "SOMBRA: teria comprado..." e devolve ao humano
```

### Passo a passo (o que o orquestrador chama)

| Estado | Ação | Reuso |
|--------|------|-------|
| **convidando** | 1. Busca homologados: Clientes `Fornecedor=S` + tag `AutoCompra: S` + categoria compatível. 2. Ordena por histórico (taxa de vitória, prazo de resposta, última participação), via `Buscar_Fornecedor_Cadastro`. 3. Convida os N melhores (até o máximo configurado). 4. Aplica o setup padrão da categoria, ou um template de setup. | 8451 `Buscar_Fornecedor_Cadastro` + `Convidar_Fornecedor`; 8195 `SalvarSetupRFQ` / T27 |
| **aguardando_propostas** | A cada execução do Cron: conta as respostas. Fecha quando **todos responderam**, ou quando **atingiu o mínimo e passou X% do prazo**, ou quando **venceu o prazo**. Envia lembretes conforme a T8. | 8495 `FUPAuto`, T6/T7 |
| **comparando** | Gera o Mapa (nota por preço, prazo, condições e histórico) + conformidade (prazo máx., pagamento, regras de aceite). | 8495 `Mapa` / `MapaMatriz` |
| **negociando** (opcional) | Se o melhor preço está acima do preço de referência do catálogo + X%, abre a negociação automática com preço-alvo = referência, por no máximo N rodadas. | 8495 `SalvarRegrasNegociacao` / `AvancarRodadaNegociacao` (8557) |
| **selecionado** | Escolhe o vencedor por linha: maior nota **entre os conformes**. Empate: menor preço, depois menor prazo. Sem divisão de quantidade na fase 1. | 8495 `SalvarSelecao` |
| **aprovacao_selecao** | Se o total ≤ teto da compra automática **e** ≤ variação máxima sobre o estimado da RC: o robô aprova (evento `SelecaoAprovada` por "Robô Nexo"). Senão: `SolicitarAprovacaoSelecao` para o humano da faixa (IAG-176), e a trilha **pausa** até a decisão. | 8784 `SolicitarAprovacaoSelecao` / `DecidirAprovacaoSelecao` |
| **notificado** | Avisa vencedores e perdedores (sem expor preço a quem perdeu). | 8495 `NotificarResultado` |
| **oc_gerada / enviado_erp** | Empacota a OC e envia ao ERP. Sem ERP, para em "aguardando integração", o que já conta como concluído para o robô. | 8495 `EmpacotarOC` / `EnviarERP` |

### Travas de decisão (o robô devolve ao humano se...)
- Menos propostas conformes do que o mínimo.
- Melhor preço > preço de referência + X% (e a negociação, se ligada, não resolveu).
- Total > valor estimado da RC + Y%.
- Diferença de nota entre o 1º e o 2º colocado < Z pontos (escolha "apertada" demais para o robô).
- Fornecedor vencedor perdeu a homologação no meio do caminho.
- Qualquer erro HTTP depois de 3 tentativas.

---

## 6. Configurações novas (seção 12 do menu vertical da tela 8276)

Tudo gravado em **um evento `CFG:compra_automatica`** na T21, em JSON. Não precisa criar Table nem coluna. Toda RFQ que entra na trilha recebe uma cópia (snapshot).

| Grupo | Campo | Tipo | Padrão |
|-------|-------|------|--------|
| Geral | Compra automática ativa | toggle | OFF |
| | Modo | sombra / real | sombra |
| | Pausa de emergência (kill switch) | botão | — |
| Elegibilidade | Categorias liberadas | chips | nenhuma |
| | Teto por RC (R$) | número | 5.000 |
| | Exigir itens do catálogo | toggle | ON |
| | Urgências permitidas | chips | Baixa/Média/Alta |
| | Limite diário / mensal (R$) | número | 20.000 / 100.000 |
| Cotação | Mín. de homologados convidados / máx. | número | 2 / 5 |
| | Encerrar ao atingir o mínimo após % do prazo | % | 60 |
| | Prazo de resposta da trilha automática (dias) | número | usa a T8 |
| Decisão | Variação máx. sobre preço de referência (%) | número | 10 |
| | Variação máx. sobre valor estimado da RC (%) | número | 5 |
| | Diferença mínima de nota 1º × 2º | pontos | 5 |
| | Negociação automática antes de escolher | toggle + rodadas | OFF / 2 |
| Aprovação | Robô aprova a seleção até (R$) | número | = teto |
| Avisos | Notificar comprador da categoria a cada compra automática | toggle | ON |
| | Resumo diário por e-mail | toggle | ON |

**Comportamento liga/desliga:**
- Geral OFF: nenhuma RC entra; as já em andamento terminam com o snapshot delas, ou são devolvidas, conforme a opção "ao desligar: concluir / devolver".
- Pausa: o Cron não avança nenhuma RFQ até despausar.

Na **Central de Compradores** (aba Fornecedores): checkbox "Liberado para compra automática" + categorias liberadas por fornecedor.

---

## 7. Arquitetura

- **Maestro novo:** `Nexo - Compra Automática (Orquestrador)`.
  - Ações:
    - `Avaliar` (chamada pelo 8162 ao aprovar, ou pelo Cron).
    - `Tick` (Cron: avança todas as RFQs em trilha, no máximo M por execução para caber no tempo do Maestro).
    - `Status`, `Pausar` / `Retomar`, `DevolverHumano`.
    - `LerConfig` / `SalvarConfig`, com guard HMAC master.
  - Blocos Python com `#python,resultado!` (para não vazar token). URLs de Table montadas no código (sem `CST_`). Retry com espera nos erros 500/413.
- **Cron novo:** `CRON_nexo_compra_automatica`, a cada 30 min, chama `Tick`. Criação manual pelo Ronaldo.
- **Alterações pequenas em Maestros existentes:**
  - 8162 `Aprovar`: depois de criar a RFQ, chama `Avaliar` (1 chamada HTTP, sem esperar).
  - 8195 Dossiê: selo "Compra automática: <estado>" + botão "assumir manualmente".
  - 8276: seção 12.
  - 8784: checkbox de homologação para compra automática.
- **Painel:** Torre de Controle (8704) ganha os cards "Em trilha automática", "Devolvidas ao humano (motivos)", "Economia vs. referência" e "Decisões em modo sombra a conferir".

---

## 8. Fases e esforço (cenário 6 h/dia, com Kiro)

| Fase | Entrega | Esforço |
|------|---------|---------|
| 0 | Pré-requisitos P1–P3 + decisão de homologação com o Rodrigo | 1 dia |
| 1 | Orquestrador: elegibilidade + convidar homologados + aguardar + comparar + selecionar, **só em modo sombra** | 3 dias |
| 2 | Seção 12 de configuração + checkbox na Central + selo no Dossiê | 1,5 dia |
| 3 | Modo real: aprovação da seleção pelo robô até o teto + notificação + OC/ERP | 2 dias |
| 4 | Negociação automática opcional + painel na Torre + resumo diário | 1,5 dia |
| 5 | Homologação ponta a ponta com o Rodrigo (dataset `nexo_rcs_carga_teste_500_v2.csv`) | 1 dia |
| | **Total** | **≈ 10 dias úteis** |

---

## 9. Testes de aceite (formato "pronto quando")

- [ ] Com o módulo OFF, 10 RCs elegíveis seguem 100% manuais (regressão).
- [ ] Em modo sombra, nenhum e-mail de resultado, OC ou envio ao ERP sai; os eventos `SOMBRA:` registram a escolha que o robô faria.
- [ ] RC acima do teto, categoria não liberada, item fora do catálogo ou urgência crítica → `nao_elegivel`, com o motivo correto.
- [ ] Só fornecedores com `AutoCompra: S` e da categoria certa são convidados (verificado por e-mail recebido e pela T6).
- [ ] Rodar o Cron duas vezes seguidas não duplica convite, lembrete, notificação nem OC.
- [ ] Proposta fora do prazo máximo ou do pagamento aceito nunca vence.
- [ ] Total acima do "robô aprova até" → vai para o aprovador humano da faixa e a trilha pausa.
- [ ] Mudar a configuração com uma RFQ em andamento não altera essa RFQ (snapshot).
- [ ] O kill switch para o avanço em, no máximo, 1 ciclo do Cron.
- [ ] Os perdedores não recebem preço de ninguém.
- [ ] Todos os passos aparecem no Histórico da RFQ (T10) com "Robô Nexo".

---

## 10. Riscos

| Risco | Mitigação |
|-------|-----------|
| Robô compra errado em escala | Modo sombra obrigatório, teto por RC, limites diário/mensal, kill switch |
| Cartel / poucos homologados | Mínimo de convidados; alerta se o mesmo fornecedor vence > X% das compras da categoria |
| Preço de referência do catálogo desatualizado | Variação máxima também sobre o valor estimado da RC; aviso quando a referência tiver mais de 90 dias |
| Fornecedor responde por e-mail, fora do portal | Não conta como proposta (o Nexo não lê caixa de entrada); o lembrete reforça o link do portal |
| Limites da plataforma (payload ~150 KB, 413/500, bloqueio de Table ao editar estrutura) | Nenhuma Table nova; eventos pequenos na T21; retry com espera; no máximo M RFQs por ciclo |
| Tela 8276 sem autenticação | Seção 12 só no 8276 depois de colocar o guard HMAC master (mapa §5.3); até lá, configurar pelo 8784 |

---

## 11. Decisões pendentes com o Rodrigo
1. Critério de "homologado para compra automática": a tag por fornecedor é suficiente, ou exige também documentação/CNPJ ativo? (Homologação com CNPJ/sanções está no projeto Nexo Azure.)
2. Teto inicial por RC e limites mensais.
3. A negociação automática entra na fase 1 ou só depois?
4. Divisão de quantidade entre fornecedores pelo robô: fase 1 = **não** (vencedor único por linha).
5. Quem recebe o resumo diário e as devoluções ao humano: o comprador da categoria ou o master?
