# 08: Tela de agendamentos

**What to build:** a aba "Agendamentos", parecida com o despertador do celular, para criar, editar, desligar e excluir agendamentos.

**Blocked by:** 07

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, `tests/`.
**Não toca:** regras de horário, `clicker_bot/dispositivo.py`.

- [ ] Cada agendamento é um cartão com hora grande, dias ou data, o que vai rodar e uma chave de ligar. O topo mostra quanto falta para o próximo.
- [ ] O botão "+" abre a janela: hora em colunas que giram (também pelo teclado), dias ou data, gravação ou fluxo, repetições e antecedência do aviso.
- [ ] O calendário não deixa escolher data passada nem a mais de um ano.
- [ ] Desligar um agendamento semanal pergunta "Desabilitar só por hoje?" se ele ainda for rodar hoje; se não, "Só na próxima vez (segunda, 8:00)?". A outra resposta o desliga de vez.
- [ ] Um cartão pausado só na próxima vez mostra quando volta e pode ser religado antes.
- [ ] Excluir pede confirmação em tom de perigo. Excluir uma gravação ou um fluxo agendado lista os agendamentos que saem junto.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e as telas entram em `tests/capturas.py`.
