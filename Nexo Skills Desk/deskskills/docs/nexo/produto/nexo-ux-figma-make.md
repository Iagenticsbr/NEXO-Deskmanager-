# Nexo (comprAI) — Especificação de UX/UI atual, para recriar melhorado no Figma Make

> **Fonte:** HTML/CSS/JS reais dos Maestros do Nexo, extraídos do ambiente em 2026-09-30 (8238 casca + formulário de RC, 8162 Alçada, 8195 Central RFQ, 8197 Spend, 8276 Configurações, 8474 Portal do Fornecedor, 8704 Torre de Controle, templates de e-mail dos 8451/8495/8162). Nada aqui é suposição: cada valor de cor, medida, texto e comportamento veio do código em produção.
> **Objetivo:** descrever **tudo o que existe hoje** (estética, itens de cada tela, estados, microcopy, validações, comportamento) para que o Figma Make gere uma **versão melhorada, fiel ao escopo**. As melhorias sugeridas estão isoladas na seção 11 — o resto é o "como é hoje".
> **Não incluído por segurança:** URLs de webhook, tokens, chaves de API, segredos.

---

## 0. Como usar este documento no Figma Make

1. Cole a **Seção 1 (visão geral)** + **Seção 3 (design tokens)** + **Seção 4 (componentes)** como contexto fixo.
2. Gere **uma tela por vez** colando a seção da tela (Seção 6.x) + os estados (Seção 8).
3. Peça sempre: *"mantenha exatamente os campos, ordem, rótulos e regras; melhore hierarquia visual, consistência e acessibilidade conforme a Seção 11"*.
4. Prompt-base sugerido está na **Seção 12**.

---

## 1. Visão geral do produto

**Nexo — Central de Compras Inteligente** (marca do produto: **comprAI**, by IAgentics, rodando sobre Desk Manager). Cobre o ciclo **RC → Alçada → RFQ → Proposta → Mapa comparativo → Aprovação → OC → ERP**, com IA em vários pontos.

### 1.1 Três públicos, três "portas"

| Público | Entra por | Vê |
|---|---|---|
| **Solicitante** (cliente interno) | Portal do Solicitante → item de menu "Solicitação de Compras" | Só o formulário de Abertura de RC (+ MIA) |
| **Operador** (comprador, gestor, aprovador, admin) | Portal do Operador → aba **Nexo** | Casca com sidebar: RC, Classificação/Alçadas, RFQ, Spend, Configurações |
| **Fornecedor** (externo) | Link pessoal por e-mail com token | Uma única página: cotação + formulário de proposta |

### 1.2 Como as telas se encaixam tecnicamente (afeta o design)
- A casca (8238) carrega **cada módulo em um iframe isolado** (sandbox). Cada módulo é uma página HTML independente com **sua própria topbar**; dentro da casca, a topbar do módulo é escondida (`window.self !== window.top` → esconde `.topbar` e reduz `padding-top` da página para 16px). **No Figma Make, desenhe o módulo como "conteúdo" sem topbar** e a topbar só quando a tela é aberta standalone.
- Não há roteamento por URL: a navegação é troca de iframe por índice. Há carregamento lazy (cada aba só busca ao abrir a primeira vez) e timeout de 20 s com aviso "Nao foi possivel abrir esta tela aqui dentro." + link "Abrir esta tela em uma nova aba".

---

## 2. Mapa de telas (inventário completo)

| # | Tela | Origem | Público | Onde aparece |
|---|---|---|---|---|
| S0 | **Casca Nexo** (topbar + sidebar + área de conteúdo) | Maestro 8238 | Operador | Aba "Nexo" no Portal do Operador |
| S1 | **Abertura de RC** (formulário + MIA + modais de análise) | 8238 (template) | Solicitante e Operador | Portal do Solicitante e sidebar item 00 |
| S2 | **Classificação e Aprovação por Alçada** (lista + relatório modal + barra de decisão) | 8162 | Operador | Sidebar item 01 (**tela padrão ao abrir**) |
| S3 | **Central de Compras · Cotações RFQ** (lista de cards + Dossiê com 6 abas + overlays Templates e Configurações) | 8195 (+8451, 8495 via ações) | Operador | Sidebar item 02 |
| S4 | **Spend Analysis** (KPIs + análise + pedidos + modais) | 8197 | Operador | Sidebar item 03 |
| S5 | **Configuração de Compras** (sidebar interna + 6 seções + barra de salvar) | 8276 | Admin | Sidebar item 04 |
| S6 | **Portal do Fornecedor** (cotação + proposta) | 8474 | Fornecedor | Link por e-mail / Portal do Solicitante ("Minhas Cotações") |
| S7 | **Torre de Controle** (4 cards + tabela de casos críticos) | 8704 | Operador | Embed próprio (não está na sidebar) |
| S8 | **Catálogo de Materiais** (só API de busca/importação; UI de upload está em S5 §06) | 8653 | Operador | Embed "Nexo - Catalogo de Materiais" |
| E1–E6 | **E-mails transacionais** (convite, lembrete, negociação, OC, RC aprovada/reprovada, SLA) | 8451/8495/8162 | Fornecedor e Solicitante | Caixa de e-mail |

> Não inspecionei o HTML dos Embeds `Minhas Cotações - Portal` (000006) e `Nexo - Torre de Controle Geral` (000013) além do 8704. Assumir que "Minhas Cotações" reutiliza o Portal do Fornecedor.

---

## 3. Design tokens atuais

### 3.1 ATENÇÃO: hoje existem **4 "dialetos" visuais** no mesmo produto

| Dialeto | Onde | Fonte | Primária | Observação |
|---|---|---|---|---|
| **A — "Desk Manager" (principal)** | Casca, S2, S3, S4, S5 | **Hanken Grotesk** (Google Fonts, 400/500/600/700) | `#0237FF` (vibrante) / `#0062FF` (azul) | É a identidade oficial. **Usar como base.** |
| **B — Formulário de RC** | S1 | Segoe UI / Roboto / Arial | `#1657D0`, escuro `#0F3F9C`, fundo `#F4F6FA` | Azul **diferente**, sem Hanken, roxo `#6B3FD0` na MIA |
| **C — Portal do Fornecedor** | S6 | Segoe UI / system | `#0062FF` | Logo é um quadrado azul; raios 14px/9px |
| **D — Torre de Controle** | S7 | Arial | `#0062FF` sobre `#F4F6FB` | Sem sistema, cards planos, sombra `0 1px 3px` |
| **E — E-mails** | E1–E6 | Sistema | Cabeçalho `#060E28`, acento `#0062FF` | Tabela e cards inline |

### 3.2 Paleta do dialeto A (fonte de verdade)

| Token | Hex / valor | Uso |
|---|---|---|
| `--escuro` / `--ink` | `#060E28` | Texto principal, cabeçalho de e-mail, toast, fundo do chip do logo |
| `--vibrante` | `#0237FF` | Botão primário, links ativos, eyebrow, foco, barra de share, abas ativas |
| `--azul` | `#0062FF` | Hover do primário, chips/inputs em foco, textos de link, badge "info" |
| `--claro` | `#A9DBFF` | Seleção de texto, chip marcado, hover de botão secundário, pílula "saved" |
| `--cinza` | `#EEF2FB` | **Fundo geral da página**, fundo de tabelas (thead), painéis internos |
| `--white` | `#FFFFFF` | Cards, modais, topbar, sidebar |
| `--muted` | `#4A5565` | Texto secundário |
| `--faint` | `#99A1AF` (em S3 `#8B96A8`) | Labels, placeholders, meta |
| `--line` | `rgba(6,14,40,.10)` | Bordas |
| `--line-soft` | `rgba(6,14,40,.06)` | Divisores internos |
| `--ok` / `--ok-soft` | `#009B3A` / `#E4F3EA` | Sucesso, aprovado, vencedora |
| `--warn` / `--warn-soft` | `#C98A00` (S3: `#B9770E`) / `#FAF0D6` | Atenção, urgência alta, aguardando |
| `--open` (erro S2/S5) | `#E5484D` / soft `#FBE6E7` | Erro, reprovar, urgência crítica |
| `--err` (S3) | `#D92D20` / soft `#FDEBEC` | Erro em S3 (**valor diferente de `--open`**) |
| Texto de erro em banner | `#8F2B2F` | Banner de erro S2 |
| Hover botão perigo S3 | `#B8261B` | |
| Hover botão ok S3 | `#00832F` | |
| Toggle desligado | `#D1D5DC` | Track do switch |
| Borda tracejada do "Adicionar" | `#C6CEDD` | |
| Overlay de modal | `rgba(6,14,40,.45)` (S2), `.55` (S3) + blur 2–3px | |

### 3.3 Paleta do dialeto B (formulário de RC) — para unificar
`azul #1657D0`, `azul-esc #0F3F9C`, `azul-claro #EAF1FF`, `cinza #6B7280`, `borda #D3D8E0`, `bg #F4F6FA`, `erro #D92D20`, `ok #0A8A4A`, `texto #1F2733`. **MIA:** roxo `#6B3FD0` (hover `#5A34B0`), sombra `0 4px 16px rgba(107,63,208,.45)`. Cabeçalho do form: gradiente `linear-gradient(90deg,#1657D0,#0F3F9C)`, texto branco, raio 12px, sombra `0 4px 14px rgba(22,87,208,.18)`. Estrela de frequentes `#F0A500`. Banners: ok `#E7F7EE` / borda `#B7E6CA`; erro `#FDECEA` / borda `#F5C2BD`; warn CNPJ `#FFF4E5` texto `#9A5B00`.

