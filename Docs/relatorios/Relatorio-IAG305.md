# Relatório IAG-305: NEXO Compras
## Log de envio por fornecedor, reenvio de falhas, Auditoria da RC/RFQ e menu lateral

**Data:** 03/12/2026
**Ambiente:** HMG (iagenticshmg). **Produção (iagentics) não foi alterada.**
**Registro técnico completo:** `Changelog/CHANGELOG.md` (entradas IAG305) e `deskskills/maestro-desk-manager/memory.md`.

---

## 1. Objetivo

Pedido original:
1. Registrar cada envio da RFQ por fornecedor, com data, assunto e status (`enviado` ou `erro`).
2. Mostrar esse registro no NEXO Compras (aba Fornecedores).
3. Permitir reenviar só os envios com status `erro`.
4. Testar com um e-mail inválido.
5. Registrar tudo no changelog.

Pedidos acrescentados no mesmo dia:
- Uma aba ao lado de "Rodada de Negociação" que guarda tudo o que acontece na RC e na RFQ, com dia, horário e rodada, e com filtro por rodada. A aba se chama **Auditoria**.
- Registrar também os erros ao escrever o e-mail de negociação.
- Conferir se o e-mail existe.
- Menu lateral do Nexo: recolher quando o mouse sai e crescer quando o mouse entra.
- Não enviar e-mail de teste.

---

## 2. O que foi entregue

### 2.1 Aba Auditoria (RFQ Agent, Maestro 8531)
- Fica logo depois de "Rodada de Negociação" no dossiê da RFQ.
- É uma tabela só, com as colunas **Dia e horário | Rodada | Evento | Quem | Detalhe | Status**.
- Filtros:
  - **Rodada:** Todas, R1 a Rn ou RC.
  - **Tipo:** Envios da RFQ; Fornecedores (lembretes e respostas); Negociação; Seleção, resultado e OC; Rodadas; RC (aprovação e edição).
  - **Status:** Todos, OK ou Com erro.
  - **Busca:** por fornecedor, e-mail ou assunto.
- Eventos mostrados:
  - envios da RFQ, com e sem erro, e o motivo do erro;
  - convite, lembrete e resposta do fornecedor;
  - negociação enviada, negociação recusada (com o motivo) e negociação automática (iniciada, parada, concluída);
  - seleção, nova rodada aberta e resultado enviado aos fornecedores;
  - eventos da RC: enviada ao aprovador, aprovada, reprovada, delegada, editada e destravada pelo superaprovador, e lembrete ao aprovador;
  - OC gerada e OC enviada ao ERP.
- O envio que deu certo mostra "Enviado em <dia> às <hora>".

### 2.2 Reenvio (aba Fornecedores)
- O botão **Reenviar** só aparece em envio com erro, na rodada atual, quando o fornecedor ainda não tem nenhum envio que deu certo.
- O comprador pode corrigir o e-mail antes de reenviar.
- O servidor também bloqueia o reenvio de um envio que já deu certo (`reenvio_bloqueado`).
- O reenvio usa o mesmo convite e o mesmo link do fornecedor. O novo envio entra como uma linha nova (`origem=reenvio`, `reenvio_de=<chave do envio com erro>`).

### 2.3 Conferência do e-mail (Sourcing, Maestro 8536, `PARSE_Provisionar_Fornecedor`)
A conferência roda no servidor, no convite e no reenvio. Tem três etapas, e se uma falha as seguintes não rodam.

1. **Formato** (erro `email_invalido`). O e-mail é recusado se:
   - estiver vazio ou sem "@";
   - tiver mais de um "@";
   - a parte antes do "@" estiver vazia, tiver mais de 64 caracteres, começar ou terminar com ponto, ou tiver ".." seguidos;
   - tiver caracteres não aceitos em e-mail;
   - o domínio não tiver terminação válida (".com", ".br" etc.);
   - o endereço passar de 254 caracteres.

   Exemplos recusados: `fornecedor.sem.arroba` e `vendas@empresa`.
2. **Domínio existe e recebe e-mail** (erro `email_inexistente`). O sistema consulta o DNS público do Google (`https://dns.google/resolve`):
   - Primeiro procura o servidor de e-mail do domínio (registro MX).
   - Se não houver MX, procura um endereço do domínio na internet (registros A/AAAA).
   - Se o domínio não existir, o envio é barrado com "o domínio do e-mail não existe ou não recebe e-mails".
   - Se a consulta ao DNS falhar, o envio **não** é barrado, para uma falha de rede não travar um convite válido.

   Exemplo recusado: `vendas@empresa-que-nao-existe.com.br`.
