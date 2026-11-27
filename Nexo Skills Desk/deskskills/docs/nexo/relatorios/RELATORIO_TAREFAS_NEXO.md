# Nexo (comprAI) — Relatório de todas as tarefas realizadas

**Ambiente:** `iagentics.desk.ms` · **Período coberto:** 25/09/2026 a 15/10/2026 (a base do produto foi construída em agosto; o pipeline RC → OC foi testado em 06/08/2026)
**Fonte:** `maestro-desk-manager/memory.md` (log de cada entrega), `RELEASE_NOTES.md` e `RELEASE_NOTES_2026-10-15.md`.
**Legenda:** ✅ no ar e testado · 📄 entregue como documento ou arquivo (nada alterado no Desk) · ⏳ pendente.

---

## 1. Totais

| Bloco | Tarefas | Situação |
|---|---|---|
| Roadmap IAG (4 ondas) | 32 | ✅ 32/32 no ar (IAG-33 aguarda confirmação de produto) |
| Correções críticas e incidentes | 6 | ✅ 6/6 |
| Rodadas pós-roadmap (R1 a R22) | 10 entregas | ✅ 7 no ar · 📄 3 documentos ou arquivos |
| Pendências abertas | 10 | ⏳ dependem de OK, decisão ou acesso externo |

---

## 2. Roadmap IAG — 32 tarefas

### Onda 1 — Cotação com o fornecedor (9/9) · 28/09 a 02/10
| Tarefa | O que foi feito | Maestros | Teste |
|---|---|---|---|
| IAG-39 | Títulos padronizados das mensagens da RC (criação, aprovação, reprovação com motivo) | 8238, 8162 | ✅ |
| IAG-180 | Fornecedor responde direto ao comprador (Reply-To); a resposta cai na Timeline da RFQ | 8451, 8495 | ✅ por simulação (falta e-mail real) |
| IAG-29 | Removido o campo "Número de cotações"; justificativa opcional na abertura | 8238 | ✅ |
| IAG-179 | Botão "Atualizar" sem recarregar a página (alçada e dossiê da RFQ) | 8162, 8195 | ✅ |
| IAG-42 | Prazos, templates e SMTP gravados como snapshot por RFQ (Table 25) | 8195, 8495, 8451 | ✅ |
| IAG-172 | Tela de Setup da RFQ (modelo-base, campos, colunas, templates — Table 27) | 8195, 8474 | ✅ E2E |
| IAG-46 | Portal do fornecedor em planilha, com envio parcial e colar do Excel | 8474 | ✅ 100 itens + parcial |
| IAG-171 | Stepper RC → RFQ → Fornecedores → Mapa → Propostas → Seleção + as 3 pessoas no cabeçalho | 8195 | ✅ |
| IAG-181 | Busca de fornecedor por categoria, nome ou CNPJ no convite | 8451, 8195 | ✅ E2E |

### Onda 2 — Aprovação e visibilidade (8/8) · até 07/10
| Tarefa | O que foi feito | Maestros | Teste |
|---|---|---|---|
| IAG-38 | Central de Compradores (comprador ↔ categoria e time; 1 comprador padrão por categoria) | 8784 | ✅ |
| IAG-37 | Visibilidade de RC/RFQ por categoria do comprador, aplicada no backend | 8195, 8784 | ✅ |
| IAG-31 | Aprovador indicado obrigatório, com liga/desliga (flag na Table 21) | 8238, 8784 | ✅ E2E |
| IAG-34 | Tela "Minhas Aprovações": aprovar, reprovar com motivo ou delegar; sem autoaprovação | 8784 | ✅ |
| IAG-35 | Alçada agrupada por RC, com data e ordenação | 8162 | ✅ |
| IAG-36 | Cadeia de escalonamento (stepper com status e aprovador por etapa) | 8784 | ✅ E2E 14/14 |
| IAG-40 | Editar RC pendente + "Minhas requisições" | 8784 | ✅ E2E 13/13 |
| IAG-32 | MIA entende datas BR e confirma data ambígua por extenso | 8238 | ✅ 25/25 |

### Onda 3 — Mapa, seleção e gestão (8/8) · 07/10
| Tarefa | O que foi feito | Maestros | Teste |
|---|---|---|---|
| IAG-43 | Cards do kanban com data, dias em aberto (cores) e criticidade | 8195 | ✅ |
| IAG-44 | Gestão de RFQs: status detalhado, KPIs, lista ou kanban, filtros, tela cheia | 8195 | ✅ |
| IAG-173 | Aba Propostas com cards, status por fornecedor e "Ver proposta" | 8195 | ✅ |
| IAG-174 | Mapa item × fornecedor, melhores preço e prazo, insights da MIA, CSV | 8495, 8195 | ✅ |
| IAG-178 | % de desconto ⇄ preço negociado | 8495, 8195 | ✅ |
| IAG-175 | Seleção por linha com divisão de quantidade; 1 OC por vencedor | 8495, 8195 | ✅ |
| IAG-176 | Aprovação da seleção por alçada de valor (bloqueia a OC até aprovar) | 8495, 8784 | ✅ |
| IAG-177 | E-mail a vencedores e perdedores (sem preço para perdedor; sem enviar em dobro) | 8495 | ✅ |

### Onda 4 — Refinos, MIA e Home (7/7) · 07/10
| Tarefa | O que foi feito | Maestros | Teste |
|---|---|---|---|
| IAG-182 | Ausência temporária com delegação | 8784 | ✅ |
| IAG-183 | Superaprovador com "Destravar RCs" e justificativa obrigatória | 8784, 8238 | ✅ |
| IAG-30 | Centro de custo hierárquico (import CSV + seleção em cascata) | 8784, 8238 | ✅ (conector ERP ⏳) |
| IAG-41 | MIA para gerar e validar templates de e-mail da RFQ | 8495, 8195 | ✅ |
| IAG-33 | Rascunho automático com expiração | 8238 | ✅ implementada · ⏳ confirmar com o Rodrigo |
| IAG-47 | Home por perfil + comandos de barra na MIA | 8784, 8238, 8195 | ✅ 41/41 |
| IAG-45 | E2E automatizado do fluxo inteiro (RC → OC) | todos | ✅ 19/19 etapas, resíduo 0 |

