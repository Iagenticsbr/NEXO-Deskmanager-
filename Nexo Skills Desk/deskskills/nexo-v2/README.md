# Nexo v2 — telas HTML/CSS para os Maestros

Reescrita de **todas as telas do Nexo (comprAI, IAgentics)** no brand kit oficial (Drive: "Arquivos logo - IAgentics": paleta `#55AFED #6693F8 #6C66F3 #6020EE #8426EA #7607E8`, escuro `#131723`, claro `#F8F8F8`, fonte Manrope, símbolo de 7 nós). Mesmos contratos `acao`/payload dos Maestros atuais: a troca é só o HTML.

## Rodar o protótipo (jornada completa)

```
python -m http.server 5178 --bind 127.0.0.1        # na raiz deste projeto
python build.py --dev                                # gera dist-dev/ (com mocks)
```
Abra `http://127.0.0.1:5178/src/dev/jornada.html`: percorre **Solicitante → Operador → Fornecedor → gestão** com banco simulado compartilhado (`src/dev/mock-store.js`): a RC criada aparece na Alçada; aprovar gera a RFQ; o convite vira o portal do fornecedor; a proposta vira mapa, aprovação, OC e ERP. `src/dev/emails.html` mostra os 6 e-mails. `src/dev/design-system.html` mostra tokens e componentes.

## Gerar para produção

`python build.py` → `dist/*.html` (um arquivo por Maestro, minificado, sem `{{` literal, só Google Fonts como recurso externo). `dist/form-rc.lzss.b64.txt` = constante `CST_FORM_TEMPLATE_LZSS`.

## Onde cada arquivo entra

| Arquivo | Maestro · bloco | Observações |
|---|---|---|
| `shell.html` | 8238 · `PARSE_External_MiniApp` | contém `{{PARSE_MiniApp.form_base64}}`; trocar `__LAMBDA_HOST__` e `__TOKEN_A/B_<maestro>__` por frame (8162, 8195, 8197, 8276, 8704 — **8704 é novo na casca**) |
| `form-rc.lzss.b64.txt` | 8238 · constante `CST_FORM_TEMPLATE_LZSS` | os 9 placeholders `__USER_NAME_HTML__…__CATEGORIES_JSON__` seguem intactos |
| `alcada.html` | 8162 · `PARSE_Page_Html` | mantém `{{HTTP_Lista_Registros.RESPONSE_BODY}}` |
| `rfq.html` | 8195 · `PARSE_Page_Html` (e a cópia órfã 8731) | 3 webhooks: 8195, 8451, 8495 |
| `spend.html` | 8197 · `PARSE_Page_Html` | ver "Pendências de backend" |
| `config.html` | 8276 · `PARSE_Page_Html` | |
| `fornecedor.html` | 8474 · `PARSE_Page_Html` **e** `PARSE_Portal` (hoje são duas cópias) | página pública por token |
| `torre.html` | 8704 · `PARSE_Page_Html` | |
| `src/emails/*.html` + `README.md` | blocos Python de 8451/8495/8162 | placeholders `__X__` ↔ variável Python, mapeados no README dos e-mails |

**URLs:** cada tela tem `__URL_<maestro>__` (ex.: `__URL_8195__`). No deploy, troque pelo webhook do Maestro (campo `Token` do Maestro). Nunca há token no código-fonte.

## Tamanho (limite do Fluxo do Maestro)

HTML final → base64(urlencode) estimado do Fluxo inteiro:
alcada 53,6 KB · config 62,9 · form-rc 67,7 (LZSS 37,3) · fornecedor 45,9 · rfq 79,3 · shell 24,6 · spend 52,4 · torre 25,2.
Acima de ~190 KB de Fluxo em base64 o PUT devolve 413 de forma intermitente. **Alçada (8162) e RFQ (8195) já estão perto do teto hoje**; com a tela nova passam dele. Recomendação: servir Alçada, RFQ, Config e Fornecedor por **Maestros só de UI** (como o 8731 já faz), apontando a casca para o token deles, em vez de colar dentro do Maestro de lógica. O Fornecedor (8474) tem hoje o HTML duplicado em 2 blocos: manter só um.

## Decisões de design

Minimalismo utilitário com a marca: canvas `#F8F8F8`, cartões brancos com borda hairline, sem sombra pesada; violeta `#6020EE` só em ação primária/foco; gradiente da marca só no logo e em recursos de IA; Manrope; ícones Phosphor Bold (sem emoji); modo escuro pelos tokens; acessibilidade AA (foco, rótulos, teclado). Nada de `alert/confirm/prompt` nativos.

## Pendências de backend (não dá para resolver só no HTML)

- **Spend (8197):** o Maestro hoje só lista RCs (é cópia do 8162). A tela mostra RCs ou dados de exemplo sinalizados; a análise por IA precisa de um CASE novo `SpendAnalysis` no 8197.
- **Torre (8704):** a API já devolve `por_status`, `dias`, `gerado_em`; a tela usa `dias` e `gerado_em`.
- **E-mail de RC reprovada:** novo campo `__MOTIVO__` — o Python precisa passá-lo.
- **Portal do fornecedor:** campos extras dinâmicos dependem de `campos_extras_config` no `carregar`.

## Limitações conhecidas

- Casca e formulário de RC reimplementam o subconjunto do CSS/JS compartilhado (não cabiam com o shared inteiro).
- Logo horizontal oficial só nas páginas onde coube; a casca usa o símbolo vetorial + texto.
- Alçada dentro da casca rola na horizontal abaixo de ~1100 px (coluna de ação).
- Não testado na plataforma real (sandbox/srcdoc, CSP): validar uma tela por vez em homologação.
- Acessibilidade verificada por leitura de código, sem auditoria automática.
