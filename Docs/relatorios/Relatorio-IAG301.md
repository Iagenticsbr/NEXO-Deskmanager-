# Relatório — Melhorias na cotação: Rodadas, Saving e Seleção

**Data:** 01/12/2026
**Entregas:** K-RODADAS-MAPA, K-RODADAS-SAVING e K-SEL-RODADA
**Ambiente:** iagenticshmg (https://iagenticshmg.desk.ms)
**Maestro alterado:** 8531 — RFQ Agent, somente o bloco `PARSE_Page_Html`. Os demais blocos do Maestro e o backend não mudaram.
**Maestro consultado (só leitura):** 8538 — RFQ - Operacoes de Cotacao (ação `MapaMatriz`)

| Entrega | Situação |
|---|---|
| K-RODADAS-MAPA | Publicada e conferida na tela com dados reais |
| K-RODADAS-SAVING | Publicada; teste com dados simulados 13/13; falta conferir na tela com dados reais |
| K-SEL-RODADA | Publicada; teste com dados simulados 9/9; falta conferir na tela com dados reais |

---

## 1. O que foi pedido

1. Remover o botão **"Gerar mapa comparativo (IA)"** da aba Propostas.
2. Na aba **Mapa**, comparar os preços entre as rodadas (R1, R2, R3…), destacar o melhor preço e mostrar o saving e a variação de uma rodada para outra.
3. Na **tela de Seleção (Aprovação)**, mostrar o saving de cada fornecedor em cada produto e permitir selecionar propostas de qualquer rodada.

## 2. O que mudou

### 2.1 Aba Propostas
- O botão "Gerar mapa comparativo (IA)" foi removido.

### 2.2 Aba Mapa
- **Ordem:** em cima ficam a matriz item × fornecedor da rodada atual e os Insights da MIA. No final da aba fica a seção **"Histórico / Rodadas de Cotação"**, exibida quando pelo menos duas rodadas têm propostas.
- **Tabela de rodadas:** uma linha por item e fornecedor e uma coluna por rodada.
  - **Dourado 🏆:** melhor preço do item considerando todas as rodadas.
  - **Verde:** melhor preço do item dentro daquela rodada.
  - **"—":** o fornecedor não cotou o item naquela rodada.
- **Variação por rodada:** a partir da segunda cotação do fornecedor, cada célula mostra a variação em relação à cotação anterior dele (↓ verde quando caiu, ↑ vermelho quando subiu).
- **Coluna "Saving"** (antes "Evolução"): percentual de redução da primeira cotação do fornecedor até a última, com a diferença em R$ por unidade.
- **Cartão "Melhor preço considerando todas as rodadas":** para cada item, o melhor preço, o fornecedor e a rodada, mais o **Saving do produto** (melhor preço da primeira rodada × melhor preço da última).

### 2.3 Tela de Seleção (Aprovação)
- **Saving por fornecedor:** em cada produto, cada fornecedor mostra uma linha como *"Saving: ↓ 10,0% (R$ 300,00/un) desde a R1 (R$ 3.000,00 → R$ 2.700,00)"*. Sem cotação em rodadas anteriores, mostra *"sem cotação deste fornecedor em rodadas anteriores"*.
- **Seleção de qualquer rodada:** no topo aparece *"Selecionar propostas da rodada: R1 · R2 · R3 (vigente)…"*, com o número de propostas de cada rodada e a indicação de rodada aprovada.
  - Ao clicar numa rodada, a tela carrega as propostas dela e volta para a Seleção (mesmo caminho do botão "Reabrir negociação").
  - Se a rodada aberta não for a vigente, um aviso informa que a seleção salva vale para aquela rodada.
  - Rodadas sem propostas aparecem desabilitadas.

### 2.4 Pontos fortes
- Usa só dados e ações que já existiam; nenhuma ação nova no backend.
- Os dados das rodadas são carregados uma vez e reaproveitados entre o Mapa e a Seleção.
- Trata os casos sem dados: só uma rodada com propostas, fornecedor sem cotação anterior e falha ao carregar uma rodada.
- Cada publicação teve backup e conferência automática depois de gravar.

## 3. Como funciona

- A lista de rodadas vem de `DOS.rodadas`, devolvida pelo `PARSE_Dossie`. São os mesmos dados da aba "Rodada de Negociação".
- Os preços de cada rodada vêm da ação `MapaMatriz` (Maestro 8538), que só lê dados.

### 3.1 Regras de cálculo

| Indicador | Fórmula |
|---|---|
| Variação na célula | (preço da rodada − preço da cotação anterior do fornecedor) ÷ preço anterior × 100 |
| Saving da linha (coluna "Saving") | (1ª cotação do fornecedor − última cotação) ÷ 1ª cotação × 100; em R$/un: 1ª − última |
| Saving do produto (cartão) | (melhor preço da 1ª rodada com cotação − melhor preço da última) ÷ melhor da 1ª × 100 |
| Saving na Seleção | (1ª cotação do fornecedor no item, em rodadas anteriores − preço da proposta exibida) ÷ 1ª cotação × 100 |

Resultado positivo é redução (↓ verde); negativo é aumento (↑ vermelho). A "1ª cotação" é a primeira rodada em que aquele fornecedor cotou o item, que nem sempre é a R1.

## 4. Publicação e validação

| Entrega | O que entrou | Script | Tamanho do bloco | Backup do estado anterior |
|---|---|---|---|---|
| K-RODADAS-MAPA | Remoção do botão e comparação de rodadas | `k_deploy_rodadas_hmg.py` | 150.385 → 154.045 bytes | `backups\K-RODADAS-MAPA-iagenticshmg-8531-20261201T183527` |
| K-RODADAS-SAVING | Nova ordem do Mapa, Saving, variação por rodada e saving na Seleção | `k_deploy_rodadas_v3_hmg.py` | 154.045 → 157.112 bytes | `backups\K-RODADAS-SAVING-iagenticshmg-8531-20261201T193814` |
| K-SEL-RODADA | Seleção de qualquer rodada | `k_deploy_rodadas_v4_hmg.py` | 157.112 → 158.518 bytes | `backups\K-SEL-RODADA-iagenticshmg-8531-20261201T194432` |

Os scripts seguem o padrão do `r31_deploy.py`. Cada publicação passou por:
1. Teste sem gravar (dry-run). O patch para com erro se algum ponto de ancoragem não aparecer exatamente 1 vez.
2. `node --check` nos 4 scripts da página.
3. Conferência de que só o `PARSE_Page_Html` mudou.
4. Depois de gravar (`--apply`), novo download e conferência de que o bloco no servidor é idêntico ao enviado. Na K-SEL-RODADA também foi feita uma conferência independente (`k_verifica_v4.py`): servidor = backup + patch.

**Testes locais com dados simulados:** `k_test_v3.js` (Saving e variação, 13/13) e `k_test_sel_rodada.js` (seletor de rodada, 9/9).

**Como desfazer:** regravar no Maestro 8531 do hmg o fluxo salvo em `maestro-8531-pre.json` do backup, com o método `put_fluxo` do `r23_env.py`.
- Para voltar ao estado antes de todas as entregas: backup da K-RODADAS-MAPA.
- Para desfazer só a última entrega: backup da K-SEL-RODADA.

## 5. Limitações conhecidas

- **Uma rodada por seleção:** escolher itens de rodadas diferentes na mesma seleção exigiria mudar o backend (salvamento da seleção, aprovação e geração da OC).
- **Base do Saving:** cada fornecedor é comparado com a primeira cotação dele mesmo. O valor em R$ é por unidade, sem multiplicar pela quantidade.
- **Tempo de carga:** a comparação busca uma matriz por rodada, e cada busca também chama a IA. Com muitas rodadas pode levar alguns segundos. Se uma busca passar de 90 segundos, aquela rodada fica de fora; se sobrar menos de duas, aparece "Não foi possível carregar as rodadas anteriores para comparação".
- **Nome do fornecedor:** nomes diferentes entre rodadas aparecem em linhas separadas.
- **Ambiente:** publicado só no iagenticshmg. No iagentics, a tela equivalente (Maestro 8195) continua como antes.

## 6. Relação com a frente IAG 301 / Torre de Controle

A integração com a Torre de Controle e os demais itens da análise IAG 301 (pós T-01) **não fazem parte destas três entregas**. Eles continuam como pendência (seção 9).

## 7. Arquivos criados ou alterados

**Entregas publicadas** (`_revisao\`)
- K-RODADAS-MAPA: `k_rodadas_mapa.js`, `k_rodadas_patch.py`, `k_deploy_rodadas_hmg.py`
- K-RODADAS-SAVING: `k_rodadas_mapa_v3.js`, `k_rodadas_patch_v3.py`, `k_deploy_rodadas_v3_hmg.py`, `k_test_v3.js`
- K-SEL-RODADA: `k_sel_rodada.js`, `k_rodadas_patch_v4.py`, `k_deploy_rodadas_v4_hmg.py`, `k_test_sel_rodada.js`, `k_verifica_v4.py`

**Não publicados** (versão intermediária, substituída pela K-RODADAS-SAVING): `k_rodadas_mapa_v2.js`, `k_rodadas_patch_v2.py`, `k_deploy_rodadas_v2_hmg.py`

**Ajustes de caminho** (para rodar fora da máquina do Bueno)
- `dm_deploy.py`: procura o `_dm_conn.py` também dentro do projeto.
- `r23_env.py`: procura os `.env` também dentro do projeto.

**Ferramentas e diagnóstico (só leitura):** `k_baixar_node.py`, `k_probe_hmg.py`, `k_probe_rodadas.py`, `k_probe_matriz.py`, `k_probe_8538.py`, `k_probe_sel_rodada.py`, `k_analise_hmg.py`, `k_analise_sel.py` e os respectivos `*_out.txt`. Cópias baixadas do hmg em `live\hmg_8531_*` e `live\hmg_8538_*`.

**Ambiente local:** Python 3.12.10 e Node.js 20.18.0 portátil em `C:\Users\User\AppData\Local\node-portable` (usado só no `node --check` e nos testes locais).

## 8. Correções em relação ao que foi dito antes

- O `b2_front_8195.py` não faz deploy: só guarda o código em texto e imprime o tamanho. Rodar esse arquivo nunca enviou nada ao servidor.
- Os scripts antigos (`b2_deploy_front.py` / `dm_deploy.py`) apontam para o Maestro 8195 do **iagentics**, não para o hmg. Por isso nada do que foi feito antes aparecia em iagenticshmg.desk.ms.
- A ação `ListarRodadas` nunca existiu no backend; a solução final usa `DOS.rodadas` + `MapaMatriz`.
- Estes arquivos descrevem a abordagem antiga e estão desatualizados: `EXECUTAR_DEPLOY.bat`, `RESUMO_ALTERACOES.txt`, `ALTERACAO_MATRIZ_MULTIRODADAS.md`, `INSTRUCOES_TESTE.md`, `ALTERACAO_FINAL_API.txt`, `DEBUG_VERIFICACAO.js`, `COMO_DIAGNOSTICAR.txt` e `APLICAR_MULTI_RODADAS_SEM_PYTHON.html`. As alterações em `b2_front_8195.py` e `live\served_8195.html` também não foram usadas.
- O `.env.hmg` foi copiado por engano para `.env` (que, no projeto, é o arquivo do iagentics). Ele voltou ao nome original, sem alteração de conteúdo, e nenhum deploy rodou nesse meio-tempo.

## 9. sugestões

1. Conferir na tela, com dados reais no iagenticshmg, as entregas K-RODADAS-SAVING e K-SEL-RODADA, e comparar os valores de saving de uma RFQ com várias rodadas com a conta manual.
2. Testar numa cotação de teste o fluxo completo a partir de uma rodada anterior: salvar a seleção, enviar para aprovação e gerar a OC.
3. Decidir se as mudanças vão para o iagentics (Maestro 8195). O patch precisa de ajuste, porque o HTML de lá é diferente.
4. Alinhar a integração com a Torre de Controle e os demais itens da frente IAG 301.
5. Avaliar o desempenho com grande volume (100+ itens, 10+ fornecedores, 5+ rodadas) e criar testes automatizados básicos.
6. Apagar os arquivos desatualizados da seção 8 e os arquivos de diagnóstico, se não forem mais úteis.
7. Registrar esta entrega no `maestro-desk-manager\memory.md`, como nas entregas anteriores.
