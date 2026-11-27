# Mapa das Configurações do Nexo (comprAI) — v2

> Inventário completo, lido **ao vivo** no Desk (ambiente `iagentics`) em 12/10/2026: os 16 Maestros do Nexo, as Tables de configuração e os registros reais. Substitui a v1 deste arquivo, que cobria só a tela 8276 e tinha uma conclusão errada (ver §1).
>
> Legenda de status:
> - **OK**: funciona como a tela promete.
> - **QUEBRADO**: a tela existe, mas o valor não chega a quem usa.
> - **OCULTO**: o back-end usa a configuração, mas não há tela para editá-la (só por API/Table).
> - **MORTO**: guardado, mas nada lê.
> - **NOVO**: o que eu adicionaria (§5). **Nada da seção NOVO foi implantado**; é proposta.

---

## 1. Achado crítico: as regras de alçada não estão valendo

Na v1 eu disse que os toggles de alçada "funcionam quando ativos". **O código faz isso, mas os dados não chegam até ele.**

- A Table **5 (`Config_Alcada_RC`)** está bloqueada para `/lista` desde o INCIDENTE-000004 (02/10). A chamada retorna `"Este método não pode ser acessado diretamente"`. O registro real (**Chave 70**) só é lido pela rota singular `POST /TablesMaestro5 {"Chave":70}`.
- Quem lê pela rota singular, e por isso **funciona**: só o **8238** (abertura de RC). Ele calcula a alçada determinística, a duplicidade, o gestor do requisitante e a delegação.
- Quem ainda lê por `/lista`, e por isso **recebe vazio**:
  - **8276** (tela de Configurações): carrega e salva por `/lista`.
  - **8162** (robô de alçada: Classificar, Aprovar, Reprovar e SLA).
  - **8784** (`CadeiaAprovacaoRC` e `EditarRC`).

**O que verifiquei ao vivo:**
- Abri a tela 8276 (`CarregarConfigAlcada`). Ela mostra **todas as regras desligadas**.
- A Chave 70, lida pela rota singular, tem: Categoria = **S** (TI ≤ R$ 5.000; Marketing ≤ R$ 3.000), Auto-aprovação = **S** (TI), Duplicidade = **S** (30 dias), Equipe = N, Escalonamento = N, SLA = N.
- Varri as chaves 1 a 1300 da T5: só existe a 70. Ou seja, os "Salvar" feitos na tela 8276 depois do bloqueio **não gravaram em lugar nenhum**.

**Consequências:**
1. A tela de Configurações mostra um estado falso: tudo OFF, quando a Chave 70 tem regras ON.
2. Ligar ou desligar regras pela tela **não tem efeito**, porque o PUT sai sem Chave e não gravou nada.
3. Tudo indica que o robô 8162 sempre cai em *"NENHUMA REGRA DE ALCADA ESTA ATIVA"*: nunca auto-aprova, o SLA de escalonamento nunca roda e o Slack/Teams nunca dispara. Isto é inferido: o 8162 usa o mesmo endpoint bloqueado. Não executei uma classificação real, porque isso grava dados.
4. A abertura de RC (8238) e o robô 8162 podem dar **respostas diferentes** de alçada para a mesma RC.

**Bugs secundários encontrados (independentes do bloqueio):**
- **Colunas trocadas no robô.** A tela grava o valor-limite da auto-aprovação em `Campo42` e a faixa de escalonamento em `Campo43`/`Campo44`. O prompt do 8162 lê `Campo1`/`Campo2`/`Campo3`, que estão parados em R$ 500 / 10.000 / 50.000. Hoje: tela = R$ 1.500,50 e robô = R$ 500.
- **Salvar RFQ pela tela 8276 apaga a integração ERP da OC.** `PARSE_Salvar_Config_RFQ` grava `Campo27`/`Campo28` (endpoint e Authorization do ERP) com o valor recebido, mas a tela não envia esses campos. Resultado: grava vazio. Hoje já estão vazios, então não houve perda, mas assim que alguém configurar o ERP e depois salvar a RFQ, a configuração some.

