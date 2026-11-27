# Nexo — O que é, o que faz e seus módulos

| | |
|---|---|
| **Versão** | 1.0 — 25/11/2026 |
| **Para quem** | Qualquer pessoa que precise entender o Nexo: clientes, gestores, compradores, time interno |
| **Retrato de** | Como o Nexo está hoje, conforme validado no teste de ponta a ponta do ambiente de homologação da CVH (24/11/2026) |

> Este documento explica o Nexo em linguagem simples, sem detalhes técnicos. Para arquitetura, inventário e parecer técnico, veja `01_Nexo_Documentacao_e_Parecer_Tecnico.md`.

---

## 1. O que é o Nexo

O **Nexo** é uma **central de compras com inteligência artificial** que funciona dentro do **Desk Manager**, o mesmo sistema que a empresa já usa para atendimento.

Ele organiza todo o caminho de uma compra, num só lugar:

> **alguém precisa de algo → pede → o pedido é aprovado → o comprador cota com fornecedores → escolhe a melhor proposta → a escolha é aprovada → a Ordem de Compra é gerada.**

Tudo fica registrado: quem pediu, quem aprovou, quanto custou, quanto se economizou e quanto tempo levou.

### Para que serve

| Sem o Nexo | Com o Nexo |
|---|---|
| Pedidos chegam por e-mail, WhatsApp ou planilha | Pedido num formulário guiado, com ajuda da assistente MIA |
| Aprovação sem regra clara e sem registro | Aprovação pela regra certa (valor, categoria), com histórico |
| Cotação por e-mail e comparação manual em planilha | Fornecedores respondem num portal; o Nexo compara as propostas |
| Ninguém sabe em que pé está a compra | Cada pessoa vê a situação dos seus pedidos e pendências |
| Gastos conhecidos só no fim do mês | Painéis de gasto e economia a qualquer momento |

### Por que dentro do Desk Manager

- **Login e usuários já existem:** a pessoa entra no Nexo com o mesmo acesso do Desk, inclusive com a conta Microsoft.
- **Nada para instalar:** não há sistema separado, servidor ou banco de dados próprio.
- **Implantação por cópia:** o Nexo é copiado de um ambiente para outro com uma ferramenta própria, o migrador.

---

## 2. Quem usa o Nexo

| Perfil | Quem é | Por onde entra | O que faz |
|---|---|---|---|
| **Solicitante** | Qualquer colaborador que precisa comprar algo | Portal do Solicitante → "Solicitação de Compras" | Pede a compra e acompanha os próprios pedidos |
| **Gestor / aprovador** | Quem autoriza gastos | Aba "Nexo" do Desk | Aprova ou reprova pedidos e escolhas de fornecedor |
| **Comprador** | Time de compras | Aba "Nexo" do Desk | Cota, negocia, escolhe fornecedor e gera a Ordem de Compra |
| **Superaprovador** | Pessoa com poder de destravar exceções | Aba "Nexo" do Desk | Libera pedidos parados |
| **Master** | Administrador do Nexo na empresa | Aba "Nexo" + menus do Desk | Vê tudo, configura regras, acessos e cadastros |
| **Fornecedor** | Empresa externa convidada | Link recebido por e-mail | Envia a proposta pelo Portal do Fornecedor |

**Como o perfil funciona:** toda pessoa que entra é **solicitante** por padrão. Os outros perfis (gestor, comprador, superaprovador, master) são dados pelo master na tela **Equipe e acessos**. Cada pessoa vê só o menu e as ações do seu perfil.

---

## 3. A jornada de uma compra

```mermaid
flowchart LR
  A["1. Pedido<br/>(solicitante)"] --> B["2. Aprovação<br/>(gestor)"]
  B --> C["3. Cotação<br/>(comprador)"]
  C --> D["4. Propostas<br/>(fornecedores)"]
  D --> E["5. Comparação e escolha<br/>(comprador)"]
  E --> F["6. Aprovação da escolha<br/>(aprovador por valor)"]
  F --> G["7. Ordem de Compra"]
  G --> H["8. Acompanhamento<br/>e análise de gastos"]
```

