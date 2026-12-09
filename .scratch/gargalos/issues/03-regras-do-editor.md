# 03: As regras do editor conferidas com o Python, e o editor.js por partes

**What to build:** o gargalo 3 da spec (`.scratch/gargalos/spec.md`).

**Blocked by:** 02.

**Status:** ready-for-agent

**Toca:** `clicker_bot/ui/editor.js` (dividido), `clicker_bot/ui/editor.html` (os `<script>`), `.githooks/testes.py`, `tests/test_hook.py`, um teste de contrato novo.
**Não toca:** o visual e o comportamento do editor, o Python além de constantes.
**Testes:** a suíte inteira; os testes reais `v2.py` e `segundo_plano.py`, porque muda `clicker_bot/ui/`.

- [ ] O editor guarda os limites dos laços uma vez só. Hoje `LIMITES` e `NUMERO_DO_LACO` repetem 99999 e 86400. O "Esperar", o prazo do "Clicar em" e o "Repetir" leem o `min`/`max` do próprio campo, em vez de repetir 0,1, 3600 e 999.
- [ ] Um teste de contrato abre o editor e confere contra as constantes do Python: o `max` e o `maxlength` dos campos, os limites dos laços do JS e o `temPontos` do JS contra o `tem_pontos` do Python, numa tabela de blocos que cobre cada caso da regra.
- [ ] O `editor.js` se divide em arquivos por parte, no padrão dos scripts da janela principal (`gravacoes.js`, `fluxos.js`...), carregados em ordem pelo `editor.html`. Cada arquivo leva o nome do teste de tela que o cobre, quando há um.
- [ ] O hook roda todos os `test_tela_editor*` para um `editor_*.js` sem testes com o nome dele, como faz com a janela principal.
- [ ] `v2.py` e `segundo_plano.py` passam.

## Comments
