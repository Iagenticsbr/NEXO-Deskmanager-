# Changelog

## [Unreleased]

### [R46] - NEXO Compras: Novo visual do campo de anexo do e-mail de negociação

- **Sistema:** NEXO Compras (RFQ Agent, Maestro 8531 no HMG, bloco `PARSE_Page_Html`). Fica na aba Propostas, em "Negociar por e-mail".
- **Motivo:** o campo "Anexo (opcional)" usava o botão padrão do navegador ("Escolher arquivo / Nenhum arquivo escolhido"), que não combinava com o visual do Nexo.
- **Alterações:**
  - O campo virou uma caixa no padrão do Nexo, com borda tracejada azul, cantos arredondados e o botão **"Anexar arquivo"** com ícone de clipe.
  - Depois que o arquivo é escolhido, aparecem o nome e o tamanho (ex.: "proposta-revisada.pdf · 2 KB"), o botão vira "Trocar arquivo" e surge um "×" para remover.
  - Arquivo acima de 3 MB deixa a caixa vermelha, com o aviso "acima de 3 MB, escolha outro". O envio continua bloqueando acima de 3 MB, como antes.
  - Para fornecedor sem proposta, o campo fica desabilitado e esmaecido, como antes.
  - O envio não mudou. O `<input type="file">` é o mesmo, com o mesmo id: só ficou escondido na tela e continua acessível pelo teclado. `lerAnexoNeg` e `EnviarNegociacao` não foram alterados, e os tipos de arquivo aceitos continuam os mesmos.
- **Validação / Teste:** `r46_anexo_teste_ui.py`, 14/14 no Chrome headless com a página que está no ar. O teste cobre o estado vazio, a escolha de arquivo, a leitura pelo envio, o arquivo acima de 3 MB, a remoção e o fornecedor sem proposta, sem erro de JavaScript e sem enviar e-mail. Prints: `shots/r46_anexo_vazio_1366.png`, `shots/r46_anexo_arquivo_1366.png`, `shots/r46_anexo_grande_1366.png`.
- **Publicado no HMG em 03/12/2026 às 15:06** com `r46_anexo_deploy.py hmg --apply`. O script exigiu que a página no ar fosse exatamente a IAG-305 v5, alterou só esse bloco e conferiu depois do PUT. Backup: `_revisao/backups/R46-ANEXO-iagenticshmg-8531-20261203T150654`. **Produção não foi alterada.**
- **Não alterados:** o Portal do Fornecedor (8537) também usa o botão padrão do navegador no anexo da proposta e não foi mudado.

### [IAG305] - NEXO Compras: Menu lateral recolhe e expande com o mouse

- **Sistema:** NEXO (shell, Maestro 8533 no HMG, bloco `PARSE_External_MiniApp`)
- **Alterações:**
  - No computador, o menu lateral fica recolhido (só os ícones, 72px). Com o mouse ou o foco do teclado dentro dele, ele expande para 268px **por cima** do conteúdo, sem empurrar a tela. Quando o mouse sai, ele recolhe. Há uma tolerância de 120ms para abrir e de 200ms para fechar, para o menu não abrir quando o mouse só passa por ele.
  - O botão de menu (☰) fixa o menu aberto, como era antes, e volta para o modo automático no próximo clique. A escolha fica guardada no navegador (`localStorage` `nx_menu`). A chave antiga `nx_col` deixou de ser usada, então todos começam no modo automático.
  - No celular (até 900px) nada mudou.
- **Validação / Teste:** `r45_side_teste_ui.py`, 30/30 no Chrome headless com o HTML real do HMG: recolhido, expandido com o mouse sem mover o conteúdo, recolhe ao sair, teclado, fixar e desfixar, clique em item, celular idêntico à versão anterior, nenhum erro de JavaScript. Prints: `shots/r45_side_recolhido_1366.png`, `shots/r45_side_mouse_dentro_1366.png`, `shots/r45_side_fixo_1366.png`.
- **Publicado no HMG em 03/12/2026 às 14:19** com `r45_side_deploy.py hmg --apply`. O script alterou só esse bloco, conferiu depois do PUT, e uma nova leitura confirmou a mudança no ar. Backup: `_revisao/backups/R45E-SIDE-iagenticshmg-8533-20261203T141912`. **Produção não foi alterada.**

### [IAG305] - NEXO Compras: Log de envio por fornecedor e reenvio de falhas

- **Sistema:** NEXO Compras
- **Dependência:** Após T-07
- **Alterações:**
  - Registrado log de envio por RFQ com fornecedor, data, assunto e status (`enviado` / `erro`).
  - Exibido o log na aba `Fornecedores` do NEXO Compras.
  - Habilitado reenvio restrito a registros com status `erro`.
  - Nova aba `Log de envio` no dossiê da RFQ, ao lado de `Rodada de Negociação`, com os envios separados por rodada de negociação.
  - (v2) Cada registro guarda a rodada; a aba mostra dia, horário e rodada de cada envio ("Enviado em 03/12/2026 às 12:07") e tem filtro por rodada. E-mails sem "@" também passam a ser registrados como erro.
  - (v4) A aba passa a se chamar `Auditoria` e registra tudo o que acontece na RC/RFQ (envios, erros de envio, erros ao escrever o e-mail de negociação, convites, respostas, eventos da RC e da OC), com filtros por rodada, tipo, status e busca. E-mail com domínio inexistente passa a ser registrado como erro (`email_inexistente`).
  - (v5) Saiu a coluna `Ação` da Auditoria. O Reenviar fica só na aba `Fornecedores`.
- **Validação / Teste:** Testado envio com endereço de e-mail inválido e verificado registro de erro e fluxo de reenvio. Os testes foram feitos no computador e repetidos ao vivo no HMG: 11/11 na v3 e 12/12 na v4, esta sem enviar nenhum e-mail.

#### Como o sistema confere o e-mail (estado atual, v5)
A conferência roda no servidor (`PARSE_Provisionar_Fornecedor`, Sourcing 8536) na hora do convite e do reenvio. Ela tem três etapas, e se uma falha as seguintes não rodam.
1. **Formato do endereço** (erro `email_invalido`). O e-mail é recusado se:
   - estiver vazio ou sem "@";
   - tiver mais de um "@";
   - a parte antes do "@" estiver vazia, tiver mais de 64 caracteres, começar ou terminar com ponto, ou tiver ".." seguidos;
   - tiver caracteres não aceitos em e-mail;
   - o domínio não tiver ponto ou não tiver terminação válida (".com", ".br" etc.);
   - o endereço passar de 254 caracteres.

   Exemplos recusados: `fornecedor.sem.arroba` e `vendas@empresa`.
2. **Domínio existe e recebe e-mail** (erro `email_inexistente`). O sistema consulta o DNS público do Google (`https://dns.google/resolve`) com o que vem depois do "@":
   - Primeiro procura o servidor de e-mail do domínio (registro MX). Se existir, o e-mail passa.
   - Se não houver MX, procura um endereço do domínio na internet (registros A/AAAA). Pela regra dos e-mails, um domínio assim ainda pode receber mensagens, então o e-mail passa.
   - Se o domínio não existir ou não tiver nenhum desses registros, o envio é barrado com a mensagem "o domínio do e-mail não existe ou não recebe e-mails".
   - Se a consulta ao DNS falhar (sem resposta ou fora do ar), o envio **não** é barrado, para uma falha de rede não travar um convite válido.

   Exemplo recusado: `vendas@empresa-que-nao-existe.com.br`.
3. **Envio de verdade** (`PARSE_Enviar_Convite_RFQ`, smtplib). Se o servidor de e-mail recusar o envio na hora, o sistema grava a recusa como erro, com o motivo que o servidor devolveu.

Em qualquer erro, nada é enviado e nenhum convite é criado. O erro vai para a Auditoria com dia, horário e rodada, e o Reenviar fica na aba Fornecedores.

**Limite:** uma caixa que não existe dentro de um domínio válido, como `nome-errado@gmail.com`, não é detectada. O envio sai e a devolução ("não entregue") chega depois na caixa do remetente. O sistema não lê essa caixa, e isso ficou fora do escopo.

**Teste sem enviar e-mail:** com `simular=S` no Provisionar, o sistema roda as etapas 1 e 2 e para, sem gravar nem enviar nada.

#### Situação em 03/12/2026 14:35
- **No ar no HMG:** IAG-305 v5 (Sourcing 8536, RFQ Agent 8531, Operações 8538) e o menu lateral (shell 8533). **Produção não foi alterada.**
- **Não feito (aguardando decisão):** gravar na Auditoria os erros dos outros 7 envios de e-mail. São eles lembrete, negociação, PDF da OC, resultado e pedido de ajuste de preço (8538), parecer técnico e RC destravada (8545).
- **Cortado a pedido do usuário:** checagem de "fornecedor sem o produto", porque a MIA já filtra pelo catálogo.
- **Dados de teste no HMG:** fornecedor `[TESTE IAG305] Fornecedor envio ok 124914` (com cliente, usuário e convite) e as linhas 31667, 31669, 31671, 31689, 31690 e 31691 da Table 10. Podem ser apagados se o dono quiser.
- **Produção:** precisa de um deploy próprio que inclua Sourcing, RFQ Agent, Operações (negociação) e o shell. Será feito só depois da homologação no HMG.

#### Detalhes — 2026-12-03
**Publicado no HMG (iagenticshmg) em 03/12/2026 às 12:19**, com o deploy `r45_iag305_deploy.py hmg --apply`. Os dois Maestros foram conferidos depois da publicação e uma nova conferência confirmou a IAG-305 no ar. **Produção (iagentics) não alterada.**
- Backups: `_revisao/backups/R45-IAG305-iagenticshmg-8536-20261203T121928` (Sourcing) e `_revisao/backups/R45-IAG305-iagenticshmg-8531-20261203T121933` (RFQ Agent).
- Saída do deploy: `_revisao/r45_deploy_hmg_out.txt`.
- **Atualização v2, publicada no HMG em 03/12/2026 às 12:34** com `r45_iag305_deploy_v2.py hmg --apply`. Antes de trocar, o script conferiu que os blocos no ar eram idênticos à v1. Backups: `_revisao/backups/R45B-IAG305-V2-iagenticshmg-8536-20261203T123358` e `...-8531-20261203T123402`. Saída: `_revisao/r45_deploy_v2_hmg_out.txt`.

#### Atualização v5 (2026-12-03 14:32), publicada no HMG
- A coluna `Ação` saiu da aba Auditoria, a pedido do usuário. A tabela ficou com Dia e horário | Rodada | Evento | Quem | Detalhe | Status. O botão Reenviar dos envios com erro continua na aba `Fornecedores`.
- Só mudou o `PARSE_Page_Html` do RFQ Agent (8531), com `r45_iag305_deploy_v5.py hmg --apply`. O script exigiu que o que estava no ar fosse exatamente a v4. Backup: `R45F-IAG305-V5-iagenticshmg-8531-20261203T143254`. Cópias da versão no ar: `r45_iag305_backend_v5.py` + `r45_iag305_envios_v5.js`.
- Testes: local 58/58, tela 57/57 no Chrome headless (inclui a checagem de que a Auditoria não tem mais Reenviar e de que a aba Fornecedores ainda tem). Nenhum e-mail enviado.

#### Atualização v4 (2026-12-03 14:06), publicada no HMG
- **Aba `Log de envio` renomeada para `Auditoria`**, com nova descrição. Uma tabela única com Dia e horário | Rodada | Evento | Quem | Detalhe | Status | Ação. Filtros: Rodada (Todas / R1..Rn / RC), Tipo (7 categorias), Status (Todos / OK / Com erro) e busca por texto. Entram os envios da RFQ (com e sem erro), os erros da negociação, convites, respostas, eventos da RC (Table 21) e da OC. O botão Reenviar continua só nos envios com erro da rodada vigente.
- **E-mail que não existe:** antes de enviar, o servidor consulta o DNS do domínio (MX, depois A/AAAA) por `https://dns.google/resolve`. Domínio sem resposta é gravado como `email_inexistente`, sem criar convite nem enviar. Se a consulta ao DNS falhar, o envio segue (não barra por falha de rede). Caixa inexistente em domínio válido (ex.: `x@gmail.com`) não é detectável sem ler as devoluções do e-mail remetente; ficou fora.
- **Erros ao escrever o e-mail de negociação vão para a Auditoria:** `PARSE_EnviarNegociacao` (Operações 8538) grava cada recusa em Table 10 com `Campo29="erro_negociacao"` (motivo, assunto, trecho da mensagem, data). Esses registros não entram na linha do tempo nem na contagem de trocas.
- **Sem checagem de produto:** a MIA já filtra os fornecedores pelo catálogo; na aba Fornecedores fica só o erro do e-mail.
- **`simular=S`** no Provisionar roda as checagens de e-mail e para, sem gravar nem enviar. Usado para testar ao vivo sem disparar e-mail.
- Deploy: `r45_iag305_deploy_v4.py hmg --apply` (reconstrói a v3 a partir do backup pré-IAG-305 e exige que o vivo seja idêntico antes de trocar). Backups: `R45D-IAG305-V4-iagenticshmg-8536-20261203T140611`, `...-8531-20261203T140615`, `...-8538-20261203T140619`. Saída: `_revisao/r45_deploy_v4_hmg_out.txt`. Cópias da versão no ar: `r45_iag305_backend_v4.py` + `r45_iag305_envios_v4.js`.
- Testes: local 58/58 (`r45_iag305_teste_local.py`), tela 61/61 no Chrome headless (`r45_iag305_teste_ui.py`), **ao vivo no HMG 12/12 sem enviar nenhum e-mail** (`r45_iag305_verif_v4_hmg.py`, `r45_verif_v4_hmg_out.txt`): simulação válida não grava nada; domínio inexistente gravado como erro (31689, Rodada 1); negociação citando preço e negociação sem mensagem gravadas na Auditoria (31690, 31691).

#### Correção v3 (2026-12-03 12:48), publicada no HMG
- **Bug encontrado na conferência ao vivo:** no Maestro, funções definidas dentro de um bloco Python não enxergam os outros nomes do bloco. O `PARSE_Provisionar_Fornecedor` da v1/v2 caía com `NameError: name '_re305' is not defined` em **todo convite com e-mail de sintaxe válida**. E-mail sem "@" e reenvios inválidos não passavam por esse trecho e funcionavam.
- **Período afetado no HMG:** de 12:19 (v1) a 12:48 (v3). Pelo log de execuções do 8536 (83 execuções às 12:24, 91 depois da correção), as únicas chamadas nesse período foram os testes desta tarefa. Nenhum convite de usuário foi perdido. Produção não foi afetada.
- **Correção:** toda dependência passa como argumento padrão das funções, e o nível do bloco usa só laços explícitos (`PARSE_Provisionar_Fornecedor` e `PARSE_Dossie`). O teste local agora executa os blocos como o Maestro, com globais e locais separados, e reproduz o erro antigo.
- Deploy: `r45_iag305_deploy_v3.py hmg --apply`. Ele conferiu que o que estava no ar era exatamente a v2 antes de trocar. Backups: `R45C-IAG305-V3-iagenticshmg-8536-20261203T124842` e `...-8531-20261203T124846`.

#### Conferência ao vivo no HMG dos 4 itens (03/12 12:49–12:52) — todos OK
- **Registro de fornecedor, data, assunto e status:** envio aceito gravado como `enviado` (log 31669, `[TESTE IAG305] Fornecedor envio ok 124914`, 2026-12-03 15:49:22, assunto "Solicitacao de Cotacao [RFQ-TESTE3077B64207F] ...", Rodada 1). Erros gravados como `erro` com o motivo. O evento "Convite enviado" entra na linha do tempo só depois do envio. (`r45_iag305_verif_hmg.py`, 11/11)
- **Log na aba Fornecedores:** página publicada aberta no Chrome headless com os dados reais. O convidado mostra o "Log de envio da RFQ" (Enviado, Rodada 1, "Enviado em 03/12/2026 às 15:49", assunto) e o e-mail inválido aparece em "Envios com falha" com o motivo; a aba Log de envio vem logo depois de Rodada de Negociação, com filtro por rodada; acentos corretos e nenhum erro de JavaScript. (`r45_iag305_verif_ui_hmg.py`, 15/15; prints `shots/r45_hmg_aba_fornecedores_1366.png` e `shots/r45_hmg_aba_log_1366.png`)
- **Reenvio só de erro:** reenviar o envio concluído (31669) foi recusado no servidor (`reenvio_bloqueado`), sem novo envio nem log. Reenviar o erro 31667 foi aceito e registrado como 31671 (`origem=reenvio`, `reenvio_de=31667`), e o botão passou para a tentativa mais recente.
- **E-mail inválido:** gravado como erro com `email_invalido`, sem convite criado.
- **Dados de teste criados no HMG** (RFQ de teste `RFQ-TESTE3077B64207F-01`): fornecedor `[TESTE IAG305] Fornecedor envio ok 124914` (`teste305.ok.124914@teste.local`), com cliente, usuário, convite e o e-mail enviado (volta como não entregue); linhas de log 31667, 31669 e 31671.

#### Atualização v2 (2026-12-03)
- O registro do log (`Campo31`) passa a guardar `rodada`. Registros antigos sem esse campo pegam a rodada do código da RFQ (`RFQ-R9-...` = Rodada 9; sem `R<n>-` = Rodada 1). O Dossiê devolve `rodada` em cada envio.
- Aba Log de envio: colunas Dia e horário | Rodada | Fornecedor | E-mail | Assunto | Status | Ação. O envio que deu certo mostra "Enviado em <dia> às <hora>" e o erro mostra o motivo. Novo filtro **Rodada** ("Todas as rodadas" ou uma rodada específica, com o número de envios de cada uma), combinado com o filtro Todos / Enviados / Com erro.
- Aba Fornecedores: cada tentativa mostra "Rodada N" e "Enviado em ... às ..." ou "Tentativa em ... às ...".
- **Todo e-mail com erro entra no log.** A caixa de convites e o "Novo fornecedor" (R33) barravam na própria tela o e-mail sem "@", e essas tentativas não chegavam ao servidor nem ao log. Agora só o e-mail em branco é barrado na tela; o servidor valida, grava o erro e o comprador corrige pelo Reenviar.
- Causa do relato "enviei o e-mail que deu erro mas nada": o log de execuções do 8536 não tinha nenhum convite novo depois da publicação, ou seja, a tela barrou o envio antes de chamar o servidor.
- Testes: local 38/38 e UI 57/57 (Chrome headless, inclui o filtro por rodada e o fluxo de e-mail sem "@").
- **Teste ao vivo no HMG** (`r45_iag305_teste_hmg.py`, 8/8, `r45_teste_hmg_out.txt`): convite com o e-mail `teste305.sem.arroba.123501` na RFQ de teste `RFQ-TESTE3077B64207F-01`. Resultado: recusado sem criar cliente, usuário ou convite e sem enviar e-mail; erro gravado no log (Table 10, chave 31667) com fornecedor, dia e horário (2026-12-03 15:35:05, hora do servidor), assunto, e-mail e Rodada 1; o Dossiê mostra o registro em "Envios com falha" e na rodada, com o Reenviar disponível; a linha do tempo não mostra o registro.

#### Added
- **Log de envio por RFQ** na Table 10 (`RFQ_FUP`), `Campo29="envio_rfq"`: `Campo26` RFQ, `Campo27` chave do convite (Table 6), `Campo28` fornecedor, `Campo30` data/hora, `Campo31` JSON com `email`, `assunto`, `status` (`enviado` ou `erro`), `erro`, `origem` (`convite`/`reenvio`) e `reenvio_de`.
- Novo bloco `PARSE_Enviar_Convite_RFQ` (Sourcing 8536 hmg / 8451 prod). Ele substitui os blocos SMTP nativos `HTTP_Enviar_Convite_RFQ` e `HTTP_Enviar_Copia_Rastreio`, envia por `smtplib` (mesmo padrão de `NotificarResultado`/`SolicitarAjustePreco` no 8538) e grava o resultado real do servidor de e-mail. A cópia de rastreio e o Reply-To continuam iguais; a cópia só sai se o convite saiu.
- **Reenvio** (`acao: "Convidar Fornecedor"` + `reenvio_de`): aceito só para linha com status `erro` e se o fornecedor ainda não tiver nenhum envio `enviado` na RFQ. A trava roda no servidor. O e-mail pode ser corrigido no reenvio, e o convite existente é reaproveitado (mesma chave e mesmo link do portal).
- Aba **Fornecedores** (RFQ Agent 8531 hmg / 8195 prod): cada convidado mostra o "Log de envio da RFQ" (status, data, assunto, e-mail e motivo do erro); resumo "N receberam a RFQ / N com erro no envio"; nova seção "Envios com falha" para quem nem chegou a ter convite (ex.: e-mail inválido). O botão **Reenviar** (com campo para corrigir o e-mail) aparece só na tentativa mais recente com erro; envios concluídos não têm botão.
- `PARSE_Dossie` (8531/8195) devolve `fornecedores[].envios`, `fornecedores[].envio_status`, `envios_pendentes` e `rodadas[].envios` (o log de cada rodada de negociação).
- Aba **Log de envio** no dossiê da RFQ, logo depois de "Rodada de Negociação". Mostra uma seção por rodada, da mais nova para a mais antiga, com a marcação Vigente/Anterior e o resumo de convidados, enviados e erros. Cada seção traz a tabela Data | Fornecedor | E-mail | Assunto | Status | Ação e o filtro Todos / Enviados / Com erro. Rodadas anteriores têm o link "Abrir esta rodada". O número no título da aba é a quantidade de erros que ainda podem ser reenviados na rodada vigente.
- O reenvio só aparece na rodada vigente. Erros de rodadas anteriores ficam como "Rodada encerrada: só consulta", na aba nova e na aba Fornecedores.

#### Changed
- `PARSE_Provisionar_Fornecedor`: e-mail com sintaxe inválida (ex.: `fornecedor@@dominio`) é recusado antes de gravar convite ou chamar o SMTP, e fica no log como erro. Antes só se exigia um `@`.
- O evento "Convite enviado para ..." da linha do tempo só é gravado depois que o servidor aceita a mensagem. Antes era gravado antes do SMTP, mesmo quando o envio falhava. No reenvio o texto é "Convite reenviado para ...".
- Caixa de convites: quem falhou no envio e já ficou no log sai da caixa e passa a ser tratado pelo Reenviar.
- As linhas `envio_rfq` ficam fora da linha do tempo e da contagem de "trocas" das rodadas.

#### Regras aplicadas
1. Toda tentativa de envio da RFQ gera uma linha de log, inclusive e-mail inválido e falha do SMTP.
2. "Enviado" só quando o servidor SMTP aceitou a mensagem. Qualquer outra situação (recusa, autenticação, servidor fora do ar, sem configuração) vira "erro" com o motivo.
3. Não geram linha: convite duplicado, reenvio recusado, descrição obrigatória, lista de e-mails e template reprovado (IAG-303). Nos três últimos o comprador corrige na caixa de convites.
4. Tentativas são agrupadas por fornecedor (convite, e-mail, nome ou cadeia de reenvio).
5. Reenvio só de erro e só se o fornecedor ainda não recebeu a RFQ, bloqueado no servidor e oculto na tela.