### 3.4 Tipografia (dialeto A)
- **Família:** Hanken Grotesk; fallback `system-ui, 'Segoe UI', Arial, sans-serif` (+ emoji fonts em S5).
- **Base:** body 14px (S3) ou 15px (casca, S2, S4), `line-height` 1.5–1.6, `-webkit-font-smoothing: antialiased`.
- **Escala em uso:** H1 de página `clamp(24px,3vw,31px)` peso 600, `letter-spacing:-.02em` · Hero S5 H1 `clamp(30px,4.4vw,42px)` peso 500, `line-height:1.1` · H2 de card 16.5–17.28px (1.08rem) peso 600 · H2 de painel 19px · H3 modal 1.1rem · corpo 14–15px · secundário 12.5–13.5px · **eyebrow** 10–12px, peso 700, `letter-spacing` .09–.2em, MAIÚSCULAS, cor `--vibrante` · label de filtro 10px MAIÚSCULAS `letter-spacing:.06em` cor `--faint` · números **tabulares** (`font-variant-numeric: tabular-nums`) em valores/códigos.
- **Formulário RC (B):** 14px; H1 20px peso 600; H2 de card 15px; label 12.5px peso 600.

### 3.5 Espaçamento, raio, sombra
- **Raios:** cards `16px` (S5: `18px`, hero `24px`), campos/botões/itens `10–12px`, chips/badges `100px`, painel do dossiê `20px`, modais `16px`, mini-botões `8–9px`. Formulário B: cards 12px, inputs 8px, botões 8px.
- **Sombras:** `--shadow: 0 1px 2px rgba(6,14,40,.04), 0 14px 40px rgba(6,14,40,.07)` (cards S2/S4/S5); S3 `0 1px 2px …, 0 10px 28px rgba(6,14,40,.07)`; `--shadow-lg: 0 4px 10px rgba(6,14,40,.06), 0 24px 60px rgba(6,14,40,.14)`; modal S2 `0 24px 70px rgba(6,14,40,.28)`.
- **Container:** S2/S4 `max-width:1080px` padding `34px 32px 84px`; S3 `1180px` / `24px 20px`; S5 `1040px` padding `0 40px 40px`; form B `1040px`; portal fornecedor `680px`.
- **Topbar:** S0 56px (branco, borda inferior); S2/S4 64px sticky; S3 sticky com `backdrop-filter: saturate(180%) blur(14px)` fundo `rgba(255,255,255,.85)`; S5 70px sticky mesma técnica.
- **Sidebar casca:** 280px; S5 (interna): 270px sticky `100vh`.

### 3.6 Movimento
- Transições curtas `.12–.2s` (hover, foco). `modalIn`: `opacity 0→1` + `translateY(12px→0)` em `.18s`. Ponto "vivo" pulsante (`pulse/pulsar` 1.8–2s, opacity 1↔.4). Spinner `spin .7s linear infinite` (13px, borda 2px). Botão `:active` `translateY(1px)`. Cards RFQ `:hover` sobe 1px + `--shadow-lg`. Toast S5 entra com `translateY(10px→0)` + opacity `.25s`, some após 3.2 s; toast S3 some após 4.2 s. S4 respeita `prefers-reduced-motion`.

### 3.7 Ícones
**Não há biblioteca de ícones.** Usa **emoji e entidades**: 🐱 (MIA), 🏢🖥️🎁🧱📦🎓🎪🚚🏨🔑🔄📅🛠️🏗️📣🛒 (categorias), 📎, ⚙ 📦 💳 (regras), ⏳ ✓ ⚠ ⭐ 🕑 ✉ 🧠. **Oportunidade forte de melhoria:** trocar por um set de ícones de linha consistente.

### 3.8 Breakpoints
`640px` (grids colapsam para 1 coluna, botões de ação viram full width), `768px` (casca: sidebar vira drawer com hambúrguer, 220px, `translateX(-100%)`), `900px` (S2: tabela vira **cards empilhados** com rótulos `data-l`), `1100px` e `560px` (S5: sidebar interna some, hero reduz), `@media print` (S2 e S4 removem sombra/quebras).

---

## 4. Biblioteca de componentes (como existem hoje)

### 4.1 Botões
| Variante | Visual | Uso |
|---|---|---|
| **Primário** | fundo `--vibrante`, texto branco, raio 10px, peso 600, 13.5–14px, padding `10px 18px`; hover: `--azul` + sombra azul (`0 3px 10px rgba(2,55,255,.28)`) ou `brightness(1.08)` | Ações principais |
| **Secundário (`.sec`)** | fundo branco, texto `--vibrante`/`--azul`, borda `--claro`; hover fundo `--cinza` | Ações de apoio |
| **Ghost** | fundo branco, texto `--muted`, borda `--line` | Terciárias |
| **Link** | transparente, hover sublinhado azul | "Ir para…", "Trocar" |
| **OK (verde)** | fundo `--ok` | Aprovar |
| **Danger** | fundo `--err` (S3) · **`perigo`** outline vermelho com hover `--open-soft` (S2) | Reprovar/Excluir |
| **Mini** | padding `7px 13px`, 12.5px, raio 9px | Dentro de linhas/cards |
| **Linha (S2)** | padding `7px 15px`, .8rem, raio 8px | "Ver análise" |
| **Desabilitado** | `opacity .4–.5`, cursor bloqueado | |
| **Add (tracejado)** | fundo `--cinza`, borda `1px dashed #C6CEDD`, hover: borda azul sólida + fundo `--claro` | "+ Adicionar categoria" etc. |
| **Remove de linha** | "×" transparente, hover fundo `--open-soft` cor `--open` | Linhas de tabela |
| **Fechar modal** | quadrado 32–34px, fundo `--cinza`, "×"; hover fundo erro-soft | |
| **Loading no botão** | spinner branco + texto de progresso ("Abrindo chamado...", "Enviando…", "Analisando propostas…", "Aprovando…") | |

### 4.2 Campos de formulário
Input/select/textarea: altura ~40px, borda `--line`, raio 8–12px, padding `9–10px 11–13px`, 13.5–14px. **Foco:** borda `--vibrante`/`--azul` + anel `0 0 0 3px rgba(2,55,255,.1)` (ou `rgba(0,98,255,.12)`). **Readonly:** fundo `#F7F8FB` texto `#596273`. **Obrigatório:** asterisco vermelho após o label (`.req:after`). **Prefixo "R$"** dentro do campo (posição absoluta, padding-left 32px). **Hint** 12px `--faint` abaixo. Máscaras: CNPJ `00.000.000/0000-00`, dinheiro `0,00` (centavos deslizantes com milhar `.`), decimal com até 3 casas, inteiro. Tabelas editáveis: inputs **sem borda** até receber foco (então borda azul + fundo branco).

### 4.3 Chips, badges e pílulas
- **Badge (S2):** pílula 100px, 11px, peso 700, padding `4px 11px`. Cores: `ok/aprovado` verde-soft, `info` azul 10%, `urg` amarelo-soft, `neutro` cinza, `erro/reprovado` vermelho-soft.
- **Chip de status (S3):** pílula com **ponto de 6px** à esquerda (`::before`), 11.5px peso 600. Variantes `ok`, `warn`, `err`, `blue` (`--claro`/`--vibrante`), `mini`.
- **Chip de urgência (S2):** retângulo raio 7px com ponto: baixa/neutro cinza, média azul, alta âmbar, crítica vermelho.
- **Chip-picker (prazos de pagamento):** pílula clicável 12.5px; `on` = fundo `--claro` borda `--vibrante`; custom tem "×".
- **Chip checkbox (S5):** pílula com checkbox; `.checked` = fundo `--claro`, texto escuro, peso 600.
- **Pílula de status de salvamento (S5, topbar):** "Carregando…" / "Não salvo" (azul) / "Salvo" (verde) / erro (vermelho).
- **Selo de ambiente na topbar:** pílula com ponto verde pulsante + nome da Table ("RC_Compras", "PedidosCompra").

### 4.4 Cards e painéis
- **Card:** branco, borda `--line`, raio 16px, padding 22–26px, sombra. Cabeçalho: H2 + contador à direita (ex.: "5 registros" / "3 de 20 registros").
- **Linha "Fonte":** `● Fonte: Tabela RC_Compras — Tables Maestro (Desk Manager)` — ponto verde pulsante + texto 12.5px `--faint`, nome da tabela em `--azul` negrito. *(Detalhe técnico exposto ao usuário — candidato a remoção.)*
- **Card de RFQ (S3):** borda `--line`, raio 10px, padding 16px; código em cinza 12.5px peso 700 tabular; item 14.5px peso 600 truncado; meta 12px; hover eleva.
- **Callout:** borda esquerda 3–4px colorida + fundo. Variantes: padrão (azul/cinza), `pos` (verde), `warn` (âmbar), `neg` (vermelho).
- **Faixa de resumo (`rfq-strip`)** e **barra de regras (`regras-bar`):** blocos com pares label/valor (label 10px MAIÚSCULAS + valor 13.5px peso 600).
- **`dl.kv` (chaves/valores):** grid `auto-fit minmax(150px,1fr)`, cada célula é caixa `--cinza` raio 10px, `dt` 10.5px MAIÚSCULAS, `dd` peso 600.
- **`grid-info`:** grid `auto-fit minmax(190px,1fr)` com pares rótulo/valor separados por linhas finas.
- **KPI (S4):** card com rótulo 10.5px MAIÚSCULAS, valor 27px peso 600 (`destaque` em `--vibrante`), sub 12.5px `--muted`.
- **Hero (S5):** caixa `--cinza` raio 24px padding `44px 46px`; "kick" 12px MAIÚSCULAS; H1 grande; parágrafo `max-width:62ch`; **tags** brancas em pílula.

### 4.5 Tabelas
- Cabeçalho: 11–11.5px, peso 700, MAIÚSCULAS, `letter-spacing:.06em`, cor `--faint`, fundo `--cinza`.
- Linha: padding `12px 14px`, texto `--muted`, valor/código em `--escuro` peso 500–600; hover linha `rgba(2,55,255,.03–.04)`.
- Números alinhados à direita; `tfoot` com fundo `--cinza` e peso 600 (totais/subtotais).
- Linha clicável: cursor pointer, `tabindex=0`, Enter/Espaço ativam, foco com contorno azul; chevron "›" à direita.
- **Mobile (<900px, S2):** cada linha vira **cartão** com rótulo por campo (atributo `data-l`), checkbox no canto, botão de ação largura total.
- **Barra de participação (S4):** trilho 7px `--cinza` + preenchimento `--vibrante`, percentual em negrito à direita (min 44px).

