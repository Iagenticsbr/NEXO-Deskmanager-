# MEMORY — NexoSpend NF (app de notas fiscais no Desk Manager)

Última atualização: 16/10/2026 04:20. Ambiente: **iagentics** (`https://iagentics.desk.ms`).

## Onde parei (19/10, tarde) — NÃO PUBLICADO AINDA

Pedido do Ronaldo: leitura de NF pedia validação de tudo; quer análise mais fina, camadas de validação entre IAs, insights detalhados, testes com base fictícia.

- **Leitura de PDF em camadas** (`recebimento.py`, roda num Maestro NOVO "NexoSpend NF - Leitura de PDF em camadas", chave `leitura`, criado pelo `deploy.py --apply`; o Recebimento chama assinado): regras (chave com DV, CNPJ/CPF com DV, rótulos, OCR O→0) + leitor IA A + leitor IA B em paralelo + consenso por campo (valor tem que estar escrito no texto) + árbitro IA só nos campos em dúvida + checagens cruzadas (itens x total com rateio de frete/desconto/IPI, chave x CNPJ/número/mês). Conferência pede **só os campos críticos em dúvida** (ação `conferir` com `campos`). Detalhe salvo em `dados_json.leitura_pdf`.
- **Classificação com 2 agentes** (`combinar_agentes`): concordância sobe a certeza; divergência vai para revisão com as duas opções.
- **Motor**: cada recomendação ganhou evidências, riscos, próximos passos e % de valor confirmado (`fatores_json`).
- **Relatório de insights** (ação `insights` no Maestro de Decisões 8973 por limite de tamanho): cálculo → redator IA → revisor IA → checagem de números (número inexistente derruba o texto). Tela "Relatório de insights" + "Baixar relatório" (HTML).
- Tamanho: deploy agora barra PUT > 148.000 bytes; NX vai comprimido (zlib). decisões 144 KB, recebimento 141 KB (perto do limite).
- **Sandbox offline**: `tools/sandbox.py` (Tables em memória, OCR/IA/PTAX/BrasilAPI simulados ou IA real). `tools/teste_ficticio.py [--ia-real]` e `tools/teste_ui_ficticio.py`. Saídas em `relatorio_teste/`. Resultado 19/10: mock 0 falhas; IA real 0 falhas; UI 0 erro JS.
- Atenção: tags `[papel:...]` dos prompts não podem conter palavra do ACENTOS do deploy (ex.: "arbitro" virava "árbitro").

## Estado de 16/10, madrugada

Pedido do Ronaldo: app no Space como o Nexo Compras, mesma cara, tela inicial MIA, certificado A1 + SEFAZ pela Configuração, só dados reais, sem tocar no Nexo Compras.

- **Aba "Nexo Spend NF" no Space** (embed 000017, ordem 2, Modal 9, Maestro 8950). O menu do Painel (000016) continua. Embed 000004 do Nexo Compras conferido: inalterado.
- **Visual do Nexo Compras:** Hanken Grotesk, topbar + sidebar com ícones, azul #0237FF, gradiente da MIA. Tela inicial = **MIA** (ação `mia` no 8953, só leitura: IA do Desk com checagem de números + fallback por regras; tabelas/gráficos calculados das notas).
- **Maestro 9007 "NexoSpend NF - Certificado e SEFAZ"**: upload do A1 (.pfx/.p12) validado, cifrado AES-GCM na config `certificado_cofre`; NF-e via NFeDistribuicaoDFe (AN, mTLS), ciência 210210 opcional (assinatura XMLDSig própria, testada localmente), NFS-e via ADN (`/contribuintes/DFe/{NSU}`, cai para `/contribuinte/`). XML vai ao Recebimento pela ação `interno_xml` (assinada). Motor ganhou ação `interno`. Cron **000007 CRON_nexospend_sefaz** de hora em hora. Tela: Configurações › Certificado e SEFAZ.
- **Dados de demonstração apagados** (188 registros; backup em `backups/LIMPEZA-20261016T035533`). CNPJ demo removido de Empresas. Base vazia aguardando notas reais. Upload não oferece mais "marcar como demonstração".
- Testes: `teste_real.py` 33 OK / 0 falha; `teste_cert_local.py` 10/10; `teste_ui.py` 20 telas, 0 erro JS, sem rolagem horizontal no celular.
- **NÃO testado ao vivo:** busca SEFAZ/ADN com certificado real (falta o A1) e MIA com IA sobre dados reais (base vazia). `teste_e2e.py` e `carga_demo.py` antigos dependem da demo: não rodar.
- **`.env` do maestro-desk-manager foi sobrescrito em 16/10 03:13** (8 bytes, "agr com"), antes desta sessão. Credenciais recuperadas do zip de backup de 09/09 em `..\maestro-desk-manager\.env.recuperado`; `dm.py` usa esse arquivo se o `.env` não tiver as chaves. Ronaldo precisa restaurar o `.env` original.
- `estado.json` não guarda mais as URLs com token (deploy deixou de gravar).

