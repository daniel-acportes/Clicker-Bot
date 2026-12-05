# 03: Atualizar pelo app

**What to build:** quando há versão nova publicada, o app mostra um botão que a baixa, instala e reabre o app.

**Blocked by:** 02

**Status:** resolved

**Classificação:** Opus inline (integração externa)

**Toca:** módulo novo de atualização, `clicker_bot/__main__.py`, `clicker_bot/ui/`, script de publicação, `tests/`.
**Não toca:** gravações, fluxos, execução.

- [x] O botão aparece só quando a última release tem número maior que o do app. A consulta é feita ao abrir e uma vez por dia.
- [x] Sem internet ou com resposta inesperada do GitHub, o app funciona normalmente e nada aparece.
- [x] "Atualizar" mostra o progresso, instala em silêncio e reabre o app com os dados intactos.
- [x] Um arquivo incompleto ou com hash diferente do informado pelo GitHub não é executado, e a tela diz que falhou.
- [x] Durante uma gravação, uma execução ou com gravação sem nome, a atualização é recusada com explicação.
- [x] Pelo código-fonte, o botão não aparece.
- [x] Um comando monta e publica a release. Ele só roda quando o usuário manda publicar.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
- [x] Teste real, depois da primeira publicação autorizada: atualizar de uma versão para a seguinte.

## Comments

- 2026-12-04: o caminho inteiro passou com um servidor local no lugar do GitHub (`testes_reais/atualizar.py`). O teste entre duas releases de verdade espera o usuário mandar publicar a primeira versão (`publicar.py`).

- 2026-12-04: com a 3.0.0 publicada, o app aberto pelo código-fonte como se fosse a 2.9.9 achou a release no GitHub, baixou, instalou e abriu a 3.0.0.