**Correção proposta (§5.1), sem mudar a estrutura de nenhuma Table:** trocar a leitura `/lista` da T5 pela rota singular da Chave 70 em 8276, 8162 e 8784; fazer a tela salvar sempre na Chave 70; unificar `Campo1/2/3` → `Campo42/43/44`; preservar `Campo27/28` da T8 quando não vierem no payload.

---

## 2. Onde as configurações vivem hoje

As configurações estão espalhadas por **5 superfícies** e **6 lugares de armazenamento**:

| Tela | Maestro | Quem acessa |
|------|---------|-------------|
| Configurações de Compras · Alçada & RFQ (menu vertical 01–06) | 8276 | Sem login: protegida só pelo segredo da URL |
| Central de Compradores (menu com 12 abas) | 8784 | Login HMAC por perfil (master / gestor / superaprovador) |
| Dossiê da RFQ → Setup, Templates, Configurações, Negociação | 8195 / 8495 | Comprador |
| Validação de RC (IA) | 8657 | **Sem tela** |
| Constantes do Maestro | 8238 | Só pelo construtor do Maestro |

| Armazenamento | Conteúdo |
|---------------|----------|
| T5 `Config_Alcada_RC` (Chave 70) | Alçada, auto-aprovação, escalonamento, duplicidade, SLA, delegação, Slack/Teams, gestor do requisitante |
| T4 `Email_Configurações` (`RC_SMTP`) | Conta SMTP |
| T8 `Config_RFQ` (Chave 81) | Regras de cotação, pesos, FUP, ERP |
| T18 `Nexo_Config_Validacao` (Chave 278) | Modo de validação da RC por IA |
| T21 (eventos `CFG:*`, `PERFIL:*`, `CompradorConfig`) | Configurações da Central de Compradores (o mais recente vence) |
| T25 / T27 / T12 / T9 | Snapshot por RFQ / templates de setup / regras de negociação / templates de e-mail |

---

## 3. Inventário completo

### 3.1 Tela 8276: Configurações de Compras (menu vertical)

| # | Configuração | Onde grava | Quem usa | Ligada | Desligada | Status |
|---|--------------|-----------|----------|--------|-----------|--------|
| 01 | Aprovação por Categoria `[{categoria, limite, aprovador}]` | T5.C26/C27 | 8162 (prompt), 8238 (cálculo) | Categoria dentro do limite → aprovador da categoria; acima → escala | Categoria ignorada | **QUEBRADO** (§1) |
| 01 | Aprovação por Equipe `[{equipe, aprovador}]` | T5.C28/C29 | 8162, 8238 | Direciona ao responsável da equipe | Ignorada | **QUEBRADO** |
| 02 | Auto-aprovação (valor-limite + categorias) | T5.C30/C42/C31 | 8162, 8238 | ≤ limite e categoria elegível → aprovada pelo robô | 100% exige humano | **QUEBRADO** + colunas trocadas |
| 03 | Cadeia de responsáveis `[{nome, cargo, vínculo, alçada, escalar}]` (sem toggle) | T5.C32 | 8162, 8238, 8784 | Sempre aplicada se a lista tiver itens | Lista vazia = sem cadeia | **QUEBRADO** na tela/robô; OK no 8238 |
| 03 | Escalonamento por faixa de valor (mín./máx.) | T5.C33/C43/C44 | 8162, 8238 | Acima do mín. → superior; acima do máx. → diretoria | Sem degraus | **QUEBRADO** + colunas trocadas |
| 04 | SMTP (host, porta, usuário, senha, remetente) + botão de teste | T4 `RC_SMTP` | 8162, 8451, 8495, 8784 | E-mails reais | RC cai em notificação interna; RFQ não envia | **OK** (T4 lê normal). Segurança TLS/SSL aparece na tela mas não é gravada (só vai para T5.C36, que está bloqueada) |
| 05 | Cotação RFQ (veja §3.3) | T8 | 8195, 8451, 8474, 8495 | Valores padrão de cada RFQ nova | — | **OK**, com o bug que apaga o ERP |
| 06 | Master Data: upload CSV/XLSX + sincronização ERP (endpoint, auth, mapeamento) | T17 (catálogo) / T8.C34–C36 | 8238 (autocomplete), 8653, 8684 | Item vem do catálogo, sem IA, categoria confirmada | Item passa pela IA | **OK** (505 itens no catálogo) |

