# 05: Testes reais e capturas da v4.2

**What to build:** um teste real confirma o print temporário com a tela de verdade, e as telas novas entram nas capturas.

**Blocked by:** 01, 02, 03, 04

**Status:** ready-for-agent

**Classificação:** Opus inline

**Toca:** `testes_reais/`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, a não ser para corrigir o que os testes reais acharem.

- [ ] Teste real: um fluxo tira um print temporário, muda a janela-alvo e a condição "área igual ao print" dá falso; sem mudar, verdadeiro.
- [ ] Teste real: um fluxo de fora roda um fluxo de dentro com valor próprio, e o de dentro usa esse valor (por exemplo, digitando-o na janela-alvo).
- [ ] As telas novas (painel do print temporário, condição com print temporário, lista do autocompletar, painel do bloco de fluxo com variáveis editáveis) estão em `capturas/`, no escuro e no claro.
- [ ] `v2.py` e `segundo_plano.py` passam.
