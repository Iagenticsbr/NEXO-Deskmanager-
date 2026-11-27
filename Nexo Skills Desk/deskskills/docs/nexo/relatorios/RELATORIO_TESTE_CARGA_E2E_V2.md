# Teste de Carga E2E v2 - Nexo (usuarios simultaneos, volume de linhas e gargalos)

Gerado em 2026-10-18 11:22:49.

## Resumo executivo

- **leve, 2 usuarios (prod):** 2/2 fluxos completos ate a OC, tempo medio por fluxo 236.5 s (p95 243.8 s), 0.00% de erro HTTP em 216 chamadas.
- **medio, 10 usuarios (prod):** 10/10 fluxos completos ate a OC, tempo medio por fluxo 240.8 s (p95 250.8 s), 0.00% de erro HTTP em 1080 chamadas.
- **alto, 30 usuarios (hmg):** 29/30 fluxos completos ate a OC, tempo medio por fluxo 185.7 s (p95 212.9 s), 0.03% de erro HTTP em 3061 chamadas.
- **extremo, 30 usuarios (hmg):** 30/30 fluxos completos ate a OC, tempo medio por fluxo 181.6 s (p95 195.9 s), 0.00% de erro HTTP em 3150 chamadas.
- **extremo, 60 usuarios (hmg):** 60/60 fluxos completos ate a OC, tempo medio por fluxo 184.9 s (p95 198.4 s), 0.00% de erro HTTP em 6300 chamadas.
- **extremo, 100 usuarios (hmg):** 100/100 fluxos completos ate a OC, tempo medio por fluxo 180.9 s (p95 193.8 s), 0.00% de erro HTTP em 10500 chamadas.
- **extremo, 200 usuarios (hmg):** 200/200 fluxos completos ate a OC, tempo medio por fluxo 185.1 s (p95 200.3 s), 0.00% de erro HTTP em 21000 chamadas.
- **extremo, 300 usuarios (hmg):** 300/300 fluxos completos ate a OC, tempo medio por fluxo 204.0 s (p95 220.0 s), 0.00% de erro HTTP em 31500 chamadas.
- **Linhas por RC (prod, 1 usuario):** fluxo inteiro OK ate **100 linhas** ; falhou com 150/200 linhas. O tempo cresce quase linear com o numero de linhas (2 linhas = 244 s, 10 linhas = 288 s, 50 linhas = 581 s, 100 linhas = 1021 s, 150 linhas = 1428 s, 200 linhas = 1351 s).

Principais gargalos e riscos (detalhe nas secoes 2, 3 e 5):

1. **Volume de linhas e o limite real, nao a quantidade de usuarios.** `GerarRFQ` (8195) leva ~1,4 s por linha (100 linhas = ~140 s, 150 linhas = ~211 s numa unica chamada). Com 200 linhas a chamada passou do timeout de 170 s do cliente (a tela do comprador ficaria esperando mais de 3 min). `AprovarRCIndicada` (8784) atualiza a RC linha a linha (PUT por linha, timeout 30 s cada): com 150 linhas levou 70 s e **deixou parte das linhas em 'Aguardando Aprovador Indicado'** (aprovacao parcial, sem erro na resposta). Correcao sugerida: processar em lote/assincrono e validar que todas as linhas mudaram antes de responder ok.
2. **Concorrencia de usuarios aguenta bem.** Na homologacao, de 30 a 300 usuarios simultaneos o tempo mediano por fluxo subiu so ~10% e nao houve erro HTTP (a vazao subiu linear ate ~113 req/s). A unica falha foi 1 `504 GATEWAY_TIMEOUT` isolado no nivel alto (1 de 3.061 chamadas). Ressalva: a homologacao nao e a mesma infraestrutura da producao, e alto/extremo rodaram sem SMTP real; o resultado indica que o desenho do fluxo escala, mas a producao precisa ser confirmada com uma rampa curta em horario de baixo uso.
3. **Etapas mais lentas por fluxo** (independem de carga): aprovacao por alcada de valor (~22-30 s; sao ~11 chamadas sequenciais), convite real com e-mail (~25-38 s para 3 fornecedores; cada convite faz provisionamento + 2 SMTP e o 8451 le a Table 25 inteira sem filtro), `MapaMatriz` (~7-10 s por chamada).
4. **Picos de latencia** (p95 15-23 s) aparecem em `SolicitarAjustePreco`, `enviar_proposta`, `MapaMatriz` e `listar_aprovadores` em algumas ondas: sao filas momentaneas, nao viram erro.


