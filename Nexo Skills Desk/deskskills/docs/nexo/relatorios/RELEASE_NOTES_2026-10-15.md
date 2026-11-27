# Nexo (comprAI) — Release Notes de 08/10 a 15/10/2026

**Ambiente:** `iagentics.desk.ms` (Desk Manager)
**Período:** 08/10/2026 a 15/10/2026. Continua o `RELEASE_NOTES.md`, que fechou o roadmap: 32 de 32 tarefas IAG no ar em 08/10.
**Fonte:** `maestro-desk-manager/memory.md` e os scripts e saídas em `_revisao/` e `nexo-regressao/`.

---

## 1. Resumo

| Data | Entrega | Situação |
|---|---|---|
| 08/10 | Sala de Comando com históricos (RFQ, RC, Spend), novos comandos de barra, MIA agente em popup global, casca v4 e formulário de RC v2 | No ar |
| 09/10 | Auditoria de acessos, 4 correções de permissão, master por perfil, período no `/spend` | No ar |
| 09/10 | Busca de fornecedores refeita (rápida e sobre a base inteira) e descrição obrigatória do fornecedor | No ar |
| 12–14/10 | Levantamento de todas as configurações do Nexo e plano do módulo de compra automática | Documentos entregues; nada alterado no Desk |
| 14/10 | Validação e correção das planilhas de carga (Master Data, Fornecedores, Centros de custo) | Arquivos gerados localmente; nada subido |
| 14–15/10 | Migrador de Ambiente: embed do Painel que clona o ambiente em outro Desk Manager | No ar (Maestro 8923, Embed 000014) |

---

## 2. O que mudou

### 2.1 Sala de Comando, MIA e casca (08/10)
- **Sala de Comando (8704):** 3 abas novas, só leitura e só para master:
  - Histórico de RFQs: busca, filtro por situação, detalhe com propostas e OCs, exportação CSV.
  - Histórico de RCs: itens, etapa, aprovador, RFQ e OC.
  - Histórico de Spend: solicitado x OC por mês, por categoria, fornecedor e centro de custo; livro de OCs; CSV.
  - O "Histórico de RFQs fechadas" saiu da tela de RFQ (8195).
- **Comandos de barra (8784):**
  - `/rc` e `/rc <código>` (lista ou status completo da RC).
  - `/rfq` e `/rfq <código>` (lista ou status da cotação).
  - `/spend` ou `/mia spend` (resumo e 5 gráficos).
  - `/mia <pergunta>` (encaminha ao agente).
  - `/nova` abre RC (fazia o antigo `/rc`).
- **MIA agente (8784 `MiaAgente`):** a IA escolhe ferramentas só de leitura, o backend executa respeitando o escopo do usuário e a IA redige a resposta. Ela nunca grava; apenas pré-preenche a RC para o usuário enviar.
- **Casca v4 (8238):**
  - Chat único (Home + popup flutuante da MIA em todas as telas).
  - Tabelas, cards, KPIs e gráficos SVG.
  - Menu `/` com 8 comandos.
- **Formulário de RC v2 (8238):**
  - Tipo por chips.
  - Itens em linhas compactas.
  - Urgência em pills.
  - Resumo ao vivo com pendências.
  - Preenchimento pela MIA.

### 2.2 Segurança e acessos (09/10)
- Auditoria completa das ações do 8784: o guard HMAC (verificação de assinatura) protege 32 de 34 ações. Testes negativos (sem assinatura, assinatura forjada, expirada, sem perfil) deram 0 divergências.
- **Correções:**
  1. A tela "Minhas requisições" não era entregue a ninguém em produção (8238).
  2. A aprovação da seleção passou a exigir comprador, gestor ou master (8784).
  3. O Resumo da Sala de Comando passou a exigir master (8704).
  4. **O master passou a valer pelo perfil cadastrado** (Table 21) na Sala de Comando e no 8195. Antes só valia a constante, o que negava dados ao Rodrigo.
