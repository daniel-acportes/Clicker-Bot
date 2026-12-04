# 07: Regravar

**What to build:** no menu de uma gravação, "Regravar" grava de novo e salva por cima da antiga, depois de uma confirmação.

**Blocked by:** 01

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet)

**Toca:** gravar e salvar em `clicker_bot/app.py`, menu e modais em `clicker_bot/ui/`, `tests/`.
**Não toca:** execução, fluxos, `clicker_bot/dispositivo.py`.

- [ ] "Regravar" no menu em gota começa a gravar como o botão de gravar: o app minimiza, e o atalho de gravar termina.
- [ ] Ao terminar, o app pergunta se substitui a gravação, dizendo o nome dela, em tom de perigo.
- [ ] Confirmar troca etapas, duração e resolução, e mantém nome, velocidade e ciclos. A gravação fica selecionada.
- [ ] Até a confirmação, o arquivo antigo fica intacto. Se salvar falhar, ele continua inteiro, e a nova não se perde.
- [ ] Cancelar pede confirmação antes de descartar a nova, como em uma gravação sem nome. A antiga continua como estava.
- [ ] Se nada for gravado, a antiga continua como estava, e o app avisa.
- [ ] Gravar normalmente depois de uma regravação, concluída ou descartada, cria uma gravação nova.
