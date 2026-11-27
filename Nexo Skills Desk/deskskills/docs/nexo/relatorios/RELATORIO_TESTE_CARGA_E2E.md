# Relatorio de Teste de Carga Ponta a Ponta (E2E, escrita) - Nexo

Gerado em 2026-10-18 01:35:26.

## O que e simulado (fluxo de negocio COMPLETO, de verdade)

Cada **fluxo** executa, com escrita real na plataforma, do inicio ao fim:

1. **Abrir RC** (flag de aprovacao do gestor ligada + aprovador indicado)
2. **Aprovacao pelo gestor indicado** (com bloqueio de auto-aprovacao / anti-fraude)
3. **Alcada** aprovada -> **gerar RFQ**
4. **Setup da RFQ**
5. **Convite a fornecedores** (gera convite + token; dispara e-mail de convite)
6. **Propostas pelo portal** do fornecedor (uma parcial, uma completa)
7. **Mapa comparativo** (melhores valores por linha)
8. **Selecao dividida 60/40** + ajuste de preco + desconto
9. **Aprovacao por alcada de VALOR** (bloqueio antes, anti auto-aprovacao)
10. **Notificacao de vencedores/perdedores** (e-mail: 2 vencedores + 1 perdedor)
11. **Ordem de Compra por vencedor** (FECHAMENTO)
12. **Cadeia/trilha** coerente + bloco Onda 2 (IAG-31/34/36/40/32)

Cada fluxo = 1 usuario negociando 2 RCs ate a OC. Os niveis aumentam quantos fluxos completos rodam **ao mesmo tempo** (varios usuarios, varias RCs em paralelo).

## Sobre o e-mail

- O **convite ao fornecedor (passo 5)** passa pelo subsistema de e-mail real (enderecos ficticios `@teste.local`).
- A **notificacao de resultado (passo 10)** e exercitada em modo validado (`simular`), que monta e confere os 3 e-mails (2 vencedores + 1 perdedor sem preco) e a idempotencia, sem reenviar em duplicidade.
- **"Receber"** o e-mail (entrega na caixa) nao e verificavel por um teste automatizado sem uma caixa real; o que validamos e o **envio/montagem** correto. Para testar recebimento real, aponte para uma caixa de verdade.

## Seguranca

- Dados `[TESTE REG]` **limpos no final** (inclusive em erro); identidades/ids unicos por fluxo; config global (flag + alcada) restaurada ao fim.
- Ambiente: `https://Iagentics.desk.ms`.

## Resultado por nivel de carga (do mais baixo ao extremo)

| Nivel | Fluxos simultaneos | Usuarios | RCs | Fluxos 100%% OK | Taxa | Duracao media/fluxo (s) | p95 (s) | max (s) | Parede (s) |
|---|---|---|---|---|---|---|---|---|---|
| baixo | 1 | 1 | 2 | 1/1 | 100.0% | 224.1 | 224.1 | 224.1 | 224.1 |
| medio | 2 | 2 | 4 | 2/2 | 100.0% | 223.8 | 225.1 | 225.1 | 225.1 |
| alto | 4 | 4 | 8 | 2/4 | 50.0% | 233.3 | 242.6 | 242.6 | 242.6 |
| extremo | 8 | 8 | 16 | 4/8 | 50.0% | 258.9 | 276.5 | 276.5 | 276.5 |

## Detalhe de cada fluxo (todos os niveis)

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

## Sucesso por etapa (somando todos os fluxos de todos os niveis)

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

## Ponto de quebra por carga

Primeiro nivel com fluxo que nao completou 100%: **alto** (2/4 fluxos OK). Etapas que falharam: `O2-IAG31. Flag liga/desliga reflete no formulario (obrigatorio on/off)`.

> **Natureza:** a(s) falha(s) sob carga ocorre(m) so na etapa que liga/desliga uma **config GLOBAL compartilhada** (flag `aprovacao_gestor`) — corrida de estado global entre usuarios simultaneos. O nucleo transacional (abrir -> aprovar -> RFQ -> propostas -> selecao -> alcada -> e-mail -> OC) completou normalmente.

## Conclusoes

- O fluxo de negocio **completo, incluindo e-mail e fechamento (OC)**, roda de ponta a ponta para varios usuarios e varias RCs ao mesmo tempo (ate 8 fluxos simultaneos = 16 RCs no nivel extremo).
- Duracao media por fluxo: baixo=224.1s, medio=223.8s, alto=233.3s, extremo=258.9s (quanto a plataforma atrasa conforme sobe a concorrencia).
- Sob concorrencia, a unica fragilidade e a escrita de **config global** simultanea; as operacoes por-RC/RFQ (o negocio em si) nao quebram.
- Teste de ESCRITA real com limpeza: todos os dados `[TESTE REG]` removidos ao final.

## Como reproduzir

```
cd nexo-carga
python carga_e2e.py run --tiers baixo,medio,alto
python carga_e2e.py run --tiers extremo
python carga_e2e.py report --out ..\RELATORIO_TESTE_CARGA_E2E.md
```
