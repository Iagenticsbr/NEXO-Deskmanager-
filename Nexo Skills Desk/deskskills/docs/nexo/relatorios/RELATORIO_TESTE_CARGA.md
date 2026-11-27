# Relatorio de Teste de Carga - Nexo (Desk Manager)

Gerado em 2026-10-17 13:37:51.

## Metodologia e seguranca

- **Somente leitura.** Nenhuma requisicao cria, altera ou apaga dados, e nenhuma dispara e-mail. Os alvos sao os webhooks publicos de leitura dos Maestros (`Listar`/`Dossie`), o `/lista` da Table 26 (com token de sessao reutilizado) e o login.
- **Ponto de ruptura por carga** = quando a plataforma passa a recusar (`HTTP 429/413/5xx`), estourar timeout, ou a latencia p95 dispara. Esse e o modo de falha seguro: a propria plataforma protege-se descartando carga, sem corromper dados.
- Concorrencia simulada com threads; cada requisicao e cronometrada individualmente.
- Salvaguardas: teto de 60000 requisicoes e 900 s por processo; timeout de 30 s por requisicao.

- **Ambientes:** hmg (iagenticshmg); iagentics (iagentics). Os niveis realistas rodam na producao (iagentics); o nivel extremo roda na homologacao (hmg) para nao arriscar throttling no ambiente do cliente.

## Visao geral

| Cenario | Ambiente | Requisicoes | Taxa de erro | Throughput (req/s) | p95 (ms) | Observacao |
|---|---|---|---|---|---|---|
| baixo | iagentics | 3 | 0.0% | 0.3 | 5267.0 | ponta a ponta (smoke, 1 usuario sequencial) |
| medio | iagentics | 19 | 0.0% | 0.5 | 23897.5 | uso normal e corrido (concorrencia moderada) |
| alto | iagentics | 111 | 0.9% | 2.1 | 25104.1 | carga acima do normal (concorrencia alta sustentada) |
| extremo | iagenticshmg | 1584 | - | - | - | degrada (p95>8s) em ~10 workers; sem recusa |

## Cenario: Baixo - ponta a ponta (smoke, 1 usuario sequencial)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:25:40
- Config: `{"workers": 1, "modo": "uma passada de cada operacao de leitura"}`
- Operacoes de leitura disponiveis: rfq_dossie, rfq_listar, table26_lista

Passagem ponta a ponta (uma de cada operacao):

| Operacao | Resultado | Latencia (ms) |
|---|---|---|
| rfq_listar | OK | 5267.0 |
| rfq_dossie | OK | 2863.4 |
| table26_lista | OK | 994.1 |

