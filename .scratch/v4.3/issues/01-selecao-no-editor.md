# 01: Seleção por caixa no editor, para mover e excluir

**What to build:** arrastar com o botão direito sobre o fundo do editor desenha uma caixa transparente com contorno tracejado; os cartões que ela toca entram na Seleção, que se move como uma fila só ou se apaga com Delete. Spec: `.scratch/v4.3/spec.md`, histórias 1 a 16; ADR 0004 (árvore de blocos encaixados).

**Blocked by:** None (can start immediately). Pode rodar em paralelo com o 03.

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd). Ler o DESIGN.md e abrir as imagens de `design-ref/` antes de mexer na tela; dizer no retorno quais imagens abriu.

**Toca:** página do editor (`clicker_bot/ui/editor.*`), `tests/`.
**Não toca:** `clicker_bot/app.py`, as listas (`comum.js`, `arrastar.js`, `gravacoes.js`, `fluxos.js`), o arquivo do fluxo, desfazer (ticket 02).

- [ ] Arrastar mais de 10 px com o botão direito sobre o fundo desenha a caixa (transparente, contorno tracejado, tokens do DESIGN.md); menos que isso não faz nada, e o menu do navegador não abre.
- [ ] Ao soltar, os cartões que a caixa toca, mesmo em parte, ficam selecionados e destacados; com Ctrl, somam-se à seleção atual. Esc durante a caixa cancela sem mudar a seleção. A vista rola sozinha na borda.
- [ ] Com mais de um bloco selecionado, o painel lateral fecha; um clique simples num bloco ou no fundo volta ao comportamento de hoje.
- [ ] Arrastar um selecionado leva todos para a posição solta, juntos, na ordem do fluxo, mesmo vindos de ramos diferentes; decisões e laços levam o que têm dentro; um selecionado dentro de outro selecionado vai dentro dele, sem duplicar; soltar dentro de um bloco da própria seleção não é aceito.
- [ ] Delete apaga todos os selecionados de uma vez, sem confirmação (fora de campos de texto).
- [ ] O leitor de tela anuncia quantos blocos estão selecionados.
- [ ] O fluxo salvo depois de mover ou apagar a seleção é o esperado (conferido pelo que o editor grava).
