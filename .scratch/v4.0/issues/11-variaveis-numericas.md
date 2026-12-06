# 11: Variáveis numéricas

**What to build:** "+ → Variáveis" abre o painel de variáveis do fluxo, onde o usuário cria variáveis int e double com regra fixa, progressiva, regressiva ou aleatória. O bloco "Próximo valor" as avança, e elas podem ser usadas em condições, no texto digitado e no nome do print guardado.

**Blocked by:** 10

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** formato e execução em `clicker_bot/app.py`, painel de variáveis e condição de variável na página do editor, `tests/`.
**Não toca:** dispositivo, agendamentos, histórico.

- [ ] O painel cria, edita, renomeia e apaga variáveis; o nome começa com letra, só tem letras, números e `_`, e é único sem diferenciar maiúsculas.
- [ ] int e double: fixo; progressivo e regressivo com inicial, passo e limite opcional (passou do limite, volta ao inicial); aleatório entre mínimo e máximo incluídos, double com 2 casas.
- [ ] Cada execução começa no valor inicial; o valor continua entre as repetições do fluxo; só o bloco "Próximo valor" o muda (o primeiro avanço sai do inicial para o seguinte).
- [ ] O bloco "Próximo valor de X" entra pelo painel; variáveis fixas não o oferecem.
- [ ] `{nome}` no digitar texto e no nome do print é trocado pelo valor; double sai com vírgula e 2 casas; `{nome}` inexistente impede salvar.
- [ ] Condição de variável: com valor fixo ou outra variável numérica, por `= ≠ < > ≤ ≥`, em decisões e no "Repetir até".
- [ ] Apagar uma variável em uso é recusado, listando onde; renomear troca em blocos, textos e condições.
- [ ] Um fluxo com variável não grava ponto de parada.
