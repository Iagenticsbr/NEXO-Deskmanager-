# IAG-303: relatório final (v2)
## E-mail individual a fornecedores, sem preço nem dados de concorrentes

| | |
|---|---|
| **Sistema** | NEXO Compras (Desk Manager) |
| **Ambiente** | HMG (`iagenticshmg`). Publicado e conferido. |
| **Produção** | `iagentics`. **Não alterada**, aguarda aprovação. |
| **Data** | 02/12/2026 |
| **Status** | Concluído no HMG. Todas as suítes de teste passaram. |
| **Substitui** | `IAG-303_Relatorio_Envio_Individual_Fornecedores.md` (v1, 12h48). Esta versão inclui o bloqueio no salvar template e a nova mensagem ao comprador. |

---

## 1. Resumo

| Passo pedido | Resultado |
|---|---|
| 1. Um e-mail individual por fornecedor | Os 7 pontos de envio foram auditados. Todos mandam para um único destinatário, sem cc/bcc. Foi adicionada uma trava que recusa lista de e-mails. |
| 2. Bloquear preço e dados de concorrentes | As regras estão na `ValidarTemplateEmail`. O bloqueio vale no envio e também no **salvar template**. A MIA foi instruída a não gerar esse conteúdo. |
| 3. Validar na MIA antes do disparo | A validação roda antes do SMTP no convite, na negociação e no lembrete. Se reprovar ou estiver indisponível, o e-mail não sai. |
| 4. Teste com template citando preço | O envio foi bloqueado no HMG. A evidência está na seção 7. |
| 5. Changelog | `Changelog/CHANGELOG.md` e `maestro-desk-manager/memory.md`. |
| Extra, a pedido | Mensagem clara ao comprador, com regras resumidas para ajustar o texto. |

---

## 2. Como funciona para o comprador

Quando o comprador clica em **Enviar e-mail** (negociação), quando o sistema dispara um **lembrete** ou quando o comprador clica em **Salvar como template**, o texto passa primeiro pela validação. Há três resultados possíveis:

- **Texto aprovado:** o e-mail sai normalmente, só para aquele fornecedor, ou o template é salvo.
- **Texto reprovado:** nada é enviado nem salvo, e a tela mostra:

> **A mensagem escrita não atende ao padrão desejado. Reescreva sua mensagem. Como ajustar:** Não cite preços ou valores.

- **Validação indisponível:** a tela mostra *"Não foi possível validar a mensagem agora. Tente novamente em instantes."* e o e-mail também não sai.

A mensagem lista só as regras que o texto quebrou. Ela usa uma destas frases resumidas:

| Problema no texto | Regra mostrada |
|---|---|
| Preço ou valor | Não cite preços ou valores. |
| Concorrentes | Não cite concorrentes. |
| Nome, e-mail ou site de outro fornecedor | Não cite outros fornecedores. |
| Variável não permitida | Use só {fornecedor}, {item}, {qtd}, {rfq}, {prazo} e {link}. |
| Mais de um destinatário | Um fornecedor por vez. |

Exemplo com duas regras quebradas:
> A mensagem escrita não atende ao padrão desejado. Reescreva sua mensagem. Como ajustar: Não cite preços ou valores. Não cite concorrentes.

O motivo técnico fica no campo `motivo_iag303`, visível no log do Maestro, para suporte e auditoria. Exemplo: `cita preco (valor monetario): 'r$ 9'`.

### Exemplos para o comprador

| Texto | Resultado |
|---|---|
| "Poderia confirmar o prazo de entrega em 10 dias?" | ✅ Envia |
| "Consegue melhorar as condições de pagamento?" | ✅ Envia |
| "Recebemos oferta de R$ 1.800,00. Consegue igualar?" | ❌ Não cite preços ou valores. |
| "Temos o menor preço de outra empresa" | ❌ Não cite preços ou valores. |
| "Os demais fornecedores já responderam" | ❌ Não cite concorrentes. |
| "A Empresa X (convidada na RFQ) já confirmou" | ❌ Não cite outros fornecedores. |
| Template com `{menor_preco}` | ❌ Use só {fornecedor}, {item}, {qtd}, {rfq}, {prazo} e {link}. |

---

## 3. Auditoria dos envios a fornecedores

