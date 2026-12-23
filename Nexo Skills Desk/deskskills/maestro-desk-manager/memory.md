# MEMORIA DO PROJETO (maestro-desk-manager / Nexo)

> **REGRA (Ronaldo, 25/11/2026):** TODA alteracao, melhoria, correcao, teste ou documento do Nexo, do Nexo Manager ou de qualquer ambiente Desk Manager passa por esta skill e e registrada AQUI no mesmo dia (mais recente no topo): o que mudou, onde (ambiente/chave), backup, testes e pendencias. Scripts ficam em `deskskills/_revisao/rNN_*`, documentos em `deskskills/docs/`. Indice da pasta: `deskskills/README.md`.

---
### 2026-12-23 - Contratos v2: revisao de uso e jornada (9620, 8533, iagenticshmg) - PUBLICADO so no hmg, CHAVE DESLIGADA
- Pedido do Ronaldo: coletar erros de UX e jornada, corrigir e conferir o escopo. Detalhe em `Docs/Contratos - Compra por contrato - 2026-12-23/README.md` e no changelog da mesma data.
- Regra: unidade do contrato agora vem da lista da RC (texto livre como "fardo" nunca casava); preco mudado pela edicao completa entra no historico; fornecedor e codigo do item conferidos ao ativar.
- Jornada: sino para o comprador e para quem pediu; `CRON_contratos_alerta` (000012, 8h) avisa contrato perto do fim; guia dos primeiros passos; formulario em blocos com erro no campo; celular.
- Testes: simulador 31/31 (regras) e 19/19 (telas); hmg so leituras e bloqueios. Falta RC real com piloto.
- Backups: `9620-antes-20261223T110917.json`, `8533-antes-20261223T110928.json` (com o agente desk-master, fora do repositorio).
- Pendente: Agente Autonomo (8994) consultar contratos; envio ao ERP; regressao.

### 2026-12-21 - Contratos v1 ate a OC + integracao com ERP pre-pronta (9620 e 9629 novos; 8530 e 8533) - PUBLICADO so no hmg, CHAVE DESLIGADA
- Chave: T21 `CFG:contratos_v1` (desligado | pilotos | ligado), em Contratos > Configuracao. Tables novas 92 a 98. Marcadores `IAG-CONTRATOS-V1`, `IAG-CONTRATOS-MENU`, `IAG-ERP-MENU`.
- 8530 `PARSE_Aprovar_RC`: com a chave ligada, item com contrato aceito vai para o comprador em vez de abrir RFQ; falha no 9620 = fluxo de sempre. 8533 `PARSE_MiniApp`: oferta do contrato no envio da RC.
- Status novos na T1 `Campo33`: "Aprovado (contrato)" e "Atendido por contrato". OC por contrato na T11: `Campo27` = numero do contrato.
- Decisoes do Ronaldo: localidades cadastradas no modulo; contrato duplicado permite com aviso; parar antes do envio ao ERP.
- Sem IA: OCR da Desk e regras no codigo. ERP: troca de dados bloqueada no codigo.
- ARMADILHAS: pagina servida por GET precisa comecar com `<!DOCTYPE htm>` (com `html` volta JSON em BASE64); Cofre de Documentos aceita o envio, mas o registro pela API responde que o arquivo nao chegou; criar Maestro devolve so a chave.
- Backups: `8530-antes-20261221T230114.json`, `8533-antes-20261221T230121.json`.

### 2026-12-21 - RFQ: copiar link do convite (8531 PARSE_Dossie e PARSE_Page_Html, iagenticshmg) - PUBLICADO so no hmg
- Botao "Copiar link" em "Ja convidados" (marcador `IAG-CONVITE-LINK`). O link so vai para tela aberta com sessao do Nexo. Backup `8531-antes-20261221T163315.json`.

### 2026-12-08 (fim) - IAG-313: botão "Notificar vencedores e perdedores" com OC gerada (8531 PARSE_Page_Html, iagenticshmg) - PUBLICADO só no hmg
- Marcador `IAG-313-NOTIF`: um `<script>` no fim da página embrulha `renderOC` e, quando `DOS.oc` existe, acrescenta o cartão `#nx_notif_oc` com o botão que chama `nxNotificarResultado` (já existia, idempotente no servidor). Nada existente muda. Backup `rfq-pdf/backups/8531-antes-20261208T174244.json`; rollback `python deploy4.py --voltar <backup>`.
- Conferido pela tela real do hmg: clique -> T10 `ResultadoNotificado` "ENVIADO" (Forn A e B) e e-mail chegou.
- ARMADILHA DOS MEUS PRINTS: baixar a página publicada com `requests.get(...).text` lê UTF-8 como latin-1 e os prints saem com acento quebrado ("CotaÃ§Ãµes"). Usar `r.content.decode("utf-8")`. A tela real do Nexo estava certa. Regravei os prints/vídeos da IAG-318 (04/12 e 08/12) com a cópia certa (`regrava_pagina.py`).
- Limpeza dos dados da regressão: `iag313/limpa313.py` (lista; `--limpar` apaga com cópia antes) pega só o código da RC de teste, o rótulo "[TESTE REG] IAG313" e os e-mails `marcos.farinha+forn.*`; apagou 51 linhas (48 das Tables + 3 usuários de fornecedor) e a busca seguinte deu 0.
- Em terminal que devolve saída vazia: rodar com `control_bash_process`, esperar uma vez e ler uma vez; os scripts em geral escrevem em `_*.txt`.
- Arquivos: `Changelog/IAG-313 - Regressao Fase 1 - 2026-12-08.md`, `Docs/IAG-313 - Regressao Fase 1 - 2026-12-08/`, scripts em `_revisao/iag313/` e `_revisao/rfq_pdf_fix/`.

### 2026-12-08 - IAG-313 regressão Fase 1 no hmg (manual) + IAG-318 correções do PDF (8531) - PDF PUBLICADO só no hmg
- E2E automático (`nexo-regressao/e2e_fluxo.py`) NÃO roda mais no hmg: a trava R65-P1 (`_nxp1_gate`) pede o token do dispositivo (código por e-mail) em 41 ações de gravação (8531: GerarRFQ, SalvarSetupRFQ, AbrirRodada...; 8538: 16, ex. SalvarSelecao, EmpacotarOC, EnviarERP, NotificarResultado; 8545: 21). Só o portal 8537 e o convite 8536 ficam livres. Como o teste passa na trava (nx_srv de serviço, gerar nxd1 no teste ou código manual) é decisão do time; não contornar sem OK.
- Chave do operador 13 não enxerga Tables pela API (tudo volta 0 linhas; 4/8 "método não pode ser acessado diretamente"). Usar `.env.hmg.supervisor` (fora do git por `.env.*`). A 1a rodada com a chave errada deu "resíduo 0" falso (varredura cega).
- Regressão feita pela tela (`_revisao/iag313/regressao_manual.md`): passou RC, aprovação com código, RFQ automática na aprovação, convites, portal (inclusive atualizar proposta), parecer, negociar com todos, 2a rodada (`RFQ-R2-...`, começa vazia; "+ Fornecedores da Rodada 1"), mapa, seleção, aprovação que já gera a OC, Enviar ao ERP -> "Aguardando integracao ERP" (hmg sem endpoint). FALHA aberta: botão "Notificar vencedores e perdedores" só aparece com `sel.concluida && !DOS.oc`, e a aprovação sem alçada já gera a OC -> perdedores nunca são avisados (fica para depois, comentário na IAG-313).
- E-mails de teste: Titan aceita "+" (`marcos.farinha+forn.a@iagenticsbr.com`). Remetente do hmg aparece "casotejoao". Link do e-mail do parecer leva só para https://iagenticshmg.desk.ms.
- IAG-318 PDF (marcador `IAG-318-FIX1`): vencedora pela OC quando a proposta não está "vencedora" (seleção nova fica nos eventos SELECAO/APROVSEL), parecer procurado nas rodadas anteriores, tabela de rodadas com cabeçalho curto/larguras fixas, espaço em "Aprovado por". Backup `rfq-pdf/backups/8531-antes-20261208T165511.json`.
- Teste do PDF: a página nova do 8531 demora mais para iniciar; esperar ~9 s antes de `abrirDossie`. RFQs antigas de teste (RFQ-TESTEE2E-1786129924, RFQ-4B92BC3119774040-01) foram apagadas do hmg; achar outras com `acha_rfq.py`.
- Dados `[TESTE REG] IAG313` (RC-70A7F6F1EAF740E3-01, RFQ-70A7...-01 e RFQ-R2-..., OC-R2-...-F01, fornecedores Forn A/B/C) ficam no hmg até corrigir a notificação; depois limpar.
- Arquivos: `Docs/IAG-313 - Regressao Fase 1 - 2026-12-08/`, `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-08/`, `Changelog/IAG-318 - Report da cotacao em PDF - 2026-12-08.md`, scripts em `_revisao/iag313/` e `_revisao/rfq_pdf_fix/`.

### 2026-12-04 - IAG-318: logo IAgentics no PDF da cotacao (8531 PARSE_Page_Html, iagenticshmg) - PUBLICADO so no hmg
- Pedido: logo NOSSA (IAgentics) no PDF, nao a do cliente (o sistema nao guarda logo de cliente). Prod 8195 NAO alterado.
- So `PARSE_Page_Html` do 8531 mudou (marcador `IAG-318-LOGO`); demais 20 blocos iguais. A pagina tinha crescido (outra entrega) depois da IAG-318, mas o script do PDF estava identico: patch aplicado em cima do pull novo (`rfq-pdf/live2/`).
- Logo em `nexo-desk/logo/` (vieram JPEG, nao SVG). O degrade e `WhatsApp Image 2026-12-04 at 13.02.00.jpeg` (sem numero); `(1)` e azul claro e `(2)` e branco sobre branco (inutil). Conferir pela COR DOS PIXELS, nao pela ordem em que as imagens aparecem: troquei na 1a publicacao.
- Reduzida para 600 px (PIL) e embutida como data:image/jpeg;base64 em `LOGO_IAG`; `doc.addImage(...,M,8,40,9.4)` dentro de try. O base64 e checado para nao conter "print" (a plataforma serviria a pagina em BASE64).
- Verificacao: GET da pagina publicada (text/html + marcador) e PDF gerado a partir dela (`teste_logo.py live2/pagina_publicada.html teste_live`). Video: `video_logo.py`.
- Backups: `rfq-pdf/backups/8531-antes-20261204T144037.json` e `8531-antes-20261204T144409.json`. Rollback: `python deploy2.py --voltar <backup>`.
- Arquivos: `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-04/`, `Changelog/IAG-318 - Report da cotacao em PDF - 2026-12-04.md`, scripts em `_revisao/rfq_pdf_logo/`.

### 2026-12-04 - IAG-322: Tab autocompleta comando da MIA (8533 PARSE_External_MiniApp, iagenticshmg) - PUBLICADO so no hmg
- So `PARSE_External_MiniApp` do 8533 mudou (marcador `IAG-322-TAB`); demais 7 blocos e tree iguais. Prod 8238 NAO alterado.
- Menu de comandos: `cmdBind(inp,menu)` liga o teclado nos dois campos (`#mi`/`#cmdm` na Inicio, `#mpi`/`#mpcmd` no flutuante). O R61 sobrescreve `window.cmdAtualizar`/`cmdPaint`/`cmdEscolher`; o keydown continua no `cmdBind` original, entao a tecla nova entra ali e chama `cmdTab(S)` (funcao global nova).
- `cmdTab`: lista (`S.det=false`) -> poe `c.h` (ex.: '/spend '); detalhe (`S.det=true`) -> 1a variacao de `c.vars` que comeca com o texto digitado, cortando no '…' (placeholder). Depois chama `cmdAtualizar(S)`. Shift/Alt/Ctrl+Tab e menu fechado nao sao tocados.
- O bloco tem 2 `{{PARSE_MiniApp...}}` legitimos (nx_b64 e form_base64): o deploy confere que continuam 2, em vez de exigir zero.
- Teste: `mia-tab/teste_previa.py` serve a casca real com o patch so no Playwright (`--so-flutuante` roda so o popup). Esc fecha o chat flutuante, entao para limpar o campo usar `fill("")`, nao Esc. Rodar UMA vez, com timeout curto e navegador fechado no finally: rodadas seguidas com sleep longo travaram o PC do usuario.
- PUT 650 KB gravou no 1o ciclo. Backup: `mia-tab/backups/8533-antes-20261204T105814.json`. Rollback: `python deploy.py --voltar <backup>`.
- Arquivos: `Docs/IAG-322 - Autocompletar comando da MIA com Tab - 2026-12-04/`, `Changelog/IAG-322 - Autocompletar comando da MIA com Tab - 2026-12-04.md`, scripts em `_revisao/mia_tab/`.

### 2026-12-04 - IAG-321: menu de filtros do /spend (periodo, solicitante, area, categoria) (8545 MiaComando, iagenticshmg) - PUBLICADO so no hmg
- Pedido: `/spend` sozinho mostra os filtros em vez de ir direto; filtro por area. Prod 8784 NAO alterado.
- So `PARSE_MiaComando` do 8545 mudou (marcador `IAG-SPEND-FILTROS`, por cima do `IAG-SPEND-USUARIO`); demais 98 blocos e tree iguais. O 8545 tinha mudado desde 02/12 (R61 politica/RC pelo chat), por isso o patch partiu de um pull novo (`live2/`).
- "Area" = centro de custo da RC (Campo31), mesmo criterio do "uso por area" do Painel do Gestor (8543 PARSE_Dashboards). Categoria = Campo37.
- Menu sem mexer no front: resposta `{"tipo":"insights","itens":[{titulo,texto,perg}]}` vira cartoes no chat do 8533 (`window.blocoHtml`), e o clique (`data-act="ask"`) manda o `perg` como comando. Valores com espaco vao entre aspas (`/spend area "1001 - TI" 30d`) para numeros do centro de custo nao virarem periodo.
- Palavras-chave: area/centro de custo/cc/setor, usuario/solicitante/user, categoria/cat, periodo/filtros. Periodo pode vir antes ou depois. Sem palavra-chave: tenta solicitante, depois area, depois categoria (casa por comeco de palavra, sem acento).
- Bug corrigido: `/spend ti` casava com o e-mail de todos (`@iagenticsbr.com` contem "ti"); e-mail so com `@` no texto.
- Testes: `mia-spend/teste2.py` (dados ficticios) - comandos antigos identicos ao publicado, todos os cartoes geram spend. PUT 1,6 MB gravou no 1o ciclo. Backup: `mia-spend/backups/8545-antes-20261204T094649.json`. Rollback: `python deploy2.py --voltar <backup>`.
- Arquivos: `Docs/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-04/`, `Changelog/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-04.md`, scripts em `_revisao/mia_spend_usuario/` (patch2, teste2, deploy2, video2).

### 2026-12-02 (noite) - IAG-321 MIA: /spend com filtro por usuario (8545 MiaComando, iagenticshmg) - PUBLICADO so no hmg
- Pedido: `/spend rodrigo` (spend so de um solicitante). Prod 8784 NAO alterado.
- So `PARSE_MiaComando` do 8545 mudou (marcador `IAG-SPEND-USUARIO`); demais 80 blocos e tree iguais.
- `_sep_per_usu`: o texto do comando vira periodo + usuario em qualquer ordem (texto todo como periodo; senao sufixo como periodo e o resto usuario; senao prefixo; senao tudo e usuario). Usa o `_periodo` que ja existia.
- Filtro aplicado em `todos = _pacotes(_escopo_rcs())`, antes de tudo: casa todas as palavras no nome (Campo32, sem acento) ou o texto no e-mail (Campo51); aceita `@`. OCs/fornecedores seguem as RCs filtradas. Sem resultado: resposta `info` com os solicitantes do escopo. Resposta ganha `solicitante` e o rotulo no cabecalho.
- Permissao inalterada (o filtro so restringe o escopo que o usuario ja via).
- Testes locais (`mia-spend/teste.py`, dados ficticios): /spend, /spend 30d, /mia spend 90 dias, mes passado, intervalo de datas, /rc e pergunta livre identicos ao original; 10 casos novos com contagem certa; solicitante comum pedindo outra pessoa = info.
- PUT 1,19 MB (fluxo 506 KB) gravou no 1o ciclo. Backup: `mia-spend/backups/8545-antes-20261202T173557.json`. Rollback: `python deploy.py --voltar <backup>`.
- Video/prints na casca real do hmg: a casca do 8533 e obtida por POST no webhook com `operador_cod` (como o Painel do Desk faz) e servida pelo Playwright (`mia-spend/casca.py`, `video.py`). Ler a resposta como UTF-8 (`r.content.decode`), senao o menu sai com acento quebrado.
- Arquivos: `Docs/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-02/`, `Changelog/IAG-321 - Filtrar spend da MIA por usuario - 2026-12-02.md`, scripts em `_revisao/mia_spend_usuario/`.

### 2026-12-02 (tarde) - IAG-316: periodo personalizado (De / Ate) na Sala de comando (8543, iagenticshmg) - PUBLICADO so no hmg
- Pedido: alem dos atalhos 30d/90d/12m/Tudo, escolher qualquer intervalo de datas com calendario.
- Front (`PARSE_Page_Html`): botao "Personalizado" no grupo de periodo; abre um quadro com dois `input type=date` (calendario nativo do navegador), atalhos 7 dias / 15 dias / Este mes / Mes passado, validacao (as duas datas, inicio antes do fim) e Aplicar/Cancelar (Esc fecha, Enter aplica). Depois de aplicar o botao mostra "01/11 a 07/11/2026"; clicar num atalho volta ao modo antigo. Envia `de`/`ate` (AAAA-MM-DD) com `dias=0`.
- Backend: `PARSE_Dashboards` e `PARSE_Historicos` aceitam `de`/`ate` (os dois dias inclusos; datas invertidas sao trocadas; datas invalidas = comportamento antigo). Trecho comum em `periodo_bloco.py`. A comparacao do painel usa o periodo anterior de mesmo tamanho. `gestor.periodo` ganhou `personalizado` e `ant_fim` agora mostra o ultimo dia do periodo anterior (antes mostrava o primeiro dia do atual).
- Testes locais: Historicos sem datas igual ao original (30/90/tudo); Dashboards com de/ate conta so as RCs do intervalo; invertido e invalido ok. Tela real: 01/11 a 07/11 aplicado, comparado com 25/10 a 31/10.
- Backups: `painel-gestor/backups/8543-antes-20261202T164232.json` (antes do periodo) e o seguinte do mesmo dia.

### 2026-12-02 - IAG-318: botao "Baixar report (PDF)" no Dossie da RFQ (8531 RFQ Agent, iagenticshmg) - PUBLICADO so no hmg
- Pedido: botao na RFQ para extrair as informacoes da cotacao em PDF (IAG-318, E03.10). Prod (8195) NAO alterado.
- So `PARSE_Page_Html` do 8531 mudou (+15 KB): 1 botao `#rep_rfq_btn` no cabecalho do Dossie (ao lado de Atualizar) + 1 `<script>` no fim da pagina (`window.baixarReportRFQ`). Nada existente foi alterado; demais 20 blocos e tree iguais.
- PDF gerado no navegador (jsPDF 2.5.1 + autotable 3.8.2 via cdnjs, carregados so no clique) com o `DOS` ja carregado + `ParecerTecnico op=consultar` (W_CENTRAL, so leitura). Secoes: dados da cotacao, resultado e saving (negociacao e vs. estimado), propostas, rodadas (DOS.rodadas), parecer tecnico do requisitante, trilha (aprovacao da RC + timeline T10 + OC; ultimos 18 eventos).
- Pacote com varios itens: se a rodada atual tem `itens` > 1, le o Dossie de cada linha `PACOTE-01..NN` (max 40) e inclui a tabela "Itens da cotacao" com totais; propostas ganham a coluna Item; trilha junta as linhas sem repetir.
- T-04/T-05 do plano (rodadas e parecer do requisitante) ja existiam no 8531 (rodadas de 27/11, parecer via 8784 ParecerTecnico); o PDF so le.
- Testes com dados reais do hmg, sem gravar (proxy so deixa passar Listar, Dossie e ParecerTecnico consultar): RFQ-TESTEE2E-1786129924 (completa, 2 pag), RFQ-37DC65F6175B46D0-01 (simples, 1), RFQ-4B92BC3119774040 (3 itens, 1), RFQ-R8-DD03911050AB49E7-01 (8 rodadas, 1). Previa local aberta para o usuario aprovar antes (`ver_antes.py`).
- PUT 485 KB (fluxo 212 -> 227 KB): gravou no 1o ciclo. GET continua text/html (sem "print" no codigo; o patch bloqueia).
- Backup: `rfq-pdf/backups/8531-antes-20261202T101726.json`. Rollback: `python deploy.py --voltar <backup>`.
- Scripts: `_revisao/iag318_rfq_pdf/`. Exemplos de PDF em `Docs/IAG-318 - Report da cotacao em PDF - 2026-12-02/`.
- Pendente (escopo da task): marca do cliente (nao existe config de logo/cores; sai com as cores do Nexo), envio por e-mail (precisa de acao nova no backend; SMTP T4 sem anexo), levar ao prod 8195.

### 2026-12-02 - IAG-316: funil da Visao geral centralizado e por coorte (8543, iagenticshmg) - PUBLICADO so no hmg
- Pedido: funil no formato de grafico de funil (barras centralizadas, largura proporcional). Feito em `PARSE_Page_Html` (funcao `funil`, classe `.funil.v2`); vale para a Visao geral e para a aba Estrategico.
- Calculo mudou em `PARSE_Dashboards` (`estrategico.funil`): antes cada etapa contava o que foi criado no periodo (hmg ficava 14 RC -> 239 OC, invertido). Agora parte das RCs abertas no periodo e conta ate onde cada uma chegou: RCs abertas -> Aprovadas (status aprovado, ou que ja tem RFQ/OC) -> Viraram RFQ (T26 Campo26) -> Chegaram a OC (T11 Campo28, ou via RFQ). Sempre decrescente; % = conversao da etapa anterior. hmg 90d: 14 / 14 / 14 / 0.
- Teste local novo: funil decrescente e comecando em `kpis.rcs_total` nos 4 periodos; KPIs antigos iguais.
- Backups: `painel-gestor/backups/8543-antes-20261202T091414.json` e `8543-antes-20261202T092101.json`.

### 2026-12-01 - IAG-316: report da reuniao agora baixa em PDF (8543, iagenticshmg) - PUBLICADO so no hmg
- Pedido: o botao da Visao geral deve baixar PDF, nao HTML. Botao agora "Baixar report da reuniao (PDF)" (`#btnrep`).
- Como: PDF gerado no navegador com jsPDF 2.5.1 + jspdf-autotable 3.8.2 (cdnjs), carregados so no clique. Se a biblioteca nao carregar, cai no download HTML antigo (`baixarHtml`). Fonte padrao Helvetica: texto passa por `pt()` (troca >= <= -> e remove caracteres fora do Latin-1). Hora do "Gerado em" vem do navegador (a do servidor e UTC, 3 h a frente).
- Conteudo: resumo (melhorou/piorou/fora da meta/pendencias), 8 indicadores com situacao colorida, 12 pendencias mais antigas, equipe, categorias x top fornecedores, rodape com pagina. Dados reais do hmg: 1 pagina; dados ficticios com 73 pendencias: 2 paginas.
- So `PARSE_Page_Html` mudou (64 KB). Pagina continua servida como text/html (sem "print" no codigo; o deploy bloqueia).
- Backups: `painel-gestor/backups/8543-antes-20261201T112658.json` e `8543-antes-20261201T115153.json`. Antes de publicar, `check_publicado.py` confirmou que ninguem mexeu no 8543 desde a publicacao anterior.
- Video da tela passando pelas 8 abas (1min34, mp4): `video.py` (Playwright, so leitura). PDF real em `Docs/IAG-316 - Painel do gestor - 2026-12-02/`. Video em `Docs/IAG-316 - Painel do gestor - 2026-12-02/` (versionado a pedido; as abas Uso e Historicos mostram nomes de pessoas do hmg).
- Armadilha: pypdfium2 bloqueado pela politica de aplicativos do Windows; render de PDF feito com pdf.js no Chrome (`render_pdf.py`).

### 2026-11-30 - IAG-316: PAINEL DO GESTOR na Sala de comando > Visao geral e dashboards (8543, iagenticshmg) - PUBLICADO so no hmg
- Pedido: a task IAG-316 e o report/painel do gestor (nao o Spend estilo Envu, que foi mal-entendido). Tela = menu `torre` do NEXO 8533 -> Maestro **8543** (no prod o equivalente e o 8704; prod NAO foi alterado).
- Mudou so 2 blocos: `PARSE_Dashboards` (acao Dashboards ganha o bloco `gestor` nos dados + filtros opcionais `categoria`/`comprador`) e `PARSE_Page_Html` (aba Visao geral nova). Demais 11 blocos e tree iguais. As outras 7 abas iguais.
- Aba nova: filtros categoria/comprador (valem para todas as abas menos Historicos); 8 indicadores com meta, situacao, variacao vs periodo anterior e mini grafico de 12 meses (valor OC, saving %, spend sob gestao = OC com 2+ propostas, fora do processo = OC sem RC ou sem RFQ, ciclo RC->OC, cotacoes no SLA, backlog, aprovacao de RC); "Precisa de decisao" (RC aguardando >= 3 dias, cotacao fora do SLA, OC Erro ERP, com responsavel e dias; substitui Casos criticos, a acao Resumo continua existindo); evolucao mensal; equipe por comprador (T26 Campo53); onde vai o dinheiro; funil e insights mantidos; botao "Baixar report da reuniao" (HTML de 1 pagina, imprimivel/PDF).
- Metas: padrao no codigo (saving >= 5, sob gestao >= 80, fora do processo <= 10, ciclo <= 15 dias, SLA >= 90, backlog atrasado <= 0). Podem ser trocadas sem codigo por evento T21 `Campo26=CFG:metas_painel`, `Campo31` = JSON com as mesmas chaves (ex. `{"saving_pct":[7,"min"]}`). Pendente definir com o time.
- KPIs antigos (kpis, uso, saving, negociacoes) conferidos iguais ao original com dados ficticios nos 4 periodos; `estrategico.ciclo_medio_rc_oc_dias` agora usa o calculo novo (considera RC criada antes do periodo).
- Concorrencia: durante o trabalho outra pessoa publicou "R52 desempenho" (prefetch/cache) em PARSE_Dashboards e PARSE_Historicos do 8543. O deploy detectou, o patch foi refeito em cima da versao com R52 (mantida).
- **ARMADILHA NOVA:** pagina com `@media print` (ou `window.print`) faz a plataforma devolver o GET como `{"BASE64": ...}` (application/json) em vez de HTML -> iframe mostra texto. O 8532 Spend Analysis Agent hmg ja esta assim (tem `@media print`). Tamanho NAO e a causa (8531 serve 145 KB em HTML). 1a publicacao 18:07 ficou ~10 min quebrada; corrigida 18:18 removendo print.
- PUT ~250 KB (fluxo 83 KB -> 110 KB): passou no 1o ciclo nas 2 vezes.
- Backups: `painel-gestor/backups/8543-antes-20261130T180757.json` (original com R52) e `8543-antes-20261130T181812.json` (1a versao). Rollback: `python deploy.py --voltar <backup>`.
- Scripts: `_revisao/iag316_painel_gestor/` (patch_backend, patch_front, teste_backend, preview, deploy com dry-run/--aplicar/--voltar, shots, diff_live, check_page). Prints antes/depois e relatorio em `Docs/IAG-316 - Painel do gestor - 2026-12-02/` no repo.
- Dados do hmg revelados pela tela: 28,9% das OCs sem RC/RFQ, todo valor de OC "(sem categoria)", nenhuma cotacao com comprador (Campo53), ciclo RC->OC sem dado.
- Pendente: revisao com o cliente interno; aprovacao escrita; metas; levar ao prod (8704) depois de aprovado; regressao (`nexo-regressao/regress.py`) nao rodada.


### 2026-12-04 - R46 / IAG-308: ENVIO DA RFQ PARA REVISAO TECNICA (STATUS, REGRA DE PRECOS) (PUBLICADO SO NO iagenticshmg)
- **Decisoes do gustavo:**
  - O botao continua so no dossie ("Solicitar parecer tecnico", da IAG-307).
  - "Sem precos" esconde so o valor; o padrao e COM precos.
  - "Em revisao tecnica" so enquanto o parecer esta pendente.
  - Correcoes de fuso e do vencimento congelado (pendencias da IAG-309) NAO entraram.
