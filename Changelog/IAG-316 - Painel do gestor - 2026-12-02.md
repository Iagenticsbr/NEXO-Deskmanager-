# Changelog

Entrega: IAG-316, painel de report do gestor na tela **Sala de comando > Visão geral e dashboards** do Nexo.
Ambiente: homologação `iagenticshmg`, Maestro 8543. A produção não foi alterada.

## [Unreleased] - 2026-11-30

Publicado no hmg. Aguarda revisão do cliente interno e aprovação antes de ir para a produção.

### Added
- 02/12: **Período personalizado** ao lado de 30d / 90d / 12m / Tudo. Abre um calendário para escolher De e Até (os dois dias entram), com atalhos 7 dias, 15 dias, Este mês e Mês passado. Vale para todas as abas, inclusive os Históricos, e a comparação usa o período anterior de mesmo tamanho. Prints: `Docs/IAG-316 - Painel do gestor - 2026-12-02/IAG-316 - Painel do gestor - 2026-12-02 - print periodo personalizado.png`. Vídeo: `Docs/IAG-316 - Painel do gestor - 2026-12-02/IAG-316 - Painel do gestor - 2026-12-02 - video periodo personalizado.mp4`.
- Filtros de **categoria** e **comprador** no topo da Visão geral. Valem para todas as abas, menos os Históricos.
- **8 indicadores do gestor**, cada um com meta, situação (na meta, atenção, fora da meta), variação contra o período anterior de mesmo tamanho e mini gráfico dos últimos 12 meses:
  - valor comprado (OC);
  - saving realizado;
  - spend sob gestão (OC com 2 ou mais propostas);
  - compras fora do processo (OC sem RC ou sem cotação);
  - ciclo RC → OC;
  - cotações no SLA;
  - backlog em aberto;
  - aprovação de RC.
- Quadro **Precisa de decisão**: RCs aguardando aprovação há 3 dias ou mais, cotações fora do SLA e OCs com erro no ERP, com responsável e dias parado.
- **Evolução mensal** do valor em OC (12 meses).
- **Equipe**: por comprador, cotações abertas, atrasadas e concluídas, % no SLA, ciclo e saving.
- **Onde vai o dinheiro**: valor em OC por categoria, top 5 fornecedores e concentração dos 3 maiores.
- Botão **Baixar report da reunião (PDF)**: baixa o report em PDF, de 1 a 2 páginas, com resumo (melhorou, piorou, fora da meta), indicadores, pendências, equipe e gastos. Exemplo: `Docs/IAG-316 - Painel do gestor - 2026-12-02/IAG-316 - Painel do gestor - 2026-12-02 - report da reuniao (exemplo).pdf`.
- Metas configuráveis sem mexer no código, por um registro na Table 21 (`CFG:metas_painel`). Enquanto não houver, a tela usa metas padrão e avisa.
- Proposta da tela: `Docs/IAG-316 - Painel do gestor - 2026-12-02/IAG-316 - Painel do gestor - 2026-12-02 - proposta.md`.
- Prints antes e depois: `Docs/IAG-316 - Painel do gestor - 2026-12-02/`.
- Scripts de publicação, teste e prints: `Nexo Skills Desk/deskskills/_revisao/iag316_painel_gestor/`. A publicação tem simulação sem gravar, backup antes e volta da versão anterior.

### Changed
- 02/12: funil de compras no formato de funil (barras centralizadas) e calculado a partir das RCs abertas no período, mostrando até onde cada uma chegou (RFQ e OC). Antes cada etapa contava tudo do período e o funil podia ficar invertido.
- 01/12: o report da reunião passou de HTML para **PDF**, gerado no navegador. Se a biblioteca de PDF não carregar, a tela baixa a versão HTML.
- Os 8 números soltos da Visão geral (RCs, aguardando aprovação, cotações, OCs, valor, saving, fora do SLA) foram substituídos pelos 8 indicadores do gestor.
- "Casos críticos" virou **Precisa de decisão**, agora com responsável e mais tipos de pendência.
- "Ciclo médio RC → OC" da aba Estratégico passa a considerar também RCs abertas antes do período.

### Fixed
- 02/12: o texto "comparado com ... a ..." mostrava como fim do período anterior o primeiro dia do período atual. Agora mostra o último dia do período anterior.
- 01/12: a hora do "Gerado em" no report usa o horário local (antes vinha do servidor, 3 h à frente).

### Removed
- Nada removido das outras abas. Uso, Saving, Negociações e SLA, Estratégico e os 3 Históricos continuam iguais.

## Observações
- Os números antigos foram conferidos com dados de teste e deram iguais aos da versão anterior nos 4 períodos (30d, 90d, 12m, tudo).
- Na primeira publicação, a página abriu como texto por cerca de 10 minutos. A plataforma devolve a página codificada quando o HTML tem estilo de impressão. Corrigido removendo esse estilo. O caso ficou registrado na memória do projeto.
- Os dados do hmg mostram lacunas que a tela agora deixa visíveis: 28,9% das OCs sem RC ou cotação ligada, valor de OC sem categoria e cotações sem comprador responsável.
- Pendente: definir as metas com o time, revisão e aprovação, levar para a produção (Maestro 8704) e rodar a regressão.
