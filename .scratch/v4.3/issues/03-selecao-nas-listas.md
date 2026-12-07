# 03: Seleção por caixa nas abas de gravações e fluxos

**What to build:** arrastar com o botão direito na lista de gravações ou de fluxos desenha a mesma caixa; os itens que ela toca entram na Seleção, que se move para outra partição ou se exclui com uma confirmação só. Spec: `.scratch/v4.3/spec.md`, histórias 17 a 26.

**Blocked by:** None (can start immediately). Pode rodar em paralelo com o 01.

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd). Ler o DESIGN.md e abrir as imagens de `design-ref/` antes de mexer na tela; dizer no retorno quais imagens abriu.

**Toca:** páginas da janela principal (`clicker_bot/ui/comum.js`, `arrastar.js`, `gravacoes.js`, `fluxos.js`, `index.html`, `style.css`), `clicker_bot/app.py` só se faltar algo para mover ou excluir em lote, `tests/`.
**Não toca:** a página do editor, o arquivo do fluxo.

- [ ] Arrastar mais de 10 px com o botão direito na lista desenha a caixa (mesma aparência da do editor, tokens do DESIGN.md); um clique com o direito num item, sem arrastar, continua abrindo o menu dele.
- [ ] Os itens que a caixa toca, em qualquer partição, ficam selecionados e destacados; com Ctrl, somam-se. Esc, um clique fora ou trocar de aba limpa a seleção.
- [ ] Com seleção, aparece uma barra com a contagem, "Excluir" e um jeito de limpar a seleção.
- [ ] Arrastar um selecionado leva todos para a partição e a posição soltas, na ordem atual.
- [ ] Excluir (botão ou Delete) pede uma única confirmação com a contagem e segue as regras e os avisos da exclusão de um item, como o de gravação usada em fluxos.
- [ ] Funciona igual nas duas abas.
