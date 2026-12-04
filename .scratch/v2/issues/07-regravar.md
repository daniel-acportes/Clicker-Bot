# 07: Regravar

**What to build:** no menu de uma gravação, "Regravar" grava de novo e salva por cima da antiga, depois de uma confirmação.

**Blocked by:** 01

**Status:** resolved

**Classificação:** Delegável (Sonnet)

**Toca:** gravar e salvar em `clicker_bot/app.py`, menu e modais em `clicker_bot/ui/`, `tests/`.
**Não toca:** execução, fluxos, `clicker_bot/dispositivo.py`.

- [x] "Regravar" no menu em gota começa a gravar como o botão de gravar: o app minimiza, e o atalho de gravar termina.
- [x] Ao terminar, o app pergunta se substitui a gravação, dizendo o nome dela, em tom de perigo.
- [x] Confirmar troca etapas, duração e resolução, e mantém nome, velocidade e ciclos. A gravação fica selecionada.
- [x] Até a confirmação, o arquivo antigo fica intacto. Se salvar falhar, ele continua inteiro, e a nova não se perde.
- [x] Cancelar pede confirmação antes de descartar a nova, como em uma gravação sem nome. A antiga continua como estava.
- [x] Se nada for gravado, a antiga continua como estava, e o app avisa.
- [x] Gravar normalmente depois de uma regravação, concluída ou descartada, cria uma gravação nova.