- **Período no `/spend`:** 30d, mês, mês passado, trimestre, ano, `setembro`, `2026-09`, `dd/mm/aaaa a dd/mm/aaaa` etc.
- A MIA devolve "IA indisponível" de forma clara, e a casca cai no plano B.

### 2.3 Busca de fornecedores e descrição obrigatória (09/10)
- **Causa do "a busca não funciona" (8451):**
  - Olhava só os primeiros 15 a 40 de 1.009 fornecedores.
  - Fazia 1 chamada por fornecedor, chegando a 170 s e dando timeout.
  - Tratava a resposta vazia da IA como "sem sugestões".
- **Novo motor:**
  - 1 leitura da base inteira (cerca de 1 s).
  - Pontuação determinística por descrição, categoria e nome, mais sinônimos da IA.
  - Aviso claro quando nada casa.
  - Tempos: por cadastro 1,7 s; por CNPJ 1,3 s; sugestão 3 a 5 s.
- **Descrição do fornecedor obrigatória**, com no mínimo 15 caracteres e 3 palavras:
  - Exigida no CSV de importação, no formulário de cadastro de fornecedor e no convite manual.
  - Botão "Descrever/Editar" e filtro "só sem descrição" na Base de fornecedores.
- Corrigido o formulário v2, que não enviava o "Cadastro de Fornecedor".

### 2.4 Levantamento de configurações e plano de compra automática (12–14/10, só leitura)
- `mapa_configuracoes_nexo.md`: todas as configurações dos 16 Maestros, com status (OK, quebrado, oculto, morto), efeito de cada uma e propostas de novas seções na tela de Configurações.
- `plano_modulo_compra_automatica.md`: plano, ainda não executado, de compra 100% automática com fornecedores homologados. Estimativa de cerca de 10 dias úteis.
- **Achado crítico, ainda não corrigido:** a configuração de alçada (Table 5, registro Chave 70) está bloqueada para listagem. Por isso:
  - A tela 8276 mostra tudo desligado e o Salvar não grava.
  - O robô de alçada (8162) cai em "nenhuma regra ativa".
  - A edição de RC no 8784 não checa duplicidade.
  - A correção está proposta e aguarda OK.

### 2.5 Planilhas de carga (14/10, nada subido)
- **Problemas encontrados nos dados vivos:**
  - Catálogo (T17, 505 itens) com categorias em código, em vez das 6 oficiais.
  - Conta contábil vazia em todos os itens.
  - Fornecedor padrão apontando para nomes que não existem.
  - 1.009 fornecedores sem descrição.
  - Nenhum centro de custo importado.
- **Gerados (em `Downloads\nexo-desk-proxima-fase\...`):**
  - `NEXO_MasterData_Catalogo_parte1.xlsx` e `parte2.xlsx`: 505 itens corrigidos.
  - `NEXO_Fornecedores.csv`: 1.018, todos com descrição.
  - `NEXO_Centros_de_Custo.csv`: 28 centros.
  - Os modelos originais do sistema.
  - O validador, com as mesmas regras dos parsers, deu 0 falhas.

### 2.6 Migrador de Ambiente (14–15/10)
Embed **"Migrador de Ambiente"** no menu do operador do Painel. Ele **clona** este ambiente em outro Desk Manager: Tables (estrutura, sem registros), Maestros (fluxo e constantes), Crons e Embeds, incluindo o mini app "Nexo" do Space.

- **Origem automática:** é sempre o ambiente atual, lido com o token do próprio ambiente (cron de autenticação), que não sai do servidor. O operador digita só o prefixo e as 2 chaves de API do destino.
- **Clonar, não mover:**
  - A origem só é lida: escrita nela é bloqueada no código.
  - No destino ele só cria, nunca apaga.
  - Bloqueia quando origem e destino são o mesmo ambiente, confirmado pelo token a cada escrita.
  - Não duplica se for rodado de novo.
