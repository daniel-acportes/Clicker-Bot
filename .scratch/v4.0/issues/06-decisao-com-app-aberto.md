# 06: Decisão com "app aberto"

**What to build:** a categoria Decisões do "+" cria um bloco de Decisão com os ramos ENTÃO e SENÃO lado a lado. Ele testa uma ou mais condições, todas com "e" ou todas com "ou", cada uma negável. A primeira condição disponível é "app aberto", com "Testar agora" e o resultado anotado no histórico.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** execução e formato da decisão em `clicker_bot/app.py`, `clicker_bot/dispositivo.py` (executáveis abertos), dispositivo falso, `clicker_bot/historico.py` (linha da decisão), a página do editor, `tests/`, `tests/capturas.py`.
**Não toca:** agendamentos, janela principal, outras condições.

- [ ] A decisão é desenhada com os ramos ENTÃO e SENÃO lado a lado, que se juntam embaixo; um ramo vazio mostra a área tracejada "solte um bloco aqui".
- [ ] Blocos entram num ramo pelo "+" (com o ramo selecionado) ou arrastando, e saem dele arrastando; apagar uma decisão com blocos dentro pede confirmação.
- [ ] No painel, o usuário adiciona condições, escolhe "e" ou "ou" para todas e nega cada uma.
- [ ] "App aberto": o app é escolhido numa lista dos executáveis abertos agora; ao executar, a condição vale pelo nome do executável, mesmo minimizado.
- [ ] A execução segue pelo ENTÃO quando o teste dá verdadeiro e pelo SENÃO quando dá falso, para "e", "ou" e negação.
- [ ] "Testar agora" esconde o editor, avalia e mostra verdadeiro ou falso.
- [ ] O histórico da execução ganha uma linha com cada decisão, o resultado e o ramo seguido.
- [ ] Salvar recusa uma decisão sem condição.
- [ ] Um fluxo com decisão não grava ponto de parada e sempre começa do começo.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e a captura do editor mostra uma decisão.
