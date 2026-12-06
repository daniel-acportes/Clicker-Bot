# 02: Janela do editor

**What to build:** o "+" da aba Fluxos e o "Editar" da gota do fluxo abrem o editor de fluxos numa janela própria, no lugar do popup. Nele o usuário troca ícone e nome, adiciona gravações pelo "+", vê os blocos como cartões em fila ligados por setas, configura velocidade e ciclos num painel lateral e salva ou descarta pelo ☰.

**Blocked by:** 01

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** `clicker_bot/__main__.py` (segunda janela), uma página nova do editor em `clicker_bot/ui/`, a abertura do popup de fluxo em `clicker_bot/ui/fluxos.js` (removido), `clicker_bot/app.py` (abrir/fechar editor, trava do fluxo em edição), `tests/`, `tests/capturas.py`.
**Não toca:** execução, dispositivo, agendamentos, a aba Gravações.

- [ ] O "+" da aba Fluxos abre o editor vazio, maximizado; o "Editar" abre o fluxo escolhido. O popup antigo não existe mais.
- [ ] Só um editor fica aberto: pedir outro traz o aberto para a frente.
- [ ] Com o editor aberto, a janela principal continua usável, mas executar ou apagar o fluxo em edição é recusado com o motivo.
- [ ] O cabeçalho mostra o ícone (abre o seletor de ícones existente) e o nome editável; o ☰ na ponta direita revela Salvar e Descartar.
- [ ] O "+" abre uma torre (como `design-ref/03`) com as categorias Decisões, Variáveis, Laços, Ações e Gravações; só Gravações está ativa, e lista as gravações com pesquisa.
- [ ] Escolher uma gravação coloca o bloco abaixo do selecionado, ou no fim; os blocos aparecem como cartões de vidro em fila, com ícone, resumo e setas entre eles.
- [ ] Clicar num cartão o seleciona (borda na cor de destaque) e abre o painel lateral de vidro com velocidade e ciclos ("até avançar" incluso), refletidos no cartão na hora.
- [ ] O "⋯" do cartão aparece no hover e tem Duplicar e Apagar.
- [ ] Salvar grava o fluxo (nome validado como hoje; fluxo novo nasce sem partição) e a janela principal se atualiza; salvar com um bloco de gravação que não existe mais é recusado, destacando o bloco. Fluxo sem blocos é recusado.
- [ ] Fechar pelo × com alterações pergunta "Salvar / Descartar / Cancelar"; sem alterações, fecha direto.
- [ ] O editor segue o tema e a cor de destaque da janela principal, inclusive quando trocados com ele aberto.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e o editor entra em `JANELAS` de `tests/capturas.py`.
