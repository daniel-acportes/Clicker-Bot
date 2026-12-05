# 07: Agendamentos rodam no horário

**What to build:** o `App` guarda agendamentos e executa cada um no horário, com as regras de atraso. Ainda sem tela.

**Blocked by:** 01

**Status:** resolved

**Classificação:** Delegável (Sonnet), com teste real feito pelo Opus

**Toca:** módulo novo de agendamentos, execução, renomear e excluir em `clicker_bot/app.py`, hora e tela de bloqueio em `clicker_bot/dispositivo.py`, `clicker_bot/__main__.py`, `.gitignore`, `tests/`.
**Não toca:** captura, `clicker_bot/ui/`.

- [x] Um agendamento em dias da semana roda em cada um deles. O de data única roda uma vez e fica desligado.
- [x] Datas passadas ou a mais de um ano são recusadas, assim como horário, dias, repetições (1 a 99) ou antecedência (0 a 60) inválidos.
- [x] As repetições são as do agendamento, e a velocidade é a salva na gravação.
- [x] Um fluxo com item "até avançar" é recusado ao agendar e também na hora de rodar.
- [x] Com a tela bloqueada, ou o app gravando, executando ou fechado, ele roda assim que der, em até 10 minutos. Depois disso é cancelado, com o motivo em uma notificação, e nunca roda em dobro.
- [x] Dois no mesmo horário rodam em sequência.
- [x] Dá para não rodar só a próxima ocorrência. A seguinte roda normalmente.
- [x] Renomear a gravação ou o fluxo atualiza os agendamentos. Excluir exclui os agendamentos dele.
- [x] A seleção do usuário não muda quando um agendamento roda. O atalho de executar o interrompe.
- [x] A janela sai da frente ao começar e não volta no fim.
- [x] Um arquivo de agendamentos danificado gera aviso e não impede o uso do app.
- [x] Teste real: um agendamento para o minuto seguinte digita em uma janela de teste. Avisar o usuário antes.

## Comments

- 2026-12-04: teste real passou (`testes_reais/agendar.py`). A tela bloqueada foi conferida só no estado desbloqueado: bloquear o PC impediria os outros testes.

- 2026-12-04: com a tela bloqueada de verdade, `tela_bloqueada()` passou de falso para verdadeiro.
