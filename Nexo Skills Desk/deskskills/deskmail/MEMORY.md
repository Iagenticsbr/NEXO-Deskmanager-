# MEMORY — DeskMail (envio de e-mail em massa no Desk Manager)

Última atualização: 24/10/2026. Ambiente: **iagentics** (`https://iagentics.desk.ms`).
Ferramenta **separada do Nexo**: SMTP próprio do cliente, templates, campanhas em massa e monitor de
retorno (abertura, clique, resposta, bounce, descadastro). Nada aqui toca no Nexo Compras nem no NexoSpend.

## O que é / como o usuário usa
Painel → menu do operador → **DeskMail**. Telas: Painel (totais de todas as campanhas), Campanhas
(criar, editar, iniciar/agendar, pausar, retomar, monitor por destinatário), Templates, Lista de
supressão e Configurações (SMTP e IMAP). Fluxo típico: 1) Configurações → salva e testa o SMTP;
2) cria um Template (ou escreve o HTML direto na campanha); 3) Campanha → cola os destinatários
(`Nome <email>` um por linha, ou separados por vírgula/;), marca rastreio de abertura/clique e rodapé
de descadastro, salva e inicia; 4) acompanha no Monitor. Campos de mesclagem: **%nome%**, **%email%**,
**%descadastro%** (link de descadastro). Links `http` são reescritos para rastrear cliques.

## Status
**NO AR e testado ao vivo** (24/10). Publicado: 3 Maestros, 5 Tables, embed no menu do Painel, 2 crons.
- `tools/teste_sandbox.py`: 20/20 (offline, SMTP/IMAP falsos).
- `tools/teste_ui.py`: 9 telas (1366 e 390), 0 erro JS, sem rolagem horizontal no celular.
- `tools/verif_ao_vivo.py`: 14/14 ao vivo — página+ticket, API autenticada com CRUD real, **rastreio
  público gravando abertura/clique/descadastro reais** nas Tables, supressão e monitor conferindo.
- **NÃO testado:** envio real de e-mail (não há conta SMTP autorizada ainda) e varredura IMAP com caixa
  real (testada só com servidor IMAP simulado por socket). Assim que houver um SMTP autorizado, dá para
  enviar uma campanha de 1 destinatário e validar abertura/clique de ponta a ponta.

## Objetos no Desk (padrão "DeskMail - …")
| Tipo | Chave | Nome | Função |
|---|---|---|---|
| Maestro | 9145 | DeskMail - Interface do App | Serve a página (embed) e emite o ticket HMAC de 12 h |
| Maestro | 9146 | DeskMail - API do App | Config SMTP/IMAP, templates, campanhas, envio em massa, monitor, cron (envio+IMAP) |
| Maestro | 9147 | DeskMail - Rastreio | Endpoint **público**: abertura (pixel), clique (redirect) e descadastro |
| Embed | 000019 | DeskMail | Menu do operador no Painel (Maestro 9145) |
| Cron | 000009 | CRON_deskmail_auth | Token próprio do app (cópia do auth existente, de minuto em minuto) |
| Cron | 000010 | CRON_deskmail_envio | Chama a API `acao=cron` de minuto em minuto: envia o próximo lote + varre o IMAP |

**Tables** (mapa coluna→CampoNN em `estado.json`):
| Nº | Título |
|---|---|
| 59 | DeskMail - Configuracoes (smtp, imap, imap_estado) |
| 60 | DeskMail - Templates |
| 61 | DeskMail - Campanhas |
| 62 | DeskMail - Envios (1 linha por destinatário, com os eventos) |
| 63 | DeskMail - Lista de Supressao |