- **Antes de mexer:** o 8545 tinha 99 blocos (outra publicacao acrescentou Politica*/MiaChat*) e o 8531 tinha o redesenho R59-UX (lista com funil, Kanban por etapa G/ORD). As versoes IAG-309 continuavam intactas e os patches foram aplicados por cima.
- **Status (8531):**
  - `PARSE_Listar` le `PARECER:` na T21 (prefetch paralelo). Ciclo atual sem ParecerDevolvido = `status_detalhado` "em revisao tecnica", exceto em aprovacao/fechada/cancelada. Item ganha `parecer_pendente`/`parecer_vence_em`.
  - Front: STATUS_ORDEM/STATUS_LBL, grupo R59 novo `revisao` entre "Analisar propostas" e "Em negociacao" (cor #C2410C, proxima acao "Acompanhar parecer tecnico" -> aba Selecao). Aparece no funil, no Kanban, na lista e no filtro.
- **Regra de precos:**
  - `CFG:parecer_mostrar_precos` {"ativo":"S"|"N"} na **T21** (nao na Table 8: o SalvarConfigRFQ regrava a linha inteira e coluna nova = schema).
  - 8534 (Configuracoes, secao 05 Cotacao) ganhou o interruptor "Mostrar precos ao requisitante no parecer tecnico". `Carregar_Config_RFQ` devolve `parecer_mostrar_precos` (response_model atualizado). `Salvar_Config_RFQ` grava o evento so se o campo vier e o valor mudar. A Table 8 segue igual.
  - 8545 `SalvarConfigNexo` aceita a chave (master), usado pelos testes.
  - Backend do parecer v4: `solicitar` copia a regra para o pedido (`mostrar_precos`); `abrir` com "N" devolve `preco` vazio e `preco_oculto`; pedido antigo = S; `consultar` devolve `mostrar_precos` do pedido e `regra_mostrar_precos` atual.
  - Telas: requisitante (8545 v4) mostra "Oculto por Compras" + aviso; dossie (8531 bloco v3) avisa no pedido e no pendente.
- **E-mail com link:** mantido (IAG-307/309). No teste, `notificacao=email` (SMTP real do hmg).
- **Backups:** `_revisao/backups/R46-IAG308-iagenticshmg-8545-20261204T090957`, `-8534-20261204T091005`, `-8531-20261204T091012`.
- **Scripts:** `_revisao/r46_iag308/`
  - `t4_deploy.py <amb> [--apply] [--so]`.
  - `t2_local.py`: 101/101 (IAG-307 + 309 + 308).
  - `t3_local_listar_cfg.py`: 29/29 (Listar e Regras contra API simulada).
  - `t6_live.py leitura`: 17/17.
  - `t6_live.py pedido <RFQ>`: 9/9, ponta a ponta. Desliga a regra, pede, confere o Kanban e o preco oculto, religa.
  - `t5_preview.py`.
- **Armadilha:** o tree vivo do 8534 tem `TRUE_Existe_Tipo_de_Acao` duplicado (anterior). O deploy so exige tree identico.
- **Dados de teste:** `RFQ-TESTE3077B64207F-01` ganhou o **ciclo 2** do parecer (pedido de 04/12, **sem precos**, prazo 3 dias uteis, vence 09/12, e-mail enviado). A regra global foi religada (S) no fim do teste.
- **RFQ nova para o teste "sem precos" (04/12, a pedido do gustavo):** `RFQ-TESTE3071A165CFC-01` (T26 31770), sem parecer.
  - RC via formulario, com chamado novo no Desk; aprovacao 8530 "Teste IAG-308 (automacao)".
  - Propostas 31780 Alfa (R$ 1.240, 6 dias) e 31785 Beta (R$ 1.185, 18 dias).
  - O Sourcing (8536) agora valida o dominio do e-mail por DNS (IAG-305, de outra pessoa) e recusa `@teste.local`. Os fornecedores novos usam `gustavo.mattioli+forn-alfa@` e `+forn-beta@iagenticsbr.com`: convites reais na caixa do gustavo e Clientes/Solicitantes novos no Desk ("[TESTE] Fornecedor Alfa/Beta IAG-308").
  - Apagar so com OK do dono.
- **ACHADO (IAG-309, nao resolvido):** o CRON_FUP_RFQ do hmg esta ativo, aponta para o 8538 certo e rodou (proximo 05/12 08:00), mas **nenhum lembrete foi gravado**.
  - Em 04/12 a `RFQ-B187...` (ciclo 2, vencia 04/12) deveria ter recebido.
  - Tambem nenhum FUP de fornecedor e registrado desde ago/2026, embora haja convites "Convidado" de outubro/novembro com intervalo de 2 dias.
  - Indica que a rotina das 08:00 nao executa o FUPAutomatico de fato (ou ele falha antes do fim), problema anterior a IAG-309.
  - Sem `/Logs` pela API. Confirmar no Painel (historico do cron) antes de chamar o FUPAutomatico a mao, porque ele cobraria fornecedores.

---

### 2026-12-02 - R45 / IAG-309: PARECER NA SELECAO E NO DOSSIE, COM PRAZO E LEMBRETE (PUBLICADO SO NO iagenticshmg)
- **Decisoes do gustavo:**
  - Prazo padrao de **3 dias uteis** (seg-sex, sem feriados), configurado pelo master em "Aprovacao do gestor". Compras pode trocar o prazo em cada pedido (0 a 30; 0 = vence hoje).
  - Lembrete ao requisitante 1x por dia util, a partir do vencimento ate ele devolver.
  - Historico do parecer = linha do tempo lida da T21, dentro do bloco do dossie. Nada vai para a T10.
  - A dependencia "Apos R-02" foi tratada como erro, igual ao R-01.
- **Backend (8545 `ParecerTecnico` v3):**
  - `solicitar` grava `prazo_dias`, `vence_em` (data BR) e `ambiente` no ParecerSolicitado.
  - `consultar`, `abrir` e `listar` devolvem `vence_em`, `atrasado`, `dias_atraso`, `lembretes` e `prazo_padrao`. `consultar` devolve tambem a `linha_do_tempo` de todos os ciclos (pedido, lembrete, devolvido com no_prazo).
  - Pedido antigo sem `vence_em` usa a data do pedido + padrao.
  - Datas: o servidor grava em UTC; o codigo converte para UTC-3 (`tm_gmtoff`).
  - Config `CFG:parecer_prazo_dias` {"valor": n} (1 a 30), aceita pelo `SalvarConfigNexo` (patch no PERMITIDAS e no ramo do destravar_dias).
- **Bug da IAG-307 corrigido no SMTP:** o `_email` lia as colunas da T4 trocadas (porta no Campo28, que e a senha), entao qualquer envio real dava "falha_envio". Mapa certo (tela 8276): Campo26 Id_uso RC_SMTP, Campo27 host, Campo28 senha, Campo29 usuario, Campo30 remetente, Campo1 porta. **O hmg TEM SMTP na T4**: o pedido de teste de 02/12 saiu por e-mail real (notificacao=email). A anotacao anterior "hmg sem SMTP" estava errada.
- **Lembrete das 08:00:**
  - `CRON_FUP_RFQ` (hmg 000003, ativo, "0 8 * * ? ?" America/Sao_Paulo) chama POST {acao:FUPAutomatico} no 8538. Conferido via `/CronMaestro` (a chave de API LE crons).
  - Trecho novo e isolado no fim do `PARSE_FUPAuto`, `_iag309_lembrete`: so em dia util; pendente com vence_em <= hoje; pula RFQ ja "Cotacao Aprovada"; 1x por ciclo por dia (evento `ParecerLembrete` com `data`); no maximo 50 por rodada.
  - E-mail ao requisitante pelo SMTP da T4, ou "simulado". Resultado em `out["pareceres_lembrados"]`. Falha no trecho nao derruba o FUP dos fornecedores.
- **Telas:**
  - 8531 (dossie, script v2 no lugar do v1): campo de prazo no pedido; pendente mostra vencimento, "Prazo vencido" e lembretes; "Historico do parecer (N)" com a linha do tempo.
  - **Aba Selecao:** `renderOC` envolvido; cartao "Parecer tecnico do requisitante" no topo do `tb_oc` (resultado, comentarios por fornecedor, laudos ou "aguardando/prazo vencido"). A selecao continua liberada.
  - 8545 v3: prazo no resumo do parecer do requisitante (vermelho se vencido), chip "Prazo vencido", vencimento no aviso de Minhas requisicoes e na lista; campo "Prazo do parecer tecnico" na visao fluxo.
- **Armadilha nova:** a plataforma NAO expoe `getattr` (NameError na 1a publicacao, corrigida em seguida com `--hotfix`). `getattr(`/`setattr(`/`hasattr(` entraram na lista de palavras proibidas dos deploys e testes. `reversed` nao e usado em nenhum Maestro vivo e foi evitado.
- **Backups:**
  - `_revisao/backups/R45-IAG309-iagenticshmg-8545-20261202T151405`, `-8538-20261202T151413`, `-8531-20261202T151421`: pre-deploy.
  - `-8545-20261202T151647` e `-8538-20261202T151655`: pre-hotfix.
- **Scripts:** `_revisao/r45_iag309/`
  - `t4_deploy.py <amb> [--apply] [--so ...] [--hotfix]`.
  - `t2_local.py`: 87/87 (os 64 da IAG-307 + prazo, dias uteis, lembretes, linha do tempo, SMTP).
  - `t3_fup_local.py`: 27/27 (vencido, vence hoje, futuro, devolvido, antigo, fechada, sem repetir no dia, sabado, SMTP, falha isolada, FUP de fornecedor intacto).
  - `t6_live_leitura.py`: 19/19, ao vivo e so leitura.
  - `t5_preview.py`: previas.
  - Fontes em `src/` (front_8545_v3, front_8531_v2, fup_8538, cfg_8545, PARSE_ParecerTecnico).
- **Dados de teste:**
  - `RFQ-TESTE3077B64207F-01` (T26 31629, RC T1 via formulario, chamado novo no Desk; propostas 31634 Alfa R$ 980 / 31638 Beta R$ 910).
  - Pedido de parecer com **prazo 0 (vence 02/12)** feito pelo gustavo via script, e-mail real enviado. O cron de 03/12 08:00 deve gravar o 1o `ParecerLembrete`.
  - A `RFQ-B187...` (pendente, pedido antigo) vence em 04/12 pelo calculo.
- **PENDENTE:**
  1. Conferir o lembrete real depois das 08:00 de 03/12. Nao chamei o FUPAutomatico a mao porque ele tambem cobraria fornecedores "Convidado" de 12 RFQs do hmg.
  2. iagentics/cvhhmg nao publicados.
  3. Feriados fora do calculo.

---

### 2026-12-01 - R44 / IAG-307: TELA DE PARECER TECNICO DO REQUISITANTE (PUBLICADO SO NO iagenticshmg; iagentics/cvhhmg NAO)
- **O que faz:** Compras pede, no dossie da RFQ, o parecer tecnico do requisitante. O requisitante abre pelo menu Requisicoes > Parecer tecnico ou pelo aviso no topo de Minhas requisicoes (o e-mail manda para o Nexo). Ele comenta no geral e por fornecedor (proposta), anexa laudos e especificacoes (ate 3 MB; pdf, png, jpg, doc(x), xls(x), txt, csv) e devolve com Aprovado, Aprovado com ressalvas ou Reprovado. Ressalvas e Reprovado exigem comentario geral. O parecer **so informa**: nao bloqueia AprovarCotacao, EmpacotarOC nem a selecao (decisao do usuario).
- **Backend (Central de Compradores, hmg 8545):** 1 acao nova `ParecerTecnico` com `op` = listar | abrir | salvar | anexar | devolver (requisitante dono) e solicitar | consultar (comprador/master, mesmo escopo de categoria do IAG-37). Uma acao so, e nao 7, para nao repetir o guard num Maestro que ja tem 480 KB. Guard HMAC proprio (sem ctx, forjado, expirado e segredo errado sao negados). O dono e o e-mail do requisitante gravado na solicitacao: T26.Campo52 (o GerarRFQ grava ali o T1.Campo51), com fallback para o T1.Campo51 da RC.
- **Dados (sem Table nem coluna nova):** T21 com `Campo26=PARECER:<rfq>` e `Campo27` = ParecerSolicitado | ParecerRascunho (atualizado no mesmo registro) | ParecerDevolvido. `Campo31` guarda o JSON com < e > escapados, porque a Table remove `<...>`. O ciclo sobe a cada novo pedido; o ciclo anterior vira historico. Os laudos ficam como arquivos no registro da RC na **T1** (Anexo=S), com o nome `PT-<sha1(rfq)[:6]>-c<ciclo>-<chaveProposta|GERAL>-<arquivo>`. A lista filtra por esse prefixo e nao mistura com os anexos da RC. **Nada vai para a T10** (Timeline), porque o resumo de rodadas conta todas as linhas da T10 como "trocas".
- **E-mail:** SMTP da T4 (1a conta). Vai ao requisitante ao solicitar e a quem solicitou ao devolver. O hmg nao tem SMTP, entao a notificacao fica "simulado" e o pedido aparece no Nexo do requisitante. O link do e-mail e `https://<ambiente>.desk.ms`: o dossie manda o prefixo tirado do proprio W_CENTRAL e o backend valida o formato.
- **Telas:**
  - 8545 PARSE_Page_Html: aba/visao `parecer` (aceita NX_VIEW `parecer:<RFQ>`) e o bloco "pareceres aguardando voce" em Minhas requisicoes.
  - 8531 (RFQ Agent) PARSE_Page_Html: bloco "Parecer tecnico do requisitante" abaixo do stepper do dossie, com solicitar e ver o resultado; `abrirDossie` e envolvido, so foi acrescentado um `<script>` no fim.
  - 8533 (NEXO) PARSE_External_MiniApp: item de MENU `parecer` (n:'*', frame `minhas`, v:'parecer'). build_nx e CST_NX_FRAMES_B64 nao mudaram.
- **Backups:** `_revisao/backups/R44-IAG307-iagenticshmg-8545-20261201T174107`, `...-8531-20261201T174330`, `...-8533-20261201T174337` (rollback = restaurar o JSON).
- **Scripts:** `_revisao/r44_iag307/`
  - `t3_deploy.py <amb> [--apply] [--so ...]`: dry-run por padrao; so os blocos esperados mudam; node --check; compile; sem `{{`; tree coerente; verifica a persistencia apos o PUT.
  - `t2_local.py`: 56/56 PASS, contra API simulada (guard, dono x outro, escopo, anexos, 3 resultados, ciclos).
  - `t4_live.py --leitura`: 14/14 PASS, ao vivo e so leitura (guard, sem acesso, sem perfil, RFQ inexistente, acoes antigas do 8545 ok).
  - `t5_servido.py`: 7/7 PASS (telas servidas com o IAG-307 e todos os scripts passam no node --check).
  - Codigo-fonte em `src/`.
- **PENDENTE:**
  1. A chave de API nova do hmg (operador do gustavo) nao tem permissao de `/lista` nem de gravacao nas Tables ("1.4 Este metodo nao pode ser acessado diretamente"); so a rota singular le. Por isso o `t4_live.py` completo (cria RFQ/RC/propostas [TESTE REG], solicita, comenta, anexa, devolve e limpa) **nao rodou**. Ele roda assim que o perfil desse operador tiver acesso as Tables 1, 7, 21 e 26, ou com outra chave.
  2. Teste de interface no navegador nao feito (Playwright nao instalado nesta maquina).
  3. `regress.py` aponta para o iagentics e nao foi rodado. Incluir o check do IAG-307 quando publicar em producao.
  4. iagentics e cvhhmg: nao publicado. No cvhhmg a T10 (RC) foi criada sem anexo, entao laudos la exigem outra decisao.
  5. Nao ha como remover um anexo enviado por engano (a API de arquivos nao foi explorada para delete).
- **v2 (01/12 18:16, so hmg 8545, backup `R44-IAG307-iagenticshmg-8545-20261201T181634`; pedido do gustavo apos testar a tela):**
  - **Tela no padrao do Nexo:**
    - textarea com a mesma borda e fonte dos inputs (antes saia monoespacado), com contador de caracteres;
    - resumo em blocos (como o d-resumo do dossie) e cartoes por fornecedor;
    - "Seu parecer" em 3 cartoes que ganham a cor do resultado;
    - barra de acoes no rodape e lista de pareceres clicavel;
    - revisado em 1366 e 390 px por previa local (`t9_preview.py`, Edge headless com dados simulados).
  - **Arquivos:** o input nativo foi trocado por uma caixa "Escolher laudo ou arraste o arquivo aqui". Aceita clique, arrastar e varios arquivos, e envia sozinho ao escolher (nao tem mais o botao "Anexar"). Cada anexo vira uma linha com icone, link e lixeira.
  - **Remover anexo:** nova op `remover_anexo` (so o dono, so pendente). A API de arquivos do Desk **nao tem exclusao** (api-oficial so tem /v1/lista e /v1/enviar). Por isso a remocao e logica: o id vai para `removidos` no ParecerRascunho do ciclo e some para o requisitante e para Compras. O arquivo continua no registro da RC na T1. Salvar rascunho preserva `removidos`.
  - O nome do arquivo agora leva id unico (`...-<alvo>-u<6hex>-<arquivo>`), entao da para anexar de novo um arquivo com o mesmo nome. Os nomes antigos continuam lidos.
  - **Bug da v1 corrigido:** abrindo pela visao `parecer` do menu, `tab('parecer')` rodava antes do script do parecer e a tela ficava presa em "Carregando".
  - **Testes:** `t2_local.py` 64/64, `t4_live.py --leitura` 15/15, `t5_servido.py` 7/7.
- **Dado de teste para o teste manual (01/12, a pedido do gustavo):**
  - Proposta **31580** na `RFQ-B187FB0D15BA42FC-01` (requisitante gustavo.mattioli@iagenticsbr.com), criada pelo fluxo real com `r44_iag307/t8_proposta_teste.py`: convite pelo Sourcing 8536, depois `enviar_proposta` no Portal 8537.
  - Valores: R$ 4.500,00, 10 dias, 28 dias.
  - Efeitos colaterais no hmg: convite T6 31578; Cliente e Solicitante do Desk "[TESTE] Fornecedor Alfa IAG-307" / fornecedor.alfa.iag307@teste.local; 2 linhas na T10 (convite e resposta).
  - Apagar so com OK do dono.
- **2o RFQ de teste (01/12, a pedido do gustavo), sem parecer, para o teste completo:** `RFQ-TESTE307EFF8F6BE-01` (T26 31586), requisitante gustavo.mattioli@iagenticsbr.com. Criado pelo fluxo real:
  1. `t11_rc_teste.py` abre o formulario da casca como operador 12 e envia `submit_rc`. Resultado: RC-TESTE307EFF8F6BE-01 (T1 31584, PAC-TESTE307EFF8F6BE, Material - Ativo, R$ 0,01) e chamado **1226-000003** no Desk.
  2. `t12_aprovar_rc.py` faz a alcada 8530 `Aprovar` com o aprovador "Teste IAG-307 (automacao)", que gera a RFQ.
  3. `t8_proposta_teste.py` 2x: propostas 31591 (Alfa, R$ 1.890, 7 dias) e 31595 (Beta, R$ 1.650, 21 dias). Convites na T6. Cliente/Solicitante Desk novo "[TESTE] Fornecedor Beta IAG-307" (fornecedor.beta.iag307@teste.local).
  - Apagar so com OK do dono.

---

### 2026-11-25 - ORGANIZACAO DA PASTA deskskills (so arquivos locais; nada no Desk)
- Raiz limpa: docs soltos movidos para `docs/` -> `docs/nexo/produto` (mapa_de_uso, mapa_configuracoes, plano_modulo_compra_automatica, nexo-ux-figma-make, NEXO_Configuracoes.docx/.pptx, 01_Nexo_Documentacao_e_Parecer_Tecnico, 03_Nexo_O_que_e_e_Modulos, Nexo_Plano_de_Melhorias), `docs/nexo/sustentacao` (SUPORTE_NEXO, 02_Nexo_Plano_de_Sustentacao_N1_N2_N3), `docs/nexo/relatorios` (RELATORIO_*, RELEASE_NOTES*, ONE_PAGE_CUSTOS_ANDAMENTO), `docs/ambientes` (MAPA_TELAS_FUNCIONALIDADES_IAGENTICS, BD Azure), `docs/outros-projetos/cmdb` (CMDB-*).
- Arquivado em `_arquivo/` (nada apagado): `_claude_scratch`, `nexo-desk-proxima-fase` (skill do roadmap de setembro, concluido), `Skills/maestro-skill.md` (copia antiga da skill), `tools/build-sistema-docs.mjs`.
- NAO movidos (scripts usam caminho fixo): `_revisao`, `maestro-desk-manager`, `nexo-regressao`, `nexo-carga`, `backups_desk` + `backup_ambiente.py`; projetos com memoria propria: `deskmail`, `deskskills notas fiscais`, `nexo-v2`.
- Scripts do agente OpenBot trazidos para `_revisao/r41_cvhhmg`, `r42_hmg_vinicius`, `r43_doc_tecnica` (caminhos ajustados; 26 .py compilam). Backup desta memoria antes da edicao: `memory.md.bak-20261125`.

---

### 2026-11-25 - DOCUMENTOS DA IMPLANTACAO cvhhmg REUNIDOS EM docs/
- Nova pasta `docs/nexo/implantacoes/cvhhmg/`: README (resumo + pendencias), `SOLICITANTES_planilha_recebida_2026-11-23.xlsx`, `solicitantes_cvhhmg_conferencia.csv`, `prints/` (conferencia + 3 formularios), `e2e_cvhhmg_log_final.txt`, `Email_TI_clonagem_de_ambientes.md` (rascunho do e-mail de 23/11 revisado com os achados de 24/11; NAO enviado). Originais continuam em `_revisao/r41_cvhhmg/`.
- README da raiz atualizado (tecnica + implantacoes). Copia temporaria dos PDFs em OpenBot\Shared removida.

---
### 2026-11-25 - R43: DOCUMENTACAO TECNICA POR MODULO (PDF) - ENTREGUE (so leitura no Desk)
- Saida: `docs/nexo/tecnica/Nexo_Tecnico_00..09_*.pdf` = 00 Sumario e mapa (jornada x modulo x Maestro, matriz Table x Maestro L/G, relacionamentos por codigo, equivalencia iagentics x cvhhmg, como mudar com seguranca), 01 Casca e Abertura de RC (8238/8286/8657/8653), 02 Alcada e Configuracoes (8162/8276), 03 Central de Compradores (8784, 36 acoes, guard por acao, eventos T21), 04 Central de Cotacoes (8195), 05 Fornecedores e Portal (8451/8474), 06 Operacoes de Cotacao/negociacao/OC (8495/8557), 07 Spend e Torre (8197/8704), 08 Master Data, integracoes, crons e embeds (8684), 09 Dicionario de Tabelas (28 Tables, campos, quem le/grava).
- Gerador reproduzivel em `_revisao/r43_doc_tecnica/`: `extrair.py` (iagentics, so leitura -> inventario.json), `src/<Maestro>/<Bloco>.txt` (copia do codigo publicado em 25/11, CONTEM tokens de webhook: nao compartilhar), `analisar.py` (analise estatica -> analise.json), `conteudo.py` (textos por modulo, escritos a mao), `build.py` (HTML -> PDF via Playwright; correcoes manuais em MANUAL p/ acoes em blocos HTTP). Para atualizar: extrair.py -> salvar src (script no historico) -> analisar.py -> build.py.
- Achados novos: (1) **8557 "Negociacao Automatica (IA)" esta VAZIO** (so BEGIN_init); a negociacao automatica real esta no 8495 (SalvarRegrasNegociacao/AvancarRodadaNegociacao/PararAutoNegociacao, T12). (2) Tables **3, 19, 29, 31, 38, 40, 42 nao sao usadas** pelos 15 Maestros (legado); perfis/compradores vigentes ficam na T21 (`PERFIL:`/`COMP:`), nao na T42/T28. (3) 8238 `submit_rc` abre 1 chamado no Desk por pacote e sobe anexos na T1 -> **no cvhhmg a T10 (RC) foi criada sem anexo: anexos de RC devem falhar la** (confirmar). (4) 8238 cria solicitante automatico; status da RC: Pendente abertura de chamado -> Aberto | Aguardando Aprovador Indicado | Erro ao abrir chamado.
---

### 2026-11-25 - R42: OPERADOR VINICIUS FERREIRA NO iagenticshmg + MASTER NO NEXO
- Operador criado: chave **9**, login `vinicius.ferreira`, e-mail vinicius.ferreira@iagentics.com.br, perfil **4 Administrador** (igual Ronaldo), Admin S, Acesso S, BoasVindas on, MudarSenha on, senha aleatoria NAO guardada (1o acesso: e-mail de boas-vindas ou "Esqueci a senha"). Grupo principal ficou 000001 "Suporte - Nivel 1" (pedido 000034 foi ignorado pela API). Microsoft off.
- Nexo hmg (Central de Compradores 8545, `SalvarPerfil` com ctx do master): perfis **master, comprador, gestor, superaprovador** (evento chave 28125). HomePerfil dele: papeis solicitante/aprovador/comprador/gestor. Embeds do hmg (Nexo 000005, Catalogo 000002, Torre 000001) sem restricao de perfil.
- Achado: lista de perfis do hmg tem dezenas de perfis de teste `e2e...@teste.local` desativados (residuo antigo; apagar so com OK).
- Script: `_revisao/r42_hmg_vinicius/criar_vinicius.py` (idempotente: se o operador existe, so atualiza o perfil Nexo).

---

### 2026-11-24 - DOCUMENTOS ENTREGUES (sem alteracao no Desk)
- `docs/nexo/produto/Nexo_Plano_de_Melhorias.md`: analise de produto (jornada, benchmark, fases destravar -> dia a dia -> escala -> diferenciais, indicadores). E-mail continua SMTP (Ronaldo descartou "vincular e-mail" OAuth; risco: Microsoft encerrando SMTP basico no M365).
- `docs/nexo/produto/01_Nexo_Documentacao_e_Parecer_Tecnico.md`: doc de entrada + inventario (chaves iagentics x cvhhmg) + parecer (risco #1: codigo sem git).
- `docs/nexo/sustentacao/02_Nexo_Plano_de_Sustentacao_N1_N2_N3.md`: N0 automacao, N1 atendimento/qualidade de uso, N2 tecnico/testes, N3 so critico (Ronaldo + suporte Desk); SLA P1-P4 com tempos de escalonamento, runbooks, checklist de implantacao, RACI, fases sombra/assistida/autonoma.
- `docs/nexo/produto/03_Nexo_O_que_e_e_Modulos.md`: doc funcional (12 modulos com status OK/ressalva/nao ligado).
- E-mail ao TI da CVH sobre clonagem de ambientes: redigido no chat (23/11), NAO enviado.

---

### 2026-11-24 - R41: E2E NO cvhhmg 19/19 + 3 DEFEITOS DA MIGRACAO CORRIGIDOS NO DESTINO
- E2E: `_revisao/r41_cvhhmg/e2e_cvhhmg.py` reaproveita `nexo-regressao/e2e_fluxo.py` SEM alterar (`e2e_cvhhmg_ctx.py` traduz TablesMaestroN origem->destino pelo `migracao_cvhhmg_log.json`, usa webhooks do destino e injeta `descricao` no convite p/ fornecedor novo). 1a rodada 1/11 -> final **19/19, residuo 0** (`e2e_cvhhmg_log_final.txt`).
- **Defeito 1 (permissoes):** migrador copiou TPerms pelo NUMERO do perfil; no cvhhmg o 4 e "TI - Sistemas e BI - Administrador" e o operador da API (191 Ronaldo, login rbueldo) e perfil **18 "TI - Geral - Administrador"** -> toda escrita dava "1.4 Este metodo nao pode ser acessado diretamente". Fix `fix_perms.py --todas`: perfil 18 incluido nas 28 Tables 000010-000037 (colunas e cabecalho conferidos iguais). Backups `r41_cvhhmg/backup-tables/`. **Hipotese: INCIDENTE-000004 (Tables 3/5/28/29/42 do iagentics) e o mesmo problema de CodPerfil - confirmar.**
- **Defeito 2 (refs de Table nao traduzidas):** 98277 `_put(H, 11` -> 20 (OCs iam para Nexo_MasterData_FornecedoresERP) e 98273 `_put(H, 8` -> 17 (Nexo_RFQ_Config). `fix_maestros.py`, backups `_revisao/backups/FIX-TABLEREF-cvhhmg-98277-20261124T024455` e `-98273-20261124T024500`. `auditoria_tables.py`: 15/15 Maestros com refs iguais a origem traduzida. Causa no migrador: remapeia `TablesMaestroN` e `*_TID` mas nao `_put(H, N)` em alguns casos.
- **Defeito 3 (master):** SalvarPerfil exige 1 master na tabela de acessos; registrado PERFIL master Ronaldo (operador 191) na T26 do cvhhmg (evento 523).
- Limpeza: 4 OCs de teste que cairam na T11, 34 eventos de teste na T26, usuarios fornecedores de teste 11834-11836 apagados; residuo final 0 (`residuo_total.py`). Flag aprovacao_gestor e faixas de alcada voltaram ao original.
- Pendente (decisao Ronaldo): tirar perfis 4/5 que ganharam acesso as Tables por engano; rotulos "Status"/"Solicitante" trocados na Table 10 (C32/C33 - o Nexo usa certo); **corrigir os 3 defeitos no migrador (8923)**; instalar Agente de Gestao no cvhhmg (SUP.url vazio -> botao Suporte oculto); SMTP no cvhhmg (Table 13 vazia).

---

### 2026-11-23 - R40: 38 SOLICITANTES DA CVH LIBERADOS NO NEXO DO cvhhmg
- Planilha SOLICITANTES.xlsx (38 pessoas, 12 deptos): todas ja existiam ativas no cliente 705 COOPERATIVA VEILING HOLAMBRA - MATRIZ SP (ambiente clonado da producao) -> nada criado.
- Embed **000005 "Solicitacao de Compras - Portal"** (Maestro NEXO 98272) estava aberto aos 3.049 solicitantes; agora `PermUsu` = so os 38. Solicitante = perfil padrao do Nexo (nada na tabela de acessos). Conferencia `relatorio.py` (38/38) + prints do formulario por usuario (`prints_portal.py`, 0 erro JS).
- **APRENDIZADO/INCIDENTE (2 min, so hmg):** PUT /EmbedMaestro le `CodMaestro` como `[{"98272":"NEXO"}]` mas exige gravar `"98272"`; reenviar o lido DESLIGA o embed do Maestro sem erro. `PermUsu` so aceita gravar como LISTA de codigos (`["1079",...]`); CSV e JSON-string viram `[]`. Restaurado na hora. Backup `r41_cvhhmg/backup-embed-000005-*.json` (desfaz = abre para todos).
- "Minhas Cotacoes - Portal" (000004) mantido aberto (fornecedores convidados viram solicitantes novos).

---

### 2026-11-23 - R39: 1a MIGRACAO REAL (iagentics -> cvhhmg, Veiling Holambra homologacao)
- Bloqueio 1 ("chaves do ambiente cvh"): clone da producao mantem webhooks `cvh.` nos Maestros antigos; o migrador lia o prefixo do 1o webhook. Fix no `r20_migrador_backend.py` (resolucao de identidade e guarda `par()` passam a decodificar o prefixo real do token da API). Publicado no 8923 (backups `R22-MIGRADOR-8923-20261123T163511` e `-20261123T205702`).
- Bloqueio 2 ("Voce atingiu o limite contratado" ao criar Table): era cota de Table com **Anexo=S**; fallback `sem_anexo` cria com Anexo=N (`a_criar_table`).
- Resultado (`_revisao/execute_migration.py`, log `_revisao/migracao_cvhhmg_log.json` com mapa completo): 28 Tables **000010-000037** (mapa origem->destino: 1->10 ... 42->37), 15 Maestros **98269-98283** na pasta Nexo Compras (8238->98272 NEXO, 8784->98283, 8495->98277...), 3 Crons (CRON_comprai_auth 000013 com chaves do cvhhmg, CRON_SLA_Alcada 000012, CRON_FUP_RFQ 000014), 5 Embeds (000002 Torre, 000003 Catalogo, 000004 Minhas Cotacoes, 000005 Solicitacao de Compras, 000006 aba Nexo). Divergencia reportada: rotulos C32/C33 da T10.
- Conexao local: `maestro-desk-manager/.env.cvhhmg` (operador 191 rbueldo). cvh (producao) NAO tem Nexo.

---
### 2026-11-16 13:00 - R38: 1a MIGRACAO REAL falhou 'Login ou Senha Incorretos' ao criar Nexo_RC_Compras (destino digitado cvhhmg)
- Causa: as chaves do Ronaldo sao do ambiente **cvh** (login ok; cvh.desk.ms le 12 Maestros ADP/CVH e 5 Tables = parece ambiente real do cliente). cvhhmg.desk.ms recusa o token. Nada foi criado em cvhhmg nem em cvh.
- Bug do Migrador: lista_toda tratava {erro} como lista vazia -> destino parecia vazio -> modo preservar -> erro so no 1o PUT. Corrigido: lista_toda levanta Falha com o erro e a dica do prefixo (publicado, backup R22-MIGRADOR-8923-20261116T130008; mock A 29/0; r38_teste_conectar.py: cvhhmg recusa na conexao, cvh conecta).
- Chaves foram coladas no chat: recomendado gerar novas apos os testes. Scripts r38_* leem as chaves de env (DST_OP/DST_AMB), nao gravam.

---

### 2026-11-16 12:42 - R37: MIGRADOR marca so Tables USADAS + organiza o destino (publicado 8923, backup R22-MIGRADOR-8923-20261116T124157)
- Pagina: Tables comecam desmarcadas e autoTables() marca so as usadas pelos Maestros = 22 (1-12,17,18,20-23,25-28); 19/29/31/38/40/42 sem referencia nos 15 fluxos (r37_tables_extras.py) ficam listadas desmarcadas. Numeracao preservada 1..28 com 6 reservadas.
- Backend: a_criar_maestro chama organizar_destino (cria pasta 'Nexo Compras' no destino e move o Maestro; falha nao bloqueia, volta em 'pasta').
- Mock A 29/0, B 28/0, C 27/0 (Desk falsa com listapastas/pasta/mover).

---

### 2026-11-16 - R35/R36: PASTAS DE MAESTROS + MIGRADOR SO DO NEXO (publicado no iagentics)
**Pastas (recurso novo do Desk):** rotas achadas no Controller.min.js do Painel: POST `/Maestro/listapastas` {Arvore:"true"} ou {CodDir:n}; PUT `/Maestro/pasta` {Nome,PastaPai} (criar) ou {Chave,Nome} (renomear); DELETE `/Maestro/pasta` {Chave}; PUT `/Maestro/mover` {Chaves:[...],TipoItem:"M"|"D",Destino:n}. `/Maestro/lista` aceita `CodDir` em Dados (filtra pela pasta; sem CodDir = todas). Mover NAO muda Token/TokenGet/Versao/Fluxo (conferido). iagentics organizado (`_revisao/r35_pastas.py <amb> [--apply] [--so piloto] [--desfazer]`, estado em `backups/R35-PASTAS-*`): 1 Ferramentas (8969), 2 VOT (10), 3 DeskMail (3), 4 GA (10, inclui 9112 que nenhuma busca achava), 5 **Nexo Compras (15)**, 6 Nexo Manager (8923/8936/9038/9052), 7 NexoSpend NF (8). Raiz vazia. hmg NAO organizado.
**Achados:** /Maestro/lista devolve no maximo 15 por chamada e nao pagina (start/limit/Pagina ignorados); com 51 Maestros o metodo de 5 ordenacoes via so 38. Inventario antigo levaria GA/DeskMail/VOT/Calculadora + Tables Teste_*/NexoSpend/etc. A casca do 8238 tinha `SUP={url:'...token=iagentics.8936...'}` (botao Suporte -> agente da origem) = residuo que BLOQUEAVA o botao Migrar na simulacao.
**Migrador (8923, backup `R22-MIGRADOR-8923-20261116T113916`):** inventario = Maestros da pasta "Nexo Compras" (PASTA_NEXO; erro claro se a pasta nao existir ou se listar menos que o total), Tables `Nexo_*` (sem Nexo_Manager_*) = 28, embeds desses Maestros = 5 (000004/5/6/12/13), crons CRON_comprai_auth + webhooks para Maestros do Nexo = 3 (000002/3/4). `limpar_excluidos`: webhook da origem para Maestro que nunca migra (agente/Manager/Suporte) vira '' (botao Suporte fica oculto no destino ate instalar o agente e preencher SUP.url; s2_build.casca recusa casca que ja tem suporte -> precisa script proprio para so trocar a URL).
**Testes:** `r36_validar_nexo.py` (backend real local, origem so leitura): 15/15 simulacoes sem residuo, nenhuma dependencia fora do Nexo; mock A 28/0, B 27/0, C 26/0 (`r20_teste_mock.py` atualizado p/ escopo Nexo); deploy conferido ao vivo; `r26_teste_ui_inv.py` ao vivo: 15 Maestros/28 Tables/5 Embeds/3 Crons, 0 escritas, 0 erro JS; regress RFQ-02, FORM-01, MIA-01 OK.
**Pendente:** migracao real em destino real (teste do Ronaldo); risco de cota de schema no destino (cria Table e corrige colunas no mesmo dia; 28 Tables + 14 reservadas); instalar agente no destino + preencher SUP.url; agente (8936) ainda conta 38 Maestros (mesmo limite de 15 da lista, afeta so a visao do Manager).

---
### 2026-10-16 — S2: SUPORTE / TICKETS DO NEXO (botao na casca + aba Tickets no Manager + diagnostico + Auto Fix) — PUBLICADO em iagenticshmg e iagentics
**Doc de apresentacao:** `deskskills/SUPORTE_NEXO.md` (modelo de sustentacao N0-N3, SLA P1-P4, pipeline, e-mails, seguranca, KPIs, rituais, fases, o que esta no ar).
**Arquitetura:** tickets = CHAMADOS NATIVOS do iagentics (e-mail ao solicitante/observadores pelo proprio Desk) + Table **56** `Nexo_Manager_Suporte` (C26 tipo T|C|F, C27 cod chamado/config/prefixo, C28 prefixo, C29 etapa, C30 json `z:`zlib). Auto-categorias 7997 Bug, 7998 Duvida, 7999 Configuracao, 8000 Acesso, 8001 Melhoria (grupo 000006 Suporte - Sistemas, subcat Desk Manager 005505/005518, tipos Erro/Duvida/Configurar/Liberar/Solicitar; sem portal). Maestro **9038** "Nexo Manager - Suporte" (backend; aceita `cli` assinado pelo agente do ambiente com o segredo da T43, `acao` tk_* com o ticket do Manager, `auto_diag` interno). Fluxo do botao: casca -> Agente de Gestao do ambiente (`sup`: valida ctx NX com CST_NX_SECRET lido do NEXO) -> 9038 (assinatura `sup|prefixo|acao|ts|json`). Diagnostico automatico ao abrir Bug/Config/Acesso (9038 chama a si mesmo, timeout 4 s).
**Agente de Gestao v1.3** (8936/8571): `diagnostico` {maestro,tela,quando} (saude do Maestro da tela + chamados, falhas 30 min apos/24 h antes, Tables sem leitura, GET real da tela via CST_NX_FRAMES_B64, riscos; confianca alta/media/baixa; resumo p/ cliente), `codigo_bloco` {chave|nome,bloco} (mascarado __Sn__, devolvido em **base64** porque a plataforma troca chaves duplas na resposta), ponte `sup`. **Agente de Correcao** (iagentics 9052, hmg 8585; segredo proprio em `r20_inv/suporte_deploy.json` e linha F na T56): `fix_aplicar`/`fix_desfazer` (edicoes buscar/trocar unicas e reversiveis no codigo mascarado, sha do mascarado tem que bater, ast.parse, chaves duplas iguais, cp1252, palavras proibidas; PUT do fluxo e conferencia de que so o bloco mudou; recusa Maestros do Manager/agentes). Auto Fix: IA do Desk propoe -> hmg (se houver equivalente por nome; mapa em Equipe e SLA) -> "Aprovar" exige digitar APLICAR -> etapa Validacao + e-mail; "Verificar execucoes" desfaz sozinho se o bloco voltar a falhar.
**Etapas x status nativo:** novo 000001; diagnostico/triagem/correcao/aprovacao 000006; validacao 000005; resolvido 000002; cancelado 000003 (finalizar exige PrimeiroAtendimento=S: o backend marca na 1a acao humana; SegundoAtendimento=S ao finalizar). Interacoes "em nome" do operador do Manager (CodOperador, com fallback). Historico/comentarios do Desk voltam com entidades HTML -> html.unescape.
**Aprendizados:** a plataforma recusa codigo com as palavras importlib/exec(/eval(/__import__/subprocess/statistics/pickle/marshal MESMO EM STRINGS (lista quebrada com "~"; s2_build.checar barra); AutoCategoria sem subcategoria/tipo = "Categoria/Tipo obrigatorio"; PUT /ChamadosSuporte devolve lista ['MMAA-NNNNNN']; Set-Content do PowerShell grava BOM (s2_build.ler usa utf-8-sig).
**Arquivos (`_revisao/`):** s2_suporte_backend.py, s2_comum_fix.py, s2_corretor_backend.py, s2_agente_suporte.py (ja embutido no r24_agente_backend.py via s2_patch_agente.py), s2_casca_suporte.js/.css, s2_mgr_tickets.html/.js (embutidos no r20_migrador_page.html via s2_patch_fontes.py), s2_build.py (montagem), `s2_deploy.py <amb> [--apply] [--so infra,sup,agente,corretor,casca,manager]` (backups S2-*), r24_deploy_agente/r28_deploy/r20_deploy_migrador ajustados p/ montar pelo s2_build. Router do 8923: Migrador nao clona "Nexo - Agente de Correcao" nem "Nexo Manager - Suporte" (conferido: inventario 24 Maestros, sem eles nem Table Nexo_Manager_*).
**Testes:** s2_teste_montagem.py 0 falhas; s2_teste_local.py (backend real) 0; s2_teste_agente_local.py 0; s2_teste_ui.py (casca 1366/390 + aba Tickets) 0; s2_e2e_hmg.py (Maestro com bug real -> ticket -> diag 15 s -> IA -> aplicar -> execucao ok -> verificar -> desfazer exato -> limpeza) 0; s2_teste_live.py hmg/iagentics 0; s2_teste_live_mgr.py OK; regress SHELL 6/6, FORM 4/4, MIA-01 1/1; r28_verificar_manager OK. Chamados de teste 1026-000003..000010 CANCELADOS (e-mails de abertura foram para ronaldo.bueno). `s2_cancelar.py <cod>` cancela pelo backend.
**.env:** `maestro-desk-manager/.env` restaurado a partir do `.env.recuperado` (o quebrado ficou em `.env.quebrado`).
**Pendente:** monitoramento em segundo plano apos o fix (hoje botao "Verificar"); fase 4 (relatorio mensal, agrupar problemas); novos clientes: criar o Cliente no iagentics para o solicitante cair nele (hoje: cliente mais comum do dominio, senao cliente 1); acesso ao Manager continua so p/ operadores do deploy (`--operadores`); Auto Fix em blocos HTML/JSONata sem checagem de sintaxe (so diff).

---


### 2026-10-16 12:39 — R29: Maestro orfao Nexo_RFQ_Agent_UI APAGADO (iagentics 8731, hmg 8544) com OK do Ronaldo
Origem: criado em 29/09 (IAG-42, _migra_criar_ui_maestro.py) para hospedar a tela do 8195 via proxy; o 8195 foi restaurado no mesmo dia e o 8731 ficou orfao. Falha unica 29/09 18:03 ('500-Expecting value', fluxo vazio durante a troca). Rechecado antes: 0 referencias em Maestros/embeds, ultima execucao 29/09 (hmg: 0). Script _revisao/r29_apagar_8731.py <amb> [--apply] (backup R29-APAGAR-ORFAO-*, DELETE /Maestro, confere). Depois: grafo do agente sem 8731/8544 e sem chamadas a eles (iagentics 26 Maestros, hmg 16); regress SHELL-comprador 1/1 (RFQs visiveis).
.env do iagentics restaurado do .env.recuperado (copia do corrompido em .env.corrompido-20261016, sem segredo); _dm_conn e 
23_env voltaram a funcionar.
Sugestao em aberto: o agente mostra 'bloco iniciou e nao terminou' quando o log traz o erro sem o nome do bloco (ex.: 'PARSE_X Iniciando... 500-msg'); da para mostrar a msg real.

---

### 2026-10-16 — R28: PESQUISA DE SATISFACAO (popup no Nexo + aba "Satisfacao" no Nexo Manager) — PUBLICADO 16/10 12:16-12:19 em iagenticshmg (8545/8571/8533) e iagentics (8784/8936/8238/8923); ao vivo: r28_teste_live.py 10/10 nos 2 (usuario [TESTE REG], residuo 0), r28_verificar_manager.py OK, regress SHELL 6/6 (via r28_regress_runner.py, que usa o .env.recuperado)
**Fluxo:** casca (8238/8533) chama `PesquisaSatisfacao` no Central de Compradores (8784/8545, frame `mia`) 1,8 s apos abrir; mostra o popup se nao respondeu no trimestre, nao adiou nas ultimas 24 h e nao pediu "Nao mostrar novamente". 3 passos: geral/navegacao/velocidade (1-5) -> nota 1-5 ou "Nao uso" por modulo do perfil (solicitante 3, gestor 4, comprador 6, master 9) -> NPS 0-10 + comentario. Esc/X/"Agora nao" = adiar 24 h. Nao aparece com `navigator.webdriver` (regress.py nao e bloqueado).
**Dados:** Table 21: Campo26 `SATISF:<email>`, Campo27 `PesquisaSatisfacao` (resposta) ou `PesquisaSatisfacaoFlag` (json tipo adiar|nunca|reativar), Campo29 data, Campo30 ciclo `AAAA-Tn`, Campo31 json. Guard HMAC `qualquer` (mesmo do SalvarAusencia). Para reativar alguem: gravar Flag `{"tipo":"reativar"}`.
**Agente v1.2** (8936/8571): acao `satisfacao` {dias} (medias, NPS, distribuicoes, por modulo, por perfil, "nao mostrar", respostas/comentarios); `uso` ignora PesquisaSatisfacao*. **Manager 8923:** aba Satisfacao (KPIs, resumo CS, comparativo, mapa modulo x ambiente, distribuicoes, por perfil, comentarios com filtro, CSV, PDF); `AGENTE_ACOES` + satisfacao.
**Arquivos:** `_revisao/r28_pesquisa_backend.py`, `r28_pesquisa_casca.css/.js`, `r24_agente_backend.py`, `r20_migrador_backend.py`, `r20_migrador_page.html`, `r28_deploy.py <amb> [--apply] [--so cc,agente,casca,manager]` (backup `R28-PESQ-*`, confere pos-PUT; ordem cc->agente->casca->manager), `r28_env.py`, `r28_pull.py`, testes `r28_teste_local.py` (37 checks) e `r28_teste_ui.py` (casca + Manager, 1366/390) = 0 falhas nos 2 ambientes; dry-run OK nos 2. Shots `shots/r28_*`.
**ATENCAO:** `maestro-desk-manager/.env` (iagentics) foi sobrescrito em 16/10 03:13 (conteudo "agr com"); `_dm_conn`/`dm_deploy`/`r23_env.Amb("iagentics")` falham. `r28_env.amb()` usa o `.env.recuperado` (login OK). Restaurar o `.env`. Manager vivo usa prefixo "Iagentics" (I maiusculo) - o r28_deploy le do vivo.

---


### 2026-10-15 — NEXOSPEND NF (app novo, separado do Nexo Compras) — NO AR no iagentics
**Projeto local:** `deskskills\deskskills notas fiscais\` (maestros/ fonte Python, tables/ definicoes+estrutura, embeds/pagina.html, crons/, tools/). Padrao de nome: `NexoSpend NF - <o que faz>`. Estado (chaves) em `estado.json`; segredo HMAC em `.segredos.json` (local).
**Objetos:** Maestros 8950 Interface (embed 000016 "NexoSpend NF" menu do operador; ticket HMAC 12 h), 8951 Recebimento, 8952 Motor, 8953 API (leituras), 8973 Decisoes e Configuracoes, 8972 Leitura de PDF (OCR). Tables 44 Configuracoes, 45 Notas, 46 Fornecedores, 47 Categorias (40 subcats v1), 48 Regras, 49 Recomendacoes, 50 Usuarios e Perfis, 51 Auditoria, 52 Cambio PTAX, 53 Avisos, 54 Arquivos. Crons 000005 CRON_nexospend_auth (copia do auth), 000006 CRON_nexospend_motor (06:00).
**Deploy:** `python tools/deploy.py [alvos] --apply` (junta comum.py + modulo, poda funcoes nao usadas via AST, minifica por token, acentua literais de tela, checa {{/exec/cp1252, confere apos PUT). Teste local do codigo montado: `tools/local.py`. Testes: `carga_demo.py` (74 casos = gabarito), `ver_recs.py`, `verif_ao_vivo.py` (negativas), `teste_e2e.py` (30/30), `teste_ui.py` (20 telas, 0 erros JS). Exportacao: `exportar_publicado.py`.
**Aprendizados da plataforma:** Table com Anexo=S -> "limite contratado" (arquivos vao comprimidos na T54); criar Table com muitas colunas tambem bloqueia -> criar com 1 e editar; coluna text >=70 KB; Table remove `<...>` (gravar JSON comprimido `z:`+zlib/b64url); `exec(` e `statistics` proibidos no Python; threads ok; OCR via bloco HTTP `method: ocr` (RESPONSE_BODY tem \n cru -> json.loads strict=False); PUT do fluxo ~2,3x o tamanho do Python (limite ~150 KB).
**Pendente:** busca SEFAZ/NFS-e (certificado), e-mail de entrada nao testado com caixa real, avisos por e-mail (sem SMTP proprio), RFQ/contrato automatico no Nexo (decisao registrada + escopo CSV). Dados de demonstracao carregados (origem "Demonstracao"; botao em Configuracoes > Dados apaga).

---


### 2026-10-15 — R27: CALCULADORA MAESTRO E IA (embed novo no Painel, fora do Nexo; publicado so no iagentics)

**O que e:** Maestro **8969** "Calculadora Maestro e IA" + embed **000015** (menu do operador, sem Space/portal) + Table **55** `Calculadora_Maestro_IA` (C26 tipo CONFIG|SNAP, C27 data, C28 json; perm Administradores). Estado/segredo em `_revisao/r20_inv/calc_deploy.json`. Ticket HMAC 12 h igual ao Manager (operadores `4`). Universal: le TODOS os Maestros do ambiente (agrupa Nexo x Outros por nome); so grava na propria Table.
**Abas:** Tempo real (contratado/consumo do `rodape` do /Maestro/lista, execucoes por Maestro via /Logs/lista em paralelo, hoje, ritmo/dia, projecao 30 d, % do total, IA por execucao, custo, graficos, CSV, auto-atualizar) + "Uso de IA por Maestro" (acao `ia_resumo`, ~25-60 s); Simulacao (por jornada = modelo Nexo por RC com etapas editaveis/unidades por RC, cotacao, fornecedor, proposta, fixo; e por Maestro); Precos e plano (contratado, valor fixo, preco por execucao com modo excedente/todas, preco por chamada de IA; sem preco = custos em branco, nao inventa numero).
**Como mede:** execucao = cada start de Maestro (/Logs/lista `total`; so devolve as 15 mais recentes, Extra/Item NAO paginam nem filtram). Ritmo: medido entre fotografias SNAP (1 por hora quando a tela e aberta) ou estimado pelas ultimas 15 com janela minima de 1 dia (Maestros com 15 execucoes hoje mostram 15/dia = piso ate haver fotos). IA = `deskmanager.ai.prompt`: analisador AST (blocos HTTP = 1 por execucao; python = acao via if/CASE da arvore/despacho por funcao, laco conta 3, chamada sob if que nao e de acao = condicional, minimo 0) + amostra das 15 ultimas execucoes (request.info -> acao; log.info -> blocos que rodaram). iagentics: 21 pontos de IA em 9 Maestros; ~8-10 chamadas de IA/dia. Plataforma: contratado 9000, consumo ~11.400 (126%). O GET direto deste Maestro e servido como `{"BASE64": html}` (o do 8923 vem text/html).
**Testes:** `r27_calc_teste_analisador.py` (local), `r27_calc_teste_local.py iagentics|hmg` (backend real, TID=0, 9 negativas) 0 falhas, `r27_calc_teste_ui_local.py` (1366 e 390) 0 falhas, `r27_calc_verificar.py` ao vivo 12/12, `r27_calc_teste_ui_live.py` 0 erros JS. Deploy: `python r27_calc_deploy.py <amb> [--apply] [--operadores 4,10]` (hmg so dry-run OK, NAO publicado). Precos ainda nao preenchidos (dependem do contrato).
**Decisoes:** embed separado (nao faz parte do Nexo, como o Manager) e independente do Manager/agentes (mede so o ambiente onde esta instalado; para outro ambiente, publicar la com o deploy). "Nexo" e so o modelo de jornada padrao da Simulacao (mapeia Maestros por NOME: NEXO, Validacao (IA), Alcada, Central de Compradores, RFQ Agent, Sourcing, Portal do Fornecedor, Operacoes de Cotacao, Torre). Grupo "Outros" inclui Manager, Agente, NexoSpend e a propria calculadora. Analise de IA e jornada ficam no localStorage do navegador (em data:/iframe pode nao persistir; precos e fotos ficam na Table 55). Cada abertura/atualizacao da calculadora = 1 execucao (marcada "esta calculadora"). Sem cron de fotografias (evita gastar execucoes); fotografias so quando a tela e aberta (>=1 h entre elas).
**Achados:** `rodape` do /Maestro/lista = "Contratado: X Consumo: Y" (hmg: Consumo = soma exata dos totais dos logs; iagentics 11.4k < 14.4k da soma -> provavelmente ciclo mensal, nao confirmado com a Desk). `Analytics` por Maestro nao bate com nada (nao usar). request.info traz a acao (`acao` ou `case` no 8238; contem context_token -> nunca devolver bruto). 8238 gasta ~1 execucao a cada 20 min por `renovar_sessao` com tela aberta. A IA do Desk nao devolve tokens (`{"response":""}`): custo de IA so por chamada.
**Arquivos (`_revisao/`):** r27_calc_backend.py (acoes inicio, tempo_real, ia_resumo, amostra, analisar, salvar_config; placeholders __SELF_CHAVE__/__PREFIXO__/__SEGREDO__/__OPERADORES__/__CALC_TID__), r27_calc_page.html, r27_calc_deploy.py (montar/js_ascii/bloco_embed reaproveitados pelos testes), r27_calc_verificar.py, testes acima. Backup pre-PUT: `backups/R27-CALC-iagentics-8969-*`. Shots: `shots/r27_calc_*`.
**Proximos passos:** preencher precos do contrato (aba Precos e plano); confirmar com a Desk se o Consumo e mensal; publicar no hmg se desejado; opcional cron de fotografias e IA por ambiente via Manager.

---


### 2026-10-15 — R26: VALIDACAO "18 MAESTROS MAS MIGRA MENOS" + BACKUP JSON DOS AMBIENTES (tudo SO LEITURA no Desk)

**Pergunta do Ronaldo:** no Nexo Manager > Migrar ambiente, o dev (iagentics) tem 18 Maestros mas migra menos. **Resposta (conferida ao vivo):** `/Maestro/lista` = 18; inventario REAL do 8923 publicado (pagina aberta como o Painel + acao `inventario`, `_revisao/r26_teste_ui_inv.py`, 0 escritas, 0 erros JS) = **16 Maestros**, 37 Tables (de 38), 5 Embeds, 4 Crons. Excluidos DE PROPOSITO (codigo publicado = `r20_migrador_backend.py`): 8923 Nexo Manager (`SELF_CHAVE`/`SELF_NOMES`), 8936 Nexo - Agente de Gestao (`NAO_MIGRAR_MAESTROS`, filtra por NOME) e Table 43 `Nexo_Manager_Ambientes` (`NAO_MIGRAR_TABLE`). O "17" nao foi reproduzido: passo 1 da tela mostra total bruto ("18 Maestro(s)..."), e o hmg tem 17 (16 do Nexo + agente 8571). **Ronaldo aceitou: proposital, sem mudanca.** Melhorias oferecidas e NAO feitas (exigem OK, mexem no 8923): filtrar agente por conteudo em vez de nome; tela dizer "18 no ambiente, 16 migraveis". Scripts: `_revisao/r26_conta_maestros.py <amb>`, `r26_pull_8923.py`, `r26_pull_page.py`, `r26_teste_ui_inv.py` (saida `r26_ui_out.txt`). Copias temporarias do fluxo/pagina (com segredo/ticket) apagadas.

**Backup JSON (pedido do Ronaldo):** `deskskills/backup_ambiente.py <amb...>` (ex.: `python backup_ambiente.py iagentics hmg`) -> `deskskills/backups_desk/<prefixo>-<AAAAMMDDTHHMMSS>/`: `manifest.json` (totais + avisos), `maestros/<chave>-<nome>.json` (resposta completa de POST /Maestro: Fluxo, tokens, constantes), `tables/<NNN>-<titulo>.json` (estrutura POST /TablesCMaestro + registros `api.desk.ms/TablesMaestroN/lista`; sem paginacao, 550 registros vieram inteiros). Retentativa (4x) em Maestro/estrutura (o hmg devolveu resposta vazia 1x). Cada execucao cria pasta nova. Feitos 15/10: `iagentics-20261015T185244` (18/18 Maestros, 38/38 Tables, 1244 registros) e `iagenticshmg-20261015T185606` (17/17, 37/37, 1 registro); verificado relendo: fluxos validos e n. de blocos confere. **Lacuna:** Tables 3 (Nexo_RFQ_Compras), 5, 28, 29, 42 do iagentics so com estrutura — registros dao "Este metodo nao pode ser acessado diretamente" na API e na rota do Painel (mesmo problema de permissao/CodPerfil do INCIDENTE-000004, pre-existente). Backups contem segredos (SMTP, CST_*SECRET, Table 43): `.gitignore` (`*`) na pasta; nao compartilhar.


### 2026-10-15 (18:15-18:30) — R25-FALHAS: CORRECAO DAS 2 FALHAS DO NEXO MANAGER ("Onde quebrou") — nao confundir com "R25 Nexo Manager fase 2" abaixo

**Pedido do Ronaldo:** investigar e corrigir as 2 falhas listadas no Nexo Manager e subir para todos os ambientes com Nexo (iagentics e iagenticshmg). **Mapa de chaves iagentics -> hmg:** Sourcing 8451 -> 8536; Nexo_RFQ_Agent_UI 8731 -> 8544; Portal 8474 -> 8537; NEXO 8238 -> 8533; agente 8936 -> 8571 (lista: `r25_maestros.py <amb>`).
**Sequencia executada:** (1) diagnostico so leitura `r25_diag_falhas.py <amb> <chave> [n]` (fluxo + log.info em `_revisao/r25_live/`); (2) dry-run nos 2; (3) teste ANTES no hmg reproduziu o bug; (4) publicado no hmg (v1, depois v2 com erroMsg so com o motivo principal; o script faz upgrade da v1); (5) testes no hmg; (6) publicado no iagentics 18:27 + testes; (7) regress `python regress.py --only FORN-` 3/3; (8) `r25_saude.py <prefixo> <chave>...` (visao do Manager): iagentics 8451 0/15 falhas.
**Dica de ambiente:** no PowerShell usar `$env:PYTHONIOENCODING="utf-8"` (sem isso os prints com acento somem) e `;` em vez de `&`.

**8451/8536 HTTP_Enviar_Convite_RFQ SMTP 553 `<>` (CORRIGIDO e publicado nos 2 ambientes; backups `R25-CONVITE-*`):** quando o PARSE_Provisionar_Fornecedor recusa o convite (e-mail invalido, duplicado, fornecedor novo sem descricao, nao registrado) ele devolve ok=N/email="" mas o fluxo chamava o SMTP sempre -> 553 + copia de rastreio enviada sem convite + webhook devolvia `{"success":"true"}` do ultimo SMTP (tela do 8195 mostrava "Convite enviado"). A falha de 09/10 15:45 foi o FORN-02 (convite sem descricao). Correcao `r25_fix_convite.py <amb> --apply`: `PARSE_Provisionar_Fornecedor -> IF_Convite_OK (ok="S" e email!="") -> TRUE_Convite_OK -> SMTPs (inalterados)` / `FALSE_Convite_OK` devolve `{ok:"N", erro:{{erroMsg}}}` (campo novo erroMsg = motivo principal sem aspas). Testes: `r25_teste_convite.py` (recusas, 0 escritas) OK nos 2; `r25_teste_convite_ok.py <email> [amb]` caminho feliz OK no iagentics (convite + rastreio "Email Enviado!", T6/T10 limpas); regress FORN-01..03 3/3 (FORN-02 agora exige ok=N). **hmg nao tem SMTP (Table 4 vazia)**: convite valido no hmg cai em "Device or resource busy" (config, nao codigo); as 3 falhas do 8536 em 15/10 18:2x sao dos meus testes.
**8731 Nexo_RFQ_Agent_UI PARSE_Page_Html (29/09 18:03, "500-Expecting value: line 1 column 1"):** orfao (0 referencias em Maestros/embeds nos 2 ambientes, `r25_refs_ui.py`; hmg 8544 = copia, 0 execucoes). Falha unica no meio de 6 execucoes de depuracao da IAG-42, quando o Fluxo era gravado no formato errado (podia ficar vazio) -> json.loads(""). Nao se repete; so some da tela apagando o Maestro (aguardando OK do Ronaldo; o Migrador tambem o copia).
**Pendente:** (a) OK do Ronaldo para apagar 8731 (iagentics) e 8544 (hmg), com backup do fluxo antes, e tirar o Nexo_RFQ_Agent_UI da lista do Migrador (8923); (b) configurar SMTP (Table 4) no hmg; (c) o convite de teste "[TESTE R25]" foi enviado para ronaldo.bueno@iagentics.com.br (esperado).

**Arquivos alterados:** fluxos 8451 e 8536 (no Desk); `nexo-regressao/regress.py` (FORN-02); scripts novos `_revisao/r25_diag_falhas.py, r25_maestros.py, r25_refs_ui.py, r25_fix_convite.py, r25_teste_convite.py, r25_teste_convite_ok.py, r25_saude.py`.

---


### 2026-10-14/15 — RESUMO DA SESSAO "MIGRADOR -> NEXO MANAGER" (R20 a R25; detalhes de cada rodada nas entradas logo abaixo)

**Linha do tempo (o que foi feito, em ordem):**
1. **R20 (14/10)** Migrador de Ambiente: Maestro 8923 + Embed 000014 no menu do operador. Clona Tables (sem registros), Maestros (fluxo+constantes, tokens/host/prefixo/_B64/_LZSS remapeados, segredos CST_*SECRET novos), Crons e Embeds. Origem so leitura; destino nunca exclui.
2. **R20b (15/10)** 4 bugs (duplicacao na retentativa, Tables reservadas, simulacao, texto) + teste com Desk falsa `r20_teste_mock.py A|B|C`.
3. **R21** "embed nao carrega / tela em branco": o Painel monta o iframe com `data:`+type+`;base64,`+base64 -> embed de Painel precisa responder `{"type":"text/html","base64":...}` (HTML cru = branco). Bloco `PARSE_Page_Embed` quando vem `operador_cod`.
4. **R22** Pedido do Ronaldo: migrador so no Painel, sem "Nexo"; origem = ambiente ATUAL automatica (token do `CRON_comprai_auth`; precisa `fluxo["cron"]=["CRON_comprai_auth"]`); usuario digita so o destino; acesso por ticket HMAC 12 h so p/ operador 4; tudo marcado por padrao; mini app do Space (aba "Nexo") clonado ligado ao NEXO do destino.
5. **Ronaldo migrou para `iagenticshmg`** (credenciais em `maestro-desk-manager/.env.hmg`, helper `_revisao/r23_env.py` Amb("hmg"|"iagentics")). NEXO no hmg = 8533.
6. **R23** "nao consigo abrir RC no hmg": o formulario exigia Solicitante do Desk com o e-mail do operador. Agora cria automaticamente (`r23_rc_para_todos.py`), publicado no hmg (8533) e no iagentics (8238) como padrao: todo operador que entra no Nexo pode abrir RC.
7. **Documentos:** `deskskills/RELEASE_NOTES_2026-10-15.md` (08-15/10 + o que tem no Nexo) e `deskskills/RELATORIO_TAREFAS_NEXO.md` (todas as tarefas desde 25/09 + pendencias).
8. **R24 Nexo Manager fase 1:** 8923 renomeado "Nexo Manager" (embed 000014). Agente "Nexo - Agente de Gestao" em cada ambiente (iagentics 8936, hmg 8571), HMAC, so leitura. Table 43 `Nexo_Manager_Ambientes` (cadastro). Abas Ambientes + Testes e fluxograma (fluxograma SVG, "Onde quebrou": conta/Maestro/bloco/acao/quando).
9. **R25 Nexo Manager fase 2:** agente v1.1 (`uso`, `riscos`); abas Uso e relatorio CS (mapa de calor modulo x dia, comparativo entre clientes, resumo CS, CSV, PDF) e Bugs e riscos (todos os ambientes, CSV). (Em paralelo, outra rodada "R25-FALHAS" corrigiu o convite do 8451/8536 - entrada acima.)

**Estado publicado:** iagentics: 8923 Nexo Manager (abas Ambientes | Testes e fluxograma | Uso e relatorio CS | Bugs e riscos | Migrar ambiente), 8936 agente, T43 cadastro (iagentics + iagenticshmg), 8238 com auto-solicitante. hmg: 8571 agente, 8533 com auto-solicitante. Estado local: `_revisao/r20_inv/migrador_deploy.json` (chave 8923, embed 000014, segredo do ticket, operadores "4", mgr_tid 43) e `_revisao/r20_inv/agentes.json` (url+segredo dos agentes). Deploys: `r20_deploy_migrador.py [--apply] [--operadores 4,10]`, `r24_deploy_agente.py <amb> --apply`, `r24_registro.py --apply`. Testes ao vivo: `r24_teste_ui.py`, `r25_teste_ui.py`; mock `r20_teste_mock.py A|B|C` (25/24/23 OK).

**Decisoes tomadas:** Manager vive no iagentics (origem); acesso aos clientes pela opcao B (agente por ambiente, nenhuma chave de cliente guardada no iagentics); Migrador nao clona o agente nem Tables `Nexo_Manager_*`.

**Pendente / proximo:** (1) fase 3 usuarios por ambiente - AGUARDANDO resposta: so perfis do Nexo ou tambem operadores do Desk?; (2) fase 4 atualizacao para todos os Nexos - AGUARDANDO decisao (automatico x botao com piloto/rollback; recomendado botao); (3) fase 5 suporte/tickets por cliente + MIA; (4) migracao instalar e cadastrar o agente automaticamente; (5) snapshot diario de execucoes (historico por dia); (6) acentos nas mensagens de risco do agente; (7) hmg sem SMTP (Table 4 vazia); (8) gerar chaves novas do operador do hmg ao terminar; (9) embed Torre 000013 devolve HTML cru (provavel branco no Painel); (10) Maestro 8731 orfao para apagar (aguarda OK).

---




---



### 2026-10-14 — R20: MIGRADOR DE AMBIENTE (Maestro 8923 + Embed 000014 no Painel, menu do operador "Migrador de Ambiente")

**O que faz:** copia a estrutura do Nexo para outro ambiente Desk: Tables (colunas/permissoes, SEM registros), Maestros (fluxo + constantes), Crons e Embeds. Origem somente leitura (lista branca de POSTs de consulta no backend); destino nunca exclui; bloqueia origem=destino (prefixo, token e prefixo real lido do token de webhook, rechecado a cada escrita). Chaves digitadas na tela, nao gravadas; progresso (mapa origem->destino) no localStorage para retomar.
**Remapeamento:** URLs/tokens de webhook entre Maestros, TokenEmail (replyTo), host `{prefixo}.desk.ms`, CST_PREFIXO_AMBIENTE, constantes _B64 (decodifica/recodifica) e _LZSS (encoder novo compativel com o decode do 8238); Tables: modo PRESERVAR (destino sem Tables -> cria 1..42 na mesma numeracao, com Tables "_reservado_NN" desativadas nos buracos) ou REMAPEAR (TablesMaestroN, *_TID = N, chamadas de funcoes com parametro `tid`). Colunas CampoN<26 criadas como number (slot) e depois corrigidas para o tipo da origem; divergencia de nome e reportada. Cron de autenticacao recebe as chaves do destino; crons de rotina desligados por padrao; segredos CST_*SECRET novos.
**Plataforma (aprendizado):** ao SERVIR o HTML, a plataforma troca acentos por entidades e todo '&' isolado por '&amp;' (preserva '&&'); dentro de <script> isso quebra strings/regex -> o deploy converte nao-ASCII em \uXXXX e '&' em \x26 dentro dos scripts e proibe '&' no HTML. Python nao e afetado. `/Maestro/lista` pagina em 15: unir ordenacoes asc/desc.
**Testado:** local (exec do backend) e ao vivo: autoteste LZSS, login, negativas (chave errada, destino=origem, escrita com destino=origem nas 5 acoes), inventario 16/37/5/4, simulacao dos 16 Maestros com mapa ficticio = 0 residuos (tambem com Tables deslocadas +100), UI Playwright sem erro de console e sem chamadas de escrita. **NAO testado:** escrita real em destino (falta ambiente de destino). Scripts: `_revisao/r20_*`.

**2026-10-15 (R20b, so LOCAL, 8923 ainda com a versao antiga):** corrigidos 4 bugs: (1) retentativa cega duplicava objetos -> pagina nao repete escritas (marca "incerto") e backend `criar_seguro`/`achar` procura pelo nome (excluindo chaves pre-existentes do destino) antes de criar de novo; (2) Tables `_reservado_` nao sao mais criadas apos trocar para remapear; (3) simulacao desloca Tables +1000 quando o destino ja tem Tables; (4) texto: nao trocar as chaves do operador do destino (cron de autenticacao usa). Teste novo `r20_teste_mock.py A|B|C` (Desk falsa em memoria + pagina real no Chromium + backend real, origem real so leitura): A destino vazio + 504 injetados = 22/0 (sem duplicar, idempotente, fluxos = origem salvo tokens), B destino com Tables/Maestro = 21/0 (439 refs remapeadas), C numeracao comeca em 5 = 20/0. Regressao `r20_teste_local.py` ok. Falta: `python r20_deploy_migrador.py --apply` (aguardando OK) e teste em destino real.

**2026-10-15 (R25, NEXO MANAGER fase 2, publicado):** agente v1.1 (iagentics 8936, hmg 8571) com `uso` {dias} (eventos REAIS por modulo/dia das Tables 1 RC/20 rascunho/21 eventos/6 convites/10 timeline/7 propostas/11 OCs; ignora [TESTE REG]/Teste Regressao/E2E; KPIs, usuarios ativos, execucoes por Maestro) e `riscos` (SMTP T4, T5 bloqueada, convite sem e-mail, convites >7d, RCs aprovadas sem RFQ >3d, RCs abertas >5d, sem comprador/gestor, sem vinculo comprador x categoria, catalogo vazio, crons desligados). Manager ganhou abas "Uso e relatorio CS" (mapa de calor modulo x dia/semana com cor relativa por modulo, comparativo entre ambientes, resumo automatico para o CS, CSV, Imprimir/PDF) e "Bugs e riscos" (todos os ambientes: riscos + falhas das execucoes; filtro; CSV). Datas do log sao dd/mm/aa. Testado ao vivo `r25_teste_ui.py` (0 escritas, 0 erros JS) e mock A 25/0. Historico de execucoes por dia so existe a partir de snapshots (nao implementado; uso vem dos registros).


**2026-10-15 (R24, NEXO MANAGER fase 1, publicado):** 8923 virou "Nexo Manager" (embed 000014, menu "Nexo Manager"; backup `R22-MIGRADOR-8923-20261015T165712`) com abas Ambientes | Testes e fluxograma | Migrar ambiente. Arquitetura escolhida (opcao B): **"Nexo - Agente de Gestao"** em cada ambiente (iagentics 8936, hmg 8571; `r24_agente_backend.py`, deploy `r24_deploy_agente.py <amb> --apply`), so responde a pedido HMAC (acao|ts|params, janela 5 min) e so LE: `info`, `grafo` (Maestros, chamadas entre eles via tokens inclusive em constantes _B64/_LZSS, Tables usadas + teste de /lista, crons, embeds, total de execucoes), `saude_maestro` (ultimas 15 execucoes do /Logs/lista + log.info: bloco que falhou, codigo/mensagem, acao do request.info). Formato do log: "X Iniciando... X200-Concluido!"; o nome do proximo bloco cola na msg -> usar os nomes reais dos blocos; IF/CASE/TRUE/FALSE com 500-FALSE = normal. Cadastro: Table 43 `Nexo_Manager_Ambientes` (C26 prefixo, C27 nome, C28 url do agente, C29 segredo, C30 obs; perm so Administradores; `r24_registro.py`); segredos tambem em `_revisao/r20_inv/agentes.json`. Manager assina server-side (segredo nunca vai ao navegador; lista branca de acoes). Migrador nao clona o agente nem a Table Nexo_Manager_*. Testes: mock A/B/C 25/24/23 OK; ao vivo `r24_teste_ui.py`: 2 ambientes respondendo, fluxograma 17 nos/22 arestas (hmg, 0 falhas) e 18/23 (iagentics: 2 falhas reais - 8451 HTTP_Enviar_Convite_RFQ SMTP 553 destinatario vazio em 09/10; 8731 orfao), Table 5 bloqueada detectada, 0 escritas, 0 erros JS. Proximas fases: uso/mapa de calor + bugs + relatorio CS; usuarios; atualizacoes para todos; suporte/tickets + MIA.


**2026-10-15 (R23, publicado no hmg 8533 e no iagentics 8238; backups `R23-RC-TODOS-*`):** "nao consigo abrir RC" no iagenticshmg (credenciais em `maestro-desk-manager/.env.hmg`, helper `_revisao/r23_env.py`). Causa: `build_miniapp_form` (PARSE_MiniApp) exige um SOLICITANTE do Desk com o e-mail do operador; no hmg o Ronaldo nao tinha -> "Nao existe um solicitante ativo...". Correcao (`r23_rc_para_todos.py <amb> --apply`): se nao existir, cria o solicitante automaticamente (cliente mais comum entre solicitantes do mesmo dominio, senao entre todos; departamento/local copiados de um colega); com varios, usa o mais antigo. Verificado: hmg criou solicitante 20 (Desk Manager Ltda) e abre "Nova requisicao de compras" sem erro JS; iagentics regress SHELL 6/6 e FORM/IAG-30 4/4. A migracao futura ja leva isso (copia o 8238).


**2026-10-15 (R22, publicado 14:3x, backup `R22-MIGRADOR-8923-20261015T142638`):** pedido do Ronaldo: migrador fora do "Nexo", so embed do Painel; origem = ambiente atual automatico; so digita o destino; clonar (nunca mover). Feito: Maestro 8923 renomeado "Migrador de Ambiente" (token inalterado), embed 000014 "Migrador de Ambiente" so no menu do operador (sem aba Space/portal). Origem usa o token do `CRON_comprai_auth` (bloco PARSE_Authorization) - **aprendizado: o fluxo precisa listar o cron em `fluxo["cron"]=["CRON_comprai_auth"]`, senao a plataforma nao injeta o token (memoria vem vazia)**. Acesso: ao abrir pelo Painel (POST com operador_cod) o PARSE_Page_Embed injeta ticket HMAC 12 h so p/ operadores autorizados (state `operadores`="4", `--operadores 4,10` no deploy; segredo no state json); toda acao exige ticket. Login do destino: frase devolvida com HTTP 200 ("Esta faltando a chave...") nao e mais aceita como token. Tudo marcado por padrao (16 Maestros, 37 Tables, 5 Embeds incl. aba "Nexo" do Space). Testes: mock A 25/0, B 24/0, C 23/0 (inclui mini app do Space ligado ao NEXO clonado e migrador nao clonado); ao vivo `r22_teste_ui_live.py` (como o Painel abre) origem automatica + inventario + simulacao 0 residuos, 0 escritas, 0 erros; deploy verifica ticket so p/ op 4, sem ticket/adulterado negado, destino=origem bloqueado. "token not found!" = resposta do lambda para chamada SEM ?token= (nao veio do 8923; causa no Painel nao reproduzida). NAO testado: migracao real num destino real.


**2026-10-15 (R21, diagnostico "embed 000014 nao carrega", SO LEITURA no Desk):** embed 000014 tem config identica ao 000013 (Torre, que funciona): App Panel, Modal 1, PermPerf vazio, mesmo formato de CodMaestro. Logs do 8923: o Painel chamou 3x as 11:49-11:50 com POST `{prefixo, operador_cod:4, perfil_cod:4, grupo_cod:6, idioma, modo_escuro}` -> caminho FALSE -> HTML 30 KB em ~1 s, "Sucesso". Pagina abre sem erro em: direto, iframe sandbox, srcdoc, data:base64 (como o Painel faz nos DAs) e injetada via jQuery com os bundles do Painel (sem colisao de globais). Unica diferenca achada: em data:/srcdoc o localStorage lanca SecurityError (o 8704 tem shim) -> shim adicionado na pagina LOCAL (`r20_migrador_page.html`), dry-run e `r20_teste_local.py` ok. Nao reproduzido o "nao carrega"; falta o sintoma exato no navegador (F12). Scripts `_revisao/r21_*`.
**CAUSA ACHADA e CORRIGIDA (13:04, publicado no 8923, backup `R21-EMBED-8923-20261015T130443`):** o Painel monta o iframe do embed com `src = "data:"+x.type+";base64,"+x.base64` (mesmo formato do 8653, que devolve `{type:"text/html", base64}`). HTML cru vira `data:undefined;base64,undefined` = TELA EM BRANCO. Fluxo novo: FALSE de acao -> `IF_Chamada_do_Painel` ($exists operador_cod) -> TRUE `PARSE_Page_Embed` (python, `#python,response!`, base64 da pagina pre-calculado no deploy) / FALSE `PARSE_Page_Html` (GET direto continua HTML). Verificado pos-deploy: GET = HTML, POST com contexto do Painel = {type,base64} identico; `r21_teste_painel.py` (emula o Painel) novo = pagina com 12 botoes, antigo = vazio; `r20_teste_live.py` ok. Junto foi publicada a R20b. **Atencao:** o embed 000013 (Torre/8704) tambem devolve HTML cru -> provavelmente em branco no Painel (nao alterado).


---


### 2026-10-14 — R19: VALIDACAO DAS PLANILHAS/MODELOS DE CARGA (SO LEITURA no Desk; planilhas corrigidas geradas localmente)

**Pontos de upload ao vivo (unicos que sobem dados):** (1) 8276 secao 06 Master Data (CSV com VIRGULA ou XLSX, 1a aba, max 500/envio -> 8684 sincronizar -> T17, upsert por codigo); (2) 8653 pagina de importacao do catalogo (CSV , ou ;); (3) 8784 Fornecedores (CSV ; ou ,, lotes de 40, `descricao` obrigatoria >=15 chars e 3 palavras; existente so ganha a descricao, a CATEGORIA NAO e atualizada); (4) 8784 Centros de custo (CSV, cada envio substitui a arvore inteira, evento T21 CFG:centros_custo). Anexos do portal 8474/8195 nao sao carga de dados.

**Achados nos dados vivos:** T17 (505 itens) com categorias em CODIGO (TI-HARDWARE, EPI-PROTECAO... 39 distintas) em vez das 6 oficiais -> alcada por categoria/auto-aprovacao (T5 Chave 70 compara nome exato "TI e Tecnologia") e roteamento comprador<->categoria nao casam; conta_contabil 0%, ncm 63%, fornecedor_padrao 87% e aponta para 15 nomes que NAO existem na base de fornecedores; palavras_chave = texto repetido; 1 preco "1150,00"; unidade "Serviço" x "Servico"; 185 descricoes genericas ("Linha Premium 4"). Fornecedores: 1009, 0 com descricao (busca IA cai em categoria+nome), categorias misturadas (codigos + oficiais + "Compras - Material - Brinde/Doação"), nenhum de RH/EPI/logistica. Centros de custo: nenhum importado. T2/T23 vazias. Modelo do Master Data e CSV com virgula (Excel BR salva com ; -> upload quebra; usar XLSX).

**Gerado (raiz de `Downloads\nexo-desk-proxima-fase\nexo-desk-proxima-fase`):** NEXO_MasterData_Catalogo_parte1/2.xlsx (505 itens corrigidos, 12 colunas 100%), NEXO_Fornecedores.csv (1000 da base + 18 novos com CNPJ valido/example.com, descricao 100%), NEXO_Centros_de_Custo.csv (28 centros, 3 unidades), `_modelos_originais_do_sistema/` (3 modelos como o sistema baixa). Scripts: `_revisao/r19_*` (gerar, validar com as mesmas regras dos parsers). Validador: 0 falhas. NADA foi subido; aguardando OK do Ronaldo.

---


### 2026-10-12/14 — LEVANTAMENTO DE CONFIGURACOES do Nexo + PLANO de Compra Automatica (SO LEITURA; nada escrito no Desk)

**Entregaveis (raiz `C:\Users\Bueno\Documents\deskskills`):**
- `mapa_configuracoes_nexo.md` (v2): inventario de TODAS as configs dos 16 Maestros, com status OK/QUEBRADO/OCULTO/MORTO, efeito ligado/desligado e o que eu adicionaria (secao 5, proposta nao implantada).
- `plano_modulo_compra_automatica.md`: plano (nao executado) de compra 100% automatica (aprovacao + cotacao so com homologados).

**ACHADO CRITICO (nao corrigido, aguardando OK do Ronaldo):** T5 `Config_Alcada_RC` segue bloqueada para `/lista` (INCIDENTE-000004). O registro real e a **Chave 70** (rota singular `POST /TablesMaestro5 {"Chave":70}`); varri chaves 1-1300 e so existe a 70. So o **8238** le pela rota singular. Leem `/lista` (= vazio):
- **8276:** `PARSE_Carregar_Config` e `PARSE_Salvar_Config`. A tela mostra tudo OFF; o Salvar faz PUT sem Chave e nao grava nada.
- **8162:** `HTTP_Carregar_Config_Alcada`, `PARSE_Aprovar_RC`, `PARSE_Reprovar_RC`, `PARSE_SLA_Escalonar`. Inferido: o robo cai sempre em "NENHUMA REGRA ATIVA"; SLA e Slack/Teams nunca rodam.
- **8784:** `PARSE_CadeiaAprovacaoRC` e `PARSE_EditarRC` (a duplicidade na edicao nao funciona).

Estado real da Chave 70: C26 categoria=S (TI<=5000 Ana Ribeiro; Mkt<=3000 Carlos Mendes), C28 equipe=N, C30 auto=S (TI, C42=1500.50), C33 escal=N (C43/C44=10000/50000), C45 duplicidade=S (C46=30), C47 SLA=N, C49 delegacao=N.

**Bugs secundarios:**
- (a) O prompt do 8162 le os limites em C1/C2/C3 (500/10000/50000), mas a tela grava em C42/C43/C44.
- (b) `PARSE_Salvar_Config_RFQ` (8276) grava T8.C27/C28 (ERP) vazios, porque a tela nao os envia. Apaga o ERP ao salvar a RFQ (hoje ja estao vazios).
- (c) A seguranca SMTP (TLS/SSL) nao e gravada na T4.

**Correcao proposta (mapa 5.1):** trocar `/lista` T5 -> Chave 70 nos blocos acima; a tela salva sempre com Chave 70; o robo le C42/43/44 com fallback C1/2/3; preservar T8.C27/28. Teste de aceite: liga/desliga cada regra -> confere na Chave 70 -> classifica RC de teste -> limpa.

**Mapa de configs (resumo):**
- **T5 colunas:** C26-33 alcada, C34/C40/C41 MORTOS, C35-39 SMTP legado, C42-44 valores, C45/46 duplicidade, C47/48/51 SLA, C49/50 delegacao legada, C52-55 Slack/Teams, C56/57 gestor do requisitante.
- **T4 RC_SMTP (Chave 52):** OK.
- **T8 Config_RFQ (Chave 81):** C1 prazo 7, C2 min 1, C3-5 pesos 50/30/20, C6/C7 FUP 2/3, C8/C10 pesos historico/qualidade = 0 (sem tela), C9/C30/C31 conformidade, C29 instrucoes do Mapa, C27/28 ERP da OC, C32 mapa comprador (legado), C33 extras do fornecedor, C34-36 ERP do Master Data, C37/38 acompanhar OC.
- **T18 (Chave 278):** modo da validacao IA = equilibrado/leniente/rigoroso/custom, usado pelo 8657, sem tela.
- **T21 eventos CFG:** `aprovacao_gestor` (ativo=N), `destravar_dias` (padrao 3), `alcada_compra` (faixas=[]), `centros_custo`; mais `PERFIL:*` (104 eventos) e `CompradorConfig` (90).
- **Tela 8276:** sem guard HMAC (so o segredo da URL).

**Novas secoes propostas no menu vertical 8276:** 07 Validacao IA, 08 Duplicidade, 09 SLA, 10 Integracoes/alertas, 11 Gestor do requisitante, RFQ avancado (dentro da 05), 12 Compra automatica; mais indicador "regras em vigor", historico de alteracoes (`CFG:alteracao`) e guard master na 8276. Nenhuma exige Table ou coluna nova.

**Plano de compra automatica (resumo):**
- **Arquitetura:** Maestro novo "Nexo - Compra Automatica (Orquestrador)" + `CRON_nexo_compra_automatica` (30 min, acao Tick).
- **Estado e config:** maquina de estados em eventos T21 `AUTO:<pacote>`; config num evento `CFG:compra_automatica` copiado para cada RFQ (snapshot).
- **Homologacao:** tag `AutoCompra: S` nas Observacoes do Cliente (+ checkbox na aba Fornecedores do 8784).
- **Seguranca:** desligado por padrao, modo sombra primeiro, teto por RC, limites diario/mensal, kill switch, devolve ao humano na duvida, robo nunca usa `forcar`.
- **Esforco:** ~10 dias uteis.
- **Pre-requisito P1:** a correcao da T5 acima.
- **5 decisoes pendentes com o Rodrigo:** criterio de homologacao, tetos, negociacao na fase 1, divisao de quantidade (fase 1 = nao), destinatarios dos avisos.

**Proximo passo (aguardando OK):** aplicar a correcao da T5 com `dm_deploy.patch_block` (backup + node --check + verificacao) e depois rodar o regress. Base existente: `knowledge/plano-compra-automatica.md` (2026-08).


### 2026-10-09 — R17/R18: BUSCA DE FORNECEDORES (RFQ) corrigida + DESCRICAO OBRIGATORIA do fornecedor — NO AR (regress: FORN-01/02/03 novos OK; CFG-02/IAG-32 ajustados)

**Causa raiz da busca "nao funciona" (8451):** (1) Sugerir olhava so os 15 primeiros fornecedores e a Busca IA so os 40 primeiros (de 1009!), sem filtro por categoria/palavras; o front mandava `categoria:''`; (2) cada busca fazia 1 chamada de DETALHE por cliente (cadastro 130-170 s, CNPJ 170 s -> timeouts/504); (3) a IA do Desk devolve `null` (resposta vazia) de forma deterministica para certos prompts — sobretudo quando nada da lista casa — e o codigo tratava isso como "sem sugestoes"; (4) as Observacoes de TODOS os fornecedores so tinham "Categoria: X", sem dizer o que fazem.

**Correcao:** blocos novos (r18_8451_busca.py): 1 unica chamada de lista (~1 s) com Observacoes/CNPJ para a base inteira; IA so em prompts PEQUENOS e confiaveis (expansao de palavras-chave, escolha de categoria por NOME, fornecedor de mercado); pontuacao deterministica sobre a base inteira (descricao x3, categoria x2, nome x1, sinonimos da IA, +4 se bate com a categoria da RFQ; stopwords genericas; corte 35% do melhor); descritos primeiro; aviso claro quando nenhum cadastro menciona o item ou quando a IA nao respondeu (fallback por regra). Tempos: cadastro 1,7 s, CNPJ 1,3 s, sugestao 3-5 s. O ranking final por IA (ids) foi ABANDONADO: 0/5 de sucesso com pools reais (IA devolve null).

**Descricao obrigatoria** (formato `Descricao: ...` em Observacoes, ao lado de `Categoria:`; minimo 15 caracteres e 3 palavras): CSV de importacao exige coluna `descricao` (front bloqueia o arquivo inteiro e lista as linhas; backend recusa por linha; duplicado existente SEM descricao e COMPLETADO); formulario de RC (Cadastro de Fornecedor) ganhou campo obrigatorio `descricao_fornecedor`; convite manual/de mercado exige descricao para CRIAR fornecedor novo (Provisionar); nova acao 8784 `AtualizarDescricaoFornecedor` (master) + botao Descrever/Editar e filtro "so sem descricao" na tela Base de fornecedores. API de Clientes: PUT PARCIAL `{TCliente:{Chave,Observacoes}}` preserva os demais campos (PUT completo falha). A base legada (1009) segue SEM descricao: a tela avisa e a busca cai em categoria+nome ate preencherem.

**Bug meu corrigido junto:** no formulario v2 (R12) o "Cadastro de Fornecedor" nao enviava (inputs `required` dos itens ficavam ocultos -> reportValidity silencioso) e a justificativa, obrigatoria no backend, ficava recolhida. Corrigido (itens deixam de ser required no modo fornecedor; justificativa visivel/obrigatoria).

**Regress:** novos FORN-01 (tempos/conteudo ao vivo), FORN-02 (importacao/edicao/busca/convite com fornecedores [TESTE REG] criados e apagados), FORN-03 (anchors backend/form/telas); CFG-02 atualizado ao novo contrato; IAG-32 agora testa o normalizador de datas de forma deterministica (a IA do Desk devolve null no mia_chat hoje; parte ao vivo ignorada nesse caso). Backups: R18-BUSCA-FORN-8451/8195, R18-DESC-FORN-8784/8238. Pendencias: 4 Clientes antigos "[TESTE REG] Forn A/B/C E2E, FA PRB" (chaves 26-29, de agosto) poluem a base; preencher descricoes da base legada (reenviar CSV com `descricao` ou botao Descrever).

---


### 2026-10-09 — R13/R14/R15: AUDITORIA DE ACESSOS + correcoes + master por perfil + periodo no /spend (regress --ui 49/49 apos reexecucao dos instaveis; residuo 0)

**Auditoria (scripts `_revisao/r13_*`; tudo leitura):** 8784 (34 acoes) tem guard HMAC por nivel em 32; testes negativos sistematicos (sem ctx / assinatura forjada / expirado / secret errado / sem perfil / so comprador) = 0 divergencias, guard e a 1a operacao de cada acao. FORA do 8784 a protecao e so o segredo da URL do webhook + filtro de menu (nao identidade): 8495 (24 acoes, varias gravam/enviam e-mail), 8162 (Aprovar/Reprovar/SLAEscalonar), 8276 (config alcada/SMTP/RFQ/ERP/MasterData), 8195 (GerarRFQ/SalvarSetupRFQ/SalvarTemplateSetup; Listar/Dossie so filtram visibilidade), 8451 (convites por e-mail), 8197, 8784.ListarCompradoresConfig (grava ao ler) e ListarOperadoresDisponiveis. Leituras sem ctx devolvem dados reais (RCs, RFQs, config, lista de operadores). Nenhum segredo (senha/SMTP) vaza nas respostas nem nas paginas servidas; segredos NX/SESSION aparecem em ~124 arquivos locais (backups/jsons) e `.env`, `_revisao/nx_secret.txt`, `tok8784.json`.

**Corrigido (backups `R14-*`, `R15-*`, `R15B-*`):** (1) 8238 build_nx: tela `minhas` nao constava em `exige` -> ninguem recebia "Minhas requisicoes" em producao; (2) 8784 SolicitarAprovacaoSelecao/SugerirAprovadorSelecao exigem comprador/gestor/master (antes: qualquer autenticado); (3) 8704 Resumo agora exige master; (4) **master por PERFIL (Table 21)** passou a valer na Sala de Comando (Dashboards/Historicos/Resumo) e no 8195 (Listar/Dossie): antes so a constante CST_NX_MASTERS (so o Ronaldo) -> Rodrigo via a tela mas os dados eram negados; (5) `/spend` e `/mia spend` aceitam periodo (30d, 3 meses, mes, mes passado, ano, 2026, setembro, 2026-09, `dd/mm/aaaa a dd/mm/aaaa`, hoje, semana, trimestre) e filtram RCs (data da RC) e OCs (data da OC); (6) MiaAgente devolve ok=N 'ia_indisponivel' quando a IA falha e nenhuma regra casa -> a casca cai no plano B (MiaHome). Regress: novos ACL-03 (emula o build_nx PUBLICADO), ACL-04, ACL-05 (master por perfil), CMD-01 com periodos; IAG-176/177 ajustados (comprador de teste agora tem perfil); `--only`.

**PENDENTE (decisao do Ronaldo):** endurecer 8495/8162/8276/8195-escrita/8451/8197 com ctx assinado (fase 1: front envia ctx em todas as chamadas - ponto unico `api()` no 8195; fase 2: guard em modo observacao; fase 3: enforce) — requer cuidado com automacoes/cron/portal do fornecedor; rotacionar NX_SECRET/SESSION_SECRET e mover backups/.env se a maquina for compartilhada; token do portal do fornecedor (8474) nao expira.

---


### 2026-10-08 — R7/R12: Sala de Comando com historicos, comandos de barra novos, MIA agente (popup global) e formulario de RC novo — NO AR (regress --ui 45/46 + IAG-176 OK isolado; residuo 0)

**Sala de Comando (8704) — R7:** acao nova `Historicos` (master-only, mesmo guard HMAC do Dashboards; so leitura) + 3 abas novas: Historico de RFQs (busca por item/fornecedor/RFQ/RC/solicitante/categoria, filtro de situacao, detalhe com propostas/OCs, CSV), Historico de RCs (idem, itens, etapa, aprovador, RFQ/OC) e Historico de Spend (evolucao mensal solicitado x OC, por categoria/fornecedor/centro de custo, livro de OCs, CSV). O "Historico de RFQs fechadas" foi REMOVIDO da tela de RFQ (8195). Scripts: `_revisao/r7_hist_backend.py`, `r7_hist_front.py`, `r7_deploy.py`. Backups: `_revisao/backups/R7-HIST-8704-*`, `R7-RFQ-SEM-HIST-8195-*`.

**Comandos de barra (8784 MiaComando v2 — R5):** `/rc` lista todas as RCs do escopo; `/rc <codigo>` status (etapa, itens, aprovador, RFQ, OC, trilha); `/rfq` lista; `/rfq <cod da RC>` (ou RFQ-/PAC-) status da cotacao (convites, propostas, selecao, OCs); `/mia spend` (e `/spend`) resumo + 5 graficos; `/mia <pergunta>` encaminha ao agente; `/nova [texto]` abre RC (antigo `/rc`). Escopo igual ao existente (solicitante so ve as proprias; comprador respeita categorias). `/lembrete` e `/aprovar` inalterados.

**MIA agente (8784 acao nova `MiaAgente` — R8):** planejador de IA escolhe ferramentas SOMENTE LEITURA (cmd, listar, grafico, abrir_rc, preencher_rc, abrir_tela) -> backend executa com o mesmo escopo -> IA redige resposta curta. Nada grava no sistema; abrir/preencher RC so devolve campos para a casca pre-preencher (o usuario envia). Fallback por regras se a IA falhar; casca cai para MiaHome se a acao nao existir.

**Casca v4 (8238 PARSE_External_MiniApp — R9):** motor de chat unico (Home + popup flutuante MIA em TODAS as telas, conversa compartilhada, persiste na sessao, tela cheia/reduzir/nova conversa, mobile em tela cheia), blocos ricos (tabelas de RC/RFQ/OC, cards de status, KPIs, graficos SVG bar/line/donut sem bibliotecas), menu `/` com 8 comandos, ponte com o formulario (`prefill`/`rc-state`). REGRA: a plataforma grava em cp1252 — nada fora disso na casca/backend (o '→' vivo tinha virado '?', corrigido).

**Formulario de RC v2 (8238 CST_FORM_TEMPLATE_LZSS — R10):** tipo por chips + lista; itens em linhas compactas com auto-adicao; urgencia em pills (sugere data); "Mais detalhes" recolhido; resumo ao vivo (total, urgencia, prazo, pendencias clicaveis, barra de progresso); MIA preenche/ajusta via postMessage (merge); todos os `name`/ids/placeholders/cases do backend preservados (FORM-01). Popup antigo da MIA dentro do form removido (agora global).

**Regress:** `--only <texto>` roda um check isolado. Novos: HIST-01/02, CMD-01, AGT-01, FORM-01; SHELL-* agora espera so RFQs abertas; IAG-47 atualizados (`/rc` mudou, `/nova` abre RC). Observacoes: (1) IAG-176 falhou 1x por instabilidade (passou isolado); (2) CFG-02 viu a base de fornecedores ir de 9 para 1009 (importacao feita por usuario, nao pelos testes); (3) PUT 413 recorrente no 8238/8195 (retry normal). Backups: `R12-AGENTE-8784-*`, `R12-CASCA-FORM-8238-*` (rollback = restaurar o JSON). Scripts: `r5_*`, `r8_*`, `r9_*`, `r10_*`, `r11_shell_test.py` (--live testa o publicado), `r12_deploy.py`.

---


### 2026-10-07 — IAG-45 Fluxo da negociacao ponta a ponta (issue-mae) + fechamento Onda 2 — 100% (regress 41/41 --ui + 37/37 --e2e; residuo 0)

E2E AUTOMATIZADO novo: `nexo-regressao\e2e_fluxo.py`, chamado por `python regress.py --e2e` (verificacao E2E-01; NAO roda por
padrao, ~4 min). Cobre o fluxo inteiro SEM intervencao manual fora das telas/acoes, com dados reais `[TESTE REG]` LIMPOS no
fim (varredura Tables 1/26/6/7/10/11/21/25/9 + eventos = **0 residuo**; arquivo de resultado em `nexo-regressao\ultimo_e2e.txt`):
RC criada igual ao submit/PARSE_App com flag `aprovacao_gestor` LIGADA (restaurada no fim) + aprovador indicado -> aprovacao
pelo **gestor indicado (8784 AprovarRCIndicada, guard 'gestor' via ctx de um PERFIL gestor temporario)** -> alcada/aprovada
-> **RFQ gerada (8195 GerarRFQ)** + snapshot Table25 -> **Setup (8195 SalvarSetupRFQ)** -> **convite a 3 fornecedores (8451
Convidar_Fornecedor)** -> **propostas pelo portal (8474, token=Campo35; acao `enviar_proposta`; itens_json)**: A PARCIAL
(1 linha), B COMPLETA (2 linhas), C sem proposta -> **MapaMatriz (8495)** com melhores valores -> **selecao 60/40 (IAG-175)**
total fecha (527000) + ajuste de preco s/ mudar status + desconto % (IAG-178, 5% de 1000=950) + rejeicoes soma!=qtd ->
**aprovacao por alcada de valor (IAG-176)** nivel correto + **bloqueio ANTES** (EmpacotarOC/Notificar) + anti auto-indicacao/
auto-aprovacao -> **notificacao (IAG-177)**: 3/3 e-mails (2 venc + 1 perdedor s/ preco), idempotente -> **OC por vencedor** ->
**trilha/cadeia (IAG-36)** com etapas 'Aprovador indicado' + 'Aprovacao da selecao (RFQ)'. Bloco **Onda 2**: IAG-31 (flag
liga/desliga reflete no form), IAG-34 (reprova exige motivo; volta ao solicitante), IAG-36 (cadeia=reprovado bate c/ banco),
IAG-40 (edita pendente; API recusa apos 'Aprovado'/congelada), IAG-32 (MIA confirma data ambigua 05/06 por extenso).

**ACHADO/CORRECAO (blocker do fluxo):** propostas enviadas pelo **portal multi-item (IAG-46)** gravam **1 linha por PACOTE**
(Table7 Campo26=pacote, itens por linha em **Campo45.itens**), mas `MapaMatriz` e `SalvarSelecao` (8495) indexavam proposta
por `(Campo26, Campo28)` esperando **Campo26 = codigo da LINHA** (modelo legado 1-linha-por-linha). Resultado: proposta do
portal ficava INVISIVEL ao Mapa (cotados=0) e a Selecao recusava ("fornecedor nao cotou a linha"). **Fix cirurgico (backup
+ deploy + verificacao):** injetado helper aninhado `_pcf(props, codes)` em `PARSE_MapaMatriz` e `PARSE_SalvarSelecao` (8495)
que **expande** proposta por-pacote em entradas sinteticas por (linha, fornecedor) lendo preco/prazo de Campo45.itens, mantendo
tambem o modelo legado. Backups: `_revisao/backups/IAG45-MAPA-8495-*`, `IAG45-SEL-8495-*`. Script: `_revisao/iag45_fix_portal_matriz.py`
(dry-run + `--apply`; compila com `compile()`; patch_block confirma que SO o bloco muda). Backward-compat verificada: @check
IAG-174/175/176/177 continuam PASS no --ui.

**Observacoes:** (1) 8784 ganhou guard 'gestor' nas acoes do aprovador indicado (A2); o E2E cria um PERFIL gestor temporario
(SalvarPerfil) e assina o ctx — ListarPendencias exige `nome_aprovador` + ctx (o guard sobrescreve pelo nome do ctx).
(2) 8474 porta a acao `enviar_proposta` (nome do bloco e PARSE_Enviar); 8451 responde num envelope proprio e o token sai do
convite (Table6 Campo35). (3) o 8451 pode criar Cliente/Usuario no ERP (fora das Tables monitoradas); o E2E limpa best-effort
e reusa por e-mail. **PENDENCIA HUMANA:** agendar a validacao do fluxo com o Rodrigo (nao e possivel por aqui — anotado no
ultimo_e2e.txt).

**Regress:** +1 @check E2E-01 (so com `--e2e`): roda o fluxo, exige 19/19 etapas OK e residuo [TESTE REG]=0, grava ultimo_e2e.txt.
`python regress.py --ui` => **41/41 PASS**; `python regress.py --e2e` => **37/37 PASS** (E2E 19/19). Sem git, sem arquivos
apagados, sem segredos impressos. Flag `aprovacao_gestor` e faixas de alcada restauradas ao estado original.

---

### 2026-10-07 — IAG-47 Home por perfil + comandos de barra na MIA — 100% (regress 41/41 --ui, estavel 2x)

Pull fresco antes de cada patch; NAO desfez A1/A2/B1-B3 (patch cirurgico: so os blocos novos/do bloco mudam; backup antes
de cada PUT). Maestros: 8784 (+2 acoes: HomePerfil, MiaComando, guard 'qualquer'), 8195 (PARSE_Page_Html: +1 <script>
que abre uma RFQ especifica via postMessage {nx:'open-rfq'} / NX_VIEW 'rfq:<cod>'), 8238 (casca PARSE_External_MiniApp:
home por perfil + seletor de visao + menu de comandos). Backups: _revisao/backups/IAG-47-8784-HOME-*, IAG-47-8195-OPENRFQ-*,
REV-SHELL3-*.

**HomePerfil (8784, guard 'qualquer', escopo verificado no backend pelo email do ctx):** devolve `papeis[]` (so os que o
usuario tem atuacao), `papel_padrao` (o de MAIOR atuacao — a home abre nele) e `home{<papel>:{...cards...}}`:
 - solicitante: minhas RCs (etapa derivada igual a MiaHome) + rascunhos (Table 20, reusa a fonte do 8238; filtra por
   Campo26==op/chave do operador, passado pela casca em NX.op) + KPIs.
 - aprovador(gestor): pendencias (aprovador EFETIVO c/ ausencia IAG-182) + selecoes p/ aprovar (reusa APROVSEL: IAG-176) +
   delegacao/ausencia vigente (AUSENCIA: IAG-182).
 - comprador: fila por categoria (regra de visibilidade comprador<->categoria IAG-37/38 via eventos COMP: na Table 21;
   restrito=cats && !master) + cotacoes sem resposta + aprovadas sem cotacao + KPIs (abertas, sem resposta, criticos,
   aprovadas sem cotacao).
 - gestor/master: categorias sem comprador (cruza COMP: x categorias das RCs), itens criticos (7+ dias) e SLA, KPIs
   gerais. Os quatro perfis abrem numa home DIFERENTE (conjuntos de blocos distintos — testado no regress; master=4
   papeis, padrao=comprador; usuario sem perfil=so solicitante).

**MiaComando (8784, guard 'qualquer', checagem de permissao POR comando):** interpreta '/' no composer.
 - /rc [desc] => {tipo:abrir_rc,texto_rc} (a casca abre a RC e manda o texto p/ a MIA, reuso do postMessage nx:'mia').
 - /rfq [termo|cod] => busca no escopo (comprador/gestor/master respeitando categoria; senao so RFQ de RC propria);
   1 => {tipo:abrir_rfq, navegar:{frame:'rfq',view:'rfq:<cod>'}}; varias => {tipo:lista_rfq,itens[]} (cards clicaveis).
 - /lembrete fornecedor|aprovador [cod] => so quem tem permissao sobre a RFQ/RC. fornecedor: evento FUP:<pac>
   (LembreteFornecedorSolicitado) p/ a logica de FUP do 8495 cobrar + trilha Table10. aprovador: AvisoLembrete na Table21
   + trilha; e-mail se houver SMTP (Table4) senao registra (SEM_SMTP). Codigo inexistente => info (NAO cria lixo).
 - /aprovar [cod] => so aprovador (gestor/master) e so da RC em 'Aguardando Aprovador Indicado' de que ele e o aprovador
   efetivo; devolve resumo + a casca mostra botoes Aprovar/Reprovar(motivo)/Abrir tela que chamam AprovarRCIndicada/
   ReprovarRCIndicada ja existentes (NUNCA aprova sem confirmacao). /ajuda lista tudo. Comando inexistente/sem permissao
   => resposta clara (tipo:'erro'). Sem ctx => ok=N.

**Front (casca):** abaixo do chat da MIA, seletor de visao (chips 'Como solicitante|aprovador|comprador|gestor', role=
tablist, setas do teclado) so quando ha >1 papel; cards no padrao Nexo por papel (.card/.rowx/.chip2). Composer: ao
digitar '/' abre menu de comandos (#cmdm, listbox) com autocompletar por teclado (ArrowUp/Down/Enter/Esc) e toque
(mousedown); mostra /ajuda. perguntar() roteia '/'=>MiaComando e aplicarComando() trata cada tipo (abrir_rc, abrir_rfq
navega a casca p/ 'rfq' e postMessage open-rfq ao 8195, lista_rfq cards, aprovar com botoes que chamam o 8784).
Acessivel + mobile 390px (cards 1 coluna, menu full-width) — sem erros de console (verificado no harness desktop+390).

**Regress:** +3 @check (IAG-47 HomePerfil, IAG-47 MiaComando com negativas, IAG-47 Front ancoras casca+8195) — leitura/
negativas (nao deixam dado). `python regress.py --ui` => **41/41** (2x estavel). E2E: _revisao/c1_home_e2e.py (4 homes
distintas; todos os comandos + negativas), c1_ui_cmd.py (menu '/' 5 itens, filtro, Enter preenche, /rfq=14 cards, clique
abre o frame rfq sem menu lateral, 0 erros de console; 1366 e 390), c1_lembrete_real.py (fornecedor+aprovador registram
e foram LIMPOS — residuo 0 em T21/T10). Screenshots: _revisao/shots/c1*_home_*, c1_cmdmenu_{1366x768,390x800},
c1_rfq_cards_390x800, c1_rfq_aberta_1366x768.

**Limitacoes:** (1) rascunhos (IAG-33) sao chaveados por operador (Campo26 do token do 8238 = user_id); a casca passa
NX.op, entao HomePerfil le os rascunhos quando op bate (quando o 8238 e o 8784 compartilham o mesmo id de operador).
(2) /lembrete aprovador: e-mail depende de SMTP na Table4 (sem SMTP => so registro na trilha, como nas IAG-177/180).
(3) o e-mail do aprovador p/ envio e resolvido pelo perfil (PERFIL:<email> casado por alias/nome) — se o aprovador nao
tem perfil cadastrado, fica so o registro. (4) comprador sem vinculo de categoria no COMP: ve a fila completa das RCs
aprovadas (fail-open, consistente com IAG-37).

---

### 2026-10-07 — PACOTE B3 (Aprovacao, notificacoes, templates): IAG-176, IAG-177, IAG-41 — 100% (regress 38/38 --ui)

Pull fresco antes de cada patch; NAO desfez o B2 (gancho SelecaoConcluida intacto). Backups: _revisao/backups/B3-* e iag*-front*.
Maestros alterados: 8495 (OPS: +3 acoes NotificarResultado/GerarTemplateEmail/ValidarTemplateEmail; EmpacotarOC e
AprovarCotacao patchados p/ bloqueio), 8784 (+6 acoes IAG-176 + CadeiaAprovacaoRC estendido + front PARSE_Page_Html),
8195 (PARSE_Page_Html: painel de aprovacao na Selecao + botao Notificar + editor de template com MIA/preview),
8238 (shell: item master 'Alcada de compra'). Nenhum residuo [TESTE REG] (varredura Tables 26/7/6/11/10/21/9 = 0);
faixas de alcada restauradas (vazias). Nenhum arquivo apagado; sem git; sem segredos impressos.

**IAG-176 (Aprovacao da selecao por alcada de VALOR):** config CFG:alcada_compra (Table21 ConfigNexo, JSON
{faixas:[{empresa,min,max,aprovador,aprovador_email,papel}]}, SEM alterar schema). 8784 +6 acoes (guard HMAC):
SalvarAlcadaCompra (master), ListarAlcadaCompra, SugerirAprovadorSelecao (total da selecao concluida -> faixa ->
aprovador sugerido; diz se exige_aprovacao), SolicitarAprovacaoSelecao (evento APROVSEL:<pacote>; IMPEDE auto-indicacao),
DecidirAprovacaoSelecao (aprovar/reprovar c/ motivo; IMPEDE auto-aprovacao: solicitante != decisor; so aprovador
designado/master), ListarSelecoesParaAprovar. 8495 EmpacotarOC/AprovarCotacao recusam (aprovacao_pendente=S) quando ha
SelecaoConcluida + faixas + total na faixa, ate SelecaoAprovada (sem selecao por linha => fluxo classico; sem faixas =>
nao bloqueia). CadeiaAprovacaoRC (IAG-36) mostra etapa 'Aprovacao da selecao (RFQ)' (resolve pacote RFQ pela RC). Trilha
Table10. Front: view 'cfg_alcada' (8784) editor de faixas; secao 'Selecoes para aprovar' em Minhas aprovacoes; painel na
aba Selecao do 8195 (sugere+solicita). E2E: b3_iag176_e2e_out.txt (TODOS CRITERIOS OK). @check IAG-176 PASS.

**IAG-177 (Notificar vencedores e perdedores):** 8495 NotificarResultado — dispara SO apos SelecaoAprovada (ou OC
gerada); templates vencedor (itens/qtds + aguardar OC) / vencedor parcial (so linhas ganhas) / nao-selecionado
(agradecimento SEM preco); usa SMTP do snapshot Table25->Table4; bloco de resposta direta (IAG-180); idempotente (evento
RESULTADO:<pacote> na Table10, nao reenvia); cada fornecedor convidado = EXATAMENTE 1 e-mail; guard de conteudo bloqueia
preco em e-mail de perdedor; modo SIMULADO quando sem SMTP (valida montagem/conteudo/registro). Front: botao 'Notificar
vencedores e perdedores' no estado aprovado da aba Selecao. E2E: b3_iag177_e2e_out.txt (3/3 e-mails; perdedor sem preco;
idempotente). @check IAG-177 PASS.

**IAG-41 (MIA templates de e-mail da RFQ):** 8495 GerarTemplateEmail (modo gerar a partir de frase / melhorar
clareza-tom via integrations.desk.ms com fallback por regra; GARANTE {link}, variaveis obrigatorias e bloco IAG-180) +
ValidarTemplateEmail (detecta ausencia de link/variaveis/bloco). 8195 ov_tpl evoluido: pre-visualizacao lado a lado
(texto <-> HTML renderizado ao vivo), MIA no editor (gerar/melhorar + avisos + fonte ia/regra), botoes de inserir
variavel (fornecedor/RFQ/'Responder ate'/item/qtd/link magico), validacao no salvar (oferece completar via MIA). Salva
em Table9 (SalvarTemplate) e aparece no seletor do Setup da RFQ. E2E: b3_iag41_e2e_out.txt (gera fonte=ia com
vars+link+reply; valida incompleto; melhorar garante link/reply; salva p/ reuso). @check IAG-41 PASS.

**Regress:** +3 @check (IAG-176/177/41, write-tests com seed [TESTE REG] + limpeza/restauracao no finally, sob --no-write
guard) + EXPECT master ganha 'cfg_alcada'. `python regress.py --ui` => **38/38** (RFQ-01..06 OK; SHELL cards=17 sem
regressao; 1 flake transitorio TargetClosedError no SHELL-gestor que some ao reexecutar — harness direto do gestor roda
sem erro de console). Screenshots: b3_176_master_cfg_alcada_1366x768.png, b3_176_master_apr_1366x768.png,
b3_41_master_click_1366x768.png, b3_41_editor_mia_1366x900.png (sem erros de console).

**Limitacoes:** (1) notificacao/ajuste por e-mail dependem de SMTP no snapshot/Table4 da RFQ — sem SMTP, modo SIMULADO
valida conteudo/registro (documentado, como na IAG-180). (2) matriz/selecao = 1 item por linha de RFQ ate IAG-46. (3) a
etapa da cadeia (IAG-36) para a selecao exige RFQ vinculada a RC (Table26 Campo26=cod RC); RC avulsa sem RFQ nao resolve
o pacote (fail-safe, nao quebra). (4) o botao Notificar aparece no estado aprovado da aba Selecao (estado transitorio).

---

### 2026-10-07 — PACOTE B2 (Mapa e Selecao): IAG-174, IAG-178, IAG-175 — 100% (regress 35/35 --ui, estavel 2x; --no-write 30/30)

**Maestros:** 8495 (OPS: 4 acoes novas + 1 bloco alterado) e 8195 (PARSE_Page_Html, 1 bloco; 101KB->119KB, PUT 413 recorrente/normal).
Pull fresco antes de cada patch; NAO desfez o B1 (patch cirurgico verifica que SO o bloco alterado muda; backup antes de cada PUT).
Backups: _revisao/backups/B2-8495-mapasel-*, B2-8495-empacotarOC-*, B2-FE-mapa-sel-8195-*.

**MODELO DE DADOS confirmado (b2_probe_model/b2_probe7):** 1 item por LINHA de RFQ (Table26 Campo27='RFQ-<bc>-NN');
proposta (Table7) Campo26 = codigo da LINHA, Campo28 fornecedor, Campo34 preco unit, Campo29 prazo, Campo30 condicao,
Campo45 = **campos extras (dict)**, NAO array de itens (IAG-46 multi-item NAO esta implantado). Logo a MATRIZ e:
**linhas = linhas do PACOTE (prefixo 'RFQ-<bc>'), colunas = fornecedores, celula = proposta do fornecedor p/ aquela linha**;
"proposta parcial" = fornecedor sem linha para o item (celula vazia). Decisao documentada: matriz fiel ao schema atual.

**IAG-174 (Mapa) — 8495 `MapaMatriz`** (calculo no backend p/ nao pesar o HTML): matriz item x fornecedor com preco unit,
total, prazo, condicao por celula; melhor preco e melhor prazo por linha; celulas sem cotacao marcadas; total por
fornecedor (so itens cotados); **insights MIA via integrations.desk.ms** (melhor combinacao por linha, outliers de preco
>30% da mediana da linha, comparacao com ultima compra do mesmo item via OC Table11, riscos: fornecedor unico/prazo
acima do max) com **fallback por regra** (fonte='regra') quando a IA falha — sempre entrega por_linha/riscos minimos.
Front (8195 renderMapaTab/renderMatriz/renderInsightsMIA): aba **Mapa** vira a matriz de verdade (antes espelhava
renderProp); tela cheia (body.fs-mapa) e **exportar CSV** (BOM+;). Insights do fim do fluxo ficam aqui.

**IAG-175 (Selecao por linha) — 8495 `SalvarSelecao`/`GetSelecao`/`SolicitarAjustePreco` + `EmpacotarOC` estendido.**
Aba **Selecao** (antes OC/ERP) vira a tela de selecao: por linha escolher 1+ fornecedores e a quantidade (soma=qtd
requisitada **validada no backend**; fornecedor so aparece nas linhas que cotou — parcial); total por fornecedor e
total geral (recalc client-side ao vivo). **Persistencia sem alterar schema:** eventos Table 21 chave 'SELECAO:<pacote>'
(acao SelecaoSalva/SelecaoConcluida, JSON, ultimo vale). Ao Concluir => estado 'em aprovacao' + **gancho IAG-176:
evento SelecaoConcluida** (+ linha na timeline Table10). **Solicitacao de ajuste de preco** ('AJUSTEPRECO:<pacote>' na
Table21 + Table10): registra preco negociado + motivo, notifica fornecedor por SMTP da RFQ (snapshot Table25->Table4;
best-effort, retorna email_enviado=S/SEM_SMTP/ERRO) e **NAO reabre a proposta nem muda o status** (verificado).
**EmpacotarOC (compat):** se NAO ha selecao concluida, mantem o fluxo classico (1 OC por linha com a proposta vencedora
unica, intacto); se ha SelecaoConcluida, gera **1 OC por fornecedor vencedor** (codigo OC-...-F0N) consolidando as
linhas/quantidades daquele fornecedor (usa preco_negociado por divisao quando houver). E2E real: 100 notebooks 60/40
fecha total=528000; A=320000 (60 nb+10 mon), B=208000 (40 nb).

**IAG-178 (% desconto)** integrado na tela de Selecao/negociacao: por linha-fornecedor campos **% desconto** <=> **preco
negociado** (calculo bidirecional: pct=>preco e preco=>pct), preco original visivel ao lado, economia no subtotal e
total; o preco OFICIAL da proposta so muda via "Solicitar ajuste" (IAG-175). (criterio 5% de R$1.000 => R$950 atendido
pela mesma regra: 1-pct/100.)

**Regress:** +3 @check — IAG-174 (MapaMatriz read-only), IAG-174/175/178 front (ancoras no HTML, read-only) e IAG-175
(write-test com seed [TESTE REG] + split 60/40 + rejeicoes soma!=qtd/forn parcial + ajuste sem mudar status + OC por
fornecedor; limpa tudo no finally; dentro do guard --no-write). OPS(8495) extraido do HTML do 8195. `python regress.py
--ui` => **35/35** (2x estavel); `--no-write`/default => 30/30. SHELL-comprador/master cards=17 (sem regressao). RFQ
frame cresceu 85KB->116KB servido. Nenhum residuo [TESTE REG] (varredura Tables 26/7/6/11/10/21 = 0). Screenshots em
_revisao/shots/: b2_mapa_1366x768.png, b2_selecao_1366x768.png, b2_mapa_390x800.png, b2_selecao_390x800.png (sem erros
de console). Nenhum arquivo apagado, nenhum git, nenhum segredo impresso.

**Limitacoes:** (1) matriz = 1 item por linha de RFQ (sem multi-item por proposta ate IAG-46 implantar Campo45 como
array). (2) notificacao de ajuste por e-mail depende de SMTP configurado no snapshot/Table4 da RFQ (sem SMTP => registra
sem enviar, email_enviado=SEM_SMTP). (3) aprovacao da selecao (IAG-176) e do proximo pacote — aqui so o gancho
(SelecaoConcluida + estado 'em aprovacao' derivavel por GetSelecao).

---

### 2026-10-07 — PACOTE B1 (RFQ: lista, gestao e propostas): IAG-43, IAG-44, IAG-173 — 100% (regress 32/32 --ui, estavel 2x; --no-write 20/20)

**Maestro:** 8195 (3 blocos). NAO desfez nada da Onda 2/A1/A2; so patch cirurgico (patch verifica que SO o bloco
alterado muda) + backup antes de cada PUT. 8195 cresceu (PARSE_Page_Html 84KB->101KB; PUT 413 recorrente, retry
normal). Backups: _revisao/backups/IAG-44-BE-8195-*, IAG-4344-FE-8195-*, IAG-173-BE-8195-*, IAG-173-FE-8195-*.

**DECISAO "dias em aberto" (IAG-43):** conta da **criacao da RFQ** (RFQ_Compras / Table 26 **Campo35** = data de
criacao da RFQ), NAO da aprovacao da RC. Documentado no proprio card (texto "Criada em DD/MM/AAAA") e no tooltip do
badge de dias ("Dias desde a criação da RFQ... Verde até 5, amarelo até 10, vermelho acima"). Faixas de cor:
verde<=5, amarelo<=10, vermelho>10 (.dias-badge v/a/r); sem data => badge cinza "∞ dias".

**IAG-43 (cards do kanban)** — PARSE_Listar (8195) enriquecido: por RFQ agora sai `data_criacao_rfq` (Campo35),
`dias_aberto` (int|null), `criticidade`/`criticidade_nivel` (derivados da urgencia da RC Campo30: Critica=3/Alta=2/
Media=1/Baixa=0), `status_detalhado`, `fornecedores_cotados`, `aberta`. Front: card .rfq-card mantido (regress conta
17) com data, badge de dias colorido, selo de criticidade; `Ordenar` por dias em aberto / criticidade / mais recentes.

**IAG-44 (gestao de cotacoes)** — status_detalhado DERIVADO no backend Listar (sem alterar schema; campo `status` cru
mantido p/ compat): rascunho/em setup(snapshot Table 25)/convites enviados(Table 6)/aguardando propostas/propostas
preenchidas(Table 7)/em aprovacao(venc ou "cotacao aprovada")/fechada(OC Table 11 ou "enviada ao erp")/cancelada.
("em negociacao" e "em selecao" existem no mapa de status mas nao sao derivaveis dos dados atuais sem heuristica
fragil — ver limitacao). KPIs no dump (`kpis`: abertas, itens_criticos [criticidade>=3], prazo_medio_dias, total)
calculados sobre a MESMA lista visivel => batem com a contagem (regress IAG-44). Front: alternancia **Lista/Kanban**
(colunas por status, cancelada oculta no kanban), filtros status_detalhado/comprador/categoria/periodo, header de KPIs,
**historico de RFQs fechadas** (busca por item/fornecedor/RFQ/RC/periodo; respeita a visibilidade IAG-37 pois le a
mesma `D.rfqs` ja filtrada pelo backend — comprador ve as dele, gestor/master todas), botao **tela cheia** (body.fs-rfq).
Regra IAG-37 intacta: RFQ-01..06 continuam passando (nenhuma RFQ some).

**IAG-173 (tela de propostas, aba Propostas do dossie)** — PARSE_Dossie (8195) agora expoe por proposta: `campos_extras`
(Campo45), `versoes` (Campo44, historico), `moeda`(39), `preco_net`(40), `unidade`(41), `texto_anexo`(38). Front
(renderProp): **cards no topo** (convidados, responderam [full/vencedora], preenchimento parcial, dias em aberto desde
o 1o convite, itens cotados × pedidos), **tabela de status por fornecedor** (convite enviado / rascunho / parcial /
enviada 100% / vencedora; linha incompleta destacada em amarelo), botao **"Ver proposta"** => modal (ov_verprop)
mostrando exatamente o que o fornecedor preencheu: cabecalho, linhas da cotacao, campos adicionais, anexos (+leitura
IA) e versoes anteriores. Botao **tela cheia** no cabecalho do dossie (body.fs-dossie). Aba de negociacao e historico
de e-mails MANTIDOS como estavam. Cards batem com a tabela (regress IAG-173 + screenshot: 3 convidados / 2 com proposta
/ 2 responderam).

**Regress:** +6 @check (IAG-43, IAG-44 x3 [status/KPIs/filtro], IAG-44 historico, IAG-173) — todos read-only (rodam
tambem em --no-write). `python regress.py --ui` => **32/32** (2x estavel). SHELL-comprador/master => cards=17 (sem
regressao do bug das RFQs). Nenhum dado de teste criado por mim (testes de leitura: Listar/Dossie). Screenshots em
_revisao/shots/: b1_rfq_cards_lista.png, b1_rfq_kanban.png, b1_propostas_tab.png, b1_ver_proposta.png,
b1m_comprador_rfq_390x800.png (mobile).

**Limitacoes:** (1) status "em negociacao"/"em selecao" nao derivados (sem sinal confiavel no schema atual; mapeados no
front mas nunca atribuidos pela derivacao). (2) "link aberto" (status do convite no IAG-173) NAO existe no schema —
o portal 8474 nao registra abertura de link; a tabela mostra os estados reais (convite enviado/rascunho/parcial/
enviada/vencedora). (3) "itens pedidos × cotados" = 1 por RFQ (modelo e 1 item por linha de RFQ na Table 26); cotados
= fornecedores com preco>0.

---

### 2026-10-07 — PACOTE A2 (dominio da aprovacao): IAG-36, IAG-182, IAG-183 — 100% (regress 26/26 --ui, estavel 2x; --ui --no-write 19/19)

**Maestros:** 8784 (acoes+front), 8162 (modal), 8238 (PARSE_MiniApp build_nx/exige/frames + CST_NX_FRAMES_B64), casca (shell_v3.html).
Nao desfez nada do A1. 8784 cresceu muito (fluxo b64 ~480KB): PUT 413/conexao recorrente — criado padrao de
**deploy com verificacao de persistencia + retry por ciclos** (iag182_pend_retry.py, iag183_front84.py loop), pois
as vezes o PUT "retorna" sem persistir. Backups em _revisao/backups/IAG-36-*, IAG-182-8784-*, REV-SHELL3-*.

**IAG-36 (cadeia de escalonamento)** — 8784 acao nova `CadeiaAprovacaoRC` (guard 'qualquer', escopo verificado DENTRO:
solicitante/aprovador efetivo-indicado-delegador/comprador/master; estranho e sem-ctx negados). Monta a cadeia dos
eventos Table 21 (AprovadorIndicadoPendente/Delegacao/AprovadoPeloAprovadorIndicado/ReprovadoPeloAprovadorIndicado/
RCDestravada) + niveis de alcada Table 5 chave 70 (Campo27 categoria/Campo29 equipe/Campo32 responsaveis; T5 vazia
neste ambiente => so a etapa do indicado, fail-open). Por etapa: aprovador, status (pendente/aprovado/reprovado/
delegado/aguardando), data/hora, etapa atual destacada + 'parado_ha', e com delegacao/superaprovador mostra quem de
fato aprovou ('delegado por fulano' / 'aprovado por superaprovador'). STATUS BATE COM O BANCO (status_rc espelhado).
Front: stepper vertical em card em (a) Minhas requisicoes (8784 'minhas', botao 'Ver cadeia de aprovacao'),
(b) modal de analise do 8162 (nxCarregarCadeia8162 chama o webhook 8784/adm com window.NX_CTX.ctx), (c) Minhas
aprovacoes (8784 'aprovacoes'). E2E real 14/14. @check IAG-36.

**IAG-182 (ausencia com delegacao)** — 8784 acoes `SalvarAusencia`/`ListarAusencia`/`CancelarAusencia` (guard 'gestor';
eventos Table 21 chave 'AUSENCIA:<email>' acao 'Ausencia', JSON {inicio,fim,delegado,delegado_email,ativo,titular_*}).
Resolucao do aprovador EFETIVO por DATA no leitor (sem cron): patch em `ListarPendenciasAprovadorIndicado`
(_efetivo_com_ausencia) e em `PARSE_MiaHome` (_redir_ap) — durante o periodo as novas pendencias vao ao delegado;
fora do periodo/ativo:N a fila volta ao titular automaticamente. SalvarAusencia transfere as abertas com aviso
(AvisoAusenciaTransferida) e pula se o delegado for o solicitante. delegado != titular (barrado no backend).
Cadeia (IAG-36) anota 'delegado por fulano' tambem na delegacao por ausencia. Front: nova visao 'Minha ausencia'
na casca (perfil gestor, frame novo 'ausencia' -> 8784/adm view 'ausencia'; exige['ausencia']='gestor' no build_nx).
E2E real 10/10. @check IAG-182.

**IAG-183 (superaprovador)** — novo papel 'superaprovador' adicionado a: build_nx (8238) VALIDOS + exige['destravar']=
'superaprovador' (+ master recebe o frame destravar explicitamente) + VALIDOS de ListarPerfis/SalvarPerfil + _nx_guard
(filtro de perfis) + UI de Acessos (checkbox 'Superaprovador') + EXPECT do regress. Acoes 8784 `ListarRCsTravadas`
(RCs 'Aguardando Aprovador Indicado' paradas > X dias — ConfigNexo CFG:destravar_dias.valor, padrao 3 — ou de aprovador
inativo/ausente) e `DestravarRC` (aprovar/reprovar/reatribuir, JUSTIFICATIVA OBRIGATORIA; grava RCDestravada com destaque
'aprovado por superaprovador'; notifica aprovador original por SMTP Table 4 se existir, senao AvisoSuperaprovador na
trilha; NAO aprova a propria demanda). SalvarConfigNexo estendido p/ destravar_dias (valor numerico). Tela 'Destravar RCs'
na casca (item p/ superaprovador E master; frame 'destravar'; shell tem() trata master como superset de superaprovador).
E2E real 14/14. @check IAG-183.

**Regress:** novos @check IAG-36/182/183 (write-tests, dentro de --no-write guard) + EXPECT: gestor ganha 'ausencia',
superaprovador ganha 'destravar', master ganha 'ausencia'+'destravar'; novo papel superaprovador no loop SHELL.
`python regress.py --ui` => **26/26** (2x consecutivos, estavel). Dados [TESTE REG] limpos (RCs/eventos/perfis temporarios
removidos nos finally). Nenhum arquivo apagado; nenhum git; segredos nao impressos. Screenshots em _revisao/shots/
a2g_gestor_ausencia_1366x768.png, a2m_master_destravar_1366x768.png, a2g_gestor_apr_1366x768.png (+390x800).
Limitacao: Table 5 (alcada) vazia neste ambiente => niveis seguintes da cadeia so aparecem quando a chave 70 tiver
Campo27/29/32 (logica testada por leitura defensiva; a etapa do aprovador indicado e sempre montada).

---


### 2026-10-07 — PACOTE A1 (dominio da RC): IAG-32, IAG-40, IAG-30, IAG-33 — 100% (regress 22/22)

**Processo:** apos cada tarefa, deploy real (PUT com retries 413 normais) + teste REAL ponta a ponta
(dados [TESTE REG] limpos no fim — confirmado 0 residuos em Tables 1/20/21) + @check novo no
`nexo-regressao/regress.py`. Final: `python regress.py --ui` => **22/22 PASS**.

**IAG-32 (datas BR na MIA)** — Maestro 8238, bloco `PARSE_App`. Funcao aninhada `_normalizar_data_br(texto)`
(stdlib only; testada isolada em `_revisao/iag32_datebr.py` **25/25**): aceita dd/mm, dd/mm/aa, dd-mm-aaaa,
"25 de outubro", amanha, "sexta que vem", "daqui a 3 dias"; ISO passthrough; ambigua (05/06, ambos<=12)
=> {"ok":"ambigua",...} e a MIA confirma por extenso; invalida/passado => orienta. Ligada em (a) `process_submit`
(valida/normaliza `data_necessidade`), (b) `mia_chat` (regra dd/mm/aaaa+'hoje' no prompt + pos-processa
`campos.data_necessidade`; ambigua vira pergunta). Form: `type=date` nativo (pt-BR = dd/mm/aaaa) + min=hoje.
Teste real: mia_chat ao vivo confirmou "05/06" por extenso (junho/maio). @check IAG-32.

**IAG-40 (editar RC pendente + Minhas requisicoes)** — 8784 (backend+front) + 8238 (shell/frame) + regress EXPECT.
8784 backend (guard 'qualquer', usa `b["_email"]/_nome`): `ListarMinhasRequisicoes` (RCs do usuario por Campo51/Campo32,
agrupadas por pacote Campo52, com trilha de aprovacao vinda da Table 21 + status + flag `pode_editar` p/
'Aberto'/'Aguardando Aprovador Indicado') e `EditarRC` (so RC propria pendente; **rejeita no backend** se ja
aprovada/reprovada e se for de outro usuario; historico 'RCEditada' JSON antes/depois na Table 21; aviso
'AvisoAprovadorEdicao' ao aprovador indicado; checagem de duplicidade 30 dias reusada — Config_Alcada_RC Campo45/46).
8784 front: aba/view `minhas` (NX_VIEW), cards estilo RFQ (`.mq-card`) com status, trilha e botao Editar (so pendente)
abrindo painel (item,qtd,valor,urgencia,data BR,cc,justificativa). `boot()` so roda p/ admin; `minhas` chama
`carregarMinhas()`. Shell: item 'Minhas requisicoes' no grupo Requisicoes para TODOS (`n:'*'`, `f:'minhas'`,`v:'minhas'`),
frame `minhas`=`adm` (8784) no CST_NX_FRAMES_B64. regress EXPECT: `minhas` em todos os perfis; ALLOW `minhas:solicitante`.
E2E real 13/13 (seed RC, listar/trilha/editar/aviso/historico/recusa apos aprovada/recusa outro usuario, limpo). @check IAG-40.

**IAG-30 (centro de custo hierarquico)** — 8784 (import+aba) + 8238 (leitura+form). Hierarquia empresa->unidade->centro
(codigo,descricao,pai,ativo) guardada **sem alterar schema**: eventos Table 21 chave `CFG:centros_custo` acao
`CentrosCusto`, JSON da arvore em **chunks** (Campo31, 6KB), versao em Campo30 (ultima versao vale). 8784 backend:
`ImportarCentrosCusto` (master, valida colunas codigo/descricao, dedupe, detecta invalidos) + `ListarCentrosCusto`
(qualquer, monta arvore, oculta inativos). 8784 front: aba/view `centros` (master) com upload CSV (reusa parseCSV) +
validacao de colunas + modelo. 8238: case `listar_centros_custo` no PARSE_App le a MESMA fonte (Table 21) e o form
troca o campo texto por **seletor em cascata** (`cc_cascade`: empresa->unidade->centro + busca codigo/nome); **sem
hierarquia => mantem input texto** (compatibilidade). Shell: item master 'Centros de custo' (f:`adm`,v:`centros`).
Conector ERP (8684) = **follow-up** (sem acesso ao ERP do cliente neste ambiente, conforme o cartao permite).
E2E real 7/7 (import master, nao-master negado, invalido detectado, oculta inativo, arvore ok, limpo). @check IAG-30.

**IAG-33 (rascunho automatico)** — **PENDENTE DE CONFIRMACAO DE PRODUTO (Rodrigo)** conforme o cartao, mas
implementada por ordem do Ronaldo. Backend de rascunho JA existia no PARSE_App (Table 20, por uid via ctx:
salvar/listar/retomar/excluir; isolado por usuario). Adicionado: **expiracao** configuravel em `listar_rascunhos`
(cfgv `rascunho_dias`, padrao 15; oculta+apaga best-effort os vencidos por Campo30). Form: barra de rascunhos
(`rc_drafts`: listar/retomar/descartar), **auto-save com debounce** (1,5s, `salvarRascunhoAuto` via `collect()`),
`restaurarRascunho` reidrata categoria+cabecalho+itens. **Nao dispara a duplicidade de 30 dias** (grava na Table 20,
nao na Table 1 — por design). E2E real: salvar/listar(prazo=15)/retomar/isolamento/descartar + confirmado que NAO cria
RC na Table 1. @check IAG-33.

**Armadilhas desta sessao:** (1) PARSE_App LIVE (69.7KB) != snapshot `_8238_live` (67KB, Set/26) — sempre `pull`
antes de editar. (2) 8784 ja grande: PUT 413 recorrente; as vezes esgota 39 tentativas — **rodar de novo** (helper
re-pull + retry). (3) `EditarRC` do 8784 valida a data com helper proprio `_norm_data` (versao enxuta da regra BR), pois o
runtime nao enxerga funcoes de outro Maestro. (4) template do form via LZSS (`_lzss.py` decode/compress, round-trip
validado) — node --check do JS antes do PUT. Backups: `_revisao/backups/IAG-3[023]-*`, `IAG-40-*`.

---

### 2026-10-07 — Bug RFQs sumidas corrigido + suite de regressao + portais por perfil + MIA na Home

**REGRA DE PROCESSO:** apos CADA task/deploy rodar `python nexo-regressao/regress.py --ui` (18 verificacoes; sai com codigo 1 se algo quebrar). Sem isso a task nao e considerada concluida.

**Bug:** 8195 `PARSE_Listar/Dossie` ficaram "estritos" (patches8, 06/10): comprador sem vinculo de categoria (ou qualquer operador que a casca mandava em chaveOperador) recebia 0 RFQs. Fix `_revisao/fix_8195_visibilidade.py`: identidade vem do ctx HMAC (PARSE_ConfigNX + CST_NX_SECRET/CST_NX_MASTERS no 8195); master = tudo; so restringe se o master vinculou categorias ao comprador; erro/sem config = mostra tudo (fail-open).

**Novo:** 8704 Sala de Comando (acao Dashboards, master-only, 5 abas); 8784: LerConfigNexo/SalvarConfigNexo (flag `aprovacao_gestor` em Table 21, evento ConfigNexo; Table 28 segue travada p/ escrita), ListarFornecedores/ImportarFornecedores (CSV), MiaHome (guard nivel 'qualquer', escopo por perfil, rastreio de RC, intencao de compra, fallback IA); 8238: form com select "Sugerir aprovador" (so aparece com a flag ligada; lista = usuarios com perfil gestor), casca `_revisao/shell_v3.html` (home = chat MIA, menu retratil por perfil, views do 8276/8784 por item de menu, frame 'mia' para todos).
Ronaldo Bueno = master (CST_NX_MASTERS). Backups em _revisao/backups/REV-*.

---

### 2026-10-02 — ONDA 1 (Cotação com o fornecedor) CONCLUÍDA 100% — teste E2E final

**Contexto:** fechamento das 3 tarefas remanescentes da Onda 1 (IAG-39 parcial,
IAG-29 e IAG-179, nenhuma com registro de execução anterior no histórico desta
sessão) + teste E2E final de ponta a ponta cobrindo as 9 tarefas da onda juntas.

**IAG-39 completada** (Maestro 8162, Alçada): só existiam os títulos de
criação/atualização da RC (Maestro 8238). Faltavam os títulos de aprovação e
reprovação, que vivem na tela de alçada, não na de abertura. Adicionado objeto
`MSG_RC` centralizado + `toastMsg()`, chamados em `decidir()` após sucesso —
"Requisição de compras aprovada"/"reprovada" (com o motivo quando reprovada).

**IAG-29 completada** (Maestro 8238, NEXO): campo "Número de cotações" removido
do template HTML (LZSS); label de "Justificativa" mudou para "(opcional)" sem
`required`; validação de backend (`PARSE_App`) não exige mais `justificativa`
na abertura de RC — só na condição `urg/need/cc`. Validação do **cadastro de
fornecedor** (fluxo separado, `process_supplier`) permanece intacta exigindo
justificativa, fora do escopo desta tarefa. Descoberta: o `submit` real do 8238
exige contexto de sessão do Portal do Solicitante (SSO) — chamada direta ao
webhook devolve "Este conteúdo deve ser acessado pelo Portal do Solicitante"
(segurança esperada, não bug). Teste funcional usou validação estática do HTML
publicado + execução isolada da regra de negócio + gravação direta na Table 1
(mesmo mecanismo usado pelo `PARSE_App` internamente).

**IAG-179 completada em 2 Maestros:**
- **8162** (Alçada/Aprovação): não tinha NENHUM mecanismo de atualizar sem
  reload — `carregarChamados()` lia um placeholder estático
  `{{HTTP_Lista_Registros.RESPONSE_BODY}}` injetado só na renderização do
  HTML, nunca via AJAX (causa raiz real do bug "elementos não carregaram e
  exigiram recarregar a página", mencionado na spec). Corrigido com nova ação
  `ListarRegistros` (`CASE_ListarRegistros`/`PARSE_ListarRegistros`) + botão
  "Atualizar" e timestamp "Atualizado às HH:MM:SS". **Armadilha nova
  encontrada:** o bloco novo precisa ser filho de `HTTP_Registros_RC` (onde
  TODOS os outros `CASE_` já residem), não filho direto de
  `TRUE_Existe_Tipo_de_Acao` como as outras sessões assumiram por padrão —
  primeiro deploy ficou no lugar errado (silenciosamente não executava,
  caindo sempre no `500-FALSE` final) e precisou de uma correção de árvore
  num segundo deploy.
- **8195** (RFQ/kanban/propostas/negociação): já tinha botão "Atualizar" na
  topbar (`boot()`, via fetch) — satisfazia "sem reload" mas sem timestamp.
  Adicionado timestamp na topbar + botão "Atualizar" e timestamp dentro do
  **dossiê aberto** (modal), cobrindo Propostas e Negociação sem fechar o
  modal (`atualizarDossie()` reaproveita `abrirDossie()` já testado).

**Teste E2E FINAL completo da Onda 1 inteira** (`_onda1_teste_e2e_final.py`,
dados de teste limpos depois — confirmado 0 resíduos em todas as tabelas e
termos de busca usados na sessão inteira): RC criada sem número de cotações
nem justificativa (IAG-29) → aprovada via 8162 com toast disponível (IAG-39)
→ `ListarRegistros` do 8162 confirmado trazendo a RC sem reload (IAG-179) →
RFQ gerada → `Listar`/`Dossie` do 8195 confirmados funcionando (IAG-179) →
fornecedor com categoria "TI" e CNPJ cadastrado, encontrado via busca
estruturada e convidado (IAG-181) → fornecedor aparece no dossiê junto com
requisitante e aprovador gestor no cabeçalho (IAG-171) → proposta enviada
pelo Portal do Fornecedor → mapa comparativo gerado → cotação aprovada.
**Resultado do teste: `True` em todos os 15 critérios verificados.**

**Backups desta sessão:** `backups/IAG-39-P1-8162-*`, `backups/IAG-29-P1-8238-*`,
`backups/IAG-179-P1-8162-*` e `IAG-179-P1b-8162-*` (correção da árvore),
`backups/IAG-179-P3-8195-*`.

**ONDA 1 (Cotação com o fornecedor) — as 9 tarefas estão 100% concluídas e
testadas E2E:** IAG-39, IAG-180, IAG-29, IAG-179, IAG-42, IAG-172, IAG-46,
IAG-171, IAG-181. Próximo passo: Onda 2 (Aprovação e visibilidade), a partir
da IAG-38 (Central de controle: comprador ↔ categoria e time), sem
dependências pendentes.

---


### 2026-10-02 — IAG-181 (buscar fornecedor por categoria e CNPJ no convite) CONCLUÍDA E TESTADA E2E

**Objetivo:** o comprador encontra o fornecedor certo mesmo sem saber o nome
exato ou o CNPJ (cartão IAG-181, Onda 1, dependia da IAG-171 — já concluída;
última tarefa da Onda 1).

**Descoberta de mapeamento importante:** a entidade nativa `Clientes` do
Desk **não tem campo de categoria** (confirmado lendo `references/api-oficial.md`:
campos reais são `Fantasia`, `RazaoSocial`, `Cnpj`, `Email`, `Observacoes`,
`Fornecedor`). Decisão de design (menor risco, sem migração de schema): a
categoria do fornecedor fica guardada dentro do campo `Observacoes`, no
formato `"Categoria: <texto>"` numa linha dedicada — mesmo campo que a busca
por IA (8451) já lia para o fit-check, agora também lido por busca literal
(sem IA). CNPJ usa o campo nativo `Cnpj`, normalizado para só-dígitos nos
dois lados antes de comparar (funciona com ou sem máscara).

**Backend (Maestro 8451), 2 ações novas (aditivas, zero blocos existentes
alterados):**
- `Buscar Fornecedor Cadastro` — busca **determinística** (sem IA) em
  `Clientes` por categoria (contém, parcial), nome fantasia/razão social
  (contém, parcial) ou CNPJ (exato, normalizado), todos como filtro AND
  quando informados. Retorna `categoria`, `homologado` (S/N, de `Fornecedor`),
  e `ultimaParticipacao` (maior `Campo36`/data de convite em
  `RFQ_Fornecedores`/Table 6 para aquele `chave_cliente`). Erro explícito se
  nenhum filtro for informado.
- `Consultar CNPJ Cadastro` — dado um CNPJ (14 dígitos), varre `Clientes` e
  retorna `encontrado`/`nome`/`razaoSocial`/`email` se já cadastrado (usada
  pelo front para auto-preencher ao digitar).

**Front-end (Maestro 8195, `PARSE_Page_Html`), aditivo dentro da aba
Fornecedores (`renderForn()`):**
- Novo bloco "Buscar fornecedor cadastrado" **acima** da busca por IA já
  existente: 3 campos (categoria — pré-preenchido com `DOS.rfq.categoria`,
  editável; nome fantasia/razão social; CNPJ) + botão "Buscar".
- Campo CNPJ dispara `consultarCnpjCadastro()` no blur (quando atinge 14
  dígitos): mostra preview inline "Já cadastrado: <nome> — <razão social> ·
  <email>" ou aviso de que não foi encontrado; auto-preenche o campo nome se
  vazio — sem sobrescrever o que o usuário já tiver digitado.
- `buscarFornecedorCadastro()` chama a ação nova e **reaproveita 100% a
  infraestrutura já existente** (`renderSugestoes()`/`SUGS`/
  `convidarSugeridos()`), mapeando o resultado para o mesmo formato que a
  busca por IA usa (`tipo:'homologado'`) — um único fluxo de "marcar e
  convidar" para os 3 modos de busca (IA automática, IA livre, cadastro
  estruturado), decisão deliberada de baixo risco em vez de duplicar UI.
- `renderSugestoes()` ganhou exibição opcional de categoria/homologado/
  última participação (só aparece quando o campo existe no objeto — os
  resultados vindos da IA continuam exibidos exatamente como antes, sem
  essas informações extras, retrocompatibilidade confirmada).
- Validado: `node --check` no JS extraído do HTML final (sem erros) antes do
  deploy.

**Teste E2E completo e real** (`_iag181_p4_teste_e2e.py`, dados limpos
depois, confirmado 0 linhas residuais): página publicada ao vivo confirmada
servindo o HTML/JS novo (bloco e funções presentes) → Cliente de teste
criado com categoria "TI" e CNPJ reais → RC categoria "TI" criada → aprovada
→ RFQ gerada → busca por categoria "TI" encontrou o fornecedor de teste →
busca por CNPJ encontrou o mesmo fornecedor → convite enviado com sucesso
através do fluxo reaproveitado de seleção (`convidarSugeridos`). **Resultado
final do teste: True.**

**Todos os "Pronto quando" da spec confirmados com evidência real:**
- [x] Buscar pela categoria "Informática"/"TI" lista os fornecedores dessa
  categoria — confirmado (`achou_por_categoria`/`achou_por_categoria_TI`:
  true, nos 2 testes).
- [x] Informar um CNPJ preenche o nome sem digitação — confirmado
  (`Consultar CNPJ Cadastro` retornou nome/razão social/email corretos ao
  consultar o CNPJ de teste).

**Backups desta sessão:** `backups/IAG-181-P1-8451-*` (backend, 2 ações
novas), `backups/IAG-181-P3-8195-*` (front-end, bloco de busca estruturada).

**Com a IAG-181 concluída, a Onda 1 (Cotação com o fornecedor) está 100%
finalizada** (restava apenas esta tarefa, última da onda por ordem de
execução). Próximo passo: Onda 2 (Aprovação e visibilidade), a partir da
IAG-38 (Central de controle: comprador ↔ categoria e time), sem
dependências.

**Observação herdada (ainda não resolvida, não bloqueia a conclusão da
Onda 1):** não há registro de execução no histórico para IAG-39 (títulos de
mensagens), IAG-29 (remoção do campo "Número de cotações") e IAG-179 (botões
de atualizar sem recarga) — as 3 primeiras tarefas do backlog por data de
entrega. Recomenda-se confirmar com a equipe se foram feitas em outra
frente antes de assumir que estão pendentes.

---


### 2026-09-30 — IAG-171 (navegação e cabeçalho do fluxo da RFQ) CONCLUÍDA 100%

**Objetivo:** deixar claro em que etapa o comprador está e quem já aprovou a
demanda (cartão IAG-171, Onda 1, sem dependências, destrava IAG-181/IAG-45).

**Descoberta de mapeamento importante:** a spec pede 3 pessoas no cabeçalho
(requisitante, aprovador gestor, aprovador de compras), mas o schema da RFQ
(tabela 26) tem uma armadilha: `Campo43` (rotulado "Aprovador") é
**sobrescrito pelo `AprovarCotacao`** com o aprovador de *compras*, perdendo
o aprovador *gestor* da RC que estava lá antes. Confirmado lendo o código
de `PARSE_Aprovar_RC`/`PARSE_AprovarCotacao`: `Campo51` ("Aprovadorrc") é
gravado uma única vez na criação da RFQ e **nunca mais tocado depois** —
usado como fonte estável do aprovador gestor, enquanto `Campo43` (que muda)
é a fonte do aprovador de compras.

**Backend (`PARSE_Dossie`, 8195):** passa a expor `requisitante`
(Campo34), `aprovador_gestor` (Campo51) e `aprovador_compras` (Campo43),
além de todos os demais campos da RC (código item, unidade, moeda,
categoria, centro de custo, data solicitação, condição de pagamento, prazo
de entrega, justificativa, observações) — tudo que a aba "RC" renomeada
precisa mostrar.

**Front-end (`PARSE_Page_Html`, 8195) reescrito:**
- Abas renomeadas e reordenadas: **RC** (ex-Resumo, dados completos da
  requisição) → **RFQ** (nova, resumo operacional da cotação) →
  **Fornecedores** → **Mapa** → **Propostas** → **Seleção** (ex-OC/ERP).
  "Mapa" e "Propostas" apontam pro mesmo conteúdo já testado
  (`renderProp()`), decisão deliberada de baixo risco em vez de reescrever
  lógica JS complexa e madura.
- `function tab()` convertida em navegação sequencial
  (`ETAPAS_ORDEM=['rc','rfq','forn','mapa','prop','oc']`) + `etapaAnterior()`/
  `etapaProximo()` + botões no rodapé de cada etapa (desabilita "Anterior"
  na primeira, muda texto pra "Concluído" na última).
- Cabeçalho (`d_meta`): mostra as 3 pessoas com ícones diferenciados
  (requisitante 👤, aprovador gestor ✅, aprovador de compras 💵 — só
  aparece depois de aprovada a cotação).
- Insights de IA deixaram de ser uma aba própria no menu — movidos para
  dentro da aba Mapa via `renderMapaTab()` (reaproveita o DOM já
  renderizado por `renderInsights()`, sem duplicar lógica).
- Validado: `node --check` no JS extraído (sem erros), todos os `id=`
  referenciados via `el()` existem no HTML.

**Teste E2E completo e real:** RC criada com requisitante identificado →
aprovada por um "aprovador gestor" → fornecedor convidado → proposta
enviada → cotação aprovada por um "aprovador de compras" diferente →
`Dossie` chamado e confirmado retornando **as 3 pessoas certas
simultaneamente**, cada uma vindo da fonte certa (confirmando que o
aprovador gestor não se perde depois da aprovação de compras).
`RESULTADO: True`. Front-end confirmado ao vivo (página real publicada,
mesma URL do iframe do Space): marcador de deploy, abas RC/RFQ/Seleção,
botões Anterior/Próximo, Insights fora do menu principal — tudo presente.

**Dados de teste limpos e confirmados: 0 linhas residuais em 7 tabelas
(1, 6, 7, 10, 11, 25, 26).**

**Backups desta sessão:** `backups/IAG171-P1-8195-*` (Dossie, 3 pessoas),
`backups/IAG171-P2-8195-*` (front-end, stepper navegável).

---


### 2026-09-30 — IAG-46 (formulário do fornecedor em planilha) CONCLUÍDA 100%

**Objetivo:** formulário rápido de preencher, em formato de planilha, que
aceita cotar só parte dos itens (cartão IAG-46, Onda 1, dependia da IAG-172).

**Backend (`PARSE_Enviar`, 8474):** aceita `itens_json` (array de
`{chaveRFQItem, campo:valor,...}`), permitindo envio parcial — linhas em
branco não bloqueiam o envio, ficam marcadas como `itens_nao_cotados`.
Modelo de dados 100% reaproveitando `Campo45` (Campos Extras, já existente):
`{itens:{chaveRFQItem:{...}}, itens_cotados:[...], itens_nao_cotados:[...],
cabecalho:{...}}`. `Status` (Campo33) grava `"Parcial"` quando há itens não
cotados, senão `"Enviada"` (comportamento antigo 100% preservado quando o
payload não traz `itens_json`).

**Bug real introduzido e corrigido durante a própria implementação:** o
limite inicial `[:4000]` no truncamento do `Campo45` (herdado do formato
antigo, pensado pra um objeto plano pequeno) **truncava e corrompia o JSON
no meio de uma string** com muitos itens — confirmado com erro real
(`Unterminated string`) ao testar 100 itens. Teste isolado do limite real
da Tables API confirmou que um campo texto aceita até 100.000 caracteres
sem problema. Corrigido para `[:120000]`.

**Teste explícito de payload com 100 itens** (exigido pela spec):
100 linhas de RFQ reais criadas no mesmo pacote → 1 convite → 1 proposta
cotando todos os 100 → confirmado lendo a tabela: **100 de 100 itens
gravados integralmente**, ~25KB de payload, bem dentro do limite real.
**Conclusão: salvar 100 itens NÃO estoura o limite de payload da Tables
API** (era só o truncamento artificial que eu mesmo tinha colocado).

**Front-end (`PARSE_Page_Html`, 8474) reescrito totalmente:**
- Indicador de urgência removido da página (confirmado ao vivo:
  `v_urg`/`urgência` ausentes do HTML publicado).
- Cabeçalho: condição de pagamento em lista suspensa (com as opções
  configuradas no Setup, IAG-172), anexo, observações, "Responder até"
  somente leitura.
- Tabela tipo planilha: 1 linha por item do pacote (`itens_pacote`, já
  exposto pelo backend desde a correção do bug N-itens), colunas vindas do
  `setup_rfq`/`campos_extras_config` (com fallback pras 4 colunas padrão —
  preço unitário, moeda, prazo de entrega, NCM — se a RFQ não tiver Setup
  configurado). "Necessário até" fica somente leitura por linha.
- Navegação por teclado (Tab avança/recua entre células, Enter e setas
  ↑/↓ movem verticalmente) e colar do Excel (colar numa célula com texto
  multi-linha/tab distribui automaticamente pelas linhas e colunas
  seguintes, formato TSV padrão de copiar do Excel).
- Validado: `node --check` no JS extraído (sem erros), todos os `id=`
  referenciados via `el()` existem no HTML (checagem automatizada).

**2º bug real encontrado durante o teste E2E (mesma classe dos bugs do
bug N-itens):** `PARSE_Carregar` buscava o snapshot do Setup comparando
`Campo26 == out["rfq"]` (o código do PACOTE), mas o snapshot é gravado por
ITEM (`Campo26 = RFQ-{bc}-01`, etc, gerado pelo `GerarRFQ`/`Aprovar_RC`) —
nunca batia, `setup_rfq` sempre vinha vazio mesmo com o Setup configurado
corretamente pela IAG-172. Corrigido: busca aceita o pacote OU qualquer
item que comece com o prefixo do pacote.

**Teste E2E completo e real, exatamente o cenário pedido pela spec**
("o fornecedor cola 20 linhas do Excel, deixa 80 em branco e envia uma
proposta parcial" — testado com 25/5/20 por ser mais rápido de verificar,
mesma mecânica): RC com 25 itens no mesmo pacote → aprovada → Setup
configurado com 2 colunas customizadas (preço unitário, prazo de entrega)
→ fornecedor convidado → portal carregado confirmando `itens_pacote` (25
itens) e `setup_rfq` corretos (as 2 colunas customizadas, não o fallback)
→ fornecedor cotou 5 itens, deixou 20 em branco → **confirmado lendo a
proposta gravada: `Status="Parcial"`, `itens_cotados=5`,
`itens_nao_cotados=20`, exatamente como esperado.** `RESULTADO: True`.

**Todos os "Pronto quando" da spec confirmados com evidência real:**
- [x] O fornecedor cola/preenche N linhas, deixa outras em branco e envia
  uma proposta parcial — confirmado (5 de 25, `Status=Parcial`).
- [x] A página não mostra nenhuma informação de urgência — confirmado ao
  vivo lendo o HTML publicado.
- [x] Salvar 100 itens não estoura o limite de payload da Tables API —
  testado explicitamente, confirmado (100 de 100 itens íntegros).

**Backups desta sessão:** `backups/IAG46-P1-8474-*` (backend, envio por
item), `backups/IAG46-P2-8474-*` (fix do limite de truncamento),
`backups/IAG46-P3-8474-*` (front-end, planilha), `backups/IAG46-P4-8474-*`
(fix da leitura do snapshot do Setup).

**Dados de teste de todas as rodadas desta sessão (IAG-46) limpos e
confirmados: 0 linhas residuais em 6 tabelas (1, 6, 7, 10, 25, 26).**

**Pendência real fora do escopo desta tarefa:** o Mapa Comparativo "por
item" (linha = item, coluna = fornecedor — IAG-174) continua comparando
por proposta inteira, não por item; a IAG-46 alimenta os dados certos
(`itens_cotados` por proposta) mas a visão comparativa em si é escopo da
própria IAG-174, que ainda não foi feita.

---


### 2026-09-30 — BUG CRÍTICO N-itens: 100% CONCLUÍDO em todos os 5 Maestros

**Conclusão da correção iniciada mais acima nesta sessão. Progresso final:
5 de 5 Maestros corrigidos e testados ponta a ponta.**

**Última causa raiz encontrada (durante o teste E2E final):** `PARSE_Mapa`,
`PARSE_AprovarCotacao`, `PARSE_EmpacotarOC`, `PARSE_AvancarRodadaNegociacao`
e `PARSE_InsightsNegociacao` (8495) buscavam a proposta do fornecedor
(tabela 7) comparando `Campo26 == chaveRFQ` (o item exato recebido no
payload) — mas a proposta é gravada com `Campo26 = código do PACOTE`
(herdado do convite, desde a correção do 8451). A busca nunca batia, e o
Mapa Comparativo retornava "nenhuma proposta recebida" mesmo com propostas
reais no banco. **Corrigido nos 5 blocos**: extrai o pacote via regex de
`chaveRFQ` e a busca aceita `Campo26 == item` OU `Campo26 == pacote`.

**Teste E2E FINAL, fluxo completo do início ao fim** (dados de todas as
rodadas de teste limpos depois, confirmado 0 linhas residuais nas 7 tabelas
envolvidas — 1, 6, 7, 10, 11, 25, 26):
1. RC de teste criada com 2 itens no mesmo pacote.
2. Aprovada via 8162 chamando só a chave do item -01 → ambos os itens
   aprovados, ambas as RFQs geradas com snapshot.
3. Fornecedor convidado via 8451 usando a RFQ do item -01 → 1 convite/token
   cobrindo o pacote inteiro.
4. Proposta enviada pelo fornecedor via 8474 (`enviar_proposta`).
5. `MapaComparativo` (8495) encontrou a proposta corretamente.
6. `AprovarCotacao` (8495) aprovado.
7. **Confirmado lendo a tabela 26: as DUAS RFQs do pacote foram para
   "Cotação Aprovada" juntas** (antes da última correção, só a chamada
   explícita avançava, e a proposta nem era encontrada).
8. `EmpacotarOC` (8495) chamado.
9. **Confirmado lendo a tabela 11: DUAS OCs foram geradas, uma por item,
   cada uma com o item/quantidade corretos.**

**`RESULTADO FINAL: True`.**

**Dano real de produção recuperado nesta sessão:** o pacote
`PAC-4B92BC3119774040` (notebook, mouse, teclado — pedido real que estava
com 2 de 3 itens travados em "Aberto" há dias) foi corrigido: os 3 itens
estão "Aprovado" e as 3 RFQs (`-01`, `-02`, `-03`) existem na tabela 26.

**Resumo de todas as correções aplicadas nesta sessão (bug N-itens):**
| Maestro | Bloco(s) | O que mudou |
|---|---|---|
| 8162 | `PARSE_Aprovar_RC` | Aprova todos os itens do pacote juntos; gera 1 RFQ por item; corrigida referência à tabela bloqueada (INCIDENTE-000003); adicionado snapshot por item (lacuna nova encontrada) |
| 8195 | `PARSE_GerarRFQ` | Mesmo tratamento no botão manual "Gerar RFQ" |
| 8451 | `PARSE_Provisionar_Fornecedor` | Convite gravado com o código do PACOTE (não do item) — 1 token serve para todos os itens; e-mail lista todos os itens quando há mais de 1 |
| 8474 | `PARSE_Carregar` | Lista todos os itens do pacote (`itens_pacote`), não só 1 |
| 8495 | `PARSE_AprovarCotacao`, `PARSE_EmpacotarOC` | Propagam aprovação/OC para todas as linhas de RFQ do pacote (1 OC por item, mesma proposta vencedora) |
| 8495 | `PARSE_Mapa`, `PARSE_AprovarCotacao`, `PARSE_EmpacotarOC`, `PARSE_AvancarRodadaNegociacao`, `PARSE_InsightsNegociacao` | Busca de propostas corrigida para aceitar `Campo26` = item OU pacote |

**Backups de todas as etapas:** `backups/BUGN-P1-8162-*` até
`backups/BUGN-P8-8495-*` (8 conjuntos de backup, um por correção aplicada).

**Decisões de escopo conscientes, fora desta correção** (documentadas para
não confundir trabalho futuro):
- Mapa comparativo "por item" (linha = item, coluna = fornecedor, como a
  IAG-174 pede) **não foi implementado** — o Mapa continua comparando por
  proposta inteira. Isso é trabalho de UI/análise nova da própria IAG-174,
  não uma correção deste bug.
- OC continua sendo 1 por item (não uma OC única multi-item) — decisão
  deliberada, mais segura e não invade o desenho ainda não feito de
  IAG-175/178 (seleção por linha, divisão entre fornecedores).
- `PARSE_Reprovar_RC`/`PARSE_SLA_Escalonar` (8162) e `PARSE_Listar`/
  `PARSE_Dossie` (8195) ainda não replicam a lógica de pacote — não
  bloqueiam o fluxo principal (aprovar→RFQ→convite→proposta→mapa→
  aprovação→OC, que é o caminho crítico testado), mas são follow-ups
  naturais se o usuário topar reprovar/escalonar pacotes multi-item ou
  quiser o front do 8195 já mostrando "isto é 1 pedido com N itens".

**Próximo passo:** retomar a IAG-46 (formulário do fornecedor em planilha
com envio parcial), que foi o motivo original de descobrir este bug — agora
com uma base de N-itens de verdade funcionando ponta a ponta.

---


### 2026-09-30 — BUG CRÍTICO N-itens: 8474 (Portal do Fornecedor) corrigido — 4 de 5 Maestros concluídos

**`PARSE_Carregar` (8474) corrigido:** agora busca todos os itens do pacote
(usando `out["rfq"]` que já é o código do pacote, graças à correção do 8451)
com `Campo27 == pacote OR Campo27 startswith pacote + "-"`. Nova chave na
resposta: `itens_pacote` (array JSON com `chaveRFQItem`/`item`/`qtd`/
`unidade`/`codigoItem`/`dataNecessidade` de cada item). Os campos antigos
(`item`/`qtd`/`urgencia`/`data_necessidade`) continuam preenchidos com os
dados do primeiro item, por retrocompatibilidade com qualquer coisa que
ainda espere o formato antigo.

**Teste E2E completo e real** (dados limpos depois, confirmado 0 resíduos):
RC de teste com 3 itens no mesmo pacote → aprovada (só a chave do item -01,
via 8162) → fornecedor convidado (usando a RFQ do item -01, via 8451) →
token de acesso do convite obtido → `PARSE_Carregar` (8474) chamado com esse
token → **retornou os 3 itens do pacote corretamente**, cada um com seu
`chaveRFQItem`, nome e quantidade certos. `RESULTADO: True`.

**Progresso total do bug crítico: 4 de 5 Maestros corrigidos e testados**
(8162, 8195, 8451, 8474). Falta: **8495** (mapa comparativo, aprovação de
cotação, empacotar OC) — é o mais complexo, ainda por fazer.

**Backup desta etapa:** `backups/BUGN-P5-8474-*`.

---


### 2026-09-30 — BUG CRÍTICO N-itens: 8451 (convite) corrigido, lacuna de snapshot no 8162 fechada

**Continuação da correção iniciada mais acima nesta sessão (8162/8195 já
concluídos). Progresso: 3 de 5 Maestros corrigidos.**

**Decisão de design tomada:** `RFQ_Fornecedores.Campo26` (tabela 6) passa a
gravar o **código do pacote de RFQ** (`RFQ-{bc}`, sem sufixo `-NN`) em vez do
código de um item específico. Consequência: **1 convite/token por
fornecedor serve para todos os itens do pacote** — é exatamente o modelo que
IAG-46/IAG-172 já pressupõem (1 formulário, N itens, 1 fornecedor).

**Lacuna encontrada e corrigida durante o processo:** `PARSE_Aprovar_RC`
(8162) criava a RFQ mas **não gerava snapshot** (IAG-42/IAG-172), diferente
do `PARSE_GerarRFQ` (8195) que já gerava. Corrigido: agora cada item do
pacote aprovado via 8162 também ganha seu snapshot individual (config +
setup default), replicando exatamente a lógica que já existia no 8195.

**`PARSE_Provisionar_Fornecedor` (8451) corrigido:**
- `chave_rfq_item` (a RFQ do item individual recebida no payload) continua
  sendo usada para buscar o snapshot correto (sem essa separação, o
  snapshot nunca seria encontrado, já que é gravado por item, não por
  pacote).
- `chave_rfq` passa a ser o código do pacote (extraído via regex do item),
  usado para: verificação de convite duplicado (agora por pacote, correto),
  gravação em `RFQ_Fornecedores.Campo26`, e texto do e-mail.
- Texto do e-mail: quando o pacote tem mais de 1 item, monta uma lista
  `<ul><li>item (Qtd X)</li>...</ul>` com todos os itens do pacote em vez
  de mostrar só 1 item — o fornecedor já vê que está cotando um pedido com
  vários itens antes mesmo de abrir o portal.

**Teste E2E realizado** (dados limpos depois, confirmado): RC de teste com
2 itens no mesmo pacote → aprovada (só a chave do item -01) → confirmado 2
snapshots gerados (1 por item, corrigindo a lacuna) → fornecedor convidado
usando a RFQ do item -01 → confirmado que `RFQ_Fornecedores.Campo26` grava
exatamente o código do pacote (`RFQ-{bc}`, sem sufixo) → confirmado lendo o
código gravado no Maestro que a lógica de listar itens no e-mail está
correta (`itens_pacote_txt`).

**Backups desta sessão:** `backups/BUGN-P3-8451-*` (versão inicial,
substituída), `backups/BUGN-P3v2-8451-*` (versão corrigida final),
`backups/BUGN-P4-8162-*` (fix do snapshot faltante).

**PENDENTE (continua depois):**
- **8474 (portal):** ainda carrega 1 item só via `PARSE_Carregar` — precisa
  passar a listar TODOS os itens do pacote (usando o token do convite, que
  agora é por pacote) para a tabela do formulário funcionar com N linhas.
  Este é o ponto que a IAG-46 (planilha do fornecedor) realmente consome.
- **8495 (mapa/aprovação/OC):** `PARSE_Mapa`, `PARSE_AprovarCotacao`,
  `PARSE_EmpacotarOC` ainda operam sobre 1 RFQ = 1 item.
- **8162:** `PARSE_Reprovar_RC`/`PARSE_SLA_Escalonar` ainda não replicam a
  lógica de pacote (só `Aprovar_RC` foi corrigido até agora).
- **8195:** `PARSE_Listar`/`PARSE_Dossie` ainda não agrupam visualmente por
  pacote no front.

---


### 2026-09-30 — BUG CRÍTICO N-itens: correção EM ANDAMENTO (8162 e 8195 concluídos)

**Contexto:** usuário reportou que RC/RFQ deveriam suportar N itens dentro de
uma mesma solicitação, e que o sistema estava tratando linha a linha quando
deveria agrupar. Investigação confirmou: é um bug real e crítico, com dano
concreto já em produção.

**Descoberta principal:** a criação de RC (Maestro 8238, `process_submit()`)
**já suporta N itens desde o início** — `pac = "PAC-" + bc`, até 30 itens por
solicitação, grava `Campo52` (Nº do Pacote, coluna que já existia no schema
mas nunca fora usada por nenhum outro Maestro) em cada linha
(`RC-{bc}-01`, `-02`, `-03`...). O bug estava 100% nos pontos *downstream*
(alçada, geração de RFQ, convite, portal, operações), que sempre trataram
cada linha isoladamente, nunca agrupando por pacote.

**Dano real confirmado em produção:** pacote `PAC-4B92BC3119774040` (Notebook
HP EliteBook, mouse, teclado — mesma solicitação) tinha só o item -01
(notebook) aprovado/RFQ gerada; -02 e -03 (mouse, teclado) travados em
"Aberto" há dias, nunca avançaram.

**Modelo de correção:** reaproveitar `Campo52` (RC) como chave de
agrupamento; para RFQ (tabela 26, sem campo equivalente), extrair o pacote
via regex do próprio `Campo27` (`^(RFQ-.+)-(\d{2})$`). Zero mudança de
schema — só lógica. Retrocompatível: RC/RFQ sem pacote = "pacote de si
mesma", comportamento idêntico ao anterior.

**Corrigido e testado nesta sessão:**
1. **`PARSE_Aprovar_RC` (8162):** ao aprovar 1 item do pacote, agora aprova
   TODOS os itens do pacote e gera 1 RFQ por item. Também corrigida uma
   regressão isolada encontrada no processo: ainda referenciava
   `TablesMaestro3` (bloqueada, INCIDENTE-000003) em vez de `TablesMaestro26`.
   **Usado para recuperar o dano real**: chamando `Aprovar` com a chave do
   item -02 (mouse, travado), os 3 itens do pacote real foram aprovados e as
   RFQs -02/-03 foram geradas — confirmado lendo a tabela depois
   (`RC-4B92BC3119774040-01/-02/-03` todas "Aprovado", `RFQ-...-01/-02/-03`
   todas existentes na tabela 26).
2. **`PARSE_GerarRFQ` (8195):** mesmo tratamento — ao receber a chave de 1
   item do pacote, expande para todos os itens e gera 1 RFQ por item (com
   snapshot IAG-42/IAG-172 cada uma), pulando os que já existem.

**Teste E2E realizado** (dados de teste limpos depois, confirmado): criada
RC de teste com 3 itens no mesmo pacote (simulando o formato exato do
8238) → aprovada chamando só a chave do item -01 → resultado: **os 3 itens
foram aprovados e as 3 RFQs foram geradas corretamente**, cada uma com o
`ChaveRC`/`Item` certo. `RESULTADO: True`.

**Backups desta sessão:** `backups/BUGN-P1-8162-*`, `backups/BUGN-P2-8195-*`.

**PENDENTE (trabalho não concluído ainda, a continuar):**
- `PARSE_Reprovar_RC`, `PARSE_SLA_Escalonar`, `PARSE_Montar_Prompt_Alcada`
  (8162) ainda tratam item isolado — reprovar/escalonar 1 item do pacote
  hoje não afeta os demais.
- `PARSE_Listar`/`PARSE_Dossie` (8195) ainda listam RC/RFQ item a item, sem
  agrupar visualmente por pacote — front ainda não mostra "isto é 1 pedido
  com 3 itens".
- **8451 (convite):** `PARSE_Provisionar_Fornecedor` ainda convida fornecedor
  para 1 item só — precisa operar sobre o pacote de RFQ inteiro.
- **8474 (portal):** já tem o Setup por-RFQ (IAG-172) mas ainda lista só 1
  item — falta agrupar todos os itens do pacote no formulário do fornecedor.
- **8495 (mapa/aprovação/OC):** `PARSE_Mapa`, `PARSE_AprovarCotacao`,
  `PARSE_EmpacotarOC` etc. ainda operam sobre 1 RFQ = 1 item — é o
  pré-requisito direto da IAG-174 (mapa "RFQ com 5 itens") e IAG-175.
- Pacote de teste antigo `PAC-TESTEPACK1786380` (2 itens, já aprovado,
  de sessão anterior) não foi tocado nem limpo — inofensivo, decisão de
  não tocar em dados de outra sessão sem necessidade.
- Depois de tudo corrigido: retomar a IAG-46 (que motivou a descoberta deste
  bug), agora com a base de N-itens de fato funcionando ponta a ponta.

---


### 2026-09-30 — IAG-172 (Tela de Setup da RFQ) CONCLUÍDA E TESTADA E2E

**Objetivo:** o comprador decide, evento a evento, o que cada fornecedor
precisa preencher (cartão IAG-172, Onda 1). Pré-requisito da IAG-46 e IAG-45.

**Modelo de dados:**
- Tabela nova `Nexo_RFQ_SetupTemplates` (chave `000027`, ID 8756), criada via
  criação de tabela nova (operação segura — diferente da edição de schema
  existente que causou o INCIDENTE-000003). Schema: Campo26=Nome,
  Campo27=Categoria, Campo28=Setup(JSON), Campo29=Ativo, Campo30=CriadoEm.
- Setup por-RFQ (não-template) vive dentro do MESMO snapshot já existente da
  IAG-42 (tabela 000025), sob uma chave nova `"setup"` no JSON, sem tocar nos
  demais campos de config já lidos por 8495/8451/8474.
- Estrutura do JSON do Setup: `{modelo_base, cabecalho:[{campo,label,tipo,
  opcoes?,obrigatorio}], colunas:[...mesmo formato...], variar_por_fornecedor}`.
- Os 4 modelos-base (Material/Serviço fixo/Serviço por hora/Recorrente) são
  presets hardcoded no JS do front, sem lógica server-side dedicada.

**Backend (Maestro 8195), aditivo, zero blocos existentes alterados:**
- `PARSE_GerarRFQ` inicializa um `setup` default no snapshot (fallback nos
  campos extras globais do Portal, `Config_RFQ.Campo33`, se existirem).
- 3 ações novas: `SalvarSetupRFQ` (grava/atualiza setup no snapshot da RFQ),
  `SalvarTemplateSetup` (grava na tabela 27), `ListarTemplatesSetup` (lista
  templates ativos). Todas seguem o padrão `CASE_X`+`PARSE_X` filhos de
  `TRUE_Existe_Tipo_de_Acao`.

**Front-end (Maestro 8195, `PARSE_Page_Html`), aditivo:**
- Modal `#ov_setup`: escolha de modelo-base (4 botões), lista editável de
  campos de cabeçalho e colunas por linha (add/remove/tipo/obrigatório/
  opções), select de template salvo, salvar como template.
- `gerarRFQ()` abre o Setup automaticamente após gerar a RFQ, antes do
  convite de fornecedores — exatamente o fluxo pedido pela spec.
- Botão "Setup do formulário" na tela de detalhe da RFQ (dossiê), para
  reabrir/editar depois.
- Validado: `node --check` no JS extraído (sem erros), todos os `id=`
  referenciados via `el()` existem no HTML (checagem automatizada, 0
  faltando), página ao vivo confirmada servindo a versão nova.

**2 regressões críticas adicionais encontradas e corrigidas durante o teste
E2E** (no Maestro 8474, Portal do Fornecedor — mesma causa raiz das outras
regressões desta sessão, reescrita de blocos durante a migração de 29/09):
1. `PARSE_Carregar`, `PARSE_Enviar` e `PARSE_Portal_Proposta` ainda liam
   `TablesMaestro3` (a tabela bloqueada pelo INCIDENTE-000003!) em vez de
   `TablesMaestro26`. Corrigido (substituição textual isolada nos 3 blocos).
2. `PARSE_Carregar` só lia `Campo33` global — agora lê o setup do snapshot
   (tabela 25) com prioridade, e cai no global só se a RFQ não tiver setup
   configurado (retrocompatível).

**Descoberta de arquitetura confirmada nesta sessão** (reforça a mesma regra
já registrada na sessão da IAG-180): o `IF_Existe_Tipo_de_Acao`/seus ramos
`TRUE_`/`FALSE_` nunca executam Python de verdade — só um `CASE_`/`PARSE_`
filho novo na tree executa. Usado corretamente em todos os blocos novos desta
sessão desde o início (evitou repetir o erro).

**Teste E2E completo e real** (`_iag172_teste_e2e_completo.py`, dados
limpos depois — confirmado 0 linhas residuais em todas as tabelas): RFQ-A
criada → setup "serviço por hora" montado e salvo (`SalvarSetupRFQ`) → salvo
como template (`SalvarTemplateSetup`) → RFQ-B criada (RC diferente) →
template aplicado na RFQ-B → fornecedor convidado → `PARSE_Carregar` do 8474
chamado com o token real do fornecedor → retornou exatamente as 4 colunas do
template (Valor-hora Júnior/Pleno/Sênior, Horas Estimadas), confirmadas como
sendo da RFQ-B (não campos globais). **Resultado final do teste: True.**

**Backups desta sessão:** `packaging/backups/IAG-172-P1-8195-*` (snapshot
default), `IAG-172-P2-8195-*` (3 ações novas), `IAG-172-P3-8195-*` (front),
`IAG-172-P4-8474-*` (setup por-RFQ no Portal), `FIX-8474-TABELA3-*` (fix da
tabela bloqueada).

**Pendências reais fora do escopo desta tarefa** (não bloqueiam a IAG-172,
mas ficam registradas para as próximas tarefas da Onda 1, que dependem dela):
- IAG-46 (formulário do fornecedor em planilha, com envio parcial) ainda não
  foi feita — vai consumir exatamente o `setup_rfq`/`campos_extras_config`
  que a IAG-172 agora expõe.
- O Portal do Fornecedor (8474) ainda renderiza os campos extras de forma
  genérica (não en formato de tabela/planilha) — isso é escopo da IAG-46.
- Vale um teste manual pela UI real (clicar em "Gerar RFQ" no 8195 ao vivo e
  ver o modal de Setup abrir) para confirmar visualmente, já que todos os
  testes desta sessão foram via chamada direta ao webhook.

---


### 2026-09-30 — Regressão crítica encontrada e corrigida: `SalvarConfigRFQ` ausente no 8495 (IAG-42)

**Contexto:** ao avançar para a próxima tarefa do backlog, verifiquei o estado
real da IAG-42 (prazos/templates/SMTP por RFQ, snapshot de config) antes de
assumi-la como concluída, já que já tinha encontrado 2 regressões silenciosas
nesta mesma área durante a sessão de IAG-180 (reply-to e marcador de assunto
perdidos numa reescrita anterior do Maestro).

**Achado:** a ação `SalvarConfigRFQ` — que o modal de Configuração do front
(8195, `#ov_cfg`) chama diretamente para salvar prazos/pesos/regras de negócio
— **não existia mais no fluxo do 8495** (nenhum `CASE_SalvarConfigRFQ`).
Qualquer tentativa de salvar a configuração pela tela falhava silenciosamente
(a chamada caía no ramo padrão "backend RFQ Operacoes...", sem gravar nada,
sem erro visível). Confirmado com teste real: `SalvarConfigRFQ` com
`prazo_max_entrega` não alterava a Table 000008.

**Causa provável:** mesma raiz das outras 2 regressões já documentadas hoje —
a reescrita de blocos do 8495 durante a migração da tabela 26 (INCIDENTE-000003,
29/09) partiu de uma versão de fluxo anterior à implementação completa da
IAG-42/IAG-180, perdendo blocos adicionados depois daquele ponto.

**Correção aplicada** (`_fix_salvarconfigrfq.py`, aditiva, zero blocos
existentes alterados — confirmado por trava que compara bloco a bloco com o
original): adicionado `CASE_SalvarConfigRFQ` + `PARSE_SalvarConfigRFQ` novos,
filhos de `TRUE_Existe_Tipo_de_Acao` (mesmo nível dos outros `CASE_`). Grava
por upsert na única linha de `Config_RFQ` (Table 000008, Chave 81), mapeando
os mesmos campos que o `_snap_to_cfg` já usa (Campo1=prazo_resposta,
Campo2=min_cotacoes, Campo3-5=pesos, Campo6-7=fup, Campo8=peso_historico,
Campo9=prazo_max_entrega, Campo10=peso_qualidade, Campo27-31=erp/ia/pagamento/
regras, Campo37-38=erp avançado).

**Teste E2E de confirmação (dados de teste limpos depois, confirmado 0 linhas
restantes):** salvou `prazo_max_entrega=7` → confirmado gravado na Table 8
(`Campo9=7`) → RFQ criada (snapshot grava `7`) → config global alterada para
`99` **depois** da RFQ → `MapaComparativo` da RFQ usou `prazo_max_entrega=7`
(do snapshot, não o `99` global) e avaliou `conforme_prazo=False` para uma
proposta de prazo 10 — exatamente o comportamento esperado quando o snapshot
funciona ponta a ponta. Config global restaurada ao valor original (`Campo9=0`)
depois do teste.

**Conclusão sobre a IAG-42:** com essa correção, a tarefa está de fato
completa e funcional — grava snapshot na criação da RFQ (8195), lê o snapshot
com fallback pro global em 8495 e 8451, e agora a tela de configuração
consegue salvar de novo. **Recomenda-se um teste manual pela UI real** (modal
de Configuração no 8195 ao vivo) para confirmar visualmente, já que todos os
testes desta sessão foram via chamada direta ao webhook.

**Backup:** `backups/FIX-SALVARCONFIGRFQ-8495-*`.

---


### 2026-09-30 — IAG-180 fase 2 (parte B) CONCLUÍDA: captura de resposta por e-mail na Timeline

**Objetivo:** fechar o "Pronto quando" pendente da IAG-180 ("a resposta [do
fornecedor] chega ao histórico da RFQ"). A fase 1 (texto de instrução) e o
teste de Reply-To (28/09) já estavam feitos; faltava o Maestro 8495 tratar de
fato o disparo nativo do Desk quando alguém responde ao TokenEmail de captura.

**Descoberta 1 (escopo real diferente do documentado):** o `reply-to` no
envio de negociação (`PARSE_EnviarNegociacao`/`HTTP_Email_Negociacao`), que uma
sessão anterior registrou como "já implementado" (`_iag42_p5_8495.py`, 28/09),
**não estava presente no fluxo real em produção** ao ler o Maestro 8495 hoje —
provavelmente perdido numa reescrita posterior (migração da IAG-42/tabela 26,
29/09, que reescreveu blocos deste mesmo Maestro a partir de outra versão base).
Reimplementado nesta sessão.

**Descoberta 2 (armadilha nova da plataforma, importante para o futuro):**
**o próprio nó de um `IF` (`FALSE_Existe_Tipo_de_Acao`/`TRUE_...`) é tratado
pela plataforma como um "return" estático — NUNCA executa Python de verdade,
mesmo sobrescrevendo seu `jsonata` com a diretiva `#python,resultado!`.**
Confirmado por teste isolado: um bloco Python escrito diretamente nesse nó
nunca roda o corpo da função (nenhum efeito colateral, nenhuma gravação),
mas o trace de execução (`Logs/lista`) mostra `"500-FALSE"` de qualquer forma,
dando falsa impressão de que executou. A solução correta é **adicionar um
bloco novo como FILHO desse nó na `tree`** (ex: `CASE_X`/`PARSE_X`) — aí sim
executa Python normalmente. **Registrar esta regra junto das outras
armadilhas conhecidas da plataforma** (`knowledge/fluxo-completo-rfq-testado.md`).

**Implementação final (Maestro 8495), tudo confirmado por teste real ao vivo:**
1. `BEGIN_init.response_model` ganhou 4 campos novos (`from`/`to`/`subject`/`body`),
   antes ausentes — aditivo, não afeta nenhum caller existente (chegam vazios
   se não enviados).
2. `FALSE_Existe_Tipo_de_Acao` mantido **100% intacto** (return estático
   original) — zero mudança de comportamento para chamadas sem `acao` e sem
   `from` (confirmado: resposta idêntica byte a byte ao original).
3. Bloco novo **`PARSE_EmailEntrada`** (filho de `FALSE_Existe_Tipo_de_Acao`
   na tree): se `from` existir, extrai a chave da RFQ do assunto (marcador
   `[rfq-<CHAVE>]`) ou, na ausência, casa pelo e-mail do fornecedor em
   `RFQ_Fornecedores` (Campo32); grava na Timeline (`TablesMaestro10`,
   `Campo29="resposta"`).
4. `PARSE_EnviarNegociacao` passa a prefixar o assunto com `[rfq-<CHAVE>]` e
   expor `replyTo` (TokenEmail `iagentics.8495.EHY65WzBa5iMJRY@desk.ms`) no
   `out`; `HTTP_Email_Negociacao` ganhou o header `reply-to` correspondente.

**Testes realizados (dados de teste limpos depois, 0 linhas restantes
confirmado em todas as tabelas envolvidas):**
- E2E completo (RC→aprovação→RFQ→convite→proposta→mapa→aprovação→OC) rodou
  sem nenhuma regressão após as mudanças.
- Captura via marcador `[rfq-CHAVE]` no assunto: `{"ok":"S","vinculado":"S"}`,
  evento gravado na Timeline com o corpo da mensagem.
- Captura via fallback (e-mail do fornecedor, sem marcador no assunto):
  mesmo resultado positivo.
- Regressão: chamada com `acao:"Ping"` roteia exatamente como antes (por
  `TRUE_Existe_Tipo_de_Acao`); chamada vazia (sem `acao`, sem `from`) devolve
  `{"msg":"backend RFQ Operacoes - use o MiniApp comprAI","pass":true}`,
  idêntico ao comportamento pré-mudança.

**Scripts desta sessão:** `_iag180_p2_implementar_v2.py` (script definitivo,
idempotente, com dry-run/--apply, backups e travas), `_iag180_p2_teste_real.py`,
`_iag180_p2_teste_regressao.py`, `_iag180_p2_limpar_teste.py`. Scripts de
diagnóstico intermediários (`_iag180_p2_diag_deploy*.py`, `_iag180_p2_investigar*.py`,
`_iag180_p2_ver_*.py`) podem ser removidos — mantidos só para rastro da sessão.
**Backups pré-deploy:** `backups/IAG-180-P2-8495-*` e `backups/IAG-180-P2-V2-8495-*`.

**IAG-180 agora está com os dois "Pronto quando" atendidos**: (1) todo e-mail
ao fornecedor contém a instrução (fase 1, 28/09); (2) a resposta chega ao
histórico da RFQ (fase 2, hoje). **Pendência real remanescente:** este teste
usou uma simulação HTTP direta do payload que o Desk manda no disparo por
e-mail de entrada (baseada no formato confirmado no teste de Reply-To do
28/09). **Ainda não foi testado com uma resposta de e-mail de verdade
ponta-a-ponta** (enviar e-mail de negociação real → fornecedor responde →
confirmar captura automática) — recomendado antes de considerar 100% em
produção, mesmo que a lógica interna já esteja validada.

---


### 2026-09-29 — INCIDENTE-000003: migração para tabela nova (008731 UI) + tabela 000026, RESOLVIDO

**Contexto:** a Table 000003 (Nexo_RFQ_Compras) ficou com acesso direto bloqueado
desde a edição de schema da IAG-42 (ver `INCIDENTE-000003.md`). Confirmado hoje
que o bloqueio também afeta a via "de produção" (webhook interno com token de
Cron) — `Listar` no 8195 retornava `rfqs: []` mesmo com os 12 registros intactos.

**Solução aplicada:**
1. Criada tabela nova `Nexo_RFQ_Compras_v2` (Chave `000026`, ID `26`), schema
   idêntico (28 colunas, Campo26-53) ao original pré-incidente.
2. Extraídos os 12 registros da Table 3 via rota singular `POST /TablesMaestro3
   {Chave:N}` (não estava bloqueada, só a rota `/lista`) — scan de chaves 1-900,
   achou 12/12. Gravados na tabela 26 com todos os 28 campos preservados.
3. Atualizados os 7 blocos que liam/gravavam a Table 3 (`_rows(H,3,...)`/
   `_put(H,3,...)` → `26`): Maestro 8195 (`PARSE_Listar`, `PARSE_Dossie`,
   `PARSE_GerarRFQ`) e Maestro 8495 (`PARSE_FUP`, `PARSE_Mapa`,
   `PARSE_AprovarCotacao`, `PARSE_EmpacotarOC`). Maestro 8451 não usa a Table 3.
4. Maestro UI dedicado criado (`008731`, "Nexo_RFQ_Agent_UI") como cópia de
   segurança do HTML/JS do dashboard (usado durante a depuração, ver nota abaixo).

**Descoberta importante (bug de gravação, não limitação real de tamanho):**
O erro 413/500 persistente ao gravar o Fluxo do 8195/8495 (que parecia ser
"payload grande demais") era na verdade causado por **gravar o campo `Fluxo`
como JSON string direto** em vez do formato correto: `base64(urlencode(json))`,
que é o padrão usado ao **criar** Maestros novos (`Menu=FluxoMConstrutor`
sempre espera o Fluxo em base64, mesmo em updates). Gravar como string direta
causa ora erro 413/500, ora corrupção silenciosa (Fluxo gravado como vazio,
versão incrementa mas conteúdo se perde). **Corrigido usando sempre**:
```python
fb64 = base64.b64encode(urllib.parse.quote(json.dumps(fluxo, ensure_ascii=False)).encode()).decode()
dados = json.dumps({"TMaestro": {"Chave": chave, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}})
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
```
Com esse formato, o payload completo do 8195 (164KB, incluindo o HTML de 61KB
do dashboard) gravou na 1ª tentativa — **não era mesmo um teto de tamanho**,
era o formato errado causando rejeição/corrupção. Isso invalida parcialmente a
técnica de "raw_put com Fluxo como string direta" usada em sessões anteriores
(`_deploy_iag39_safe.py`, etc.) — **revisar/testar esses scripts também**, já
que podem ter tido o mesmo problema mascarado por retries que "pareciam"
funcionar.

**Maestro UI (008731) — decisão pendente:** foi criado como tentativa de
workaround antes de descobrir o bug real do base64. Ficou órfão, mas inofensivo
(não é referenciado por nenhum fluxo em produção agora, já que o 8195 voltou a
servir o HTML original diretamente). Pode ser apagado com segurança quando o
usuário confirmar — deixei intacto por ora como backup extra do HTML da UI.

**Teste E2E completo (pós-migração), 12/12 passos OK:**
RC criada → aprovada (8162) → RFQ gerada na tabela 26 (8195/GerarRFQ) →
fornecedor convidado + e-mail real disparado (8451) → proposta enviada via
Portal (8474) → Mapa Comparativo com IA (8495) → cotação aprovada (8495,
`AprovarCotacao`) → OC gerada (8495, `EmpacotarOC`). Dados de teste limpos
depois (RC, RFQ, fornecedor, proposta, OC, timeline, snapshot removidos).
Tabela 26 confirmada com exatamente 12 registros (os originais) após a limpeza.

**Backups desta sessão:** `packaging/backups/IAG-42-TABLE3-*` (schema original),
`IAG-42-MIGRACAO-*` (registros extraídos), `IAG-42-APONTAR26-8195-*`,
`IAG-42-FINAL-8195-*`, `IAG-42-FINAL-8495-*` (fluxos pré-alteração dos dois
Maestros). A Table 000003 antiga foi mantida intacta (não excluída) para
rollback, apenas de-referenciada dos 7 blocos.

**Pendente para o usuário:** abrir chamado com o suporte Desk Manager sobre o
bloqueio de acesso direto/painel da Table 000003 (texto sugerido já está em
`INCIDENTE-000003.md`), já que ela continua existindo com os 12 registros
originais mas inacessível — não é mais usada pelo fluxo, mas idealmente
deveria ser restaurada ou formalmente descontinuada pelo suporte da plataforma.

---


# memory.md — Log de trabalho (deskskills / maestro-desk-manager)

> Arquivo de memória contínua. Registro aqui o estado do projeto e cada ação que eu
> for realizando, em ordem cronológica. Atualizado a cada passo.

---

## Estado reconstruído (2026-09-25, ao retomar)

### Objetivo geral do projeto
Validar/implementar o fluxo de **Compra Automática (Auto-RFQ)** dentro do Nexo
(plataforma Desk Manager / comprAI), reaproveitando os Maestros existentes sem
alterar os que já rodam em produção. Detalhes em
`knowledge/plano-compra-automatica.md`.

### Maestros relevantes (chave | nome | tamanho b64 | deployável <150k)
- 8162 | Alçada de Requisições Agent | 188632 | NAO
- 8238 | NEXO_Master | 188632 | NAO
- 8657 | Nexo - RC - Validacao de Requisicoes (IA) | 30640 | SIM
- 8195 | RFQ Agent | 161408 | NAO
- 8495 | RFQ - Operacoes de Cotacao | 192940 | NAO
- 8474 | RFQ - Portal do Fornecedor | 99888 | SIM
- 8451 | RFQ - Sourcing de Fornecedores (IA) | 64968 | SIM
- 8276 | Configurações RC | 186648 | NAO
- 8197 | Spend Analysis Agent | 100240 | SIM
- 8653 | Nexo - RC - Catalogo de Materiais e Servicos | 32380 | SIM
- 8704 | Nexo - Spend - Torre de Controle Geral | 12636 | SIM
- 8557 | RFQ - Negociacao Automatica (IA) | 208 | SIM
- 8684 | Nexo - MasterData - Conector ERP | 43812 | SIM

### Tarefa mais recente antes de parar: "IAG-39"
- Script pronto: `packaging/_deploy_iag39.py` — faz deploy de uma edição do template
  de formulário (`packaging/_form_template.html`) no Maestro **8238 (NEXO_Master)**,
  atualizando a constante `CST_FORM_TEMPLATE_LZSS`.
- Passos do script: reler fluxo vivo do 8238 → backup pré-deploy → comprimir novo
  HTML + validar round-trip LZSS → substituir constante → reenviar via
  `FluxoMConstrutor`.
- Backup pré-deploy JÁ existe: `packaging/backups/IAG-39-PRE-20260925T085006/maestro-8238.json` (08:50).
- **O deploy NÃO foi executado**: não existe `packaging/_deploy_iag39.txt` (arquivo
  de resultado que o script grava no fim).
- Após o backup, o trabalho migrou para sondagens de tamanho (11:50–12:01):
  `_deploy_sizes.txt`, `_deployaveis.py/.txt`, `_deployaveis2.txt`, `_one_size.py`.
  Provável motivo: o 8238 dá **b64=188632**, acima do limite de ~150k usado como
  corte de "deployável".

### Ponto de decisão pendente (aguardando o usuário)
Antes de publicar qualquer coisa em produção (ação de alto risco / irreversível ao
vivo), confirmar o rumo:
1. Executar deploy do IAG-39 no 8238 (rodar `_deploy_iag39.py`).
2. Continuar investigação do limite de tamanho (por que 8238 passou de 150k).
3. Outra tarefa.

### Armadilhas conhecidas (de knowledge/fluxo-completo-rfq-testado.md)
- Bloco Python terminal via webhook precisa de `#python,resultado!` (senão vaza token).
- Nunca usar constante `CST_*` para URL de Table — montar direto a URL em Python.
- Bloco SMTP não aceita `cc` — usar duas chamadas separadas.
- Nunca misturar `Menu=Maestro` com edição de Fluxo no mesmo script — reescrever o
  Fluxo via `Menu=FluxoMConstrutor` depois, conferindo contagem de `+`.
- Testar com poucas cotações antes de rodar com fornecedores reais.

---

## Log de ações

### 2026-09-28 — IAG-180 fase 2: Reply-To VALIDADO ao vivo (captura confirmada)

Teste controlado do Reply-To feito e comprovado com log ao vivo.
- Script `_iag180_teste_replyto.py --send`: enviou e-mail de teste (SMTP Gmail do
  Desk, Table 000004) para ronaldo.bueno@iagentics.com.br com header
  `Reply-To: iagentics.8495.EHY65WzBa5iMJRY@desk.ms` (TokenEmail de captura do 8495).
- Ronaldo respondeu. Log de execução do 8495 (via `/Logs/lista`, ação "FM" =
  disparo por e-mail) em 28/09 13:37:05 contém a resposta:
  `from=ronaldo.bueno@iagentics.com.br`, `to=iagentics.8495...@desk.ms`,
  `subject="Re: [TESTE IAG-180]..."`, `body="teste para a tarefa..."`.
  Log baixado em `_log_req_1337.txt` (via request.info do Lambda).

RESULTADO:
- ✅ Reply-To funciona ponta a ponta: resposta vai para o TokenEmail (não para o from).
- ✅ Desk captura a resposta e dispara o 8495 com o e-mail estruturado (from/to/subject/body).
- ❌ O 8495 NÃO grava a resposta na Timeline (RFQ_FUP 000010) — confirmado: nenhum
  registro novo lá (último é 23/09). O fluxo não tem ramo para "e-mail de entrada".

FALTA (implementação da fase 2, é mudança de FLUXO no 8495, zona de 413):
- Adicionar `reply-to` = TokenEmail nos blocos SMTP de convite (8451) e negociação (8495).
- Criar ramo no 8495 que, ao receber e-mail de entrada, vincule à RFQ e grave
  `tipo=resposta` na Timeline. Decisão de design pendente: vincular por e-mail do
  fornecedor (RFQ_Fornecedores 000006 Campo32) — ambíguo se em várias RFQs — ou por
  identificador da RFQ no assunto (mais robusto; exige incluir a chave no subject do envio).

### 2026-09-28 — IAG-180 fase 1 (texto de instrução ao fornecedor) CONCLUÍDA

**Tarefa IAG-180** (`nexo-desk-proxima-fase/references/tarefas.md`): instruir o
fornecedor a responder direto ao comprador nos e-mails da RFQ.

**Fase 1 (texto) — feita e verificada ao vivo.** Inserido o `<p>` estilizado
"Para falar com o comprador, basta responder a este e-mail." em:
- **8451** `PARSE_Provisionar_Fornecedor` (convite) — após o link do portal.
- **8495** `PARSE_EnviarNegociacao` (negociação) — após `extras`.
Deploy via PUT com retry (8495 deu 413 nas 2 primeiras, 200 na 3ª). Verificação
independente (`_iag180_verify.py`): `instrucao_presente=True`, 1 ocorrência em cada.
Scripts: `_iag180_fase1.py` (dry-run padrão, `--apply` grava). Backups:
`backups/IAG-180-F1-8451-*` e `backups/IAG-180-F1-8495-*`.

**Arquitetura de e-mail e captura (investigada):**
- Convite (8451): `HTTP_Enviar_Convite_RFQ` (SMTP ao fornecedor) +
  `HTTP_Enviar_Copia_Rastreio` (cópia p/ `iagentics.8451.wIWfqZPaOg0msZv@desk.ms`,
  o TokenEmail de captura do Maestro). Corpo montado em `PARSE_Provisionar_Fornecedor`.
- Negociação (8495): `HTTP_Email_Negociacao` (SMTP). Corpo em `PARSE_EnviarNegociacao`.
  Envio é logado em RFQ_FUP (Table 000010) por `PARSE_Log_Negociacao` — mas isso é
  o e-mail ENVIADO (saída), não a resposta do fornecedor.
- Nenhum bloco SMTP tem `reply-to` hoje. Resposta "oficial" do fornecedor entra pelo
  Portal (8474), não por e-mail. **Não há captura automática de resposta por e-mail
  vinculada à RFQ.**

**FASE 2 pendente (Reply-To):** apontar `reply-to` para o TokenEmail e capturar a
resposta gravando no RFQ_FUP/Timeline. Exige TESTE CONTROLADO antes de produção
(SMTP Advanced do Desk aceita reply-to? a resposta recebida consegue ser vinculada
à RFQ certa?). A fazer com o usuário.

### 2026-09-28 — deploy do IAG-39 CONCLUÍDO + diagnóstico do 413

**IAG-39 no ar no 8238 (NEXO).** Constante `CST_FORM_TEMPLATE_LZSS` atualizada para
o template novo (b64=22112, HTML=39203, 9 placeholders). Confirmado ao vivo:
`gravado == novo? True`, `HTML(gravado) == HTML(novo)? True`. Backups pré-deploy em
`backups/IAG-39-DEPLOY-*`. Script usado: `_deploy_iag39_safe.py` (com travas +
retry). Verificação independente: `_diag_pos_deploy.py`.

**Diagnóstico corrigido do HTTP 413** (a conclusão anterior de "corte fixo ~150k"
estava errada):
- O 413 é **intermitente**, vindo da camada **Apache** (`Server: Apache`, página
  "413 Request Entity Too Large / The requested resource does not allow request data"
  = diretiva `LimitRequestBody`). Evidência: mesmo Maestro dá 200 e 413 em tentativas
  seguidas (ver `_diag_413.txt`, `_api_413_rodada2.txt`).
- Não é corte fixo por tamanho: 8162 (190k) passou 3/3, enquanto 8276 (187k, menor)
  e 8195 (161k) falharam. Payloads < ~100k sempre passam; ~160–195k oscilam; 254k
  (8238) quase sempre 413. Causa provável: **múltiplos nós Apache atrás de LB com
  `LimitRequestBody` inconsistente**. Correção definitiva = infra da plataforma
  (padronizar `LimitRequestBody` em todos os nós). Contorno = retry até 200.
- **Causa raiz da gravação que não persistia: método HTTP.** Gravar o Fluxo exige
  **PUT** (`Menu=FluxoMConstrutor`). Com **POST** o servidor responde 200 mas NÃO
  persiste (resposta vem com `"Fluxo":""`, cara de leitura). Adicionado `raw_put`
  em `_dm_conn.py`. Com PUT, resposta vem `RESP 8238` e persiste. Isso explica por
  que os scans idempotentes antigos (POST) davam "200" sem nunca gravar.

**Scripts novos desta sessão:** `_api_write_test.py`, `_api_413_validacao.py`,
`_diag_413.py`, `_api_413_rodada2.py`, `_deploy_iag39_safe.py`, `_diag_pos_deploy.py`.

### 2026-09-25 — retomada da sessão
- Explorei o diretório e reconstruí o estado acima (nenhuma tarefa em memória prévia
  nesta conversa; reconstruído a partir dos arquivos em disco).
- Li: `knowledge/plano-compra-automatica.md`, `packaging/_deploy_iag39.py`,
  `packaging/_deploy_sizes.txt`, `packaging/_deployaveis2.txt`, `packaging/_one_size.py`.
- Criei este `memory.md` a pedido do usuário para registrar o trabalho continuamente.
- **Aguardando decisão do usuário** sobre qual próximo passo tomar (deploy vs.
  investigação vs. outra tarefa).

## R31 (19/10/2026) - RFQ Agent: resumo RC/RFQ no cabecalho do dossie
Abas RC e RFQ removidas; resumo vai para #d_resumo (acima do stepper); navegacao comeca em Fornecedores (ETAPAS_ORDEM forn,mapa,prop,oc). Justificativa/observacoes num <details>. Callout 'Fluxo:' removido. Scripts: _revisao/r31_patch.py (fn pura), r31_teste_ui.py (local, dados reais, so acoes de leitura), r31_deploy.py <amb> [--apply]. PUBLICADO no hmg 8531 (backup R31-RESUMO-iagenticshmg-8531-20261019T151143). iagentics 8195: dry-run OK, AGUARDANDO OK do Ronaldo.


## R32 (20/10/2026) - RFQ Agent: Propostas antes de Mapa + R31 publicado no iagentics
Pedido do Ronaldo (print do iagentics, que ainda tinha as abas RC/RFQ): resumo RC/RFQ no cabecalho (R31) e inverter Mapa x Propostas. Abas agora: Fornecedores | Propostas | Mapa | Selecao; ETAPAS_ORDEM ['forn','prop','mapa','oc']. Scripts: _revisao/r32_patch.py (aplica R31 se faltar + troca), r32_deploy.py <amb> [--apply]; r31_teste_ui.py aceita modo r32. Teste local com dados reais (1366/390): 0 erros JS, Proximo = prop->mapa->oc, 0 acoes de escrita. PUBLICADO hmg 8531 (backup R32-PROP-MAPA-iagenticshmg-8531-20261020T141455) e iagentics 8195 (backup R32-PROP-MAPA-iagentics-8195-20261020T141511), conferidos pos-PUT (so PARSE_Page_Html mudou). Regress --only RFQ- 6/6.


## R33 (20/10/2026) - RFQ Agent: aba Fornecedores com "caixa de convites" - PUBLICADO hmg 8531 e iagentics 8195
Caixa de convites no topo (sticky ao rolar o dossie): itens de varias buscas, remover (x), esvaziar, e-mail inline p/ quem nao tem, template + "Convidar N fornecedores" (falhas ficam na caixa com a msg). Busca segmentada Cadastro | Busca com IA | Novo fornecedor (manual agora ADICIONA a caixa, mesma validacao de descricao). Resultados com + Adicionar / Na caixa / Ja convidado e "Adicionar todos"; persistem apos convite/atualizar (estado FV por RFQ). "Ja convidados" em secao propria (lembrete inalterado). Mesmas chamadas de API. Arquivos: _revisao/r33_forn.js, r33_patch.py (aplica R31/R32 se faltar), r33_deploy.py <amb> [--apply], r33_teste_ui.py (leitura real, convite bloqueado). Teste 1366/390: 0 erros JS, caixa mantem itens entre buscas, sticky ok, convite bloqueado -> itens ficam com erro. Backups R33-FORN-CAIXA-*-20261020T1432*. Regress FORN- 3/3, RFQ- 6/6.
