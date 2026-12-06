# 04: Botão "+" de partição

**What to build:** um botão "+" nas abas Gravações e Fluxos cria uma partição vazia com o nome já em edição.

**Blocked by:** 03

**Status:** closed (done)

**Nota:** `App.criar_particao(tipo, nome)`; botão `.mais-particao` no fim das abas Gravações e Fluxos, com campo em pílula (Enter ou sair do campo confirmam, Esc ou sem nome descartam). O convite da partição vazia passou a ser "Nada aqui. Arraste um item para cá."

**Classificação:** Opus inline (pequeno)

**Toca:** abas Gravações e Fluxos, criação de partição em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, agendamentos, exportação.

- [x] O "+" cria uma partição aberta logo abaixo das outras, com o nome em edição.
- [x] Sem nome, ela é descartada; nome repetido na mesma aba é recusado como no renomear.
- [x] A partição criada fica vazia, minimizada no fim depois de confirmada, e recebe itens arrastados.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