### Réplica no HMG (`iagenticshmg.desk.ms`) — publicada e verificada 26/10
Mesmo código, objetos próprios (chaves em `estado.hmg.json`, segredo em `.segredos.hmg.json`):
Maestros interface **8671**, api **8672**, rastreio **8673**; Tables Configuracoes **43**, Templates **44**,
Campanhas **45**, Envios **46**, Supressao **47**; Embed **000008** (menu DeskMail); crons
**000004** `CRON_deskmail_auth` (copiado de `CRON_comprai_auth` 000002 — no HMG o 000003 é o FUP_RFQ)
e **000005** `CRON_deskmail_envio`. `verif_ao_vivo.py --amb=hmg`: 14/14. SMTP ainda não configurado.
- **Aba "DeskMail" no Space (só HMG, 26/10):** Maestro **8679** `DeskMail - Aba do Space` (mesmo `interface.py`
  com `__MODO_SPACE__ = S`: devolve `{b64}` e o último bloco `PARSE_Html` é texto `<!DOCTYPE htm>` que
  decodifica e escreve a página — igual à aba do Nexo Spend NF) + Embed **000009** (`NomeAbaOper` DeskMail,
  ordem 3, Modal 9). Abas Nexo (000005, ordem 1) e Cloud POG (000006, ordem 2) conferidas inalteradas.
  Teste: POST só com `operador_cod` → `text/html`, admin reconhecido, tela carrega dados reais do HMG,
  0 erro JS, sem rolagem horizontal em 390. O menu do Painel (000008) continua.
  Comandos: `python tools\deploy.py space --amb=hmg --apply` (cria/publica) e
  `python tools\criar_aba_space.py --amb=hmg --ordem=3`. Na produção a aba **não** existe (o deploy só
  inclui `space` se o ambiente já tiver o Maestro em `estado*.json`).

## Arquitetura (resumo técnico)
- **Acesso:** Painel faz POST com `operador_cod` → Interface devolve `{type:"text/html", base64}` com a
  página e o ticket `op|perfil|expira|hmac`. A API valida o ticket em toda ação. Perfil 4 do Desk = admin.
- **SMTP:** `smtplib` (587 STARTTLS / 465 SSL / sem TLS). Senha guardada **cifrada** (XOR com keystream
  SHA256 do segredo + HMAC de integridade, prefixo `c:`), nunca ecoada de volta ao front.
- **Envio em massa:** a campanha guarda a lista de destinatários; o envio anda em **lotes de 40** por
  execução (limite de ~150 s do Maestro, confirmado na sonda), com `cursor` persistido. O cron
  `CRON_deskmail_envio` empurra os lotes de minuto em minuto; a tela também tem “Enviar próximo lote”.
  Cada destinatário vira 1 linha em Envios com um `uid` único e um `Message-ID` `<dm.UID.rnd@dominio>`.
- **Rastreio (Maestro 9147, público):**
  - Abertura: `<img src="…&e=UID&s=SIG">` (pixel). O content-type de imagem **não** sai binário da
    plataforma, mas o GET registra a abertura mesmo assim (pixel 1px `display:none`, invisível).
  - Clique: links `http` são reescritos para `…&c=UID&s=SIG&l=IDX`; o Maestro grava o clique e devolve
    HTML com `meta refresh` + `location.replace` para o link original (resolvido de `campanhas.links_json`).
  - Descadastro: `%descadastro%` e `List-Unsubscribe` → `…&u=UID&s=SIG`; grava e entra na supressão.
  - `SIG = HMAC(segredo, "uid|"+uid)[:12]` evita que terceiros forjem eventos.
- **Respostas e bounces (IMAP):** `imaplib`/`poplib` são **proibidos** no sandbox, então há um cliente
  **IMAP mínimo sobre socket+ssl** (`class Imap` em `api.py`): LOGIN, SELECT, `UID SEARCH UID n:*`,
  `UID FETCH (BODY.PEEK[HEADER] BODY.PEEK[TEXT]<0.4000>)`. Casa o token `dm.UID.` do In-Reply-To/corpo;
  mailer-daemon/DSN → bounce (+supressão), senão → resposta (com trecho). `imap_estado.ultimo_uid` evita
  reprocessar. Ativar em Configurações → IMAP.
- **Resposta text/html:** só sai de um bloco **jsonata de texto** começando por `<!DOCTYPE htm>` (igual
  à aba do Space do NexoSpend). Por isso o rastreio tem um bloco python (`PARSE_Track`, grava o evento,
  `#python,resultado!`) seguido de um bloco de texto `<!DOCTYPE htm>\n{{PARSE_Track.resto}}`.

