# E-mails transacionais do Nexo v2

Seis templates HTML (tabelas, CSS inline, 600px, sem CSS vars/SVG/JS) que substituem as strings HTML dentro dos blocos Python dos Maestros 8451 / 8495 / 8162. Cada arquivo traz, em comentário no final, a versão texto simples.

Uso: ler o arquivo como constante do Maestro e trocar cada `__NOME__` por `str(valor)`. Valores vindos de usuário (`__MENSAGEM__`, `__ITEM__`, nomes) devem passar por `html.escape` antes (a mensagem de negociação também troca `\n` por `<br>`). O assunto do e-mail continua montado no Python (não faz parte do HTML).

Blocos opcionais são delimitados por comentários (`<!--ANEXO-->...<!--/ANEXO-->`). Quando não se aplicam, o Python remove o trecho inteiro (incluindo os marcadores) com `re.sub(r"<!--X-->.*?<!--/X-->", "", html, flags=re.S)`; quando se aplicam, apenas remove os marcadores.

| Arquivo | Maestro / bloco original | Quando |
|---|---|---|
| `convite.html` | 8451 · `email-convite.py.txt` (`corpo_email`) | convite de cotação |
| `lembrete.html` | 8495 · `email-fup.py.txt` (`corpo`) | FUP / lembrete |
| `negociacao.html` | 8495 · `email-negociacao.py.txt` (`corpo`) | mensagem de negociação |
| `oc.html` | 8495 · `email-oc.py.txt` (`corpo`) | Ordem de Compra |
| `rc-status.html` | 8162 · `email-rc-aprovada.py.txt` (`corpo`) | RC aprovada **ou** reprovada (uma variante parametrizada) |
| `sla.html` + `sla-linha.html` | 8162 · `email-sla.py.txt` (`corpo`, `linhas`) | escalonamento por SLA |

## Placeholders por template

### convite.html (8451)
| Placeholder | Variável Python |
|---|---|
| `__FORNECEDOR__` | `nome` |
| `__RFQ__` | `chave_rfq` |
| `__ITEM__` | `item` |
| `__QTD__` | `begin.get("qtd", "")` |
| `__PRAZO__` | `prazo_resposta` (dd/mm/aaaa) |
| `__LINK__` | `portal_url` |

Observação: hoje, com `template` escolhido, `corpo_meio` vem da Table 9. Nesse caso troque o trecho do resumo/cumprimento pelo `corpo_meio` já substituído e mantenha botão e caixa de resposta. A frase "Para falar com o comprador, basta responder a este e-mail." está fixa no template.

### lembrete.html (8495 FUP)
| Placeholder | Variável Python |
|---|---|
| `__FORNECEDOR__` | `nomef` |
| `__RFQ__` | `rfq` |
| `__ITEM__` | `item` |
| `__QTD__` | `qtd` |
| `__PRAZO__` | `prazo` (hoje + 2 dias) |
| `__TENTATIVA__` | `len(feitos) + 1` |
| `__MAX__` | `maxt` |
| `__LINK__` | `link` |

### negociacao.html (8495 negociação)
| Placeholder | Variável Python |
|---|---|
| `__RFQ__` | `rfq` (usado também no título) |
| `__FORNECEDOR__` | `nomef` |
| `__MENSAGEM__` | `corpo_esc` (`html.escape(mensagem_in).replace("\n", "<br>")`) |
| `__ANEXO_LINK__` | `anexo_link` (bloco `ANEXO`, só se houver) |
| `__LINK__` | `portal_url` (bloco `PORTAL`, só se houver token) |

### oc.html (8495 OC)
| Placeholder | Variável Python |
|---|---|
| `__FORNECEDOR__` | `oc["Campo31"]` |
| `__OC__` | `oc["Campo26"]` |
| `__RFQ__` | `oc["Campo27"]` |
| `__ITEM__` | `oc["Campo29"]` |
| `__QTD__` | `oc["Campo30"]` |
| `__VALOR__` | `oc["Campo41"]` (valor total, sem o "R$") |
| `__CONDICAO__` | `oc["Campo33"]` |
| `__PRAZO_ENTREGA__` | `oc["Campo34"]` (dias) |
| `__LINK__` | `link` (aceite com `&tk=`) |

### rc-status.html (8162, aprovada/reprovada)
| Placeholder | Variável Python |
|---|---|
| `__STATUS_TITULO__` | "Requisição aprovada" / "Requisição reprovada" |
| `__STATUS__` | "aprovada" / "reprovada" |
| `__STATUS_COR__` | `#2A6B3B` (aprovada) / `#B42318` (reprovada) |
| `__SOLICITANTE__` | `d["solNome"]` |
| `__APROVADOR__` | `d["aprovador"]` |
| `__RC__` | `d["rc_code"]` |
| `__ITEM__` | `d["item"]` |
| `__QTD__` | `d["qtd"]` |
| `__VALOR__` | `d["valor"]` |
| `__CC__` | `d["cc"]` |
| `__URGENCIA__` | `d["urg"]` |
| `__RFQ__` | `d["rfq_code"]` (bloco `APROVADA`) |
| `__MOTIVO__` | motivo da reprovação (bloco `REPROVADA`; o original não enviava o motivo) |

Blocos: manter só `APROVADA` ou só `REPROVADA`; `SEM_SMTP` só no fallback pelo canal interno do Desk (`Notificacoes`).

### sla.html / sla-linha.html (8162 SLA)
| Placeholder | Variável Python |
|---|---|
| `__DIAS__` | `dias_limite` |
| `__TOTAL__` | `len(itens)` |
| `__LINHAS__` | concatenação de `sla-linha.html` por item |
| `__RC__` (linha) | `i["rc"]` |
| `__ITEM__` (linha) | `i["item"]` |
| `__VALOR__` (linha) | `i["valor"]` |
| `__APROVADOR__` (linha) | `i["aprovador"]` ou "(sem aprovador definido)" |
| `__DIAS_PARADA__` (linha) | `i["dias"]` |

## Regras dos templates
Cabeçalho `#131723` com wordmark de texto "IAgentics" e "Nexo · Central de Compras"; botão CTA `#6020EE` com texto branco; resumo "O que fazer" + prazo no topo; rodapé discreto; fonte Manrope com fallback de sistema; hex literal (e-mail não suporta variáveis).
