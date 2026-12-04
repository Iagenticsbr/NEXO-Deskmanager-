# -*- coding: utf-8 -*-
"""IAG-308: SalvarConfigNexo (8545) passa a aceitar parecer_mostrar_precos ({"ativo": "S"|"N"}, ramo padrao das flags).
Usado pelos testes (master) para ligar/desligar a regra sem passar pela tela de Configuracoes (que regrava a Table 8)."""
import cfg_8545 as V1

MARCA = '"parecer_mostrar_precos"'
B2 = 'PERMITIDAS = ("aprovacao_gestor", "destravar_dias", "parecer_prazo_dias", "parecer_mostrar_precos")'


def patch(src):
    assert MARCA not in src, "IAG-308 ja aplicado no SalvarConfigNexo"
    assert src.count(V1.B1) == 1, "PERMITIDAS da IAG-309 nao encontrado"
    return src.replace(V1.B1, B2)
