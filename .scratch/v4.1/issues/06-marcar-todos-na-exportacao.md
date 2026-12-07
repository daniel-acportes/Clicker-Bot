# 06: Marcar todos na exportação

**What to build:** na janela de exportar, uma caixinha no título dos grupos "Gravações" e "Fluxos" marca ou desmarca todos os itens visíveis do grupo. Spec: histórias 39 a 42.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Opus inline (só a página, pequeno)

**Toca:** página principal (janela de exportar: html, js, css), `tests/`.
**Não toca:** `clicker_bot/app.py`, editor.

- [ ] Cada grupo tem uma caixinha no título que marca todos quando nem todos estão marcados, e desmarca todos quando todos estão.
- [ ] Ela fica no estado intermediário com parte do grupo marcada, e acompanha as marcações feitas item a item.
- [ ] Com busca ou filtro de partição, age só sobre os itens visíveis, e o estado dela reflete só eles.
- [ ] Funciona pelo teclado e tem nome acessível; segue o checkbox do DESIGN.md.