### 4.6 Modais e overlays
- **Modal S2/S4:** overlay escuro com blur; painel branco `max-width:760px`; cabeçalho **sticky** com eyebrow azul MAIÚSCULAS + título + botão fechar; corpo com padding 24px; fecha por **Esc**, clique fora ou "×"; trava o scroll do body.
- **Painel do Dossiê (S3):** `max-width:960px`, raio 20px, cabeçalho (título + meta + chip de status + fechar) → **stepper** → **abas** → corpo. Templates e Configurações: `max-width:640px`.
- **Modal de resultado da RC (S1):** `max-width:520px`, raio 14px, badge de estado (verde "Requisição de compras criada com sucesso" / vermelho "Não foi possível abrir"), título, lista, botão "Entendi".
- **Confirmações/Prompts nativos do navegador:** `confirm()` (limpar formulário; excluir template; aprovar sem mínimo de cotações) e `prompt()` (nome do template) — **fora do design system**.

### 4.7 Abas e stepper (S3)
- **Abas:** texto 13.5px peso 600, cor `--faint`; **ativa** com cor `--vibrante` e sublinhado 2.5px; borda inferior do conjunto.
- **Stepper:** círculos 20px numerados; **feito** = verde com marca; **ativo** = azul; futuro = cinza; linhas de 22px entre passos (verde quando concluída). Etapas: *Fornecedores → Propostas → Aprovação → OC gerada → Enviada ao ERP*.

### 4.8 Switch, toast, banner, timeline
- **Switch (S5):** trilho 36×24 (`#D1D5DC`), bolinha 18px, ligado = `--vibrante` com `translateX(18px)`; ao lado texto **ON/OFF** 12px MAIÚSCULAS. Ao desligar: corpo do bloco fica `opacity:.42` + `grayscale(.25)` e todos os inputs/botões são desabilitados.
- **Toast:** S3 = barra escura `#060E28` centralizada embaixo (erro = vermelho); S5 = canto inferior direito com ponto verde/vermelho.
- **Banner de erro (S2):** fundo `--open-soft`, borda vermelha 30%, texto `#8F2B2F`, botão "×" para dispensar.
- **Banner do formulário (S1):** `ok`, `warn/err`, `info` (mesmas cores da paleta B), `white-space: pre-line`.
- **Aviso demo (S4):** âmbar, "Modo demonstração."
- **Timeline (`.tl`):** lista vertical com linha à esquerda 2px `--line`, ponto azul 8px com halo branco; data 11.5px negrito `--faint`; versão `mini` 12px.

### 4.9 Autocomplete (S1)
Caixa absoluta sob o campo, branca, raio 8px, sombra `0 6px 18px rgba(15,20,35,.14)`, máx 220px com scroll; item: **descrição em negrito** + linha cinza `código · categoria`; hover `azul-claro`. Aparece após **3+ caracteres**, debounce 300 ms; fecha no blur (200 ms de atraso).

### 4.10 Chat da MIA (S1)
Botão flutuante **58px circular roxo com 🐱** (canto inferior direito, `bottom/right:20px`); painel **340px** (máx `100vw−32px`, máx altura 60vh), raio 14px, sombra forte; cabeçalho roxo "🐱 MIA — assistente de compras" + "×"; área de mensagens com fundo `#F7F8FB`; **balão bot** branco com borda, alinhado à esquerda; **balão usuário** azul, à direita; máx 82% de largura; rodapé com input + botão "Enviar" roxo.

---

## 5. Casca do Nexo (S0)

**Estrutura:** `topbar` (56px) + `layout` (sidebar 280px | conteúdo). `body` sem scroll (`100vh`, `overflow:hidden`); só o iframe rola.

**Topbar (esquerda→direita):** botão hambúrguer (só < 768px, 36×36, borda) · divisor vertical 20px · texto **"Nexo"** (14px `--muted` peso 500) · espaçador · **selo `● RC_Compras`** (pílula, fundo `--cinza`, borda `--line`, cor `--azul`, 11.5px peso 600, ponto verde pulsante). *(O `.brand` existe no CSS mas o logo não é renderizado na topbar da casca.)*

**Sidebar (branca, borda direita):**
1. **Cabeçalho:** eyebrow `IAGENTICS · DESK MANAGER` (10px, `--vibrante`, `.14em`) + título **"Nexo"** (1rem peso 600).
2. **Seções de navegação** (label MAIÚSCULAS 10px `--faint` + item):

| Nº | Grupo | Item | Iframe |
|---|---|---|---|
| 00 | REQUISIÇÃO DE COMPRA | Abertura de RC | frame_8 |
| 01 | CLASSIFICAÇÃO | Classificação e Alçadas (**ativo por padrão**) | frame_0 |
| 02 | COTAÇÃO RFQ | Central de Cotações RFQ | frame_1 |
| 03 | ANÁLISE | Spend Analysis | frame_5 |
| 04 | CONFIGURAÇÕES | Configuração de RC | frame_7 |

3. **Rodapé:** (item 04 fica *dentro* do rodapé, com `margin-top:auto`) link `deskmanager.com.br` (azul, 12.5px, peso 600), slogan em itálico "Orquestramos serviços. Inteligência em movimento." e tag de build `build G` (10px `--faint`).

**Item de navegação:** flex, gap 10px, padding `10px 12px`, raio 10px, 13.5px peso 500 `--muted`; **hover** fundo `--cinza` + texto escuro; **ativo** fundo `rgba(2,55,255,.06)`, texto `--vibrante` peso 600, **número** (11px peso 700 `--faint`) também azul.

**Comportamentos:** clicar troca iframe visível e marca item; carrega na 1ª vez; em mobile a sidebar fecha ao navegar; placeholder existe no CSS (ícone 48px a 30% de opacidade + texto) mas hoje não é usado.

---

## 6. Telas em detalhe

### 6.1 S1 — Abertura de RC (formulário) · 8238

**Título da página:** "Abertura de Chamado · Compras". **Subtítulo:** "Escolha o tipo de solicitação e preencha só o necessário — tudo em uma tela." Linha `Nome do usuário · e-mail` (11.5px, 82% opacidade) dentro do cabeçalho em gradiente azul.

**Passo 1 — "1. Selecione o tipo de solicitação".** Dica: "Clique na opção desejada. O formulário certo abre logo abaixo. Prefere conversar? Use a MIA no canto da tela." Legenda: "★ = solicitações mais frequentes".

Grupos (tag azul MAIÚSCULAS + descrição) e cartões-opção em grid `auto-fill minmax(158px,1fr)`, gap 12, cada cartão min-height 76px, borda 1.5px azul, ícone 22px + nome 13.5px peso 600, estrela ★ amarela no canto superior direito para "frequentes"; hover: fundo azul-claro + sobe 1px + sombra; **selecionado**: fundo azul sólido, texto branco.

| Grupo | Descrição | Opções (ícone · nome · ★ = frequente) |
|---|---|---|
| **Cadastro** | Novo fornecedor | 🏢 Cadastro de Fornecedor ★ |
| **Material** | Compra de bens e materiais | 🖥️ Ativo ★ · 🎁 Brinde / Doação · 🧱 Obra (material) · 📦 Uso e Consumo ★ |
| **Serviço** | Contratação de serviços | 🎓 Consultoria e Treinamento · 🎪 Feira & Evento · 🚚 Frete ★ · 🏨 Hospedagem · 🔑 Licença — Aquisição ★ · 🔄 Licença — Renovação ★ · 📅 Locação · 🛠️ Manutenção ★ · 🏗️ Obra (serviço) · 📣 Publicidade e Propaganda |

**Ao selecionar:** o formulário aparece abaixo com rolagem suave; barra azul-clara **"Solicitação selecionada → {Categoria com ' » '}"** e link **"← Trocar"** (volta ao passo 1 e limpa a seleção).

**Formulário (grid 2 colunas, gap `14px 22px`; 1 coluna < 640px):**

*Seção "Dados do solicitante"* (sem linha divisória na 1ª): Solicitante (readonly) · E-mail (readonly) · Cliente (readonly) · **Centro de custo** (obrigatório fora de fornecedor, `maxlength 100`, pré-preenchido do cadastro).

*Se "Cadastro de Fornecedor"* — seção "Dados do fornecedor": **Razão social*** (250) · **CNPJ*** (máscara, placeholder `00.000.000/0000-00`) · **Contato*** (200, placeholder "Nome do contato principal"). Os blocos de itens/detalhes somem. Botão vira **"Cadastrar fornecedor"**.

*Se Material/Serviço:*
- Seção **"Itens da solicitação"** — linhas repetíveis (fundo `#F7F8FB`, borda, raio 8px, padding 10px; grid `1.6fr .9fr .8fr .9fr .9fr auto`; 2 colunas no mobile):
  **Item/serviço*** (placeholder "Digite para buscar no catálogo (Master Data)", 250; autocomplete) · **Código** (80) · **Qtd*** (decimal até 3 casas, padrão "1") · **Unidade*** (Selec., UN, Serviço, Licença, Mensalidade, Diária, Hora, Kg, Caixa, Outro) · **Valor (R$)*** (máscara, placeholder "0,00") · botão **✕** remover (vermelho; não remove a última linha).
  Sob cada linha: **badge da categoria** (azul-claro, aparece ao escolher do catálogo) + checkbox **"Compra sem cadastro (item não está no catálogo)"**.
  Escolher item do catálogo preenche código, categoria, unidade (mapeia sinônimos; se não achar → "Outro") e valor de referência (só se o valor estiver vazio).
  Botão tracejado **"+ Adicionar item"** e à direita **"Total estimado: R$ X"** (só aparece se > 0).