| Maestro (hmg / prod) | Ação | Mecanismo | Destinatário | Proteção IAG-303 |
|---|---|---|---|---|
| 8536 / 8451 Sourcing | Convidar Fornecedor | SMTP `HTTP_Enviar_Convite_RFQ` | 1 | Validação MIA + trava de e-mail único |
| 8536 / 8451 Sourcing | Cópia de rastreio | SMTP `HTTP_Enviar_Copia_Rastreio` | Caixa interna | Mesmo texto já validado |
| 8538 / 8495 Operações | EnviarNegociacao (individual e em massa) | SMTP `HTTP_Email_Negociacao` | 1 | Validação MIA |
| 8538 / 8495 Operações | FUP e FUPAuto | SMTP `HTTP_Email_FUP` | 1 | Validação MIA |
| 8538 / 8495 Operações | NotificarResultado | `sendmail(..., [destino])` | 1 por fornecedor | Checagem de preço movida para antes do envio |
| 8538 / 8495 Operações | SolicitarAjustePreco | `sendmail(..., [destino])` | 1 | Não alterado (seção 8.2) |
| 8538 / 8495 Operações | EnviarPdfOC | SMTP `HTTP_Email_PdfOC` | 1 | Não alterado (seção 8.2) |
| 8538 / 8495 Operações | SalvarTemplate | Grava na Table 9 | — | Recusa template com preço ou concorrente |

A negociação "em massa" da tela 8531 já faz uma chamada `EnviarNegociacao` por fornecedor, e cada envio passa pela validação.

O deploy confere automaticamente que todo bloco SMTP tem um único `to`, sem `cc`/`bcc`, e que todo `sendmail` usa `[destino]`. Se alguma conferência falhar, o deploy é abortado.

---

## 4. Regras técnicas (`ValidarTemplateEmail`, Maestro 8538)

| Regra | O que bloqueia |
|---|---|
| R1 Destinatário único (contexto `envio`) | `destino` diferente de exatamente 1 e-mail |
| R2 Variáveis | Qualquer variável fora de `{fornecedor} {item} {qtd} {rfq} {prazo} {link}`, como `{menor_preco}` ou `{{PARSE_Mapa.ranking}}` |
| R3 Preço | R$, US$, €, BRL/USD/EUR seguidos de número; "900 reais"; palavra de preço seguida de número; "menor/melhor preço", "preço-alvo", "target price" |
| R4 Concorrentes | "concorrente", "ranking", "mapa comparativo", "outros/demais fornecedores, participantes ou proponentes" |
| R5 Dados de concorrentes | Nome, e-mail ou domínio de outro fornecedor convidado na mesma RFQ (lido da Table 6) |

Detalhes de implementação:
- O texto é normalizado antes da checagem: o HTML é removido, entidades como `&#36;` são decodificadas, acentos são retirados e tudo vai para minúsculas.
- Números dentro das variáveis permitidas, como `{rfq}` e `{prazo}`, não contam.
- **Contexto `template`** (tela de templates): aplica R2 a R5 mais as checagens de estrutura do IAG-41 (`{link}`, `{fornecedor}`, `{rfq}` e o bloco "responder a este e-mail").
- **Contexto `envio`** (disparos): aplica R1 a R5.
- **Saída:** `ok`, `erro`, `valido`, `faltando_json` (como antes) mais `bloqueado`, `motivos_json` e `regras="IAG-303"`.

---

## 5. Fluxo de bloqueio

```
SALVAR TEMPLATE (8538)                      1ª barreira
  SalvarTemplate → ValidarTemplateEmail
     bloqueado=S → "A mensagem escrita não atende... Como ajustar: ..."  (não salva)

CONVITE (8536)                              2ª barreira
  PARSE_Provisionar_Fornecedor
     e-mail único?               não → email_multiplo
     ValidarTemplateEmail        reprovado → template_reprovado
     (antes de criar Cliente/Solicitante/convite: nada é gravado)
  IF_Convite_OK → TRUE → SMTP   |   FALSE → devolve o erro (sem SMTP)

NEGOCIAÇÃO / LEMBRETE (8538)
  PARSE_EnviarNegociacao / PARSE_FUP → ValidarTemplateEmail (contexto envio)
     reprovado     → "A mensagem escrita não atende... Como ajustar: ..."
     indisponível  → "Não foi possível validar a mensagem agora..."
  IF_*_OK → TRUE → SMTP   |   FALSE → devolve o erro (sem SMTP)
```

Comportamentos de segurança:
- **Envio:** é fail-closed. Se a validação falhar, o e-mail não sai.
- **Salvar template:** se a validação estiver fora do ar, o template é salvo. O envio continua protegido pela 2ª barreira.

