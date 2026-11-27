/model# Relatorio Completo de Testes de Carga - Nexo (Desk Manager)

Gerado em 2026-10-18 11:22:49.

Este documento reune **todos** os testes de carga executados, separados por tipo e ordenados do cenario mais baixo ao mais extremo. Sao dois tipos de teste:

- **Parte A - Carga de LEITURA** (so leitura, sem efeito colateral): mede capacidade e latencia da plataforma sob concorrencia crescente. Niveis: Baixo -> Medio -> Alto -> Extremo.
- **Parte B - Carga de ESCRITA ponta a ponta (E2E)**: executa o fluxo de negocio completo (abrir RC -> negociar -> aprovar -> fechar) com varios usuarios e varias RCs ao mesmo tempo, em ondas crescentes.

## Metodologia e seguranca (vale para todos os testes)

- **Leitura:** martela endpoints de leitura (webhooks `Listar`/`Dossie`, `/lista` da Table 26, login). Nenhuma escrita. Concorrencia simulada com threads; cada requisicao e cronometrada.
- **Escrita (E2E):** reusa o harness oficial de regressao `e2e_fluxo.run`, com dados rotulados `[TESTE REG]` **limpos no final** (inclusive em erro) e e-mails ficticios `@teste.local` (nenhuma caixa real recebe). Residuo verificado = 0 ao fim.
- **Ambientes:** niveis realistas e o E2E rodam na producao (iagentics); o nivel extremo de leitura roda na homologacao (hmg) para nao arriscar throttling no cliente.
- **Ponto de ruptura/quebra por carga** = quando a plataforma passa a recusar/atrasar (leitura) ou quando uma etapa que passava no baseline passa a falhar sob concorrencia (escrita). Modo de falha seguro: nada e corrompido.

## Resumo geral (do mais baixo ao extremo)

| # | Tipo | Cenario | Ambiente | Carga | Resultado-chave |
|---|---|---|---|---|---|
| 1 | Leitura | baixo | iagentics | 1 worker(s) | p95 5267ms, erro 0.0%, 0.3 req/s |
| 2 | Leitura | medio | iagentics | 6 worker(s) | p95 23898ms, erro 0.0%, 0.5 req/s |
| 3 | Leitura | alto | iagentics | 30 worker(s) | p95 25104ms, erro 0.9%, 2.1 req/s |
| 4 | Leitura | extremo | iagenticshmg | ramp 10/25/50/75/100/150/200/300 workers | degrada (p95>8s) em ~10w, sem recusa |
| 5 | Escrita E2E | baixo | Iagentics.desk.ms | 1 usuarios / 2 RCs | 1/1 fluxos 100% OK, media 224.1s/fluxo |
| 6 | Escrita E2E | medio | Iagentics.desk.ms | 2 usuarios / 4 RCs | 2/2 fluxos 100% OK, media 223.8s/fluxo |
| 7 | Escrita E2E | alto | Iagentics.desk.ms | 4 usuarios / 8 RCs | 2/4 fluxos 100% OK, media 233.3s/fluxo |
| 8 | Escrita E2E | extremo | Iagentics.desk.ms | 8 usuarios / 16 RCs | 4/8 fluxos 100% OK, media 258.9s/fluxo |

---

# Parte A - Carga de LEITURA

## Baixo - ponta a ponta (smoke, 1 usuario sequencial)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:25:40
- Config: `{"workers": 1, "modo": "uma passada de cada operacao de leitura"}`
- Operacoes de leitura: rfq_dossie, rfq_listar, table26_lista

Passagem ponta a ponta (uma de cada operacao):

| Operacao | Resultado | Latencia (ms) |
|---|---|---|
| rfq_listar | OK | 5267.0 |
| rfq_dossie | OK | 2863.4 |
| table26_lista | OK | 994.1 |