#### Arquivos impactados
- Maestro 8536 (hmg) / 8451 (prod): `PARSE_Provisionar_Fornecedor`, `FALSE_Convite_OK`, novo `PARSE_Enviar_Convite_RFQ`; removidos `HTTP_Enviar_Convite_RFQ` e `HTTP_Enviar_Copia_Rastreio`.
- Maestro 8531 (hmg) / 8195 (prod): `PARSE_Dossie`, `PARSE_Page_Html`.
- Scripts: `deskskills/_revisao/r45_iag305_backend.py` (patches e bloco novo), `r45_iag305_envios.js` (tela), `r45_iag305_deploy.py` (deploy com dry-run, backup e conferência pós-PUT), `r45_iag305_teste_local.py`, `r45_iag305_teste_ui.py`.
- Evidências: `r45_teste_local_out.txt`, `r45_teste_ui_out.txt`, `shots/r45_forn_log_1366.png`, `shots/r45_forn_log_390.png`, `shots/r45_forn_pos_reenvio_1366.png`.

#### Resultado do teste com e-mail inválido (local, 03/12/2026)
O teste roda o código real dos blocos (snapshot do HMG + IAG-303 + IAG-305) com a API do Desk simulada e um servidor SMTP real local.
- `fornecedor.alfa@@teste305`: convite recusado (`email_invalido`), linha de log com status **erro**, nenhum convite criado e nenhuma chamada ao SMTP.
- `inexistente@recusa.teste305.com.br` (sintaxe válida, recusado pelo servidor): status **erro** com o motivo `550 5.1.1 ... User unknown`; a cópia de rastreio não saiu.
- Reenvio do erro com o e-mail corrigido: status **enviado**, encadeado ao erro (`reenvio_de`). Um segundo reenvio do mesmo erro foi **bloqueado** (`reenvio_bloqueado`), assim como o reenvio de um envio já concluído.
- Reenvio do caso 550 com e-mail corrigido reaproveitou o convite (mesma chave e token) e atualizou o e-mail.
- Rodada 2 com e-mail inválido: o erro fica no log da Rodada 2, e o log da Rodada 1 continua separado (6 envios).
- Suíte local: 33/33. Teste de UI no Chrome headless: 39/39 nas abas Fornecedores, Log de envio e log por rodada, sem erro de JavaScript. Prints: `shots/r45_aba_log_*.png`.
- **Não executado ainda:** o mesmo cenário ao vivo no HMG.

#### Pendências
- Repetir o cenário do e-mail inválido na tela do HMG (a publicação foi feita em 03/12 12:19).
- Produção (`iagentics`) só depois da homologação.
- Lembretes (FUP) e negociação não entram neste log; continuam na linha do tempo.

### IAG-303 — E-mail individual a fornecedores sem dados de concorrentes (NEXO Compras) — 2026-12-02
Publicado no **HMG (iagenticshmg)**. Produção (iagentics) ainda não alterada.

#### Added
- `ValidarTemplateEmail` (Maestro 8538 hmg / 8495 prod) com regras de segurança IAG-303: destinatário único, lista fechada de variáveis (`{fornecedor} {item} {qtd} {rfq} {prazo} {link}`), bloqueio de preço (valores monetários, "preço + número", "menor preço", "preço-alvo"), bloqueio de menção a concorrentes e de nome/e-mail/domínio de outro fornecedor da mesma RFQ. Novos campos de saída: `bloqueado`, `motivos_json`, `regras`.
- Chamada da validação da MIA antes do disparo em: convite (`PARSE_Provisionar_Fornecedor`, 8536/8451), negociação (`PARSE_EnviarNegociacao`), lembrete manual e automático (`PARSE_FUP`). Reprovado ou validação indisponível bloqueia o envio.
- Trava `email_multiplo` no convite: só aceita um único e-mail por fornecedor.
- `SalvarTemplate` (8538) recusa template com preço ou dados de concorrentes ("Template bloqueado (IAG-303): ..."). Backup `R44-IAG303-iagenticshmg-8538-20261202T141852`. Teste: 3/3 (`r44_teste_salvar_out.txt`).

#### Changed
- Mensagem exibida ao comprador quando a negociação, o lembrete ou o template é bloqueado: "A mensagem escrita não atende ao padrão desejado. Reescreva sua mensagem." A mensagem é seguida de "Como ajustar:" com as regras resumidas que o texto quebrou: "Não cite preços ou valores.", "Não cite concorrentes.", "Não cite outros fornecedores.", "Use só {fornecedor}, {item}, {qtd}, {rfq}, {prazo} e {link}." e "Um fornecedor por vez." O motivo técnico fica no campo `motivo_iag303` (log). Backups `R44-IAG303-MSG-iagenticshmg-8538-20261202T142711` (v2), `...T143137` (v3) e `...T143537` (v4).
- `GerarTemplateEmail` (MIA) instruída a não gerar preços nem dados de concorrentes.
- `NotificarResultado`: a checagem de preço do e-mail de "não selecionado" roda antes do envio (antes rodava depois).

#### Fixed
- O convite reprovado não cria mais Cliente, Solicitante nem registro de convite: a validação roda antes de qualquer gravação.

#### Arquivos impactados
- Maestro 8538 (hmg): `PARSE_ValidarTemplateEmail`, `PARSE_EnviarNegociacao`, `PARSE_FUP`, `PARSE_NotificarResultado`, `PARSE_GerarTemplateEmail`.
- Maestro 8536 (hmg): `PARSE_Provisionar_Fornecedor`.
- Scripts: `deskskills/_revisao/r44_iag303_backend.py`, `r44_iag303_deploy.py`, `r44_iag303_teste_local.py`, `r44_iag303_teste_hmg.py`.
- Backups: `deskskills/_revisao/backups/R44-IAG303-iagenticshmg-8538-20261202T124822` e `R44-IAG303-iagenticshmg-8536-20261202T124826`.

#### Evidência do teste de bloqueio
- Template salvo com o texto "O menor preço recebido até agora foi R$ 1.250,00" e usado em "Convidar Fornecedor" no hmg. Resposta: `{"ok":"N","erro":"template_reprovado: cita preco (valor monetario) ...; cita preco (comparativo de preco): menor preco"}`. No log de 02/12/26 13:02:12, o fluxo passou por `FALSE_Convite_OK` sem executar `HTTP_Enviar_Convite_RFQ`, e nenhum usuário foi criado.
- Suíte no hmg: 10 PASS / 0 FAIL (`deskskills/_revisao/r44_teste_hmg_out.txt`). Suíte local: 18/18 (`r44_teste_local_out.txt`).
- Relatório consolidado (atual): `deskskills/docs/nexo/relatorios/IAG-303_Relatorio_Final_v2.md`. A v1 está em `IAG-303_Relatorio_Envio_Individual_Fornecedores.md`.

## Histórico anterior

Registros de mudanças anteriores que estavam só em `Nexo Skills Desk/deskskills/maestro-desk-manager/memory.md` e em `Nexo Skills Desk/deskskills/_revisao/live/CHANGELOG.txt`, passados para o formato deste arquivo em 03/12/2026. A ordem e as datas são as do registro original, sem correção. Algumas datas parecem digitadas errado (por exemplo 2025-01-20 e 2026-12-20). O conteúdo foi resumido do texto original, sem acrescentar informação. Os detalhes completos continuam no memory.md.

### [IAG-301] - NEXO v2: Correção dos botões de Mapa na RFQ — 2025-01-20
- **Sistema:** NEXO v2 (tela RFQ, aba "Propostas & Mapa").
- **Ambiente:** Só local (desenvolvimento em `http://localhost:5178`). As URLs dos Maestros para produção ainda não foram configuradas.
- **Alterações:**
  - Causa tratada: as funções `A.vmpc()` e `A.vmpm()` abriam URLs com os placeholders não substituídos `__URL_MAPA_COMPARATIVO__` e `__URL_MAPA_MATRIZ__`, o que gerava erro 404 ou página em branco.
  - Em `nexo-v2/src/pages/rfq.html` (linhas 460-461 expandidas para 460-477, +16 linhas) foi adicionado um fallback: se a URL ainda é placeholder (`url.indexOf('__URL_')===0`), abre a página local `/src/pages/mapa-*.html?cotacao_id=X`; caso contrário, usa a URL configurada do Maestro.
  - O identificador da cotação passou a usar `DOS.rfq.cotacao_id||DOS.rfq.rfq`, aceitando os dois campos.
  - Foi documentada a condição de exibição: os botões "Mapa Comparativo" e "Mapa Matriz" só aparecem com 2 ou mais propostas (`n>=2`). Com 0 ou 1 proposta eles não aparecem, e isso é o comportamento esperado.
  - A mudança é retrocompatível com o código existente.
- **Validação / Teste:** Corrigido e testado localmente. Roteiro de 7 passos registrado: subir `python -m http.server 5178` na pasta nexo-v2, abrir o dossiê da RFQ, ir à aba "Propostas & Mapa", conferir os botões com 2+ propostas e verificar o parâmetro `?cotacao_id=` na URL aberta.
- **Backups / Referências:** Documento `CORRECAO_BOTOES_MAPA_IAG_301.md` (problema, diff, checklist de validação e troubleshooting).
- **Pendências:** Validar manualmente com 2 ou mais propostas reais; criar os Maestros 8800/8801 (Mapa Comparativo/Matriz); substituir os placeholders pelas URLs reais antes do `build.py`; testar em homologação.

### [IAG-301] - NEXO v2 / NEXO Compras: Relatório de conformidade (pós T-01) — 2025-01-20
- **Sistema:** NEXO v2 e NEXO Compras (implementação IAG 301, backend e frontend).
- **Ambiente:** Nenhuma alteração em sistema. Foi entregue apenas um relatório técnico local.
- **Alterações:**
  - Criado o relatório `deskskills/RELATORIO_CONFORMIDADE_IAG_301.md` (28k palavras, 82 páginas), com checklist dos 5 requisitos, verificação do código backend e frontend, análise matemática do saving e métricas de qualidade.
  - Veredicto: CONFORME AO ESCOPO, com ressalvas, nota geral 8,2/10 (BOM) e nível de confiança de 90%.
  - Requisitos implementados: filtro por rodada no MapaComparativo e no MapaMatriz, evolução de preço R1/R2/R3, cálculo de saving R1 vs Final (endpoint `/api/admin/torre-controle`) e saving na Torre de Controle (`torre.html`).
  - Requisito pendente: validação manual em RFQ real com 2 rodadas.
  - Pontos de atenção registrados: validação manual pendente (bloqueador de produção, checklist de 10 passos), integração com Maestros pendente, testes automatizados ausentes (cobertura 0%) e performance com grande volume não testada.
  - Riscos residuais e recomendações de curto, médio e longo prazo foram listados.
- **Validação / Teste:** 4 de 5 requisitos validados (80%); métricas de qualidade em 93% (27/29); aderência aos padrões NEXO v2 em 100%; WCAG 2.1 AA em 90%.
- **Pendências:** Executar a validação manual em RFQ com 2 rodadas; integrar com os Maestros Python (criar Maestros para os Mapas, atualizar 8704/8195, configurar URLs); testar em homologação com dados reais; configurar o ADMIN_TOKEN de produção; aprovar para produção após a validação.

### [IAG-301] - NEXO v2: Frontend do Mapa Comparativo e Saving — 2025-01-20
- **Sistema:** NEXO v2 (páginas HTML/CSS/JS vanilla para servir por Maestros).
- **Ambiente:** Só local (`nexo-v2/src/pages/`). Deploy nos Maestros pendente. Maestro citado: 8704 (caso `Saving`).
- **Alterações:**
  - Criada `src/pages/mapa-comparativo.html` (8085 bytes): evolução de preços por item e fornecedor, filtro por rodada (R1, R2, R3, Todas) e por fornecedor, destaque do menor preço e variação com setas e percentual.
  - Criada `src/pages/mapa-matriz.html` (8429 bytes): grid fornecedores × itens com cores por posição, filtro por rodada, troféu no melhor preço de cada item e legenda.
  - `src/pages/torre.html` (+180 linhas): nova seção "Indicadores de Economia" com 4 cards (Melhor Preço R1, Melhor Preço Final, Saving Total R$, Saving %) e tabela por item, chamando `{acao:'Saving'}` no Maestro 8704.
  - `src/pages/rfq.html` (+35 linhas): botões "Mapa Comparativo" e "Mapa Matriz" na aba "Propostas & Mapa", exibidos só com `n>=2`, e funções `A.vmpc()`/`A.vmpm()` com os placeholders `__URL_MAPA_COMPARATIVO__` e `__URL_MAPA_MATRIZ__`.
  - `build.py` passou a incluir as novas páginas via `glob.glob(src/pages/*.html)` e a suportar os novos placeholders de URL.
  - Criado o mock `src/dev/mock-mapa.js` (3850 bytes), que simula `{acao:'MapaComparativo'}` e `{acao:'Saving'}` via `window.NX_MOCK`.
  - `README.md` atualizado com a IAG 301, a tabela de páginas e as pendências de backend.
- **Backups / Referências:** Documento `INTEGRACAO_IAG_301.md` (arquitetura, estruturas de dados, exemplos de backend Python, checklist de deploy com 20 itens e troubleshooting).
- **Pendências:** Criar os Maestros de Mapa Comparativo e Mapa Matriz (casos `MapaComparativo` e `Saving`); implementar o caso `Saving` no Maestro 8704; substituir os placeholders pelas URLs reais; testar em homologação; ajustar se a RFQ passar de 190KB; validar com leitores de tela (NVDA/JAWS); gravar vídeo tutorial para operadores.

### [IAG-301] - NEXO Compras: Frontend admin de Mapa Comparativo e Torre de Controle (pós T-01) — 2025-01-20
- **Sistema:** NEXO Compras (`nexo-compras-frontend`, React).
- **Ambiente:** Código local em `nexo-compras-frontend`. O texto não cita aplicação em ambiente Desk.
- **Alterações:**
  - Criado `src/pages/admin/MapaComparativo.tsx` (530 linhas): histórico de preços por item e fornecedor, filtro por rodada (R1, R2, R3, Todas), destaque do menor preço e indicadores de variação.
  - Criado `src/pages/admin/MapaMatriz.tsx` (480 linhas): matriz fornecedores x itens com cards em gradiente, prazo de entrega e destaque do melhor fornecedor.
  - Criado `src/pages/admin/TorreControle.tsx` (450 linhas): 4 cards de saving (Melhor Preço R1, Melhor Preço Final, Saving Total R$, Saving Percentual %), tabela por item e resumo executivo.
  - Criados os hooks `src/hooks/useMapaComparativo.ts` (90 linhas, endpoint `/api/admin/rodadas/:cotacao_id/mapa-comparativo`) e `src/hooks/useTorreControle.ts` (100 linhas, endpoint `/api/admin/torre-controle/:cotacao_id`).
  - Criado `src/utils/formatters.ts` (140 linhas) com `formatarPreco()`, `calcularVariacao()`, `calcularCorGradiente()`, `formatarPercentual()`, `formatarData()` e `truncarTexto()`.
  - `src/App.tsx` recebeu as rotas `/admin/mapa-comparativo/:cotacaoId`, `/admin/mapa-matriz/:cotacaoId` e `/admin/torre-controle/:cotacaoId`.
  - `.env.example` recebeu `REACT_APP_ADMIN_TOKEN`; as chamadas usam o header `X-Admin-Token` e tratam os erros HTTP 401, 403 e 404.
- **Pendências:** Testes unitários (Jest + RTL); testes E2E (Cypress); gráfico de evolução (Chart.js ou Recharts); exportação Excel/PDF; filtros adicionais; paginação acima de 100 itens; cache de requisições (React Query); animações de transição (Framer Motion).

### [IAG-301] - NEXO Compras: Histórico de preços e saving na API (pós T-01) — 2025-01-20
- **Sistema:** NEXO Compras (`nexo-compras-api`, Flask com Cosmos DB).
- **Ambiente:** Código local em `deskskills/nexo-compras-api`. O texto não cita deploy.
- **Alterações:**
  - Novo endpoint `GET /api/admin/rodadas/:cotacao_id/mapa-comparativo`: histórico de preços por item, fornecedor e rodada, com rodadas vazias preenchidas com null.
  - Novo endpoint `GET /api/admin/torre-controle/:cotacao_id`: melhor preço R1, melhor preço da rodada final, saving absoluto (R$) e percentual (%), e detalhamento por item.
  - Cálculo de saving: `saving_absoluto = preco_r1 - preco_final` e `saving_percentual = (saving_absoluto / preco_r1) * 100`, agregado e por item.
  - Novo decorator `@validar_admin` com header `X-Admin-Token` (variável `ADMIN_TOKEN` no .env), retornando HTTP 401 ou 403.
  - Funções auxiliares: `obter_propostas_por_cotacao()`, `agrupar_por_rodada()`, `calcular_melhor_preco_rodada()`, `calcular_saving()` e `obter_nome_fornecedor()` (placeholder).
  - Logs com `app.logger.info()` e `app.logger.error()`.
  - Arquivos alterados: `app.py` (240+ linhas adicionadas), `.env.example` (`ADMIN_TOKEN`), `README.md` da API e `deskskills/maestro-desk-manager/memory.md`.
- **Pendências:** Testes automatizados dos endpoints; integração com o dashboard Torre de Controle (React); exportação Excel/PDF do mapa comparativo; trocar o ADMIN_TOKEN por autenticação JWT completa; container de fornecedores no Cosmos DB com nomes reais.

### [Sem ID] - NEXO Compras (RFQ Agent): Mapa comparativo automático e com todas as rodadas — 2025-01-15
- **Sistema:** NEXO Compras, RFQ Agent (página `served_8195.html`, Maestro 8195).
- **Ambiente:** Arquivo preparado para deploy em `https://iagenticshmg.desk.ms`, com status "PRONTO PARA DEPLOY". O registro não confirma a publicação.
- **Alterações:**
  - `renderProp()`: removido o botão "Gerar mapa comparativo (IA)".
  - `renderMapaTab()`: mantida a chamada de `gerarMapaAutomatico()`, e o mapa passa a ser gerado ao abrir a aba, sem botão.
  - `gerarMapaAutomatico()`: passa a comparar todas as rodadas (R1, R2, R3, R4...).
  - Funções novas: `detectarTodasRodadas()` (rodadas pelo código da RFQ e pela linha do tempo), `gerarTabelaMultiRodadas()` (tabela Fornecedor | R1 | R2 | R3 | R4 | Evolução), `isMelhorDaRodada()` e `extrairRodadaEvento()`.
  - Destaque dourado no melhor preço geral, destaque verde no melhor preço de cada rodada e coluna de evolução com setas e porcentagens. A tabela detalhada da rodada atual foi mantida.
- **Validação / Teste:** Roteiro pós-deploy registrado: abrir RFQ com várias rodadas, clicar na aba "Mapa", conferir o mapa automático, os destaques dourado e verde e a coluna "Evolução".
- **Backups / Referências:** `deskskills/_revisao/live/CHANGELOG.txt`.

### [Sem ID] - Portal do Fornecedor: Interface completa versão 2.0 com tabela de itens e anexos — 2026-01-20
- **Sistema:** Portal do Fornecedor (NEXO Compras).
- **Ambiente:** Código local em `nexo-compras-frontend` e `nexo-compras-api`; deploy em homologação pendente. Configuração Azure prevista: variável `BLOB_CONNECTION_STRING` e container `anexos-propostas`.
- **Alterações:**
  - Criada a tela `nexo-compras-frontend/src/pages/PortalFornecedorCompleto.tsx` (600+ linhas): cabeçalho "Aguardando sua proposta" com data limite e chip de status da rodada, condição de pagamento, anexo opcional, observações, botão "Enviar proposta" e rodapé.
  - Tabela de itens com 7 colunas (Nome, Qtd, Necessario ate, Preco Unitario, Moeda BRL/USD/EUR, Prazo Entrega, NCM): o fornecedor informa preço, moeda e prazo por item, e não mais um preço global.
  - Upload de anexo (PDF/PNG/JPG/JPEG/XLS/XLSX/CSV, até 3MB) via FormData, gravado no Azure Blob Storage no caminho `{fornecedor_id}/{cotacao_id}/{uuid}.{ext}`.
  - Validações: condição de pagamento obrigatória, preço unitário e prazo maiores que zero em todos os itens, tipo e tamanho do anexo, e bloqueio do envio com a rodada encerrada.
  - Pré-preenchimento de cada item com a proposta anterior e card "Proposta Anterior (Rodada #N-1)".
  - Criado o backend `nexo-compras-api/app_completo.py` (500+ linhas): o GET `/api/fornecedor/proposta/:token` retorna `itens` e `responder_ate`, o POST aceita o campo `anexo`, e há o novo `POST /api/admin/gerar-token` para testes.
  - Dependências adicionadas em `requirements.txt`: `azure-storage-blob==12.19.0`, `Werkzeug==2.3.0` e `python-dotenv==1.0.0`; criado `.env.example`.
- **Backups / Referências:** Documentação na raiz de `deskskills/`: `START_HERE.md`, `COMO_USAR.md`, `RESUMO_EXECUTIVO.md`, `CHECKLIST_VALIDACAO.md` (100 pontos de teste), `MAPA_DO_CODIGO.md`, `GUIA_INTEGRACAO_CENTRAL_COMPRAS.md`, `IMPLEMENTACAO_COMPLETA_NEXO_COMPRAS.md` e `README.md`.
- **Pendências:** Testes automatizados (Jest + RTL); testes E2E (Cypress); pipeline de CI/CD; deploy em homologação; integração com o sistema NEXO principal (rota e tela admin "Gerenciar Rodadas"); configuração SMTP para envio automático dos tokens por e-mail.

### [Sem ID] - Portal do Fornecedor: Validação completa com testes aprovados — 2026-12-20
- **Sistema:** Portal do Fornecedor (NEXO Compras).
- **Ambiente:** Validação local em `nexo-compras-frontend/`. Deploy em homologação pendente.
- **Alterações:**
  - Criada a suíte `tests/validacao_completa.test.ts` (Jest + RTL, 460 linhas, 10 testes unitários).
  - Criado o script `tests/validacao_manual.sh` para validação manual no navegador (6 cenários interativos).
  - Criado o relatório `VALIDACAO.md` com procedimentos, evidências e estatísticas.
  - Cenários cobertos: 1.1 sem histórico (R1), 1.2 com histórico (R1 para R2, campos pré-preenchidos e editáveis), 2.1 rodada encerrada (todos os campos e o botão desabilitados, POST não enviado), 2.2 isolamento entre fornecedores (`forn-123`/`cot-456` e `forn-789`/`cot-999`) e 2.3 tentativa de envio durante o encerramento.
  - No cenário 2.3, o backend retorna HTTP 403 "Rodada encerrada" e o frontend recarrega os dados e desabilita os campos.