- **Ajustes automáticos no destino:**
  - URLs, tokens e e-mails dos webhooks trocados pelos do destino.
  - Host `{prefixo}.desk.ms` trocado pelo do destino.
  - Constantes comprimidas e em base64 ajustadas.
  - Segredos `CST_*SECRET` gerados novos.
  - Numeração das Tables preservada, ou remapeada quando o destino já tem Tables.
  - Cron de autenticação recebe as chaves do destino.
  - Crons de rotina criados desligados.
- **Fluxo da tela:** simulação antes de gravar, progresso salvo para retomar, botão "Verificar destino" e relatório em JSON.
- **Acesso:** só operadores autorizados (hoje o código 4), por um ticket assinado com validade de 12 h.
- **Problemas corrigidos no caminho:**
  - Tela em branco: o Painel exige a resposta no formato `{type, base64}`.
  - Token da origem vazio: o fluxo precisa declarar o cron de autenticação.
  - A frase de erro do login era aceita como se fosse token.
  - Retentativa que duplicava objetos.
- **Testes:**
  - 3 cenários com destino simulado: A 25/0, B 24/0, C 23/0.
  - Teste ao vivo abrindo exatamente como o Painel abre: origem automática, inventário e simulação com 0 resíduos e 0 gravações.
  - **Ainda não testado: migração real num destino real.**

---

## 3. O que tem no Nexo hoje (ambiente iagentics)

### 3.1 Telas por perfil (casca 8238, aba "Nexo" no Space)
| Perfil | O que vê |
|---|---|
| Solicitante | Home própria; abrir RC (formulário v2 + MIA); Minhas requisições (editar enquanto pendente); rascunhos |
| Aprovador / gestor | Home; Minhas aprovações (aprovar, reprovar com motivo, delegar); ausência com delegação; aprovação da seleção por alçada |
| Comprador | Home com fila por categoria; Central de Cotações RFQ (kanban/lista, dossiê, setup, convite, mapa, propostas, seleção, OC) |
| Master | Tudo acima + Sala de Comando (dashboards e históricos), Torre, Spend, Base de fornecedores, Centros de custo, Fluxo de aprovação, Configurações (alçada, RFQ, SMTP, Master Data), Destravar RCs (superaprovador), Perfis |
| Fornecedor (externo) | Portal do fornecedor (8474) por link com token: proposta em planilha, envio parcial, colar do Excel |

MIA em todas as telas: chat, comandos `/rc /rfq /nova /spend /mia /lembrete /aprovar /ajuda` e agente de leitura.

### 3.2 Maestros (16 + migrador)
| Chave | Maestro | Função |
|---|---|---|
| 8238 | NEXO | Casca, formulário de RC, MIA, constantes do produto |
| 8286 | Formulario_Compras_Abertura_RC | Template do formulário |
| 8276 | Configurações RC | Configurações (alçada, RFQ, SMTP, Master Data) |
| 8162 | Alçada de Requisições Agent | Classificação, aprovação por alçada, SLA |
| 8195 | RFQ Agent | Central de Cotações |
| 8451 | RFQ - Sourcing de Fornecedores (IA) | Busca e convite de fornecedores |
| 8474 | RFQ - Portal do Fornecedor | Portal externo de propostas |
| 8495 | RFQ - Operações de Cotação | Mapa, seleção, aprovação, OC, notificações, FUP |
| 8557 | RFQ - Negociação Automática (IA) | Negociação com fornecedores |
| 8197 | Spend Analysis Agent | Análise de gastos |
| 8653 | Nexo - RC - Catálogo de Materiais e Serviços | Catálogo e importação |
| 8657 | Nexo - RC - Validação de Requisições (IA) | Validação da RC por IA |
| 8684 | Nexo - MasterData - Conector ERP | Sincronização do Master Data |
| 8704 | Nexo - Spend - Torre de Controle Geral | Sala de Comando |
| 8731 | Nexo_RFQ_Agent_UI | Órfão (pode ser apagado com o seu OK) |
| 8784 | Nexo - Central de Compradores | Perfis, compradores, aprovações, Home, MIA (comandos e agente) |
| 8923 | Migrador de Ambiente | Clona o ambiente (não faz parte do Nexo; não é copiado) |

