# Changelog

## [Unreleased] - 2026-12-02
IAG-309 · Parecer técnico na Seleção e no Dossiê, com prazo e lembrete. Publicado só no `iagenticshmg`; iagentics e cvhhmg ainda não.

### Added
- Prazo de revisão do parecer técnico em dias úteis, com padrão de 3 dias úteis
- Campo "Prazo do parecer técnico" em Administração > Aprovação do gestor, para o master definir o padrão (1 a 30 dias úteis)
- Campo de prazo no pedido de parecer do dossiê, para Compras trocar o padrão (0 a 30 dias úteis; 0 vence no mesmo dia)
- Lembrete automático ao requisitante na rotina das 08:00, uma vez por dia útil, a partir do vencimento e até ele devolver o parecer
- Histórico do parecer no dossiê, com pedidos, lembretes e devoluções de todos os pedidos, e se a devolução foi no prazo
- Cartão do parecer técnico no topo da aba Seleção, antes da escolha do vencedor: resultado, comentários por fornecedor e laudos, ou o aviso de parecer pendente com o vencimento
- Vencimento e selo "Prazo vencido" na tela de parecer do requisitante, no aviso de Minhas requisições e no bloco do dossiê

### Fixed
- E-mails do parecer técnico liam as colunas de porta e senha do SMTP trocadas e falhavam quando havia conta configurada

**Limitações conhecidas:**
- O cálculo de dias úteis não considera feriados.
- O parecer continua só informando Compras: a Seleção fica liberada mesmo com parecer pendente ou reprovado.
- O lembrete não é enviado se a cotação já estiver aprovada.