## Aprendizados da plataforma (sonda 24/10, Maestro temporário já apagado)
- **GET com query**: parâmetros da URL chegam direto em `BEGIN_init` (e em `MAESTRO_PARAMS`), junto com
  `MAESTRO_HEADERS` (user-agent, x-forwarded-for). Use o **TokenGet** (tem `?get=true`); o Token (POST)
  rejeita GET sem `get`.
- **Módulos**: `smtplib`, `ssl`, `socket`, `email.*`, `hashlib`, `hmac`, `secrets`, `uuid` ok;
  `imaplib`, `poplib`, `quopri` **proibidos**. Sockets 993/587/465 abrem.
- **Tempo**: execução de 150 s roda sem corte (daí o lote de 40 com folga).
- **Resposta `{type:"image/gif",base64}`** sai como **JSON**, não como pixel binário — por isso o rastreio
  de abertura depende do GET, não de renderizar a imagem.
- **`{{`** é substituído pela plataforma em código e respostas → os campos de mesclagem são **`%campo%`**,
  não `{{campo}}`; o HTML dos templates/campanhas trafega comprimido (`z:`) nas Tables.
- **Apagar Maestro**: `DELETE /Maestro` com corpo `Chave=NNNNNN&Menu=Maestro&App=Panel` (retorna `1`).
  O formato com `Dados={TMaestro:{Chave}}` dá "Não foi encontrado registro".
- Cotas (24/10): Maestros consumo 15907/9000 (é execução acumulada, já acima do contratado);
  Tables 2290/20000. O build poda funções mortas e minifica; PUT por Maestro: interface 21 KB, api 69 KB,
  rastreio 19 KB (limite ~148 KB).

## Pastas e comandos (PowerShell, na pasta do projeto)
Todos os scripts aceitam `--amb=hmg` (ou `$env:DM_AMB="hmg"`); sem isso o alvo é o **iagentics** (produção).
Cada ambiente tem o seu `estado[.hmg].json` e o seu `.segredos[.hmg].json` (segredo HMAC separado).
```powershell
$env:PYTHONIOENCODING="utf-8"
python tools\deploy.py                 # monta e confere (dry-run)
python tools\deploy.py --apply         # cria (se faltar) e publica interface, api, rastreio
python tools\deploy.py api --apply     # publica só um
python tools\criar_tables.py --apply   # cria/sincroniza as 5 Tables (idempotente)
python tools\criar_cron_auth.py        # cria CRON_deskmail_auth (idempotente)
python tools\criar_embed_cron.py       # cria/atualiza o embed do menu e o CRON_deskmail_envio
python tools\teste_sandbox.py          # 20 checagens offline (SMTP/IMAP falsos)
python tools\teste_ui.py               # abre a página local, percorre as telas, tira prints (shots/)
python tools\verif_ao_vivo.py          # E2E ao vivo sem enviar e-mail (rastreio real, limpa o que cria)
```
- `maestros/`: `comum.py` (biblioteca copiada em todos), `interface.py`, `api.py` (SMTP + IMAP + ações),
  `rastreio.py`.
- `embeds/pagina.html`: a página inteira (telas e JS).
- `tables/definicoes.json`: colunas de cada Table.
- `tools/dm.py`: conexão com o Desk (lê as chaves de `..\maestro-desk-manager\.env`).
- `tools/sandbox.py`: motor offline (Tables em memória, SMTP/IMAP falsos) usado pelos testes.
- `estado.json`: chaves de todos os objetos (sem segredos). `.segredos.json`: segredo HMAC do app (**local**).
- `tools/sonda.py`: sondas da plataforma (recria um Maestro temporário; apague depois).

## Próximos passos / pendências
1. Cadastrar uma **conta SMTP autorizada** e enviar uma campanha de 1 destinatário para validar abertura/
   clique de ponta a ponta com caixa real.
2. Testar o **IMAP com caixa real** (hoje validado só com servidor simulado por socket).
3. Opcional: anexos, agendamento recorrente, importar destinatários de CSV/Tables do Desk, limite de taxa
   por minuto (throttle) por servidor, e aba no Space (como o NexoSpend) se o Ronaldo quiser.
4. O `.env` do iagentics foi sobrescrito em 16/10; `dm.py` cai para `..\maestro-desk-manager\.env.recuperado`
   se faltar `DESKMANAGER_PREFIXO` (mesmo comportamento do NexoSpend).
