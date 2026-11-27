"""Minifica <style> e <script> dentro do PARSE_Page_Html (8195), colapsando
quebras de linha (regra 6b do fluxo-completo-rfq-testado.md), SEM tocar em
nenhuma outra logica. So reduz tamanho do payload para caber no limite.
Valida a sintaxe do JS extraido com 'node --check' antes/depois.
"""
import json, re, subprocess, sys

with open("backups/IAG-42-APONTAR26-8195-20260929T123822/maestro-8195.json", "r", encoding="utf-8") as f:
    d = json.load(f)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
b = next(x for x in fluxo["config"] if x["name"] == "PARSE_Page_Html")
html = b["jsonata"]

def extrair_script(html):
    m = re.search(r"<script>(.*?)</script>", html, re.S)
    return m.group(1) if m else None

js_antes = extrair_script(html)
if js_antes:
    with open("_js_antes.js", "w", encoding="utf-8") as f:
        f.write(js_antes)

def colapsar_bloco(match):
    conteudo = match.group(2)
    # colapsa \n + espacos no INICIO da linha seguinte -> so \n (remove indentacao)
    novo = re.sub(r"\n[ \t]+", "\n", conteudo)
    # remove linhas vazias resultantes
    novo = re.sub(r"\n{2,}", "\n", novo)
    return match.group(1) + novo + match.group(3)

# aplica em <style>...</style> e <script>...</script> separadamente, preservando as tags
html_novo = re.sub(r"(<style>)(.*?)(</style>)", colapsar_bloco, html, flags=re.S)
html_novo = re.sub(r"(<script>)(.*?)(</script>)", colapsar_bloco, html_novo, flags=re.S)

print("Tamanho antes:", len(html))
print("Tamanho depois:", len(html_novo))
print("Reducao:", len(html) - len(html_novo), "bytes")

js_depois = extrair_script(html_novo)
if js_depois:
    with open("_js_depois.js", "w", encoding="utf-8") as f:
        f.write(js_depois)

# valida sintaxe JS antes/depois com node --check, se node disponivel
def checar(path):
    try:
        r = subprocess.run(["node", "--check", path], capture_output=True, text=True, timeout=20)
        return r.returncode == 0, r.stderr[:300]
    except FileNotFoundError:
        return None, "node nao encontrado"

if js_antes:
    ok_a, err_a = checar("_js_antes.js")
    ok_d, err_d = checar("_js_depois.js")
    print("node --check ANTES:", ok_a, err_a)
    print("node --check DEPOIS:", ok_d, err_d)
    if ok_a is not None and ok_d is not None and ok_a != ok_d:
        print("ALERTA: sintaxe mudou de valida para invalida (ou vice-versa)! ABORTANDO.")
        sys.exit(1)

with open("_page_html_minificado.txt", "w", encoding="utf-8") as f:
    f.write(html_novo)
print("\nSalvo em _page_html_minificado.txt (pronto para uso no proximo passo)")
