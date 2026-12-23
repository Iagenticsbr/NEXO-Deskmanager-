# Changelog
Entrega: módulo de contratos do Nexo, compra por contrato até a OC, e integração com ERP pré-pronta.
Ambiente: homologação `iagenticshmg`. Maestros novos 9620 e 9629; alterados 8530 e 8533. A produção não foi alterada.
Documentação: `Docs/Contratos - Compra por contrato - 2026-12-23/README.md`.

## [Unreleased] - 2026-12-23
Revisão de uso e jornada. Publicado no hmg, com a chave desligada.
### Added
- Aviso no sino para o comprador responsável, quando há item esperando, e para quem pediu, quando a OC sai ou o item vai para cotação.
- Aviso diário de contrato perto do fim (`CRON_contratos_alerta`, 8h), uma vez por contrato e fase.
- Saldo livre na lista de contratos e histórico de preços separado no detalhe.
- Guia dos primeiros passos na tela e três formas de começar um contrato: PDF, RFQ ou digitação.
### Changed
- Formulário em blocos, com campos obrigatórios marcados e erro mostrado no próprio campo.
- A emissão mostra quantas OCs vão sair e o total antes de confirmar.
- A RC mostra o valor que será usado na aprovação.
- Telas adaptadas ao celular; botões de gravação só para comprador e master.
### Fixed
- Contrato com unidade fora da lista da RC (ex.: "fardo") nunca era oferecido. A unidade agora vem da mesma lista da RC.
- Preço mudado pela edição completa não ia para o histórico.
- Contrato era ativado sem conferir se o fornecedor e o código do item existiam no cadastro e no catálogo.
- Mensagem de erro cobria o botão de salvar.
### Removed
- Janelas do navegador para motivo, preço e confirmação, trocadas por janelas do Nexo.

## [Unreleased] - 2026-12-21
Primeira versão. Publicado no hmg, com a chave desligada.
### Added
- Cadastro de contratos com itens, localidade, prazo, teto opcional e anexo, com leitura do PDF por OCR e regras, sem IA.
- Oferta de contrato na RC, desvio na aprovação, liberação pelo comprador, divisão entre fornecedores e uma OC por contrato.
- Reserva e estorno de saldo, exportação da OC em CSV e registro manual do número do ERP.
- Chave com três modos: desligada, só pilotos e ligada para todos.
- Integração com ERP pré-pronta: 16 ERPs e a opção "Outro", chaves cifradas e teste de conexão. A troca de dados está bloqueada.
- Tables 92 a 98 e os itens **Contratos** e **Integração com ERP** no menu.
### Changed
- 8530 `PARSE_Aprovar_RC`: com a chave ligada, item com contrato aceito vai para o comprador em vez de abrir RFQ.
- 8533: script que oferece o contrato no envio da RC e duas linhas de menu.
### Fixed
- Nada corrigido.
### Removed
- Nada removido.

## Observações
- Testes em simulador: 31 de 31 nas regras e 19 de 19 nas telas. No hmg, só leituras e bloqueios. Falta uma RC real de ponta a ponta com piloto.
- A regressão do repositório não foi rodada.
- Para desfazer: escolher **Desligada** em Contratos > Configuração. Os backups do 8530, 8533 e 9620 foram feitos antes de cada publicação e estão com o agente desk-master, fora do repositório.
- Pendente: Agente Autônomo consultar contratos; envio ao ERP; aviso por e-mail; levar para outros ambientes.
- Entrega sem número de issue informado.
