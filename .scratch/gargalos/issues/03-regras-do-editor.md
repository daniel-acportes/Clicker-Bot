# 03: As regras do editor conferidas com o Python, e o editor.js por partes

**What to build:** o gargalo 3 da spec (`.scratch/gargalos/spec.md`).

**Blocked by:** 02.

**Status:** ready-for-agent

**Toca:** `clicker_bot/ui/editor.js` (dividido em `editor_*.js`), `clicker_bot/ui/editor.html` (os `<script>` e o `max` do "Repetir"), `.githooks/testes.py`, `tests/test_hook.py`, `tests/test_tela_editor_contrato.py` (novo).
**Não toca:** o visual e o comportamento do editor, o Python.
**Testes:** a suíte inteira; os testes reais `v2.py` e `segundo_plano.py`, porque muda `clicker_bot/ui/`.

- [x] O editor guarda os limites dos laços uma vez só. Hoje `LIMITES` e `NUMERO_DO_LACO` repetem 99999 e 86400. O "Esperar", o prazo do "Clicar em" e o "Repetir" leem o `min`/`max` do próprio campo, em vez de repetir 0,1, 3600 e 999.
- [x] Um teste de contrato abre o editor e confere contra as constantes do Python: o `max` e o `maxlength` dos campos, os limites dos laços do JS e o `temPontos` do JS contra o `tem_pontos` do Python, numa tabela de blocos que cobre cada caso da regra.
- [x] O `editor.js` se divide em arquivos por parte, no padrão dos scripts da janela principal (`gravacoes.js`, `fluxos.js`...), carregados em ordem pelo `editor.html`.
- [x] O hook roda todos os `test_tela_editor*` para qualquer `editor_*.js`.
- [ ] `v2.py` e `segundo_plano.py` passam.

## Comments

- **Os pedaços são fatias do arquivo antigo, na mesma ordem.** O código que roda ao carregar usa as constantes do começo (`painel`, `area`, `fila`), e o `iniciar()` precisa vir por último. Fatias consecutivas, carregadas em ordem, dão o mesmo programa. A única troca de lugar foram os handlers do formulário de variáveis, que estavam depois dos valores próprios e foram para `editor_variaveis.js`. Eles não rodam nada ao carregar. Pedaços: `editor.js` (constantes, estado, cartões, desfazer, seleção), `editor_campos.js`, `editor_variaveis.js`, `editor_valores_proprios.js`, `editor_marcar.js`, `editor_quadro.js` e `editor_comandos.js` (adicionar, menu, torre, salvar, teclado e o início).
- **O hook trata todo `editor_*.js` como o editor inteiro,** em vez de procurar testes com o nome do pedaço. Um pedaço muda o que os outros usam, e `test_tela_editor_variaveis.py` sozinho não cobre os valores próprios nem os arrays.
- **Como o contrato confere:** o teste pergunta ao Python se ele aceita o valor na borda do campo e recusa um passo além. Não compara com constantes, porque a maior parte dos limites do Python são números dentro das funções de validação. Ele foi conferido mudando um limite do HTML, um do `LIMITES` e um caso do `temPontos`: os três falharam.
- `test_tela_listas_selecao.py::test_delete_exclui_e_voltar_nao_exclui_nada` falhava quando rodava sozinho, também na `main` (b8607ee), e às vezes na suíte inteira. Ele apertava Delete com o modal ainda saindo, depois do "Cancelar", e o Delete não chegava à lista. Como o hook roda a suíte inteira para uma mudança em `.githooks/`, o commit deste ticket parava nele. Ganhou as duas esperas que faltavam: o modal sumir e voltar.
