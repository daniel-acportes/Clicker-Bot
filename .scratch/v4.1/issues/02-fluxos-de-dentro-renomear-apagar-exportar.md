# 02: Fluxos de dentro: renomear, apagar, exportar e importar

**What to build:** renomear e apagar um fluxo atualizam os blocos Fluxo dos outros fluxos, e exportar um fluxo leva os fluxos de dentro dele. Spec: histórias 31 a 34.

**Blocked by:** 01

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (renomear, apagar, exportar, importar), página principal só se o aviso de apagar precisar, `tests/`.
**Não toca:** editor, execução, `clicker_bot/dispositivo.py`, janela de exportar (ticket 06).

- [ ] Renomear um fluxo troca o nome nos blocos Fluxo de todos os outros fluxos, em qualquer profundidade.
- [ ] Apagar um fluxo usado em outros avisa quais são, como hoje com gravações, e tira os blocos Fluxo dele desses fluxos.
- [ ] Exportar um fluxo leva, em qualquer profundidade, os fluxos de dentro, mais as gravações e as imagens de referência de todos.
- [ ] Importar traz esses fluxos com as regras de nome repetido de hoje, e os blocos Fluxo dos importados apontam para os nomes com que eles entraram.