- **Validação / Teste:** 5/5 cenários passaram e 55/55 validações foram aprovadas (100%, 0 falhas). Token inválido retorna HTTP 401 "Token invalido ou expirado". O texto registra o sistema como aprovado para produção.
- **Pendências:** Testes E2E (Cypress); pipeline de CI/CD; deploy em ambiente de homologação.

### [Sem ID] - Portal do Fornecedor: Frontend React/TypeScript (novo módulo) — 2026-12-20
- **Sistema:** Portal do Fornecedor (NEXO Compras, `nexo-compras-frontend`).
- **Ambiente:** Código local. O texto não cita aplicação em ambiente Desk.
- **Alterações:**
  - Criado o componente `src/pages/PortalFornecedor.tsx` (460 linhas), que busca os dados em `GET /api/fornecedor/proposta/:token` com o token da URL e exibe o número da rodada atual.
  - Pré-preenchimento de preço, prazo e condição com a `propostaAnterior`, quando existe, com edição e envio de nova proposta.
  - Com `statusRodada === 'encerrada'`, todos os campos e o botão de envio ficam desabilitados, com chip vermelho "Rodada Encerrada" e alerta de erro.
  - Tratamento dos erros HTTP 401, 403 (recarrega os dados), 404, 500 e erro de rede.
  - Validações de campos obrigatórios, preço maior que zero e preço unitário de todos os itens.
  - Criados `src/App.tsx` (roteamento e tema MUI), `package.json`, `tsconfig.json`, `public/index.html`, `.env.example` (`REACT_APP_API_URL`) e `README.md`.
  - Tecnologias: React 18.2, TypeScript 5.3, Material-UI 5.14 e React Router 6.20; layout responsivo.
- **Pendências:** Testes unitários (Jest + React Testing Library); testes E2E (Cypress); validação em tempo real; upload de anexos; histórico de propostas; notificações WebSocket; PWA offline; i18n.

### [Sem ID] - NEXO Compras: API backend com endpoint de fornecedores (novo módulo Python/Flask) — 2026-12-20
- **Sistema:** NEXO Compras (`nexo-compras-api`, Flask com Azure Cosmos DB), base do Portal do Fornecedor.
- **Ambiente:** Código local. Deploy em produção pendente.
- **Alterações:**
  - Novo endpoint `GET /api/fornecedor/proposta/:token`: valida o token JWT e retorna `{ rodadaAtual, statusRodada, propostaAnterior: { preco, prazo, condicao } }` filtrado pelo fornecedor autenticado.
  - Novo endpoint `POST /api/fornecedor/proposta/:token`: recebe a proposta e valida o JSON (preco, prazo, condicao, itens, observacoes).
  - Bloqueio de rodada encerrada: o GET retorna `pode_enviar: false` e o POST retorna HTTP 403 com `codigo: "RODADA_ENCERRADA"`.
  - Segurança: JWT no token da URL (payload `fornecedor_id` + `email`), queries filtradas por fornecedor e CORS habilitado.
  - Estrutura no Cosmos DB com os containers `rodadas` e `propostas`.
  - Health check em `GET /health`.
  - Arquivos criados: `app.py` (242 linhas), `requirements.txt` (Flask 3.0, azure-cosmos 4.5.1, PyJWT 2.8), `.env.example` e `README.md` (com testes curl).
- **Pendências:** Testes unitários; rate limiting; validação de schema (Marshmallow/Pydantic); métricas; CI/CD; OpenAPI/Swagger; deploy em produção; integrar com a autenticação existente do Nexo (hoje JWT mock).

### [Sem ID] - deskskills: Organização da pasta — 2026-11-25
- **Sistema:** Pasta de trabalho `deskskills` (documentos e scripts).
- **Ambiente:** Só arquivos locais; nada no Desk.
- **Alterações:**
  - Documentos soltos da raiz movidos para `docs/`: `docs/nexo/produto`, `docs/nexo/sustentacao`, `docs/nexo/relatorios`, `docs/ambientes` e `docs/outros-projetos/cmdb`.
  - Arquivados em `_arquivo/`, sem apagar nada: `_claude_scratch`, `nexo-desk-proxima-fase`, `Skills/maestro-skill.md` e `tools/build-sistema-docs.mjs`.
  - Não foram movidos, porque scripts usam caminho fixo: `_revisao`, `maestro-desk-manager`, `nexo-regressao`, `nexo-carga`, `backups_desk` e `backup_ambiente.py`; também ficaram os projetos com memória própria (`deskmail`, `deskskills notas fiscais`, `nexo-v2`).
  - Scripts do agente OpenBot trazidos para `_revisao/r41_cvhhmg`, `r42_hmg_vinicius` e `r43_doc_tecnica`, com caminhos ajustados.
- **Validação / Teste:** Os 26 arquivos .py compilam.
- **Backups / Referências:** Backup desta memória antes da edição: `memory.md.bak-20261125`.

### [Sem ID] - NEXO Compras (implantação cvhhmg): Documentos reunidos em docs/ — 2026-11-25
- **Sistema:** NEXO Compras, documentação da implantação no cvhhmg.
- **Ambiente:** Só arquivos locais; nada no Desk.
- **Alterações:**
  - Criada a pasta `docs/nexo/implantacoes/cvhhmg/` com README (resumo e pendências), `SOLICITANTES_planilha_recebida_2026-11-23.xlsx`, `solicitantes_cvhhmg_conferencia.csv`, `prints/` (conferência e 3 formulários) e `e2e_cvhhmg_log_final.txt`.
  - Incluído `Email_TI_clonagem_de_ambientes.md`, rascunho do e-mail de 23/11 revisado com os achados de 24/11, ainda não enviado.
  - README da raiz atualizado (técnica e implantações).
  - Removida a cópia temporária dos PDFs em OpenBot\Shared.
- **Backups / Referências:** Os originais continuam em `_revisao/r41_cvhhmg/`.

### [R43] - Nexo Compras: Documentação técnica por módulo (PDF) — 2026-11-25
- **Sistema:** Nexo Compras (documentação técnica dos 15 Maestros).
- **Ambiente:** Só leitura no Desk (extração do iagentics); entrega local.
- **Alterações:**
  - Entregues os PDFs `docs/nexo/tecnica/Nexo_Tecnico_00..09_*.pdf`: 00 Sumário e mapa, 01 Casca e Abertura de RC (8238/8286/8657/8653), 02 Alçada e Configurações (8162/8276), 03 Central de Compradores (8784), 04 Central de Cotações (8195), 05 Fornecedores e Portal (8451/8474), 06 Operações de Cotação/negociação/OC (8495/8557), 07 Spend e Torre (8197/8704), 08 Master Data, integrações, crons e embeds (8684) e 09 Dicionário de Tabelas (28 Tables).
  - Gerador reproduzível em `_revisao/r43_doc_tecnica/`: `extrair.py` (iagentics, só leitura, gera inventario.json), `src/<Maestro>/<Bloco>.txt`, `analisar.py`, `conteudo.py` e `build.py` (HTML para PDF via Playwright).
  - Achado: o 8557 "Negociacao Automatica (IA)" está vazio (só BEGIN_init); a negociação automática real está no 8495 (SalvarRegrasNegociacao/AvancarRodadaNegociacao/PararAutoNegociacao, T12).
  - Achado: as Tables 3, 19, 29, 31, 38, 40 e 42 não são usadas pelos 15 Maestros (legado); perfis e compradores vigentes ficam na T21 (`PERFIL:`/`COMP:`), não na T42/T28.
  - Achado: o 8238 `submit_rc` sobe anexos na T1, e no cvhhmg a T10 (RC) foi criada sem anexo, então os anexos de RC devem falhar lá.
  - Achado: o 8238 cria solicitante automático; status da RC: Pendente abertura de chamado, Aberto, Aguardando Aprovador Indicado ou Erro ao abrir chamado.
- **Backups / Referências:** `src/<Maestro>/<Bloco>.txt` é cópia do código publicado em 25/11 e contém tokens de webhook, portanto não deve ser compartilhado. Para atualizar: `extrair.py`, salvar src, `analisar.py`, `build.py`.
- **Pendências:** Confirmar se os anexos de RC falham no cvhhmg.

### [R42] - Desk Manager / Nexo Compras: Operador Vinicius Ferreira no iagenticshmg e perfil master no Nexo — 2026-11-25
- **Sistema:** Desk Manager (cadastro de operador) e Nexo Compras (Central de Compradores).
- **Ambiente:** iagenticshmg (HMG). Operador chave 9; Maestro 8545 (Central de Compradores); evento chave 28125.
- **Alterações:**
  - Criado o operador chave 9, login `vinicius.ferreira`, e-mail vinicius.ferreira@iagentics.com.br, perfil 4 Administrador (igual ao Ronaldo), com Admin S, Acesso S, BoasVindas e MudarSenha ligados e Microsoft desligado.
  - A senha aleatória não foi guardada; o primeiro acesso é pelo e-mail de boas-vindas ou por "Esqueci a senha".
  - O grupo principal ficou 000001 "Suporte - Nivel 1", porque a API ignorou o pedido do grupo 000034.
  - No Nexo hmg, via `SalvarPerfil` no 8545 com contexto do master, ele recebeu os perfis master, comprador, gestor e superaprovador.
  - HomePerfil dele com os papéis solicitante, aprovador, comprador e gestor. Os embeds do hmg (Nexo 000005, Catalogo 000002, Torre 000001) não têm restrição de perfil.
  - Achado: a lista de perfis do hmg tem dezenas de perfis de teste `e2e...@teste.local` desativados.
- **Backups / Referências:** Script `_revisao/r42_hmg_vinicius/criar_vinicius.py` (idempotente: se o operador existe, só atualiza o perfil Nexo).
- **Pendências:** Apagar os perfis de teste `e2e...@teste.local` só com OK.

### [Sem ID] - Nexo Compras: Documentos entregues — 2026-11-24
- **Sistema:** Nexo Compras (documentação de produto e sustentação).
- **Ambiente:** Sem alteração no Desk; só documentos locais.
- **Alterações:**
  - Entregue `docs/nexo/produto/Nexo_Plano_de_Melhorias.md`: análise de produto com jornada, benchmark, fases e indicadores. O e-mail continua por SMTP, porque Ronaldo descartou o OAuth ("vincular e-mail"); risco registrado: a Microsoft encerrando o SMTP básico no M365.
  - Entregue `docs/nexo/produto/01_Nexo_Documentacao_e_Parecer_Tecnico.md`: documento de entrada, inventário (chaves iagentics x cvhhmg) e parecer, com o risco principal de código sem git.
  - Entregue `docs/nexo/sustentacao/02_Nexo_Plano_de_Sustentacao_N1_N2_N3.md`: níveis N0 a N3, SLA P1-P4, runbooks, checklist de implantação, RACI e fases sombra/assistida/autônoma.
  - Entregue `docs/nexo/produto/03_Nexo_O_que_e_e_Modulos.md`: documento funcional com 12 módulos e status OK, ressalva ou não ligado.
  - E-mail ao TI da CVH sobre clonagem de ambientes redigido no chat (23/11), não enviado.

### [R41] - Nexo Compras (migração): E2E no cvhhmg 19/19 e 3 defeitos corrigidos no destino — 2026-11-24
- **Sistema:** Nexo Compras no cvhhmg (destino da migração) e Migrador (8923).
- **Ambiente:** cvhhmg. Operador da API 191 (Ronaldo, login rbueldo), perfil 18; Maestros 98277 e 98273; Tables 000010-000037; evento 523 na T26.
- **Alterações:**
  - E2E `_revisao/r41_cvhhmg/e2e_cvhhmg.py` reaproveita `nexo-regressao/e2e_fluxo.py` sem alterá-lo; `e2e_cvhhmg_ctx.py` traduz TablesMaestroN pelo `migracao_cvhhmg_log.json`, usa os webhooks do destino e injeta `descricao` no convite para fornecedor novo.
  - Defeito 1 (permissões): o migrador copiou TPerms pelo número do perfil, e toda escrita dava "1.4 Este metodo nao pode ser acessado diretamente". Correção com `fix_perms.py --todas`: perfil 18 incluído nas 28 Tables 000010-000037.
  - Defeito 2 (referências de Table não traduzidas): no 98277, `_put(H, 11` virou 20; no 98273, `_put(H, 8` virou 17. Correção com `fix_maestros.py`.
  - Defeito 3 (master): registrado o PERFIL master do Ronaldo (operador 191) na T26 do cvhhmg (evento 523), exigido pelo SalvarPerfil.
  - Limpeza: 4 OCs de teste na T11, 34 eventos de teste na T26 e usuários fornecedores de teste 11834-11836 apagados.
  - A flag aprovacao_gestor e as faixas de alçada voltaram ao original.
  - Hipótese registrada: o INCIDENTE-000004 (Tables 3/5/28/29/42 do iagentics) seria o mesmo problema de CodPerfil.
- **Validação / Teste:** E2E passou de 1/11 na primeira rodada para 19/19 no final, com resíduo 0 (`e2e_cvhhmg_log_final.txt`, `residuo_total.py`). `auditoria_tables.py`: 15/15 Maestros com referências iguais à origem traduzida.
- **Backups / Referências:** `r41_cvhhmg/backup-tables/`; `_revisao/backups/FIX-TABLEREF-cvhhmg-98277-20261124T024455` e `-98273-20261124T024500`.
- **Pendências:** Decisão do Ronaldo sobre tirar os perfis 4/5 que ganharam acesso às Tables por engano; rótulos "Status"/"Solicitante" trocados na Table 10 (C32/C33); corrigir os 3 defeitos no migrador (8923); instalar o Agente de Gestão no cvhhmg (SUP.url vazio, botão Suporte oculto); SMTP no cvhhmg (Table 13 vazia); confirmar a hipótese do INCIDENTE-000004.

### [R40] - Nexo Compras: 38 solicitantes da CVH liberados no Nexo do cvhhmg — 2026-11-23
- **Sistema:** Nexo Compras (embed de Solicitação de Compras).
- **Ambiente:** cvhhmg, cliente 705 COOPERATIVA VEILING HOLAMBRA - MATRIZ SP. Maestro NEXO 98272; embeds 000005 e 000004.
- **Alterações:**
  - As 38 pessoas da planilha SOLICITANTES.xlsx (12 departamentos) já existiam ativas no cliente 705, então nada foi criado.
  - O embed 000005 "Solicitacao de Compras - Portal" estava aberto aos 3.049 solicitantes e agora tem `PermUsu` só com os 38.
  - O embed "Minhas Cotacoes - Portal" (000004) foi mantido aberto, porque fornecedores convidados viram solicitantes novos.
  - Incidente de 2 minutos (só hmg): o PUT /EmbedMaestro lê `CodMaestro` como `[{"98272":"NEXO"}]`, mas exige gravar `"98272"`; reenviar o valor lido desliga o embed do Maestro sem erro. Foi restaurado na hora.
  - Aprendizado: `PermUsu` só aceita gravar como lista de códigos (`["1079",...]`); CSV e JSON-string viram `[]`.
- **Validação / Teste:** Conferência com `relatorio.py` (38/38) e prints do formulário por usuário com `prints_portal.py` (0 erro JS).
- **Backups / Referências:** `r41_cvhhmg/backup-embed-000005-*.json` (desfazer significa abrir para todos).

### [R39] - Migrador: 1a migração real iagentics -> cvhhmg (Veiling Holambra homologação) — 2026-11-23
- **Sistema:** Migrador (Maestro 8923) e Nexo Compras.
- **Ambiente:** Origem iagentics, destino cvhhmg. Correção publicada no 8923. Conexão local em `maestro-desk-manager/.env.cvhhmg` (operador 191 rbueldo). O cvh (produção) não tem Nexo.
- **Alterações:**
  - Bloqueio 1 ("chaves do ambiente cvh"): o clone da produção mantém webhooks `cvh.` nos Maestros antigos e o migrador lia o prefixo do primeiro webhook. Em `r20_migrador_backend.py`, a resolução de identidade e a guarda `par()` passaram a decodificar o prefixo real do token da API.
  - Bloqueio 2 ("Voce atingiu o limite contratado" ao criar Table): era a cota de Table com Anexo=S; o fallback `sem_anexo` em `a_criar_table` cria com Anexo=N.
  - Criadas no destino 28 Tables 000010-000037 (mapa origem->destino 1->10 ... 42->37).
  - Criados 15 Maestros 98269-98283 na pasta Nexo Compras (8238->98272 NEXO, 8784->98283, 8495->98277 e outros).
  - Criados 3 Crons: CRON_comprai_auth 000013 (com chaves do cvhhmg), CRON_SLA_Alcada 000012 e CRON_FUP_RFQ 000014.
  - Criados 5 Embeds: 000002 Torre, 000003 Catalogo, 000004 Minhas Cotacoes, 000005 Solicitacao de Compras e 000006 aba Nexo.
  - Divergência reportada: rótulos C32/C33 da T10.
- **Backups / Referências:** Backups `R22-MIGRADOR-8923-20261123T163511` e `-20261123T205702`; script `_revisao/execute_migration.py`; log com o mapa completo em `_revisao/migracao_cvhhmg_log.json`.

### [R38] - Migrador: 1a migração real falhou com 'Login ou Senha Incorretos' ao criar Nexo_RC_Compras — 2026-11-16 13:00
- **Sistema:** Migrador (Maestro 8923).
- **Ambiente:** Destino digitado cvhhmg, mas as chaves do Ronaldo são do ambiente cvh. Nada foi criado no cvhhmg nem no cvh. A correção foi publicada no 8923.
- **Alterações:**
  - Causa: o cvhhmg.desk.ms recusa o token; no cvh o login funciona (cvh.desk.ms lê 12 Maestros ADP/CVH e 5 Tables, o que parece ambiente real do cliente).
  - Bug do Migrador: `lista_toda` tratava `{erro}` como lista vazia, o destino parecia vazio, entrava no modo preservar e o erro só aparecia no primeiro PUT.
  - Correção: `lista_toda` agora levanta Falha com o erro e a dica do prefixo.
  - Os scripts r38_* leem as chaves de variáveis de ambiente (DST_OP/DST_AMB) e não as gravam.
- **Validação / Teste:** Mock A 29/0; `r38_teste_conectar.py`: o cvhhmg recusa na conexão e o cvh conecta.
- **Backups / Referências:** Backup `R22-MIGRADOR-8923-20261116T130008`.
- **Pendências:** Gerar novas chaves após os testes, porque as atuais foram coladas no chat (recomendação).

### [R37] - Migrador: Marca só as Tables usadas e organiza o destino — 2026-11-16 12:42
- **Sistema:** Migrador (Maestro 8923).
- **Ambiente:** Publicado no Maestro 8923.
- **Alterações:**
  - Na página, as Tables começam desmarcadas e `autoTables()` marca só as usadas pelos Maestros, que são 22 (1-12, 17, 18, 20-23, 25-28).
  - As Tables 19/29/31/38/40/42, sem referência nos 15 fluxos (`r37_tables_extras.py`), ficam listadas e desmarcadas.
  - A numeração é preservada de 1 a 28, com 6 reservadas.
  - No backend, `a_criar_maestro` chama `organizar_destino`, que cria a pasta 'Nexo Compras' no destino e move o Maestro; se falhar, não bloqueia e o Maestro fica em 'pasta'.
- **Validação / Teste:** Mock A 29/0, B 28/0 e C 27/0 (Desk falsa com listapastas/pasta/mover).
- **Backups / Referências:** Backup `R22-MIGRADOR-8923-20261116T124157`.

### [R35/R36] - Desk Manager / Migrador: Pastas de Maestros e Migrador só do Nexo — 2026-11-16
- **Sistema:** Desk Manager (pastas de Maestros, recurso novo do Desk) e Migrador (Maestro 8923).
- **Ambiente:** iagentics (publicado e pastas organizadas). O hmg não foi organizado.
- **Alterações:**
  - Rotas de pastas encontradas no Controller.min.js do Painel: POST `/Maestro/listapastas`, PUT `/Maestro/pasta` (criar ou renomear), DELETE `/Maestro/pasta` e PUT `/Maestro/mover`; `/Maestro/lista` aceita `CodDir` para filtrar pela pasta. Mover não muda Token/TokenGet/Versao/Fluxo.
  - iagentics organizado em pastas com `_revisao/r35_pastas.py`: 1 Ferramentas (8969), 2 VOT (10), 3 DeskMail (3), 4 GA (10, inclui o 9112), 5 Nexo Compras (15), 6 Nexo Manager (8923/8936/9038/9052) e 7 NexoSpend NF (8). A raiz ficou vazia.
  - Achado: `/Maestro/lista` devolve no máximo 15 por chamada e não pagina; com 51 Maestros, o método de 5 ordenações via só 38.
  - Achado: a casca do 8238 tinha `SUP={url:'...token=iagentics.8936...'}`, resíduo que bloqueava o botão Migrar na simulação.
  - Migrador: o inventário passou a ser os Maestros da pasta "Nexo Compras" (PASTA_NEXO, com erro claro se a pasta não existir ou se listar menos que o total), as 28 Tables `Nexo_*` (sem Nexo_Manager_*), 5 embeds (000004/5/6/12/13) e 3 crons (000002/3/4).
  - Migrador: `limpar_excluidos` zera webhooks da origem para Maestros que nunca migram (agente/Manager/Suporte), deixando o botão Suporte oculto no destino até instalar o agente e preencher SUP.url.
  - `r20_teste_mock.py` atualizado para o escopo Nexo.
- **Validação / Teste:** `r36_validar_nexo.py` (backend real local, origem só leitura): 15/15 simulações sem resíduo e nenhuma dependência fora do Nexo. Mock A 28/0, B 27/0 e C 26/0. Deploy conferido ao vivo. `r26_teste_ui_inv.py` ao vivo: 15 Maestros, 28 Tables, 5 Embeds, 3 Crons, 0 escritas e 0 erro JS. Regress RFQ-02, FORM-01 e MIA-01 OK.
- **Backups / Referências:** Backup do Migrador `R22-MIGRADOR-8923-20261116T113916`; estado das pastas em `backups/R35-PASTAS-*`; script `_revisao/r35_pastas.py <amb> [--apply] [--so piloto] [--desfazer]`.
- **Pendências:** Migração real em destino real (teste do Ronaldo); risco de cota de schema no destino (28 Tables + 14 reservadas); instalar o agente no destino e preencher SUP.url (o `s2_build.casca` recusa casca que já tem suporte, então é preciso script próprio para trocar só a URL); o agente (8936) ainda conta 38 Maestros por causa do limite de 15 da lista, o que afeta só a visão do Manager.

