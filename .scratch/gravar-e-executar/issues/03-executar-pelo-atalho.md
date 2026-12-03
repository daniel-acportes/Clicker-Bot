# 03: Executar pelo atalho

**What to build:** o usuário seleciona uma gravação e aperta `F9` para executá-la com os ajustes salvos nela; `F9` de novo para.

**Blocked by:** 02

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** `clicker_bot/app.py`, o módulo do dispositivo real, avisos em `clicker_bot/ui/`, `tests/`.
**Não toca:** captura da gravação, formato do JSON.

- [ ] As etapas são enviadas na ordem, nas posições e nos intervalos gravados, divididos pela velocidade.
- [ ] Cada ciclo dura o total da gravação, incluindo as pausas do começo e do fim.
- [ ] Com ciclos nulos, repete até parar; com um número, para sozinho depois dele.
- [ ] Parar tem efeito em até 100 ms, mesmo no meio de uma pausa longa, e solta teclas e botões pressionados.
- [ ] Fechar o app durante a execução também para e solta tudo.
- [ ] Entradas geradas pela execução não disparam atalhos.
- [ ] Gravar e executar são exclusivos: durante um, o atalho do outro é ignorado.
- [ ] Sem gravação selecionada ou com resolução diferente da gravada, nada é enviado e o app volta com um aviso.
- [ ] O app minimiza e toca um som ao começar; toca um som e volta ao terminar.
- [ ] Teste real, avisando o usuário antes: um texto com acentos e combinações de teclas é reproduzido como foi digitado.
