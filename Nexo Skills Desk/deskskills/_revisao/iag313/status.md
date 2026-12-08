# IAG-313 - status (atualizado 2026-12-07)

## Decidido
- Rodar no hmg com dados [TESTE REG], limpos no fim (OK do Marcos).
- E-mails de teste: `marcos.farinha+<nome>@iagenticsbr.com` (Titan aceita "+", testado em 2026-12-04 15:01).
- ERP do hmg: endpoint vazio nas Configurações RFQ -> EnviarERP só marca "Aguardando integracao ERP" (sem chamada externa).
- SMTP do hmg: conta `RC_SMTP` configurada -> convites e "negociar por e-mail" enviam de verdade; NotificarResultado usa simular=S.
- Credencial: `maestro-desk-manager/.env.hmg.supervisor` (chave do supervisor, enxerga as Tables; fora do git por `.env.*`).
  Apagar o arquivo ao terminar a IAG-313. Rodar com `e2e_hmg.py --env .env.hmg.supervisor`.

## Rodada 1 (2026-12-04, chave do operador 13): 4/19, INVÁLIDA
- A chave do operador 13 não enxerga as Tables pela API -> a RC de teste não foi gravada -> cascata.
- Restos limpos em 2026-12-07 (residuo.py 6B13003F): 4 perfis PERFIL:marcos.farinha+e2e.* (backup residuo_backup_rodada1_*.json).
- Fica de propósito: T21 31820 `CFG:alcada_compra` (linha de histórico; a config atual é a última linha, `{"faixas": []}`; testes antigos deixaram linhas iguais).
- Flag aprovacao_gestor e faixas: restauradas.

## Atenção antes da rodada 2
- Em 2026-12-07 ~20:25-20:35 UTC outra regressão estava rodando no hmg (perfis reg.apr176@example.com, regressao.comprador@example.com,
  COMP:REG-TESTE-1, toggles de CFG:aprovacao_gestor). Duas regressões ao mesmo tempo brigam pela flag e pelas faixas de alçada.
- Rodar só quando não houver outra: conferir as últimas linhas da Table 21 (sem PERFIL:reg.* / CFG:aprovacao_gestor nos últimos ~15 min).
- Na varredura ampla há ~2.900 linhas de testes antigos de outras pessoas (@teste.local, RFQ-TESTE..., REG-TESTE...). Não são desta regressão; não apagar.

## Rodada 2 (2026-12-07 ~21:55 UTC, chave do supervisor): 1/11, BLOQUEADA pela verificação nova
- hmg estava livre (livre.py: 0 atividade de teste em 15 min).
- Nova trava R65-P1 (`_nxp1_gate`) em 21 ações de gravação do 8545 (SalvarConfigNexo, SalvarAlcadaCompra, SalvarPerfil,
  AprovarRCIndicada, EditarRC, DecidirAprovacaoSelecao...): além do ctx exige `dv` = token do dispositivo `nxd1.<payload>.<assinatura>`
  (confirmado por código no e-mail, assinado com nx_device_secret), ou assinatura de serviço `nx_srv` = `srv1.<ts>.<hmac(nx_servico_secret, "srv1|acao|ts")>`.
  Sem isso responde "Para confirmar que e voce, digite o codigo que enviamos ao seu e-mail. (NXV1)".
- O e2e_fluxo.py é anterior a essa trava -> flag não ligou (1a) e SalvarAlcadaCompra falhou (assert linha 388).
- Limpeza do próprio e2e: 5 registros; flag e faixas restauradas; residuo.py 6B172B27 sem resto (só a linha de histórico 31820).
- DECISÃO PENDENTE (time): como o teste automático deve passar na trava (ver opções na conversa).

## Próximo
1. Combinar horário (ou confirmar que a outra regressão acabou).
2. Rodada 2: `python e2e_hmg.py --env .env.hmg.supervisor --rodar --email "marcos.farinha+{x}@iagenticsbr.com"`; depois `residuo.py <sufixo>`.
3. Reportar falhas; corrigir com OK; repetir até 0 falhas.
4. Passos extras da Fase 1 (parecer, 2 rodadas, negociar com todos, PDF, EmpacotarOC + EnviarERP).