### [R33] - NEXO Compras (RFQ Agent): Aba Fornecedores com "caixa de convites" — 20/10/2026
- **Sistema:** NEXO Compras, RFQ Agent.
- **Ambiente:** Publicado no iagenticshmg (8531) e no iagentics (8195).
- **Alterações:**
  - Caixa de convites no topo da aba, fixa ao rolar o dossiê. Ela junta itens de várias buscas, permite remover (x) e esvaziar, pede o e-mail na própria linha para quem não tem, e tem template e o botão "Convidar N fornecedores". As falhas ficam na caixa com a mensagem.
  - Busca separada em Cadastro | Busca com IA | Novo fornecedor. O cadastro manual agora adiciona à caixa, com a mesma validação de descrição.
  - Resultados com "+ Adicionar", "Na caixa" ou "Já convidado" e o botão "Adicionar todos". Eles continuam na tela depois de convidar ou atualizar (estado por RFQ).
  - "Já convidados" ganhou seção própria. O lembrete não mudou.
  - As chamadas de API são as mesmas.
- **Validação / Teste:** Teste em 1366 e 390 px: 0 erros de JavaScript, a caixa mantém os itens entre buscas, a fixação ao rolar funciona e, com o convite bloqueado, os itens ficam com o erro. Regress FORN- 3/3 e RFQ- 6/6.
- **Backups / Referências:** Backups `R33-FORN-CAIXA-*-20261020T1432*`. Arquivos `_revisao/r33_forn.js`, `r33_patch.py` (aplica R31/R32 se faltar), `r33_deploy.py <amb> [--apply]` e `r33_teste_ui.py` (leitura real, convite bloqueado).

### [R32] - NEXO Compras (RFQ Agent): Propostas antes de Mapa e R31 publicado no iagentics — 20/10/2026
- **Sistema:** NEXO Compras, RFQ Agent.
- **Ambiente:** Publicado no iagenticshmg (8531) e no iagentics (8195), com conferência após o PUT (só o `PARSE_Page_Html` mudou).
- **Alterações:**
  - Pedido do Ronaldo, com print do iagentics, que ainda tinha as abas RC e RFQ: levar o resumo RC/RFQ para o cabeçalho (R31) e inverter Mapa e Propostas.
  - Abas: Fornecedores | Propostas | Mapa | Seleção. `ETAPAS_ORDEM` = `['forn','prop','mapa','oc']`.
  - Scripts: `_revisao/r32_patch.py` (aplica o R31 se faltar e faz a troca) e `r32_deploy.py <amb> [--apply]`. O `r31_teste_ui.py` aceita o modo r32.
- **Validação / Teste:** Teste local com dados reais (1366 e 390 px): 0 erros de JavaScript, "Próximo" segue prop -> mapa -> oc, e 0 ações de escrita. Regress `--only RFQ-` 6/6.
- **Backups / Referências:** `R32-PROP-MAPA-iagenticshmg-8531-20261020T141455` e `R32-PROP-MAPA-iagentics-8195-20261020T141511`.

### [R31] - NEXO Compras (RFQ Agent): Resumo RC/RFQ no cabeçalho do dossiê — 19/10/2026
- **Sistema:** NEXO Compras, RFQ Agent.
- **Ambiente:** Publicado no iagenticshmg (8531). No iagentics (8195) o dry-run passou e ficou aguardando o OK do Ronaldo (publicado depois junto com o R32).
- **Alterações:**
  - Abas RC e RFQ removidas. O resumo vai para `#d_resumo`, acima do stepper.
  - A navegação começa em Fornecedores (`ETAPAS_ORDEM` forn, mapa, prop, oc).
  - Justificativa e observações ficam num `<details>`. O aviso "Fluxo:" foi removido.
- **Validação / Teste:** `r31_teste_ui.py` (local, dados reais, só ações de leitura).
- **Backups / Referências:** Backup `R31-RESUMO-iagenticshmg-8531-20261019T151143`. Scripts `_revisao/r31_patch.py` e `r31_deploy.py <amb> [--apply]`.

### [S2] - Nexo Manager: Suporte e tickets do Nexo (botão na casca, aba Tickets, diagnóstico e Auto Fix) — 2026-10-16
- **Sistema:** Nexo Manager e NEXO Compras (casca), com o Agente de Gestão e o novo Agente de Correção.
- **Ambiente:** Publicado em iagenticshmg e iagentics. Maestro 9038 "Nexo Manager - Suporte"; Agente de Gestão 8936/8571; Agente de Correção iagentics 9052 e hmg 8585; Table 56 `Nexo_Manager_Suporte`.
- **Alterações:**
  - Os tickets passaram a ser chamados nativos do iagentics, com e-mail ao solicitante e aos observadores enviado pelo próprio Desk, e registro na Table 56 `Nexo_Manager_Suporte` (C26 tipo T|C|F, C27 a C30).
  - Foram criadas as auto-categorias 7997 Bug, 7998 Duvida, 7999 Configuracao, 8000 Acesso e 8001 Melhoria (grupo 000006 Suporte - Sistemas, subcategoria Desk Manager 005505/005518).
  - O Maestro 9038 "Nexo Manager - Suporte" é o backend: aceita `cli` assinado pelo agente do ambiente, `acao` tk_* com o ticket do Manager e `auto_diag` interno. O botão da casca segue o fluxo casca -> Agente de Gestão (`sup`, valida o ctx NX com CST_NX_SECRET) -> 9038.
  - O diagnóstico automático roda ao abrir Bug, Config ou Acesso (o 9038 chama a si mesmo, timeout de 4 s).
  - O Agente de Gestão v1.3 (8936/8571) ganhou as ações `diagnostico` {maestro,tela,quando} e `codigo_bloco` {chave|nome,bloco} (código mascarado __Sn__, devolvido em base64) e a ponte `sup`.
  - O Agente de Correção (iagentics 9052, hmg 8585) faz `fix_aplicar`/`fix_desfazer` com edições buscar/trocar únicas e reversíveis, conferência do sha, ast.parse, cp1252 e palavras proibidas, e recusa Maestros do Manager e dos agentes.
  - O Auto Fix funciona assim: a IA do Desk propõe, aplica no hmg quando há equivalente por nome, "Aprovar" exige digitar APLICAR, segue para a etapa Validação com e-mail, e "Verificar execuções" desfaz sozinho se o bloco voltar a falhar.
  - As etapas foram mapeadas para os status nativos (novo 000001; diagnóstico/triagem/correção/aprovação 000006; validação 000005; resolvido 000002; cancelado 000003). O `maestro-desk-manager/.env` foi restaurado a partir do `.env.recuperado` (o quebrado ficou em `.env.quebrado`).
- **Validação / Teste:** s2_teste_montagem.py, s2_teste_local.py, s2_teste_agente_local.py e s2_teste_ui.py (casca 1366/390 e aba Tickets) com 0 falhas; s2_e2e_hmg.py (Maestro com bug real até desfazer exato e limpeza) com 0 falhas; s2_teste_live.py hmg/iagentics 0; s2_teste_live_mgr.py OK; regress SHELL 6/6, FORM 4/4, MIA-01 1/1; r28_verificar_manager OK. Os chamados de teste 1026-000003..000010 foram cancelados.
- **Backups / Referências:** Documento `deskskills/SUPORTE_NEXO.md`. Arquivos em `_revisao/`: s2_suporte_backend.py, s2_comum_fix.py, s2_corretor_backend.py, s2_agente_suporte.py, s2_casca_suporte.js/.css, s2_mgr_tickets.html/.js, s2_build.py, `s2_deploy.py <amb> [--apply] [--so infra,sup,agente,corretor,casca,manager]` (backups S2-*), `s2_cancelar.py <cod>`; segredo do corretor em `r20_inv/suporte_deploy.json`. O router do 8923 não clona "Nexo - Agente de Correcao" nem "Nexo Manager - Suporte".
- **Pendências:** Monitoramento em segundo plano após o fix (hoje é o botão "Verificar"); fase 4 (relatório mensal, agrupar problemas); criar o Cliente no iagentics para novos clientes; acesso ao Manager continua só para operadores do deploy (`--operadores`); Auto Fix em blocos HTML/JSONata sem checagem de sintaxe (só diff).

### [R29] - NEXO Compras: Maestro órfão Nexo_RFQ_Agent_UI apagado — 2026-10-16 12:39
- **Sistema:** NEXO Compras (RFQ).
- **Ambiente:** iagentics (8731) e iagenticshmg (8544), com OK do Ronaldo.
- **Alterações:**
  - O Maestro órfão Nexo_RFQ_Agent_UI foi apagado nos dois ambientes (iagentics 8731, hmg 8544). Ele foi criado em 29/09 (IAG-42) para hospedar a tela do 8195 via proxy e ficou órfão quando o 8195 foi restaurado.
  - Antes de apagar, foi rechecado que havia 0 referências em Maestros e embeds e que a última execução era de 29/09 (hmg: 0 execuções).
  - O `.env` do iagentics foi restaurado a partir do `.env.recuperado` (cópia do corrompido em `.env.corrompido-20261016`, sem segredo); `_dm_conn` e `r23_env` voltaram a funcionar.
- **Validação / Teste:** O grafo do agente ficou sem 8731/8544 e sem chamadas a eles (iagentics 26 Maestros, hmg 16); regress SHELL-comprador 1/1 (RFQs visíveis).
- **Backups / Referências:** Script `_revisao/r29_apagar_8731.py <amb> [--apply]` (backup R29-APAGAR-ORFAO-*, DELETE /Maestro e conferência).
- **Pendências:** Sugestão em aberto: o agente mostra "bloco iniciou e não terminou" quando o log traz o erro sem o nome do bloco; dá para mostrar a mensagem real.

### [R28] - NEXO Compras / Nexo Manager: Pesquisa de satisfação (popup no Nexo e aba "Satisfacao" no Manager) — 2026-10-16
- **Sistema:** NEXO Compras (casca e Central de Compradores) e Nexo Manager.
- **Ambiente:** Publicado em 16/10, 12:16-12:19, em iagenticshmg (8545/8571/8533) e iagentics (8784/8936/8238/8923).
- **Alterações:**
  - A casca (8238/8533) chama `PesquisaSatisfacao` no Central de Compradores (8784/8545) 1,8 s após abrir e mostra o popup se o usuário não respondeu no trimestre, não adiou nas últimas 24 h e não pediu "Não mostrar novamente".
  - O popup tem 3 passos: geral/navegação/velocidade (1-5), nota 1-5 ou "Não uso" por módulo do perfil, e NPS 0-10 com comentário. Esc/X/"Agora não" adiam por 24 h; o popup não aparece com `navigator.webdriver`.
  - Os dados ficam na Table 21 (Campo26 `SATISF:<email>`, Campo27 `PesquisaSatisfacao` ou `PesquisaSatisfacaoFlag`, Campo29 data, Campo30 ciclo `AAAA-Tn`, Campo31 json), com guard HMAC `qualquer`.
  - O Agente v1.2 (8936/8571) ganhou a ação `satisfacao` {dias}, e a ação `uso` passou a ignorar PesquisaSatisfacao*.
  - O Manager 8923 ganhou a aba Satisfação (KPIs, resumo CS, comparativo, mapa módulo x ambiente, distribuições, por perfil, comentários com filtro, CSV, PDF) e `AGENTE_ACOES` com satisfacao.
- **Validação / Teste:** Ao vivo, r28_teste_live.py 10/10 nos dois ambientes (usuário [TESTE REG], resíduo 0), r28_verificar_manager.py OK, regress SHELL 6/6 (via r28_regress_runner.py). `r28_teste_local.py` (37 checks) e `r28_teste_ui.py` (casca e Manager, 1366/390) com 0 falhas nos dois ambientes; dry-run OK nos dois.
- **Backups / Referências:** `_revisao/r28_pesquisa_backend.py`, `r28_pesquisa_casca.css/.js`, `r24_agente_backend.py`, `r20_migrador_backend.py`, `r20_migrador_page.html`, `r28_deploy.py <amb> [--apply] [--so cc,agente,casca,manager]` (backup `R28-PESQ-*`), `r28_env.py`, `r28_pull.py`; shots `shots/r28_*`.
- **Pendências:** O `maestro-desk-manager/.env` (iagentics) foi sobrescrito em 16/10 03:13 e precisava ser restaurado; `r28_env.amb()` usa o `.env.recuperado`.

