# -*- coding: utf-8 -*-
"""Gera a documentacao tecnica do Nexo em PDF (docs/nexo/tecnica/). Uso: python build.py
Fonte: inventario.json + analise.json (codigo publicado no iagentics, extraido por extrair.py/analisar.py)
+ textos de conteudo.py. Sem segredos."""
import os, re, json, html, datetime
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
import sys; sys.path.insert(0, AQUI)
from conteudo import MODULOS
SAIDA = r"C:\Users\Bueno\Documents\deskskills\docs\nexo\tecnica"
os.makedirs(SAIDA, exist_ok=True)
INV = json.load(open(os.path.join(AQUI, "inventario.json"), encoding="utf-8"))
AN = json.load(open(os.path.join(AQUI, "analise.json"), encoding="utf-8"))
LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
TMAP = {int(k): int(v) for k, v in LOG["mapa"]["tables"].items()}
MMAP = {k: v["chave_destino"] for k, v in LOG["mapa"]["maestros"].items()}
HOJE = datetime.date.today().strftime("%d/%m/%Y")
TABS = {int(k): v for k, v in INV["tables"].items()}

def fix(s):
    return (s or "").encode("latin-1", "ignore").decode("latin-1") if False else (s or "")

NOMES = {"8238": "NEXO (casca + formulário de RC)", "8286": "Formulário de Abertura de RC (template)", "8276": "Configurações RC",
         "8162": "Alçada de Requisições Agent", "8195": "RFQ Agent (Central de Cotações)", "8197": "Spend Analysis Agent",
         "8451": "RFQ – Sourcing de Fornecedores (IA)", "8474": "RFQ – Portal do Fornecedor", "8495": "RFQ – Operações de Cotação",
         "8557": "RFQ – Negociação Automática (IA) — vazio", "8653": "Catálogo de Materiais e Serviços", "8657": "Validação de Requisições (IA)",
         "8684": "MasterData – Conector ERP", "8704": "Torre de Controle / Sala de Comando", "8784": "Central de Compradores"}
AUTH = {"8238": "sessão do portal (`context_token`) ou ctx do operador", "8474": "token do convite", "8195": "identidade pelo ctx (visibilidade)",
        "8704": "master (ctx + perfil)", "8653": "—", "8657": "—", "8684": "—", "8162": "— (só endereço)", "8276": "— (só endereço)",
        "8451": "— (só endereço)", "8495": "— (só endereço)", "8197": "— (só endereço)"}
# acoes que a analise automatica nao alcanca (logica em blocos HTTP/IF com outro nome)
MANUAL = {
 ("8162", "Classificar"): {"le": [1, 5], "grava": [1], "ia": True, "obs": "grava a análise em Table 1 Campo54/55"},
 ("8162", "SLAEscalonar"): {"le": [1, 5], "grava": [21], "email": True, "eventos": ["Escalonamento_SLA"], "obs": "disparado pelo CRON_SLA_Alcada"},
 ("8276", "CarregarConfigAlcada"): {"le": [5]}, ("8276", "SalvarConfigAlcada"): {"le": [5], "grava": [5]},
 ("8276", "CarregarConfigRFQ"): {"le": [8]}, ("8276", "SalvarConfigRFQ"): {"le": [8], "grava": [8]},
 ("8276", "EnviarEmailTeste"): {"le": [4], "email": True}, ("8276", "Classificar"): {"le": [1, 5], "ia": True},
 ("8276", "MasterData"): {"chama": [8684], "obs": "repassa ao conector 8684"},
 ("8451", "Convidar Fornecedor"): {"le": [6, 8, 9, 25, 26], "grava": [6, 10], "email": True, "apis": ["Clientes", "Usuarios"], "obs": "cria Cliente/Solicitante do fornecedor; token em Table 6 Campo35"},
 ("8684", "sincronizar"): {"grava": [17, 2, 23, 22], "obs": "Table conforme o tipo (materiais/fornecedores/financeiro) + log na 22"},
 ("8657", "validar"): {"le": [18], "ia": True}, ("8657", "config"): {"le": [18], "grava": [18]},
 ("8238", "submit_rc"): {"le": [1, 5, 21], "grava": [1, 21], "ia": True, "apis": ["Usuarios", "ChamadosSuporte"], "chama": [8657], "obs": "abre 1 chamado por pacote; anexos na Table 1"},
 ("8238", "listar_aprovadores"): {"le": [21]},
 ("8495", "EnviarNegociacao"): {"email": True, "obs": "e-mail por HTTP_Email_Negociacao"}, ("8495", "EnviarPdfOC"): {"email": True, "obs": "e-mail por HTTP_Email_PdfOC"},
 ("8495", "FUPAutomatico"): {"email": True, "obs": "disparado pelo CRON_FUP_RFQ"},
}

