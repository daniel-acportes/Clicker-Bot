# 02: Desfazer no editor

**What to build:** Ctrl+Z no editor volta o fluxo aberto à mudança anterior, até 10 vezes. Spec: `.scratch/v4.3/spec.md`, histórias 27 a 36.

**Blocked by:** 01 (mesmo arquivo; o desfazer cobre mover e apagar a seleção).

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd).

**Toca:** página do editor (`clicker_bot/ui/editor.js`), `tests/`.
**Não toca:** `clicker_bot/app.py`, as listas, o arquivo do fluxo.

- [ ] Toda mudança no fluxo aberto (adicionar, mover, apagar, campo do painel, variáveis, valores próprios) passa por um ponto só, que guarda uma cópia do fluxo antes dela; no máximo 10 cópias.
- [ ] Ctrl+Z volta à cópia anterior, inclusive com o cursor num campo do painel (o desfazer do campo não age à parte); sem cópias, não faz nada.
- [ ] Uma digitação seguida no mesmo campo é um passo só; mover ou apagar a seleção inteira é um passo só; selecionar, mover a vista e dar zoom não são passos.
- [ ] Depois de desfazer, o painel aberto mostra os valores desfeitos, ou fecha se o bloco sumiu.
- [ ] O histórico continua depois de salvar e se apaga ao fechar o editor; desfazer não grava nada (é preciso salvar).
- [ ] 11 mudanças seguidas de 11 Ctrl+Z deixam o fluxo como estava depois da primeira mudança.