## Estado anterior (15/10)

O app está **no ar, testado e com dados de demonstração carregados**. Ele cobre as três etapas da skill: recebe a nota, classifica cada gasto e gera recomendações de sourcing.

- Para abrir: Painel → menu do operador → **NexoSpend NF**.
- O Nexo Compras **não foi alterado**. Conferi antes e depois: só entraram objetos novos.
- Último resultado dos testes:
  - `carga_demo.py`: 74/74 casos certos.
  - `teste_e2e.py`: 30/30.
  - `teste_ui.py`: 20 telas, 0 erros de JavaScript.
  - `verif_ao_vivo.py`: todas as negativas de acesso OK.

## Próximos passos (pendentes)

1. **Integração com o Nexo Compras:** quando uma recomendação for aceita, abrir a RC/RFQ ou o contrato automaticamente. Hoje a decisão fica registrada e o escopo sai em CSV. Ficou fora porque você pediu para não mexer no Nexo nesta fase.
2. **Busca automática SEFAZ / NFS-e nacional:** depende do certificado digital da empresa e de registrar a ciência da operação.
3. **Entrada por e-mail:** está implementada (mailhook do Maestro 8951), mas **não foi testada** com uma caixa real. O payload que a plataforma envia ainda não foi confirmado.
4. **Avisos por e-mail:** hoje aparecem só no sino do app. Precisa de um SMTP próprio do app.
5. **Cadastrar os usuários reais e seus perfis:** Configurações → Usuários. Hoje só o operador 4 (Ronaldo) está cadastrado, como admin + gestor + analista.
6. **Apagar os dados de demonstração** antes do piloto: Configurações → Dados → "Apagar dados de demonstração".
7. **Decisões pendentes da skill** (ficaram com valores padrão, todos editáveis em Configurações):
   - Moeda de exibição: R$.
   - Entrega futura: conta na entrega.
   - País do KPI: país do fornecedor.
   - Limite de compra pequena: R$ 2.500.
   - Valor mínimo de oportunidade: R$ 5.000.
   - Certeza mínima para não ir à revisão: 80%.
   - Faixas de economia por tipo: definidas em Configurações → Recomendações.
8. **Cadastrar os CNPJs compradores reais** em Configurações → Empresas. Hoje está só o CNPJ de demonstração 73.100.001/0001-81.

## Objetos no Desk (todos com o padrão "NexoSpend NF - …")

