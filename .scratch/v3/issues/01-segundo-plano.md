# 01: Segundo plano

**What to build:** fechar a janela mantém o app funcionando, com um ícone perto do relógio do Windows para reabrir ou sair.

**Blocked by:** None (can start immediately)

**Status:** resolved

**Classificação:** Opus inline (integração com o Windows)

**Toca:** `clicker_bot/__main__.py`, `fechar` em `clicker_bot/app.py`, `testes_reais/`, `tests/`, `CLAUDE.md`.
**Não toca:** captura, execução, `clicker_bot/ui/`.

- [x] O × esconde a janela, e o app some da barra de tarefas. Os atalhos continuam valendo.
- [x] Clicar no ícone mostra a janela, sem ficar em branco. O menu dele tem "Abrir" e "Sair".
- [x] "Sair" para a execução em curso e, com uma gravação sem nome, mostra a janela e pede para salvar ou descartar.
- [x] Uma execução iniciada com a janela escondida termina com ela escondida. Se der errado, uma notificação do Windows diz o motivo.
- [x] Terminar uma gravação com a janela escondida mostra a janela, para dar o nome.
- [x] Abrir o app de novo mostra a janela da cópia que já está rodando.
- [x] Teste real: todos os itens acima, com a janela de verdade. Avisar o usuário antes e pedir para fechar o app. O `CLAUDE.md` passa a dizer que "fechar o app" é usar "Sair".

## Comments

- 2026-12-04: teste real passou (`testes_reais/segundo_plano.py`). Falta ver a notificação na tela: as notificações do Windows estão desligadas neste PC (`ToastEnabled` = 0), e só o usuário deve religá-las. O Windows confirma que a recebeu.
