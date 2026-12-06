# 03: Área infinita e arrastar

**What to build:** a área de montagem do editor vira um quadro infinito como no Figma: rolar, dar zoom, mover a vista e centralizar. Os blocos mudam de lugar na fila arrastando, e o teclado tem Delete, Ctrl+S e Esc.

**Blocked by:** 02

**Status:** done

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** a página do editor em `clicker_bot/ui/`, `tests/`.
**Não toca:** `clicker_bot/app.py`, dispositivo, janela principal.

- [x] A roda do mouse rola a vista; Ctrl+roda dá zoom entre 25% e 200%, em torno do cursor; arrastar o fundo move a vista.
- [x] O botão "centralizar" enquadra o fluxo inteiro, e o editor abre assim.
- [x] Arrastar um cartão mostra onde ele vai entrar e, ao soltar, muda a ordem na fila; o arquivo salvo reflete a ordem nova.
- [x] Delete apaga o bloco selecionado; Ctrl+S salva; Esc tira a seleção ou fecha o painel lateral.
- [x] Movimentos seguem o `DESIGN.md` (mola, nada some de repente), e o checklist do §5 foi conferido.

## Comments

- Fechado no commit 804d588 (subagente Sonnet), junto na v4.0 em 6e3ad41. Alvo de soltura = posição numa fila `[data-fila]` com o caminho na árvore (`listaDe(caminho)`). `v2.py` sem falhas.