| Tipo | Chave | Nome | Função |
|---|---|---|---|
| Maestro | 8950 | NexoSpend NF - Interface do App | Serve a página (embed) e emite o ticket HMAC de 12 h para o operador |
| Maestro | 8951 | NexoSpend NF - Recebimento de Notas | Lê XML NF-e/NFS-e, eventos, PDF (OCR+IA), CSV/JSON e ERP; faz as conferências, decide o que é gasto, cadastra fornecedor, converte PTAX e classifica |
| Maestro | 8952 | NexoSpend NF - Motor de Recomendacoes | Cadência, 6 tipos de oportunidade, score, manchete, economia e texto via IA validado |
| Maestro | 8953 | NexoSpend NF - API do App | Leituras: painel, drill, notas, nota, fornecedores, revisão, recomendações e exportação |
| Maestro | 8973 | NexoSpend NF - Decisoes e Configuracoes | Correções, decisões, fornecedor, configurações, usuários, categorias e limpeza da demo |
| Maestro | 8972 | NexoSpend NF - Leitura de PDF (OCR) | OCR; só aceita pedido assinado |
| Maestro | 9007 | NexoSpend NF - Certificado e SEFAZ | Certificado A1 cifrado, busca NF-e (SEFAZ) e NFS-e (ADN), ciência opcional |
| Maestro | 9021 | NexoSpend NF - Aba do Space | Mesma pagina do 8950, mas o ultimo bloco e HTML puro (a plataforma devolve {"BASE64":...}, formato que o Space renderiza; o envelope {type, base64} do Painel aparecia como texto no Space) |
| Embed | 000017 | Nexo Spend NF | Aba do Space (Maestro 9021) |
| Cron | 000007 | CRON_nexospend_sefaz | Busca SEFAZ/ADN de hora em hora (chave interna `cron-sefaz`) |
| Embed | 000016 | NexoSpend NF | Menu do operador no Painel (Maestro 8950) |
| Cron | 000005 | CRON_nexospend_auth | Token próprio do app (cópia do auth do Nexo) |
| Cron | 000006 | CRON_nexospend_motor | Recalcula as recomendações todo dia às 06:00 e gera os avisos diários |

Os crons não seguem o padrão de nome "NexoSpend NF - …" porque a plataforma só reconhece o nome do cron sem espaços.

**Tables:**

| Nº | Título |
|---|---|
| 44 | NexoSpend NF - Configuracoes |
| 45 | NexoSpend NF - Notas |
| 46 | NexoSpend NF - Fornecedores |
| 47 | NexoSpend NF - Categorias (40 subcategorias) |
| 48 | NexoSpend NF - Regras de Classificacao |
| 49 | NexoSpend NF - Recomendacoes |
| 50 | NexoSpend NF - Usuarios e Perfis |
| 51 | NexoSpend NF - Auditoria |
| 52 | NexoSpend NF - Cambio PTAX |
| 53 | NexoSpend NF - Avisos |
| 54 | NexoSpend NF - Arquivos das Notas |

O mapa coluna → `CampoNN` de cada Table está em `estado.json` e em `tables/estrutura/`.

## Pastas do projeto

- `maestros/`: fonte Python.
  - `comum.py`: biblioteca copiada em todos os Maestros.
  - `recebimento.py`, `motor.py`, `api.py` (o mesmo arquivo gera o 8953 e o 8973), `interface.py`.
  - `publicado/`: exportação do que está no ar, com o código do bloco ocultado.
- `embeds/pagina.html`: a página inteira (telas T1 a T7), mais `embed_000016.json`.
- `tables/`:
  - `definicoes.json`: colunas de cada Table.
  - `categorias_v1.json`: árvore de categorias.
  - `estrutura/`: o que está publicado.
- `crons/`: os 2 crons exportados, com os segredos mascarados.
- `exemplos/`: 74 casos de teste (XML, JSON) mais `gabarito.json`.
- `shots/`: prints do teste de interface.
- `estado.json`: chaves de todos os objetos (sem segredos).
- `.segredos.json`: segredo HMAC do app. **Só local, não compartilhar.**
- As chaves da API do Desk ficam em `..\maestro-desk-manager\.env`.

## Comandos (rodar no PowerShell, na pasta do projeto)