### [Sem ID] - NexoSpend NF: App novo separado do Nexo Compras — 2026-10-15
- **Sistema:** NexoSpend NF.
- **Ambiente:** No ar no iagentics. Maestros 8950, 8951, 8952, 8953, 8973 e 8972; embed 000016; Tables 44 a 54; Crons 000005 e 000006.
- **Alterações:**
  - Foi criado o projeto local `deskskills\deskskills notas fiscais\` (maestros/, tables/, embeds/pagina.html, crons/, tools/), com estado em `estado.json` e segredo HMAC em `.segredos.json`.
  - Foram criados os Maestros 8950 Interface (embed 000016 "NexoSpend NF", ticket HMAC 12 h), 8951 Recebimento, 8952 Motor, 8953 API, 8973 Decisões e Configurações e 8972 Leitura de PDF (OCR).
  - Foram criadas as Tables 44 Configurações, 45 Notas, 46 Fornecedores, 47 Categorias (40 subcategorias v1), 48 Regras, 49 Recomendações, 50 Usuários e Perfis, 51 Auditoria, 52 Câmbio PTAX, 53 Avisos e 54 Arquivos.
  - Foram criados os Crons 000005 CRON_nexospend_auth e 000006 CRON_nexospend_motor (06:00).
  - O deploy `python tools/deploy.py [alvos] --apply` junta comum.py e módulo, poda funções não usadas, minifica, acentua literais de tela, checa {{/exec/cp1252 e confere após o PUT.
  - Foram carregados dados de demonstração (origem "Demonstracao"), que podem ser apagados por um botão em Configurações > Dados.
- **Validação / Teste:** `carga_demo.py` (74 casos), `ver_recs.py`, `verif_ao_vivo.py` (negativas), `teste_e2e.py` (30/30), `teste_ui.py` (20 telas, 0 erros JS).
- **Backups / Referências:** `tools/local.py` (teste local do código montado), `exportar_publicado.py` (exportação).
- **Pendências:** Busca SEFAZ/NFS-e (certificado); e-mail de entrada não testado com caixa real; avisos por e-mail (sem SMTP próprio); RFQ/contrato automático no Nexo.

### [R27] - Calculadora Maestro e IA: Embed novo no Painel, fora do Nexo — 2026-10-15
- **Sistema:** Calculadora Maestro e IA (embed do Painel, independente do Nexo e do Manager).
- **Ambiente:** Publicado só no iagentics (Maestro 8969, embed 000015, Table 55 `Calculadora_Maestro_IA`). No hmg foi feito só dry-run, sem publicação.
- **Alterações:**
  - Foi criado o Maestro 8969 "Calculadora Maestro e IA" com o embed 000015 no menu do operador (sem Space/portal) e ticket HMAC 12 h (operadores `4`).
  - Foi criada a Table 55 `Calculadora_Maestro_IA` (C26 tipo CONFIG|SNAP, C27 data, C28 json; permissão Administradores).
  - A aba Tempo real mostra contratado/consumo, execuções por Maestro, ritmo por dia, projeção de 30 dias, IA por execução, custo, gráficos, CSV e "Uso de IA por Maestro" (ação `ia_resumo`).
  - A aba Simulação calcula por jornada (modelo Nexo por RC, com etapas editáveis) e por Maestro.
  - A aba Preços e plano registra contratado, valor fixo, preço por execução e preço por chamada de IA; sem preço, os custos ficam em branco.
  - A medição de IA usa um analisador AST de `deskmanager.ai.prompt` mais uma amostra das 15 últimas execuções. No iagentics foram achados 21 pontos de IA em 9 Maestros.
  - As fotografias SNAP são feitas só quando a tela é aberta (no mínimo 1 h entre elas), sem cron.
- **Validação / Teste:** `r27_calc_teste_analisador.py` (local), `r27_calc_teste_local.py iagentics|hmg` (9 negativas) com 0 falhas, `r27_calc_teste_ui_local.py` (1366 e 390) com 0 falhas, `r27_calc_verificar.py` ao vivo 12/12, `r27_calc_teste_ui_live.py` com 0 erros JS.
- **Backups / Referências:** Backup pré-PUT `backups/R27-CALC-iagentics-8969-*`. Arquivos em `_revisao/`: r27_calc_backend.py, r27_calc_page.html, r27_calc_deploy.py, r27_calc_verificar.py; estado em `_revisao/r20_inv/calc_deploy.json`; shots `shots/r27_calc_*`.
- **Pendências:** Preencher os preços do contrato; confirmar com a Desk se o Consumo é mensal; publicar no hmg se desejado; opcional: cron de fotografias e IA por ambiente via Manager.

### [R26] - Nexo Manager: Validação "18 Maestros mas migra menos" e backup JSON dos ambientes — 2026-10-15
- **Sistema:** Nexo Manager (Migrar ambiente) e script de backup dos ambientes.
- **Ambiente:** Só leitura no Desk (iagentics e iagenticshmg).
- **Alterações:**
  - Foi confirmado ao vivo que o iagentics tem 18 Maestros em `/Maestro/lista`, mas o inventário real do 8923 mostra 16 Maestros, 37 Tables (de 38), 5 Embeds e 4 Crons.
  - As exclusões são propositais: 8923 Nexo Manager, 8936 Nexo - Agente de Gestao e Table 43 `Nexo_Manager_Ambientes`. O Ronaldo aceitou o comportamento, sem mudança.
  - Foram oferecidas e não feitas as melhorias de filtrar o agente por conteúdo e de a tela mostrar "18 no ambiente, 16 migráveis".
  - Foi criado o script `deskskills/backup_ambiente.py <amb...>`, que gera em `deskskills/backups_desk/<prefixo>-<AAAAMMDDTHHMMSS>/` o `manifest.json`, os Maestros completos e as Tables (estrutura e registros), com retentativa de 4x.
  - Foram feitos os backups `iagentics-20261015T185244` (18/18 Maestros, 38/38 Tables, 1244 registros) e `iagenticshmg-20261015T185606` (17/17, 37/37, 1 registro).
- **Validação / Teste:** `r26_teste_ui_inv.py` com 0 escritas e 0 erros JS; os backups foram verificados relendo (fluxos válidos e número de blocos confere).
- **Backups / Referências:** Scripts `_revisao/r26_conta_maestros.py <amb>`, `r26_pull_8923.py`, `r26_pull_page.py`, `r26_teste_ui_inv.py` (saída `r26_ui_out.txt`). A pasta de backups tem `.gitignore` (`*`) porque contém segredos.
- **Pendências:** As Tables 3 (Nexo_RFQ_Compras), 5, 28, 29 e 42 do iagentics ficaram só com estrutura, porque os registros dão "Este metodo nao pode ser acessado diretamente" (problema pré-existente do INCIDENTE-000004).

### [R25-FALHAS] - Nexo Manager / Portal do Fornecedor: Correção das 2 falhas do "Onde quebrou" — 2026-10-15 (18:15-18:30)
- **Sistema:** Nexo Manager (falhas listadas) e Sourcing/convite de fornecedor (8451/8536).
- **Ambiente:** iagenticshmg (8536) e iagentics (8451), publicado no iagentics às 18:27. Mapa de chaves iagentics -> hmg: Sourcing 8451 -> 8536; Nexo_RFQ_Agent_UI 8731 -> 8544; Portal 8474 -> 8537; NEXO 8238 -> 8533; agente 8936 -> 8571.
- **Alterações:**
  - No 8451/8536, o bloco HTTP_Enviar_Convite_RFQ chamava o SMTP mesmo quando o PARSE_Provisionar_Fornecedor recusava o convite, o que gerava SMTP 553 `<>` e a tela mostrava "Convite enviado".
  - A correção inseriu `IF_Convite_OK` (ok="S" e email!="") após o PARSE_Provisionar_Fornecedor; `TRUE_Convite_OK` segue para os SMTPs inalterados e `FALSE_Convite_OK` devolve `{ok:"N", erro:{{erroMsg}}}`.
  - Foi criado o campo erroMsg com o motivo principal; a v2 substituiu a v1 no hmg.
  - O `nexo-regressao/regress.py` foi ajustado: FORN-02 agora exige ok=N.
  - A falha do 8731 Nexo_RFQ_Agent_UI (PARSE_Page_Html, 29/09 18:03) foi diagnosticada como Maestro órfão, com falha única durante a depuração da IAG-42; não foi alterada.
- **Validação / Teste:** O teste antes da correção no hmg reproduziu o bug. `r25_teste_convite.py` (recusas, 0 escritas) OK nos dois ambientes; `r25_teste_convite_ok.py` caminho feliz OK no iagentics; regress `python regress.py --only FORN-` 3/3; `r25_saude.py`: iagentics 8451 com 0/15 falhas.
- **Backups / Referências:** Backups `R25-CONVITE-*`. Scripts novos `_revisao/r25_diag_falhas.py`, `r25_maestros.py`, `r25_refs_ui.py`, `r25_fix_convite.py`, `r25_teste_convite.py`, `r25_teste_convite_ok.py`, `r25_saude.py`; diagnósticos em `_revisao/r25_live/`.
- **Pendências:** OK do Ronaldo para apagar 8731 (iagentics) e 8544 (hmg), com backup, e tirar o Nexo_RFQ_Agent_UI da lista do Migrador (8923); configurar SMTP (Table 4) no hmg.

### [R20-R25] - Migrador / Nexo Manager: Resumo da sessão "Migrador -> Nexo Manager" — 2026-10-14/15
- **Sistema:** Migrador de Ambiente, que virou Nexo Manager, e NEXO Compras (formulário de RC).
- **Ambiente:** iagentics (8923, 8936, T43, 8238) e iagenticshmg (8571, 8533).
- **Alterações:**
  - R20 (14/10): foi criado o Migrador de Ambiente (Maestro 8923 e Embed 000014), que clona Tables sem registros, Maestros, Crons e Embeds; a origem é só leitura e o destino nunca exclui.
  - R20b (15/10): foram corrigidos 4 bugs (duplicação na retentativa, Tables reservadas, simulação, texto) e criado o teste com Desk falsa `r20_teste_mock.py A|B|C`.
  - R21: o embed de Painel passou a responder `{"type":"text/html","base64":...}` pelo bloco `PARSE_Page_Embed`, corrigindo a tela em branco.
  - R22: o migrador ficou só no Painel, com origem automática (token do `CRON_comprai_auth`), acesso por ticket HMAC 12 h só para o operador 4 e clonagem do mini app do Space.
  - R23: o formulário de RC passou a criar o solicitante automaticamente (`r23_rc_para_todos.py`), publicado no hmg (8533) e no iagentics (8238).
  - R24 (Nexo Manager fase 1): o 8923 foi renomeado "Nexo Manager"; foi criado o "Nexo - Agente de Gestao" em cada ambiente (iagentics 8936, hmg 8571), a Table 43 `Nexo_Manager_Ambientes` e as abas Ambientes e Testes e fluxograma.
  - R25 (Nexo Manager fase 2): o agente v1.1 ganhou `uso` e `riscos`, e o Manager ganhou as abas Uso e relatório CS e Bugs e riscos.
  - Foram entregues os documentos `deskskills/RELEASE_NOTES_2026-10-15.md` e `deskskills/RELATORIO_TAREFAS_NEXO.md`.
- **Validação / Teste:** Testes ao vivo `r24_teste_ui.py` e `r25_teste_ui.py`; mock `r20_teste_mock.py A|B|C` com 25/24/23 OK.
- **Backups / Referências:** Estado local em `_revisao/r20_inv/migrador_deploy.json` e `_revisao/r20_inv/agentes.json`; deploys `r20_deploy_migrador.py [--apply] [--operadores 4,10]`, `r24_deploy_agente.py <amb> --apply`, `r24_registro.py --apply`; credenciais do hmg em `maestro-desk-manager/.env.hmg` e helper `_revisao/r23_env.py`.
- **Pendências:** Fase 3 (usuários por ambiente, aguardando resposta); fase 4 (atualização para todos os Nexos, aguardando decisão); fase 5 (suporte/tickets por cliente e MIA); migração instalar e cadastrar o agente automaticamente; snapshot diário de execuções; acentos nas mensagens de risco do agente; hmg sem SMTP (Table 4 vazia); gerar chaves novas do operador do hmg; embed Torre 000013 devolve HTML cru; Maestro 8731 órfão para apagar.

### [R20] - Migrador: Migrador de Ambiente (Maestro 8923 e Embed 000014 no Painel) — 2026-10-14
- **Sistema:** Migrador de Ambiente, depois Nexo Manager; também NEXO Compras (8238/8533) no registro R23.
- **Ambiente:** iagentics (8923, 8936, 8238) e iagenticshmg (8571, 8533). A R20b ficou só local até ser publicada junto com a R21; a R21 começou como diagnóstico só leitura.
- **Alterações:**
  - R20: o Migrador copia Tables (sem registros), Maestros, Crons e Embeds para outro ambiente Desk, com remapeamento de tokens de webhook, TokenEmail, host `{prefixo}.desk.ms`, CST_PREFIXO_AMBIENTE, constantes _B64 e _LZSS e Tables nos modos PRESERVAR ou REMAPEAR. Os segredos CST_*SECRET são novos e os crons de rotina ficam desligados por padrão.
  - R20b: foram corrigidos 4 bugs (retentativa que duplicava objetos, Tables `_reservado_` após remapear, simulação deslocando Tables +1000, texto sobre as chaves do operador do destino).
  - R21: foi corrigida a tela em branco do embed 000014; o fluxo ganhou `IF_Chamada_do_Painel` com `PARSE_Page_Embed` (devolve {type,base64}) e `PARSE_Page_Html` (GET direto continua HTML), e um shim de localStorage na página.
  - R22: o 8923 foi renomeado "Migrador de Ambiente" e o embed 000014 ficou só no menu do operador; a origem usa o token do `CRON_comprai_auth` (`fluxo["cron"]=["CRON_comprai_auth"]`) e o acesso exige ticket HMAC 12 h.
  - R23: o `build_miniapp_form` (PARSE_MiniApp) passou a criar o solicitante automaticamente quando não existe, publicado no hmg 8533 e no iagentics 8238.
  - R24: o 8923 virou "Nexo Manager" com as abas Ambientes, Testes e fluxograma e Migrar ambiente; foi criado o "Nexo - Agente de Gestao" (iagentics 8936, hmg 8571), só leitura e com HMAC, e a Table 43 `Nexo_Manager_Ambientes`.
  - R25: o agente v1.1 ganhou `uso` {dias} e `riscos`, e o Manager ganhou as abas "Uso e relatorio CS" e "Bugs e riscos".
- **Validação / Teste:** R20: testes local e ao vivo (autoteste LZSS, negativas, inventário 16/37/5/4, simulação dos 16 Maestros com 0 resíduos, UI Playwright sem erros); escrita real em destino não testada. R20b: mock A 22/0, B 21/0, C 20/0 e `r20_teste_local.py` ok. R21: `r21_teste_painel.py` e `r20_teste_live.py` ok. R22: mock A 25/0, B 24/0, C 23/0 e `r22_teste_ui_live.py` com 0 resíduos, 0 escritas e 0 erros. R23: hmg criou o solicitante 20; iagentics regress SHELL 6/6 e FORM/IAG-30 4/4. R24: mock 25/24/23 OK e `r24_teste_ui.py` com 0 escritas e 0 erros JS. R25: `r25_teste_ui.py` e mock A 25/0.
- **Backups / Referências:** Backups `R21-EMBED-8923-20261015T130443`, `R22-MIGRADOR-8923-20261015T142638`, `R22-MIGRADOR-8923-20261015T165712` e `R23-RC-TODOS-*`. Scripts `_revisao/r20_*`, `_revisao/r21_*`, `r20_deploy_migrador.py`, `r24_agente_backend.py`, `r24_deploy_agente.py`, `r24_registro.py`, `r23_rc_para_todos.py`; segredos dos agentes em `_revisao/r20_inv/agentes.json`.
- **Pendências:** Migração real num destino real não testada; o embed 000013 (Torre/8704) também devolve HTML cru e provavelmente fica em branco no Painel; histórico de execuções por dia depende de snapshots, não implementados.

### [R19] - NEXO Compras: Validação das planilhas e modelos de carga — 2026-10-14
- **Sistema:** NEXO Compras (Master Data, catálogo, fornecedores e centros de custo).
- **Ambiente:** Só leitura no Desk; planilhas corrigidas geradas localmente.
- **Alterações:**
  - Foram mapeados os pontos de upload ao vivo: 8276 seção 06 Master Data (-> 8684 -> T17), 8653 importação do catálogo, 8784 Fornecedores e 8784 Centros de custo.
  - Foram registrados os achados nos dados vivos: T17 (505 itens) com 39 categorias em código em vez das 6 oficiais, conta_contabil 0%, ncm 63%, fornecedor_padrao apontando para 15 nomes inexistentes e 185 descrições genéricas.
  - Também foram registrados: 1009 fornecedores sem descrição e com categorias misturadas, nenhum centro de custo importado e T2/T23 vazias.
  - Foram gerados NEXO_MasterData_Catalogo_parte1/2.xlsx (505 itens corrigidos), NEXO_Fornecedores.csv (1000 da base e 18 novos), NEXO_Centros_de_Custo.csv (28 centros, 3 unidades) e a pasta `_modelos_originais_do_sistema/`.
- **Validação / Teste:** O validador, com as mesmas regras dos parsers, deu 0 falhas.
- **Backups / Referências:** Arquivos na raiz de `Downloads\nexo-desk-proxima-fase\nexo-desk-proxima-fase`; scripts `_revisao/r19_*`.
- **Pendências:** Nada foi subido; aguarda OK do Ronaldo.

### [Sem ID] - NEXO Compras: Levantamento de configurações do Nexo e plano de Compra Automática — 2026-10-12/14
- **Sistema:** NEXO Compras.
- **Ambiente:** Só leitura; nada escrito no Desk.
- **Alterações:**
  - Foi entregue `mapa_configuracoes_nexo.md` (v2), com o inventário das configurações dos 16 Maestros, status OK/QUEBRADO/OCULTO/MORTO e propostas na seção 5 (não implantadas).
  - Foi entregue `plano_modulo_compra_automatica.md`, um plano não executado de compra 100% automática.
  - Achado crítico: a T5 `Config_Alcada_RC` segue bloqueada para `/lista` (INCIDENTE-000004) e o registro real é a Chave 70; só o 8238 lê pela rota singular. Os blocos do 8276, 8162 e 8784 que leem `/lista` recebem vazio.
  - Foram registrados bugs secundários: o prompt do 8162 lê os limites em C1/C2/C3 e a tela grava em C42/C43/C44; `PARSE_Salvar_Config_RFQ` (8276) grava T8.C27/C28 vazios; a segurança SMTP (TLS/SSL) não é gravada na T4.
  - Foi proposta a correção do mapa 5.1 (trocar `/lista` T5 pela Chave 70, ler C42/43/44 com fallback C1/2/3, preservar T8.C27/28) e novas seções 07 a 12 no menu vertical do 8276.
  - O plano de Compra Automática prevê o Maestro "Nexo - Compra Automatica (Orquestrador)" e o `CRON_nexo_compra_automatica` (30 min), com esforço estimado de ~10 dias úteis.
- **Backups / Referências:** Entregáveis na raiz `C:\Users\Bueno\Documents\deskskills`; base existente `knowledge/plano-compra-automatica.md`.
- **Pendências:** Aplicar a correção da T5 com `dm_deploy.patch_block` e rodar o regress (aguarda OK do Ronaldo); 5 decisões pendentes com o Rodrigo (critério de homologação, tetos, negociação na fase 1, divisão de quantidade, destinatários dos avisos).

### [R17/R18] - NEXO Compras: Busca de fornecedores (RFQ) corrigida e descrição obrigatória do fornecedor — 2026-10-09
- **Sistema:** NEXO Compras (RFQ/Sourcing 8451, 8195, Central de Compradores 8784, formulário 8238).
- **Ambiente:** No ar (Maestros 8451, 8195, 8784 e 8238).
- **Alterações:**
  - A busca de fornecedores do 8451 passou a fazer 1 única chamada de lista para a base inteira, com IA só em prompts pequenos e pontuação determinística (descrição x3, categoria x2, nome x1).
  - Os tempos caíram para cadastro 1,7 s, CNPJ 1,3 s e sugestão 3-5 s; o ranking final por IA foi abandonado.
  - A descrição do fornecedor passou a ser obrigatória (`Descricao: ...` em Observacoes, mínimo 15 caracteres e 3 palavras) no CSV de importação, no formulário de RC (`descricao_fornecedor`) e no convite manual/de mercado para criar fornecedor novo.
  - Foi criada a ação 8784 `AtualizarDescricaoFornecedor` (master), com botão Descrever/Editar e filtro "só sem descrição" na tela Base de fornecedores.
  - Foi corrigido o "Cadastro de Fornecedor" do formulário v2 (R12), que não enviava por causa de inputs `required` ocultos; a justificativa ficou visível e obrigatória.
- **Validação / Teste:** Regress com os novos FORN-01, FORN-02 e FORN-03 OK; CFG-02 e IAG-32 ajustados.
- **Backups / Referências:** Script r18_8451_busca.py; backups R18-BUSCA-FORN-8451/8195 e R18-DESC-FORN-8784/8238.
- **Pendências:** 4 Clientes antigos "[TESTE REG] Forn A/B/C E2E, FA PRB" (chaves 26-29) poluem a base; preencher as descrições da base legada.

### [R13/R14/R15] - NEXO Compras: Auditoria de acessos, correções, master por perfil e período no /spend — 2026-10-09
- **Sistema:** NEXO Compras.
- **Ambiente:** Auditoria só leitura; correções publicadas (8238, 8784, 8704, 8195).
- **Alterações:**
  - A auditoria confirmou que o 8784 (34 ações) tem guard HMAC em 32, sem divergências nos testes negativos; fora do 8784 a proteção é só o segredo da URL do webhook e o filtro de menu (8495, 8162, 8276, 8195, 8451, 8197).
  - No 8238 build_nx, a tela `minhas` foi incluída em `exige`, porque ninguém recebia "Minhas requisicoes" em produção.
  - No 8784, SolicitarAprovacaoSelecao e SugerirAprovadorSelecao passaram a exigir comprador/gestor/master.
  - No 8704, Resumo passou a exigir master.
  - O master por perfil (Table 21) passou a valer na Sala de Comando (Dashboards/Historicos/Resumo) e no 8195 (Listar/Dossie).
  - `/spend` e `/mia spend` passaram a aceitar período (ex.: 30d, 3 meses, mês passado, 2026-09, `dd/mm/aaaa a dd/mm/aaaa`).
  - MiaAgente passou a devolver ok=N 'ia_indisponivel' quando a IA falha e nenhuma regra casa.
- **Validação / Teste:** regress --ui 49/49 após reexecução dos instáveis, resíduo 0. Novos checks ACL-03, ACL-04, ACL-05 e CMD-01 com períodos; IAG-176/177 ajustados.
- **Backups / Referências:** Backups `R14-*`, `R15-*`, `R15B-*`; scripts `_revisao/r13_*`.
- **Pendências:** Decisão do Ronaldo sobre endurecer 8495/8162/8276/8195-escrita/8451/8197 com ctx assinado em 3 fases; rotacionar NX_SECRET/SESSION_SECRET e mover backups/.env se a máquina for compartilhada; o token do portal do fornecedor (8474) não expira.

### [R7/R12] - NEXO Compras: Sala de Comando com históricos, comandos de barra, MIA agente e formulário de RC novo — 2026-10-08
- **Sistema:** NEXO Compras (Sala de Comando 8704, Central de Compradores 8784, casca 8238, RFQ 8195).
- **Ambiente:** No ar (8704, 8195, 8784, 8238).
- **Alterações:**
  - R7: a Sala de Comando (8704) ganhou a ação `Historicos` (master-only, só leitura) e as abas Histórico de RFQs, Histórico de RCs e Histórico de Spend; o "Historico de RFQs fechadas" foi removido da tela de RFQ (8195).
  - R5: o 8784 MiaComando v2 ganhou os comandos `/rc`, `/rc <codigo>`, `/rfq`, `/rfq <cod da RC>`, `/mia spend` (e `/spend`), `/mia <pergunta>` e `/nova [texto]` (o antigo `/rc`).
  - R8: foi criada a ação `MiaAgente` no 8784, com planejador de IA que só usa ferramentas de leitura e fallback por regras.
  - R9: a casca v4 (8238 PARSE_External_MiniApp) ganhou motor de chat único com popup flutuante da MIA em todas as telas, blocos ricos, gráficos SVG e menu `/` com 8 comandos.
  - R10: o formulário de RC v2 (8238 CST_FORM_TEMPLATE_LZSS) ganhou tipo por chips, itens compactos, urgência em pills, resumo ao vivo e preenchimento pela MIA via postMessage; o popup antigo da MIA no formulário foi removido.
  - O regress ganhou `--only <texto>` e os novos checks HIST-01/02, CMD-01, AGT-01 e FORM-01; SHELL-* e IAG-47 foram atualizados.
- **Validação / Teste:** regress --ui 45/46 e IAG-176 OK isolado; resíduo 0. O IAG-176 falhou 1 vez por instabilidade.
- **Backups / Referências:** Backups `_revisao/backups/R7-HIST-8704-*`, `R7-RFQ-SEM-HIST-8195-*`, `R12-AGENTE-8784-*`, `R12-CASCA-FORM-8238-*`. Scripts `_revisao/r7_hist_backend.py`, `r7_hist_front.py`, `r7_deploy.py`, `r5_*`, `r8_*`, `r9_*`, `r10_*`, `r11_shell_test.py`, `r12_deploy.py`.

### [IAG-45] - NEXO: Fluxo da negociação ponta a ponta (issue-mãe) e fechamento da Onda 2 — 2026-10-07
- **Sistema:** NEXO (fluxo de compras: RC, RFQ, propostas, seleção, aprovação e OC).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros envolvidos no fluxo: 8784, 8195, 8451, 8474 e 8495; a correção foi aplicada com backup, deploy e verificação no Maestro 8495.
- **Alterações:**
  - Criado o E2E automatizado `nexo-regressao\e2e_fluxo.py`, chamado por `python regress.py --e2e` (verificação E2E-01). Ele não roda por padrão e leva cerca de 4 min.
  - O E2E cobre a RC criada como no submit/PARSE_App com a flag `aprovacao_gestor` ligada, a aprovação pelo gestor indicado (8784 AprovarRCIndicada), a RFQ gerada (8195 GerarRFQ) com snapshot na Table25, o Setup (8195 SalvarSetupRFQ) e o convite a 3 fornecedores (8451 Convidar_Fornecedor).
  - O E2E segue com propostas pelo portal (8474, token=Campo35, ação `enviar_proposta`): A parcial, B completa e C sem proposta. Depois roda o MapaMatriz (8495), a seleção 60/40 (IAG-175, total 527000) e o desconto % (IAG-178, 5% de 1000=950).
  - O E2E também valida a aprovação por alçada de valor (IAG-176) com bloqueio antes de EmpacotarOC/Notificar, a notificação (IAG-177) com 3/3 e-mails idempotentes, a OC por vencedor e a trilha/cadeia (IAG-36).
  - Bloco Onda 2 no E2E: IAG-31 (flag liga/desliga reflete no form), IAG-34 (reprova exige motivo), IAG-36 (cadeia=reprovado bate com o banco), IAG-40 (API recusa edição após 'Aprovado') e IAG-32 (MIA confirma a data ambígua 05/06 por extenso).
  - Correção de bloqueio do fluxo: as propostas do portal multi-item (IAG-46) gravam 1 linha por pacote (Table7 Campo26=pacote, itens em Campo45.itens), mas `MapaMatriz` e `SalvarSelecao` (8495) indexavam por `(Campo26, Campo28)`. A proposta ficava invisível ao Mapa (cotados=0) e a Seleção a recusava.
  - Injetado o helper aninhado `_pcf(props, codes)` em `PARSE_MapaMatriz` e `PARSE_SalvarSelecao` (8495). Ele expande a proposta por pacote em entradas por (linha, fornecedor) a partir de Campo45.itens e mantém o modelo legado.
  - O 8784 ganhou guard 'gestor' nas ações do aprovador indicado (A2). O E2E cria um PERFIL gestor temporário (SalvarPerfil) e assina o ctx.
  - Regress: +1 @check E2E-01 (só com `--e2e`), que exige 19/19 etapas OK e resíduo [TESTE REG]=0 e grava ultimo_e2e.txt.
- **Validação / Teste:** `python regress.py --ui` => 41/41 PASS; `python regress.py --e2e` => 37/37 PASS (E2E 19/19). A varredura das Tables 1/26/6/7/10/11/21/25/9 e dos eventos deu 0 resíduo. Os @check IAG-174/175/176/177 continuam PASS no --ui (compatibilidade com o modelo legado). A flag `aprovacao_gestor` e as faixas de alçada foram restauradas ao estado original.
- **Backups / Referências:** `_revisao/backups/IAG45-MAPA-8495-*`, `IAG45-SEL-8495-*`; script `_revisao/iag45_fix_portal_matriz.py` (dry-run + `--apply`); resultado em `nexo-regressao\ultimo_e2e.txt`.
- **Pendências:** Agendar a validação do fluxo com o Rodrigo (pendência humana, anotada no ultimo_e2e.txt). O 8451 pode criar Cliente/Usuario no ERP, fora das Tables monitoradas; o E2E limpa esses registros apenas em modo best-effort.

### [IAG-47] - NEXO: Home por perfil e comandos de barra na MIA — 2026-10-07
- **Sistema:** NEXO (casca/MiniApp, MIA e RFQ).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros 8784, 8195 e 8238 (casca PARSE_External_MiniApp), com pull fresco antes de cada patch e backup antes de cada PUT.
- **Alterações:**
  - 8784: duas ações novas, HomePerfil e MiaComando, com guard 'qualquer'.
  - HomePerfil devolve `papeis[]`, `papel_padrao` (o papel de maior atuação, onde a home abre) e `home` com cards por papel. O solicitante vê minhas RCs, rascunhos (Table 20) e KPIs. O aprovador (gestor) vê pendências do aprovador efetivo com ausência (IAG-182), seleções para aprovar (IAG-176) e a delegação vigente.
  - HomePerfil para comprador: fila por categoria (regra IAG-37/38 via eventos COMP: na Table 21), cotações sem resposta, aprovadas sem cotação e KPIs. Para gestor/master: categorias sem comprador, itens críticos (7+ dias), SLA e KPIs gerais.
  - MiaComando interpreta '/' no composer, com checagem de permissão por comando: /rc, /rfq, /lembrete fornecedor|aprovador, /aprovar e /ajuda. Comando inexistente ou sem permissão devolve resposta clara (tipo:'erro').
  - /lembrete fornecedor grava o evento FUP:<pac> (LembreteFornecedorSolicitado) e a trilha na Table10. /lembrete aprovador grava AvisoLembrete na Table21 e envia e-mail se houver SMTP (Table4); sem SMTP, só registra (SEM_SMTP).
  - /aprovar só vale para o aprovador efetivo de RC em 'Aguardando Aprovador Indicado'. A casca mostra os botões Aprovar/Reprovar(motivo)/Abrir tela, que chamam AprovarRCIndicada/ReprovarRCIndicada, e nunca aprova sem confirmação.
  - 8195 (PARSE_Page_Html): +1 <script> que abre uma RFQ específica via postMessage {nx:'open-rfq'} / NX_VIEW 'rfq:<cod>'.
  - Casca (8238): seletor de visão (chips 'Como solicitante|aprovador|comprador|gestor', role=tablist) quando há mais de 1 papel, e cards no padrão Nexo. O menu de comandos (#cmdm, listbox) tem autocompletar por teclado e toque; perguntar() roteia '/' para MiaComando e aplicarComando() trata cada tipo.
  - A interface é acessível e funciona no mobile 390px (cards em 1 coluna, menu full-width).
  - Regress: +3 @check (IAG-47 HomePerfil, IAG-47 MiaComando com negativas, IAG-47 Front âncoras casca+8195), somente leitura e negativas.
- **Validação / Teste:** `python regress.py --ui` => 41/41 (2x estável). E2E `_revisao/c1_home_e2e.py`: 4 homes distintas, todos os comandos e negativas. `c1_ui_cmd.py`: menu '/' com 5 itens, /rfq=14 cards, 0 erros de console em 1366 e 390. `c1_lembrete_real.py`: os registros de fornecedor e aprovador foram limpos, com resíduo 0 em T21/T10.
- **Backups / Referências:** `_revisao/backups/IAG-47-8784-HOME-*`, `IAG-47-8195-OPENRFQ-*`, `REV-SHELL3-*`. Screenshots: `_revisao/shots/c1*_home_*`, `c1_cmdmenu_{1366x768,390x800}`, `c1_rfq_cards_390x800`, `c1_rfq_aberta_1366x768`.
- **Pendências:** Limitações registradas: os rascunhos (IAG-33) só aparecem quando o id de operador do 8238 e do 8784 coincide. O e-mail do /lembrete aprovador depende de SMTP na Table4 e de perfil cadastrado do aprovador. O comprador sem vínculo de categoria no COMP: vê a fila completa (fail-open).

### [B3: IAG-176, IAG-177, IAG-41] - NEXO: Pacote B3 (aprovação, notificações e templates) — 2026-10-07
- **Sistema:** NEXO (RFQ, seleção e aprovação).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros 8495 (OPS), 8784, 8195 (PARSE_Page_Html) e 8238 (shell), com pull fresco antes de cada patch.
- **Alterações:**
  - IAG-176: configuração CFG:alcada_compra na Table21 ConfigNexo (JSON com faixas por empresa, min, max e aprovador), sem alterar schema.
  - IAG-176: 6 ações novas no 8784 (guard HMAC): SalvarAlcadaCompra (master), ListarAlcadaCompra, SugerirAprovadorSelecao, SolicitarAprovacaoSelecao (evento APROVSEL:<pacote>, impede auto-indicação), DecidirAprovacaoSelecao (aprovar/reprovar com motivo, impede auto-aprovação) e ListarSelecoesParaAprovar.
  - IAG-176: EmpacotarOC e AprovarCotacao (8495) recusam (aprovacao_pendente=S) quando há SelecaoConcluida, faixas e total na faixa, até SelecaoAprovada. CadeiaAprovacaoRC (IAG-36) passa a mostrar a etapa 'Aprovação da seleção (RFQ)'.
  - IAG-176 (front): view 'cfg_alcada' no 8784 (editor de faixas), seção 'Seleções para aprovar' em Minhas aprovações, painel na aba Seleção do 8195 e item master 'Alçada de compra' no shell 8238.
  - IAG-177: ação NotificarResultado no 8495, que dispara só após SelecaoAprovada (ou OC gerada). Usa templates de vencedor, vencedor parcial e não-selecionado (sem preço) e o SMTP do snapshot Table25->Table4.
  - IAG-177: a notificação é idempotente (evento RESULTADO:<pacote> na Table10), envia exatamente 1 e-mail por fornecedor convidado, bloqueia preço em e-mail de perdedor e tem modo SIMULADO sem SMTP. Front: botão 'Notificar vencedores e perdedores' na aba Seleção.
  - IAG-41: ações GerarTemplateEmail (gera a partir de frase ou melhora via integrations.desk.ms, com fallback por regra; garante {link}, variáveis obrigatórias e bloco IAG-180) e ValidarTemplateEmail no 8495.
  - IAG-41: o editor ov_tpl do 8195 ganhou pré-visualização lado a lado (texto e HTML), MIA no editor, botões de inserir variável e validação ao salvar. O template salva na Table9 (SalvarTemplate) e aparece no seletor do Setup da RFQ.
  - Regress: +3 @check (IAG-176/177/41, write-tests com seed [TESTE REG] e limpeza no finally, sob o guard --no-write). O EXPECT do master ganhou 'cfg_alcada'.
- **Validação / Teste:** `python regress.py --ui` => 38/38 (RFQ-01..06 OK; SHELL cards=17 sem regressão). Houve 1 flake transitório TargetClosedError no SHELL-gestor, que some ao reexecutar. Os E2E de IAG-176, IAG-177 (3/3 e-mails, perdedor sem preço, idempotente) e IAG-41 deram todos os critérios OK. A varredura das Tables 26/7/6/11/10/21/9 deu 0 resíduo [TESTE REG]; as faixas de alçada foram restauradas (vazias).
- **Backups / Referências:** `_revisao/backups/B3-*` e `iag*-front*`. Saídas E2E: `b3_iag176_e2e_out.txt`, `b3_iag177_e2e_out.txt`, `b3_iag41_e2e_out.txt`. Screenshots: `b3_176_master_cfg_alcada_1366x768.png`, `b3_176_master_apr_1366x768.png`, `b3_41_master_click_1366x768.png`, `b3_41_editor_mia_1366x900.png`.
- **Pendências:** Limitações registradas: a notificação e o ajuste por e-mail dependem de SMTP no snapshot/Table4 (sem SMTP, modo SIMULADO). A matriz/seleção é de 1 item por linha de RFQ até a IAG-46. A etapa da cadeia para a seleção exige RFQ vinculada à RC (Table26 Campo26=cod RC).

### [B2: IAG-174, IAG-178, IAG-175] - NEXO: Pacote B2 (Mapa e Seleção) — 2026-10-07
- **Sistema:** NEXO (RFQ: mapa de cotações e seleção).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros 8495 (OPS: 4 ações novas e 1 bloco alterado) e 8195 (PARSE_Page_Html, 1 bloco, de 101KB para 119KB, com PUT 413 recorrente), com pull fresco e backup antes de cada PUT.
- **Alterações:**
  - Modelo de dados confirmado (b2_probe_model/b2_probe7): 1 item por linha de RFQ (Table26 Campo27='RFQ-<bc>-NN'). Na proposta (Table7), Campo26 é o código da linha e Campo45 guarda campos extras (dict), não array de itens. Decisão documentada: matriz fiel ao schema atual.
  - IAG-174: ação `MapaMatriz` no 8495 com matriz item x fornecedor (preço unit, total, prazo, condição), melhor preço e prazo por linha, células sem cotação marcadas e total por fornecedor.
  - IAG-174: insights da MIA via integrations.desk.ms (melhor combinação, outliers acima de 30% da mediana, comparação com a última compra via OC Table11, riscos) com fallback por regra (fonte='regra').
  - IAG-174 (front 8195: renderMapaTab/renderMatriz/renderInsightsMIA): a aba Mapa passa a ser a matriz real, com tela cheia (body.fs-mapa) e exportar CSV.
  - IAG-175: ações `SalvarSelecao`, `GetSelecao` e `SolicitarAjustePreco` no 8495. A aba Seleção (antes OC/ERP) permite escolher por linha 1 ou mais fornecedores e a quantidade, com a soma igual à quantidade requisitada validada no backend.
  - IAG-175: persistência sem alterar schema, em eventos da Table 21 com chave 'SELECAO:<pacote>'. Ao concluir, o estado passa a 'em aprovação' e grava o evento SelecaoConcluida como gancho para a IAG-176.
  - IAG-175: a solicitação de ajuste de preço ('AJUSTEPRECO:<pacote>' na Table21 + Table10) registra o preço negociado e o motivo e notifica o fornecedor por SMTP, sem reabrir a proposta nem mudar o status.
  - IAG-175: `EmpacotarOC` estendido. Sem seleção concluída, mantém o fluxo clássico; com SelecaoConcluida, gera 1 OC por fornecedor vencedor (código OC-...-F0N).
  - IAG-178: campos % desconto e preço negociado com cálculo bidirecional na tela de Seleção, preço original visível e economia no subtotal e total. O preço oficial só muda via "Solicitar ajuste".
  - Regress: +3 @check (IAG-174 MapaMatriz read-only, IAG-174/175/178 front read-only e IAG-175 write-test com seed [TESTE REG] e limpeza no finally).
- **Validação / Teste:** `python regress.py --ui` => 35/35 (2x estável); `--no-write`/default => 30/30. SHELL-comprador/master cards=17 (sem regressão). E2E real: 100 notebooks em 60/40 fecha total=528000 (A=320000, B=208000). Critério de 5% de R$1.000 => R$950 atendido. A varredura das Tables 26/7/6/11/10/21 deu 0 resíduo [TESTE REG]. Screenshots sem erros de console.
- **Backups / Referências:** `_revisao/backups/B2-8495-mapasel-*`, `B2-8495-empacotarOC-*`, `B2-FE-mapa-sel-8195-*`. Screenshots em `_revisao/shots/`: `b2_mapa_1366x768.png`, `b2_selecao_1366x768.png`, `b2_mapa_390x800.png`, `b2_selecao_390x800.png`.
- **Pendências:** Limitações registradas: a matriz é de 1 item por linha de RFQ até a IAG-46 implantar Campo45 como array. A notificação de ajuste depende de SMTP (sem SMTP, email_enviado=SEM_SMTP). A aprovação da seleção (IAG-176) ficou para o próximo pacote; aqui só o gancho.

### [B1: IAG-43, IAG-44, IAG-173] - NEXO: Pacote B1 (RFQ: lista, gestão e propostas) — 2026-10-07
- **Sistema:** NEXO (RFQ).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestro 8195 (3 blocos; PARSE_Page_Html de 84KB para 101KB, com PUT 413 recorrente e retry normal), com patch cirúrgico e backup antes de cada PUT.
- **Alterações:**
  - IAG-43 (decisão): "dias em aberto" conta a partir da criação da RFQ (Table 26 Campo35), não da aprovação da RC. Faixas de cor: verde<=5, amarelo<=10, vermelho>10; sem data, badge cinza "∞ dias".
  - IAG-43: PARSE_Listar (8195) passa a devolver `data_criacao_rfq`, `dias_aberto`, `criticidade`/`criticidade_nivel` (da urgência da RC Campo30), `status_detalhado`, `fornecedores_cotados` e `aberta`.
  - IAG-43 (front): o card .rfq-card mostra data, badge de dias colorido e selo de criticidade, com `Ordenar` por dias em aberto, criticidade ou mais recentes.
  - IAG-44: `status_detalhado` derivado no backend Listar, sem alterar schema (rascunho, em setup, convites enviados, aguardando propostas, propostas preenchidas, em aprovação, fechada, cancelada). O campo `status` cru foi mantido para compatibilidade.
  - IAG-44: KPIs no dump (`kpis`: abertas, itens_criticos, prazo_medio_dias, total) calculados sobre a mesma lista visível.
  - IAG-44 (front): alternância Lista/Kanban, filtros por status_detalhado, comprador, categoria e período, header de KPIs, histórico de RFQs fechadas com busca (respeita a visibilidade IAG-37) e botão de tela cheia (body.fs-rfq).
  - IAG-173: PARSE_Dossie (8195) expõe por proposta `campos_extras` (Campo45), `versoes` (Campo44), `moeda`, `preco_net`, `unidade` e `texto_anexo`.
  - IAG-173 (front renderProp): cards no topo (convidados, responderam, preenchimento parcial, dias em aberto, itens cotados × pedidos), tabela de status por fornecedor e botão "Ver proposta" com modal (ov_verprop) e versões anteriores.
  - IAG-173: botão de tela cheia no cabeçalho do dossiê (body.fs-dossie). A aba de negociação e o histórico de e-mails foram mantidos.
  - Regress: +6 @check (IAG-43, IAG-44 x3, IAG-44 histórico, IAG-173), todos read-only.
- **Validação / Teste:** `python regress.py --ui` => 32/32 (2x estável); `--no-write` => 20/20. SHELL-comprador/master cards=17 (sem regressão do bug das RFQs). RFQ-01..06 continuam passando. Os cards batem com a tabela (3 convidados / 2 com proposta / 2 responderam).
- **Backups / Referências:** `_revisao/backups/IAG-44-BE-8195-*`, `IAG-4344-FE-8195-*`, `IAG-173-BE-8195-*`, `IAG-173-FE-8195-*`. Screenshots em `_revisao/shots/`: `b1_rfq_cards_lista.png`, `b1_rfq_kanban.png`, `b1_propostas_tab.png`, `b1_ver_proposta.png`, `b1m_comprador_rfq_390x800.png`.
- **Pendências:** Limitações registradas: os status "em negociação" e "em seleção" não são derivados (sem sinal confiável no schema). O status "link aberto" não existe no schema, porque o portal 8474 não registra a abertura do link. "Itens pedidos × cotados" é 1 por RFQ.

### [A2: IAG-36, IAG-182, IAG-183] - NEXO: Pacote A2 (domínio da aprovação) — 2026-10-07
- **Sistema:** NEXO (aprovação de RC).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros 8784 (ações e front), 8162 (modal), 8238 (PARSE_MiniApp build_nx/exige/frames + CST_NX_FRAMES_B64) e a casca (shell_v3.html).
- **Alterações:**
  - Deploy: criado o padrão de deploy com verificação de persistência e retry por ciclos, porque o PUT do 8784 (fluxo b64 ~480KB) às vezes retorna sem persistir.
  - IAG-36: ação `CadeiaAprovacaoRC` no 8784 (guard 'qualquer', escopo verificado: solicitante, aprovador, comprador, master). Monta a cadeia a partir dos eventos da Table 21 e dos níveis de alçada da Table 5 chave 70, com status por etapa, etapa atual, 'parado_ha' e quem de fato aprovou.
  - IAG-36 (front): stepper vertical em Minhas requisições (8784 'minhas', botão 'Ver cadeia de aprovação'), no modal de análise do 8162 (nxCarregarCadeia8162) e em Minhas aprovações (8784 'aprovacoes').
  - IAG-182: ações `SalvarAusencia`, `ListarAusencia` e `CancelarAusencia` no 8784 (guard 'gestor'; eventos da Table 21 com chave 'AUSENCIA:<email>').
  - IAG-182: o aprovador efetivo é resolvido por data no leitor, sem cron, via patch em `ListarPendenciasAprovadorIndicado` (_efetivo_com_ausencia) e `PARSE_MiaHome` (_redir_ap). SalvarAusencia transfere as pendências abertas com aviso (AvisoAusenciaTransferida), e o backend barra delegado igual ao titular.
  - IAG-182 (front): nova visão 'Minha ausência' na casca para o perfil gestor (frame 'ausencia' -> 8784/adm view 'ausencia').
  - IAG-183: novo papel 'superaprovador' no build_nx (8238), em ListarPerfis/SalvarPerfil, no _nx_guard, na UI de Acessos (checkbox 'Superaprovador') e no EXPECT do regress.
  - IAG-183: ações `ListarRCsTravadas` (RCs paradas há mais de X dias, CFG:destravar_dias, padrão 3, ou de aprovador inativo/ausente) e `DestravarRC` (aprovar/reprovar/reatribuir com justificativa obrigatória; não aprova a própria demanda). SalvarConfigNexo foi estendido para destravar_dias.
  - IAG-183 (front): tela 'Destravar RCs' na casca para superaprovador e master (frame 'destravar').
  - Regress: novos @check IAG-36/182/183 (write-tests dentro do guard --no-write). EXPECT: gestor ganha 'ausencia', superaprovador ganha 'destravar' e master ganha 'ausencia'+'destravar'.
- **Validação / Teste:** `python regress.py --ui` => 26/26 (2x consecutivos, estável); `--ui --no-write` => 19/19. E2E real: IAG-36 14/14, IAG-182 10/10, IAG-183 14/14. Dados [TESTE REG] limpos nos finally.
- **Backups / Referências:** `_revisao/backups/IAG-36-*`, `IAG-182-8784-*`, `REV-SHELL3-*`. Scripts: `iag182_pend_retry.py`, `iag183_front84.py`. Screenshots em `_revisao/shots/`: `a2g_gestor_ausencia_1366x768.png`, `a2m_master_destravar_1366x768.png`, `a2g_gestor_apr_1366x768.png` (+390x800).
- **Pendências:** Limitação registrada: a Table 5 (alçada) está vazia neste ambiente. Os níveis seguintes da cadeia só aparecem quando a chave 70 tiver Campo27/29/32.

### [A1: IAG-32, IAG-40, IAG-30, IAG-33] - NEXO: Pacote A1 (domínio da RC) — 2026-10-07
- **Sistema:** NEXO (requisição de compra, RC).
- **Ambiente:** Ambiente Desk não nomeado no texto. Deploy real (PUT com retries 413) nos Maestros 8238 (PARSE_App, shell/frame) e 8784 (backend e front).
- **Alterações:**
  - IAG-32: função aninhada `_normalizar_data_br(texto)` no bloco `PARSE_App` (8238). Aceita dd/mm, dd/mm/aa, dd-mm-aaaa, "25 de outubro", amanhã, "sexta que vem" e "daqui a 3 dias"; data ambígua (05/06) leva a MIA a confirmar por extenso.
  - IAG-32: a função foi ligada em `process_submit` (normaliza `data_necessidade`) e em `mia_chat`. O form usa `type=date` nativo com min=hoje.
  - IAG-40: ações `ListarMinhasRequisicoes` (RCs do usuário agrupadas por pacote, com trilha da Table 21 e flag `pode_editar`) e `EditarRC` (só RC própria pendente; o backend rejeita RC aprovada/reprovada ou de outro usuário) no 8784.
  - IAG-40: `EditarRC` grava o histórico 'RCEditada' na Table 21, avisa o aprovador indicado ('AvisoAprovadorEdicao') e reusa a checagem de duplicidade de 30 dias.
  - IAG-40 (front): view `minhas` no 8784 com cards `.mq-card` e botão Editar. Shell: item 'Minhas requisições' para todos os perfis e frame `minhas`=`adm` (8784) no CST_NX_FRAMES_B64.
  - IAG-30: hierarquia empresa->unidade->centro guardada sem alterar schema, em eventos da Table 21 com chave `CFG:centros_custo`, JSON em chunks (Campo31, 6KB) e versão em Campo30.
  - IAG-30: ações `ImportarCentrosCusto` (master, valida colunas, dedupe, detecta inválidos) e `ListarCentrosCusto` no 8784, com aba `centros` (master) e upload CSV. No 8238, o case `listar_centros_custo` e o seletor em cascata (`cc_cascade`); sem hierarquia, o input texto é mantido.
  - IAG-30: item master 'Centros de custo' no shell. O conector ERP (8684) ficou como follow-up.
  - IAG-33: expiração configurável em `listar_rascunhos` (cfgv `rascunho_dias`, padrão 15). Form com barra de rascunhos (`rc_drafts`), auto-save com debounce de 1,5s (`salvarRascunhoAuto`) e `restaurarRascunho`. Os rascunhos ficam na Table 20 e não disparam a duplicidade de 30 dias.
  - Regress: @check novos IAG-32, IAG-40, IAG-30 e IAG-33 em `nexo-regressao/regress.py`.
- **Validação / Teste:** `python regress.py --ui` => 22/22 PASS. `_revisao/iag32_datebr.py` 25/25; o mia_chat ao vivo confirmou "05/06" por extenso. E2E real: IAG-40 13/13, IAG-30 7/7, IAG-33 (salvar/listar/retomar/isolamento/descartar, sem criar RC na Table 1). Dados [TESTE REG] limpos, com 0 resíduo nas Tables 1/20/21.
- **Backups / Referências:** `_revisao/backups/IAG-3[023]-*`, `IAG-40-*`; `_revisao/iag32_datebr.py`; `_lzss.py` (decode/compress do template do form).
- **Pendências:** IAG-33 está pendente de confirmação de produto (Rodrigo), conforme o cartão, mas foi implementada por ordem do Ronaldo. Conector ERP (8684) para centros de custo como follow-up.

### [Sem ID] - NEXO: Bug das RFQs sumidas corrigido, suíte de regressão, portais por perfil e MIA na Home — 2026-10-07
- **Sistema:** NEXO (RFQ, casca/portais e MIA).
- **Ambiente:** Ambiente Desk não nomeado no texto. Maestros 8195, 8704, 8784 e 8238; casca `_revisao/shell_v3.html`.
- **Alterações:**
  - Regra de processo: após cada task/deploy, rodar `python nexo-regressao/regress.py --ui` (18 verificações; sai com código 1 se algo quebrar).
  - Bug: os blocos `PARSE_Listar/Dossie` do 8195 ficaram estritos (patches8, 06/10), e o comprador sem vínculo de categoria recebia 0 RFQs.
  - Correção: a identidade passa a vir do ctx HMAC (PARSE_ConfigNX + CST_NX_SECRET/CST_NX_MASTERS no 8195). O master vê tudo, a restrição só vale se o master vinculou categorias ao comprador, e erro ou falta de configuração mostra tudo (fail-open).
  - Novo 8704 Sala de Comando (ação Dashboards, master-only, 5 abas).
  - 8784: LerConfigNexo/SalvarConfigNexo (flag `aprovacao_gestor` na Table 21, evento ConfigNexo; a Table 28 segue travada para escrita), ListarFornecedores/ImportarFornecedores (CSV) e MiaHome (guard nível 'qualquer', escopo por perfil, rastreio de RC, intenção de compra, fallback IA).
  - 8238: form com select "Sugerir aprovador" (só aparece com a flag ligada; lista os usuários com perfil gestor).
  - Casca `_revisao/shell_v3.html`: home = chat MIA, menu retrátil por perfil, views do 8276/8784 por item de menu e frame 'mia' para todos.
  - Ronaldo Bueno definido como master (CST_NX_MASTERS).
- **Backups / Referências:** `_revisao/backups/REV-*`; script `_revisao/fix_8195_visibilidade.py`.

### [Onda 1] - NEXO: Onda 1 (Cotação com o fornecedor) concluída, com teste E2E final — 2026-10-02
- **Sistema:** NEXO, fluxo de cotação com o fornecedor: Alçada/Aprovação (Maestro 8162), abertura de RC (Maestro 8238), RFQ/kanban/propostas/negociação (Maestro 8195) e Portal do Fornecedor.
- **Ambiente:** Maestros 8162, 8238 e 8195. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - IAG-39 (8162): adicionado o objeto `MSG_RC` centralizado e a função `toastMsg()`, chamados em `decidir()` após sucesso, com os títulos "Requisição de compras aprovada" e "reprovada" (com o motivo quando reprovada). Os títulos de criação e atualização da RC (8238) já existiam.
  - IAG-29 (8238): o campo "Número de cotações" foi removido do template HTML (LZSS), e o label de "Justificativa" passou a "(opcional)", sem `required`.
  - IAG-29 (8238): a validação de backend (`PARSE_App`) não exige mais `justificativa` na abertura de RC, só na condição `urg/need/cc`. A validação do cadastro de fornecedor (`process_supplier`) continua exigindo justificativa, fora do escopo da tarefa.
  - IAG-179 (8162): criada a ação `ListarRegistros` (`CASE_ListarRegistros`/`PARSE_ListarRegistros`), com botão "Atualizar" e timestamp "Atualizado às HH:MM:SS". A causa raiz era `carregarChamados()` ler o placeholder estático `{{HTTP_Lista_Registros.RESPONSE_BODY}}`, injetado só na renderização do HTML e nunca via AJAX.
  - IAG-179 (8162): no primeiro deploy o bloco novo ficou como filho direto de `TRUE_Existe_Tipo_de_Acao`, não executava e caía sempre no `500-FALSE` final. Um segundo deploy o moveu para filho de `HTTP_Registros_RC`, onde ficam todos os outros `CASE_`.
  - IAG-179 (8195): a topbar, que já tinha botão "Atualizar" via `boot()`, ganhou timestamp. O dossiê aberto (modal) ganhou botão "Atualizar" e timestamp, cobrindo Propostas e Negociação sem fechar o modal; `atualizarDossie()` reaproveita `abrirDossie()`.
- **Validação / Teste:**
  - IAG-29: o `submit` real do 8238 exige sessão do Portal do Solicitante (SSO), e a chamada direta ao webhook devolve "Este conteúdo deve ser acessado pelo Portal do Solicitante" (segurança esperada, não bug). O teste usou validação estática do HTML publicado, execução isolada da regra de negócio e gravação direta na Table 1.
  - Teste E2E final da Onda 1 (`_onda1_teste_e2e_final.py`): RC criada sem número de cotações nem justificativa, aprovada via 8162 com toast, `ListarRegistros` trazendo a RC sem reload, RFQ gerada, `Listar`/`Dossie` do 8195 funcionando, fornecedor com categoria "TI" e CNPJ encontrado por busca estruturada e convidado, dossiê com requisitante e aprovador gestor no cabeçalho, proposta enviada pelo Portal do Fornecedor, mapa comparativo gerado e cotação aprovada. Resultado: `True` nos 15 critérios verificados.
  - Os dados de teste foram limpos, com 0 resíduos confirmados em todas as tabelas e termos de busca usados na sessão.
  - As 9 tarefas da Onda 1 estão concluídas e testadas E2E: IAG-39, IAG-180, IAG-29, IAG-179, IAG-42, IAG-172, IAG-46, IAG-171, IAG-181.
- **Backups / Referências:** `backups/IAG-39-P1-8162-*`, `backups/IAG-29-P1-8238-*`, `backups/IAG-179-P1-8162-*`, `IAG-179-P1b-8162-*` (correção da árvore) e `backups/IAG-179-P3-8195-*`. Script de teste: `_onda1_teste_e2e_final.py`.
- **Pendências:** o próximo passo é a Onda 2 (Aprovação e visibilidade), a partir da IAG-38 (Central de controle: comprador ↔ categoria e time), sem dependências pendentes.

### [IAG-181] - NEXO: Busca de fornecedor por categoria e CNPJ no convite — 2026-10-02
- **Sistema:** NEXO, convite de fornecedores da RFQ (front-end no Maestro 8195, backend no Maestro 8451).
- **Ambiente:** Maestros 8451 e 8195; a página publicada foi conferida ao vivo. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - A entidade nativa `Clientes` do Desk não tem campo de categoria (confirmado em `references/api-oficial.md`). Sem migração de schema, a categoria passou a ser guardada no campo `Observacoes`, no formato `"Categoria: <texto>"` numa linha dedicada. O CNPJ usa o campo nativo `Cnpj`, normalizado para só dígitos nos dois lados da comparação.
  - 8451: nova ação `Buscar Fornecedor Cadastro`, busca determinística (sem IA) em `Clientes` por categoria (contém), nome fantasia/razão social (contém) ou CNPJ (exato, normalizado), combinados como filtro AND. Retorna `categoria`, `homologado` (S/N, de `Fornecedor`) e `ultimaParticipacao` (maior `Campo36` em `RFQ_Fornecedores`/Table 6), e devolve erro explícito se nenhum filtro for informado.
  - 8451: nova ação `Consultar CNPJ Cadastro`, que recebe um CNPJ de 14 dígitos e retorna `encontrado`/`nome`/`razaoSocial`/`email` se já cadastrado. As duas ações são aditivas, sem alterar blocos existentes.
  - 8195 (`PARSE_Page_Html`, `renderForn()`): novo bloco "Buscar fornecedor cadastrado" acima da busca por IA, com os campos categoria (pré-preenchido com `DOS.rfq.categoria`, editável), nome fantasia/razão social e CNPJ, e botão "Buscar".
  - 8195: o campo CNPJ chama `consultarCnpjCadastro()` no blur ao atingir 14 dígitos, mostra a prévia "Já cadastrado: <nome> — <razão social> · <email>" ou aviso de não encontrado, e preenche o nome só se estiver vazio.
  - 8195: `buscarFornecedorCadastro()` reaproveita `renderSugestoes()`/`SUGS`/`convidarSugeridos()`, mapeando o resultado para `tipo:'homologado'`, de modo que os 3 modos de busca (IA automática, IA livre, cadastro estruturado) usam um único fluxo de marcar e convidar.
  - 8195: `renderSugestoes()` passou a exibir categoria, homologado e última participação apenas quando o campo existe; os resultados da IA continuam exibidos como antes.
- **Validação / Teste:**
  - `node --check` no JS extraído do HTML final, sem erros, antes do deploy.
  - Teste E2E (`_iag181_p4_teste_e2e.py`): página ao vivo servindo o HTML/JS novo, cliente de teste criado com categoria "TI" e CNPJ, RC "TI" criada e aprovada, RFQ gerada, busca por categoria e por CNPJ encontraram o fornecedor de teste, e convite enviado por `convidarSugeridos`. Resultado final: True. Dados limpos, com 0 linhas residuais.
  - Critérios "Pronto quando" confirmados: a busca por categoria lista os fornecedores (`achou_por_categoria`/`achou_por_categoria_TI`: true, nos 2 testes), e informar o CNPJ preenche o nome (`Consultar CNPJ Cadastro` retornou nome, razão social e email corretos).
- **Backups / Referências:** `backups/IAG-181-P1-8451-*` (backend, 2 ações novas) e `backups/IAG-181-P3-8195-*` (front-end, bloco de busca estruturada). Referências: `references/api-oficial.md` e o script `_iag181_p4_teste_e2e.py`.
- **Pendências:** com esta tarefa a Onda 1 foi finalizada, e o próximo passo é a Onda 2, a partir da IAG-38. Observação herdada registrada no texto: não havia registro de execução para IAG-39, IAG-29 e IAG-179, e recomendava-se confirmar com a equipe se foram feitas em outra frente.

### [IAG-171] - NEXO: Navegação e cabeçalho do fluxo da RFQ — 2026-09-30
- **Sistema:** NEXO, fluxo da RFQ (Maestro 8195).
- **Ambiente:** Maestro 8195; o front-end foi conferido na página real publicada (mesma URL do iframe do Space). O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - Mapeamento do schema da RFQ (tabela 26): `Campo43` ("Aprovador") é sobrescrito pelo `AprovarCotacao` com o aprovador de compras, enquanto `Campo51` ("Aprovadorrc") é gravado uma única vez na criação da RFQ. `Campo51` passou a ser a fonte do aprovador gestor e `Campo43` a do aprovador de compras.
  - `PARSE_Dossie` passou a expor `requisitante` (Campo34), `aprovador_gestor` (Campo51) e `aprovador_compras` (Campo43), além dos demais campos da RC: código do item, unidade, moeda, categoria, centro de custo, data da solicitação, condição de pagamento, prazo de entrega, justificativa e observações.
  - `PARSE_Page_Html` reescrito, com abas renomeadas e reordenadas: RC (ex-Resumo) → RFQ (nova) → Fornecedores → Mapa → Propostas → Seleção (ex-OC/ERP). "Mapa" e "Propostas" usam o mesmo conteúdo já testado (`renderProp()`).
  - `function tab()` virou navegação sequencial (`ETAPAS_ORDEM=['rc','rfq','forn','mapa','prop','oc']`), com `etapaAnterior()`/`etapaProximo()` e botões no rodapé de cada etapa ("Anterior" desabilitado na primeira, texto "Concluído" na última).
  - O cabeçalho (`d_meta`) mostra requisitante, aprovador gestor e aprovador de compras com ícones diferentes; o aprovador de compras só aparece depois de aprovada a cotação.
  - Os Insights de IA deixaram de ser uma aba no menu e foram para dentro da aba Mapa, via `renderMapaTab()`, que reaproveita o DOM de `renderInsights()`.
- **Validação / Teste:**
  - `node --check` no JS extraído, sem erros, e todos os `id=` referenciados via `el()` existem no HTML.
  - Teste E2E: RC com requisitante, aprovada por um aprovador gestor, fornecedor convidado, proposta enviada e cotação aprovada por outro aprovador de compras. O `Dossie` retornou as 3 pessoas certas ao mesmo tempo, cada uma da fonte certa. `RESULTADO: True`.
  - Na página publicada estavam presentes o marcador de deploy, as abas RC/RFQ/Seleção, os botões Anterior/Próximo e os Insights fora do menu principal.
  - Dados de teste limpos, com 0 linhas residuais em 7 tabelas (1, 6, 7, 10, 11, 25, 26).
- **Backups / Referências:** `backups/IAG171-P1-8195-*` (Dossie, 3 pessoas) e `backups/IAG171-P2-8195-*` (front-end, stepper navegável).

### [IAG-46] - Portal do Fornecedor: Formulário do fornecedor em planilha — 2026-09-30
- **Sistema:** NEXO, Portal do Fornecedor (Maestro 8474).
- **Ambiente:** Maestro 8474; o HTML publicado foi conferido ao vivo. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - `PARSE_Enviar` passou a aceitar `itens_json` (array de `{chaveRFQItem, campo:valor,...}`), permitindo envio parcial: linhas em branco não bloqueiam o envio e ficam marcadas como `itens_nao_cotados`.
  - Os dados ficam no `Campo45` (Campos Extras) no formato `{itens:{chaveRFQItem:{...}}, itens_cotados:[...], itens_nao_cotados:[...], cabecalho:{...}}`. O `Status` (Campo33) grava `"Parcial"` quando há itens não cotados e `"Enviada"` caso contrário; sem `itens_json`, o comportamento antigo é mantido.
  - Bug corrigido na própria implementação: o truncamento `[:4000]` do `Campo45` cortava o JSON no meio de uma string (erro `Unterminated string` com 100 itens). Um teste isolado mostrou que um campo texto da Tables API aceita até 100.000 caracteres, e o limite passou para `[:120000]`.
  - `PARSE_Page_Html` reescrito: o indicador de urgência foi removido da página.
  - Cabeçalho com condição de pagamento em lista suspensa (opções do Setup, IAG-172), anexo, observações e "Responder até" somente leitura.
  - Tabela tipo planilha com 1 linha por item do pacote (`itens_pacote`) e colunas de `setup_rfq`/`campos_extras_config`, com fallback para as 4 colunas padrão (preço unitário, moeda, prazo de entrega, NCM). "Necessário até" é somente leitura por linha.
  - Navegação por teclado (Tab avança e recua entre células; Enter e as setas para cima e para baixo movem na vertical) e colagem do Excel em formato TSV, distribuída pelas linhas e colunas seguintes.
  - Segundo bug corrigido durante o teste E2E: `PARSE_Carregar` buscava o snapshot do Setup com `Campo26 == out["rfq"]` (código do pacote), mas o snapshot é gravado por item (`Campo26 = RFQ-{bc}-01`), e `setup_rfq` vinha sempre vazio. A busca agora aceita o pacote ou qualquer item com o prefixo do pacote.
- **Validação / Teste:**
  - `node --check` no JS extraído, sem erros, e checagem automatizada de que todos os `id=` referenciados via `el()` existem no HTML.
  - Teste de payload com 100 itens: 100 linhas de RFQ no mesmo pacote, 1 convite e 1 proposta cotando todos. Os 100 de 100 itens foram gravados integralmente, com cerca de 25KB de payload, sem estourar o limite da Tables API.
  - Teste E2E com 25 itens (5 cotados, 20 em branco): RC aprovada, Setup com 2 colunas customizadas (preço unitário, prazo de entrega), fornecedor convidado, portal com `itens_pacote` (25 itens) e `setup_rfq` corretos. A proposta gravada ficou com `Status="Parcial"`, `itens_cotados=5` e `itens_nao_cotados=20`. `RESULTADO: True`.
  - A ausência de urgência foi confirmada no HTML publicado (`v_urg`/`urgência` ausentes).
  - Dados de teste de todas as rodadas limpos, com 0 linhas residuais em 6 tabelas (1, 6, 7, 10, 25, 26).
- **Backups / Referências:** `backups/IAG46-P1-8474-*` (backend, envio por item), `backups/IAG46-P2-8474-*` (correção do limite de truncamento), `backups/IAG46-P3-8474-*` (front-end, planilha) e `backups/IAG46-P4-8474-*` (correção da leitura do snapshot do Setup).
- **Pendências:** o Mapa Comparativo por item (linha = item, coluna = fornecedor) continua comparando por proposta inteira. Esse trabalho é escopo da IAG-174, ainda não feita; a IAG-46 já grava `itens_cotados` por proposta.

### [BUG N-itens] - NEXO: Correção de N itens 100% concluída nos 5 Maestros — 2026-09-30
- **Sistema:** NEXO, fluxo de RC → RFQ → convite → proposta → mapa → aprovação → OC.
- **Ambiente:** Maestros 8162, 8195, 8451, 8474 e 8495. Houve recuperação de dados reais de produção (pacote `PAC-4B92BC3119774040`).
- **Alterações:**
  - Andamento: 5 de 5 Maestros corrigidos e testados ponta a ponta.
  - Última causa raiz (8495): `PARSE_Mapa`, `PARSE_AprovarCotacao`, `PARSE_EmpacotarOC`, `PARSE_AvancarRodadaNegociacao` e `PARSE_InsightsNegociacao` buscavam a proposta (tabela 7) com `Campo26 == chaveRFQ`, mas a proposta é gravada com `Campo26` igual ao código do pacote. O Mapa Comparativo retornava "nenhuma proposta recebida" mesmo havendo propostas. Nos 5 blocos, o pacote passou a ser extraído por regex de `chaveRFQ`, e a busca aceita `Campo26 == item` ou `Campo26 == pacote`.
  - 8162, `PARSE_Aprovar_RC`: aprova todos os itens do pacote juntos e gera 1 RFQ por item; foi corrigida a referência à tabela bloqueada (INCIDENTE-000003) e adicionado o snapshot por item.
  - 8195, `PARSE_GerarRFQ`: mesmo tratamento no botão manual "Gerar RFQ".
  - 8451, `PARSE_Provisionar_Fornecedor`: o convite é gravado com o código do pacote, então 1 token serve para todos os itens; o e-mail lista todos os itens quando há mais de 1.
  - 8474, `PARSE_Carregar`: lista todos os itens do pacote (`itens_pacote`).
  - 8495, `PARSE_AprovarCotacao` e `PARSE_EmpacotarOC`: propagam a aprovação e a OC para todas as linhas de RFQ do pacote (1 OC por item, mesma proposta vencedora).
  - Recuperação em produção: o pacote `PAC-4B92BC3119774040` (notebook, mouse, teclado), que tinha 2 de 3 itens travados em "Aberto" havia dias, ficou com os 3 itens "Aprovado" e as RFQs `-01`, `-02` e `-03` na tabela 26.
- **Validação / Teste:**
  - Teste E2E final: RC com 2 itens no mesmo pacote, aprovada via 8162 só com a chave do item -01 (ambos aprovados, ambas as RFQs geradas com snapshot), convite via 8451 com 1 token para o pacote, proposta via 8474 (`enviar_proposta`), `MapaComparativo` (8495) encontrando a proposta, `AprovarCotacao` aprovado e `EmpacotarOC` chamado.
  - A tabela 26 mostrou as duas RFQs do pacote em "Cotação Aprovada", e a tabela 11 mostrou duas OCs, uma por item, com item e quantidade corretos. `RESULTADO FINAL: True`.
  - Dados de todas as rodadas limpos, com 0 linhas residuais nas 7 tabelas (1, 6, 7, 10, 11, 25, 26).
- **Backups / Referências:** `backups/BUGN-P1-8162-*` até `backups/BUGN-P8-8495-*` (8 conjuntos de backup, um por correção aplicada).
- **Pendências:**
  - O Mapa comparativo por item (pedido pela IAG-174) não foi implementado; o Mapa continua comparando por proposta inteira.
  - A OC continua sendo 1 por item, por decisão deliberada, para não invadir o desenho ainda não feito da IAG-175/178.
  - `PARSE_Reprovar_RC`/`PARSE_SLA_Escalonar` (8162) e `PARSE_Listar`/`PARSE_Dossie` (8195) ainda não replicam a lógica de pacote. Não bloqueiam o caminho crítico testado.
  - Próximo passo: retomar a IAG-46 (formulário do fornecedor em planilha com envio parcial).

### [BUG N-itens] - Portal do Fornecedor: 8474 corrigido, 4 de 5 Maestros concluídos — 2026-09-30
- **Sistema:** NEXO, Portal do Fornecedor (Maestro 8474), dentro da correção de N itens.
- **Ambiente:** Maestro 8474; o teste também usou os Maestros 8162 e 8451. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - Andamento: 4 de 5 Maestros corrigidos e testados (8162, 8195, 8451, 8474).
  - `PARSE_Carregar` (8474) passou a buscar todos os itens do pacote, usando `out["rfq"]` (já é o código do pacote, graças à correção do 8451), com `Campo27 == pacote OR Campo27 startswith pacote + "-"`.
  - Nova chave na resposta, `itens_pacote`: array JSON com `chaveRFQItem`/`item`/`qtd`/`unidade`/`codigoItem`/`dataNecessidade` de cada item.
  - Os campos antigos (`item`/`qtd`/`urgencia`/`data_necessidade`) continuam preenchidos com os dados do primeiro item, por retrocompatibilidade.
- **Validação / Teste:** teste E2E com RC de 3 itens no mesmo pacote, aprovada só com a chave do item -01 (8162), fornecedor convidado pela RFQ do item -01 (8451) e `PARSE_Carregar` chamado com o token do convite. Retornou os 3 itens do pacote, cada um com `chaveRFQItem`, nome e quantidade certos. `RESULTADO: True`. Dados limpos, com 0 resíduos.
- **Backups / Referências:** `backups/BUGN-P5-8474-*`.
- **Pendências:** falta o Maestro 8495 (mapa comparativo, aprovação de cotação, empacotar OC), o mais complexo.

### [BUG N-itens] - NEXO: Convite (8451) corrigido e lacuna de snapshot no 8162 fechada — 2026-09-30
- **Sistema:** NEXO, convite de fornecedores (Maestro 8451) e Alçada (Maestro 8162), dentro da correção de N itens.
- **Ambiente:** Maestros 8451 e 8162. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - Andamento: 3 de 5 Maestros corrigidos (8162 e 8195 já concluídos antes).
  - Decisão de design: `RFQ_Fornecedores.Campo26` (tabela 6) passa a gravar o código do pacote de RFQ (`RFQ-{bc}`, sem sufixo `-NN`), de modo que 1 convite/token por fornecedor serve para todos os itens do pacote, modelo já pressuposto pela IAG-46/IAG-172.
  - `PARSE_Aprovar_RC` (8162) criava a RFQ sem gerar snapshot (IAG-42/IAG-172), ao contrário do `PARSE_GerarRFQ` (8195). Agora cada item do pacote aprovado via 8162 recebe seu snapshot individual (config e setup default), com a mesma lógica do 8195.
  - `PARSE_Provisionar_Fornecedor` (8451): `chave_rfq_item` continua sendo usada para buscar o snapshot, que é gravado por item.
  - `PARSE_Provisionar_Fornecedor` (8451): `chave_rfq` passa a ser o código do pacote (extraído por regex do item), usado na verificação de convite duplicado (agora por pacote), na gravação em `RFQ_Fornecedores.Campo26` e no texto do e-mail.
  - O e-mail, quando o pacote tem mais de 1 item, monta uma lista `<ul><li>item (Qtd X)</li>...</ul>` com todos os itens.
- **Validação / Teste:** teste E2E com RC de 2 itens no mesmo pacote, aprovada só com a chave do item -01. Foram gerados 2 snapshots (1 por item), o convite pela RFQ do item -01 gravou em `RFQ_Fornecedores.Campo26` exatamente o código do pacote (`RFQ-{bc}`), e a lógica de listar itens no e-mail (`itens_pacote_txt`) foi confirmada lendo o código gravado no Maestro. Dados limpos depois.
- **Backups / Referências:** `backups/BUGN-P3-8451-*` (versão inicial, substituída), `backups/BUGN-P3v2-8451-*` (versão corrigida final) e `backups/BUGN-P4-8162-*` (correção do snapshot faltante).
- **Pendências:**
  - 8474 (portal): `PARSE_Carregar` ainda carrega 1 item só e precisa listar todos os itens do pacote pelo token do convite; é o ponto que a IAG-46 consome.
  - 8495 (mapa/aprovação/OC): `PARSE_Mapa`, `PARSE_AprovarCotacao` e `PARSE_EmpacotarOC` ainda operam sobre 1 RFQ = 1 item.
  - 8162: `PARSE_Reprovar_RC`/`PARSE_SLA_Escalonar` ainda não replicam a lógica de pacote.
  - 8195: `PARSE_Listar`/`PARSE_Dossie` ainda não agrupam visualmente por pacote no front.

### [BUG N-itens] - NEXO: Correção em andamento, 8162 e 8195 concluídos — 2026-09-30
- **Sistema:** NEXO, fluxo de RC e RFQ com N itens por solicitação (Maestros 8238, 8162 e 8195).
- **Ambiente:** Maestros 8162 e 8195 corrigidos; 8238 analisado. Havia dano real confirmado em produção.
- **Alterações:**
  - Andamento: 8162 e 8195 concluídos; restante pendente.
  - Diagnóstico: a criação de RC (8238, `process_submit()`) já suportava N itens (`pac = "PAC-" + bc`, até 30 itens, gravando `Campo52`, Nº do Pacote, em cada linha `RC-{bc}-01`, `-02`, `-03`...). O bug estava nos pontos seguintes (alçada, geração de RFQ, convite, portal, operações), que tratavam cada linha isoladamente.
  - Dano em produção: no pacote `PAC-4B92BC3119774040` (Notebook HP EliteBook, mouse, teclado), só o item -01 tinha sido aprovado com RFQ gerada; -02 e -03 estavam travados em "Aberto" havia dias.
  - Modelo de correção: `Campo52` (RC) é a chave de agrupamento; na RFQ (tabela 26) o pacote é extraído por regex do `Campo27` (`^(RFQ-.+)-(\d{2})$`). Sem mudança de schema, e RC/RFQ sem pacote se comportam como antes.
  - `PARSE_Aprovar_RC` (8162): aprovar 1 item aprova todos os itens do pacote e gera 1 RFQ por item. Também foi corrigida a referência a `TablesMaestro3` (bloqueada, INCIDENTE-000003), trocada por `TablesMaestro26`.
  - Recuperação do dano: chamar `Aprovar` com a chave do item -02 aprovou os 3 itens do pacote real e gerou as RFQs -02/-03 (`RC-4B92BC3119774040-01/-02/-03` todas "Aprovado", `RFQ-...-01/-02/-03` todas na tabela 26).
  - `PARSE_GerarRFQ` (8195): ao receber a chave de 1 item, expande para todos os itens do pacote e gera 1 RFQ por item, com snapshot IAG-42/IAG-172 cada, pulando as que já existem.
- **Validação / Teste:** teste E2E com RC de 3 itens no mesmo pacote (no formato do 8238), aprovada só com a chave do item -01. Os 3 itens foram aprovados e as 3 RFQs geradas, cada uma com o `ChaveRC`/`Item` certo. `RESULTADO: True`. Dados de teste limpos depois.
- **Backups / Referências:** `backups/BUGN-P1-8162-*` e `backups/BUGN-P2-8195-*`.
- **Pendências:**
  - `PARSE_Reprovar_RC`, `PARSE_SLA_Escalonar` e `PARSE_Montar_Prompt_Alcada` (8162) ainda tratam item isolado.
  - `PARSE_Listar`/`PARSE_Dossie` (8195) ainda listam RC/RFQ item a item, sem agrupar por pacote no front.
  - 8451 (convite): `PARSE_Provisionar_Fornecedor` ainda convida para 1 item só.
  - 8474 (portal): já tem o Setup por RFQ (IAG-172), mas ainda lista só 1 item.
  - 8495 (mapa/aprovação/OC): `PARSE_Mapa`, `PARSE_AprovarCotacao`, `PARSE_EmpacotarOC` e outros ainda operam sobre 1 RFQ = 1 item; é pré-requisito da IAG-174 e da IAG-175.
  - O pacote de teste antigo `PAC-TESTEPACK1786380` (2 itens, de sessão anterior) não foi tocado nem limpo, por decisão de não mexer em dados de outra sessão.
  - Depois de tudo corrigido, retomar a IAG-46.

### [IAG-172] - NEXO: Tela de Setup da RFQ — 2026-09-30
- **Sistema:** NEXO, RFQ (Maestro 8195) e Portal do Fornecedor (Maestro 8474).
- **Ambiente:** Maestros 8195 e 8474; tabela nova `Nexo_RFQ_SetupTemplates` (chave `000027`, ID 8756). A página ao vivo foi conferida. O texto não nomeia o ambiente (HMG ou produção).
- **Alterações:**
  - Criada a tabela `Nexo_RFQ_SetupTemplates` (chave `000027`, ID 8756) como tabela nova, operação segura diferente da edição de schema que causou o INCIDENTE-000003. Schema: Campo26=Nome, Campo27=Categoria, Campo28=Setup(JSON), Campo29=Ativo, Campo30=CriadoEm.
  - O Setup por RFQ fica no snapshot já existente da IAG-42 (tabela 000025), sob a chave nova `"setup"`, no formato `{modelo_base, cabecalho:[...], colunas:[...], variar_por_fornecedor}`. Os 4 modelos-base (Material, Serviço fixo, Serviço por hora, Recorrente) são presets no JS do front.
  - 8195: `PARSE_GerarRFQ` inicializa um `setup` default no snapshot, com fallback nos campos extras globais do Portal (`Config_RFQ.Campo33`).
  - 8195: 3 ações novas, `SalvarSetupRFQ`, `SalvarTemplateSetup` (grava na tabela 27) e `ListarTemplatesSetup`, no padrão `CASE_X`+`PARSE_X` filhos de `TRUE_Existe_Tipo_de_Acao`, sem alterar blocos existentes.
  - 8195 (`PARSE_Page_Html`): modal `#ov_setup` com escolha de modelo-base, lista editável de campos de cabeçalho e colunas por linha, seleção de template salvo e opção de salvar como template.
  - 8195: `gerarRFQ()` abre o Setup logo após gerar a RFQ, antes do convite de fornecedores, e o dossiê ganhou o botão "Setup do formulário" para reabrir e editar.
  - 8474: `PARSE_Carregar`, `PARSE_Enviar` e `PARSE_Portal_Proposta` liam `TablesMaestro3` (bloqueada pelo INCIDENTE-000003) em vez de `TablesMaestro26`; corrigido por substituição textual nos 3 blocos. A causa foi a reescrita de blocos na migração de 29/09.
  - 8474: `PARSE_Carregar` passou a ler o setup do snapshot (tabela 25) com prioridade, caindo no `Campo33` global só se a RFQ não tiver setup.
  - Regra de arquitetura confirmada: `IF_Existe_Tipo_de_Acao` e seus ramos `TRUE_`/`FALSE_` não executam Python; só um `CASE_`/`PARSE_` filho novo na árvore executa.
