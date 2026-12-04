# 06: Renomear e excluir gravações usadas em fluxos

**What to build:** os fluxos acompanham quando uma gravação é renomeada ou excluída.

**Blocked by:** 03

**Status:** resolved

**Classificação:** Delegável (Sonnet)

**Toca:** renomear e excluir em `clicker_bot/app.py`, modal de excluir em `clicker_bot/ui/`, `tests/`.
**Não toca:** captura e execução, `clicker_bot/dispositivo.py`.

- [x] Renomear uma gravação troca o nome em todos os fluxos que a usam, mantendo ordem, velocidade e ciclos.
- [x] A confirmação de excluir lista os fluxos que usam a gravação. Sem nenhum, fica como na v1.
- [x] Cancelar não altera a gravação nem os fluxos.
- [x] Confirmar tira todas as ocorrências da gravação dos fluxos. Um fluxo que ficar vazio continua salvo.
- [x] Se renomear ou excluir a gravação falhar, os fluxos não mudam.
- [x] Se um fluxo não puder ser atualizado, o app avisa qual é.
