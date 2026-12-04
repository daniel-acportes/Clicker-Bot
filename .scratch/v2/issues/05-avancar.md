# 05: Avançar

**What to build:** durante um fluxo, um atalho encerra a gravação atual e segue para a próxima.

**Blocked by:** 04

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet), com teste real feito pelo Opus

**Toca:** atalhos e execução em `clicker_bot/app.py`, `clicker_bot/dispositivo.py`, modal de atalhos em `clicker_bot/ui/`, `tests/`.
**Não toca:** captura, montagem de fluxos.

- [ ] O atalho inicial é `Ctrl+Shift+F9`. Ele interrompe a gravação atual na hora, sem terminar o ciclo, e solta teclas e botões presos.
- [ ] Ele funciona em gravações com repetição "até avançar" e com número fixo de ciclos.
- [ ] Na última gravação, segue para a próxima repetição do fluxo ou, se não houver, termina.
- [ ] A gravação seguinte só começa depois que o usuário solta as teclas do atalho. O atalho de executar ainda para o fluxo durante essa espera.
- [ ] Fora de um fluxo, o atalho não tem efeito no app.
- [ ] Ele aparece na tela de atalhos e pode ser trocado, com as mesmas recusas dos outros dois, inclusive repetir qualquer um deles.
- [ ] Um `config.json` da v1 mantém os dois atalhos escolhidos e ganha o terceiro. Se um deles já for `Ctrl+Shift+F9`, os três ficam diferentes entre si e a escolha do usuário é mantida.
- [ ] Teste real: com um fluxo de duas gravações, o atalho avança, e as entradas da segunda saem sem `Ctrl` nem `Shift`. Avisar o usuário antes: cerca de 20 segundos, com o app fechado.
