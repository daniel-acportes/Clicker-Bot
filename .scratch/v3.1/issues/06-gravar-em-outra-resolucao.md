# 06: Gravar em outra resolução

**What to build:** o usuário escolhe em qual resolução gravar, para montar no PC dele gravações para um PC de outra tela.

**Blocked by:** 05

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** tela principal (escolha "Gravar em"), início e fim da gravação em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, organização, exportação, a API de resolução do dispositivo (usa a do ticket 05).

- [ ] "Gravar em" lista "Resolução atual" (padrão) e só os modos que o monitor aceita; a escolha fica salva.
- [ ] Gravar pelo botão ou pelo atalho troca para a resolução escolhida antes de capturar e restaura ao terminar, ao cancelar ou se o app sair.
- [ ] A gravação salva guarda a resolução escolhida, e executá-la nessa resolução não troca nada.
- [ ] Com vários monitores, só "Resolução atual" está disponível.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e a tela entra em `tests/capturas.py`.
- [ ] Teste real: gravar em 1920×1080 no monitor 2560×1080, com o usuário avisado antes.
