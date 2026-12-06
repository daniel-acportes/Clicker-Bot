# 13: Arrays

**What to build:** as variáveis ganham o tipo array de int, double, String, Date ou Time. Um array é uma lista digitada ou a junção de outros arrays, e uma variável comum pode percorrê-lo.

**Blocked by:** 12

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** regras de variáveis em `clicker_bot/app.py`, painel de variáveis na página do editor, `tests/`.
**Não toca:** dispositivo, agendamentos, histórico.

- [ ] Um array tem um tipo de item e uma lista digitada (`[2,3,6,4,8,1]`), com cada item validado pelo tipo.
- [ ] Um array pode ser a junção, em ordem, de dois ou mais arrays do mesmo tipo; mudar um original muda a junção; juntar um array a si mesmo, direta ou indiretamente, é recusado.
- [ ] Arrays não mudam na execução e não têm "Próximo valor".
- [ ] Uma variável comum do mesmo tipo pode percorrer um array: progressiva (do primeiro ao último, volta ao primeiro), regressiva (do último ao primeiro, volta ao último) ou aleatória (pode repetir).
- [ ] String passa a aceitar "percorrer array".
- [ ] Apagar um array usado numa junção ou numa variável é recusado, listando onde.
