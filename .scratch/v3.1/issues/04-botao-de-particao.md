# 04: Botão "+" de partição

**What to build:** um botão "+" nas abas Gravações e Fluxos cria uma partição vazia com o nome já em edição.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Opus inline (pequeno)

**Toca:** abas Gravações e Fluxos, criação de partição em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, agendamentos, exportação.

- [ ] O "+" cria uma partição aberta logo abaixo das outras, com o nome em edição.
- [ ] Sem nome, ela é descartada; nome repetido na mesma aba é recusado como no renomear.
- [ ] A partição criada fica vazia, minimizada no fim depois de confirmada, e recebe itens arrastados.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