- Seção **"Detalhes da solicitação"**: **Urgência*** (Selecione…, Baixa, Média, Alta, Crítica) · **Data de necessidade*** (`date`, mínimo = hoje) · Prazo de entrega/execução (dias) (inteiro, 4 dígitos) · **Local** (Selecione…, Matriz, Filial, Centro de Distribuição, Obra/Campo, Outro).
- Seção **"Dados financeiros"**: **Moeda*** (BRL — Real, USD — Dólar, EUR — Euro) · Conta contábil (100) · Aprovador indicado (160) · **"Está no plano anual de investimentos?"** (Não informado, Sim, Não).
- Seção **"Dados comerciais"**: Fornecedor sugerido (250, largura total) · **CNPJ do fornecedor** (com **badge** ao lado: verde "✓ Fornecedor já cadastrado: {nome}", âmbar "⚠ CNPJ já é Cliente, mas não está marcado como Fornecedor", azul "Fornecedor não cadastrado ainda"; consulta com debounce 500 ms ao completar 14 dígitos) · Condição de pagamento (placeholder "Ex.: 30 dias") · Número de cotações (inteiro, padrão 0).
- **Campos específicos por categoria (aparecem só quando aplicável):** *Licença — Renovação* → "Data de expiração da licença" (date); *Hospedagem* ou *Locação* → "Demanda essencial?" (Não informado/Sim/Não); *Publicidade e Propaganda* → "Tipo de publicidade" (Mídia impressa, Mídia digital, Rádio/TV, Eventos, Brindes promocionais, Outro).

*Seção "Descrição e justificativa" (todas as categorias):* **Justificativa de negócio*** (textarea 110px, 3000, placeholder "Explique por que esta solicitação é necessária.") · Observações (3000, "Informações complementares, especificações ou detalhes importantes.") · *(não-fornecedor)* Especificação técnica/Escopo (3000, "Detalhes técnicos, escopo, requisitos da contratação...") · *(não-fornecedor)* **Anexos** — botão ghost "📎 Anexar arquivo" (múltiplos), cada arquivo vira **chip removível** (pílula azul-clara com ✕).

**Rodapé do form:** legenda "* Campos obrigatórios." · botões **"Abrir chamado"** (primário; vira "Cadastrar fornecedor") e **"Limpar"** (ghost, com `confirm("Limpar todos os campos preenchidos?")`) · banner de mensagem · linha final: "Fluxo: abertura → triagem → cotação → aprovação → compra → recebimento → fechamento."

**Envio — estados e mensagens (microcopy real):**
- Sem categoria: "Selecione o tipo de solicitação."
- Sem itens: "Inclua ao menos um item ou serviço na solicitação."
- Item sem catálogo e sem check: "Selecione um item do catálogo para cada linha, ou marque \"Compra sem cadastro\" se o item não estiver cadastrado."
- Enviando: botão com spinner "Abrindo chamado..." / "Cadastrando fornecedor..." + banner info "Validando e registrando sua requisição de compras…" / "Validando e cadastrando o fornecedor…"
- **Sucesso RC:** modal com selo verde **"Requisição de compras criada com sucesso"**, título "Resumo da análise", parágrafo com `resumo_para_comprador`, lista (Categoria · Aprovação necessária · ⚠ itens sem cadastro), e texto pequeno "RC: {códigos}\nChamado: {ref}" (+ "A requisição já havia sido processada; nenhum registro duplicado foi criado." se duplicada).
- **Sucesso fornecedor:** banner verde "Fornecedor cadastrado com sucesso.\nCódigo do cliente: {n}" ou "Fornecedor já cadastrado.…".
- **Rejeitado pela IA (`invalido`):** modal com selo vermelho **"Não foi possível abrir"**, título "O que corrigir", lista `item: motivo` + "Informe também: {perguntas}". No banner (versão inline): "**A IA revisou e ainda não liberou esta solicitação.** Nada foi criado — ajuste os pontos abaixo e envie novamente."
- **Erro de rede:** "Não foi possível concluir: {erro}\nVocê pode tentar novamente; o sistema impedirá duplicidade." (usa chave de idempotência).
- Após a MIA preencher: banner ok "MIA preencheu o formulário — revise e clique em Abrir chamado."

**MIA (fluxo):** clique no 🐱 abre painel; 1ª mensagem do bot: "Oi! Sou a MIA 🐱 Me conta o que você precisa comprar — vou te ajudar com perguntas simples." Usuário escreve (Enter envia) → bot faz perguntas (`tipo: pergunta`) **ou** devolve `preenchido` (mostra resumo, fecha o painel após 0,9 s e preenche: categoria, 1º item, qtd, unidade, valor, urgência, data, centro de custo, justificativa). Erro: "Ops, não consegui responder agora. Tente de novo."

**Sessão:** token de contexto renovado a cada 20 min; chave de idempotência por envio, regenerada ao limpar.

**Erro de acesso (página de erro):** cartão branco centralizado `max-width:720px` sobre `#EEF2FB`: "Solicitação de Compras" + mensagem, ex.: "Não existe um solicitante ativo com o mesmo e-mail do operador ({email}). Cadastre ou vincule o solicitante para usar este formulário."

---

### 6.2 S2 — Classificação e Aprovação por Alçada · 8162 (tela padrão)

**Topbar (só standalone):** chip escuro `#060E28` com logo Desk Manager branco (altura 20px) · divisor · "Central de Compras · Classificação e Alçadas" · espaçador · selo `● RC_Compras`.

**Cabeçalho:** eyebrow `IAGENTICS · DESK MANAGER` · **H1 "Classificação e Aprovação por Alçada"** · parágrafo "Análise automática das requisições abertas na Tables RC_Compras: categorização, sugestão de fornecedores e enquadramento na alçada de aprovação, com trilha de escalonamento e registro da decisão."

**Card "Requisições abertas"** (contador "N registros" / "X de N registros"), linha Fonte, **filtros**: Buscar (placeholder "Chave, item, solicitante, centro de custo…", min 230px) · Urgência (Todas + valores) · Centro de custo (Todos) · Status (Todos; **exclui** aprovado/reprovado) · botão **Limpar**.

**Tabela** (colunas e larguras): *(checkbox 34px)* Chave · Item (15–17%) · Qtd (centro, 6%) · Urgência (chip) · Valor estimado (direita, `R$ 1.234,00`) · Centro de custo · Solicitante · Status (badge) · **Classificação** (badge com a categoria da IA; verde se recomenda aprovar, vermelho se reprovar, âmbar com ressalvas; "Sem análise" cinza) · ação (118px).
- **Ação:** botão **"Ver análise"** (linha, secundário) se houver análise; senão "—". *(Não há mais "Classificar/Reclassificar" aqui: a IA roda **só na abertura da RC**; decisão explícita de produto.)*
- **Só lista RCs em aberto** (aprovadas/reprovadas somem da tabela após decidir).
- **Vazio:** "Nenhuma requisição encontrada para os filtros aplicados."
- **Mobile <900px:** vira cartões (ver 4.5).

**Modal "Relatório de Classificação — Registro {chave}"** (eyebrow + título; fecha com Esc/fora/×). Corpo:
1. **Cabeçalho do relatório:** título "Registro {chave}" + sub "Classificação automática · Agente de Compras" + **badge**: "Aguardando aprovação por alçada" (âmbar) ou "Inválida — devolvida ao solicitante" (vermelho).
2. *(se inválida)* callout vermelho "Motivo da invalidez".
3. **Grid de informações:** Categoria (· subcategoria) · Urgência avaliada (chip) · Valor estimado · Comprador sugerido · **Dentro da alçada** (badge verde "Sim" / âmbar "Não — escalar") · Nível de aprovação.
4. **Callout de recomendação** (verde "Recomenda aprovar" · âmbar "Aprovar com ressalvas" · vermelho "Recomenda reprovar") com justificativa.
5. Seções com título azul (ponto azul + MAIÚSCULAS): **Cadeia de escalonamento** (nós em caixas com setas →), **Fornecedores sugeridos** (lista), **Condições sugeridas**, **Riscos identificados** (itens vermelhos), **Pendências para o comprador**, **Resumo para o comprador**, **Aprovador responsável** (nome, e-mail em azul, "{time} · notificado por e-mail via integração Desk Manager").
6. **Barra de decisão** (só se válida): input **"Nome do aprovador"** · input **"Motivo / observacao (obrigatorio ao reprovar)"** · botão verde **Aprovar** · botão outline vermelho **Reprovar**; área de retorno abaixo.

**Validações/erros:** "Informe o nome do aprovador." · "Informe o motivo da reprovacao." · durante envio "enviando decisão ao Maestro…" (texto âmbar) e botões desabilitados · erro do servidor em banner vermelho dispensável · sucesso: fecha modal, remove card, atualiza tabela.
**Efeito de negócio:** Aprovar dispara e-mail (SMTP) ao solicitante e cria a RFQ automaticamente (aparece em S3); sem SMTP, usa notificação interna Desk.

---

### 6.3 S3 — Central de Compras · Cotações RFQ · 8195

**Topbar sticky** (translúcida com blur): chip escuro com logo · título em negrito **"Central de Compras · Cotações RFQ"** · à direita **[Templates de e-mail]** (ghost mini) · **[Configurações]** (ghost mini) · **[Atualizar]** (secundário mini).

**Card "Requisições aprovadas sem RFQ"** *(só aparece se houver)*: texto "RCs aprovadas na alçada que ainda não entraram em cotação. Normalmente a RFQ é criada automaticamente na aprovação — use isto para regularizar pendências." Cada linha: **{RC} — {item}** + meta (Qtd · valor · solicitante) + botão **Gerar RFQ**. Toasts: "RFQ {código} gerada." / "RFQ já existia para esta RC." / "Falha: …".

**Card "Cotações (RFQs)":** sub "Fonte: tables RFQ_Compras, RFQ_Fornecedores, RFQ_Propostas e OC_Compras — dados ao vivo." · filtros: busca (placeholder "Buscar por RFQ, RC, item ou solicitante…") + select "Todos os status" · **grid de cards** `auto-fill minmax(310px,1fr)`.
**Card de RFQ:** linha 1 = código (cinza) + chip de status + (se houver) chip da OC · linha 2 = **item** (truncado) · meta: "Qtd N", valor `R$`, badge "**Fornecedores respondidos/convidados**", badge "**Propostas N**". Vazio: "Nenhuma RFQ encontrada." Carregando: "Carregando cotações…".
**Mapeamento de cor do chip de status:** verde = aprovad*/vencedora/enviada ao ERP/respondido · vermelho = erro/não selecionada · âmbar = aguardando/convidado/gerada/recomendada · azul = demais.