# ---------------- markdown simples -> html
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    return t

def md(txt):
    out, lines, i = [], (txt or "").strip("\n").split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not re.match(r"^:?-{2,}", r[0] or "")]
            out.append("<table><tr>" + "".join("<th>%s</th>" % inline(c) for c in head) + "</tr>" +
                       "".join("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in body) + "</table>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m:
            n = len(m.group(1)) + 1; out.append("<h%d>%s</h%d>" % (n, inline(m.group(2)), n)); i += 1; continue
        if re.match(r"^\s*(-|\d+\))\s+", l):
            items = []
            while i < len(lines) and (re.match(r"^\s*(-|\d+\.|\d+\))\s+", lines[i]) or (lines[i].startswith("    ") and items)):
                ind = len(lines[i]) - len(lines[i].lstrip())
                items.append((ind, re.sub(r"^\s*(-|\d+\.|\d+\))\s+", "", lines[i]))); i += 1
            h, nivel = "", 0
            for ind, t in items:
                lv = 1 if ind >= 2 else 0
                while nivel < lv + 1: h += "<ul>"; nivel += 1
                while nivel > lv + 1: h += "</ul>"; nivel -= 1
                h += "<li>%s</li>" % inline(t)
            h += "</ul>" * nivel; out.append(h); continue
        if re.match(r"^\s*\d+\.\s+", l):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i])); i += 1
            out.append("<ol>" + "".join("<li>%s</li>" % inline(t) for t in items) + "</ol>"); continue
        if l.strip() == "": i += 1; continue
        para = [l]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(\||#|-\s|\d+[.)]\s)", lines[i]):
            para.append(lines[i]); i += 1
        out.append("<p>%s</p>" % inline(" ".join(para)))
    return "\n".join(out)

CSS = """
@page { size: A4; margin: 16mm 13mm 16mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.2px; color: #12203a; line-height: 1.45; }
h1 { font-size: 20px; color: #1638c9; margin: 0 0 4px; } h2 { font-size: 14.5px; color: #1638c9; border-bottom: 2px solid #dfe6fb; padding-bottom: 3px; margin: 18px 0 8px; page-break-after: avoid; }
h3 { font-size: 12px; margin: 12px 0 6px; page-break-after: avoid; } h4 { font-size: 11px; margin: 10px 0 4px; }
.meta { color: #5a6788; font-size: 9.5px; margin-bottom: 10px; } .capa { background: #eef2fd; border-left: 4px solid #1638c9; padding: 8px 12px; margin: 8px 0 12px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; page-break-inside: auto; } tr { page-break-inside: avoid; }
th { background: #e8edfa; text-align: left; font-weight: 600; } th, td { border: 1px solid #d4dcef; padding: 3px 5px; vertical-align: top; }
code { font-family: Consolas, monospace; font-size: 9.2px; background: #f1f3f9; padding: 0 2px; border-radius: 2px; word-break: break-word; }
ul, ol { margin: 4px 0 8px 18px; padding: 0; } li { margin: 1px 0; } p { margin: 4px 0 8px; }
.g { color: #0a7a3d; font-weight: 600; } .w { color: #b4560a; font-weight: 600; } .small { font-size: 9px; color: #5a6788; }
.risco { background: #fff6ec; border-left: 4px solid #e08a1e; padding: 4px 10px; } .onde { background: #effaf3; border-left: 4px solid #2a9d5c; padding: 4px 10px; }
"""

def pagina(titulo, corpo):
    return "<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><style>%s</style></head><body><h1>%s</h1><div class='meta'>Nexo · Documentação técnica · gerada em %s a partir do código publicado no ambiente <b>iagentics</b> (origem). Números de Table e Maestro são os do iagentics; a equivalência no cvhhmg está no Sumário.</div>%s</body></html>" % (CSS, html.escape(titulo), HOJE, corpo)

def tnome(n):
    t = TABS.get(n); return "T%d %s" % (n, t["titulo"]) if t else "T%d" % n

def acoes_maestro(ch):
    m = AN.get(ch, {}); linhas = []
    for ac, x in m.get("acoes", {}).items():
        x = dict(x); x.update(MANUAL.get((ch, ac), {}))
        perf = ", ".join(x.get("guard") or []) or AUTH.get(ch, "—")
        integ = []
        if x.get("ia"): integ.append("IA")
        if x.get("email"): integ.append("e-mail")
        if x.get("apis"): integ.append("Desk: " + ", ".join(x["apis"]))
        outros = [str(c) for c in (x.get("chama") or []) if str(c) != ch]
        if outros: integ.append("chama " + ", ".join(outros))
        ev = ", ".join((x.get("prefixos") or []) + (x.get("eventos") or []))
        linhas.append("| `%s` | %s | %s | %s | %s | %s |%s" % (ac, perf, ", ".join("T%d" % t for t in x.get("le", [])) or "—",
                      ", ".join("T%d" % t for t in x.get("grava", [])) or "—", ev or "—", "; ".join(integ) or "—",
                      (" " + x["obs"] + " |") if x.get("obs") else " |"))
    if not linhas: return "<p class='small'>Sem ações (Maestro sem roteamento por ação).</p>"
    cab = "| Ação | Perfil exigido | Lê | Grava | Eventos na T21 (chave/tipo) | Integrações | Obs. |\n|---|---|---|---|---|---|---|\n"
    return md(cab + "\n".join(linhas))

def campos_tab(n):
    t = TABS.get(n)
    if not t: return ""
    usos = []
    for ch, m in AN.items():
        g = m["geral"]; papel = ("L" if n in g["le"] else "") + ("G" if n in g["grava"] else "")
        for (c2, ac), x in MANUAL.items():
            if c2 == ch and n in x.get("grava", []) and "G" not in papel: papel += "G"
        if papel: usos.append("%s (%s)" % (ch, papel))
    cols = sorted(t["colunas"], key=lambda c: int(re.sub(r"\D", "", c[0]) or 0))
    corpo = "| Campo | Rótulo | Tipo |\n|---|---|---|\n" + "\n".join("| `%s` | %s | %s |" % (c[0], (c[1] or "").replace("|", "/"), c[2] or "") for c in cols)
    return "<h3>%s</h3><p class='small'>Anexo: %s · cvhhmg: T%s · Usada por: %s</p>%s" % (html.escape(tnome(n)), t.get("anexo") or "N",
            TMAP.get(n, "—"), html.escape(", ".join(usos) or "nenhum Maestro (legado)"), md(corpo))

def doc_modulo(mod):
    c = "<div class='capa'>%s</div>" % md(mod["resumo"])
    c += "<h2>Como funciona</h2>" + md(mod["fluxo"])
    c += "<h2>Ações (API de cada Maestro)</h2><p class='small'>Chamada: POST no webhook do Maestro com JSON <code>{\"acao\": \"&lt;Ação&gt;\", ...}</code> (no 8238 o campo é <code>case</code>). Lê/Grava = Tables. Gerado do código; ações sem tabelas listadas atuam por blocos HTTP.</p>"
    for ch in mod["maestros"]:
        g = AN[ch]["geral"]
        c += "<h3>%s · %s</h3>" % (ch, html.escape(NOMES.get(ch, AN[ch]["nome"])))
        c += "<p class='small'>cvhhmg: %s · Lê: %s · Grava: %s · IA: %s · E-mail: %s · Blocos: %d</p>" % (MMAP.get(ch, "—"),
             ", ".join("T%d" % t for t in g["le"]) or "—", ", ".join("T%d" % t for t in g["grava"]) or "—",
             "sim" if g["ia"] else "não", "sim" if g["email"] else "não", len(AN[ch]["blocos"]))
        c += acoes_maestro(ch)
    c += "<h2>Regras de negócio</h2>" + md(mod["regras"])
    c += "<h2>Onde mexer</h2><div class='onde'>" + md(mod["onde"]) + "</div>"
    c += "<h2>Riscos e pontos de atenção</h2><div class='risco'>" + md(mod["riscos"]) + "</div>"
    if mod["donas"]:
        c += "<h2>Tabelas do módulo (campos)</h2>" + "".join(campos_tab(n) for n in mod["donas"])
    return pagina(mod["titulo"], c)

def doc_sumario():
    c = "<div class='capa'>" + md("""
**O que é este conjunto de documentos:** o retrato técnico do Nexo **como está hoje**, gerado a partir do código publicado. Um documento por módulo, cada um com: como funciona, todas as ações (o que cada uma lê, grava e chama), regras de negócio, **onde mexer**, riscos e os campos das tabelas do módulo. O dicionário completo de tabelas está no documento 09.

**Arquitetura em 5 linhas:** o Nexo roda dentro do Desk Manager. Cada módulo é um **Maestro** (fluxo de blocos Python/JSONata/HTTP) que responde por um webhook e despacha por `acao` (blocos `CASE_<Ação>` → `PARSE_<Ação>`). Os dados ficam em **Tables** (`TablesMaestroN`, colunas `Campo26+` texto e `Campo1–25` numéricas) acessadas pela API `api.desk.ms` com o token do `CRON_comprai_auth`. As telas são HTML servido pelos próprios Maestros dentro de **Embeds**; a casca (8238) abre cada módulo em iframe e assina a identidade (ctx HMAC). Configurações, perfis e decisões ficam como **eventos** na Table 21 (vale o mais recente).
""") + "</div>"
    lista = "| Doc | Módulo | Maestros |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % (m["arquivo"][:2], m["titulo"].split("—", 1)[1].strip(), ", ".join(m["maestros"])) for m in MODULOS)
    lista += "\n| 09 | Dicionário de Tabelas | todas |"
    c += "<h2>Documentos</h2>" + md(lista)
    c += "<h2>Jornada × módulo × Maestro</h2>" + md("""
| Etapa | Módulo | Maestro · ação | Grava em |
|---|---|---|---|
| Abrir RC | 01 | 8238 `submit_rc` (+ 8657 validação) | T1 itens, T21 `Criacao`, chamado no Desk |
| Aprovação do gestor indicado | 03 | 8784 `AprovarRCIndicada` / `ReprovarRCIndicada` | T1 `Campo33`, T21 |
| Classificação e alçada | 02 | 8162 `Classificar`, `Aprovar`, `Reprovar` | T1, T21, T25/T26 |
| Gerar RFQ + setup | 04 | 8195 `GerarRFQ`, `SalvarSetupRFQ` | T26, T25 |
| Buscar e convidar fornecedores | 05 | 8451 `Convidar Fornecedor` | T6 (token), T10, Clientes/Usuários do Desk |
| Proposta | 05 | 8474 `enviar_proposta` | T7, T6, T10 |
| Follow-up e negociação | 06 | 8495 `FUP`, `EnviarNegociacao`, `AvancarRodadaNegociacao` | T10, T12 |
| Mapa e seleção | 06 | 8495 `MapaMatriz`, `SalvarSelecao`, `SolicitarAjustePreco` | T21 `SELECAO:`/`AJUSTEPRECO:` |
| Aprovação da seleção (valor) | 03 | 8784 `SugerirAprovadorSelecao`, `SolicitarAprovacaoSelecao`, `DecidirAprovacaoSelecao` | T21 `APROVSEL:` |
| Resultado aos fornecedores | 06 | 8495 `NotificarResultado` | T10, T21 `RESULTADO:` |
| OC e ERP | 06 | 8495 `EmpacotarOC`, `EnviarERP`, `AcompanharOC` | T11 |
| Gestão | 07 | 8197, 8704 | — (leitura) |
""")
    # matriz tables x maestros
    chs = [m for mod in MODULOS for m in mod["maestros"] if AN[m]["geral"]["le"] or AN[m]["geral"]["grava"]]
    linhas = []
    for n in sorted(TABS):
        cel = []
        for ch in chs:
            g = AN[ch]["geral"]; gr = set(g["grava"]) | {t for (c2, a), x in MANUAL.items() if c2 == ch for t in x.get("grava", [])}
            cel.append("G" if n in gr else ("L" if n in g["le"] else ""))
        linhas.append("| %s | %s |" % (tnome(n).replace("_", "_"), " | ".join(cel)))
    c += "<h2>Quem lê (L) e grava (G) cada tabela</h2>" + md("| Table | " + " | ".join(chs) + " |\n|---|" + "---|" * len(chs) + "\n" + "\n".join(linhas))
    c += "<h2>Relacionamentos entre tabelas</h2>" + md("""
Não há chave estrangeira na plataforma: as ligações são por **código em texto**.

| De | Para | Ligação |
|---|---|---|
| T1 RC (item) | pacote da RC | `T1.Campo52` = `PAC-…`; item = `T1.Campo26` (`RC-…-NN`) |
| T21 eventos | RC / config / perfis | `T21.Campo26` = pacote da RC ou prefixo (`PERFIL:`, `CFG:`, `COMP:`, `SELECAO:`, `APROVSEL:`…) |
| T26 RFQ (item) | T1 RC | `T26.Campo26` = código da RC; `T26.Campo27` = `RFQ-<id>-NN` |
| T25 snapshot | T26 RFQ | `T25.Campo26` = código da RFQ (setup em JSON no `Campo27`) |
| T6 convite | T26 / T1 | `T6.Campo26` = pacote da RFQ, `T6.Campo27` = RC; token em `Campo35`; Cliente/Solicitante do Desk em `Campo29/30` |
| T7 proposta | T26 / T6 | `T7.Campo26` = pacote da RFQ, `T7.Campo27` = convite; itens no JSON `Campo45` (por `chaveRFQItem`) |
| T10 timeline | T26 / T6 | `T10.Campo26` = RFQ, linha ou pacote; `Campo27` = convite |
| T11 OC | T26 / T1 | `T11.Campo27` = RFQ, `T11.Campo28` = RC; código `OC-<pacote>-Fnn` |
| T12 negociação | T26 | `T12.Campo26` = RFQ |
| T20 rascunho | solicitante | `T20.Campo26` = código do solicitante |
| Fornecedor | Clientes do Desk | base efetiva de fornecedores = Clientes com `Fornecedor = S` (T2 vazia) |
""")
    eq = "| Maestro | iagentics | cvhhmg |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % (NOMES[k], k, MMAP.get(k, "—")) for k in NOMES)
    eqt = "| Table | iagentics | cvhhmg |\n|---|---|---|\n" + "\n".join("| %s | %d | %s |" % (TABS[n]["titulo"], n, TMAP.get(n, "—")) for n in sorted(TABS))
    c += "<h2>Equivalência de chaves entre ambientes</h2>" + md(eq) + md(eqt)
    c += "<h2>Convenções e como mudar algo com segurança</h2>" + md("""
- **Código-fonte de referência:** `deskskills/_revisao/r43_doc_tecnica/src/<Maestro>/<Bloco>.txt` (cópia do publicado em 25/11/2026). Para editar, leia o fluxo vivo (`r23_env.Amb(...).pull(chave)`), altere e publique com `put_fluxo` — **sempre com backup** (`Amb.backup`).
- **Ordem:** backup → publica no hmg → `nexo-regressao/regress.py --ui` (e `--e2e` se mexer na jornada) → publica na origem/clientes → registra no `maestro-desk-manager/memory.md`.
- **Nunca** alterar colunas de Table junto com outra mudança (já bloqueou tables: INCIDENTE-000003/000004).
- A plataforma recusa código com `exec(`, `eval(`, `importlib`, `subprocess`, `pickle`, `statistics` (mesmo em texto) e troca `&`/acentos dentro de `<script>` (usar `\\x26`, `\\uXXXX`).
- `/Maestro/lista` e `/Logs/lista` devolvem no máximo 15 itens.
- Erro "1.4 Este método não pode ser acessado diretamente" = perfil do operador da API sem permissão na Table.
""")
    return pagina("Nexo — Sumário técnico e mapa do sistema", c)

def doc_dicionario():
    c = "<div class='capa'>" + md("Todas as Tables `Nexo_*` do iagentics, com rótulo e tipo de cada coluna e quem lê (L) ou grava (G). Colunas `Campo1–25` são numéricas; `Campo26+` texto. **Legado** = nenhum dos 15 Maestros usa.") + "</div>"
    for n in sorted(TABS):
        c += campos_tab(n)
    return pagina("Documento 09 — Dicionário de Tabelas", c)

docs = [("00_Sumario_e_Mapa_do_Nexo", doc_sumario())] + [(m["arquivo"], doc_modulo(m)) for m in MODULOS] + [("09_Dicionario_de_Tabelas", doc_dicionario())]
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page()
    for nome, h in docs:
        open(os.path.join(AQUI, "html_" + nome + ".html"), "w", encoding="utf-8").write(h)
        pg.set_content(h, wait_until="load")
        pg.pdf(path=os.path.join(SAIDA, "Nexo_Tecnico_" + nome + ".pdf"), format="A4", print_background=True,
               display_header_footer=True, header_template="<span></span>",
               footer_template="<div style='font-size:8px;color:#888;width:100%;text-align:center'>Nexo · " + nome.replace("_", " ") + " · pág. <span class='pageNumber'></span>/<span class='totalPages'></span></div>",
               margin={"top": "14mm", "bottom": "16mm", "left": "12mm", "right": "12mm"})
        print("ok", nome)
    br.close()
