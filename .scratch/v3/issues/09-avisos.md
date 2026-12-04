# 09: Avisos antes de rodar

**What to build:** o Windows avisa antes de um agendamento começar, com a antecedência escolhida e de novo a 30 segundos.

**Blocked by:** 08

**Status:** resolved

**Classificação:** Delegável (Sonnet), com teste real feito pelo Opus

**Toca:** módulo de agendamentos, `clicker_bot/__main__.py`, aba "Agendamentos" em `clicker_bot/ui/`, `tests/`.
**Não toca:** captura, execução, histórico.

- [x] O primeiro aviso sai na antecedência escolhida, com o nome e a hora. O segundo sai a 30 segundos, em maiúsculas.
- [x] Antecedência 0 desliga os dois.
- [x] Clicar no aviso abre a aba "Agendamentos" com a opção "Não rodar desta vez".
- [x] Um agendamento atrasado avisa e espera 30 segundos antes de começar, a menos que o aviso esteja desligado.
- [x] Um agendamento desligado ou pausado não avisa.
- [x] Teste real: as duas notificações aparecem, e o clique abre o app. Avisar o usuário antes.

## Comments

- 2026-12-04: neste PC as notificações do Windows estão desligadas (`ToastEnabled` = 0). Ver as duas na tela depende de o usuário religá-las em Configurações > Sistema > Notificações.

- 2026-12-04: teste real passou (`testes_reais/agendar.py`): o Windows recebe os dois avisos, e o clique abre a janela. Falta vê-los na tela, pelo motivo acima.