| # | Etapa | O que acontece |
|---|---|---|
| 1 | **Pedido** | O solicitante descreve o que precisa. A MIA ajuda a preencher, o catálogo sugere itens e o Nexo avisa se já existe um pedido igual. |
| 2 | **Aprovação** | O pedido vai para o aprovador certo. Pode passar primeiro pelo gestor indicado e depois pela regra de alçada. Reprovar exige motivo, que volta para o solicitante. |
| 3 | **Cotação** | O pedido aprovado vira uma cotação. O comprador define o que cada fornecedor deve informar (preço, prazo, condição de pagamento etc.). |
| 4 | **Propostas** | O comprador busca e convida fornecedores. Eles recebem um link e respondem no Portal do Fornecedor, inclusive com proposta parcial. |
| 5 | **Comparação e escolha** | O mapa comparativo mostra as propostas lado a lado e destaca os melhores valores. O comprador pode negociar, ajustar preço, dar desconto e dividir a compra entre fornecedores. |
| 6 | **Aprovação da escolha** | Conforme o valor total, a escolha precisa de um aprovador. Ninguém aprova a própria escolha. |
| 7 | **Ordem de Compra** | Com a escolha aprovada, o Nexo gera uma OC por fornecedor vencedor. Os fornecedores são avisados do resultado; quem perdeu não vê preços. |
| 8 | **Acompanhamento** | Histórico completo de cada compra e painéis de gastos e economia. |

**Travas de controle que o Nexo aplica sozinho:**
- o solicitante não aprova o próprio pedido;
- reprovar sempre exige motivo;
- pedido aprovado não pode mais ser alterado;
- a OC só sai depois da aprovação por valor;
- ninguém indica nem aprova a si mesmo;
- o fornecedor perdedor não recebe os preços dos outros.

---

## 4. Os módulos, um a um

Legenda da situação: **✅ Funcionando** · **⚠️ Funciona com ressalva** · **⏳ Ainda não ligado**

### 4.1 Início e MIA (assistente de IA)

**Quem usa:** todos os perfis.

- **Home por perfil:** cada pessoa abre o Nexo numa página feita para o seu papel. O solicitante vê os pedidos dele; o aprovador vê as pendências; o comprador vê a fila de cotações; o master vê os indicadores gerais. Quem tem mais de um papel troca de visão com um clique.
- **MIA, a assistente:** um chat disponível em todas as telas. Ela responde perguntas ("como está meu pedido?"), ajuda a abrir pedidos e mostra resumos de gastos.
- **Comandos rápidos:** digitando `/` no chat aparecem atalhos:

| Comando | Para quê |
|---|---|
| `/nova` | Abrir um pedido novo |
| `/rc` | Ver meus pedidos ou a situação de um pedido |
| `/rfq` | Ver cotações ou a situação de uma cotação |
| `/aprovar` | Ver e decidir uma aprovação pendente |
| `/lembrete` | Cobrar um fornecedor ou um aprovador |
| `/spend` | Resumo de gastos por período |
| `/mia` | Fazer uma pergunta livre à MIA |
| `/ajuda` | Lista de comandos |

- **A MIA nunca grava nada sozinha:** ela consulta e pré-preenche; quem confirma é sempre a pessoa.

**Situação:** ✅ Funcionando. Quando a IA da plataforma não responde, a tela avisa e segue funcionando sem ela.

---

### 4.2 Pedido de Compra (Requisição — RC)

**Quem usa:** solicitante (e qualquer outro perfil que precise pedir algo).

- **Formulário guiado**, com o tipo de pedido escolhido por botões: cadastro de fornecedor, ativo, uso e consumo, frete, licença (aquisição ou renovação), manutenção e outros.
- **Vários itens** no mesmo pedido, com quantidade, unidade e valor.
- **Urgência, data de necessidade e centro de custo** (já vem preenchido pelo cadastro da pessoa).
- **Resumo ao vivo** ao lado do formulário, mostrando o total e o que ainda falta preencher.
- **Preenchimento pela MIA:** a pessoa descreve em português o que precisa e a MIA preenche.
- **Catálogo de materiais e serviços:** ao digitar o item, o Nexo sugere itens do catálogo.
- **Validação por IA:** confere se o pedido está completo e coerente antes de enviar.
- **Aviso de pedido duplicado:** alerta quando a pessoa já pediu algo igual recentemente.
- **Rascunhos:** salvar e terminar depois.
- **Minhas requisições:** acompanhar em que etapa cada pedido está e editar enquanto ainda não foi aprovado.

**Situação:** ✅ Funcionando.

---

### 4.3 Aprovações (Alçada)

**Quem usa:** gestor, aprovador, superaprovador.

- **Aprovador indicado:** quando ligado, o solicitante indica o gestor que aprova primeiro.
- **Alçada:** regras que definem quem aprova, conforme valor, categoria ou equipe.
- **Classificação por IA:** sugere o nível de aprovação de cada pedido.
- **Minhas aprovações:** fila do aprovador, com aprovar e reprovar (o motivo é obrigatório).
- **Ausência e delegação:** o aprovador indica quem aprova por ele num período.
- **Trilha de aprovação:** mostra cada etapa, quem decidiu e quando.
- **Destravar pedidos:** o superaprovador libera pedidos parados.

**Situação:** ⚠️ Funciona com ressalva.
- A aprovação pelo gestor indicado e a trilha estão funcionando.
- No ambiente principal, as **regras de alçada configuradas não estão sendo aplicadas**. A causa é um problema de leitura da configuração, com correção conhecida.
- O aviso de pedido parado em aprovação existe, mas está desligado.

