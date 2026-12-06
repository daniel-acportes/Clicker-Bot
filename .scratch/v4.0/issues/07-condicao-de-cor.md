# 07: Condição de cor

**What to build:** a condição de cor compara a cor de um ponto marcado, ou de onde o cursor estiver, com um hexadecimal, dentro de uma tolerância.

**Blocked by:** 05, 06

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** avaliação de condições em `clicker_bot/app.py`, `clicker_bot/dispositivo.py` (cor de um ponto, posição do cursor), dispositivo falso, painel de condição na página do editor, `tests/`.
**Não toca:** outras condições, histórico (além da linha que a decisão já escreve).

- [x] O usuário escolhe "ponto marcado" ou "onde o cursor estiver"; marcar o ponto preenche o hexadecimal com a cor do pixel, e o campo continua editável e validado (`#RRGGBB`).
- [x] A condição é verdadeira quando cada canal difere no máximo pela tolerância (0 a 50, padrão 10), e falsa fora dela.
- [x] O ponto marcado entra na resolução do fluxo (ticket 05).
- [x] "Testar agora" funciona com a condição de cor.
- [x] Salvar recusa a condição sem hexadecimal válido ou sem ponto (quando o ponto é marcado).

## Comments

- Fechado no commit e179119 (subagente Sonnet). Formato: `{"tipo":"cor","onde":"ponto"|"cursor","x","y","cor":"#RRGGBB","tolerancia":0..50,"negar"}` (x/y só com ponto). `iniciar_marcacao(resolucao, cor=True)` devolve `{"ponto","cor"}`. `testar_condicao` espera 0,3 s antes de ler a tela. Pendência: "Testar agora" com ponto lê a tela na resolução atual, não na do fluxo. Suíte 1573 passed; `v2.py` sem falhas.