3. **Envio** (`PARSE_Enviar_Convite_RFQ`, novo bloco com smtplib). Se o servidor de e-mail recusar na hora, o sistema grava a recusa como erro, com o motivo devolvido pelo servidor.

Em qualquer erro, nada é enviado e nenhum convite é criado. O erro vai para a Auditoria.

A tela deixou de barrar o e-mail sem "@". Ela barra só o e-mail em branco, para que todo erro chegue ao servidor e fique registrado.

### 2.4 Erros ao escrever o e-mail de negociação (Operações, Maestro 8538, `PARSE_EnviarNegociacao`)
- Cada negociação recusada fica gravada com o motivo, o assunto e um trecho da mensagem. Exemplos: a mensagem cita preço ou concorrente (regras da IAG-303), ou está sem assunto ou sem mensagem.
- Esses registros aparecem na Auditoria como "Negociação não enviada". Eles não entram na linha do tempo nem na contagem de trocas.

### 2.5 Menu lateral (shell do Nexo, Maestro 8533)
- **No computador:** o menu fica recolhido, só com os ícones. Com o mouse ou o foco do teclado dentro dele, cresce **por cima** da tela, sem empurrar o conteúdo. Quando o mouse sai, ele encolhe.
- O botão ☰ fixa o menu aberto e, no clique seguinte, volta ao modo automático. A escolha fica guardada no navegador.
- **No celular:** nada mudou.

---

## 3. Versões publicadas no HMG

| Versão | Hora | O que mudou | Backup (`_revisao/backups/`) |
|---|---|---|---|
| v1 | 12:19 | Log de envio e reenvio só de erro | `R45-IAG305-iagenticshmg-8536-20261203T121928`, `…-8531-20261203T121933` |
| v2 | 12:34 | Rodada em cada registro e filtro por rodada; e-mail sem "@" passa a ser registrado | `R45B-IAG305-V2-iagenticshmg-8536-20261203T123358`, `…-8531-20261203T123402` |
| v3 | 12:48 | Correção de erro que bloqueava convites válidos | `R45C-IAG305-V3-iagenticshmg-8536-20261203T124842`, `…-8531-20261203T124846` |
| v4 | 14:06 | Auditoria, domínio inexistente, erros da negociação | `R45D-IAG305-V4-iagenticshmg-8536-20261203T140611`, `…-8531-…T140615`, `…-8538-…T140619` |
| Menu | 14:19 | Menu lateral recolhe e expande com o mouse | `R45E-SIDE-iagenticshmg-8533-20261203T141912` |
| v5 | 14:32 | Coluna "Ação" retirada da Auditoria | `R45F-IAG305-V5-iagenticshmg-8531-20261203T143254` |

Cada deploy tem as mesmas proteções:
- primeiro roda em modo de simulação (dry-run);
- confere que o que está no ar é exatamente a versão anterior;
- faz backup antes de trocar;
- confere depois da publicação que o Maestro ficou igual ao enviado.

**Incidente (já corrigido):** entre 12:19 e 12:48, a v1 e a v2 bloqueavam todo convite com e-mail válido, por um erro de código (`NameError: name '_re305' is not defined`). No Maestro, uma função definida dentro de um bloco não enxerga os outros nomes do bloco. O log de execuções do 8536 mostra que só os testes desta tarefa rodaram nesse período. Nenhum convite de usuário foi perdido. A v3 corrigiu o erro, e o teste local passou a rodar os blocos do mesmo jeito que o Maestro roda.

---

## 4. Testes

| Teste | Resultado | Observação |
|---|---|---|
| Regras do servidor, local (`r45_iag305_teste_local.py`) | 58/58 | Servidor de e-mail local real; DNS simulado |
| Tela, local no Chrome (`r45_iag305_teste_ui.py`) | 57/57 | Inclui: Auditoria sem Reenviar, Reenviar na aba Fornecedores |
| Menu lateral (`r45_side_teste_ui.py`) | 30/30 | No celular, a tela ficou igual à anterior |
| Ao vivo no HMG, v3 (`r45_iag305_verif_hmg.py`) | 11/11 | Os 4 itens pedidos. Enviou 1 e-mail de teste para @teste.local |
| Tela publicada no HMG, v3 (`r45_iag305_verif_ui_hmg.py`) | 15/15 | Página real aberta no Chrome, só leitura |
| Ao vivo no HMG, v4 (`r45_iag305_verif_v4_hmg.py`) | 12/12 | **Nenhum e-mail enviado** |

