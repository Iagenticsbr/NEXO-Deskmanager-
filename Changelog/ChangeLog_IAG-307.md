# Changelog

## [Unreleased] - 2026-12-01
IAG-307 · Tela de parecer técnico do requisitante. Publicado só no `iagenticshmg`; iagentics e cvhhmg ainda não.

### Added
- Compras pode pedir o parecer técnico do requisitante pelo dossiê da RFQ (bloco "Parecer técnico do requisitante"), com mensagem opcional
- Tela "Parecer técnico" para o requisitante, aberta pelo menu Requisições ou pelo aviso em Minhas requisições
- Comentário geral e comentário por fornecedor, com rascunho que pode ser salvo e retomado
- Anexo de laudos e especificações por fornecedor ou no geral (PDF, imagem, Word, Excel, TXT ou CSV, até 3 MB cada), com clique ou arrastar e soltar
- Remoção de anexo enviado por engano enquanto o parecer está pendente
- Botão "Devolver para Compras" com o parecer Aprovado, Aprovado com ressalvas ou Reprovado; ressalvas e reprovação exigem comentário geral
- Resultado do parecer, comentários e laudos visíveis para Compras no dossiê da RFQ
- Novo pedido de parecer na mesma RFQ abre outro ciclo e guarda os anteriores no histórico
- E-mail ao requisitante quando Compras pede o parecer e a Compras quando o parecer é devolvido, pelo SMTP configurado no Nexo
- Ação `ParecerTecnico` na Central de Compradores, com sessão assinada: só o requisitante dono da RFQ abre e responde; só comprador ou master pede e consulta, respeitando a categoria do comprador

### Changed
- Tela de parecer refeita no visual do Nexo: campos, cartões por fornecedor, resumo em blocos e parecer em cartões coloridos
- Botão nativo de arquivo trocado por caixa "Escolher laudo ou arraste o arquivo aqui", com envio automático e vários arquivos de uma vez

### Fixed
- Tela de parecer aberta pelo menu ficava presa em "Carregando"

**Limitações conhecidas:**
- O parecer só informa Compras: não bloqueia seleção, aprovação nem OC.
- O link do e-mail leva ao login do Nexo, não ao parecer direto.
- O e-mail não foi testado: o hmg não tem SMTP.
- Anexo removido some do Nexo, mas continua guardado na RC do Desk, porque a API de arquivos não tem exclusão.
