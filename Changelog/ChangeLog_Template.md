# Changelog

## [Unreleased]
### Added
- Agente de cotação passa a comparar propostas por prazo de entrega

## [1.4.0] - 2026-11-27
### Added
- Integração com ERP via API (leitura de pedidos)
### Changed
- Timeout do orquestrador subiu de 30s para 60s
### Fixed
- Duplicidade de fornecedor no cadastro por CNPJ com máscara
### Removed
- Endpoint legado `/v1/quotes`