---

## 3. Correções críticas e incidentes

| Data | Item | Resultado |
|---|---|---|
| 29/09 | INCIDENTE-000003: Table 3 bloqueada após edição de schema | ✅ migrada para a Table 26 (12 registros preservados) |
| 30/09 | Regressão: `SalvarConfigRFQ` sumiu do 8495 | ✅ reimplementada |
| 30/09 | Bug crítico N itens por pacote (5 Maestros) | ✅ pacote real destravado; E2E ok |
| 02/10 | INCIDENTE-000004: Tables 5 e 28 bloqueadas | ✅ contornado, sem perda de dados (falta chamado ao suporte) |
| 07/10 | RFQs sumidas para o comprador (visibilidade estrita) | ✅ identidade via ctx assinado; master vê tudo |
| 07/10 | Propostas do portal multi-item invisíveis ao Mapa e à Seleção | ✅ corrigido no 8495 durante o E2E |

---

## 4. Rodadas pós-roadmap (07/10 a 15/10)

| Data | Rodada | O que foi feito | Situação |
|---|---|---|---|
| 07/10 | Base | Suíte de regressão `regress.py`; portais por perfil; Sala de Comando (5 abas); MIA na Home; casca v3 | ✅ |
| 08/10 | R5–R12 | Históricos de RFQ, RC e Spend na Sala de Comando; comandos `/rc /rfq /spend /mia /nova`; MIA agente (só leitura); casca v4 com popup global; formulário de RC v2 | ✅ regress 45/46 (+1 ok isolado) |
| 09/10 | R13–R15 | Auditoria de acessos; 4 correções de permissão; master por perfil; período no `/spend`; fallback da MIA | ✅ regress 49/49 |
| 09/10 | R16–R18 | Busca de fornecedores refeita (base inteira, de 170 s para cerca de 2 s); descrição obrigatória do fornecedor; formulário de cadastro de fornecedor corrigido | ✅ regress FORN-01/02/03 |
| 12–14/10 | Config | `mapa_configuracoes_nexo.md` (+ `.docx`/`.pptx`) e `plano_modulo_compra_automatica.md`; achado crítico da alçada (Table 5, Chave 70) | 📄 |
| 14/10 | R19 | Validação dos modelos de carga; planilhas corrigidas (505 itens, 1.018 fornecedores, 28 centros de custo); validador com 0 falhas | 📄 nada subido |
| 14/10 | R20 | Migrador de Ambiente (Maestro 8923 + Embed 000014): inventário, simulação, migração e verificação | ✅ |
| 15/10 | R20b | 4 bugs do migrador (duplicação na retentativa, Tables reservadas, simulação, texto); teste com Desk falsa A/B/C | ✅ |
| 15/10 | R21 | Tela em branco no Painel: o embed precisa responder `{type, base64}` | ✅ |
| 15/10 | R22 | Migrador só no Painel (sem "Nexo"); origem automática; só o destino digitado; acesso por ticket; login do destino validado; tudo selecionado; mini app do Space clonado | ✅ mock 25/24/23 OK, 0 falhas; teste ao vivo ok |

---

## 5. Qualidade e método

- Cada publicação seguiu o mesmo método:
  - leitura fresca do Maestro;
  - patch só no bloco alterado;
  - `node --check` e `compile()`;
  - backup em `_revisao/backups/`;
  - PUT com conferência do conteúdo publicado;
  - regressão.
- **Regressão:** `nexo-regressao/regress.py`, com `--ui`, `--e2e` e `--only`. Os dados de teste `[TESTE REG]` são limpos ao final (resíduo 0).
- **Regras aprendidas da plataforma:**
  - O HTML servido tem acentos e `&` reescritos pela plataforma.
  - Textos em cp1252.
  - Não usar `{{` no código.
  - O fluxo é gravado com PUT `base64(urlencode(json))`.
  - O embed de Painel precisa responder `{type, base64}`.
  - Crons usados precisam estar listados em `fluxo.cron`.
  - Editar o schema de uma Table no máximo 1 vez por dia.

---

## 6. Pendências abertas

| # | Pendência | Depende de |
|---|---|---|
| 1 | Corrigir a leitura da alçada (Table 5, Chave 70) no 8276, 8162 e 8784 | OK do Ronaldo |
| 2 | Subir as planilhas corrigidas (catálogo, fornecedores, centros de custo) | OK do Ronaldo |
| 3 | Primeira migração real com o Migrador + conferência do destino | Ambiente de destino |
| 4 | Embed da Torre (000013): conferir se abre em branco no Painel | Confirmar |
| 5 | Assinatura (ctx HMAC) também no 8495, 8162, 8276, 8195, 8451 e 8197 | Decisão |
| 6 | Validação do fluxo com o Rodrigo (até 11/11) e confirmação da IAG-33 | Rodrigo |
| 7 | Teste com e-mail real (IAG-180) e chamado ao suporte sobre as Tables bloqueadas | Operação |
| 8 | Conector ERP de centro de custo (IAG-30) | Acesso ao ERP do cliente |
| 9 | Limpeza: Maestro 8731, Tables `Teste_*` e clientes "[TESTE REG]" antigos | OK do Ronaldo |
| 10 | Módulo de compra automática (plano pronto; 5 decisões de produto) | Rodrigo |
