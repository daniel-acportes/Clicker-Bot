# 07: Testes reais e capturas da v4.1

**What to build:** os testes reais confirmam o "Clicar em" (texto e imagem), o "existe na área" e o bloco Fluxo de verdade, e as telas novas entram nas capturas.

**Blocked by:** 02, 05, 06

**Status:** done

**Classificação:** Opus inline

**Toca:** `testes_reais/`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, a não ser para corrigir o que os testes reais acharem.

- [x] Teste real: "Clicar em" imagem acha um elemento numa janela-alvo, em posição diferente da do print, e clica nele.
- [x] Teste real: "existe na área" dá verdadeiro com o elemento na área e falso sem ele.
- [x] Teste real: um fluxo com bloco Fluxo roda o de dentro e segue.
- [x] As telas novas (painel do "Clicar em", bloco Fluxo, caixinha da exportação) estão em `capturas/`, no escuro e no claro.
- [x] `v2.py` e `segundo_plano.py` passam.

## Comments

- Fechado no commit "Fecha o ticket 07" (Opus inline). Teste real novo `testes_reais/v41.py`, com o app de verdade (`runpy`) e uma janela-alvo tk (ALVO-IMAGEM, só o App clica nela): o fluxo "fora" usa "dentro" pelo bloco Fluxo; o de dentro faz "Clicar em" imagem com o print tirado noutra posição do elemento, e o de fora segue e faz "Clicar em" texto; "existe na área" dá verdadeiro com o elemento à vista (noutra posição) e falso escondido. Sem falhas. É a primeira execução do app e usa OCR e foto do histórico: com a janela aberta o pywebview já carregou o pythonnet, e não falhou, então não houve correção.
- Capturas novas em `tests/capturas.py`: `editor-torre-fluxos`, `editor-fluxo` (cartão e painel do bloco Fluxo) e `exportar-todos` (a caixinha "Marcar todas as gravações"); o painel do "Clicar em" já estava (`editor-clicar-em`, `editor-clicar-em-texto`). `CLAUDE.md` lista `v41.py`. Suíte 2138 passed; `v2.py` e `segundo_plano.py` sem falhas.
