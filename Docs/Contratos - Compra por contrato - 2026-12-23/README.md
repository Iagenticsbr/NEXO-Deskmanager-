# Nexo: compra por contrato

Situação em 23/12/2026: publicado só na homologação (`iagenticshmg`), com a chave **desligada**. Produção não foi alterada.

## O que faz
Um item já negociado em contrato pula a cotação. O Nexo encontra os contratos válidos na requisição (RC), o comprador escolhe um ou divide a quantidade, e cada ordem de compra (OC) sai com preço e fornecedor do contrato.

O módulo **não usa IA**. O PDF do contrato é lido por OCR da Desk e os campos são achados por regras no código.

```mermaid
flowchart TD
  A[Requisição enviada] --> B{Item tem contrato válido?}
  B -->|não| Q[Cotação, como hoje]
  B -->|sim| C{Quem pede aceita usar?}
  C -->|não, com motivo| Q
  C -->|sim| D[Aprovação]
  D --> E{Vigência e saldo ainda valem?}
  E -->|não| Q
  E -->|sim| F[Comprador escolhe ou divide]
  F -->|recusa, com motivo| Q
  F --> G[Uma OC por contrato, saldo reservado]
  G --> H[Comprador registra no ERP e informa o número]
```

## Quem faz o quê
| Pessoa | O que faz |
|---|---|
| Quem pede | Vê os contratos ao enviar a RC, escolhe o local de entrega e aceita ou recusa |
| Comprador | Cadastra contratos e localidades, libera, divide, emite a OC, estorna saldo |
| Master | Liga e desliga a função e configura a integração com ERP |

## Regras principais
- O contrato só aparece quando código, unidade, localidade e data são iguais e há saldo. Item em texto livre não entra.
- A soma dos saldos precisa cobrir o pedido inteiro. Se não cobrir, o item vai para cotação.
- A aprovação usa o maior preço entre os contratos oferecidos.
- Mudança de preço vale para as próximas OCs. O preço anterior fica no histórico, com data e autor.
- O teto é opcional, em quantidade ou valor. Sem teto, não há controle de saldo.
- O saldo conta só as OCs emitidas pelo Nexo. OC cancelada no ERP exige estorno, com motivo.
- Segundo contrato do mesmo fornecedor para o mesmo item, local e período: permite e avisa.

## Como ligar
1. Contratos > **Localidades**: cadastre ao menos uma.
2. **+ Novo contrato**: comece pelo PDF, por uma RFQ concluída ou digitando. Depois, ative.
3. **Configuração** (só master): escolha **Só para pilotos** e informe os e-mails.
4. Abra uma RC com o mesmo código e unidade do contrato.

Para voltar ao fluxo antigo, escolha **Desligada**.

## Onde está
| Peça | Homologação |
|---|---|
| Tela e regras | Maestro 9620 |
| Integração com ERP (troca de dados desligada) | Maestro 9629 |
| Desvio antes de abrir a RFQ | Maestro 8530, `PARSE_Aprovar_RC` |
| Oferta do contrato na RC e itens de menu | Maestro 8533, `PARSE_MiniApp` e `PARSE_External_MiniApp` |
| Aviso diário de vencimento, 8h | `CRON_contratos_alerta` |
| Dados | Tables 92 a 98 |

| Table | Conteúdo |
|---|---|
| 92 `Nexo_Contratos` | Cabeçalho do contrato |
| 93 `Nexo_Contratos_Itens` | Itens, preço, localidade, prazo e teto |
| 94 `Nexo_Contratos_Eventos` | Histórico |
| 95 `Nexo_Contratos_Arquivos` | PDF em partes |
| 96 `Nexo_Contratos_Usos` | Decisões, reservas de saldo e travas |
| 97 `Nexo_Localidades` | Locais de entrega |
| 98 `Nexo_ERP_Conexoes` | Conexões de ERP, com chaves cifradas |

Status novos da RC (Table 1, `Campo33`): **Aprovado (contrato)**, esperando o comprador, e **Atendido por contrato**.

## Integração com ERP
Pré-pronta e desligada. São 16 ERPs e a opção "Outro", cada um com 7 operações: 36 rotas confirmadas em material do fabricante, 67 a confirmar e 16 não encontradas. O teste de conexão, só de leitura, existe para 8 ERPs.

## Testes
| Teste | Resultado |
|---|---|
| Regras de negócio, em simulador | 31 de 31 |
| Jornada nas telas, em simulador | 19 de 19 |
| Versão publicada no hmg, leituras e bloqueios | sem falhas |
| Leitura de contrato por OCR | 8 de 8 campos, em PDF e imagem de **um contrato fictício** |

**Ainda não testado:** uma RC real de ponta a ponta, contratos reais no OCR e a regressão do repositório.

## O que falta
- Agente Autônomo consultar contratos antes de cotar (regra 9 da especificação).
- Envio ao ERP, erro de envio, RC vinda do ERP e aprovação feita no ERP: dependem da integração.
- Cofre de Documentos: o registro do arquivo pela API não funcionou. O PDF fica na Table 95.
- Levar para outros ambientes, só com OK do Ronaldo.

## Telas
Dados de exemplo.

| | |
|---|---|
| ![Oferta do contrato na RC](prints/1-oferta-na-rc.png) | ![Liberação pelo comprador](prints/2-liberacao.png) |
| ![Cadastro mostrando o que falta](prints/3-cadastro.png) | ![Integração com ERP](prints/4-integracao-erp.png) |