Resumo (latencias em ms, apenas das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 3 | 0.0% | 0.3 | 994.1 | 3041.5 | 2863.4 | 5267.0 | 5267.0 | 5267.0 |

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 1 | 1 | 2863.4 | 2863.4 |
| rfq_listar | 1 | 1 | 5267.0 | 5267.0 |
| table26_lista | 1 | 1 | 994.1 | 994.1 |

## Cenario: Medio - uso normal e corrido (concorrencia moderada)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:26:16
- Config: `{"workers": 6, "duracao_alvo_s": 20, "operacoes": ["rfq_listar", "rfq_dossie", "table26_lista"]}`
- Operacoes de leitura disponiveis: rfq_dossie, rfq_listar, table26_lista

Resumo (latencias em ms, apenas das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|---|
| 19 | 19 | 0.0% | 0.5 | 883.5 | 7898.2 | 4620.2 | 23002.9 | 23897.5 | 25465.6 |

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 6 | 6 | 7418.6 | 23897.5 |
| rfq_listar | 7 | 7 | 8027.4 | 25465.6 |
| table26_lista | 6 | 6 | 8227.2 | 23002.9 |

## Cenario: Alto - carga acima do normal (concorrencia alta sustentada)

- Ambiente: **iagentics** (`iagentics`) | executado em 2026-10-17T13:27:10
- Config: `{"workers": 30, "duracao_alvo_s": 25, "operacoes": ["rfq_listar", "rfq_dossie", "table26_lista"]}`
- Operacoes de leitura disponiveis: rfq_dossie, rfq_listar, table26_lista

Resumo (latencias em ms, apenas das requisicoes bem-sucedidas):

| Req | Sucesso | Erro | req/s | min | media | p50 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|---|
| 111 | 110 | 0.9% | 2.1 | 880.2 | 8819.2 | 3932.8 | 23453.4 | 25104.1 | 26492.4 |

Erros: `{"URL_TimeoutError": 1}`

Por operacao:

| Operacao | Req | Sucesso | media (ms) | p95 (ms) |
|---|---|---|---|---|
| rfq_dossie | 37 | 37 | 8391.9 | 23666.5 |
| rfq_listar | 37 | 37 | 12015.1 | 25625.6 |
| table26_lista | 37 | 36 | 5973.5 | 22085.4 |

## Cenario: Extremo - ramp de concorrencia ate quebrar por carga (somente leitura)

- Ambiente: **hmg** (`iagenticshmg`) | executado em 2026-10-17T13:36:20
- Config: `{"operacao": "rfq_listar", "degraus_workers": [10, 25, 50, 75, 100, 150, 200, 300], "duracao_por_degrau_s": 8, "marco_degradacao": "p95>=8000ms", "marco_ruptura": "taxa_erro>=20%", "parada": "taxa_erro>=50% ou fim dos degraus ou salvaguarda"}`
- Operacoes de leitura disponiveis: rfq_listar, table26_lista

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

**Degradacao de latencia:** a partir de ~10 threads concorrentes o p95 passou de 26307.9 ms (usuario ja espera demais).

**Ruptura por erro:** nao atingida (a plataforma degradou por latencia, mas continuou respondendo sem recusar dentro da rampa).

## Principais achados

- **Baseline sem carga** (1 req de cada): rfq_dossie ~2863 ms, rfq_listar ~5267 ms, table26_lista ~994 ms. O webhook do Maestro (`rfq_listar`/`rfq_dossie`) ja responde em segundos; o `/lista` da Table (API direta) e varias vezes mais rapido - o custo esta no processamento do fluxo do Maestro, nao no banco.
- **Degrada com pouca concorrencia:** com apenas 6 leitores simultaneos o p50 fica ~4620 ms mas o p95 ja sobe para ~23898 ms. Ha algum paralelismo (p50 estavel), porem a cauda de latencia e severa.
- **Carga acima do normal:** 30 workers sustentaram ~2.1 req/s com taxa de erro de 0.9% (p95 ~25104 ms). Pico de vazao de LEITURA do webhook e baixo.
- **Nao quebra por erro, quebra por lentidao (extremo):** a plataforma aguentou ate **300 leitores concorrentes com 0% de erro** - nunca recusou nem derrubou conexao. Em vez disso enfileira e atrasa: o pico de vazao chegou a ~19 req/s, mas a latencia de cauda estourou (ate ~111 s em uma requisicao). Esse e um modo de falha SEGURO: sob pico, o usuario espera muito, mas nada e perdido ou corrompido.

## Recomendacoes

- **Reduzir chamadas de Maestro por tela e cachear leituras.** Cada tela abre varias leituras; como cada uma custa segundos, o usuario sente lentidao ja com poucos usuarios simultaneos. Avaliar cache de curta duracao para `Listar`/`Dossie` e consolidar chamadas.
- **Paginar/filtrar no servidor.** `Listar` traz o conjunto inteiro de RFQs; paginar e filtrar por papel/categoria no backend reduz o tempo por requisicao e a cauda sob carga.
- **Preferir leitura direta da Table** (`/lista`) onde a regra de negocio do Maestro nao for necessaria - foi varias vezes mais rapida que o webhook nos testes.
- **Tratar a latencia de cauda no cliente:** estados de carregamento, timeout e repeticao idempotente, pois sob pico o p95 passa de 20 s.
- **Escrita nao foi exercitada de proposito** (evita criar dados/e-mails reais). Se for necessario medir escrita sob carga, rodar no hmg com dados rotulados `[TESTE REG]` e limpeza ao final, com concorrencia baixa.

## Como reproduzir

```
cd nexo-carga
python carga.py probe  --env iagentics
python carga.py run    --env iagentics --tiers baixo,medio,alto
python carga.py run    --env hmg       --tiers extremo
python carga.py report --out ..\RELATORIO_TESTE_CARGA.md
```
