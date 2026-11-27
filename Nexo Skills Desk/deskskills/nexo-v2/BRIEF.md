# Nexo v2 — Brief de construção (leitura obrigatória antes de qualquer tela)

Projeto: refazer **todas as telas do Nexo (comprAI, IAgentics)** em HTML/CSS/JS puros, para serem coladas depois em blocos PARSE de Maestros do Desk Manager, **sem mudar os Maestros** (mesmos contratos `acao`/payload/resposta). Cada tela é **um arquivo único** por Maestro (`dist/<nome>.html`), gerado por `build.py`.

Documentos de apoio (leia nesta ordem):
1. `../nexo-ux-figma-make.md` — spec completa do que existe hoje (campos, textos, estados, regras). **É o escopo funcional: nada some.**
2. `reference/original/*.html` — HTML/JS reais atuais (sanitizados). **Fonte de verdade dos contratos** (nomes de `acao`, payloads, campos `CampoNN`, respostas). Leia o JS da tela que você vai refazer, linha a linha.
3. `src/shared/*` — design system (tokens, componentes, ícones, core.js). **Use, não reinvente.**
4. `src/dev/mock-store.js` — banco fake em localStorage que simula os webhooks e mantém a **jornada coerente entre as telas**.

---

## 1. O que é "pronto"

1. **Replica toda a tela e a jornada.** Todos os elementos, estados (carregando, vazio, erro, sucesso, desabilitado), modais/overlays/abas e fluxos da tela original existem na nova. A jornada (RC → alçada → RFQ → fornecedor → proposta → mapa → aprovação → OC → ERP) funciona de ponta a ponta com o mock-store, atravessando as telas.
2. **Drop-in no Maestro:** mesmos `acao`, payloads e leitura de resposta da tela original. Nenhum endpoint novo.
3. **Cabe no Maestro** (seção 3).
4. **Parece produto oficial IAgentics**, não template de IA (seção 2).
5. **Verificado no navegador** (desktop 1280, mobile 390, claro e escuro) e **build limpo** (`python build.py <pagina>` sem erros).

## 2. Linguagem visual (brand kit oficial IAgentics + skills ui-ux-pro-max / minimalist / soft)

Identidade (do Drive da IAgentics): cores `#55AFED #6693F8 #6C66F3 #6020EE #8426EA #7607E8`, escuro `#131723`, claro `#F8F8F8`; fonte **Manrope**; símbolo = 7 nós conectados (já em `#nx-mark` no sprite; logo horizontal via `<!--@logo-->`).

Direção: **minimalismo utilitário premium** para operação B2B (dados densos, sem enfeite).
- Canvas `#F8F8F8`, cartões brancos com **borda hairline** (`--line`), raio 8–12, **sem sombra** (só overlays/modais têm sombra difusa). Cor de marca é escassa: **violeta `--brand` só em ação primária, foco, seleção e eyebrow**; o resto é neutro. Estados usam **pastéis dessaturados** (`--ok/-soft`, `--warn`, `--err`, `--info`).
- **Gradiente da marca só em dois lugares:** logo/símbolo e **recursos de IA** (`--ai-grad`, badge `nx-badge ai`, botão `nx-btn ai`, callout `nx-callout ai`, ícone `sparkles`). Nunca em fundo de seção.
- Tipografia Manrope: títulos 700 com tracking negativo; corpo 14–15px; **números e valores com `tnum`**; códigos (RC/RFQ/OC) em `.nx-mono`. Eyebrow MAIÚSCULAS 11px `.16em`.
- **Ícones = Phosphor Bold do sprite** (`<svg class="nx-i"><use href="#i-nome"/></svg>` ou `NX.icon('nome')`). **Proibido emoji** (texto, ícone, avatar, botão) e proibido outra lib de ícones.
- Espaço generoso e ritmo consistente (escala `--s-*`). Hierarquia por tamanho/peso/espaço, não por caixas dentro de caixas.
- Movimento: só `transform`/`opacity`, curvas `--ease`/`--ease-out`, 150–300ms; listas entram com `.nx-reveal` escalonado (`style="--i:n"`). Nada de `linear`/`ease-in-out`. Respeitar `prefers-reduced-motion` (já no CSS).
- **Copy:** português correto **com acentos**, direto e específico. Sem clichês de IA ("Eleve", "Seamless", "Potencialize"). Sem jargão técnico exposto (nada de "Tables Maestro", "Id_uso", nome de endpoint). Dados de exemplo realistas (nomes brasileiros plausíveis), nunca "Lorem ipsum"/"John Doe".
- **Acessibilidade (AA):** contraste ≥ 4.5:1, foco visível, alvos ≥ 40px, `label` visível em todo campo, erro junto do campo (não só no topo), `aria-*` em modais/abas/switch, navegação por teclado (Esc, setas em abas), `role="status"` em toasts, nada só por cor.
- **Nenhum hex solto nas telas** — só `var(--token)`. Se faltar um token, peça/adicione em `tokens.css` (avise no relatório) em vez de hardcodar. Dark mode vem de graça se só usar tokens.
- Nada de `alert/confirm/prompt` nativos: use `NX.toast`, `NX.confirm`, `NX.prompt`.

## 3. Restrições técnicas do Maestro (inegociáveis)