**Dossiê (overlay `max-width:960px`):** cabeçalho: **código da RFQ** (H2 19px) + meta (RC · solicitante) + **chip de status** + fechar. Logo abaixo o **stepper** (5 etapas) e as **6 abas**. Enquanto carrega: "Carregando…" em cada aba.

**Aba Resumo:** `dl.kv` com Item · Quantidade · Valor estimado · Urgência · Necessário até · Aprovador; callout: "Fluxo: convide fornecedores, acompanhe as propostas, gere o mapa comparativo, aprove a cotação vencedora e envie a OC ao ERP."

**Aba Fornecedores:**
- **"Buscar fornecedor com IA"** (label 11px): input (placeholder `Palavras simples: ex. 'papelaria com entrega rápida'`, Enter busca) + **[Buscar]** + **[Sugestão automática]** (ghost).
- **Resultado de sugestões:** título; cada item = checkbox + **nome** (negrito) + badge do tipo (ex.: cliente/mercado) + chip âmbar **"⚠ Verificar RC"** (quando `compativel_rc=false`, com tooltip) + e-mail (ou "(sem e-mail — informe ao convidar manualmente)") + motivo. Aviso geral em callout "⚠ …". Rodapé: **Template:** [select] + **[Convidar selecionados]**. Regras: "Selecione ao menos um fornecedor." · "Fornecedor sem e-mail: convide manualmente informando o e-mail." · resumo "{n} de {m} convites enviados."
- **"Convidados"** + link/botão ghost "Gerenciar templates de e-mail". Vazio: "Nenhum fornecedor convidado ainda." Cada linha: **nome** + badge do tipo · e-mail · meta (Convite: data · Resposta: data · Lembretes: n) · **chip de status** · **[Enviar lembrete]** (se não respondeu). Toasts: "Lembrete enviado." / "Falha no lembrete: …".
- **"Convidar manualmente":** Nome do fornecedor (80) · E-mail (120) · Motivo (opcional, 200) · **Template:** [select: "Padrão do sistema" + templates ativos] · **[Convidar]**. Validação: "Informe nome e e-mail válidos." Sucesso: "Convite enviado para {email}."

**Aba Propostas & Mapa:**
- **Faixa da RFQ** (Item · Quantidade · Valor estimado · Urgência) + **Barra de regras ativas** (⚙ Mínimo de cotações "N proposta(s)" + chip âmbar "x/N" se não atingido · 📦 Prazo máx. de entrega "N dias"/"Sem limite" · 💳 Pagamento aceito "30, 60 dias"/"Sem restrição").
- **[Gerar mapa comparativo (IA)]** (secundário mini; só se houver proposta e RFQ não aprovada; loading "Analisando propostas…").
- **Tabela do mapa** (Fornecedor ⭐ recomendado + chips "⚠ Prazo" / "⚠ Pagamento" · Preço + badge de score · Prazo "Nd" + score · Condições + score · **Score** final). Linha recomendada em fundo quase branco-verde e peso 600; não conforme em fundo âmbar. Abaixo, callout: "**Recomendação:** {fornecedor}. {parecer}" + "**Riscos:** …".
- **Um cartão por fornecedor convidado (`prop-card`):** borda; **vencedora** = borda/fundo verde; **não conforme** = borda/fundo âmbar; **pendente** = `opacity .85`. Cabeçalho: nome · badge do tipo · chip azul "⭐ Recomendada" · chip de estágio (**"⏳ Aguardando resposta"** / **"✓ Vencedora"** / "Não selecionada" / status) · chips "⚠ Prazo"/"⚠ Pagamento".
  Corpo com proposta: **preço em 18px negrito** · "Prazo: N dias" · condição · observações · **caixa de anexos** ("📎 Anexos (n)" + links em pílulas brancas) · se vencedora: callout "**Fechado em:** R$ … · Economia: R$ … (x%) · **Motivo:** …". Sem proposta: e-mail, data do convite, lembretes e "Ainda não recebemos retorno deste fornecedor."
  **Botões do cartão:** [Enviar lembrete] (se pendente) · [🕑 Ver histórico (n)] · [✉ Negociar por e-mail] · [**✓ Aprovar esta proposta (recomendada)** — verde] ou [Aprovar esta proposta — ghost] · [🧠 Insights (IA)].
  - **Histórico do fornecedor** (expansível): timeline mini ou "Nenhum evento para este fornecedor."
  - **Caixa "Negociar por e-mail"** (expansível, fundo cinza): Template [select "— Usar template —"] · Assunto (pré-preenchido "Re: Cotação {RFQ} - {fornecedor}", 150) · Mensagem (textarea 3 linhas, 2000, placeholder "Escreva a mensagem de negociação para o fornecedor...") · Anexo opcional (≤3 MB; desabilitado se não houver proposta, com aviso) · nota "O link de acesso ao Portal do Fornecedor é sempre incluído automaticamente no e-mail." · [Salvar como template] (usa `prompt`) + [Enviar e-mail]. Erros: "Preencha assunto e mensagem." · "Anexo acima de 3 MB." · "Este fornecedor não tem convite vinculado — não é possível enviar."
  - **Caixa "Aprovar"** (expansível): Nome do aprovador (60) · **Valor negociado (R$)** (pré-preenchido com o preço; **preview ao vivo**: "Economia até agora: R$ … (x%)" — verde se > 0, vermelho se < 0) · Motivo da aprovação (500, "Por que esta proposta foi escolhida?") · **[Confirmar aprovação e fechar negociação]** (verde). Erros: "Informe o nome do aprovador." · "Informe o motivo da aprovação." · se mínimo de cotações não atingido → `confirm("… Deseja aprovar mesmo assim?")` e reenvia com `forcar`.
  - Sucesso: toast "Cotação aprovada — fornecedor X. Economia: R$ … (x%)" e vai para a aba **OC / ERP**.

**Aba OC / ERP:** três estados —
1. **Sem aprovação:** vazio "A OC é liberada após a aprovação de uma cotação vencedora na aba Propostas."
2. **Aprovada sem OC:** vazio "Cotação aprovada. Empacote a OC para consolidar RC + RFQ + proposta vencedora." + input "Nome do responsável" (60) + **[Empacotar OC]**.
3. **OC existente:** `dl.kv` (OC · Status · Fornecedor · Valor · Gerada em · Enviada ao ERP) · callout "Retorno ERP: …" · **[Enviar ao ERP]** (se ainda não enviada) · `<details>` **"Payload da OC (JSON enviado ao ERP)"** em `<pre>` cinza.

**Aba Histórico:** timeline vertical (data · tipo em negrito cinza / detalhe — quem). Vazio: "Sem eventos registrados."

**Aba Insights (IA):** callout explicativo "A IA analisa o histórico de e-mails de negociação e respostas trocados com cada fornecedor nesta RFQ e sugere próximos passos. Gere sob demanda — não consome nada até você clicar." + uma linha por fornecedor com **[Gerar Insights (IA)]**. Resultado: callout **Resumo** · **Sinais identificados** (lista) · **Próxima ação recomendada** · **Faixa de valor sugerida** (R$ min a máx — justificativa) · chip **"Risco: alto/médio/baixo"** (vermelho/âmbar/verde) + motivo · callout **"Rascunho de próxima mensagem (IA)"** (assunto + texto) com [Copiar rascunho] e link "Ir para Propostas & Mapa para enviar" · rodapé "Baseado em N evento(s) do histórico. A IA não tem acesso a respostas recebidas por e-mail fora do portal…". Vazio: "Ainda não há e-mails de negociação nem resposta deste fornecedor para analisar. Envie uma mensagem em \"Negociar por e-mail\"…".

**Overlay "Templates de e-mail" (`640px`):** lista de templates (nome + badge categoria + chip "inativo" + assunto; [Editar] ghost, [Excluir] danger com `confirm("Excluir este template?")`); formulário **"Novo template"/"Editar: {nome}"**: Nome (60) · Categoria (40, placeholder "Geral") · Assunto (150) · Corpo (HTML simples, textarea, 4000) · nota "Placeholders: {fornecedor} {item} {qtd} {rfq} {prazo} {link}. O botão do portal é incluído automaticamente." · [Salvar template] [Limpar]. Vazio: "Nenhum template cadastrado."

**Overlay "Configurações de RFQ" (`640px`):** Conta de e-mail de envio (Id_uso) [select; vazio: "(cadastre em Email_Configurações)"] · Prazo de resposta (dias) · **Pesos** Preço/Prazo/Condições (%, 3 colunas; padrão 50/30/20) · Mínimo de cotações · FUP intervalo (dias, padrão 2) · FUP máx. lembretes (padrão 3) · Instruções adicionais para o mapa (IA) (600) · **seção "Regras de negócio"** ("Critérios que a IA usa para marcar propostas como conformes ou não…"): Prazo máximo de entrega aceitável (dias; placeholder "Sem limite" + nota) · **Prazos de pagamento aceitos** (chips 30/60/90 + "Outro prazo (dias)" + [Adicionar]; nota "Deixe todos desmarcados para não restringir…") · Regras de aceite adicionais (600) · **seção "Integração ERP"**: Endpoint ERP (URL; vazio = aguardar integração) · Authorization do ERP (opcional) · [Salvar configurações]. Validação: "Os pesos do mapa precisam somar mais que zero." (**não exige somar 100**).

**Atalhos:** `Esc` fecha Dossiê/Templates/Configurações.

---

### 6.4 S4 — Spend Analysis · 8197

**Topbar:** logo · "Central de Compras · Spend Analysis" · selo `● PedidosCompra`. **Cabeçalho:** eyebrow + **H1 "Spend Analysis"** + "Consolidação dos pedidos de compra da tabela PedidosCompra: gasto por categoria, concentração por fornecedor e leitura de oportunidades e riscos para a próxima negociação."

