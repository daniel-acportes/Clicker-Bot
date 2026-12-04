# 10: Fotografar as execuções

**What to build:** cada execução fica guardada com data, resultado e fotos da tela, dentro do limite de espaço. Ainda sem tela.

**Blocked by:** 07

**Status:** resolved

**Classificação:** Delegável (Sonnet), com a foto real feita pelo Opus

**Toca:** módulo novo do histórico, execução em `clicker_bot/app.py`, foto em `clicker_bot/dispositivo.py`, `.gitignore`, `tests/`.
**Não toca:** captura, `clicker_bot/ui/`.

- [x] Toda execução entra no histórico: o que rodou, início, fim, se foi agendada e o resultado (terminou, interrompida ou erro, com o motivo).
- [x] Há uma foto por segundo e uma a cada clique, com a posição dele. São no máximo 5 fotos por segundo, e os cliques mais rápidos são marcados na foto mais próxima.
- [x] Uma foto lenta ou que falha não atrasa nem interrompe a execução.
- [x] As fotos somam no máximo 1 GB, e ficam só as 200 execuções mais recentes. Saem primeiro as mais antigas e, dentro de uma execução que passe sozinha do limite, as fotos mais antigas dela.
- [x] Com as fotos desligadas, a execução entra no histórico sem elas.
- [x] Fechar o app no meio de uma execução não danifica o histórico.
- [x] O histórico fica fora do git.
- [x] Teste real: a foto tem metade da resolução, é legível e mostra a tela certa. Medir o tempo dos envios com e sem fotos. Avisar o usuário antes.

## Comments

- 2026-12-04: teste real passou (`testes_reais/fotos.py`): mediana do atraso dos envios de 0,4 ms com e sem fotos.
