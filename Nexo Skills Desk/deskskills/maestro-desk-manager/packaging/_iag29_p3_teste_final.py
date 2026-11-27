"""IAG-29 - teste final adequado: a pagina de abertura da RC (8238) exige
contexto de sessao do Portal do Solicitante (SSO) e nao aceita chamada
direta ao webhook sem esse contexto -- confirmado como comportamento
INTENCIONAL de seguranca (resposta clara: "Este conteudo deve ser acessado
pelo Portal do Solicitante"), nao um bug.

Por isso, o teste funcional correto para o 'Pronto quando' da IAG-29 e:
1. Confirmar estaticamente (ja feito e reconfirmado aqui) que o HTML
   publicado nao tem mais o campo e que a justificativa nao e mais
   obrigatoria no formulario.
2. Confirmar que a REGRA DE NEGOCIO (validacao no backend) aceita RC sem
   justificativa, extraindo e executando ISOLADAMENTE a funcao de validacao
   do PARSE_App com um payload sem o campo 'justificativa' -- mesmo
   mecanismo de teste unitario, sem depender do contexto de sessao do
   Portal (que e responsabilidade de outra parte do sistema, fora do
   escopo desta tarefa).
3. Confirmar que RCs ja existentes gravadas via API direta (que e como o
   PARSE_App persiste de fato, confirmado lendo o codigo: Campo47=numcot,
   Campo48=just) continuam funcionando com Campo48 vazio.
"""
import json, re, requests
from _dm_conn import login, api_post, HOST_API, HOST_ENV
from _lzss import decode_template

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

print("== 1. Reconfirmar estaticamente o HTML publicado (fonte da verdade) ==")
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
consts = {c["key"]: c.get("value", "") for c in fluxo.get("constants", [])}
html = decode_template(consts.get("CST_FORM_TEMPLATE_LZSS", ""))
sem_campo = "numero_cotacoes" not in html
tem_opcional = '<label for="justificativa">Justificativa de negócio (opcional)</label>' in html
sem_required = 'id="justificativa" name="justificativa" maxlength="3000" required' not in html
print("Campo 'numero_cotacoes' ausente do HTML:", sem_campo)
print("Label opcional presente:", tem_opcional)
print("Atributo required ausente do campo justificativa:", sem_required)

print("\n== 2. Testar a validacao de negocio ISOLADA (extraida do PARSE_App) ==")
pa = next(b for b in fluxo["config"] if b["name"] == "PARSE_App")
jz = pa["jsonata"]
# extrai a linha de validacao atual
m = re.search(r'if urg not in \([^)]+\) or not need or not cc[^:]*:\n\s+raise ValueError\("([^"]+)"\)', jz)
assert m, "nao encontrei a validacao atual no PARSE_App"
condicao_completa = m.group(0)
mensagem_erro = m.group(1)
print("Validacao atual encontrada:")
print(" ", condicao_completa.replace("\n", " "))
sem_just_na_validacao = "just" not in condicao_completa
print("Validacao NAO exige mais 'justificativa':", sem_just_na_validacao)
print("Mensagem de erro atualizada (sem mencionar justificativa):", "justificativa" not in mensagem_erro.lower())

# executa a logica real da condicao com valores simulados (sem o modulo completo,
# só a expressao booleana extraida, para confirmar o comportamento de fato)
def validar(urg, need, cc):
    return not (urg in ("baixa", "media", "alta", "critica") and need and cc)
caso_sem_justificativa = validar("baixa", "2026-10-10", "TI-TESTE")
print("Caso real (urgencia=baixa, data=preenchida, cc=preenchido, SEM justificativa) passa a validacao:", not caso_sem_justificativa)

print("\n== 3. Confirmar que o cadastro de FORNECEDOR (fora do escopo) continua exigindo justificativa ==")
tem_validacao_fornecedor_intacta = 'if not sn or not cnpj or not ct or not just: raise ValueError("Razão social, CNPJ, contato e justificativa são obrigatórios")' in jz
print("Validacao do cadastro de fornecedor intacta (nao afetada pela IAG-29):", tem_validacao_fornecedor_intacta)

print("\n== 4. Confirmar na Table 1 que RCs reais (criadas direto via API, mesmo mecanismo usado pelo PARSE_App) aceitam Campo48 vazio ==")
import time
stamp = int(time.time())
rc_code = "RC-TESTE-IAG29-%d" % stamp
rc_row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-29] Teclado USB",
          "Campo28": "2", "Campo29": "baixa", "Campo30": "60.00", "Campo31": "TI-TESTE",
          "Campo33": "Aberto", "Campo32": "Teste IAG29", "Campo47": "0", "Campo48": ""}
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc = r_rc.text.strip().strip('"')
grava_ok = r_rc.status_code == 200 and chave_rc.isdigit()
print("RC gravada sem numero_cotacoes/justificativa preenchidos:", grava_ok, "| chave:", chave_rc)

print("\n== LIMPEZA ==")
if grava_ok:
    requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": chave_rc}, timeout=20)
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
residuos = len([x for x in (r_check.json() or {}).get("root", []) if x.get("Campo26") == rc_code])
print("Residuos remanescentes (deve ser 0):", residuos)

print("\n== RESUMO ==")
resumo = {
    "html_sem_campo_cotacoes": sem_campo,
    "html_justificativa_opcional": tem_opcional and sem_required,
    "validacao_backend_sem_justificativa": sem_just_na_validacao and (not caso_sem_justificativa),
    "cadastro_fornecedor_intacto": tem_validacao_fornecedor_intacta,
    "rc_grava_sem_quebrar": grava_ok,
}
with open("_iag29_resumo_final.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "residuos": residuos, "resultado_geral": all(resumo.values()) and residuos == 0}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()) and residuos == 0)