- **Um arquivo por tela**, HTML+CSS+JS inline. Limites (KB de HTML final): shell 24 · form-rc 62 · alcada 40 · **rfq 72** · spend 45 · config 60 · fornecedor 30 · torre 25. O build **falha** acima disso e poda CSS/ícones não usados. Escreva enxuto: templates por string, funções pequenas, sem duplicar CSS que já existe em `components.css`.
- **Jamais escreva `{{`** em HTML/CSS/JS (o Maestro interpreta como variável). Evite `{{` em objetos aninhados/template strings (`{ {` com espaço, ou monte por concatenação). O build falha se achar.
- Sem framework, sem build tool, sem lib externa. Único recurso externo permitido: Google Fonts (Manrope). Gráficos = SVG inline (há `NX.svgLine`; barras via `.nx-bar`).
- **iframe sandbox sem same-origin:** sem cookies/localStorage confiável (use `NX.mem`), sem `window.top`, sem `parent.postMessage` para coisas essenciais. Rola dentro do próprio iframe.
- `fetch` apenas para o webhook. **Use `NX.api(URL, payload)`** — nunca lança, devolve `{ok:'N',erro}` em falha, faz unwrap de `RESPONSE_BODY`.
- **Placeholders de URL**: cada Maestro tem uma constante no topo do script: `var URL_8195='__URL_8195__';` (uma por Maestro que a tela chama: 8162, 8195, 8451, 8495, 8474, 8238, 8197, 8276, 8704). O deploy troca pelo webhook real. **Nunca invente URL nem cole token.**
- Dados que o Maestro injeta na página (ex.: lista da Alçada `HTTP_Lista_Registros.RESPONSE_BODY`) usam o marcador: `/*@MAESTRO:HTTP_Lista_Registros.RESPONSE_BODY*/ (window.NX_DB?NX_DB.rcListBody():null) /*@END*/` (em produção vira a interpolação; em dev usa o mock).
- Doctype das telas de módulo: `<!DOCTYPE htm>` (sem o "l", como as originais — permite abrir fora da plataforma via GET). O formulário de RC usa `<!DOCTYPE html>` (é decodificado de constante).
- Dentro da casca, a topbar some (`html.is-embedded` já esconde `.nx-topbar`); **standalone** a tela mostra topbar com a marca. Desenhe conteúdo que funcione nos dois casos.

## 4. Esqueleto de página (copie)

```html
<!DOCTYPE htm>
<html lang="pt-BR">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nome da tela · Nexo</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<!--@css tokens components-->
<style>/* só o CSS específico desta tela (poucas linhas) */</style>
</head>
<body>
<!--@icons-->
<header class="nx-topbar"><span class="nx-brand"><svg viewBox="0 0 330 243"><use href="#nx-mark"/></svg>IAgentics<span class="sep"></span><span class="prod">Nexo</span></span><span class="title">Nome da tela</span><span class="spacer"></span></header>
<main class="nx-page"> ... </main>
<!--@js core-->
<!--DEV--><script src="/src/dev/mock-store.js"></script><!--/DEV-->
<script>
var URL_8195='__URL_8195__';
NX.ready(function(){ /* ... */ });
</script>
</body></html>
```
Diretivas: `<!--@css tokens components-->`, `<!--@js core-->`, `<!--@icons-->`, `<!--@logo-->` (logo oficial), `<!--DEV-->…<!--/DEV-->` (só dev). Estado de tela para verificação: aceite `?state=...`/`#...` dentro de `<!--DEV-->` (ex.: abrir o dossiê na aba X) para poder fotografar; documente na tela.

## 5. Como testar

Servidor estático já roda em `http://127.0.0.1:5178` (se não estiver: `python -m http.server 5178 --bind 127.0.0.1` na raiz do projeto).
```
python build.py <pagina>                # build de produção -> dist/  (falha com erro; mostra KB)
python tools/shot.py <pagina>           # build --dev + screenshot 1280x900 -> shots/<pagina>-1280.png (+ erros de console)
python tools/shot.py <pagina> --w 390 --h 800            # mobile
python tools/shot.py <pagina> --theme dark               # escuro
python tools/shot.py <pagina> --q "state=dossie" --hash prop --wait 3500 --h 2400   # altura maior = captura a página inteira
```
Abra os PNG com o Read e **julgue de verdade**: alinhamento, densidade, hierarquia, contraste, quebra de linha, mobile. Itere até estar bom. Erros de console = bug.
O `mock-store` mantém estado em localStorage por origem (`127.0.0.1:5178`); `NXM.reset()` volta ao seed. Para exercitar interação (clicar, digitar) use o navegador do app (`mcp__Claude_Browser__*`) **apenas se estiver livre**; o pane é compartilhado com outros agentes — prefira screenshots headless e scripts (`--q`/hash) e evite navegar o pane.

## 6. Extensão do mock

Cada tela pode registrar handlers extras em `src/dev/mock-<pagina>.js` (dev only), usando `NXM.on('<maestro>','<acao>', function(payload, db, save){ return {...} })` ou substituindo `NXM.handlers['<maestro>']`. **Não edite `mock-store.js`** (outros dependem dele); se achar bug ou lacuna nele, descreva no relatório.

## 7. Propriedade de arquivos (para não colidir)

Cada agente edita **somente** os seus arquivos em `src/pages/`, `src/dev/mock-<pagina>.js` e (se emails) `src/emails/`. Arquivos compartilhados (`src/shared/*`, `build.py`, `tools/*`, `mock-store.js`) são **somente leitura** — proponha mudanças no relatório final (lista objetiva: arquivo, trecho, motivo). Exceção: se um componente compartilhado tiver bug que bloqueie você, contorne com CSS local e reporte.

## 8. Relatório final (obrigatório, curto)

Devolva: (a) arquivos criados; (b) KB final de cada página vs. limite; (c) o que foi verificado e como (screenshots vistos, viewports, temas); (d) **desvios do escopo original** (algo que não foi possível replicar e por quê); (e) mudanças pedidas ao shared; (f) pendências/riscos. Nada de "tudo ok" sem evidência.