## Como foi testado

Cada **usuario** executa o fluxo de negocio inteiro, com escrita real: abre 1 RC com N linhas, o gestor indicado aprova, alcada aprova, gera RFQ, setup, convida 3 fornecedores, 2 fornecedores respondem pelo portal, mapa comparativo, selecao dividida 60/40 com ajuste e desconto, aprovacao por alcada de valor, notificacao de vencedores/perdedores, OC por vencedor, cadeia de aprovacao e os testes da Onda 2 (reprova com motivo, edicao congelada). Os usuarios chegam espalhados em ate 60 s, e cada etapa e cada chamada HTTP sao cronometradas.

- **Niveis:** leve = 2 usuarios, medio = 10 (producao); alto = 30, extremo = rampa 30 -> 60 -> 100 -> 200 -> 300 (homologacao), com parada automatica se mais de 10% dos fluxos falharem ou o tempo mediano passar de 5x o da primeira onda.
- **Config global** (flag `aprovacao_gestor` e faixas de alcada) gravada 1x por nivel e restaurada no fim; o liga/desliga da flag (IAG-31) e testado 1x por nivel, fora dos fluxos, para nao gerar corrida artificial.
- **E-mail:** leve/medio/volume de linhas usam o convite real (8451, SMTP para `@teste.local`); alto/extremo gravam o convite com o mesmo formato do 8451, sem SMTP (evita centenas de e-mails devolvidos). A notificacao de resultado roda em modo validado (`simular`) em todos.
- **Limpeza:** cada fluxo apaga seus dados `[TESTE REG]`; varredura por execucao e checagem de residuo no fim.

## 1. Resultado por nivel de usuarios simultaneos

| Nivel | Ambiente | Usuarios | Fluxos 100% | Nucleo OK | Fluxo media (s) | p95 (s) | max (s) | Parede (s) | Fluxos/min | Req HTTP | Erro HTTP | Req/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| leve | prod | 2 | 2/2 | 2/2 | 236.5 | 243.8 | 243.8 | 244.8 | 0.49 | 216 | 0.00% | 0.88 |
| medio | prod | 10 | 10/10 | 10/10 | 240.8 | 250.8 | 250.8 | 254.1 | 2.36 | 1080 | 0.00% | 4.25 |
| alto | hmg | 30 | 29/30 | 29/30 | 185.7 | 212.9 | 216.6 | 222.8 | 8.08 | 3061 | 0.03% | 13.74 |
| extremo | hmg | 30 | 30/30 | 30/30 | 181.6 | 195.9 | 200.2 | 209.5 | 8.59 | 3150 | 0.00% | 15.04 |
| extremo | hmg | 60 | 60/60 | 60/60 | 184.9 | 198.4 | 199.0 | 225.6 | 15.96 | 6300 | 0.00% | 27.92 |
| extremo | hmg | 100 | 100/100 | 100/100 | 180.9 | 193.8 | 201.9 | 242.8 | 24.71 | 10500 | 0.00% | 43.24 |
| extremo | hmg | 200 | 200/200 | 200/200 | 185.1 | 200.3 | 214.8 | 269.2 | 44.58 | 21000 | 0.00% | 78.01 |
| extremo | hmg | 300 | 300/300 | 300/300 | 204.0 | 220.0 | 239.9 | 278.9 | 64.53 | 31500 | 0.00% | 112.93 |

Nucleo = etapas 1 a 12 (da RC ate a OC e cadeia). Fluxo 100% = nucleo + Onda 2.

- leve: IAG-31 (liga/desliga flag): OK.
- medio: IAG-31 (liga/desliga flag): OK.
- alto: IAG-31 (liga/desliga flag): OK.
- extremo: IAG-31 (liga/desliga flag): OK.

## 2. Onde esta o gargalo: tempo medio por etapa (s), por nivel