### 3.2 Central de Compradores (8784): configurações de operação

| Aba | Configuração | Onde grava | Efeito ligada / preenchida | Efeito desligada / vazia | Estado vivo |
|-----|--------------|-----------|---------------------------|--------------------------|-------------|
| Compradores / Times / Categorias | Comprador ↔ categorias e times atendidos (IAG-38) | T21 `CompradorConfig` | Comprador só vê RCs/RFQs das categorias dele (filtro no back-end, IAG-37) | Sem vínculo, não vê | 90 eventos |
| Acessos | Perfis por e-mail: master, comprador, gestor, superaprovador + "nome nas aprovações" | T21 `PERFIL:<email>` | Libera menus e ações (guard HMAC em 32 ações) | Sem perfil: "sem permissão" | 104 eventos |
| Fluxo de aprovação | **Aprovador indicado obrigatório** (IAG-31): toggle | T21 `CFG:aprovacao_gestor` | O formulário exige aprovador da lista de gestores e bloqueia indicar a si mesmo; a RC passa pelo gestor antes de Compras | Aprovador opcional | **OFF** |
| Destravar RCs | Prazo (dias) para considerar uma RC travada (IAG-183) | T21 `CFG:destravar_dias` | Lista para o superaprovador as RCs paradas há ≥ X dias | Padrão de 3 dias | padrão (3) |
| Alçada de compra | **Faixas de valor da aprovação da seleção** `[{empresa, min, max, aprovador, papel}]` (IAG-176) | T21 `CFG:alcada_compra` | Seleção dentro de uma faixa bloqueia AprovarCotação/EmpacotarOC até ser aprovada | Lista vazia: seleção não precisa de aprovação | **vazia** (`faixas: []`) |
| Centros de custo | Árvore de centros de custo (importação por planilha, IAG-30) | T21 `CFG:centros_custo` | Seleção hierárquica no formulário | Campo livre | — |
| Minha ausência | Delegação temporária com período e delegado (IAG-182) | T21 | Pendências vão para o delegado no período | — | por usuário |

### 3.3 Config_RFQ (T8, Chave 81): padrão de cada RFQ

| Campo | Coluna | Vivo | Na tela 8276? | Efeito |
|-------|--------|------|---------------|--------|
| Conta de e-mail | C26 | (`RC_SMTP`) | Sim | Conta usada no convite e na negociação |
| Prazo de resposta (dias) | C1 | 7 | Sim | Prazo do fornecedor |
| Mínimo de cotações | C2 | 1 | Sim | Trava de aprovação; abaixo disso exige confirmação |
| Pesos preço / prazo / condições | C3/C4/C5 | 50/30/20 | Sim | Nota do Mapa Comparativo |
| Peso histórico do fornecedor | C8 | 0 | **Não** | Taxa de vitórias passadas entra na nota (0 = desligado) | 
| Peso qualidade | C10 | 0 | **Não** | Idem (0 = desligado) |
| FUP intervalo / máximo | C6/C7 | 2 / 3 | Sim | Lembrete automático; máx. 0 = desligado. Depende de um Cron chamar `FUPAuto` |
| Prazo máx. de entrega, prazos de pagamento, regras de aceite | C9/C30/C31 | vazio | Sim | Chips de conformidade no Mapa |
| Instruções para a IA do Mapa | C29 | vazio | Sim | Texto extra no prompt do Mapa |
| ERP: endpoint / Authorization da OC | C27/C28 | vazio | **Não** (só no overlay da RFQ) | Vazio → "Aguardando integração ERP" |
| ERP: acompanhar OC (endpoint + mapa de resposta) | C37/C38 | vazio | **Não** | Status da OC vindo do ERP |
| Mapa categoria → comprador (legado) | C32 | vazio | **Não** | Preenche o comprador da RFQ (hoje é a Central de Compradores que faz isso) |
| Campos extras globais do formulário do fornecedor | C33 | vazio | **Não** | Colunas extras no portal 8474 |

