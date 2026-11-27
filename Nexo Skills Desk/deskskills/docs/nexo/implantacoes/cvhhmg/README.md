# Implantação do Nexo — cvhhmg (homologação Veiling Holambra)

| Data | O que | Resultado |
|---|---|---|
| 23/11/2026 | Migração iagentics → cvhhmg pelo Nexo Manager | 28 Tables, 15 Maestros, 3 Crons, 5 Embeds criados |
| 23/11/2026 | Liberação dos 38 solicitantes da planilha | Menu "Solicitação de Compras" restrito aos 38 (só visão de solicitante) |
| 24/11/2026 | Teste de ponta a ponta (cotação completa) | 19/19 etapas, resíduo zero, após corrigir 3 defeitos da migração |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `SOLICITANTES_planilha_recebida_2026-11-23.xlsx` | Planilha original dos 38 solicitantes |
| `solicitantes_cvhhmg_conferencia.csv` | Conferência: código no Desk, cadastro ativo, menu liberado, perfil |
| `prints/conferencia_38_solicitantes.png` | Mesma conferência em imagem |
| `prints/nexo_portal_*.png` | Formulário de RC aberto como 3 dos solicitantes |
| `e2e_cvhhmg_log_final.txt` | Log do teste de ponta a ponta (19/19) |
| `Email_TI_clonagem_de_ambientes.md` | Rascunho do e-mail ao TI sobre bloqueios na clonagem (não enviado) |

Detalhes técnicos, backups e scripts: `maestro-desk-manager/memory.md` (R39, R40, R41) e `_revisao/r41_cvhhmg/`.

## Pendências
- Configurar SMTP no cvhhmg (sem ele convites e avisos não saem).
- Instalar o Agente de Gestão e cadastrar o ambiente no Nexo Manager (libera o botão Suporte).
- Confirmar anexos na RC (a Table de RC foi criada sem anexo por cota).
- Decidir: remover acesso dos perfis 4 e 5 às Tables do Nexo; corrigir rótulos trocados "Status"/"Solicitante".
- Corrigir os 3 defeitos no migrador antes da próxima migração.
