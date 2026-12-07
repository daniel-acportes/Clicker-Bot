# 07: Testes reais e capturas da v4.1

**What to build:** os testes reais confirmam o "Clicar em" (texto e imagem), o "existe na área" e o bloco Fluxo de verdade, e as telas novas entram nas capturas.

**Blocked by:** 02, 05, 06

**Status:** ready-for-agent

**Classificação:** Opus inline

**Toca:** `testes_reais/`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, a não ser para corrigir o que os testes reais acharem.

- [ ] Teste real: "Clicar em" imagem acha um elemento numa janela-alvo, em posição diferente da do print, e clica nele.
- [ ] Teste real: "existe na área" dá verdadeiro com o elemento na área e falso sem ele.
- [ ] Teste real: um fluxo com bloco Fluxo roda o de dentro e segue.
- [ ] As telas novas (painel do "Clicar em", bloco Fluxo, caixinha da exportação) estão em `capturas/`, no escuro e no claro.
- [ ] `v2.py` e `segundo_plano.py` passam.
