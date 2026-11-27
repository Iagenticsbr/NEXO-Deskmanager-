# -*- coding: utf-8 -*-
"""Acentua categoria/subcategoria/descricao/exemplos da Table de Categorias (pt-BR correto na tela)."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy
from dm import Amb, ESTADO, carregar
deploy.ACENTOS.update({"clausula": "cláusula", "indice": "índice", "Logistica": "Logística", "Servicos": "Serviços", "Materia": "Matéria", "Agencia": "Agência",
                       "Juridico": "Jurídico", "Seguranca": "Segurança", "Producao": "Produção", "Facilities": "Facilities", "estrategia": "estratégia",
                       "organizacao": "organização", "reestruturacao": "reestruturação", "diagnostico": "diagnóstico", "implantacao": "implantação",
                       "honorarios": "honorários", "advocaticios": "advocatícios", "independente": "independente", "contabil": "contábil",
                       "papelao": "papelão", "rotulos": "rótulos", "aco": "aço", "Colas": "Colas", "oleo": "óleo", "Aereo": "Aéreo", "rodoviario": "rodoviário",
                       "aplicativo": "aplicativo", "Hoteis": "Hotéis", "diarias": "diárias", "convencao": "convenção", "refeicoes": "refeições", "contratacao": "contratação",
                       "temporarios": "temporários", "capacitacao": "capacitação", "lideranca": "liderança", "balancas": "balanças", "analises": "análises",
                       "eletrica": "elétrica", "Cafe": "Café", "agua": "água", "descartaveis": "descartáveis", "graos": "grãos", "descartavel": "descartável",
                       "perifericos": "periféricos", "Licencas": "Licenças", "licenca": "licença", "Suporte": "Suporte", "tecnico": "técnico", "Importacao": "Importação",
                       "comercio": "comércio", "Vigilancia": "Vigilância", "predio": "prédio", "protecao": "proteção", "criacao": "criação", "cartao": "cartão",
                       "visita": "visita", "anuncios": "anúncios", "Anuncios": "Anúncios", "caneca": "caneca", "Armazem": "Armazém", "armazem": "armazém",
                       "Mao": "Mão", "Alimentacao": "Alimentação", "Industrializacao": "Industrialização", "Calibracao": "Calibração", "Instalacoes": "Instalações",
                       "Manutencao": "Manutenção", "Mobiliario": "Mobiliário", "Papelaria": "Papelaria", "Suprimentos": "Suprimentos", "impressao": "impressão",
                       "Grafica": "Gráfica", "Midia": "Mídia", "Recrutamento": "Recrutamento", "selecao": "seleção", "obra": "obra", "manutencao": "manutenção",
                       "patrimonial": "patrimonial", "conservacao": "conservação", "Courier": "Courier", "aduaneiro": "aduaneiro", "Despacho": "Despacho",
                       "producao": "produção", "maquinas": "máquinas", "escritorio": "escritório", "gestao": "gestão", "Escritorio": "Escritório"})
ac = lambda s: re.sub(r"\b[A-Za-z]+\b", lambda m: deploy.ACENTOS.get(m.group(0), m.group(0)), s or "")
if __name__ == "__main__":
    st = carregar(ESTADO); t = st["tables"]["categorias"]; C = t["cols"]
    A = Amb(); A.login()
    n = 0
    for r in A.rows(t["tid"]):
        d = {"Chave": str(r["Chave"])}
        for c in ("categoria", "subcategoria", "descricao", "exemplos"):
            v = r.get(C[c]) or ""
            if ac(v) != v:
                d[C[c]] = ac(v)
        if len(d) > 1:
            A.put_row(t["tid"], d); n += 1
    print("atualizadas:", n)
    print(sorted(set(r.get(C["categoria"]) for r in A.rows(t["tid"]))))
