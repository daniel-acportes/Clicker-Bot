# 02: Janela do editor

**What to build:** o "+" da aba Fluxos e o "Editar" da gota do fluxo abrem o editor de fluxos numa janela própria, no lugar do popup. Nele o usuário troca ícone e nome, adiciona gravações pelo "+", vê os blocos como cartões em fila ligados por setas, configura velocidade e ciclos num painel lateral e salva ou descarta pelo ☰.

**Blocked by:** 01

**Status:** done

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** `clicker_bot/__main__.py` (segunda janela), uma página nova do editor em `clicker_bot/ui/`, a abertura do popup de fluxo em `clicker_bot/ui/fluxos.js` (removido), `clicker_bot/app.py` (abrir/fechar editor, trava do fluxo em edição), `tests/`, `tests/capturas.py`.
**Não toca:** execução, dispositivo, agendamentos, a aba Gravações.

- [x] O "+" da aba Fluxos abre o editor vazio, maximizado; o "Editar" abre o fluxo escolhido. O popup antigo não existe mais.
- [x] Só um editor fica aberto: pedir outro traz o aberto para a frente.
- [x] Com o editor aberto, a janela principal continua usável, mas executar ou apagar o fluxo em edição é recusado com o motivo.
- [x] O cabeçalho mostra o ícone (abre o seletor de ícones existente) e o nome editável; o ☰ na ponta direita revela Salvar e Descartar.
- [x] O "+" abre uma torre (como `design-ref/03`) com as categorias Decisões, Variáveis, Laços, Ações e Gravações; só Gravações está ativa, e lista as gravações com pesquisa.
- [x] Escolher uma gravação coloca o bloco abaixo do selecionado, ou no fim; os blocos aparecem como cartões de vidro em fila, com ícone, resumo e setas entre eles.
- [x] Clicar num cartão o seleciona (borda na cor de destaque) e abre o painel lateral de vidro com velocidade e ciclos ("até avançar" incluso), refletidos no cartão na hora.
- [x] O "⋯" do cartão aparece no hover e tem Duplicar e Apagar.
- [x] Salvar grava o fluxo (nome validado como hoje; fluxo novo nasce sem partição) e a janela principal se atualiza; salvar com um bloco de gravação que não existe mais é recusado, destacando o bloco. Fluxo sem blocos é recusado.
- [x] Fechar pelo × com alterações pergunta "Salvar / Descartar / Cancelar"; sem alterações, fecha direto.
- [x] O editor segue o tema e a cor de destaque da janela principal, inclusive quando trocados com ele aberto.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e o editor entra em `JANELAS` de `tests/capturas.py`.

## Comments

- Fechado nos commits f2cc03b (subagente Sonnet) e a8d43c9 (correção: o × do editor travava a janela; o handler `closing` agora chama `pedirFechar()` de outra thread). `salvar_fluxo(nome, blocos, original, icone)`; recusa de bloco volta como `{"motivo", "caminho"}`. Testes reais: `v2.py` (agora abre e fecha o editor de verdade) e `segundo_plano.py` sem falhas.