---

### 4.4 Central de Cotações (RFQ)

**Quem usa:** comprador.

- **Painel de cotações** em lista ou quadro, com busca e filtro por situação.
- **Pedidos aprovados sem cotação:** mostra o que ainda precisa ser cotado.
- **Dossiê da cotação**, com abas:
  - **Resumo:** itens, quantidades, valor estimado, urgência;
  - **Fornecedores:** busca, sugestão, convite e situação de cada convidado;
  - **Propostas e mapa:** comparação e escolha;
  - **OC:** geração da Ordem de Compra;
  - **Histórico:** tudo o que aconteceu na cotação;
  - **Insights:** observações da IA.
- **Setup da cotação:** o comprador define as colunas que o fornecedor deve preencher (preço, prazo, NCM etc.) e as condições de pagamento aceitas.
- **Modelos de e-mail** para convite, cobrança e negociação.

**Situação:** ✅ Funcionando.

---

### 4.5 Fornecedores (busca e convite)

**Quem usa:** comprador e master.

- **Busca na base inteira de fornecedores**, por descrição, categoria, nome ou CNPJ, em poucos segundos.
- **Sugestão por IA** de fornecedores adequados ao item.
- **Convite:** o fornecedor recebe um e-mail com link de acesso exclusivo. Se ele ainda não existe no cadastro, o Nexo cadastra automaticamente.
- **Descrição obrigatória:** todo fornecedor novo precisa de uma descrição do que fornece, o que melhora as buscas futuras.
- **Base de fornecedores:** cadastro, edição e importação por planilha.

**Situação:** ✅ Funcionando.
- A sugestão de fornecedores "de mercado" usa o conhecimento da IA, sem pesquisa na internet.
- O convite depende do e-mail (SMTP) configurado no ambiente.

---

### 4.6 Portal do Fornecedor

**Quem usa:** fornecedor externo.

- Acesso pelo link recebido no convite, sem precisar de senha.
- Vê os itens da cotação e envia a proposta em formato de planilha.
- Pode **colar direto do Excel** e enviar **proposta parcial** (só alguns itens).
- Pode atualizar a proposta dentro do prazo.
- Também pode acompanhar as cotações pelo menu "Minhas Cotações" do Portal do Solicitante.
- Não vê nada interno da empresa nem as propostas dos concorrentes.

**Situação:** ✅ Funcionando.

---

### 4.7 Negociação, comparação e escolha

**Quem usa:** comprador; aprovador por valor.

- **Cobrança (follow-up):** lembrete ao fornecedor que ainda não respondeu.
- **Negociação por e-mail**, e **negociação automática** com apoio da IA.
- **Mapa comparativo:** propostas lado a lado, item por item, com o melhor valor destacado.
- **Ajuste de preço e desconto:** registra o preço negociado sem perder a proposta original.
- **Compra dividida:** separa a quantidade de um item entre fornecedores (ex.: 60% para um, 40% para outro). O Nexo confere se a soma fecha.
- **Aprovação da escolha por valor:** o Nexo indica o aprovador conforme o total e bloqueia a OC até a aprovação.
- **Resultado aos fornecedores:** um aviso para cada um, vencedor ou não selecionado. O não selecionado não recebe preços. O aviso não é enviado duas vezes.

**Situação:** ✅ Funcionando.
- A cobrança automática diária existe, mas a rotina que a dispara ainda não foi agendada; hoje a cobrança é feita pelo comprador.
- As respostas que o fornecedor manda por e-mail, fora do portal, não são lidas pelo Nexo.

---

### 4.8 Ordem de Compra (OC) e ERP

**Quem usa:** comprador.

- Gera **uma OC por fornecedor vencedor**, com itens, quantidades, valores e aprovador.
- A OC fica registrada no Nexo, com o histórico da compra.
- **Envio ao ERP:** o formato de envio já está pronto, mas a ligação com o ERP do cliente ainda não foi feita.

**Situação:**
- ✅ Geração da OC funcionando.
- ⏳ Envio ao ERP ainda não ligado. Hoje a OC aparece como "Aguardando integração ERP" e precisa ser lançada no ERP manualmente.

---

### 4.9 Análise de Gastos, Torre de Controle e Sala de Comando

**Quem usa:** master e gestores.

- **Análise de gastos (Spend):** quanto se gastou por categoria, fornecedor, centro de custo e mês, com análise por IA.
- **Torre de Controle / Sala de Comando:** painéis e históricos de pedidos, cotações e gastos, com o livro de OCs, a economia (saving) obtida e exportação em planilha.

**Situação:** ✅ Funcionando.

---

### 4.10 Catálogo e Cadastros (Master Data)

**Quem usa:** master.

