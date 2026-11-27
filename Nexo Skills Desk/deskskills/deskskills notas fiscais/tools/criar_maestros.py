# -*- coding: utf-8 -*-
"""Cria (ou reaproveita) os Maestros do app 'NexoSpend NF - ...' e grava as chaves em estado.json."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, carregar, salvar
MAESTROS = {
    "interface": ("NexoSpend NF - Interface do App", "Serve a pagina do NexoSpend NF (embed do Painel) e entrega o ticket de acesso do operador."),
    "recebimento": ("NexoSpend NF - Recebimento de Notas", "Le NF-e, NFS-e, invoice e PDF; confere, decide o que e gasto, cadastra fornecedor, converte moeda e classifica cada item."),
    "motor": ("NexoSpend NF - Motor de Recomendacoes", "Calcula cadencia, detecta oportunidades de sourcing, score, manchete e economia estimada."),
    "api": ("NexoSpend NF - API do App", "Painel, banco de notas, fornecedores, revisao, decisoes de recomendacao, configuracoes, perfis e exportacao."),
}
A = Amb(); A.login()
st = carregar(ESTADO); st.setdefault("maestros", {})
for k, (nome, desc) in MAESTROS.items():
    if st["maestros"].get(k):
        print(k, "ja registrado", st["maestros"][k]); continue
    try:
        ch = A.criar_maestro(nome, desc)
    except Exception as e:
        print(k, "FALHOU:", str(e)[:200]); break
    st["maestros"][k] = ch; salvar(ESTADO, st)
    print(k, nome, "->", ch)