---

## 6. Alterações publicadas no HMG

| Hora | Maestro | Blocos | O que mudou | Backup |
|---|---|---|---|---|
| 12:48 | 8538 | `ValidarTemplateEmail`, `EnviarNegociacao`, `FUP`, `NotificarResultado`, `GerarTemplateEmail` | Regras IAG-303, MIA antes do SMTP, checagem do perdedor antes do envio, prompt da MIA | `R44-IAG303-iagenticshmg-8538-20261202T124822` |
| 12:48 | 8536 | `Provisionar_Fornecedor` | E-mail único e MIA antes de gravar e enviar | `R44-IAG303-iagenticshmg-8536-20261202T124826` |
| 14:18 | 8538 | `SalvarTemplate` | Recusa template com preço ou concorrente | `R44-IAG303-iagenticshmg-8538-20261202T141852` |
| 14:27 | 8538 | `EnviarNegociacao`, `FUP`, `SalvarTemplate` | Mensagem ao comprador (v2) | `R44-IAG303-MSG-iagenticshmg-8538-20261202T142711` |
| 14:31 | 8538 | idem | Mensagem com "Como ajustar" (v3) | `R44-IAG303-MSG-iagenticshmg-8538-20261202T143137` |
| 14:35 | 8538 | idem | **Regras resumidas (v4, atual)** | `R44-IAG303-MSG-iagenticshmg-8538-20261202T143537` |

Em todas as publicações, só os blocos previstos mudaram, a árvore dos fluxos não mudou e o fluxo relido depois do PUT era idêntico ao enviado.

### Arquivos do projeto

| Arquivo | Função |
|---|---|
| `_revisao/r44_iag303_backend.py` | Código da validação, dos patches e das mensagens (v1 a v4) |
| `_revisao/r44_iag303_deploy.py` | Deploy completo, idempotente por bloco (usado também para produção) |
| `_revisao/r44_iag303_msg.py` | Atualização da mensagem (qualquer versão anterior para v4) |
| `_revisao/r44_iag303_teste_local.py` | Testes sem API (24 casos) |
| `_revisao/r44_iag303_teste_salvar.py` | Teste do salvar template no HMG |
| `_revisao/r44_iag303_teste_hmg.py` | Suíte ao vivo no HMG |
| `_revisao/r44_iag303_pull.py`, `r44_iag303_logs.py` e demais `r44_iag303_*` | Leitura e diagnóstico, somente leitura |
| `Changelog/CHANGELOG.md`, `maestro-desk-manager/memory.md` | Registro das mudanças |

---

## 7. Evidência dos testes (versão atual, v4)

### 7.1 Teste local: 24/24 (`r44_teste_local_out.txt`)
- **Validação, 13 cenários:**
  - reprovados: preço em R$, preço por extenso, `{menor_preco}`, `{{PARSE_Mapa.ranking}}`, "demais fornecedores", nome e domínio de outro fornecedor, lista de destinatários, `R&#36;`;
  - aprovados: template limpo, convite padrão, mensagem com número de RFQ.
- **Mensagem ao comprador, 6 cenários:** preço, concorrente, outro fornecedor, variável, preço junto com concorrente, validação indisponível.
- **Patches, 6 casos:** todos aplicados sobre o código vivo do HMG e compilando.

### 7.2 Salvar template no HMG: 3/3 (`r44_teste_salvar_out.txt`)
| Caso | Resultado |
|---|---|
| Template com "menor preço R$ 1.250,00" | **Não salvo.** `erro`: "A mensagem escrita não atende ao padrão desejado. Reescreva sua mensagem. Como ajustar: Não cite preços ou valores." |
| Template limpo | Salvo (chave 31618) |
| Exclusão | Funcionou (limpeza) |

### 7.3 Suíte HMG, execução `1056F9`: sem falhas (`r44_teste_hmg_out.txt`)
| Caso | Resultado |
|---|---|
| H1 Validação de template com preço | `valido=N`, `bloqueado=S` |
| H2 Template limpo | `valido=S` |
| H3a Salvar template com preço | Recusado, com a mensagem nova |
| H4b Negociação "oferta de R$ 900,00" | Bloqueada: "... Como ajustar: Não cite preços ou valores." |
| H5b Negociação citando concorrente | Bloqueada: "... Como ajustar: Não cite concorrentes." |
| H5 Nome de outro fornecedor da RFQ (Table 6 real) | Reprovado |
| H6b Negociação limpa | Aprovada, um destinatário, segue para o SMTP |
| H8b Lembrete padrão | Aprovado |
| H7 Template gerado pela MIA | Aprovado na validação |

