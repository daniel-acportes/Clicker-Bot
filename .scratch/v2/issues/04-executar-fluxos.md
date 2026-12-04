# 04: Executar fluxos

**What to build:** o usuário seleciona um fluxo e o executa pelo botão ou pelo atalho de executar, com a repetição escolhida.

**Blocked by:** 03

**Status:** resolved

**Classificação:** Delegável (Sonnet)

**Toca:** seleção e execução em `clicker_bot/app.py`, popup de execução em `clicker_bot/ui/`, `tests/`.
**Não toca:** captura, `clicker_bot/dispositivo.py`.

- [x] Há uma só seleção no app: selecionar um fluxo tira a seleção da gravação, e vice-versa.
- [x] O atalho executa o item selecionado, sem popup, mesmo com a outra aba aberta.
- [x] As gravações rodam em ordem, cada uma com a velocidade e os ciclos do fluxo, ignorando os ajustes da gravação original. Não há pausa extra entre elas nem entre as repetições.
- [x] Ao executar um fluxo pelo botão, o popup mostra só a repetição: de 1 a 99 ou até parar, começando em 1. A escolha fica salva no fluxo.
- [x] O título do popup mostra o nome do que vai rodar, gravação ou fluxo.
- [x] O atalho de executar para o fluxo inteiro na hora e solta teclas e botões presos.
- [x] Se uma gravação do fluxo não existir, estiver danificada ou tiver outra resolução, nada é enviado ao dispositivo, e o aviso diz qual é.
- [x] Um fluxo sem gravações não executa, e o app avisa.
- [x] Executar uma gravação continua como na v1.