- **Validação / Teste:**
  - `node --check` no JS extraído, sem erros; checagem automatizada dos `id=` referenciados via `el()`, com 0 faltando; página ao vivo servindo a versão nova.
  - Teste E2E (`_iag172_teste_e2e_completo.py`): RFQ-A com setup "serviço por hora" salvo (`SalvarSetupRFQ`) e salvo como template (`SalvarTemplateSetup`), RFQ-B criada com o template aplicado, fornecedor convidado e `PARSE_Carregar` do 8474 chamado com o token real. Retornou as 4 colunas do template (Valor-hora Júnior/Pleno/Sênior, Horas Estimadas), confirmadas como da RFQ-B. Resultado final: True.
  - Dados limpos, com 0 linhas residuais em todas as tabelas.
- **Backups / Referências:** `packaging/backups/IAG-172-P1-8195-*` (snapshot default), `IAG-172-P2-8195-*` (3 ações novas), `IAG-172-P3-8195-*` (front), `IAG-172-P4-8474-*` (setup por RFQ no Portal) e `FIX-8474-TABELA3-*` (correção da tabela bloqueada). Script: `_iag172_teste_e2e_completo.py`.
- **Pendências:**
  - A IAG-46 (formulário do fornecedor em planilha, com envio parcial) ainda não foi feita e vai consumir o `setup_rfq`/`campos_extras_config`.
  - O Portal do Fornecedor (8474) ainda renderiza os campos extras de forma genérica, não em planilha; isso é escopo da IAG-46.
  - Recomenda-se um teste manual pela UI real (clicar em "Gerar RFQ" no 8195 e ver o modal de Setup abrir), porque todos os testes foram por chamada direta ao webhook.