### 7.4 Evidência do passo 4 (bloqueio no disparo do convite)
Execução de 02/12 às 13:02:12, feita antes de existir o bloqueio no salvar:
- O template salvo dizia "O menor preço recebido até agora foi R$ 1.250,00" e foi usado em **Convidar Fornecedor** (8536).
- Resposta: `{"ok":"N","erro":"template_reprovado: cita preco (valor monetario) ...; cita preco (comparativo de preco): menor preco"}`.
- Log de execução: `IF_Convite_OK 500-FALSE → FALSE_Convite_OK`. O bloco `HTTP_Enviar_Convite_RFQ` **não executou**.
- Nenhum usuário foi criado para o e-mail do teste.

Hoje esse template não consegue mais ser salvo (1ª barreira). A 2ª barreira continua ativa para templates antigos que já estejam na Table 9.

### 7.5 Como os testes foram feitos
A credencial do `.env.hmg` não lê as Tables diretamente. A API responde "Este método não pode ser acessado diretamente".

Por isso os casos H4b, H5b, H6b e H8b executam o **código publicado** (baixado do Maestro 8538) com as Tables simuladas. A chamada da validação, porém, vai para o **webhook real do HMG**. Os demais casos rodam inteiros no HMG.

---

## 8. Decisões e limitações

### 8.1 Decisões
- **Preço em template e texto livre é sempre bloqueado.** Um template serve para vários fornecedores, então qualquer valor nele pode ser de um concorrente. Para negociar o preço do próprio fornecedor existe a ação `SolicitarAjustePreco`.
- **O envio é fail-closed.** Se houver dúvida, o e-mail não sai.
- **A validação é determinística.** As regras são fixas, sem chamada de LLM a cada envio. O resultado é reproduzível e o envio não fica mais lento. A MIA atua na geração do texto.
- **A mensagem ao comprador é curta e prática.** O detalhe técnico fica no log.

### 8.2 Fora da regra de preço (confirmar)
- `SolicitarAjustePreco`: envia o **próprio** preço do fornecedor e o preço pretendido.
- `EnviarPdfOC`: envia ao vencedor o valor da **própria** OC.

### 8.3 Limitações
- Anexos da negociação (PDF, planilha) não são inspecionados.
- A detecção é por padrões de texto. Um valor escrito por extenso sem moeda ("novecentos") não é detectado.
- O convite (8536) ainda devolve o código técnico `template_reprovado: ...`. Isso é raro, porque o template com preço já é barrado ao salvar.

---

## 9. Pendências

| # | Pendência | Depende de |
|---|---|---|
| 1 | **Limpar os dados da 1ª rodada de teste no HMG:** Cliente 1015, Usuário 31 (`conv303-103e24@teste.local`), 1 convite na Table 6 (`RFQ-TESTE303-103E24`) e 1 evento na Table 10. Foram criados porque o script de teste leu chaves erradas. O e-mail foi para um domínio fictício. | Seu OK |
| 2 | **Publicar em produção:** `python r44_iag303_deploy.py iagentics` (dry-run) e depois `--apply`. O script aplica todos os blocos, já com a mensagem v4. | Aprovação da homologação |
| 3 | **Regressão** `nexo-regressao/regress.py`: não rodou porque aponta para produção e `maestro-desk-manager/.env` não existe nesta máquina. | `.env` de produção |
| 4 | Decidir sobre a seção 8.2 | Sua decisão |
| 5 | (Opcional) Aplicar a mesma mensagem amigável no convite (8536) | Sua decisão |

---

## 10. Como reverter
Restaurar o `Fluxo` a partir do backup desejado (seção 6) pelo `PUT /Maestro` com `Menu=FluxoMConstrutor`, como faz `Amb.put_fluxo` em `r23_env.py`.

- **Para voltar só a mensagem:** restaurar `R44-IAG303-MSG-...T143137` (v3), `...T142711` (v2) ou `R44-IAG303-...T141852` (mensagem técnica original).
- **Para remover toda a IAG-303:** restaurar `R44-IAG303-iagenticshmg-8538-20261202T124822` e `R44-IAG303-iagenticshmg-8536-20261202T124826`.