Por RFQ, o comprador ainda tem: **Setup da RFQ** (formulário, prazos, template; gravado como snapshot em T25, IAG-42/172), **templates de setup** (T27), **templates de e-mail** (T9, 5 hoje, e a MIA gera novos) e **regras de negociação automática** (T12: preço-alvo ou desconto-alvo, gatilho, condição de parada, tom). Essas ficam no Dossiê, de propósito: o setup é snapshot do evento.

### 3.4 Configurações sem tela (OCULTO) ou sem uso (MORTO)

| Configuração | Onde | Quem usa | Ligada | Desligada | Status |
|--------------|------|----------|--------|-----------|--------|
| **Detecção de RC duplicada** + janela em dias | T5.C45/C46 (**S**, 30) | 8238 (abertura), 8784 (edição) | Bloqueia RC igual do mesmo solicitante dentro da janela, salvo confirmação explícita | Aceita repetida | **OCULTO** (abertura funciona; na edição recebe vazio) |
| **SLA de aprovação**: dias-limite + e-mail de destino | T5.C47/C48/C51 (N) | 8162 `SLAEscalonar` | RC parada ≥ X dias é escalada e notificada | Não roda | **OCULTO** + QUEBRADO |
| **Gestor do requisitante**: toggle + mapa solicitante→gestor | T5.C56/C57 | 8238 | Aprovação vai ao gestor direto do solicitante | Alçada normal | **OCULTO** |
| **Delegação legada** (regras com período) | T5.C49/C50 | 8238 | Troca o aprovador no período | — | **OCULTO** e duplicado pela "Minha ausência" (T21) |
| **Slack / Teams**: webhook + eventos | T5.C52–C55 | 8162 (aprovar/reprovar/SLA) | Mensagem no canal | — | **OCULTO** + QUEBRADO |
| **Notificar RC cancelada / devolvida** | T5.C40/C41 | ninguém | — | — | **MORTO** |
| **Notificação por e-mail ativa** | T5.C34 | ninguém | — | — | **MORTO** |
| **Modo da validação de RC por IA**: `equilibrado` / `leniente` / `rigoroso` / `custom` + critério próprio | T18.C26/C27 (`equilibrado`) | 8657 (chamado pelo 8238) | Define quão exigente é a IA para *bloquear a abertura* de uma RC mal descrita | — | **OCULTO** (o Maestro diz "configurável em Configurações RC", mas não há tela) |
| **Constantes do Master**: enviar e-mail (`CST_ENVIA_EMAIL`), tempo de sessão, urgências, mapa de autocategorias, defaults do fornecedor | 8238 `constants` | 8238 | Comportamento do formulário e do chamado | — | **OCULTO** (só pelo construtor; não mexer sem cuidado) |

---

## 4. Liga/desliga: resumo de tudo que existe hoje

| Regra | Hoje (dado real) | Funciona ponta a ponta? |
|-------|------------------|-------------------------|
| Aprovação por categoria | ON (Chave 70) | Só na abertura (8238); tela mostra OFF; robô ignora |
| Aprovação por equipe | OFF | — |
| Auto-aprovação | ON (TI) | Só na abertura; robô usa limite errado |
| Escalonamento por valor | OFF | Tela não grava; robô lê colunas antigas |
| Duplicidade de RC | ON (30 d) | Sim na abertura; não na edição |
| SLA de aprovação | OFF | Não, mesmo se ligado (robô lê vazio) |
| Aprovador indicado obrigatório | OFF | Sim (T21 OK) |
| Alçada da seleção (faixas) | vazia | Sim (T21 OK); vazia = sem trava |
| Destravar RCs (dias) | 3 | Sim |
| FUP automático | máx. 3 | Depende de Cron |
| Pesos histórico/qualidade | 0 | Sim (0 = desligado) |
| Validação IA da RC | equilibrado | Sim (sem tela) |

---

## 5. O que eu adicionaria (NOVO: proposta, não implantado)

Nenhuma proposta abaixo exige criar Table ou coluna (regra 3 da skill). Todas reaproveitam colunas que já existem na T5/T8/T18 ou eventos `CFG:` na T21.

