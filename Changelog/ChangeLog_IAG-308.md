# Changelog

## [Unreleased] - 2026-12-04
IAG-308 · Envio da RFQ para revisão técnica do requisitante. Publicado só no `iagenticshmg`; iagentics e cvhhmg ainda não.

### Added
- Status "Em revisão técnica" para RFQs com parecer técnico pendente, na lista, no filtro de status, no funil e numa coluna própria do Kanban
- Próxima ação "Acompanhar parecer técnico" nos cartões em revisão
- Interruptor "Mostrar preços ao requisitante no parecer técnico" em Configurações > Cotação (RFQ), ligado por padrão
- Com a regra desligada, o requisitante vê "Oculto por Compras" no lugar do preço de cada proposta, e um aviso explica que deve avaliar só a parte técnica
- Avisos no dossiê quando o requisitante não vê os preços, no pedido e no parecer pendente

### Changed
- Cada pedido de parecer guarda a regra de preços vigente no momento do envio; mudar a regra depois não altera pedidos já feitos

**Limitações conhecidas:**
- A regra esconde só o valor: condição de pagamento, observações e anexos da proposta continuam visíveis e podem conter o preço.
- Depois da devolução, a RFQ volta ao status normal, sem selo com o resultado do parecer.
- A tela de Configurações não tem login, como já acontecia com os outros campos dela.
