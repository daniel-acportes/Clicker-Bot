# 02: Ponto de parada

**What to build:** um fluxo interrompido lembra em qual gravação e repetição parou; ao executá-lo de novo à mão, o usuário escolhe continuar dali ou começar do começo.

**Blocked by:** 01

**Status:** closed (done)

**Nota:** ponto em `pontos_de_parada/<fluxo>.json` (`gravacao`, `repeticao`, a partir de 0); `executar(continuar)` dispara o evento "ponto" e a janela abre o popup. A tela bloqueada não interrompe uma execução em curso no código atual; quando o envio falha, cai em erro, que mantém o ponto.

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** execução de fluxo e salvar/renomear/excluir fluxo em `clicker_bot/app.py`, popup na tela, `tests/`.
**Não toca:** gravação avulsa, agendamentos (só o modo de chamar a execução), organização, dispositivo.

- [x] Ao começar cada gravação de um fluxo, o ponto de parada (gravação do fluxo e repetição) é escrito num arquivo próprio do fluxo.
- [x] Interrompido pelo atalho, por erro ou pela tela bloqueada, o ponto de parada fica. Simular o app fechado no meio (sem passar pelo fim) também o mantém.
- [x] Executar à mão um fluxo com ponto de parada mostra "Continuar da gravação N de M" e "Do começo". Continuar recomeça no início daquela gravação, na repetição guardada.
- [x] "Do começo", o fim normal do fluxo (inclusive pelo tempo de execução), salvar o fluxo de novo, renomeá-lo ou excluí-lo apagam o ponto de parada.
- [x] Um agendamento executa o fluxo do começo, sem popup, e não apaga o ponto de parada.
- [x] Gravação avulsa não tem ponto de parada.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e o popup entra em `tests/capturas.py`.
