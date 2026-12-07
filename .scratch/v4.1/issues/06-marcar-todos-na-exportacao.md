# 06: Marcar todos na exportação

**What to build:** na janela de exportar, uma caixinha no título dos grupos "Gravações" e "Fluxos" marca ou desmarca todos os itens visíveis do grupo. Spec: histórias 39 a 42.

**Blocked by:** None (can start immediately)

**Status:** done

**Classificação:** Opus inline (só a página, pequeno)

**Toca:** página principal (janela de exportar: html, js, css), `tests/`.
**Não toca:** `clicker_bot/app.py`, editor.

- [x] Cada grupo tem uma caixinha no título que marca todos quando nem todos estão marcados, e desmarca todos quando todos estão.
- [x] Ela fica no estado intermediário com parte do grupo marcada, e acompanha as marcações feitas item a item.
- [x] Com busca ou filtro de partição, age só sobre os itens visíveis, e o estado dela reflete só eles.
- [x] Funciona pelo teclado e tem nome acessível; segue o checkbox do DESIGN.md.

## Comments

- Fechado no commit seguinte a e3daf0b (Opus inline), "Fecha o ticket 06". Um botão `role="checkbox"` (`.marcar-todos`) no `legend` de cada grupo, com `aria-checked` true/false/mixed e ícone `check_box`/`check_box_outline_blank`/`indeterminate_check_box`; nome acessível "Marcar todas as gravações" e "Marcar todos os fluxos". Age só nos `.opcao` visíveis e se recalcula ao filtrar e a cada item marcado. `App.exportar` não mudou. 4 testes novos em `tests/test_tela_exportar.py`; suíte 2012 passed.