| Etapa | leve 2u | medio 10u | alto 30u | extremo 30u | extremo 60u | extremo 100u | extremo 200u | extremo 300u |
|---|---|---|---|---|---|---|---|---|
| 1a. Form reflete flag aprovacao_gestor LIGADA (obrigatorio) | 2.8 | 3.6 | 3.2 | 2.0 | 2.0 | 2.0 | 2.3 | 2.2 |
| 1b. RC criada (N linhas) com aprovador indicado; aparece na fila do g… | 9.8 | 8.3 | 8.5 | 7.5 | 7.3 | 7.5 | 8.0 | 8.1 |
| 2a. Auto-aprovacao do solicitante BLOQUEADA | 1.6 | 1.3 | 2.4 | 1.1 | 1.1 | 1.1 | 1.3 | 1.2 |
| 2b. Gestor indicado aprova -> todas as linhas 'Aberto' | 6.3 | 7.5 | 5.8 | 5.5 | 5.3 | 5.5 | 5.7 | 5.8 |
| 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na Table 26 | 13.5 | 13.5 | 13.4 | 12.4 | 12.1 | 12.4 | 12.7 | 12.8 |
| 4. Setup salvo (SalvarSetupRFQ) -> colunas no snapshot | 3.5 | 3.5 | 3.4 | 3.3 | 4.1 | 3.2 | 3.9 | 3.6 |
| 5. Convite a 3 fornecedores -> convites + tokens na Table 6 (real) | 28.5 | 38.5 | - | - | - | - | - | - |
| 6. Propostas pelo portal (token): A parcial, B completa (N linhas) | 12.0 | 13.1 | 12.2 | 10.4 | 13.2 | 10.7 | 11.0 | 11.4 |
| 7. MapaMatriz le propostas e destaca melhores valores (N linhas) | 7.9 | 8.0 | 8.5 | 7.9 | 8.7 | 7.4 | 7.8 | 7.9 |
| 8. Selecao dividida 60/40 + total fecha + ajuste s/ mudar status + de… | 12.7 | 13.2 | 12.2 | 11.6 | 11.0 | 11.7 | 10.5 | 11.2 |
| 9. Aprovacao por alcada de VALOR: nivel correto, bloqueio antes, anti… | 27.4 | 24.2 | 23.8 | 21.5 | 21.6 | 23.8 | 23.7 | 29.1 |
| 10. Notificacao: 1 e-mail por fornecedor (2 venc + 1 perdedor s/ prec… | 8.1 | 8.8 | 6.9 | 6.7 | 7.2 | 7.2 | 7.6 | 10.9 |
| 11. OC gerada por vencedor (EmpacotarOC) | 9.6 | 9.8 | 8.6 | 8.6 | 8.9 | 8.7 | 9.2 | 11.5 |
| 12. Trilha/cadeia coerente | 3.7 | 3.1 | 2.7 | 2.9 | 2.8 | 2.9 | 3.1 | 4.2 |
| O2-IAG34. Reprova exige motivo; RC reprovada volta ao solicitante | 10.9 | 9.7 | 9.0 | 9.5 | 9.0 | 9.0 | 9.1 | 10.2 |
| O2-IAG36. Cadeia mostra etapa reprovada | 3.0 | 3.0 | 2.7 | 3.7 | 2.8 | 2.9 | 2.9 | 3.9 |
| O2-IAG40. Editar RC pendente OK; recusa apos aprovada | 15.6 | 14.6 | 14.4 | 14.5 | 13.7 | 14.0 | 14.1 | 15.5 |
| EXCECAO no fluxo | - | - | 0.5 (0/1 ok) | - | - | - | - | - |
| 5. Convite a 3 fornecedores -> convites + tokens na Table 6 (sim) | - | - | 5.5 | 5.6 | 5.7 | 5.5 | 5.6 | 5.8 |

Etapas que **mais pioram** com a carga (2 -> 300 usuarios):

- 10. Notificacao: 1 e-mail por fornecedor (2 venc + 1 perdedor s/ preco), idempotente: 1.3x (chega a 10.9 s em media)
- O2-IAG36. Cadeia mostra etapa reprovada: 1.3x (chega a 3.9 s em media)
- 11. OC gerada por vencedor (EmpacotarOC): 1.2x (chega a 11.5 s em media)
- 12. Trilha/cadeia coerente: 1.1x (chega a 4.2 s em media)
- 9. Aprovacao por alcada de VALOR: nivel correto, bloqueio antes, anti auto-aprovacao: 1.1x (chega a 29.1 s em media)

## 3. Endpoints mais lentos (acoes de webhook e Tables) no nivel mais alto executado

Nivel extremo, 300 usuarios (homologacao (iagenticshmg)):

| Endpoint | Chamadas | Erros | media (ms) | p50 | p95 | max |
|---|---|---|---|---|---|---|
| MapaMatriz | 300 | 0 | 7869.6 | 7379.1 | 9329.7 | 26104.4 |
| EmpacotarOC | 600 | 0 | 5049.0 | 4989.7 | 9002.9 | 21670.3 |
| NotificarResultado | 900 | 0 | 4409.9 | 4252.6 | 6761.1 | 27988.4 |
| enviar_proposta | 600 | 0 | 4239.6 | 3584.0 | 6411.2 | 23453.2 |
| GerarRFQ | 300 | 0 | 4154.3 | 3880.4 | 5998.8 | 11345.0 |
| CadeiaAprovacaoRC | 600 | 0 | 4047.3 | 3925.9 | 5681.1 | 8571.8 |
| SugerirAprovadorSelecao | 300 | 0 | 3662.7 | 3103.3 | 5184.0 | 22799.5 |
| SolicitarAprovacaoSelecao | 600 | 0 | 3100.2 | 2828.9 | 5101.7 | 22384.2 |
| SolicitarAjustePreco | 300 | 0 | 3664.8 | 3287.8 | 5088.5 | 23419.1 |
| DecidirAprovacaoSelecao | 600 | 0 | 2868.9 | 2550.0 | 4356.5 | 22421.2 |
| SalvarSelecao | 600 | 0 | 2824.5 | 2347.0 | 4063.2 | 22761.7 |
| EditarRC | 600 | 0 | 2400.1 | 2471.0 | 3831.4 | 5689.2 |
| AprovarRCIndicada | 900 | 0 | 2236.7 | 2378.3 | 3719.6 | 19687.3 |
| ReprovarRCIndicada | 600 | 0 | 2134.0 | 2141.3 | 3559.4 | 17551.5 |
| ListarPendenciasAprovadorIndicado | 300 | 0 | 2338.0 | 2224.8 | 3273.0 | 5118.2 |

Comparacao do p95 (ms) dos 8 endpoints mais lentos: leve 2u vs extremo 300u

| Endpoint | p95 2u | p95 300u | fator |
|---|---|---|---|
| MapaMatriz | 8023.7 | 9329.7 | 1.2x |
| EmpacotarOC | 5792.6 | 9002.9 | 1.6x |
| NotificarResultado | 4545.2 | 6761.1 | 1.5x |
| enviar_proposta | 5137.5 | 6411.2 | 1.2x |
| GerarRFQ | 4546.8 | 5998.8 | 1.3x |
| CadeiaAprovacaoRC | 4436.5 | 5681.1 | 1.3x |
| SugerirAprovadorSelecao | 3077.7 | 5184.0 | 1.7x |
| SolicitarAprovacaoSelecao | 3587.8 | 5101.7 | 1.4x |

## 4. Falhas observadas

| Etapa | Onde (nivel: qtd) | Exemplo do detalhe |
|---|---|---|
| EXCECAO no fluxo | alto 30u: 1 | EXCECAO no fluxo (HTTPError: HTTP Error 504: GATEWAY_TIMEOUT) |

## 5. Quantas linhas cabem numa RC (1 usuario, fluxo completo)

Ambiente: producao (iagentics) (https://iagentics.desk.ms).

| Linhas/RC | Fluxo OK | Nucleo OK | Duracao (s) | Req HTTP | Erros HTTP | Etapa mais lenta |
|---|---|---|---|---|---|---|
| 2 | sim | sim | 244.2 | 108 | 0 | 5. Convite a 3 fornecedores -> convites + tokens … (37.8 s) |
| 10 | sim | sim | 287.6 | 156 | 0 | 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na … (35.2 s) |
| 50 | sim | sim | 581.0 | 396 | 0 | 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na … (117.0 s) |
| 100 | sim | sim | 1020.8 | 696 | 0 | 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na … (245.5 s) |
| 150 | nao | nao | 1428.2 | 996 | 0 | 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na … (378.8 s) |
| 200 | nao | nao | 1350.6 | 1027 | 1 | EXCECAO no fluxo (383.3 s) |

Tempo por etapa (s) conforme cresce o numero de linhas:

| Etapa | 2 linhas | 10 linhas | 50 linhas | 100 linhas | 150 linhas | 200 linhas |
|---|---|---|---|---|---|---|
| 1a. Form reflete flag aprovacao_gestor LIGADA (obrigatorio) | 2.8 | 2.7 | 2.1 | 2.3 | 2.3 | 2.3 |
| 1b. RC criada (N linhas) com aprovador indicado; aparece na fila do g… | 7.3 | 17.5 | 56.2 | 107.4 | 161.8 | 214.1 |
| 2a. Auto-aprovacao do solicitante BLOQUEADA | 1.1 | 1.4 | 1.1 | 1.1 | 1.2 | 1.1 |
| 2b. Gestor indicado aprova -> todas as linhas 'Aberto' | 5.5 | 9.1 | 32.1 | 56.7 | 73.9 FALHA | 115.2 |
| 3. Alcada + RFQ gerada (GerarRFQ) -> N linhas na Table 26 | 13.3 | 35.2 | 117.0 | 245.5 | 378.8 | - |
| 4. Setup salvo (SalvarSetupRFQ) -> colunas no snapshot | 3.4 | 4.3 | 4.0 | 3.3 | 4.8 | - |
| 5. Convite a 3 fornecedores -> convites + tokens na Table 6 (real) | 37.8 | 30.4 | 20.9 | 23.3 | 23.2 | - |
| 6. Propostas pelo portal (token): A parcial, B completa (N linhas) | 10.2 | 10.6 | 10.1 | 16.9 | 11.7 | - |
| 7. MapaMatriz le propostas e destaca melhores valores (N linhas) | 7.5 | 10.6 | 8.6 | 9.8 | 9.3 | - |
| 8. Selecao dividida 60/40 + total fecha + ajuste s/ mudar status + de… | 12.2 | 13.9 | 11.6 | 11.8 | 14.1 | - |
| 9. Aprovacao por alcada de VALOR: nivel correto, bloqueio antes, anti… | 26.2 | 31.4 | 77.6 | 127.0 | 176.0 | - |
| 10. Notificacao: 1 e-mail por fornecedor (2 venc + 1 perdedor s/ prec… | 7.5 | 9.2 | 9.7 | 8.2 | 10.0 | - |
| 11. OC gerada por vencedor (EmpacotarOC) | 10.2 | 8.3 | 8.9 | 8.6 | 9.7 | - |
| 12. Trilha/cadeia coerente | 4.0 | 2.6 | 3.5 | 4.5 | 2.9 | - |
| O2-IAG34. Reprova exige motivo; RC reprovada volta ao solicitante | 10.4 | 11.6 | 8.8 | 11.8 | 8.8 | - |
| O2-IAG36. Cadeia mostra etapa reprovada | 2.7 | 3.0 | 2.6 | 5.2 | 3.1 | - |
| O2-IAG40. Editar RC pendente OK; recusa apos aprovada | 15.0 | 13.7 | 16.7 | 18.4 | 14.5 | - |
| EXCECAO no fluxo | - | - | - | - | - | 383.3 FALHA |
| _sub: perfis de teste_ | 4.9 | 4.4 | 5.0 | 4.3 | 4.1 | 5.2 |
| _sub: gravar linhas da RC (simula submit)_ | 3.5 | 13.6 | 52.3 | 103.1 | 157.8 | 209.0 |
| _sub: alcada RC (atualiza N linhas)_ | 2.6 | 12.1 | 48.3 | 99.5 | 160.8 | 211.0 |
| _sub: GerarRFQ (webhook)_ | 4.9 | 17.2 | 62.9 | 139.9 | 211.3 | - |
| _sub: convites (real)_ | 35.0 | 27.6 | 18.1 | 20.5 | 20.4 | - |
| _sub: marcar N linhas 'Cotacao Aprovada'_ | 3.3 | 10.7 | 52.0 | 105.7 | 155.4 | - |
| _sub: limpeza_ | 62.4 | 67.8 | 184.6 | 354.8 | 517.9 | 629.6 |

Falhas com volume:

- 150 linhas: 2b. Gestor indicado aprova -> todas as linhas 'Aberto' (linhas_lidas=150/150 status=['Aberto', 'Aguardando Aprovador Indicado'])
- 200 linhas: EXCECAO no fluxo (TimeoutError: The read operation timed out)

**Maior RC que completou o fluxo inteiro ate a OC: 100 linhas.**

## Como reproduzir

```
cd nexo-carga
python carga_e2e_v2.py linhas --env prod --ns 2,10,50,100,200,500
python carga_e2e_v2.py run --env prod --tiers leve,medio
python carga_e2e_v2.py run --env hmg --tiers alto,extremo
python carga_e2e_v2.py report --out ..\RELATORIO_TESTE_CARGA_E2E_V2.md
```
