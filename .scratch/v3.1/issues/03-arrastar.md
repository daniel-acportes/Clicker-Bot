# 03: Arrastar itens e partições

**What to build:** o usuário organiza gravações e fluxos arrastando: para dentro de uma partição, entre partições, para fora, reordenando dentro da partição, e reordena as partições.

**Blocked by:** None (can start immediately)

**Status:** closed (done)

**Nota:** `posicao` por item em `organizacao.json`; arrasto por pointer events em `ui/arrastar.js`; `mover_item` e `ordenar_particoes` no App. Sem alternativa por teclado para reordenar (o "Editar" continua mudando a partição).

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** abas Gravações e Fluxos na tela, arquivo de organização e listagem em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, popups de execução, agendamentos, formato dos arquivos de gravação e de fluxo.

- [x] A ordem dos itens de cada partição e dos sem partição fica no arquivo de organização e volta ao reabrir. Itens sem posição vêm em ordem alfabética, depois dos posicionados; item novo entra no fim.
- [x] Arrastar um item para outra partição, para "sem partição" ou para outra posição muda partição e posição.
- [x] Soltar um item numa partição vazia minimizada a coloca nele, e ela volta ao normal.
- [x] Arrastar o título de uma partição muda a ordem das partições. "Sem partição" fica fixo no topo; as vazias seguem no fim.
- [x] Renomear, regravar, excluir e "Editar" continuam funcionando e respeitam a ordem.
- [x] Falha ao gravar o arquivo de organização não perde nada e é avisada.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e o estado de arrastar aparece em `tests/capturas.py`.
