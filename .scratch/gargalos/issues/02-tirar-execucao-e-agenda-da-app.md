# 02: Tirar o executor e os agendamentos da App

**What to build:** o gargalo 2 da spec (`.scratch/gargalos/spec.md`) e os itens 3 e 4 da auditoria (`.scratch/auditoria/auditoria-2026-12-09.md`).

**Blocked by:** 01.

**Status:** ready-for-agent

**Toca:** `clicker_bot/app.py`, `clicker_bot/regras.py` (novo), `clicker_bot/execucao.py` (novo), `clicker_bot/agendamentos.py`, os testes e os testes reais que importam de `clicker_bot.app` o que sair dele.
**Não toca:** `clicker_bot/ui/`, `clicker_bot/__main__.py`, os métodos públicos da `App`.
**Testes:** a suíte inteira.

- [ ] As funções e constantes soltas de `app.py` (validar, ler, escrever e transformar gravações, fluxos e blocos) vão, sem mudar, para `clicker_bot/regras.py`. `app.py` importa delas o que usa.
- [ ] O executor (de `_rodar` a `_ciclo`, as `_condicao_*` e as `_acao_*`) vira a classe `Execucao`, em `clicker_bot/execucao.py`. O estado de uma execução (variáveis, prints temporários, pilha de fluxos, parar e avançar) fica nela, não na `App`. A `App` cria uma por execução, guarda a thread e é avisada no fim.
- [ ] O "Testar agora" do editor avalia a condição pela mesma `Execucao`, sem uma segunda cópia das `_condicao_*`.
- [ ] A máquina dos agendamentos (a lista, as esperas, os motivos, os avisos, conferir, tratar e esquecer) vira a classe `Agenda`, em `agendamentos.py`. A `App` passa a ela só o que é dela: o impedimento, preparar a execução e o motivo de um alvo não servir. Os métodos públicos da `App` continuam os mesmos e só repassam a chamada, com a trava. (Item 3 da auditoria.)
- [ ] `agendamentos.JANELA` ganha o `shortcut:` do horário de verão. (Item 4 da auditoria.)
- [ ] A suíte inteira passa sem que um teste mude de sentido. Só mudam imports e o lugar onde um teste injeta uma falha de escrita.

## Comments