**Aviso de demonstração** (âmbar) se a API não responder: "**Modo demonstração.** O endpoint `api/tabela/pedidos` não respondeu — a tela está exibindo dados de exemplo. Ao publicar no Desk Manager, os dados reais entram sozinhos." ⚠ **Estado real hoje:** a tela cai em modo demo (14 pedidos fictícios PC-4101…PC-4114, fornecedores e categorias inventados).

**KPIs (4 cards, grid `auto-fit minmax(180px,1fr)`):** **Gasto total** (destaque azul, formato curto "R$ 1,2 mi/mil", sub "N pedidos no período") · **Ticket médio** ("por pedido de compra") · **Categorias** (sub "maior: {nome}") · **Concentração** (% do maior fornecedor, sub nome).

**Card "Análise de gastos"** (rótulo de período "MM/AAAA — MM/AAAA"): linha Fonte · botão primário **[Gerar Spend Analysis]** + texto de carregamento "analisando gastos, concentração e TCO…". Resultado:
- `grid-info`: Gasto total · Pedidos · Período · Fornecedores.
- **Gasto por categoria:** tabela clicável (Categoria · Valor · Pedidos · **Participação** com barra + % · ›) com `tfoot` Total 100,0%. Clique abre modal de drill-down da categoria.
- **Top fornecedores** (até 6): mesma estrutura + badge âmbar **"concentração"** quando ≥ 40%.
- **Oportunidades de economia** (lista com bolinhas **verdes**) e **Riscos identificados** (bolinhas **vermelhas**) — vindos da IA ou **derivados localmente** (categoria ≥ 35% → acordo/contrato guarda-chuva; fornecedor com ≥ 3 pedidos → consolidar; compras pulverizadas < R$ 15 mil/pedido; dependência ≥ 40%; fornecedor único por categoria; base < 4 fornecedores).
- **Relatório executivo:** caixa cinza com texto corrido, ou (sem IA) "Análise textual gerada pela IA. Disponível quando o endpoint api/spend-analysis estiver ativo — os números acima já são calculados localmente."

**Card "Pedidos de compra"** (contador): sub "Clique em um pedido para abrir o detalhamento" · filtros Buscar ("Pedido, fornecedor, categoria…") / Categoria / Fornecedor / Limpar · tabela (Pedido · Data `dd/mm/aaaa` · Categoria · Fornecedor · Valor · ›) ordenada da mais recente; `tfoot` "Subtotal (N)". Vazio: "Nenhum pedido encontrado para os filtros aplicados."
**Modal "Detalhamento — Registro":** `grid-info` (Pedido · Data · Categoria · Fornecedor · Valor · Peso no gasto total) + seção **"Contexto do fornecedor"** (2 bullets com totais e %) + tabela **"Demais pedidos deste fornecedor"** (linha do pedido atual em azul 5%) + total.

---

### 6.5 S5 — Configuração de Compras (Alçada & RFQ) · 8276

**Layout próprio:** **sidebar interna 270px** (logo Desk Manager + navegação âncora com *scroll-spy*) + coluna principal com topbar 70px + conteúdo + **barra de salvar fixa no rodapé**.

**Sidebar interna:** label "ROBÔ DE ALÇADA" · itens **01 Alçada de Aprovação · 02 Auto-aprovação de RC · 03 Responsáveis & Escalonamento · 04 Notificação por Email · 05 Cotação (RFQ) · 06 Master Data** · rodapé "deskmanager.com.br / Orquestramos serviços. Inteligência em movimento." Item ativo: fundo `--cinza`, texto `--azul`, peso 600 (atualiza ao rolar). Some < 1100px.

**Topbar:** breadcrumb "[logo] Configurações de Compras · **Alçada & RFQ**" + **pílula de estado** (Carregando… / Não salvo / Salvo / erro).

**Hero:** kick "MÓDULO DE COMPRAS × DESK MANAGER" · H1 "Configuração de Alçada,\nAprovação de RC e Cotação (RFQ)" · parágrafo longo · **4 tags**: "Requisição de Compra (RC)", "Cotação (RFQ)", "Fluxo de aprovação", "Regras aplicadas em tempo real".

**Seções (cada uma: eyebrow "NN + Título", H2, descrição, cards):**
- **01 · "Regras de aprovação de RC"** — dois cards com switch: **Aprovação por Categoria** (tabela Categoria / Valor-limite `R$` / Aprovador padrão + "+ Adicionar categoria"; texto lista as 6 categorias do classificador) e **Aprovação por Equipe de Compras Responsável** (Equipe / Aprovador responsável + "+ Adicionar equipe").
- **02 · "Regra de auto-aprovação"** — card com switch "Auto-aprovação ativa" ("Desligue para exigir aprovação humana em 100% das RCs."): campo **Valor-limite** (`R$`, hint "RCs com valor igual ou abaixo deste montante são aprovadas automaticamente.") + **chips** das 6 categorias (**TI e Tecnologia · Facilities e Infraestrutura · Administrativo e Escritorio · Marketing e Eventos · RH e Treinamento · Operacoes e Logistica**).
- **03 · "Quem aprova o quê, e quando escalar"** — card **Responsáveis por aprovação** (sem switch: "Esta lista é sempre usada na classificação"): tabela Nome / Cargo / Categoria-Equipe / Alçada máxima `R$` / Escalar para + "+ Adicionar responsável"; card **Escalonamento por valor** (switch): Valor mínimo para escalar (hint "Acima deste valor, a RC exige aprovação de um superior.") e Valor máximo por alçada (hint "Acima deste valor, exige aprovação de diretoria/board.").
- **04 · "Configuração de SMTP"** — texto longo (Id_uso = RC_SMTP; fallback para notificação interna). Grid: Servidor SMTP (host) · Porta (587) · Segurança (TLS/SSL/Nenhum) · Usuário · **Senha** (password; placeholder "senha salva — preencha só para alterar" quando já existe, senão "••••••••") · Remetente (From) · botão **[Enviar e-mail de teste]**.
- **05 · "Configuração de Cotação de Fornecedores"** — texto; grid: Conta de e-mail · Prazo de resposta (7) · Mínimo de cotações (1) · **Pesos** preço/prazo/condições (50/30/20) · FUP intervalo (2) · FUP máx. (3) · Prazo máximo de entrega aceito · Prazos de pagamento aceitos (texto, "Ex: 30, 60, 90") · Regras de aceite automático (textarea) · Instruções adicionais para o Mapa Comparativo (IA) (textarea) · **[Salvar configurações de RFQ]** + info de estado (**salvamento separado do resto**).
- **06 · "Cadastro de Materiais e Serviços (Master Data)"** — cards: **Status atual** (texto dinâmico) · **Subir planilha (CSV ou XLSX)** (instrução; [Baixar modelo (CSV)] [Escolher arquivo…] + nome "Nenhum arquivo selecionado." + [Enviar planilha] (desabilitado sem arquivo) + área de **falhas** por linha) · **Sincronização automática via ERP** (Endpoint URL; Authorization "Deixe em branco para manter a atual"; **Mapeamento de campos (JSON)** placeholder `{"MATNR":"codigo","MAKTX":"descricao"}`; lista dos campos internos: codigo, descricao, categoria, subcategoria, unidade, preco_referencia, moeda, fornecedor_padrao, ncm, conta_contabil, ativo, palavras_chave; [Salvar configuração] [Sincronizar agora]).

**Barra de salvar (sticky, translúcida):** texto à esquerda ("Carregando configuração…" / "Alterações não salvas") · **[Descartar alterações]** (secundário) · **[Salvar configurações]** (primário).
**Comportamentos-chave:** qualquer edição marca "Não salvo"; blocos desligados ficam esmaecidos e desabilitados; linhas de tabela adicionadas dinamicamente com "×"; senha nunca é reexibida; toast "Configurações salvas." (verde) / erro (vermelho).

---

### 6.6 S6 — Portal do Fornecedor · 8474

**Topbar branca:** quadradinho azul 26px (logo provisório) + **"Central de Compras · Portal do Fornecedor"** (15px negrito). Container `680px` centralizado, fundo `#EEF2FB`.

**Estados da página:**
1. **Carregando:** card centralizado "Carregando seu convite de cotação…"
2. **Erro:** card centralizado, H1 **"Não foi possível abrir o convite"** + texto: "Link inválido: token de acesso ausente. Use o link recebido por e-mail." / "Convite não encontrado." / "Erro ao carregar: …".
3. **App:**
   - **Card 1:** H1 **"Cotação {RFQ}"** · "Olá, **{fornecedor}**. Você foi convidado a apresentar proposta para o item abaixo." · **badge** ("Aguardando sua proposta" âmbar → "Proposta enviada em AAAA-MM-DD HH:MM" verde) · `dl` (grid 38%/1fr): Item · Quantidade · Urgência · Necessário até · Responder até.
   - **Card 2:** H1 (17px) **"Enviar proposta"** (vira **"Atualizar proposta"**) · sub "Preencha os dados da sua cotação. Você pode atualizar a proposta até o encerramento." (vira "Sua proposta já foi registrada. Se precisar, ajuste os dados e reenvie.").
     Campos (grid 2 colunas < 540px → 1): **Preço cheio, com impostos (R$)*** (`number` mín 0,01) · Preço net, sem impostos (R$) — opcional · **Moeda** (R$ Real (BRL) / US$ Dólar (USD) / € Euro (EUR)) · **Prazo de entrega (dias)*** · **Unidade cotada** (UN, Serviço, Licença, Mensalidade, Diária, Hora, Kg, Caixa, Outro) · **Condição de pagamento*** (placeholder "Ex.: 30 dias após entrega", 120) · Observações — opcional (800, "Garantia, frete, validade da proposta…") · **campos extras dinâmicos** configuráveis por cliente (tipo texto/número/data; rótulo + " *" ou " (opcional)") · **Anexo da cotação** — "opcional — PDF ou imagem, até 3 MB" (aceita .pdf .png .jpg .jpeg .xlsx .xls .doc .docx).
     Botão **largura total** azul `#0062FF`, 15px peso 700: "Enviar proposta" / "Atualizar proposta".
     **Mensagens inline:** "Informe um preço válido." · "Informe o prazo de entrega em dias." · "Informe a condição de pagamento." · "Preencha o campo: {label}" · "Anexo acima de 3 MB." · "Enviando proposta…" · **"Proposta enviada com sucesso!"** / "Proposta atualizada com sucesso!" (+ " Anexo recebido." / " (falha no anexo — reenvie se necessário)") · "Falha ao enviar. Tente novamente."
   - **Rodapé:** "Central de Compras · IAgentics — powered by Desk Manager".