```powershell
$env:PYTHONIOENCODING="utf-8"
python tools\deploy.py                     # monta e confere (dry-run)
python tools\deploy.py --apply             # publica todos
python tools\deploy.py api,decisoes --apply  # publica só alguns (ocr, recebimento, motor, api, decisoes, interface)
python tools\carga_demo.py                 # envia os exemplos ao vivo
python tools\ver_recs.py                   # recalcula e lista recomendações, manchete e KPIs
python tools\teste_e2e.py                  # 30 checagens de ponta a ponta
python tools\teste_ui.py                   # abre como o Painel, percorre as telas, tira prints
python tools\verif_ao_vivo.py              # negativas de acesso, cron e PDF
python tools\exportar_publicado.py         # atualiza as pastas com o que está no ar
python tools\checar_js.py                  # node --check na página
python tools\inventario.py                 # inventário do ambiente (só leitura)
```

Outras ferramentas:
- `tools/local.py`: roda localmente o mesmo código que vai para o Maestro, com o token real.
- `tools/criar_tables.py`, `criar_maestros.py`, `criar_cron_auth.py`, `criar_embed_cron.py`: são idempotentes, só criam o que falta.
- `tools/seed_categorias.py`, `acentuar_categorias.py`: carga e ajuste da árvore de categorias.

## Como funciona (resumo técnico)

- **Acesso:** o Painel faz um POST com `operador_cod`. O Maestro 8950 devolve `{type:"text/html", base64}` com o ticket `op|perfil|expira|hmac`. Todo Maestro valida esse ticket.
- **Perfis do app:** gestor, analista, comprador (vê só as categorias dele), fiscal e admin. O perfil 4 do Desk vira admin automaticamente.
- **JSON nas Tables:** é gravado comprimido (`z:` + zlib + base64url), porque a Table remove o que parece tag `<...>`.
- **Página:** vai comprimida dentro do Maestro 8950 (92 KB viram 34 KB). O texto da tela é acentuado automaticamente no build.
- **Recomendações:** o número é sempre calculado pelo código. A IA só reescreve o texto; se o texto trouxer um número que não existe nos dados, volta o texto-modelo.

## Aprendizados da plataforma (não repetir erros)

- Criar Table com **Anexo = S** retorna "limite contratado". Criar Table já com muitas colunas também é bloqueado: crie com 1 coluna e depois edite para adicionar as outras.
- Uma coluna text aguenta pelo menos 70 KB. Um request acima de ~150 KB retorna 413.
- O PUT do fluxo fica ~2,3 vezes o tamanho do Python. Por isso o deploy poda as funções não usadas e minifica.
- No Python do Maestro, `exec(` e `statistics` são proibidos. Threads funcionam. BrasilAPI, PTAX do BCB e IA do Desk respondem.
- OCR: usar um bloco HTTP com `{"method":"ocr","type":"pdf|image","base64":...}`. O `RESPONSE_BODY` vem com `\n` cru, então é preciso `json.loads(..., strict=False)`.
- O fluxo precisa ter `"cron":["CRON_nexospend_auth"]`; sem isso o token não chega ao Maestro.
- O `Filtro` do `/lista` filtra no servidor. Um PUT parcial numa linha preserva as outras colunas.
- Para o Maestro devolver `text/html` (e o Space renderizar), o último bloco precisa ser texto no formato do Nexo: `<!DOCTYPE htm>` + quebras de linha (`\n<html lang=...>\n<head>\n...`). Com o HTML numa linha só, a plataforma embrulha em `{"BASE64": ...}` (JSON) e o Space mostra o texto cru.
- O shell aqui é PowerShell: rode Python a partir de arquivo e evite `python -c` com aspas.

## Itens de atenção

- Os fornecedores novos são completados com a BrasilAPI, o que envia o CNPJ a um serviço externo. As notas de demonstração não fazem essa consulta.
- Na tabela de cotas da plataforma, a linha de Maestros mostra 11.389 de 9.000 contratado (está acima). A de Tables mostra 1.258 de 20.000.
- O Maestro "Calculadora Maestro e IA" e sua Table/Embed **não são deste projeto**; outra pessoa criou durante a sessão.
