# 04: Editar, com ícone

**What to build:** o menu de cada gravação e fluxo passa a ter só "Excluir" e "Editar". "Editar" reúne nome e ícone e, nas gravações, regravar.

**Blocked by:** None (can start immediately)

**Status:** resolved

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, listas, renomear e excluir em `clicker_bot/app.py`, `.gitignore`, `tests/`.
**Não toca:** captura, execução, formato dos arquivos de gravação e de fluxo.

- [x] O menu mostra "Excluir gravação" (ou "fluxo") em cima e "Editar gravação" (ou "fluxo") embaixo, como no `design-ref/07`.
- [x] "Editar gravação" segue o `design-ref/08`: nome, ícone com busca e grade, e o botão "Regravar". Regravar mantém nome, ícone e ajustes.
- [x] A janela de criar e editar fluxo ganha a escolha do ícone.
- [x] A busca acha ícones pelo nome em inglês, entre todos os da fonte, e os mais comuns também em português ("casa", "planilha").
- [x] Ícones inexistentes são recusados pelo `App`. Sem escolha, valem os de hoje.
- [x] O ícone continua ao renomear e some ao excluir. Um arquivo de ícones danificado não impede o uso do app.
- [x] Cancelar não altera nada.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e as telas entram em `tests/capturas.py`.
