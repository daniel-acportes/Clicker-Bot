# 07: Temas

**What to build:** o usuário escolhe claro, escuro ou sistema, e uma cor de destaque.

**Blocked by:** 01

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, configuração em `clicker_bot/app.py`, `tests/`.
**Não toca:** gravação e execução.

- [ ] O modal segue `design-ref/04-modal-temas.png`.
- [ ] A escolha é aplicada com transição e continua valendo depois de reabrir o app, sem flash do tema errado.
- [ ] A cor de destaque tinge borda, brilho, tile e botão ativo, nos dois modos.
- [ ] Uma cor com contraste menor que 3:1 com o fundo é tratada como manda o §2.3 do `DESIGN.md`.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
