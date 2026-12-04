# 03: Atualizar pelo app

**What to build:** quando há versão nova publicada, o app mostra um botão que a baixa, instala e reabre o app.

**Blocked by:** 02

**Status:** ready-for-agent

**Classificação:** Opus inline (integração externa)

**Toca:** módulo novo de atualização, `clicker_bot/__main__.py`, `clicker_bot/ui/`, script de publicação, `tests/`.
**Não toca:** gravações, fluxos, execução.

- [ ] O botão aparece só quando a última release tem número maior que o do app. A consulta é feita ao abrir e uma vez por dia.
- [ ] Sem internet ou com resposta inesperada do GitHub, o app funciona normalmente e nada aparece.
- [ ] "Atualizar" mostra o progresso, instala em silêncio e reabre o app com os dados intactos.
- [ ] Um arquivo incompleto ou com hash diferente do informado pelo GitHub não é executado, e a tela diz que falhou.
- [ ] Durante uma gravação, uma execução ou com gravação sem nome, a atualização é recusada com explicação.
- [ ] Pelo código-fonte, o botão não aparece.
- [ ] Um comando monta e publica a release. Ele só roda quando o usuário manda publicar.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
- [ ] Teste real, depois da primeira publicação autorizada: atualizar de uma versão para a seguinte.