**Regras:** fornecedor pode reenviar (atualiza, não duplica); não vê nada do painel interno nem de outros fornecedores; sem login (token na URL `?t=`).

---

### 6.7 S7 — Torre de Controle · 8704 *(a mais rudimentar)*
Fundo `#F4F6FB`, Arial, padding 24px. **H1** "Torre de Controle - Nexo (RC → Alcada → RFQ → OC)". **4 cards** planos (rótulo 12px cinza + número 26px azul `#0062FF`): **RCs · RFQs · OCs · Casos criticos**. **Tabela "Casos criticos"**: Tipo · Chave · Detalhe (thead `#EEF1F8`). Estados: "Carregando..." / "Erro ao carregar dados." **Sem filtros, sem drill-down, sem gráficos, sem tema.** É o maior candidato a redesenho completo.

### 6.8 S8 — Catálogo de Materiais · 8653
Sem UI própria no Maestro (só API: buscar, importar, sincronizar). A **UI de gestão está em S5 §06** e o **autocomplete de itens em S1**. Campos do catálogo (colunas da Table 17): código · descrição · categoria · subcategoria · unidade · preço de referência · moeda · fornecedor padrão · NCM · conta contábil · ativo · palavras-chave. Categorias válidas: as 6 do classificador; unidades: UN, Serviço, Licença, Mensalidade, Diária, Hora, Kg, Caixa, Outro.

---

## 7. E-mails transacionais (E1–E6)

Padrão único: corpo `max-width:560px` (620 na OC, 640 no SLA), centralizado, fundo do e-mail claro, cartão branco raio 12px. **Cabeçalho `#060E28`** (padding `18–20px 26–28px`) com **H2 branco** (18–19px) e sublinha **"Central de Compras - IAgentics"** (ou "- Nexo") em `#0062FF` 12px negrito. Corpo padding `22–24px 26–28px`, texto `#333` 14px. Cartões internos `#F7F9FE` raio 8px. Botão CTA centralizado (link). Rodapé pequeno `#888` 12px com "Se o botão não funcionar, copie e cole: {link}".

| # | E-mail | Assunto/H2 | Conteúdo |
|---|---|---|---|
| E1 | **Convite de cotação** (8451) | "Solicitacao de Cotacao" | "Olá, **{fornecedor}**! Você foi convidado a apresentar cotação para a requisição **{item}**. Responda até **{prazo}**." + "Registre sua proposta (preço, prazo, condições e anexo) no portal seguro abaixo. O link é pessoal e intransferível." + botão + caixa "Para falar com o comprador, basta responder a este e-mail." *(esta linha foi adicionada em 2026-09-28, IAG-180)* |
| E2 | **Lembrete (FUP)** (8495) | "Lembrete de Cotacao" | "Lembrete: a cotação **{rfq}** ({item}, qtd {qtd}) ainda aguarda sua resposta." + botão + link direto |
| E3 | **Negociação** (8495) | "Mensagem sobre a cotacao {rfq}" | Mensagem livre do comprador + botão do portal + mesma caixa "responda a este e-mail" |
| E4 | **Ordem de Compra** (8495) | "Ordem de Compra {oc}" (sub "- Nexo") | "Segue a Ordem de Compra aprovada, referente a RFQ **{rfq}**" + **tabela** de itens (fundo `#F7F9FD`) + "Condição de pagamento: **{x}**" + "Por favor confirme o aceite desta Ordem de Compra clicando no botão abaixo:" + botão |
| E5 | **RC aprovada / reprovada** (8162) | "Requisicao Aprovada" / "…Reprovada" | "Sua requisição de compra foi **aprovada** (verde `#0A7A2F`) pelo aprovador **{nome}**." + tabela de dados; nota "Esta notificação foi enviada pelo canal interno do Desk Manager (sem SMTP configurado)." quando cai no fallback |
| E6 | **SLA / escalonamento** (8162) | "Requisicoes paradas ha mais de {n} …" | Tabela de RCs paradas para o aprovador/superior |

> Nos e-mails os textos estão **sem acentos** em vários títulos (ex.: "Solicitacao de Cotacao", "Ola") — dívida de copy.

---

## 8. Estados, enums e regras de exibição (catálogo)

### 8.1 Status da RC (tabela RC_Compras)
Aberto · Pendente · Aprovado · Reprovado/Devolvido · Aguardando (aprovação) · Sem chamado · Erro chamado. **Cor do badge (S2):** contém "aprovado" (e não "reprovado") → verde · "reprovado"/"devolvido" → vermelho · "aguardando" → âmbar · resto → cinza (padrão "Aberto").
### 8.2 Urgência
Baixa (cinza) · Média (azul) · Alta (âmbar) · Crítica (vermelho).
### 8.3 Status de RFQ/Fornecedor/Proposta/OC
RFQ: (criada) → **Cotação Aprovada** → (OC) · Fornecedor: **Convidado → Respondido** · Proposta: **Recebida → Vencedora / Nao selecionada** · OC: **OC Gerada → Enviada ao ERP** (ou "Aguardando integração ERP") · Erro (vermelho).
### 8.4 Recomendação da IA (alçada)
`aprovar` (verde) · `aprovar_com_ressalvas` (âmbar, padrão) · `reprovar` (vermelho).
### 8.5 Conformidade da proposta
Prazo de entrega > máximo → chip "⚠ Prazo" · condição fora dos prazos aceitos → chip "⚠ Pagamento" · `conforme=false` → cartão âmbar · **só a recomendada E conforme E com mínimo atingido** ganha destaque verde no botão Aprovar.
### 8.6 Estados de carregamento/vazio/erro por tela
Cada lista tem: *carregando* ("Carregando cotações…", "Carregando…", "Carregando configuração…"), *vazio* (cinza centralizado em caixa `--cinza`: "Nenhuma RFQ encontrada.", "Nenhum fornecedor convidado ainda.", "Sem eventos registrados.", "Nenhum template cadastrado.", "Nenhuma requisição encontrada para os filtros aplicados.") e *erro* ("Erro ao carregar: …", banner vermelho dispensável, toast vermelho).

---

## 9. Fluxo ponta a ponta (jornada) e onde cada tela entra

1. **Solicitante** abre RC (S1) → IA valida; se rejeitar, modal "O que corrigir"; se aceitar, modal "Resumo da análise" e RC entra em `RC_Compras`.
2. **Operador** vê a RC em S2 → abre "Ver análise" → **Aprova/Reprova** (nome + motivo) → e-mail E5.
3. Aprovada ⇒ **RFQ criada** e aparece em S3 (ou em "Requisições aprovadas sem RFQ" para regularizar).
4. Em S3 → Dossiê → **Fornecedores**: sugestão IA / busca IA / manual → **Convidar** (E1).
5. **Fornecedor** recebe E1 → S6 → envia proposta (anexo opcional).
6. Operador → **Propostas & Mapa** → gera mapa (IA) → negocia (E3) / lembra (E2) → **Aprova** (valor negociado + motivo; regra do mínimo de cotações).
7. **OC / ERP** → Empacotar OC → **Enviar ao ERP** (E4 para o fornecedor confirmar aceite).
8. **Histórico** e **Insights** acompanham; **S4 Spend** e **S7 Torre** dão visão gerencial; **S5** governa regras.

**Automatismos existentes:** RFQ criada automaticamente na aprovação; FUP automático por Cron (intervalo/máx. configuráveis); escalonamento por SLA (E6); auto-aprovação por valor/categoria.
**Ainda manual (lacuna):** aprovação de cotação sempre por clique humano; captura de resposta de fornecedor por e-mail (IAG-180 fase 2) ainda não grava na Timeline; negociação automática (Maestro 8557) é um stub.

---

## 10. Inconsistências e dívidas de UX encontradas (fatos, não opinião)