### [IAG-42] - NEXO Compras (RFQ): Regressão crítica corrigida, `SalvarConfigRFQ` ausente no 8495 — 2026-09-30
- **Sistema:** NEXO Compras (RFQ), configuração por RFQ (prazos, pesos, regras de negócio e snapshot de config).
- **Ambiente:** Maestro 8495 (backend), com a tela de Configuração do Maestro 8195 (`#ov_cfg`) e leitura de snapshot também no 8451. O texto não nomeia o ambiente; os testes foram feitos com chamada direta ao webhook.
- **Alterações:**
  - Constatado que a ação `SalvarConfigRFQ`, chamada pelo modal de Configuração do 8195 (`#ov_cfg`), não existia mais no fluxo do 8495 (nenhum `CASE_SalvarConfigRFQ`). O salvamento falhava em silêncio, caindo no ramo padrão "backend RFQ Operacoes...".
  - Causa provável registrada: a reescrita de blocos do 8495 na migração da tabela 26 (INCIDENTE-000003, 29/09) partiu de uma versão de fluxo anterior à implementação completa da IAG-42/IAG-180.
  - Adicionados os blocos novos `CASE_SalvarConfigRFQ` e `PARSE_SalvarConfigRFQ`, filhos de `TRUE_Existe_Tipo_de_Acao`, no mesmo nível dos outros `CASE_`. A correção é aditiva: nenhum bloco existente foi alterado, conforme trava que compara bloco a bloco com o original.
  - A gravação é feita por upsert na única linha de `Config_RFQ` (Table 000008, Chave 81), com o mesmo mapeamento de campos do `_snap_to_cfg` (Campo1=prazo_resposta, Campo2=min_cotacoes, Campo3-5=pesos, Campo6-7=fup, Campo8=peso_historico, Campo9=prazo_max_entrega, Campo10=peso_qualidade, Campo27-31=erp/ia/pagamento/regras, Campo37-38=erp avançado).
  - Com a correção, a IAG-42 foi considerada completa: grava o snapshot na criação da RFQ (8195), lê o snapshot com fallback para o global no 8495 e no 8451, e a tela de configuração volta a salvar.
