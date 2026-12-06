# 05: Executar em outra resolução

**What to build:** uma gravação feita em outra resolução roda: o app troca a resolução do Windows temporariamente, avisa no início e restaura no fim (ADR 0003).

**Blocked by:** 02

**Status:** ready-for-agent

**Classificação:** Opus inline (integração com o Windows)

**Toca:** `clicker_bot/dispositivo.py` (modos aceitos, monitores, escala, trocar e restaurar), preparo e fim da execução em `clicker_bot/app.py`, dispositivo falso dos testes, `tests/`, um teste real novo.
**Não toca:** tela (além do texto do aviso), organização, exportação.

- [ ] Com um monitor e o modo aceito, executar uma gravação de outra resolução troca a resolução antes da primeira etapa e restaura depois: ao terminar, ao parar, com erro e ao sair do app.
- [ ] A troca é temporária (sem gravar no registro).
- [ ] O aviso de início diz para qual resolução a tela vai mudar; agendamentos trocam sem perguntar.
- [ ] Modo não aceito: recusa com "A gravação precisa da tela em L×A, que este monitor não aceita."
- [ ] Com vários monitores e área diferente da gravada: recusa como hoje, explicando que a troca só funciona com um monitor.
- [ ] Num fluxo com resoluções diferentes, tudo é conferido antes de começar e a troca acontece entre as gravações.
- [ ] Gravações novas guardam a escala do Windows; escala diferente avisa no início e executa; gravação sem escala não avisa.
- [ ] Teste real: troca e restauração de verdade, com o usuário avisado antes.
