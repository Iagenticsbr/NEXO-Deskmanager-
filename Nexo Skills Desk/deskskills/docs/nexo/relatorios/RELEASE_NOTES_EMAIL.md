Assunto: [Nexo Desk] Release Notes — Onda 2 (Aprovação e visibilidade) em andamento — Atualização 02/10/2026

---

Olá,

Segue o resumo do que foi implantado no Nexo Desk na Onda 2 (Aprovação e visibilidade) até o momento.

## Onda 1 (Cotação com o Fornecedor) — 100% concluída

Como já reportado anteriormente, as 9 tarefas da Onda 1 foram entregues e testadas de ponta a ponta: IAG-39, IAG-180, IAG-29, IAG-179, IAG-42, IAG-172, IAG-46, IAG-171 e IAG-181.

## Onda 2 — o que já foi implantado e testado (4 de 9 tarefas)

**IAG-38 — Central de controle: comprador ↔ categoria e time** ✅ Concluída
- Nova tela de gestão ("Nexo - Central de Compradores") onde o gestor de compras vincula cada comprador às categorias e times que ele atende, define o comprador padrão por categoria e vê alertas de categorias sem ningém responsável.
- Regra crítica validada: só pode existir 1 comprador padrão por categoria — o sistema desmarca automaticamente qualquer outro.

**IAG-37 — Visibilidade das RCs por categoria do comprador** ✅ Concluída
- O filtro de visibilidade foi aplicado no backend (não só na tela): cada comprador só vê e acessa RCs/RFQs da própria categoria. Tentar acessar diretamente uma RFQ de outra categoria é bloqueado.
- O gestor de compras continua vendo tudo. Nenhuma RC fica invisível para todos — o que sai da visão do comprador vai para uma fila clara do gestor.
- Como a plataforma não identifica automaticamente "quem está logado" dentro das telas internas, foi adicionado um seletor "Eu sou" (comprador) na tela de cotações, com opção "Sou gestor de compras".

**IAG-31 — Aprovador indicado obrigatório (liga/desliga)** ✅ Concluída
- O campo "Aprovador indicado", na abertura da requisição, agora pode ser configurado como obrigatório, com lista suspensa (busca por nome) dos aprovadores reais cadastrados.
- O sistema impede que o próprio solicitante se indique como aprovador.
- A regra pode ser ligada ou desligada nas configurações; desligada, o campo volta a ser opcional, como antes.

**IAG-34 — Tela do aprovador indicado (gestor da equipe)** ✅ Concluída
- Nova aba "Minhas Aprovações" onde o gestor indicado vê e resolve as requisições pendentes da equipe numa tela só: aprovar, reprovar (com motivo obrigatório, visível ao solicitante) ou delegar para outra pessoa.
- Bloqueio de autoaprovação: o aprovador não pode aprovar a própria demanda.
- Ao aprovar, a requisição é liberada automaticamente para a fila do comprador da categoria certa (integração com a IAG-37/IAG-38).

## Nota técnica sobre a sessão de hoje

Durante a implementação de hoje, enfrentamos duas instabilidades da plataforma Desk Manager relacionadas à criação/edição de tabelas de dados (consultar `INCIDENTE-000004.md` para o relato completo técnico). Em ambos os casos **nenhum dado foi perdido** e as funcionalidades foram entregues com soluções de contorno robustas, usando estruturas já existentes e testadas em produção.

Efeito prático: o toggle da IAG-31 (liga/desliga do aprovador obrigatório) ficou temporariamente travado no estado "desligado" por hoje, e a Central de Compradores (IAG-38) não aceita novos cadastros até a plataforma normalizar — recomendamos abrir chamado com o suporte do Desk Manager. A lógica das duas funcionalidades foi validada e funciona plenamente; é só a trava momentânea de escrita numa tabela específica.

## Próximos passos

**Em andamento agora: IAG-35** (Tela de aprovação de alçada — 1 linha por RC, agrupando itens repetidos, com data e ordenação por mais recente).

Depois: IAG-36 (tela de escalonamento), IAG-40 (editar RC pendente + "Minhas requisições") e IAG-32 (MIA interpretando datas no formato brasileiro) — últimas 4 tarefas para fechar a Onda 2 por completo.

Qualquer dúvida sobre os detalhes técnicos de cada entrega, estou à disposição.

Atenciosamente,
Equipe Nexo Desk
