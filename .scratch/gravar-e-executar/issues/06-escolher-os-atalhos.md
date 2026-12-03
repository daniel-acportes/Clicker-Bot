# 06: Escolher os atalhos

**What to build:** o usuário escolhe a tecla ou combinação para gravar e para executar.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** `clicker_bot/app.py`, atalhos no módulo do dispositivo real, modal em `clicker_bot/ui/`, `tests/`.
**Não toca:** formato do JSON das gravações.

- [ ] O modal mostra os dois atalhos atuais e captura o novo quando o usuário o pressiona.
- [ ] O novo atalho vale na hora e continua valendo depois de reabrir o app.
- [ ] Sem escolha salva, valem `Ctrl+F9` e `F9`.
- [ ] São recusados, com explicação: atalho igual ao outro; letra, número ou espaço sem `Ctrl` ou `Alt`; atalho já usado por outro programa. O atalho anterior continua valendo.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
- [ ] Teste real, avisando o usuário antes: os atalhos trocados iniciam e param a gravação e a execução.
