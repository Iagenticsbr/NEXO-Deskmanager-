p = r'C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\memory.md'
s = open(p, encoding='utf-8').read()
novo = """### 2026-10-07 — Bug RFQs sumidas corrigido + suite de regressao + portais por perfil + MIA na Home

**REGRA DE PROCESSO:** apos CADA task/deploy rodar `python nexo-regressao/regress.py --ui` (18 verificacoes; sai com codigo 1 se algo quebrar). Sem isso a task nao e considerada concluida.

**Bug:** 8195 `PARSE_Listar/Dossie` ficaram "estritos" (patches8, 06/10): comprador sem vinculo de categoria (ou qualquer operador que a casca mandava em chaveOperador) recebia 0 RFQs. Fix `_revisao/fix_8195_visibilidade.py`: identidade vem do ctx HMAC (PARSE_ConfigNX + CST_NX_SECRET/CST_NX_MASTERS no 8195); master = tudo; so restringe se o master vinculou categorias ao comprador; erro/sem config = mostra tudo (fail-open).

**Novo:** 8704 Sala de Comando (acao Dashboards, master-only, 5 abas); 8784: LerConfigNexo/SalvarConfigNexo (flag `aprovacao_gestor` em Table 21, evento ConfigNexo; Table 28 segue travada p/ escrita), ListarFornecedores/ImportarFornecedores (CSV), MiaHome (guard nivel 'qualquer', escopo por perfil, rastreio de RC, intencao de compra, fallback IA); 8238: form com select "Sugerir aprovador" (so aparece com a flag ligada; lista = usuarios com perfil gestor), casca `_revisao/shell_v3.html` (home = chat MIA, menu retratil por perfil, views do 8276/8784 por item de menu, frame 'mia' para todos).
Ronaldo Bueno = master (CST_NX_MASTERS). Backups em _revisao/backups/REV-*.

---

"""
open(p, 'w', encoding='utf-8').write(novo + s)
print('ok')