Conferência dos 4 itens pedidos, ao vivo no HMG:
1. **Registro de fornecedor, data, assunto e status:** envio aceito gravado como `enviado` (registro 31669); erros gravados como `erro`, com o motivo.
2. **Log no NEXO Compras:** aparece na aba Fornecedores e na aba Auditoria.
3. **Reenvio só de erro:** reenviar o 31669, que tinha dado certo, foi recusado (`reenvio_bloqueado`). Reenviar o 31667, que tinha dado erro, foi aceito e gerou o 31671.
4. **E-mail inválido:** gravado como erro (`email_invalido`), sem convite criado. Domínio inexistente gravado como `email_inexistente` (31689).

---

## 5. Cortado a pedido do usuário
- O nome "Log" virou "Auditoria".
- A checagem de "fornecedor sem o produto" saiu, porque a MIA já filtra os fornecedores pelo catálogo.
- A coluna "Ação" saiu da Auditoria. O Reenviar fica só na aba Fornecedores.

---

## 6. Limite conhecido
Uma caixa que não existe dentro de um domínio válido não é detectada, por exemplo `nome-errado@gmail.com`. O envio sai e o aviso de "não entregue" chega depois na caixa do remetente. O sistema não lê essa caixa, e isso ficou fora do escopo.

---

## 7. Pendências
1. **Etapa 2 (aguarda decisão):** gravar na Auditoria os erros dos outros 7 envios de e-mail. São lembrete, negociação, PDF da OC, resultado e pedido de ajuste de preço (Maestro 8538), e parecer técnico e RC destravada (Maestro 8545). Ainda não foi feito, porque muda envios que já funcionam.
2. **Dados de teste no HMG**, que podem ser apagados:
   - o fornecedor `[TESTE IAG305] Fornecedor envio ok 124914` (`teste305.ok.124914@teste.local`), com cliente, usuário e convite;
   - as linhas 31667, 31669, 31671, 31689, 31690 e 31691 da Table 10;
   - todos ficam na RFQ de teste `RFQ-TESTE3077B64207F-01`.
3. **Produção:** precisa de um deploy próprio para:
   - Sourcing (8451);
   - RFQ Agent (8195), que deve incluir também o novo campo de anexo (R46), que está na mesma página;
   - Operações (8495);
   - o shell do Nexo.

   Só será feito depois da homologação no HMG e com autorização.

---

## 8. Detalhes técnicos

**Onde o log fica gravado:** Table 10 (RFQ_FUP).
- `Campo29="envio_rfq"`: `Campo31` em JSON, com `rodada`, `email`, `assunto`, `status` (enviado ou erro), `erro`, `origem` (convite ou reenvio), `reenvio_de`, `data` e `p` (parâmetros do reenvio, sem credenciais).
- `Campo29="erro_negociacao"`: `Campo31` em JSON, com `erro`, `motivo`, `assunto`, `mensagem` e `data`.
- Eventos da RC vêm da Table 21.

**Códigos de erro:**
- `email_invalido`
- `email_inexistente`
- `reenvio_bloqueado`
- `reenvio_invalido`
- `reenvio_indisponivel`
- `simulacao_ok` (teste sem efeito)

**Teste sem enviar e-mail:** com `simular=S`, o Provisionar roda as etapas 1 e 2 da conferência e para, sem gravar nem enviar nada.

**Blocos alterados no HMG:**
- 8536 Sourcing:
  - `PARSE_Provisionar_Fornecedor`;
  - novo `PARSE_Enviar_Convite_RFQ`, no lugar de `HTTP_Enviar_Convite_RFQ` e `HTTP_Enviar_Copia_Rastreio`;
  - `FALSE_Convite_OK`.
- 8531 RFQ Agent: `PARSE_Dossie` e `PARSE_Page_Html`.
- 8538 Operações: `PARSE_EnviarNegociacao`.
- 8533 shell: `PARSE_External_MiniApp`.

**Arquivos** (em `deskskills/_revisao/`):

| Tipo | Arquivos |
|---|---|
| Código | `r45_iag305_backend.py`, `r45_iag305_envios.js`, `r45_side_backend.py` |
| Cópias de cada versão publicada | `r45_iag305_backend_v1..v5.py`, `r45_iag305_envios_v1..v5.js` |
| Deploys | `r45_iag305_deploy.py`, `r45_iag305_deploy_v2..v5.py`, `r45_side_deploy.py` |
| Testes | `r45_iag305_teste_local.py`, `r45_iag305_teste_ui.py`, `r45_iag305_verif_hmg.py`, `r45_iag305_verif_ui_hmg.py`, `r45_iag305_verif_v4_hmg.py`, `r45_side_teste_ui.py` |
| Prints | `shots/r45_*.png` |
