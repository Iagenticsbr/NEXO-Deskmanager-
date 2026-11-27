import re, json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

src = open("parse_app.new.py", encoding="utf-8").read()
# extrai o corpo das 3 funcoes (dedent de 4 espacos) ate antes de 'def resolver_fornecedores'
a = src.index("    def _money(value):")
b = src.index("    def resolver_fornecedores(")
block = "\n".join(l[4:] if l.startswith("    ") else l for l in src[a:b].splitlines())
ns = {"Decimal": Decimal, "InvalidOperation": InvalidOperation, "ROUND_HALF_UP": ROUND_HALF_UP, "json": json, "re": re}
exec(block, ns)
calcular_alcada = ns["calcular_alcada"]

cfg = {
 "Campo1":"500","Campo2":"10000","Campo3":"50000",
 "Campo26":"S","Campo30":"S","Campo33":"N",
 "Campo27": json.dumps([{"categoria":"TI e Tecnologia","limite":"5000","aprovador":"Ana Ribeiro \u2014 Gerente de TI"},{"categoria":"Marketing e Eventos","limite":"3000","aprovador":"Carlos Mendes \u2014 Coordenador de Marketing"}]),
 "Campo31": json.dumps(["TI e Tecnologia"]),
 "Campo32": json.dumps([
   {"nome":"Ana Ribeiro","cargo":"Gerente de TI","vinculo":"TI e Tecnologia","alcada":"5000","escalar":"Diretoria Financeira"},
   {"nome":"Beatriz Nunes","cargo":"Head de Compras","vinculo":"Equipe de Compras Corporativas","alcada":"15000","escalar":"Diretoria de Operacoes"},
   {"nome":"Carlos Mendes","cargo":"Coordenador de Marketing","vinculo":"Marketing e Eventos","alcada":"3000","escalar":"Ana Ribeiro"},
 ]),
}
def show(v, cat):
    r = calcular_alcada(Decimal(str(v)), cat, cfg)
    print(f"\nR$ {v:>8} | {cat}")
    print("  dentro_alcada:", r["dentro_alcada"], "| recomendacao:", r["recomendacao"])
    print("  nivel:", r["nivel_aprovacao_necessario"])
    print("  cadeia:", r["cadeia_escalonamento"])
    print("  regra:", r["regra_aplicada"])

show(300, "TI e Tecnologia")      # auto-aprovacao (<=500 e categoria elegivel)
show(800, "TI e Tecnologia")      # >500 mas <=5000 -> aprovador da categoria (Ana)
show(9000, "TI e Tecnologia")     # >5000 -> escala Ana(5000)->Diretoria Financeira
show(2000, "Marketing e Eventos") # <=3000 -> Carlos
show(4000, "Marketing e Eventos") # >3000 -> escala Carlos(3000)->Ana(5000) cobre
show(1200, "Facilities e Infraestrutura")  # sem regra de categoria -> cadeia por valor
show(90000, "Operacoes e Logistica")       # alto, ninguem cobre -> escala ate topo
print("\nTODOS OS CENARIOS RODARAM SEM ERRO")