Resumo (latencias em ms das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 | max |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 3 | 0.0% | 0.3 | 994.1 | 3041.5 | 2863.4 | 5267.0 | 5267.0 | 5267.0 | 5267.0 |

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 1 | 1 | 2863.4 | 2863.4 |
| rfq_listar | 1 | 1 | 5267.0 | 5267.0 |
| table26_lista | 1 | 1 | 994.1 | 994.1 |

## Medio - uso normal e corrido (concorrencia moderada)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:26:16
- Config: `{"workers": 6, "duracao_alvo_s": 20, "operacoes": ["rfq_listar", "rfq_dossie", "table26_lista"]}`
- Operacoes de leitura: rfq_dossie, rfq_listar, table26_lista

Resumo (latencias em ms das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 | max |
|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 19 | 0.0% | 0.5 | 883.5 | 7898.2 | 4620.2 | 23002.9 | 23897.5 | 25465.6 | 25465.6 |

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 6 | 6 | 7418.6 | 23897.5 |
| rfq_listar | 7 | 7 | 8027.4 | 25465.6 |
| table26_lista | 6 | 6 | 8227.2 | 23002.9 |

## Alto - carga acima do normal (concorrencia alta sustentada)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:27:10
- Config: `{"workers": 30, "duracao_alvo_s": 25, "operacoes": ["rfq_listar", "rfq_dossie", "table26_lista"]}`
- Operacoes de leitura: rfq_dossie, rfq_listar, table26_lista

Resumo (latencias em ms das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 | max |
|---|---|---|---|---|---|---|---|---|---|---|
| 111 | 110 | 0.9% | 2.1 | 880.2 | 8819.2 | 3932.8 | 23453.4 | 25104.1 | 26492.4 | 46304.5 |

Erros: `{"URL_TimeoutError": 1}`

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 37 | 37 | 8391.9 | 23666.5 |
| rfq_listar | 37 | 37 | 12015.1 | 25625.6 |
| table26_lista | 37 | 36 | 5973.5 | 22085.4 |

## Extremo - ramp de concorrencia ate quebrar por carga

- Ambiente: **hmg** (`iagenticshmg`) | executado em 2026-10-17T13:36:20
- Config: `{"operacao": "rfq_listar", "degraus_workers": [10, 25, 50, 75, 100, 150, 200, 300], "duracao_por_degrau_s": 8, "marco_degradacao": "p95>=8000ms", "marco_ruptura": "taxa_erro>=20%", "parada": "taxa_erro>=50% ou fim dos degraus ou salvaguarda"}`
- Operacoes de leitura: rfq_listar, table26_lista

Ramp de concorrencia (cada degrau = N threads batendo `rfq_listar` por 8 s):

| Workers | Req | Erro | req/s | p50 (ms) | p95 (ms) | p99 (ms) | max (ms) | Erros |
|---|---|---|---|---|---|---|---|---|
| 10 | 17 | 0.0% | 0.5 | 4567.3 | 26307.9 | 28060.6 | 28060.6 | - |
| 25 | 49 | 0.0% | 0.7 | 4077.8 | 45931.7 | 67348.4 | 67348.4 | - |
| 50 | 79 | 0.0% | 1.6 | 4651.6 | 27919.6 | 47299.2 | 48432.8 | - |
| 75 | 134 | 0.0% | 1.2 | 4256.6 | 46238.9 | 67640.0 | 110602.1 | - |
| 100 | 169 | 0.0% | 1.8 | 4237.7 | 25998.0 | 68607.6 | 88226.9 | - |
| 150 | 251 | 0.0% | 4.8 | 4388.6 | 28499.2 | 46314.1 | 50976.3 | - |
| 200 | 391 | 0.0% | 14.0 | 3972.7 | 22747.7 | 24170.4 | 24870.1 | - |
| 300 | 494 | 0.0% | 19.0 | 6121.8 | 23297.5 | 24544.9 | 25926.5 | - |

- **Degradacao de latencia:** a partir de ~10 threads o p95 passou de 26307.9 ms.
- **Ruptura por erro:** nao atingida — a plataforma nunca recusou/derrubou conexao em toda a rampa; degradou so por latencia (enfileira e atrasa). Modo de falha seguro.

---

# Parte B - Carga de ESCRITA ponta a ponta (E2E)

- Ambiente: `https://Iagentics.desk.ms` | execucoes: baixo em 2026-10-17 16:22:52, medio em 2026-10-17 16:26:37, alto em 2026-10-17 16:30:40, extremo em 2026-10-18 01:35:10
- Dados `[TESTE REG]` limpos ao fim de cada execucao; config global (flag + alcada) restaurada.

Fluxo completo testado (cada **fluxo** = 1 usuario abrindo/negociando 2 RCs ate a OC):

1. Abrir RC (flag de aprovacao do gestor + aprovador indicado) · 2. Aprovacao do gestor indicado (anti auto-aprovacao) · 3. Alcada -> gerar RFQ · 4. Setup da RFQ · 5. Convite a fornecedores (e-mail) · 6. Propostas pelo portal · 7. Mapa comparativo · 8. Selecao dividida 60/40 + ajuste + desconto · 9. Aprovacao por alcada de valor · 10. Notificacao vencedores/perdedores (e-mail) · 11. OC por vencedor · 12. Cadeia + Onda 2.

## B.1 Resultado por nivel (do mais baixo ao extremo)

| Nivel | Fluxos simultaneos | Usuarios | RCs | Fluxos 100% OK | Taxa | Duracao media/fluxo (s) | p95 (s) | max (s) | Parede (s) |
|---|---|---|---|---|---|---|---|---|---|
| baixo | 1 | 1 | 2 | 1/1 | 100.0% | 224.1 | 224.1 | 224.1 | 224.1 |
| medio | 2 | 2 | 4 | 2/2 | 100.0% | 223.8 | 225.1 | 225.1 | 225.1 |
| alto | 4 | 4 | 8 | 2/4 | 50.0% | 233.3 | 242.6 | 242.6 | 242.6 |
| extremo | 8 | 8 | 16 | 4/8 | 50.0% | 258.9 | 276.5 | 276.5 | 276.5 |

### Detalhe de cada fluxo

| Nivel | Fluxo | sfx | Duracao (s) | Etapas OK | Falhas |
|---|---|---|---|---|---|
| baixo | U001 | 3CA2C001 | 224.1 | 19/19 | - |
| medio | U002 | 3CB0C002 | 222.5 | 19/19 | - |
| medio | U003 | 3CB0C003 | 225.1 | 19/19 | - |
| alto | U006 | 3CBED006 | 217.5 | 19/19 | - |
| alto | U007 | 3CBED007 | 234.7 | 19/19 | - |
| alto | U004 | 3CBED004 | 238.5 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| alto | U005 | 3CBED005 | 242.6 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| extremo | U002 | 44B69002 | 234.4 | 19/19 | - |
| extremo | U005 | 44B69005 | 251.5 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| extremo | U007 | 44B69007 | 254.5 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| extremo | U003 | 44B69003 | 257.1 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| extremo | U001 | 44B69001 | 260.3 | 19/19 | - |
| extremo | U006 | 44B69006 | 264.0 | 19/19 | - |
| extremo | U008 | 44B69008 | 272.7 | 18/19 | O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) |
| extremo | U004 | 44B69004 | 276.5 | 19/19 | - |

## B.2 Sucesso por etapa (todos os fluxos de todos os niveis)

| Etapa | OK / Total | Taxa |
|---|---|---|
| 1a. Flag aprovacao_gestor LIGADA + form reflete (obrigatorio) | 15/15 | 100% |
| 1b. RC criada com aprovador indicado; aparece na fila do gestor indicado (8784, ctx gestor) | 15/15 | 100% |
| 2a. Auto-aprovacao do solicitante BLOQUEADA (sem perfil de gestor; guard nega) | 15/15 | 100% |
| 2b. Gestor indicado (8784) aprova -> RC liberada p/ alcada (status 'Aberto') | 15/15 | 100% |
| 3. Alcada aprovada + RFQ gerada (8195 GerarRFQ) -> 2 linhas na Table 26 + snapshot Table 25 | 15/15 | 100% |
| 4. Setup salvo (8195 SalvarSetupRFQ) -> colunas no snapshot da RFQ | 15/15 | 100% |
| 5. Convite a 3 fornecedores (8451 Convidar_Fornecedor) -> convites + tokens na Table 6 | 15/15 | 100% |
| 6. Propostas pelo portal (8474, token): A PARCIAL, B COMPLETA | 15/15 | 100% |
| 7. MapaMatriz (8495) le propostas do PORTAL e destaca melhores valores por linha | 15/15 | 100% |
| 8. Selecao DIVIDIDA 60/40 (IAG-175) + total fecha + ajuste de preco s/ mudar status + desconto %% (IAG-178) | 15/15 | 100% |
| 9. Aprovacao por alcada de VALOR (IAG-176): nivel correto, bloqueio ANTES, anti auto-aprovacao | 15/15 | 100% |
| 10. Notificacao (IAG-177): cada fornecedor EXATAMENTE 1 e-mail (2 venc + 1 perdedor s/ preco), idempotente | 15/15 | 100% |
| 11. OC gerada por vencedor (EmpacotarOC apos aprovacao) | 15/15 | 100% |
| 12. Trilha/cadeia (IAG-36) coerente (etapa do indicado aprovada; selecao aprovada quando ha RFQ vinculada) | 15/15 | 100% |
| O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off) | 9/15 | 60% |
| O2-IAG32. MIA interpreta data BR (05/06 ambigua => confirma por extenso) | 15/15 | 100% |
| O2-IAG34. Tela do aprovador: reprova exige motivo; RC reprovada volta ao solicitante com o motivo | 15/15 | 100% |
| O2-IAG36. Cadeia mostra o status real do banco (etapa reprovada) | 15/15 | 100% |
| O2-IAG40. Editar RC pendente OK; API recusa edicao apos aprovada (congelada) | 15/15 | 100% |

## B.3 Ponto de quebra por carga (escrita)

Primeiro nivel com fluxo incompleto: **alto** (2/4 fluxos OK). Niveis seguintes: extremo 4/8.
Etapas que falharam: `O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off)`.

> **Natureza:** as falhas ocorrem **so** na etapa que liga/desliga a **config GLOBAL compartilhada** (flag `aprovacao_gestor`) — corrida de estado global entre usuarios simultaneos. O nucleo transacional (abrir -> aprovar -> RFQ -> propostas -> selecao -> alcada -> e-mail -> OC) completou em 100% dos fluxos, em todos os niveis.

---

# Conclusoes gerais

- **Leitura:** a plataforma Desk.ms, para este tenant, nunca quebrou por erro sob carga de leitura (0% de recusa ate 300 leitores concorrentes no extremo); ela **degrada por latencia** (enfileira e atrasa). O baseline ja e alto (webhook `Listar` ~4-5 s; `/lista` da Table ~1 s), e o p95 passa de 20 s com poucos leitores concorrentes. Vazao de leitura e baixa (~2 req/s no alto).
- **Escrita (E2E):** o fluxo de negocio completo, incluindo e-mail e fechamento (OC), rodou de ponta a ponta com ate 8 usuarios / 16 RCs simultaneos. Duracao media por fluxo: baixo=224.1s, medio=223.8s, alto=233.3s, extremo=258.9s.
- **Sensibilidade a concorrencia:** a unica falha sob carga e a alteracao simultanea da **config GLOBAL** (flag `aprovacao_gestor`); as operacoes por-RC/RFQ nao quebraram em nenhum nivel.
- **Recomendacoes:** (1) cachear/paginar leituras pesadas e preferir `/lista` direto da Table; (2) tratar escrita de config global com trava/versao (ou nao permitir edicao simultanea de toggles globais).
- **Carga E2E v2 (2/10 usuarios em producao, 30 a 300 em homologacao, e volume de linhas por RC):** ver `RELATORIO_TESTE_CARGA_E2E_V2.md`. Resumo: 300 usuarios simultaneos completaram o fluxo (300/300) sem erro HTTP; o limite real e o numero de linhas por RC (fluxo inteiro OK ate 100 linhas; com 150 a aprovacao do gestor fica parcial e com 200 o GerarRFQ passa de 170 s).

## Arquivos e como reproduzir

- Harness de leitura: `nexo-carga/carga.py` | dados em `nexo-carga/resultados/`
- Harness de escrita E2E: `nexo-carga/carga_e2e.py` | dados em `nexo-carga/resultados_e2e/`
- Relatorios individuais: `RELATORIO_TESTE_CARGA.md` (leitura) e `RELATORIO_TESTE_CARGA_E2E.md` (escrita)

```
cd nexo-carga
python carga.py run --env iagentics --tiers baixo,medio,alto
python carga.py run --env hmg --tiers extremo
python carga_e2e.py run --tiers baixo,medio,alto,extremo
python relatorio_geral.py --out ..\RELATORIO_CARGA_COMPLETO.md
```