- **Validação / Teste:** Antes da correção, um teste real confirmou que `SalvarConfigRFQ` com `prazo_max_entrega` não alterava a Table 000008. No teste E2E após a correção, `prazo_max_entrega=7` foi gravado na Table 8 (`Campo9=7`). Em seguida, a RFQ criada gravou `7` no snapshot. Depois a config global foi alterada para `99`, e o `MapaComparativo` usou `prazo_max_entrega=7` do snapshot, avaliando `conforme_prazo=False` para uma proposta de prazo 10. A config global foi restaurada (`Campo9=0`) e os dados de teste foram limpos, com 0 linhas restantes confirmadas.
- **Backups / Referências:** Script `_fix_salvarconfigrfq.py`. Backup `backups/FIX-SALVARCONFIGRFQ-8495-*`.
- **Pendências:** Recomenda-se um teste manual pela UI real (modal de Configuração no 8195 ao vivo), porque todos os testes da sessão foram feitos por chamada direta ao webhook.

### [IAG-180] - NEXO Compras (RFQ): Fase 2 (parte B) concluída, captura de resposta por e-mail na Timeline — 2026-09-30
- **Sistema:** NEXO Compras (RFQ), comunicação por e-mail com fornecedores.
- **Ambiente:** Produção (fluxo real em produção), Maestro 8495. TokenEmail de captura `iagentics.8495.EHY65WzBa5iMJRY@desk.ms`.
- **Alterações:**
  - Constatado que o `reply-to` no envio de negociação (`PARSE_EnviarNegociacao`/`HTTP_Email_Negociacao`), registrado como implementado em 28/09 (`_iag42_p5_8495.py`), não estava no fluxo real em produção, provavelmente perdido na reescrita da migração da IAG-42/tabela 26 (29/09). Foi reimplementado.
  - Registrada uma armadilha nova da plataforma: o próprio nó de um `IF` (`FALSE_Existe_Tipo_de_Acao`/`TRUE_...`) funciona como "return" estático e nunca executa Python, mesmo com a diretiva `#python,resultado!` no `jsonata`, embora o trace (`Logs/lista`) mostre `"500-FALSE"`. A solução é adicionar um bloco novo como filho desse nó na `tree`. A regra deve ser registrada em `knowledge/fluxo-completo-rfq-testado.md`.
  - `BEGIN_init.response_model` ganhou 4 campos novos (`from`/`to`/`subject`/`body`), de forma aditiva.
  - `FALSE_Existe_Tipo_de_Acao` foi mantido 100% intacto (return estático original).
  - Novo bloco `PARSE_EmailEntrada`, filho de `FALSE_Existe_Tipo_de_Acao` na tree: se houver `from`, extrai a chave da RFQ do marcador `[rfq-<CHAVE>]` no assunto ou, na falta dele, casa pelo e-mail do fornecedor em `RFQ_Fornecedores` (Campo32). Grava na Timeline (`TablesMaestro10`, `Campo29="resposta"`).
  - `PARSE_EnviarNegociacao` passou a prefixar o assunto com `[rfq-<CHAVE>]` e a expor `replyTo` (TokenEmail `iagentics.8495.EHY65WzBa5iMJRY@desk.ms`) no `out`. `HTTP_Email_Negociacao` ganhou o header `reply-to` correspondente.
  - Com isso, os dois critérios "Pronto quando" da IAG-180 foram atendidos: a instrução em todo e-mail ao fornecedor (fase 1, 28/09) e a chegada da resposta ao histórico da RFQ (fase 2).
- **Validação / Teste:** O E2E completo (RC, aprovação, RFQ, convite, proposta, mapa, aprovação, OC) rodou sem regressão. A captura via marcador `[rfq-CHAVE]` retornou `{"ok":"S","vinculado":"S"}` e gravou o evento na Timeline com o corpo da mensagem. A captura via fallback (e-mail do fornecedor, sem marcador) teve o mesmo resultado positivo. Na regressão, `acao:"Ping"` roteou como antes por `TRUE_Existe_Tipo_de_Acao`, e a chamada vazia devolveu `{"msg":"backend RFQ Operacoes - use o MiniApp comprAI","pass":true}`, idêntico ao comportamento anterior (resposta idêntica byte a byte). Os dados de teste foram limpos, com 0 linhas restantes confirmadas em todas as tabelas envolvidas.
- **Backups / Referências:** Scripts `_iag180_p2_implementar_v2.py` (definitivo, idempotente, com dry-run/--apply, backups e travas), `_iag180_p2_teste_real.py`, `_iag180_p2_teste_regressao.py` e `_iag180_p2_limpar_teste.py`. Os scripts de diagnóstico intermediários (`_iag180_p2_diag_deploy*.py`, `_iag180_p2_investigar*.py`, `_iag180_p2_ver_*.py`) podem ser removidos. Backups pré-deploy `backups/IAG-180-P2-8495-*` e `backups/IAG-180-P2-V2-8495-*`.
- **Pendências:** O teste usou simulação HTTP direta do payload que o Desk envia no disparo por e-mail de entrada. Ainda falta testar com uma resposta de e-mail real ponta a ponta (enviar e-mail de negociação real, o fornecedor responder e confirmar a captura automática) antes de considerar 100% em produção.

### [INCIDENTE-000003] - NEXO Compras (RFQ): Migração para tabela nova (008731 UI) e tabela 000026, resolvido — 2026-09-29
- **Sistema:** NEXO Compras (RFQ), tabela de RFQs (Nexo_RFQ_Compras).
- **Ambiente:** Via de produção (webhook interno com token de Cron). Maestros 8195, 8495 e 008731. Tabelas 000003 e 000026.
- **Alterações:**
  - Confirmado que o bloqueio de acesso direto à Table 000003 (Nexo_RFQ_Compras), iniciado na edição de schema da IAG-42, também afetava a via de produção: `Listar` no 8195 retornava `rfqs: []` com os 12 registros intactos.
  - Criada a tabela nova `Nexo_RFQ_Compras_v2` (Chave `000026`, ID `26`), com schema idêntico ao original pré-incidente (28 colunas, Campo26-53).
  - Extraídos os 12 registros da Table 3 pela rota singular `POST /TablesMaestro3 {Chave:N}` (scan de chaves 1-900, 12/12 encontrados) e gravados na tabela 26 com os 28 campos preservados.
  - Atualizados os 7 blocos que liam ou gravavam a Table 3 (`_rows(H,3,...)`/`_put(H,3,...)` para `26`): no Maestro 8195, `PARSE_Listar`, `PARSE_Dossie` e `PARSE_GerarRFQ`; no Maestro 8495, `PARSE_FUP`, `PARSE_Mapa`, `PARSE_AprovarCotacao` e `PARSE_EmpacotarOC`. O Maestro 8451 não usa a Table 3.
  - Criado o Maestro UI `008731` ("Nexo_RFQ_Agent_UI") como cópia de segurança do HTML/JS do dashboard. Ficou órfão e inofensivo, sem referência em fluxo de produção.
  - Identificado que o erro 413/500 ao gravar o Fluxo do 8195/8495 vinha de gravar o campo `Fluxo` como JSON string direto. O formato correto é `base64(urlencode(json))` com `Menu=FluxoMConstrutor`. Com esse formato, o payload completo do 8195 (164KB, com o HTML de 61KB do dashboard) gravou na 1ª tentativa.
  - A Table 000003 antiga foi mantida intacta para rollback, apenas de-referenciada dos 7 blocos.
- **Validação / Teste:** O teste E2E pós-migração passou em 12/12 passos: RC criada, aprovada (8162), RFQ gerada na tabela 26 (8195/GerarRFQ), fornecedor convidado com e-mail real (8451), proposta pelo Portal (8474), Mapa Comparativo com IA (8495), cotação aprovada (8495, `AprovarCotacao`) e OC gerada (8495, `EmpacotarOC`). Os dados de teste foram limpos, e a tabela 26 ficou com exatamente os 12 registros originais.
- **Backups / Referências:** `packaging/backups/IAG-42-TABLE3-*` (schema original), `IAG-42-MIGRACAO-*` (registros extraídos), `IAG-42-APONTAR26-8195-*`, `IAG-42-FINAL-8195-*` e `IAG-42-FINAL-8495-*` (fluxos pré-alteração). Documento `INCIDENTE-000003.md`. O script `_deploy_iag39_safe.py` foi citado como exemplo da técnica antiga a revisar.
- **Pendências:** Revisar e testar os scripts que usaram "raw_put com Fluxo como string direta" (como `_deploy_iag39_safe.py`), que podem ter tido o mesmo problema. O Maestro UI 008731 pode ser apagado quando o usuário confirmar. O usuário deve abrir chamado com o suporte Desk Manager sobre o bloqueio da Table 000003 (texto sugerido em `INCIDENTE-000003.md`) para restaurá-la ou descontinuá-la formalmente.

### [IAG-180] - NEXO Compras (RFQ): Fase 2, Reply-To validado ao vivo (captura confirmada) — 2026-09-28
- **Sistema:** NEXO Compras (RFQ), comunicação por e-mail com fornecedores.
- **Ambiente:** Teste ao vivo com o Maestro 8495 e o SMTP Gmail do Desk (Table 000004). TokenEmail de captura `iagentics.8495.EHY65WzBa5iMJRY@desk.ms`.
- **Alterações:**
  - O script `_iag180_teste_replyto.py --send` enviou um e-mail de teste para ronaldo.bueno@iagentics.com.br com o header `Reply-To: iagentics.8495.EHY65WzBa5iMJRY@desk.ms`.
  - A resposta do Ronaldo apareceu no log de execução do 8495 (`/Logs/lista`, ação "FM", disparo por e-mail) em 28/09 13:37:05, com `from`, `to`, `subject` e `body` estruturados.
  - Constatado que o 8495 não gravava a resposta na Timeline (RFQ_FUP 000010), porque o fluxo não tinha ramo para "e-mail de entrada".
- **Validação / Teste:** O Reply-To funcionou ponta a ponta: a resposta foi para o TokenEmail, não para o from. O Desk capturou a resposta e disparou o 8495 com o e-mail estruturado. Nenhum registro novo foi gravado na RFQ_FUP 000010 (o último era de 23/09).
- **Backups / Referências:** Script `_iag180_teste_replyto.py`. Log baixado em `_log_req_1337.txt` (via request.info do Lambda).
- **Pendências:** Adicionar `reply-to` com o TokenEmail nos blocos SMTP de convite (8451) e de negociação (8495). Criar no 8495 um ramo que vincule o e-mail de entrada à RFQ e grave `tipo=resposta` na Timeline. Decidir o design do vínculo: pelo e-mail do fornecedor (RFQ_Fornecedores 000006 Campo32), ambíguo se ele estiver em várias RFQs, ou pelo identificador da RFQ no assunto, mais robusto e que exige incluir a chave no subject do envio.

### [IAG-180] - NEXO Compras (RFQ): Fase 1 concluída, texto de instrução ao fornecedor — 2026-09-28
- **Sistema:** NEXO Compras (RFQ), e-mails de convite e negociação ao fornecedor.
- **Ambiente:** Verificado ao vivo nos Maestros 8451 e 8495. TokenEmail de captura do 8451: `iagentics.8451.wIWfqZPaOg0msZv@desk.ms`.
- **Alterações:**
  - Inserido o `<p>` estilizado "Para falar com o comprador, basta responder a este e-mail." no Maestro 8451, bloco `PARSE_Provisionar_Fornecedor` (convite), após o link do portal.
  - Inserido o mesmo texto no Maestro 8495, bloco `PARSE_EnviarNegociacao` (negociação), após `extras`.
  - O deploy foi feito via PUT com retry: o 8495 deu 413 nas 2 primeiras tentativas e 200 na 3ª.
  - Documentada a arquitetura de e-mail: o convite (8451) usa `HTTP_Enviar_Convite_RFQ` e `HTTP_Enviar_Copia_Rastreio`, com corpo em `PARSE_Provisionar_Fornecedor`. A negociação (8495) usa `HTTP_Email_Negociacao`, com corpo em `PARSE_EnviarNegociacao`, e o envio é logado em RFQ_FUP (Table 000010) por `PARSE_Log_Negociacao`.
  - Constatado que nenhum bloco SMTP tinha `reply-to`, que a resposta oficial do fornecedor entra pelo Portal (8474) e que não havia captura automática de resposta por e-mail vinculada à RFQ.
- **Validação / Teste:** A verificação independente (`_iag180_verify.py`) retornou `instrucao_presente=True`, com 1 ocorrência em cada Maestro.
- **Backups / Referências:** Script `_iag180_fase1.py` (dry-run por padrão, `--apply` grava). Backups `backups/IAG-180-F1-8451-*` e `backups/IAG-180-F1-8495-*`. Tarefa descrita em `nexo-desk-proxima-fase/references/tarefas.md`.
- **Pendências:** Fase 2 (Reply-To): apontar `reply-to` para o TokenEmail e capturar a resposta gravando no RFQ_FUP/Timeline. Exige teste controlado antes de produção, a fazer com o usuário.

### [IAG-39] - NEXO: Deploy concluído e diagnóstico do HTTP 413 — 2026-09-28
- **Sistema:** NEXO (Maestro 8238).
- **Ambiente:** No ar no Maestro 8238 (NEXO), confirmado ao vivo. Maestros 8162, 8276 e 8195 citados no diagnóstico do 413.
- **Alterações:**
  - Atualizada a constante `CST_FORM_TEMPLATE_LZSS` do 8238 para o template novo (b64=22112, HTML=39203, 9 placeholders).
  - Corrigido o diagnóstico do HTTP 413: o erro é intermitente e vem da camada Apache (diretiva `LimitRequestBody`), não de um corte fixo em ~150k. Payloads < ~100k sempre passam, ~160–195k oscilam e 254k (8238) quase sempre dá 413.
  - Causa provável do 413 registrada: múltiplos nós Apache atrás de LB com `LimitRequestBody` inconsistente. A correção definitiva é de infraestrutura da plataforma, e o contorno é repetir até receber 200.
  - Identificada a causa raiz da gravação que não persistia: gravar o Fluxo exige PUT (`Menu=FluxoMConstrutor`). Com POST o servidor responde 200 mas não persiste.
  - Adicionado `raw_put` em `_dm_conn.py`.
- **Validação / Teste:** Confirmado ao vivo `gravado == novo? True` e `HTML(gravado) == HTML(novo)? True`. No diagnóstico do 413, o 8162 (190k) passou 3/3, enquanto o 8276 (187k) e o 8195 (161k) falharam. Com PUT, a resposta veio `RESP 8238` e persistiu.
- **Backups / Referências:** Backups pré-deploy `backups/IAG-39-DEPLOY-*`. Scripts `_deploy_iag39_safe.py` (com travas e retry), `_diag_pos_deploy.py` (verificação independente), `_api_write_test.py`, `_api_413_validacao.py`, `_diag_413.py` e `_api_413_rodada2.py`. Evidências em `_diag_413.txt` e `_api_413_rodada2.txt`.
- **Pendências:** A correção definitiva do 413 depende da infraestrutura da plataforma (padronizar `LimitRequestBody` em todos os nós).

### [Sem ID] - Maestro Desk Manager: Retomada da sessão — 2026-09-25
- **Sistema:** Projeto deskskills / maestro-desk-manager.
- **Ambiente:** Só local (leitura de arquivos em disco).
- **Alterações:**
  - Estado do projeto reconstruído a partir dos arquivos em disco, sem memória prévia da conversa.
  - Lidos `knowledge/plano-compra-automatica.md`, `packaging/_deploy_iag39.py`, `packaging/_deploy_sizes.txt`, `packaging/_deployaveis2.txt` e `packaging/_one_size.py`.
  - Criado o `memory.md`, a pedido do usuário, para registrar o trabalho continuamente.
- **Pendências:** Aguardando decisão do usuário sobre o próximo passo (deploy, investigação ou outra tarefa).
