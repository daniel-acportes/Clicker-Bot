# 01: Tempo de execução

**What to build:** além de "Até mandar parar" e "1–99", uma execução pode rodar por um tempo em horas, minutos e segundos, no popup da gravação, na repetição do fluxo e no agendamento.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** popup de execução e repetição do fluxo na tela, tela de agendamentos, validação e execução em `clicker_bot/app.py`, `clicker_bot/agendamentos.py`, `tests/`.
**Não toca:** captura, organização/partições, histórico, dispositivo.

- [ ] O popup da gravação, a repetição do fluxo e o agendamento têm uma terceira opção, com horas, minutos e segundos, de 00:00:01 a 23:59:59. Fora disso é recusado com explicação.
- [ ] A escolha fica salva na gravação, no fluxo e no agendamento, e volta ao reabrir o app. Arquivos antigos continuam abrindo.
- [ ] Acabado o tempo, nenhum ciclo novo começa; o ciclo em andamento termina e a execução acaba como "terminou" no histórico.
- [ ] O tempo conta do início da execução pelo relógio do dispositivo (teste com dispositivo falso, sem esperar de verdade).
- [ ] No fluxo, o tempo vale para o fluxo inteiro; o ciclo de cada gravação dentro do fluxo não ganha a opção.
- [ ] Parar pelo atalho antes do tempo continua funcionando.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e as telas mudadas aparecem em `tests/capturas.py`.
