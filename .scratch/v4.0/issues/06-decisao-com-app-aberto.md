# 06: Decisão com "app aberto"

**What to build:** a categoria Decisões do "+" cria um bloco de Decisão com os ramos ENTÃO e SENÃO lado a lado. Ele testa uma ou mais condições, todas com "e" ou todas com "ou", cada uma negável. A primeira condição disponível é "app aberto", com "Testar agora" e o resultado anotado no histórico.

**Blocked by:** 03

**Status:** done

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** execução e formato da decisão em `clicker_bot/app.py`, `clicker_bot/dispositivo.py` (executáveis abertos), dispositivo falso, `clicker_bot/historico.py` (linha da decisão), a página do editor, `tests/`, `tests/capturas.py`.
**Não toca:** agendamentos, janela principal, outras condições.

- [x] A decisão é desenhada com os ramos ENTÃO e SENÃO lado a lado, que se juntam embaixo; um ramo vazio mostra a área tracejada "solte um bloco aqui".
- [x] Blocos entram num ramo pelo "+" (com o ramo selecionado) ou arrastando, e saem dele arrastando; apagar uma decisão com blocos dentro pede confirmação.
- [x] No painel, o usuário adiciona condições, escolhe "e" ou "ou" para todas e nega cada uma.
- [x] "App aberto": o app é escolhido numa lista dos executáveis abertos agora; ao executar, a condição vale pelo nome do executável, mesmo minimizado.
- [x] A execução segue pelo ENTÃO quando o teste dá verdadeiro e pelo SENÃO quando dá falso, para "e", "ou" e negação.
- [x] "Testar agora" esconde o editor, avalia e mostra verdadeiro ou falso.
- [x] O histórico da execução ganha uma linha com cada decisão, o resultado e o ramo seguido.
- [x] Salvar recusa uma decisão sem condição.
- [x] Um fluxo com decisão não grava ponto de parada e sempre começa do começo.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e a captura do editor mostra uma decisão.

## Comments

- Fechado no commit aa48e6a (subagente Sonnet). Formato: `{"tipo":"decisao","juncao":"e|ou","condicoes":[{"tipo":"app","app":"x.exe","negar":false}],"entao":[...],"senao":[...]}`. Extensão: `CONDICOES` e `App._condicao_<tipo>` em `app.py`, `App.testar_condicao`, `CONDICOES` em `editor.js`. Linhas do histórico gravadas em `execucao.json` (`linhas`), lidas por `App.linhas_da_execucao`; a tela do histórico ainda não as mostra. Ramo vazio é aceito ao salvar (decisão sem SENÃO). Suíte 1504 passed; `v2.py` sem falhas.