- **Catálogo de materiais e serviços:** itens padronizados que aparecem como sugestão no pedido. Importação por planilha.
- **Centros de custo** e dados financeiros.
- **Base de fornecedores** (ver 4.5).
- **Conector de cadastros:** preparado para sincronizar fornecedores e dados financeiros com o ERP.

**Situação:**
- ✅ Telas e importação por planilha funcionando.
- ⏳ Carga dos dados da CVH pendente (planilhas de fornecedores e centros de custo preparadas).
- ⏳ Sincronização com o ERP ainda não ligada.

---

### 4.11 Configurações e Acessos

**Quem usa:** master.

- **Equipe e acessos:** dar e tirar perfis (comprador, gestor, superaprovador, master); ligar compradores a categorias e times.
- **Regras de aprovação:** alçada por valor e categoria, aprovador indicado, faixas de aprovação da escolha.
- **Regras de cotação:** mínimo de cotações, pesos de preço, prazo e condições, prazos de resposta, regras de cobrança, prazos de pagamento aceitos.
- **E-mail (SMTP):** a conta pela qual o Nexo envia convites e avisos.
- **Modelos de e-mail.**
- **Validação por IA:** nível de rigor (leniente, equilibrado, rigoroso).

**Situação:** ⚠️ Funciona com ressalva.
- Acessos, regras de cotação e modelos funcionam.
- No ambiente principal, a tela de alçada não está gravando as regras (mesmo problema do item 4.3).
- Algumas configurações existem, mas ainda não têm tela: aviso de atraso na aprovação, integração com Slack ou Teams e mapa de gestor por solicitante.

---

### 4.12 Suporte e Pesquisa de Satisfação

**Quem usa:** todos os perfis.

- **Botão Suporte** ao lado da logo: abre um chamado com a tela, o usuário e o horário já preenchidos. A pessoa acompanha os próprios chamados.
- Um **diagnóstico automático** aponta onde está o problema em segundos e ajuda o time de suporte.
- **Pesquisa de satisfação** a cada trimestre, com nota geral, nota por módulo e NPS. A pessoa pode adiar ou dispensar.

**Situação:**
- ✅ Funcionando no ambiente principal.
- ⏳ No ambiente de homologação da CVH, o botão Suporte ainda está oculto, porque falta instalar o agente de diagnóstico.

---

## 5. Ferramentas internas (não aparecem para o cliente)

| Ferramenta | Para quê |
|---|---|
| **Nexo Manager** | Painel do time que mantém o Nexo. Reúne os ambientes, o mapa de onde algo quebrou, uso por módulo, riscos, satisfação, chamados de suporte e o migrador |
| **Migrador** | Copia o Nexo de um ambiente para outro, com simulação antes e sem apagar nada no destino |
| **Correção assistida (Auto Fix)** | A IA propõe a correção de um erro. Ela é testada antes e só entra no ar com aprovação de uma pessoa, com volta em um clique |
| **Calculadora de uso** | Mede quantas execuções e quantas chamadas de IA o Nexo consome, para acompanhar custo |

---

## 6. Resumo da situação atual

| Módulo | Situação |
|---|---|
| Início e MIA | ✅ |
| Pedido de Compra | ✅ |
| Aprovações | ⚠️ regras de alçada não aplicadas no ambiente principal; aviso de atraso desligado |
| Central de Cotações | ✅ |
| Fornecedores | ✅ (depende do e-mail configurado) |
| Portal do Fornecedor | ✅ |
| Negociação, comparação e escolha | ✅ (cobrança automática não agendada) |
| Ordem de Compra | ✅ geração · ⏳ envio ao ERP |
| Análise de Gastos e Torre | ✅ |
| Catálogo e Cadastros | ✅ telas · ⏳ carga da CVH e ligação com ERP |
| Configurações e Acessos | ⚠️ alçada não grava no ambiente principal; algumas opções sem tela |
| Suporte e Satisfação | ✅ · ⏳ botão Suporte na homologação da CVH |

**Ambientes:**

| Ambiente | Situação |
|---|---|
| Principal (`iagentics`) | Nexo completo; origem de onde ele é copiado |
| Homologação da CVH (`cvhhmg`) | Nexo instalado em 23/11 e testado de ponta a ponta em 24/11 (19 de 19 etapas). 38 solicitantes liberados. Falta configurar o e-mail e instalar o suporte |
| Produção da CVH (`cvh`) | Nexo ainda não instalado |

---

## 7. O que vem a seguir

Os próximos passos e sugestões de melhoria estão no documento `Nexo_Plano_de_Melhorias.md`. Em resumo:
- deixar as regras de alçada valendo;
- configurar e testar o e-mail;
- ligar a OC ao ERP;
- carregar os cadastros da CVH;
- depois disso, acompanhamento de entrega, aprovação por e-mail ou Teams e acordos de preço.