### 3.3 Embeds
| Chave | Embed | Onde aparece |
|---|---|---|
| 000004 | Nexo | Aba do Space (mini app) |
| 000005 | Solicitação de Compras - Portal | Portal do solicitante |
| 000006 | Minhas Cotações - Portal | Portal do solicitante |
| 000012 | Catálogo de Materiais | Menu do operador |
| 000013 | Torre de Controle | Menu do operador (devolve HTML direto; se abrir em branco no Painel, a causa é a mesma do migrador) |
| 000014 | Migrador de Ambiente | Menu do operador |

### 3.4 Tables (37) e crons (4)
- **Principais:** 1 RC, 2 Fornecedores ERP, 4 SMTP, 5 Alçada, 6 Fornecedores da RFQ, 7 Propostas, 8 Configuração RFQ, 9 Templates, 10 Timeline, 11 OCs, 12 Negociação automática, 17 Catálogo, 18 Validação IA, 19 Assets, 20 Rascunhos, 21 Auditoria/eventos (perfis, compradores, configurações), 22/23 Master Data, 25 Snapshot de configuração por RFQ, 26 RFQs (v2), 27 Templates de setup, 42 Perfis.
- **Legadas ou bloqueadas:** 3, 5 e 28 estão sem listagem (contornado); 29, 31, 38 e 40 são versões de configuração.
- **Testes antigos:** 30, 32 a 37, 39 e 41 (`Teste_*`). Podem ser limpas com o seu OK.
- **Crons:**
  - `CRON_comprai_auth`: token do ambiente.
  - `CRON_access_token_Ronaldo`.
  - `CRON_FUP_RFQ`: todo dia às 8h.
  - `CRON_SLA_Alcada`: todo dia às 9h.

### 3.5 Qualidade
- **Regressão:** `nexo-regressao/regress.py`, com `--ui` (telas), `--e2e` (fluxo completo RC → OC, 19 etapas, resíduo 0) e `--only`. A última rodada completa (09/10) deu 50/52; as 2 falhas foram tratadas no próprio regress: o CFG-02 foi atualizado para a nova regra de descrição obrigatória, e o IAG-32 deixou de depender da IA do Desk, que estava devolvendo vazio.
- **Backups:** feitos antes de cada publicação, em `_revisao/backups/`.

---

## 4. Pendências e riscos

| # | Item | Depende de |
|---|---|---|
| 1 | Corrigir a leitura da alçada (Table 5, Chave 70) no 8276, 8162 e 8784 | OK do Ronaldo |
| 2 | Subir as planilhas corrigidas (catálogo, fornecedores, centros de custo) | OK do Ronaldo |
| 3 | Primeira migração real com o Migrador, e conferência do destino pelo relatório | Ambiente de destino |
| 4 | Embed da Torre (000013) possivelmente em branco no Painel (mesma causa do migrador) | Confirmar e corrigir |
| 5 | Endurecer 8495, 8162, 8276, 8195, 8451 e 8197 com assinatura (hoje só o segredo da URL) | Decisão do Ronaldo |
| 6 | Validação do fluxo ponta a ponta com o Rodrigo (até 11/11); confirmar a IAG-33 (rascunho) | Rodrigo |
| 7 | Teste com e-mail real da IAG-180; chamado ao suporte sobre as Tables bloqueadas | Operação |
| 8 | Conector ERP de centro de custo (IAG-30) | Acesso ao ERP do cliente |
| 9 | Limpeza: Maestro 8731 órfão, Tables `Teste_*` e 4 clientes "[TESTE REG]" antigos | OK do Ronaldo |
| 10 | Compra automática (plano pronto; 5 decisões com o Rodrigo) | Decisão de produto |