### 5.1 Correção obrigatória antes de qualquer coisa
1. **Ler e gravar a T5 pela Chave 70** em 8276 (carregar e salvar), 8162 (`HTTP_Carregar_Config_Alcada`, `Aprovar`, `Reprovar`, `SLA_Escalonar`) e 8784 (`CadeiaAprovacaoRC`, `EditarRC`). O padrão é o mesmo que o 8238 já usa.
2. **Unificar as colunas de valor**: o robô passa a ler `C42/C43/C44`, com fallback para `C1/C2/C3`.
3. **Preservar o ERP da T8** ao salvar a RFQ pela 8276 (só sobrescrever o que veio no payload).
4. **Gravar "Segurança SMTP"** na T4 (hoje se perde).
5. **Teste de aceite**: ligar/desligar cada regra na tela → conferir na Chave 70 → classificar uma RC de teste e conferir que a regra entrou ou saiu do prompt → limpar.

### 5.2 Novas seções no menu vertical da tela 8276
Depois de corrigida, a tela vira o lugar único das regras da empresa. As regras de pessoas (perfis, compradores, ausência) continuam na Central de Compradores, que tem login e permissão.

| # | Nova seção | Expõe o que já existe | Liga/desliga |
|---|-----------|----------------------|--------------|
| 07 | **Validação de RC (IA)** | Modo (equilibrado / leniente / rigoroso / custom) + critério próprio + botão "testar com uma RC de exemplo" (T18) | Seleção de modo |
| 08 | **Duplicidade de RC** | Toggle + janela em dias (T5.C45/C46) | Toggle |
| 09 | **SLA e escalonamento por tempo** | Toggle + dias-limite + e-mail de destino (T5.C47/C48/C51) | Toggle |
| 10 | **Integrações e alertas** | Slack e Teams: webhook + checkboxes de eventos (aprovação, reprovação, SLA) + "enviar teste" (T5.C52–C55) | Por evento |
| 11 | **Gestor do requisitante** | Toggle + tabela solicitante → gestor, com importação CSV (T5.C56/C57) | Toggle |
| 05+ | **RFQ avançado** (dentro da seção 05) | Pesos histórico/qualidade (C8/C10), ERP da OC e acompanhamento (C27/C28/C37/C38), campos extras do fornecedor (C33) | Peso 0 = desligado |

Também na tela:
- **Atalhos de leitura** para as regras da Central de Compradores (aprovador obrigatório, faixas da seleção, dias para destravar), mostrando o valor atual com um link "editar na Central".
- **Indicador "Regras em vigor"** no topo, montado a partir do que o robô realmente lê (não do que a tela acha). Isso teria mostrado o problema da §1 na hora.
- **Histórico de alterações**: quem mudou, quando, antes e depois (evento `CFG:alteracao` na T21, mesmo padrão já usado).

### 5.3 Limpeza
- **Remover da T5 os campos mortos** (C34, C40, C41) da documentação e da tela. Ou dar uso real a C40/C41: avisar o solicitante por e-mail quando a RC for cancelada ou devolvida.
- **Aposentar a delegação legada** (C49/C50) a favor da "Minha ausência" (T21), que já faz isso com período e auditoria.
- **Aposentar o mapa categoria→comprador da T8 (C32)** a favor da Central de Compradores.
- **Proteger a tela 8276 com o mesmo guard HMAC (perfil master)** da Central de Compradores. Hoje qualquer pessoa com a URL do webhook consegue alterar alçada e SMTP (achado da auditoria r13).

### 5.4 Configurações novas para a Compra Automática
Ficam detalhadas em `plano_modulo_compra_automatica.md`. Seriam a seção **12 · Compra Automática**, também com toggle geral e todas desligadas por padrão.

---

*Fonte: leitura direta dos fluxos de 8162, 8195, 8238, 8276, 8451, 8474, 8495, 8657, 8684 e 8784; snapshot das Tables T4, T5 (Chave 70), T8, T18 e T21 em 12/10/2026. Nenhuma escrita foi feita no Desk durante este levantamento.*
