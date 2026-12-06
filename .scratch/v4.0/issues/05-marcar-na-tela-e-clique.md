# 05: Marcar na tela e clique

**What to build:** o botão "Marcar na tela" mostra um print congelado em tela cheia, onde o usuário clica num ponto ou arrasta uma área com uma lupa para precisão. Com isso entra a ação de clique, e o fluxo passa a guardar a resolução em que os pontos foram marcados.

**Blocked by:** 04

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** `clicker_bot/__main__.py` (janela de marcar), `clicker_bot/app.py` (resolução do fluxo, clique na execução), `clicker_bot/dispositivo.py` (print para marcar), dispositivo falso, a página do editor, `tests/`, `tests/capturas.py`, `testes_reais/`.
**Não toca:** histórico, agendamentos, condições.

- [ ] "Marcar na tela" esconde o editor e mostra o print da tela, congelado, em tela cheia por cima de tudo; nenhum clique chega aos apps de baixo.
- [ ] Clicar devolve um ponto; arrastar devolve uma área; Esc cancela sem mudar nada; o editor volta com as coordenadas preenchidas.
- [ ] Uma lupa perto do cursor mostra os pixels ampliados e a coordenada.
- [ ] Ação de clique: botão esquerdo, direito ou do meio, simples ou duplo, no ponto marcado; o dispositivo recebe o movimento e os cliques ali.
- [ ] O primeiro ponto marcado grava no fluxo a resolução (pela escolha "Gravar em"); marcar de novo e executar trocam para ela e restauram depois, com as regras do ADR 0003; um fluxo sem pontos não tem resolução.
- [ ] Salvar recusa um clique sem ponto, destacando-o.
- [ ] A tela de marcar entra em `JANELAS` de `tests/capturas.py`, e o checklist do §5 foi conferido.
- [ ] Teste real (avisado antes): marcar um ponto e uma área e executar um clique de verdade.
