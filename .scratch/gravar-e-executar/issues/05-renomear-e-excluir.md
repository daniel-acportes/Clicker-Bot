# 05: Renomear e excluir

**What to build:** cada gravação tem um menu de ações para renomear e excluir.

**Blocked by:** 02

**Status:** resolved

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, renomear e excluir em `clicker_bot/app.py`, `tests/`.
**Não toca:** captura e execução.

- [x] O menu abre pelo tile e segue o "menu em gota" do `DESIGN.md`.
- [x] Renomear muda o nome na lista e no arquivo, mantendo etapas e ajustes, com as mesmas regras de nome do ticket 02.
- [x] Excluir pede confirmação em tom de perigo; cancelar mantém o arquivo.
- [x] Excluir a gravação selecionada limpa a seleção.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
