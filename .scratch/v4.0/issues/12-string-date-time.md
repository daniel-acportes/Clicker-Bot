# 12: String, Date e Time

**What to build:** as variáveis ganham os tipos String, Date (`dd/mm/aa`) e Time (`hh:mm:ss`), com "hoje" e "agora" como valores iniciais.

**Blocked by:** 11

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** regras e formatos de variáveis em `clicker_bot/app.py`, painel de variáveis e condição de variável na página do editor, `tests/`.
**Não toca:** dispositivo, agendamentos, histórico.

- [ ] String: só fixo (percorrer array vem no ticket 13); na condição, igual, diferente e contém.
- [ ] Date: fixo, "hoje" (lido no início da execução pelo relógio do dispositivo), progressivo e regressivo em dias com limite opcional, aleatório entre duas datas; sai como `dd/mm/aa`.
- [ ] Time: fixo, "agora", progressivo e regressivo em segundos, minutos ou horas (23:59:59 + 1 s vira 00:00:00), aleatório entre duas horas; sai como `hh:mm:ss`.
- [ ] Datas e horas comparam por `= ≠ < > ≤ ≥` com valor fixo ou outra variável do mesmo tipo.
- [ ] Valores inválidos no painel (31/02/26, 25:00:00) são recusados com o motivo.
