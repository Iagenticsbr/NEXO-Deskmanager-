# Specs do Kiro por onda

Um spec por onda. Para abrir, crie um spec novo no Kiro com o nome indicado e cole o bloco "Pedido para o spec". O Kiro gera `requirements.md`, `design.md` e `tasks.md`; revise os três antes de executar.

Regras para os três arquivos:

- **requirements.md:** um requisito por issue, com o código (ex.: `IAG-172`) no título. Cada item de "Pronto quando" do cartão vira um critério de aceite em EARS. Exemplo, da IAG-46: *QUANDO o fornecedor colar 20 linhas do Excel e deixar 80 em branco, O SISTEMA DEVE aceitar o envio e marcar a proposta como parcial.*
- **design.md:** diga quais fluxos do Maestro, Tables e Embeds mudam, seguindo a skill da Desk. Liste à parte as mudanças de estrutura nas Tables, que o Ronaldo faz manualmente (regra 3 do SKILL.md).
- **tasks.md:** as tasks seguem a ordem das issues abaixo; a última task de cada issue é testar o "Pronto quando" e escrever o relatório de fechamento.

---

## Onda 1 · Cotação com o fornecedor (28/09 → 06/10)

**Nome do spec:** `nexo-desk-onda-1-cotacao`

**Pedido para o spec:**

> Crie o spec da Onda 1 do NEXO Desk usando os cartões IAG-42, IAG-172, IAG-46, IAG-171 e IAG-181 de `references/tarefas.md`, nessa ordem. Objetivo da onda: o comprador configura cada RFQ (prazos, template, SMTP e formulário do fornecedor) e o fornecedor responde num formulário tipo planilha, podendo cotar só parte dos itens. Restrições: a configuração é gravada na RFQ (snapshot); o acesso por token mágico e a atualização de proposta continuam iguais; salvar 100 itens tem que caber no limite de payload da Tables API. Fora de escopo: mapa comparativo, seleção e aprovação (Onda 3).

**Antes do spec, sem spec (vibe):** IAG-39, IAG-180, IAG-29 e IAG-179, todas pequenas, no mesmo dia.

**Pontos de atenção:** a IAG-46 é bloqueada pela IAG-172. Teste o limite de payload já na IAG-46.

---

## Onda 2 · Aprovação e visibilidade (06/10 → 15/10)

**Nome do spec:** `nexo-desk-onda-2-aprovacao`

**Pedido para o spec:**

> Crie o spec da Onda 2 do NEXO Desk usando os cartões IAG-38, IAG-37, IAG-31, IAG-34, IAG-35, IAG-36, IAG-40 e IAG-32 de `references/tarefas.md`, nessa ordem. Objetivo da onda: toda RC passa pelo aprovador indicado antes de Compras, cada comprador vê só as RCs da sua categoria e a cadeia de aprovação mostra quem aprovou cada etapa. Restrições: filtros de visibilidade e bloqueios no back-end; ninguém aprova a própria demanda; a etapa de aprovador indicado liga/desliga por empresa; a RC fica congelada depois de aprovada. Fora de escopo: ausência temporária e superaprovador (Onda 4).

**Pontos de atenção:** IAG-38 antes da IAG-37 e da IAG-34; IAG-31 antes da IAG-34, 36 e 40. Para a IAG-37, teste o acesso por URL direta de um comprador a uma RC de outra categoria.

---

## Onda 3 · Mapa, seleção e gestão de cotações (15/10 → 28/10)

**Nome do spec:** `nexo-desk-onda-3-selecao`

**Pedido para o spec:**

> Crie o spec da Onda 3 do NEXO Desk usando os cartões IAG-174, IAG-175, IAG-178, IAG-176, IAG-177, IAG-173, IAG-43 e IAG-44 de `references/tarefas.md`, nessa ordem. Objetivo da onda: o comprador compara as propostas no Mapa com insights da MIA, escolhe o vencedor por linha (podendo dividir quantidades), a seleção passa por aprovação conforme a faixa de valor e o sistema avisa vencedores e perdedores. Restrições: propostas parciais aparecem só nas linhas cotadas; ajuste de preço não reabre a proposta; o comprador não aprova a própria seleção; e-mails idempotentes e sem expor preços a quem perdeu. Fora de escopo: geração da OC (já existe) e PDF da OC (Nexo Azure).

**Pontos de atenção:** a IAG-173 depende do desenho do Rodrigo (prazo 16/10). Se não chegar, siga o cartão. A IAG-176 usa a cadeia de escalonamento da IAG-36 (Onda 2).

---

## Onda 4 · Refinos, MIA e Home (28/10 → 09/11)

**Nome do spec:** `nexo-desk-onda-4-refinos`

**Pedido para o spec:**

> Crie o spec da Onda 4 do NEXO Desk usando os cartões IAG-182, IAG-183, IAG-30, IAG-41, IAG-33 e IAG-47 de `references/tarefas.md`, nessa ordem, e termine com a validação ponta a ponta da IAG-45. Objetivo da onda: aprovações não travam (ausência temporária e superaprovador), centro de custo em cascata, MIA gerando templates de e-mail e uma home por perfil com chat da MIA e comandos de barra. Restrições: delegado e superaprovador não aprovam demanda própria; IAG-30 entrega primeiro o upload por planilha; IAG-33 só entra se o Rodrigo confirmar. Fora de escopo: conector do ERP sem acesso liberado pelo cliente.

**Pontos de atenção:** a IAG-47 é a mais complexa (dificuldade 5) e consome o que as outras entregaram. A IAG-45 fecha a fase: roteiro de teste ponta a ponta e validação com o Rodrigo até 11/11.