1. **Quatro sistemas visuais** (Seção 3.1): fonte, azul primário, raio e sombra diferem entre S1, S6, S7 e o resto. S1 usa `#1657D0`; S6 Segoe UI e logo genérico; S7 Arial.
2. **`--err` `#D92D20` (S3) ≠ `--open` `#E5484D` (S2/S5)**; `--warn` `#B9770E` (S3) ≠ `#C98A00`; `--faint` `#8B96A8` ≠ `#99A1AF`.
3. **Ícones = emoji**; renderização varia por sistema operacional. No stepper de S3 o passo concluído mostra **"?"** literal (bug de encoding no código: `var icone=e.done?'?':(i+1)` — deveria ser ✓).
4. **Diálogos nativos** `confirm()`/`prompt()` quebram o design system (limpar form, excluir template, aprovar sem mínimo, nome do template).
5. **Ação de aprovar sem confirmação explícita em S2** (botão direto após digitar o nome) e **sem identificação automática do aprovador** — o nome é **digitado à mão** (também em S3 e OC); poderia vir da sessão.
6. **Detalhes técnicos vazando para a UI:** linhas "Fonte: Tabela RC_Compras — Tables Maestro (Desk Manager)", selo `RC_Compras`/`PedidosCompra` na topbar, "Modo demonstração … endpoint api/tabela/pedidos", "Id_uso = RC_SMTP", nome de Tables em textos.
7. **S4 Spend Analysis está em modo demonstração** (dados fictícios) e ainda mostra o texto de aviso técnico.
8. **S7 Torre de Controle** é mínima, fora do padrão, sem interação; **não está na sidebar**.
9. **Sidebar da casca:** "Configuração de RC" fica **dentro do rodapé** (agrupada com link/slogan/build), e a numeração 00–04 mistura módulos com config; **não há item de Torre, Catálogo nem Templates**; não mostra usuário logado, ambiente ou notificações.
10. **Navegação em iframes** = sem deep-link, sem histórico do navegador, dois níveis de scroll, topbar duplicada (escondida por JS) e S5 tem **sidebar dentro do iframe** (sidebar dupla quando embutida — a interna some só <1100px).
11. **S5 tem dois botões de salvar concorrentes** (barra global e o de RFQ) e a mesma configuração de RFQ existe **duas vezes** (S3 overlay e S5 §05) com controles diferentes (chips vs texto livre para prazos de pagamento).
12. **Barra de decisão** (S2) usa placeholders sem acento ("Motivo / observacao (obrigatorio ao reprovar)", "Nome do aprovador") e mensagens sem acento ("Informe o motivo da reprovacao.").
13. **Acentuação inconsistente** também nos e-mails ("Solicitacao de Cotacao", "Ola") e em rótulos das categorias ("Administrativo e Escritorio", "Operacoes e Logistica").
14. **Formulário S1:** 3 níveis de rolagem (página + iframe + modais); campos de "Dados comerciais" (fornecedor sugerido, nº de cotações) misturados com solicitante; **anexos base64 no cliente** sem barra de progresso; sem indicador de passos; não há rascunho visível (existe a Table `Nexo_RC_Rascunhos`, mas nenhum botão "Salvar rascunho").
15. **S3:** tudo passa por um painel-modal gigante (960px) com 6 abas; sem tela cheia, sem comparação lado a lado real (o "mapa" é uma tabela + cartões); **sem ordenação/agrupamento** nos cards de RFQ (só busca e status); não há visão Kanban por etapa.
16. **Acessibilidade:** modais sem *focus trap*; `aria-modal` só em S2/S4; cores de chip com contraste baixo (ex.: `#99A1AF` sobre branco ≈ 2.6:1); ícones só em emoji sem `aria-label`; tabelas mobile dependem de CSS `data-l`; foco visível só em alguns componentes.
17. **Sem modo escuro**, sem estado "sem permissão", sem onboarding e sem *skeletons* (só texto "Carregando…").
18. **Textos longos e técnicos** em S5 (parágrafos de 60–70 palavras) — carga cognitiva alta.
19. **Idioma:** só pt-BR; sem i18n (a Desk suporta en/es).

---

## 11. Diretrizes de melhoria (para a versão nova no Figma Make)

> Regra de ouro: **manter 100% do escopo funcional, campos, regras e textos-chave** das seções 6–8; melhorar **apresentação, consistência e fluxo**.

1. **Um único design system** (dialeto A): Hanken Grotesk; primária `#0237FF`; tokens de estado únicos (ok/warn/erro/info) com **versões soft**; raios 8/12/16/24; escala de sombras `sm/md/lg`; escala tipográfica fechada (12/13/14/16/20/24/32); espaçamento base 4px. Aplicar a **S1, S6, S7 e e-mails**.
2. **Biblioteca de ícones de linha** (ex.: Lucide/Phosphor) em vez de emoji; a MIA ganha um **avatar/mascote vetorial** próprio (manter o roxo como cor de "IA": `#6B3FD0`, e usá-lo consistentemente em todo recurso de IA — Classificação, Sugestão de fornecedores, Mapa, Insights, Spend).
3. **Casca mais forte:** topbar com **usuário, ambiente, notificações e busca global**; sidebar agrupada (Operação · Cotação · Análise · Administração), com **contadores** (RCs a aprovar, RFQs com respostas novas, OCs pendentes) e **Torre de Controle** como home; colapsável; *breadcrumb* e **URL profunda** por tela (sem depender de iframe aninhado).
4. **Componentes reutilizáveis** listados na Seção 4, com estados (default/hover/foco/ativo/desabilitado/loading/erro) e variantes de tamanho.
5. **S1 — assistente em etapas** (Tipo → Itens → Detalhes → Revisar) com resumo lateral fixo (total estimado, aprovador previsto, SLA), **rascunho automático**, **MIA como painel lateral persistente** com sugestões clicáveis, upload por arrastar-e-soltar com progresso, validação inline por campo (não só no envio) e tela de sucesso com **próximos passos/linha do tempo** da RC.
6. **S2 — fila de aprovação**: lista + **painel lateral de detalhe** (em vez de modal), ações em lote, **decisão com confirmação e comentário obrigatório na reprovação**, aprovador vindo da sessão, indicadores de SLA (idade da RC), e visualização gráfica da **cadeia de escalonamento**.
7. **S3 — RFQ como pipeline**: **Kanban por etapa** (Fornecedores → Propostas → Aprovação → OC → ERP) além da lista; dossiê em **página** (não modal) com abas ou seções; **comparativo lado a lado** das propostas (colunas por fornecedor, linhas por critério, melhor valor destacado, pesos ajustáveis ao vivo); *heatmap* de score; **e-mails/templates com preview**; timeline unificada; ações destrutivas/irreversíveis com diálogo de confirmação próprio.
8. **S4 — dashboard real**: gráficos (barras por categoria, evolução mensal, Pareto de fornecedores, mapa de concentração), filtros globais de período, **saving realizado** (vem das aprovações), drill-down; remover texto técnico/demo.
9. **S5 — configurações em páginas por tema** (Alçada · Notificações · RFQ · Master Data), **um só modelo de salvar** (barra com estado + "desfazer"), *diff* do que mudou, **simulador de alçada** ("uma RC de R$ X em categoria Y seguiria por: …"), validação de pesos somando 100% com indicador visual, chips/steppers no lugar de campo texto para prazos.
10. **S6 — portal do fornecedor** com identidade de marca do comprador, **resumo claro do pedido** (item, qtd, prazo, regras aceitas), **checklist de conformidade** antes de enviar ("prazo ≤ X", "pagamento aceito"), pré-visualização/comparação com faixa esperada, confirmação com **comprovante**, upload com progresso e histórico de versões da proposta.
11. **Estados completos** para toda tela: *skeleton*, vazio ilustrado com CTA, erro com "tentar novamente", sem permissão, offline, sessão expirada.
12. **Acessibilidade WCAG AA:** contraste ≥ 4.5:1 (subir `--faint`), foco visível, ordem de tab, `aria-*` em modais/abas/switch, navegação por teclado (Esc, setas em abas), texto alternativo, alvos ≥ 40px, `prefers-reduced-motion`.
13. **Responsivo real** (mobile-first para S1, S2, S6): tabelas → cartões, ações fixas no rodapé, drawers.
14. **Modo escuro** e **i18n** (pt-BR, en, es) planejados nos tokens.
15. **Microcopy revisada** (acentos corretos, tom consistente, mensagens de erro acionáveis); remover jargão técnico ("Tables Maestro", "Id_uso", endpoint).
16. **E-mails** em template único responsivo (cabeçalho escuro `#060E28`, acento `#0237FF`, botão CTA sólido, rodapé com contato), com **versão texto** e resumo no topo (o que precisa ser feito + prazo).

---

## 12. Prompt-base sugerido para o Figma Make

> "Você é um designer de produto sênior. Recrie o **Nexo (comprAI) — Central de Compras Inteligente** (B2B, compras corporativas) como um **web app responsivo**. Use **exatamente** o escopo funcional, campos, ordem, regras e textos-chave descritos no documento anexo (seções 5 a 9). Aplique **um único design system** baseado em **Hanken Grotesk**, cor primária **#0237FF**, escuros **#060E28**, superfícies **#EEF2FB/#FFFFFF**, estados **ok #009B3A, alerta #C98A00, erro #E5484D, info #0062FF** (com versões soft), raios 8/12/16/24, sombras suaves em 3 níveis, ícones de linha, e a cor **#6B3FD0** exclusiva para funcionalidades de IA (MIA e sugestões). Público: **Solicitante**, **Comprador/Aprovador (Operador)** e **Fornecedor (externo)**. Entregue: (1) **Casca** com sidebar agrupada + topbar (busca, notificações, usuário) e **Torre de Controle** como home; (2) **Abertura de RC em etapas** com MIA; (3) **Fila de Alçada** com painel lateral e decisão; (4) **Central de RFQ** com Kanban + dossiê em página + **comparativo lado a lado de propostas**; (5) **Spend Analysis** com gráficos; (6) **Configurações** por temas com simulador de alçada; (7) **Portal do Fornecedor** mobile-first; (8) **template de e-mail** transacional. Inclua todos os estados (carregando, vazio, erro, sucesso, desabilitado, foco) e versões mobile e escura. Mantenha acessibilidade WCAG AA."

---

## 13. Apêndice — dados de referência

**Categorias do classificador (RC):** TI e Tecnologia · Facilities e Infraestrutura · Administrativo e Escritorio · Marketing e Eventos · RH e Treinamento · Operacoes e Logistica.
**Tipos de solicitação do formulário (IDs internos):** 7983 Cadastro de Fornecedor · 7988 Ativo · 7986 Brinde/Doação · 7985 Obra (material) · 7987 Uso e Consumo · 7992 Consultoria e Treinamento · 7994 Feira & Evento · 7984 Frete · 7982 Hospedagem · 7991 Licença — Aquisição · 7990 Licença — Renovação · 7995 Locação · 7996 Manutenção · 7989 Obra (serviço) · 7993 Publicidade e Propaganda.
**Pesos padrão do mapa:** preço 50 · prazo 30 · condições 20. **Padrões RFQ:** prazo de resposta 7 dias · mínimo 1 cotação · FUP a cada 2 dias, máx. 3. **Prazos de pagamento pré-definidos:** 30 · 60 · 90 dias (+ custom).
**Limites:** anexo ≤ 3 MB (fornecedor e negociação); descrições/justificativa ≤ 3000 caracteres; sessão do formulário renovada a cada 20 min.
**Tabelas (Desk Manager):** 1 RC_Compras · 4 Config e-mail · 5 Config alçada · 6 RFQ_Fornecedores · 7 RFQ_Propostas · 8 Config_RFQ · 9 RFQ_Templates · 10 RFQ_Timeline/FUP · 11 OC_Compras · 17 Catálogo · 20 Rascunhos · 21 Auditoria de alçada · 25 Snapshot de config · 26 RFQ_Compras (v2).

*Gerado em 2026-09-30 a partir do código vivo do ambiente. Reextrair sempre que as telas mudarem.*
