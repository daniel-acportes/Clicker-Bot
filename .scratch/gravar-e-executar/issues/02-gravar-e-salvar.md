# 02: Gravar e salvar

**What to build:** o usuário aperta `Ctrl+F9` ou o botão de gravar, faz a tarefa, aperta `Ctrl+F9` de novo, dá um nome e a gravação aparece na lista, salva em JSON.

**Blocked by:** 01

**Status:** ready-for-agent

**Classificação:** Opus inline (integração com o Windows)

**Toca:** `clicker_bot/app.py`, o módulo do dispositivo real, `clicker_bot/ui/`, `tests/`.
**Não toca:** execução de gravações.

- [ ] Cliques de qualquer botão, scroll e teclas viram etapas com tempo; as de mouse têm posição em pixels físicos.
- [ ] Apertar e soltar são etapas separadas, e o caminho do cursor não é gravado.
- [ ] A duração total inclui as pausas antes da primeira etapa e depois da última.
- [ ] Nenhuma tecla do atalho vira etapa, inclusive o soltar de `Ctrl` após iniciar e o apertar de `Ctrl` antes de parar.
- [ ] O atalho funciona com o app minimizado e não chega ao programa em foco.
- [ ] O app minimiza e toca um som ao começar; toca um som e volta ao terminar.
- [ ] Nome vazio, repetido (sem diferenciar maiúsculas) ou inválido como nome de arquivo no Windows é recusado no modal, e nada é sobrescrito.
- [ ] Cancelar o nome pede confirmação antes de descartar.
- [ ] Uma gravação sem etapas não é salva, e o app avisa.
- [ ] O JSON guarda resolução, duração, ajustes padrão (1×, até parar) e etapas.
- [ ] A gravação salva fica selecionada.
- [ ] O botão de gravar (hover e foco) e o modal de nome avisam que tudo que foi digitado, inclusive senhas, fica em texto legível.
- [ ] Teste real, avisando o usuário antes: digitar um texto com acentos durante a gravação não altera o que aparece no programa.
